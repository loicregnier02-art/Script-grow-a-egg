#!/usr/bin/env python3
"""Edit 7 « Kira / Killer Queen » : construit avec le skill alight-motion-edit v5.

Demande : la musique de copy_….mov (même son que l'edit 6), intro ~5 s de petits extraits de
Chainsaw Man (vidéo de 3 min) et Boku no Hero, puis l'image 1 animée (Kira qui marche, Killer Queen
derrière, explosions), des extraits de la vidéo Kira, l'image 2 animée, et la fin en extraits de
Boku no Hero.

Structure sur la grille de la musique (130 BPM, beatmap.py du skill) : la musique démarre au 1er
temps d'une mesure 12 temps avant le drop (37,93 s) ; tout est compté en temps.
  intro (12 temps)   13 extraits de plus en plus courts (2 temps -> 1 -> 1/2), coupes sur les temps,
                     les deux coups de basse du pont sur des coupes ; montée + zoom dans le drop
  image 1 (8 temps)  sur le drop ; phrase secouée ; la caméra descend sur les jambes au 5e temps
  Kira (12 temps)    7 extraits (version étalonnée CC de la vidéo)
  image 2 (8 temps)  phrase secouée en continu (la musique est au plus dense) + zoom en paliers
  fin (8 temps)      Boku no Hero ; les 4 derniers temps sont calmes (la musique respire) ;
                     flash + extinction TV sur le dernier temps
Règles du skill v5 appliquées : shakes en PHRASES (chaque temps d'un passage chargé secoue, rien
dans le passage calme), plans construits différemment (~1/3 coupes sèches, zoom-through, whip,
spin, glitch), atterrissages longs, flashs seulement sur les coupes, étalonnage du profil des refs.

Usage :
  python3 edit7.py --src ../assets/source/edit7 --layers ../assets/layers/edit7 --out ../render/edit7 \
      [--preview-only --from 5 --to 9 --sheet s.png]
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, '..', '..', '.claude', 'skills', 'alight-motion-edit'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import am_core as core  # noqa: E402
import auto_plan  # noqa: E402
import clips7  # noqa: E402
import roto7  # noqa: E402,F401  (calques K1 / K2)
import roto6  # noqa: E402
import layers  # noqa: E402
from edit6_v3 import beatmap, screen_track  # noqa: E402
from export_am6 import world, decompose, save_piece  # noqa: E402

FPS, W, H = 30, 1080, 1080
PRE = 12                     # temps avant le drop
TAIL = 0.35                  # extinction TV après le dernier temps

# cadrage des images : [(temps du plan, (cx, cy, largeur vue) en px de l'image d'origine, easing)]
# image 1 : push lent, petite montée d'élan, plongée rapide vers les jambes (départ lent, très rapide
# au milieu, arrivée amortie, dépasse un peu) puis retour doux. Aucun segment linéaire.
SWOOP = (0.66, 0.0, 0.2, 1.0)
CARD_END = 1.15                       # échelle de la carte à la coupe (le plein écran démarre à 115 %)
CARD_IN = (0.5, 0.0, 0.78, 0.55)      # la carte accélère pour remplir l'écran
FRAMES = {
    'K1': [(0, (330, 345, 650), None), (2.6, (330, 355, 628), 'inout'), (3.4, (326, 318, 606), 'inout'),
           (4.3, (345, 800, 700), SWOOP), (5.1, (345, 752, 668), 'out'), (8, (345, 728, 640), 'inout')],
    'K2': [(0, (600, 590, 1150), None), (8, (640, 600, 1060), 'inout')],
}


# point (px de l'image d'origine) autour duquel la caméra zoome et tourne : les têtes, puis les jambes
# (il glisse avec la même courbe que la plongée : pas de saut)
FOCUS = {
    'K1': [(0, (300, 150), None), (3.4, (300, 150), None), (4.3, (340, 740), SWOOP)],
    'K2': [(0, (650, 430), None)],
}


def focus_screen(name, tb, F, k_sr):
    keys = FOCUS[name]
    p = keys[0][1]
    for (t0, a, _), (t1, b, ez) in zip(keys, keys[1:]):
        if tb >= t1:
            p = b
        elif tb > t0:
            u = ease(ez, (tb - t0) / max(t1 - t0, 1e-6))
            p = tuple(x + (y - x) * u for x, y in zip(a, b))
            break
    x, y, _ = F @ np.array([p[0] * k_sr, p[1] * k_sr, 1.0])
    return np.clip([x, y], [0.15 * W, 0.12 * H], [0.85 * W, 0.88 * H])


def gmat_p(pos, sc, rot, p):
    """Caméra du skill (position, échelle, rotation) appliquée autour du point écran p."""
    th = math.radians(rot[0])
    c, si = math.cos(th), math.sin(th)
    A = np.array([[c * sc[0], -si * sc[1]], [si * sc[0], c * sc[1]]])
    M = np.eye(3)
    M[:2, :2] = A
    M[:2, 2] = np.array(pos) - np.array([W / 2, H / 2]) + p - A @ p
    return M


def ease(name, u):
    u = min(1.0, max(0.0, u))
    if not name or name == 'linear':
        return u
    return core.bezier_y(core.ease_curve(name), u)


def framing(name, tb, k_sr):
    """(cx, cy, win) au temps tb (en temps de musique depuis le début du plan)."""
    keys = FRAMES[name]
    if tb <= keys[0][0]:
        v = keys[0][1]
    elif tb >= keys[-1][0]:
        v = keys[-1][1]
    else:
        for (t0, a, _), (t1, b, ez) in zip(keys, keys[1:]):
            if t0 <= tb <= t1:
                u = ease(ez, (tb - t0) / max(t1 - t0, 1e-6))
                v = tuple(x + (y - x) * u for x, y in zip(a, b))
                break
    cx, cy, win = (x * k_sr for x in v)
    k = W / win
    return np.array([[k, 0, W / 2 - k * cx], [0, k, H / 2 - k * cy], [0, 0, 1]])


# ------------------------------------------------------------ particules d'ambiance
def particles(path, kind, seed):
    rng = np.random.default_rng(seed)
    if kind == 'braises':
        w, h, n = 1080, 2160, 230
        img = np.zeros((h, w, 4), np.float32)
        for _ in range(n):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            r = rng.choice([1.5, 2, 2.5, 3, 4, 5], p=[.25, .25, .2, .15, .1, .05])
            col = np.array([255, rng.uniform(120, 220), rng.uniform(20, 70)])
            glow = np.zeros((h, w), np.float32)
            cv2.circle(glow, (int(x), int(y)), int(r * 3.2), 1, -1)
            core_m = np.zeros((h, w), np.float32)
            cv2.ellipse(core_m, (int(x), int(y)), (int(r), int(r * rng.uniform(1.2, 2.4))), 0, 0, 360, 1, -1)
            x0, y0, x1, y1 = max(0, int(x - 20)), max(0, int(y - 20)), min(w, int(x + 20)), min(h, int(y + 20))
            g = cv2.GaussianBlur(glow[y0:y1, x0:x1], (0, 0), r * 1.2) * 0.45 + core_m[y0:y1, x0:x1]
            a = np.clip(g, 0, 1) * rng.uniform(0.55, 1.0)
            img[y0:y1, x0:x1, :3] = np.maximum(img[y0:y1, x0:x1, :3], col * (a[..., None] > 0))
            img[y0:y1, x0:x1, 3] = np.maximum(img[y0:y1, x0:x1, 3], a)
    else:   # bulles roses (Killer Queen)
        w, h, n = 1080, 2160, 46
        img = np.zeros((h, w, 4), np.float32)
        for _ in range(n):
            x, y = int(rng.uniform(0, w)), int(rng.uniform(0, h))
            r = int(rng.choice([8, 12, 16, 22, 30, 40]))
            ring = np.zeros((h, w), np.float32)
            cv2.circle(ring, (x, y), r, 1, max(2, r // 7), cv2.LINE_AA)
            fill = np.zeros((h, w), np.float32)
            cv2.circle(fill, (x, y), r, 0.16, -1, cv2.LINE_AA)
            hl = np.zeros((h, w), np.float32)
            cv2.circle(hl, (x - r // 3, y - r // 3), max(2, r // 4), 1, -1, cv2.LINE_AA)
            a = np.clip(ring * 0.85 + fill + hl * 0.9, 0, 1)
            col = np.array([255, 205, 245])
            img[..., :3] = np.where(a[..., None] > img[..., 3:4], col, img[..., :3])
            img[..., 3] = np.maximum(img[..., 3], a)
    out = np.dstack([img[..., :3], img[..., 3:] * 255]).astype(np.uint8)
    cv2.imwrite(path, cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))


def glow_png(path, col, center):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx - center[0]) / W, (yy - center[1]) / H)
    a = np.clip(1.0 - d / 0.85, 0, 1) ** 1.6
    out = np.dstack([np.full((H, W), col[0]), np.full((H, W), col[1]), np.full((H, W), col[2]), a * 255])
    cv2.imwrite(path, cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_RGBA2BGRA))


# ------------------------------------------------------------ plan
def build(src, layers_dir, out, bm_json, clips_dir='clips'):
    media = os.path.join(out, 'media')
    os.makedirs(media, exist_ok=True)
    bm = beatmap(os.path.join(src, 'musique.mov'), bm_json)
    gb = bm['beats']
    i_drop = min(range(len(gb)), key=lambda i: abs(gb[i] - bm['drop']))
    a0 = gb[i_drop - PRE]                                   # 1er temps de la mesure, 12 temps avant le drop
    beats = [round(b - a0, 4) for b in gb if b - a0 > -0.01]

    def T(x):                                               # temps (index fractionnaire) -> secondes
        i = int(math.floor(x))
        return round(beats[i] + (x - i) * (beats[i + 1] - beats[i]), 4)

    drop = T(PRE)
    stub = None
    segs = []                                               # (kind, key, x0, x1)
    x = 0.0
    for key, *_r in clips7.INTRO:
        nb = _r[2]
        segs.append(('clip', key, x, x + nb))
        x += nb
    segs.append(('image', 'K1', x, x + 8))
    x += 8
    for key, *_r in clips7.KIRA_CLIPS:
        segs.append(('clip', key, x, x + _r[2]))
        x += _r[2]
    segs.append(('image', 'K2', x, x + 8))
    x += 8
    for key, *_r in clips7.END:
        segs.append(('clip', key, x, x + _r[2]))
        x += _r[2]
    last = T(x)
    dur = round(last + TAIL, 3)
    stub = dict(fps=FPS, width=W, height=H, duration=dur)
    assert abs(drop - T(12)) < 1e-6

    # musique : petit fondu d'entrée, fin sur l'extinction TV
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a0:.4f}', '-t', f'{dur:.4f}',
                    '-i', os.path.join(src, 'musique.mov'), '-vn', '-af',
                    f'afade=t=in:d=0.25,afade=t=out:st={dur - 0.3:.3f}:d=0.3', '-c:a', 'aac', '-b:a', '256k',
                    os.path.join(media, 'musique_edit7.m4a')], check=True)

    cinfo = json.load(open(os.path.join(layers_dir, clips_dir, 'clips.json')))
    L, fx = [], []

    # ---------------------------------------------------------------- recettes des plans
    # entrée : 'fade' | 'dry' (coupe sèche) | 'settle' | 'push' | 'whip_l' | 'whip_r' | 'whip_up' | 'spin'
    #          | 'zoom' (zoom-through, le plan d'avant sort en zoom) | 'glitch' | 'drop'
    # shake  : 'calm' | 'light' (pré-drop) | 'phrase' (chaque temps secoue, force irrégulière)
    R = {
        'i01_reze_cafe': dict(enter='fade', inside=('zoom_in', 1.08), shake='calm'),
        'i02_bakugo_poing': dict(enter='settle', settle=(1.14, 6, 0.4), shake='light'),
        'i03_reze_sourire_rouge': dict(enter='blocks', inside=('push', 1.12), shake='light'),
        'i04_bakugo_cri': dict(enter='wipe_up', shake='light'),
        'i05_reze_denji_fete': dict(enter='card', stab=True, inside=('zoom_in', 1.06), shake='light'),
        'i06_bakugo_oeil': dict(enter='settle', settle=(1.4, -10, 0.42), shake='light'),
        'i07_reze_oeil_vert': dict(enter='blocks', inside=('push', 1.1), shake='light'),
        'i08_vilain_bulles': dict(enter='whip_r', shake='light'),
        'i09_reze_bleu': dict(enter='card', shake='light'),
        'i10_reze_rouge': dict(enter='dry', stab=True, shake='light'),
        'i13_bakugo_feu': dict(enter='whip_l', shake='phrase', f=[0.7], exit='zoom'),
        'K1': dict(enter='drop', settle=(1.8, -14, 1.6), shake='phrase',
                   f=[0.95, 0.9, 0.6, 1.1, 0.4, 0.7, 1.0, 1.15], exit='zoom', exit_zoom=1.65),
        'k01_aura_crane': dict(enter='settle', settle=(1.7, 16, 0.75), shake='phrase', f=[1.0, 0.8]),
        'k02_kira_killer_queen': dict(enter='card', inside=('push', 1.15, 1), shake='phrase', f=[0.9, 1.1]),
        'k03_oeil': dict(enter='whip_r', shake='phrase', f=[0.9]),
        'k04_sourire': dict(enter='blocks', shake='phrase', f=[1.2]),
        'k05_coup_de_poing': dict(enter='spin', shake='phrase', f=[0.8, 1.15]),
        'k06_killer_queen_rouge': dict(enter='card', steps=0.07, shake='phrase', f=[1.0, 0.9]),
        'k07_bites_the_dust': dict(enter='dry', inside=('rock', 8), shake='phrase', f=[1.1, 1.25], exit='glitch'),
        'K2': dict(enter='glitch', settle=(1.5, 12, 2.0), steps=0.055, shake='phrase',
                   f=[1.0, 0.75, 1.1, 0.85, 1.2, 0.8, 1.05, 1.25], exit='zoom', exit_zoom=1.7),
        'f01_explosion_poing': dict(enter='zoom', settle=(1.75, -16, 0.8), shake='phrase', f=[1.1, 1.0]),
        'f02_bakugo_lumiere': dict(enter='blocks', shake='phrase', f=[1.2]),
        'f03_explosion': dict(enter='wipe_up', shake='phrase', f=[1.0]),
        'f04_bakugo_feu': dict(enter='card', inside=('zoom_in', 1.2), shake='calm', last=True,
                               minis=['k02_kira_killer_queen', 'i09_reze_bleu', 'k06_killer_queen_rouge']),
    }
    # (côté d'où il arrive, angle du flou, durée, force du flou) ; 'wipe_up' = rideau vertical flou de la référence
    WHIP = {'whip_l': ('right', 0, 0.15, 0.18), 'whip_r': ('left', 0, 0.15, 0.18), 'whip_up': ('bottom', 90, 0.15, 0.18),
            'wipe_up': ('bottom', 90, 0.22, 0.26)}
    stabs = [T(5), T(10)]                       # coups de basse du pont (40,24 s et 42,55 s de la musique)

    def recipe(i, kind, key, s, e, x0, x1):
        r = R[key]
        nxt = R[segs[i + 1][1]] if i + 1 < len(segs) else None
        anim, lfx = [], []
        en = r['enter']
        sb = [T(x0 + j) for j in range(int(math.ceil(x1 - x0 - 1e-6)))]   # temps du plan
        # ---- entrée
        if en == 'fade':
            anim.append({'p': 'fade_in', 'at': s + 0.01, 'dur': 0.3})
        if en in WHIP:
            frm, ang, wd, ws = WHIP[en]
            anim.append({'p': 'slide_in', 'at': s, 'frm': frm, 'dur': wd})
            lfx.append({'p': 'dblur', 'at': s, 'dur': wd, 'strength': ws, 'angle': ang})
        if en == 'card':      # le plein écran prend le relais de la carte à 115 % puis se pose
            anim.append({'p': 'zoom_settle', 'at': s, 'amount': CARD_END, 'deg': 0, 'dur': 0.32})
        if en == 'blocks':    # arrive dans un zoom flou (les blocs pixel sont des calques à part)
            anim.append({'p': 'zoom_settle', 'at': s, 'amount': 1.28, 'deg': 0, 'dur': 0.3})
            fx.append({'p': 'zoomblur', 'at': round(s - 0.08, 3), 'dur': 0.18, 'strength': 0.05})
        if en == 'spin':
            anim.append({'p': 'spin_in', 'at': s, 'dur': 0.3, 'deg': -60, 'amount': 0.55})
            lfx.append({'p': 'spinblur', 'at': s, 'dur': 0.25, 'angle': 10})
        if 'settle' in r:
            za, zd, zt = r['settle']
            anim.append({'p': 'zoom_settle', 'at': s, 'amount': za, 'deg': zd, 'dur': zt})
        elif en == 'zoom':
            anim.append({'p': 'zoom_settle', 'at': s, 'amount': 1.55, 'deg': 0, 'dur': 0.45})
        # ---- dans le plan
        ins = r.get('inside')
        if ins and ins[0] == 'zoom_in':
            end_in = e - (0.3 if r.get('exit') == 'zoom' else 0)
            anim.append({'p': 'zoom_in', 'start': s, 'end': round(end_in, 3), 'amount': ins[1], 'ease': 'inout'})
        if ins and ins[0] == 'push':
            k = ins[2] if len(ins) > 2 else 0
            anim.append({'p': 'push', 'at': sb[min(k, len(sb) - 1)], 'amount': ins[1]})
        if ins and ins[0] == 'rock':
            anim.append({'p': 'rock', 'start': s, 'end': round(e - 0.12, 3), 'beats': sb, 'deg': ins[1],
                         'zoom': 0.1, 'seed': 30 + i})
        if r.get('steps'):
            st = sb[1:] if kind == 'clip' else sb[4:]
            anim.append({'p': 'zoom_steps', 'beats': st, 'step': r['steps'], 'snap': 2})
        # ---- sortie
        if r.get('exit') == 'zoom':
            anim.append({'p': 'zoom_transition_out', 'at': e, 'amount': r.get('exit_zoom', 1.7),
                         'dur': 0.23 if (x1 - x0) <= 0.5 else 0.4})
        elif nxt and nxt['enter'] in WHIP:
            to = {'right': 'left', 'left': 'right', 'bottom': 'top'}[WHIP[nxt['enter']][0]]
            anim.append({'p': 'slide_out', 'at': e, 'to': to, 'dur': 0.16 if nxt['enter'] == 'wipe_up' else 0.13})
        elif r.get('exit') == 'glitch':
            fx.extend([{'p': 'glitch', 'at': e, 'dur': 0.18, 'mag': 280}, {'p': 'rgb', 'at': e, 'dur': 0.2,
                                                                          'strength': 0.12}])
        if r.get('last'):
            anim.append({'p': 'tv_off', 'at': dur, 'dur': TAIL - 0.02})
        # ---- shakes
        sh = r['shake']
        stab = r.get('stab')
        if sh == 'light':
            amp = 70 if stab else 38
            anim.append({'p': 'hit', 'at': s, 'amp': amp, 'rot': 2.2 if stab else 1.2, 'dur': 0.15, 'zoom': 1.0,
                         'seed': 400 + i})
        elif sh == 'phrase':
            f = r['f']
            big = en in ('drop', 'dry', 'glitch', 'settle', 'zoom', 'spin', 'card', 'blocks') or stab
            anim.append({'p': 'burst', 'at': s, 'amp': round(170 * f[0]) if big else round(120 * f[0]),
                         'rot': round(1.3 * f[0], 1), 'dur': 0.2, 'seed': 100 + i})
            for j in range(1, len(sb)):
                fj = f[j % len(f)]
                anim.append({'p': 'hit', 'at': sb[j], 'amp': round(104 * fj), 'rot': round(0.6 * fj, 1),
                             'dur': round(0.11 + 0.03 * fj, 3), 'zoom': 1.0, 'seed': 200 + 10 * i + j})
        elif sh == 'calm' and en == 'dry':
            anim.append({'p': 'hit', 'at': s, 'amp': 55, 'rot': 2, 'dur': 0.15, 'zoom': 1.0, 'seed': 500 + i})
        # ---- flashs : seulement sur les coupes fortes
        if en in ('dry', 'glitch') and (stab or sh == 'phrase') and i % 2 == 0:
            fx.append({'p': 'flash', 'at': s, 'dur': 0.12, 'strength': 0.3})
        if stab:
            fx.append({'p': 'flash', 'at': s, 'dur': 0.12, 'strength': 0.4})
        return anim, lfx

    # ---------------------------------------------------------------- transitions de la référence
    CW, CH = W, int(round(W * 9 / 16)) // 2 * 2

    def card_layer(i, key, c, s):
        """Carte 16:9 du plan suivant : surgit du bas (flou de mouvement), monte vite et ralentit,
        flotte en grandissant un peu, puis accélère jusqu'à remplir l'écran (aucun segment linéaire)."""
        shutil.copy2(os.path.join(layers_dir, clips_dir, c['card']), os.path.join(media, c['card']))
        prev_beats = segs[i][2] - segs[i - 1][2]           # le plan d'avant dure 1 temps : carte plus courte
        lead = c['card_lead'] - 0.02 if prev_beats >= 2 else 0.3
        t0 = round(s - lead, 3)
        band_y = clips7.CARDS[key] * W - W / 2          # centre de la bande par rapport au centre de l'écran
        keys_pos = [[t0, [0, 360], 'linear'], [round(t0 + 0.09, 3), [0, 30], 'expo_out'],
                    [round(s - 0.16, 3), [0, -12], 'inout'], [s, [0, round(band_y * CARD_END, 1)], CARD_IN]]
        keys_sc = [[t0, 0.38, 'linear'], [round(t0 + 0.09, 3), 0.47, 'expo_out'], [round(s - 0.16, 3), 0.6, 'inout'],
                   [s, CARD_END, CARD_IN]]
        return dict(type='video', label=f'{i + 1:02d} {key} carte', src=c['card'], start=t0, end=s, **{'in': 0.0},
                    x=W / 2, y=H / 2, size=[CW, CH], fit='none', auto_frame=False, mirror_edges=False,
                    motion_blur=1.4,
                    anim=[{'p': 'keys', 'prop': 'pos', 'keys': keys_pos},
                          {'p': 'keys', 'prop': 'scale', 'keys': keys_sc}],
                    note='transition carte : le plan suivant arrive en petite carte qui monte puis remplit l\'écran')

    def frame_of(fn, t):
        cap = cv2.VideoCapture(os.path.join(layers_dir, clips_dir, fn))
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
        ok, im = cap.read()
        cap.release()
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB) if ok else None

    def block_layers(i, key, c, s, prev):
        """Petits blocs pixel (2-3 images) autour de la coupe, couleur prise dans l'image."""
        rng = random.Random(70 + i)
        out = []
        ims = [frame_of(cinfo[prev]['file'], cinfo[prev]['dur'] - 0.2) if prev in cinfo else None,
               frame_of(c['file'], 0.05)]
        for j in range(5):
            im = ims[0] if j < 2 else ims[1]
            x, y = rng.uniform(0.25, 0.75) * W, rng.uniform(0.2, 0.7) * H
            sz = rng.choice([34, 40, 48, 58, 70])
            if im is not None:
                k = im.shape[0] / H
                px = im[int(y * k), int(x * k)].astype(float)
                # contraste avec l'endroit où il tombe : sombre sur du clair, clair sur du sombre
                px = px * 0.25 if px.mean() > 110 else np.minimum(255, px * 1.6 + 90)
                px = px.astype(int)
            else:
                px = np.array([30, 30, 30])
            col = '#ff%02x%02x%02x' % tuple(int(v) for v in px)
            a = round(s + (j - 2) * 0.034 - 0.03, 3)
            out.append(dict(type='rect', label=f'{i + 1:02d} {key} bloc {j + 1}', color=col, w=sz, h=sz,
                            x=round(x), y=round(y), start=a, end=round(a + rng.choice([0.067, 0.1]), 3),
                            mirror_edges=False, motion_blur=None, anim=[], fx=[],
                            note='bloc glitch (2-3 images) de la transition'))
        return out

    def mini_cards(i, key, names, s, x0, x1):
        """Petites cartes d'autres plans qui apparaissent dans les coins sur les temps (fin calme)."""
        spots = [(W - 200, 170), (205, H - 175), (200, 175)]
        out = []
        for j, nm in enumerate(names):
            im = frame_of(cinfo[nm]['file'], 0.3)
            if im is None:
                continue
            hh = im.shape[0]
            bh = int(hh * 9 / 16)
            y0 = int(np.clip(clips7.CARDS.get(nm, 0.45) * hh - bh / 2, 0, hh - bh))
            fn = f'mini_{nm}.png'
            cv2.imwrite(os.path.join(media, fn), cv2.cvtColor(im[y0:y0 + bh], cv2.COLOR_RGB2BGR))
            a = T(x0 + 1 + j)
            out.append(dict(type='image', label=f'{i + 1:02d} {key} mini {j + 1}', src=fn, start=a, end=last,
                            x=spots[j][0], y=spots[j][1], size=[340, 192], fit='none', mirror_edges=False,
                            motion_blur=1.5,
                            anim=[{'p': 'pop_in', 'at': a, 'dur': 0.22},
                                  {'p': 'keys', 'prop': 'pos', 'keys': [[a, [0, 26], 'linear'],
                                                                        [round(a + 0.22, 3), [0, 0], 'expo_out'],
                                                                        [last, [0, -10], 'inout']]}],
                            note='petite carte qui saute dans le coin sur le temps'))
        return out

    sets = {}
    for i, (kind, key, x0, x1) in enumerate(segs):
        s, e = T(x0), (T(x1) if i + 1 < len(segs) else dur)
        anim, lfx = recipe(i, kind, key, s, e, x0, x1)
        if kind == 'clip':
            c = cinfo[key]
            if R[key]['enter'] == 'card':
                L.append(card_layer(i, key, c, s))
            shutil.copy2(os.path.join(layers_dir, clips_dir, c['file']), os.path.join(media, c['file']))
            L.append(dict(type='video', label=f'{i + 1:02d} {key}', src=c['file'], start=s, end=e, **{'in': 0.0},
                          fit='stretch', auto_frame=False, anim=anim, fx=lfx, motion_blur=1.4,
                          note=f"extrait de {c['src']} à {c['t']:.1f} s, recadré en carré (centre x={c['cx']} px) "
                               f"et agrandi par Real-ESRGAN"))
            if R[key]['enter'] == 'blocks':       # au-dessus des deux plans
                L.extend(block_layers(i, key, c, s, segs[i - 1][1]))
            if R[key].get('minis'):
                L.extend(mini_cards(i, key, R[key]['minis'], s, x0, x1))
            continue
        # ------------------------------------------------ image découpée : caméra x cadrage x marionnette
        pos, sc, rot = screen_track(stub, s, e, anim)
        if key not in sets:
            ls = layers.LayerSet.load(key, os.path.join(layers_dir, key))
            ls.prepare(1.0)
            pieces = {}
            for Lw in ls.layers_w:
                fn = f"{key}_{Lw['p']['order']:02d}_{Lw['p']['name']}.png"
                pieces[Lw['p']['name']] = (fn,) + save_piece(Lw['pre'], os.path.join(media, fn))
            fond = f'{key}_01_fond.png'
            shutil.copy2(os.path.join(layers_dir, key, '01_fond.png'), os.path.join(media, fond))
            sets[key] = (ls, pieces, fond)
        ls, pieces, fond = sets[key]
        k_sr = roto6.ROTO[key].get('sr', 1)
        f0, f1 = core.to_frame(s, FPS), core.to_frame(e, FPS)
        tracks = {'__fond': []}
        tracks.update({n: [] for n in pieces})
        for f in range(f0, f1 + 1):
            t = min(f, f1 - 1) / FPS
            tb = (t - s) / (beats[1] - beats[0])
            F = framing(key, tb, k_sr)
            G = gmat_p(pos(t), sc(t), rot(t), focus_screen(key, tb, F, k_sr)) @ F
            tracks['__fond'].append((round(f / FPS, 4), decompose(G, ls.w, ls.h)))
            Wm = world(ls, t - s)
            for Lw in ls.layers_w:
                n = Lw['p']['name']
                _, px0, py0, w, h = pieces[n]
                ox, oy = Lw['off']
                Tm = np.array([[1, 0, ox + px0], [0, 1, oy + py0], [0, 0, 1]], np.float64)
                tracks[n].append((round(f / FPS, 4), decompose(G @ Wm[n] @ Tm, w, h)))

        def layer(label, srcf, size, trk, mirror, note=None):
            d = dict(type='image', label=label, src=srcf, start=s, end=e, x=0, y=0,
                     size=[int(size[0]), int(size[1])], fit='none', mirror_edges=mirror, motion_blur=1.4,
                     anim=[{'p': 'keys', 'prop': 'pos', 'keys': [[tt, [v[0], v[1]], 'linear'] for tt, v in trk]},
                           {'p': 'keys', 'prop': 'rot', 'keys': [[tt, round(v[2], 3), 'linear'] for tt, v in trk]},
                           {'p': 'keys', 'prop': 'scale',
                            'keys': [[tt, [round(max(v[3], 1e-4), 5), round(max(v[4], 1e-4), 5)], 'linear']
                                     for tt, v in trk]}],
                     fx=[dict(q) for q in lfx])
            if note:
                d['note'] = note
            return d
        L.append(layer(f'{i + 1:02d} {key} décor', fond, (ls.w, ls.h), tracks['__fond'], True,
                       'décor repeint derrière les persos (Tile miroir)'))
        for Lw in ls.layers_w:
            n = Lw['p']['name']
            L.append(layer(f'{i + 1:02d} {key} {n}', pieces[n][0], pieces[n][3:5], tracks[n], False))
        # ---- ambiance : lueur qui vacille + particules qui montent (suivent les secousses)
        shakes = [q for q in anim if q['p'] in ('burst', 'hit')]
        rng = random.Random(7 + i)
        if key == 'K1':
            pf, gf, gcol, gctr, blend = 'K1_braises.png', 'K1_lueur.png', (255, 120, 30), (900, 650), 'screen'
            speeds = (-1150, -760)
        else:
            pf, gf, gcol, gctr, blend = 'K2_bulles.png', 'K2_lueur.png', (255, 120, 230), (250, 300), 'screen'
            speeds = (-520, -330)
        if not os.path.exists(os.path.join(media, pf)):
            particles(os.path.join(media, pf), 'braises' if key == 'K1' else 'bulles', 11 if key == 'K1' else 12)
            glow_png(os.path.join(media, gf), gcol, gctr)
        flick = [[round(s + k * 0.1, 3), round(rng.uniform(0.35, 0.75) if key == 'K1' else rng.uniform(0.25, 0.45), 2),
                  'inout'] for k in range(int((e - s) / 0.1) + 1)]
        L.append(dict(type='image', label=f'{i + 1:02d} {key} lueur', src=gf, start=s, end=e, fit='none',
                      size=[W, H], blend=blend, mirror_edges=False, motion_blur=None,
                      anim=[{'p': 'keys', 'prop': 'opacity', 'keys': flick}],
                      note='lumière des flammes qui vacille (calque en Écran)' if key == 'K1'
                      else 'lueur rose qui respire (calque en Écran)'))
        for j, vy in enumerate(speeds):
            L.append(dict(type='image', label=f'{i + 1:02d} {key} particules {j + 1}', src=pf, start=s, end=e,
                          fit='none', size=[1080, 2160], x=540 + (0 if j == 0 else 270), y=1080 + 300 * j,
                          scale=1.0 if j == 0 else 0.7, blend='screen' if key == 'K1' else None,
                          opacity=0.95 if j == 0 else 0.7, mirror_edges=True, motion_blur=1.2,
                          anim=[{'p': 'drift', 'start': s, 'end': e, 'dx': 60 if j == 0 else -40, 'dy': vy}]
                          + [dict(q, seed=q.get('seed', 0) + 900) for q in shakes],
                          note=('braises' if key == 'K1' else 'bulles') + ' qui montent (Tile miroir : boucle)'))

    # ------------------------------------------------ FX globaux
    fx += [{'p': 'rgb', 'at': round(drop - 0.12, 3), 'dur': 0.12, 'strength': 0.08},
           {'p': 'blur_out', 'at': drop, 'dur': 0.22, 'strength': 0.25},
           {'p': 'flash', 'at': drop, 'dur': 0.2, 'strength': 1.0},
           {'p': 'rgb', 'at': drop, 'dur': 0.2, 'strength': 0.12},
           {'p': 'zoomblur', 'at': drop, 'dur': 0.2, 'strength': 0.06},
           {'p': 'flash', 'at': last, 'dur': 0.1, 'strength': 1.2}]
    for q in fx:
        q['p'] = q['p']
    for L_ in L:                      # 'blend': None -> clé absente
        if L_.get('blend') is None:
            L_.pop('blend', None)
    grade = auto_plan.load_profile(None, beats[1] - beats[0]).get('grade', 'punchy')
    for g in grade:                   # sources très saturées (rouge, orange, rose) : saturation baissée
        if g.get('effect') == 'saturation':
            g['saturation'] = -0.36
    plan = dict(title='Edit 7 Kira Killer Queen', slug='edit7_kira', fps=FPS, width=W, height=H, duration=dur,
                audio='musique_edit7.m4a', audio_start=round(a0, 4), bpm=bm['bpm'], drop=drop,
                beats=beats, downbeats=[round(b - a0, 4) for b in bm['downbeats'] if b - a0 > -0.01],
                bookmarks=[b for b in beats if b <= dur], grade=grade, layers=L, fx=fx)
    path = os.path.join(media, 'plan.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(plan, fh, ensure_ascii=False)
    print(f'plan -> {path} | {dur:.2f} s, musique depuis {a0:.3f} s, drop {drop:.3f} s, '
          f'image 1 {T(12):.2f}-{T(20):.2f}, image 2 {T(32):.2f}-{T(40):.2f}, fin {last:.3f} s, '
          f'{len(L)} calques, {len(fx)} FX')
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
    ap.add_argument('--scale', default='0.5')
    ap.add_argument('--clips', default='clips', help='clips (brouillon rapide) ou clips_hd (Real-ESRGAN)')
    ap.add_argument('--uhd', action='store_true', help='rendu final 4K (2160 x 2160) : calques et extraits 4K')
    a = ap.parse_args()
    if a.uhd:
        roto7.use_uhd()
    plan = build(a.src, a.layers, a.out, os.path.join(a.out, 'beats.json'), a.clips)
    media = os.path.dirname(plan)
    pv = os.path.join(SKILL, 'scripts', 'preview_plan.py')
    if a.preview_only:
        cmd = [sys.executable, pv, plan, '--media-dir', media, '--out', os.path.join(a.out, 'preview.mp4'),
               '--scale', a.scale, '--no-frame']
        if a.t_from is not None:
            cmd += ['--from', str(a.t_from), '--to', str(a.t_to)]
        if a.sheet:
            cmd += ['--frames-sheet', a.sheet]
        subprocess.run(cmd, check=True)
        return
    res = ['--scale', '2', '--crf', '15'] if a.uhd else ['--final']
    subprocess.run([sys.executable, pv, plan, '--media-dir', media, '--no-frame'] + res +
                   ['--out', os.path.join(a.out, os.path.basename(os.path.normpath(a.out)) + '.mp4')], check=True)
    subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'build_am_xml.py'), plan,
                    '--out', a.out, '--media-dir', media, '--zip', '--with-audio'], check=True)


if __name__ == '__main__':
    main()
