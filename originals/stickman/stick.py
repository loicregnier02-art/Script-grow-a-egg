"""Moteur stickman : squelette (cinematique directe), katana, camera (zoom / roulis / tremblement), horizon fisheye,
trainees au pinceau, effets (flash, inversion, traits de coupe, poussiere, debris, fissures, sang, onde de choc)."""
import math
import numpy as np
import skia

FW, FH = 1920, 1080
SKY, SKY2, GROUND, GROUND2 = "#C9C9C9", "#B4B4B4", "#5C5C5C", "#4A4A4A"
HERO, FOE, FOE_FAR, BLOOD = "#0B0B0B", "#7C7C7C", "#9C9C9C", "#A8121A"
HR, SP, NECK, UA, FA, TH, SH = 21, 62, 6, 40, 38, 48, 48
CURVE = [0.0, 1e9]   # sol courbe : (centre x, rayon) mis a jour par la camera


def ground_y(x):
    cx, R = CURVE
    return (x - cx) ** 2 / (2 * R)


def C(h, a=1.0):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(255 * max(0, min(1, a))))


def vec(a, f=1):
    r = math.radians(a)
    return np.array([math.sin(r) * f, math.cos(r)])


def ease(t, k="io"):
    t = min(1.0, max(0.0, t))
    return {"io": t * t * (3 - 2 * t), "out": 1 - (1 - t) ** 3, "in": t ** 3, "lin": t, "snap": 1 - (1 - t) ** 6,
            "in4": t ** 4, "back": 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2, "hold": 0.0,
            "ex": 1 - (1 - t) ** 5, "obk": 1 + 2.3 * (t - 1) ** 3 + 1.3 * (t - 1) ** 2}[k]


NATURAL = {"io": "obk", "out": "ex", "snap": "ex"}


DEF = dict(x=0.0, y=None, face=1, rot=0.0, s=1.0, t=5.0, h=0.0, aN1=15.0, aN2=20.0, aF1=-10.0, aF2=20.0,
           lN1=10.0, lN2=5.0, lF1=-10.0, lF2=8.0, sw=0.0, sword="N")


def pose(**k):
    d = dict(DEF); d.update(k); return d


def lerp_pose(a, b, t):
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k, DEF.get(k)), b.get(k, DEF.get(k))
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and va is not None and vb is not None:
            out[k] = va + (vb - va) * t
        else:
            out[k] = vb if t >= 0.5 else va
    return out


def track(keys, f, natural=False):
    """keys = [(frame, pose_dict, ease)] -> pose interpolee. natural=True : espacement anime (claque puis glisse),
    'arc' dans la cle d'arrivee = la racine passe par un arc (hauteur en pixels)."""
    if f <= keys[0][0]:
        return dict(keys[0][1])
    for (f0, a, e), (f1, b, _) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            tr = (f - f0) / max(1e-6, f1 - f0)
            ee = NATURAL.get(e, e) if natural else e
            P = lerp_pose(a, b, ease(tr, ee))
            if b.get("arc") and isinstance(P.get("y"), (int, float)):
                P["y"] = P["y"] - b["arc"] * math.sin(math.pi * tr)
            return P
    return dict(keys[-1][1])


def skel(P):
    f, s = P["face"], P["s"]
    R = P["rot"]
    t = P["t"] + R
    pel = np.array([P["x"], 0.0 if P["y"] is None else P["y"]])
    up = vec(180 - t, f)
    down_a = -t
    J = {"pel": pel}
    J["chest"] = pel + up * SP * s
    J["sh"] = pel + up * SP * 0.86 * s
    J["neck"] = J["chest"] + up * NECK * s
    J["head"] = J["neck"] + vec(180 - t - P["h"], f) * HR * s
    for side in ("N", "F"):
        a1 = down_a + P["a" + side + "1"]; a2 = a1 + P["a" + side + "2"]
        J["e" + side] = J["sh"] + vec(a1, f) * UA * s
        J["w" + side] = J["e" + side] + vec(a2, f) * FA * s
        J["fa" + side] = a2
        l1 = down_a + P["l" + side + "1"]; l2 = l1 - P["l" + side + "2"]
        J["k" + side] = pel + vec(l1, f) * TH * s
        J["f" + side] = J["k" + side] + vec(l2, f) * SH * s
    if P["y"] is None:            # pose au sol : le pied le plus bas touche y = 0
        dy = ground_y(P["x"]) - max(J["fN"][1], J["fF"][1]) - 3 * s
        for k in J:
            if isinstance(J[k], np.ndarray):
                J[k] = J[k] + np.array([0, dy])
    if P.get("sword"):
        side = P["sword"]
        a = J["fa" + side] + P["sw"]
        d = vec(a, f)
        J["hilt0"] = J["w" + side] - d * 10 * s
        J["guard"] = J["w" + side] + d * 12 * s
        J["tip"] = J["w" + side] + d * P.get("blen", 100) * s
        J["sdir"] = d
        if P.get("dual"):
            o = "F" if side == "N" else "N"
            d2 = vec(J["fa" + o] + P.get("sw2", P["sw"]), f)
            J["sdir2"] = d2
            J["hilt02"] = J["w" + o] - d2 * 10 * s
            J["guard2"] = J["w" + o] + d2 * 12 * s
            J["tip2"] = J["w" + o] + d2 * P.get("blen", 100) * s
    return J


def _line(cv, pts, w, col, alpha=1.0):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                              StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))


def draw_katana(cv, J, s, alpha=1.0, glint=0.0):
    d = J["sdir"]; n = np.array([-d[1], d[0]])
    g, tip = J["guard"], J["tip"]
    curve = n * 4 * s
    blade = [g + n * 3 * s, g + (tip - g) * 0.5 + curve + n * 2.4 * s, tip, g + (tip - g) * 0.5 + curve - n * 1.6 * s, g - n * 2.2 * s]
    p = skia.Path(); p.moveTo(*blade[0])
    for q in blade[1:]:
        p.lineTo(*q)
    p.close()
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C("#DADADA", alpha)))
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C("#2A2A2A", alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=1.4 * s))
    _line(cv, [g + n * 1.2 * s + d * 6 * s, g + (tip - g) * 0.85 + curve * 0.6], 1.2 * s, "#FFFFFF", alpha)
    _line(cv, [J["hilt0"], g], 6.5 * s, "#111111", alpha)
    _line(cv, [g + n * 6 * s, g - n * 6 * s], 3.5 * s, "#3A3A3A", alpha)
    if glint > 0:
        q = g + (tip - g) * 0.7
        for a in (0, 90):
            v = vec(a + 45); _line(cv, [q - v * 30 * glint * s, q + v * 30 * glint * s], 2.5 * s, "#FFFFFF", alpha)


def _limb(cv, A, B, Cc, w, col, alpha=1.0, blob=0.62):
    A, B, Cc = np.asarray(A, float), np.asarray(B, float), np.asarray(Cc, float)
    ctrl = 2 * B - (A + Cc) / 2
    p = skia.Path(); p.moveTo(*A); p.quadTo(*ctrl, *Cc)
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                              StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))
    if blob:
        cv.drawCircle(*Cc, w * blob, skia.Paint(AntiAlias=True, Color=C(col, alpha)))


def draw_stick(cv, P, col=HERO, alpha=1.0, katana=True, glint=0.0):
    J = skel(P); s = P["s"]
    W = 16 * s
    order = ["F", "N"]
    far = col if col != HERO else "#1E1E1E"
    for side in order:
        c = far if side == "F" else col
        _limb(cv, J["pel"], J["k" + side], J["f" + side], W, c, alpha, 0.66)
    _limb(cv, J["pel"], J["chest"], J["neck"], W * 1.18, col, alpha, 0)
    cv.drawCircle(*J["head"], HR * s, skia.Paint(AntiAlias=True, Color=C(col, alpha)))
    if katana and P.get("sword") == "F":
        draw_katana(cv, J, s, alpha, glint)
    if katana and P.get("dual"):
        J2 = dict(J, sdir=J["sdir2"], hilt0=J["hilt02"], guard=J["guard2"], tip=J["tip2"])
        draw_katana(cv, J2, s, alpha, glint)
    _limb(cv, J["sh"], J["eF"], J["wF"], W * 0.95, far if col == HERO else col, alpha, 0.68)
    if katana and P.get("sword") == "N":
        draw_katana(cv, J, s, alpha, glint)
    _limb(cv, J["sh"], J["eN"], J["wN"], W * 0.95, col, alpha, 0.68)
    return J


# ------------------------------------------------------------------ camera et decor
def cam_apply(cv, cam):
    cx, cy, z, rot = cam[:4]
    cv.translate(FW / 2, FH / 2); cv.rotate(rot); cv.scale(z, z); cv.translate(-cx, -cy)


def background(cv, cam, ruins=True, ground_col=GROUND, sky_col=SKY):
    cv.drawRect(skia.Rect(0, 0, FW, FH), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, FH)], [C("#D6D6D6"), C(sky_col)])))
    cx, cy, z, rot = cam[:4]
    cv.save(); cam_apply(cv, cam)
    R = 5200 / z                                  # horizon courbe (fisheye) : grand cercle tangent au sol
    CURVE[0], CURVE[1] = cx, R
    if ruins:
        rng = np.random.default_rng(2)
        for k in range(-30, 30):
            x = k * 260 + rng.uniform(-60, 60)
            if abs(x - cx) > FW / z + 400:
                continue
            hgt = rng.uniform(30, 90) * min(1.0, 0.7 / z); w = rng.uniform(24, 60) * min(1.0, 0.7 / z)
            yb = ground_y(x + w / 2)
            cv.drawRect(skia.Rect(x, yb - hgt, x + w, yb + 4), skia.Paint(AntiAlias=True, Color=C("#A6A6A6")))
    cv.drawCircle(cx, R, R, skia.Paint(AntiAlias=True, Color=C(ground_col)))
    cv.drawCircle(cx, R + 30 / z, R, skia.Paint(AntiAlias=True, Color=C(GROUND2, 0.35)))
    cv.restore()


# ------------------------------------------------------------------ effets
def brush_streaks(cv, a, b, width, f, col="#FFFFFF", n=10, alpha=0.8):
    """trainee au pinceau entre deux points (direction du mouvement), brins effiles"""
    rng = np.random.default_rng(int(f * 7) % 9973)
    a, b = np.array(a, float), np.array(b, float)
    d = b - a; L = np.linalg.norm(d) + 1e-6; u = d / L; nrm = np.array([-u[1], u[0]])
    for i in range(n):
        o = rng.uniform(-width, width); s0 = rng.uniform(0, 0.4); s1 = rng.uniform(0.6, 1.0); w = rng.uniform(1.5, 5)
        p0 = a + d * s0 + nrm * o; p1 = a + d * s1 + nrm * o * 0.6
        pth = skia.Path(); pth.moveTo(*(p0 + nrm * w * 0.2)); pth.lineTo(*(p1 + nrm * w)); pth.lineTo(*(p1 - nrm * w)); pth.close()
        cv.drawPath(pth, skia.Paint(AntiAlias=True, Color=C(col, alpha * rng.uniform(0.5, 1))))


def swept(cv, tips, bases, col="#E8E8E8", alpha=0.75):
    """surface balayee par une lame entre plusieurs instants (trainee d'arc)"""
    if len(tips) < 2:
        return
    p = skia.Path(); p.moveTo(*tips[0])
    for q in tips[1:]:
        p.lineTo(*q)
    for q in bases[::-1]:
        p.lineTo(*q)
    p.close()
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha)))


def slash_line(cv, a, b, w, col="#FFFFFF", edge="#111111", alpha=1.0):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a; u = d / (np.linalg.norm(d) + 1e-6); n = np.array([-u[1], u[0]])
    p = skia.Path(); p.moveTo(*a); p.lineTo(*((a + b) / 2 + n * w)); p.lineTo(*b); p.lineTo(*((a + b) / 2 - n * w)); p.close()
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(edge, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=4))
    cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha)))


def dust(cv, c, age, n=14, seed=0, col="#BDBDBD", size=1.0, spread=1.0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = rng.uniform(math.pi, 2 * math.pi) if rng.random() < 0.8 else rng.uniform(0, math.pi)
        sp = rng.uniform(2, 7) * spread
        x = c[0] + math.cos(a) * sp * age * 1.6; y = c[1] + math.sin(a) * sp * age * 0.6 - age * 0.5
        r = (18 + rng.uniform(0, 30) + age * 1.6) * size
        al = max(0, 0.75 - age / 40)
        cv.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color=C(col, al)))


def debris(cv, c, age, n=18, seed=0, col="#1A1A1A", size=1.0):
    rng = np.random.default_rng(seed + 100)
    for i in range(n):
        vx = rng.uniform(-14, 14); vy = rng.uniform(-22, -6)
        x = c[0] + vx * age; y = c[1] + vy * age + 0.9 * age * age
        if y > c[1] + 10:
            y = c[1] + 10
        r = rng.uniform(3, 9) * size
        p = skia.Path(); p.moveTo(x - r, y); p.lineTo(x, y - r * 0.8); p.lineTo(x + r, y + r * 0.2); p.lineTo(x - r * 0.3, y + r); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col)))


def cracks(cv, c, prog, seed=0, R=260, col="#262626"):
    rng = np.random.default_rng(seed)
    for i in range(11):
        a = rng.uniform(math.pi * 1.02, math.pi * 1.98) if rng.random() < 0.3 else rng.uniform(-0.1, math.pi + 0.1)
        pts = [np.array(c, float)]
        L = R * rng.uniform(0.5, 1.0) * prog
        for k in range(5):
            a += rng.uniform(-0.4, 0.4)
            pts.append(pts[-1] + np.array([math.cos(a), math.sin(a) * 0.35]) * L / 5)
        _line(cv, pts, 4.5 * (1 - 0) , col)
    cv.drawOval(skia.Rect(c[0] - 70 * prog, c[1] - 14 * prog, c[0] + 70 * prog, c[1] + 14 * prog), skia.Paint(AntiAlias=True, Color=C("#1E1E1E")))


def blood(cv, c, age, n=26, seed=0, direction=(1, -0.4), size=1.0):
    rng = np.random.default_rng(seed + 7)
    d = np.array(direction, float); d /= np.linalg.norm(d)
    for i in range(n):
        v = d * rng.uniform(6, 22) + rng.normal(0, 5, 2)
        x = c[0] + v[0] * age; y = c[1] + v[1] * age + 0.8 * age * age
        r = rng.uniform(2, 7) * size
        cv.drawCircle(x, min(y, c[1] + 120), r, skia.Paint(AntiAlias=True, Color=C(BLOOD)))
        if age < 6:
            _line(cv, [(x, y), (x - v[0] * 1.2, y - v[1] * 1.2)], r * 1.4, BLOOD)


def blood_pool(cv, c, w, h=10):
    cv.drawOval(skia.Rect(c[0] - w, c[1] - h, c[0] + w, c[1] + h), skia.Paint(AntiAlias=True, Color=C(BLOOD)))
    rng = np.random.default_rng(abs(int(c[0])))
    for i in range(8):
        x = c[0] + rng.uniform(-w * 1.4, w * 1.4)
        cv.drawOval(skia.Rect(x - 12, c[1] - 4, x + 12, c[1] + 4), skia.Paint(AntiAlias=True, Color=C(BLOOD)))


def shockwave(cv, c, age, col="#FFFFFF", R=40):
    r = R + age * 28
    cv.drawOval(skia.Rect(c[0] - r, c[1] - r * 0.3, c[0] + r, c[1] + r * 0.3),
                skia.Paint(AntiAlias=True, Color=C(col, max(0, 0.9 - age / 14)), Style=skia.Paint.kStroke_Style, StrokeWidth=10))


def speedlines_h(cv, f, alpha=0.5, col="#FFFFFF", n=40, dy=0):
    rng = np.random.default_rng(f)
    for i in range(n):
        y = rng.uniform(0, FH); x = rng.uniform(-300, FW); L = rng.uniform(200, 900); w = rng.uniform(1, 5)
        p = skia.Path(); p.moveTo(x, y); p.lineTo(x + L, y + dy - w); p.lineTo(x + L, y + dy + w); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha * rng.uniform(0.4, 1))))


def radial_lines(cv, c, f, alpha=0.6, col="#FFFFFF", n=70):
    rng = np.random.default_rng(f // 2 + 3)
    R = math.hypot(FW, FH)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi); r0 = R * rng.uniform(0.25, 0.45); w = rng.uniform(2, 7)
        p = skia.Path(); p.moveTo(c[0] + math.cos(a) * r0, c[1] + math.sin(a) * r0)
        p.lineTo(c[0] + math.cos(a + w / R) * R, c[1] + math.sin(a + w / R) * R)
        p.lineTo(c[0] + math.cos(a - w / R) * R, c[1] + math.sin(a - w / R) * R); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha)))


def invert(arr):
    out = arr.copy(); out[..., :3] = 255 - out[..., :3]
    g = out[..., :3].mean(2, keepdims=True)
    out[..., :3] = np.where(g > 128, 245, 10).astype(np.uint8).repeat(3, 2)
    return out


def brush_band(cv, y, h, f, col="#FFFFFF", alpha=1.0):
    """bande horizontale au pinceau (image d'impact noir / blanc)"""
    rng = np.random.default_rng(f)
    for i in range(60):
        yy = y + rng.uniform(-h / 2, h / 2); x0 = rng.uniform(-100, FW * 0.3); x1 = rng.uniform(FW * 0.6, FW + 100)
        w = rng.uniform(3, 14)
        p = skia.Path(); p.moveTo(x0, yy); p.lineTo(x1, yy - w); p.lineTo(x1 + 40, yy); p.lineTo(x1, yy + w); p.close()
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(col, alpha)))


def magic_circle(cv, c, r, rot, col="#B0161E", alpha=1.0, prog=1.0):
    paint = skia.Paint(AntiAlias=True, Color=C(col, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=6)
    cv.save(); cv.translate(*c); cv.scale(1, 0.32); cv.rotate(rot)
    cv.drawCircle(0, 0, r * prog, paint); cv.drawCircle(0, 0, r * 0.82 * prog, paint)
    for k in range(8):
        a = k * math.pi / 4
        cv.drawLine(math.cos(a) * r * 0.2 * prog, math.sin(a) * r * 0.2 * prog, math.cos(a) * r * prog, math.sin(a) * r * prog, paint)
    for k in range(5):
        a1 = k * 4 * math.pi / 5; a2 = (k + 1) * 4 * math.pi / 5
        cv.drawLine(math.cos(a1) * r * 0.82 * prog, math.sin(a1) * r * 0.82 * prog, math.cos(a2) * r * 0.82 * prog, math.sin(a2) * r * 0.82 * prog, paint)
    cv.restore()


def run_cycle(ph, amp=1.0, lean=22):
    s, c = math.sin(ph * 2 * math.pi), math.cos(ph * 2 * math.pi)
    return dict(t=lean, lN1=48 * s * amp, lN2=max(0, 70 * -c) * amp + 10, lF1=-48 * s * amp, lF2=max(0, 70 * c) * amp + 10,
                aN1=-50 * s * amp, aN2=70, aF1=50 * s * amp, aF2=70, h=-6)
