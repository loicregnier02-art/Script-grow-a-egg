#!/usr/bin/env python3
"""Edit 7 v4 : découpe précise des parties des deux images (Kira / Killer Queen).

Chaque partie = un contour tracé à la main (coordonnées de l'image d'origine) qui sert de limite
dure, affiné par partcut.cut (GrabCut dans une bande + retrait des couleurs du fond sur les bords).
Ensuite :
  1. les masques deviennent exclusifs (la partie de devant garde les pixels communs) ;
  2. chaque partie est exportée en PNG détouré (<partie>_perso.png) + <partie>_cutout.json ;
  3. le fond est repeint (LaMa) sous toutes les parties -> fond.png, sans fantôme du perso.

Usage :
  python3 edit7_parts_v4.py --layers ../assets/layers [--recut] [--only K1|K2]
Sans --recut, un masque déjà présent (<partie>_mask.png) est réutilisé.
"""
import argparse
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import partcut  # noqa: E402

SKILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '.claude', 'skills',
                     'alight-motion-edit', 'scripts')
sys.path.insert(0, SKILL)


def P(s):
    return [tuple(map(float, q.split(','))) for q in s.split(';')] if s else []


def strip_edge(hard, bad, it=4):
    """Retire les pixels `bad` reliés au bord du masque (le fond qui déborde), jamais ceux de l'intérieur."""
    hard = hard.copy()
    for _ in range(it):
        cand = hard & bad
        n, lab, st, _ = cv2.connectedComponentsWithStats(cand.astype(np.uint8), 8)
        edge = cv2.dilate((~hard).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        t = np.unique(lab[edge & cand])
        rm = np.isin(lab, t[t > 0])
        if not rm.any():
            break
        hard &= ~rm
    return hard


def soft(hard):
    return np.clip(cv2.GaussianBlur(hard.astype(np.float32), (0, 0), 0.7) * 1.5 - 0.25, 0, 1)


def largest(hard, keep=1):
    n, lab, st, _ = cv2.connectedComponentsWithStats(hard.astype(np.uint8), 8)
    if n <= 1:
        return hard
    return np.isin(lab, np.argsort(-st[1:, 4])[:keep] + 1)


def forearm_k1(img):
    """Avant-bras gauche (image 1) : manche, poignet et main découpés séparément puis réunis."""
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    sleeve = P("533,1505;735,1720;700,1800;600,1940;515,2090;445,2200;405,2270;398,2365;352,2438;300,2470;"
               "250,2462;150,2440;140,2350;152,2257;205,2170;262,2065;316,1935;368,1815;448,1665;520,1520")
    m1 = partcut.cut(img, (0, 1480, 800, 1100), [], [], sleeve, band=10, keep=1,
                     bgcol=P("400,1500;650,2000;230,1800;400,1697;330,1780;380,1640;400,2420"), thr=18) > 0.5
    m1 = strip_edge(m1, (r > b + 8) & (r > 150))                     # rose du décor collé à la manche
    hand = P("118,2490;252,2512;252,2600;246,2650;226,2700;212,2740;214,2775;204,2810;194,2850;182,2890;"
             "172,2918;155,2922;145,2905;132,2935;112,2962;95,2968;80,2955;70,2925;52,2890;30,2855;12,2815;"
             "8,2790;22,2760;40,2730;58,2690;76,2640;92,2580;106,2530")
    mh = partcut.cut(img, (0, 2380, 300, 620), [], [], hand, grab=False,
                     bgcol=P("20,2610;230,2850;200,2940;130,2985;240,2700"), thr=16) > 0.5
    cuff = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(cuff, [np.array(P("118,2425;262,2440;268,2530;118,2525"), np.int32)], 1)
    cuff = strip_edge(cuff.astype(bool), (r > b + 8) & (g < 100))
    return soft(largest(m1 | mh | cuff))


def no_green_top(img, m, ytop=1700):
    """Main droite (image 2) : retire le col vert et les traits fins du col au-dessus de la main."""
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    m8 = (m * 255).astype(np.uint8)
    m8[(g > r + 35) & (g > b - 10)] = 0
    op = cv2.morphologyEx(m8, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    m8[:ytop] = op[:ytop]
    keep = largest(m8 > 127)
    return np.where(keep, m8, 0).astype(np.float32) / 255


# parties du fond vers l'avant : (nom, réglages partcut.cut, côté fixe du Bend, retouche)
SCENES = {
    'K1': dict(src='k1/k1_0.png', dir='v4k1', parts=[
        ('kq_tete', dict(crop=(300, 100, 420, 850), band=14, thr=20,
                         bgcol="300,300;420,120;650,230;300,600;760,450;250,450;600,150",
                         clip="456,148;530,163;585,208;625,262;652,282;674,330;670,420;662,500;662,560;676,640;"
                              "690,720;672,780;640,832;580,892;510,918;468,908;428,842;392,802;352,727;326,640;"
                              "326,540;336,470;366,380;396,300;428,218"), 'bottom', None),
        ('jambe_arriere', dict(crop=(1150, 2850, 1145, 1230), band=12, warm=True, thr=20,
                               bgcol="1200,3300;1700,3950;2150,3000;1500,3900",
                               clip="1197,2888;1950,2888;1935,2990;1960,3150;1995,3241;2109,3418;2200,3440;"
                                    "2295,3430;2295,4080;2006,4080;1932,4006;1815,3888;1712,3756;1624,3624;"
                                    "1535,3491;1447,3359;1359,3226;1256,3065;1200,2980"), 'top', None),
        ('jambe_avant', dict(crop=(0, 3300, 900, 780), grab=False, warm=True, thr=22,
                             bgcol="800,3900;650,4050;100,3500",
                             clip="860,3362;800,3421;743,3550;686,3693;600,3836;486,3950;432,4080;40,4080;"
                                  "86,3893;171,3721;271,3550;300,3452"), 'top', None),
        ('avant_bras_gauche', 'forearm_k1', 'top', None),
        ('bras_droit', dict(crop=(1500, 1100, 795, 620), band=14, warm=True, thr=22,
                            bgcol="1650,1150;1800,1200;1700,1700;2000,1700;2200,1300;1600,1600;1950,1250",
                            clip="1545,1150;1652,1196;1755,1296;1856,1386;1896,1404;1972,1380;2094,1364;"
                                 "2194,1364;2295,1362;2295,1525;2217,1535;2141,1557;2075,1602;2019,1636;"
                                 "1939,1647;1850,1658;1800,1642;1745,1592;1668,1536;1578,1480;1535,1440"),
         'left', None),
        ('tete', dict(crop=(600, 40, 800, 640), band=14, thr=16,
                      bgcol="700,100;1330,120;1380,330;1100,40;820,160;1300,260;1350,200",
                      clip="800,200;850,125;910,92;980,72;1060,78;1130,88;1200,102;1262,92;1300,150;1345,205;"
                           "1312,240;1362,290;1302,330;1342,380;1272,420;1232,470;1182,500;1125,515;1115,570;"
                           "1062,592;980,604;900,628;820,642;738,612;688,572;668,520;678,470;698,420;708,380;"
                           "728,340;758,290;790,240"), 'bottom', None),
    ]),
    'K2': dict(src='k2/k2_0.png', dir='v4k2', parts=[
        ('kq_tete', dict(crop=(300, 0, 1100, 1480), band=12, thr=18, bgcol="800,100;1400,400;300,150;750,1300",
                         clip="452,45;520,60;595,170;625,232;734,222;895,214;1073,230;1150,180;1266,20;1300,240;"
                              "1352,480;1372,710;1356,905;1325,1050;1260,1230;1160,1395;1040,1460;900,1460;"
                              "895,1339;895,1226;887,1140;820,1060;700,1022;573,1005;444,975;427,960;355,903;"
                              "328,806;320,565;352,323;440,60"), 'bottom', None),
        ('tete_kira', dict(crop=(1300, 150, 1000, 1420), grab=False, thr=18,
                           bgcol="1300,300;2300,600;2290,1000;2150,1300;2150,330;2120,300;2170,400",
                           clip="1815,210;1980,218;2115,350;2190,470;2232,680;2238,890;2230,960;2215,1060;"
                                "2140,1125;2085,1180;2020,1300;1950,1435;1866,1502;1766,1518;1680,1452;1566,1335;"
                                "1500,1190;1405,1062;1352,960;1352,890;1385,765;1368,634;1400,465;1485,350;"
                                "1617,266;1730,218"), 'bottom', None),
        ('kq_main_gauche', dict(crop=(0, 940, 1000, 800), band=12, redge=140, rblob=True, opening=9, thr=18,
                                bgcol="1000,1200;800,1567;60,1050",
                                clip="267,1005;383,955;550,988;700,1020;840,1070;895,1145;880,1215;940,1315;"
                                     "930,1405;875,1460;750,1480;730,1610;712,1690;633,1712;500,1695;417,1712;"
                                     "300,1640;150,1560;40,1490;40,1150;160,1090"), 'left', None),
        ('kq_main_droite', dict(crop=(1400, 1540, 700, 720), band=10, redge=140, opening=7, thr=20,
                                bgcol="1450,1900;1420,1800;1600,2200;1540,1590",
                                clip="1463,1600;1592,1568;1753,1585;1890,1605;2045,1645;2052,1806;2044,1984;"
                                     "2062,2190;1963,2222;1882,2190;1802,2125;1705,2093;1620,2060;1580,1984;"
                                     "1596,1919;1650,1866;1730,1858;1640,1848;1564,1823;1470,1795;1437,1726;"
                                     "1437,1645"), 'right', 'no_green_top'),
    ]),
}


def make_mask(img, spec, post):
    if spec == 'forearm_k1':
        m = forearm_k1(img)
    else:
        kw = dict(spec)
        crop, clip, bg = kw.pop('crop'), P(kw.pop('clip')), P(kw.pop('bgcol', ''))
        m = partcut.cut(img, crop, [], [], clip, bgcol=bg, **kw)
    if post == 'no_green_top':
        m = no_green_top(img, m)
    return m


def inpaint(img, hole):
    import cutout
    out = cutout.lama_inpaint(img, hole)
    if out is None:
        print('LaMa indisponible : repli sur cv2.inpaint (Telea)')
        out = cv2.inpaint(img, hole, 9, cv2.INPAINT_TELEA)
    return out


def run_scene(name, root, recut):
    S = SCENES[name]
    d = os.path.join(root, 'edit7_v3', S['dir'])
    os.makedirs(d, exist_ok=True)
    src = os.path.join(root, 'edit7_v3', S['src'])
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    H, W = img.shape[:2]
    base = os.path.basename(src)
    shutil.copy2(src, os.path.join(d, base))
    masks = []
    for part, spec, origin, post in S['parts']:
        mp = os.path.join(d, part + '_mask.png')
        if recut or not os.path.exists(mp):
            m = make_mask(img, spec, post)
            cv2.imwrite(mp, (m * 255).astype(np.uint8))
            partcut.check(img, m, os.path.join(d, part + '_check.png'))
        masks.append(cv2.imread(mp, 0).astype(np.float32) / 255)
    # exclusifs : chaque partie perd ce que couvrent les parties placées devant elle
    excl = []
    for i, m in enumerate(masks):
        front = np.zeros_like(m)
        for f in masks[i + 1:]:
            front = np.maximum(front, f)
        excl.append(m * (1 - front))
    # fond : chaque trou (partie + 7 px pour effacer le trait noir) repeint, de l'avant vers l'arrière
    # passe 1 : toutes les parties d'un coup (le contexte n'est que du vrai décor, jamais une autre partie) ;
    # passe 2 : chaque partie seule, plus de résolution, sur un contexte déjà nettoyé
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    holes = [cv2.dilate((m > 0.3).astype(np.uint8) * 255, k) for m in masks]
    fond = inpaint(img, np.maximum.reduce(holes))
    for hole in reversed(holes):
        fond = inpaint(fond, hole)
    cv2.imwrite(os.path.join(d, 'fond.png'), fond)
    for (part, spec, origin, post), m in zip(S['parts'], excl):
        hard = m > 0.5
        ys, xs = np.nonzero(hard)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        rgba = np.dstack([img[y0:y1, x0:x1], (m[y0:y1, x0:x1] * 255).astype(np.uint8)])
        cv2.imwrite(os.path.join(d, part + '_perso.png'), rgba)
        info = dict(source=base, original=base, method='partcut : contour tracé + GrabCut + nettoyage couleur',
                    size=[W, H], perso=dict(file=part + '_perso.png', x=(x0 + x1) / 2, y=(y0 + y1) / 2,
                                            w=int(x1 - x0), h=int(y1 - y0)),
                    fond='fond.png', repaint='lama', part=True, bend_origin=origin,
                    coverage=round(float(hard.mean()), 4))
        with open(os.path.join(d, part + '_cutout.json'), 'w') as fh:
            json.dump(info, fh, indent=1)
        print(f'{name} {part:18s} {int(hard.sum()):7d} px  boîte {x1 - x0}x{y1 - y0}  Bend fixé : {origin}')
    # planche de contrôle : fond repeint | parties seules sur damier | recomposition
    comp = fond.astype(np.float32)
    chk = np.where(((np.mgrid[0:H, 0:W].sum(0) // 48) % 2)[..., None] == 0, 200, 120).astype(np.float32)
    parts_only = np.repeat(chk, 3, 2)
    for m in excl:
        a = m[..., None]
        comp = img * a + comp * (1 - a)
        parts_only = img * a + parts_only * (1 - a)
    sheet = np.hstack([fond, parts_only.astype(np.uint8), comp.astype(np.uint8)])
    s = 2400 / sheet.shape[1]
    cv2.imwrite(os.path.join(d, 'planche.png'), cv2.resize(sheet, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--layers', required=True, help='dossier assets/layers (contient edit7_v3/k1 et k2)')
    ap.add_argument('--recut', action='store_true', help='refaire les masques même s\'ils existent')
    ap.add_argument('--only', choices=list(SCENES))
    a = ap.parse_args()
    for name in SCENES:
        if not a.only or a.only == name:
            run_scene(name, a.layers, a.recut)


if __name__ == '__main__':
    main()
