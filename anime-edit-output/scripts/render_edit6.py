#!/usr/bin/env python3
"""Edit « 6 images » : intro fournie + musique fournie, style famille A de la bible v2.

Structure (30 i/s, 1080 × 1080) :
  - 0 → 6,30 s : intro fournie (189 images), copiée telle quelle ; ses 4 dernières images
    partent en flou blanc vers le drop (règle 2 de la bible) ;
  - 6,30 s : drop, sur l'attaque forte à 43,474 s de la musique (fin du pont calme) ;
  - 16 temps à 129,2 BPM (0,4644 s = 13,93 images) : une frappe par temps, 7 plans ;
  - 13,73 s : flash ovale, ligne qui se rétracte, puis 1,3 s de noir (la musique continue).

Usage :
  python3 render_edit6.py --src ../assets/source/edit6 --layers ../assets/layers/edit6 --out ../render/edit6.mp4
  python3 render_edit6.py ... --frames 189,200,260 --png-dir DIR        (tests)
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
import edit6_layers  # noqa: E402,F401  (enregistre les calques E1..E6)
import layers  # noqa: E402
from render_edit import LayeredSource, glitch, glitch_env, e_out, e_in, e_inout, e_sine  # noqa: E402

FPS = 30
OUT = 1080
HALF = OUT / 2
INTRO = 189                      # images de l'intro (6,30 s)
MUSIC_DROP = 43.474              # attaque forte mesurée dans la musique (s)
MUSIC_START = MUSIC_DROP - INTRO / FPS
BEAT_F = 0.46440 * FPS           # 13,93 images
BEATS = [round(INTRO + k * BEAT_F) for k in range(17)]
# 189 203 217 231 245 259 273 287 300 314 328 342 356 370 384 398 412
OUTRO = BEATS[16]
NFR = OUTRO + 13 + 39            # animation de sortie + 1,3 s de noir
TOTAL_S = NFR / FPS

b = BEATS

# ----------------------------------------------------------------- plans
# cam : clés (image, (cx, cy, win), easing) en pixels de l'image source préparée ; win = largeur vue
# rot : clés (image, degrés)
SHOTS = [
    # 1. image 1 (porte) sur le drop : arrive en zoom (zoom_transition_in), flash + glitch ;
    #    descend vers les mains pendant que les bras balancent ; sort en zoom-through
    dict(name='E1', f0=b[0], f1=b[4], look='ambre', scale=1.7,
         cam=[(b[0], (512, 520, 450)), (b[0] + 11, (512, 600, 800), 'out'), (b[2], (512, 640, 830), 'lin'),
              (b[2] + 10, (512, 890, 880), 'inout'), (b[4] - 7, (512, 930, 900), 'lin'),
              (b[4] - 1, (512, 640, 470), 'in')],
         rot=[(b[0], -3.0), (b[0] + 11, 0.0, 'out')]),
    # 2. gros plan blessé : entre en zoom depuis le zoom-through
    dict(name='E4', f0=b[4], f1=b[6], look='rose', scale=2.0,
         cam=[(b[4], (700, 320, 420)), (b[4] + 11, (660, 400, 760), 'out'), (b[6], (650, 420, 800), 'lin')],
         rot=[(b[4], -2.5), (b[4] + 11, 0.0, 'out')]),
    # 3. face-à-face en trame : entrée par glitch, sortie en whip vers la gauche
    dict(name='E6', f0=b[6], f1=b[8], look='trame', scale=1.9,
         cam=[(b[6], (330, 330, 430)), (b[6] + 12, (360, 410, 590), 'out'), (b[8] - 5, (362, 418, 605), 'lin'),
              (b[8] - 1, (640, 418, 605), 'in')],
         rot=[(b[6], 0.0)]),
    # 4. cadran : arrive en glissant depuis la droite (whip), l'aiguille bat la mesure
    dict(name='E3', f0=b[8], f1=b[10], look='violet', scale=1.6,
         cam=[(b[8], (250, 580, 720)), (b[8] + 8, (630, 570, 720), 'out'), (b[10], (630, 560, 690), 'lin')],
         rot=[(b[8], 0.0)]),
    # 5. pelle : entrée en tournant (spin_in), puis pan rapide vers le bas jusqu'aux ゴゴ
    dict(name='E2', f0=b[10], f1=b[12], look='vert', scale=2.6,
         cam=[(b[10], (360, 280, 240)), (b[10] + 12, (330, 330, 380), 'out'), (b[11], (325, 360, 420), 'lin'),
              (b[11] + 10, (295, 800, 480), 'inout'), (b[12], (295, 815, 480), 'lin')],
         rot=[(b[10], -100.0), (b[10] + 12, 0.0, 'out')]),
    # 6. fenêtre : glitch d'entrée, punch arrière, sort en zoom-through sur la tête
    dict(name='E5', f0=b[12], f1=b[14], look='or', scale=1.4,
         cam=[(b[12], (640, 440, 700)), (b[12] + 12, (580, 530, 930), 'out'), (b[14] - 7, (575, 540, 950), 'lin'),
              (b[14] - 1, (730, 260, 480), 'in')],
         rot=[(b[12], -1.5), (b[12] + 12, 0.0, 'out'), (b[14] - 7, 0.0), (b[14] - 1, 5.0, 'in')]),
    # 7. final : gros plan, flash, puis zoom-through dans l'œil -> extinction TV
    dict(name='E4', f0=b[14], f1=b[16], look='rose', scale=2.4, key='E4b',
         cam=[(b[14], (720, 280, 330)), (b[14] + 11, (690, 360, 620), 'out'), (b[15] + 4, (660, 410, 700), 'lin'),
              (b[16] - 1, (735, 265, 260), 'in')],
         rot=[(b[14], 3.0), (b[14] + 11, 0.0, 'out'), (b[15] + 4, 0.0), (b[16] - 1, -5.0, 'in')]),
]
CUTS = [s['f0'] for s in SHOTS]

# frappes (bible v2, mesuré) : (image, amplitude en fraction de la largeur vue, rotation max, durée en images)
HITS = [(b[0], 0.070, 1.6, 10)] + [(b[k], 0.055 if b[k] in CUTS else 0.048, 1.3, 9) for k in range(1, 15)] \
    + [(b[15], 0.030, 0.8, 6)]
# zoom punch sur les temps sans coupe (skill alight-motion-edit : 100 -> 112-118 %, retour en 0,3 s expo_out)
PUNCH = {b[k]: (1.16 if k in (2, 13) else 1.12) for k in range(1, 16) if b[k] not in CUTS}
# tilt (skill alight-motion-edit) : coup de rotation avec rebond sur 2 accents
TILT = {b[2]: 6.0, b[9]: -6.0, b[13]: 5.0}
FLASH = {b[0]: 1.0, b[0] + 1: 0.55, b[2]: 0.4, b[4]: 0.7, b[8]: 0.6, b[10]: 0.8, b[14]: 1.0, b[14] + 1: 0.5}
GLITCH = [(b[0], 6), (b[6], 9), (b[12], 9)]
WHIP = {b[2]: (0, 0.5), b[2] + 1: (0, 0.5), b[2] + 2: (0, 0.3),
        b[8] - 2: (0.8, 0), b[8] - 1: (1.2, 0), b[8]: (1.2, 0), b[8] + 1: (0.7, 0), b[8] + 2: (0.3, 0),
        b[11] + 3: (0, 0.4), b[11] + 4: (0, 0.5), b[11] + 5: (0, 0.4)}
BLUE = {b[9]: 1.0, b[9] + 1: 1.0, b[9] + 2: 0.6}


def punch(f):
    """Facteur d'échelle du zoom punch (1 = rien)."""
    v = 1.0
    for t0, amt in PUNCH.items():
        x = f - t0
        if 0 <= x < 10:
            env = min(1.0, (x + 1) / 1.0) * (1 - e_out(min(1.0, x / 9.0)))
            v *= 1 + (amt - 1) * env
    return v


def tilt(f):
    r = 0.0
    for t0, deg in TILT.items():
        x = (f - t0) / FPS
        if 0 <= x < 0.45:
            r += deg * math.exp(-x / 0.12) * math.cos(2 * math.pi * x / 0.5)
    return r


def keyed(f, keys):
    if f <= keys[0][0]:
        return keys[0][1]
    for k0, k1 in zip(keys, keys[1:]):
        if f <= k1[0]:
            ease = {'out': e_out, 'in': e_in, 'inout': e_inout, 'lin': lambda x: x}[k1[2] if len(k1) > 2 else 'lin']
            u = ease((f - k0[0]) / (k1[0] - k0[0]))
            a, c = k0[1], k1[1]
            if isinstance(a, tuple):
                return tuple(x + (y - x) * u for x, y in zip(a, c))
            return a + (c - a) * u
    return keys[-1][1]


def shake30(f, t0, amp, rot, dur, seed):
    """Rafale : une nouvelle position toutes les 3 images (bouge sur 1 image, tient 2),
    axes X et Y mêlés, amplitude forte au début puis arrêt net (bible v2, § 4)."""
    if f < t0 or f > t0 + dur + 3:
        return 0.0, 0.0, 0.0

    def key(k):
        if k < 0 or 3 * k >= dur:
            return 0.0, 0.0, 0.0
        dec = max(0.0, 1 - (3 * k) / (dur + 3)) ** 0.8
        r = np.random.default_rng(seed * 100 + k)
        ang = math.pi * k + r.uniform(-1.0, 1.0) + seed * 0.7
        mag = amp * r.uniform(0.7, 1.0) * dec
        return mag * math.cos(ang), mag * math.sin(ang), rot * r.uniform(-1, 1) * dec

    u = (f - t0) / 3
    k = int(math.floor(u))
    fr = u - k
    p1 = key(k)
    if fr < 1 / 3:
        p0 = key(k - 1)
        s = e_sine(fr * 3)
        return tuple(a + (c - a) * s for a, c in zip(p0, p1))
    return p1


def shot_of(f):
    for i, s in enumerate(SHOTS):
        if s['f0'] <= f < s['f1']:
            return i, s
    return None, None


def camera(s, f):
    cx, cy, win = keyed(f, s['cam'])
    rot = keyed(f, s['rot'])
    dx = dy = dr = 0.0
    for t0, amp, r, dur in HITS:
        x, y, z = shake30(f, t0, amp, r, dur, t0)
        dx, dy, dr = dx + x, dy + y, dr + z
    return cx + dx * win, cy + dy * win, win / punch(f), rot + dr + tilt(f)


# ----------------------------------------------------------------- look


def s_curve(x, k):
    return x + k * (x * x * (3 - 2 * x) - x)


def glow(x, strength, thr=0.68, sigma=18):
    lum = x @ np.array([0.299, 0.587, 0.114], np.float32)
    hi = np.clip((lum - thr) / (1 - thr), 0, 1)[..., None] * x
    g = cv2.GaussianBlur(hi, (0, 0), sigma) + 0.5 * cv2.GaussianBlur(hi, (0, 0), sigma * 3)
    return 1 - (1 - x) * (1 - np.clip(g * strength, 0, 1))          # écran


LOOKS = {   # teinte (R, G, B), saturation, contraste S, glow, voile chaud en haut (couleur, force)
    'rose': ((1.04, 0.97, 1.00), 0.92, 0.35, 0.45, ((1.0, 0.55, 0.6), 0.10)),
    'ambre': ((1.05, 0.99, 0.88), 0.88, 0.40, 0.35, ((1.0, 0.7, 0.35), 0.14)),
    'violet': ((0.95, 0.93, 1.10), 0.95, 0.40, 0.40, None),
    'vert': ((0.97, 1.03, 0.98), 0.90, 0.35, 0.35, ((1.0, 0.85, 0.5), 0.08)),
    'or': ((1.06, 1.00, 0.86), 0.90, 0.35, 0.60, ((1.0, 0.8, 0.45), 0.16)),
}

_YY, _XX = np.mgrid[0:OUT, 0:OUT].astype(np.float32)
_TOP = np.clip(1 - _YY / (OUT * 0.55), 0, 1)[..., None] ** 2
_VIG = (1 - 0.22 * (((_XX - HALF) / HALF) ** 2 + ((_YY - HALF) / HALF) ** 2))[..., None]


def halftone(x, invert):
    """Noir et blanc en trame de points ; inversé sur le 2e temps du plan (V3 : « trame inversée »)."""
    lum = cv2.GaussianBlur(x @ np.array([0.299, 0.587, 0.114], np.float32), (0, 0), 1.2)
    lo, hi = np.percentile(lum, 4), np.percentile(lum, 96)
    lum = np.clip((lum - lo) / max(hi - lo, 1e-3), 0, 1)
    v = s_curve(1 - lum if invert else lum, 0.9)
    c = 2 * math.pi / 8.0
    u, w = (_XX + _YY) * c / math.sqrt(2), (_XX - _YY) * c / math.sqrt(2)
    screen = 0.5 + 0.25 * (np.cos(u) + np.cos(w))
    d = np.clip((v - screen) / 0.10 + 0.5, 0, 1)
    d = np.where(v > 0.85, 1.0, np.where(v < 0.15, 0.0, d))
    return np.repeat(d[..., None], 3, axis=2).astype(np.float32) * np.array([0.97, 0.97, 1.0], np.float32)


def grade(x, look, f=0):
    if look == 'trame':
        return halftone(x, invert=b[7] <= f < b[7] + 3)     # inversion brève sur le 2e temps (lisibilité)
    tint, sat, con, gl, leak = LOOKS[look]
    x = np.clip(x * np.array(tint, np.float32), 0, 1)
    lum = (x @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    x = np.clip(lum + (x - lum) * sat, 0, 1)
    x = s_curve(x, con)
    x = glow(x, gl)
    if leak:
        col, k = leak
        x = 1 - (1 - x) * (1 - _TOP * k * np.array(col, np.float32))
    return np.clip(x * _VIG, 0, 1)


# ----------------------------------------------------------------- rendu d'un plan

SOURCES = {}
LAYERS_DIR = None


class MirrorSource(LayeredSource):
    """Comme LayeredSource, mais les bords sont en miroir (équivalent de l'effet Tile miroir d'AM)."""

    def sample(self, cx, cy, win, rot_deg):
        f, img = min(self.levels, key=lambda L: abs(math.log(win * L[0] / OUT) - math.log(1.08)))
        k = win / OUT
        th = math.radians(rot_deg)
        ca, sa = math.cos(th) * k, math.sin(th) * k
        ox = cx + ca * self.gx - sa * self.gy
        oy = cy + sa * self.gx + ca * self.gy
        return cv2.remap(img, ox * f, oy * f, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)


def source(s):
    key = s.get('key', s['name'])
    if key not in SOURCES:
        ls = layers.LayerSet.load(s['name'], os.path.join(LAYERS_DIR, s['name']))
        SOURCES[key] = MirrorSource(ls, s['scale'])
    return SOURCES[key]


def render_shot(s, f):
    src = source(s)
    src.set_time((f - s['f0']) / FPS)
    shutter = 0.75
    p1 = camera(s, f)
    p0 = camera(s, max(s['f0'], f - shutter))
    wx, wy = WHIP.get(f, (0.0, 0.0))
    ext = (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * OUT / p1[2] + abs(p1[2] - p0[2]) / p1[2] * HALF
           + abs(p1[3] - p0[3]) * 9 + math.hypot(wx, wy) * 0.25 * OUT)
    n = int(min(48, max(1, math.ceil(ext / 1.5))))
    acc = np.zeros((OUT, OUT, 3), np.float32)
    for i in range(n):
        q = (i + 0.5) / n if n > 1 else 1.0
        cx, cy, w, rot = camera(s, max(s['f0'], f - shutter * (1 - q)))
        cx += wx * (q - 0.5) * 0.25 * w
        cy += wy * (q - 0.5) * 0.25 * w
        acc += src.sample(cx, cy, w, rot).astype(np.float32)
    x = np.clip(acc / (255.0 * n), 0, 1)
    x = grade(x, s['look'], f)
    if f in BLUE:                                     # teinte unie bleue sur une frappe
        lum = (x @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
        blue = np.clip(s_curve(lum, 0.6) * np.array([0.35, 0.55, 1.15], np.float32) + np.array([0.02, 0.04, 0.10]), 0, 1)
        x = x + (blue - x) * BLUE[f]
    for t0, dur in GLITCH:
        g = glitch_env(f, t0, dur)
        if g > 0:
            x = glitch(x, g, f)
    if f in FLASH:
        x = x + (1 - x) * FLASH[f]
    rng = np.random.default_rng(f)
    x = x + rng.normal(0, 0.008, (OUT, OUT, 1)).astype(np.float32)
    return np.clip(x, 0, 1)


def render_outro(f):
    """Flash ovale, écrasement, ligne qui se rétracte, point qui s'éteint, puis noir.
    Mêmes étapes que la sortie des références (mesurées à 60 i/s), comptées en 1/60 s."""
    k = (f - OUTRO) * 2
    nx, ny = (_XX - HALF) / HALF, (_YY - HALF) / HALF
    img = np.zeros((OUT, OUT), np.float32)
    if k <= 4:
        r = (np.abs(nx) ** 2.3 + np.abs(ny * 0.97) ** 2.3) ** (1 / 2.3)
        img = np.clip(1 - (r - 0.86) / 0.36, 0, 1) ** 1.4
    elif k <= 6:
        h, bg = {6: (0.32, 0.72)}.get(k, (0.32, 0.72))
        band = np.exp(-(ny / h) ** 2) * np.exp(-(nx / 1.0) ** 4)
        img = np.maximum(bg * (1 - 0.22 * (nx ** 2 + ny ** 2)), band)
    elif k <= 19:
        u = (k - 7) / 12
        wl = 1.05 * (1 - u) ** 1.5 + 0.03
        th = (5.0 - 2.0 * u) / HALF
        line = np.exp(-(ny / th) ** 2) * np.exp(-(nx / wl) ** 4)
        core = np.exp(-(nx / (wl * 0.35 + 0.015)) ** 2)
        img = np.clip(line * (0.55 + 0.6 * core), 0, 1)
        img = np.clip(img + np.exp(-(ny / (th * 5)) ** 2) * np.exp(-(nx / wl) ** 2) * 0.22, 0, 1)
    elif k <= 25:
        u = (k - 20) / 5
        rad = (6 - 4.5 * u) / HALF
        img = np.exp(-((nx / (rad * 1.8)) ** 2 + (ny / rad) ** 2)) * (1 - 0.7 * u)
    return np.repeat(img[..., None], 3, axis=2)


def render_frame(f):
    i, s = shot_of(f)
    if s is not None:
        x = render_shot(s, f)
        im = Image.fromarray((x * 255 + 0.5).astype(np.uint8))
        im = im.filter(ImageFilter.UnsharpMask(radius=1.3, percent=55, threshold=2))
        return f, im.tobytes()
    return f, (render_outro(f) * 255 + 0.5).astype(np.uint8).tobytes()


def init_worker(layers_dir):
    global LAYERS_DIR
    LAYERS_DIR = layers_dir
    cv2.setNumThreads(1)


def intro_frames(path):
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-frames:v', str(INTRO),
                            '-vf', 'scale=in_color_matrix=bt709:in_range=tv,format=rgb24', '-f', 'rawvideo', '-'],
                           stdout=subprocess.PIPE)
    fs = OUT * OUT * 3
    for n in range(INTRO):
        buf = dec.stdout.read(fs)
        if len(buf) < fs:
            sys.exit(f'intro incomplète : {n} images')
        k = n - (INTRO - 4)
        if k >= 0:                                   # départ en flou blanc juste avant le drop
            u = (k + 1) / 4
            x = np.frombuffer(buf, np.uint8).reshape(OUT, OUT, 3).astype(np.float32) / 255
            x = cv2.GaussianBlur(x, (0, 0), 1 + 10 * u * u)
            x = cv2.blur(x, (1, int(1 + 60 * u * u)))
            x = x + (1 - x) * 0.55 * u * u
            buf = (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()
        yield buf
    dec.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True, help='dossier avec intro.mov et musique.mov')
    ap.add_argument('--layers', required=True)
    ap.add_argument('--out')
    ap.add_argument('--frames')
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
    music = os.path.join(a.src, 'musique.mov')
    fade0 = TOTAL_S - 0.45
    enc = subprocess.Popen([
        'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT}x{OUT}', '-r', str(FPS),
        '-i', '-', '-ss', f'{MUSIC_START:.4f}', '-t', f'{TOTAL_S:.4f}', '-i', music,
        '-map', '0:v', '-map', '1:a',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx265', '-preset', 'slow', '-crf', '18', '-profile:v', 'main', '-tag:v', 'hvc1',
        '-x265-params', 'log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
        '-af', f'afade=t=out:st={fade0:.3f}:d=0.45', '-c:a', 'aac', '-b:a', '256k', '-ar', '44100',
        '-movflags', '+faststart', '-t', f'{TOTAL_S:.4f}', a.out], stdin=subprocess.PIPE)
    for buf in intro_frames(os.path.join(a.src, 'intro.mov')):
        enc.stdin.write(buf)
    with mp.get_context('spawn').Pool(a.jobs, initializer=init_worker, initargs=(a.layers,)) as pool:
        for f, buf in pool.imap(render_frame, range(INTRO, NFR), chunksize=2):
            enc.stdin.write(buf)
            if f % 30 == 0:
                print(f'image {f}/{NFR}', file=sys.stderr, flush=True)
    enc.stdin.close()
    sys.exit(enc.wait())


if __name__ == '__main__':
    main()
