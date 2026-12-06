#!/usr/bin/env python3
"""Edit 7 (Kira / Killer Queen) : découpe des 2 images en calques animés, même chaîne que roto6.

  K1 = img1.jpg : Kira de profil qui marche, Killer Queen derrière, explosions.
       Parties : tête de Killer Queen (derrière), tête de Kira, bras droit tendu, avant-bras
       gauche + main, les 2 jambes (sous une bande fixe à la hanche qui cache la coupe),
       onomatopées (masque couleur), corps fixe qui respire. Décor (flammes) repeint par LaMa.
       Le matte IA prend les flammes pour le perso : la silhouette est tracée à la main
       (contour aimanté sur l'encre, option `sil` de roto6).
  K2 = img2.jpg : Killer Queen + Kira, fond rose.
       Parties : tête de Killer Queen, ses 2 mains gantées, tête de Kira ; corps fixe.

Coordonnées en px de l'image d'origine. Animations sur 8 temps (130 BPM).
Usage : python3 roto7.py --src ../assets/source/edit7 --models MODELS --out ../assets/layers/edit7 [--only K1]
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit6_layers as E6  # noqa: E402
import roto6  # noqa: E402
from roto6 import B, SWING, bounce, kick, pulse, still  # noqa: E402
from rig import sin  # noqa: E402

BEATS8 = [k * B for k in range(8)]
DOWNS = [0, 4 * B]


def env(t, a=0.25):
    """Entrée douce (l'image arrive en zoom : pas de saut des parties à t=0)."""
    return min(1.0, max(0.0, t / a))


def walk_body(t):
    """Corps de Kira qui marche : petit rebond à chaque temps, respiration."""
    return dict(sy=1 + 0.006 * sin(t, 0.8) - 0.016 * bounce(t, n=8), sx=1 + 0.009 * bounce(t, n=8),
                dy=3.0 * bounce(t, 1.0, n=8, dec=0.11))


K1 = dict(
    file='img1.jpg', r=8, sr=2.4, hole_pad=9, near=26, sil_r=8, over_full=True, corps_under=4,
    sil=[
        # Kira entier (tête, dos, bras droit tendu, avant-bras + main, jambes jusqu'en bas)
        [(232, 165), (222, 140), (212, 118), (215, 95), (228, 72), (245, 58), (258, 38), (290, 26), (330, 22),
         (365, 35), (400, 58), (402, 80), (385, 105), (370, 128), (355, 142), (345, 170), (360, 200), (385, 240),
         (410, 280), (435, 305), (448, 318), (470, 330), (493, 362), (520, 388), (547, 410), (580, 405), (620, 400),
         (645, 372), (675, 365), (675, 445), (640, 455), (607, 470), (575, 478), (540, 482), (515, 468), (490, 445),
         (470, 435), (462, 470), (470, 510), (500, 545), (530, 570), (557, 600), (560, 650), (562, 700), (568, 745),
         (565, 800), (564, 860), (585, 900), (605, 940), (640, 975), (675, 990), (675, 1200), (513, 1200),
         (490, 1160), (468, 1117), (445, 1060), (423, 1008), (405, 960), (391, 918), (360, 920), (320, 925),
         (280, 930), (244, 940), (238, 980), (235, 1015), (218, 1050), (197, 1116), (170, 1160), (147, 1200),
         (0, 1200), (0, 1180), (13, 1158), (50, 1074), (101, 990), (139, 919), (176, 830), (205, 790),
         (215, 745), (218, 700), (215, 650), (205, 600), (180, 560), (155, 560), (143, 581), (125, 620),
         (109, 663), (98, 700), (90, 730), (85, 760), (80, 800), (70, 835), (45, 852), (18, 842), (3, 805),
         (0, 760), (12, 722), (37, 676), (48, 635), (66, 595), (82, 554), (100, 522), (123, 484), (146, 446),
         (157, 378), (176, 305), (195, 226), (214, 190)],
        # tête de Killer Queen (derrière Kira)
        [(108, 62), (128, 48), (150, 45), (175, 62), (200, 80), (212, 98), (210, 125), (203, 150), (196, 180),
         (186, 205), (178, 230), (172, 255), (160, 268), (140, 265), (120, 245), (108, 215), (100, 180),
         (98, 140), (100, 100)],
    ],
    corps=dict(pivot=(330, 860), anim=walk_body, role='corps de Kira (dos, veste, hanches) : rebond de marche'),
    parts=[
        dict(name='kq_tete', order=2, parent=None, pivot=(178, 262),
             role='tête de Killer Queen (le stand derrière) : se penche, flotte, menace sur les 1ers temps',
             poly=[(108, 62), (128, 48), (150, 45), (175, 62), (200, 80), (212, 98), (210, 125), (203, 150),
                   (196, 180), (186, 205), (178, 230), (172, 255), (160, 268), (140, 265), (120, 245), (108, 215),
                   (100, 180), (98, 140), (100, 100)],
             anim=lambda t: dict(rot=env(t) * (-4.0 * sin(t, 0.42, 0.3) + kick(t, DOWNS, -3.5, dec=0.3)),
                                 dx=env(t) * 5 * sin(t, 0.3), dy=env(t) * 7 * sin(t, 0.55, 1.2),
                                 sx=1 + 0.03 * bounce(t, 1.0, n=8, dec=0.15), sy=1 + 0.03 * bounce(t, 1.0, n=8, dec=0.15))),
        dict(name='jambe_gauche', order=3, parent='corps', pivot=(300, 850),
             role='jambe avant (bas gauche) : pas de marche',
             poly=[(176, 830), (240, 838), (300, 840), (360, 845), (392, 870), (391, 918), (360, 920), (320, 925),
                   (280, 930), (244, 940), (238, 980), (235, 1015), (218, 1050), (197, 1116), (170, 1160),
                   (147, 1200), (0, 1200), (0, 1180), (13, 1158), (50, 1074), (101, 990), (139, 919)],
             anim=lambda t: dict(rot=env(t) * 2.6 * sin(t, SWING, 0.0))),
        dict(name='jambe_droite', order=3, parent='corps', pivot=(475, 800),
             role='jambe arrière (bas droite) : pas de marche, en opposition',
             poly=[(395, 805), (450, 795), (520, 790), (566, 790), (564, 860), (585, 900), (605, 940), (640, 975),
                   (675, 990), (675, 1200), (513, 1200), (490, 1160), (468, 1117), (445, 1060), (423, 1008),
                   (405, 960), (391, 918), (392, 860)],
             anim=lambda t: dict(rot=env(t) * -2.4 * sin(t, SWING, 0.0))),
        dict(name='hanches', order=5, parent='corps', pivot=(330, 860), over=True,
             role='bande de la veste à la hanche (fixe, devant le haut des jambes)', anim=still,
             poly=[(176, 800), (260, 790), (340, 790), (420, 770), (500, 760), (566, 755), (566, 822),
                   (500, 828), (440, 835), (400, 850), (392, 878), (340, 872), (280, 868), (220, 866), (165, 860)]),
        dict(name='bras_droit', order=6, parent='corps', pivot=(452, 372),
             role='bras droit tendu vers l\'arrière : balancier de marche + à-coup sur les 1ers temps', smooth_under=True,
             poly=[(448, 318), (470, 330), (493, 362), (520, 388), (547, 410), (580, 405), (620, 400), (645, 372),
                   (675, 365), (675, 445), (640, 455), (607, 470), (575, 478), (540, 482), (515, 468), (490, 445),
                   (465, 428), (450, 415), (446, 380), (444, 345)],
             anim=lambda t: dict(rot=env(t) * (3.2 * sin(t, SWING, math.pi) + kick(t, DOWNS, 1.6)))),
        dict(name='epaule_droite', order=7, parent='corps', pivot=(452, 372), over=True,
             role='épaule droite (fixe, devant le haut du bras)', anim=still,
             poly=[(425, 300), (450, 312), (468, 330), (478, 352), (480, 385), (474, 420), (462, 438),
                   (440, 440), (428, 400), (425, 350)]),
        dict(name='avant_bras_gauche', order=6, parent='corps', pivot=(150, 470),
             role='avant-bras gauche + main (pend le long du corps) : balancier de marche',
             poly=[(128, 460), (165, 468), (190, 490), (175, 520), (155, 560), (143, 581), (125, 620), (109, 663),
                   (98, 700), (90, 730), (85, 760), (80, 800), (70, 835), (45, 852), (18, 842), (3, 805), (0, 760),
                   (12, 722), (37, 676), (48, 635), (66, 595), (82, 554), (100, 522), (115, 490)],
             anim=lambda t: dict(rot=env(t) * (4.0 * sin(t, SWING, 0.0) + kick(t, [B, 5 * B], -1.8)))),
        dict(name='coude_gauche', order=7, parent='corps', pivot=(150, 470), over=True,
             role='coude gauche (fixe, devant le haut de l\'avant-bras)', anim=still,
             poly=[(118, 445), (150, 440), (185, 452), (198, 478), (188, 500), (160, 492), (125, 486), (108, 470)]),
        dict(name='tete', order=8, parent='corps', pivot=(286, 182),
             role='tête de Kira (visage + cheveux) : hoche la tête sur chaque temps',
             poly=[(212, 118), (215, 95), (228, 72), (245, 58), (258, 38), (290, 26), (330, 22), (365, 35),
                   (400, 58), (402, 80), (385, 105), (370, 128), (355, 142), (338, 155), (325, 168), (300, 175),
                   (270, 178), (245, 172), (232, 160), (222, 140)],
             anim=lambda t: dict(rot=env(t) * (1.8 * sin(t, SWING, 0.6) + kick(t, BEATS8, -1.3)),
                                 dy=3 * bounce(t, 1.0, n=8, dec=0.10))),
        dict(sfx=True, name='sfx_do', order=9, parent=None, pivot=(225, 900), role='オ (pulse sur les temps)',
             box=dict(rect=(160, 812, 300, 992), hue=(8, 34), sat=110, val=120),
             anim=lambda t: dict(sx=1 + pulse(t, 0.13), sy=1 + pulse(t, 0.13), rot=4 * pulse(t, 1.0))),
        dict(sfx=True, name='sfx_ha', order=9, parent=None, pivot=(140, 830), role='ハ゛ (pulse sur les temps)',
             box=dict(rect=(70, 770, 215, 895), hue=(245, 14), sat=110, val=90),
             anim=lambda t: dict(sx=1 + pulse(t, 0.13), sy=1 + pulse(t, 0.13), rot=-4 * pulse(t, 1.0))),
        dict(sfx=True, name='sfx_a', order=9, parent=None, pivot=(615, 660), role='ア à droite (pulse)',
             box=dict(rect=(555, 540, 675, 770), hue=(245, 14), sat=110, val=90),
             anim=lambda t: dict(sx=1 + pulse(t, 0.12), sy=1 + pulse(t, 0.12), rot=3 * pulse(t, 1.0))),
    ])

K2 = dict(
    file='img2.jpg', r=9, sr=1.5, hole_pad=9, near=26, corps_under=4,
    corps=dict(pivot=(600, 1200), anim=lambda t: dict(sy=1 + 0.006 * sin(t, 0.7) - 0.01 * bounce(t, n=8),
                                                      sx=1 + 0.006 * bounce(t, n=8)),
               role='corps fixes (poitrine de Killer Queen, veste de Kira) : respirent'),
    parts=[
        dict(name='kq_tete', order=3, parent=None, pivot=(470, 760),
             role='tête de Killer Queen : penche lentement, regard qui fixe, à-coup sur les 1ers temps',
             poly=[(170, 110), (195, 40), (240, 30), (290, 90), (330, 110), (480, 110), (560, 60), (635, 15),
                   (665, 60), (665, 160), (655, 280), (640, 360), (620, 420), (590, 480), (560, 530), (545, 600),
                   (530, 670), (505, 725), (455, 745), (360, 700), (250, 620), (180, 520), (160, 420), (160, 300),
                   (165, 200)],
             anim=lambda t: dict(rot=env(t) * (1.8 * sin(t, 0.36, 0.0) + kick(t, DOWNS, 1.3, dec=0.3)),
                                 dy=env(t) * 6 * sin(t, 0.5, 1.0))),
        dict(name='kq_main_gauche', order=6, parent=None, pivot=(30, 980),
             role='main gauche de Killer Queen (devant son visage) : doigts qui se resserrent sur les temps',
             poly=[(0, 600), (60, 580), (120, 530), (180, 510), (240, 500), (300, 520), (360, 510), (420, 560),
                   (450, 620), (470, 660), (440, 700), (380, 720), (340, 760), (360, 800), (330, 850), (270, 900),
                   (250, 960), (220, 1000), (150, 1040), (60, 1060), (0, 1050)],
             anim=lambda t: dict(rot=env(t) * (-1.6 * sin(t, SWING, 0.4) + kick(t, BEATS8[1::2], -1.2)))),
        dict(name='tete_kira', order=5, parent='corps', pivot=(880, 760),
             role='tête de Kira : hoche sur les temps, se penche',
             poly=[(662, 440), (675, 420), (695, 400), (694, 330), (700, 269), (720, 192), (760, 160), (803, 134),
                   (860, 112), (918, 106), (970, 115), (1008, 134), (1040, 160), (1066, 192), (1085, 240),
                   (1095, 300), (1108, 380), (1110, 460), (1104, 510), (1085, 540), (1055, 560), (1035, 600),
                   (1010, 640), (975, 680), (940, 700), (905, 725), (870, 730), (840, 715), (815, 690), (790, 660),
                   (765, 620), (740, 580), (726, 550), (700, 540), (680, 515), (665, 480)],
             anim=lambda t: dict(rot=env(t) * (-1.6 * sin(t, SWING, 0.6) + kick(t, BEATS8, 1.1)),
                                 dy=3 * bounce(t, 1.0, n=8, dec=0.10))),
        dict(name='kq_main_droite', order=7, parent=None, pivot=(1120, 1120),
             role='main droite de Killer Queen (bracelet doré) : se referme sur les temps',
             poly=[(725, 830), (760, 800), (830, 790), (900, 790), (960, 800), (1010, 830), (1040, 870),
                   (1070, 920), (1100, 980), (1110, 1060), (1090, 1110), (1060, 1150), (1000, 1130), (950, 1090),
                   (900, 1060), (860, 1040), (840, 990), (800, 950), (760, 920), (730, 880)],
             anim=lambda t: dict(rot=env(t) * (2.0 * sin(t, SWING, 1.2) + kick(t, BEATS8[::2], 1.3)))),
    ])


def register():
    for name, cfg in (('K1', K1), ('K2', K2)):
        roto6.ROTO[name] = cfg
        E6.PARTS6[name] = dict(file=cfg['file'])
    roto6.register()


register()

# 4K : calques agrandis davantage (image 1 : 675 px de large -> x3,4 ; image 2 : 1200 px -> x2)
SR_UHD = {'K1': 3.4, 'K2': 2.0}


def use_uhd():
    for k, v in SR_UHD.items():
        roto6.ROTO[k]['sr'] = v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--models', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='K1,K2')
    ap.add_argument('--uhd', action='store_true', help='calques pour un rendu 4K (agrandissement plus fort)')
    a = ap.parse_args()
    if a.uhd:
        use_uhd()
    man_path = os.path.join(a.out, 'layer-manifest.json')
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    for name in a.only.split(','):
        manifest[name] = dict(source=roto6.ROTO[name]['file'], method='roto v7 (contours aimantés)',
                              **roto6.build_one(name, a.src, a.models, a.out, ''))
        print(name, 'écart recomposition', manifest[name]['rebuild_mean_abs_diff'], flush=True)
    with open(man_path, 'w') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
