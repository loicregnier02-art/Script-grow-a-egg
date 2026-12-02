"""Animation du personnage violet (design de l'utilisateur, decalque vectoriel) sur un squelette 2D.
Maillage + ponderation par zones (tete, bras, torse, pan de veste, jambes), cles posees a la main,
elan / action / depassement / retour, cheveux et pan de veste en retard (follow-through), en 2.
Sortie : 02_ANIM/frames/####.png, violet_anim.mp4"""
import math, os, sys, subprocess
import numpy as np
import cv2
import skia
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "02_ANIM")
X0, X1 = 1330, 2090            # zone du personnage violet dans le decalque x2

# ---------------------------------------------------------------- personnage (couleur + encre decalquees)
def load_character():
    col = Image.open(os.path.join(HERE, "01_DECALQUE", "couleur.png")).crop((X0, 0, X1, 2398))
    ink = Image.open(os.path.join(HERE, "01_DECALQUE", "encre.png")).crop((X0, 0, X1, 2398))
    im = Image.new("RGBA", col.size, (0, 0, 0, 0)); im.alpha_composite(col); im.alpha_composite(ink)
    a = np.asarray(im).copy()
    m = (a[..., 3] > 20).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    keep = lab == big
    keep[:, 700:] &= False                                # tetes de la colonne de droite
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (a[..., 3] > 0)
    a[..., 3] = np.where(keep, a[..., 3], 0)
    wh = ((a[..., :3].astype(int).min(2) > 236) & (a[..., 3] > 0)).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(wh, 4)
    big_w = np.zeros(n2, bool); big_w[1:] = st2[1:, cv2.CC_STAT_AREA] > 150
    a[..., 3] = np.where(big_w[lab2], 0, a[..., 3])
    return a


# ---------------------------------------------------------------- zones (dessinees a la main sur le decalque)
ZONES = {
    "head":   [(265, 0), (530, 0), (530, 250), (470, 300), (350, 300), (300, 240), (330, 200), (330, 90), (265, 60)],
    "fore_R": [(130, 90), (340, 80), (345, 240), (250, 250), (150, 205)],
    "arm_R":  [(0, 120), (140, 95), (160, 210), (270, 300), (275, 440), (175, 450), (20, 280)],
    "torso":  [(175, 300), (330, 300), (470, 300), (566, 360), (566, 450), (556, 800), (548, 1010), (175, 1010), (210, 640), (180, 450)],
    "arm_L":  [(566, 360), (720, 380), (720, 840), (600, 840), (560, 700), (560, 450)],
    "fore_L": [(590, 830), (720, 830), (720, 1440), (550, 1440), (585, 1100)],
    "flap":   [(110, 1010), (300, 1010), (310, 1420), (100, 1420)],
    "legs":   [(170, 1010), (560, 1010), (760, 2398), (0, 2398), (100, 1420), (310, 1420), (300, 1010)],
}
PIVOT = {"torso": (420, 1000), "head": (400, 300), "arm_R": (255, 335), "fore_R": (75, 200),
         "arm_L": (585, 425), "fore_L": (645, 835), "flap": (230, 1005), "legs": (400, 1600)}
PARENT = {"torso": "legs", "head": "torso", "arm_R": "torso", "fore_R": "arm_R", "arm_L": "torso", "fore_L": "arm_L",
          "flap": "legs", "legs": None}
BONES = list(ZONES)


def weights(shape):
    H, W = shape
    Wm = []
    for b in BONES:
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [np.array(ZONES[b], np.int32)], 1)
        Wm.append(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 9))
    Wm = np.stack(Wm, -1)
    s = Wm.sum(-1, keepdims=True)
    return Wm / np.maximum(s, 1e-6)


def mesh(alpha, step=14):
    H, W = alpha.shape
    m = cv2.dilate((alpha > 0).astype(np.uint8), np.ones((9, 9), np.uint8))
    xs = np.arange(0, W + step, step); ys = np.arange(0, H + step, step)
    gx, gy = np.meshgrid(xs, ys)
    V = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
    nx = len(xs)
    tris = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            x0, y0 = xs[i], ys[j]
            if m[min(y0, H - 1):min(y0 + step, H), min(x0, W - 1):min(x0 + step, W)].any():
                a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
                tris += [a, b, c, b, d, c]
    return V, np.array(tris, np.uint16 if len(V) < 65000 else np.uint32)


# ---------------------------------------------------------------- squelette 2D (cinematique directe)
def rot(p, c, a):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    d = np.asarray(p) - c
    return np.stack([c[0] + d[..., 0] * ca - d[..., 1] * sa, c[1] + d[..., 0] * sa + d[..., 1] * ca], -1)


def bone_mats(q):
    """matrice affine monde de chaque os : rotation autour de son pivot, composee avec le parent ; q[b] = (angle, dx, dy)"""
    M = {}
    for b in ["legs", "torso", "flap", "head", "arm_R", "fore_R", "arm_L", "fore_L"]:
        a, dx, dy = q.get(b, (0, 0, 0))
        c = np.array(PIVOT[b], float)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        L = np.array([[ca, -sa, c[0] - ca * c[0] + sa * c[1] + dx], [sa, ca, c[1] - sa * c[0] - ca * c[1] + dy], [0, 0, 1]])
        M[b] = (M[PARENT[b]] @ L) if PARENT[b] else L
    return M


def deform(V, Wv, q, hair_t=0.0, hair_amp=0.0, flap_amp=0.0):
    M = bone_mats(q)
    Vh = np.concatenate([V, np.ones((len(V), 1), np.float32)], 1)
    out = np.zeros_like(V)
    for k, b in enumerate(BONES):
        out += (Vh @ M[b].T)[:, :2] * Wv[:, k:k + 1]
    # cheveux : ondulation (follow-through), plus forte vers les pointes (haut / exterieur de la masse)
    hair = Wv[:, BONES.index("head")] * np.clip((260 - V[:, 1]) / 220, 0, 1) * np.clip((V[:, 0] - 260) / 60, 0, 1)
    ph = V[:, 0] * 0.035 + V[:, 1] * 0.02
    out[:, 0] += hair * hair_amp * np.sin(hair_t + ph)
    out[:, 1] += hair * hair_amp * 0.5 * np.cos(hair_t * 1.3 + ph)
    fl = Wv[:, BONES.index("flap")] * np.clip((V[:, 1] - 1010) / 400, 0, 1)
    out[:, 0] += fl * flap_amp
    return out


# ---------------------------------------------------------------- cles (poses) et timing
def ease(t, k="io"):
    t = min(1, max(0, t))
    return {"io": t * t * (3 - 2 * t), "out": 1 - (1 - t) ** 3, "in": t ** 3, "lin": t}[k]


KEYS = [  # (image, pose, courbe vers la suivante)   angle en degres (+ = horaire a l'ecran)
    (0,  {}, "io"),
    (14, {"torso": (-3, 0, 4), "head": (-6, 0, 0), "arm_L": (8, 0, 0), "fore_L": (6, 0, 0), "arm_R": (3, 0, 0)}, "in"),           # elan
    (24, {"torso": (5, 0, -6), "head": (12, 0, 0), "arm_L": (-58, 0, 0), "fore_L": (-14, 0, 0), "arm_R": (-4, 0, 0), "fore_R": (-6, 0, 0)}, "out"),  # action : il pointe
    (28, {"torso": (6, 0, -7), "head": (14, 0, 0), "arm_L": (-64, 0, 0), "fore_L": (-18, 0, 0), "arm_R": (-5, 0, 0), "fore_R": (-8, 0, 0)}, "io"),  # depassement
    (40, {"torso": (4, 0, -5), "head": (10, 0, 0), "arm_L": (-60, 0, 0), "fore_L": (-14, 0, 0), "arm_R": (-3, 0, 0), "fore_R": (-5, 0, 0)}, "io"),  # tenue
    (72, {"torso": (5, 0, -4), "head": (11, 0, 0), "arm_L": (-61, 0, 0), "fore_L": (-14, 0, 0), "arm_R": (-4, 0, 0), "fore_R": (-6, 0, 0)}, "io"),
]
N = 84


def pose_at(f):
    for (f0, p0, e), (f1, p1, _) in zip(KEYS, KEYS[1:]):
        if f0 <= f <= f1:
            t = ease((f - f0) / (f1 - f0), e)
            return {b: tuple(np.array(p0.get(b, (0, 0, 0))) * (1 - t) + np.array(p1.get(b, (0, 0, 0))) * t) for b in BONES}
    return {b: KEYS[-1][1].get(b, (0, 0, 0)) for b in BONES}


# ---------------------------------------------------------------- rendu par couches (une par partie)
ORDER = ["legs", "flap", "torso", "arm_L", "fore_L", "arm_R", "fore_R", "head"]
PRIORITY = ["legs", "flap", "torso", "arm_L", "fore_L", "arm_R", "fore_R", "head"]   # zone posee en dernier = gagne
HIDDEN_TORSO = [(540, 380), (566, 380), (586, 470), (588, 600), (574, 720), (566, 860), (572, 1000), (540, 1000)]   # flanc cache par le bras
TORSO_EDGE = [(566, 380), (586, 470), (588, 600), (574, 720), (566, 860), (572, 1000)]


def split_parts(tex):
    H, W = tex.shape[:2]
    zone = np.full((H, W), -1, np.int32)
    for k, b in enumerate(PRIORITY):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array(ZONES[b], np.int32)], 1)
        zone[m > 0] = k
    parts = {}
    for k, b in enumerate(PRIORITY):
        own = cv2.dilate((zone == k).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0   # debord sous la couche voisine
        t = tex.copy(); t[..., 3] = np.where(own, tex[..., 3], 0)
        parts[b] = t
    # repeindre le flanc du torse cache par le bras (prolongement des couleurs voisines)
    t = parts["torso"]
    hole = np.zeros((H, W), np.uint8); cv2.fillPoly(hole, [np.array(HIDDEN_TORSO, np.int32)], 1)
    hole &= (t[..., 3] == 0).astype(np.uint8)
    rgb = cv2.inpaint(np.ascontiguousarray(t[..., :3]), hole, 9, cv2.INPAINT_TELEA)
    t[..., :3] = np.where(hole[..., None] > 0, rgb, t[..., :3]); t[..., 3] = np.where(hole > 0, 255, t[..., 3])
    # contour encre du flanc (trait a epaisseur variable, comme le reste du decalque)
    edge = np.array(TORSO_EDGE, np.int32)
    lay = np.zeros((H, W), np.uint8)
    for i in range(len(edge) - 1):
        w = 3 + int(2 * math.sin(math.pi * i / (len(edge) - 1)))
        cv2.line(lay, tuple(edge[i]), tuple(edge[i + 1]), 255, w, cv2.LINE_AA)
    al = lay.astype(np.float32)[..., None] / 255
    t[..., :3] = (t[..., :3] * (1 - al) + np.array([26, 16, 22]) * al).astype(np.uint8)
    t[..., 3] = np.maximum(t[..., 3], lay)
    return parts


def part_mesh(alpha, step=10):
    H, W = alpha.shape
    m = cv2.dilate((alpha > 0).astype(np.uint8), np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None, None
    x0, x1, y0, y1 = xs.min(), xs.max() + step, ys.min(), ys.max() + step
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1, step), np.arange(y0, y1 + 1, step))
    nx = gx.shape[1]
    V = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
    tris = []
    for j in range(gx.shape[0] - 1):
        for i in range(nx - 1):
            xa, ya = gx[0, i], gy[j, 0]
            if m[ya:min(ya + step, H), xa:min(xa + step, W)].any():
                a_, b_, c_, d_ = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
                tris += [a_, b_, c_, b_, d_, c_]
    return V, np.array(tris, np.int32)


def part_xy(b, V, M, R=60.0):
    """sommets d'une partie : transformation de son os, melangee avec le parent pres de l'articulation"""
    Vh = np.concatenate([V, np.ones((len(V), 1), np.float32)], 1)
    own = (Vh @ M[b].T)[:, :2]
    par = PARENT.get(b)
    if not par:
        return own
    if b in ("torso", "flap"):          # jointure le long de la ceinture
        d = np.abs(V[:, 1] - 1005); R = 90.0
    elif b == "head":                   # jointure le long du col
        d = np.abs(V[:, 1] - 292); R = 50.0
    else:
        d = np.hypot(V[:, 0] - PIVOT[b][0], V[:, 1] - PIVOT[b][1])
    w = 0.5 * np.clip(1 - d / R, 0, 1)
    return own * (1 - w[:, None]) + (Vh @ M[par].T)[:, :2] * w[:, None]


def render():
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    tex = load_character()
    parts = split_parts(tex)
    rig = {}
    for b in ORDER:
        V, T = part_mesh(parts[b][..., 3])
        if V is None:
            continue
        img = skia.Image.fromarray(np.ascontiguousarray(parts[b]), colorType=skia.kRGBA_8888_ColorType)
        rig[b] = (V, T, img.makeShader(skia.TileMode.kDecal, skia.TileMode.kDecal, skia.SamplingOptions(skia.FilterMode.kLinear)))
    FW, FH = 1920, 1080
    tf = skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
    for f in range(N):
        d = f - (f % 2) if not (20 <= f <= 30) else f
        q = pose_at(d)
        qa = pose_at(max(0, d - 4))
        lag = (q["head"][0] - qa["head"][0]) + (q["torso"][0] - qa["torso"][0])
        # pan de veste : retard sur le torse + petite oscillation
        q["flap"] = (-lag * 1.2 + 1.5 * math.sin(d * 0.3), 0, 0)
        M = bone_mats(q)
        surf = skia.Surface(FW, FH); cv = surf.getCanvas()
        cv.clear(skia.Color(42, 20, 58))
        cx, cy = 980, 470
        for i in range(40):
            a0, a1 = i / 40 * 2 * math.pi + f * 0.004, (i + 0.5) / 40 * 2 * math.pi + f * 0.004
            p = skia.Path(); p.moveTo(cx, cy); p.lineTo(cx + math.cos(a0) * 2500, cy + math.sin(a0) * 2500)
            p.lineTo(cx + math.cos(a1) * 2500, cy + math.sin(a1) * 2500); p.close()
            cv.drawPath(p, skia.Paint(AntiAlias=True, Color=[skia.Color(92, 40, 110), skia.Color(212, 170, 70)][i % 2]))
        cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeRadial((cx, cy), 1100,
                    [skia.Color(250, 230, 200, 90), skia.Color(30, 10, 40, 200)])))
        zoom = 0.5 + 0.06 * ease(f / N, "io")
        cv.save()
        cv.translate(FW / 2 - 380 * zoom + 80, 30 - 60 * ease(f / N))
        cv.scale(zoom, zoom)
        for b in ORDER:
            if b not in rig:
                continue
            V, T, sh = rig[b]
            P = part_xy(b, V, M)
            if b == "head":   # cheveux : ondulation qui suit la tete avec retard
                hair = np.clip((240 - V[:, 1]) / 200, 0, 1) * np.clip((V[:, 0] - 270) / 60, 0, 1)
                ph = V[:, 0] * 0.035 + V[:, 1] * 0.02
                amp = 3 + abs(lag) * 1.5
                P = P + np.stack([hair * amp * np.sin(d * 0.33 + ph), hair * amp * 0.5 * np.cos(d * 0.43 + ph)], 1)
            verts = skia.Vertices.MakeCopy(skia.Vertices.kTriangles_VertexMode, [skia.Point(*p) for p in P],
                                           [skia.Point(*p) for p in V], None, [int(i) for i in T])
            cv.drawVertices(verts, skia.Paint(AntiAlias=True, Shader=sh))
        cv.restore()
        if f >= 22:
            for i, (x, y, s_, r) in enumerate([(1450, 220, 150, 10), (1540, 420, 130, -8), (1460, 600, 118, 6), (260, 700, 130, -6), (330, 880, 112, 8)]):
                ph = (d // 2 + i) % 3
                cv.save(); cv.translate(x + ph * 4, y - ph * 5); cv.rotate(r)
                fnt = skia.Font(tf, s_)
                cv.drawString("ゴ", 0, 0, fnt, skia.Paint(AntiAlias=True, Color=skia.Color(255, 244, 250), Style=skia.Paint.kStroke_Style, StrokeWidth=s_ / 7))
                cv.drawString("ゴ", 0, 0, fnt, skia.Paint(AntiAlias=True, Color=skia.Color(122, 46, 160)))
                cv.restore()
        if 24 <= f <= 25:
            cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Color=skia.Color(255, 255, 255, 110)))
        surf.makeImageSnapshot().save(os.path.join(OUT, "frames", f"{f:04d}.png"))
    mp4 = os.path.join(OUT, "violet_anim.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(OUT, "frames", "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", mp4], check=True)
    print(mp4)


if __name__ == "__main__":
    render()
