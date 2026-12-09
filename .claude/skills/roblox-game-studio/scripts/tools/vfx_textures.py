#!/usr/bin/env python3
"""Generate anime/battlegrounds-style VFX textures (white on transparent -> tint in Roblox with
ParticleEmitter.Color / Beam.Color / Decal.Color3). Upload them as Decals/Images.

usage: python3 vfx_textures.py OUT_DIR [name ...]      (no names = all)
names: sparkle glow ring shockwave speedlines slash spiral cracks shards streak smoke_flipbook spike_burst
Only generate what the game uses (each upload costs time)."""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 512
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
cx = cy = (S - 1) / 2
dx, dy = (xx - cx) / (S / 2), (yy - cy) / (S / 2)
R = np.sqrt(dx * dx + dy * dy); A = np.arctan2(dy, dx)

def save(alpha, path, rgb=None):
    a = np.clip(alpha, 0, 1)
    img = np.zeros((alpha.shape[0], alpha.shape[1], 4), np.uint8)
    img[..., :3] = 255 if rgb is None else np.clip(rgb * 255, 0, 255)
    img[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(path)

def sparkle():   # 4-point star glint (the diamonds/stars around impacts)
    arms = np.exp(-np.abs(dx) * 40) * np.clip(1 - np.abs(dy), 0, 1) ** 3 + np.exp(-np.abs(dy) * 40) * np.clip(1 - np.abs(dx), 0, 1) ** 3
    return np.clip(arms + np.exp(-R * 9), 0, 1)

def glow():      return np.clip(1 - R, 0, 1) ** 2.2

def ring():      return np.exp(-((R - .8) / .05) ** 2)        # thin shockwave ring

def shockwave(): # thick ring, hard outer edge, soft inside (ground shock / dome rim)
    return np.where(R < .95, np.clip((R - .45) / .5, 0, 1) ** 2, 0) * (R < .95)

def speedlines(n=90, seed=2):  # radial manga speed lines, clear centre (screen overlay)
    rnd = np.random.default_rng(seed); ang = rnd.uniform(-math.pi, math.pi, n); w = rnd.uniform(.002, .009, n)
    start = rnd.uniform(.45, .8, n); out = np.zeros_like(R)
    for a, ww, st in zip(ang, w, start):
        d = np.abs(np.angle(np.exp(1j * (A - a))))
        out = np.maximum(out, (d < ww * (R / st)) * np.clip((R - st) / .25, 0, 1))
    return out * (R < 1.45)

def slash():     # crescent sword arc, bright leading edge
    t = np.clip((A + math.pi) / math.pi, 0, 1)                      # 0..1 along the upper half arc
    width = .02 + .1 * np.clip(np.sin(t * math.pi), 0, 1) ** .7                     # thick middle, sharp tips
    return np.clip(np.exp(-((R - .75) / width) ** 2) * t ** 1.3 * (dy < 0) * 1.5, 0, 1)

def spiral(arms=8):  # hypnotic spiral disc (alpha + two-tone rgb)
    t = (np.sin(arms * A + R * 14) > 0).astype(np.float32)
    rgb = np.stack([1 - .8 * t, 1 - .75 * t, .55 + .05 * t], -1)  # pale yellow / navy, recolour freely
    return (R < .97).astype(np.float32), rgb

def cracks(seed=4):  # ground impact crater cracks (Decal on a ground Part)
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); rnd = random.Random(seed)
    for _ in range(14):
        a = rnd.uniform(0, 2 * math.pi); x, y = S / 2, S / 2; w = 10
        for _ in range(9):
            a += rnd.uniform(-.5, .5); nx, ny = x + math.cos(a) * S / 18, y + math.sin(a) * S / 18
            d.line([(x, y), (nx, ny)], fill=255, width=max(1, int(w))); x, y, w = nx, ny, w * .78
    d.ellipse([S * .44, S * .44, S * .56, S * .56], fill=255)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255

def shards(seed=5):  # flying debris / glass bits sprite
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); rnd = random.Random(seed)
    for _ in range(18):
        x, y, r = rnd.uniform(60, S - 60), rnd.uniform(60, S - 60), rnd.uniform(10, 40)
        d.polygon([(x + r * math.cos(a), y + r * math.sin(a)) for a in sorted(rnd.uniform(0, 6.28) for _ in range(3))], fill=255)
    return np.asarray(im, np.float32) / 255

def streak():    # beam/trail texture: hot core, soft edges, along X (use as Beam.Texture)
    v = np.exp(-(dy / .18) ** 2) + .6 * np.exp(-(dy / .5) ** 2)
    return np.clip(v, 0, 1)

def spike_burst(n=22, seed=7):  # jagged anime impact crown silhouette (flat), for billboard/impact frame
    rnd = random.Random(seed); pts = []
    for i in range(n * 2):
        a = i / (n * 2) * 2 * math.pi; r = rnd.uniform(.75, .98) if i % 2 == 0 else rnd.uniform(.25, .45)
        pts.append((cx + math.cos(a) * r * S / 2, cy + math.sin(a) * r * S / 2))
    im = Image.new('L', (S, S), 0); ImageDraw.Draw(im).polygon(pts, fill=255)
    return np.asarray(im, np.float32) / 255

def smoke_flipbook(grid=4, seed=3):  # 4x4 flipbook: puff grows + dissolves. ParticleEmitter.FlipbookLayout = Grid4x4
    rnd = np.random.default_rng(seed); cell = S // grid; out = np.zeros((S, S), np.float32)
    small = np.mgrid[0:cell, 0:cell].astype(np.float32); u = (small[1] - cell / 2) / (cell / 2); v = (small[0] - cell / 2) / (cell / 2)
    noise = np.asarray(Image.fromarray((rnd.random((16, 16)) * 255).astype(np.uint8)).resize((cell, cell), Image.BICUBIC), np.float32) / 255
    for i in range(grid * grid):
        t = i / (grid * grid - 1); r = np.sqrt(u * u + v * v) / (.55 + .4 * t)
        puff = np.clip(1 - r, 0, 1) ** .8 * np.clip(noise * 1.2 + .5 - t * 1.0, 0, 1)
        gy, gx = divmod(i, grid); out[gy * cell:(gy + 1) * cell, gx * cell:(gx + 1) * cell] = puff
    return out

ALL = dict(sparkle=sparkle, glow=glow, ring=ring, shockwave=shockwave, speedlines=speedlines, slash=slash,
           spiral=spiral, cracks=cracks, shards=shards, streak=streak, spike_burst=spike_burst, smoke_flipbook=smoke_flipbook)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'vfx_textures'; os.makedirs(out, exist_ok=True)
    for name in (sys.argv[2:] or ALL):
        r = ALL[name](); p = os.path.join(out, f'{name}.png')
        save(r[0], p, r[1]) if isinstance(r, tuple) else save(r, p)
        print('wrote', p)
