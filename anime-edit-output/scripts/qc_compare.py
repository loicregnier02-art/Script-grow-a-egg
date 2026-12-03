#!/usr/bin/env python3
"""Contrôle qualité : compare le rendu final à la référence, image par image.

- Écart de cadrage : décalage mesuré par corrélation de phase entre la référence et le
  rendu, sur les contours (indépendant des couleurs).
- Écart de couleur : différence moyenne de la luminance et de la teinte (Lab), image entière.
- Planche visuelle : référence en haut, rendu en bas.

Usage : python3 qc_compare.py REF.mp4 RENDER.mp4 OUT_DIR [--every 6]
"""
import argparse
import json
import os
import subprocess

import cv2
import numpy as np

OUT = 1080
SEGMENTS = [('A', 472, 549), ('B', 549, 629), ('C', 629, 707), ('D', 707, 779), ('outro', 779, 839)]


def frames(path, f0, f1):
    buf = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf',
                          f'select=between(n\\,{f0}\\,{f1 - 1}),scale=in_color_matrix=bt709:in_range=tv,format=rgb24',
                          '-vsync', '0', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(buf, np.uint8).reshape(-1, OUT, OUT, 3)


def edges(rgb):
    g = cv2.cvtColor(cv2.resize(rgb, (540, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    e = cv2.GaussianBlur(np.hypot(gx, gy), (0, 0), 2)
    return e / (e.std() + 1e-6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ref')
    ap.add_argument('render')
    ap.add_argument('out')
    ap.add_argument('--every', type=int, default=6)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    R = frames(a.ref, 472, 840)
    V = frames(a.render, 472, 840)
    win = cv2.createHanningWindow((540, 540), cv2.CV_32F)
    rows, report = [], {}
    for name, f0, f1 in SEGMENTS:
        st = []
        for f in range(f0, f1):
            r, v = R[f - 472], V[f - 472]
            (dx, dy), resp = cv2.phaseCorrelate(edges(r), edges(v), win)
            lr = cv2.cvtColor(r, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32).mean(0)
            lv = cv2.cvtColor(v, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32).mean(0)
            st.append(dict(frame=f, shift_px=round(float(np.hypot(dx, dy)) * 2, 1), match=round(float(resp), 3),
                           dL=round(float(lv[0] - lr[0]) / 2.55, 2), da=round(float(lv[1] - lr[1]), 2),
                           db=round(float(lv[2] - lr[2]), 2)))
        sharp = [s for s in st if s['match'] > 0.08]
        report[name] = dict(
            frames=[f0, f1 - 1],
            median_shift_px_sharp_frames=float(np.median([s['shift_px'] for s in sharp])) if sharp else None,
            sharp_frames=len(sharp),
            mean_dL_percent=round(float(np.mean([s['dL'] for s in st])), 2),
            mean_da=round(float(np.mean([s['da'] for s in st])), 2),
            mean_db=round(float(np.mean([s['db'] for s in st])), 2),
            per_frame=st)
    json.dump(report, open(os.path.join(a.out, 'qc.json'), 'w'), indent=1)
    for name, f0, f1 in SEGMENTS:
        sel = list(range(f0, f1, a.every))
        top = [cv2.resize(R[f - 472], (180, 180)) for f in sel]
        bot = [cv2.resize(V[f - 472], (180, 180)) for f in sel]
        for im, f in zip(top, sel):
            cv2.putText(im, str(f), (3, 16), 0, 0.5, (255, 255, 0), 1)
        sheet = np.vstack([np.hstack(top), np.hstack(bot)])
        cv2.imwrite(os.path.join(a.out, f'qc_{name}.jpg'), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
        rows.append(name)
    for name in report:
        r = report[name]
        print(f"{name}: décalage médian {r['median_shift_px_sharp_frames']} px ({r['sharp_frames']} images nettes), "
              f"ΔL {r['mean_dL_percent']} %, Δa {r['mean_da']}, Δb {r['mean_db']}")


if __name__ == '__main__':
    main()
