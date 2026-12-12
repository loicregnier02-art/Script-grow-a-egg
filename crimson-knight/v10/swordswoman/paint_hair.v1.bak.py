# Painted hair atlas for the swordswoman (blonde) (RELL-style painted locks: dark edges, lit plane, ridge light, one cel sheen streak,
# fibres along the lock). Left half = one lock strip (U across the lock: 0 left edge, .5 ridge, 1 right edge;
# V along it: 0 root, 1 tip). Right half = the cap (U = azimuth, V = 0 hem .. 1 crown).
# Usage: python3 paint_hair.py OUT.png
import sys, numpy as np
from PIL import Image

def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
EDGE, SHADE, BASE, RIDGE = hexc('#6e4a1e'), hexc('#b8893f'), hexc('#dfb966'), hexc('#f2d993')
SHEEN, TIP, ROOT = hexc('#fff3c4'), hexc('#e8c87a'), hexc('#8c6630')
N = 1024; H = N; Wd = N // 2
rng = np.random.default_rng(7)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + b * t[..., None]

# ---- lock strips: 3 variants side by side (sheen streak at different heights / widths) ----
def lock_strip(Wv, s0, s1, seed):
    r = np.random.default_rng(seed)
    u = np.linspace(0, 1, Wv)[None, :].repeat(H, 0); v = np.linspace(1, 0, H)[:, None].repeat(Wv, 1)   # row 0 = tip
    lit = u < 0.5
    a = np.where(lit, u / 0.5, (1 - u) / 0.5)                    # 0 at the edges, 1 at the ridge
    col = np.where(lit[..., None], mix(BASE, RIDGE, sstep(0.55, 1.0, a)), mix(SHADE, BASE, sstep(0.6, 1.0, a) * 0.6))
    col = mix(EDGE, col, sstep(0.0, 0.22, a))                     # painted dark outline on both edges
    fib = np.zeros(Wv)
    for _ in range(14):
        x = r.integers(0, Wv); w = r.integers(1, 3); fib[max(0, x - w):x + w] += r.uniform(-0.22, 0.12)
    col = col * (1 + fib[None, :, None] * sstep(0.1, 0.4, a)[..., None])
    wob = 0.015 * np.sin(u * 9 + seed)
    streak = sstep(s0, s0 + .03, v + wob) * (1 - sstep(s1, s1 + .03, v + wob)) * sstep(0.25, 0.4, a) * lit
    col = mix(col, SHEEN, streak * 0.85)                          # one cel sheen streak on the lit plane
    col = mix(col, TIP, sstep(0.82, 1.0, v) * sstep(0.3, 0.8, a) * 0.5)
    col = mix(ROOT, col, sstep(0.0, 0.2, v))                      # roots dark (they disappear under the next layer)
    return np.clip(col, 0, 255)
Wv = Wd // 3
# variant 0 (crown locks): sheen streak where they cross the top -> one broken angel ring; 1, 2: no streak
strip = np.concatenate([lock_strip(Wv, .3, .42, 1), lock_strip(Wv, 2, 2, 2), lock_strip(Wd - 2 * Wv, 2, 2, 3)], 1)

# ---- cap ----
u2 = np.linspace(0, 1, Wd)[None, :].repeat(H, 0); v2 = np.linspace(1, 0, H)[:, None].repeat(Wd, 1)
cap = mix(SHADE, BASE, sstep(0.1, 0.8, v2))
fib2 = np.zeros(Wd)
for _ in range(90):
    x = rng.integers(0, Wd); w = rng.integers(1, 3); fib2[max(0, x - w):x + w] += rng.uniform(-0.25, 0.15)
cap = cap * (1 + fib2[None, :, None] * sstep(0.05, 0.3, v2)[..., None])
jag = 0.03 * np.sin(u2 * 2 * np.pi * 18) + 0.02 * np.sin(u2 * 2 * np.pi * 41 + 1.3)
ring = sstep(0.56, 0.59, v2 + jag) * (1 - sstep(0.66, 0.69, v2 - jag))
cap = mix(cap, SHEEN * 0.8, ring * 0.7)                       # broken "angel ring"
cap = mix(EDGE, cap, sstep(0.0, 0.12, v2))                    # hem dark
cap = np.clip(cap, 0, 255)

out = np.concatenate([strip, cap], 1).astype(np.uint8)
Image.fromarray(out, 'RGB').save(sys.argv[1])
print('atlas', sys.argv[1])
