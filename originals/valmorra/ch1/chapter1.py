"""VALMORRA - Chapitre 1 « Le Recouvreur ». Chaque image est redessinee entierement (personnages, decor, accessoires).
  python3 chapter1.py            -> rendu complet + son + video
  python3 chapter1.py test 120 400 ...   -> quelques images de controle"""
import math, os, sys, wave, subprocess
import numpy as np
import skia
from multiprocessing import Pool
from pen import Pen, C, smooth
import char2d
from char2d import draw_character, skeleton, V
import design

FW, FH = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
JP = skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
FONT = skia.Typeface.MakeFromFile("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf")
FONT_I = skia.Typeface.MakeFromFile("/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf")
FONT_B = skia.Typeface.MakeFromFile("/usr/share/fonts/opentype/inter/Inter-Black.otf")
H = 58            # taille de tete (monde)
FLOOR = 1000      # sol du bar (monde)


# ------------------------------------------------------------------ outils
def ease(t, k="io"):
    t = min(1.0, max(0.0, t))
    return {"io": t * t * (3 - 2 * t), "out": 1 - (1 - t) ** 3, "in": t ** 3, "lin": t, "snap": 1 - (1 - t) ** 6,
            "in3": t ** 4, "out3": 1 - (1 - t) ** 4}[k]


def blend(a, b, t):
    if isinstance(a, dict) or isinstance(b, dict):
        a, b = a or {}, b or {}
        return {k: blend(a.get(k, b.get(k)), b.get(k, a.get(k)), t) for k in set(a) | set(b)}
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str):
        return b if t >= 0.5 else a
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    return b if t >= 0.5 else a


def keys(ks, f):
    """ks = [(frame, valeur, ease)]"""
    if f <= ks[0][0]:
        return ks[0][1]
    for (f0, a, e), (f1, b, _) in zip(ks, ks[1:]):
        if f0 <= f <= f1:
            return blend(a, b, ease((f - f0) / max(1, f1 - f0), e))
    return ks[-1][1]


def blink(f, seed=0, period=(70, 110)):
    rng = np.random.default_rng(seed)
    t = 0
    while t < f + 200:
        t += int(rng.integers(*period))
        if 0 <= f - t < 4:
            return [0.45, 0.05, 0.05, 0.5][f - t]
    return 1.0


def cam_push(p, cam):
    """camera : point monde (cx, cy) au centre, zoom z, roulis rot (deg)"""
    cx, cy, z, rot = cam
    r = math.radians(rot)
    ox = FW / 2 - z * (math.cos(r) * cx - math.sin(r) * cy)
    oy = FH / 2 - z * (math.sin(r) * cx + math.cos(r) * cy)
    p.push((ox, oy), rot, z)


def on_ground(P, gy=FLOOR):
    Q = dict(P); Q.setdefault("y", 0)
    J = skeleton(Q, H)
    low = max(J["aN"][1], J["aF"][1]) + 0.18 * H
    Q["y"] = Q["y"] + (gy - low)
    return Q


def walk(phase, amp=1.0):
    s = math.sin(phase * 2 * math.pi); c = math.cos(phase * 2 * math.pi)
    return dict(legN=(24 * s * amp, max(0, 30 * c) * amp + 6), legF=(-24 * s * amp, max(0, -30 * c) * amp + 6),
                armN=(-18 * s * amp, -14), armF=(18 * s * amp, -14), lean=4)


def text(cv, s, x, y, size, fill="#FFFFFF", outline="#140A12", rot=0, font=None, ow=None, align="center"):
    f = skia.Font(font or JP, size)
    w = f.measureText(s)
    cv.save(); cv.translate(x, y); cv.rotate(rot)
    x0 = -w / 2 if align == "center" else 0
    cv.drawString(s, x0, 0, f, skia.Paint(AntiAlias=True, Color=C(outline), Style=skia.Paint.kStroke_Style, StrokeWidth=ow or size / 6,
                                          StrokeJoin=skia.Paint.kRound_Join))
    cv.drawString(s, x0, 0, f, skia.Paint(AntiAlias=True, Color=C(fill)))
    cv.restore()


def subtitle(cv, s, inner=False):
    text(cv, s, FW / 2, FH - 70, 44, "#FFFFFF" if not inner else "#E8D8FF", "#0C060A", font=FONT_I if inner else FONT, ow=9)


def menacing(cv, f, spots, size=110, fill="#7A2EA0"):
    for i, (x, y, r) in enumerate(spots):
        ph = (f // 2 + i) % 3
        text(cv, "ゴ", x + ph * 4, y - ph * 5, size - i * 6, fill, "#FFF4FA", rot=r)


def speed_lines(cv, f, center, alpha=0.7, color="#FFFFFF", n=80, inner=0.3):
    rng = np.random.default_rng(f // 2 + 11)
    R = math.hypot(FW, FH)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi); r0 = R * rng.uniform(inner, inner + 0.22); w = rng.uniform(2, 7)
        pth = skia.Path(); pth.moveTo(center[0] + math.cos(a) * r0, center[1] + math.sin(a) * r0)
        pth.lineTo(center[0] + math.cos(a + w / R) * R, center[1] + math.sin(a + w / R) * R)
        pth.lineTo(center[0] + math.cos(a - w / R) * R, center[1] + math.sin(a - w / R) * R); pth.close()
        cv.drawPath(pth, skia.Paint(AntiAlias=True, Color=C(color, alpha)))


def vignette(cv, strength=0.55):
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeRadial(
        (FW / 2, FH / 2), FW * 0.75, [C("#000000", 0.0), C("#000000", strength)], [0.55, 1.0])))


def shake(f, f0, amp, n=14):
    if not (f0 <= f < f0 + n):
        return 0.0, 0.0
    k = (f0 + n - f) / n
    rng = np.random.default_rng((f - f0) // 2 + 5)
    return tuple((rng.uniform(-1, 1, 2) * amp * k).tolist())


# ------------------------------------------------------------------ DECORS
def bg_alley(p, f):
    """ruelle de Valmorra la nuit sous la pluie (monde : 0..3000 x 0..1200, sol 1000)"""
    cv = p.cv
    p.fill([(-2000, -1000), (5000, -1000), (5000, 2400), (-2000, 2400)], "#0E0A1A", closed_smooth=False)
    # murs en terrasses (blanc de sel dans la nuit -> bleu-violet)
    rng = np.random.default_rng(4)
    for k in range(-3, 9):
        x0 = k * 420
        hgt = 520 + rng.uniform(-80, 160)
        p.fill([(x0, FLOOR - hgt), (x0 + 400, FLOOR - hgt - 40), (x0 + 400, FLOOR), (x0, FLOOR)], ["#2A2440", "#322A4A", "#262038"][k % 3], closed_smooth=False)
        p.ink([(x0, FLOOR - hgt), (x0 + 400, FLOOR - hgt - 40)], 2.0, color="#120C1C", taper=(0, 0), n=1)
        for wy in np.arange(FLOOR - hgt + 60, FLOOR - 120, 110):
            wx = x0 + 70 + (k * 37) % 120
            lit = (k * 7 + int(wy)) % 3 == 0
            p.fill([(wx, wy), (wx + 60, wy), (wx + 60, wy + 80), (wx, wy + 80)], "#F2B860" if lit else "#16101F", closed_smooth=False)
            p.ink([(wx - 6, wy + 84), (wx + 66, wy + 84)], 3, color="#120C1C", taper=(0, 0), n=1)
    p.fill([(-2000, FLOOR), (5000, FLOOR), (5000, 2400), (-2000, 2400)], "#1C1628", closed_smooth=False)
    for k in range(-20, 40):                                     # paves mouilles
        p.ink([(k * 90, FLOOR), (k * 90 - 60, FLOOR + 220)], 1.4, color="#2C2440", taper=(0, 0), n=1)
    for yy in (1030, 1080, 1150):
        p.ink([(-2000, yy), (5000, yy)], 1.4, color="#2C2440", taper=(0, 0), n=1)
    # reflets des fenetres dans les flaques
    for k in range(-3, 9):
        for j in range(4):
            y = FLOOR + 30 + j * 22
            p.ink([(k * 420 + 96 + j * 3, y), (k * 420 + 140 - j * 4, y)], 4 - j * 0.7, color="#E0A860", taper=(0.3, 0.3), n=1, a=0.5 - j * 0.1)


def rain(cv, f, density=260, angle=0.18, alpha=0.5):
    rng = np.random.default_rng(f)
    for _ in range(density):
        x = rng.uniform(-200, FW + 200); y = rng.uniform(-100, FH); L = rng.uniform(30, 70)
        cv.drawLine(x, y, x - L * angle, y + L, skia.Paint(AntiAlias=True, Color=C("#B8C4FF", alpha * rng.uniform(0.4, 1)), StrokeWidth=rng.uniform(1, 2.2)))


def bg_bar(p, f, lamp=1.0):
    """bar Il Velluto : murs bordeaux, lampes, etageres, comptoir, piano droit, porte, tuyau de gaz + vanne"""
    p.fill([(-2000, -800), (5000, -800), (5000, 2400), (-2000, 2400)], "#2A0F18", closed_smooth=False)
    p.fill([(-2000, 250), (5000, 250), (5000, FLOOR), (-2000, FLOOR)], "#4A1A26", closed_smooth=False)
    for x in range(-2000, 5000, 120):                                    # boiseries
        p.ink([(x, 640), (x, FLOOR)], 2.0, color="#2C0C14", taper=(0, 0), n=1)
    p.fill([(-2000, 630), (5000, 630), (5000, 650), (-2000, 650)], "#6A3020", closed_smooth=False)
    p.fill([(-2000, FLOOR), (5000, FLOOR), (5000, 2400), (-2000, 2400)], "#3A2016", closed_smooth=False)
    for k in range(-30, 60):
        p.ink([(k * 110, FLOOR), (k * 110 - 140, FLOOR + 300)], 1.6, color="#2A1610", taper=(0, 0), n=1)
    # etageres + bouteilles + comptoir (fond)
    for sy in (420, 520):
        p.fill([(1300, sy), (2150, sy), (2150, sy + 14), (1300, sy + 14)], "#5A2E1A", closed_smooth=False)
        for i, bx in enumerate(range(1320, 2130, 46)):
            col = ["#2E6A4A", "#6A2A2A", "#C8A040", "#3A3A6A"][(i + sy) % 4]
            hgt = 60 + (i * 13) % 30
            p.fill([(bx, sy - hgt + 18), (bx + 10, sy - hgt), (bx + 20, sy - hgt), (bx + 30, sy - hgt + 18), (bx + 30, sy), (bx, sy)], col)
            p.ink([(bx + 8, sy - hgt + 24), (bx + 8, sy - 8)], 2, color="#FFFFFF", taper=(0.2, 0.2), a=0.5)
    p.fill([(1250, 720), (2200, 720), (2200, FLOOR), (1250, FLOOR)], "#3E1C12", closed_smooth=False)
    p.fill([(1230, 700), (2220, 700), (2220, 730), (1230, 730)], "#7A4228", closed_smooth=False)
    p.ink([(1230, 700), (2220, 700)], 2.5, color="#1A0A08", taper=(0, 0), n=1)
    # porte (a droite) : lumiere de la rue
    p.fill([(2450, 380), (2700, 380), (2700, FLOOR), (2450, FLOOR)], "#14101C", closed_smooth=False)
    p.ink([(2450, 380), (2700, 380), (2700, FLOOR)], 4, color="#1A0A08", taper=(0, 0), n=1)
    p.ink([(2450, 380), (2450, FLOOR)], 4, color="#1A0A08", taper=(0, 0), n=1)
    # tuyau de gaz + vanne rouge (a gauche du piano)
    p.fill([(380, 260), (410, 260), (410, 900), (380, 900)], "#6A6A72", closed_smooth=False)
    p.fill([(380, 900), (700, 900), (700, 928), (380, 928)], "#6A6A72", closed_smooth=False)
    p.ink([(380, 260), (380, 928), (700, 928)], 2.5, color="#141016", taper=(0, 0), n=1)
    p.ink([(410, 260), (410, 900), (700, 900)], 2.0, color="#141016", taper=(0, 0), n=1)
    p.fill([(470, 880), (520, 880), (520, 950), (470, 950)], "#8A8A92", closed_smooth=False)
    p.ink([(470, 880), (520, 880), (520, 950), (470, 950), (470, 880)], 2.5, color="#141016", taper=(0, 0), n=1)
    # lampes suspendues (halo chaud)
    for lx in (700, 1500, 2100):
        p.ink([(lx, -200), (lx, 300)], 2.2, color="#120808", taper=(0, 0), n=1)
        p.fill([(lx - 50, 300), (lx + 50, 300), (lx + 30, 270), (lx - 30, 270)], "#C89040", closed_smooth=False)
    cv = p.cv
    for lx in (700, 1500, 2100):
        q = p.T([(lx, 310)])[0]
        cv.drawCircle(q[0], q[1], 520 * p.k, skia.Paint(Shader=skia.GradientShader.MakeRadial((q[0], q[1]), 520 * p.k,
                      [C("#FFC870", 0.30 * lamp), C("#FFC870", 0.0)])))


def piano(p):
    """piano droit vu de cote (clavier vers la gauche, ou est assis Ilio)"""
    body = [(1000, 520), (1260, 520), (1260, FLOOR), (1000, FLOOR)]
    p.fill(body, "#160E10", closed_smooth=False)
    p.fill([(950, 720), (1010, 720), (1010, 760), (950, 760)], "#160E10", closed_smooth=False)          # clavier
    p.fill([(952, 722), (1008, 722), (1008, 734), (952, 734)], "#F2ECE0", closed_smooth=False)
    p.ink([(1010, 520), (1010, 980)], 3, color="#3A2A30", taper=(0, 0), n=1)
    p.ink([(1000, 520), (1260, 520), (1260, FLOOR), (1000, FLOOR), (1000, 520)], 3, color="#050304", taper=(0, 0), n=1)
    p.ink([(1030, 540), (1030, 700)], 2.5, color="#5A4048", taper=(0.2, 0.2))                         # reflet laque
    p.fill([(1040, 500), (1090, 500), (1086, 520), (1044, 520)], "#C8A040", closed_smooth=False)         # bougeoir
    p.ink([(1065, 440), (1065, 500)], 6, color="#F2ECE0", taper=(0, 0), n=1)
    # tabouret
    p.fill([(760, 840), (900, 840), (900, 862), (760, 862)], "#5A2E1A", closed_smooth=False)
    for x in (775, 885):
        p.ink([(x, 862), (x, FLOOR)], 6, color="#2A160C", taper=(0, 0), n=1)


# ------------------------------------------------------------------ STANDS ET ACCESSOIRES
def collateral_rings(p, J, f, z=1.0, glow=None):
    """3 anneaux d'or qui tournent autour du Stand COLLATERAL"""
    c = J["chest"]
    for i in range(3):
        a = f * 0.09 + i * 2 * math.pi / 3
        x = c[0] + math.cos(a) * 1.6 * H; y = c[1] + math.sin(a) * 0.55 * H - 0.3 * H
        r = 0.32 * H
        p.dot((x, y), r + 3, "#160E14"); p.dot((x, y), r, "#E0B048"); p.dot((x, y), r * 0.62, glow[i] if glow and glow[i] else "#160E14")


def fork(p, x, y, s, f, i=0, alpha=1.0):
    """esprit-diapason de VIOLET ECHO"""
    p.push((x, y), 8 * math.sin(f * 0.3 + i), s)
    p.fill([(-14, -60), (-6, -60), (-6, 0), (6, 0), (6, -60), (14, -60), (14, 6), (4, 16), (4, 60), (-4, 60), (-4, 16), (-14, 6)], "#B07CE8", closed_smooth=False)
    p.ink([(-14, -60), (-14, 6), (-4, 16), (-4, 60)], 2.2, color="#2A1238", taper=(0, 0), n=1)
    p.ink([(14, -60), (14, 6), (4, 16), (4, 60)], 2.2, color="#2A1238", taper=(0, 0), n=1)
    p.dot((-7, -10), 3.5, "#FFFFFF"); p.dot((7, -10), 3.5, "#FFFFFF")
    p.pop()


def glow_ring(cv, x, y, r, color, a):
    cv.drawCircle(x, y, r, skia.Paint(Shader=skia.GradientShader.MakeRadial((x, y), r, [C(color, a), C(color, 0)])))


def actor(p, who, P, f, sway_amp=3.0, seed=0, wind=0.0):
    """dessine un personnage pour cette image : clignements et cheveux dans le vent calcules ici"""
    Q = dict(P)
    e = dict(Q.get("expr", {}))
    if "eye" not in e or e["eye"] > 0.5:
        e["eye"] = e.get("eye", 1.0) * blink(f, seed)
    Q["expr"] = e
    Q["sway"] = Q.get("sway", 0) + wind + sway_amp * math.sin(f * 0.35 + seed)
    return draw_character(p, Q, H, who)


# ------------------------------------------------------------------ gros plans (tetes du chara design, de face)
def closeup(p, who, x, y, s, f, mouth=0.0, eye=None, tilt=0.0, sway=0.0, sweat=False, look=0.0):
    P = design.PAL["noir" if who == "noir" else "lav"]
    p.push((x, y), tilt, s)
    p.push((0, 0), 0, 1.0)
    if who == "noir":
        design.hair_noir(p, P, True)
    else:
        design.hair_lav(p, P, True)
    # cou + col
    col = P["cloth"]
    p.fill([(-44, 330), (44, 330), (150, 372), (230, 430), (260, 560), (-260, 560), (-230, 430), (-150, 372)], col)
    p.shadow([(44, 330), (150, 372), (230, 430), (260, 560), (120, 560), (90, 420)], P["cloth_sh"])
    p.ink([(-44, 330), (-150, 372), (-230, 430), (-260, 560)], 2.6); p.ink([(44, 330), (150, 372), (230, 430), (260, 560)], 3.4)
    p.fill([(-60, 300), (60, 300), (70, 360), (-70, 360)], col, closed_smooth=False)
    p.ink([(-60, 300), (-70, 360)], 3); p.ink([(60, 300), (70, 360)], 3)
    design.head_base(p, P, "noir" if who == "noir" else "lav")
    eo = blink(f, 3 if who == "noir" else 7) if eye is None else eye
    if eo < 0.6:   # paupieres fermees
        for sgn in (-1, 1):
            ex = 28 * sgn
            p.fill([(ex - 21 * sgn, 207), (ex, 194), (ex + 23 * sgn, 199), (ex + 10 * sgn, 214), (ex - 8 * sgn, 214)], P["skin"])
            p.ink([(ex - 19 * sgn, 207), (ex, 208 + 3 * (1 - eo)), (ex + 20 * sgn, 203)], 4.0, taper=(0.2, 0.1))
    if look:
        pass
    if mouth > 0.05:
        p.fill([(-13, 274), (0, 273), (13, 274), (9, 276 + 12 * mouth), (0, 278 + 14 * mouth), (-9, 276 + 12 * mouth)], "ink")
        p.fill([(-10, 275), (10, 275), (8, 279), (-8, 279)], "#F2ECE0")
    if sweat:
        p.fill([(52, 160), (58, 176), (54, 186), (48, 178)], "#CFE8FF"); p.ink([(52, 160), (58, 176), (54, 186), (48, 178), (52, 160)], 1.6)
    p.pop()
    p.push((0, 100), sway, 1.0); p.push((0, -100), 0, 1.0)
    if who == "noir":
        design.hair_noir(p, P, False)
    else:
        design.hair_lav(p, P, False)
    p.pop(); p.pop()
    p.pop()


# ================================================================== LES PLANS
def new_frame():
    return Pen(FW, FH)


def layer_image(draw_fn):
    q = Pen(FW, FH); q.cv.clear(skia.ColorTRANSPARENT)
    draw_fn(q)
    return np.array(q.surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))


def put(cv, arr, alpha=255):
    cv.drawImage(skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType), 0, 0,
                 skia.SamplingOptions(), skia.Paint(Alpha=alpha))


DEBTOR = dict(face=1, turn=0.6, expr={"brow": 0.6, "eye": 1.2, "mouth": 0.9})


def s_ruelle(p, i):
    d = i - i % 2
    x = 300 + d * 14
    cam = (x + 120, 800, 1.3, -4)
    cam_push(p, cam); bg_alley(p, d)
    P = on_ground(dict(DEBTOR, x=x, lean=14, **{k: v for k, v in walk(d / 14, 1.7).items() if k != "lean"}))
    def sil(q):
        cam_push(q, cam); draw_character(q, dict(P, sway=4 * math.sin(d * 0.6)), H, "noir"); q.pop()
    lay = layer_image(sil)
    a = lay[..., 3:4].astype(np.float32) / 255
    out = lay.copy(); out[..., :3] = (np.array([10, 8, 16]) * np.ones_like(lay[..., :3])).astype(np.uint8)
    rim = np.roll(lay[..., 3], -4, axis=1) < 40
    out[..., :3] = np.where((rim & (lay[..., 3] > 40))[..., None], np.array([120, 110, 190], np.uint8), out[..., :3])
    p.pop()
    put(p.cv, out)
    rain(p.cv, d)
    vignette(p.cv, 0.6)
    if i >= 10:
        subtitle(p.cv, "J'ai payé !  J'ai payé !")


def s_horloge(p, i):
    d = i - i % 2
    cv = p.cv
    cv.clear(C("#0E0A1A"))
    dx, dy = shake(i, 22, 18, 14)
    cx, cy, R = FW / 2 + dx, FH / 2 + 20 + dy, 380
    p.dot((cx, cy), R + 30, "#1A1426"); p.dot((cx, cy), R, "#E8E2D0"); p.dot((cx, cy), R - 10, "#D8D0BA")
    for k in range(12):
        a = k / 12 * 2 * math.pi
        p.ink([(cx + math.sin(a) * (R - 40), cy - math.cos(a) * (R - 40)), (cx + math.sin(a) * (R - 90), cy - math.cos(a) * (R - 90))], 10 if k % 3 == 0 else 5, taper=(0, 0), n=1)
    m = min(1.0, d / 22)
    am = (-0.06 + 0.06 * ease(m, "in")) * 2 * math.pi
    ah = (-0.01 + 0.01 * m) * 2 * math.pi
    p.ink([(cx, cy), (cx + math.sin(ah) * R * 0.5, cy - math.cos(ah) * R * 0.5)], 22, taper=(0, 0.3), n=1)
    p.ink([(cx, cy), (cx + math.sin(am) * R * 0.8, cy - math.cos(am) * R * 0.8)], 12, taper=(0, 0.3), n=1)
    p.dot((cx, cy), 22, "#160E14")
    rain(cv, d, density=160)
    if i >= 22:
        text(cv, "ゴーン", FW / 2 + 520, 300, 170, "#FFFFFF", "#401020", rot=-10)
    vignette(cv, 0.7)


def s_sel(p, i):
    """l'homme s'arrete net et se change en sel ; le vent l'emporte"""
    d = i if i >= 14 else i - i % 2
    cam = (1450, 760, 1.6, 3)
    cam_push(p, cam); bg_alley(p, 0)
    P = on_ground(dict(DEBTOR, x=1450, lean=-6, chest=-10, neck=-16, armN=(-30, -40), armF=(-50, -30), legN=(-8, 10), legF=(14, 6),
                       expr={"brow": 0.8, "eye": 1.3, "mouth": 1.0}))
    def sil(q):
        cam_push(q, cam); draw_character(q, P, H, "noir"); q.pop()
    lay = layer_image(sil)
    p.pop()
    A = lay[..., 3] > 40
    ys, xs = np.nonzero(A)
    y0, y1 = ys.min(), ys.max()
    t_salt = np.clip((d - 10) / 26, 0, 1)
    line = y0 + (y1 - y0) * t_salt
    rgb = lay[..., :3].astype(np.float32)
    gray = rgb.mean(2, keepdims=True)
    rgb = np.ones_like(rgb) * np.array([10, 8, 16], np.float32)          # silhouette anonyme
    rng = np.random.default_rng(1)
    salt = np.clip(gray * 0.25 + 185 + rng.normal(0, 14, gray.shape), 0, 255)
    yy = np.arange(FH)[:, None, None]
    out = lay.copy().astype(np.float32)
    out[..., :3] = np.where(yy < line, salt, rgb)
    # effondrement : les grains partent avec le vent, du haut vers le bas
    t_go = np.clip((d - 40) / 40, 0, 1)
    if t_go > 0:
        cut = y0 + (y1 - y0) * t_go
        out[..., 3] = np.where(np.arange(FH)[:, None] < cut, 0, out[..., 3])
    put(p.cv, out.astype(np.uint8))
    if t_go > 0:
        idx = np.random.default_rng(2).choice(len(xs), 2600, replace=False)
        px, py = xs[idx].astype(np.float32), ys[idx].astype(np.float32)
        rel = (py - y0) / (y1 - y0 + 1)
        age = np.clip(t_go - rel, 0, None) * 40
        on = age > 0
        jx = np.random.default_rng(3).normal(0, 1, len(px))
        qx = px + age * (9 + 3 * jx) + age ** 1.5 * 0.6
        qy = py - age * (1.5 + jx) + np.sin(age * 0.3 + jx) * 6
        pts = [skia.Point(float(a), float(b)) for a, b, o in zip(qx, qy, on) if o]
        if pts:
            p.cv.drawPoints(skia.Canvas.kPoints_PointMode, pts, skia.Paint(AntiAlias=True, Color=C("#ECE8F4", 0.9), StrokeWidth=4, StrokeCap=skia.Paint.kRound_Cap))
    rain(p.cv, d, density=160)
    vignette(p.cv, 0.6)
    if 4 <= i < 14:
        subtitle(p.cv, "… j'ai payé…")


def s_affiche(p, i):
    d = i - i % 2
    z = 1.0 + 0.25 * ease(i / 47)
    p.push((FW / 2, FH / 2), -3, z); p.push((-FW / 2, -FH / 2), 0, 1.0)
    p.fill([(-100, -100), (FW + 100, -100), (FW + 100, FH + 100), (-100, FH + 100)], "#3A3048", closed_smooth=False)
    for r in range(0, 14):
        for c in range(0, 14):
            x = c * 160 + (80 if r % 2 else 0) - 100; y = r * 80 - 60
            p.ink([(x, y), (x + 150, y), (x + 150, y + 70), (x, y + 70), (x, y)], 2, color="#241C30", taper=(0, 0), n=1)
    flap = 30 * math.sin(d * 0.5) + 25
    poster = [(560, 160), (1360, 140), (1380, 900 - flap * 0.3), (1380 - flap, 940), (560, 930)]
    p.fill(poster, "#E8DFC8", closed_smooth=False)
    p.shadow([(1380, 900 - flap * 0.3), (1380 - flap, 940), (1300, 930), (1360, 860)], "#B8AC90")
    p.ink(poster + [poster[0]], 3, taper=(0, 0), n=1)
    p.pop(); p.pop()
    cv = p.cv
    cv.save(); cv.translate(FW / 2, FH / 2); cv.rotate(-3); cv.scale(z, z); cv.translate(-FW / 2, -FH / 2)
    text(cv, "TOUTE DETTE", 960, 470, 150, "#6A1020", "#E8DFC8", font=FONT_B, ow=1)
    text(cv, "SE PAIE.", 960, 650, 150, "#6A1020", "#E8DFC8", font=FONT_B, ow=1)
    text(cv, "— LA SALINE —", 960, 800, 50, "#3A2A30", "#E8DFC8", font=FONT, ow=1)
    cv.restore()
    rain(cv, d, density=180)
    vignette(cv, 0.65)


def s_titre(p, i):
    cv = p.cv
    cv.clear(C("#07050C"))
    rng = np.random.default_rng(9)
    for k in range(400):
        x = (rng.uniform(0, FW) + i * rng.uniform(4, 9)) % FW; y = rng.uniform(0, FH) - i * rng.uniform(0.5, 1.5)
        cv.drawCircle(x, y % FH, rng.uniform(1, 3), skia.Paint(AntiAlias=True, Color=C("#ECE8F4", rng.uniform(0.2, 0.8))))
    a = ease(i / 20)
    text(cv, "VALMORRA", FW / 2, 560, int(190 + 20 * ease(i / 71)), "#ECE8F4", "#5A2A80", font=FONT_B, ow=10)
    if i > 18:
        text(cv, "— LE REGISTRE DE SEL —", FW / 2, 650, 44, "#C8A8F0", "#07050C", font=FONT, ow=6)
    if i > 34:
        text(cv, "Chapitre 1 : Le Recouvreur", FW / 2, 760, 52, "#FFFFFF", "#07050C", font=FONT_I, ow=6)
    if i < 8:
        cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Color=C("#07050C", 1 - a)))


ILIO_PIANO = dict(x=830, y=850, face=1, turn=0.55, armN=(40, 40), armF=(36, 44), legN=(80, 80), legF=(78, 82), lean=8, neck=6,
                  expr={"brow": -0.3})


def ilio_playing(d):
    q = dict(ILIO_PIANO)
    q["armN"] = (40 + 4 * math.sin(d * 0.9), 40 + 6 * math.sin(d * 1.3))
    q["armF"] = (36 + 4 * math.sin(d * 1.1 + 1), 44 + 5 * math.sin(d * 0.7))
    q["lean"] = 8 + 2 * math.sin(d * 0.2)
    q["neck"] = 6 + 3 * math.sin(d * 0.15)
    return q


def s_piano(p, i):
    d = i - i % 2
    cam = (700 + d * 1.6, 700, 1.55, 2)
    cam_push(p, cam); bg_bar(p, d); piano(p)
    actor(p, "lavande", ilio_playing(d), i, sway_amp=2.5, seed=7)
    p.pop(); vignette(p.cv, 0.5)


def nero_walk_in(d, x0=2560, x1=2050, n=60):
    t = min(1.0, d / n)
    P = on_ground(dict(x=x0 + (x1 - x0) * t, face=-1, turn=0.6, expr={"brow": -0.6}, **walk(d / 15)))
    if t >= 1:
        P = on_ground(dict(x=x1, face=-1, turn=0.65, expr={"brow": -0.6}, armN=(4, -10), armF=(-6, -14), legN=(-4, 4), legF=(10, 4)))
    return P


def s_porte(p, i):
    d = i - i % 2
    cam = (2380, 820, 1.35, -7)
    cam_push(p, cam); bg_bar(p, d)
    op = min(1.0, d / 14)
    p.fill([(2450, 380), (2450 + 250 * op, 380), (2450 + 250 * op, FLOOR), (2450, FLOOR)], "#F4E2C0", closed_smooth=False)
    p.fill([(2450, FLOOR), (2450 + 250 * op, FLOOR), (2200 + 250 * op, FLOOR + 400), (2000, FLOOR + 400)], "#B08860")
    P = nero_walk_in(max(0, d - 10), x0=2600, x1=2280, n=50)
    actor(p, "noir", P, i, sway_amp=4, seed=3, wind=-3)
    p.pop()
    if i > 28:
        menacing(p.cv, d, [(1500, 260, 8), (1600, 420, -6), (1530, 580, 6), (300, 360, -8), (240, 560, 6)], 120)
    vignette(p.cv, 0.55)


def s_briquet(p, i):
    d = i - i % 2
    cv = p.cv
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (FW, FH)], [C("#3A1420"), C("#120610")])))
    p.push((FW / 2 + 80, FH / 2 + 60), -12 + 2 * math.sin(d * 0.1), 1.7)
    skin, ssh = "#C08A5E", "#8A5A3C"
    # briquet (dessus de l'image) tenu dans le poing
    lig = [(-36, -170), (36, -170), (36, 30), (-36, 30)]
    p.fill(lig, "#B8B8C4", closed_smooth=False); p.shadow([(8, -170), (36, -170), (36, 30), (8, 30)], "#7A7A88")
    p.ink(lig + [lig[0]], 3, taper=(0, 0), n=1)
    p.fill([(-36, -200), (36, -200), (36, -170), (-36, -170)], "#9A9AA8", closed_smooth=False)
    p.ink([(-36, -200), (36, -200), (36, -170), (-36, -170), (-36, -200)], 3, taper=(0, 0), n=1)
    p.dot((10, -212), 14, "#6A6A72"); p.ink([(-4, -212), (24, -212)], 2, n=1)          # molette
    # paume + 4 doigts replies devant le briquet
    palm = [(-90, -60), (60, -70), (96, -10), (92, 150), (40, 200), (-80, 190), (-110, 100)]
    p.fill(palm, skin); p.shadow([(60, -70), (96, -10), (92, 150), (40, 200), (30, 60)], ssh)
    p.ink(palm + [palm[0]], 3, taper=(0.02, 0.02))
    for k in range(4):
        y = -40 + k * 52
        fing = [(-70, y), (40, y - 6), (60, y + 10), (56, y + 40), (-66, y + 44)]
        p.fill(fing, skin); p.ink([(-70, y), (40, y - 6), (60, y + 10), (56, y + 40)], 2.4, taper=(0.1, 0.1))
        p.ink([(20, y + 4), (24, y + 34)], 1.4, taper=(0.3, 0.3))                         # articulation
        p.shadow([(30, y + 30), (56, y + 40), (-66, y + 44), (-60, y + 34)], ssh)
    # pouce : pose sur la molette, descend quand il frotte
    thumb_down = i in (10, 11, 12, 30, 31, 32)
    ty = -200 if not thumb_down else -168
    tb = [(-100, 20), (-120, -60), (-70, ty + 10), (-20, ty - 10), (0, ty + 20), (-40, ty + 50), (-80, -20)]
    p.fill(tb, skin); p.shadow([(-40, ty + 50), (-80, -20), (-100, 20), (-90, -40)], ssh)
    p.ink(tb + [tb[0]], 2.8, taper=(0.02, 0.02))
    p.ink([(-30, ty - 4), (-6, ty + 8)], 1.4, taper=(0.3, 0.3))                         # ongle
    # bague d'or (graine : la flamme y est enfermee)
    p.dot((-6, 66), 24, "#160E14"); p.dot((-6, 66), 20, "#E0B048"); p.dot((-6, 66), 12, "#3A1E10")
    p.pop()
    if i in (11, 12, 13, 31, 32, 33):
        rng = np.random.default_rng(i)
        for _ in range(14):
            a = rng.uniform(-2.6, -0.5); L = rng.uniform(30, 110)
            x0, y0 = FW / 2 + 80 - 80, FH / 2 + 60 - 360
            cv.drawLine(x0, y0, x0 + math.cos(a) * L, y0 + math.sin(a) * L, skia.Paint(AntiAlias=True, Color=C("#FFE080"), StrokeWidth=3))
        text(cv, "カチッ", FW / 2 + 420, 260, 110, "#FFFFFF", "#401020", rot=8)
    if 36 <= i <= 44:
        q = p.T([(0, 0)])
        x, y = FW / 2 + 80 - 20 * 1.7 * math.cos(math.radians(-12)) - 150 * 1.7 * math.sin(math.radians(12)) * 0, FH / 2 + 60 + 150 * 1.7
        q = p.T([(-6, 66)])[0] if False else None
        glow_ring(cv, FW / 2 + 80 + 20, FH / 2 + 60 + 112, 80, "#FF9A30", 0.9 * (1 - abs(i - 40) / 5))
    if i > 46:
        subtitle(cv, "Ilio Ametisti… ?")
    vignette(cv, 0.6)


def dialog_bg(cv, warm=True, tilt=0):
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (FW, FH)],
                [C("#5A2030" if warm else "#1E2A3A"), C("#1A0810")])))
    rng = np.random.default_rng(5)
    for _ in range(18):
        x, y, r = rng.uniform(0, FW), rng.uniform(0, FH * 0.7), rng.uniform(30, 110)
        cv.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color=C("#FFC870", rng.uniform(0.05, 0.16))))


def talk(i, start, n, speed=0.9):
    if start <= i < start + n:
        return abs(math.sin((i - start) * speed)) * 0.7
    return 0.0


def s_dialog(who, line, tilt, x, warm, seed, inner=False):
    def fn(p, i):
        dialog_bg(p.cv, warm)
        mouth = 0.0 if inner else talk(i, 6, 44)
        closeup(p, who, x, 30 + 6 * math.sin(i * 0.05), 2.6 + 0.12 * ease(i / 59), i + seed, mouth=mouth, tilt=tilt,
                sway=1.6 * math.sin(i * 0.25 + seed))
        vignette(p.cv, 0.5)
        if i >= 4:
            subtitle(p.cv, line, inner)
    return fn


def ilio_stand_pose(t):
    seated = dict(ILIO_PIANO)
    up = on_ground(dict(x=760, face=1, turn=0.6, lean=-6, chest=-4, armN=(-20, -30), armF=(-30, -40), legN=(-6, 8), legF=(14, 8),
                        expr={"brow": -1.0}), FLOOR)
    return blend(seated, up, ease(t, "out"))


def s_debout(p, i):
    d = i
    pan = ease(i / 35, "snap")
    cam = (900 + 700 * pan, 740, 1.15, -5 + 10 * pan)
    cam_push(p, cam); bg_bar(p, d); piano(p)
    actor(p, "lavande", ilio_stand_pose(min(1, i / 8)), i, sway_amp=6, seed=7)
    actor(p, "noir", on_ground(dict(x=2050, face=-1, turn=0.65, expr={"brow": -0.7}, armN=(4, -10), armF=(-6, -14), legN=(-4, 4), legF=(10, 4))), i, seed=3)
    p.pop()
    if 4 <= i <= 20:
        for k in range(30):
            y = (k * 97 + i * 13) % FH
            p.cv.drawLine(0, y, FW, y, skia.Paint(AntiAlias=True, Color=C("#FFFFFF", 0.12), StrokeWidth=2))
    if i >= 10:
        subtitle(p.cv, "Alors viens la chercher.")
    vignette(p.cv, 0.5)


NERO_STAND = on_ground(dict(x=2050, face=-1, turn=0.7, lean=-4, chest=6, neck=-8, armN=(-150, -100), armF=(10, -40), legN=(-12, 8), legF=(16, 10),
                            expr={"brow": -0.9}, fistN=False, fistF=False))


def collateral_pose(d, x=1880, y_off=-120, rush=None):
    q = on_ground(dict(x=x, face=-1, turn=0.7, lean=6, armN=(-50, -110), armF=(-60, -100), legN=(-14, 22), legF=(10, 18),
                       expr={"brow": -1, "eye": 0.8}))
    q["y"] += y_off + 10 * math.sin(d * 0.2)
    if rush is not None:
        k = rush % 2
        q.update(lean=18, chest=8 if k else -8, armN=(90 + (rush * 7) % 10, -4) if k else (-30, -120),
                 armF=(88, -6) if not k else (-26, -124), reachN=1.1 if k else 1.0, reachF=1.1 if not k else 1.0)
    return q


def draw_stand(p, P, d, alpha=255):
    J = draw_character(p, P, H, "stand_n")
    collateral_rings(p, J, d)
    return J


def s_stand(p, i):
    d = i - i % 2
    cam = (1980, 560 + 20 * ease(i / 59), 1.25, 8 - 6 * ease(i / 59))
    cam_push(p, cam); bg_bar(p, d, lamp=0.6)
    rise = ease(min(1, i / 30), "out")
    sp = collateral_pose(d, x=2190, y_off=-190 * rise + 260 * (1 - rise))
    def st(q):
        cam_push(q, cam); draw_stand(q, sp, d); q.pop()
    lay = layer_image(st)
    p.pop()
    a = lay[..., 3].astype(np.float32)
    # bas du Stand qui s'efface + halo vert
    J = skeleton(sp, H)
    ytop = J["head"][1]; ybot = J["aN"][1]
    put(p.cv, (np.dstack([np.full(a.shape + (3,), [90, 255, 190], np.uint8), (np.clip(a, 0, 255) * 0.0).astype(np.uint8)])), 0)
    glow = skia.Image.fromarray(np.ascontiguousarray(lay), colorType=skia.kRGBA_8888_ColorType)
    p.cv.drawImage(glow, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(22, 22),
                   ColorFilter=skia.ColorFilters.Blend(C("#6CFFC8", 0.8), skia.BlendMode.kSrcIn)))
    put(p.cv, lay, int(255 * rise))
    p2 = Pen(FW, FH); p2.surf = p.surf; p2.cv = p.cv
    cam_push(p, cam)
    actor(p, "noir", NERO_STAND, i, sway_amp=6, seed=3, wind=-4)
    p.pop()
    if i > 24:
        menacing(p.cv, d, [(260, 220, -8), (180, 400, 6), (260, 580, -5), (1650, 300, 8)], 125, "#2E9A6A")
        text(p.cv, "COLLATERAL", 1500, 980, 64, "#B8FFE0", "#0A2A1E", font=FONT_B, ow=8)
    vignette(p.cv, 0.55)


def ilio_dodge(d):
    k = d % 6
    base = on_ground(dict(x=1500 - d * 6, face=1, turn=0.6, expr={"brow": -1, "mouth": 0.3}, legN=(-30, 30), legF=(26, 10)))
    if k < 3:
        base.update(lean=-24, neck=-14, armN=(-120, -60), armF=(-60, -90))
    else:
        base.update(lean=14, neck=6, armN=(-40, -120), armF=(20, -100))
    return on_ground(base)


def s_rafale(p, i):
    d = i
    orbit = ease(i / 71)
    cam = (1500 - i * 3, 700, 1.3, -10 + 20 * orbit)
    dx, dy = shake(i % 8, 0, 10, 8)
    cam = (cam[0] + dx, cam[1] + dy, cam[2], cam[3])
    cam_push(p, cam); bg_bar(p, d)
    il = ilio_dodge(d)
    actor(p, "lavande", il, i, sway_amp=9, seed=7, wind=4)
    sp = collateral_pose(d, x=il["x"] + 230, y_off=-90, rush=d)
    def st(q):
        cam_push(q, cam); draw_stand(q, sp, d); q.pop()
    p.pop()
    lay = layer_image(st)
    p.cv.drawImage(skia.Image.fromarray(np.ascontiguousarray(lay), colorType=skia.kRGBA_8888_ColorType), 0, 0, skia.SamplingOptions(),
                   skia.Paint(ImageFilter=skia.ImageFilters.Blur(18, 18), ColorFilter=skia.ColorFilters.Blend(C("#6CFFC8", 0.7), skia.BlendMode.kSrcIn)))
    put(p.cv, lay)
    # verres qui explosent
    rng = np.random.default_rng(d // 3)
    for _ in range(40):
        x = rng.uniform(900, 1500); y = rng.uniform(250, 600); L = rng.uniform(8, 30); a = rng.uniform(0, 6.28)
        p.cv.drawLine(x, y, x + math.cos(a) * L, y + math.sin(a) * L, skia.Paint(AntiAlias=True, Color=C("#DFF4FF", 0.8), StrokeWidth=3))
    speed_lines(p.cv, d, (FW / 2, FH / 2), alpha=0.35)
    text(p.cv, "ドガガガガ", 520, 200, 120, "#FFE070", "#2A1238", rot=-6)
    vignette(p.cv, 0.5)


def s_valve(p, i):
    d = i if 14 <= i <= 24 else i - i % 2
    cam = (600, 760, 1.6, 4)
    cam_push(p, cam); bg_bar(p, d)
    kick = ease(min(1, max(0, (d - 12) / 6)))
    il = on_ground(dict(x=640, face=-1, turn=0.6, lean=-20 + 10 * kick, neck=-10, expr={"brow": 0.4, "eye": 1.1, "mouth": 0.5},
                        armN=(-130, -40), armF=(-60, -60), legN=(-10 + 60 * kick, 10), legF=(20, 30)))
    actor(p, "lavande", il, i, sway_amp=8, seed=7, wind=6)
    if d in (18, 19, 20):
        fork(p, 495, 860, 0.8, d, 0)
    p.pop()
    if 16 <= i <= 22:
        text(p.cv, "ガッ", 700, 700, 120, "#FFFFFF", "#2A1238", rot=-8)
    if i > 24:
        subtitle(p.cv, "(Tch… il m'a eu ?)", inner=True)
    vignette(p.cv, 0.5)


ILIO_FROZEN = on_ground(dict(x=760, face=1, turn=0.6, lean=-14, neck=-8, expr={"brow": -0.6, "eye": 1.0, "mouth": 0.2},
                             armN=(-60, -70), armF=(-100, -40), legN=(-20, 26), legF=(24, 12)))


def s_gage(p, i):
    d = i - i % 2
    cam = (900, 600, 1.9, -6)
    cam_push(p, cam); bg_bar(p, d, lamp=0.7)
    actor(p, "lavande", ILIO_FROZEN, 0 if i > 16 else i, sway_amp=2 if i > 16 else 8, seed=7, wind=4)
    sp = collateral_pose(d, x=1010, y_off=-90)
    reach = ease(min(1, i / 14), "snap")
    sp.update(armN=(blend(-30, 70, reach), blend(-110, -10, reach)), lean=10)
    def st(q):
        cam_push(q, cam); draw_stand(q, sp, d); q.pop()
    lay = layer_image(st)
    p.pop()
    p.cv.drawImage(skia.Image.fromarray(np.ascontiguousarray(lay), colorType=skia.kRGBA_8888_ColorType), 0, 0, skia.SamplingOptions(),
                   skia.Paint(ImageFilter=skia.ImageFilters.Blur(18, 18), ColorFilter=skia.ColorFilters.Blend(C("#6CFFC8", 0.7), skia.BlendMode.kSrcIn)))
    put(p.cv, lay)
    if i >= 16:
        glow_ring(p.cv, FW / 2 + 150, 330, 160, "#B07CE8", 0.8 * min(1, (i - 16) / 8))
        text(p.cv, "ズン", 1500, 300, 150, "#E8D8FF", "#2A1238", rot=8)
    if 16 <= i <= 17:
        p.cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Color=C("#FFFFFF", 0.6)))
    vignette(p.cv, 0.55)


def s_perdu(p, i):
    d = i - i % 2
    ang = -18 + 36 * ease(i / 71)
    cam = (1100 + 200 * math.sin(math.radians(ang)), 640, 1.35, ang * 0.4)
    cam_push(p, cam); bg_bar(p, d, lamp=0.7)
    actor(p, "lavande", ILIO_FROZEN, 0, sway_amp=1.2, seed=7, wind=2)
    nx = 1500 - 260 * ease(min(1, i / 50))
    NP = on_ground(dict(x=nx, face=-1, turn=0.65, expr={"brow": -0.7, "mouth": talk(i, 30, 30) * 0.5}, **walk(d / 16, 0.6)))
    actor(p, "noir", NP, i, sway_amp=4, seed=3, wind=-2)
    p.pop()
    if i < 30:
        subtitle(p.cv, "(… 4…   3…)", inner=True)
    else:
        subtitle(p.cv, "Tu as perdu. Ne le prends pas mal.")
    vignette(p.cv, 0.55)


def s_gaz(p, i):
    d = i - i % 2
    cam = (495, 900, 3.4, 0)
    cam_push(p, cam); bg_bar(p, d)
    op = ease(min(1, i / 6), "snap")
    p.push((495, 915), 360 * op, 1.0)
    p.dot((0, 0), 38, "#C02020"); p.dot((0, 0), 30, "#E04040")
    for k in range(4):
        a = k * math.pi / 2
        p.ink([(math.cos(a) * 10, math.sin(a) * 10), (math.cos(a) * 34, math.sin(a) * 34)], 6, taper=(0, 0), n=1)
    p.pop(); p.pop()
    if i >= 4:
        rng = np.random.default_rng(d)
        for _ in range(60):
            a = rng.uniform(-0.6, 0.6); L = rng.uniform(80, 500); r0 = rng.uniform(40, 120)
            x0 = FW / 2 + 60; y0 = FH / 2 + 40
            p.cv.drawLine(x0 + math.cos(a) * r0, y0 + math.sin(a) * r0, x0 + math.cos(a) * (r0 + L), y0 + math.sin(a) * (r0 + L),
                          skia.Paint(AntiAlias=True, Color=C("#D8F0E0", 0.35), StrokeWidth=rng.uniform(2, 8)))
        text(p.cv, "シュウウウ", 1320, 300, 140, "#FFFFFF", "#204030", rot=-6)
        subtitle(p.cv, "(… 1.)", inner=True)
    vignette(p.cv, 0.5)


def s_yeux(p, i):
    dialog_bg(p.cv, False)
    m = talk(i, 4, 30) if i < 36 else talk(i, 40, 30)
    closeup(p, "lav", FW / 2, -620, 5.2, i + 7, mouth=m, tilt=4, sway=1.2 * math.sin(i * 0.3))
    vignette(p.cv, 0.45)
    subtitle(p.cv, "Ta flamme… elle est dans ton anneau, pas vrai ?" if i < 36 else "Rends un seul gage… et on saute tous les deux.")


def s_sueur(p, i):
    dialog_bg(p.cv, True)
    closeup(p, "noir", FW / 2 + 200, 40, 2.8 + 0.2 * ease(i / 59), i + 3, mouth=0, tilt=-7, sway=1.5 * math.sin(i * 0.25), sweat=True)
    vignette(p.cv, 0.5)
    subtitle(p.cv, "(La valve… dès le début… ce n'était pas une chute.)", inner=True)


def s_relache(p, i):
    d = i - i % 2
    cam = (1100, 640, 1.2, 0)
    cam_push(p, cam); bg_bar(p, d, lamp=1.0)
    t = ease(min(1, i / 20))
    il = blend(ILIO_FROZEN, on_ground(dict(x=760, face=1, turn=0.6, lean=0, expr={"brow": -0.7}, armN=(4, -12), armF=(-4, -14), legN=(-4, 4), legF=(10, 4))), t)
    actor(p, "lavande", il, i, sway_amp=3, seed=7)
    actor(p, "noir", on_ground(dict(x=1240, face=-1, turn=0.65, expr={"brow": -0.5}, armN=(4, -10), armF=(-6, -14), legN=(-4, 4), legF=(10, 4))), i, seed=3)
    p.pop()
    if i < 20:
        glow_ring(p.cv, FW / 2 - 150, 420, 120 * (1 - t), "#B07CE8", 0.8)
    if i > 24:
        subtitle(p.cv, "… Égalité, alors.")
    vignette(p.cv, 0.5)


def contract(p, x, y, rot, title):
    p.push((x, y), rot, 1.0)
    pap = [(-220, -300), (220, -300), (220, 300), (-220, 300)]
    p.fill(pap, "#E8DFC8", closed_smooth=False); p.ink(pap + [pap[0]], 3, taper=(0, 0), n=1)
    for k in range(10):
        p.ink([(-180, -200 + k * 34), (170 - (k * 37) % 90, -200 + k * 34)], 2.2, color="#6A5A50", taper=(0.1, 0.1), n=1)
    p.ink([(-60, 200), (-20, 150), (0, 230), (30, 150), (40, 200), (80, 210)], 5, color="#2A0A10", taper=(0.1, 0.4))   # « N. »
    p.dot((100, 222), 6, "#2A0A10")
    p.pop()
    return title


def s_contrats(p, i):
    z = 1.0 + 1.1 * ease(max(0, (i - 30) / 40))
    p.push((FW / 2, FH / 2), -4, z); p.push((-FW / 2, -FH / 2 - 250 * ease(max(0, (i - 30) / 40)) / z), 0, 1.0)
    p.fill([(-300, -300), (FW + 300, -300), (FW + 300, FH + 300), (-300, FH + 300)], "#120A0C", closed_smooth=False)
    for k in range(20):
        p.ink([(-300, k * 80 - 200), (FW + 300, k * 80 - 160)], 2, color="#1E1214", taper=(0, 0), n=1)
    contract(p, FW / 2 - 260, FH / 2 + 40, -6, "Matteo")
    slide = ease(min(1, i / 18), "out")
    contract(p, FW / 2 + 260 + 400 * (1 - slide), FH / 2 + 30, 5, "Agnese")
    p.pop(); p.pop()
    text(p.cv, "MATTEO AMETISTI", FW / 2 - 260, 160, 40, "#E8DFC8", "#120A0C", font=FONT_B, ow=4) if i < 30 else None
    text(p.cv, "AGNESE SABBATINI", FW / 2 + 260, 160, 40, "#E8DFC8", "#120A0C", font=FONT_B, ow=4) if 18 < i < 30 else None
    vignette(p.cv, 0.6)
    subtitle(p.cv, "Le contrat de mon frère." if i < 30 else "… Et celui de ma sœur. La même signature.")


def s_montre(p, i):
    cv = p.cv
    cv.clear(C("#07040A"))
    cam = (2000, 640, 1.8, 3)
    cam_push(p, cam)
    p.fill([(1700, 760), (2300, 760), (2300, 790), (1700, 790)], "#1A0C10", closed_smooth=False)
    man = on_ground(dict(x=2050, y=830, face=-1, turn=0.6, legN=(80, 80), legF=(78, 82), armN=(50, 60), armF=(30, 50), lean=6, expr={}))
    man["y"] = 790
    def sil(q):
        cam_push(q, cam); draw_character(q, man, H, "noir"); q.pop()
    p.pop()
    lay = layer_image(sil)
    lay[..., :3] = np.array([12, 8, 14], np.uint8)
    put(cv, lay)
    J = skeleton(man, H)
    q = (FW / 2 + (J["wN"][0] - 2000) * 1.8, FH / 2 + (J["wN"][1] - 640) * 1.8)
    tick = (i // 12) % 2
    p.dot(q, 26, "#E0B048"); p.dot(q, 20, "#F4E8C8")
    p.ink([q, (q[0] + 12 * (1 if tick else 0.4), q[1] - 12)], 3, taper=(0, 0), n=1)
    glow_ring(cv, q[0], q[1], 90, "#FFD070", 0.35)
    fade = ease(max(0, (i - 52) / 18))
    text(cv, "tic…" if tick == 0 else "tac…", q[0] - 260, q[1] - 120, 64, "#E8D8B8", "#07040A", font=FONT_I, ow=6)
    if fade > 0:
        cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Color=C("#000000", fade)))
    if i > 58:
        text(cv, "À suivre — Chapitre 2 : Les aiguilles", FW / 2, FH / 2 + 20, 56, "#FFFFFF", "#000000", font=FONT_I, ow=6)


SHOTS = [
    ("ruelle", 96, s_ruelle), ("horloge", 48, s_horloge), ("sel", 84, s_sel), ("affiche", 48, s_affiche), ("titre", 72, s_titre),
    ("piano", 96, s_piano), ("porte", 72, s_porte), ("briquet", 60, s_briquet),
    ("d1", 60, s_dialog("noir", "Il Velluto doit quatre millions à la Saline. La dette est à ton nom.", -6, FW / 2 + 160, True, 3)),
    ("d2", 60, s_dialog("lav", "Mon frère vous a déjà payés. De sa vie.", 6, FW / 2 - 160, False, 7)),
    ("d3", 60, s_dialog("noir", "Les dettes ne meurent pas avec les gens. Elles changent de nom.", -8, FW / 2 + 160, True, 3)),
    ("d4", 60, s_dialog("lav", "(Le collier de Matteo… Ne tremble pas.)", 8, FW / 2 - 160, False, 7, inner=True)),
    ("debout", 36, s_debout), ("stand", 60, s_stand), ("rafale", 72, s_rafale), ("valve", 36, s_valve), ("gage", 48, s_gage),
    ("perdu", 72, s_perdu), ("gaz", 36, s_gaz), ("yeux", 72, s_yeux), ("sueur", 60, s_sueur), ("relache", 60, s_relache),
    ("contrats", 72, s_contrats), ("montre", 84, s_montre),
]


def index():
    out, f0 = [], 0
    for name, n, fn in SHOTS:
        out.append((name, f0, n, fn)); f0 += n
    return out, f0


def render_frame(g):
    for name, f0, n, fn in index()[0]:
        if f0 <= g < f0 + n:
            p = new_frame()
            fn(p, g - f0)
            p.save(os.path.join(OUT, "frames", f"{g:05d}.png"))
            return g


# ------------------------------------------------------------------ son (synthese simple)
SR = 44100


def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def piano_note(freq, dur=1.2, vel=0.25):
    n = int(SR * dur); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * freq * k * t) / k ** 1.3 for k in range(1, 6))
    return s * env(n, 0.004, 0.6) * vel


def noise(dur, lp=0.0, amp=0.3, seed=0):
    n = int(SR * dur); x = np.random.default_rng(seed).normal(0, 1, n)
    if lp:
        a = lp; y = np.zeros(n)
        for i in range(1, n):
            y[i] = y[i - 1] + a * (x[i] - y[i - 1])
        x = y / (np.abs(y).max() + 1e-9)
    return x * amp


def bell(dur=3.0):
    n = int(SR * dur); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * a for f, a in ((110, 0.5), (220, 0.3), (283, 0.2), (440, 0.1))) * env(n, 0.002, 1.2) * 0.6


def thump(dur=0.5, f=70, amp=0.8):
    n = int(SR * dur); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t * (1 - t)) * env(n, 0.001, 0.12) * amp


def soundtrack(total, starts):
    mix = np.zeros(int(SR * total / 24) + SR)
    def add(frame, snd, gain=1.0):
        p0 = int(SR * frame / 24); e = min(len(mix), p0 + len(snd)); mix[p0:e] += snd[:e - p0] * gain
    rain_n = noise(16, 0.25, 0.08, 1)
    add(0, rain_n[:int(SR * (starts["titre"] / 24))])
    for k in range(0, 96, 8):
        add(k, thump(0.2, 90, 0.25))
    add(starts["horloge"] + 22, bell())
    add(starts["sel"] + 40, noise(3, 0.05, 0.25, 2) * env(int(SR * 3), 0.3, 1.5))
    add(starts["titre"], bell(4) * 0.5)
    melody = [261.6, 311.1, 392.0, 466.2, 392.0, 311.1, 293.7, 349.2, 415.3, 349.2]
    for k in range(40):
        add(starts["piano"] + k * 6, piano_note(melody[k % len(melody)] * (0.5 if k % 4 == 0 else 1), 1.4, 0.18))
        if starts["piano"] + k * 6 > starts["debout"]:
            break
    add(starts["porte"] + 2, noise(0.6, 0.1, 0.4, 4) * env(int(SR * 0.6), 0.01, 0.2))
    for k in range(0, 50, 14):
        add(starts["porte"] + 10 + k, thump(0.25, 60, 0.4))
    add(starts["briquet"] + 11, noise(0.1, 0.6, 0.5, 5)); add(starts["briquet"] + 31, noise(0.1, 0.6, 0.5, 6))
    add(starts["debout"], thump(0.4, 50, 0.9)); add(starts["debout"] + 4, noise(0.3, 0.2, 0.4, 7) * env(int(SR * 0.3), 0.005, 0.1))
    add(starts["stand"], noise(2.5, 0.03, 0.4, 8) * env(int(SR * 2.5), 0.6, 1.5))
    for k in range(0, 72, 3):
        add(starts["rafale"] + k, thump(0.2, 90 + (k * 7) % 40, 0.7))
        add(starts["rafale"] + k + 1, noise(0.08, 0.5, 0.3, k))
    add(starts["valve"] + 18, thump(0.3, 140, 0.7))
    add(starts["gage"] + 16, thump(1.2, 40, 1.0))
    add(starts["gaz"] + 4, noise(3.5, 0.4, 0.3, 9) * env(int(SR * 3.5), 0.05, 2.0))
    for k in range(0, 84, 12):
        add(starts["montre"] + k, noise(0.03, 0.9, 0.5, 20 + k))
    mix = np.tanh(mix[:int(SR * total / 24)] * 1.3)
    mix /= (np.abs(mix).max() + 1e-6) / 0.85
    return mix


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    idx, total = index()
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        for g in map(int, sys.argv[2:]):
            render_frame(g)
        sys.exit()
    with Pool(4) as pool:
        for g in pool.imap_unordered(render_frame, range(total), chunksize=4):
            if g % 100 == 0:
                print("image", g, "/", total, flush=True)
    starts = {name: f0 for name, f0, n, fn in idx}
    mix = soundtrack(total, starts)
    wav = os.path.join(OUT, "son.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
    mp4 = os.path.join(OUT, "valmorra_chapitre1.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(OUT, "frames", "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], check=True)
    print(mp4, total)
