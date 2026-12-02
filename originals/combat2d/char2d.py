"""Dessinateur 2D image par image : chaque appel REDESSINE entierement un personnage (contours, ombres, encre,
vetements, visage, cheveux) a partir d'une pose. Rien n'est deplace ni deforme d'une image a l'autre.
Unites : h = hauteur de tete en pixels ecran. face = +1 (regarde a droite) / -1 (a gauche)."""
import math
import numpy as np
from pen import Pen, smooth, C

INK = "#160E14"


def V(*a):
    return np.array(a if len(a) > 1 else a[0], float)


def ang_vec(a, face):
    """angle en degres : 0 = vers le bas, + = vers l'avant (direction du regard)"""
    r = math.radians(a)
    return V(math.sin(r) * face, math.cos(r))


def perp(u):
    return V(-u[1], u[0])


# ============================================================ cinematique 2D
def skeleton(P, h):
    """P = pose : x,y (bassin, ecran), face, lean (inclinaison du dos, + = vers l'avant), chest (torsion haut du dos),
    neck, head (angles), turn (0 profil .. 1 face), bras/jambes : (angle, flexion) pour near/far."""
    f = P["face"]
    pel = V(P["x"], P["y"])
    spine = ang_vec(180 + P.get("lean", 0), f)                 # vers le haut
    waist = pel + spine * 0.85 * h
    chest_dir = ang_vec(180 + P.get("lean", 0) + P.get("chest", 0), f)
    chest = waist + chest_dir * 1.0 * h
    neckb = chest + chest_dir * 0.55 * h
    head_dir = ang_vec(180 + P.get("lean", 0) + P.get("chest", 0) + P.get("neck", 0), f)
    headc = neckb + head_dir * 0.62 * h
    t = P.get("turn", 0.55)
    sh = perp(chest_dir) * f                                     # vers l'arriere-plan ? (tangente horizontale du torse)
    # epaule proche (cote spectateur) un peu devant, epaule lointaine derriere
    sw = (0.55 + 0.55 * t) * h
    sN = chest + chest_dir * 0.38 * h - sh * sw * 0.5 + V(0.12 * h * f * (1 - t), 0)
    sF = chest + chest_dir * 0.38 * h + sh * sw * 0.5 - V(0.18 * h * f * (1 - t), 0)
    hw = (0.32 + 0.35 * t) * h
    hpN = pel - perp(spine) * f * hw * 0.5 + V(0.06 * h * f, 0.1 * h)
    hpF = pel + perp(spine) * f * hw * 0.5 + V(-0.08 * h * f, 0.05 * h)
    J = dict(face=f, pel=pel, waist=waist, chest=chest, neck=neckb, head=headc, sN=sN, sF=sF, hN=hpN, hF=hpF,
             chest_dir=chest_dir, spine=spine, head_dir=head_dir)
    lean0 = P.get("lean", 0) + P.get("chest", 0)
    for side in ("N", "F"):
        a, bend = P.get("arm" + side, (10, 20))
        u1 = ang_vec(a + lean0 * 0.3, f)
        el = J["s" + side] + u1 * 1.45 * h * P.get("reach" + side, 1.0) ** 0.5
        u2 = ang_vec(a + lean0 * 0.3 + bend, f)
        wr = el + u2 * 1.25 * h * P.get("reach" + side, 1.0)
        J["e" + side], J["w" + side] = el, wr
        J["u2" + side] = u2
        a, bend = P.get("leg" + side, (0, 5))
        u1 = ang_vec(a, f)
        kn = J["h" + side] + u1 * 2.05 * h
        u2 = ang_vec(a - bend, f)
        an = kn + u2 * 2.0 * h
        J["k" + side], J["a" + side] = kn, an
        foot = ang_vec(90 + P.get("foot" + side, 0) - 10, f)
        J["t" + side] = an + foot * 0.95 * h + V(0, 0.1 * h)
    return J


# ============================================================ primitives de forme
def side_pts(A, B, prof, sgn):
    A, B = V(A), V(B)
    d = B - A; L = np.linalg.norm(d) + 1e-9; u = d / L; n = perp(u) * sgn
    return [tuple(A + u * L * t + n * w) for t, w in prof]


def limb(p, A, B, profL, profR, col, sh, h, lw=1.0, black=0.0):
    """membre galbe ; l'ombre tombe du cote oppose a la lumiere (haut-gauche) -> cote droit/bas de l'ecran"""
    s = h / 100.0
    L = side_pts(A, B, [(t, w * s) for t, w in profL], +1)
    R = side_pts(A, B, [(t, w * s) for t, w in profR], -1)
    p.fill(L + R[::-1], col)
    d = V(B) - V(A); n = perp(d / (np.linalg.norm(d) + 1e-9))
    lit_L = (n @ V(0.75, 0.66)) < 0             # normale gauche tournee vers la lumiere ?
    S, prof, sg = (R, profR, -1) if lit_L else (L, profL, +1)
    inner = side_pts(A, B, [(t, w * s * (0.45 + 0.12 * math.sin(t * 3))) for t, w in prof], sg)
    p.shadow(S + inner[::-1], sh)
    if black:
        inner2 = side_pts(A, B, [(t, w * s * (1 - black)) for t, w in prof], sg)
        p.black(S[1:-1] + inner2[1:-1][::-1])
    p.ink(L, (2.6 if lit_L else 3.6) * lw * s * 1.0, taper=(0.06, 0.06))
    p.ink(R, (3.6 if lit_L else 2.6) * lw * s * 1.0, taper=(0.06, 0.06))
    return L, R


def chain(p, pts, prof_out, prof_in, col, sh, h, black=0.18, crease=True, lw=1.0):
    """membre d'un seul trait : courbes continues de chaque cote le long de A->B->C (pas de cassure au genou/coude).
    prof_* = [(t sur la longueur totale 0..1, demi-largeur en 1/100 de tete)]"""
    s = h / 100.0
    P = np.array([V(q) for q in pts])
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    Ltot = seg.sum() + 1e-9
    def at(t):
        d = t * Ltot
        for i, L in enumerate(seg):
            if d <= L or i == len(seg) - 1:
                u = (P[i + 1] - P[i]) / (L + 1e-9)
                return P[i] + u * min(d, L), u, i, d / (L + 1e-9)
            d -= L
    def width(prof, t):
        ts = [a for a, _ in prof]; ws = [b for _, b in prof]
        return np.interp(t, ts, ws) * s
    T = np.linspace(0, 1, 28)
    Ls, Rs, Cs = [], [], []
    tj = seg[0] / Ltot
    for t in T:
        c, u, i, _ = at(t)
        # normale lissee pres de l'articulation (pas d'angle vif)
        k = np.clip(1 - abs(t - tj) / 0.12, 0, 1)
        u0 = (P[1] - P[0]) / (seg[0] + 1e-9); u1 = (P[2] - P[1]) / (seg[1] + 1e-9) if len(P) > 2 else u0
        ub = (u0 + u1); ub /= np.linalg.norm(ub) + 1e-9
        uu = u * (1 - k) + ub * k; uu /= np.linalg.norm(uu) + 1e-9
        n = perp(uu)
        Ls.append(c + n * width(prof_out, t)); Rs.append(c - n * width(prof_in, t)); Cs.append(c)
    Ls = [tuple(q) for q in Ls]; Rs = [tuple(q) for q in Rs]
    p.fill(Ls + Rs[::-1], col, n=4)
    d = P[-1] - P[0]; nrm = perp(d / (np.linalg.norm(d) + 1e-9))
    lit_L = (nrm @ V(0.75, 0.66)) < 0
    S = Rs if lit_L else Ls
    Cc = [tuple(q) for q in Cs]
    mid = [tuple(V(a) * 0.55 + V(b) * 0.45) for a, b in zip(S, Cc)]
    p.shadow(S + mid[::-1], sh, n=4)
    if black:
        inner = [tuple(V(a) * (1 - black * 1.6) + V(b) * black * 1.6) for a, b in zip(S, Cc)]
        p.black(S[2:-2] + inner[2:-2][::-1], n=4)
    p.ink(Ls, (2.4 if lit_L else 3.8) * lw * s, taper=(0.04, 0.06), n=4)
    p.ink(Rs, (3.8 if lit_L else 2.4) * lw * s, taper=(0.04, 0.06), n=4)
    if crease and len(P) > 2:   # pli a l'interieur de l'articulation
        j = int(tj * (len(T) - 1))
        a_ = V(Rs[j]); b_ = V(Cs[j])
        p.ink([tuple(a_), tuple(a_ * 0.6 + b_ * 0.4 + perp(V(a_) - b_) * 0.0 + (P[1] - P[0]) * 0.04)], 1.6 * s, taper=(0.1, 0.4))
    return Ls, Rs


def blade(spine, w0, w1=0.0, n=8):
    P = smooth(spine, n=n)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.linspace(0, 1, len(P))
    w = (w0 * (1 - t) ** 0.85 + w1 * t)[:, None]
    return [tuple(q) for q in P + nn * w] + [tuple(q) for q in (P - nn * w)[::-1]]


def fist(p, wr, u, h, col, sh, face, open_hand=False):
    """poing (ou main ouverte detendue) dessine dans le repere du poignet"""
    s = h / 100.0
    ang = math.degrees(math.atan2(u[1], u[0]))
    p.push(tuple(wr), ang, s)
    fy = 1 if face > 0 else -1
    if open_hand:
        palm = [(0, -14 * fy), (36, -18 * fy), (58, -10 * fy), (62, 8 * fy), (40, 18 * fy), (6, 14 * fy)]
        p.fill(palm, col); p.shadow([(30, 6 * fy), (60, 6 * fy), (40, 18 * fy), (8, 14 * fy)], sh)
        p.ink(palm + [palm[0]], 2.6, taper=(0.02, 0.02))
        for i, (oy, ln) in enumerate(((-12, 30), (-4, 36), (4, 34), (11, 26))):
            pts = [(56, oy * fy), (56 + ln * 0.55, (oy - 2) * fy), (56 + ln, (oy - 1 + 3 * i) * fy)]
            p.fill(blade(pts, 6.5, 3.5), col); p.ink(blade(pts, 6.5, 3.5)[:9], 1.8, taper=(0.05, 0.3))
            p.ink(blade(pts, 6.5, 3.5)[9:], 2.2, taper=(0.3, 0.05))
        tb = [(10, -16 * fy), (28, -30 * fy), (44, -34 * fy)]
        p.fill(blade(tb, 8, 4), col); p.ink(blade(tb, 8, 4) + [blade(tb, 8, 4)[0]], 2.0, taper=(0.02, 0.02))
    else:
        box = [(-4, -20 * fy), (30, -26 * fy), (58, -22 * fy), (64, -4 * fy), (60, 18 * fy), (30, 24 * fy), (2, 18 * fy)]
        p.fill(box, col)
        p.shadow([(20, 8 * fy), (60, 6 * fy), (60, 18 * fy), (30, 24 * fy), (2, 18 * fy)], sh)
        p.ink(box + [box[0]], 3.0, taper=(0.02, 0.02))
        for k in range(4):                       # phalanges repliees
            y0 = (-20 + k * 11) * fy
            p.ink([(46, y0), (58, y0 + 2 * fy), (62, y0 + 6 * fy)], 1.7, taper=(0.2, 0.2))
        p.ink([(16, -22 * fy), (36, -10 * fy), (48, -14 * fy)], 2.2, taper=(0.1, 0.3))   # pouce
        p.black([(4, 14 * fy), (30, 20 * fy), (56, 16 * fy), (30, 24 * fy), (2, 18 * fy)])
    p.pop()


# ============================================================ visages (3/4, regard a droite ; repere tete 100 = 1 tete)
def face(p, c, d, h, face_dir, expr, look, skin, skin_sh, lip, eye_iris, tilt=0.0):
    s = h / 100.0
    ang = math.degrees(math.atan2(d[1], d[0])) + 90       # axe du cou -> haut de la tete
    p.push(tuple(c), ang + tilt, s)
    F = face_dir
    def X(pts): return [(x * F, y) for x, y in pts]
    head = X([(-54, -62), (-36, -88), (4, -96), (40, -80), (56, -50), (60, -24), (56, -8), (62, 8), (58, 30), (52, 52), (46, 70),
              (30, 88), (4, 90), (-30, 70), (-50, 30), (-62, -10)])
    p.fill(head, skin)
    p.shadow(X([(-54, -62), (-62, -10), (-50, 30), (-30, 70), (4, 90), (-10, 50), (-20, 10), (-24, -30)]), skin_sh)
    p.black(X([(-30, 70), (4, 90), (30, 88), (10, 80), (-14, 66)]))
    p.hatch(X([(-20, 10), (-10, 50), (-26, 56), (-36, 20)]), angle=55, spacing=4.5, w=1.0)
    p.ink(X([(56, -50), (60, -24), (56, -8)]), 2.2, taper=(0.1, 0.05))
    p.ink(X([(56, -8), (62, 8), (58, 30), (52, 52), (46, 70), (30, 88), (4, 90)]), 3.0, taper=(0.05, 0.05))
    p.ink(X([(4, 90), (-30, 70), (-50, 30)]), 3.8, taper=(0.05, 0.25))
    # oreille
    ear = X([(-44, -14), (-58, -20), (-66, -4), (-62, 18), (-50, 28), (-44, 18)])
    p.fill(ear, skin); p.shadow(X([(-50, -6), (-60, 0), (-56, 18), (-48, 14)]), skin_sh)
    p.ink(ear, 2.4, taper=(0.1, 0.2)); p.ink(X([(-52, -6), (-58, 4), (-52, 14)]), 1.3)
    br = expr.get("brow", -0.6); eo = expr.get("eye", 1.0); mo = expr.get("mouth", 0.0)
    # sourcils (angle de colere par br)
    p.fill(X([(62, -27 + br * 3), (48, -36), (30, -36 + br * 4), (24, -29 + br * 3), (44, -29)]), "ink")
    p.fill(X([(14, -26 + br * 5), (2, -36), (-22, -42), (-38, -38), (-18, -33), (2, -26 + br * 3)]), "ink")
    gx, gy = look
    for (x0, y0, x1, y1, fs) in ((50, -10, 30, -12, 0.6), (12, -12, -26, -16, 1.0)):
        cx_ = (x0 + x1) / 2
        hgt = 7 * fs * eo
        if eo > 0.15:
            p.fill(X([(x0, y0), (cx_, y0 - hgt), (x1, y1), (cx_, y0 + 4 * eo)]), "#F6F1E6")
            ir = (cx_ + 4 * fs + gx * fs, y0 - 1 + gy)
            p.dot((ir[0] * F, ir[1]), 5.0 * fs + 1.0, eye_iris if not p.lineart else "#FFFFFF")
            p.dot((ir[0] * F, ir[1]), 2.6 * fs + 0.7)
            p.dot(((ir[0] + 1.5) * F, ir[1] - 2), 1.2, "#FFFFFF")
        p.ink(X([(x0 + 2, y0 + 1), (cx_, y0 - hgt - 1), (x1 - 4, y1 - 2)]), 4.2 * fs + 1.2, taper=(0.15, 0.05))
        if eo > 0.15:
            p.ink(X([(x0 - 2, y0 + 4), (cx_, y0 + 6), (x1 + 2, y1 + 3)]), 1.2, taper=(0.3, 0.3))
        p.ink(X([(x1 - 2, y1 - 2), (x1 - 9, y1 - 7)]), 1.6, taper=(0.1, 0.4))
        p.ink(X([(cx_ + 6, y0 - 14 * fs), (x1 - 2, y1 - 9)]), 1.1, taper=(0.3, 0.3))
    # nez
    p.ink(X([(46, -16), (56, 6), (72, 20)]), 2.0, taper=(0.4, 0.1))
    p.fill(X([(72, 20), (62, 30), (50, 29), (58, 22)]), skin)
    p.ink(X([(74, 20), (64, 30), (52, 29)]), 2.5, taper=(0.1, 0.2))
    p.black(X([(58, 31), (44, 29), (40, 34), (54, 36)]))
    # bouche (ouverte = cri)
    if mo > 0.1:
        m = X([(58, 44), (40, 42), (22, 46), (30, 50 + 14 * mo), (48, 54 + 12 * mo), (58, 50 + 6 * mo)])
        p.fill(m, "ink")
        p.fill(X([(54, 45), (38, 44), (26, 47), (36, 48), (52, 48)]), "#F6F1E6")
        p.ink(X([(60, 46), (40, 43), (20, 46)]), 2.6, taper=(0.1, 0.2))
    else:
        p.fill(X([(58, 47), (44, 44), (30, 46), (18, 45), (26, 52), (44, 56), (56, 52)]), lip if not p.lineart else "#FFFFFF")
        p.ink(X([(60, 48), (44, 47), (30, 49), (14, 46)]), 2.5, taper=(0.1, 0.2))
        p.ink(X([(52, 56), (38, 58), (26, 54)]), 1.3, taper=(0.3, 0.3))
    p.black(X([(48, 60 + 10 * mo), (34, 62 + 10 * mo), (28, 58 + 10 * mo), (40, 64 + 10 * mo)]))
    p.ink(X([(-22, 8), (-18, 30), (-8, 46)]), 1.7, taper=(0.2, 0.3))     # pommette
    p.ink(X([(56, 38), (50, 44)]), 1.3)
    p.pop()


# ============================================================ coiffures
def hair_noir(p, c, d, h, F, sway, col, sh, hi, clip_col):
    """carre noir brillant : frange droite, meches laterales jusqu'au menton, barrette doree"""
    s = h / 100.0
    ang = math.degrees(math.atan2(d[1], d[0])) + 90
    p.push(tuple(c), ang, s)
    def X(pts): return [(x * F, y) for x, y in pts]
    sw = sway
    cap = X([(-70, -30), (-62, -78), (-20, -104), (26, -104), (58, -84), (68, -56), (62, -36), (40, -40), (0, -44), (-40, -36)])
    p.fill(cap, col)
    # masse arriere jusqu'a la nuque, meches qui suivent avec retard
    back = X([(-62, -60), (-80, -10), (-84, 40 + sw * 3), (-74, 92 + sw * 6), (-56, 100 + sw * 8), (-48, 40), (-52, -20)])
    p.fill(back, col); p.shadow(X([(-62, -10), (-80, 40 + sw * 3), (-72, 92 + sw * 6), (-60, 40)]), sh)
    p.ink(X([(-62, -60), (-80, -10), (-84, 40 + sw * 3), (-74, 92 + sw * 6), (-56, 100 + sw * 8)]), 3.2, taper=(0.05, 0.2))
    # frange droite (coupe nette)
    bang = X([(-10, -86), (66, -78), (70, -32), (58, -30 + sw), (46, -34), (34, -30 + sw), (20, -35), (6, -31 + sw), (-8, -36), (-20, -50)])
    p.fill(bang, col); p.shadow(X([(-8, -36), (-20, -50), (10, -60), (40, -50), (66, -40), (70, -32)]), sh)
    p.ink(bang + [bang[0]], 2.6, taper=(0.02, 0.02))
    for x in (12, 30, 48):
        p.ink(X([(x, -80), (x + 2, -56), (x - 1, -36)]), 1.2, color=hi if not p.lineart else None, taper=(0.3, 0.3))
    # meche laterale devant l'oreille jusqu'au menton
    lock = X([(-34, -40), (-26, 10), (-20, 60 + sw * 4), (-12, 96 + sw * 7), (-6, 60), (-12, 10), (-18, -36)])
    p.fill(lock, col); p.ink(lock + [lock[0]], 2.4, taper=(0.02, 0.02))
    p.ink(X([(-62, -78), (-20, -104), (26, -104), (58, -84), (68, -56)]), 3.0, taper=(0.05, 0.05))
    p.ink(X([(-40, -88), (-10, -96), (20, -92)]), 2.2, color=hi if not p.lineart else None, taper=(0.3, 0.3))   # reflet
    # barrette doree rectangulaire
    p.fill(X([(-6, -80), (28, -86), (30, -76), (-4, -70)]), clip_col, closed_smooth=False)
    p.ink(X([(-6, -80), (28, -86), (30, -76), (-4, -70), (-6, -80)]), 1.8, taper=(0, 0))
    p.pop()


def hair_lavande(p, c, d, h, F, sway, col, sh, hi):
    """boucles courtes : grosses masses arrondies en C qui se chevauchent, chacune avec sa spirale"""
    s = h / 100.0
    ang = math.degrees(math.atan2(d[1], d[0])) + 90
    p.push(tuple(c), ang, s)
    def X(pts): return [(x * F, y) for x, y in pts]
    base = X([(-70, -10), (-72, -62), (-40, -100), (10, -110), (52, -96), (68, -64), (62, -40), (20, -50), (-30, -40), (-60, 10)])
    p.fill(base, col)
    clumps = [(-74, -20, 30), (-66, -66, 32), (-32, -96, 32), (8, -106, 30), (44, -92, 28), (64, -62, 24), (-82, 18, 22),
              (40, -56, 20), (8, -60, 22), (-26, -54, 22)]
    for i, (cx, cy, r) in enumerate(clumps):
        k = sway * (0.6 + 0.2 * (i % 3))
        cx2 = cx + k * (1 if cy < -40 else 0.6)
        pts = [(cx2 + math.cos(a_) * r * (1 + 0.18 * math.sin(3 * a_ + i)), cy + math.sin(a_) * r * 0.85) for a_ in np.linspace(0, 2 * math.pi, 9)[:-1]]
        p.fill(X(pts), col)
        p.shadow(X([(cx2 - r * 0.2, cy + r * 0.1), (cx2 + r * 0.7, cy + r * 0.3), (cx2 + r * 0.3, cy + r * 0.8), (cx2 - r * 0.5, cy + r * 0.6)]), sh)
        p.ink(X(pts[2:] + pts[:1]), 2.4, taper=(0.15, 0.15))
        sp = [(cx2 + math.cos(a_) * r * rr, cy + math.sin(a_) * r * rr * 0.85) for a_, rr in zip(np.linspace(-1.2, 3.6, 8), np.linspace(0.75, 0.2, 8))]
        p.ink(X(sp), 1.5, taper=(0.1, 0.4))
        p.ink(X([(cx2 - r * 0.5, cy - r * 0.5), (cx2 - r * 0.1, cy - r * 0.75)]), 1.6, color=hi if not p.lineart else None, taper=(0.3, 0.3))
    p.pop()


# ============================================================ personnage complet
PAL = {
    "noir": dict(skin="#B9825A", skin_sh="#7E5236", lip="#7C4A3E", iris="#7FB6B8", hair="#141020", hair_sh="#05040A", hair_hi="#5C6FA0",
                 cloth="#2C3B33", cloth_sh="#141D18", pants="#2C3B33", pants_sh="#141D18", gold="#E2B04A", gold_sh="#93681C",
                 boot="#141018", strap="#0E0A0E"),
    "lavande": dict(skin="#B98560", skin_sh="#7C5138", lip="#8E5CA6", iris="#86B9C4", hair="#B7A6D4", hair_sh="#7C6AA0", hair_hi="#E6DCF6",
                    cloth="#6E4C8C", cloth_sh="#3E2752", pants="#6E4C8C", pants_sh="#3E2752", gold="#E2B04A", gold_sh="#93681C",
                    boot="#4A3466", strap="#1A1020", argyle="#2A1838"),
    "stand_n": dict(skin="#3E6E66", skin_sh="#1E3E38", lip="#1E3E38", iris="#F2E27A", cloth="#24544C", cloth_sh="#0E2A26", pants="#24544C",
                    pants_sh="#0E2A26", gold="#F0C64E", gold_sh="#A07A1E", boot="#0E2A26", hair="#24544C", hair_sh="#0E2A26", hair_hi="#7FC9B8",
                    strap="#0B1E1B"),
    "stand_l": dict(skin="#D9B6F0", skin_sh="#9A72BE", lip="#6A3A92", iris="#FF5FA0", cloth="#C49AE6", cloth_sh="#7D58A8", pants="#C49AE6",
                    pants_sh="#7D58A8", gold="#F4E2FF", gold_sh="#B79AD6", boot="#7D58A8", hair="#C49AE6", hair_sh="#7D58A8", hair_hi="#FFF0FF",
                    strap="#4A2A6A", argyle="#6A3A92"),
}


def draw_character(p, P, h, who):
    """redessine TOUT le personnage pour cette pose"""
    c = PAL[who]
    J = skeleton(P, h)
    f = P["face"]
    s = h / 100.0
    expr = P.get("expr", {})
    sway = P.get("sway", 0.0)
    fistN, fistF = P.get("fistN", True), P.get("fistF", True)
    stand = who.startswith("stand")

    # --------- membres lointains (derriere le corps)
    arm(p, J, "F", h, c, who, fistF)
    leg(p, J, "F", h, c, who)

    # --------- torse
    chest, waist, pel, neck = J["chest"], J["waist"], J["pel"], J["neck"]
    cd = J["chest_dir"]; sp = J["spine"]
    nC, nW, nP = perp(cd) * f, perp(sp) * f, perp(sp) * f
    t = P.get("turn", 0.55)
    W1, W2, W3 = (0.78 + 0.34 * t) * h, (0.56 + 0.22 * t) * h, (0.62 + 0.25 * t) * h
    front = [neck + cd * -0.1 * h - nC * 0.22 * h, chest + cd * 0.3 * h - nC * W1 * 0.62, chest - nC * W1 * 0.6 + cd * -0.1 * h,
             waist - nW * W2 * 0.5, pel - nP * W3 * 0.5 + sp * 0.1 * h, pel - nP * W3 * 0.35 - sp * 0.45 * h]
    back = [neck + nC * 0.25 * h, chest + cd * 0.35 * h + nC * W1 * 0.6, chest + nC * W1 * 0.55 - cd * 0.2 * h, waist + nW * W2 * 0.55,
            pel + nP * W3 * 0.6, pel + nP * W3 * 0.45 - sp * 0.45 * h]
    torso = [tuple(q) for q in front] + [tuple(q) for q in back[::-1]]
    skin_torso = not stand
    p.fill(torso, c["skin"] if skin_torso else c["cloth"])
    p.shadow([tuple(q) for q in back[1:5]] + [tuple(waist + nW * W2 * 0.1), tuple(chest + nC * W1 * 0.15)], c["skin_sh"] if skin_torso else c["cloth_sh"])
    # abdominaux (dessines selon la flexion du tronc)
    if skin_torso:
        for k, tt in enumerate((0.15, 0.4, 0.65)):
            q = chest + (waist - chest) * (0.2 + tt * 0.9) - nC * W1 * 0.18
            p.ink([tuple(q - nW * 0.12 * h), tuple(q - nW * 0.02 * h + sp * 0.02 * h), tuple(q + nW * 0.1 * h)], 1.8 * s, taper=(0.2, 0.3))
        p.ink([tuple(chest - nC * W1 * 0.25), tuple(waist - nW * W2 * 0.15), tuple(pel - nP * W3 * 0.15 + sp * 0.2 * h)], 1.6 * s, taper=(0.3, 0.3))
        p.dot(tuple(waist - nW * W2 * 0.12 - sp * 0.15 * h), 2.6 * s)
        p.hatch([tuple(q) for q in back[2:5]] + [tuple(waist + nW * W2 * 0.2)], angle=-60, spacing=5 * s + 1, w=1.0)
    p.ink([tuple(q) for q in front], 3.0 * s, taper=(0.05, 0.05))
    p.ink([tuple(q) for q in back], 3.8 * s, taper=(0.05, 0.05))
    outfit(p, J, P, h, c, who, front, back)
    # --------- jambe proche
    leg(p, J, "N", h, c, who)
    # --------- cou
    hd = J["head_dir"]
    hc = J["head"]
    nk = [tuple(neck - perp(hd) * 0.2 * h - hd * 0.1 * h), tuple(hc - perp(hd) * 0.2 * h - hd * 0.25 * h),
          tuple(hc + perp(hd) * 0.24 * h - hd * 0.2 * h), tuple(neck + perp(hd) * 0.26 * h - hd * 0.05 * h)]
    p.fill(nk, c["skin"] if not stand else c["cloth"], closed_smooth=False)
    p.shadow([nk[1], nk[2], nk[3], tuple((V(nk[0]) + V(nk[3])) / 2)], c["skin_sh"] if not stand else c["cloth_sh"])
    p.ink([nk[0], nk[1]], 2.4 * s, taper=(0.1, 0.1)); p.ink([nk[2], nk[3]], 3.2 * s, taper=(0.1, 0.1))
    if who == "noir":
        hair_back_only = None
    face(p, hc, hd, h, f, expr, P.get("look", (0, 0)), c["skin"], c["skin_sh"], c["lip"], c["iris"], tilt=P.get("tilt", 0) * f)
    if who == "noir":
        hair_noir(p, hc, hd, h, f, sway, c["hair"], c["hair_sh"], c["hair_hi"], c["gold"])
        # boucle d'oreille carree
        ear = hc + perp(hd) * f * 0.5 * h * -1 + hd * -0.05 * h
        p.fill([tuple(ear + V(-6, 6) * s), tuple(ear + V(6, 6) * s), tuple(ear + V(6, 22) * s), tuple(ear + V(-6, 22) * s)], c["gold"], closed_smooth=False)
        p.ink([tuple(ear + V(-6, 6) * s), tuple(ear + V(6, 6) * s), tuple(ear + V(6, 22) * s), tuple(ear + V(-6, 22) * s), tuple(ear + V(-6, 6) * s)], 1.6 * s, taper=(0, 0))
    elif who == "lavande":
        hair_lavande(p, hc, hd, h, f, sway, c["hair"], c["hair_sh"], c["hair_hi"])
    else:
        stand_head(p, hc, hd, h, f, c, who)
    # --------- bras proche (devant)
    arm(p, J, "N", h, c, who, fistN)
    return J


def arm(p, J, side, h, c, who, use_fist):
    S, E, Wr = J["s" + side], J["e" + side], J["w" + side]
    far = side == "F"
    col, sh = c["cloth"], c["cloth_sh"]
    if far:
        col, sh = shade_far(col), shade_far(sh)
    chain(p, [S, E, Wr], [(0, 44), (0.15, 46), (0.4, 37), (0.5, 31), (0.62, 34), (1, 22)],
          [(0, 36), (0.25, 39), (0.48, 30), (0.6, 32), (1, 21)], col, sh, h, black=0.16)
    s = h / 100.0
    if who == "noir":            # decoupes en losange sur la manche (peau visible) + anneaux
        for t0 in (0.35, 0.7):
            m = V(S) + (V(E) - V(S)) * t0
            u = (V(E) - V(S)) / (np.linalg.norm(V(E) - V(S)) + 1e-9); n = perp(u)
            dia = [tuple(m - u * 22 * s), tuple(m + n * 11 * s), tuple(m + u * 22 * s), tuple(m - n * 11 * s)]
            p.fill(dia, c["skin"] if not far else shade_far(c["skin"]), closed_smooth=False); p.ink(dia + [dia[0]], 1.8 * s, taper=(0, 0))
    if who.startswith("stand"):  # anneaux / cristaux aux articulations
        p.dot(tuple(E), 17 * s, c["gold"]); p.dot(tuple(E), 10 * s, c["cloth_sh"])
    # manchette
    u = (V(Wr) - V(E)); u /= np.linalg.norm(u) + 1e-9
    cuff = [tuple(V(Wr) - u * 16 * s + perp(u) * 24 * s), tuple(V(Wr) + perp(u) * 22 * s), tuple(V(Wr) - perp(u) * 22 * s),
            tuple(V(Wr) - u * 16 * s - perp(u) * 24 * s)]
    p.fill(cuff, c["gold"] if who != "lavande" else c["cloth_sh"], closed_smooth=False)
    p.ink(cuff + [cuff[0]], 1.8 * s, taper=(0, 0))
    skin = c["skin"] if not far else shade_far(c["skin"])
    fist(p, Wr, J["u2" + side], h, skin, c["skin_sh"], J["face"], open_hand=not use_fist)


def leg(p, J, side, h, c, who):
    H_, K, A, T = J["h" + side], J["k" + side], J["a" + side], J["t" + side]
    far = side == "F"
    col, sh = c["pants"], c["pants_sh"]
    if far:
        col, sh = shade_far(col), shade_far(sh)
    s = h / 100.0
    chain(p, [H_, K, A], [(0, 60), (0.15, 62), (0.38, 50), (0.5, 41), (0.62, 44), (0.85, 33), (1, 26)],
          [(0, 50), (0.12, 54), (0.45, 39), (0.5, 37), (0.62, 39), (1, 24)], col, sh, h, black=0.18)
    # plis : compression au genou selon la flexion, empilement a la cheville
    bend = abs(math.degrees(math.atan2(*(V(A) - V(K))[::-1]) - math.atan2(*(V(K) - V(H_))[::-1])))
    bend = min(bend, 360 - bend)
    nf = 1 + int(bend / 35)
    for i in range(nf):
        tt = 0.88 + 0.05 * i
        a1 = side_pts(H_, K, [(tt, 36 * s)], +1)[0]; a2 = side_pts(H_, K, [(tt, 32 * s)], -1)[0]
        m = ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2 + 7 * s)
        p.ink([a1, m, a2], 1.6 * s, taper=(0.25, 0.25))
    for tt in (0.84, 0.93):
        a1 = side_pts(K, A, [(tt, 27 * s)], +1)[0]; a2 = side_pts(K, A, [(tt, 25 * s)], -1)[0]
        m = ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2 - 5 * s)
        p.ink([a1, m, a2], 1.4 * s, taper=(0.2, 0.2))
    if who == "lavande" or who == "stand_l":     # losanges (argyle) le long de la jambe
        for t0 in (0.3, 0.7):
            for (P0, P1) in ((H_, K), (K, A)):
                m = V(P0) + (V(P1) - V(P0)) * t0
                u = (V(P1) - V(P0)); u /= np.linalg.norm(u) + 1e-9; n = perp(u)
                dia = [tuple(m - u * 34 * s), tuple(m + n * 13 * s), tuple(m + u * 34 * s), tuple(m - n * 13 * s)]
                p.fill(dia, c["argyle"] if not far else shade_far(c["argyle"]), closed_smooth=False)
    if who == "noir":                            # anneaux dores le long de la jambe + chaine
        for (P0, P1, t0) in ((H_, K, 0.45), (K, A, 0.55)):
            m = V(P0) + (V(P1) - V(P0)) * t0 + perp((V(P1) - V(P0)) / (np.linalg.norm(V(P1) - V(P0)) + 1e-9)) * 24 * s
            p.dot(tuple(m), 13 * s, c["gold"]); p.dot(tuple(m), 8 * s, col); p.ink([tuple(m + V(-13, 0) * s), tuple(m + V(0, -13) * s), tuple(m + V(13, 0) * s)], 1.2 * s)
    # botte pointue
    u = V(T) - V(A); Lf = np.linalg.norm(u) + 1e-9; u /= Lf; n = perp(u)
    if n[1] > 0:
        n = -n
    q = lambda a, b: tuple(V(A) + u * a * Lf + n * b * s)
    boot = [q(-0.2, 28), q(0.3, 26), q(0.75, 12), q(1.12, 2), q(1.0, -10), q(0.4, -22), q(-0.2, -26)]
    p.fill(boot, c["boot"] if not far else shade_far(c["boot"])); p.black([q(1.12, 2), q(1.0, -10), q(0.4, -22), q(-0.2, -26), q(0.4, -14)])
    p.ink(boot + [boot[0]], 3.0 * s, taper=(0.02, 0.02))
    if who in ("noir", "lavande"):
        p.dot(q(0.15, -2), 9 * s, c["gold"]); p.dot(q(0.15, -2), 5 * s, c["boot"])


def outfit(p, J, P, h, c, who, front, back):
    s = h / 100.0
    chest, waist, pel, neck = J["chest"], J["waist"], J["pel"], J["neck"]
    cd, sp = J["chest_dir"], J["spine"]
    f = P["face"]
    nC = perp(cd) * f
    # ceinture
    bl = [tuple(V(front[4]) + sp * 0.05 * h), tuple(V(back[4]) + sp * 0.05 * h), tuple(V(back[4]) - sp * 0.1 * h), tuple(V(front[4]) - sp * 0.1 * h)]
    # pantalon : bassin
    hip = [tuple(V(front[4]) + sp * 0.06 * h), tuple(V(back[4]) + sp * 0.06 * h), tuple(V(back[5])), tuple(V(front[5]))]
    p.fill(hip, c["pants"]); p.shadow([hip[1], hip[2], tuple((V(hip[2]) + V(hip[3])) / 2), tuple((V(hip[0]) + V(hip[1])) / 2)], c["pants_sh"])
    p.ink([hip[1], hip[2]], 3.2 * s, taper=(0.05, 0.1)); p.ink([hip[0], hip[3]], 2.6 * s, taper=(0.05, 0.1))
    if not who.startswith("stand"):
        p.fill(bl, "#2A1A14" if who == "noir" else c["strap"], closed_smooth=False); p.ink(bl + [bl[0]], 2.0 * s, taper=(0, 0))
        bc = (V(bl[0]) + V(bl[3])) / 2 * 0.7 + (V(bl[1]) + V(bl[2])) / 2 * 0.3
        p.dot(tuple(bc), 17 * s, c["gold"]); p.dot(tuple(bc), 10 * s, "#2A1A14" if who == "noir" else c["strap"])
    if who == "noir":
        # veste ouverte : epaules + col montant + harnais a anneaux sur le torse nu
        sh_l = [tuple(neck + nC * 0.3 * h), tuple(J["sF"] + cd * 0.15 * h), tuple(V(back[2])), tuple(V(back[3]) + cd * 0.3 * h),
                tuple(chest + nC * 0.25 * h)]
        p.fill(sh_l, c["cloth"]); p.shadow(sh_l[1:4] + [tuple(chest + nC * 0.4 * h)], c["cloth_sh"]); p.ink(sh_l + [sh_l[0]], 3.0 * s, taper=(0.02, 0.02))
        col_ = [tuple(neck - nC * 0.25 * h - cd * 0.05 * h), tuple(neck - nC * 0.3 * h + cd * 0.32 * h), tuple(neck + nC * 0.32 * h + cd * 0.36 * h),
                tuple(neck + nC * 0.35 * h)]
        p.fill(col_, c["cloth"], closed_smooth=False); p.ink(col_ + [col_[0]], 2.4 * s, taper=(0, 0))
        p.fill([tuple(V(col_[1]) + V(4, 4) * s), tuple(V(col_[1]) + V(20, 2) * s), tuple(V(col_[1]) + V(20, 12) * s), tuple(V(col_[1]) + V(4, 14) * s)],
               c["gold"], closed_smooth=False)
        ring = chest - nC * 0.15 * h + cd * -0.05 * h
        for a_, b_ in ((neck - nC * 0.1 * h, ring), (J["sN"], ring), (ring, waist - nC * 0.2 * h + cd * 0.1 * h), (J["sF"] + cd * 0.1 * h, ring),
                       (ring, V(front[3]))):
            p.ink([tuple(a_), tuple(b_)], 7 * s, taper=(0, 0), color=c["strap"])
        p.dot(tuple(ring), 20 * s, c["gold"]); p.dot(tuple(ring), 12 * s, c["skin"]); p.ink([tuple(ring + V(-20, 0) * s), tuple(ring + V(0, -20) * s), tuple(ring + V(20, 0) * s)], 1.6 * s)
    elif who == "lavande":
        # veste courte qui couvre la poitrine, decoupe en trou de serrure, col a anneau, bretelles
        jk = [tuple(neck - nC * 0.3 * h), tuple(V(front[1])), tuple(V(front[2]) + cd * -0.05 * h), tuple(chest - nC * 0.2 * h - cd * 0.25 * h),
              tuple(chest + nC * 0.5 * h - cd * 0.3 * h), tuple(V(back[2])), tuple(V(back[1])), tuple(neck + nC * 0.3 * h)]
        p.fill(jk, c["cloth"]); p.shadow([jk[4], jk[5], jk[6], tuple(chest + nC * 0.2 * h)], c["cloth_sh"])
        hole = [tuple(chest - nC * 0.38 * h + cd * 0.35 * h), tuple(chest - nC * 0.1 * h + cd * 0.3 * h), tuple(chest - nC * 0.18 * h + cd * 0.02 * h),
                tuple(chest - nC * 0.42 * h + cd * 0.08 * h)]
        p.fill(hole, c["skin"]); p.ink(hole + [hole[0]], 2.2 * s, taper=(0.02, 0.02))
        p.ink(jk + [jk[0]], 3.0 * s, taper=(0.02, 0.02))
        for a_, b_ in ((chest - nC * 0.1 * h - cd * 0.3 * h, pel - J["spine"] * -0.1 * h - perp(sp) * f * 0.1 * h),
                       (chest + nC * 0.3 * h - cd * 0.3 * h, pel + perp(sp) * f * 0.25 * h + sp * 0.1 * h)):
            p.ink([tuple(a_), tuple(b_)], 6 * s, taper=(0, 0), color=c["strap"])
        col_ = [tuple(neck - nC * 0.26 * h), tuple(neck - nC * 0.3 * h + cd * 0.3 * h), tuple(neck + nC * 0.3 * h + cd * 0.34 * h), tuple(neck + nC * 0.3 * h)]
        p.fill(col_, c["cloth_sh"], closed_smooth=False); p.ink(col_ + [col_[0]], 2.2 * s, taper=(0, 0))
        rc = (V(col_[0]) + V(col_[1])) / 2 * 0.6 + (V(col_[2]) + V(col_[3])) / 2 * 0.4
        p.dot(tuple(rc), 12 * s, c["gold"]); p.dot(tuple(rc), 7 * s, c["cloth_sh"])
    else:
        # Stand : plastron en armure + motif
        pl = [tuple(neck - nC * 0.2 * h + cd * 0.05 * h), tuple(V(front[1])), tuple(chest - nC * 0.1 * h - cd * 0.35 * h),
              tuple(chest + nC * 0.35 * h - cd * 0.1 * h), tuple(neck + nC * 0.25 * h)]
        p.fill(pl, c["gold"] if who == "stand_n" else c["skin"]); p.ink(pl + [pl[0]], 2.4 * s, taper=(0.02, 0.02))
        p.dot(tuple(chest - nC * 0.05 * h), 13 * s, c["iris"]); p.dot(tuple(chest - nC * 0.05 * h), 6 * s, "#FFFFFF")
        if who == "stand_l":
            for k in range(3):
                m = waist + (pel - waist) * 0.3 - perp(sp) * f * (0.2 - 0.18 * k) * h
                dia = [tuple(m + sp * 0.12 * h), tuple(m + perp(sp) * 0.06 * h), tuple(m - sp * 0.12 * h), tuple(m - perp(sp) * 0.06 * h)]
                p.fill(dia, c["argyle"], closed_smooth=False)


def stand_head(p, c, d, h, F, col, who):
    """tete de Stand : masque lisse, yeux brillants, crete / cristaux"""
    s = h / 100.0
    ang = math.degrees(math.atan2(d[1], d[0])) + 90
    p.push(tuple(c), ang, s)
    def X(pts): return [(x * F, y) for x, y in pts]
    hd = X([(-56, -60), (-30, -94), (20, -96), (56, -66), (64, -20), (60, 30), (44, 70), (10, 88), (-26, 72), (-54, 20)])
    p.fill(hd, col["cloth"]); p.shadow(X([(-56, -60), (-54, 20), (-26, 72), (-10, 30), (-20, -30)]), col["cloth_sh"])
    mask = X([(10, -40), (62, -36), (66, 10), (54, 50), (24, 64), (8, 20)])
    p.fill(mask, col["skin"]); p.ink(mask + [mask[0]], 2.2, taper=(0.02, 0.02))
    p.fill(X([(28, -14), (60, -18), (58, -6), (30, -4)]), col["iris"], closed_smooth=False)        # visiere lumineuse
    p.ink(X([(28, -14), (60, -18), (58, -6), (30, -4), (28, -14)]), 2.0, taper=(0, 0))
    p.ink(X([(30, 30), (52, 28)]), 2.0, taper=(0.2, 0.2))
    p.ink(hd + [hd[0]], 3.2, taper=(0.02, 0.02))
    if who == "stand_n":            # anneaux dores aux tempes + crete
        p.dot(X([(-20, -10)])[0], 16, col["gold"]); p.dot(X([(-20, -10)])[0], 9, col["cloth_sh"])
        cr = X([(-30, -90), (-10, -150), (6, -96)]); p.fill(cr, col["gold"]); p.ink(cr + [cr[0]], 2.0, taper=(0.02, 0.02))
    else:                           # cristaux
        for base, tip in (((-40, -80), (-70, -140)), ((0, -96), (0, -160)), ((36, -84), (64, -136))):
            cr = X([(base[0] - 12, base[1]), tip, (base[0] + 12, base[1])])
            p.fill(cr, col["gold"]); p.shadow(X([tip, (base[0] + 12, base[1]), base]), col["gold_sh"]); p.ink(cr + [cr[0]], 2.0, taper=(0.02, 0.02))
    p.pop()


def shade_far(hexc, k=0.78):
    h_ = hexc.lstrip("#")
    r, g, b = (int(h_[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02X%02X%02X" % (int(r * k), int(g * k), int(b * k))
