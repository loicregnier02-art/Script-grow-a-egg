"""Effects animation (sakuga FX) + compositing helpers."""
import math
import os
import numpy as np
import skia
from .core import (W, H, C, INK, paint, poly, catmull, lerp, clamp, Rng, mix, with_alpha, font,
                   FONT_SFX, FONT_SUB, FONT_JP, np_to_image)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- BG grading
GRADES = {
    # light, mid, shadow, ink,  chroma keep
    "dusk": ("#DCCFBF", "#A89C97", "#6C6577", "#1C1620", .35),
    "stone": ("#D8D0C4", "#A49B95", "#68616F", "#1A1520", .30),
    "station": ("#B9B4A8", "#7D7A80", "#3E3C4A", "#120F16", .45),
    "station_dark": ("#7C7884", "#4C4858", "#24202E", "#0A080D", .35),
    "araki_dusk": ("#F6B28A", "#C85A8C", "#4B2A6E", "#140A1C", .25),
    "araki_teal": ("#9FE6D6", "#3E9AA8", "#22325E", "#0A0A18", .25),
    "araki_gold": ("#F7DE7A", "#D2864A", "#6B2E5A", "#170A14", .25),
    "cursed": ("#8D7A80", "#584A58", "#2A2232", "#0E0A10", .25),
}
_PLATES = {}


def plate(name, grade="dusk", root=None):
    """Posterise a Blender render into 3 cel tones + ink (anime BG look)."""
    root = root or os.path.join(HERE, "plates")
    key = (root, name, grade)
    if key in _PLATES:
        return _PLATES[key]
    cache = os.path.join(root, f"g_{name}_{grade}.png")
    if os.path.exists(cache):
        img = skia.Image.open(cache)
        _PLATES[key] = img
        return img
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(root, f"{name}.png")).convert("RGB")).astype(np.float32) / 255
    lum = a @ np.array([.3, .59, .11], np.float32)
    from PIL import ImageFilter
    L8 = Image.fromarray((lum * 255).astype(np.uint8))
    lum_s = np.asarray(L8.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.GaussianBlur(2.5))).astype(np.float32) / 255
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    light, mid, shad, ink, keep = GRADES[grade]
    pal = [np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255 for h in (light, mid, shad, ink)]
    body = lum > .24
    t1, t2 = np.percentile(lum_s[body], [30, 62])
    band = np.where(lum_s > t2, 0, np.where(lum_s > t1, 1, 2)).astype(np.uint8)
    # clean cel shapes: remove the stipple left by render noise (majority filter)
    bimg = Image.fromarray(band * 100)
    for _ in range(3):
        bimg = bimg.filter(ImageFilter.ModeFilter(9))
    band = (np.asarray(bimg) // 100).astype(np.int64)
    tint = a / np.maximum(lum_s[..., None], 1e-3)
    tint = 1 + (tint - 1) * keep
    out = np.zeros_like(a)
    for b in range(3):
        m = band == b
        out[m] = pal[b] * tint[m]
    # ink lines (Freestyle) — keep anti-aliasing by blending on darkness
    k = np.clip((.30 - lum) / .18, 0, 1)[..., None]
    out = out * (1 - k) + pal[3] * k
    # vertical atmospheric gradient (top lighter/warmer)
    yy = np.linspace(0, 1, a.shape[0], dtype=np.float32)[:, None, None]
    out = out * (0.92 + .10 * (1 - yy))
    out = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(out).save(cache)
    img = skia.Image.open(cache)
    _PLATES[key] = img
    return img


# ---------------------------------------------------------------- lines
def speed_lines(cv, f, center, r0, r1, n=90, col=INK, width=(2, 7), seed=1, alpha=1.0, on=2):
    """Radial focus lines (shuchusen).  Re-drawn every `on` frames."""
    rng = Rng(seed * 1000 + (f // on))
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        ra = rng.uniform(r0, r0 * 1.35)
        rb = r1
        w = rng.uniform(*width)
        p0 = (center[0] + math.cos(a) * ra, center[1] + math.sin(a) * ra)
        p1 = (center[0] + math.cos(a - .004 * w) * rb, center[1] + math.sin(a - .004 * w) * rb)
        p2 = (center[0] + math.cos(a + .004 * w) * rb, center[1] + math.sin(a + .004 * w) * rb)
        cv.drawPath(poly([p0, p1, p2]), paint(with_alpha(col, alpha)))


def parallel_lines(cv, f, angle, n=60, col=INK, width=(1.5, 5), seed=2, alpha=.9, rect=(0, 0, W, H), on=1, length=(200, 900)):
    """Directional speed lines (motion streaks), angle in screen degrees."""
    rng = Rng(seed * 997 + (f // on))
    d = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    x0, y0, x1, y1 = rect
    for _ in range(n):
        cx, cy = rng.uniform(x0 - 200, x1 + 200), rng.uniform(y0 - 200, y1 + 200)
        L = rng.uniform(*length)
        w = rng.uniform(*width)
        a = (cx - d[0] * L / 2, cy - d[1] * L / 2)
        b = (cx + d[0] * L / 2, cy + d[1] * L / 2)
        n_ = (-d[1] * w / 2, d[0] * w / 2)
        cv.drawPath(poly([a, (cx + n_[0], cy + n_[1]), b, (cx - n_[0], cy - n_[1])]), paint(with_alpha(col, alpha)))


# ---------------------------------------------------------------- black flash
def bolt(rng, p0, p1, jag, segs):
    pts = [p0]
    for i in range(1, segs):
        t = i / segs
        x = lerp(p0[0], p1[0], t) + rng.uniform(-jag, jag)
        y = lerp(p0[1], p1[1], t) + rng.uniform(-jag, jag)
        pts.append((x, y))
    pts.append(p1)
    return pts


def black_flash(cv, f, center, radius, strength=1.0, seed=7, on=1, glow="#E0102A", mid="#FF3A3A"):
    """Black lightning with a coloured aura (glow/mid) + space distortion."""
    if strength <= 0:
        return
    rng = Rng(seed * 31 + f // on)
    n = int(6 + 10 * strength)
    for i in range(n):
        a = rng.uniform(0, math.tau)
        r = radius * rng.uniform(.5, 1.25) * (0.6 + .4 * strength)
        p0 = (center[0] + math.cos(a) * radius * .08, center[1] + math.sin(a) * radius * .08)
        p1 = (center[0] + math.cos(a) * r, center[1] + math.sin(a) * r)
        pts = bolt(rng, p0, p1, radius * .09, 7)
        path = poly(pts, closed=False)
        w = rng.uniform(6, 16) * strength
        cv.drawPath(path, paint(with_alpha(C(glow), .85 * strength), stroke=w * 2.6, blur=w * .9))
        cv.drawPath(path, paint(C(mid), stroke=w * 1.3))
        cv.drawPath(path, paint(C("#050206"), stroke=w * .75))
        # forks
        if rng.random() < .6:
            k = rng.randint(2, 5)
            q = pts[k]
            b = a + rng.uniform(-.9, .9)
            q1 = (q[0] + math.cos(b) * r * .35, q[1] + math.sin(b) * r * .35)
            fp = poly(bolt(rng, q, q1, radius * .05, 4), closed=False)
            cv.drawPath(fp, paint(C(mid), stroke=w * .8))
            cv.drawPath(fp, paint(C("#050206"), stroke=w * .4))


def sparks(cv, f, center, radius, count, seed=3, col="#FF2A3A", t=0.0):
    rng = Rng(seed)
    for i in range(count):
        a = rng.uniform(0, math.tau)
        sp = rng.uniform(.4, 1.0)
        life = rng.uniform(.5, 1)
        tt = t / life
        if tt > 1:
            continue
        r = radius * sp * (tt ** .6)
        p = (center[0] + math.cos(a) * r, center[1] + math.sin(a) * r + 120 * tt * tt)
        L = 26 * (1 - tt) + 4
        q = (p[0] - math.cos(a) * L, p[1] - math.sin(a) * L)
        cv.drawLine(*p, *q, paint(with_alpha(C(col), 1 - tt), stroke=4 * (1 - tt) + 1))


# ---------------------------------------------------------------- smoke / dust
class Smoke:
    """Cel-shaded billowing smoke made of drifting puffs (2 tones + ink)."""

    def __init__(self, seed, n, rect, size=(60, 160), drift=(0.6, -0.4), base="#2B2030", shade="#140E18", light="#4A3646", swirl=0.0):
        rng = Rng(seed)
        self.p = []
        x0, y0, x1, y1 = rect
        for _ in range(n):
            self.p.append(dict(x=rng.uniform(x0, x1), y=rng.uniform(y0, y1), r=rng.uniform(*size),
                               ph=rng.uniform(0, 6.28), sp=rng.uniform(.5, 1.5)))
        self.drift, self.base, self.shade, self.light, self.swirl = drift, C(base), C(shade), C(light), swirl

    def draw(self, cv, f, alpha=1.0, grow=0.0, on=2, ink=True):
        f = f - f % on
        path = skia.Path()
        for q in self.p:
            x = q["x"] + self.drift[0] * f * q["sp"] + math.sin(f * .05 + q["ph"]) * 14 * (1 + self.swirl)
            y = q["y"] + self.drift[1] * f * q["sp"] + math.cos(f * .04 + q["ph"]) * 10 * (1 + self.swirl)
            r = q["r"] * (1 + grow * f / 24) * (1 + .08 * math.sin(f * .09 + q["ph"]))
            path.addCircle(x, y, r)
        path.setFillType(skia.PathFillType.kWinding)
        u = skia.Op(path, skia.Path(), skia.PathOp.kUnion_PathOp) or path
        cv.saveLayerAlpha(None, int(255 * alpha))
        cv.drawPath(u, paint(self.base))
        sh = skia.Op(u, _sh(u, -18, -22), skia.PathOp.kDifference_PathOp)
        if sh:
            cv.drawPath(sh, paint(self.shade))
        hi = skia.Op(u, _sh(u, 14, 18), skia.PathOp.kDifference_PathOp)
        if hi:
            cv.drawPath(hi, paint(self.light))
        if ink:
            cv.drawPath(u, paint(INK, stroke=3))
        cv.restore()


def _sh(p, dx, dy):
    q = skia.Path(p)
    q.offset(dx, dy)
    return q


def dust_burst(cv, f, f0, center, scale=1.0, seed=5, col="#C9BFB2", shade="#8E8590", dirx=0.0, n=14):
    t = (f - f0) / 24.0
    if t < 0 or t > 1.6:
        return
    rng = Rng(seed)
    path = skia.Path()
    for i in range(n):
        a = rng.uniform(math.pi * 1.0, math.pi * 2.0) if dirx == 0 else rng.uniform(-.6, .6) + (0 if dirx > 0 else math.pi)
        sp = rng.uniform(120, 320) * scale
        r0 = rng.uniform(30, 70) * scale
        e = 1 - (1 - min(t, 1)) ** 3
        x = center[0] + math.cos(a) * sp * e
        y = center[1] + math.sin(a) * sp * e * .55
        path.addCircle(x, y, r0 * (0.6 + 1.3 * e))
    u = skia.Op(path, skia.Path(), skia.PathOp.kUnion_PathOp) or path
    al = clamp(1.4 - t) * .75
    cv.saveLayerAlpha(None, int(255 * al))
    cv.drawPath(u, paint(C(col)))
    s = skia.Op(u, _sh(u, -16 * scale, -16 * scale), skia.PathOp.kDifference_PathOp)
    if s:
        cv.drawPath(s, paint(C(shade)))
    cv.drawPath(u, paint(INK, stroke=2.5))
    cv.restore()


class Debris:
    """Ballistic stone chunks / crystal shards with spin, cel shading, ink."""

    def __init__(self, seed, n, origin, vel=(0, -900), spread=(900, 500), size=(10, 40), grav=2600,
                 col="#B3AAA2", shade="#6E6672", shard=False):
        rng = Rng(seed)
        self.items = []
        for _ in range(n):
            k = rng.randint(4, 6) if not shard else 4
            pts = []
            for j in range(k):
                a = j / k * math.tau + rng.uniform(-.3, .3)
                r = rng.uniform(.6, 1.0) * (1.0 if not shard else (1.9 if j % 2 == 0 else .45))
                pts.append((math.cos(a) * r, math.sin(a) * r))
            self.items.append(dict(pts=pts, s=rng.uniform(*size), vx=vel[0] + rng.uniform(-spread[0], spread[0]),
                                   vy=vel[1] + rng.uniform(-spread[1], spread[1] * .4), rot=rng.uniform(0, 360),
                                   vr=rng.uniform(-720, 720)))
        self.o, self.g, self.col, self.shade = origin, grav, C(col), C(shade)

    def draw(self, cv, t, floor=None, drag=.9):
        if t < 0:
            return
        for it in self.items:
            x = self.o[0] + it["vx"] * t * drag
            y = self.o[1] + it["vy"] * t + .5 * self.g * t * t
            if floor is not None and y > floor:
                y = floor
            cv.save()
            cv.translate(x, y)
            cv.rotate(it["rot"] + it["vr"] * t)
            s = it["s"]
            p = poly([(px * s, py * s) for px, py in it["pts"]])
            cv.drawPath(p, paint(self.col))
            cv.drawPath(poly([(0, 0)] + [(px * s, py * s) for px, py in it["pts"][:2]]), paint(self.shade))
            cv.drawPath(p, paint(INK, stroke=2.2))
            cv.restore()


def shockwave(cv, f, f0, center, rmax, dur=10, col="#FFFFFF", width=18, squash=.45):
    t = (f - f0) / dur
    if t < 0 or t > 1:
        return
    e = 1 - (1 - t) ** 3
    r = rmax * e
    rect = skia.Rect.MakeLTRB(center[0] - r, center[1] - r * squash, center[0] + r, center[1] + r * squash)
    cv.drawOval(rect, paint(with_alpha(C(col), 1 - t), stroke=width * (1 - t) + 2))
    cv.drawOval(rect, paint(with_alpha(INK, (1 - t) * .8), stroke=2))


def cracks(cv, center, radius, seed=9, n=9, width=4, progress=1.0):
    rng = Rng(seed)
    for i in range(n):
        a = i / n * math.tau + rng.uniform(-.3, .3)
        pts = [center]
        r = 0
        steps = 5
        for k in range(steps):
            r += radius / steps * rng.uniform(.7, 1.3)
            if r / radius > progress:
                break
            a += rng.uniform(-.35, .35)
            pts.append((center[0] + math.cos(a) * r, center[1] + math.sin(a) * r))
        if len(pts) > 1:
            cv.drawPath(poly(pts, closed=False), paint(INK, stroke=width))


# ---------------------------------------------------------------- impact frames
def impact_frame(arr, mode=0, red=False):
    """Classic B/W (or inverted) impact frame from a rendered frame (numpy RGBA)."""
    rgb = arr[..., :3].astype(np.float32)
    lum = rgb @ np.array([.3, .59, .11], np.float32)
    if mode == 0:     # inverted: dark shapes become white on black
        v = np.where(lum < 110, 255, 0).astype(np.uint8)
    else:
        v = np.where(lum < 110, 0, 255).astype(np.uint8)
    out = np.stack([v, v, v, np.full_like(v, 255)], -1)
    if red:
        m = v > 128
        out[m, 1] = (out[m, 1] * .15).astype(np.uint8)
        out[m, 2] = (out[m, 2] * .2).astype(np.uint8)
    return out


def chroma_shift(arr, px):
    if px <= 0:
        return arr
    out = arr.copy()
    out[..., 0] = np.roll(arr[..., 0], px, 1)
    out[..., 2] = np.roll(arr[..., 2], -px, 1)
    return out


# ---------------------------------------------------------------- lettering
def sfx(cv, text, x, y, size, t, angle=-8, fill="#F4F1EA", out="#120C14", ow=None, skew=-.25, pop=True,
        fpath=FONT_SFX, jitter=0, seed=0, f=0):
    """Onomatopoeia: pops in (overshoot) then holds, slight shake."""
    if t < 0:
        return
    s = 1.0
    if pop:
        s = 1.6 - .6 * min(1, t / .15) if t < .15 else 1.0 + .03 * math.sin(t * 40) * max(0, 1 - t)
    rng = Rng(seed + f // 2)
    jx, jy = (rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter)) if jitter else (0, 0)
    fnt = font(size, fpath)
    w = fnt.measureText(text)
    blob = skia.TextBlob.MakeFromString(text, fnt)
    cv.save()
    cv.translate(x + jx, y + jy)
    cv.rotate(angle)
    cv.scale(s, s)
    cv.skew(skew, 0)
    ow = ow or size * .16
    cv.drawTextBlob(blob, -w / 2, size * .35, paint(C(out), stroke=ow * 1.0))
    cv.drawTextBlob(blob, -w / 2, size * .35, paint(C(fill)))
    cv.restore()


def subtitle(cv, text, t, dur):
    """Bottom subtitle with soft fade (French)."""
    if t < 0 or t > dur:
        return
    a = clamp(min(t / .12, (dur - t) / .12))
    lines = text.split("\n")
    size = 46
    y = H - 70 - (len(lines) - 1) * 58
    for ln in lines:
        fnt = font(size, FONT_SUB)
        w = fnt.measureText(ln)
        blob = skia.TextBlob.MakeFromString(ln, fnt)
        cv.drawTextBlob(blob, W / 2 - w / 2, y, paint(with_alpha(INK, a), stroke=9))
        cv.drawTextBlob(blob, W / 2 - w / 2, y, paint(with_alpha(C("#FFF8EC"), a)))
        y += 58


def letterbox(cv, h=0):
    if h > 0:
        cv.drawRect(skia.Rect.MakeXYWH(0, 0, W, h), paint(C("#000000")))
        cv.drawRect(skia.Rect.MakeXYWH(0, H - h, W, h), paint(C("#000000")))


def vignette(cv, strength=.55, col="#0A0610"):
    sh = skia.GradientShader.MakeRadial((W / 2, H / 2), W * .75, [with_alpha(C(col), 0), with_alpha(C(col), strength)],
                                        [0.45, 1.0])
    p = skia.Paint(Shader=sh)
    cv.drawRect(skia.Rect.MakeWH(W, H), p)


def grade_overlay(cv, top="#F6D9B8", bottom="#3A2A44", alpha=.18, mode=skia.BlendMode.kSoftLight):
    sh = skia.GradientShader.MakeLinear([(0, 0), (0, H)], [with_alpha(C(top), alpha), with_alpha(C(bottom), alpha)])
    p = skia.Paint(Shader=sh)
    p.setBlendMode(mode)
    cv.drawRect(skia.Rect.MakeWH(W, H), p)


def grain(arr, f, amount=6):
    rng = np.random.default_rng(f)
    n = rng.integers(-amount, amount + 1, size=arr.shape[:2], dtype=np.int16)[..., None]
    out = arr.astype(np.int16)
    out[..., :3] += n
    return np.clip(out, 0, 255).astype(np.uint8)


def shake(f, f0, amp, dur=10, seed=11):
    t = f - f0
    if t < 0 or t > dur:
        return (0.0, 0.0)
    rng = Rng(seed * 100 + f)
    k = (1 - t / dur) ** 2
    return (rng.uniform(-amp, amp) * k, rng.uniform(-amp, amp) * k)
