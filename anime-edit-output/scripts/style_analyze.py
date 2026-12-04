#!/usr/bin/env python3
"""Analyse mesurée du style d'un ou plusieurs edits (montage, caméra, shakes, zooms,
flous, flashs, glitchs, couleur, musique).

Pour chaque vidéo :
- mouvement global image à image : points suivis (Lucas-Kanade), puis similarité RANSAC
  -> translation (% de la largeur), zoom (%), rotation (°) ;
- coupes : chute de corrélation d'histogramme + pic de différence ;
- shakes : composante rapide de la trajectoire (trajectoire − moyenne glissante sur 7 images) ;
- flou de mouvement : netteté (variance du laplacien) relative à la médiane du plan ;
- flashs et noirs : luminance ; glitch par étirement vertical : rapport gradients X / Y ;
- audio : enveloppe d'attaques (flux spectral), tempo par autocorrélation, et part des
  coupes, shakes et flashs qui tombent sur une attaque.

Usage : python3 style_analyze.py OUT_DIR NOM=VIDEO [NOM=VIDEO ...]
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from scipy import signal
from scipy.io import wavfile

W = 320


def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height,r_frame_rate,nb_frames,codec_name', '-show_entries', 'format=duration',
                          '-of', 'json', path], capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j['streams'][0]
    num, den = map(int, s['r_frame_rate'].split('/'))
    return dict(width=s['width'], height=s['height'], fps=num / den, codec=s['codec_name'],
                duration=float(j['format']['duration']))


def decode(path, w, h):
    H = int(round(h * W / w / 2) * 2)
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={W}:{H}:flags=area,format=rgb24',
                        '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, H, W, 3)


def motion(prev, cur):
    pts = cv2.goodFeaturesToTrack(prev, 400, 0.01, 6)
    if pts is None or len(pts) < 12:
        return None
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, winSize=(21, 21), maxLevel=4)
    ok = st.ravel() == 1
    if ok.sum() < 12:
        return None
    M, inl = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=1.5)
    if M is None or inl.sum() < 10:
        return None
    s = math.hypot(M[0, 0], M[1, 0])
    rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    h, w = prev.shape
    c = M @ np.array([w / 2, h / 2, 1]) - np.array([w / 2, h / 2])   # déplacement du centre
    return dict(dx=c[0] / w * 100, dy=c[1] / w * 100, zoom=(s - 1) * 100, rot=rot, inl=float(inl.mean()))


def audio_onsets(path, fps):
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'sa_{os.getpid()}.wav')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vn', '-ac', '1', '-ar', '22050', tmp])
    if r.returncode or not os.path.exists(tmp):
        return None
    sr, x = wavfile.read(tmp)
    os.remove(tmp)
    x = x.astype(np.float32) / 32768
    hop = 256
    f, t, Z = signal.stft(x, sr, nperseg=1024, noverlap=1024 - hop)
    mag = np.log1p(30 * np.abs(Z))
    flux = np.clip(np.diff(mag, axis=1), 0, None).sum(0)
    flux = np.concatenate([[0], flux])
    env = flux - signal.medfilt(flux, 31)
    env = np.clip(env, 0, None)
    env /= env.max() + 1e-9
    tt = t
    # tempo : autocorrélation de l'enveloppe, 70-180 BPM
    ac = np.correlate(env - env.mean(), env - env.mean(), 'full')[len(env) - 1:]
    lag = lambda bpm: 60 / bpm * sr / hop
    lo, hi = int(lag(180)), int(lag(70))
    k = lo + int(np.argmax(ac[lo:hi]))
    bpm = 60 * sr / hop / k
    peaks, props = signal.find_peaks(env, height=0.18, distance=int(0.09 * sr / hop))
    on = tt[peaks]
    strong = tt[peaks[props['peak_heights'] > 0.45]]
    rms = np.sqrt(signal.convolve(x ** 2, np.ones(2205) / 2205, 'same'))[::735]
    return dict(bpm=round(float(bpm), 1), onsets=[round(float(v), 3) for v in on],
                strong=[round(float(v), 3) for v in strong],
                energy=[round(float(v), 4) for v in rms])


def near(times, events, tol):
    if not events or not times:
        return None
    ev = np.array(times)
    hit = sum(1 for e in events if np.min(np.abs(ev - e)) <= tol)
    return round(hit / len(events), 2)


def analyze(name, path, out_dir):
    info = probe(path)
    fps = info['fps']
    fr = decode(path, info['width'], info['height'])
    n = len(fr)
    g = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in fr]
    hsv = [cv2.cvtColor(f, cv2.COLOR_RGB2HSV) for f in fr]
    luma = np.array([x.mean() / 255 for x in g])
    sat = np.array([h[..., 1].mean() / 255 for h in hsv])
    sharp = np.array([cv2.Laplacian(x, cv2.CV_32F).var() for x in g])
    gx = np.array([np.abs(np.diff(x.astype(np.float32), axis=1)).mean() for x in g])
    gy = np.array([np.abs(np.diff(x.astype(np.float32), axis=0)).mean() for x in g])
    vstreak = gx / (gy + 1e-3)
    hists = [cv2.calcHist([h], [0, 1], None, [24, 16], [0, 180, 0, 256]) for h in hsv]
    for h in hists:
        cv2.normalize(h, h)
    corr = np.ones(n)
    diff = np.zeros(n)
    for i in range(1, n):
        corr[i] = cv2.compareHist(hists[i - 1], hists[i], cv2.HISTCMP_CORREL)
        diff[i] = np.abs(g[i].astype(np.float32) - g[i - 1]).mean() / 255
    mot = [None] + [motion(g[i - 1], g[i]) for i in range(1, n)]

    # --- coupes
    med = np.median(diff[1:]) + 1e-4
    cuts = [0]
    for i in range(1, n):
        lm = diff[max(1, i - 3):i + 4]
        is_peak = diff[i] >= lm.max() - 1e-9
        if is_peak and ((corr[i] < 0.55 and diff[i] > 4 * med) or (diff[i] > 10 * med and diff[i] > 0.12)):
            if i - cuts[-1] >= max(3, int(0.1 * fps)):
                cuts.append(i)
    bounds = cuts + [n]
    shots = []
    for a, b in zip(bounds, bounds[1:]):
        seg = [m for m in mot[a + 1:b] if m]
        dx = np.array([m['dx'] for m in seg]) if seg else np.zeros(0)
        dy = np.array([m['dy'] for m in seg]) if seg else np.zeros(0)
        zm = np.array([m['zoom'] for m in seg]) if seg else np.zeros(0)
        rt = np.array([m['rot'] for m in seg]) if seg else np.zeros(0)
        mid = fr[(a + b) // 2]
        hm = cv2.cvtColor(mid, cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(np.float32)
        lab = cv2.cvtColor(mid, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(mid.reshape(-1, 3).astype(np.float32), 5, None, crit, 2, cv2.KMEANS_PP_CENTERS)
        cnt = np.bincount(labels.ravel(), minlength=5)
        pal = ['#%02x%02x%02x' % tuple(int(v) for v in centers[k]) for k in np.argsort(-cnt)]
        total_zoom = float(np.sum(np.log1p(zm / 100)) * 100) if len(zm) else 0.0
        shots.append(dict(
            start=round(a / fps, 3), end=round(b / fps, 3), frames=[a, b - 1], dur=round((b - a) / fps, 3),
            measured_frames=len(seg),
            pan_x_pct=round(float(dx.sum()), 1), pan_y_pct=round(float(dy.sum()), 1),
            zoom_total_pct=round(total_zoom, 1), rot_total_deg=round(float(rt.sum()), 2),
            luma=round(float(luma[a:b].mean()), 3), sat=round(float(sat[a:b].mean()), 3),
            warmth_lab_b=round(float(lab[:, 2].mean() - 128), 1), tint_lab_a=round(float(lab[:, 1].mean() - 128), 1),
            palette=pal))

    # --- shakes : composante rapide de la trajectoire, plan par plan
    shakes = []
    hp_all = np.zeros((n, 3))
    for a, b in zip(bounds, bounds[1:]):
        idx = list(range(a + 1, b))
        if len(idx) < 4:
            continue
        T = np.array([[m['dx'], m['dy'], m['rot']] if m else [0, 0, 0] for m in (mot[i] for i in idx)])
        P = np.cumsum(T, 0)
        k = 7 if fps < 45 else 13
        pad = np.pad(P, ((k // 2, k // 2), (0, 0)), mode='edge')
        smooth = np.stack([np.convolve(pad[:, j], np.ones(k) / k, 'valid') for j in range(3)], 1)
        hp = P - smooth
        hp_all[idx] = hp
        mag = np.hypot(hp[:, 0], hp[:, 1])
        thr = 0.6                                   # 0,6 % de la largeur
        on = mag > thr
        i = 0
        while i < len(idx):
            if on[i]:
                j = i
                gap = 0
                while j + 1 < len(idx) and (on[j + 1] or gap < 2):
                    gap = 0 if on[j + 1] else gap + 1
                    j += 1
                j -= gap
                seg = hp[i:j + 1]
                m = mag[i:j + 1]
                if j - i + 1 >= 2:
                    ax = np.abs(seg).max(0)
                    zc = int(np.sum(np.diff(np.sign(seg[:, 0])) != 0) + np.sum(np.diff(np.sign(seg[:, 1])) != 0))
                    dur = (j - i + 1) / fps
                    half = len(m) // 2
                    decay = 'décroissant' if half and m[half:].mean() < 0.6 * m[:half].mean() else (
                        'croissant' if half and m[half:].mean() > 1.4 * m[:half].mean() else 'constant')
                    shakes.append(dict(
                        start=round(idx[i] / fps, 3), frames=[idx[i], idx[j]], dur=round(dur, 3),
                        amp_x_pct=round(float(ax[0]), 2), amp_y_pct=round(float(ax[1]), 2),
                        amp_rot_deg=round(float(ax[2]), 2), peak_pct=round(float(m.max()), 2),
                        osc_hz=round(zc / 2 / dur / 2, 1) if dur > 0 else None,
                        axis='X' if ax[0] > 1.6 * ax[1] else ('Y' if ax[1] > 1.6 * ax[0] else 'XY'),
                        intensity='forte' if m.max() > 3 else ('moyenne' if m.max() > 1.5 else 'faible'),
                        decay=decay, after_cut_frames=int(idx[i] - max(c for c in cuts if c <= idx[i]))))
                i = j + 1
            else:
                i += 1

    # --- zooms marqués (vitesse > 1 %/image soutenue)
    zooms = []
    zs = np.array([m['zoom'] if m else 0.0 for m in mot])
    i = 1
    while i < n:
        if abs(zs[i]) > 0.8 and i not in cuts:
            sgn = np.sign(zs[i])
            j = i
            while j + 1 < n and np.sign(zs[j + 1]) == sgn and abs(zs[j + 1]) > 0.25 and (j + 1) not in cuts:
                j += 1
            if j - i + 1 >= 3:
                v = zs[i:j + 1]
                tot = float(np.sum(np.log1p(v / 100)) * 100)
                pk = int(np.argmax(np.abs(v)))
                zooms.append(dict(start=round(i / fps, 3), frames=[i, j], dur=round((j - i + 1) / fps, 3),
                                  total_pct=round(tot, 1), peak_speed_pct_per_frame=round(float(v[pk]), 2),
                                  peak_at=round(pk / max(1, len(v) - 1), 2),
                                  ease='accélère' if pk > 0.66 * (len(v) - 1) else (
                                      'ralentit' if pk < 0.34 * (len(v) - 1) else 'au milieu')))
            i = j + 1
        else:
            i += 1

    # --- flou, flashs, noirs, glitchs
    blur = []
    for a, b in zip(bounds, bounds[1:]):
        ref = np.median(sharp[a:b]) + 1e-3
        for i in range(a, b):
            if sharp[i] < 0.35 * ref:
                blur.append(i)
    flashes = [i for i in range(1, n - 1) if luma[i] - min(luma[i - 1], luma[max(0, i - 3)]) > 0.18]
    blacks = [i for i in range(n) if luma[i] < 0.05]
    glitch = [i for i in range(n) if vstreak[i] > 2.6 and diff[i] > 2 * med]

    aud = audio_onsets(path, fps)
    sync = {}
    if aud:
        tol = 2.5 / fps
        sync = dict(cuts_on_onset=near(aud['onsets'], [c / fps for c in cuts[1:]], tol),
                    cuts_on_strong=near(aud['strong'], [c / fps for c in cuts[1:]], tol),
                    shakes_on_onset=near(aud['onsets'], [s['start'] for s in shakes], tol),
                    flashes_on_onset=near(aud['onsets'], [f / fps for f in flashes], tol),
                    beat_period_frames=round(60 / aud['bpm'] * fps, 2))
    res = dict(name=name, file=os.path.basename(path), info=info, frames=n,
               n_shots=len(shots), mean_shot_s=round(float(np.mean([s['dur'] for s in shots])), 3),
               median_shot_s=round(float(np.median([s['dur'] for s in shots])), 3),
               cuts_s=[round(c / fps, 3) for c in cuts[1:]],
               shots=shots, shakes=shakes, zooms=zooms,
               blur_frames=blur, flash_frames=flashes, black_frames=blacks, glitch_frames=glitch,
               blur_share=round(len(blur) / n, 3),
               audio=dict(bpm=aud['bpm'], n_onsets=len(aud['onsets']), strong=aud['strong']) if aud else None,
               sync=sync,
               per_frame=dict(luma=luma.round(3).tolist(), sharp=sharp.round(1).tolist(),
                              dx=[round(m['dx'], 3) if m else None for m in mot],
                              dy=[round(m['dy'], 3) if m else None for m in mot],
                              zoom=[round(m['zoom'], 3) if m else None for m in mot],
                              rot=[round(m['rot'], 3) if m else None for m in mot],
                              shake_hp=hp_all.round(3).tolist()))
    json.dump(res, open(os.path.join(out_dir, f'{name}.json'), 'w'))

    # --- planches : une vignette par plan (milieu) + bande toutes les 4 images
    th = 150
    tw = int(th * fr.shape[2] / fr.shape[1])
    tiles = []
    for s in shots:
        a, b = s['frames']
        for i in (a, (a + b) // 2, b):
            im = cv2.resize(fr[i], (tw, th))
            im = cv2.cvtColor(im, cv2.COLOR_RGB2BGR)
            cv2.putText(im, f'{i / fps:.2f}', (3, 13), 0, 0.42, (0, 255, 255), 1)
            tiles.append(im)
        tiles.append(np.zeros((th, 6, 3), np.uint8) + 255)
    rows, row, wsum = [], [], 0
    for t in tiles:
        if wsum + t.shape[1] > 2400:
            rows.append(np.hstack(row + [np.zeros((th, 2400 - wsum, 3), np.uint8)]))
            row, wsum = [], 0
        row.append(t)
        wsum += t.shape[1]
    if row:
        rows.append(np.hstack(row + [np.zeros((th, 2400 - wsum, 3), np.uint8)]))
    cv2.imwrite(os.path.join(out_dir, f'{name}_plans.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
    return res


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for arg in sys.argv[2:]:
        name, path = arg.split('=', 1)
        r = analyze(name, path, out)
        print(f"{name}: {r['info']['width']}x{r['info']['height']} {r['info']['fps']:.0f} i/s {r['info']['duration']:.2f} s | "
              f"{r['n_shots']} plans (moy {r['mean_shot_s']} s) | {len(r['shakes'])} shakes | {len(r['zooms'])} zooms | "
              f"flou {r['blur_share']:.0%} | flashs {len(r['flash_frames'])} | glitch {len(r['glitch_frames'])} | "
              f"BPM {r['audio']['bpm'] if r['audio'] else '-'} | sync {r['sync']}", flush=True)


if __name__ == '__main__':
    main()
