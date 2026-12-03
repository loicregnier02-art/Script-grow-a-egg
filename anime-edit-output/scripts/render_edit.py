#!/usr/bin/env python3
"""Anime edit renderer.

Garde l'intro de la vidéo de référence (images 0-471, jusqu'au fondu au noir),
puis anime 4 images fournies en reproduisant la grammaire de l'acte 2 de la
référence (shakes, zoom punch, glitch, zoom-through, extinction TV), et réutilise
la piste audio de la référence.

Usage:
  python3 layers.py --ref REF.mp4 --src ../assets/source --models MODELS --out ../assets/layers   (calques)
  python3 render_edit.py --ref REF.mp4 --out OUT.mp4
  python3 render_edit.py --ref REF.mp4 --frames 472,500,549 --png-dir DIR   (tests)
"""
import argparse
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig  # noqa: E402
import layers  # noqa: E402

FPS = 60
OUT = 1080
NFR = 840                 # 14.0 s
INTRO_END = 472           # 1re image rendue (7.867 s), juste après le noir de la référence
HALF = OUT / 2

SRC_CFG = {               # fichier, facteur d'agrandissement max
    'A': ('img1_hat_crouch.jpg', 1.6),
    'B': ('img2_face.jpg', 1.7),
    'C': ('img3_kneel.jpg', 2.4),
    'D': ('img4_closeup.jpg', 4.4),
}

# ----------------------------------------------------------------- easing / clés


def e_lin(x): return x
def e_out(x): return 1 - (1 - x) ** 3
def e_in(x): return x ** 3
def e_inout(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def e_sine(x): return -(math.cos(math.pi * x) - 1) / 2


EASE = {'lin': e_lin, 'out': e_out, 'in': e_in, 'inout': e_inout, 'sine': e_sine}


def keyed(t, keys):
    """keys: [(frame, value), (frame, value, ease), ...] ; value = float ou tuple."""
    if t <= keys[0][0]:
        return keys[0][1]
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            ease = EASE[k1[2] if len(k1) > 2 else 'lin']
            u = ease((t - k0[0]) / (k1[0] - k0[0]))
            a, b = k0[1], k1[1]
            if isinstance(a, tuple):
                return tuple(x + (y - x) * u for x, y in zip(a, b))
            return a + (b - a) * u
    return keys[-1][1]


def shake(t, t0, dur, amp, rot, seed):
    """Shake amorti : une nouvelle position toutes les 2 images.
    Entre 2k et 2k+1 la caméra bouge (image floue), entre 2k+1 et 2k+2 elle tient
    (image nette) -> alternance flou/net observée sur la référence."""
    if t < t0 or t > t0 + dur + 2:
        return 0.0, 0.0, 0.0

    def key(k):
        if k < 0:
            return 0.0, 0.0, 0.0
        dec = max(0.0, 1 - (2 * k) / dur) ** 1.5
        r = np.random.default_rng(seed * 1000 + k)
        ang = (math.pi * k) + r.uniform(-0.9, 0.9) + seed
        mag = amp * r.uniform(0.65, 1.0) * dec
        return mag * math.cos(ang), mag * math.sin(ang) * 0.9, rot * r.uniform(-1, 1) * dec

    u = (t - t0) / 2
    k = int(math.floor(u))
    fr = u - k
    p1 = key(k)
    if fr < 0.5:
        p0 = key(k - 1)
        s = e_sine(fr * 2)
        return tuple(a + (b - a) * s for a, b in zip(p0, p1))
    return p1


def ramp(t, t0, dur, power=2.0):
    if t < t0 or t >= t0 + dur:
        return 0.0
    return (1 - (t - t0) / dur) ** power


def glitch_env(t, t0):
    """Enveloppe du glitch flash : montée 4 images, plateau 2, descente 6."""
    x = t - t0
    if x < 0 or x > 12:
        return 0.0
    if x < 4:
        return e_out(x / 4)
    if x < 6:
        return 1.0
    return (1 - (x - 6) / 6) ** 1.5


# ----------------------------------------------------------------- caméra par plan

SEGMENTS = [('A', 472, 549), ('B', 549, 629), ('C', 629, 707), ('D', 707, 779)]


def seg_of(f):
    for name, a, b in SEGMENTS:
        if a <= f < b:
            return name, a
    return None, None


def camera(name, t):
    """Retourne cx, cy, win (pixels source), rot (deg), sx, sy (shake px sortie),
    blur (vecteur px sortie), radial (fraction), glitch (0..1)."""
    blur = (0.0, 0.0)
    radial = 0.0
    g = 0.0
    sh = (0.0, 0.0, 0.0)
    if name == 'A':      # plan large, personnage accroupi (drop 7.88 s)
        win = keyed(t, [(472, 950), (486, 1075, 'out'), (508, 1190, 'sine'),
                        (512, 830, 'out'), (520, 858, 'out'), (540, 800, 'lin'),
                        (549, 360, 'in')])
        cx, cy = 600.0, win / 2 + 8
        s1 = shake(t, 472, 16, 80, 1.4, 1)
        s2 = shake(t, 508, 12, 30, 0.6, 2)
        s3 = shake(t, 542, 7, 14, 0.4, 3)
        sh = tuple(a + b + c for a, b, c in zip(s1, s2, s3))
        r = ramp(t, 472, 9)
        blur = (55 * r, 120 * r)
        radial = 0.22 * (max(0, t - 540) / 9) ** 2 + 0.35 * ramp(t, 472, 6)
        g = glitch_env(t, 508)
    elif name == 'B':    # très gros plan visage (entrée par zoom-through)
        win = keyed(t, [(549, 600), (566, 900, 'out'), (629, 835, 'sine')])
        cx, cy = keyed(t, [(549, (560, 760)), (566, (540, 785), 'out'), (629, (546, 792), 'sine')])
        sh = shake(t, 549, 18, 55, 1.2, 4)
        r = ramp(t, 549, 11)
        blur = (15 * r, 120 * r)
        radial = 0.14 * ramp(t, 549, 8)
    elif name == 'C':    # plan moyen-large, personnage agenouillé
        win = keyed(t, [(629, 560), (650, 800, 'out'), (664, 780, 'lin'),
                        (668, 600, 'out'), (676, 590, 'out'), (707, 560, 'lin')])
        cx, cy = keyed(t, [(629, (372, 440)), (650, (344, 510), 'out'), (664, (344, 505), 'lin'),
                           (668, (380, 425), 'out'), (707, (386, 414), 'lin')])
        s1 = shake(t, 629, 16, 75, 1.6, 5)
        s2 = shake(t, 664, 12, 26, 0.5, 6)
        sh = tuple(a + b for a, b in zip(s1, s2))
        r = ramp(t, 629, 11)
        blur = (120 * r, 75 * r)
        radial = 0.2 * ramp(t, 629, 7)
        g = glitch_env(t, 664)
    elif name == 'D':    # très gros plans visage + onomatopée, puis pan vers l'autre œil
        win = keyed(t, [(707, 300), (718, 340, 'out'), (738, 325, 'lin'),
                        (752, 372, 'inout'), (779, 350, 'lin')])
        cx, cy = keyed(t, [(707, (545, 238)), (718, (560, 215), 'out'), (738, (548, 212), 'lin'),
                           (752, (300, 215), 'inout'), (779, (294, 211), 'lin')])
        sh = shake(t, 707, 13, 90, 2.0, 7)
        r = ramp(t, 707, 9)
        blur = (-95 * r, 70 * r)
        radial = 0.10 * ramp(t, 707, 6)
    else:
        raise ValueError(name)
    return cx, cy, win, sh, blur, radial, g


# ----------------------------------------------------------------- sources


COLOR_ALPHA = {'A': 0.50, 'B': 0.40, 'C': 0.35, 'D': 0.35}
REF_FRAME = {'A': 490, 'B': 600, 'C': 700, 'D': 725}


def ref_color_stats(ref):
    """Statistiques Lab de chaque plan de la référence (filigrane exclu)."""
    out = {}
    for k, fr in REF_FRAME.items():
        buf = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{fr / FPS:.4f}', '-i', ref, '-frames:v', '1',
                              '-vf', 'scale=in_color_matrix=bt709:in_range=tv,format=rgb24',
                              '-f', 'rawvideo', '-'], capture_output=True).stdout
        im = np.frombuffer(buf, np.uint8).reshape(OUT, OUT, 3)[:int(OUT * 0.92)]
        out[k] = rig.lab_stats(np.ascontiguousarray(im))
    return out


class Source:
    """Image source : trame atténuée, palette rapprochée de la référence, pyramide
    d'agrandissements, rig de déformation par parties du corps."""

    def __init__(self, path, umax, name, stats):
        rgb = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
        rgb = rig.smooth_tones(rgb)
        if stats is not None:
            rgb = rig.color_transfer(rgb, stats, COLOR_ALPHA[name])
        self.h, self.w = rgb.shape[:2]
        self.rig = rig.Rig(name, self.w, self.h)
        self.levels = []
        f = umax
        while True:
            W, H = max(1, round(self.w * f)), max(1, round(self.h * f))
            lv = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_LANCZOS4 if f > 1 else cv2.INTER_AREA)
            if f > 1.3:
                bl = cv2.GaussianBlur(lv, (0, 0), 0.55 * f)
                lv = cv2.addWeighted(lv, 1.6, bl, -0.6, 0)
            self.levels.append((f, lv))
            if f < 0.45:
                break
            f *= 0.72
        gy, gx = np.mgrid[0:OUT, 0:OUT].astype(np.float32)
        self.gx, self.gy = gx - HALF + 0.5, gy - HALF + 0.5

    def sample(self, cx, cy, win, rot_deg, field=None):
        f, img = min(self.levels, key=lambda L: abs(math.log(win * L[0] / OUT) - math.log(1.08)))
        k = win / OUT
        th = math.radians(rot_deg)
        ca, sa = math.cos(th) * k, math.sin(th) * k
        ox = cx + ca * self.gx - sa * self.gy
        oy = cy + sa * self.gx + ca * self.gy
        if field is not None:
            dx, dy = field
            ddx = cv2.remap(dx, ox * rig.G, oy * rig.G, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            ddy = cv2.remap(dy, ox * rig.G, oy * rig.G, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            ox = ox - ddx
            oy = oy - ddy
        return cv2.remap(img, ox * f, oy * f, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)


class LayeredSource:
    """Source animée par calques : l'image est recomposée à chaque frame
    (calques découpés + pivots + parents), puis filmée par la caméra."""

    def __init__(self, ls):
        self.ls = ls
        ls.prepare(layers.PARTS[ls.name]['scale'])
        gy, gx = np.mgrid[0:OUT, 0:OUT].astype(np.float32)
        self.gx, self.gy = gx - HALF + 0.5, gy - HALF + 0.5
        self.levels = None

    def set_time(self, tau):
        self.levels = self.ls.frame(tau)

    def sample(self, cx, cy, win, rot_deg):
        f, img = min(self.levels, key=lambda L: abs(math.log(win * L[0] / OUT) - math.log(1.08)))
        k = win / OUT
        th = math.radians(rot_deg)
        ca, sa = math.cos(th) * k, math.sin(th) * k
        ox = cx + ca * self.gx - sa * self.gy
        oy = cy + sa * self.gx + ca * self.gy
        return cv2.remap(img, ox * f, oy * f, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)


SOURCES = {}
LEAKS = {}

# couleur, centre (x, y normalisés), rayon, intensité
LEAK_CFG = {'A': ((1.0, 0.80, 0.92), (0.55, -0.15), 0.55, 0.55),
            'B': ((1.0, 0.95, 0.95), (0.05, 0.05), 0.45, 0.30),
            'C': ((1.0, 0.93, 0.85), (0.78, 0.30), 0.50, 0.30)}


def init_worker(layers_dir):
    global SOURCES, VIG
    cv2.setNumThreads(1)
    sets = layers.load_all(layers_dir)       # calques PNG exportés par layers.py
    for k, ls in sets.items():
        SOURCES[k] = LayeredSource(ls)
    yy, xx = np.mgrid[0:OUT, 0:OUT].astype(np.float32)
    r = np.sqrt(((xx - HALF) / HALF) ** 2 + ((yy - HALF) / HALF) ** 2)
    for k, (col, (lx, ly), rad, it) in LEAK_CFG.items():
        d2 = ((xx / OUT - lx) ** 2 + (yy / OUT - ly) ** 2) / rad ** 2
        LEAKS[k] = (np.exp(-d2)[..., None] * np.array(col, np.float32) * it).astype(np.float32)
    VIG = (1 - 0.20 * np.clip(r - 0.45, 0, None) ** 1.6)[..., None].astype(np.float32)


# ----------------------------------------------------------------- rendu d'un plan


def render_shot(name, t0seg, f):
    src = SOURCES[name]
    shutter = 1.0
    c_now = camera(name, f)
    c_prev = camera(name, max(t0seg, f - shutter))

    def pose(c):
        cx, cy, win, sh, _, _, _ = c
        s = win / OUT
        return cx + sh[0] * s, cy + sh[1] * s, win, sh[2]

    p1, p0 = pose(c_now), pose(c_prev)
    _, _, win, _, blur, radial, g = c_now
    ext = (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * OUT / win
           + abs(p1[2] - p0[2]) / win * HALF + abs(p1[3] - p0[3]) * 9
           + math.hypot(*blur) + radial * HALF)
    n = int(min(56, max(1, math.ceil(ext / 1.4))))
    acc = np.zeros((OUT, OUT, 3), np.float32)
    tau = (f - t0seg) / FPS
    src.set_time(tau)
    for i in range(n):
        s = (i + 0.5) / n if n > 1 else 1.0
        ts = max(t0seg, f - shutter * (1 - s))
        cx, cy, w, rot = pose(camera(name, ts))
        q = (s - 0.5)
        sc = w / OUT
        cx += blur[0] * q * sc
        cy += blur[1] * q * sc
        w *= (1 + radial * q)
        acc += src.sample(cx, cy, w, rot).astype(np.float32)
    x = acc / (255.0 * n)
    if name in rig.SPARKLE:
        x = sparkle(x, name, p1, tau)
    x = grade(x, LEAKS.get(name))
    if g > 0:
        x = glitch(x, g, f)
    return x


def sparkle(x, name, pose, tau):
    """Étincelle scintillante (image 4), suit la caméra."""
    sxp, syp = rig.SPARKLE[name]
    cx, cy, win, rot = pose
    k = win / OUT
    th = math.radians(rot)
    vx, vy = (sxp - cx) / k, (syp - cy) / k
    ox = vx * math.cos(th) + vy * math.sin(th) + HALF
    oy = -vx * math.sin(th) + vy * math.cos(th) + HALF
    if not (-80 < ox < OUT + 80 and -80 < oy < OUT + 80):
        return x
    it = 0.55 + 0.45 * math.sin(2 * math.pi * 1.7 * tau)
    yy, xx = np.ogrid[0:OUT, 0:OUT]
    X, Y = (xx - ox).astype(np.float32), (yy - oy).astype(np.float32)
    L = 70 * it + 20
    star = (np.exp(-(X / L) ** 2 - (Y / 2.2) ** 2) + np.exp(-(Y / L) ** 2 - (X / 2.2) ** 2)
            + 0.9 * np.exp(-(X ** 2 + Y ** 2) / (2 * (6 + 4 * it) ** 2)))
    star = np.clip(star * it, 0, 1)[..., None] * np.array([1.0, 0.93, 0.62], np.float32)
    return 1 - (1 - x) * (1 - star)


LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def grade(x, leak=None):
    lum = x @ LUMA
    x = x + 0.20 * (x * x * (3 - 2 * x) - x)                  # contraste (courbe en S)
    l = (x @ LUMA)[..., None]
    x = l + (x - l) * 1.08                                       # saturation
    hl = (np.clip((lum - 0.70) / 0.30, 0, 1)[..., None] * x)
    small = Image.fromarray((np.clip(hl, 0, 1) * 255).astype(np.uint8)).resize((270, 270), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(9))
    b = np.asarray(small.resize((OUT, OUT), Image.BICUBIC), np.float32) / 255
    x = 1 - (1 - np.clip(x, 0, 1)) * (1 - 0.50 * b)             # bloom (screen)
    soft = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).resize((180, 180), Image.BILINEAR)
    soft = np.asarray(soft.filter(ImageFilter.GaussianBlur(6)).resize((OUT, OUT), Image.BICUBIC), np.float32) / 255
    x = 1 - (1 - x) * (1 - 0.16 * soft)                          # glow doux global
    if leak is not None:
        x = 1 - (1 - x) * (1 - leak)                             # light leak
    x = x * VIG
    return np.clip(x, 0, 1)


def glitch(x, g, seed):
    """Glitch flash : étirement vertical colonne par colonne + surexposition + RVB décalé."""
    H, W, _ = x.shape
    L = int(3 + 12 * g)
    p = np.pad(x, ((L, L), (0, 0), (0, 0)), mode='edge')
    cs = np.cumsum(p, axis=0, dtype=np.float32)
    cs = np.concatenate([np.zeros((1, W, 3), np.float32), cs], axis=0)
    sm = (cs[2 * L:2 * L + H] - cs[0:H]) / (2 * L)
    rng = np.random.default_rng(int(seed))
    off = np.empty(W, np.int64)
    i = 0
    while i < W:
        wcol = int(rng.integers(1, 4))
        off[i:i + wcol] = int(rng.normal(0, 48 * g))
        i += wcol
    idx = np.clip(np.arange(H)[:, None] + off[None, :], 0, H - 1)[..., None]
    sm = np.take_along_axis(sm, np.broadcast_to(idx, (H, W, 3)), axis=0)
    m = min(1.0, 1.05 * g)
    y = x * (1 - m) + sm * m
    sh = int(round(7 * g))
    if sh:
        y[..., 0] = np.roll(y[..., 0], sh, axis=1)
        y[..., 2] = np.roll(y[..., 2], -sh, axis=1)
    y = y + (1 - y) * 0.26 * g
    return np.clip(y, 0, 1)


# ----------------------------------------------------------------- outro TV


def render_outro(f):
    yy, xx = np.mgrid[0:OUT, 0:OUT].astype(np.float32)
    nx, ny = (xx - HALF) / HALF, (yy - HALF) / HALF
    img = np.zeros((OUT, OUT), np.float32)
    k = f - 779
    if k <= 3:                                   # flash blanc ovale, coins sombres
        r = (np.abs(nx) ** 2.3 + np.abs(ny * 0.97) ** 2.3) ** (1 / 2.3)
        img = np.clip(1 - (r - 0.86) / 0.36, 0, 1) ** 1.4
    elif k <= 6:                                 # écrasement vertical en bande lumineuse
        h, bg = {4: (0.55, 0.85), 5: (0.32, 0.72), 6: (0.08, 0.18)}[k]
        band = np.exp(-(ny / h) ** 2) * np.exp(-(nx / 1.0) ** 4)
        img = np.maximum(bg * (1 - 0.22 * (nx ** 2 + ny ** 2)), band)
    elif k <= 19:                                # ligne qui se rétracte vers le centre
        u = (k - 7) / 12
        wl = 1.05 * (1 - u) ** 1.5 + 0.03
        th = (5.0 - 2.0 * u) / HALF
        line = np.exp(-(ny / th) ** 2) * np.exp(-(nx / wl) ** 4)
        core = np.exp(-(nx / (wl * 0.35 + 0.015)) ** 2)
        img = np.clip(line * (0.55 + 0.6 * core), 0, 1)
        glow = np.exp(-(ny / (th * 5)) ** 2) * np.exp(-(nx / wl) ** 2) * 0.22
        img = np.clip(img + glow, 0, 1)
    elif k <= 25:                                # point qui s'éteint
        u = (k - 20) / 5
        rad = (6 - 4.5 * u) / HALF
        img = np.exp(-((nx / (rad * 1.8)) ** 2 + (ny / rad) ** 2)) * (1 - 0.7 * u)
    return np.repeat(img[..., None], 3, axis=2)


# ----------------------------------------------------------------- frame / main


def render_frame(f):
    name, t0 = seg_of(f)
    if name:
        x = render_shot(name, t0, f)
        im = Image.fromarray((x * 255 + 0.5).astype(np.uint8))
        im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=60, threshold=2))
        return f, im.tobytes()
    x = render_outro(f)
    return f, (x * 255 + 0.5).astype(np.uint8).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', required=True)
    ap.add_argument('--layers', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'layers'),
                    help='dossier des calques (produit par layers.py)')
    ap.add_argument('--out')
    ap.add_argument('--frames', help='liste d\'images à exporter en PNG (test)')
    ap.add_argument('--png-dir')
    ap.add_argument('--jobs', type=int, default=os.cpu_count())
    a = ap.parse_args()

    if a.frames:
        init_worker(a.layers)
        os.makedirs(a.png_dir, exist_ok=True)
        for f in [int(v) for v in a.frames.split(',')]:
            _, buf = render_frame(f)
            Image.frombytes('RGB', (OUT, OUT), buf).save(os.path.join(a.png_dir, f'{f:04d}.png'))
        return

    import multiprocessing as mp
    cv2.setNumThreads(1)
    enc = subprocess.Popen([
        'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT}x{OUT}',
        '-r', str(FPS), '-i', '-', '-i', a.ref, '-map', '0:v', '-map', '1:a',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        # HEVC comme la source (Main, 4:2:0, BT.709), en qualité nettement supérieure à son débit
        # (1,44 Mb/s) pour ne pas ajouter de perte de compression au réencodage.
        '-c:v', 'libx265', '-preset', 'slow', '-crf', '16', '-profile:v', 'main', '-tag:v', 'hvc1',
        '-x265-params', 'log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
        '-c:a', 'copy', '-movflags', '+faststart', '-t', f'{NFR / FPS:.3f}', a.out], stdin=subprocess.PIPE)

    # 1) intro d'origine, image par image
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', a.ref, '-frames:v', str(INTRO_END),
                            '-vf', 'scale=in_color_matrix=bt709:in_range=tv,format=rgb24',
                            '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    fs = OUT * OUT * 3
    n = 0
    while n < INTRO_END:
        buf = dec.stdout.read(fs)
        if len(buf) < fs:
            break
        enc.stdin.write(buf)
        n += 1
    dec.wait()
    if n != INTRO_END:
        sys.exit(f'intro incomplète: {n} images')

    # 2) acte 2 + outro, rendus en parallèle
    with mp.get_context('spawn').Pool(a.jobs, initializer=init_worker, initargs=(a.layers,)) as pool:
        for f, buf in pool.imap(render_frame, range(INTRO_END, NFR), chunksize=2):
            enc.stdin.write(buf)
            if f % 30 == 0:
                print(f'frame {f}/{NFR}', file=sys.stderr, flush=True)
    enc.stdin.close()
    sys.exit(enc.wait())


if __name__ == '__main__':
    main()
