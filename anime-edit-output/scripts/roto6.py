#!/usr/bin/env python3
"""Edit 6 images, v4 : découpe « roto » propre des parties qui bougent.

Retour utilisateur sur la v3 : « tu détournes mal, il y a des bouts… si quand tu crop il y a des
espaces vides blancs, tu les recomptes ». Le watershed (edit6_layers.py) coupait les parties le
long de traits d'encre au hasard : morceaux déchirés, bouts de cheveux dans le torse, bouts de
veste dans une main. Ici :

  - PEU de parties mobiles, chacune entière : un bras complet (épaule -> main, + journal tenu),
    la tête (visage + cheveux d'un seul bloc), les onomatopées, l'aiguille… Tout le reste est
    un seul calque « corps » qui respire / s'écrase sur les temps.
  - Chaque partie mobile = un contour tracé à la main (polygone, coordonnées de l'image),
    « aimanté » sur le trait d'encre le plus proche (watershed dans une bande de ±r px autour
    du tracé), le trait d'encre du contour reste avec la partie. Pas de bouts : on garde les
    composantes reliées au cœur du tracé, trous bouchés.
  - Les articulations sont cachées par une pièce fixe posée DEVANT (« dessus ») : la manche
    devant le haut du bras, comme dans un vrai rig ; le bras continue sous la manche.
  - Ce qu'il y a sous une partie mobile est REPEINT (plus de vide / blanc) : décor reconstruit
    (01_fond, déjà validé) loin du corps, LaMa pleine résolution (tuiles 512) près du corps
    pour prolonger le torse, la capuche, la ceinture… Le calque corps couvre cette zone.
  - Bords extérieurs : matte ISNet + décontamination contre le décor (pas de liseré).

Les animations des parties sont ici aussi (amples mais naturelles, sur la grille de 130 BPM).

Usage : python3 roto6.py --src ../assets/source/edit6 --models MODELS --out ../assets/layers/edit6
            [--only E1,E2] [--fond ../assets/layers/edit6_fond]
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit6_layers as E6  # noqa: E402  (préparation des sources, masques couleur)
import layers  # noqa: E402
import segment  # noqa: E402
import superres  # noqa: E402
from rig import ease_io, sin  # noqa: E402

BEAT = 60 / 130.0            # 130 BPM (beatmap.py du skill)
B = BEAT
SWING = 1 / (2 * BEAT)       # balancier : un aller-retour en 2 temps


def kick(t, hits, amp, dec=0.20):
    v = 0.0
    for h in hits:
        x = t - h
        if x >= 0:
            v += amp * (1 - math.exp(-x / 0.035)) * math.exp(-x / dec) * math.cos(6.0 * x)
    return v


def pulse(t, amp, dec=0.16, n=8, freq=9.0):
    v = 0.0
    for k in range(n):
        x = t - k * BEAT
        if x >= 0:
            v += amp * math.exp(-x / dec) * math.cos(freq * x)
    return v


def bounce(t, amp=1.0, n=8, dec=0.13, per=0.30):
    v = 0.0
    for k in range(n):
        x = t - k * BEAT
        if x >= 0:
            v += amp * math.exp(-x / dec) * math.cos(2 * math.pi * x / per)
    return v


def tick(x, d=0.09):
    """Cran d'aiguille : 0 -> 1 en d secondes avec un léger dépassement."""
    if x <= 0:
        return 0.0
    u = min(1.0, x / d)
    c = 1.9
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def still(t):
    return {}


def breathe(sq=0.02, br=0.008, rot=0.0):
    """Corps : respiration lente + petit écrasement sur chaque temps (pivot aux pieds)."""
    return lambda t: dict(sx=1 + 0.6 * sq * bounce(t), sy=1 + br * sin(t, 0.8) - sq * bounce(t),
                          rot=rot * sin(t, 0.55))


def nod(t, sway, k, dy):
    """Tête comme l'image 1 : balancement sur 2 temps, hochement sur CHAQUE temps, petit rebond."""
    return dict(rot=sway * sin(t, SWING, 0.6) + kick(t, [0, B, 2 * B, 3 * B], k),
                dy=dy * bounce(t, 1.0, dec=0.10))


def swing(amp, ph=0.0, kicks=(), kamp=0.0):
    return lambda t: dict(rot=amp * sin(t, SWING, ph) + kick(t, list(kicks), kamp))


# ----------------------------------------------------------------- découpes
# poly : contour approximatif (±r px) de la partie, aimanté sur l'encre.
# over : pièce fixe dessinée devant les parties mobiles (cache l'articulation).
# sfx  : masque par couleur (edit6_layers.colour_mask).

ROTO = {
    'E1': dict(
        file='e1_porte.png', r=11,
        bg=[[(707, 672), (715, 690), (721, 740), (722, 800), (719, 860), (714, 910), (708, 930), (701, 900),
             (698, 840), (699, 780), (702, 720)],
            [(301, 652), (318, 700), (335, 760), (348, 840), (350, 900), (343, 960), (333, 1005), (318, 980),
             (305, 920), (297, 850), (296, 760), (297, 700)]],
        corps=dict(pivot=(520, 1540), anim=breathe(0.022, 0.008), role='corps fixe (torse, capuche, ceinture, jambes) : respire, s\'écrase sur les temps'),
        parts=[
            dict(name='bras_gauche', order=3, parent='corps', pivot=(232, 515),
                 role='bras gauche entier (épaule -> main) + journal tenu',
                 poly=[(185, 535), (225, 548), (262, 580), (298, 600), (306, 640), (308, 700), (308, 760),
                       (312, 860), (318, 940), (312, 1010), (305, 1080), (303, 1150), (303, 1250), (305, 1300),
                       (330, 1318), (455, 1388), (478, 1540), (40, 1540), (40, 1296), (143, 1230), (214, 1280),
                       (222, 1218), (218, 1140), (195, 1135), (190, 1100), (186, 1000), (182, 900), (180, 800),
                       (176, 700), (176, 620), (180, 560)],
                 force=[[(40, 1296), (143, 1230), (214, 1280), (305, 1311), (455, 1388), (478, 1540), (40, 1540)]],
                 anim=swing(-3.2, 0.3, (0, 2 * B), -1.6)),
            dict(name='bras_droit', order=3, parent='corps', pivot=(792, 520),
                 role='bras droit entier (épaule -> main)',
                 poly=[(760, 585), (790, 560), (815, 540), (832, 548), (822, 610), (818, 680), (824, 760),
                       (830, 850), (830, 940), (822, 1020), (815, 1090), (822, 1160), (824, 1240), (800, 1305),
                       (768, 1335), (742, 1322), (722, 1262), (716, 1180), (722, 1100), (720, 1040), (714, 960),
                       (708, 880), (703, 780), (700, 700), (706, 652), (726, 630), (748, 612)],
                 anim=swing(3.2, 0.3, (B, 3 * B), 1.6)),
            dict(name='manche_gauche', order=5, parent='corps', pivot=(232, 515), over=True,
                 role='manche gauche (fixe, devant le haut du bras)',
                 poly=[(168, 450), (210, 432), (262, 428), (305, 445), (322, 500), (320, 560), (312, 612),
                       (298, 606), (262, 595), (222, 570), (184, 550), (166, 530)], anim=still),
            dict(name='manche_droite', order=5, parent='corps', pivot=(792, 520), over=True,
                 role='manche droite (fixe, devant le haut du bras)',
                 poly=[(735, 440), (790, 430), (830, 480), (836, 530), (822, 540), (806, 572), (782, 597),
                       (755, 610), (735, 614), (715, 560), (710, 480)], anim=still),
            dict(name='tete', order=6, parent='corps', pivot=(510, 515),
                 role='tête entière (visage + cheveux) : se relève puis hoche sur les temps',
                 poly=[(425, 195), (440, 170), (470, 160), (500, 170), (540, 165), (570, 185), (600, 215),
                       (610, 260), (612, 320), (610, 370), (605, 400), (595, 420), (585, 440), (575, 465),
                       (570, 480), (545, 495), (510, 490), (470, 485), (445, 468), (425, 440), (412, 410),
                       (405, 380), (402, 330), (405, 280), (412, 240)],
                 anim=lambda t: dict(rot=-2.2 * ease_io(t / (2 * B)) + 1.4 * sin(t, SWING, 0.6)
                                     + kick(t, [0, B, 2 * B, 3 * B], -1.4),
                                     dy=-5 * ease_io(t / (2 * B)) + 3 * bounce(t, 1.0, dec=0.10))),
            dict(sfx=True, name='onomatopee', order=8, parent=None, pivot=(200, 230),
                 role='onomatopée ス… (pulse sur les temps)',
                 box=dict(rect=(85, 55, 335, 400), hue=(170, 200), sat=60, val=40),
                 anim=lambda t: dict(sx=1 + pulse(t, 0.14), sy=1 + pulse(t, 0.14), rot=5 * pulse(t, 1.0))),
        ]),

    'E2': dict(
        file='e2_pelle.jpg', r=8, sr=2.4, hole_pad=16,
        zone=[[(300, 125), (480, 120), (542, 250), (542, 1200), (215, 1200), (190, 900), (170, 800), (165, 700),
               (185, 620), (235, 560), (255, 470), (270, 330), (290, 300), (335, 298), (330, 262), (303, 245)]],
        corps=dict(pivot=(330, 400), anim=breathe(0.022, 0.008), role='corps fixe (respire, s\'écrase sur les temps)'),
        parts=[
            dict(name='bras_droit', order=3, parent='corps', pivot=(340, 715),
                 role='bras replié entier (épaule -> main dans la poche), le coude bat la mesure',
                 poly=[(482, 428), (500, 425), (542, 425), (542, 650), (515, 655), (480, 662), (450, 678), (420, 690),
                       (385, 712), (360, 728), (338, 735), (325, 720), (330, 700), (350, 688), (372, 672), (395, 655),
                       (420, 640), (440, 625), (455, 612), (470, 600), (488, 585), (492, 550), (495, 500), (490, 460)],
                 anim=swing(3.0, 0.2, (B, 3 * B), 1.6)),
            dict(name='manche_droite', order=5, parent='corps', pivot=(510, 430), over=True,
                 role='manche (fixe, devant le haut du bras)',
                 poly=[(470, 380), (542, 370), (542, 442), (520, 445), (495, 440), (478, 437), (465, 420)], anim=still),
            dict(name='tete', order=6, parent='corps', pivot=(375, 285),
                 role='tête de profil (visage + cheveux)',
                 poly=[(318, 195), (325, 180), (345, 160), (370, 150), (400, 143), (430, 145), (452, 155), (466, 172),
                       (472, 195), (468, 210), (440, 215), (410, 220), (398, 228), (390, 250), (380, 265), (360, 282),
                       (342, 295), (338, 290), (334, 270), (330, 258), (327, 247), (325, 236), (322, 225), (320, 212)], nomatte=True, smooth_under=True,
                 anim=lambda t: nod(t, 2.0, -1.6, 4)),
            dict(sfx=True, name='gogo_gauche', order=8, parent=None, pivot=(110, 870), role='ゴゴ gauche (pulse)',
                 box=dict(rect=(0, 740, 215, 1010), hue=(175, 220), sat=60),
                 anim=lambda t: dict(sx=1 + pulse(t, 0.14), sy=1 + pulse(t, 0.14), rot=4 * pulse(t, 1.0))),
            dict(sfx=True, name='gogo_droite', order=9, parent=None, pivot=(440, 900), role='ゴゴ droite (pulse)',
                 box=dict(rect=(325, 790, 542, 1015), hue=(175, 220), sat=60),
                 anim=lambda t: dict(sx=1 + pulse(t, 0.14), sy=1 + pulse(t, 0.14), rot=-4 * pulse(t, 1.0))),
        ]),
    # e3 : coordonnées de l'image agrandie ×3
    'E3': dict(
        file='e3_cadran.jpg', r=12, near=40, sr=4 / 3, sr_from_raw=True, fill_hr=True,
        corps=dict(pivot=(600, 1356), anim=breathe(0.020, 0.008), role='corps, veste, tuyaux, stand (respire)'),
        parts=[
            dict(name='aiguille', order=3, parent='corps', pivot=(651, 954),
                 role='aiguille du cadran : avance d\'un cran sur chaque temps jusqu\'à midi (60)',
                 poly=[(912, 462), (926, 466), (805, 700), (648, 1000), (564, 1162), (510, 1162), (602, 1000), (777, 700),
                       (909, 472)], circle=(651, 954, 34), r=5, pad=11,
                 anim=lambda t: dict(rot=-7.0 * sum(tick(t - k * B) for k in range(4)))),
            dict(name='tete', order=6, parent='corps', pivot=(690, 360),
                 role='tête (visage + cheveux)',
                 poly=[(570, 100), (600, 62), (640, 40), (695, 22), (760, 40), (830, 60), (860, 85), (858, 130),
                       (845, 190), (832, 245), (815, 290), (790, 325), (760, 345), (725, 358), (690, 360), (655, 355),
                       (625, 335), (600, 300), (578, 262), (560, 230), (556, 190), (562, 140)],
                 anim=lambda t: nod(t, 2.0, -1.6, 10)),
            dict(sfx=True, name='gogo', order=8, parent=None, pivot=(600, 1260), role='ゴゴ en bas (pulse)',
                 box=dict(rect=(0, 1140, 1050, 1356), hue=(185, 235), sat=30),
                 anim=lambda t: dict(sx=1 + pulse(t, 0.12), sy=1 + pulse(t, 0.12), rot=3 * pulse(t, 1.0))),
        ]),
    'E4': dict(
        file='e4_blesse.jpg', r=11, sr=1.5,
        corps=dict(pivot=(650, 1200), anim=breathe(0.020, 0.010), role='corps, tuyaux, stand, jambe (respire)'),
        parts=[
            dict(name='tete', order=6, parent='corps', pivot=(720, 420),
                 role='tête (visage + cheveux au vent)',
                 poly=[(505, 170), (520, 115), (575, 60), (660, 22), (740, 5), (812, 5), (832, 40), (870, 70),
                       (930, 100), (925, 150), (885, 180), (866, 200), (852, 240), (848, 300), (846, 350), (835, 385),
                       (810, 395), (770, 400), (735, 402), (700, 390), (660, 370), (620, 350), (585, 330), (555, 300),
                       (530, 260), (512, 215)],
                 anim=lambda t: nod(t, -2.0, 1.6, 8)),
            dict(sfx=True, name='aiguille', order=8, parent=None, pivot=(27, 1022),
                 role='aiguille du cadran (tremble sur les temps)',
                 box=dict(poly=[(22, 447), (33, 447), (44, 1000), (52, 1022), (27, 1048), (3, 1022), (12, 1000)], all=True),
                 anim=lambda t: dict(rot=kick(t, [0, 2 * B], 4.0) + kick(t, [B, 3 * B], -3.0))),
        ]),
    'E5': dict(
        file='e5_fenetre.jpg', r=11, sr=1.25, beams=True,
        force=[[(512, 292), (560, 268), (600, 252), (650, 236), (704, 224), (760, 214), (800, 212), (850, 222),
                (900, 240), (920, 252), (915, 272), (930, 300), (952, 340), (976, 404), (968, 470), (940, 560),
                (520, 560), (472, 470), (468, 420), (480, 380), (500, 340)]],
        corps=dict(pivot=(680, 1920), anim=breathe(0.012, 0.006), role='corps de dos (respire, s\'écrase sur les temps)'),
        parts=[
            dict(name='bras_gauche', order=3, parent='corps', pivot=(495, 470), role='bras gauche (côté fenêtre)',
                 poly=[(478, 450), (500, 440), (530, 470), (560, 520), (575, 580), (582, 640), (578, 700), (570, 760),
                       (545, 790), (515, 780), (495, 740), (482, 680), (475, 620), (470, 560), (468, 500)], nomatte=True,
                 anim=swing(3.0, 0.5, (0, 2 * B), 1.6)),
            dict(name='bras_droit', order=3, parent='corps', pivot=(925, 450), role='bras droit (main vers le holster)',
                 poly=[(895, 440), (950, 445), (985, 520), (992, 600), (985, 700), (970, 800), (955, 900), (945, 990),
                       (950, 1040), (900, 1050), (880, 1000), (885, 940), (878, 870), (872, 790), (870, 700),
                       (880, 640), (885, 560), (888, 490)], nomatte=True,
                 anim=swing(-3.0, 0.5, (B, 3 * B), -1.6)),
            dict(name='tete', order=6, parent='corps', pivot=(760, 250), role='tête de dos (cheveux)',
                 poly=[(655, 170), (680, 130), (720, 110), (780, 105), (840, 115), (870, 140), (870, 180), (850, 205),
                       (800, 215), (740, 225), (700, 240), (670, 235), (655, 210)], nomatte=True,
                 anim=lambda t: nod(t, 2.0, 1.6, 4)),
        ]),
    'E6': dict(
        file='e6_face_a_face.jpg', r=8, near=22, sr=1.9,
        zone=[[(110, 260), (140, 200), (200, 170), (240, 150), (250, 105), (335, 100), (345, 190), (400, 200),
               (405, 420), (410, 600), (445, 700), (460, 831), (150, 831), (150, 720), (120, 640), (105, 520),
               (100, 400)],
              [(400, 240), (420, 225), (470, 215), (540, 230), (570, 240), (560, 270), (575, 310), (600, 330),
               (640, 420), (690, 470), (720, 470), (720, 560), (700, 620), (680, 700), (640, 720), (600, 760),
               (590, 831), (458, 831), (455, 700), (440, 640), (410, 600), (402, 540), (400, 500), (398, 420),
               (395, 330)]],
        corps=dict(pivot=(260, 831), anim=breathe(0.022, 0.008), role='personnage de gauche, de dos (respire)'),
        parts=[
            dict(name='gyro', order=3, parent=None, pivot=(520, 831),
                 role='personnage de droite entier (chapeau, cape) : balancement',
                 poly=[(400, 240), (420, 225), (470, 215), (540, 230), (570, 240), (560, 270), (575, 310), (600, 330),
                       (640, 420), (690, 470), (720, 470), (720, 560), (700, 620), (680, 700), (640, 720), (600, 760),
                       (590, 831), (458, 831), (455, 700), (440, 640), (410, 600), (402, 540), (400, 500), (398, 420),
                       (395, 330)], claim=True,
                 anim=lambda t: dict(rot=1.1 * sin(t, 0.55) + kick(t, [B, 3 * B], 0.7),
                                     sy=1 + 0.012 * sin(t, 0.8, 1.0) - 0.012 * bounce(t))),
            dict(name='bras_droit', order=4, parent='corps', pivot=(365, 205), role='bras droit, main sur le revolver',
                 poly=[(345, 200), (372, 195), (388, 230), (392, 290), (398, 350), (400, 410), (398, 470), (400, 520),
                       (402, 590), (380, 600), (355, 590), (345, 530), (350, 480), (352, 420), (348, 350), (342, 290),
                       (338, 240)],
                 anim=swing(-3.0, 1.2, (0, 2 * B), -1.6)),
            dict(name='tete', order=6, parent='corps', pivot=(295, 200), role='tête (cheveux)',
                 poly=[(245, 150), (260, 118), (290, 108), (320, 115), (335, 140), (335, 175), (320, 195), (290, 200),
                       (262, 195), (248, 178)],
                 anim=lambda t: nod(t, 2.0, -1.6, 3)),
            dict(sfx=True, name='gogo', order=8, parent=None, pivot=(380, 80), role='ゴゴゴ (pulse)',
                 box=dict(rect=(55, 0, 720, 165), hue=(170, 225), sat=15, val=150, white=True),
                 anim=lambda t: dict(sx=1 + pulse(t, 0.12), sy=1 + pulse(t, 0.12), rot=3 * pulse(t, 1.0))),
        ]),
}


# ----------------------------------------------------------------- outils


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def poly_mask(shape, poly):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.array(poly, np.float64)).astype(np.int32)], 1)
    return m


def snap(rgb, pm, r, solid, grab_ink=True):
    """Tracé approximatif -> contour réel : watershed couleur dans la bande ±r autour du tracé,
    puis le trait d'encre collé au bord rejoint la partie. solid : masque du personnage."""
    inner = cv2.erode(pm, disk(r))
    outer = cv2.dilate(pm, disk(r)) == 0
    mk = np.zeros(pm.shape, np.int32)
    mk[outer] = 1
    mk[inner > 0] = 2
    bgr = cv2.cvtColor(cv2.GaussianBlur(rgb, (0, 0), 0.8), cv2.COLOR_RGB2BGR)
    ws = cv2.watershed(bgr, mk)
    m = (ws == 2) | ((ws == -1) & (cv2.dilate((ws == 2).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    ink = (gray < 85) & solid
    for _ in range(3 if grab_ink else 0):    # trait d'encre du contour (≤ 3 px) rattaché à la partie
        m |= (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ink
    return clean(m, inner > 0)


def clean(m, core):
    """Pas de bouts : composantes reliées au cœur, petits trous bouchés, bord lissé."""
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, disk(1))
    n, cc, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = np.zeros_like(m)
    for j in range(1, n):
        comp = cc == j
        if (comp & core).any() or st[j, cv2.CC_STAT_AREA] > 4000:
            keep[comp] = 1
    inv = (1 - keep).astype(np.uint8)
    n, cc, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    h, w = m.shape
    for j in range(1, n):
        x, y, ww, hh, a = st[j]
        if a < 600 and x > 0 and y > 0 and x + ww < w and y + hh < h:
            keep[cc == j] = 1
    return keep > 0


def decontaminate(I, Bg, A):
    """Couleur « pure » du bord (le matte mélange perso et décor) : on retire le décor."""
    A3 = A[..., None]
    Fd = Bg + (I - Bg) / np.maximum(A3, 0.5)
    solid = (A > 0.95).astype(np.float32)
    sb = cv2.GaussianBlur(solid, (0, 0), 3)[..., None]
    inside = cv2.GaussianBlur(I * solid[..., None], (0, 0), 3) / np.maximum(sb, 1e-4)
    inside = np.where(sb > 0.02, inside, Fd)
    return np.clip(np.where((A3 < 0.97) & (A3 >= 0.5), Fd, I), 0, 255)   # bord très transparent : pixel d'origine


def soft(m, s=0.7):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)


# ----------------------------------------------------------------- construction


def scaled(cfg, k):
    if k == 1:
        return cfg
    out = dict(cfg)
    out['r'] = round(cfg['r'] * k)
    sp = lambda v: [(round(x * k), round(y * k)) for x, y in v]         # noqa: E731
    out['corps'] = dict(cfg['corps'], pivot=tuple(round(v * k) for v in cfg['corps']['pivot']))
    parts = []
    for p in cfg['parts']:
        q = dict(p)
        q['pivot'] = tuple(round(v * k) for v in p['pivot'])
        if 'poly' in q:
            q['poly'] = sp(q['poly'])
        if 'box' in q:
            b = dict(q['box'])
            for key in ('rect', 'circle'):
                if key in b:
                    b[key] = tuple(round(v * k) for v in b[key])
            if 'poly' in b:
                b['poly'] = sp(b['poly'])
            q['box'] = b
        if 'wave' in q:
            w = dict(q['wave'])
            w['root'] = tuple(round(v * k) for v in w['root'])
            for key in ('length', 'amp', 'lam'):
                w[key] = w[key] * k
            q['wave'] = w
        a0 = q['anim']
        q['anim'] = (lambda f: (lambda t: {kk: (vv * k if kk in ('dx', 'dy') else vv)
                                           for kk, vv in f(t).items()}))(a0)
        parts.append(q)
    out['parts'] = parts
    return out


def layer_cfg(name, hr=True):
    """Config au format layers.PARTS (parties triées, corps compris).
    Coordonnées écrites dans l'image préparée (e3 : déjà ×3) ; hr=True : à l'échelle des calques
    agrandis par Real-ESRGAN (facteur `sr`)."""
    cfg = ROTO[name]
    parts = [dict(name='corps', order=2, parent=None, pivot=cfg['corps']['pivot'], anim=cfg['corps']['anim'],
                  role=cfg['corps']['role'])]
    for p in cfg['parts']:
        parts.append(p)
    if cfg.get('beams'):
        parts.append(dict(name='rayons', order=20, parent=None, pivot=(0, 0), anim=still,
                          role='rayons de lumière (fixes, devant le personnage)'))
    out = dict(cfg, parts=parts)
    if hr and cfg.get('sr', 1) != 1:
        out = dict(out, parts=[scale_part(q, cfg['sr']) for q in parts])
    return out


def scale_part(p, k):
    """Pivot, contour et décalages d'animation (dx, dy) à l'échelle k (le reste est sans unité)."""
    q = dict(p)
    q['pivot'] = tuple(v * k for v in p['pivot'])
    if 'poly' in q:
        q['poly'] = [(x * k, y * k) for x, y in q['poly']]
    a0 = q['anim']
    q['anim'] = (lambda f: (lambda t: {kk: (vv * k if kk in ('dx', 'dy') else vv) for kk, vv in f(t).items()}))(a0)
    return q


def build_one(name, src_dir, models, out_root, fond_dir):
    cfg = layer_cfg(name, hr=False)           # découpe à la résolution d'origine (tracés validés)
    layers.PARTS[name] = layer_cfg(name)      # calques exportés à la résolution agrandie
    rgb = E6.prepare(src_dir, name, models)
    h, w = rgb.shape[:2]
    lama = os.path.join(models, 'lama_fp32.onnx')
    fp = os.path.join(fond_dir, f'{name}.png') if fond_dir else ''
    if fp and os.path.exists(fp):
        fond = cv2.cvtColor(cv2.imread(fp), cv2.COLOR_BGR2RGB)
    else:
        fond = None
    if cfg.get('sil'):
        # dessin trop chargé pour le matte IA (flammes de la même couleur que le perso) :
        # silhouette = contours tracés à la main, aimantés sur l'encre
        sil = np.zeros((h, w), bool)
        for sp in cfg['sil']:
            sil |= snap(rgb, poly_mask((h, w), sp), cfg.get('sil_r', 9), np.ones((h, w), bool))
        matte = soft(sil, 0.6).astype(np.float32)
    else:
        matte = segment.character_matte(rgb, os.path.join(models, 'isnet-anime.onnx'))
    sil = matte > 0.5
    # silhouette pleine (le matte rate parfois de l'encre sombre à l'intérieur)
    n, cc, st, _ = cv2.connectedComponentsWithStats((~sil).astype(np.uint8), connectivity=4)
    for j in range(1, n):
        x, y, ww, hh, a = st[j]
        if a < 0.003 * h * w and x > 0 and y > 0 and x + ww < w and y + hh < h:
            sil[cc == j] = True
            matte[cc == j] = 1.0
    for fpoly in cfg.get('force', []):       # corps que le matte rate (col blanc en contre-jour…)
        fm = snap(rgb, poly_mask((h, w), fpoly), 8, sil | (poly_mask((h, w), fpoly) > 0))
        sil |= fm
        matte = np.maximum(matte, soft(fm, 0.6)).astype(np.float32)
    if cfg.get('zone'):                       # seulement les personnages (pas le poêle, les poutres, les cavaliers…)
        zm = np.zeros((h, w), np.uint8)
        for zp in cfg['zone']:
            zm |= poly_mask((h, w), zp)
        sil &= zm > 0
        matte = (matte * soft(zm, 2.0)).astype(np.float32)
    for p in cfg['parts'][1:]:
        if p.get('nomatte'):                  # le matte rate cette partie (contre-jour…) : le tracé aimanté fait foi
            pm = poly_mask((h, w), p['poly'])
            nm = snap(rgb, pm, p.get('r', cfg['r']), sil | (pm > 0))
            sil |= nm
            matte = np.maximum(matte, soft(nm, 0.6)).astype(np.float32)
        for fpoly in p.get('force', []):         # objet que le matte rate (journal blanc…)
            fm = snap(rgb, poly_mask((h, w), fpoly), 8, sil | (poly_mask((h, w), fpoly) > 0))
            sil |= fm
            matte = np.maximum(matte, soft(fm, 0.6)).astype(np.float32)
    # décor vu entre deux parties (entre le bras et le torse…) que le matte a bouché : tracé à la main
    for bpoly in cfg.get('bg', []):
        bm = snap(rgb, poly_mask((h, w), bpoly), 4, sil, grab_ink=False)
        sil &= ~bm
        matte = (matte * (1 - soft(bm, 0.8))).astype(np.float32)
    # intérieur plein : seul le bord garde un alpha fractionnaire
    matte = np.maximum(matte, (cv2.erode(sil.astype(np.uint8), disk(2)) > 0).astype(np.float32))
    r = cfg['r']
    parts = [q for q in cfg['parts'][1:] if q['name'] != 'rayons']
    masks = {}
    # onomatopées / aiguilles : masque couleur exact
    sfx_all = np.zeros((h, w), bool)
    for p in parts:
        if p.get('sfx'):
            masks[p['name']] = E6.colour_mask(rgb, p['box'])
            sfx_all |= masks[p['name']]
    solid = sil & ~sfx_all
    # pièces fixes posées devant, puis parties mobiles (la plus en avant d'abord)
    over_all = np.zeros((h, w), bool)
    for p in parts:
        if p.get('over'):
            pm = poly_mask((h, w), p['poly'])
            masks[p['name']] = snap(rgb, pm, r, solid) & solid
            over_all |= masks[p['name']]
    over_in = cv2.erode(over_all.astype(np.uint8), disk(4)) > 0
    taken = np.zeros((h, w), bool)
    for p in sorted([q for q in parts if not q.get('over') and not q.get('sfx')], key=lambda q: -q['order']):
        pm = poly_mask((h, w), p['poly'])
        if p.get('circle'):
            cv2.circle(pm, tuple(p['circle'][:2]), p['circle'][2], 1, -1)
        m = snap(rgb, pm, p.get('r', r), solid) & solid
        if cfg.get('over_full'):
            # la partie continue sous TOUTE la pièce fixe (bord adouci compris) : pas de fente claire
            # entre la pièce fixe et la partie qui bouge
            m = m | ((pm > 0) & (cv2.dilate(over_all.astype(np.uint8), disk(2)) > 0) & solid)
        else:
            m = (m & ~(over_all & ~over_in)) | ((pm > 0) & over_in)   # continue sous la manche
        m &= ~taken
        masks[p['name']] = m
        taken |= m
    moving = np.zeros((h, w), bool)
    for p in parts:
        if not p.get('over'):
            moving |= masks[p['name']]
    static = solid & ~moving
    for p in parts:
        if p.get('claim'):                    # tout ce qui est dans son tracé est à lui ou au décor
            static &= ~(cv2.dilate(poly_mask((h, w), p['poly']), disk(3)) > 0)

    # décor (01_fond) : personnage retiré, repeint par LaMa à pleine résolution (tuiles), l'image
    # d'origine partout ailleurs. Il ne se voit qu'au bord quand le corps respire / s'écrase.
    hole = cv2.dilate((sil | sfx_all).astype(np.uint8), disk(cfg.get('hole_pad', 7))) > 0   # sans la frange (sinon LaMa la recopie)
    fond = fill_components(rgb, hole, lama)
    ring = soft(cv2.dilate((sil | sfx_all).astype(np.uint8), disk(2)), 1.0)[..., None]
    fond = np.clip(rgb * (1 - ring) + fond * ring, 0, 255).astype(np.uint8)   # hors du perso : pixel d'origine
    if sfx_all.any():                         # sous les onomatopées : LaMa pleine résolution (plus de fantôme)
        sh = cv2.dilate(sfx_all.astype(np.uint8), disk(5)) & (cv2.dilate(sil.astype(np.uint8), disk(3)) == 0)
        fond = E6.inpaint_tiles(fond, sh.astype(np.uint8), lama)

    # dessous des parties mobiles : LaMa sur chaque zone, avec l'image d'origine autour comme contexte
    md = cv2.dilate(moving.astype(np.uint8), disk(4)) > 0
    for p in parts:                           # marge plus large (traces d'encre / d'antialias autour de l'aiguille)
        if p.get('pad') and not p.get('over'):
            md |= cv2.dilate(masks[p['name']].astype(np.uint8), disk(p['pad'])) > 0
    plate = fill_components(rgb, md, lama)
    for p in parts:                           # ciel derrière la tête (E2) : LaMa y invente un rocher -> remplissage lisse
        if p.get('smooth_under'):
            mm = (cv2.dilate(masks[p['name']].astype(np.uint8), disk(6)) > 0) & md
            mm &= ~(cv2.dilate(static.astype(np.uint8), disk(10)) > 0)          # près du col : LaMa
            unk = mm | (cv2.dilate(sil.astype(np.uint8), disk(4)) > 0)       # seulement le décor connu
            sm = segment.smooth_fill(rgb, unk.astype(np.uint8))
            k = soft(mm, 2.0)[..., None]
            plate = np.clip(plate * (1 - k) + sm * k, 0, 255).astype(np.uint8)
    mdf = soft(md, 1.0)[..., None]
    fond = np.clip(fond * (1 - mdf) + plate * mdf, 0, 255).astype(np.uint8)   # même dessous côté décor
    near = cv2.dilate(static.astype(np.uint8), disk(cfg.get('near', 28))) > 0
    H = md & near
    A = matte.astype(np.float32)

    # rayons de lumière dessinés par-dessus le perso (E5) : calque fixe au-dessus de tout,
    # effacés des parties qui bougent (sinon ils se cassent quand le bras tourne)
    beam = np.zeros((h, w), bool)
    if cfg.get('beams'):
        beam = beam_mask(rgb) & (cv2.dilate(moving.astype(np.uint8), disk(8)) > 0)

    # ---- haute résolution : Real-ESRGAN anime, puis tout est recomposé à cette taille
    sr = cfg.get('sr', 1)
    model = os.path.join(models, 'realesrgan_anime6b.onnx')
    if sr != 1:
        W, Hh = round(w * sr), round(h * sr)
        raw = cv2.cvtColor(cv2.imread(os.path.join(src_dir, cfg['file'])), cv2.COLOR_BGR2RGB)
        base_sr = raw if cfg.get('sr_from_raw') else rgb
        rgb_hr = cv2.resize(superres.esrgan4(base_sr, model), (W, Hh), interpolation=cv2.INTER_AREA)

        def up_img(img, mask):
            """Image qui ne diffère de rgb que dans mask : ESRGAN sur le cadre de mask seulement."""
            out = rgb_hr.copy()
            if not mask.any():
                return out
            ys, xs = np.nonzero(mask)
            y0, y1 = max(0, ys.min() - 24), min(h, ys.max() + 25)
            x0, x1 = max(0, xs.min() - 24), min(w, xs.max() + 25)
            crop = superres.esrgan4(img[y0:y1, x0:x1], model)
            Y0, Y1, X0, X1 = round(y0 * sr), round(y1 * sr), round(x0 * sr), round(x1 * sr)
            crop = cv2.resize(crop, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA)
            mk = cv2.resize(soft(cv2.dilate(mask.astype(np.uint8), disk(3)), 1.0), (W, Hh),
                            interpolation=cv2.INTER_LINEAR)[Y0:Y1, X0:X1, None]
            out[Y0:Y1, X0:X1] = np.clip(out[Y0:Y1, X0:X1] * (1 - mk) + crop * mk, 0, 255).astype(np.uint8)
            return out

        diff_f = np.abs(fond.astype(np.int16) - rgb.astype(np.int16)).max(2) > 2
        if cfg.get('fill_hr'):
            # trou fin (aiguille) : LaMa directement sur l'image agrandie, plus net que ré-agrandir le remplissage
            md_hr = cv2.resize(md.astype(np.uint8), (W, Hh), interpolation=cv2.INTER_NEAREST)
            md_hr = cv2.dilate(md_hr, disk(5))
            plate_hr = fill_components(rgb_hr, md_hr > 0, lama)
            fond_hr = up_img(fond, diff_f & ~md)
            mk = soft(md_hr, 1.0)[..., None]
            fond_hr = np.clip(fond_hr * (1 - mk) + plate_hr * mk, 0, 255).astype(np.uint8)
        else:
            fond_hr = up_img(fond, diff_f)
            plate_hr = up_img(plate, md)
        g = 1.6                               # bord net, au niveau des traits agrandis

        def ra(a, sharp=True):
            a = cv2.resize(a.astype(np.float32), (W, Hh), interpolation=cv2.INTER_CUBIC)
            if sharp:
                a = (a - 0.5) * g + 0.5
            return np.clip(a, 0, 1).astype(np.float32)
    else:
        W, Hh = w, h
        rgb_hr, fond_hr, plate_hr = rgb, fond, plate

        def ra(a, sharp=True):
            return np.clip(a, 0, 1).astype(np.float32)

    A_hr = ra(A)
    beam_hr = ra(soft(beam, 0.6), sharp=False) if beam.any() else None
    corps_a = np.maximum(A_hr * ra(soft(static, 0.7)), ra(soft(H, 1.2), sharp=False))
    if cfg.get('corps_under'):
        # le corps passe quelques px SOUS les parties voisines (couleurs du dessous repeint) : leurs bords
        # adoucis ne laissent plus voir le décor (fines fentes claires entre deux calques)
        cu = (cv2.dilate(static.astype(np.uint8), disk(cfg['corps_under'])) > 0) & sil
        corps_a = np.maximum(corps_a, A_hr * ra(cu.astype(np.float32)))
    corps_rgb = decontaminate(plate_hr.astype(np.float32), fond_hr.astype(np.float32),
                              np.maximum(A_hr, ra(H.astype(np.float32), sharp=False)))
    I = decontaminate(rgb_hr.astype(np.float32), fond_hr.astype(np.float32), A_hr)
    if beam_hr is not None:
        bm8 = (cv2.dilate((beam_hr > 0.05).astype(np.uint8), np.ones((3, 3), np.uint8)) * 255).astype(np.uint8)
        I = cv2.inpaint(np.clip(I, 0, 255).astype(np.uint8), bm8, 4, cv2.INPAINT_TELEA).astype(np.float32)
        corps_rgb = cv2.inpaint(np.clip(corps_rgb, 0, 255).astype(np.uint8), bm8, 4,
                                cv2.INPAINT_TELEA).astype(np.float32)

    hrp = {q['name']: q for q in layer_cfg(name, hr=True)['parts']}
    Ls = [dict(p=hrp['corps'], rgb=np.clip(corps_rgb, 0, 255).astype(np.uint8), alpha=np.clip(corps_a, 0, 1))]
    labels = np.zeros((h, w), np.int32)
    labels[static] = 1
    names = ['corps']
    for p in parts:
        m = masks[p['name']]
        if p.get('sfx'):
            a = ra(soft(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)), 0.6))
            col = rgb_hr
        else:
            a = A_hr * ra(soft(m, 0.6))
            col = np.clip(I, 0, 255).astype(np.uint8)
        Ls.append(dict(p=hrp[p['name']], rgb=col, alpha=np.clip(a, 0, 1).astype(np.float32)))
        names.append(p['name'])
        labels[m] = len(names)
    if beam_hr is not None:
        Ls.append(dict(p=hrp['rayons'], rgb=rgb_hr, alpha=beam_hr))
        names.append('rayons')

    ls = layers.LayerSet(name)
    ls.cfg = layers.PARTS[name]
    ls.rgb, ls.h, ls.w, ls.base = rgb_hr, Hh, W, fond_hr
    ls.layers = sorted(Ls, key=lambda L: L['p']['order'])
    ls.labels = cv2.resize(labels, (W, Hh), interpolation=cv2.INTER_NEAREST)
    ls.label_names = names
    os.makedirs(out_root, exist_ok=True)
    cv2.imwrite(os.path.join(out_root, f'{name}_source_preparee.png'), cv2.cvtColor(rgb_hr, cv2.COLOR_RGB2BGR))
    return ls.export(os.path.join(out_root, name), dur=4 * BEAT)


def fill_components(rgb, mask, lama, tile=512):
    """LaMa à pleine résolution, par tuiles de 512 qui avancent dans le trou (comme
    edit6_layers.inpaint_tiles, sans limite du nombre de tuiles) : la zone repeinte garde le
    grain et la netteté du dessin, au lieu d'une version réduite puis ré-agrandie."""
    out = rgb.copy()
    todo = mask.astype(np.uint8).copy()
    h, w = todo.shape
    T = min(tile, h, w)
    for _ in range(400):
        ys, xs = np.nonzero(todo)
        if len(xs) == 0:
            break
        top = ys.min()
        cy, cx = top + T // 3, int(np.median(xs[ys < top + 40]))
        y0 = int(np.clip(cy - T // 2, 0, h - T))
        x0 = int(np.clip(cx - T // 2, 0, w - T))
        sm = todo[y0:y0 + T, x0:x0 + T].copy()
        res = segment.lama_inpaint(out[y0:y0 + T, x0:x0 + T], sm * 255, lama)
        ys2 = np.nonzero(sm.any(1))[0]
        if ys2.max() >= T * 2 // 3 and y0 + T < h:   # on ne garde que le haut : contexte pour la suite
            sm[T * 2 // 3:] = 0
        if not sm.any():
            sm = todo[y0:y0 + T, x0:x0 + T].copy()
        out[y0:y0 + T, x0:x0 + T][sm > 0] = res[sm > 0]
        todo[y0:y0 + T, x0:x0 + T][sm > 0] = 0
    return out


def beam_mask(rgb):
    """Traits de lumière : lignes claires fines et longues, en diagonale (haut-gauche -> bas-droite)."""
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    th = cv2.subtract(g, cv2.morphologyEx(g, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))))
    b = ((th > 22) & (g > 175)).astype(np.uint8)
    L = cv2.HoughLinesP(b, 1, np.pi / 360, 90, minLineLength=160, maxLineGap=30)
    draw = np.zeros_like(b)
    if L is not None:
        for x0, y0, x1, y1 in np.array(L).reshape(-1, 4):
            a = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180
            if 8 < a < 85:
                cv2.line(draw, (int(x0), int(y0)), (int(x1), int(y1)), 1, 13)
    m = cv2.dilate(b & draw, np.ones((3, 3), np.uint8)) & draw
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0


def register():
    for name in ROTO:
        layers.PARTS[name] = layer_cfg(name)


register()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--models', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--fond', default='')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    man_path = os.path.join(a.out, 'layer-manifest.json')
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    for name in ROTO:
        if a.only and name not in a.only.split(','):
            continue
        manifest[name] = dict(source=E6.PARTS6[name]['file'], method='roto v4',
                              **build_one(name, a.src, a.models, a.out, a.fond))
        print(name, 'écart recomposition', manifest[name]['rebuild_mean_abs_diff'], flush=True)
    with open(man_path, 'w') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
