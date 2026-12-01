"""Core drawing + timing toolkit (skia vector raster, anti-aliased).

Conventions
-----------
* Output 1920x1080 @ 24 fps.
* Angles in degrees, 0 = pointing DOWN (+y), 90 = pointing right (+x),
  180 = pointing up.  dirv(a) gives the unit vector.
* Timing helpers mimic an exposure sheet (Xsheet): `on(f, n)` holds a drawing
  for n frames (animation on 1s / 2s / 3s).
"""
import math
import random
import numpy as np
import skia

W, H, FPS = 1920, 1080, 24
INK = 0xFF140E16


# ------------------------------------------------------------------ colour
def C(hexstr, a=1.0):
    h = hexstr.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return skia.Color(r, g, b, int(255 * max(0, min(1, a))))


def mix(c1, c2, t):
    a = [skia.ColorGetA(c1), skia.ColorGetR(c1), skia.ColorGetG(c1), skia.ColorGetB(c1)]
    b = [skia.ColorGetA(c2), skia.ColorGetR(c2), skia.ColorGetG(c2), skia.ColorGetB(c2)]
    v = [int(x + (y - x) * t) for x, y in zip(a, b)]
    return skia.ColorSetARGB(*v)


def with_alpha(c, a):
    return skia.ColorSetARGB(int(255 * max(0, min(1, a))), skia.ColorGetR(c), skia.ColorGetG(c), skia.ColorGetB(c))


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


EASE = {
    "lin": lambda t: t,
    "in": lambda t: t * t,
    "in3": lambda t: t * t * t,
    "out": lambda t: 1 - (1 - t) ** 2,
    "out3": lambda t: 1 - (1 - t) ** 3,
    "out5": lambda t: 1 - (1 - t) ** 5,
    "io": lambda t: 3 * t * t - 2 * t * t * t,
    "io3": lambda t: 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2,
    "back": lambda t: 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2,
    "snap": lambda t: 1 - (1 - t) ** 8,          # very front-loaded (impacts)
    "hold": lambda t: 0.0,                         # stays on previous key
}


def on(f, n):
    """Exposure: hold each drawing for n frames (animation on n's)."""
    return f - (f % n)


def keys(f, ks, default_ease="io"):
    """Interpolate keyed values.  ks = [(frame, value, ease_into_next?), ...]
    value may be a number, tuple or dict of numbers."""
    if f <= ks[0][0]:
        return ks[0][1]
    for i in range(len(ks) - 1):
        f0, v0 = ks[i][0], ks[i][1]
        e = ks[i][2] if len(ks[i]) > 2 else default_ease
        f1, v1 = ks[i + 1][0], ks[i + 1][1]
        if f0 <= f < f1:
            t = EASE[e]((f - f0) / (f1 - f0))
            return blend(v0, v1, t)
    return ks[-1][1]


def blend(a, b, t):
    if isinstance(a, dict):
        out = dict(a)
        for k, v in b.items():
            out[k] = blend(a.get(k, v), v, t) if isinstance(v, (int, float, tuple, list)) else (v if t >= .5 else a.get(k, v))
        return out
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, t) for x, y in zip(a, b))
    return lerp(a, b, t)


# ------------------------------------------------------------------ geometry
def dirv(a):
    r = math.radians(a)
    return (math.sin(r), math.cos(r))


def add(p, q, s=1.0):
    return (p[0] + q[0] * s, p[1] + q[1] * s)


def perp(v):
    return (-v[1], v[0])


def catmull(points, closed=True, tension=0.5):
    """Smooth closed/open path through points (Catmull-Rom -> cubic)."""
    p = skia.Path()
    n = len(points)
    if n < 2:
        return p
    pts = list(points)
    p.moveTo(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
        k = tension / 3.0 * 2
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 2, p1[1] + (p2[1] - p0[1]) * k / 2)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 2, p2[1] - (p3[1] - p1[1]) * k / 2)
        p.cubicTo(*c1, *c2, *p2)
    if closed:
        p.close()
    return p


def poly(points, closed=True):
    p = skia.Path()
    p.moveTo(*points[0])
    for q in points[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def paint(color, stroke=None, aa=True, cap=skia.Paint.kRound_Cap, blur=0.0):
    pt = skia.Paint(AntiAlias=aa, Color=color)
    if stroke is not None:
        pt.setStyle(skia.Paint.kStroke_Style)
        pt.setStrokeWidth(stroke)
        pt.setStrokeCap(cap)
        pt.setStrokeJoin(skia.Paint.kRound_Join)
    if blur > 0:
        pt.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return pt


def shifted(path, dx, dy):
    q = skia.Path(path)
    q.offset(dx, dy)
    return q


STYLE = dict(hatch=False, hatch_density=16.0)


def hatch(cv, path, line, density=None, angle=45.0, ink=INK, cross=False):
    """Manga hatching clipped to a shadow shape (parallel ink lines)."""
    b = path.getBounds()
    if b.width() <= 0 or b.height() <= 0:
        return
    dens = density or STYLE["hatch_density"]
    gap = max(b.width(), b.height()) / dens
    cv.save()
    cv.clipPath(path, doAntiAlias=True)
    pt = paint(ink, stroke=max(line * .38, 1e-3))
    diag = b.width() + b.height()
    for a in ((angle, -angle) if cross else (angle,)):
        r = math.radians(a)
        d = (math.cos(r), math.sin(r))
        n = (-d[1], d[0])
        cx, cy = b.centerX(), b.centerY()
        k = -diag
        while k <= diag:
            p0 = (cx + n[0] * k - d[0] * diag, cy + n[1] * k - d[1] * diag)
            p1 = (cx + n[0] * k + d[0] * diag, cy + n[1] * k + d[1] * diag)
            cv.drawLine(*p0, *p1, pt)
            k += gap
    cv.restore()


def cel(cv, path, base, shade=None, light=(-1.0, -0.8), depth=9.0, line=3.0, hi=None, ink=INK):
    """Fill a shape with base colour, a hard cel shadow on the side away from
    the light, optional highlight, then an ink outline."""
    cv.drawPath(path, paint(base))
    if shade is not None and depth > 0:
        sh = skia.Op(path, shifted(path, light[0] * depth, light[1] * depth), skia.PathOp.kDifference_PathOp)
        if sh is not None:
            cv.drawPath(sh, paint(shade))
            if STYLE["hatch"] and line > 0:
                hatch(cv, sh, line)
    if hi is not None:
        h = skia.Op(path, shifted(path, -light[0] * depth * .6, -light[1] * depth * .6), skia.PathOp.kDifference_PathOp)
        if h is not None:
            cv.drawPath(h, paint(hi))
    if line > 0:
        cv.drawPath(path, paint(ink, stroke=line))


def limb_path(a, b, ra, rb, bulge=0.0, bulge_side=1, bulge_at=0.4):
    """Tapered capsule from a to b with optional muscle bulge."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(vx, vy) or 1e-3
    u = (vx / L, vy / L)
    n = perp(u)
    m = (a[0] + vx * bulge_at, a[1] + vy * bulge_at)
    rm = lerp(ra, rb, bulge_at)
    pts = []
    pts.append(add(a, n, ra))
    pts.append(add(m, n, rm + (bulge if bulge_side > 0 else bulge * .3)))
    pts.append(add(b, n, rb))
    pts.append(add(b, u, rb * .9))
    pts.append(add(b, n, -rb))
    pts.append(add(m, n, -(rm + (bulge if bulge_side < 0 else bulge * .3))))
    pts.append(add(a, n, -ra))
    pts.append(add(a, u, -ra * .9))
    return catmull(pts, True, .55)


# ------------------------------------------------------------------ text
_FONTS = {}


def font(size, path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    key = (size, path)
    if key not in _FONTS:
        tf = skia.Typeface.MakeFromFile(path)
        _FONTS[key] = skia.Font(tf, size)
    return _FONTS[key]


FONT_SUB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FONT_SFX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_JP = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"


def text_path(s, size, fpath=FONT_SFX):
    f = font(size, fpath)
    blob = skia.TextBlob.MakeFromString(s, f)
    return blob, f


def draw_text(cv, s, x, y, size, fill, outline=None, ow=0, fpath=FONT_SUB, align="center"):
    f = font(size, fpath)
    w = f.measureText(s)
    if align == "center":
        x -= w / 2
    blob = skia.TextBlob.MakeFromString(s, f)
    if outline is not None:
        cv.drawTextBlob(blob, x, y, paint(outline, stroke=ow))
    cv.drawTextBlob(blob, x, y, paint(fill))
    return w


# ------------------------------------------------------------------ image io
def surface():
    return skia.Surface(W, H)


def load_image(path):
    return skia.Image.open(path)


def np_to_image(arr):
    arr = np.ascontiguousarray(arr)
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.full(arr.shape[:2] + (1,), 255, np.uint8)], 2)
    return skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)


def image_to_np(img):
    return np.array(img.toarray(colorType=skia.kRGBA_8888_ColorType))


class Rng:
    """Deterministic per-shot randomness (stable between renders)."""

    def __init__(self, seed):
        self.r = random.Random(seed)

    def __getattr__(self, k):
        return getattr(self.r, k)
