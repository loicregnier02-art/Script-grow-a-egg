#!/usr/bin/env python3
"""Anime edit renderer.

Garde l'intro de la vidéo de référence (images 0-471, jusqu'au fondu au noir) et sa
piste audio, puis reproduit l'acte 2 de la référence avec les 4 images fournies,
découpées en calques animés :
- caméra mesurée image par image sur la référence (assets/ref-camera.json) ;
- couleurs et décors tirés de la référence (assets/ref-colour.json, assets/refmatch/) ;
- shakes, flous, glitchs et extinction TV aux images où la référence les montre.

Usage:
  python3 layers.py --ref REF.mp4 --src ../assets/source --models MODELS --out ../assets/layers   (calques)
  python3 refmatch.py register|build ...                                                       (mesures)
  python3 render_edit.py --ref REF.mp4 --out OUT.mp4
  python3 render_edit.py --ref REF.mp4 --frames 472,500,549 --png-dir DIR   (tests)
"""
import argparse
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


def glitch_env(t, t0, dur=12):
    """Enveloppe du glitch : montée (1/3), plateau (1/6), descente (1/2)."""
    x = (t - t0) * 12 / dur
    if x < 0 or x > 12:
        return 0.0
    if x < 4:
        return e_out(x / 4)
    if x < 6:
        return 1.0
    return (1 - (x - 6) / 6) ** 1.5


# ----------------------------------------------------------------- caméra par plan
# Trajectoire de base : mesurée image par image sur la référence (refmatch.py,
# assets/ref-camera.json). Les shakes, flous de mouvement, flous radiaux et glitchs
# sont ajoutés par-dessus, aux images où la référence les montre.

SEGMENTS = [('A', 472, 549), ('B', 549, 629), ('C', 629, 707), ('D', 707, 779)]
PLATE_SWITCH = {'A': 515, 'C': 670}          # décor large -> décor rapproché (pendant le glitch)
TRACK = {}
OFFSET = {'A': (0.0, 0.0), 'B': (0.0, 0.0), 'C': (0.0, 0.0), 'D': (0.0, 0.0)}


def load_track(path):
    t = json.load(open(path))
    for name, s0, s1 in SEGMENTS:
        fr = t[name]['frames']
        TRACK[name] = np.array([fr[str(f)] for f in range(s0, s1)], np.float64)


def seg_of(f):
    for name, a, b in SEGMENTS:
        if a <= f < b:
            return name, a
    return None, None


def base_cam(name, t):
    s0 = dict((n, a) for n, a, _ in SEGMENTS)[name]
    arr = TRACK[name]
    x = min(max(t - s0, 0.0), len(arr) - 1.0)
    i = min(int(x), len(arr) - 2)
    u = x - i
    cx, cy, win, rot = arr[i] * (1 - u) + arr[i + 1] * u
    ox, oy = OFFSET[name]
    return float(cx + ox), float(cy + oy), float(win), float(rot)


def camera(name, t):
    """Retourne cx, cy, win, rot (toile), shake (px sortie, px sortie, deg),
    blur (vecteur px sortie), radial (fraction), glitch (0..1)."""
    cx, cy, win, rot = base_cam(name, t)
    blur = (0.0, 0.0)
    radial = 0.0
    g = 0.0
    if name == 'A':      # drop 7,87 s : révélation floue, glitch 508, zoom rapproché, zoom-through 541
        s1 = shake(t, 472, 15, 70, 1.4, 1)
        s2 = shake(t, 508, 14, 30, 0.6, 2)
        s3 = shake(t, 541, 8, 16, 0.5, 3)
        sh = tuple(a + b + c for a, b, c in zip(s1, s2, s3))
        r = ramp(t, 472, 10)
        blur = (55 * r, 120 * r)
        radial = 0.35 * ramp(t, 472, 6) + 0.30 * (max(0.0, t - 542) / 7) ** 2
        g = glitch_env(t, 508, 14)
    elif name == 'B':    # entrée par zoom-through, très secouée, puis lent zoom avant
        sh = shake(t, 549, 15, 55, 1.2, 4)
        r = ramp(t, 549, 13)
        blur = (15 * r, 120 * r)
        radial = 0.14 * ramp(t, 549, 8)
    elif name == 'C':    # entrée secouée, plan large, glitch 663, plan rapproché
        s1 = shake(t, 629, 15, 75, 1.6, 5)
        s2 = shake(t, 663, 14, 26, 0.5, 6)
        sh = tuple(a + b for a, b in zip(s1, s2))
        r = ramp(t, 629, 13)
        blur = (120 * r, 75 * r)
        radial = 0.2 * ramp(t, 629, 7)
        g = glitch_env(t, 663, 16)
    elif name == 'D':    # entrée penchée et secouée, pan lent, pan rapide 741-754, pan lent
        sh = shake(t, 707, 10, 90, 2.5, 7)
        r = ramp(t, 707, 10)
        blur = (-95 * r, 70 * r)
        radial = 0.10 * ramp(t, 707, 6)
    else:
        raise ValueError(name)
    return cx, cy, win, rot, sh, blur, radial, g


# ----------------------------------------------------------------- sources


class LayeredSource:
    """Source animée par calques : l'image est recomposée à chaque frame
    (calques découpés + pivots + parents, sur le décor), puis filmée par la caméra."""

    def __init__(self, ls, f):
        self.ls = ls
        ls.prepare(f)
        gy, gx = np.mgrid[0:OUT, 0:OUT].astype(np.float32)
        self.gx, self.gy = gx - HALF + 0.5, gy - HALF + 0.5
        self.levels = None

    def set_time(self, tau, plate=None, overlay=None):
        self.levels = self.ls.frame(tau, plate, overlay)

    def sample(self, cx, cy, win, rot_deg):
        f, img = min(self.levels, key=lambda L: abs(math.log(win * L[0] / OUT) - math.log(1.08)))
        k = win / OUT
        th = math.radians(rot_deg)
        ca, sa = math.cos(th) * k, math.sin(th) * k
        ox = cx + ca * self.gx - sa * self.gy
        oy = cy + sa * self.gx + ca * self.gy
        return cv2.remap(img, ox * f, oy * f, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


SOURCES = {}
GLOW = {}
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')


def _lab_transfer(rgb, src, ref, k):
    mu_s, sd_s = (np.array(v, np.float32) for v in src)
    mu_r, sd_r = (np.array(v, np.float32) for v in ref)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    t = (lab - mu_s) * np.clip(sd_r / sd_s, 0.5, 1.5) + mu_r
    return cv2.cvtColor(np.clip(lab + (t - lab) * k, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def _feather_borders(alpha, px):
    """Parties du personnage coupées par le bord de l'image : fondu, pas de coupe nette."""
    h, w = alpha.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    return alpha * np.clip(d / px, 0, 1) ** 1.5


def init_worker(layers_dir, assets=ASSETS):
    global SOURCES
    import refmatch
    cv2.setNumThreads(1)
    load_track(os.path.join(assets, 'ref-camera.json'))
    rc = json.load(open(os.path.join(assets, 'ref-colour.json')))
    plates_dir = os.path.join(assets, 'refmatch')

    def plate(n):
        return cv2.cvtColor(cv2.imread(os.path.join(plates_dir, n)), cv2.COLOR_BGR2RGB)

    sets = layers.load_all(layers_dir)       # calques PNG exportés par layers.py
    ud = rc['plates'].get('D', {}).get('under_sfx')
    if ud:                                   # dessous de l'onomatopée déplacée (plan D)
        im = cv2.imread(os.path.join(assets, ud), cv2.IMREAD_UNCHANGED)
        sfx = next(L for L in sets['D'].layers if L['p']['name'] == 'onomatopee_droite')
        sets['D'].layers.append(dict(p=dict(name='sous_onomatopee', order=sfx['p']['order'] - 0.5, parent=None,
                                            pivot=(0, 0), anim=lambda t: {}),
                                     rgb=cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB),
                                     alpha=im[..., 3].astype(np.float32) / 255))
        sets['D'].layers.sort(key=lambda L: L['p']['order'])
    for k, ls in sets.items():
        if k in ('B', 'C', 'D'):             # même dessin que la référence : étalonnage mesuré
            coef = rc['colour'][k]['coef']
            for L in ls.layers:
                L['rgb'] = refmatch.apply_poly(L['rgb'], coef)
            ls.base = refmatch.apply_poly(ls.base, coef)
        f = layers.PARTS[k]['scale']
        if k == 'C':                         # ciel couchant + bulle de la référence, toile élargie
            pc = rc['plates']['C']
            pl, pt, pr, pb = pc['pad']
            ls.set_canvas((ls.w + pl + pr, ls.h + pt + pb), (1.0, pl, pt),
                          {'wide': plate('C_plate_wide.png'), 'punch': plate('C_plate_punch.png')})
            OFFSET['C'] = (pl, pt)
            f = pc['scale']
        if k == 'A':                         # décor de la référence, notre personnage à la place du sien
            pa = rc['plates']['A']
            for L in ls.layers:
                L['rgb'] = _lab_transfer(L['rgb'], pa['lab_src'], pa['lab_ref'], 0.85)
                L['alpha'] = _feather_borders(L['alpha'], 70)
            m = pa['margin']
            ls.set_canvas((OUT + 2 * m, OUT + 2 * m), tuple(pa['place']),
                          {'wide': plate('A_plate_wide.png'), 'punch': plate('A_plate_punch.png')})
            OFFSET['A'] = (m, m)
            f = pa['scale']
        SOURCES[k] = LayeredSource(ls, f)
    for k, g in (rc.get('glows') or {}).items():
        if not g:
            continue
        im = cv2.cvtColor(cv2.imread(os.path.join(assets, g['file'])), cv2.COLOR_BGR2RGB).astype(np.float32)
        ls = SOURCES[k].ls
        GLOW[k] = (cv2.resize(im, (ls.W, ls.H), interpolation=cv2.INTER_CUBIC), g['envelope'])


# ----------------------------------------------------------------- rendu d'un plan


def render_shot(name, t0seg, f):
    src = SOURCES[name]
    shutter = 1.0
    c_now = camera(name, f)

    def pose(c):
        cx, cy, win, rot, sh = c[:5]
        s = win / OUT
        return cx + sh[0] * s, cy + sh[1] * s, win, rot + sh[2]

    p1, p0 = pose(c_now), pose(camera(name, max(t0seg, f - shutter)))
    blur, radial, g = c_now[5:]
    ext = (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * OUT / p1[2]
           + abs(p1[2] - p0[2]) / p1[2] * HALF + abs(p1[3] - p0[3]) * 9
           + math.hypot(*blur) + radial * HALF)
    n = int(min(56, max(1, math.ceil(ext / 1.4))))
    tau = (f - t0seg) / FPS
    plate = None
    if name in PLATE_SWITCH:
        plate = 'wide' if f < PLATE_SWITCH[name] else 'punch'
    overlay = None
    if name in GLOW:                          # lumière ajoutée par la référence, additive
        img, env = GLOW[name]
        k = float(np.interp(f, [e[0] for e in env], [e[1] for e in env]))
        if k > 0:
            overlay = lambda comp: comp + img * k
    src.set_time(tau, plate, overlay)
    acc = np.zeros((OUT, OUT, 3), np.float32)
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
    x = np.clip(acc / (255.0 * n), 0, 1)
    if g > 0:
        x = glitch(x, g, f)
    return x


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
    m = 0.8 * min(1.0, g)
    y = x * (1 - m) + sm * m
    sh = int(round(3 * g))
    if sh:
        y[..., 0] = np.roll(y[..., 0], sh, axis=1)
        y[..., 2] = np.roll(y[..., 2], -sh, axis=1)
    y = y + (1 - y) * 0.30 * g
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
