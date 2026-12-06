#!/usr/bin/env python3
"""Edit 7 « Kira / Killer Queen » v3 : refait entièrement avec les outils du skill alight-motion-edit v6.

Ce qui change par rapport à la v2 (edit7.py) :
  * transitions = celles du skill (mesurées sur la vidéo de transitions de référence) :
      - INSET : le plan suivant apparaît en petit cadre qui grandit au-dessus du plan actuel puis remplit
        l'écran en 3 images (core.make_inset, le même calque que « transition_in: inset ») ;
      - STRIP (« transition_in: strip ») : le plan s'ouvre depuis une fine bande verticale ;
      - zoom-through, whip, spin, glitch et coupes sèches (~1/3) comme auto_plan.py ;
    plus aucune carte / bloc / rideau fabriqué à la main ;
  * images 1 et 2 : décor repeint (LaMa, cutout.py) + parties découpées (cutout.py --mask) posées EXACTEMENT
    sur leur place, même pivot (le visage) et mêmes mouvements que le décor ; les parties se PLIENT avec
    l'effet Bend sur des temps irréguliers, elles ne tournent jamais ;
  * shakes dans plan["camera"] avec les valeurs du skill (burst sur les coupes des mesures secouées,
    hit sur chaque temps des mesures secouées, petit hit sur la moitié des coupes calmes) ;
  * flashs 0.35 seulement sur les coupes des passages secoués, drop = flash 1.0 + RGB + zoom blur ;
  * descente de caméra de l'image 1 vers les jambes non linéaire (Ease « velocity » : lent - rapide - lent).

Usage :
  python3 edit7v3.py --src ../assets/source/edit7 --layers ../assets/layers --out ../render/edit7v3 \
      [--preview-only --from 5 --to 9 --sheet s.png] [--uhd]
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, '..', '..', '.claude', 'skills', 'alight-motion-edit'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import am_core as core  # noqa: E402
import auto_plan  # noqa: E402
import clips7  # noqa: E402
from edit6_v3 import beatmap  # noqa: E402
from edit7 import particles, glow_png  # noqa: E402

FPS, W, H = 30, 1080, 1080
PRE = 12            # temps avant le drop
TAIL = 0.35         # extinction TV après le dernier temps
SEED = 7

# ---------------------------------------------------------------- scènes découpées
# parties du fond vers l'avant ; (nom, angle de pliage max en degrés, temps où elle plie : 'pair'/'impair'/None)
SCENES = {
    'K1': dict(dir='v4k1', original='k1_0.png', fond='fond.png', face=(1000, 360), zoom=1.12,
               parts=[('kq_tete', 13, None), ('jambe_arriere', 15, 'impair'), ('jambe_avant', 15, 'pair'),
                      ('avant_bras_gauche', 22, None), ('bras_droit', 22, None), ('tete', 12, None)]),
    'K2': dict(dir='v4k2', original='k2_0.png', fond='fond.png', face=(1740, 850), zoom=1.12,
               parts=[('kq_tete', 12, None), ('tete_kira', 10, None), ('kq_main_gauche', 16, None),
                      ('kq_main_droite', 18, None)]),
}
# v4 : parties découpées au contour tracé à la main (edit7_parts_v4.py), exclusives, fond repeint en 2 passes

# ---------------------------------------------------------------- transitions (entrée de chaque plan)
# inset | strip | dry | whip_left | whip_right | whip_up | zoom | glitch | spin | drop | fade
ENTER = {
    'i01_reze_cafe': 'fade', 'i02_bakugo_poing': 'inset', 'i03_reze_sourire_rouge': 'dry',
    'i04_bakugo_cri': 'whip_left', 'i05_reze_denji_fete': 'zoom', 'i06_bakugo_oeil': 'dry',
    'i07_reze_oeil_vert': 'strip', 'i08_vilain_bulles': 'glitch', 'i09_reze_bleu': 'spin',
    'i10_reze_rouge': 'dry', 'i13_bakugo_feu': 'whip_up',
    'K1': 'drop',
    'k01_aura_crane': 'inset', 'k02_kira_killer_queen': 'dry', 'k03_oeil': 'whip_right', 'k04_sourire': 'glitch',
    'k05_coup_de_poing': 'zoom', 'k06_killer_queen_rouge': 'inset', 'k07_bites_the_dust': 'dry',
    'K2': 'glitch',
    'f01_explosion_poing': 'inset', 'f02_bakugo_lumiere': 'strip', 'f03_explosion': 'dry', 'f04_bakugo_feu': 'zoom',
}
# mesures de 4 temps secouées (#) / calmes (.) : intro calme, montée, puis alternance ; la fin respire
PHRASES = '..####.####.'
WHIP = {'whip_left': ('right', 'left', 0), 'whip_right': ('left', 'right', 0), 'whip_up': ('bottom', 'top', 90)}


def scene_layers(name, s, e, beats, media, layers_root, seed):
    """Fond repeint + parties à leur place exacte (même calcul que auto_plan.scene_layers), même pivot =
    le visage ; parties pliées par l'effet Bend. Copie les médias à plat (k1_xxx) avec leur _cutout.json."""
    import cv2
    S = SCENES[name]
    d = os.path.join(layers_root, 'edit7_v3', S['dir'])
    pre = S['dir'] + '_'
    src_img = cv2.imread(os.path.join(d, S['original']), cv2.IMREAD_UNCHANGED)
    sh, sw = src_img.shape[:2]
    fond_f, source_f = pre + 'fond.png', pre + 'source.png'
    for a, b in ((S['fond'], fond_f), (S['original'], source_f)):
        if not os.path.exists(os.path.join(media, b)):
            shutil.copy2(os.path.join(d, a), os.path.join(media, b))
    face = S['face']
    sc = max(W / sw, H / sh) * S['zoom']          # un peu plus grand que l'écran : les shakes ne montrent pas le bord
    rx, ry = max(0, sw * sc / 2 - W / 2), max(0, sh * sc / 2 - H / 2)
    dx = max(-rx, min(rx, (sw / 2 - face[0]) * sc))
    dy = max(-ry, min(ry, 0.38 * H - H / 2 + (sh / 2 - face[1]) * sc))
    fx, fy = W / 2 + dx, H / 2 + dy
    piv = [round(min(0.8 * W, max(0.2 * W, fx + (face[0] - sw / 2) * sc)), 1),
           round(min(0.6 * H, max(0.2 * H, fy + (face[1] - sh / 2) * sc)), 1)]
    out = [dict(type='image', label=f'{name} SCENE FOND', src=fond_f, start=s, end=e,
                size=[round(sw * sc, 1), round(sh * sc, 1)], x=round(fx, 1), y=round(fy, 1), fit='none',
                pivot=piv, motion_blur=1.4, anim=[], fx=[], _source=source_f,
                note="image d'origine avec TOUTES les parties découpées repeintes (cutout.py, LaMa) : "
                     "quand une partie se plie on voit le décor repeint derrière, jamais un trou ni un fantôme")]
    rnd = random.Random(seed)
    inner = [b for b in beats if s + 0.1 < b < e - 0.25]
    for pi, (part, amp, parity) in enumerate(S['parts']):
        info = json.load(open(os.path.join(d, part + '_cutout.json')))
        P = info['perso']
        pf = pre + part + '_perso.png'
        if not os.path.exists(os.path.join(media, pf)):
            shutil.copy2(os.path.join(d, P['file']), os.path.join(media, pf))
        js = dict(info, source=source_f, original=source_f, fond=fond_f, part=True,
                  perso=dict(P, file=pf), focus=list(face))
        with open(os.path.join(media, pre + part + '_cutout.json'), 'w') as fh:
            json.dump(js, fh, indent=1)
        origin = info.get('bend_origin', 'bottom')
        fxl = []
        sgn = 1 if rnd.random() < 0.5 else -1
        for j, b in enumerate(inner):
            if parity == 'pair' and j % 2 == 1 or parity == 'impair' and j % 2 == 0:
                continue                                   # les deux jambes plient en alternance (la marche)
            if parity is None and (j + pi) % 2 == 1 and rnd.random() < 0.6:
                continue                                   # temps irréguliers, comme un vrai geste
            fxl.append({'p': 'bend', 'at': round(b, 4), 'angle': round(sgn * amp * rnd.uniform(0.7, 1.0), 1),
                        'dur': 0.22, 'back': 0.32, 'start': 0.0, 'origin': origin})
            sgn = -sgn
        out.append(dict(type='image', label=f'{name} SCENE PARTIE {part}', src=pf, start=s, end=e,
                        size=[round(P['w'] * sc, 1), round(P['h'] * sc, 1)],
                        x=round(fx + (P['x'] - sw / 2) * sc, 1), y=round(fy + (P['y'] - sh / 2) * sc, 1),
                        fit='none', pivot=piv, motion_blur=1.4, mirror_edges=False, anim=[], fx=fxl,
                        note=f"partie découpée ({part}) posée EXACTEMENT sur sa place, mêmes mouvements de caméra "
                             f"que le décor ; elle se PLIE (effet Bend, côté fixe = {origin}), elle ne tourne pas"))
    return out, piv


def build(src, layers_root, out, clips_dir='clips'):
    media = os.path.join(out, 'media')
    os.makedirs(media, exist_ok=True)
    bm_json = os.path.join(out, 'beats.json')
    old = os.path.join(os.path.dirname(os.path.normpath(out)), 'edit7', 'beats.json')
    if not os.path.exists(bm_json) and os.path.exists(old):
        shutil.copy2(old, bm_json)
    bm = beatmap(os.path.join(src, 'musique.mov'), bm_json)
    gb = bm['beats']
    i_drop = min(range(len(gb)), key=lambda i: abs(gb[i] - bm['drop']))
    a0 = gb[i_drop - PRE]
    beats = [round(b - a0, 4) for b in gb if b - a0 > -0.01]

    def T(x):
        i = int(math.floor(x))
        return round(beats[i] + (x - i) * (beats[i + 1] - beats[i]), 4)

    segs = []
    x = 0
    for kind, lst in (('clip', clips7.INTRO), ('image', [('K1', None, None, 8)]), ('clip', clips7.KIRA_CLIPS),
                      ('image', [('K2', None, None, 8)]), ('clip', clips7.END)):
        for key, *r in lst:
            segs.append((kind, key, x, x + r[2]))
            x += r[2]
    n_beats = x
    last = T(n_beats)
    dur = round(last + TAIL, 3)
    drop = T(PRE)
    period = beats[1] - beats[0]
    shaken = lambda xb: PHRASES[min(int(xb // 4), len(PHRASES) - 1)] == '#'  # noqa: E731

    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a0:.4f}', '-t', f'{dur:.4f}',
                    '-i', os.path.join(src, 'musique.mov'), '-vn', '-af',
                    f'afade=t=in:d=0.25,afade=t=out:st={dur - 0.3:.3f}:d=0.3', '-c:a', 'aac', '-b:a', '256k',
                    os.path.join(media, 'musique_edit7.m4a')], check=True)

    cdir = os.path.join(layers_root, 'edit7', clips_dir)
    cinfo = json.load(open(os.path.join(cdir, 'clips.json')))
    rnd = random.Random(SEED)
    L, fx, cam = [], [], []
    stub = dict(fps=FPS, width=W, height=H, duration=dur)
    shots = []                    # (seg index, [layers of the shot])
    tilt = 1

    for i, (kind, key, x0, x1) in enumerate(segs):
        s, e = T(x0), (T(x1) if i + 1 < len(segs) else dur)
        en = ENTER[key]
        nxt = ENTER[segs[i + 1][1]] if i + 1 < len(segs) else 'end'
        sb = [T(x0 + j) for j in range(int(x1 - x0))]
        sh_ = shaken(x0)
        shot = []
        # ------------------------------------------------ calques du plan
        if kind == 'clip':
            c = cinfo[key]
            fn = key + '.mp4'                         # plan principal : extrait qui commence pile sur la coupe
            shutil.copy2(os.path.join(cdir, fn), os.path.join(media, fn))
            main = dict(type='video', label=f'{i + 1:02d} {key}', src=fn, start=s, end=e, **{'in': 0.0},
                        motion_blur=1.4, anim=[], fx=[],
                        note=f"extrait de {c['src']} à {c['t']:.1f} s (recadrage automatique sur le visage)")
            if en == 'inset':
                # cadre de la transition inset : même calque que le skill, sur le fichier qui commence 0.47 s plus
                # tôt (le cadre montre la suite du plan, sans couper le clip dans AM)
                pre_fn = c['file'] if c['file'].endswith('_pre.mp4') else key + '_pre.mp4'
                shutil.copy2(os.path.join(cdir, pre_fn), os.path.join(media, pre_fn))
                ins = core.make_inset([main], s, W, H, 1.0 / FPS)
                ins['src'] = pre_fn
                ins['in'] = round(clips7.PREROLL - core.INSET_LEAD, 3)
                L.append(ins)
            if en == 'strip':
                main['transition_in'] = 'strip'
            shot = [main]
            L.append(main)
        else:
            shot, piv = scene_layers(key, s, e, beats, media, layers_root, SEED + i)
            L.extend(shot)
        moves, sfx = [], []
        tilt = -tilt
        land = round(min(1.6, max(0.5, (e - s) * rnd.uniform(0.6, 0.85))), 2)
        # ------------------------------------------------ entrée
        if en == 'fade':
            moves.append({'p': 'fade_in', 'at': s + 0.01, 'dur': 0.3})
        elif en == 'drop':
            moves.append({'p': 'zoom_settle', 'at': s, 'amount': 1.62, 'deg': round(tilt * 7, 1), 'dur': 1.3})
        elif en == 'zoom' or (en == 'dry' and rnd.random() < 0.45):
            moves.append({'p': 'zoom_settle', 'at': s, 'amount': round(1.0 + rnd.uniform(0.45, 0.85), 2),
                          'deg': round(tilt * rnd.uniform(5, 7), 1), 'dur': land})
        elif en in WHIP:
            frm, _, ang = WHIP[en]
            moves.append({'p': 'slide_in', 'at': s, 'frm': frm, 'dur': 0.16})
            sfx.append({'p': 'dblur', 'at': s, 'dur': 0.16, 'strength': 0.18, 'angle': ang})
        elif en == 'spin':
            moves.append({'p': 'zoom_settle', 'at': s, 'amount': 1.45, 'deg': round(tilt * 45, 1),
                          'dur': min(0.7, land)})
        elif en == 'glitch':
            amt, dd = (1.5, 1.4) if kind == 'image' else (1.3, 0.35)
            moves.append({'p': 'zoom_settle', 'at': s, 'amount': amt, 'deg': round(tilt * (10 if kind == 'image' else 0), 1),
                          'dur': dd})
        elif en == 'strip':
            sfx.append({'p': 'dblur', 'at': s, 'dur': core.STRIP_DUR, 'strength': 0.14, 'angle': 0})
        landed = any(m['p'] == 'zoom_settle' for m in moves)
        # ------------------------------------------------ dans le plan
        exit_t = e - (0.45 if nxt == 'zoom' else 0.15)
        first = 2 if landed else 1
        if key == 'K1':
            # petite montée d'élan puis plongée vers les jambes (lent - TRÈS rapide - lent), puis remontée douce
            dy = -round(shot[0]['y'] + shot[0]['size'][1] / 2 - H - 10, 1)
            moves.append({'p': 'keys', 'prop': 'pos', 'keys': [
                [s, [0, 0]], [T(x0 + 2.6), [0, 34], 'inout'], [T(x0 + 4.0), [0, dy], 'velocity'],
                [round(e, 3), [0, round(dy + 40, 1)], 'inout']]})
            moves.append({'p': 'zoom_steps', 'beats': [T(x0 + k) for k in (4, 5, 6, 7)], 'step': 0.06, 'deg': 1})
        elif key == 'K2':
            # mesure secouée : zoom en paliers sur Kira ; mesure calme : on traverse lentement la scène
            # (Killer Queen -> Kira) en se balançant, la scène respire
            moves.append({'p': 'zoom_steps', 'beats': [T(x0 + k) for k in (2, 3)], 'step': 0.07, 'deg': 1.5})
            moves.append({'p': 'keys', 'prop': 'pos', 'keys': [[s, [60, 0]], [T(x0 + 4), [10, 0], 'inout'],
                                                              [round(e, 3), [-60, -20], 'inout']]})
            moves.append({'p': 'rock', 'start': T(x0 + 4), 'end': round(e - 0.15, 3),
                          'beats': [T(x0 + k) for k in (4, 6)], 'deg': 3, 'zoom': 0.07, 'seed': SEED + i})
        elif sh_:
            rec = rnd.choice(['steps', 'push', 'rock']) if len(sb) >= 3 else rnd.choice(['push', 'none'])
            if len(sb) > first and rec == 'push':
                moves.append({'p': 'push', 'at': sb[first], 'amount': round(1.0 + rnd.uniform(0.12, 0.2), 3),
                              'deg': round(rnd.choice([-1, 1]) * rnd.uniform(0, 5), 1)})
            elif not landed and rec == 'push' and en not in WHIP and en != 'inset':
                moves.append({'p': 'push', 'at': s + 0.02, 'amount': round(1.0 + rnd.uniform(0.08, 0.12), 3),
                              'dur': round(max(0.25, e - s - 0.12), 2), 'ease': 'out'})
        else:
            rec = rnd.choice(['slow_push', 'drift']) if not landed else 'drift'
            if key == 'f04_bakugo_feu':
                rec = 'slow_rock'
            if rec == 'slow_push':
                moves.append({'p': 'push', 'at': s + 0.05, 'amount': round(1.0 + rnd.uniform(0.08, 0.14), 3),
                              'dur': round(max(0.4, e - s - 0.3), 2), 'ease': 'inout'})
            elif rec == 'slow_rock' and exit_t - s > 0.6:
                moves.append({'p': 'rock', 'start': round(s + land, 3), 'end': round(e - 0.05, 3), 'beats': sb[2::2],
                              'deg': 4, 'zoom': 0.05, 'seed': SEED + i})
            else:
                moves.append({'p': 'drift', 'start': s, 'end': e, 'dx': rnd.choice([-1, 1]) * 14,
                              'dy': rnd.choice([-1, 1]) * 18})
        # ------------------------------------------------ sortie
        if nxt == 'zoom' or (nxt == 'drop'):
            moves.append({'p': 'zoom_transition_out', 'at': e, 'amount': round(1.0 + rnd.uniform(0.5, 0.7), 2),
                          'dur': 0.4 if e - s > 0.6 else 0.26})
        elif nxt in WHIP:
            moves.append({'p': 'slide_out', 'at': e, 'to': WHIP[nxt][1], 'dur': 0.14})
        elif nxt == 'spin':
            moves.append({'p': 'spin_out', 'at': e, 'deg': 60, 'amount': 1.3, 'dur': 0.16})
        elif nxt == 'glitch':
            fx.append({'p': 'glitch', 'at': e, 'dur': 0.16, 'mag': 220})
            fx.append({'p': 'rgb', 'at': e, 'dur': 0.2, 'strength': 0.1})
        if nxt == 'end':
            moves.append({'p': 'tv_off', 'at': dur, 'dur': TAIL - 0.02})
        for lay in shot:            # mêmes mouvements sur tous les calques du plan (décor + parties collés)
            lay['anim'].extend(json.loads(json.dumps(moves)))
            if sfx:
                lay['fx'] = json.loads(json.dumps(sfx)) + lay['fx']
        shots.append((i, shot))
        # ------------------------------------------------ ambiance des scènes (au-dessus des parties)
        if kind == 'image':
            K1 = key == 'K1'
            pf, gf = ('K1_braises.png', 'K1_lueur.png') if K1 else ('K2_bulles.png', 'K2_lueur.png')
            if not os.path.exists(os.path.join(media, pf)):
                particles(os.path.join(media, pf), 'braises' if K1 else 'bulles', 11 if K1 else 12)
                glow_png(os.path.join(media, gf), (255, 120, 30) if K1 else (255, 120, 230),
                         (900, 650) if K1 else (250, 300))
            r2 = random.Random(70 + i)
            flick = [[round(s + k * 0.1, 3), round(r2.uniform(0.35, 0.75) if K1 else r2.uniform(0.25, 0.45), 2), 'inout']
                     for k in range(int((e - s) / 0.1) + 1)]
            L.append(dict(type='image', label=f'{key} lueur', src=gf, start=s, end=e, fit='none', size=[W, H],
                          blend='screen', mirror_edges=False, motion_blur=None, no_camera=True,
                          anim=[{'p': 'keys', 'prop': 'opacity', 'keys': flick}],
                          note='lumière des flammes qui vacille (calque en Écran)' if K1
                          else 'lueur rose qui respire (calque en Écran)'))
            for j, vy in enumerate((-1150, -760) if K1 else (-520, -330)):
                L.append(dict(type='image', label=f'{key} particules {j + 1}', src=pf, start=s, end=e, fit='none',
                              size=[1080, 2160], x=540 + (0 if j == 0 else 270), y=1080 + 300 * j,
                              scale=1.0 if j == 0 else 0.7, opacity=0.95 if j == 0 else 0.7, mirror_edges=True,
                              motion_blur=1.2, **({'blend': 'screen'} if K1 else {}),
                              anim=[{'p': 'drift', 'start': s, 'end': e, 'dx': 60 if j == 0 else -40, 'dy': vy}],
                              note=('braises' if K1 else 'bulles') + ' qui montent (Tile miroir : boucle)'))

    # ---------------------------------------------------------------- shakes (plan["camera"]) : valeurs du skill
    cuts = [T(sg[2]) for sg in segs]
    rs = random.Random(SEED + 100)
    prof = auto_plan.load_profile(None, period)
    # force des refs (profil du skill) ; review_edit : à-coups x1.3, rotation des à-coups x0.6
    jk, rk = prof.get('amp_scale', 1.0) * 1.3, prof.get('rot_scale', 1.0) * 0.6
    for xb in range(n_beats):
        b = T(xb)
        on_cut = any(abs(b - c) < 0.02 for c in cuts[1:])
        if xb == PRE:                                    # drop : le plus fort
            cam.append({'p': 'burst', 'at': b, 'amp': round(110 * jk), 'rot': round(3.4 * rk, 1), 'dur': 0.2})
        elif shaken(xb):
            if on_cut:
                cam.append({'p': 'burst', 'at': b, 'amp': round(rs.uniform(85, 110) * jk), 'rot': round(rs.uniform(2.4, 3.4) * rk, 1),
                            'dur': 0.2})
            else:
                strong = xb % 4 == 0 or (xb % 4 == 2 and rs.random() < 0.5)
                amp = rs.uniform(75, 95) if strong else rs.uniform(55, 70)
                cam.append({'p': 'hit', 'at': b, 'amp': round(amp * jk), 'rot': round((1.5 if strong else 1.0) * rk, 1),
                            'dur': 0.17 if strong else 0.13, 'zoom': 1.0})
        elif on_cut and rs.random() < 0.5:
            cam.append({'p': 'hit', 'at': b, 'amp': round(45 * jk), 'rot': round(2 * rk, 1), 'dur': 0.13, 'zoom': 1.0})
    cam.append({'p': 'hit', 'at': last, 'amp': round(90 * jk), 'rot': round(1.5 * rk, 1), 'dur': 0.17, 'zoom': 1.0})
    # flashs : seulement sur les coupes des passages secoués
    for xb, c in zip([sg[2] for sg in segs[1:]], cuts[1:]):
        if shaken(xb) and xb != PRE:
            fx.append({'p': 'flash', 'at': c, 'dur': 0.1, 'strength': 0.35})
    # drop + fin
    fx += [{'p': 'rgb', 'at': round(drop - 0.12, 3), 'dur': 0.12, 'strength': 0.08},
           {'p': 'flash', 'at': drop, 'dur': 0.2, 'strength': 1.0},
           {'p': 'rgb', 'at': drop, 'dur': 0.2, 'strength': 0.12},
           {'p': 'zoomblur', 'at': drop, 'dur': 0.2, 'strength': 0.06},
           {'p': 'flash', 'at': last, 'dur': 0.1, 'strength': 1.2}]
    grade = auto_plan.load_profile(None, period).get('grade', 'punchy')
    if isinstance(grade, list):
        for g in grade:              # sources très saturées (rouge, orange, rose) : saturation baissée
            if g.get('effect') == 'saturation':
                g['saturation'] = -0.36
    plan = dict(title='Edit 7 Kira Killer Queen v4', slug='edit7_kira_v4', fps=FPS, width=W, height=H, duration=dur,
                audio='musique_edit7.m4a', audio_start=round(a0, 4), bpm=bm['bpm'], drop=drop, beats=beats,
                downbeats=[round(b - a0, 4) for b in bm['downbeats'] if b - a0 > -0.01],
                bookmarks=[b for b in beats if b <= dur], grade=grade, layers=L, camera=cam, fx=fx,
                _phrases=PHRASES)
    path = os.path.join(media, 'plan.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=1)
    errs, warns = core.lint_plan(core.expand_plan(plan), media)
    for w_ in warns:
        print('  ⚠', w_)
    for e_ in errs:
        print('  ✗', e_)
    tr = {}
    for v in ENTER.values():
        tr[v] = tr.get(v, 0) + 1
    print(f'plan -> {path} | {dur:.2f} s, drop {drop:.3f} s, {len(L)} calques, {len(cam)} shakes, {len(fx)} FX, '
          f'transitions {tr} | lint : {len(errs)} erreur(s), {len(warns)} avertissement(s)')
    if errs:
        raise SystemExit('plan refusé par lint_plan')
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--layers', required=True, help='dossier assets/layers (contient edit7/ et edit7_v3/)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--preview-only', action='store_true')
    ap.add_argument('--from', dest='t_from', type=float)
    ap.add_argument('--to', dest='t_to', type=float)
    ap.add_argument('--sheet')
    ap.add_argument('--fast', action='store_true', help='brouillon basse définition (le skill : pleine def par défaut)')
    ap.add_argument('--uhd', action='store_true', help='rendu final 4K (2160 x 2160) avec les extraits 4K')
    a = ap.parse_args()
    plan = build(a.src, a.layers, a.out, 'clips_uhd' if a.uhd else 'clips')
    media = os.path.dirname(plan)
    pv = os.path.join(SKILL, 'scripts', 'preview_plan.py')
    if a.preview_only:
        cmd = [sys.executable, pv, plan, '--media-dir', media, '--out', os.path.join(a.out, 'preview.mp4'),
               '--no-frame'] + (['--fast'] if a.fast else [])
        if a.t_from is not None:
            cmd += ['--from', str(a.t_from), '--to', str(a.t_to)]
        if a.sheet:
            cmd += ['--frames-sheet', a.sheet]
        subprocess.run(cmd, check=True)
        return
    res = ['--scale', '2', '--crf', '15'] if a.uhd else ['--final']
    subprocess.run([sys.executable, pv, plan, '--media-dir', media, '--no-frame'] + res +
                   ['--out', os.path.join(a.out, 'edit7.mp4')], check=True)
    subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'build_am_xml.py'), plan,
                    '--out', a.out, '--media-dir', media, '--zip', '--with-audio'], check=True)


if __name__ == '__main__':
    main()
