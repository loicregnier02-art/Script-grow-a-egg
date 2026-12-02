"""Combat 1 « Le Duel des Cendres » - dans le style de la reference : un sabreur noir contre quatre gris, puis un geant."""
import math, os, sys
import numpy as np
import skia
import stick as S
from stick import pose
from film import Actor, Shot, cam_keys, shake_cam, render_film

FW, FH = S.FW, S.FH
HERO, FOE, FAR = S.HERO, S.FOE, S.FOE_FAR
GIANT = "#6A6A6A"

STAND = dict(t=4, aN1=20, aN2=10, sw=-30, aF1=-12, aF2=14, lN1=8, lN2=4, lF1=-8, lF2=4)
GUARD = dict(t=14, aN1=55, aN2=55, sw=35, aF1=65, aF2=45, lN1=32, lN2=42, lF1=-30, lF2=22, h=-4)
CROUCH = dict(t=42, aN1=-60, aN2=12, sw=0, aF1=30, aF2=40, lN1=75, lN2=115, lF1=-45, lF2=70, h=-14)
DASHEND = dict(t=30, aN1=-125, aN2=-5, sw=0, aF1=70, aF2=30, lN1=60, lN2=80, lF1=-60, lF2=30, h=-10)
DUCK = dict(t=55, aN1=-40, aN2=10, sw=-10, aF1=20, aF2=40, lN1=85, lN2=125, lF1=-35, lF2=90, h=-20)
UPPER = dict(t=-12, aN1=175, aN2=0, sw=0, aF1=-40, aF2=20, lN1=30, lN2=20, lF1=-40, lF2=30, h=8)
SPIN = dict(t=10, aN1=92, aN2=0, sw=0, aF1=-80, aF2=10, lN1=40, lN2=50, lF1=-40, lF2=50)
KNEEL = dict(t=18, aN1=-35, aN2=10, sw=0, aF1=20, aF2=30, lN1=90, lN2=95, lF1=-20, lF2=120, h=-10)
PUNCH = dict(t=18, aN1=92, aN2=0, aF1=-30, aF2=60, lN1=40, lN2=20, lF1=-40, lF2=10, h=-6)
HIT = dict(t=-35, h=-35, aN1=-150, aN2=-30, aF1=150, aF2=20, lN1=40, lN2=60, lF1=-20, lF2=30)


def P(base, **k):
    d = dict(base); d.update(k); return pose(**d)


def run(x, ph, face=1, amp=1.0, **k):
    d = S.run_cycle(ph, amp); d.update(k)
    return pose(x=x, face=face, sword=None, **d)


def lying(x, face=1, y=None):
    return pose(x=x, face=face, rot=-88, t=0, y=S.ground_y(x) - 22 if y is None else y, aN1=170, aN2=10, aF1=150, aF2=-20,
                lN1=10, lN2=20, lF1=-10, lF2=5, sword=None, h=-10)


def sheath(cv, J, d):
    a = J["pel"] + np.array([6, 6])
    v = S.vec(-112, 1)
    S._line(cv, [a - v * 8, a + v * 105], 11, "#111111")


# ------------------------------------------------------------------ PLANS
def shots():
    L = []
    # A : degainer (tres gros plan sur la hanche)
    hero_a = Actor([(0, P(STAND, x=0, aN1=-15, aN2=118, sw=-150), "hold"), (14, P(STAND, x=0, aN1=-15, aN2=118, sw=-150), "in4"),
                    (22, P(STAND, x=0, aN1=105, aN2=0, sw=0, t=8), "out"), (40, P(STAND, x=0, aN1=112, aN2=-6, sw=2, t=8), "io")],
                   glint=lambda d: max(0, 1 - abs(d - 30) / 5))
    def fxa(cv, d, layer):
        if layer == "over" and d < 22:
            sheath(cv, S.skel(hero_a.pose(d)), d)
    camA = cam_keys([(0, (-10, -95, 4.6, 24), "io"), (14, (0, -100, 4.8, 22), "out"), (24, (50, -130, 3.4, 10), "io"), (40, (60, -132, 3.2, 8), "io")])
    L.append(Shot("A", 40, camA, [hero_a], fxa))

    # B : tete, le vent, il leve les yeux
    hero_b = Actor([(0, P(GUARD, x=0, h=14), "io"), (24, P(GUARD, x=0, h=-10), "io")])
    def scrB(cv, d):
        S.speedlines_h(cv, d, 0.35, "#FFFFFF", 30)
    L.append(Shot("B", 24, lambda d: (12 + d * 0.3, -205, 6.0 + d * 0.02, -8), [hero_b], fx_screen=scrB, ones=False))

    # C : plan large, les quatre arrivent en courant
    foes = []
    for k in range(4):
        x0 = 2100 + k * 170
        foes.append(Actor([(f, run(x0 - f * 13, (f + k * 5) / 14, -1, 1.0), "lin") for f in range(0, 49, 2)], FAR if k % 2 else FOE, katana=False))
    hero_c = Actor([(0, P(GUARD, x=0), "io"), (48, P(GUARD, x=0, t=18), "io")])
    L.append(Shot("C", 48, cam_keys([(0, (700, -260, 0.5, -9), "io"), (48, (760, -240, 0.56, -3), "io")]), [hero_c] + foes))

    # D : l'eclair - anticipation, ruee, coupe, le premier tombe
    hero_d = Actor([(0, P(GUARD, x=0), "io"), (8, P(CROUCH, x=-20), "hold"), (9, P(CROUCH, x=60), "snap"), (12, P(DASHEND, x=1280), "out"),
                    (34, P(DASHEND, x=1300, t=26), "io")])
    f1 = Actor([(0, run(1520, 0.1, -1), "lin")] + [(f, run(1520 - f * 14, f / 14 + 0.1, -1), "lin") for f in range(2, 21, 2)] +
               [(21, run(1230, 0.75, -1), "lin"), (23, P(HIT, x=1220, face=-1, sword=None), "out"), (32, lying(1150, -1), "in")], FOE, katana=False)
    rest = [Actor([(f, run(2300 + k * 160 - f * 9, (f + 3 * k) / 14, -1), "lin") for f in range(0, 35, 2)], FAR, katana=False) for k in range(3)]
    def fxd(cv, d, layer):
        if layer == "over" and 11 <= d <= 16:
            a = (300, -150); b = (1700, -90)
            S.slash_line(cv, a, b, 14 * (1 - (d - 11) / 6), "#FFFFFF")
        if layer == "over" and d >= 22:
            S.blood(cv, (1200, -110), d - 22, 30, 3, (-1, -0.6))
        if layer == "under" and d >= 30:
            S.blood_pool(cv, (1160, S.ground_y(1160) - 2), 60)
    camD = shake_cam(cam_keys([(0, (200, -160, 1.0, -5), "io"), (8, (240, -150, 1.05, -6), "snap"), (13, (1180, -150, 1.0, 3), "io"), (34, (1210, -150, 1.12, 2), "io")]), [(12, 22, 8)])
    def postD(arr, d):
        if d in (11, 12):
            arr[..., :3] = (arr[..., :3] * 0.3 + 178).astype(np.uint8)
        return arr
    L.append(Shot("D", 34, camD, [hero_d, f1] + rest, fxd, post=postD))

    # E : le coup de poing, l'esquive, l'uppercut au sabre
    hero_e = Actor([(0, P(DASHEND, x=1300, face=1, t=20), "io"), (5, P(GUARD, x=1300), "out"), (8, P(DUCK, x=1300), "hold"),
                    (13, P(DUCK, x=1300), "in4"), (15, P(UPPER, x=1340), "out"), (32, P(UPPER, x=1350, aN1=168), "io")])
    f2 = Actor([(0, run(1640, 0.2, -1), "lin"), (6, P(PUNCH, x=1480, face=-1, aN1=40, sword=None), "in4"), (9, P(PUNCH, x=1440, face=-1, sword=None), "out"),
                (14, P(PUNCH, x=1430, face=-1, sword=None, aN1=80), "io"), (15, P(HIT, x=1420, face=-1, sword=None), "out"),
                (32, P(HIT, x=1440, face=-1, sword=None, y=-640, rot=-50), "out")], FOE, katana=False)
    def fxe(cv, d, layer):
        if layer == "over" and d >= 15:
            S.blood(cv, (1420, -180 - (d - 15) * 20), d - 15, 22, 5, (0.2, -1))
    camE = shake_cam(cam_keys([(0, (1360, -140, 1.9, 10), "io"), (14, (1380, -130, 2.1, 8), "out"), (18, (1400, -260, 1.6, -4), "out"), (32, (1420, -420, 1.3, -8), "io")]), [(15, 18, 8)])
    L.append(Shot("E", 32, camE, [hero_e, f2], fxe))

    # F : le saut, la vrille, le coup vers le sol, l'impact
    hero_f = Actor([(0, P(UPPER, x=1350, aN1=168), "io"), (3, P(CROUCH, x=1350, aN1=150, aN2=0, sw=0), "out"),
                    (14, P(SPIN, x=1430, y=-620, rot=-360, aN1=170), "out"), (17, P(SPIN, x=1440, y=-640, rot=-380, aN1=175), "in4"),
                    (20, P(SPIN, x=1450, y=-610, rot=-400, aN1=30, t=50), "out"), (34, P(KNEEL, x=1460), "in"), (46, P(KNEEL, x=1460, t=14), "io")])
    f2b = Actor([(0, P(HIT, x=1440, face=-1, sword=None, y=-640, rot=-50), "io"), (18, P(HIT, x=1460, face=-1, sword=None, y=-660, rot=-70), "in4"),
                 (24, lying(1560, -1), "out"), (46, lying(1560, -1), "io")], FOE, katana=False)
    def fxf(cv, d, layer):
        g = (1560, S.ground_y(1560))
        if layer == "under" and d >= 24:
            S.cracks(cv, g, min(1, (d - 24) / 4), 4, 320)
        if layer == "over" and d >= 24:
            S.dust(cv, g, d - 24, 18, 2, size=1.3); S.debris(cv, g, d - 24, 22, 2); S.shockwave(cv, g, d - 24)
        if layer == "over" and 18 <= d <= 22:
            S.slash_line(cv, (1300, -800), (1700, -400), 10, "#FFFFFF")
    camF = shake_cam(cam_keys([(0, (1400, -420, 1.25, -8), "io"), (16, (1440, -600, 1.0, -14), "io"), (24, (1500, -260, 0.9, 4), "out"), (46, (1500, -200, 0.95, 2), "io")]), [(24, 40, 14)])
    def postF(arr, d):
        if d in (24, 25):
            return S.invert(arr)
        return arr
    L.append(Shot("F", 46, camF, [hero_f, f2b], fxf, post=postF))

    # G : encercle - deux attaquent ensemble, rotation complete au sabre
    hero_g = Actor([(0, P(KNEEL, x=1460, t=14), "io"), (10, P(GUARD, x=1460), "io"), (21, P(SPIN, x=1460, rot=0, aN1=-80), "in4"),
                    (31, P(SPIN, x=1460, rot=-360, aN1=-80), "lin"), (36, P(SPIN, x=1460, rot=-360, aN1=100, t=24), "out"), (60, P(GUARD, x=1460), "io")])
    f3 = Actor([(f, run(1000 + f * 13, f / 14, 1), "lin") for f in range(0, 19, 2)] + [(20, P(PUNCH, x=1270, face=1, sword=None), "out"),
               (27, P(HIT, x=1240, face=1, sword=None), "out"), (40, P(HIT, x=900, face=1, sword=None, y=-300, rot=60), "out"), (52, lying(780, 1), "in"), (60, lying(780, 1), "io")], FAR, katana=False)
    f4 = Actor([(f, run(1950 - f * 13, f / 14 + 0.5, -1), "lin") for f in range(0, 19, 2)] + [(20, P(PUNCH, x=1650, face=-1, sword=None), "out"),
               (27, P(HIT, x=1680, face=-1, sword=None), "out"), (40, P(HIT, x=2040, face=-1, sword=None, y=-320, rot=-60), "out"), (52, lying(2140, -1), "in"), (60, lying(2140, -1), "io")], FOE, katana=False)
    def fxg(cv, d, layer):
        if layer == "over" and 27 <= d <= 31:
            cv.drawOval(skia.Rect(1460 - 340, -260, 1460 + 340, -30), skia.Paint(AntiAlias=True, Color=S.C("#FFFFFF", 0.85), Style=skia.Paint.kStroke_Style, StrokeWidth=26))
        if layer == "over" and d >= 27:
            S.blood(cv, (1250, -150), d - 27, 20, 8, (-1, -0.5)); S.blood(cv, (1670, -150), d - 27, 20, 9, (1, -0.5))
        if layer == "over" and d >= 52:
            S.dust(cv, (780, 0), d - 52, 8, 3, size=0.8); S.dust(cv, (2140, S.ground_y(2140)), d - 52, 8, 4, size=0.8)
    camG = shake_cam(cam_keys([(0, (1460, -200, 1.1, -10), "io"), (20, (1460, -170, 1.3, 6), "io"), (31, (1460, -160, 1.45, -14), "out"), (60, (1460, -200, 0.8, 0), "io")]), [(27, 26, 12)])
    def postG(arr, d):
        if d == 28:
            return S.invert(arr)
        if d in (29, 30):
            surf = skia.Surface(FW, FH); cv = surf.getCanvas(); cv.clear(S.C("#0B0B0B"))
            S.brush_band(cv, FH * 0.42, 140, d, "#FFFFFF"); S.brush_band(cv, FH * 0.62, 90, d + 3, "#FFFFFF")
            return np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
        return arr
    L.append(Shot("G", 60, camG, [hero_g, f3, f4], fxg, post=postG))

    # H : le calme - il secoue la lame, les corps autour
    hero_h = Actor([(0, P(GUARD, x=1460), "io"), (18, P(STAND, x=1460, aN1=60, aN2=-10, sw=-40), "in4"), (22, P(STAND, x=1460, aN1=-20, aN2=0, sw=0), "out"),
                    (48, P(STAND, x=1460, aN1=-22, aN2=0, sw=0), "io")])
    deads = [Actor([(0, lying(x, fc), "io")], FOE, katana=False) for x, fc in ((780, 1), (2140, -1), (1150, -1))]
    def fxh(cv, d, layer):
        if layer == "under":
            for x in (780, 2140, 1150):
                S.blood_pool(cv, (x, S.ground_y(x) - 2), 55)
            if d >= 22:
                for k in range(12):
                    x = 1500 + k * 22; cv.drawCircle(x, S.ground_y(x) - 2 - (k % 3), 5 - k * 0.2, skia.Paint(AntiAlias=True, Color=S.C(S.BLOOD)))
    def scrH(cv, d):
        S.speedlines_h(cv, d // 3, 0.18, "#FFFFFF", 18)
    L.append(Shot("H", 48, cam_keys([(0, (1460, -170, 0.7, 2), "io"), (48, (1460, -170, 1.05, -2), "io")]), deads + [hero_h], fxh, scrH, ones=False))

    # I : le geant - le sol tremble, les jambes entrent au premier plan
    gw = lambda f: dict(S.run_cycle(f / 40, 0.55, lean=6), aN1=10 + 15 * math.sin(f / 40 * 2 * math.pi), aN2=20, aF1=-10, aF2=20)
    giant_i = Actor([(f, pose(x=2700 - f * 9, face=-1, s=4.4, sword=None, **gw(f)), "lin") for f in range(0, 51, 2)], GIANT, katana=False, ghost=False)
    hero_i = Actor([(0, P(STAND, x=1460, aN1=-22, aN2=0, sw=0), "io"), (20, P(GUARD, x=1460, face=1, h=-30), "out"), (50, P(GUARD, x=1440, h=-35), "io")])
    def fxi(cv, d, layer):
        for f0, x in ((12, 2560), (32, 2380)):
            if layer == "over" and d >= f0:
                S.dust(cv, (x, S.ground_y(x)), d - f0, 12, f0, size=1.6, col="#AFAFAF")
    camI = shake_cam(cam_keys([(0, (1700, -380, 0.62, -7), "io"), (50, (1800, -620, 0.5, -3), "io")]), [(12, 22, 12), (32, 26, 12)])
    L.append(Shot("I", 50, camI, [hero_i, giant_i], fxi, ones=False))

    # J : le poing du geant, l'esquive en arriere, le cratere
    gp = dict(face=-1, s=4.4, sword=None, lN1=30, lN2=30, lF1=-30, lF2=20)
    giant_j = Actor([(0, pose(x=2250, t=6, aN1=170, aN2=40, aF1=-20, aF2=20, **gp), "io"), (12, pose(x=2250, t=10, aN1=175, aN2=60, **gp), "in4"),
                     (17, pose(x=2200, t=55, aN1=60, aN2=-10, aF1=-40, aF2=30, **gp), "out"), (44, pose(x=2200, t=58, aN1=58, aN2=-12, **gp), "io")], GIANT, katana=False, ghost=False)
    hero_j = Actor([(0, P(GUARD, x=1440), "io"), (12, P(CROUCH, x=1440), "in4"), (16, P(SPIN, x=1150, y=-260, rot=40, aN1=-60), "out"),
                    (24, P(KNEEL, x=1000), "in"), (44, P(GUARD, x=1000), "io")])
    def fxj(cv, d, layer):
        J = S.skel(giant_j.pose(17)); g = (J["wN"][0], S.ground_y(J["wN"][0]))
        if layer == "under" and d >= 17:
            S.cracks(cv, g, min(1, (d - 17) / 4), 9, 600)
        if layer == "over" and d >= 17:
            S.dust(cv, g, d - 17, 24, 6, size=2.2); S.debris(cv, g, d - 17, 30, 6, size=1.6); S.shockwave(cv, g, d - 17, R=120)
    camJ = shake_cam(cam_keys([(0, (1700, -500, 0.5, -4), "io"), (17, (1600, -300, 0.62, 3), "out"), (44, (1550, -320, 0.6, 0), "io")]), [(17, 50, 18)])
    def postJ(arr, d):
        if d == 17:
            return S.invert(arr)
        return arr
    L.append(Shot("J", 44, camJ, [giant_j, hero_j], fxj, post=postJ))

    # K : il court sur le bras du geant
    Jg = S.skel(giant_j.pose(44))
    A = Jg["wN"]; B = Jg["sh"]
    def onarm(t, ph):
        p = A + (B - A) * t
        d = S.run_cycle(ph, 1.1, lean=26); d["sword"] = "N"; d["aN1"] = -70; d["aN2"] = 10; d["sw"] = 0
        return pose(x=p[0], y=p[1] - 108, face=-1, **d)
    hero_k = Actor([(f, onarm(f / 36 * 0.92, f / 10), "lin") for f in range(0, 37)])
    giant_k = Actor([(0, giant_j.pose(44), "io")], GIANT, katana=False, ghost=False)
    ang = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
    camK = lambda d: (A[0] + (B[0] - A[0]) * d / 36 * 0.92, A[1] + (B[1] - A[1]) * d / 36 * 0.92 - 120, 1.15, -(ang + 180) * 0.35)
    def scrK(cv, d):
        S.speedlines_h(cv, d, 0.3, "#FFFFFF", 30)
    L.append(Shot("K", 36, camK, [giant_k, hero_k], fx_screen=scrK))

    # L : le saut et la coupe - grand trait, flash, image noire au pinceau, rouge
    Hh = Jg["head"]
    hero_l = Actor([(0, onarm(0.92, 3.6), "io"), (8, P(SPIN, x=Hh[0] - 60, y=Hh[1] - 260, face=-1, rot=-200, aN1=170), "out"),
                    (12, P(DASHEND, x=Hh[0] - 420, y=Hh[1] - 120, face=-1), "out"), (34, P(DASHEND, x=Hh[0] - 520, y=Hh[1] + 60, face=-1), "in")])
    def scrL(cv, d):
        if 9 <= d <= 15:
            k = (d - 8) / 7
            S.slash_line(cv, (FW * 1.05, FH * 0.2), (FW * (1.05 - 1.15 * k), FH * (0.2 + 0.6 * k)), 20, "#FFFFFF")
    def postL(arr, d):
        if d in (15, 16):
            arr[..., :3] = 245
        if 17 <= d <= 22:
            surf = skia.Surface(FW, FH); cv = surf.getCanvas(); cv.clear(S.C("#0B0B0B"))
            S.brush_band(cv, FH * 0.5, 200, d, "#FFFFFF")
            return np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
        if 23 <= d <= 26:
            surf = skia.Surface(FW, FH); cv = surf.getCanvas(); cv.clear(S.C("#0B0B0B"))
            S.brush_band(cv, FH * 0.5, 260, d, S.BLOOD)
            return np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
        return arr
    camL = cam_keys([(0, (Hh[0] - 100, Hh[1] - 120, 0.9, -10), "io"), (12, (Hh[0] - 300, Hh[1] - 120, 0.8, 6), "out"), (34, (Hh[0] - 300, Hh[1] - 80, 0.75, 2), "io")])
    L.append(Shot("L", 34, camL, [giant_k, hero_l], fx_screen=scrL, post=postL))

    # M : le geant s'effondre, la vague de poussiere, il rengaine
    gpose = giant_j.pose(44)
    giant_m = Actor([(0, dict(gpose, y=S.skel(gpose)["pel"][1]), "io"), (10, dict(gpose, y=S.skel(gpose)["pel"][1]), "in"),
                     (44, dict(gpose, y=S.skel(gpose)["pel"][1] + 260, rot=-80, t=40), "in")], GIANT, katana=False, ghost=False)
    hx = Hh[0] - 520
    hero_m = Actor([(0, P(DASHEND, x=hx, face=-1), "io"), (16, P(GUARD, x=hx, face=-1), "io"), (50, P(STAND, x=hx, face=-1, aN1=-10, aN2=118, sw=-150), "in4"),
                    (56, P(STAND, x=hx, face=-1, aN1=-10, aN2=118, sw=-150), "io"), (84, P(STAND, x=hx, face=-1, aN1=-10, aN2=118, sw=-150), "io")])
    def fxm(cv, d, layer):
        if layer == "over" and d < 56:
            J = S.skel(hero_m.pose(d)); a = J["pel"] + np.array([-6, 6]); v = S.vec(-112, -1)
            S._line(cv, [a - v * 8, a + v * 105], 11, "#111111")
        if layer == "over" and d >= 44:
            S.dust(cv, (2000, S.ground_y(2000)), d - 44, 40, 11, size=3.0, spread=2.0, col="#B5B5B5")
            S.debris(cv, (2000, 0), d - 44, 30, 11, size=2)
    camM = shake_cam(cam_keys([(0, (1600, -500, 0.42, -6), "io"), (44, (1600, -400, 0.45, 3), "io"), (84, (hx + 100, -160, 1.0, 0), "io")]), [(44, 40, 20)])
    def scrM(cv, d):
        if d >= 74:
            cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Color=S.C("#0B0B0B", min(1, (d - 74) / 8))))
    L.append(Shot("M", 84, camM, [giant_m, hero_m], fxm, scrM))
    return L


CUES = [("A", 0, "wind", 0.5), ("A", 16, "shing", 1.0), ("B", 0, "wind", 0.6), ("C", 0, "rumble", 0.3)]
CUES += [("C", f, "step", 0.5) for f in range(0, 48, 4)] + [("C", f, "drum", 0.8) for f in range(0, 48, 12)]
CUES += [("D", 8, "whoosh", 1.0), ("D", 11, "slash", 1.2), ("D", 22, "splat", 0.8), ("D", 30, "thud", 0.7)]
CUES += [("E", 6, "whoosh", 0.8), ("E", 14, "slash", 1.1), ("E", 15, "thud", 0.6), ("E", 15, "splat", 0.6)]
CUES += [("F", 3, "whoosh", 0.9), ("F", 10, "whoosh", 0.7), ("F", 18, "slash", 1.0), ("F", 24, "boom", 1.2)]
CUES += [("G", f, "step", 0.5) for f in range(0, 20, 4)] + [("G", 21, "whoosh", 1.0), ("G", 27, "clang", 0.6), ("G", 27, "slash", 1.2), ("G", 28, "boom", 0.8), ("G", 52, "thud", 0.6)]
CUES += [("H", 0, "wind", 0.8), ("H", 20, "whoosh", 0.4), ("I", 0, "rumble", 1.0), ("I", 12, "boom", 0.8), ("I", 32, "boom", 0.9)]
CUES += [("J", 12, "whoosh", 1.0), ("J", 17, "boom", 1.4), ("J", 17, "rumble", 0.8)]
CUES += [("K", f, "step", 0.5) for f in range(0, 36, 5)] + [("L", 6, "whoosh", 1.0), ("L", 9, "slash", 1.4), ("L", 23, "splat", 0.6)]
CUES += [("M", 10, "rumble", 0.8), ("M", 44, "boom", 1.5), ("M", 56, "click", 1.2), ("M", 58, "wind", 0.5)]

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out1")
    sh = shots()
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        os.makedirs(out, exist_ok=True)
        tiles = []
        for name in sys.argv[2:]:
            nm, f = name.split(":")
            s = [x for x in sh if x.name == nm][0]
            arr = s.render(int(f))
            from PIL import Image
            tiles.append(Image.fromarray(arr).convert("RGB").resize((480, 270)))
        from PIL import Image
        W = Image.new("RGB", (1920, 270 * ((len(tiles) + 3) // 4)))
        for i, t in enumerate(tiles):
            W.paste(t, ((i % 4) * 480, (i // 4) * 270))
        W.save(os.path.join(out, "test.png"))
        sys.exit()
    mp4, n = render_film(sh, out, "combat1_duel_des_cendres", CUES)
    print(mp4, n)
