# Painted hair atlas for the swordswoman, v2 (user's hair video: thick round locks, soft painted look).
# Left half = 3 lock strips (tube unwrap: U around the tube, 0.25 = outer face, 0.75 = face against the head;
# V along it, 0 root .. 1 tip): round shading (lit outer face, dark inner face), dark strand lines along the lock,
# one soft sheen band, lighter tips, dark roots.
# Right half = the cap (U = azimuth, V = 0 hem .. 1 crown): strand lines of constant U, so they converge on the crown.
# Usage: python3 paint_hair.py OUT.png
import sys, numpy as np
from PIL import Image

def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
DEEP, SHADE, BASE, LIGHT = hexc('#8a6128'), hexc('#c39443'), hexc('#e6c26d'), hexc('#f6dd98')
SHEEN, TIP, LINE = hexc('#fff6d2'), hexc('#f3dfa6'), hexc('#7a5420')
N = 1024; H = N; Wd = N // 2
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + b * t[..., None]

def lock_strip(Wv, sheen_v, seed):
    r = np.random.default_rng(seed)
    u = np.linspace(0, 1, Wv)[None, :].repeat(H, 0); v = np.linspace(1, 0, H)[:, None].repeat(Wv, 1)   # row 0 = tip
    a = 2 * np.pi * u
    face = np.sin(a)                                    # 1 outer face, -1 against the head
    lit = np.clip(0.5 + 0.5 * face + 0.15 * np.cos(a - 0.6), 0, 1)       # soft: base colour over most of the tube
    col = mix(mix(DEEP, SHADE, sstep(0.05, 0.3, lit)), mix(BASE, LIGHT, sstep(0.75, 1.0, lit)), sstep(0.2, 0.5, lit))
    side = 1 - np.abs(face)                              # 1 on the lock's two sides (u ~ 0, 0.5): painted outline
    col = mix(col, DEEP * 0.85, sstep(0.55, 0.92, side) * (face > -0.2) * 0.8)
    # strand lines along the lock (on the visible half), slightly wavy, thin, faded at root and tip
    lines = np.zeros_like(u)
    for _ in range(2):
        c = r.uniform(0.15, 0.35); wv = 0.004 + 0.003 * r.random(); ph = r.uniform(0, 6)
        cu = c + 0.012 * np.sin(v * 7 + ph)
        lines = np.maximum(lines, 1 - sstep(0.0, wv, np.abs(u - cu)))
    lines *= sstep(0.05, 0.25, v) * (1 - sstep(0.8, 0.97, v))
    col = mix(col, LINE, lines * 0.3)
    # soft sheen band across the outer face
    sh = (1 - sstep(0.0, 0.07, np.abs(v - sheen_v - 0.02 * np.sin(u * 20 + seed)))) * sstep(0.2, 0.8, face)
    col = mix(col, SHEEN, sh * 0.7)
    col = mix(col, TIP, sstep(0.75, 1.0, v) * 0.6)      # lighter tips
    col = mix(DEEP * 0.8, col, sstep(0.0, 0.14, v))     # roots dark (buried in the cap)
    return np.clip(col, 0, 255)
Wv = Wd // 3
strip = np.concatenate([lock_strip(Wv, 0.32, 1), lock_strip(Wv, 0.45, 2), lock_strip(Wd - 2 * Wv, 0.4, 3)], 1)

# ---- cap: base with converging strand lines, darker toward the hem, broken sheen ring ----
rng = np.random.default_rng(7)
u2 = np.linspace(0, 1, Wd)[None, :].repeat(H, 0); v2 = np.linspace(1, 0, H)[:, None].repeat(Wd, 1)
cap = mix(mix(SHADE, BASE, sstep(0.0, 0.35, v2)), LIGHT, sstep(0.45, 0.95, v2) * 0.6)   # lighter toward the crown
lines = np.zeros_like(u2)
for _ in range(60):
    c = rng.uniform(0, 1); wv = 0.002 + 0.002 * rng.random()
    lines = np.maximum(lines, (1 - sstep(0.0, wv, np.abs(u2 - c - 0.004 * np.sin(v2 * 9 + c * 30)))) * rng.uniform(0.4, 1))
cap = mix(cap, LINE, lines * 0.45 * sstep(0.02, 0.2, v2) * (1 - sstep(0.45, 0.62, v2)))   # fade before the crown: no starburst
ring = sstep(0.5, 0.6, v2) * (1 - sstep(0.62, 0.74, v2))          # soft sheen ring, no jagged edge
cap = mix(cap, SHEEN, ring * 0.45)
cap = mix(SHADE, cap, sstep(0.0, 0.1, v2))                      # hem: shade, not a dark band at the nape
cap = np.clip(cap, 0, 255)

out = np.concatenate([strip, cap], 1).astype(np.uint8)
Image.fromarray(out, 'RGB').save(sys.argv[1])
print('atlas', sys.argv[1])
