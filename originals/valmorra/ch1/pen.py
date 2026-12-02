"""Plume 2D : traits a pleins et delies (G-pen), aplats lisses, ombres noires decoupees, hachures.
Tout est dessine a la main (points places par l'auteur), lisse en Catmull-Rom."""
import math
import numpy as np
import skia


def C(h, a=1.0):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(255 * a))


def smooth(pts, closed=False, n=8):
    P = [np.array(p, float) for p in pts]
    if len(P) < 3:
        return np.array(P)
    out = []
    N = len(P)
    rng = range(N) if closed else range(N - 1)
    for i in rng:
        p0 = P[(i - 1) % N] if closed else P[max(i - 1, 0)]
        p1, p2 = P[i], P[(i + 1) % N]
        p3 = P[(i + 2) % N] if closed else P[min(i + 2, N - 1)]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


def path_of(poly, closed=True):
    p = skia.Path()
    p.moveTo(*poly[0])
    for q in poly[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


class Pen:
    def __init__(self, W, H, line="#1A1016", lineart=False):
        self.W, self.H = W, H
        self.surf = skia.Surface(W, H)
        self.cv = self.surf.getCanvas()
        self.line = line
        self.lineart = lineart   # True : version crayon (aplats blancs, pas d'ombres couleur)
        self.xf = [np.eye(3)]

    # ---------------- transformations locales (pour dessiner une piece dans son repere)
    def push(self, origin=(0, 0), rot=0.0, scale=1.0):
        c, s = math.cos(math.radians(rot)) * scale, math.sin(math.radians(rot)) * scale
        M = np.array([[c, -s, origin[0]], [s, c, origin[1]], [0, 0, 1]])
        self.xf.append(self.xf[-1] @ M)

    def pop(self):
        self.xf.pop()

    def T(self, pts):
        P = np.asarray(pts, float)
        M = self.xf[-1]
        return (P @ M[:2, :2].T) + M[:2, 2]

    @property
    def k(self):
        M = self.xf[-1]
        return math.sqrt(abs(np.linalg.det(M[:2, :2])))

    # ---------------- primitives
    def fill(self, pts, color, closed_smooth=True, n=8):
        if self.lineart:
            color = "#FFFFFF" if color not in ("ink",) else self.line
        poly = smooth(self.T(pts), closed=True, n=n) if closed_smooth else self.T(pts)
        self.cv.drawPath(path_of(poly), skia.Paint(AntiAlias=True, Color=C(self.line if color == "ink" else color)))
        return poly

    def shadow(self, pts, color, n=8):
        """ombre de couleur (ton plus sombre) - absente de la version trait"""
        if self.lineart:
            return
        poly = smooth(self.T(pts), closed=True, n=n)
        self.cv.drawPath(path_of(poly), skia.Paint(AntiAlias=True, Color=C(color)))

    def black(self, pts, n=8):
        """ombre noire gekiga (presente aussi au trait, comme un aplat noir encre)"""
        poly = smooth(self.T(pts), closed=True, n=n)
        self.cv.drawPath(path_of(poly), skia.Paint(AntiAlias=True, Color=C(self.line)))

    def ink(self, pts, w=3.0, w0=None, w1=None, taper=(0.18, 0.25), color=None, n=10, a=1.0):
        """trait a pleins et delies : epaisseur max au milieu, pointes effilees"""
        P = smooth(self.T(pts), closed=False, n=n)
        if len(P) < 2:
            return
        w = w * self.k
        d = np.diff(P, axis=0)
        L = np.concatenate([[0], np.cumsum(np.hypot(d[:, 0], d[:, 1]))])
        t = L / (L[-1] + 1e-9)
        ts, te = taper
        prof = np.ones_like(t)
        if ts > 0:
            prof = np.minimum(prof, np.clip(t / ts, 0, 1) ** 0.7)
        if te > 0:
            prof = np.minimum(prof, np.clip((1 - t) / te, 0, 1) ** 0.7)
        a0 = (w0 if w0 is not None else w * 0.15) * (1 if w0 is None else self.k)
        a1 = (w1 if w1 is not None else w * 0.15) * (1 if w1 is None else self.k)
        base = a0 + (a1 - a0) * t
        width = np.maximum(base, w * prof) / 2
        tang = np.gradient(P, axis=0)
        tn = tang / (np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9)
        nrm = np.stack([-tn[:, 1], tn[:, 0]], 1)
        left = P + nrm * width[:, None]
        right = P - nrm * width[:, None]
        poly = np.vstack([left, right[::-1]])
        self.cv.drawPath(path_of(poly), skia.Paint(AntiAlias=True, Color=C(color or self.line, a)))

    def hatch(self, region, angle=45, spacing=7, w=1.4, cross=False, color=None, jitter=0.0, a=1.0):
        """hachures paralleles decoupees dans une forme (style manga)"""
        poly = smooth(self.T(region), closed=True, n=8)
        clip = path_of(poly)
        self.cv.save()
        self.cv.clipPath(clip, doAntiAlias=True)
        x0, y0 = poly.min(0); x1, y1 = poly.max(0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        R = math.hypot(x1 - x0, y1 - y0)
        paint = skia.Paint(AntiAlias=True, Color=C(color or self.line, a), StrokeWidth=w * self.k, Style=skia.Paint.kStroke_Style,
                           StrokeCap=skia.Paint.kRound_Cap)
        rng = np.random.default_rng(int(cx * 7 + cy))
        for ang in ([angle, angle + 90] if cross else [angle]):
            r = math.radians(ang)
            dx, dy = math.cos(r), math.sin(r)
            nx, ny = -dy, dx
            k = -R
            while k <= R:
                j = rng.uniform(-jitter, jitter) if jitter else 0
                ox, oy = cx + nx * (k + j), cy + ny * (k + j)
                self.cv.drawLine(ox - dx * R, oy - dy * R, ox + dx * R, oy + dy * R, paint)
                k += spacing * self.k
        self.cv.restore()

    def dot(self, p, r, color=None):
        q = self.T([p])[0]
        self.cv.drawCircle(q[0], q[1], r * self.k, skia.Paint(AntiAlias=True, Color=C(color or self.line)))

    def save(self, path):
        self.surf.makeImageSnapshot().save(path)

    def array(self):
        return np.array(self.surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
