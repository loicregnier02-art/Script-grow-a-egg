#!/usr/bin/env python3
"""Pro VFX textures for anime / battlegrounds effects (PNG RGBA, premade colours or white for tinting).

  python3 vfx_textures.py OUT_DIR [name ...] [--palette red|blue|purple|gold|white|green|dark] [--size 512]
  python3 vfx_textures.py OUT_DIR --sheet          contact sheet of everything (look at it!)

Coloured textures (slash, fire, impact, lightning, aura, magic_circle) are painted with a multi-stop
palette: dark rim -> saturated body -> white-hot core. That layering is what makes effects read as
"real VFX" instead of flat blobs. White textures (wind, smoke, dust, sparkle, glow, ring) are meant
to be tinted in Roblox (ParticleEmitter.Color) and keep soft, broken-up edges via fbm noise.
Flipbooks are 4x4 grids -> ParticleEmitter.FlipbookLayout = Grid4x4, FlipbookMode = OneShot.
"""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PALETTES = {  # rim (dark) -> body -> hot -> core (white)
    'red':    ['#1a0004', '#9e0016', '#ff2a3c', '#ffb0a0', '#ffffff'],
    'blue':   ['#000818', '#0a2a9e', '#1f8bff', '#9fe8ff', '#ffffff'],
    'purple': ['#0a0014', '#45007a', '#a03dff', '#e2b8ff', '#ffffff'],
    'gold':   ['#1a0a00', '#a84a00', '#ff9d1a', '#ffe58a', '#ffffff'],
    'green':  ['#001a08', '#00782e', '#22ff6a', '#bfffcf', '#ffffff'],
    'white':  ['#202024', '#8a8a96', '#d8d8e4', '#f4f4ff', '#ffffff'],
    'dark':   ['#000000', '#0c0014', '#2a0a3a', '#6a2a8a', '#c8a0ff'],
    'fire':   ['#1a0000', '#8a0a00', '#ff4a00', '#ffb800', '#fffbe0'],
}

def hx(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

def ramp(v, stops):
    """v in 0..1 -> RGB through evenly spaced colour stops."""
    cols = np.array([hx(s) for s in stops]); v = np.clip(v, 0, 1) * (len(cols) - 1)
    i = np.clip(v.astype(int), 0, len(cols) - 2); f = (v - i)[..., None]
    return cols[i] * (1 - f) + cols[i + 1] * f

class Canvas:
    def __init__(self, S):
        self.S = S; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
        self.x = (x - (S - 1) / 2) / (S / 2); self.y = (y - (S - 1) / 2) / (S / 2)
        self.r = np.hypot(self.x, self.y); self.a = np.arctan2(self.y, self.x)

def fbm(S, octaves=5, seed=0, base=4):
    """Fractal value noise 0..1 (tileable enough for VFX breakup)."""
    rng = np.random.default_rng(seed); out = np.zeros((S, S), np.float32); amp = 1; tot = 0
    for o in range(octaves):
        n = base * 2 ** o
        g = Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC)
        out += np.asarray(g, np.float32) / 255 * amp; tot += amp; amp *= 0.5
    return out / tot

def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1); return t * t * (3 - 2 * t)

def rgba(rgb, a):
    img = np.zeros(a.shape + (4,), np.uint8)
    img[..., :3] = np.clip(rgb * 255, 0, 255); img[..., 3] = np.clip(a * 255, 0, 255)
    return Image.fromarray(img, 'RGBA')

def white(a): return rgba(np.ones(a.shape + (3,)), a)

# ------------------------------------------------------------------ textures
def slash(S, pal):
    """Crescent blade arc (two offset circles): tapered tips, white-hot outer edge, saturated body,
    dark inner rim, wind streaks in the fading tail. Head = right tip, tail = left."""
    c = Canvas(S); n = fbm(S, seed=3, base=6)
    outer = np.hypot(c.x, c.y - 0.30) / 0.95                      # <1 inside outer circle
    inner = np.hypot(c.x * 1.05, c.y - 0.62) / 1.02               # >1 outside inner circle
    body = ss(1.0, 0.97, outer) * ss(0.98, 1.03, inner)
    t = np.clip((c.x + 0.95) / 1.9, 0, 1)                          # 0 tail (left) -> 1 head (right)
    across = np.clip(1 - (1 - outer) / np.maximum(1 - outer + (inner - 1), 1e-3), 0, 1)  # 0 inner side -> 1 outer edge
    streak = 0.55 + 0.45 * np.sin(outer * 160 + n * 5)
    tail = ss(0.0, 0.55, t) * (1 - ss(0.96, 1.0, t))
    a = body * np.clip(tail * (0.75 + 0.25 * streak) + 0.0, 0, 1)
    v = np.clip(0.15 + 0.85 * across ** 1.6 * (0.45 + 0.55 * t) + 0.1 * (streak - .5), 0, 1)
    return rgba(ramp(v, pal), np.clip(a * (0.35 + 0.9 * across), 0, 1))

def wind(S, _pal=None, seed=1):
    """White wind burst: curved translucent brush strokes swirling outward (impact wind, dash, wind dome)."""
    rnd = random.Random(seed); im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    for _ in range(26):
        r0 = rnd.uniform(.25, .9) * S / 2; a0 = rnd.uniform(0, 2 * math.pi); span = rnd.uniform(.6, 1.8); w = rnd.uniform(2, 9) * S / 512
        pts = [(S / 2 + math.cos(a0 + span * k / 20) * (r0 + k * 2.2 * S / 512), S / 2 + math.sin(a0 + span * k / 20) * (r0 + k * 2.2 * S / 512)) for k in range(21)]
        for k in range(20):
            fade = math.sin(math.pi * k / 20)
            d.line([pts[k], pts[k + 1]], fill=int(255 * fade * rnd.uniform(.4, 1)), width=max(1, int(w * fade)))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(S / 300)), np.float32) / 255
    a *= np.clip(0.4 + fbm(S, seed=seed + 4), 0, 1) * ss(1.0, 0.8, Canvas(S).r)
    return white(np.clip(a * 1.3, 0, 1))

def wind_ring(S, _pal=None):
    """Ground wind ring: wispy circular strokes with a soft inner fade (ground shockwave decal)."""
    c = Canvas(S); n = fbm(S, seed=8, base=6)
    swirl = 0.5 + 0.5 * np.sin(c.a * 9 + c.r * 22 + n * 6)
    a = ss(0.3, 0.75, c.r) * ss(1.0, 0.82, c.r) * (0.35 + 0.65 * swirl) * (0.5 + 0.7 * n)
    return white(np.clip(a, 0, 1))

def shock_soft(S, _pal=None):
    """Soft translucent ring/dome texture with noisy breakup (use on dome/ring meshes)."""
    c = Canvas(S); n = fbm(S, seed=11)
    a = np.exp(-((c.r - 0.78) / 0.12) ** 2) * (0.55 + 0.6 * n) + 0.25 * ss(0.9, 0.2, c.r) * n
    return white(np.clip(a, 0, 1))

def impact(S, pal, seed=2):
    """Starburst impact: jagged spikes, white-hot core, saturated rays, dark tips."""
    c = Canvas(S); rnd = np.random.default_rng(seed)
    k = 14; phase = rnd.uniform(0, 2 * math.pi, k); lens = rnd.uniform(.45, 1.0, k); widths = rnd.uniform(.04, .1, k)
    rays = np.zeros_like(c.r)
    for p, L, w in zip(phase, lens, widths):
        da = np.abs(np.angle(np.exp(1j * (c.a - p))))
        rays = np.maximum(rays, ss(w * (1 - c.r / L), 0, da) * (c.r < L) * np.clip(1 - c.r / L, 0, 1) ** .5)
    core = np.exp(-(c.r / .22) ** 2)
    a = np.clip(rays + core, 0, 1); v = np.clip(core * 1.2 + rays * (0.35 + 0.65 * (1 - c.r)), 0, 1)
    return rgba(ramp(v, pal), a)

def spark(S, pal):
    """Velocity-aligned spark streak (vertical): hot head at top, colored tail."""
    c = Canvas(S); along = np.clip((-c.y + 1) / 2, 0, 1)  # 1 at top
    width = 0.02 + 0.06 * along
    a = ss(width, 0, np.abs(c.x)) * ss(0, .3, along) * (c.y > -0.95) * (c.y < .95)
    return rgba(ramp(0.4 + 0.6 * along, pal), np.clip(a * 1.3, 0, 1))

def lightning(S, pal, seed=4):
    """Branching bolt: white core line with coloured glow."""
    rnd = random.Random(seed); core = Image.new('L', (S, S), 0); d = ImageDraw.Draw(core)
    def bolt(x, y, ang, L, w, depth):
        for _ in range(int(L)):
            nx, ny = x + math.cos(ang) * S / 40, y + math.sin(ang) * S / 40
            d.line([(x, y), (nx, ny)], fill=255, width=max(1, int(w))); x, y = nx, ny; ang += rnd.uniform(-.6, .6)
            if depth < 2 and rnd.random() < .12:
                bolt(x, y, ang + rnd.choice((-.8, .8)), L * .5, w * .6, depth + 1)
    bolt(S * .5, S * .02, math.pi / 2, 38, 4 * S / 512, 0)
    cr = np.asarray(core, np.float32) / 255
    glow = np.asarray(core.filter(ImageFilter.GaussianBlur(S / 60)), np.float32) / 255
    a = np.clip(cr + glow * 2.5, 0, 1); v = np.clip(cr + glow * .9, 0, 1)
    return rgba(ramp(0.25 + 0.75 * v, pal), a)

def blood(S, _pal=None, seed=6):
    """Stylized blood splat sprite (dark red, glossy highlight)."""
    rnd = random.Random(seed); im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    for _ in range(40):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, .8) ** 1.5 * S / 2; s = rnd.uniform(4, 26) * S / 512 * (1 - r / S)
        x, y = S / 2 + math.cos(a) * r, S / 2 + math.sin(a) * r
        d.ellipse([x - s, y - s * rnd.uniform(.5, 1), x + s, y + s], fill=255)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    rgb = ramp(0.35 + 0.4 * m, ['#200000', '#5a0008', '#a00014', '#e03040', '#ffffff'])
    return rgba(rgb, ss(0.3, 0.6, m))

def magic_circle(S, pal, seed=9):
    """Runic summoning circle: concentric rings, ticks, rune strokes, inner star, soft glow."""
    rnd = random.Random(seed); im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); C = S / 2
    def ring(r, w): d.ellipse([C - r, C - r, C + r, C + r], outline=255, width=max(1, int(w)))
    for r, w in ((.97, 6), (.88, 3), (.62, 4), (.55, 2), (.2, 3)):
        ring(r * C, w * S / 512)
    for k in range(72):  # ticks
        a = 2 * math.pi * k / 72; L = .05 if k % 6 else .09
        d.line([(C + math.cos(a) * .88 * C, C + math.sin(a) * .88 * C), (C + math.cos(a) * (.88 - L) * C, C + math.sin(a) * (.88 - L) * C)], fill=255, width=max(1, int(2 * S / 512)))
    for k in range(16):  # runes between rings
        a = 2 * math.pi * (k + .5) / 16; cx, cy = C + math.cos(a) * .72 * C, C + math.sin(a) * .72 * C
        for _ in range(3):
            p = [(cx + rnd.uniform(-1, 1) * .04 * C, cy + rnd.uniform(-1, 1) * .04 * C) for _ in range(2)]
            d.line(p, fill=255, width=max(1, int(3 * S / 512)))
    pts = [(C + math.cos(2 * math.pi * k / 6 - math.pi / 2) * .55 * C, C + math.sin(2 * math.pi * k / 6 - math.pi / 2) * .55 * C) for k in range(6)]
    for i in range(6):  # hexagram
        d.line([pts[i], pts[(i + 2) % 6]], fill=255, width=max(1, int(3 * S / 512)))
    lines = np.asarray(im, np.float32) / 255; glow = np.asarray(im.filter(ImageFilter.GaussianBlur(S / 80)), np.float32) / 255
    c = Canvas(S); fill = 0.25 * ss(1, .2, c.r) * (c.r < .97)
    a = np.clip(lines + glow * 1.6 + fill, 0, 1); v = np.clip(lines * .9 + glow * .6 + fill, 0, 1)
    return rgba(ramp(0.3 + 0.7 * v, pal), a)

def glow(S, _pal=None):
    c = Canvas(S); return white(np.clip(1 - c.r, 0, 1) ** 2.4)

def sparkle(S, _pal=None):
    c = Canvas(S)
    arms = np.exp(-np.abs(c.x) * 45) * np.clip(1 - np.abs(c.y), 0, 1) ** 4 + np.exp(-np.abs(c.y) * 45) * np.clip(1 - np.abs(c.x), 0, 1) ** 4
    diag = (np.exp(-np.abs(c.x - c.y) * 60) + np.exp(-np.abs(c.x + c.y) * 60)) * np.clip(1 - c.r * 1.8, 0, 1) ** 3 * .5
    return white(np.clip(arms + diag + np.exp(-c.r * 10), 0, 1))

def ring(S, _pal=None):
    c = Canvas(S); return white(np.exp(-((c.r - .8) / .045) ** 2))

def speedlines(S, _pal=None, n=110, seed=2):
    c = Canvas(S); rng = np.random.default_rng(seed); ang = rng.uniform(-math.pi, math.pi, n)
    w = rng.uniform(.002, .008, n); start = rng.uniform(.5, .85, n); out = np.zeros_like(c.r)
    for a, ww, st in zip(ang, w, start):
        da = np.abs(np.angle(np.exp(1j * (c.a - a))))
        out = np.maximum(out, (da < ww * (c.r / st)) * ss(st, st + .25, c.r))
    return white(out * (c.r < 1.45))

def cracks(S, _pal=None, seed=4):
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); rnd = random.Random(seed)
    for _ in range(16):
        a = rnd.uniform(0, 2 * math.pi); x, y = S / 2, S / 2; w = 12 * S / 512
        for _ in range(10):
            a += rnd.uniform(-.5, .5); nx, ny = x + math.cos(a) * S / 20, y + math.sin(a) * S / 20
            d.line([(x, y), (nx, ny)], fill=255, width=max(1, int(w))); x, y, w = nx, ny, w * .78
    d.ellipse([S * .43, S * .43, S * .57, S * .57], fill=255)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    return rgba(np.zeros(m.shape + (3,)) + .05, m)  # dark cracks (Decal on the ground)

def _flip(S, frame_fn, grid=4):
    cell = S // grid; outa = np.zeros((S, S), np.float32); outv = np.zeros((S, S), np.float32)
    for i in range(grid * grid):
        t = i / (grid * grid - 1); a, v = frame_fn(cell, t, i)
        gy, gx = divmod(i, grid); outa[gy * cell:(gy + 1) * cell, gx * cell:(gx + 1) * cell] = a
        outv[gy * cell:(gy + 1) * cell, gx * cell:(gx + 1) * cell] = v
    return outa, outv

def fire_flipbook(S, pal):
    """4x4 fire burst: flame tongues rising and burning out (white core -> orange -> red -> smoke-dark)."""
    pal = PALETTES['fire'] if pal is PALETTES['red'] else pal
    def frame(cell, t, i):
        c = Canvas(cell); n = fbm(cell, seed=20 + i, base=3); n2 = fbm(cell, seed=60, base=5)
        yy = (c.y + 1) / 2                                  # 0 top .. 1 bottom
        shape = ss(1.05, 0.25, np.hypot(c.x * (0.85 + 0.7 * yy), (c.y - 0.15) * 0.7)) * (0.45 + 0.9 * n)
        tongues = ss(0.35, 0.75, n2 + (1 - yy) * 0.4 - t * 0.3)
        a = np.clip(shape * tongues * 1.6 - t * 0.55, 0, 1)
        v = np.clip(a * (1.25 - t * 0.9), 0, 1)
        return a, v
    a, v = _flip(S, frame); return rgba(ramp(v, pal), a)

def smoke_flipbook(S, _pal=None):
    """4x4 billowing smoke puff (lit from above), grows and dissolves. Tint grey/black/purple in Roblox."""
    def frame(cell, t, i):
        c = Canvas(cell); n = fbm(cell, seed=40, base=3 + (i % 2)); r = c.r / (0.72 + 0.28 * t)
        puff = ss(1.0, 0.45, r + (n - 0.5) * 0.6)
        a = np.clip(puff * (1.1 - t) * (0.6 + 0.6 * n) - t * 0.15, 0, 1)
        light = np.clip(0.55 + 0.45 * (-c.y) + (n - .5) * .4, 0.2, 1)
        return a, light
    a, v = _flip(S, frame); return rgba(np.stack([v, v, v], -1), a)

def aura_flipbook(S, pal):
    """4x4 rising aura flame (shadow/energy aura around a character). Dark rim, glowing core."""
    pal = PALETTES['dark'] if pal is PALETTES['red'] else pal
    def frame(cell, t, i):
        c = Canvas(cell); n = fbm(cell, seed=80 + i, base=4)
        yy = (c.y + 1) / 2
        col = ss(0.75, 0.15, np.abs(c.x) * (1.5 - yy * 0.6) + (n - .5) * .5)
        rise = ss(0.0, 0.25, yy) * ss(1.0, 0.65, 1 - yy + t * 0.3)
        a = np.clip(col * rise * (1.2 - t * 0.6) * (0.5 + 0.8 * n), 0, 1)
        return a, np.clip(a * 1.1, 0, 1)
    a, v = _flip(S, frame); return rgba(ramp(v, pal), a)

def energy_flipbook(S, pal):
    """4x4 "Black Flash" energy wisps: curling tendrils with a thick BLACK ink outline and a white-hot core.
    Wrap fists/feet/weapons (VFX.energyFist). Use LightEmission 0 so the black outline stays black."""
    def frame(cell, t, i):
        c = Canvas(cell); n = fbm(cell, seed=90 + i, base=3); m = fbm(cell, seed=140, base=6)
        ang = c.a * 2 + c.r * (4 + 3 * t) + (n - .5) * 5.0 + i * 0.9
        strands = (np.sin(ang) * 0.5 + 0.5) ** 0.35         # 2 irregular curling tendrils, heavy noise warp
        fall = ss(0.95, 0.35 - 0.2 * t, c.r + (m - .5) * .35)
        raw = (1 - strands) * 2.0 * fall * (0.6 + 0.8 * m) - t * 0.4; body = np.clip(raw, 0, 1)
        core = ss(0.45, 0.8, body); edge = ss(0.08, 0.22, body)
        a = np.clip(edge * (1.05 - t * 0.5), 0, 1)
        hot = ss(1.25, 1.9, raw)
        v = np.where(core > 0, 0.3 + 0.2 * core + 0.5 * hot, 0.0)  # saturated colour, thin white-hot centre    # outside core = ink (palette stop 0 = near black)
        return a, v
    a, v = _flip(S, frame)
    rgb = ramp(v, pal); ink = (v <= 0.001)[..., None]
    rgb = np.where(ink, np.array([0.02, 0.0, 0.02]), rgb)
    return rgba(rgb, a)

def dust(S, _pal=None):
    c = Canvas(S); n = fbm(S, seed=13)
    return white(np.clip(ss(1, .3, c.r + (n - .5) * .5) * (0.4 + 0.6 * n), 0, 1) * 0.85)

def spiral(S, _pal=None, arms=8):
    c = Canvas(S); t = (np.sin(arms * c.a + c.r * 14) > 0).astype(np.float32)
    rgb = np.stack([1 - .8 * t, 1 - .75 * t, .55 + .05 * t], -1)
    return rgba(rgb, (c.r < .97).astype(np.float32))

# ---------------------------------------------------------------- shadow / ink set (Solo Leveling "Arise", RELL dark fruits)
# Shadows are BLACK INK with a thin cold rim (violet / blue), never a glowing purple blob. Use LightEmission 0 for the
# ink layers (black must stay black) and add the rim glow as a SEPARATE additive layer (glow / shadow_rim textures).
INK = np.array([0.012, 0.004, 0.02])

def _ink(a, rim, pal, rim_w=(0.05, 0.22)):
    """alpha a, rim mask 0..1 -> black ink body with a palette-coloured rim."""
    rgb = INK[None, None] * np.ones(a.shape + (3,)) + ramp(np.clip(rim, 0, 1) * 0.75 + 0.1, pal) * rim[..., None]
    return rgba(np.clip(rgb, 0, 1), a)

def ink_pool(S, pal, seed=11):
    """Ground decal: spreading pool of shadow ink, splattered tendril edge, faint cold rim. Scale it up 0 -> full."""
    pal = PALETTES['dark'] if pal is PALETTES['red'] else pal
    c = Canvas(S); n = fbm(S, seed=seed, base=3); m = fbm(S, seed=seed + 7, base=9)
    rnd = random.Random(seed); spikes = np.zeros_like(c.r)                    # irregular tendril fingers reaching out
    for _ in range(9):
        th = rnd.uniform(-math.pi, math.pi); w = rnd.uniform(.05, .16); L = rnd.uniform(.08, .34)
        da = np.angle(np.exp(1j * (c.a - th - (n - .5) * .4)))
        spikes = np.maximum(spikes, L * np.exp(-(da / w) ** 2) * (0.7 + 0.6 * m))
    edge = 0.55 + (n - .5) * 0.3 + spikes
    body = ss(edge + 0.012, edge - 0.03, c.r)
    drops = ss(0.70, 0.74, m) * ss(0.98, 0.8, c.r) * (c.r > edge + 0.04)       # small satellite droplets
    a = np.clip(body + drops, 0, 1)
    rim = ss(edge - 0.09, edge - 0.005, c.r) * body * 0.9                       # thin cold rim on the pool edge only
    return _ink(a, rim, pal)

def shadow_flame_flipbook(S, pal):
    """4x4 BLACK flame tongues rising and tearing apart (shadow aura / soldiers emerging). Rim in palette colour."""
    pal = PALETTES['dark'] if pal is PALETTES['red'] else pal
    def frame(cell, t, i):
        c = Canvas(cell); n = fbm(cell, seed=300 + i, base=3); n2 = fbm(cell, seed=360 + (i // 2), base=6)
        yy = (c.y + 1) / 2
        width = 0.55 * (0.35 + yy) * (1 - 0.35 * t)
        col = ss(width, width * 0.35, np.abs(c.x + (n - .5) * 0.5 * (1 - yy)))
        tongues = ss(0.3, 0.7, n2 + yy * 0.55 - t * 0.45)
        body = np.clip(col * tongues * ss(0.0, 0.15, yy) * 1.6 - t * 0.35, 0, 1)
        rim = np.clip(ss(0.05, 0.3, body) - ss(0.35, 0.75, body), 0, 1)
        return body, rim
    a, rim = _flip(S, frame); return _ink(a, rim, pal)

def shadow_wisp(S, pal, seed=21):
    """Single elongated ink wisp / smoke strand (stretched particle rising: VelocityParallel). Thin cold rim."""
    pal = PALETTES['dark'] if pal is PALETTES['red'] else pal
    c = Canvas(S); n = fbm(S, seed=seed, base=4)
    xw = c.x + 0.25 * np.sin(c.y * 3.5 + n * 3)
    core = ss(0.32 * (1.2 - (c.y + 1) / 2), 0.04, np.abs(xw)) * ss(1.0, 0.6, np.abs(c.y)) * (0.6 + 0.7 * n)
    a = np.clip(core * 1.4, 0, 1); rim = np.clip(ss(0.05, 0.3, a) - ss(0.4, 0.8, a), 0, 1)
    return _ink(a, rim, pal)

def tendril_strip(S, pal, seed=33):
    """Beam texture (U along the beam): tapering ink tentacle with suckers of light along its rim.
    Roblox Beam: TextureMode Stretch, LightEmission 0, Width0 1.5 -> Width1 0.1, animate CurveSize0/1."""
    pal = PALETTES['dark'] if pal is PALETTES['red'] else pal
    c = Canvas(S); n = fbm(S, seed=seed, base=5); u = (c.x + 1) / 2
    half = 0.75 * (1 - u) ** 0.8 + 0.04
    a = ss(half, half * 0.85, np.abs(c.y + (n - .5) * 0.25 * (1 - u))) * ss(1.0, 0.94, u)
    rim = np.clip(ss(half * 0.55, half, np.abs(c.y)) * a, 0, 1) * (0.5 + 0.5 * n)
    return _ink(a, rim, pal)

def shadow_cracks(S, pal, seed=7):
    """Ground decal: cracks GLOWING with the palette colour on a dark scorched centre (the eruption point)."""
    pal = PALETTES['purple'] if pal is PALETTES['red'] else pal
    rnd = random.Random(seed); im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    for k in range(14):
        a = 2 * math.pi * k / 14 + rnd.uniform(-.2, .2); x = y = S / 2; w = S / 40
        for _ in range(16):
            a += rnd.uniform(-.45, .45); nx, ny = x + math.cos(a) * S / 30, y + math.sin(a) * S / 30
            d.line([(x, y), (nx, ny)], fill=255, width=max(1, int(w))); x, y, w = nx, ny, w * .86
            if rnd.random() < .18:
                b = a + rnd.choice((-1, 1)) * rnd.uniform(.6, 1.1); bx, by = x, y
                for _ in range(4):
                    ex, ey = bx + math.cos(b) * S / 40, by + math.sin(b) * S / 40; d.line([(bx, by), (ex, ey)], fill=200, width=max(1, int(w * .6))); bx, by = ex, ey
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(S / 300)), np.float32) / 255
    glow = np.asarray(im.filter(ImageFilter.GaussianBlur(S / 60)), np.float32) / 255
    c = Canvas(S); scorch = ss(0.45, 0.0, c.r) * 0.85
    v = np.clip(m * 1.0 + glow * 0.6, 0, 1)
    rgb = ramp(0.35 + v * 0.65, pal) * v[..., None] + INK * (1 - v[..., None])
    return rgba(np.clip(rgb, 0, 1), np.clip(np.maximum(scorch, v * 1.2), 0, 1))

def eye_glow(S, pal):
    """Slanted almond glow for summoned soldiers' eyes (BillboardGui ImageLabel or facing particle), hot core."""
    pal = PALETTES['blue'] if pal is PALETTES['red'] else pal
    c = Canvas(S); x = c.x; y = c.y + 0.25 * c.x
    d = np.hypot(x / 0.9, y / 0.22); core = ss(1.0, 0.2, d); halo = ss(1.9, 0.4, np.hypot(x / 0.9, y / 0.5)) * 0.55 * ss(1.0, 0.8, c.r)
    streak = ss(0.06, 0.0, np.abs(y)) * ss(1.0, 0.3, np.abs(x)) * 0.7
    v = np.clip(0.4 + 0.6 * np.clip(core + streak, 0, 1), 0, 1); return rgba(ramp(v, pal), np.clip(core + halo + streak, 0, 1))

ALL = dict(slash=slash, wind=wind, wind_ring=wind_ring, shock_soft=shock_soft, impact=impact, spark=spark,
           lightning=lightning, blood=blood, magic_circle=magic_circle, glow=glow, sparkle=sparkle, ring=ring,
           speedlines=speedlines, cracks=cracks, fire_flipbook=fire_flipbook, smoke_flipbook=smoke_flipbook,
           aura_flipbook=aura_flipbook, energy_flipbook=energy_flipbook, dust=dust, spiral=spiral,
           ink_pool=ink_pool, shadow_flame_flipbook=shadow_flame_flipbook, shadow_wisp=shadow_wisp,
           tendril_strip=tendril_strip, shadow_cracks=shadow_cracks, eye_glow=eye_glow)
COLOURED = {'slash', 'impact', 'spark', 'lightning', 'magic_circle', 'fire_flipbook', 'aura_flipbook', 'energy_flipbook',
            'ink_pool', 'shadow_flame_flipbook', 'shadow_wisp', 'tendril_strip', 'shadow_cracks', 'eye_glow'}

def make(name, out, palette='red', size=512):
    img = ALL[name](size, PALETTES[palette])
    fn = f'{name}_{palette}.png' if name in COLOURED else f'{name}.png'
    p = os.path.join(out, fn); img.save(p); return p

if __name__ == '__main__':
    args = sys.argv[1:]
    def opt(k, d):
        if k in args:
            i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    pal = opt('--palette', 'red'); size = int(opt('--size', '512')); sheet = '--sheet' in args
    args = [a for a in args if a != '--sheet']; out = args[0] if args else 'vfx'; os.makedirs(out, exist_ok=True)
    names = args[1:] or list(ALL); paths = [make(n, out, pal, size) for n in names]
    for p in paths:
        print('wrote', p)
    if sheet:
        W = 220; cols = 6; rows = (len(paths) + cols - 1) // cols
        sh = Image.new('RGBA', (W * cols, W * rows), (34, 36, 44, 255))
        for i, p in enumerate(paths):
            im = Image.open(p).resize((W - 10, W - 10)); bg = Image.new('RGBA', im.size, (34, 36, 44, 255)); bg.alpha_composite(im)
            sh.paste(bg, ((i % cols) * W + 5, (i // cols) * W + 5))
        sp = os.path.join(out, '_sheet.png'); sh.convert('RGB').save(sp); print('sheet', sp)
