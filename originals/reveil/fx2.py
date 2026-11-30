"""Effects specific to "Le réveil": cursed calligraphy ink, seal, ash,
flickering station lights, floating dust motes."""
import math
import os
import sys
import skia

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jjk256"))
from anim.core import W, H, C, INK, paint, poly, catmull, lerp, clamp, Rng, with_alpha, EASE  # noqa: E402

INK_COL = "#0B0A12"
INK_SHEEN = "#3B5C78"
GLOW = "#8FEFFF"


def _bezier(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def brush_stroke(cv, p0, ctrl, p1, width, reveal=1.0, fade=1.0, seed=1, glow=0.0, splatter=True):
    """Calligraphic brush stroke along a quadratic curve: pressure swell,
    dry-brush tail, ink splatter.  reveal 0..1 draws it progressively."""
    if reveal <= 0 or fade <= 0:
        return
    rng = Rng(seed)
    n = 28
    m = max(2, int(n * reveal))
    left, right = [], []
    for i in range(m + 1):
        t = i / n
        p = _bezier(p0, ctrl, p1, t)
        q = _bezier(p0, ctrl, p1, min(1, t + 1e-3))
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        press = math.sin(math.pi * min(1, t * 1.15)) ** .6 * (1 - .55 * t) + .08
        w = width * press * (1 + rng.uniform(-.06, .06))
        left.append((p[0] + nx * w, p[1] + ny * w))
        right.append((p[0] - nx * w * .8, p[1] - ny * w * .8))
    path = poly(left + right[::-1])
    if glow > 0:
        cv.drawPath(path, paint(with_alpha(C(GLOW), .55 * glow * fade), blur=width * .9))
    cv.drawPath(path, paint(with_alpha(C(INK_COL), fade)))
    # sheen + dry-brush streaks
    sheen = [(a[0] * .7 + b[0] * .3, a[1] * .7 + b[1] * .3) for a, b in zip(left, right)]
    cv.drawPath(poly(sheen, closed=False), paint(with_alpha(C(INK_SHEEN), .55 * fade), stroke=max(1.5, width * .08)))
    for k in range(4):
        off = rng.uniform(-.5, .5)
        tail = [(a[0] * (.5 + off * .5) + b[0] * (.5 - off * .5), a[1] * (.5 + off * .5) + b[1] * (.5 - off * .5))
                for a, b in zip(left[int(m * .7):], right[int(m * .7):])]
        if len(tail) > 1:
            cv.drawPath(poly(tail, closed=False), paint(with_alpha(C("#F2F0EA"), .25 * fade), stroke=1.4))
    if splatter and reveal > .6:
        for k in range(10):
            t = rng.uniform(.3, 1.0) * reveal
            p = _bezier(p0, ctrl, p1, t)
            r = rng.uniform(2, width * .18)
            cv.drawCircle(p[0] + rng.uniform(-width * 1.6, width * 1.6), p[1] + rng.uniform(-width * 1.6, width * 1.6), r,
                          paint(with_alpha(C(INK_COL), fade)))


def ink_drops(cv, f, origin, n=8, seed=3, rise=1.0):
    """Ink droplets floating up from the fingertips (levitating, cursed)."""
    rng = Rng(seed)
    for i in range(n):
        ph = rng.uniform(0, 6.28)
        sp = rng.uniform(.6, 1.4)
        t = ((f * .02 * sp + rng.random()) % 1.0)
        x = origin[0] + rng.uniform(-60, 60) + math.sin(f * .08 + ph) * 12
        y = origin[1] - t * 220 * rise
        r = rng.uniform(4, 10) * (1 - t * .6)
        a = math.sin(math.pi * t)
        cv.drawOval(skia.Rect.MakeXYWH(x - r, y - r * 1.3, r * 2, r * 2.6), paint(with_alpha(C(INK_COL), a)))
        cv.drawCircle(x - r * .3, y - r * .4, r * .3, paint(with_alpha(C(INK_SHEEN), a)))


def ink_smoke(cv, f, center, radius, strength=1.0, seed=5):
    """Rising ink aura: dark brush wisps spiralling upward."""
    rng = Rng(seed)
    for i in range(14):
        ph = rng.uniform(0, 6.28)
        t = ((f * .025 + i / 14) % 1.0)
        a = ph + t * 2.5
        r = radius * (0.5 + .5 * rng.random())
        x = center[0] + math.cos(a) * r * (1 - t * .4)
        y = center[1] - t * radius * 2.0
        p0 = (x, y)
        p1 = (x + math.cos(a + 1.2) * 40, y - 60)
        p2 = (x + math.cos(a + 2.0) * 20, y - 120)
        brush_stroke(cv, p0, p1, p2, 9 * strength * (1 - t), 1.0, math.sin(math.pi * t) * strength, seed=i + seed * 31,
                     splatter=False)


def seal(cv, center, R, reveal, f, glow=1.0, rot=0.0):
    """Cursed calligraphy seal: a brushed circle (ensō) + abstract glyph strokes."""
    if reveal <= 0:
        return
    cx, cy = center
    cv.save()
    cv.translate(cx, cy)
    cv.rotate(rot)
    pulse = .8 + .2 * math.sin(f * .5)
    circ = clamp(reveal / .6)
    segs = 6
    for k in range(segs):
        if k / segs > circ:
            break
        a0 = -math.pi / 2 + k / segs * math.tau * .94
        a1 = a0 + math.tau * .94 / segs * min(1, (circ - k / segs) * segs)
        am = (a0 + a1) / 2
        p0 = (math.cos(a0) * R, math.sin(a0) * R)
        p1 = (math.cos(a1) * R, math.sin(a1) * R)
        c = (math.cos(am) * R * 1.08, math.sin(am) * R * 1.08)
        brush_stroke(cv, p0, c, p1, 18 + 6 * math.sin(k), 1.0, 1.0, seed=k + 11, glow=glow * pulse, splatter=False)
    g = clamp((reveal - .55) / .45)
    glyphs = [((-.45, -.35), (-.05, -.55), (.35, -.30)), ((-.35, .05), (0, -.08), (.40, .12)),
              ((-.05, -.55), (.10, 0), (-.10, .55)), ((-.40, .40), (.05, .25), (.45, .48))]
    for i, (a, b, c) in enumerate(glyphs):
        r = clamp(g * len(glyphs) - i)
        if r > 0:
            brush_stroke(cv, (a[0] * R, a[1] * R), (b[0] * R, b[1] * R), (c[0] * R, c[1] * R), 14, r, 1.0, seed=40 + i,
                         glow=glow * pulse, splatter=False)
    cv.restore()


class Ash:
    """Body dissolving into ash flakes drifting upward."""

    def __init__(self, seed, n, region):
        rng = Rng(seed)
        x0, y0, x1, y1 = region
        self.p = [dict(x=rng.uniform(x0, x1), y=rng.uniform(y0, y1), s=rng.uniform(4, 13), ph=rng.uniform(0, 6.28),
                       vy=rng.uniform(60, 180), vx=rng.uniform(-40, 70), t0=rng.uniform(0, .8)) for _ in range(n)]

    def draw(self, cv, t):
        for q in self.p:
            tt = t - q["t0"]
            if tt <= 0:
                continue
            a = clamp(1.2 - tt * .7)
            if a <= 0:
                continue
            x = q["x"] + q["vx"] * tt + math.sin(tt * 3 + q["ph"]) * 18
            y = q["y"] - q["vy"] * tt
            s = q["s"] * (1 - tt * .25)
            cv.save()
            cv.translate(x, y)
            cv.rotate(tt * 200 + q["ph"] * 50)
            col = C("#2A2830") if q["ph"] > 2 else C("#8C8782")
            cv.drawPath(poly([(-s, 0), (0, -s * .5), (s, 0), (0, s * .6)]), paint(with_alpha(col, a)))
            cv.restore()
            if q["ph"] < 1.0:   # glowing embers
                cv.drawCircle(x, y, 3, paint(with_alpha(C(GLOW), a * .8), blur=3))


def motes(cv, f, n=60, seed=2, alpha=.5):
    rng = Rng(seed)
    for i in range(n):
        x = (rng.uniform(0, W) + f * rng.uniform(-.4, .6)) % W
        y = (rng.uniform(0, H) + math.sin(f * .03 + i) * 20 - f * rng.uniform(.05, .3)) % H
        r = rng.uniform(1, 3.2)
        cv.drawCircle(x, y, r, paint(with_alpha(C("#F4E6C8"), alpha * rng.uniform(.3, 1))))


def flicker(cv, f, seed=9, base=.0, amount=.35, steady_after=None):
    """Old station neon: random dips in brightness (overlay darkness)."""
    rng = Rng(seed * 1000 + f // 2)
    a = base
    if steady_after is None or f < steady_after:
        r = rng.random()
        if r < .12:
            a += amount
        elif r < .2:
            a += amount * .5
    if a > 0:
        cv.drawRect(skia.Rect.MakeWH(W, H), paint(with_alpha(C("#05040A"), a)))


def lamp_burst(cv, f, f0, points, seed=4):
    """Ceiling lamps exploding into sparks at the impact."""
    t = (f - f0) / 24
    if t < 0 or t > 1.2:
        return
    rng = Rng(seed)
    for (x, y) in points:
        for k in range(14):
            a = rng.uniform(0, math.pi)
            sp = rng.uniform(200, 600)
            px = x + math.cos(a) * sp * t
            py = y + math.sin(a) * sp * t * .5 + 900 * t * t
            cv.drawLine(px, py, px - math.cos(a) * 18, py - math.sin(a) * 9 - 20 * t, paint(with_alpha(C("#FFE2A0"), 1 - t / 1.2), stroke=3))
