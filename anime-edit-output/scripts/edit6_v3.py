#!/usr/bin/env python3
"""Edit « 6 images » v3 : construit ENTIÈREMENT avec le skill alight-motion-edit (v2 du skill).

Le plan JSON du skill est la source unique :
  - rythme : `beatmap.py` du skill (grille calée sur les kicks, drop par énergie soutenue) ;
  - structure de `auto_plan.py` : un plan toutes les 4 temps (coupe sur le 1er temps), un `hit` sur
    CHAQUE temps (à-coup violent de 5-6 images, puis image nette), petit flash sur chaque 1er temps,
    drop = flash court + rgb + zoom blur + zoom-through, transitions zoom / whip / glitch,
    étalonnage « punchy », fin SUR un temps fort + extinction TV (pas de noir qui traîne) ;
  - rendu final : `preview_plan.py --final` du skill ; projet Alight Motion : `build_am_xml.py`.
    Le MP4 et le projet AM viennent donc du même plan.

Ce que le skill ne sait pas faire et qui vient de l'ancienne chaîne : le personnage découpé en
morceaux (bras, avant-bras, mains, tête…) animés autour de leurs articulations (edit6_layers.py).
Comme AM et le builder n'ont pas de parentage, la caméra du skill (presets hit, zoom_transition,
slide…, évalués par am_core) est appliquée à l'écran puis combinée image par image avec la chaîne
épaule -> coude -> main : chaque morceau reçoit ses keyframes exactes (position, rotation, échelle).

Usage :
  python3 edit6_v3.py --src ../assets/source/edit6 --layers ../assets/layers/edit6 --out ../render/edit6_v3 \
      [--models DIR] [--preview-only --from 6 --to 9]
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, '..', '..', '.claude', 'skills', 'alight-motion-edit'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import am_core as core  # noqa: E402
import roto6  # noqa: E402,F401  (v4 : calques détourés à la main + animations des parties)
import layers  # noqa: E402
from export_am6 import world, decompose, save_piece  # noqa: E402

FPS, W, H = 30, 1080, 1080
INTRO_S = 189 / FPS              # intro fournie : 6,30 s

# ordre des plans après le drop (image 1 = porte, sur le drop) et cadrage de chaque plan :
# (cx, cy, largeur vue) au début et à la fin du plan, en px de l'image source (dérive lente)
SHOTS = [
    ('E1', (512, 540, 900), (512, 680, 900)),
    ('E4', (660, 400, 780), (650, 410, 730)),
    ('E6', (360, 330, 640), (368, 325, 610)),
    ('E3', (650, 420, 880), (650, 410, 850)),
    ('E2', (300, 368, 480), (300, 378, 460)),
    ('E5', (595, 395, 900), (585, 385, 860)),
]
# transitions d'entrée (même suite que auto_plan.py du skill)
TRANS = ['drop', 'zoom', 'whip_left', 'zoom', 'glitch', 'zoom']
# v6 : « phrase » de caméra de chaque plan, valeurs MESURÉES sur les références (motion_curves.py,
# style_guide du skill v4) : atterrissage zoomé + incliné, puis push et/ou balancement, rafales de
# shake irrégulières (pas sur tous les temps), sortie zoomée dans la coupe.
#   settle = (zoom d'arrivée, inclinaison °, durée s) ; inside = recette ; hits = temps du plan (1..3) secoués
PHRASE = [   # hits = (temps du plan, force) : chaque temps secoue, force irrégulière comme les références
    dict(settle=(1.85, -24, 0.55), inside='rock', rock=12.0, hits=[(1, 1.0), (2, 0.6), (3, 1.25)], exit_zoom=1.66),
    dict(settle=(1.70, 20, 0.50), inside='push_rock', push=(1, 1.18, 3), rock=9.0, hits=[(1, 1.2), (2, 0.7), (3, 1.0)]),
    dict(settle=(1.25, -8, 0.40), inside='push_rock', push=(1, 1.10, -2), rock=10.0, rzoom=0.08, hits=[(1, 0.7), (2, 1.1), (3, 1.2)],
         exit_zoom=1.62),
    dict(settle=(1.75, 26, 0.55), inside='push_rock', push=(1, 1.10, 0), rock=9.0, rzoom=0.06, hits=[(1, 1.25), (2, 1.0), (3, 0.6)]),
    dict(settle=(1.35, 0, 0.35), inside='rock', rock=13.0, hits=[(1, 0.6), (2, 1.2), (3, 1.0)], exit_zoom=1.70),
    dict(settle=(1.80, -22, 0.55), inside='push_rock', push=(1, 1.16, -3), rock=9.0, hits=[(1, 1.1), (2, 0.7), (3, 1.25)]),
]
WHIP = {'whip_left': ('right', 'left', 0), 'whip_right': ('left', 'right', 0), 'whip_up': ('bottom', 'top', 90)}


INTRO_CUTS = [0, 26, 52, 72, 101, 128, 146, 173, 189]     # changements de plan mesurés dans intro.mov
TARGET = [12, 10, 9, 7, 5, 4, 2]


def retime_intro(src, dst, beats):
    """Recale l'intro sur la musique : chaque plan de l'intro est accéléré ou ralenti (x0,6 à x1,45)
    pour que ses coupes tombent SUR un temps (deux d'entre elles sur les coups de basse du pont).
    Le nombre d'images (189) et la fin (le drop) ne changent pas."""
    n = INTRO_CUTS[-1]
    dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-frames:v', str(n), '-vf',
                          'scale=in_color_matrix=bt709:in_range=tv,format=rgb24', '-f', 'rawvideo', '-'],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(dec, np.uint8).reshape(n, H, W, 3)
    # coupe k de l'intro -> le temps placé TARGET[k] temps avant le drop. Choix : chaque coupe va sur le temps
    # voisin, les coupes 4 et 7 sur les deux coups de basse du pont (40,24 s et 42,55 s de la musique).
    # Vitesses obtenues : x1,14 x0,95 x1,44 x1,04 x1,00 x1,29 x0,92 x0,58 (ralenti avant le drop).
    before = sorted([b for b in beats if b < INTRO_S - 0.1], reverse=True)
    targets = [0.0] + [before[k - 1] for k in TARGET]
    targets.append(INTRO_S)
    of = [round(t * FPS) for t in targets]
    out = np.empty_like(fr)
    for k in range(len(of) - 1):
        a, b_ = of[k], of[k + 1]
        c0, c1 = INTRO_CUTS[k], INTRO_CUTS[k + 1]
        for o in range(a, b_):
            out[o] = fr[min(c1 - 1, c0 + int((o - a) * (c1 - c0) / (b_ - a)))]
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'slow',
                            '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
                            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', dst],
                           stdin=subprocess.PIPE)
    enc.stdin.write(out.tobytes())
    enc.stdin.close()
    enc.wait()
    speeds = [(INTRO_CUTS[k + 1] - INTRO_CUTS[k]) / (of[k + 1] - of[k]) for k in range(len(of) - 1)]
    print('intro recalée : coupes', [round(t, 3) for t in targets[1:-1]], 'vitesses', [round(v, 2) for v in speeds])
    return targets[1:-1]


def beatmap(music, out_json):
    if not os.path.exists(out_json):
        subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'beatmap.py'), music, '--fps', str(FPS),
                        '--json', out_json], check=True)
    return json.load(open(out_json))


def screen_track(stub, s, e, anims):
    """Presets du skill sur un calque plein écran -> (pos, scale, rot) par image."""
    comp = core.compile_layer(stub, dict(type='image', start=s, end=e, anim=anims))

    def ev(prop):
        tr = comp['props'][prop]
        if not isinstance(tr, list):
            return lambda t: tr
        tt = [(f / FPS, v, ez) for f, v, ez in tr]
        return lambda t: core.eval_track(tt, t)
    return ev('pos'), ev('scale'), ev('rot')


def gmat(pos, sc, rot):
    th = math.radians(rot[0])
    c, si = math.cos(th), math.sin(th)
    A = np.array([[c * sc[0], -si * sc[1]], [si * sc[0], c * sc[1]]])
    M = np.eye(3)
    M[:2, :2] = A
    M[:2, 2] = np.array(pos) - A @ np.array([W / 2, H / 2])
    return M


def fmat(a, b, u):
    cx, cy, win = (x + (y - x) * u for x, y in zip(a, b))
    k = W / win
    return np.array([[k, 0, W / 2 - k * cx], [0, k, H / 2 - k * cy], [0, 0, 1]])


def build(src, layers_dir, out, bm_json):
    media = os.path.join(out, 'media')
    os.makedirs(media, exist_ok=True)
    bm = beatmap(os.path.join(src, 'musique.mov'), bm_json)
    a0 = bm['drop'] - INTRO_S                                  # la musique démarre ici
    beats = [round(b - a0, 4) for b in bm['beats'] if b - a0 > -0.01]
    downs = [round(b - a0, 4) for b in bm['downbeats'] if b - a0 > -0.01]
    drop = round(bm['drop'] - a0, 4)
    body = [b for b in beats if b >= drop - 0.02]
    cuts = [body[4 * i] for i in range(len(SHOTS))]
    last = body[4 * len(SHOTS)]                                # fin SUR un 1er temps
    tail = 0.35
    dur = round(last + tail, 3)
    stub = dict(fps=FPS, width=W, height=H, duration=dur)

    # musique coupée : le drop tombe sur la fin de l'intro ; petit fondu d'entrée (fin d'un kick à 37,0 s)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a0:.4f}', '-t', f'{dur:.4f}',
                    '-i', os.path.join(src, 'musique.mov'), '-vn', '-af',
                    f'afade=t=in:d=0.12,afade=t=out:st={dur - 0.3:.3f}:d=0.3', '-c:a', 'aac', '-b:a', '256k',
                    os.path.join(media, 'musique_edit6.m4a')], check=True)
    stabs = [round(h - a0, 4) for h in bm['hits'] if 40.2 < h < 40.3 or 42.5 < h < 42.6]   # coups de basse du pont
    icuts = retime_intro(os.path.join(src, 'intro.mov'), os.path.join(media, 'intro_cale.mp4'),
                         [b for b in beats if b < drop])

    L = []
    fx = []
    # ------------------------------------------------ intro : léger push-in, accents de basse du pont, montée
    ianim = [{'p': 'zoom_in', 'start': 0, 'end': round(drop - 0.28, 3), 'amount': 1.07},
             {'p': 'zoom_transition_out', 'at': drop, 'amount': 1.7, 'dur': 0.28}]
    for c in icuts:                        # chaque coupe de l'intro (sur un temps) prend un petit à-coup
        big = any(abs(c - h) < 0.02 for h in stabs)
        ianim.append({'p': 'hit', 'at': c, 'amp': 50 if big else 30, 'rot': 3.5 if big else 2,
                      'dur': 0.17, 'zoom': 1.0})
        if big:
            fx.append({'p': 'flash', 'at': c, 'dur': 0.12, 'strength': 0.35})
    L.append(dict(type='video', label='INTRO - intro_cale.mp4', src='intro_cale.mp4', start=0, end=drop,
                  fit='stretch', anim=ianim, motion_blur=1.6,
                  note='intro fournie, plans recalés pour que chaque coupe tombe sur un temps'))
    fx += [{'p': 'rgb', 'at': round(drop - 0.12, 3), 'dur': 0.12, 'strength': 0.08},
           {'p': 'blur_out', 'at': drop, 'dur': 0.22, 'strength': 0.25}]

    # ------------------------------------------------ plans du corps
    sets = {}
    for i, (name, c0, c1) in enumerate(SHOTS):
        s = cuts[i]
        e = cuts[i + 1] if i + 1 < len(cuts) else dur
        tr = TRANS[i]
        nxt = TRANS[i + 1] if i + 1 < len(SHOTS) else 'end'
        anim, lfx = [], []
        ph = PHRASE[i]
        sb = [b for b in body if s - 0.02 <= b < e - 0.05]
        za, zd, zt = ph['settle']
        # --- atterrissage (entrée)
        if tr in WHIP:
            frm, _, ang = WHIP[tr]
            anim.append({'p': 'slide_in', 'at': s, 'frm': frm, 'dur': 0.16})
            lfx.append({'p': 'dblur', 'at': s, 'dur': 0.16, 'strength': 0.18, 'angle': ang})
        anim.append({'p': 'zoom_settle', 'at': s, 'amount': za, 'deg': zd, 'dur': zt})
        # --- dans le plan
        exit_t = e - (0.45 if nxt == 'zoom' else 0.15)
        if 'push' in ph['inside']:
            k, amt, deg = ph['push']
            anim.append({'p': 'push', 'at': sb[k], 'amount': amt, 'deg': deg})
        if 'rock' in ph['inside']:
            rs = sb[1] if ph['inside'] == 'rock' else sb[2]
            anim.append({'p': 'rock', 'start': rs, 'end': round(exit_t, 3), 'beats': [b for b in sb if b >= rs],
                         'deg': ph['rock'], 'zoom': ph.get('rzoom', 0.14), 'seed': 11 + i})
        # --- sortie
        if nxt == 'zoom':
            anim.append({'p': 'zoom_transition_out', 'at': e, 'amount': ph.get('exit_zoom', 1.65), 'dur': 0.45})
        elif nxt in WHIP:
            anim.append({'p': 'slide_out', 'at': e, 'to': WHIP[nxt][1], 'dur': 0.14})
        elif nxt == 'glitch':
            fx += [{'p': 'glitch', 'at': e, 'dur': 0.16, 'mag': 260}, {'p': 'rgb', 'at': e, 'dur': 0.2, 'strength': 0.12}]
        elif nxt == 'end':
            anim.append({'p': 'tv_off', 'at': dur, 'dur': tail - 0.02})
        # --- shakes : rafale forte sur la coupe, puis seulement certains temps (irréguliers)
        anim.append({'p': 'burst', 'at': s, 'amp': [150, 135, 125, 155, 140, 150][i], 'rot': [8, 7, 6.5, 8.5, 7.5, 8][i],
                     'dur': 0.2, 'seed': 100 + i})
        for j, f in ph['hits']:
            if j < len(sb) and sb[j] <= last + 0.01:
                anim.append({'p': 'hit', 'at': sb[j], 'amp': round(85 * f), 'rot': round(4.5 * f, 1),
                             'dur': 0.13 + 0.04 * f, 'zoom': 1.0, 'seed': 200 + 10 * i + j})
        pos, sc, rot = screen_track(stub, s, e, anim)

        if name not in sets:
            ls = layers.LayerSet.load(name, os.path.join(layers_dir, name))
            ls.prepare(1.0)
            pieces = {}
            for Lw in ls.layers_w:
                fn = f"{name}_{Lw['p']['order']:02d}_{Lw['p']['name']}.png"
                pieces[Lw['p']['name']] = (fn,) + save_piece(Lw['pre'], os.path.join(media, fn))
            fond = f'{name}_01_fond.png'
            shutil.copy2(os.path.join(layers_dir, name, '01_fond.png'), os.path.join(media, fond))
            sets[name] = (ls, pieces, fond)
        ls, pieces, fond = sets[name]
        k_sr = roto6.ROTO.get(name, {}).get('sr', 1)          # calques agrandis par Real-ESRGAN
        c0, c1 = tuple(v * k_sr for v in c0), tuple(v * k_sr for v in c1)   # cadrage écrit en px d'origine

        f0, f1 = core.to_frame(s, FPS), core.to_frame(e, FPS)
        tracks = {'__fond': []}
        tracks.update({n: [] for n in pieces})
        for f in range(f0, f1 + 1):
            t = min(f, f1 - 1) / FPS
            G = gmat(pos(t), sc(t), rot(t)) @ fmat(c0, c1, (t - s) / max(e - s, 1e-6))
            tracks['__fond'].append((round(f / FPS, 4), decompose(G, ls.w, ls.h)))
            Wm = world(ls, t - s)
            for Lw in ls.layers_w:
                n = Lw['p']['name']
                _, x0, y0, w, h = pieces[n]
                ox, oy = Lw['off']
                T = np.array([[1, 0, ox + x0], [0, 1, oy + y0], [0, 0, 1]], np.float64)
                tracks[n].append((round(f / FPS, 4), decompose(G @ Wm[n] @ T, w, h)))

        def layer(label, srcf, size, trk, mirror, note=None, t0=None, t1=None):
            t0, t1 = (s if t0 is None else t0), (e if t1 is None else t1)
            trk = [(tt, v) for tt, v in trk if t0 - 0.5 / FPS <= tt <= t1 + 0.5 / FPS]
            d = dict(type='image', label=label, src=srcf, start=t0, end=t1, x=0, y=0,
                     size=[int(size[0]), int(size[1])], fit='none', mirror_edges=mirror, motion_blur=1.8,
                     anim=[{'p': 'keys', 'prop': 'pos', 'keys': [[tt, [v[0], v[1]], 'linear'] for tt, v in trk]},
                           {'p': 'keys', 'prop': 'rot', 'keys': [[tt, round(v[2], 3), 'linear'] for tt, v in trk]},
                           {'p': 'keys', 'prop': 'scale',
                            'keys': [[tt, [round(max(v[3], 1e-4), 5), round(max(v[4], 1e-4), 5)], 'linear']
                                     for tt, v in trk]}],
                     fx=[dict(x) for x in lfx])
            if note:
                d['note'] = note
            return d

        if nxt == 'end':
            # le miroir (Tile) remplirait l'écran pendant l'extinction TV : décor coupé en deux, sans miroir à la fin
            ts = core.to_frame(dur - (tail - 0.02), FPS) / FPS
            L.append(layer(f'PLAN {i + 1} {name} décor', fond, (ls.w, ls.h), tracks['__fond'], True,
                           'décor repeint derrière le perso (Tile miroir)', t1=ts))
            L.append(layer(f'PLAN {i + 1} {name} décor (extinction TV)', fond, (ls.w, ls.h), tracks['__fond'],
                           False, 'même décor sans Tile miroir, pour que l\'extinction TV finisse en noir', t0=ts))
        else:
            L.append(layer(f'PLAN {i + 1} {name} décor', fond, (ls.w, ls.h), tracks['__fond'], True,
                           'décor repeint derrière le perso (Tile miroir)'))
        for Lw in ls.layers_w:
            n = Lw['p']['name']
            L.append(layer(f'PLAN {i + 1} {name} {n}', pieces[n][0], pieces[n][3:5], tracks[n], False))

    # ------------------------------------------------ FX globaux (comme auto_plan.py)
    for d in downs:
        if drop + 0.1 < d < last - 0.1:
            fx.append({'p': 'flash', 'at': d, 'dur': 0.12, 'strength': 0.3})
    fx += [{'p': 'flash', 'at': drop, 'dur': 0.2, 'strength': 1.0},
           {'p': 'rgb', 'at': drop, 'dur': 0.2, 'strength': 0.12},
           {'p': 'zoomblur', 'at': drop, 'dur': 0.2, 'strength': 0.06},
           {'p': 'flash', 'at': last, 'dur': 0.1, 'strength': 1.2}]

    plan = dict(title='Edit 6 images v6', slug='edit6_images_v6', fps=FPS, width=W, height=H, duration=dur,
                audio='musique_edit6.m4a', audio_start=round(a0, 4), bpm=bm['bpm'], drop=drop,
                beats=beats, downbeats=downs, bookmarks=[b for b in beats if b <= dur],
                grade='punchy', layers=L, fx=fx)
    path = os.path.join(media, 'plan.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(plan, fh, ensure_ascii=False)
    print(f'plan -> {path} | {dur:.2f} s, drop {drop:.3f} s (musique à {bm["drop"]:.3f} s), '
          f'coupes {cuts}, fin sur le temps {last:.3f} s, {len(L)} calques, {len(fx)} FX')
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--layers', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--preview-only', action='store_true')
    ap.add_argument('--from', dest='t_from', type=float)
    ap.add_argument('--to', dest='t_to', type=float)
    ap.add_argument('--sheet')
    a = ap.parse_args()
    plan = build(a.src, a.layers, a.out, os.path.join(a.out, 'beats.json'))
    media = os.path.dirname(plan)
    pv = os.path.join(SKILL, 'scripts', 'preview_plan.py')
    if a.preview_only:
        cmd = [sys.executable, pv, plan, '--media-dir', media, '--out', os.path.join(a.out, 'preview.mp4'),
               '--scale', '0.5', '--no-frame']
        if a.t_from is not None:
            cmd += ['--from', str(a.t_from), '--to', str(a.t_to)]
        if a.sheet:
            cmd += ['--frames-sheet', a.sheet]
        subprocess.run(cmd, check=True)
        return
    subprocess.run([sys.executable, pv, plan, '--media-dir', media, '--final', '--no-frame',
                    '--out', os.path.join(a.out, os.path.basename(os.path.normpath(a.out)) + '.mp4')], check=True)
    subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'build_am_xml.py'), plan,
                    '--out', a.out, '--media-dir', media, '--zip', '--with-audio'], check=True)


if __name__ == '__main__':
    main()
