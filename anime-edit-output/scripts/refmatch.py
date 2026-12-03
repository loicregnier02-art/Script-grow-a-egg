#!/usr/bin/env python3
"""Mesures prises sur la vidéo de référence pour la reproduire fidèlement.

Les images B, C et D fournies sont d'autres versions des dessins utilisés dans la
référence. L'image A est un autre dessin du même personnage.

1. register : recale chaque image de la référence (466-839) sur l'image fournie
   (points SIFT + similarité RANSAC). Pour A, le recalage se fait sur l'image 496 de la
   référence.
2. build :
   - trajectoires de caméra par plan, mesurées puis lissées, avec raccords conçus là où
     le flou ou le glitch empêchent la mesure (assets/ref-camera.json) ;
   - étalonnage par plan : polynôme RVB qui fait passer les couleurs des calques à celles
     de la référence (assets/ref-colour.json) ;
   - fonds :
     - plan A : décor de la référence, sans son personnage ;
     - plan C : ciel couchant et bulle de la référence, toile élargie autour de l'image 3
     (assets/refmatch/) ;
   - lumières ajoutées par la référence (halo rouge du plan D, reflet blanc du plan B).

Usage :
  python3 refmatch.py register --ref REF.mp4 --src ../assets/source --work DIR
  python3 refmatch.py build --ref REF.mp4 --work DIR --layers ../assets/layers --models MODELS --out ../assets
"""
import argparse
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OUT = 1080
HALF = OUT / 2
FIRST, LAST = 466, 839
SRC = {'B': 'img2_face.jpg', 'C': 'img3_kneel.jpg', 'D': 'img4_closeup.jpg'}
RANGE = {'A': (470, 549), 'B': (546, 629), 'C': (628, 707), 'D': (706, 779)}
SEG = {'A': (472, 549), 'B': (549, 629), 'C': (629, 707), 'D': (707, 779)}
WM = (int(OUT * 0.30), int(OUT * 0.90), int(OUT * 0.70), OUT)       # filigrane (x0, y0, x1, y1)


# ----------------------------------------------------------------- géométrie
# Caméra (cx, cy, win, rot) : point de la toile au centre de l'image, largeur de la
# fenêtre en pixels de toile, rotation en degrés. K : pixel de sortie -> toile.


def K_of(cam):
    cx, cy, win, rot = cam
    k = win / OUT
    th = math.radians(rot)
    c, s = math.cos(th) * k, math.sin(th) * k
    return np.array([[c, -s, cx - c * HALF + s * HALF], [s, c, cy - s * HALF - c * HALF], [0, 0, 1]])


def cam_of(K):
    k = math.hypot(K[0, 0], K[1, 0])
    rot = math.degrees(math.atan2(K[1, 0], K[0, 0]))
    c = K @ np.array([HALF, HALF, 1])
    return [float(c[0]), float(c[1]), float(k * OUT), float(rot)]


def similarity(pa, pb, thresh=4.0):
    M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=thresh,
                                         maxIters=5000, confidence=0.995)
    if M is None or inl.sum() < 15 or math.hypot(M[0, 0], M[1, 0]) < 0.05:
        return None, 0
    return np.vstack([M, [0, 0, 1]]), int(inl.sum())


def frame_path(work, f):
    return os.path.join(work, 'frames', f'{f:04d}.png')


# ----------------------------------------------------------------- 1. recalage


def extract_frames(ref, work):
    d = os.path.join(work, 'frames')
    if os.path.exists(frame_path(work, LAST)):
        return
    os.makedirs(d, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', ref, '-vf',
                    f'select=between(n\\,{FIRST}\\,{LAST}),scale=in_color_matrix=bt709:in_range=tv',
                    '-vsync', '0', '-start_number', str(FIRST), os.path.join(d, '%04d.png')], check=True)


class Matcher:
    def __init__(self):
        self.sift = cv2.SIFT_create(nfeatures=8000)
        self.bf = cv2.BFMatcher(cv2.NORM_L2)
        self.clahe = cv2.createCLAHE(2.0, (8, 8))

    def feats(self, bgr, mask=None):
        g = self.clahe.apply(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY))
        return self.sift.detectAndCompute(g, mask)

    def match(self, fa, fb, k_a=1.0, thresh=4.0):
        (ka, da), (kb, db) = fa, fb
        if da is None or db is None or len(kb) < 10:
            return None, 0
        good = [a for a, b in (x for x in self.bf.knnMatch(da, db, k=2) if len(x) == 2) if a.distance < 0.75 * b.distance]
        if len(good) < 12:
            return None, 0
        pa = np.float32([ka[g.queryIdx].pt for g in good]) / k_a
        pb = np.float32([kb[g.trainIdx].pt for g in good])
        return similarity(pa, pb, thresh)


def frame_mask(extra=()):
    m = np.full((OUT, OUT), 255, np.uint8)
    x0, y0, x1, y1 = WM
    m[y0:y1, x0:x1] = 0
    for x0, y0, x1, y1 in extra:
        m[y0:y1, x0:x1] = 0
    return m


def register(ref, src_dir, work):
    extract_frames(ref, work)
    mt = Matcher()
    res = {}
    # B, C, D : image fournie -> image de la référence
    for name, fn in SRC.items():
        src = cv2.imread(os.path.join(src_dir, fn))
        k = min(1.0, 1400 / max(src.shape[:2]))
        fs = mt.feats(cv2.resize(src, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else src)
        res[name] = {}
        for f in range(*RANGE[name]):
            fr = cv2.imread(frame_path(work, f))
            M, n = mt.match(fs, mt.feats(fr, frame_mask()), k)
            if M is not None:
                res[name][f] = dict(cam=cam_of(np.linalg.inv(M)), inliers=n)
    # A : image 496 de la référence (décor large, net) -> chaque image du plan
    f0 = mt.feats(cv2.imread(frame_path(work, 496)), frame_mask([(300, 700, 650, OUT)]))
    res['A'] = {}
    for f in range(*RANGE['A']):
        M, n = mt.match(f0, mt.feats(cv2.imread(frame_path(work, f)), frame_mask([(300, 700, 650, OUT)])), thresh=3.0)
        if M is not None:
            res['A'][f] = dict(cam=cam_of(np.linalg.inv(M)), inliers=n)
    # C plan large : le haut du corps du personnage de la référence est animé (rotation
    # d'environ 2,5°). La caméra se mesure donc d'image à image sur le bas du corps et le sol.
    fC = mt.feats(cv2.imread(frame_path(work, 644)), frame_mask([(0, 0, OUT, 560), (700, 0, OUT, OUT)]))
    res['C_chain'] = {}
    for f in range(644, 663):
        M, n = mt.match(fC, mt.feats(cv2.imread(frame_path(work, f)), frame_mask()), thresh=2.5)
        if M is not None:
            res['C_chain'][f] = dict(M=M.tolist(), inliers=n)
    json.dump(res, open(os.path.join(work, 'registration.json'), 'w'), indent=1)
    return res


# ----------------------------------------------------------------- 2a. trajectoires


def smooth(vals, win=9):
    """Lissage polynomial local (degré 2) qui conserve les tendances (zoom, pan)."""
    n = len(vals)
    out = np.array(vals, float)
    h = win // 2
    for i in range(n):
        a, b = max(0, i - h), min(n, i + h + 1)
        x = np.arange(a, b) - i
        out[i] = np.polyval(np.polyfit(x, vals[a:b], min(2, b - a - 1)), 0)
    return out


def measured(reg, name, f0, f1, min_inl):
    d = {int(k): v for k, v in reg[name].items()}
    fr = [f for f in range(f0, f1 + 1) if f in d and d[f]['inliers'] >= min_inl]
    cams = np.array([d[f]['cam'] for f in fr])
    if len(fr) >= 5:
        cams = np.stack([smooth(cams[:, i]) for i in range(4)], 1)
    return {f: list(c) for f, c in zip(fr, cams)}


def ease_out(u): return 1 - (1 - u) ** 3
def ease_inout(u): return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2


def fill(track, f0, f1, ease=None, keys=()):
    """Remplit les images manquantes entre f0 et f1 (clés supplémentaires possibles)."""
    pts = sorted([(f, track[f]) for f in (f0, f1)] + list(keys))
    for (a, ca), (b, cb) in zip(pts, pts[1:]):
        track[a] = list(ca)
        for f in range(a + 1, b):
            u = (f - a) / (b - a)
            u = ease(u) if ease else u
            track[f] = [x + (y - x) * u for x, y in zip(ca, cb)]
    track[pts[-1][0]] = list(pts[-1][1])


def pchip_fill(track, f0, f1):
    """Images f0..f1 sans mesure : interpolation de Hermite (pentes de Catmull-Rom)
    sur les mesures voisines, pour un pan rapide sans à-coup."""
    ks = sorted(k for k in track if f0 - 8 <= k <= f1 + 8)
    xs = np.array(ks, float)
    for f in range(f0, f1 + 1):
        if f in ks:
            continue
        j = int(np.clip(np.searchsorted(xs, f), 1, len(xs) - 1))
        x0, x1 = xs[j - 1], xs[j]
        h = x1 - x0
        u = (f - x0) / h
        val = []
        for i in range(4):
            y = [track[k][i] for k in ks]
            jm, jp = max(j - 2, 0), min(j + 1, len(xs) - 1)
            m0 = (y[j] - y[jm]) / (xs[j] - xs[jm])
            m1 = (y[jp] - y[j - 1]) / (xs[jp] - xs[j - 1])
            val.append(float((2 * u ** 3 - 3 * u ** 2 + 1) * y[j - 1] + (u ** 3 - 2 * u ** 2 + u) * h * m0
                             + (-2 * u ** 3 + 3 * u ** 2) * y[j] + (u ** 3 - u ** 2) * h * m1))
        track[f] = val


def build_tracks(reg):
    T = {}
    # --- A (coordonnées de l'image 496 de la référence)
    a = measured(reg, 'A', 487, 507, 300)
    a.update(measured(reg, 'A', 526, 540, 60))
    raw = {int(k): v['cam'] for k, v in reg['A'].items()}
    for f in range(541, 546):                       # zoom-through avec rotation (−6°)
        a[f] = raw[f]
    a[472] = [530.0, 560.0, 820.0, 0.0]              # entrée : très près, floue
    a[478] = [520.0, 532.0, 1132.0, 0.0]
    fill(a, 472, 478, ease_out)
    fill(a, 478, 487)
    a[512] = list(a[507])
    fill(a, 507, 512)
    a[520] = [561.0, 477.0, 712.0, -0.1]
    fill(a, 512, 520, ease_out)
    fill(a, 520, 526)
    a[548] = [585.0, 462.0, 300.0, -6.8]             # fin du zoom-through
    fill(a, 545, 548, lambda u: u ** 1.6)
    T['A'] = a
    # --- B
    b = measured(reg, 'B', 564, 628, 25)
    b[549] = [548.0, 790.0, 820.0, 0.0]
    fill(b, 549, 564, ease_out)
    T['B'] = b
    # --- C
    c = {}
    m644 = np.array(reg['C'][str(644)]['cam'] if '644' in reg['C'] else reg['C'][644]['cam'])
    K644 = K_of(m644)
    ch = {int(k): np.array(v['M']) for k, v in reg['C_chain'].items() if v['inliers'] >= 40}
    fr = sorted(ch)
    cams = np.array([cam_of(K644 @ np.linalg.inv(ch[f])) for f in fr])
    cams = np.stack([smooth(cams[:, i], 13) for i in range(4)], 1)
    for f, cm in zip(fr, cams):
        c[f] = list(cm)
    pchip_fill(c, 644, 662)
    c.update(measured(reg, 'C', 679, 704, 20))
    c[629] = [402.0, 468.0, 770.0, 0.0]
    fill(c, 629, 644, ease_out)
    c[666] = list(c[662])
    fill(c, 662, 666)
    c[672] = [443.0, 359.0, 612.0, 2.4]
    fill(c, 666, 672, ease_out)
    fill(c, 672, 679)
    c[706] = list(c[704])
    fill(c, 704, 706)
    T['C'] = c
    # --- D
    d = measured(reg, 'D', 717, 741, 25)
    d.update(measured(reg, 'D', 754, 778, 35))
    rawd = {int(k): v['cam'] for k, v in reg['D'].items()}
    for f in (748, 749, 751, 752):
        d[f] = rawd[f]
    pchip_fill(d, 741, 753)
    for f in range(741, 754):
        d[f][2], d[f][3] = 392.0, 0.0
    d[707] = [552.0, 206.0, 330.0, -5.0]
    fill(d, 707, 717, ease_out)
    T['D'] = d
    out = {}
    for name, (s0, s1) in SEG.items():
        tr = T[name]
        pchip_fill(tr, s0, s1 - 1)                     # trous isolés (une image trop floue)
        miss = [f for f in range(s0, s1) if f not in tr]
        if miss:
            raise SystemExit(f'{name}: images sans caméra {miss}')
        meas = set(int(k) for k, v in reg[name].items() if v['inliers'] >= 50)
        out[name] = {'coords': 'image 496 de la référence (px)' if name == 'A' else 'image fournie (px)',
                     'frames': {f: [round(x, 3) for x in tr[f]] for f in range(s0, s1)},
                     'measured': sorted(f for f in range(s0, s1) if f in meas)}
    return out


# ----------------------------------------------------------------- 2b. étalonnage


def poly_feats(x):
    r, g, b = x[:, 0], x[:, 1], x[:, 2]
    return np.stack([np.ones_like(r), r, g, b, r * r, g * g, b * b, r * g, r * b, g * b,
                     r ** 3, g ** 3, b ** 3, r * g * b], 1)


def apply_poly(rgb_u8, coef):
    x = rgb_u8.reshape(-1, 3).astype(np.float32) / 255
    y = poly_feats(x) @ np.array(coef, np.float32)
    return (np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8).reshape(rgb_u8.shape)


def fit_poly(xs, ys):
    X = poly_feats(xs)
    keep = np.ones(len(xs), bool)
    for _ in range(3):
        A = X[keep]
        coef = np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ ys[keep])
        res = np.abs(X @ coef - ys).sum(1)
        keep = res < max(0.06, 2.5 * np.median(res[keep]))
    return coef, float(np.median(np.abs(X @ coef - ys)[keep]) * 255)


def warp_to_frame(img, cam, interp=cv2.INTER_LINEAR):
    """img (coordonnées toile) -> image de sortie, caméra cam."""
    return cv2.warpAffine(img, K_of(cam)[:2], (OUT, OUT), flags=interp | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def layer_union(d, skip=()):
    al = None
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.png') and not fn.startswith(('00_', '01_')) and fn[3:-4] not in skip:
            a = cv2.imread(os.path.join(d, fn), cv2.IMREAD_UNCHANGED)[..., 3].astype(np.float32) / 255
            al = a if al is None else np.maximum(al, a)
    return al


def read_rgb(p):
    return cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)


def fit_colour(tracks, work, layers_dir):
    """B, C, D : même dessin -> couleurs de nos calques vers celles de la référence."""
    res = {}
    for name in ('B', 'C', 'D'):
        d = os.path.join(layers_dir, f'plan_{name}')
        comp = read_rgb(os.path.join(d, '00_apercu_recompose.png'))
        al = layer_union(d)
        ones = np.ones(comp.shape[:2], np.float32)
        meas = tracks[name]['measured']
        frs = meas[::3]
        xs, ys = [], []
        for f in frs:
            cam = tracks[name]['frames'][f]
            ref = read_rgb(frame_path(work, f)).astype(np.float32)
            src = warp_to_frame(comp, cam).astype(np.float32)
            valid = warp_to_frame(ones, cam) > 0.99
            if name == 'C':                         # ciel repris de la référence : on cale le personnage
                valid &= warp_to_frame(al, cam) > 0.98
            valid = cv2.erode(valid.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            x0, y0, x1, y1 = WM
            valid[y0:y1, x0:x1] = False
            src = cv2.GaussianBlur(src, (0, 0), 2.0)
            ref = cv2.GaussianBlur(ref, (0, 0), 2.0)
            idx = np.flatnonzero(valid.ravel())[::7]
            xs.append(src.reshape(-1, 3)[idx] / 255)
            ys.append(ref.reshape(-1, 3)[idx] / 255)
        coef, err = fit_poly(np.concatenate(xs), np.concatenate(ys))
        res[name] = dict(coef=coef.tolist(), median_abs_err_8bit=round(err, 2), frames=frs)
        print(name, 'étalonnage, écart médian', round(err, 2), '/255 sur', len(frs), 'images', flush=True)
    return res


# ----------------------------------------------------------------- 2c. fonds


def lab_stats_masked(rgb, m):
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)[m]
    return lab.mean(0), lab.std(0) + 1e-3


def plate_from_frames(work, frames, cam_of_frame, size, scale, exclude=None):
    """Médiane des images de la référence ramenées en coordonnées toile (× scale)."""
    W, H = size
    S = np.diag([1 / scale, 1 / scale, 1])          # pixel de plaque -> toile
    stack, valid = [], []
    for f in frames:
        K = K_of(cam_of_frame(f))                   # sortie -> toile
        P = np.linalg.inv(K) @ S                    # plaque -> sortie
        fr = read_rgb(frame_path(work, f))
        m = np.full((OUT, OUT), 255, np.uint8)
        x0, y0, x1, y1 = WM
        m[y0:y1, x0:x1] = 0
        b = 14                                      # bords de l'image (liseré sombre)
        m[:b], m[-b:], m[:, :b], m[:, -b:] = 0, 0, 0, 0
        if exclude is not None:
            m &= exclude(f)
        m = cv2.erode(m, np.ones((7, 7), np.uint8))
        stack.append(cv2.warpAffine(fr, P[:2], (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                                    borderMode=cv2.BORDER_CONSTANT))
        valid.append(cv2.warpAffine(m, P[:2], (W, H), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP,
                                    borderMode=cv2.BORDER_CONSTANT) > 0)
    st = np.stack(stack).astype(np.float32)
    va = np.stack(valid)
    st[~va] = np.nan
    med = np.nanmedian(st, axis=0)
    cover = va.any(0)
    med[~cover] = 0
    return med.astype(np.uint8), cover


def fill_uncovered(rgb, cover):
    """Zones jamais vues (bords extrêmes) : prolongement lisse."""
    if cover.all():
        return rgb
    import segment
    sm = segment.smooth_fill(rgb, ~cover)
    out = rgb.copy()
    out[~cover] = sm[~cover]
    return out


def remove_character(rgb, hole, lama, near):
    """Retire un personnage : LaMa sur un recadrage autour du trou (meilleure résolution
    que l'image entière ramenée à 512 px), remplissage lisse au-delà de `near` px."""
    import segment
    ys, xs = np.nonzero(hole)
    H, W = hole.shape
    side = int(max(np.ptp(xs), np.ptp(ys)) * 1.5) + 64
    cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
    x0, y0 = int(np.clip(cx - side // 2, 0, max(0, W - side))), int(np.clip(cy - side // 2, 0, max(0, H - side)))
    x1, y1 = min(W, x0 + side), min(H, y0 + side)
    out = rgb.copy()
    out[y0:y1, x0:x1] = segment.reconstruct_background(rgb[y0:y1, x0:x1], hole[y0:y1, x0:x1].astype(np.uint8) * 255,
                                                       lama, near)
    return out


def build_plates(tracks, work, layers_dir, models, outdir):
    import segment
    os.makedirs(outdir, exist_ok=True)
    lama = os.path.join(models, 'lama_fp32.onnx')
    isnet = os.path.join(models, 'isnet-anime.onnx')
    info = {}

    # --- C : toile = image 3 élargie, échelle 2
    alC = layer_union(os.path.join(layers_dir, 'plan_C'))
    h, w = alC.shape
    padL, padT, padR, padB = 170, 70, 180, 90
    sc = 2.0
    size = (int((w + padL + padR) * sc), int((h + padT + padB) * sc))
    fr_c = tracks['C']['frames']

    def camC(f):
        cx, cy, win, rot = fr_c[f]
        return [cx + padL, cy + padT, win, rot]

    # personnage de la référence exclu image par image (son haut du corps est animé) :
    # la médiane ne garde que le ciel, le sol et la bulle réellement vus derrière lui
    ell = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))

    ell2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))

    # le personnage de la référence est le même dessin que le nôtre (sans le stand, absent
    # de la référence) : notre silhouette, recalée sur chaque image et élargie (son haut du
    # corps est un peu animé), l'exclut de la médiane. La bulle reste dans le décor.
    al_ref = layer_union(os.path.join(layers_dir, 'plan_C'), skip=('stand',))

    def not_char(f):
        m = warp_to_frame(al_ref, fr_c[f]) > 0.05
        k = 21 if f >= 679 else 15
        m = cv2.dilate(m.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        return 255 - m

    # plan large : médiane de 19 images ; plan rapproché : une seule image (la bulle de la
    # référence bouge à part du personnage, une médiane la rendrait floue)
    sil = np.zeros((size[1], size[0]), np.uint8)
    sil[int(padT * sc):int((padT + h) * sc), int(padL * sc):int((padL + w) * sc)] = \
        cv2.resize((al_ref > 0.05).astype(np.uint8), (int(w * sc), int(h * sc)), interpolation=cv2.INTER_NEAREST)
    near_char = cv2.dilate(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121))) > 0
    out_c = {}
    for tag, frs in (('wide', list(range(644, 663))), ('punch', [692])):
        med, cover = plate_from_frames(work, frs, camC, size, sc, exclude=not_char)
        ring = ~cover & near_char                    # derrière le personnage, jamais vu
        rgb = fill_uncovered(med, cover)             # jamais vu : prolongement lisse d'abord
        rgb = remove_character(rgb, ring, lama, 24)  # contour : LaMa (texture du ciel)
        if tag == 'punch':                           # hors du cadre rapproché : décor large
            fe = cv2.GaussianBlur(cv2.erode(cover.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 5)[..., None]
            rgb = (rgb * fe + out_c['wide'] * (1 - fe)).astype(np.uint8)
        out_c[tag] = rgb
        cv2.imwrite(os.path.join(outdir, f'C_plate_{tag}.png'), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    info['C'] = dict(pad=[padL, padT, padR, padB], scale=sc, size=list(size), switch=670)

    # --- A : toile = image 496 de la référence, marge 80 px, échelle 2
    m = 80
    sc = 2.0
    size = (int((OUT + 2 * m) * sc),) * 2
    fr_a = tracks['A']['frames']

    def camA(f):
        cx, cy, win, rot = fr_a[f]
        return [cx + m, cy + m, win, rot]

    def ref_char_hole(f):
        im = read_rgb(frame_path(work, f))
        mat = segment.character_matte(im, isnet)
        return cv2.dilate((mat > 0.15).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35)))

    plates = {}
    for tag, frs in (('wide', [496]), ('punch', [535])):
        f = frs[0]
        holeF = ref_char_hole(f)
        # image seule (pas de médiane) : filigrane et reflets gardés à leur place
        K = K_of(camA(f))
        P = np.linalg.inv(K) @ np.diag([1 / sc, 1 / sc, 1])
        fr = read_rgb(frame_path(work, f))
        fr = remove_character(fr, holeF > 0, lama, 40)
        warped = cv2.warpAffine(fr, P[:2], size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        cov = cv2.warpAffine(np.full((OUT, OUT), 255, np.uint8), P[:2], size, flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP) > 0
        # hors de l'image : prolongement lisse des couleurs du bord (pas de miroir)
        warped = fill_uncovered(warped, cv2.erode(cov.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        plates[tag] = (warped, cov, holeF)
    # la plaque rapprochée ne couvre que le centre : le reste vient de la plaque large
    pw, cw, _ = plates['wide']
    pp, cp, _ = plates['punch']
    fe = cv2.GaussianBlur(cv2.erode(cp.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(np.float32), (0, 0), 12)[..., None]
    pp = (pp * fe + pw * (1 - fe)).astype(np.uint8)
    cv2.imwrite(os.path.join(outdir, 'A_plate_wide.png'), cv2.cvtColor(pw, cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(outdir, 'A_plate_punch.png'), cv2.cvtColor(pp, cv2.COLOR_RGB2BGR))

    # placement de notre personnage sur celui de la référence (image 496)
    im496 = read_rgb(frame_path(work, 496))
    mat = segment.character_matte(im496, isnet) > 0.5
    ys, xs = np.nonzero(mat)
    ref_box = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    alA = layer_union(os.path.join(layers_dir, 'plan_A'))
    ys2, xs2 = np.nonzero(alA > 0.5)
    hat_top = int(ys2.min())
    top_rows = alA[hat_top:hat_top + 120] > 0.5
    hx = float(np.nonzero(top_rows.any(0))[0].mean())             # centre du chapeau
    ys3, xs3 = np.nonzero(mat[ref_box[1]:ref_box[1] + 40])
    rx = float(xs3.mean())
    s = (ref_box[3] - ref_box[1]) / (alA.shape[0] - hat_top) * 1.3   # 1.3 : vérifié à l'œil sur 496 et 535
    place = [s, m + rx - s * hx, m + ref_box[1] - s * hat_top]
    # palette : celle du personnage de la référence (Lab), sur nos pixels de personnage
    comp = read_rgb(os.path.join(layers_dir, 'plan_A', '00_apercu_recompose.png'))
    # --- D : l'onomatopée droite est déplacée comme dans la référence ; ce qu'elle cachait
    # (vêtement, joue) est repeint par LaMa et devient un calque placé juste dessous
    dD = os.path.join(layers_dir, 'plan_D')
    compD = read_rgb(os.path.join(dD, '00_apercu_recompose.png'))
    aS = cv2.imread(os.path.join(dD, '08_onomatopee_droite.png'), cv2.IMREAD_UNCHANGED)[..., 3]
    holeD = cv2.dilate((aS > 5).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    patch = remove_character(compD, holeD, lama, 1000)
    alpha = cv2.GaussianBlur(cv2.dilate(holeD.astype(np.uint8) * 255, np.ones((5, 5), np.uint8)), (0, 0), 1.5)
    cv2.imwrite(os.path.join(outdir, 'D_sous_onomatopee.png'),
                np.dstack([cv2.cvtColor(patch, cv2.COLOR_RGB2BGR), alpha]))
    info['D'] = dict(under_sfx='refmatch/D_sous_onomatopee.png')

    info['A'] = dict(margin=m, scale=sc, size=list(size), switch=515, place=place, ref_box=ref_box,
                     lab_src=[x.tolist() for x in lab_stats_masked(comp, alA > 0.5)],
                     lab_ref=[x.tolist() for x in lab_stats_masked(im496, cv2.erode(mat.astype(np.uint8), np.ones((5, 5))) > 0)])
    return info


# ----------------------------------------------------------------- 2d. halo rouge (plan D)


GLOWS = {
    # plan : images où l'effet est net, type, seuil (écart en niveaux 8 bits), apparition
    'D': dict(frames=range(718, 741, 2), kind='red', thresh=25, env=[[707, 1], [741, 1], [747, 0]]),
    'B': dict(frames=range(604, 627, 2), kind='white', thresh=22, env=[[588, 0], [604, 1], [629, 1]]),
}


def extract_glow(name, tracks, work, layers_dir, colour, outdir):
    """Lumière ajoutée par la référence sur le dessin (halo rouge du plan D, reflet blanc
    du plan B) : écart positif référence − nos couleurs, médiane sur les images nettes,
    ramené en coordonnées de l'image fournie. Seules les taches lumineuses principales sont gardées."""
    cfg = GLOWS[name]
    d = os.path.join(layers_dir, f'plan_{name}')
    comp = apply_poly(read_rgb(os.path.join(d, '00_apercu_recompose.png')), colour[name]['coef'])
    h, w = comp.shape[:2]
    acc = []
    for f in cfg['frames']:
        cam = tracks[name]['frames'][f]
        ref = read_rgb(frame_path(work, f)).astype(np.float32)
        ours = warp_to_frame(comp, cam).astype(np.float32)
        diff = cv2.GaussianBlur(ref - ours, (0, 0), 3)
        x0, y0, x1, y1 = WM
        diff[y0:y1, x0:x1] = np.nan
        back = cv2.warpAffine(diff, np.linalg.inv(K_of(cam))[:2], (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
        acc.append(back)
    med = np.nan_to_num(np.nanmedian(np.stack(acc), 0))
    if cfg['kind'] == 'red':
        score = np.clip(med[..., 0] - 0.5 * (med[..., 1] + med[..., 2]), 0, None)
    else:
        score = np.clip(med.min(2), 0, None)
    n, lab, st, cen = cv2.connectedComponentsWithStats((score > cfg['thresh']).astype(np.uint8))
    if n <= 1:
        print(name, ': pas de lumière ajoutée détectée', flush=True)
        return None
    sums = np.array([score[lab == i].sum() for i in range(1, n)])
    keep = [1 + i for i in np.argsort(-sums)[:3] if sums[i] > 0.15 * sums.max()]
    reg = cv2.dilate(np.isin(lab, keep).astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32)
    reg = cv2.GaussianBlur(reg, (0, 0), 6)
    glow = np.clip(med, 0, 255) * reg[..., None]
    fn = f'{name}_glow.png'
    cv2.imwrite(os.path.join(outdir, fn), cv2.cvtColor(glow.astype(np.uint8), cv2.COLOR_RGB2BGR))
    print(name, ': lumière ajoutée en', [cen[k].round(1).tolist() for k in keep], flush=True)
    return dict(file=f'refmatch/{fn}', centers=[cen[k].tolist() for k in keep], envelope=cfg['env'])


# ----------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('step', choices=['register', 'build'])
    ap.add_argument('--ref', required=True)
    ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', 'assets', 'source'))
    ap.add_argument('--work', required=True)
    ap.add_argument('--layers', default=os.path.join(os.path.dirname(__file__), '..', 'assets', 'layers'))
    ap.add_argument('--models')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..', 'assets'))
    a = ap.parse_args()
    if a.step == 'register':
        register(a.ref, a.src, a.work)
        return
    extract_frames(a.ref, a.work)
    reg = json.load(open(os.path.join(a.work, 'registration.json')))
    tracks = build_tracks(reg)
    json.dump(tracks, open(os.path.join(a.out, 'ref-camera.json'), 'w'), indent=0)
    colour = fit_colour(tracks, a.work, a.layers)
    od = os.path.join(a.out, 'refmatch')
    os.makedirs(od, exist_ok=True)
    plates = build_plates(tracks, a.work, a.layers, a.models, od)
    glows = {k: extract_glow(k, tracks, a.work, a.layers, colour, od) for k in GLOWS}
    json.dump(dict(colour=colour, plates=plates, glows=glows), open(os.path.join(a.out, 'ref-colour.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
