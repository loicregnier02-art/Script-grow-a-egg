#!/usr/bin/env python3
"""Edit 7 v5 : persos ENTIERS (comme dans les edits de référence), mains gardées avec les bras.

Retour sur la v4 : « on voit le dessin derrière » quand une petite partie se plie, et les mains n'ont pas
besoin d'être séparées. Ici chaque calque est un perso entier (ou un gros bloc : tête + main, bras + main) :
  image 1 : Kira entier (tête, torse, manteau, deux bras avec les mains, deux jambes) ; tête de Killer Queen ;
  image 2 : Killer Queen (tête + main gauche) ; Kira (tête + veste + col) ; bras droit de KQ (main + poignet).
Pour chaque calque :
  - le masque = réunion des découpes précises de la v4 (contours tracés à la main) + le torse / la veste
    découpés de la même façon (partcut) ;
  - ce qu'un calque de devant cache est REPEINT dans le calque de derrière (LaMa) : quand le calque de devant
    se plie, on voit la suite du perso de derrière, jamais une copie du dessin (fantôme) ni un trou ;
  - le décor est repeint sous tous les calques par fenêtres de 1024 px le long du bord (net là où un
    mouvement le découvre), après un premier repeint global.
Usage : python3 edit7_parts_v5.py --layers ../assets/layers [--only K1|K2] [--recut]
Sorties : assets/layers/edit7_v3/v5k1|v5k2/ (fond.png, <calque>_perso.png, <calque>_cutout.json, planche.png)
"""
import argparse
import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '.claude', 'skills', 'alight-motion-edit', 'scripts'))
import partcut  # noqa: E402
from edit7_parts_v4 import P, strip_edge, largest, soft, make_mask, SCENES as V4  # noqa: E402

V4SPEC = {sc: {p[0]: p for p in V4[sc]['parts']} for sc in V4}

# ------------------------------------------------------------------ calques (du fond vers l'avant)
# src : ('v4', nom de partie v4) ou ('cut', réglages partcut) ; ext : polygone de ce que le calque occupe
# sous les calques de devant (repeint) ; bend : (côté fixe, début 0-1, angle max)
SCENES = {
    'K1': dict(src='k1/k1_0.png', dir='v5k1', layers=[
        dict(name='kq_tete', parts=[('v4', 'kq_tete')], bend=('bottom', 0.25, 9)),
        dict(name='kira', parts=[('v4', 'tete'), ('v4', 'bras_droit'), ('v4', 'avant_bras_gauche'),
                                 ('v4', 'jambe_avant'), ('v4', 'jambe_arriere'),
                                 ('cut', dict(crop=(280, 540, 2015, 2940), band=16, thr=20,
                                              bgcol="1700,1700;2200,2300;1600,1000;400,1000",
                                              clip="720,620;950,560;1144,600;1278,733;1367,844;1478,978;1544,1156;"
                                                   "1600,1300;1540,1450;1450,1560;1500,1680;1600,1740;1722,1789;"
                                                   "1833,1878;1855,2011;1922,2167;1967,2256;2010,2380;2100,2420;"
                                                   "2295,2400;2295,2560;2180,2620;2040,2700;1970,2880;1950,2950;"
                                                   "1300,2950;1200,2985;1000,3200;860,3362;700,3420;300,3452;"
                                                   "380,3330;480,3150;600,2960;680,2820;760,2700;850,2580;913,2474;"
                                                   "961,2410;1010,2232;994,2103;977,1926;865,1877;768,1910;735,1760;"
                                                   "533,1505;567,1422;611,1333;633,1044;655,933;711,733"))],
             post='no_katakana', bend=('bottom', 0.42, 9)),
    ]),
    'K2': dict(src='k2/k2_0.png', dir='v5k2', layers=[
        dict(name='kq', parts=[('v4', 'kq_tete'), ('v4', 'kq_main_gauche')], bend=('bottom', 0.38, 10)),
        dict(name='kira', parts=[('v4', 'tete_kira'),
                                 ('cut', dict(crop=(1100, 1100, 1300, 1300), band=14, thr=18,
                                              bgcol="1100,1700;1300,1700;1600,2300;2390,1150",
                                              clip="1180,1150;2167,1150;2267,1250;2400,1383;2400,2400;1950,2400;"
                                                   "1900,2000;1700,1750;1467,1617;1300,1600;1150,1567;1160,1395;"
                                                   "1260,1230"))],
             ext="1180,1150;2167,1150;2267,1250;2400,1383;2400,2400;1950,2400;1900,2000;1700,1750;1467,1617;"
                 "1300,1600;1150,1567;1160,1395;1260,1230",
             bend=('bottom', 0.45, 8)),
        dict(name='kq_bras_droit', parts=[('v4', 'kq_main_droite'),
                                          ('cut', dict(crop=(1800, 1600, 600, 800), band=10, thr=18,
                                                       bgcol="2250,1700;2350,2200;1700,2300;1800,2250",
                                                       clip="1990,1640;2050,1650;2120,1700;2175,1800;2185,1950;"
                                                            "2190,2100;2240,2200;2290,2300;2310,2400;1850,2400;"
                                                            "1880,2300;1940,2230;1990,2200;2030,2000;2000,1800"))],
             bend=('bottom', 0.0, 14)),
    ]),
}


def no_katakana(img, m):
    """Retire les bouts de katakana orange/rouge collés au bord du manteau (sur le torse découpé seulement :
    la peau des mains et du visage reste)."""
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    return soft(largest(strip_edge(m > 0.5, (r > b + 50) & (r > 140), 8)))


# ------------------------------------------------------------------ repeint LaMa par fenêtres
def _lama(sess, crop, hm):
    h, w = hm.shape
    im = cv2.resize(crop[:, :, ::-1], (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    mk = (cv2.resize(hm, (512, 512), interpolation=cv2.INTER_NEAREST) > 0).astype(np.float32)
    out = sess.run(None, {"image": im.transpose(2, 0, 1)[None], "mask": mk[None, None]})[0][0]
    out = np.clip(out.transpose(1, 2, 0), 0, 255).astype(np.uint8)[:, :, ::-1]
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_CUBIC)


def inpaint_tiled(img, hole, win=1024):
    """Repeint global (tout le trou d'un coup, contexte = vrai décor) puis, par fenêtres de `win` px qui
    touchent le bord du trou, un repeint 2x plus fin ; les fenêtres se fondent (poids en cloche)."""
    import cutout
    sess = cutout.lama_session()
    if sess is None:
        return cv2.inpaint(img, hole, 9, cv2.INPAINT_TELEA)
    base = cutout.lama_inpaint(img, hole)
    H, W = hole.shape
    hb = hole > 0
    acc = np.zeros((H, W, 3), np.float64)
    wsum = np.zeros((H, W), np.float64)
    win = min(win, H, W)
    step = win // 2
    ys = list(range(0, max(1, H - win) + 1, step)) + [H - win]
    xs = list(range(0, max(1, W - win) + 1, step)) + [W - win]
    bell = np.outer(np.hanning(win) + 0.05, np.hanning(win) + 0.05)
    for y0 in sorted(set(ys)):
        for x0 in sorted(set(xs)):
            hm = hb[y0:y0 + win, x0:x0 + win]
            f = hm.mean()
            if f < 0.003 or f > 0.85:
                continue
            res = _lama(sess, img[y0:y0 + win, x0:x0 + win], hm.astype(np.uint8) * 255)
            acc[y0:y0 + win, x0:x0 + win] += res * bell[..., None]
            wsum[y0:y0 + win, x0:x0 + win] += bell
    fine = np.where(wsum[..., None] > 0, acc / np.maximum(wsum, 1e-9)[..., None], base).astype(np.uint8)
    # poids fin -> global : là où peu de fenêtres ont vu du vrai contexte, on garde le repeint global
    a = np.clip(wsum / 0.3, 0, 1)[..., None]
    out = (fine * a + base * (1 - a)).astype(np.uint8)
    feather = cv2.GaussianBlur(hb.astype(np.float32), (0, 0), 2)[..., None]
    feather = np.maximum(feather, hb[..., None].astype(np.float32))
    return (out * feather + img * (1 - feather)).astype(np.uint8)


# ------------------------------------------------------------------ construction
def layer_mask(img, sc, L, d, recut):
    m = np.zeros(img.shape[:2], np.float32)
    for kind, spec in L['parts']:
        if kind == 'v4':
            f = os.path.join(d, '..', V4[sc]['dir'], spec + '_mask.png')
            if recut or not os.path.exists(f):
                _, s4, _, post = V4SPEC[sc][spec]
                mm = make_mask(img, s4, post)
                cv2.imwrite(f, (mm * 255).astype(np.uint8))
            mm = cv2.imread(f, 0).astype(np.float32) / 255
        else:
            f = os.path.join(d, L['name'] + '_cut_mask.png')
            if recut or not os.path.exists(f):
                kw = dict(spec)
                crop, clip, bg = kw.pop('crop'), P(kw.pop('clip')), P(kw.pop('bgcol', ''))
                mm = partcut.cut(img, crop, [], [], clip, bgcol=bg, **kw)
                cv2.imwrite(f, (mm * 255).astype(np.uint8))
            mm = cv2.imread(f, 0).astype(np.float32) / 255
            if L.get('post') == 'no_katakana':
                mm = no_katakana(img, mm)
        m = np.maximum(m, mm)
    return m


def run_scene(sc, root, recut):
    S = SCENES[sc]
    d = os.path.join(root, 'edit7_v3', S['dir'])
    os.makedirs(d, exist_ok=True)
    src = os.path.join(root, 'edit7_v3', S['src'])
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    H, W = img.shape[:2]
    base = os.path.basename(src)
    shutil.copy2(src, os.path.join(d, base))
    Ls = S['layers']
    masks = [layer_mask(img, sc, L, d, recut) for L in Ls]
    k7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))   # 15 px : tout le trait noir du contour part
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    out_layers = []
    for i, (L, m) in enumerate(zip(Ls, masks)):
        front = np.zeros_like(m)
        for f in masks[i + 1:]:
            front = np.maximum(front, f)
        rgb = img
        alpha = m * (1 - front)
        if L.get('ext'):
            # ce que le calque occupe sous ceux de devant : repeint DANS le calque (pas de fantôme, pas de trou)
            poly = np.zeros((H, W), np.uint8)
            cv2.fillPoly(poly, [np.array(P(L['ext']), np.int32)], 1)
            under = (front > 0.3) & (poly > 0)
            ext = np.maximum(m, under.astype(np.float32))
            hole = cv2.dilate(under.astype(np.uint8) * 255, k3) & (cv2.dilate((ext > 0.5).astype(np.uint8), k3) * 255)
            if hole.any():
                rgb = inpaint_tiled(img, hole)
            alpha = ext
        out_layers.append((L, rgb, alpha))
    hole = cv2.dilate(((np.maximum.reduce(masks)) > 0.3).astype(np.uint8) * 255, k7)
    fond = inpaint_tiled(img, hole)
    cv2.imwrite(os.path.join(d, 'fond.png'), fond)
    comp = fond.astype(np.float32)
    chk = np.where(((np.mgrid[0:H, 0:W].sum(0) // 48) % 2)[..., None] == 0, 200, 120).astype(np.float32)
    alone = np.repeat(chk, 3, 2)
    for L, rgb, alpha in out_layers:
        hard = alpha > 0.5
        ys, xs = np.nonzero(hard)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        rgba = np.dstack([rgb[y0:y1, x0:x1], (alpha[y0:y1, x0:x1] * 255).astype(np.uint8)])
        name = L['name']
        cv2.imwrite(os.path.join(d, name + '_perso.png'), rgba)
        origin, start, amp = L['bend']
        info = dict(source=base, original=base,
                    method='perso entier : découpes partcut réunies, caché repeint dans le calque (LaMa)',
                    size=[W, H], perso=dict(file=name + '_perso.png', x=(x0 + x1) / 2, y=(y0 + y1) / 2,
                                            w=int(x1 - x0), h=int(y1 - y0)),
                    fond='fond.png', repaint='lama par fenêtres', part=True, bend_origin=origin,
                    bend_start=start, bend_max=amp, coverage=round(float(hard.mean()), 4))
        with open(os.path.join(d, name + '_cutout.json'), 'w') as fh:
            json.dump(info, fh, indent=1)
        a = alpha[..., None]
        comp = rgb * a + comp * (1 - a)
        alone = rgb * a + alone * (1 - a)
        print(f'{sc} {name:14s} {int(hard.sum()):8d} px  boîte {x1 - x0}x{y1 - y0}  Bend {origin} début {start} ±{amp}°')
    sheet = np.hstack([fond, alone.astype(np.uint8), comp.astype(np.uint8)])
    s = 2400 / sheet.shape[1]
    cv2.imwrite(os.path.join(d, 'planche.png'), cv2.resize(sheet, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--layers', required=True)
    ap.add_argument('--recut', action='store_true')
    ap.add_argument('--only', choices=list(SCENES))
    a = ap.parse_args()
    for sc in SCENES:
        if not a.only or a.only == sc:
            run_scene(sc, a.layers, a.recut)


if __name__ == '__main__':
    main()
