"""ENZO BELLACQUA - illustration 2D style gekiga / mode (personnage original). Dessin trait par trait."""
import math, sys
import numpy as np
from pen import Pen, smooth
from enzo_pose import J

COL = dict(skin="#F2C8A2", skin_sh="#C98A6E", lip="#B5585E",
           jacket="#17A07A", jacket_sh="#0B6B51", jacket_hi="#5FD3AE",
           gold="#F4CF52", gold_sh="#B0801C",
           pants="#F0E6CC", pants_sh="#C4B08A",
           hair="#1D4A55", hair_sh="#0B2730", hair_hi="#5CB7B4",
           shoe="#5A2C1E", shoe_sh="#2E140C", belt="#2B1E36", eye="#F7F3EA", iris="#2C8F7A")


def V(p): return np.array(p, float)


def side(A, B, prof, sgn):
    A, B = V(A), V(B)
    u = (B - A) / np.linalg.norm(B - A)
    n = np.array([-u[1], u[0]]) * sgn
    L = np.linalg.norm(B - A)
    return [tuple(A + u * L * t + n * w) for t, w in prof]


def limb(p, A, B, profL, profR, color, shade, sh_side=-1, sh_frac=0.42, lw=3.2, black_frac=0.0, inner_lines=()):
    """membre galbe : profils differents des deux cotes (muscles), ombre du cote oppose a la lumiere."""
    L = side(A, B, profL, +1)
    R = side(A, B, profR, -1)
    p.fill(L + R[::-1], color)
    # ombre : bande le long du contour ombre, largeur variable (suit le volume)
    S = R if sh_side < 0 else L
    prof = profR if sh_side < 0 else profL
    inner = side(A, B, [(t, w * (1 - sh_frac * (0.8 + 0.4 * math.sin(t * 3.1)))) for t, w in prof], -sh_side)
    p.shadow(S + inner[::-1], shade)
    if black_frac:
        inner2 = side(A, B, [(t, w * (1 - black_frac)) for t, w in prof], -sh_side)
        p.black(S[1:-1] + inner2[1:-1][::-1])
    p.ink(L, lw * 0.85, taper=(0.08, 0.08))
    p.ink(R, lw * 1.15, taper=(0.08, 0.08))
    for ln in inner_lines:
        p.ink(ln[0], ln[1] if len(ln) > 1 else 1.6)
    return L, R


def blade(spine, w0, w1=0.0):
    """meche / pan : lame effilee le long d'une colonne lissee"""
    P = smooth(spine, n=8)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.linspace(0, 1, len(P))
    w = (w0 * (1 - t) ** 0.9 + w1 * t)[:, None]
    w[0] *= 0.7
    return [tuple(q) for q in P + n * w] + [tuple(q) for q in (P - n * w)[::-1]]


def hand(p, wrist, ang, size, spread=14, curl=(0, 0, 0, 0), thumb_ang=-55, mirror=1, color="skin", shade="skin_sh"):
    """main ouverte, doigts ecartes (style pose JoJo). repere : x = vers les doigts."""
    p.push(wrist, ang, size / 100.0)
    m = mirror
    palm = [(0, -18 * m), (16, -24 * m), (52, -26 * m), (60, -12 * m), (62, 6 * m), (58, 22 * m), (30, 26 * m), (6, 18 * m)]
    p.fill(palm, COL[color])
    p.shadow([(30, 10 * m), (58, 14 * m), (58, 22 * m), (30, 26 * m), (8, 18 * m)], COL[shade])
    p.ink(palm[:4], 2.4, taper=(0.1, 0.1)); p.ink(palm[4:] + [palm[0]], 2.8, taper=(0.1, 0.1))
    fingers = [(-22 * m, 40, 1.0), (-8 * m, 47, 1.1), (6 * m, 44, 1.05), (19 * m, 34, 0.9)]
    for i, (oy, ln, th) in enumerate(fingers):
        a0 = (i - 1.5) * spread * m
        base = V((58, oy * 0.85))
        segs = [ln * 0.45, ln * 0.33, ln * 0.27]
        pts = [base]
        a = math.radians(a0)
        for k, sl in enumerate(segs):
            a += math.radians(curl[i] * (k + 1) * m)
            pts.append(pts[-1] + V((math.cos(a), math.sin(a))) * sl)
        w = 8.5 * th
        shp = blade([tuple(q) for q in pts], w, w * 0.55)
        p.fill(shp, COL[color])
        p.ink([tuple(q) for q in pts[:1]] + [tuple(q) for q in pts[1:]], 0.0)
        # contours du doigt
        P = np.array(pts); d = P[-1] - P[0]; nrm = V((-d[1], d[0])) / (np.linalg.norm(d) + 1e-9)
        p.ink([tuple(q + nrm * w * (0.95 - 0.35 * j / 3)) for j, q in enumerate(P)], 2.0, taper=(0.05, 0.2))
        p.ink([tuple(q - nrm * w * (0.95 - 0.35 * j / 3)) for j, q in enumerate(P)], 2.4, taper=(0.05, 0.2))
        p.ink([tuple(P[-1] + nrm * w * 0.55), tuple(P[-1] + d / np.linalg.norm(d) * 5), tuple(P[-1] - nrm * w * 0.55)], 1.8, taper=(0.2, 0.2))
        for j in (1, 2):  # plis des phalanges
            p.ink([tuple(P[j] + nrm * w * 0.45), tuple(P[j] - nrm * w * 0.25)], 1.1, taper=(0.3, 0.3))
    # pouce
    a = math.radians(thumb_ang * m)
    tb = [V((14, -20 * m))]
    for sl, da in ((26, 0), (20, 12), (16, 14)):
        a += math.radians(da * m)
        tb.append(tb[-1] + V((math.cos(a), math.sin(a))) * sl)
    p.fill(blade([tuple(q) for q in tb], 11, 6), COL[color])
    P = np.array(tb); d = P[-1] - P[0]; nrm = V((-d[1], d[0])) / np.linalg.norm(d)
    p.ink([tuple(q + nrm * 9 * (1 - 0.3 * j / 3)) for j, q in enumerate(P)], 2.2, taper=(0.05, 0.2))
    p.ink([tuple(q - nrm * 9 * (1 - 0.3 * j / 3)) for j, q in enumerate(P)], 2.4, taper=(0.05, 0.2))
    p.ink([(20, -6 * m), (36, 2 * m), (44, 14 * m)], 1.3, taper=(0.3, 0.3))   # ligne de la paume
    p.pop()


def draw(p):
    W, H = p.W, p.H
    # =========================== CHEVEUX ARRIERE (vent vers la droite)
    p.push(J["head"], -6)
    for sp, w, sh in [
        ([(30, -88), (150, -70), (280, -10), (400, 60), (470, 150)], 58, False),
        ([(50, -60), (170, -10), (280, 80), (350, 200), (380, 320)], 54, True),
        ([(60, -20), (150, 60), (220, 170), (250, 300), (235, 420)], 50, False),
        ([(55, 20), (110, 120), (140, 240), (130, 370), (95, 480)], 44, True),
        ([(10, -95), (120, -110), (250, -100), (370, -60), (460, 0)], 40, False),
        ([(40, 40), (70, 160), (60, 290), (20, 400)], 36, True),
    ]:
        shp = blade(sp, w)
        p.fill(shp, COL["hair"])
        if sh:
            p.shadow(blade(sp[1:], w * 0.55), COL["hair_sh"])
            p.black(blade(sp[2:], w * 0.28))
        p.ink(shp[: len(shp) // 2], 2.8, taper=(0.05, 0.3))
        p.ink(shp[len(shp) // 2:], 3.2, taper=(0.3, 0.05))
        mid = smooth(sp, n=6)
        p.ink([tuple(q) for q in mid[len(mid) // 4: len(mid) * 3 // 4]], 1.3, color=COL["hair_hi"] if not p.lineart else None)
    p.pop()

    # =========================== BRAS GAUCHE (droite ecran) : tendu vers le bas, manche emeraude
    sL, eL, wL = J["sL"], J["eL"], J["wL"]
    limb(p, sL, eL, [(0, 48), (0.22, 50), (0.55, 40), (1, 33)], [(0, 40), (0.4, 42), (1, 31)], COL["jacket"], COL["jacket_sh"],
         sh_side=-1, black_frac=0.12)
    limb(p, eL, wL, [(0, 34), (0.3, 37), (1, 25)], [(0, 32), (0.25, 36), (1, 24)], COL["jacket"], COL["jacket_sh"], sh_side=-1,
         inner_lines=[([(880, 620), (900, 640), (925, 645)], 1.8), ([(870, 660), (892, 668), (910, 664)], 1.4)])
    # poignet or
    p.fill(side(eL, wL, [(0.84, 27), (1.0, 26)], +1) + side(eL, wL, [(0.84, 26), (1.0, 25)], -1)[::-1], COL["gold"])
    p.ink(side(eL, wL, [(0.84, 27), (0.84, 0), (0.84, -26)], +1), 2.2, taper=(0, 0))
    hand(p, wL, 62, 118, spread=13, curl=(12, 8, 10, 16), thumb_ang=-60, mirror=-1)

    # =========================== JAMBES (pose mannequin : jambe libre croisee devant, genou rentre)
    def folds(A, B, prof, sgn_out=1):
        """plis de pantalon places sur le membre : compression au genou / empilement a la cheville"""
        pass

    def leg(top, knee, ankle, thigh=(62, 46), shin=(42, 38), out_sgn=+1, gold=False):
        tl = [(0, thigh[0]), (0.3, thigh[0] + 3), (0.75, thigh[0] - 10), (1, 41)]
        tr = [(0, thigh[1]), (0.25, thigh[1] + 5), (1, 37)]
        Lq, Rq = limb(p, top, knee, tl, tr, COL["pants"], COL["pants_sh"], sh_side=-1, black_frac=0.1)
        sl = [(0, 41), (0.25, shin[0] + 4), (0.7, shin[0] - 6), (1, 25)]
        sr = [(0, 37), (0.3, shin[1] + 1), (1, 24)]
        Ls, Rs = limb(p, knee, ankle, sl, sr, COL["pants"], COL["pants_sh"], sh_side=-1, black_frac=0.08)
        # compression au genou (2 plis en arc) + tension en diagonale
        for t, d in ((0.9, 0), (0.97, 6)):
            a1 = side(top, knee, [(t, 34)], +1)[0]; a2 = side(top, knee, [(t, 30)], -1)[0]
            m = ((a1[0] + a2[0]) / 2 + d, (a1[1] + a2[1]) / 2 + 8)
            p.ink([a1, m, a2], 1.8 - 0.4 * (d > 0), taper=(0.25, 0.25))
        c1 = side(top, knee, [(0.08, 20)], -1)[0]; c2 = side(top, knee, [(0.55, 26)], +1)[0]; c3 = side(top, knee, [(0.85, 10)], +1)[0]
        p.ink([c1, c2, c3], 1.3, taper=(0.3, 0.3))
        for t in (0.82, 0.9, 0.96):     # empilement a la cheville
            a1 = side(knee, ankle, [(t, 26)], +1)[0]; a2 = side(knee, ankle, [(t, 24)], -1)[0]
            m = ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2 - 7 + 12 * (t > 0.88))
            p.ink([a1, m, a2], 1.5, taper=(0.2, 0.2))
        if gold:
            p.ink(side(top, knee, [(0.05, thigh[0] - 6), (0.5, thigh[0] - 4), (1, 37)], +1), 3.0, color=COL["gold"] if not p.lineart else None, taper=(0.1, 0.1))
            p.ink(side(knee, ankle, [(0, 36), (0.5, 38), (0.95, 23)], +1), 3.0, color=COL["gold"] if not p.lineart else None, taper=(0.1, 0.1))

    def shoe(ankle, toe):
        A, Tt = V(ankle), V(toe)
        u = (Tt - A) / np.linalg.norm(Tt - A); n = np.array([-u[1], u[0]])
        L = np.linalg.norm(Tt - A)
        q = lambda a, b: tuple(A + u * a * L + n * b)
        shp = [q(-0.12, 30), q(0.25, 34), q(0.7, 18), q(1.05, 3), q(0.95, -10), q(0.4, -26), q(-0.05, -28)]
        sole = [q(1.05, 3), q(0.95, -10), q(0.4, -26), q(-0.05, -28), q(0.35, -18), q(0.9, -4)]
        sg = 1 if n[1] < 0 else -1
        p.fill(shp, COL["shoe"]); p.black(sole); p.ink(shp + [shp[0]], 3.4, taper=(0.02, 0.02))
        p.ink([q(0.2, 8), q(0.5, 4)], 1.4, color="#C8A070" if not p.lineart else None)

    kL, aL, tL = J["kL"], J["aL"], J["tL"]
    leg((742, 805), kL, aL, out_sgn=+1)
    shoe(aL, tL)
    # bassin (pantalon)
    hip = [(568, 790), (640, 780), (720, 772), (802, 770), (812, 830), (790, 880), (720, 905), (660, 900), (590, 880), (568, 840)]
    p.fill(hip, COL["pants"])
    p.shadow([(720, 905), (790, 880), (812, 830), (760, 860)], COL["pants_sh"])
    p.ink([(568, 795), (566, 840), (590, 885)], 3.4, taper=(0.05, 0.1))
    p.ink([(802, 772), (812, 830), (796, 875)], 3.6, taper=(0.05, 0.1))
    p.ink([(690, 812), (695, 860), (705, 900)], 1.6)
    p.ink([(700, 905), (735, 870), (770, 838)], 1.3)
    kR, aR, tR = J["kR"], J["aR"], J["tR"]
    leg((628, 840), kR, aR, thigh=(58, 50), shin=(40, 37), gold=True)
    shoe(aR, tR)

    # =========================== TORSE (peau) : abdominaux, obliques
    torso = [(470, 470), (500, 560), (548, 640), (560, 720), (566, 790), (690, 782), (805, 770), (790, 700), (770, 620), (760, 540), (770, 470)]
    p.fill(torso, COL["skin"])
    p.shadow([(805, 770), (790, 700), (770, 620), (760, 560), (735, 600), (742, 690), (752, 772)], COL["skin_sh"])
    p.shadow([(560, 720), (566, 790), (600, 786), (588, 740)], COL["skin_sh"])
    p.ink([(500, 560), (548, 640), (560, 720), (566, 790)], 3.4, taper=(0.05, 0.05))
    p.ink([(760, 540), (770, 620), (790, 700), (805, 770)], 3.8, taper=(0.05, 0.05))
    # grand droit : ligne blanche + intersections tendineuses (6 carres)
    p.ink([(624, 600), (632, 640), (640, 680), (648, 700)], 2.2, taper=(0.2, 0.2))
    for y0, dx in ((610, 0), (648, 4), (686, 8)):
        p.ink([(586 + dx, y0 + 6), (606 + dx, y0), (626 + dx, y0 + 2)], 2.0, taper=(0.15, 0.3))
        p.ink([(640 + dx, y0 + 2), (664 + dx, y0 - 2), (690 + dx, y0 + 6)], 2.0, taper=(0.3, 0.15))
        p.black([(640 + dx, y0 + 4), (664 + dx, y0 + 1), (688 + dx, y0 + 7), (664 + dx, y0 + 6)])
    p.ink([(586, 600), (580, 650), (584, 700)], 1.6, taper=(0.2, 0.2))       # bord des abdos
    p.ink([(700, 598), (708, 650), (706, 700)], 1.8, taper=(0.2, 0.2))
    p.dot((652, 724), 4.0)                                                  # nombril
    p.ink([(574, 735), (610, 770), (640, 790)], 2.0, taper=(0.2, 0.3))     # « ceinture d'Adonis »
    p.ink([(742, 722), (712, 760), (690, 786)], 2.4, taper=(0.2, 0.3))
    p.hatch([(745, 600), (782, 640), (796, 720), (760, 760), (738, 690)], angle=-60, spacing=7, w=1.3)
    p.black([(612, 606), (668, 614), (744, 602), (740, 616), (690, 626), (640, 620)], n=4)
    p.black([(518, 606), (560, 616), (600, 610), (560, 624), (530, 620)], n=4)
    # ceinture + boucle or
    belt = [(562, 780), (690, 770), (812, 758), (814, 788), (690, 800), (564, 808)]
    p.fill(belt, COL["belt"], closed_smooth=False); p.ink(belt + [belt[0]], 2.4, taper=(0, 0))
    p.fill([(672, 768), (712, 764), (714, 796), (674, 800)], COL["gold"], closed_smooth=False)
    p.ink([(672, 768), (712, 764), (714, 796), (674, 800), (672, 768)], 2.0, taper=(0, 0))
    p.shadow([(694, 774), (708, 772), (709, 792), (695, 794)], COL["gold_sh"])

    # =========================== VESTE COURTE (emeraude, col montant, echancrure en V cloutee)
    jacket = [(540, 318), (488, 338), (436, 362), (404, 400), (424, 452), (468, 520), (500, 600), (560, 612), (612, 602), (668, 610),
              (758, 600), (780, 540), (800, 476), (822, 440), (812, 404), (750, 372), (662, 340)]
    p.fill(jacket, COL["jacket"])
    p.shadow([(758, 600), (780, 540), (800, 476), (822, 440), (812, 404), (776, 420), (750, 480), (722, 560), (700, 606)], COL["jacket_sh"])
    p.black([(758, 600), (780, 540), (796, 482), (782, 500), (760, 560), (738, 604)])
    p.shadow([(500, 600), (560, 612), (600, 604), (540, 590), (506, 566)], COL["jacket_sh"])
    # echancrure : peau (pectoraux)
    vcut = [(556, 338), (574, 400), (598, 470), (612, 540), (628, 470), (648, 400), (660, 346), (612, 360)]
    p.fill(vcut, COL["skin"])
    p.shadow([(612, 540), (628, 470), (648, 400), (660, 346), (640, 360), (626, 440)], COL["skin_sh"])
    p.ink([(578, 440), (596, 462), (612, 470)], 2.2, taper=(0.2, 0.3))       # pectoraux
    p.ink([(612, 470), (628, 466), (644, 448)], 2.6, taper=(0.3, 0.2))
    p.ink([(612, 395), (612, 455)], 1.6, taper=(0.3, 0.3))
    p.hatch([(626, 470), (648, 400), (656, 360), (640, 380), (628, 440)], angle=-50, spacing=6, w=1.2)
    for edge in ([(556, 338), (574, 400), (598, 470), (612, 540)], [(612, 540), (628, 470), (648, 400), (660, 346)]):
        p.ink(edge, 3.4, taper=(0.05, 0.05))
        P = smooth(edge, n=10)
        for q in P[6::9]:
            p.dot(tuple(q + V((-7 if edge[0][0] < 600 else 7, 0))), 5.5, COL["gold"] if not p.lineart else None)
            p.dot(tuple(q + V((-7 if edge[0][0] < 600 else 7, 0))), 5.5) if p.lineart else None
            if not p.lineart:
                p.ink([tuple(q + V((-11 if edge[0][0] < 600 else 3, -3))), tuple(q + V((-4 if edge[0][0] < 600 else 10, -5)))], 1.2)
    # bouton or sous le V
    p.dot((614, 572), 9, COL["gold"] if not p.lineart else "#FFFFFF"); p.ink([(605, 566), (614, 561), (623, 566), (623, 578), (614, 583), (605, 578), (605, 566)], 1.8, taper=(0, 0))
    p.ink([(614, 545), (614, 560)], 1.4); p.ink([(614, 584), (612, 606)], 1.6)
    # contours de la veste
    p.ink([(540, 318), (488, 338), (436, 362), (404, 400), (424, 452), (468, 520), (500, 600)], 3.4, taper=(0.03, 0.05))
    p.ink([(500, 600), (560, 614), (612, 604), (668, 612), (758, 600)], 3.8, taper=(0.05, 0.05))
    p.ink([(758, 600), (780, 540), (800, 476), (822, 440), (812, 404), (750, 372), (662, 340)], 4.2, taper=(0.05, 0.03))
    p.ink([(520, 470), (540, 520), (552, 580)], 1.5)       # plis de la veste (traction sous le bras)
    p.ink([(735, 455), (722, 510)], 1.5)
    # epaulettes or (triangulaires)
    for ep in ([(418, 374), (478, 346), (506, 364), (456, 392), (410, 404)], [(748, 374), (806, 400), (820, 428), (772, 420), (742, 398)]):
        p.fill(ep, COL["gold"], closed_smooth=False)
        p.shadow([ep[2], ep[3], ep[4]], COL["gold_sh"])
        p.ink(ep + [ep[0]], 2.4, taper=(0, 0))
    # col montant (derriere le cou) + revers
    collar = [(528, 268), (556, 300), (606, 312), (656, 296), (676, 262), (684, 312), (662, 350), (612, 362), (556, 352), (532, 320)]
    p.fill(collar, COL["jacket"])
    p.shadow([(676, 262), (684, 312), (662, 350), (640, 330), (660, 300)], COL["jacket_sh"])
    p.ink(collar + [collar[0]], 3.0, taper=(0.02, 0.02))
    p.ink([(540, 300), (570, 330), (612, 340), (660, 326), (676, 296)], 1.4, color=COL["gold"] if not p.lineart else None)

    # =========================== COU + TETE
    neck = [(538, 268), (548, 330), (600, 348), (650, 330), (650, 262)]
    p.fill(neck, COL["skin"])
    p.shadow([(560, 280), (600, 296), (650, 280), (650, 330), (600, 348), (560, 330)], COL["skin_sh"])
    p.black([(568, 286), (606, 300), (648, 288), (648, 304), (606, 316), (570, 302)])
    p.ink([(542, 270), (548, 330)], 2.6); p.ink([(650, 262), (650, 330)], 3.2)
    p.ink([(570, 300), (592, 336)], 1.4)          # sterno-cleido-mastoidien
    head(p)
    # =========================== BRAS DROIT LEVE (devant, main pres du visage)
    sR, eR, wR = J["sR"], J["eR"], J["wR"]
    limb(p, sR, eR, [(0, 50), (0.25, 50), (0.6, 40), (1, 33)], [(0, 42), (0.45, 44), (1, 32)], COL["jacket"], COL["jacket_sh"], sh_side=-1,
         black_frac=0.15)
    limb(p, eR, wR, [(0, 34), (0.3, 38), (1, 26)], [(0, 32), (0.28, 36), (1, 25)], COL["jacket"], COL["jacket_sh"], sh_side=+1,
         inner_lines=[([(318, 236), (330, 214), (330, 196)], 1.6), ([(340, 248), (350, 228)], 1.3)])
    p.fill(side(eR, wR, [(0.82, 28), (1.0, 27)], +1) + side(eR, wR, [(0.82, 27), (1.0, 26)], -1)[::-1], COL["gold"])
    p.ink(side(eR, wR, [(0.82, 28), (0.82, 0), (0.82, -27)], +1), 2.2, taper=(0, 0))
    hand(p, wR, -48, 112, spread=15, curl=(4, 2, 6, 14), thumb_ang=58, mirror=1)


def head(p):
    p.push(J["head"], -6)
    # crane + visage 3/4 (regard vers la gauche ecran)
    face = [(-52, -64), (-60, -36), (-63, -24), (-57, -10), (-61, 8), (-57, 30), (-51, 52), (-47, 70), (-32, 88), (0, 88), (36, 66),
            (52, 22), (62, -12), (64, -60), (24, -96), (-26, -90)]
    p.fill(face, COL["skin"])
    # ombres : cote droit (oppose a la lumiere), sous les pommettes, orbites
    p.shadow([(16, -40), (40, -60), (64, -60), (62, -12), (52, 22), (36, 66), (10, 84), (18, 46), (26, 12), (14, -12)], COL["skin_sh"])
    p.black([(36, 66), (52, 22), (44, 30), (30, 58), (6, 84), (0, 88)])
    p.shadow([(-60, -24), (-36, -22), (-24, -16), (-40, -18)], COL["skin_sh"])
    p.hatch([(18, -10), (30, 10), (24, 44), (12, 30), (10, 4)], angle=60, spacing=5, w=1.1)
    p.hatch([(-30, -50), (10, -56), (30, -42), (-10, -44)], angle=-20, spacing=6, w=1.0)
    # contour du visage (pleins cote ombre)
    p.ink([(-52, -64), (-60, -36), (-63, -24)], 2.6, taper=(0.1, 0.05))
    p.ink([(-57, -10), (-61, 8), (-57, 30), (-51, 52), (-47, 70), (-32, 88), (0, 88)], 3.2, taper=(0.05, 0.05))
    p.ink([(0, 88), (36, 66), (52, 22)], 4.2, taper=(0.05, 0.2))
    # oreille
    ear = [(48, -14), (62, -20), (70, -4), (66, 18), (54, 28), (48, 18)]
    p.fill(ear, COL["skin"]); p.shadow([(54, -6), (64, 0), (60, 18), (52, 14)], COL["skin_sh"])
    p.ink(ear, 2.6, taper=(0.1, 0.2)); p.ink([(56, -6), (62, 4), (56, 14)], 1.4)
    # sourcils epais, angle de colere (interieur bas)
    p.fill([(-66, -26), (-52, -38), (-32, -37), (-24, -28), (-46, -27)], "ink")
    p.fill([(-18, -24), (-4, -36), (22, -43), (40, -38), (18, -33), (-2, -24)], "ink")
    p.ink([(-24, -26), (-20, -14), (-30, 4)], 1.6, taper=(0.3, 0.3))
    p.ink([(-60, -24), (-50, -18)], 1.4)
    p.ink([(36, 66), (14, 80), (-10, 86)], 1.6, taper=(0.3, 0.3))
    p.hatch([(-8, 60), (28, 50), (40, 66), (10, 82)], angle=30, spacing=5, w=1.1)
    # yeux : paupiere superieure lourde, cils, iris petit et intense
    for (x0, y0, x1, y1, ir, foreshort) in ((-54, -10, -30, -12, (-44, -8), 0.6), (-14, -12, 26, -16, (-2, -10), 1.0)):
        p.fill([(x0, y0), ((x0 + x1) / 2, y0 - 7 * foreshort), (x1, y1), ((x0 + x1) / 2, y0 + 4)], COL["eye"])
        p.dot(ir, 5.5 * foreshort + 1.2, COL["iris"] if not p.lineart else "#FFFFFF")
        p.dot(ir, 3.0 * foreshort + 0.8)
        p.dot((ir[0] - 1.5, ir[1] - 2), 1.4, "#FFFFFF")
        p.ink([(x0 - 2, y0 + 1), ((x0 + x1) / 2, y0 - 8 * foreshort), (x1 + 4, y1 - 2)], 4.4 * foreshort + 1.2, taper=(0.15, 0.05))
        p.ink([(x0 + 3, y0 + 4), ((x0 + x1) / 2, y0 + 6), (x1 - 2, y1 + 3)], 1.3, taper=(0.3, 0.3))
        p.ink([((x0 + x1) / 2 - 6, y0 - 14 * foreshort), (x1 + 2, y1 - 9)], 1.2, taper=(0.3, 0.3))   # pli de paupiere
        p.ink([(x1 + 2, y1 - 2), (x1 + 9, y1 - 7)], 1.6, taper=(0.1, 0.4))                            # cil exterieur
    # nez (arete, pointe qui depasse le profil, narine)
    p.ink([(-46, -16), (-56, 6), (-72, 20)], 2.0, taper=(0.4, 0.1))
    p.fill([(-72, 20), (-62, 30), (-50, 29), (-58, 22)], COL["skin"])
    p.ink([(-74, 20), (-64, 30), (-52, 29)], 2.6, taper=(0.1, 0.2))
    p.black([(-58, 31), (-44, 29), (-40, 34), (-54, 36)])
    p.ink([(-40, 22), (-34, 28)], 1.2)
    # bouche : levres marquees
    p.fill([(-58, 47), (-44, 44), (-30, 46), (-18, 45), (-26, 52), (-44, 56), (-56, 52)], COL["lip"] if not p.lineart else "#FFFFFF")
    p.ink([(-60, 48), (-44, 47), (-30, 49), (-14, 46)], 2.6, taper=(0.1, 0.2))
    p.ink([(-52, 56), (-38, 58), (-26, 54)], 1.4, taper=(0.3, 0.3))
    p.black([(-48, 60), (-34, 62), (-28, 58), (-40, 64)])
    p.ink([(-56, 38), (-50, 44)], 1.4)               # sillon nasogenien
    p.ink([(22, 8), (18, 30), (8, 46)], 1.8, taper=(0.2, 0.3))   # pommette (trait gekiga)
    p.ink([(-42, 72), (-30, 70)], 1.3)               # menton
    # cheveux avant : frange en grande meche qui barre le front + meches le long de la joue
    locks = [([(10, -94), (-30, -86), (-62, -62), (-80, -26), (-76, 6)], 30, True),
             ([(30, -92), (0, -72), (-30, -52), (-48, -34)], 22, False),
             ([(46, -86), (40, -60), (26, -40), (16, -30)], 18, True),
             ([(-36, -86), (-66, -52), (-74, 10), (-70, 70), (-80, 130)], 22, True),
             ([(52, -70), (66, -30), (72, 30), (66, 100), (74, 160)], 20, False),
             ([(-10, -98), (40, -104), (70, -84), (76, -50)], 26, False)]
    for sp, w, sh in locks:
        shp = blade(sp, w)
        p.fill(shp, COL["hair"])
        if sh:
            p.shadow(blade(sp[1:], w * 0.5), COL["hair_sh"])
        n2 = len(shp) // 2
        p.ink(shp[:n2], 2.6, taper=(0.05, 0.3)); p.ink(shp[n2:], 3.0, taper=(0.3, 0.05))
        mid = smooth(sp, n=6)
        p.ink([tuple(q) for q in mid[len(mid) // 5: len(mid) * 3 // 5]], 1.4, color=COL["hair_hi"] if not p.lineart else None)
    p.pop()


def background(p):
    import skia
    from pen import C
    W, H = p.W, p.H
    if p.lineart:
        p.cv.clear(C("#FBFAF6")); return
    # fond JoJo : rayons colores + degrade violet/orange
    p.cv.clear(C("#2A1A3E"))
    cx, cy = 600, 520
    cols = ["#4A2560", "#6A2F6E", "#4A2560", "#2F5E66"]
    for i in range(36):
        a0, a1 = i / 36 * 2 * math.pi, (i + 0.5) / 36 * 2 * math.pi
        poly = [(cx, cy), (cx + math.cos(a0) * 2400, cy + math.sin(a0) * 2400), (cx + math.cos(a1) * 2400, cy + math.sin(a1) * 2400)]
        p.fill(poly, cols[i % 4], closed_smooth=False)
    pt = skia.Paint(Shader=skia.GradientShader.MakeRadial((cx, cy), 900, [C("#F6C36A", 0.55), C("#F6C36A", 0.0)]))
    p.cv.drawRect(skia.Rect(0, 0, W, H), pt)


def menacing(p):
    if p.lineart:
        return
    import skia
    from pen import C
    tf = skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
    for i, (x, y, s, r) in enumerate([(985, 230, 120, 10), (1050, 400, 105, -6), (990, 560, 96, 8), (90, 980, 110, -8), (150, 1150, 96, 6)]):
        p.cv.save(); p.cv.translate(x, y); p.cv.rotate(r)
        f = skia.Font(tf, s)
        p.cv.drawString("ゴ", 0, 0, f, skia.Paint(AntiAlias=True, Color=C("#FFF4FA"), Style=skia.Paint.kStroke_Style, StrokeWidth=s / 7))
        p.cv.drawString("ゴ", 0, 0, f, skia.Paint(AntiAlias=True, Color=C("#7A2EA0")))
        p.cv.restore()


def render(out_color, out_line):
    for lineart, out in ((False, out_color), (True, out_line)):
        p = Pen(1200, 1800, lineart=lineart)
        background(p)
        draw(p)
        menacing(p)
        p.save(out)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
