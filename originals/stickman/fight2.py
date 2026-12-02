"""Combat 2 « L'Echo » (invente) - un combattant a mains nues (echarpe) contre un assassin aux deux dagues qui se teleporte.
L'indice : un petit nuage de poussiere apparait au sol 3 images avant chaque reapparition."""
import math, os, sys
import numpy as np
import skia
import stick as S
from stick import pose
from film import Actor, Shot, cam_keys, shake_cam, render_film

FW, FH = S.FW, S.FH
HERO, FOE = S.HERO, "#727272"
SCARF = "#8E1018"

STANCE = dict(t=12, aN1=70, aN2=70, aF1=40, aF2=95, lN1=34, lN2=44, lF1=-34, lF2=24, h=-4, sword=None)
DODGE = dict(t=-62, h=-30, aN1=-160, aN2=10, aF1=-120, aF2=20, lN1=40, lN2=80, lF1=-10, lF2=40, sword=None)
BACKKICK = dict(t=40, h=-10, aN1=40, aN2=60, aF1=-20, aF2=60, lN1=-110, lN2=0, lF1=20, lF2=30, sword=None)
BLOCK = dict(t=6, aN1=140, aN2=-100, aF1=60, aF2=90, lN1=30, lN2=40, lF1=-30, lF2=20, sword=None)
PUNCH = dict(t=22, aN1=92, aN2=0, aF1=-40, aF2=80, lN1=50, lN2=40, lF1=-45, lF2=10, sword=None)
SPINKICK = dict(t=-30, h=-10, aN1=-100, aN2=20, aF1=100, aF2=20, lN1=100, lN2=0, lF1=-10, lF2=30, sword=None)
KNEEL = dict(t=30, aN1=40, aN2=30, aF1=-10, aF2=40, lN1=90, lN2=95, lF1=-20, lF2=120, h=-20, sword=None)
DAG = dict(sword="N", dual=True, blen=48, sw=-150, sw2=-150)
CROUCH_A = dict(t=34, aN1=60, aN2=40, aF1=-60, aF2=40, lN1=70, lN2=110, lF1=-40, lF2=60, h=-10, **DAG)
SLASH_A = dict(t=30, aN1=120, aN2=-10, aF1=-90, aF2=10, lN1=60, lN2=60, lF1=-50, lF2=20, h=-8, sword="N", dual=True, blen=48, sw=0, sw2=-170)
HIT_A = dict(t=-40, h=-40, aN1=-150, aN2=-30, aF1=150, aF2=20, lN1=40, lN2=60, lF1=-20, lF2=30, **DAG)


def P(base, **k):
    d = dict(base); d.update(k); return pose(**d)


def walk(x, ph, face=1):
    d = S.run_cycle(ph, 0.45, lean=6); d.update(aN2=20, aF2=20)
    return pose(x=x, face=face, sword=None, **d)


def lying(x, face=1):
    return pose(x=x, face=face, rot=-88, t=0, y=S.ground_y(x) - 22, aN1=170, aN2=10, aF1=150, aF2=-20, lN1=10, lN2=20, lF1=-10, lF2=5,
                h=-10, sword=None)


def bg_dusk(cv, cam, d):
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, FH)], [S.C("#8E8E8E"), S.C("#D2D2D2")])))
    cx, cy, z, rot = cam
    cv.save(); cv.translate(FW / 2, FH / 2); cv.rotate(rot)
    sx = -(cx * 0.08) * z; sy = (-cy) * z * 0.25 + 60
    cv.drawCircle(sx + 260, sy - 40, 260, skia.Paint(AntiAlias=True, Color=S.C("#F4F4F4")))
    cv.drawCircle(sx + 260, sy - 40, 330, skia.Paint(AntiAlias=True, Color=S.C("#FFFFFF", 0.25)))
    cv.restore()
    cv.save(); S.cam_apply(cv, cam)
    R = 5200 / z
    S.CURVE[0], S.CURVE[1] = cx, R
    cv.drawCircle(cx, R, R, skia.Paint(AntiAlias=True, Color=S.C("#4E4E4E")))
    cv.restore()


def scarf(cv, actor, d, n=9):
    pts = []
    for k in range(n):
        J = S.skel(actor.pose(d - k * 1.3))
        base = J["neck"] + np.array([0, 6])
        wind = np.array([-1, 0]) * k * 16 + np.array([0, math.sin(d * 0.5 - k * 0.9) * 10 * k / n])
        pts.append(base + wind)
    pts = [tuple(p) for p in pts]
    for i in range(len(pts) - 1):
        w = 13 * (1 - i / n) + 3
        S._line(cv, [pts[i], pts[i + 1]], w, SCARF)


def smoke(cv, c, age, seed=0, col="#1A1A1A"):
    rng = np.random.default_rng(seed)
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(10, 26) * (1 + age * 0.15)
        x = c[0] + math.cos(a) * age * rng.uniform(4, 10); y = c[1] + math.sin(a) * age * rng.uniform(2, 6) - age * 3
        cv.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color=S.C(col, max(0, 0.8 - age / 12))))


def tell(cv, x, age):
    """l'indice : petit nuage de poussiere au sol a l'endroit de la future apparition"""
    g = (x, S.ground_y(x))
    S.dust(cv, g, age, 8, abs(int(x)), size=0.45, col="#9A9A9A", spread=0.5)


def spark(cv, c, d, r=70):
    rng = np.random.default_rng(d)
    for i in range(12):
        a = rng.uniform(0, 2 * math.pi); L = r * rng.uniform(0.5, 1.3)
        S._line(cv, [c, (c[0] + math.cos(a) * L, c[1] + math.sin(a) * L)], 4, "#FFFFFF")
    cv.drawCircle(c[0], c[1], r * 0.25, skia.Paint(AntiAlias=True, Color=S.C("#FFFFFF")))


def shots():
    L = []
    # A : face a face au soleil couchant
    hero_a = Actor([(0, P(STANCE, x=-330), "io"), (40, P(STANCE, x=-330, t=16), "io")], HERO, katana=False)
    ass_a = Actor([(0, P(CROUCH_A, x=330, face=-1), "io"), (40, P(CROUCH_A, x=330, face=-1, t=38), "io")], FOE)
    def fxa(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_a, d)
    def scrA(cv, d):
        S.speedlines_h(cv, d // 2, 0.25, "#FFFFFF", 24)
    L.append(Shot("A", 40, cam_keys([(0, (-40, -260, 0.62, -5), "io"), (40, (40, -240, 0.72, 2), "io")]), [hero_a, ass_a], fxa, scrA, bg=bg_dusk, ones=False))

    # B : les dagues qui tournent dans sa main
    ass_b = Actor([(0, P(CROUCH_A, x=330, face=-1, aN1=90, aN2=20, sw=0, sw2=-150), "io"), (24, P(CROUCH_A, x=330, face=-1, aN1=96, aN2=24, sw=-720, sw2=-150), "io")], FOE,
                  glint=lambda d: max(0, 1 - abs(d - 18) / 4))
    Jb = S.skel(ass_b.pose(0))
    L.append(Shot("B", 24, lambda d: (Jb["wN"][0] - 20, Jb["wN"][1] - 10, 4.2, 12), [ass_b], bg=bg_dusk))

    # C : les pieds du combattant glissent en garde
    hero_c = Actor([(0, P(STANCE, x=-330, lN1=10, lF1=-10), "io"), (10, P(STANCE, x=-330, lN1=50, lN2=60, lF1=-50, lF2=30), "out"), (20, P(STANCE, x=-330, lN1=50, lN2=60, lF1=-50, lF2=30), "io")], HERO, katana=False)
    def fxc(cv, d, layer):
        if layer == "over" and d >= 6:
            S.dust(cv, (-250, S.ground_y(-250)), d - 6, 8, 3, size=0.7); S.dust(cv, (-420, S.ground_y(-420)), d - 6, 8, 4, size=0.7)
    L.append(Shot("C", 20, lambda d: (-330, -50, 3.0, 8 - d * 0.3), [hero_c], fxc, bg=bg_dusk))

    # D : premiere teleportation - derriere lui ; il plie en arriere, puis coup de pied retourne
    hero_d = Actor([(0, P(STANCE, x=-330), "io"), (11, P(STANCE, x=-330), "in4"), (14, P(DODGE, x=-320), "out"), (19, P(DODGE, x=-320), "in4"),
                    (22, P(BACKKICK, x=-330), "out"), (36, P(STANCE, x=-330, face=-1), "io")], HERO, katana=False)
    ass_d = Actor([(0, P(CROUCH_A, x=330, face=-1), "io"), (13, P(SLASH_A, x=-560, face=1, aN1=-40), "hold"), (14, P(SLASH_A, x=-540, face=1, aN1=-20), "snap"),
                   (17, P(SLASH_A, x=-500, face=1), "out"), (21, P(SLASH_A, x=-500, face=1, aN1=140), "io"), (23, P(HIT_A, x=-620, face=1), "out"),
                   (36, P(CROUCH_A, x=-820, face=1), "out")], FOE, visible=lambda d: d < 4 or d >= 13)
    def fxd(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_d, d)
        if layer == "over":
            if 4 <= d < 14:
                smoke(cv, (330, -110), d - 4, 1); S.draw_stick(cv, ass_d.pose(3), FOE, max(0, 0.5 - (d - 4) * 0.08))
            if 10 <= d < 16:
                tell(cv, -560, d - 10)
            if 13 <= d <= 15:
                smoke(cv, (-560, -110), d - 13, 2, "#3A3A3A")
            if 22 <= d <= 25:
                spark(cv, (-470, -170), d, 90)
    camD = shake_cam(cam_keys([(0, (0, -220, 0.8, -3), "io"), (12, (-380, -200, 1.3, 4), "snap"), (19, (-420, -180, 1.45, -22), "out"),
                               (24, (-460, -190, 1.3, 6), "snap"), (36, (-520, -200, 1.0, 0), "io")]), [(22, 26, 10)])
    L.append(Shot("D", 36, camD, [hero_d, ass_d], fxd, bg=bg_dusk))

    # E : l'echange rapide - trois apparitions, trois parades, la camera change d'angle a chaque coup
    hx = -330
    spots = [(-90, -1), (-600, 1), (-120, -1)]
    hk = [(0, P(STANCE, x=hx, face=-1), "io")]
    ak = [(0, P(CROUCH_A, x=-820, face=1), "io")]
    for i, (sx, fc) in enumerate(spots):
        f0 = 4 + i * 16
        hk += [(f0 + 6, P(STANCE, x=hx, face=-fc), "snap"), (f0 + 8, P(BLOCK, x=hx, face=-fc), "out"), (f0 + 11, P(PUNCH, x=hx + 30 * (-fc), face=-fc), "snap"),
               (f0 + 15, P(STANCE, x=hx, face=-fc), "io")]
        ak += [(f0 + 5, P(CROUCH_A, x=sx, face=fc), "hold"), (f0 + 6, P(SLASH_A, x=sx + 40 * fc, face=fc, aN1=-30), "snap"), (f0 + 8, P(SLASH_A, x=sx + 60 * fc, face=fc), "out"),
               (f0 + 11, P(HIT_A, x=sx + 20 * fc, face=fc), "out"), (f0 + 14, P(CROUCH_A, x=sx - 60 * fc, face=fc), "out")]
    vis = lambda d: any(4 + i * 16 + 6 <= d <= 4 + i * 16 + 15 for i in range(3))
    hero_e = Actor(hk + [(60, P(STANCE, x=hx, face=1), "io")], HERO, katana=False)
    ass_e = Actor(ak + [(60, P(CROUCH_A, x=-120, face=-1), "io")], FOE, visible=vis)
    def fxe(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_e, d)
        if layer == "over":
            for i, (sx, fc) in enumerate(spots):
                f0 = 4 + i * 16
                if f0 + 3 <= d < f0 + 9:
                    tell(cv, sx, d - (f0 + 3))
                if f0 + 8 <= d <= f0 + 10:
                    spark(cv, (hx + 40 * (-fc) * -1 * -1 + (40 if fc < 0 else -40), -200), d, 80)
                if f0 + 15 <= d < f0 + 22:
                    smoke(cv, (sx - 60 * fc, -110), d - (f0 + 15), i)
    angles = [(-6, 1.5), (14, 1.25), (-16, 1.6)]
    ck = [(0, (hx, -200, 1.1, 0), "io")]
    for i, (r, z) in enumerate(angles):
        f0 = 4 + i * 16
        ck += [(f0 + 5, (hx + (spots[i][0] - hx) * 0.4, -200, z, r), "snap"), (f0 + 15, (hx + (spots[i][0] - hx) * 0.45, -190, z * 1.08, r * 0.6), "io")]
    camE = shake_cam(cam_keys(ck + [(60, (hx, -200, 1.0, 0), "io")]), [(4 + i * 16 + 8, 18, 6) for i in range(3)])
    L.append(Shot("E", 60, camE, [hero_e, ass_e], fxe, bg=bg_dusk))

    # F : la feinte - il est touche, glisse en arriere, a genoux
    hero_f = Actor([(0, P(STANCE, x=hx), "io"), (8, P(STANCE, x=hx), "in4"), (10, P(DODGE, x=hx - 40, t=-40), "out"), (22, P(DODGE, x=hx - 420, t=-20, y=None), "out"),
                    (30, P(KNEEL, x=hx - 470), "io"), (40, P(KNEEL, x=hx - 470, t=34), "io")], HERO, katana=False)
    ass_f = Actor([(0, P(CROUCH_A, x=-120, face=-1), "io"), (6, P(CROUCH_A, x=hx + 160, face=-1), "snap"), (9, P(SLASH_A, x=hx + 120, face=-1), "out"),
                   (20, P(SLASH_A, x=hx + 100, face=-1, aN1=150), "io"), (40, P(CROUCH_A, x=hx + 100, face=-1, sw=-900), "io")], FOE)
    def fxf(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_f, d)
            if d >= 12:
                for k in range(int(min(20, d - 10))):
                    x = hx - 40 - k * 22; cv.drawCircle(x, S.ground_y(x) - 2, 9, skia.Paint(AntiAlias=True, Color=S.C("#3A3A3A", 0.8)))
        if layer == "over":
            if 9 <= d <= 12:
                S.slash_line(cv, (hx - 120, -300), (hx + 80, -80), 12, "#FFFFFF")
            if d >= 10:
                S.blood(cv, (hx - 30, -170), d - 10, 16, 3, (-1, -0.6), 0.8)
            if 12 <= d <= 30:
                S.dust(cv, (S.skel(hero_f.pose(d))["fN"][0], 0), (d - 12) % 8, 6, d, size=0.6)
    camF = shake_cam(cam_keys([(0, (hx, -200, 1.3, 4), "io"), (9, (hx, -190, 1.5, -6), "snap"), (24, (hx - 300, -180, 1.0, 3), "out"), (40, (hx - 300, -180, 1.05, 0), "io")]), [(9, 20, 8)])
    L.append(Shot("F", 40, camF, [hero_f, ass_f], fxf, bg=bg_dusk))

    # G : il comprend - la camera passe de sa tete aux petits nuages restes au sol
    hero_g = Actor([(0, P(KNEEL, x=hx - 470, t=34), "io"), (36, P(KNEEL, x=hx - 470, t=20, h=10), "io")], HERO, katana=False)
    def fxg(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_g, d)
        if layer == "over":
            for x in (-90, -600, -120):
                if 8 <= d <= 26:
                    cv.drawCircle(x, S.ground_y(x) - 6, 24, skia.Paint(AntiAlias=True, Color=S.C("#9A9A9A", 0.7)))
                    cv.drawCircle(x, S.ground_y(x) - 6, 34 + (d % 6) * 4, skia.Paint(AntiAlias=True, Color=S.C("#FFFFFF", 0.6), Style=skia.Paint.kStroke_Style, StrokeWidth=4))
    camG = cam_keys([(0, (hx - 470, -230, 3.2, -6), "io"), (8, (-340, -40, 1.6, 4), "snap"), (26, (-340, -40, 1.7, 2), "io"), (28, (hx - 470, -230, 3.6, -4), "snap"), (36, (hx - 470, -230, 3.8, -3), "io")])
    def scrG(cv, d):
        if d >= 28:
            S.radial_lines(cv, (FW / 2, FH / 2 - 60), d, 0.55, "#FFFFFF")
    L.append(Shot("G", 36, camG, [hero_g], fxg, scrG, bg=bg_dusk))

    # H : dernier assaut - le nuage apparait, il frappe AVANT que l'assassin ne reapparaisse
    hx2 = hx - 470
    tx = hx2 - 170
    hero_h = Actor([(0, P(KNEEL, x=hx2, t=20), "io"), (8, P(STANCE, x=hx2, face=1), "out"), (13, P(STANCE, x=hx2, face=1), "in4"),
                    (17, P(SPINKICK, x=hx2 - 30, face=-1), "snap"), (26, P(SPINKICK, x=hx2 - 40, face=-1, t=-20), "io"), (44, P(STANCE, x=hx2 - 40, face=-1), "io")], HERO, katana=False)
    ass_h = Actor([(0, P(CROUCH_A, x=hx + 100, face=-1), "io"), (17, P(SLASH_A, x=tx, face=1, aN1=-30), "hold"), (18, P(HIT_A, x=tx - 60, face=1), "out"),
                   (30, P(HIT_A, x=tx - 900, face=1, y=-420, rot=80), "out"), (36, lying(tx - 1150, 1), "in"), (44, lying(tx - 1150, 1), "io")], FOE,
                  visible=lambda d: d < 5 or d >= 17)
    def fxh(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_h, d)
            if d >= 36:
                S.cracks(cv, (tx - 1150, S.ground_y(tx - 1150)), min(1, (d - 36) / 4), 5, 300)
        if layer == "over":
            if 5 <= d < 14:
                smoke(cv, (hx + 100, -110), d - 5, 4)
            if 11 <= d < 17:
                tell(cv, tx, d - 11)
            if 17 <= d <= 20:
                spark(cv, (tx + 20, -200), d, 160)
            if d >= 36:
                g = (tx - 1150, S.ground_y(tx - 1150)); S.dust(cv, g, d - 36, 18, 7, size=1.4); S.debris(cv, g, d - 36, 20, 7)
    camH = shake_cam(cam_keys([(0, (hx2, -220, 1.3, -4), "io"), (13, (hx2 - 80, -210, 1.6, 6), "io"), (17, (hx2 - 100, -210, 1.8, -10), "snap"),
                               (30, (tx - 600, -300, 0.7, 4), "out"), (44, (tx - 800, -220, 0.75, 0), "io")]), [(17, 40, 14), (36, 30, 10)])
    def postH(arr, d):
        if d in (17, 18):
            return S.invert(arr)
        if d in (19, 20):
            surf = skia.Surface(FW, FH); cv = surf.getCanvas(); cv.clear(S.C("#0B0B0B"))
            S.brush_band(cv, FH * 0.45, 200, d, "#FFFFFF")
            return np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
        return arr
    L.append(Shot("H", 44, camH, [hero_h, ass_h], fxh, post=postH, bg=bg_dusk))

    # I : il s'approche, la dague se plante au sol, il se detourne - l'echarpe dans le vent
    ax = tx - 1150
    hero_i = Actor([(f, walk(hx2 - 40 - f * 20, f / 14, -1), "lin") for f in range(0, 40, 2)] + [(40, P(STANCE, x=hx2 - 840, face=-1, aN1=10, aN2=10, aF1=-10, aF2=10, t=4), "io"),
                   (54, P(STANCE, x=hx2 - 840, face=1, aN1=10, aN2=10, aF1=-10, aF2=10, t=4), "io"), (72, P(STANCE, x=hx2 - 840, face=1, aN1=10, aN2=10, aF1=-10, aF2=10, t=4), "io")], HERO, katana=False)
    dead = Actor([(0, lying(ax, 1), "io")], FOE, katana=False)
    def fxi(cv, d, layer):
        if layer == "under":
            scarf(cv, hero_i, d)
        if layer == "over":
            y = -900 + min(1, d / 30) ** 2 * 880
            S._line(cv, [(ax + 200, y - 60), (ax + 200, y)], 5, "#DADADA"); S._line(cv, [(ax + 200, y - 80), (ax + 200, y - 60)], 7, "#111111")
    def scrI(cv, d):
        S.speedlines_h(cv, d // 2, 0.22, "#FFFFFF", 20)
        if d >= 60:
            cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Color=S.C("#0B0B0B", min(1, (d - 60) / 12))))
    camI = cam_keys([(0, (hx2 - 500, -220, 0.8, 0), "io"), (40, (hx2 - 1000, -220, 1.0, -2), "io"), (72, (hx2 - 1000, -260, 0.7, 2), "io")])
    L.append(Shot("I", 72, camI, [dead, hero_i], fxi, scrI, bg=bg_dusk, ones=False))
    return L


CUES = [("A", 0, "wind", 0.9), ("A", 20, "drum", 0.6), ("B", 0, "whoosh", 0.4), ("B", 12, "whoosh", 0.4), ("B", 18, "shing", 0.7)]
CUES += [("C", 4, "step", 0.8), ("C", 8, "step", 0.8), ("D", 4, "whoosh", 1.0), ("D", 13, "slash", 1.0), ("D", 22, "thud", 1.0)]
CUES += [("E", 4 + i * 16 + 6, "slash", 0.9) for i in range(3)] + [("E", 4 + i * 16 + 8, "clang", 0.8) for i in range(3)] + [("E", 4 + i * 16 + 11, "thud", 0.8) for i in range(3)]
CUES += [("E", f, "drum", 0.7) for f in range(0, 60, 8)]
CUES += [("F", 6, "whoosh", 0.8), ("F", 9, "slash", 1.2), ("F", 10, "splat", 0.6), ("F", 12, "rumble", 0.4)]
CUES += [("G", 0, "wind", 0.7), ("G", 28, "shing", 0.6)]
CUES += [("H", 5, "whoosh", 0.8), ("H", 13, "whoosh", 1.0), ("H", 17, "boom", 1.4), ("H", 36, "boom", 1.0)]
CUES += [("I", f, "step", 0.4) for f in range(0, 40, 6)] + [("I", 30, "click", 1.0), ("I", 40, "wind", 0.9)]

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out2")
    sh = shots()
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        os.makedirs(out, exist_ok=True)
        from PIL import Image
        tiles = []
        for name in sys.argv[2:]:
            nm, f = name.split(":")
            s = [x for x in sh if x.name == nm][0]
            tiles.append(Image.fromarray(s.render(int(f))).convert("RGB").resize((480, 270)))
        W = Image.new("RGB", (1920, 270 * ((len(tiles) + 3) // 4)))
        for i, t in enumerate(tiles):
            W.paste(t, ((i % 4) * 480, (i // 4) * 270))
        W.save(os.path.join(out, "test.png"))
        sys.exit()
    mp4, n = render_film(sh, out, "combat2_l_echo", CUES)
    print(mp4, n)
