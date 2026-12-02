"""Sequence de combat (dessins = decalque a la plume + couleur de la planche de l'utilisateur).
Mise en scene d'anime : contre-plongees, camera inclinee, travellings, ecran partage, changement de dessin
(yeux qui s'ouvrent), attaque avec panoramique filé, images d'impact, tremblement, pose finale.
Personnages articules (zones tete / torse / bras / jambes) pour les poses construites."""
import math, os, sys, subprocess, wave
import numpy as np
import cv2
import skia
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anim_violet as AV   # rig du personnage violet (zones, maillages par partie, articulations)

FW, FH = 1920, 1080
OUT = os.path.join(HERE, "03_SEQUENCE")
JP = skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")


def C(h, a=1.0):
    h = h.lstrip("#"); return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(255 * a))


def ease(t, k="io"):
    t = min(1.0, max(0.0, t))
    return {"io": t * t * (3 - 2 * t), "out": 1 - (1 - t) ** 3, "in": t ** 3, "lin": t, "snap": 1 - (1 - t) ** 6}[k]


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ dessins (decalque couleur + encre)
SHEET = None


def sheet():
    global SHEET
    if SHEET is None:
        col = Image.open(os.path.join(HERE, "01_DECALQUE", "couleur.png"))
        ink = Image.open(os.path.join(HERE, "01_DECALQUE", "encre.png"))
        im = Image.new("RGBA", col.size, (0, 0, 0, 0)); im.alpha_composite(col); im.alpha_composite(ink)
        SHEET = np.asarray(im).copy()
    return SHEET


def cutout(box, mirror=False):
    x0, y0, x1, y1 = box
    a = sheet()[y0:y1, x0:x1].copy()
    m = (a[..., 3] > 20).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    keep = cv2.dilate((lab == big).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    a[..., 3] = np.where(keep, a[..., 3], 0)
    if mirror:
        a = a[:, ::-1].copy()
    return a


def skimg(a):
    return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)


HEADS = {"n1": (690, 0, 1290, 840), "n2": (810, 860, 1390, 1540), "n3": (620, 1550, 1310, 2398),
         "v1": (2040, 0, 2624, 860), "v2": (2000, 880, 2624, 1580), "v3": (2080, 1580, 2624, 2398)}


# ------------------------------------------------------------------ rig generique par couches
class Rig:
    def __init__(self, tex, zones, pivots, parents, order, joint_band=None):
        self.zones, self.piv, self.par, self.order = zones, pivots, parents, order
        self.band = joint_band or {}
        H, W = tex.shape[:2]
        zone = np.full((H, W), -1, np.int32)
        for k, b in enumerate(order):
            mm = np.zeros((H, W), np.uint8); cv2.fillPoly(mm, [np.array(zones[b], np.int32)], 1); zone[mm > 0] = k
        self.parts = {}
        for k, b in enumerate(order):
            own = cv2.dilate((zone == k).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            t = tex.copy(); t[..., 3] = np.where(own, tex[..., 3], 0)
            V, T = AV.part_mesh(t[..., 3])
            if V is not None:
                self.parts[b] = (V, T, skimg(t).makeShader(skia.TileMode.kDecal, skia.TileMode.kDecal, skia.SamplingOptions(skia.FilterMode.kLinear)))
        self.size = (W, H)

    def mats(self, q):
        M = {}
        for b in self.order:
            a, dx, dy = q.get(b, (0, 0, 0))
            c = self.piv[b]; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            L = np.array([[ca, -sa, c[0] - ca * c[0] + sa * c[1] + dx], [sa, ca, c[1] - sa * c[0] - ca * c[1] + dy], [0, 0, 1]])
            M[b] = (M[self.par[b]] @ L) if self.par.get(b) else L
        return M

    def draw(self, cv, q, extra=None):
        M = self.mats(q)
        for b in self.order:
            if b not in self.parts:
                continue
            V, T, sh = self.parts[b]
            Vh = np.concatenate([V, np.ones((len(V), 1), np.float32)], 1)
            P = (Vh @ M[b].T)[:, :2]
            par = self.par.get(b)
            if par:
                if b in self.band:
                    axis, val, R = self.band[b]
                    d = np.abs(V[:, axis] - val)
                else:
                    d = np.hypot(V[:, 0] - self.piv[b][0], V[:, 1] - self.piv[b][1]); R = 60.0
                w = 0.5 * np.clip(1 - d / R, 0, 1)
                P = P * (1 - w[:, None]) + (Vh @ M[par].T)[:, :2] * w[:, None]
            if extra:
                P = extra(b, V, P)
            verts = skia.Vertices.MakeCopy(skia.Vertices.kTriangles_VertexMode, [skia.Point(*p) for p in P],
                                           [skia.Point(*p) for p in V], None, [int(i) for i in T])
            cv.drawVertices(verts, skia.Paint(AntiAlias=True, Shader=sh))


def violet_rig():
    tex = AV.load_character()
    parts = AV.split_parts(tex)          # flanc repeint sous le bras
    tex2 = np.zeros_like(tex)
    for b in AV.ORDER:
        p = parts[b]; a = p[..., 3:4].astype(np.float32) / 255
        tex2[..., :3] = (tex2[..., :3] * (1 - a) + p[..., :3] * a).astype(np.uint8)
        tex2[..., 3] = np.maximum(tex2[..., 3], p[..., 3])
    band = {"torso": (1, 1005, 90), "flap": (1, 1005, 90), "head": (1, 292, 50)}
    r = Rig(tex, AV.ZONES, AV.PIVOT, AV.PARENT, AV.ORDER, band)
    t = parts["torso"]                                   # torse avec le flanc repeint (visible quand le bras se leve)
    V, T = AV.part_mesh(t[..., 3])
    r.parts["torso"] = (V, T, skimg(t).makeShader(skia.TileMode.kDecal, skia.TileMode.kDecal, skia.SamplingOptions(skia.FilterMode.kLinear)))
    return r


NOIR_BOX = (40, 0, 800, 2398)
NOIR_Z = {"legs": [(0, 980), (760, 980), (760, 2398), (0, 2398)],
          "upper": [(0, 250), (760, 250), (760, 1010), (0, 1010)],
          "head": [(180, 0), (560, 0), (560, 300), (440, 320), (300, 310), (180, 280)]}
NOIR_P = {"legs": (400, 1600), "upper": (400, 980), "head": (360, 280)}
NOIR_PAR = {"legs": None, "upper": "legs", "head": "upper"}


def noir_rig():
    tex = cutout(NOIR_BOX)
    return Rig(tex, NOIR_Z, NOIR_P, NOIR_PAR, ["legs", "upper", "head"], {"upper": (1, 990, 80), "head": (1, 290, 50)})


# ------------------------------------------------------------------ decor et effets dessines
def bg_rays(cv, f, c1="#3B1650", c2="#D9A23E", cx=FW / 2, cy=FH / 2, spin=0.004, n=36):
    cv.clear(C("#26103A"))
    for i in range(n):
        a0 = i / n * 2 * math.pi + f * spin; a1 = a0 + math.pi / n
        p = skia.Path(); p.moveTo(cx, cy); p.lineTo(cx + math.cos(a0) * 3000, cy + math.sin(a0) * 3000)
        p.lineTo(cx + math.cos(a1) * 3000, cy + math.sin(a1) * 3000); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(c1 if i % 2 else c2)))
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeRadial((cx, cy), 1200, [C("#FFF0D8", 0.35), C("#120818", 0.85)])))


def bg_sky(cv, f, top="#120A24", mid="#5A1E48", low="#E07A3A"):
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, FH)], [C(top), C(mid), C(low)], [0, 0.6, 1])))
    rng = np.random.default_rng(1)
    for i in range(70):   # nuages / traits de vitesse lents
        y = rng.uniform(0, FH * 0.75); x = (rng.uniform(0, FW * 2) - f * rng.uniform(1, 4)) % (FW * 1.5) - 200
        L = rng.uniform(80, 300)
        cv.drawLine(x, y, x + L, y, skia.Paint(AntiAlias=True, Color=C("#FFD8E8", 0.12), StrokeWidth=rng.uniform(1, 4)))


def speed_lines(cv, f, center=None, horizontal=False, alpha=0.8, color="#FFFFFF", n=90):
    rng = np.random.default_rng(f // 2 + 7)
    if horizontal:
        for i in range(n):
            y = rng.uniform(0, FH); x = rng.uniform(-200, FW); L = rng.uniform(200, 900); w = rng.uniform(1.5, 6)
            p = skia.Path(); p.moveTo(x, y); p.lineTo(x + L, y - w / 2); p.lineTo(x + L, y + w / 2); p.close()
            cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(color, alpha)))
        return
    cx, cy = center or (FW / 2, FH / 2); R = math.hypot(FW, FH)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r0 = R * rng.uniform(0.28, 0.5); w = rng.uniform(2, 7)
        p = skia.Path(); p.moveTo(cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        p.lineTo(cx + math.cos(a + w / R) * R, cy + math.sin(a + w / R) * R); p.lineTo(cx + math.cos(a - w / R) * R, cy + math.sin(a - w / R) * R); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(color, alpha)))


def text(cv, s, x, y, size, fill="#7A2EA0", outline="#FFF4FA", rot=0):
    cv.save(); cv.translate(x, y); cv.rotate(rot)
    fnt = skia.Font(JP, size)
    cv.drawString(s, 0, 0, fnt, skia.Paint(AntiAlias=True, Color=C(outline), Style=skia.Paint.kStroke_Style, StrokeWidth=size / 6))
    cv.drawString(s, 0, 0, fnt, skia.Paint(AntiAlias=True, Color=C(fill)))
    cv.restore()


def menacing(cv, f, spots, size=110):
    for i, (x, y, r) in enumerate(spots):
        ph = (f // 2 + i) % 3
        text(cv, "ゴ", x + ph * 4, y - ph * 5, size - i * 6, rot=r)


def sparkle(cv, x, y, r, a=1.0):
    for ang, L in ((0, 1.0), (90, 1.0), (45, 0.45), (135, 0.45)):
        rr = math.radians(ang)
        for sgn in (1, -1):
            p = skia.Path(); p.moveTo(x, y)
            p.lineTo(x + math.cos(rr + 0.12) * r * 0.18, y + math.sin(rr + 0.12) * r * 0.18)
            p.lineTo(x + sgn * math.cos(rr) * r * L, y + sgn * math.sin(rr) * r * L)
            p.lineTo(x + math.cos(rr - 0.12) * r * 0.18, y + math.sin(rr - 0.12) * r * 0.18); p.close()
            cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C("#FFFFFF", a)))
    cv.drawCircle(x, y, r * 0.12, skia.Paint(AntiAlias=True, Color=C("#FFFFFF", a)))


def hit_star(cv, x, y, r, f, color="#FFF2B0"):
    rng = np.random.default_rng(f)
    for i in range(18):
        a = rng.uniform(0, 2 * math.pi); L = r * rng.uniform(0.5, 1.4)
        p = skia.Path(); p.moveTo(x, y); p.lineTo(x + math.cos(a + 0.07) * L * 0.25, y + math.sin(a + 0.07) * L * 0.25)
        p.lineTo(x + math.cos(a) * L, y + math.sin(a) * L); p.lineTo(x + math.cos(a - 0.07) * L * 0.25, y + math.sin(a - 0.07) * L * 0.25); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(color)))
    cv.drawCircle(x, y, r * 0.3, skia.Paint(AntiAlias=True, Color=C("#FFFFFF")))


def place(cv, img_or_rig, cam, q=None, alpha=255):
    """camera : le point (cx, cy) du dessin au centre de l'ecran, zoom z, rotation rot (degres)"""
    cx, cy, z, rot = cam
    cv.save()
    cv.translate(FW / 2, FH / 2); cv.rotate(rot); cv.scale(z, z); cv.translate(-cx, -cy)
    if isinstance(img_or_rig, Rig):
        if alpha < 255:
            cv.saveLayerAlpha(None, alpha)
        img_or_rig.draw(cv, q or {})
        if alpha < 255:
            cv.restore()
    else:
        cv.drawImage(img_or_rig, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alpha=alpha))
    cv.restore()


def cam_lerp(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def shake(f, f0, amp, n=14):
    if not (f0 <= f < f0 + n):
        return 0, 0
    k = (f0 + n - f) / n
    rng = np.random.default_rng((f - f0) // 2 + 3)
    return tuple((rng.uniform(-1, 1, 2) * amp * k).tolist())


def negative(arr, accent=(0.93, 0.25, 0.55), center=(FW / 2, FH / 2), seed=0):
    a = arr.astype(np.float32) / 255
    lum = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    yy, xx = np.mgrid[0:FH, 0:FW]
    ang = np.arctan2(yy - center[1], xx - center[0])
    ray = (np.sin(ang * 24 + seed) * np.sin(ang * 7 + 1.3)) > 0.25
    out = np.where(ray[..., None], np.array(accent), np.array([0.05, 0.03, 0.06]))
    ink = lum < 0.33
    paper = (lum >= 0.33) & (a[..., 3] > 0.5) & (np.abs(a[..., :3] - np.array([0.15, 0.06, 0.23])).sum(2) > 0.25)
    out = np.where(paper[..., None], np.array([0.97, 0.95, 0.9]), out)
    out = np.where(ink[..., None] & paper[..., None], np.array([0.05, 0.03, 0.06]), out)
    return (np.dstack([out, np.ones(out.shape[:2])]) * 255).astype(np.uint8)


# ================================================================== LES PLANS
def render_all():
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    VR = violet_rig()
    NR = noir_rig()
    H = {k: skimg(cutout(b)) for k, b in HEADS.items()}
    H["v1m"] = skimg(cutout(HEADS["v1"], mirror=True))
    f = 0
    plans = []

    def emit(cv_fn, n, name, post=None):
        nonlocal f
        for i in range(n):
            surf = skia.Surface(FW, FH); cv = surf.getCanvas()
            cv_fn(cv, i)
            arr = np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
            if post:
                arr = post(arr, i)
            skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType).save(os.path.join(OUT, "frames", f"{f:05d}.png"))
            f += 1
        plans.append((name, f - n, n))
        print(name, "ok", flush=True)

    # ---- A : contre-plongee, la camera remonte des bottes au visage (personnage aux cheveux noirs)
    def A(cv, i):
        t = ease(i / 47); d = i - i % 2
        bg_sky(cv, i)
        cam = cam_lerp((400, 2050, 0.95, 7), (390, 330, 1.25, -3), t)
        breathe = math.sin(d * 0.25) * 0.6
        place(cv, NR, cam, {"upper": (breathe, 0, 0), "head": (-breathe * 1.5, 0, 0)})
        if i >= 20:
            menacing(cv, d, [(1450, 260, 8), (1540, 430, -6), (1470, 600, 6), (1560, 770, -4)], 120)
    emit(A, 48, "A contre-plongee")

    # ---- B : contrechamp, camera inclinee qui pousse sur le personnage violet
    def B(cv, i):
        t = ease(i / 35); d = i - i % 2
        bg_rays(cv, i, "#2E1048", "#B58A3A", cx=FW * 0.55, cy=FH * 0.3)
        cam = cam_lerp((380, 1150, 0.5, -12), (395, 250, 1.35, -7), t)
        place(cv, VR, cam, {"head": (math.sin(d * 0.3) * 0.8, 0, 0)})
        if i >= 12:
            menacing(cv, d, [(170, 240, -8), (120, 420, 6), (190, 600, -5)], 112)
    emit(B, 36, "B contrechamp")

    # ---- C : ecran partage en diagonale, les deux visages, eclat dans les yeux
    def C_(cv, i):
        t = ease(i / 23); d = i - i % 2
        cv.clear(C("#120818"))
        cv.save()
        p = skia.Path(); p.moveTo(0, 0); p.lineTo(FW * 0.58, 0); p.lineTo(FW * 0.42, FH); p.lineTo(0, FH); p.close()
        cv.clipPath(p, doAntiAlias=True)
        bg_rays(cv, i, "#123832", "#2E6A5C", cx=FW * 0.25, cy=FH * 0.5)
        cv.save(); cv.translate(-FW * 0.24, 0)
        place(cv, H["n1"], cam_lerp((330, 380, 1.15, 0), (330, 360, 1.25, 0), t))
        cv.restore()
        cv.restore()
        cv.save()
        p = skia.Path(); p.moveTo(FW * 0.58, 0); p.lineTo(FW, 0); p.lineTo(FW, FH); p.lineTo(FW * 0.42, FH); p.close()
        cv.clipPath(p, doAntiAlias=True)
        bg_rays(cv, i, "#3A1450", "#7A3E9A", cx=FW * 0.75, cy=FH * 0.5)
        cv.save(); cv.translate(FW * 0.24, 0)
        place(cv, H["v1m"], cam_lerp((280, 400, 1.15, 0), (280, 380, 1.25, 0), t))
        cv.restore(); cv.restore()
        cv.drawLine(FW * 0.58, 0, FW * 0.42, FH, skia.Paint(AntiAlias=True, Color=C("#FFFFFF"), StrokeWidth=10))
        if 10 <= i <= 15:   # eclat dans les yeux
            a = 1 - abs(i - 12.5) / 3
            sparkle(cv, 700, 420, 120, a); sparkle(cv, 1390, 420, 120, a)
    emit(C_, 24, "C face a face")

    # ---- D : yeux fermes -> il ouvre les yeux (changement de dessin), flash, zoom brusque
    def D(cv, i):
        d = i - i % 2
        if i < 12:
            bg_rays(cv, i, "#2A0E3A", "#5A2A6A", cx=FW * 0.6, cy=FH * 0.45, spin=0.002)
            place(cv, H["v2"], cam_lerp((330, 380, 1.1, 2), (330, 370, 1.18, 2), ease(i / 11)))
        else:
            bg_rays(cv, i, "#3A1450", "#E0B050", cx=FW * 0.55, cy=FH * 0.4, spin=0.01)
            z = lerp(1.6, 1.25, ease((i - 12) / 6, "snap"))
            place(cv, H["v3"], (280, 300, z, -4))
            speed_lines(cv, d, center=(FW * 0.52, FH * 0.36), alpha=0.75)
    def Dpost(arr, i):
        if i in (12, 13):
            arr[..., :3] = (arr[..., :3] * 0.25 + 190).astype(np.uint8)
        return arr
    emit(D, 24, "D ouverture des yeux", Dpost)

    # ---- E : l'attaque (pose construite : elan -> frappe -> depassement), panoramique file, lignes de vitesse
    KEYS = [(0, {}), (8, {"torso": (-4, 0, 6), "head": (-6, 0, 0), "arm_L": (22, 0, 0), "fore_L": (14, 0, 0), "arm_R": (3, 0, 0)}),
            (12, {"torso": (6, 0, -6), "head": (8, 0, 0), "arm_L": (-70, 0, 0), "fore_L": (-6, 0, 0), "arm_R": (-3, 0, 0)}),
            (14, {"torso": (9, 0, -8), "head": (12, 0, 0), "arm_L": (-92, 0, 0), "fore_L": (-2, 0, 0), "arm_R": (-5, 0, 0)}),
            (16, {"torso": (10, 0, -9), "head": (13, 0, 0), "arm_L": (-98, 0, 0), "fore_L": (0, 0, 0), "arm_R": (-6, 0, 0)}),
            (31, {"torso": (9, 0, -8), "head": (12, 0, 0), "arm_L": (-94, 0, 0), "fore_L": (-2, 0, 0), "arm_R": (-5, 0, 0)})]
    def qat(x):
        for (f0, p0), (f1, p1) in zip(KEYS, KEYS[1:]):
            if f0 <= x <= f1:
                t = ease((x - f0) / (f1 - f0), "in" if f0 == 8 else "io")
                return {b: tuple(np.array(p0.get(b, (0, 0, 0))) * (1 - t) + np.array(p1.get(b, (0, 0, 0))) * t) for b in AV.ORDER}
        return KEYS[-1][1]
    def E(cv, i):
        d = i if 9 <= i <= 18 else i - i % 2
        bg_sky(cv, i * 3, "#1A0A2A", "#6A2050", "#F0904A")
        if d < 10:
            cam = cam_lerp((420, 700, 0.6, -4), (430, 650, 0.68, -2), ease(d / 9))
        else:
            cam = cam_lerp((430, 650, 0.68, -2), (980, 520, 0.95, 4), ease((d - 10) / 6, "snap"))
        if 10 <= d <= 15:   # trainee (smear) : dessins intermediaires en transparence
            for k, back in enumerate((1.5, 0.8)):
                place(cv, VR, cam, qat(d - back), alpha=int(70 / (k + 1)))
        place(cv, VR, cam, qat(d))
        if 10 <= d <= 18:
            speed_lines(cv, d, horizontal=True, alpha=0.55)
        if d >= 13:
            text(cv, "ドッ", 1300, 260, 150, fill="#FFFFFF", outline="#B0222F", rot=-8)
    emit(E, 32, "E attaque")

    # ---- F : l'impact sur le personnage aux cheveux noirs (images d'impact, recul, tremblement)
    def F(cv, i):
        d = i if i <= 12 else i - i % 2
        bg_rays(cv, i, "#2A0A14", "#C0303C", cx=FW * 0.4, cy=FH * 0.35, spin=0.02)
        t = ease(min(1, d / 6), "out")
        q = {"head": (lerp(0, 22, t), lerp(0, 18, t), 0), "upper": (lerp(0, 9, t), lerp(0, 30, t), 0)}
        dx, dy = shake(i, 0, 40, 16)
        place(cv, NR, (380 - dx / 0.9, 520 - dy / 0.9, 0.9, lerp(-6, 4, t)), q)
        if 2 <= i <= 9:
            hit_star(cv, 1210, 230, 220 * (1 - (i - 2) / 10), i)
        if 2 <= i <= 22:
            text(cv, "ドン", 200, 330, 240, fill="#FFFFFF", outline="#7A1030", rot=-10)
        if 2 <= i <= 14:
            speed_lines(cv, d, center=(1210, 230), alpha=0.6)
    def Fpost(arr, i):
        if i in (0, 1):
            return negative(arr, center=(1210, 230), seed=i)
        return arr
    emit(F, 30, "F impact", Fpost)

    # ---- G : pose finale, camera en rotation lente, ゴゴゴ
    def G(cv, i):
        t = ease(i / 59); d = i - i % 2
        bg_rays(cv, i, "#2E1048", "#D9A23E", cx=FW * 0.5, cy=FH * 0.2, spin=0.006)
        place(cv, VR, cam_lerp((400, 1300, 0.46, -12), (390, 600, 0.62, -5), t), {"head": (math.sin(d * 0.2), 0, 0)})
        if i >= 10:
            menacing(cv, d, [(1380, 240, 8), (1470, 410, -6), (1400, 580, 6), (360, 700, -6), (300, 880, 5)], 118)
    emit(G, 60, "G pose finale")
    return f, plans


def audio(path, total, plans):
    sys.path.insert(0, os.path.join(HERE, "..", "reveil")); sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
    import run as R
    G_, sr = R.GEN, R.SR
    st = {n.split()[0]: s for n, s, _ in plans}
    cues = [(st["A"], "drone", 48), (st["A"] + 20, "dododo", 28), (st["B"], "whoosh", 6), (st["B"] + 12, "dododo", 24),
            (st["C"], "sting", 1), (st["C"] + 10, "tick", 1), (st["D"] + 12, "impact", 6), (st["D"] + 12, "sting", 1),
            (st["E"] + 8, "whoosh", 8), (st["E"] + 12, "whoosh", 6), (st["F"], "impact_big", 14), (st["F"], "boom_low", 24),
            (st["F"] + 2, "crumble", 16), (st["G"], "drone", 60), (st["G"] + 10, "dododo", 40)]
    mix = np.zeros(int(sr * total / 24) + sr)
    for fr, kind, dur in cues:
        snd = G_[kind](dur); p = int(sr * fr / 24); e = min(len(mix), p + len(snd)); mix[p:e] += snd[:e - p]
    mix = np.tanh(mix[:int(sr * total / 24)] * 1.2); mix /= (np.abs(mix).max() + 1e-6) / 0.88
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    total, plans = render_all()
    wav = os.path.join(OUT, "son.wav"); audio(wav, total, plans)
    mp4 = os.path.join(OUT, "combat_sequence.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(OUT, "frames", "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], check=True)
    print(mp4, total, plans)
