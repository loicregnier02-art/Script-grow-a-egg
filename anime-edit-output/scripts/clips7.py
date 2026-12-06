#!/usr/bin/env python3
"""Edit 7 : extraits vidéo choisis à l'œil (planches 1-2 i/s), recadrés en carré sur le visage /
l'action, agrandis par Real-ESRGAN anime (sources 640x266 et 640x360 -> 1080x1080 nets).

CLIPS[k] = (clé, vidéo, début dans la source (s), nb de temps, centre x du carré en px source)
Les durées sont en temps de la musique (130 BPM) ; on extrait 0,12 s de plus pour les transitions.

Usage : python3 clips7.py --src ../assets/source/edit7 --models MODELS --out ../assets/layers/edit7/clips
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import superres  # noqa: E402

FPS, S = 30, 1080
B = 60 / 130.0
CSM, MHA, KIRA = 'v_csm.mp4', 'v_mha.mp4', 'v_kira.mov'

# intro (12 temps avant le drop) : Chainsaw Man et Boku no Hero en alternance, une coupe par temps
# (le contrôle qualité du skill refuse les coupes entre deux temps et les têtes coupées par la source)
INTRO = [
    ('i01_reze_cafe', CSM, 147.0, 2, 300),
    ('i02_bakugo_poing', MHA, 44.0, 1, 290),
    ('i03_reze_sourire_rouge', CSM, 54.5, 1, 250),
    ('i04_bakugo_cri', MHA, 12.6, 1, 330),
    ('i05_reze_denji_fete', CSM, 72.4, 1, 300),
    ('i06_bakugo_oeil', MHA, 33.5, 1, 260),
    ('i07_reze_oeil_vert', CSM, 113.5, 1, 230),
    ('i08_vilain_bulles', MHA, 8.6, 1, 350),
    ('i09_reze_bleu', CSM, 75.5, 1, 290),
    ('i10_reze_rouge', CSM, 47.8, 1, 260),
    ('i13_bakugo_feu', MHA, 15.8, 1, 300),
]
# milieu (12 temps après l'image 1) : la version étalonnée (CC, 2e moitié) de la vidéo Kira
KIRA_CLIPS = [
    ('k01_aura_crane', KIRA, 69.2, 2, 330),
    ('k02_kira_killer_queen', KIRA, 73.3, 2, 380),
    ('k03_oeil', KIRA, 57.0, 1, 380),
    ('k04_sourire', KIRA, 64.0, 1, 360),
    ('k05_coup_de_poing', KIRA, 78.0, 2, 300),
    ('k06_killer_queen_rouge', KIRA, 92.0, 2, 220),
    ('k07_bites_the_dust', KIRA, 95.6, 2, 270),
]
# fin (8 temps) : Boku no Hero, les 4 derniers temps plus calmes
END = [
    ('f01_explosion_poing', MHA, 22.5, 2, 320),
    ('f02_bakugo_lumiere', MHA, 74.4, 1, 300),
    ('f03_explosion', MHA, 78.5, 1, 320),
    ('f04_bakugo_feu', MHA, 86.2, 4, 220),
]
ALL = INTRO + KIRA_CLIPS + END

# transition « carte » (comme la référence) : le plan suivant arrive en petite carte 16:9 qui monte,
# grandit puis remplit l'écran. Il faut 0,42 s d'images AVANT le début du plan : <clé>_carte.mp4.
# valeur = centre vertical de la bande 16:9 dans le carré (0 = haut, 1 = bas)
CARDS = {'i05_reze_denji_fete': 0.42, 'i09_reze_bleu': 0.45, 'k02_kira_killer_queen': 0.40,
         'k06_killer_queen_rouge': 0.45, 'f04_bakugo_feu': 0.45}
CARD_LEAD = 0.42

# transition « inset » du skill v6 : le calque cadre montre le plan suivant à partir de `in` - 0,4 s.
# Ces extraits commencent donc 14 images (0,467 s) AVANT le début du plan ; le plan utilise in = PREROLL.
PREROLL = 14 / 30
INSET_KEYS = {'i02_bakugo_poing', 'k01_aura_crane', 'k06_killer_queen_rouge', 'f01_explosion_poing'}


def read_frames(path, t0, dur, cx):
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                         '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.split(',')
    w, h = int(pr[0]), int(pr[1])
    side = h
    x0 = int(np.clip(round(cx - side / 2), 0, w - side))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-t', f'{dur:.3f}', '-i', path, '-vf',
                          f'fps={FPS},crop={side}:{side}:{x0}:0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    n = len(raw) // (side * side * 3)
    return np.frombuffer(raw[:n * side * side * 3], np.uint8).reshape(n, side, side, 3)


def encode(frames, dst):
    h, w = frames[0].shape[:2]
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow',
                            '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
    for f in frames:
        enc.stdin.write(f.tobytes())
    enc.stdin.close()
    enc.wait()


def upscale(fr, a, model):
    if a.fast:
        return [cv2.resize(f, (S, S), interpolation=cv2.INTER_LANCZOS4) for f in fr]
    if S > 1080:
        # 4K : IA x4 sur la source native (360 px -> 1440), puis Lanczos jusqu'à 2160 + netteté légère
        out = []
        for f in fr:
            u = cv2.resize(superres.esrgan4(f, model, tile=max(f.shape[:2])), (S, S), interpolation=cv2.INTER_LANCZOS4)
            bl = cv2.GaussianBlur(u, (0, 0), 1.2)
            out.append(cv2.addWeighted(u, 1.35, bl, -0.35, 0))
        return out
    # 360 px -> 270 px avant l'IA (x4 = 1080 direct) : 45 % de calcul en moins, même rendu à 1080
    small = [cv2.resize(f, (270, 270), interpolation=cv2.INTER_AREA) if f.shape[0] > 280 else f for f in fr]
    return [cv2.resize(superres.esrgan4(f, model, tile=max(f.shape[:2])), (S, S), interpolation=cv2.INTER_AREA)
            for f in small]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--models', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='')
    ap.add_argument('--fast', action='store_true', help='Lanczos + netteté (brouillon rapide), sans IA')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--uhd', action='store_true', help='4K : 2160 x 2160 (IA sur la source native, puis x1,5)')
    a = ap.parse_args()
    global S
    if a.uhd:
        S = 2160
    os.makedirs(a.out, exist_ok=True)
    model = os.path.join(a.models, 'realesrgan_anime6b.onnx')
    info = {}
    for key, vid, t0, nb, cx in ALL:
        pre = PREROLL if key in INSET_KEYS else 0.0
        dur = nb * B + 0.12 + pre
        name = key + ('_pre' if pre else '') + '.mp4'
        dst = os.path.join(a.out, name)
        info[key] = dict(src=vid, t=t0, beats=nb, cx=cx, dur=round(dur, 3), file=name, **{'in': round(pre, 4)})
        if (a.only and key not in a.only.split(',')) or (not a.only and not a.force and os.path.exists(dst)):
            continue
        fr = read_frames(os.path.join(a.src, vid), t0 - pre, dur, cx)
        out = upscale(fr, a, model)
        encode(out, dst)
        print(key, len(out), 'images', flush=True)
    for key, vid, t0, nb, cx in ALL:
        if key not in CARDS:
            continue
        dst = os.path.join(a.out, key + '_carte.mp4')
        info[key]['card'] = key + '_carte.mp4'
        info[key]['card_lead'] = CARD_LEAD
        if (a.only and key not in a.only.split(',')) or (not a.only and not a.force and os.path.exists(dst)):
            continue
        fr = read_frames(os.path.join(a.src, vid), max(0.0, t0 - CARD_LEAD), CARD_LEAD + 0.04, cx)
        out = upscale(fr, a, model)
        bh = int(round(S * 9 / 16)) // 2 * 2
        y0 = int(np.clip(round(CARDS[key] * S - bh / 2), 0, S - bh))
        encode([f[y0:y0 + bh] for f in out], dst)
        print(key, 'carte', len(out), 'images', flush=True)
    with open(os.path.join(a.out, 'clips.json'), 'w') as fh:
        json.dump(info, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
