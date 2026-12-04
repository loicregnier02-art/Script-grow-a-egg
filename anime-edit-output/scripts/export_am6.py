#!/usr/bin/env python3
"""Edit « 6 images » -> projet Alight Motion (.xml + guide + médias + zip), avec le skill
alight-motion-edit (build_am_xml.py).

Le rendu MP4 (render_edit6.py) reste la référence. Ici chaque plan devient, dans AM :
  - un calque « décor » (01_fond.png, effet Tile miroir) ;
  - un calque par partie découpée du personnage (bras, avant-bras, mains, tête, cheveux…),
    dans l'ordre de superposition du rendu.
Le builder du skill ne connaît ni pivots ni parents : la position, l'échelle et la rotation
écran de chaque morceau sont donc calculées ici image par image (caméra + shakes + zoom punch
+ tilt + chaîne épaule -> coude -> main), puis écrites en keyframes `keys`. Les morceaux
restent donc attachés exactement comme dans le MP4.

Usage :
  python3 export_am6.py --src ../assets/source/edit6 --layers ../assets/layers/edit6 \
      --out ../render/am_edit6 [--skill ../../.claude/skills/alight-motion-edit]
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_edit6 as R  # noqa: E402  (plans, caméra, temps ; enregistre aussi les calques)
import layers  # noqa: E402

FPS, OUT = R.FPS, R.OUT


def cam_matrix(s, f):
    """Source (px de l'image préparée) -> écran 1080 : inverse de MirrorSource.sample."""
    cx, cy, win, rot = R.camera(s, f)
    k = OUT / win
    th = math.radians(rot)
    c, si = math.cos(th), math.sin(th)
    A = k * np.array([[c, si], [-si, c]])            # R(-th) * k
    M = np.eye(3)
    M[:2, :2] = A
    M[:2, 2] = np.array([R.HALF, R.HALF]) - A @ np.array([cx, cy])
    return M


def world(ls, t):
    local = {L['p']['name']: ls._local(L['p'], t, 1.0) for L in ls.layers_w}
    parent = {L['p']['name']: L['p']['parent'] for L in ls.layers_w}
    memo = {}

    def wm(n):
        if n not in memo:
            memo[n] = local[n] if not parent[n] else wm(parent[n]) @ local[n]
        return memo[n]
    return {n: wm(n) for n in local}


def decompose(P, w, h):
    """Matrice écran d'un PNG (w, h) -> centre, rotation (°), échelles x / y (repère local)."""
    cx, cy, _ = P @ np.array([w / 2, h / 2, 1.0])
    M = P[:2, :2]
    sx = math.hypot(M[0, 0], M[1, 0])
    rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    sy = np.linalg.det(M) / sx
    return round(float(cx), 2), round(float(cy), 2), float(rot), float(sx), float(sy)


def save_piece(pre, path):
    """Calque prémultiplié (rendu) -> PNG RVBA normal, recadré sur la partie visible."""
    a = pre[..., 3]
    ys, xs = np.nonzero(a > 0.003)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = pre[y0:y1, x0:x1]
    al = np.clip(sub[..., 3:4], 0, 1)
    rgb = np.where(al > 1e-4, sub[..., :3] / np.maximum(al, 1e-4), 0)
    rgba = np.dstack([np.clip(rgb, 0, 255), al * 255]).astype(np.uint8)
    cv2.imwrite(path, cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    return int(x0), int(y0), int(x1 - x0), int(y1 - y0)


def build_plan(src, layers_dir, media):
    os.makedirs(media, exist_ok=True)
    b = R.BEATS
    sec = lambda f: round(f / FPS, 4)       # noqa: E731
    L = []
    # intro fournie, puis musique coupée pour que le drop tombe sur la 1re image animée
    shutil.copy2(os.path.join(src, 'intro.mov'), os.path.join(media, 'intro.mov'))
    L.append(dict(type='video', label='Intro', src='intro.mov', start=0, end=sec(R.INTRO), fit='cover',
                  motion_blur=None, mirror_edges=False,
                  fx=[{'p': 'blur_out', 'at': sec(R.INTRO), 'dur': 0.14, 'strength': 0.6}],
                  note='intro fournie, telle quelle'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{R.MUSIC_START:.4f}', '-t', f'{R.TOTAL_S:.4f}',
                    '-i', os.path.join(src, 'musique.mov'), '-vn', '-af',
                    f'afade=t=out:st={R.TOTAL_S - 0.45:.3f}:d=0.45', '-c:a', 'aac', '-b:a', '256k',
                    os.path.join(media, 'musique_edit6.m4a')], check=True)

    sets = {}
    for s in R.SHOTS:
        key = s.get('key', s['name'])
        if s['name'] not in sets:
            ls = layers.LayerSet.load(s['name'], os.path.join(layers_dir, s['name']))
            ls.prepare(1.0)
            pieces = {}
            for Lw in ls.layers_w:
                fn = f"{s['name']}_{Lw['p']['order']:02d}_{Lw['p']['name']}.png"
                x0, y0, w, h = save_piece(Lw['pre'], os.path.join(media, fn))
                pieces[Lw['p']['name']] = (fn, x0, y0, w, h)
            fond = f"{s['name']}_01_fond.png"
            shutil.copy2(os.path.join(layers_dir, s['name'], '01_fond.png'), os.path.join(media, fond))
            sets[s['name']] = (ls, pieces, fond)
        ls, pieces, fond = sets[s['name']]
        f0, f1 = s['f0'], s['f1']
        frames = range(f0, f1 + 1)            # clé sur la dernière image aussi (fin exacte)
        tracks = {'__fond': []}
        for n in pieces:
            tracks[n] = []
        for f in frames:
            fc = min(f, f1 - 1)
            C = cam_matrix(s, fc)
            tracks['__fond'].append((sec(f), decompose(C, ls.w, ls.h)))
            Wm = world(ls, (fc - f0) / FPS)
            for Lw in ls.layers_w:
                n = Lw['p']['name']
                _, x0, y0, w, h = pieces[n]
                ox, oy = Lw['off']
                T = np.array([[1, 0, ox + x0], [0, 1, oy + y0], [0, 0, 1]], np.float64)
                tracks[n].append((sec(f), decompose(C @ Wm[n] @ T, w, h)))

        def layer(label, srcf, size, tr, mirror):
            return dict(type='image', label=label, src=srcf, start=sec(f0), end=sec(f1), x=0, y=0,
                        size=[int(size[0]), int(size[1])], fit='none', mirror_edges=mirror, motion_blur=1.5,
                        anim=[{'p': 'keys', 'prop': 'pos', 'keys': [[t, [d[0], d[1]], 'linear'] for t, d in tr]},
                              {'p': 'keys', 'prop': 'rot', 'keys': [[t, round(d[2], 3), 'linear'] for t, d in tr]},
                              {'p': 'keys', 'prop': 'scale',
                               'keys': [[t, [round(d[3], 5), round(d[4], 5)], 'linear'] for t, d in tr]}])

        L.append(layer(f'{key} décor', fond, (ls.w, ls.h), tracks['__fond'], True))
        for Lw in ls.layers_w:
            n = Lw['p']['name']
            fn, _, _, w, h = pieces[n]
            L.append(layer(f'{key} {n}', fn, (w, h), tracks[n], False))
        if s['look'] == 'trame':
            L[-1]['note'] = 'plan en trame noir et blanc (halftone) dans le MP4 : ici noir et blanc (FX GLOBAL)'

    # sortie : flash blanc plein écran puis extinction TV (ligne -> point), puis noir
    L.append(dict(type='rect', label='Sortie TV', start=sec(R.OUTRO), end=sec(R.OUTRO + 13), color='#ffffffff',
                  anim=[{'p': 'tv_off', 'at': sec(R.OUTRO + 13), 'dur': 0.4}]))

    fx = []
    for f, v in sorted(R.FLASH.items()):
        if f - 1 not in R.FLASH:
            fx.append({'p': 'flash', 'at': sec(f), 'dur': 0.2, 'strength': round(v, 2)})
    for t0, dur in R.GLITCH:
        fx.append({'p': 'glitch', 'at': sec(t0 + 1), 'dur': round(dur / FPS, 3)})
    fx += [{'p': 'dblur', 'at': sec(b[2] + 1), 'dur': 0.12, 'strength': 0.25, 'angle': 90},
           {'p': 'zoomblur', 'at': sec(b[4]), 'dur': 0.2, 'strength': 0.08},
           {'p': 'bw', 'start': sec(b[6]), 'end': sec(b[8])},
           {'p': 'rgb', 'at': sec(b[9]), 'dur': 0.15, 'strength': 0.12},
           {'p': 'zoomblur', 'at': sec(b[14]), 'dur': 0.2, 'strength': 0.08}]
    plan = dict(title='Edit 6 images', slug='edit6_images', fps=FPS, width=OUT, height=OUT,
                duration=round(R.TOTAL_S, 4), audio='musique_edit6.m4a', bpm=129.2, drop=sec(R.INTRO),
                beats=[sec(f) for f in b], bookmarks=[sec(f) for f in b], layers=L, fx=fx)
    with open(os.path.join(media, 'plan.json'), 'w', encoding='utf-8') as fh:
        json.dump(plan, fh, ensure_ascii=False)
    return os.path.join(media, 'plan.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--layers', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--skill', default=os.path.join(HERE, '..', '..', '.claude', 'skills', 'alight-motion-edit'))
    a = ap.parse_args()
    R.init_worker(a.layers)
    media = os.path.join(a.out, 'media')
    plan = build_plan(a.src, a.layers, media)
    subprocess.run([sys.executable, os.path.join(a.skill, 'scripts', 'build_am_xml.py'), plan,
                    '--out', a.out, '--media-dir', media, '--zip', '--with-audio'], check=True)


if __name__ == '__main__':
    main()
