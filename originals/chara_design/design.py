"""Fiche personnage (model sheet) des 2 personnages de l'utilisateur, DESSINEE trait par trait (pose neutre, face).
Repere local : x = 0 au centre du corps, y vers le bas ; tete = 175 px, ~12 tetes (proportions mesurees sur le decalque).
Lumiere en haut a gauche : ombres a droite de chaque forme, aplats noirs anguleux (triangles / zigzags)."""
import math, sys
import numpy as np
from pen import Pen, smooth, C

LINE = "#1A1016"
PAL = {
    "noir": dict(skin="#C08A5E", skin_sh="#8A5A3C", lip="#7E4A3E", iris="#8DB7BF", hair="#17121F", hair_hl="#4C5272",
                 cloth="#27362F", cloth_sh="#131B17", cloth_hl="#3E5248", gold="#D9A845", gold_sh="#8E6420",
                 belt="#4A2E22", boot="#15111A", boot_hl="#3A3444"),
    "lav": dict(skin="#C48C62", skin_sh="#8C5B3E", lip="#A07CB8", iris="#9CC2CA", hair="#B4A4CE", hair_sh="#7A6898", hair_hl="#E6DCF4",
                cloth="#6E4B88", cloth_sh="#3E2754", cloth_hl="#9473AE", argyle="#2A1838", gold="#D9A845", gold_sh="#8E6420",
                belt="#17121C", boot="#4C3462", boot_hl="#73598C"),
}


def V(*a):
    return np.array(a if len(a) > 1 else a[0], float)


def M(pts):
    return [(-x, y) for x, y in pts]


# ------------------------------------------------------------------ membres (contour continu + ombre + zigzag noir)
def chain(p, pts, profL, profR, col, sh, zz=(0.15, 0.85), zz_depth=(0.18, 0.5), lw=1.0, n=40, seed=0):
    P = np.array([V(q) for q in pts])
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); Lt = seg.sum()
    def at(t):
        d = t * Lt
        for i, L in enumerate(seg):
            if d <= L or i == len(seg) - 1:
                return P[i] + (P[i + 1] - P[i]) * min(d, L) / L, (P[i + 1] - P[i]) / L
            d -= L
    def wid(prof, t):
        return np.interp(t, [a for a, _ in prof], [b for _, b in prof])
    T = np.linspace(0, 1, n)
    Ls, Rs, Cs = [], [], []
    tj = seg[0] / Lt
    for t in T:
        c, u = at(t)
        k = np.clip(1 - abs(t - tj) / 0.1, 0, 1)
        u0 = (P[1] - P[0]) / seg[0]; u1 = (P[-1] - P[-2]) / seg[-1]
        ub = u0 + u1; ub /= np.linalg.norm(ub)
        uu = u * (1 - k) + ub * k; uu /= np.linalg.norm(uu)
        nn = V(-uu[1], uu[0])
        Ls.append(c + nn * wid(profL, t)); Rs.append(c - nn * wid(profR, t)); Cs.append(c)
    L_ = [tuple(q) for q in Ls]; R_ = [tuple(q) for q in Rs]
    p.fill(L_ + R_[::-1], col, n=3)
    # ombre de couleur cote droit (ecran) : bande qui suit le volume
    inner = [tuple(V(a) * 0.62 + V(b) * 0.38) for a, b in zip(Rs, Cs)]
    p.shadow(R_ + inner[::-1], sh, n=3)
    # aplat noir anguleux (triangles le long du contour ombre)
    rng = np.random.default_rng(seed)
    i0, i1 = int(zz[0] * n), int(zz[1] * n)
    poly = R_[i0:i1 + 1]
    back = []
    for j in range(i1, i0 - 1, -2):
        d = zz_depth[0] if (j // 2) % 2 else zz_depth[1] * rng.uniform(0.7, 1.15)
        back.append(tuple(V(Rs[j]) * (1 - d) + V(Cs[j]) * d))
    p.black(poly + back, n=1)
    p.ink(L_, 2.4 * lw, taper=(0.03, 0.05), n=2)
    p.ink(R_, 3.6 * lw, taper=(0.03, 0.05), n=2)
    return Ls, Rs, Cs


def ring(p, c, r, col, colsh, w=None):
    w = w or r * 0.32
    p.dot(c, r + 2.4, LINE)
    p.dot(c, r, col)
    p.dot((c[0] + r * 0.18, c[1] + r * 0.18), r - w * 0.5, colsh)
    p.dot(c, r - w, LINE)
    p.dot(c, r - w - 2.0, "#00000000" if False else None) if False else None


def ring_hole(p, c, r, col, colsh, fill_col, w=None):
    """anneau dore + interieur de la couleur de dessous"""
    w = w or max(5, r * 0.3)
    if p.lineart:
        col = fill_col = "#FFFFFF"
    p.dot(c, r + 2.2, LINE); p.dot(c, r, col)
    p.shadow([(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(-0.3, 2.2, 8)] +
             [(c[0] + (r - w) * math.cos(a), c[1] + (r - w) * math.sin(a)) for a in np.linspace(2.2, -0.3, 8)], colsh)
    p.dot(c, r - w + 1.8, LINE); p.dot(c, r - w, fill_col)
    p.ink([(c[0] - r * 0.5, c[1] - r * 0.62), (c[0] - r * 0.1, c[1] - r * 0.82)], 1.6, color="#FFF3C8", taper=(0.3, 0.3))


def hand(p, wrist, side, P, lw=1.0):
    """main detendue, pendante, vue de face (dos de la main legerement tourne). side=+1 bras a droite de l'ecran"""
    s = side
    p.push(wrist, 0, 1.0)
    def X(pts): return [(x * s, y) for x, y in pts]
    out = X([(-22, -6), (22, -6), (27, 22), (30, 62), (27, 98), (22, 132), (16, 158), (8, 170), (-2, 172), (-10, 164), (-14, 146),
             (-18, 116), (-23, 92), (-30, 74), (-42, 96), (-44, 116), (-38, 124), (-30, 110), (-26, 84), (-24, 50), (-22, 20)])
    p.fill(out, P["skin"])
    p.shadow(X([(6, 20), (27, 22), (30, 62), (27, 98), (22, 132), (16, 158), (8, 170), (6, 120), (8, 70)]), P["skin_sh"])
    p.black(X([(20, 100), (27, 98), (22, 132), (16, 158), (12, 150), (16, 126)]), n=1)
    p.ink(X([(22, -6), (27, 22), (30, 62), (27, 98), (22, 132), (16, 158), (8, 170)]), 2.8 * lw, taper=(0.05, 0.2))
    p.ink(X([(-22, 20), (-24, 50), (-26, 84), (-30, 110), (-38, 124), (-44, 116), (-42, 96), (-30, 74)]), 2.2 * lw, taper=(0.05, 0.1))
    p.ink(X([(8, 170), (-2, 172), (-10, 164), (-14, 146), (-18, 116), (-23, 92)]), 2.2 * lw, taper=(0.1, 0.1))
    for x0, x1, y0, y1 in ((-10, -6, 96, 160), (2, 4, 100, 168), (13, 12, 98, 152)):     # separation des doigts
        p.ink(X([(x0, y0), ((x0 + x1) / 2 + 1, (y0 + y1) / 2), (x1, y1)]), 1.3 * lw, taper=(0.4, 0.2))
    for y in (118, 140):                                                                  # plis des phalanges
        p.ink(X([(-12, y), (-4, y + 2)]), 1.0, taper=(0.3, 0.3)); p.ink(X([(4, y + 2), (12, y)]), 1.0, taper=(0.3, 0.3))
    p.ink(X([(-14, 30), (-6, 62), (-4, 86)]), 1.1, taper=(0.4, 0.4))                    # tendon
    p.pop()


# ------------------------------------------------------------------ tete (vue de face, regard droit)
def blade(spine, w0, w1=0.0, n=8):
    Pp = smooth(spine, n=n)
    d = np.gradient(Pp, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.linspace(0, 1, len(Pp))
    w = (w0 * (1 - t) ** 0.8 + w1 * t)[:, None]
    return [tuple(q) for q in Pp + nn * w] + [tuple(q) for q in (Pp - nn * w)[::-1]]


def head_base(p, P, who):
    jaw = [(0, 112), (40, 118), (56, 144), (60, 178), (60, 208), (57, 234), (48, 256), (34, 278), (16, 293), (0, 298)]
    face = [(x, y) for x, y in jaw] + M(jaw)[::-1][1:]
    neck = [(-32, 270), (-35, 352), (35, 352), (32, 270)]
    p.fill(neck, P["skin"], closed_smooth=False)
    p.shadow([(2, 290), (32, 270), (35, 352), (8, 352)], P["skin_sh"], n=1)
    p.black([(-30, 292), (0, 302), (32, 288), (34, 300), (12, 312), (0, 318), (-24, 306)], n=1)
    p.hatch([(-28, 318), (0, 332), (32, 312), (34, 344), (-30, 344)], angle=-62, spacing=4.5, w=0.9)
    p.ink([(-32, 270), (-35, 352)], 2.0); p.ink([(32, 270), (35, 352)], 3.2)
    p.ink([(-20, 316), (-8, 352)], 1.4, taper=(0.3, 0.3)); p.ink([(20, 316), (10, 352)], 1.6, taper=(0.3, 0.3))
    p.ink([(-4, 330), (0, 344), (4, 330)], 1.0, taper=(0.3, 0.3))
    for s_ in (-1, 1):
        ear = [(58 * s_, 190), (72 * s_, 184), (76 * s_, 204), (72 * s_, 234), (63 * s_, 246), (57 * s_, 236)]
        p.fill(ear, P["skin"]); p.shadow([(63 * s_, 198), (72 * s_, 204), (68 * s_, 232), (61 * s_, 232)], P["skin_sh"])
        p.ink(ear, 2.0, taper=(0.1, 0.2)); p.ink([(64 * s_, 200), (68 * s_, 214), (64 * s_, 228)], 1.2, taper=(0.2, 0.2))
        p.black([(64 * s_, 214), (68 * s_, 222), (63 * s_, 226)], n=1)
    p.fill(face, P["skin"])
    # ombre du cote droit (forme nette qui suit le volume), black sous la pommette et le long de la machoire
    p.shadow([(26, 150), (56, 144), (60, 178), (60, 208), (57, 234), (48, 256), (34, 278), (16, 293), (24, 266), (36, 240),
              (40, 214), (36, 186), (28, 168)], P["skin_sh"])
    p.black([(57, 234), (48, 256), (34, 278), (16, 293), (30, 268), (44, 246)], n=1)
    p.hatch([(30, 214), (44, 218), (40, 246), (28, 238)], angle=72, spacing=4, w=0.9)
    p.ink(face[:len(jaw)], 3.0, taper=(0.02, 0.02)); p.ink(face[len(jaw) - 1:], 2.2, taper=(0.02, 0.05))
    # sourcils epais a l'interieur, fins dehors, tres proches des yeux
    for s_ in (-1, 1):
        p.fill([(8 * s_, 186), (22 * s_, 180), (42 * s_, 175), (60 * s_, 176), (42 * s_, 178), (22 * s_, 183.5), (10 * s_, 189)], "ink")
    # yeux en amande, coin externe releve, paupiere superieure lourde qui coupe l'iris
    for s_ in (-1, 1):
        ex = 28 * s_
        alm = [(ex - 17 * s_, 206), (ex - 4 * s_, 199), (ex + 10 * s_, 198), (ex + 19 * s_, 200), (ex + 8 * s_, 207), (ex - 6 * s_, 209)]
        p.fill(alm, "#F2ECE0")
        p.dot((ex + 0.5 * s_, 203), 6.2, P["iris"] if not p.lineart else "#FFFFFF")
        p.dot((ex + 0.5 * s_, 203), 3.2)
        p.dot((ex + 2 * s_, 201.5), 1.3, "#FFFFFF")
        p.ink([(ex - 19 * s_, 207), (ex - 6 * s_, 198.5), (ex + 10 * s_, 197.5), (ex + 22 * s_, 200)], 5.2, taper=(0.3, 0.05))
        p.ink([(ex + 20 * s_, 200), (ex + 27 * s_, 203)], 2.2, taper=(0.1, 0.6))          # cil externe
        p.ink([(ex - 12 * s_, 209), (ex + 2 * s_, 210), (ex + 16 * s_, 205)], 1.3, taper=(0.3, 0.2))
        for k in range(4):
            x = ex - 6 * s_ + k * 6 * s_
            p.ink([(x, 209.5), (x + 1.2 * s_, 214)], 0.9, taper=(0.1, 0.5))
        p.ink([(ex - 8 * s_, 192), (ex + 14 * s_, 191.5)], 1.0, taper=(0.3, 0.3))
        # traits de joue sous l'oeil (marque du style)
        p.ink([(ex - 2 * s_, 218), (ex + 3 * s_, 240)], 1.1, taper=(0.2, 0.5))
        p.ink([(ex + 6 * s_, 216), (ex + 12 * s_, 236)], 1.0, taper=(0.2, 0.5))
    # nez long : arete cote ombre, pointe, ombre triangulaire, narines
    p.ink([(6, 192), (9, 230), (5, 248)], 1.5, taper=(0.4, 0.2))
    p.black([(-6, 252), (2, 246), (12, 249), (16, 255), (4, 256)], n=1)
    p.ink([(-11, 251), (-6, 255)], 1.4, taper=(0.2, 0.2)); p.ink([(10, 255), (15, 252)], 1.4, taper=(0.2, 0.2))
    # bouche : levres pleines
    lip = P["lip"] if not p.lineart else "#FFFFFF"
    p.fill([(-17, 272), (-7, 267), (0, 269), (7, 267), (17, 272), (7, 275), (-7, 275)], lip)
    p.fill([(-14, 275), (0, 277), (14, 275), (9, 284), (-9, 284)], lip)
    p.shadow([(0, 277), (14, 275), (9, 284), (0, 285)], P["skin_sh"] if who == "noir" else "#7A5A92")
    p.ink([(-19, 273), (-7, 275), (0, 276), (7, 275), (19, 273)], 2.4, taper=(0.15, 0.15))
    p.ink([(-15, 271), (-7, 266.5), (0, 268.5), (7, 266.5), (15, 271)], 1.1, taper=(0.3, 0.3))
    p.ink([(-6, 280), (4, 281)], 0.9, color="#FFFFFF" if not p.lineart else None, taper=(0.3, 0.3))
    p.black([(-8, 288), (8, 288), (4, 292), (-4, 292)], n=1)
    p.ink([(18, 238), (26, 262)], 1.2, taper=(0.3, 0.3)); p.ink([(-18, 240), (-24, 260)], 0.9, taper=(0.3, 0.3))


def hair_noir(p, P, back):
    if back:
        hb = [(-86, 130), (-92, 200), (-90, 290), (-84, 344), (-60, 330), (60, 330), (84, 344), (90, 290), (92, 200), (86, 130)]
        p.fill(hb, P["hair"])
        for x0 in (-80, -66, 66, 80):
            p.ink([(x0, 230), (x0 + (2 if x0 > 0 else -2), 300), (x0, 336)], 1.4, color=P["hair_hl"] if not p.lineart else None, taper=(0.3, 0.3))
        p.ink([(-86, 130), (-92, 200), (-90, 290), (-84, 344)], 3.0, taper=(0.02, 0.1))
        p.ink([(86, 130), (92, 200), (90, 290), (84, 344)], 3.4, taper=(0.02, 0.1))
        return
    # calotte + frange droite tombant sur les sourcils, meches laterales jusqu'a la machoire
    cap = [(-84, 150), (-76, 112), (-48, 86), (0, 76), (48, 86), (76, 112), (84, 150), (82, 172), (66, 172), (52, 168), (36, 170),
           (20, 168), (4, 170), (-12, 168), (-28, 170), (-44, 168), (-60, 170), (-82, 172)]
    p.fill(cap, P["hair"])
    p.ink([(-84, 150), (-76, 112), (-48, 86), (0, 76), (48, 86), (76, 112), (84, 150)], 3.0, taper=(0.02, 0.02))
    # bas de frange dentele (coupe nette)
    fr = [(-84, 172), (-70, 171), (-62, 178), (-52, 170), (-40, 177), (-26, 170), (-12, 178), (2, 170), (16, 177), (30, 170),
          (44, 177), (58, 170), (70, 176), (84, 172)]
    p.fill(fr + [(84, 160), (-84, 160)], P["hair"], closed_smooth=False)
    p.ink(fr, 2.0, taper=(0.02, 0.02), n=1)
    # reflets en bandes
    for x in (-58, -30, -2, 26, 54):
        p.ink([(x, 92 + abs(x) * 0.12), (x + 2, 120), (x + 1, 160)], 1.6, color=P["hair_hl"] if not p.lineart else None, taper=(0.3, 0.4))
    p.ink([(-66, 104), (-30, 90), (10, 88), (50, 96)], 3.0, color=P["hair_hl"] if not p.lineart else None, taper=(0.3, 0.3))
    # meches laterales devant les oreilles
    for s in (-1, 1):
        lock = [(70 * s, 150), (86 * s, 160), (88 * s, 230), (84 * s, 300), (76 * s, 330), (70 * s, 290), (66 * s, 220), (64 * s, 170)]
        p.fill(lock, P["hair"]); p.ink(lock + [lock[0]], 2.2, taper=(0.02, 0.02))
        p.ink([(74 * s, 180), (76 * s, 260), (74 * s, 318)], 1.2, color=P["hair_hl"] if not p.lineart else None, taper=(0.3, 0.3))
    # longues meches qui tombent devant le visage (asymetrie)
    p.fill([(50, 168), (60, 170), (64, 240), (58, 300), (54, 250), (52, 200)], P["hair"]); p.ink([(50, 168), (54, 230), (56, 300)], 1.8, taper=(0.1, 0.3))
    # barrette doree rectangulaire (cote gauche de l'image)
    clip = [(-66, 122), (-24, 112), (-22, 128), (-64, 138)]
    p.fill(clip, P["gold"], closed_smooth=False); p.ink(clip + [clip[0]], 2.0, taper=(0, 0), n=1)
    p.fill([(-58, 124), (-30, 117), (-29, 124), (-57, 131)], P["hair"], closed_smooth=False)
    p.ink([(-60, 121), (-34, 115)], 1.2, color="#FFF3C8" if not p.lineart else None)
    # boucles d'oreilles carrees
    for s in (-1, 1):
        x = 76 * s
        p.ink([(x, 248), (x, 258)], 2.0)
        sq = [(x - 10, 258), (x + 10, 258), (x + 10, 284), (x - 10, 284)]
        p.fill(sq, P["gold"], closed_smooth=False); p.fill([(x - 5, 263), (x + 5, 263), (x + 5, 279), (x - 5, 279)], P["skin"] if False else P["hair"], closed_smooth=False)
        p.ink(sq + [sq[0]], 1.8, taper=(0, 0), n=1)


def hair_lav(p, P, back):
    if back:
        hb = [(-84, 150), (-92, 200), (-80, 240), (80, 240), (92, 200), (84, 150)]
        p.fill(hb, P["hair"]); p.shadow([(80, 240), (92, 200), (84, 160), (70, 220)], P["hair_sh"])
        p.ink(hb[:3], 2.4, taper=(0.05, 0.1)); p.ink(hb[-3:], 2.8, taper=(0.05, 0.1))
        return
    base = [(-78, 176), (-84, 124), (-64, 86), (-24, 66), (24, 64), (64, 82), (84, 120), (80, 176), (60, 150), (30, 142), (0, 146),
            (-30, 142), (-58, 152)]
    p.fill(base, P["hair"])
    p.shadow([(80, 176), (84, 120), (70, 100), (66, 150)], P["hair_sh"])
    # meches : partent du crane, ondulent, se terminent en pointe (direction de coiffage vers le haut / l'arriere)
    locks = [  # vagues courtes, coiffees vers le haut et l'arriere, pointes qui s'enroulent
        ([(-70, 140), (-88, 128), (-90, 108), (-102, 102)], 22), ([(70, 132), (90, 122), (98, 134), (110, 126)], 22),
        ([(-74, 178), (-90, 188), (-90, 206), (-100, 212)], 17), ([(74, 178), (90, 190), (90, 208), (100, 216)], 17),
        ([(-52, 98), (-68, 76), (-62, 56), (-74, 48)], 26), ([(-20, 84), (-28, 60), (-14, 44), (-24, 32)], 26),
        ([(12, 82), (14, 58), (32, 48), (28, 32)], 26), ([(42, 92), (58, 72), (76, 70), (80, 54)], 26),
        ([(-40, 124), (-58, 108), (-54, 88)], 20), ([(0, 118), (-8, 100), (4, 84)], 20), ([(36, 122), (52, 104), (48, 86)], 20),
    ]
    for i, (sp, w) in enumerate(locks):
        shp = blade(sp, w, 0.5)
        p.fill(shp, P["hair"])
        p.shadow(blade(sp[1:], w * 0.45, 0.3), P["hair_sh"])
        n2 = len(shp) // 2
        p.ink(shp[:n2], 2.2, taper=(0.05, 0.6)); p.ink(shp[n2:], 2.6, taper=(0.6, 0.05))
        mid = smooth(sp, n=6)
        p.ink([tuple(q) for q in mid[1:len(mid) // 2]], 1.3, color=P["hair_hl"] if not p.lineart else None, taper=(0.3, 0.3))
        c = mid[len(mid) // 2]
        p.black([(c[0] - 2, c[1]), (c[0] + 3, c[1] + 1), (c[0] + 1, c[1] + 5)], n=1)              # accent en virgule
    # meches qui tombent sur le front
    for sp in ([(-20, 140), (-30, 160), (-24, 182), (-34, 196)], [(16, 138), (26, 156), (22, 176), (30, 188)]):
        shp = blade(sp, 9, 0.3); p.fill(shp, P["hair"]); p.ink(shp, 1.5, taper=(0.1, 0.3))
    for s_ in (-1, 1):
        p.dot((66 * s_, 244), 4.0, P["gold"]); p.ink([(66 * s_ - 4, 244), (66 * s_, 240), (66 * s_ + 4, 244)], 1.0)


# ------------------------------------------------------------------ corps
SH_Y = 392
ARM_R = [(220, 404), (240, 760), (248, 985)]


def SQ(pts, x0=170, k=0.8):
    return [((x0 + (abs(x) - x0) * k) * (1 if x >= 0 else -1) if abs(x) > x0 else x, y) for x, y in pts]
LEG_R = [(84, 845), (90, 1630), (86, 2120)]


def legs_and_boots(p, P, who):
    for s in (-1, 1):
        pts = [(x * s, y) for x, y in LEG_R]
        if s < 0:
            profL = [(0, 92), (0.2, 90), (0.48, 64), (0.52, 62), (0.62, 64), (0.9, 50), (1, 52)]
            profR = [(0, 66), (0.25, 70), (0.5, 58), (0.6, 62), (0.9, 46), (1, 50)]
        else:
            profL = [(0, 66), (0.25, 70), (0.5, 58), (0.6, 62), (0.9, 46), (1, 50)]
            profR = [(0, 92), (0.2, 90), (0.48, 64), (0.52, 62), (0.62, 64), (0.9, 50), (1, 52)]
        Ls, Rs, Cs = chain(p, pts, profL, profR, P["cloth"], P["cloth_sh"], zz=(0.08, 0.92), zz_depth=(0.12, 0.55), seed=3 + s)
        # plis : genou (compression), cheville (empilement), diagonales de tension depuis l'entrejambe
        for y, dy in ((1600, 10), (1640, 8), (1665, 6)):
            xa, xb = (90 - 52) * s, (90 + 52) * s
            p.ink([(min(xa, xb), y), (90 * s, y + dy), (max(xa, xb), y - 2)], 1.6, taper=(0.3, 0.3))
        for y in (1990, 2020, 2046, 2070, 2094):
            p.ink([(40 * s, y), (70 * s, y + 9), (100 * s, y - 3), (132 * s, y + 4)], 1.4, taper=(0.25, 0.25))
        for y in (1100, 1140):
            p.ink([(30 * s, y), (60 * s, y + 20), (100 * s, y + 18)], 1.1, taper=(0.4, 0.4))
        p.ink([(70 * s, 1700), (86 * s, 1820), (80 * s, 1940)], 1.1, taper=(0.4, 0.4))
        p.ink([(110 * s, 1720), (118 * s, 1840)], 1.0, taper=(0.4, 0.4))
        p.ink([(36 * s, 1000), (70 * s, 1180), (96 * s, 1330)], 1.3, taper=(0.4, 0.4))
        p.ink([(120 * s, 1350), (104 * s, 1480), (110 * s, 1560)], 1.2, taper=(0.4, 0.4))
        # interieur de jambe : aplat noir en zigzag
        inner = [(28 * s, 1010), (40 * s, 1200), (44 * s, 1400), (50 * s, 1600), (48 * s, 1800), (52 * s, 2040)]
        zig = [(36 * s, 1030), (56 * s, 1160), (46 * s, 1260), (62 * s, 1420), (52 * s, 1520), (64 * s, 1700), (54 * s, 1860), (60 * s, 2020)]
        if s > 0:
            p.black(inner + zig[::-1], n=1)
        if who == "lav":     # losanges argyle le long de la jambe
            for y0 in (1080, 1330, 1580, 1830):
                cxl = 88 * s + (2 if s > 0 else -2)
                dia = [(cxl, y0), (cxl + 24, y0 + 110), (cxl, y0 + 220), (cxl - 24, y0 + 110)]
                p.fill(dia, P["argyle"], closed_smooth=False)
                p.ink(dia + [dia[0]], 1.2, taper=(0, 0), n=1)
                p.ink([(cxl, y0 + 220), (cxl, y0 + 250)], 1.0)
        # botte pointue (vue de face : la pointe s'ouvre vers l'exterieur)
        boot = [(44 * s, 2070), (132 * s, 2070), (138 * s, 2140), (166 * s, 2188), (200 * s, 2226), (194 * s, 2242), (130 * s, 2240),
                (70 * s, 2226), (46 * s, 2196), (40 * s, 2140)]
        p.fill(boot, P["boot"])
        p.shadow([(110 * s, 2090), (124 * s, 2080), (130 * s, 2150), (152 * s, 2196), (168 * s, 2232), (130 * s, 2214), (114 * s, 2150)], P["boot_hl"] if False else "#000000" if False else P["boot"])
        p.black([(130 * s, 2240), (194 * s, 2242), (200 * s, 2226), (160 * s, 2228), (100 * s, 2222), (70 * s, 2226)], n=1)
        p.ink([(84 * s, 2110), (110 * s, 2176), (160 * s, 2216)], 1.6, color=P["boot_hl"] if not p.lineart else None, taper=(0.3, 0.3))
        p.ink(boot + [boot[0]], 2.8, taper=(0.02, 0.02))
        p.fill([(48 * s, 2214), (80 * s, 2220), (78 * s, 2248), (50 * s, 2246)], P["boot"], closed_smooth=False)
        p.ink([(48 * s, 2214), (50 * s, 2246), (78 * s, 2248), (80 * s, 2222)], 2.4, taper=(0.1, 0.1))      # talon
        ring_hole(p, (112 * s, 2132), 15, P["gold"], P["gold_sh"], P["boot"])
        p.ink([(52 * s, 2132), (97 * s, 2132)], 3.0, color=P["gold"] if not p.lineart else None, taper=(0, 0))


def pelvis(p, P, who):
    hip = [(-160, 780), (160, 780), (172, 880), (150, 980), (40, 1010), (0, 1030), (-40, 1010), (-150, 980), (-172, 880)]
    p.fill(hip, P["cloth"])
    p.shadow([(160, 780), (172, 880), (150, 980), (60, 1000), (100, 900), (110, 800)], P["cloth_sh"])
    p.black([(0, 1030), (40, 1010), (90, 994), (30, 980), (10, 950)], n=1)
    p.ink([(-160, 790), (-172, 880), (-150, 980)], 2.4, taper=(0.05, 0.1)); p.ink([(160, 790), (172, 880), (150, 980)], 3.4, taper=(0.05, 0.1))
    p.ink([(0, 800), (4, 900), (0, 1000)], 1.6, taper=(0.1, 0.1)); p.ink([(-10, 800), (-14, 900), (-6, 990)], 1.0)   # braguette
    for s in (-1, 1):                                                                                                 # poches
        p.ink([(70 * s, 800), (110 * s, 860), (150 * s, 870)], 1.5, taper=(0.2, 0.3))
    p.ink([(30, 1006), (90, 940), (140, 900)], 1.2, taper=(0.4, 0.4)); p.ink([(-30, 1006), (-90, 940), (-140, 900)], 1.2, taper=(0.4, 0.4))


def torso_skin(p, P):
    half = [(0, 336), (36, 344), (130, 372), (190, 410), (194, 470), (176, 540), (148, 620), (126, 700), (140, 790)]
    t = half + M(half)[::-1][:-1]
    p.fill(t, P["skin"])
    p.shadow([(190, 410), (194, 470), (176, 540), (148, 620), (126, 700), (140, 790), (108, 790), (110, 700), (128, 600), (142, 520), (146, 440)], P["skin_sh"])
    # pectoraux
    for s in (-1, 1):
        pec = [(6 * s, 400), (60 * s, 392), (130 * s, 410), (168 * s, 440), (160 * s, 472), (110 * s, 490), (50 * s, 488), (8 * s, 476)]
        p.ink(pec[3:] + [pec[0]], 2.4 if s > 0 else 1.8, taper=(0.1, 0.3))
        if s > 0:
            p.black([(160, 472), (110, 490), (50, 488), (70, 500), (130, 498)], n=2)
        else:
            p.shadow([(-160, 472), (-110, 490), (-50, 488), (-70, 498), (-130, 496)], P["skin_sh"])
    p.ink([(0, 400), (0, 470)], 1.4, taper=(0.3, 0.3))
    # abdominaux : 3 rangees, ligne blanche, obliques
    p.ink([(0, 510), (2, 620), (0, 740)], 1.8, taper=(0.2, 0.2))
    for y in (530, 590, 650, 706):
        for s in (-1, 1):
            p.ink([(8 * s, y + 4), (34 * s, y - 2), (60 * s, y + 4)], 1.6 if s < 0 else 2.0, taper=(0.2, 0.3))
    for s in (-1, 1):
        p.ink([(66 * s, 510), (74 * s, 600), (70 * s, 700), (60 * s, 760)], 1.8 if s < 0 else 2.4, taper=(0.2, 0.2))
        p.ink([(110 * s, 690), (80 * s, 760), (40 * s, 800)], 1.6, taper=(0.3, 0.3))                     # ligne de l'aine
    p.black([(70, 560), (78, 600), (72, 650), (64, 640), (68, 600)], n=1)
    p.black([(64, 700), (70, 720), (60, 760), (58, 730)], n=1)
    for y in (612, 668):
        p.black([(4, y), (30, y - 4), (58, y + 2), (34, y + 2)], n=1)
    p.dot((0, 760), 3.6)
    for k in range(3):                                                                    # dentele (serratus)
        y = 520 + k * 30
        p.ink([(176, y), (160, y + 10)], 1.4, taper=(0.2, 0.3)); p.ink([(-176, y), (-160, y + 10)], 1.0, taper=(0.2, 0.3))
    p.hatch([(150, 560), (170, 560), (150, 680), (126, 700), (130, 620)], angle=-60, spacing=5, w=1.0)
    p.ink(half, 2.2, taper=(0.02, 0.02)); p.ink(M(half), 1.8, taper=(0.02, 0.02))


def arms(p, P, who, front):
    for s in (-1, 1):
        pts = [(x * s, y) for x, y in ARM_R]
        if s > 0:
            profL = [(0, 50), (0.25, 48), (0.48, 36), (0.56, 38), (0.7, 40), (1, 27)]
            profR = [(0, 56), (0.3, 54), (0.5, 40), (0.6, 42), (0.8, 34), (1, 28)]
        else:
            profL = [(0, 56), (0.3, 54), (0.5, 40), (0.6, 42), (0.8, 34), (1, 28)]
            profR = [(0, 50), (0.25, 48), (0.48, 36), (0.56, 38), (0.7, 40), (1, 27)]
        Ls, Rs, Cs = chain(p, pts, profL, profR, P["cloth"], P["cloth_sh"], zz=(0.06, 0.9), zz_depth=(0.12, 0.5), seed=11 + s)
        # plis de manche au coude et au poignet
        for y in (745, 772, 798):
            p.ink([(232 * s, y), (258 * s, y + 8), (286 * s, y + 2)], 1.4, taper=(0.3, 0.3))
        p.ink([(236 * s, 520), (250 * s, 600), (246 * s, 680)], 1.1, taper=(0.4, 0.4))
        if who == "noir":   # decoupes en losange (peau) le long de la manche
            for (cx_, cy_) in ((250, 560), (256, 690), (262, 860)):
                cx_ *= s
                dia = [(cx_, cy_ - 34), (cx_ + 14, cy_), (cx_, cy_ + 34), (cx_ - 14, cy_)]
                p.fill(dia, P["skin"], closed_smooth=False); p.shadow([(cx_, cy_ - 34), (cx_ + 14 * (1 if s > 0 else -1) * s, cy_), (cx_, cy_ + 34)], P["skin_sh"])
                p.ink(dia + [dia[0]], 1.8, taper=(0, 0), n=1)
                p.dot((cx_, cy_ - 38), 3.2, P["gold"]); p.dot((cx_, cy_ + 38), 3.2, P["gold"])
        # poignet / manchette
        cuff = [(240 * s, 955), (292 * s, 955), (294 * s, 990), (238 * s, 990)]
        p.fill(cuff, P["cloth_sh"] if who == "lav" else P["cloth"], closed_smooth=False)
        p.ink(cuff + [cuff[0]], 2.0, taper=(0, 0), n=1)
        if who == "noir":
            p.ink([(240 * s, 970), (292 * s, 970)], 3.0, color=P["gold"] if not p.lineart else None, taper=(0, 0))
        else:
            ring_hole(p, (258 * s, 972), 9, P["gold"], P["gold_sh"], P["cloth_sh"])
        hand(p, (266 * s, 990), s, P)


def shoulders_noir(p, P):
    for s in (-1, 1):
        # panneau de veste (cote du torse) + epaulette
        panel = [(46 * s, 336), (130 * s, 364), (230 * s, 376), (284 * s, 398), (282 * s, 440), (240 * s, 470), (206 * s, 520), (196 * s, 620),
                 (176 * s, 720), (150 * s, 750), (140 * s, 690), (152 * s, 600), (150 * s, 520), (126 * s, 450), (92 * s, 400)]
        panel = SQ(panel)
        p.fill(panel, P["cloth"])
        if s > 0:
            p.shadow([(240, 470), (206, 520), (196, 620), (176, 720), (150, 750), (164, 640), (176, 540), (210, 470)], P["cloth_sh"])
            p.black([(206, 520), (196, 620), (176, 720), (166, 690), (184, 600), (188, 540)], n=1)
        else:
            p.ink([(-150, 420), (-120, 380), (-60, 362)], 1.6, color=P["cloth_hl"] if not p.lineart else None, taper=(0.3, 0.3))
        p.ink(panel + [panel[0]], 2.8 if s > 0 else 2.2, taper=(0.02, 0.02))
        # epaulette rembourree
        pad = SQ([(150 * s, 368), (232 * s, 362), (286 * s, 382), (296 * s, 416), (252 * s, 408), (168 * s, 398)])
        p.fill(pad, P["cloth"]); p.ink(pad + [pad[0]], 2.4, taper=(0.02, 0.02))
        p.ink([(180 * s, 370), (240 * s, 362), (282 * s, 380)], 1.8, color=P["cloth_hl"] if not p.lineart else None, taper=(0.3, 0.3))
        if s > 0:
            p.black(SQ([(252, 404), (296, 412), (290, 430), (258, 420)]), n=1)
        # surpiqures dorees
        p.ink([(96 * s, 404), (128 * s, 456), (152 * s, 530), (156 * s, 610), (146 * s, 690)], 1.2, color=P["gold"] if not p.lineart else None, taper=(0.1, 0.1))
    # col montant (ouvert devant) + boucle doree
    for s in (-1, 1):
        col = [(30 * s, 296), (66 * s, 284), (74 * s, 344), (44 * s, 352)]
        p.fill(col, P["cloth"], closed_smooth=False); p.ink(col + [col[0]], 2.2, taper=(0, 0), n=1)
        if s > 0:
            p.shadow([(50, 300), (66, 284), (74, 344), (56, 350)], P["cloth_sh"])
    rect = [(38, 310), (64, 304), (66, 322), (40, 328)]
    p.fill(rect, P["gold"], closed_smooth=False); p.ink(rect + [rect[0]], 1.6, taper=(0, 0), n=1)


def harness_noir(p, P):
    G, GS = P["gold"], P["gold_sh"]
    straps = [((-44, 350), (-96, 452)), ((44, 350), (96, 452)), ((-96, 452), (0, 548)), ((96, 452), (0, 548)), ((0, 548), (-136, 770)),
              ((0, 548), (136, 770)), ((-96, 452), (-176, 440)), ((96, 452), (176, 440))]
    for a, b in straps:
        p.ink([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b], 11, color=LINE, taper=(0, 0))
        p.ink([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b], 6.5, color="#2A2430" if not p.lineart else "#FFFFFF", taper=(0, 0))
    for c, r in (((-96, 452), 24), ((96, 452), 24), ((0, 548), 21)):
        ring_hole(p, c, r, G, GS, P["skin"])
    # boucles metal sur les sangles
    for c in ((-48, 660), (48, 660)):
        p.fill([(c[0] - 8, c[1] - 8), (c[0] + 8, c[1] - 8), (c[0] + 8, c[1] + 8), (c[0] - 8, c[1] + 8)], G, closed_smooth=False)


def belt(p, P, who):
    b = [(-160, 762), (160, 762), (164, 796), (-164, 796)]
    p.fill(b, P["belt"], closed_smooth=False); p.ink(b + [b[0]], 2.2, taper=(0, 0), n=1)
    for x in range(-150, 160, 28):
        p.dot((x, 779), 2.0, "#C9A060" if not p.lineart else None) if who == "noir" else None
    for x in (-120, 120):
        p.fill([(x - 7, 756), (x + 7, 756), (x + 7, 802), (x - 7, 802)], P["cloth"], closed_smooth=False)
        p.ink([(x - 7, 756), (x - 7, 802)], 1.4); p.ink([(x + 7, 756), (x + 7, 802)], 1.4)
    if who == "noir":
        ring_hole(p, (0, 779), 32, P["gold"], P["gold_sh"], P["belt"])
        p.ink([(-18, 779), (18, 779)], 3.0, color=P["gold"] if not p.lineart else None, taper=(0, 0))
    else:
        sq = [(-26, 760), (26, 760), (26, 798), (-26, 798)]
        p.fill(sq, P["gold"], closed_smooth=False); p.fill([(-17, 768), (17, 768), (17, 790), (-17, 790)], P["belt"], closed_smooth=False)
        p.ink(sq + [sq[0]], 1.8, taper=(0, 0), n=1); p.ink([(0, 768), (0, 790)], 2.2, color=P["gold"] if not p.lineart else None)


def chain_noir(p, P):
    """chaine doree le long de la jambe gauche de l'ecran, anneaux et decoupe en losange a la cuisse"""
    pts = [(-160, 790), (-168, 1000), (-150, 1300), (-140, 1630), (-126, 2060)]
    P2 = smooth(pts, n=10)
    for i in range(0, len(P2) - 1):
        a, b = P2[i], P2[i + 1]
        if i % 2 == 0:
            p.ink([tuple(a), tuple((a + b) / 2), tuple(b)], 5.0, color=LINE, taper=(0, 0))
            p.ink([tuple(a), tuple((a + b) / 2), tuple(b)], 2.6, color=P["gold"] if not p.lineart else "#FFFFFF", taper=(0, 0))
    dia = [(-112, 1150), (-88, 1240), (-112, 1330), (-136, 1240)]
    p.fill(dia, P["skin"], closed_smooth=False); p.shadow([(-112, 1150), (-88, 1240), (-112, 1330), (-104, 1240)], P["skin_sh"])
    p.ink(dia + [dia[0]], 2.0, taper=(0, 0), n=1)
    ring_hole(p, (-150, 1245), 22, P["gold"], P["gold_sh"], P["cloth"])
    ring_hole(p, (-140, 1660), 22, P["gold"], P["gold_sh"], P["cloth"])
    ring_hole(p, (148, 1500), 18, P["gold"], P["gold_sh"], P["cloth"])


def jacket_lav(p, P):
    for s in (-1, 1):
        panel = [(40 * s, 332), (110 * s, 352), (176 * s, 370), (226 * s, 384), (256 * s, 402), (270 * s, 428), (266 * s, 456), (250 * s, 476), (220 * s, 520), (204 * s, 566),
                 (200 * s, 622), (150 * s, 600), (90 * s, 584), (0, 576)]
        panel = SQ(panel)
        p.fill(panel + [(0, 340)], P["cloth"], n=3)
        if s > 0:
            p.shadow([(250, 474), (220, 520), (204, 566), (200, 622), (150, 600), (172, 560), (196, 500)], P["cloth_sh"])
            p.black([(204, 566), (200, 622), (176, 608), (190, 576)], n=1)
            p.black([(150, 420), (190, 440), (170, 470)], n=1)
            p.ink([(120, 440), (160, 480), (180, 540)], 1.3, taper=(0.4, 0.4))
            p.shadow([(200, 380), (250, 398), (268, 432), (236, 420), (196, 400)], P["cloth_sh"])
        else:
            p.ink([(-60, 420), (-120, 430), -0 and (0, 0) or (-160, 470)], 2.6, color=P["cloth_hl"] if not p.lineart else None, taper=(0.3, 0.3))
            p.fill([(-80, 430), (-130, 440), (-140, 460), (-100, 456)], P["cloth_hl"]) if not p.lineart else None
        p.ink(SQ([(40 * s, 332), (110 * s, 352), (176 * s, 370), (226 * s, 384), (256 * s, 402), (270 * s, 428), (266 * s, 456), (250 * s, 476), (220 * s, 520), (204 * s, 566), (200 * s, 622)]),
              2.8 if s > 0 else 2.2, taper=(0.02, 0.02))
        p.ink([(200 * s, 622), (150 * s, 600), (90 * s, 584), (0, 576)], 2.6, taper=(0.02, 0.02))
        p.ink([(214 * s, 384), (226 * s, 430), (214 * s, 470)], 1.4, taper=(0.3, 0.3))       # couture d'emmanchure
        p.ink([(150 * s, 430), (160 * s, 520), (156 * s, 590)], 1.2, taper=(0.4, 0.4))
    # decoupe en trou de serrure sur la poitrine
    key = [(0, 400), (22, 412), (40, 440), (44, 476), (34, 512), (16, 536), (0, 546), (-16, 536), (-34, 512), (-44, 476), (-40, 440), (-22, 412)]
    p.fill(key, P["skin"])
    p.shadow([(22, 412), (40, 440), (44, 476), (34, 512), (24, 500), (30, 460)], P["skin_sh"])
    p.ink([(0, 420), (0, 500)], 1.4, taper=(0.3, 0.3))
    for s in (-1, 1):
        p.ink([(4 * s, 498), (22 * s, 502), (40 * s, 494)], 1.8, taper=(0.2, 0.4))
    p.black([(4, 498), (22, 502), (40, 494), (34, 508), (14, 512)], n=2)
    p.ink(key + [key[0]], 2.4, taper=(0.02, 0.02))
    # anneau sous la decoupe
    p.ink([(0, 548), (0, 596)], 9, color=LINE, taper=(0, 0))
    ring_hole(p, (0, 566), 14, P["gold"], P["gold_sh"], P["cloth"])
    # bretelles noires
    for s in (-1, 1):
        p.ink([(78 * s, 600), (84 * s, 690), (90 * s, 770)], 12, color=LINE, taper=(0, 0))
        p.ink([(78 * s, 600), (84 * s, 690), (90 * s, 770)], 5, color=P["belt"] if not p.lineart else "#FFFFFF", taper=(0, 0))
        p.dot((84 * s, 690), 4.0, P["gold"])
    # col montant avec anneau dore
    col = [(-44, 286), (44, 286), (52, 350), (0, 360), (-52, 350)]
    p.fill(col, P["cloth"]); p.shadow([(10, 290), (44, 286), (52, 350), (20, 356)], P["cloth_sh"])
    p.ink(col + [col[0]], 2.4, taper=(0.02, 0.02))
    p.ink([(-40, 300), (40, 300)], 1.4, taper=(0.1, 0.1))
    ring_hole(p, (0, 330), 17, P["gold"], P["gold_sh"], P["cloth_sh"])


def flap_lav(p, P):
    fl = [(-158, 790), (-60, 790), (-64, 1100), (-110, 1180), (-150, 1110)]
    p.fill(fl, P["cloth"], closed_smooth=False)
    p.shadow([(-60, 790), (-64, 1100), (-110, 1180), (-90, 1060), (-84, 800)], P["cloth_sh"])
    p.black([(-64, 1040), (-64, 1100), (-110, 1180), (-96, 1110)], n=1)
    p.ink(fl + [fl[0]], 2.4, taper=(0, 0), n=1)
    p.ink([(-140, 820), (-142, 1080)], 1.0, taper=(0.3, 0.3))
    ring_hole(p, (-110, 900), 20, P["gold"], P["gold_sh"], P["cloth"])
    p.ink([(-110, 920), (-112, 1020)], 3.0, color=P["gold"] if not p.lineart else None)
    dia = [(-112, 1020), (-100, 1046), (-112, 1072), (-124, 1046)]
    p.fill(dia, P["gold"], closed_smooth=False); p.ink(dia + [dia[0]], 1.4, taper=(0, 0), n=1)


def character(p, who):
    P = PAL[who]
    if who == "noir":
        hair_noir(p, P, back=True)
    else:
        hair_lav(p, P, back=True)
    arms(p, P, who, False)
    legs_and_boots(p, P, who)
    pelvis(p, P, who)
    torso_skin(p, P)
    if who == "noir":
        shoulders_noir(p, P)
        harness_noir(p, P)
        belt(p, P, who)
        chain_noir(p, P)
    else:
        jacket_lav(p, P)
        belt(p, P, who)
        flap_lav(p, P)
    head_base(p, P, who)
    if who == "noir":
        hair_noir(p, P, back=False)
    else:
        hair_lav(p, P, back=False)


# ------------------------------------------------------------------ planche
def sheet(out, lineart=False):
    W, H = 3600, 2600
    p = Pen(W, H, lineart=lineart)
    p.cv.clear(C("#F7F4EE"))
    import skia
    font = skia.Font(skia.Typeface.MakeFromFile("/usr/share/fonts/opentype/inter/Inter-Bold.otf"), 46)
    small = skia.Font(skia.Typeface.MakeFromFile("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"), 30)
    ink = skia.Paint(AntiAlias=True, Color=C("#2E2B36"))
    # reperes de tetes
    for k in range(13):
        y = 140 + k * 175
        p.cv.drawLine(80, y, 2050, y, skia.Paint(AntiAlias=True, Color=C("#C9CCDA"), StrokeWidth=1.5))
        p.cv.drawString(str(k), 40, y + 10, small, skia.Paint(AntiAlias=True, Color=C("#8A8FA8")))
    for who, x0 in (("noir", 560), ("lav", 1560)):
        p.push((x0, 20), 0, 1.0); character(p, who); p.pop()
    # gros plans visage (meme dessin, echelle x2.6)
    for who, x0 in (("noir", 2470), ("lav", 3150)):
        P = PAL[who]
        p.push((x0, 150 - 60 * 2.6), 0, 2.6)
        if who == "noir":
            hair_noir(p, P, True)
        else:
            hair_lav(p, P, True)
        head_base(p, P, who)
        hair_noir(p, P, False) if who == "noir" else hair_lav(p, P, False)
        p.pop()
    # palettes
    for who, x0 in (("noir", 2300), ("lav", 2960)):
        P = PAL[who]
        keys = [k for k in ("skin", "skin_sh", "hair", "hair_hl", "cloth", "cloth_sh", "gold", "boot", "lip", "iris", "argyle") if k in P]
        for i, k in enumerate(keys):
            y = 1400 + i * 78
            p.cv.drawRect(skia.Rect(x0, y, x0 + 90, y + 60), skia.Paint(Color=C(P[k])))
            p.cv.drawRect(skia.Rect(x0, y, x0 + 90, y + 60), skia.Paint(AntiAlias=True, Color=C(LINE), Style=skia.Paint.kStroke_Style, StrokeWidth=2))
            p.cv.drawString(f"{k}  {P[k]}", x0 + 110, y + 42, small, ink)
    p.cv.drawString("CHARA DESIGN  -  vue de face, pose neutre  (12 tetes)", 80, 80, font, ink)
    p.cv.drawString("Personnage A  (cheveux noirs)", 330, 2560, small, ink)
    p.cv.drawString("Personnage B  (cheveux lavande)", 1330, 2560, small, ink)
    p.save(out)


if __name__ == "__main__":
    sheet(sys.argv[1], lineart=False)
    sheet(sys.argv[2], lineart=True)
