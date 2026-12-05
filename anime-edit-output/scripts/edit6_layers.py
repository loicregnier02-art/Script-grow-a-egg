#!/usr/bin/env python3
"""Edit 6 images : découpe des 6 dessins en calques animables.

Même moteur que les edits précédents (layers.LayerSet) :
  - matte personnage / fond : ISNet-anime ;
  - parties du corps : watershed guidé par graines, frontières calées sur l'encre ;
  - onomatopées et aiguilles : masques par couleur (teinte) dans une zone donnée ;
  - fond reconstruit par LaMa sous le personnage.

Préparation des sources (avant découpe) :
  - e3 (350 × 452 px) agrandie ×3 (Lanczos + atténuation de la trame) ;
  - e5 : les deux cartouches de texte vides (rectangles blancs) sont repeints par LaMa,
    par tuiles à pleine résolution.

Usage : python3 edit6_layers.py --src ../assets/source/edit6 --models MODELS --out ../assets/layers/edit6 [--only E1,E2]
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layers  # noqa: E402
import partseg  # noqa: E402
import segment  # noqa: E402
from rig import ease_io, sin  # noqa: E402

BEAT = 0.46440            # durée d'un temps (129,2 BPM, mesuré sur la musique)


def pulse(t, amp, dec=0.16, every=BEAT, n=8, freq=9.0):
    """Impulsion amortie sur chaque temps du plan (le plan démarre sur un temps)."""
    v = 0.0
    for k in range(n):
        h = k * every
        if t >= h:
            v += amp * math.exp(-(t - h) / dec) * math.cos(freq * (t - h))
    return v


def kick(t, hits, amp, dec=0.20):
    """Coup bref (montée en 2 images puis retour amorti) aux instants `hits`."""
    v = 0.0
    for h in hits:
        x = t - h
        if x >= 0:
            v += amp * (1 - math.exp(-x / 0.035)) * math.exp(-x / dec) * math.cos(6.0 * x)
    return v


def still(t):
    return {}


B = BEAT
# ----------------------------------------------------------------- calques
# Coordonnées : pixels de l'image source préparée (e3 : coordonnées de l'original × 3,
# appliquées automatiquement par `_scale`).

PARTS6 = {
    # 1. Debout devant la porte, tête baissée, bras ballants, journal dans la main
    'E1': dict(file='e1_porte.png', bg_lowres=512, hull_clip='all', ext_limit=dict(ceinture=10, jambes=14),
               grab_dark=dict(targets=['avant_bras_gauche', 'avant_bras_droit', 'main_gauche', 'main_droite'],
                              donors=['ceinture', 'jambes'], radius=12), ext=34, clean=7, near=40, absorb=True,
               free=[[(45, 1290), (170, 1228), (330, 1258), (455, 1375), (455, 1540), (45, 1540)]],
               bg_seeds=[(100, 600), (80, 900), (920, 600), (930, 900), (960, 300), (40, 1100), (930, 1100),
                         (960, 1500), (720, 120), (300, 110), (880, 1250), (140, 1200), (20, 1300), (20, 1500),
                         (480, 1520)],
               parts=[
        dict(name='jambes', order=2, parent=None, role='pantalon, pans de veste noirs',
             seeds=[(420, 1250), (560, 1250), (480, 1400), (620, 1400), (450, 1500), (650, 1500), (320, 1200),
                    (840, 1350), (820, 1420), (700, 1300), (620, 1200), (680, 1250), (600, 1350), (560, 1150),
                    (700, 1450), (720, 1400), (690, 1150), (835, 1250), (850, 1440)],
             pivot=(520, 1100), anim=still),
        dict(name='torse', order=3, parent=None, role='chemise ouverte + capuche (respiration)',
             seeds=[(300, 500), (700, 520), (420, 700), (640, 700), (350, 800), (650, 850), (440, 880), (580, 880),
                    (380, 600), (620, 620), (400, 300), (630, 330), (400, 450), (640, 450)],
             pivot=(520, 1050), anim=lambda t: dict(sx=1 + 0.004 * sin(t, 0.9), sy=1 + 0.009 * sin(t, 0.9))),
        dict(name='peau_torse', order=4, parent='torse', role='peau du buste et du ventre',
             seeds=[(500, 620), (515, 700), (505, 770), (520, 560), (500, 960), (610, 955)],
             pivot=(520, 1050), anim=still),
        dict(name='ceinture', order=5, parent='torse', role='ceinture jaune',
             seeds=[(330, 1060), (450, 1090), (540, 1060), (650, 1020), (700, 1010), (400, 1080), (700, 1030),
                    (660, 1040), (720, 1000), (600, 1040)],
             pivot=(520, 1050), anim=still),
        dict(name='bras_gauche', order=6, parent='torse', role='bras (côté gauche de l\'image)',
             seeds=[[(230, 560), (225, 650), (230, 750), (240, 830)]],
             pivot=(228, 530), anim=lambda t: dict(rot=-2.2 * sin(t, 0.95, 0.3) + kick(t, [0, 2 * B], -1.8))),
        dict(name='avant_bras_gauche', order=7, parent='bras_gauche', role='avant-bras gauche',
             seeds=[[(245, 900), (255, 1000), (265, 1080), (258, 1125)]],
             pivot=(242, 865), anim=lambda t: dict(rot=-2.0 * sin(t, 0.95, 0.9) + kick(t, [B], -2.0))),
        dict(name='journal', order=8, parent='main_gauche', role='journal tenu (suit la main)',
             seeds=[(110, 1400), (150, 1480), (80, 1500), (330, 1400), (380, 1500), (250, 1500), (180, 1380),
                    (100, 1320), (70, 1450), (200, 1330), (300, 1460)],
             pivot=(270, 1290), anim=lambda t: dict(rot=1.5 * sin(t, 1.1, 1.6))),
        dict(name='main_gauche', order=9, parent='avant_bras_gauche', role='main gantée gauche',
             seeds=[(265, 1180), (280, 1230), (250, 1260), (270, 1330)],
             pivot=(262, 1150), anim=lambda t: dict(rot=-2.5 * sin(t, 0.95, 1.5))),
        dict(name='bras_droit', order=6, parent='torse', role='bras (côté droit de l\'image)',
             seeds=[[(775, 560), (790, 650), (790, 750), (782, 830)]],
             pivot=(772, 535), anim=lambda t: dict(rot=2.0 * sin(t, 0.95, 1.9) + kick(t, [B, 3 * B], 1.8))),
        dict(name='avant_bras_droit', order=7, parent='bras_droit', role='avant-bras droit',
             seeds=[[(782, 900), (790, 1000), (772, 1080)]],
             pivot=(786, 865), anim=lambda t: dict(rot=2.0 * sin(t, 0.95, 2.4))),
        dict(name='main_droite', order=8, parent='avant_bras_droit', role='main gantée droite',
             seeds=[(752, 1150), (760, 1220), (742, 1280), (770, 1300)],
             pivot=(770, 1120), anim=lambda t: dict(rot=3.0 * sin(t, 0.95, 3.0))),
        dict(name='visage', order=10, parent='torse', role='tête (visage), se relève sur les temps',
             seeds=[(520, 470), (545, 492), (490, 452), (520, 505)],
             pivot=(512, 530), anim=lambda t: dict(rot=-2.6 * ease_io(t / (3 * B)) + kick(t, [0, B, 2 * B], -0.9),
                                                   dy=-6 * ease_io(t / (3 * B)))),
        dict(thin=True, name='cheveux', order=11, parent='visage', role='cheveux (mèches)',
             seeds=[(470, 230), (530, 230), (560, 300), (450, 300), (600, 350), (430, 380), (520, 185), (470, 190),
                    (580, 420), (450, 430)],
             pivot=(512, 330), anim=lambda t: dict(rot=0.8 * sin(t, 1.3)),
             wave=dict(root=(512, 260), length=260, dir=(0, 1), amp=4, lam=200, freq=1.8, ph=0.0)),
        dict(sfx=True, name='onomatopee', order=12, parent=None, role='onomatopée ス… (pulse sur les temps)',
             box=dict(rect=(85, 55, 335, 400), hue=(170, 200), sat=60, val=40),
             pivot=(200, 230), anim=lambda t: dict(sx=1 + pulse(t, 0.07), sy=1 + pulse(t, 0.07))),
    ]),

    # 2. Appuyé, cavaliers derrière, pelle, ゴゴゴ
    'E2': dict(file='e2_pelle.jpg', bg_lowres=512, ext=24, clean=5, near=30, absorb=True,
               bg_seeds=[(60, 450), (150, 600), (500, 1100), (520, 700), (80, 1150), (100, 300), (240, 520)],
               parts=[
        dict(name='jambes', order=2, parent=None, role='pantalon',
             seeds=[(260, 850), (280, 950), (300, 1050), (330, 1130), (245, 760), (300, 760), (350, 760)],
             pivot=(300, 700), anim=still),
        dict(name='torse', order=3, parent=None, role='chemise + grand col (respiration)',
             seeds=[(450, 300), (470, 250), (330, 480), (420, 500), (300, 560), (440, 545), (250, 590), (400, 230),
                    (500, 300), (400, 720), (395, 770)],
             pivot=(350, 640), anim=lambda t: dict(sy=1 + 0.008 * sin(t, 0.85))),
        dict(name='peau_torse', order=4, parent='torse', role='peau du buste',
             seeds=[(385, 330), (390, 410), (378, 455)],
             pivot=(350, 640), anim=still),
        dict(name='ceinture', order=5, parent='torse', role='ceinture',
             seeds=[(290, 640), (340, 630), (400, 628), (262, 642)],
             pivot=(350, 640), anim=still),
        dict(name='bras_droit', order=6, parent='torse', role='bras replié (épaule → coude)',
             seeds=[[(505, 390), (515, 450), (508, 520)]],
             pivot=(495, 380), anim=lambda t: dict(rot=1.6 * sin(t, 0.9, 0.2) + kick(t, [0, 2 * B], 1.2))),
        dict(name='avant_bras_droit', order=7, parent='bras_droit', role='avant-bras vers la poche',
             seeds=[[(482, 578), (445, 605), (405, 638)]],
             pivot=(500, 560), anim=lambda t: dict(rot=-1.0 * sin(t, 0.9, 0.8))),
        dict(name='main_droite', order=8, parent='avant_bras_droit', role='main dans la poche',
             seeds=[(330, 690), (318, 702)],
             pivot=(380, 650), anim=still),
        dict(name='main_gauche', order=6, parent='torse', role='main gantée sur la ceinture',
             seeds=[(205, 680), (195, 660), (212, 700)],
             pivot=(230, 650), anim=lambda t: dict(rot=2.5 * sin(t, 0.9, 1.4) + kick(t, [B], 2.0))),
        dict(name='visage', order=9, parent='torse', role='tête de profil',
             seeds=[(348, 205), (356, 250), (342, 280), (365, 230)],
             pivot=(380, 300), anim=lambda t: dict(rot=1.3 * sin(t, 0.6, 0.4) + kick(t, [0, B], -1.2))),
        dict(thin=True, name='cheveux', order=10, parent='visage', role='cheveux',
             seeds=[(380, 145), (420, 150), (450, 165), (345, 160), (400, 175)],
             pivot=(400, 190), anim=still,
             wave=dict(root=(400, 190), length=120, dir=(1, -0.2), amp=2.5, lam=120, freq=1.6, ph=0.0)),
        dict(sfx=True, name='gogo_gauche', order=11, parent=None, role='ゴゴ gauche (pulse)',
             box=dict(rect=(0, 740, 215, 1010), hue=(175, 220), sat=60),
             pivot=(110, 870), anim=lambda t: dict(sx=1 + pulse(t, 0.08), sy=1 + pulse(t, 0.08))),
        dict(sfx=True, name='gogo_droite', order=12, parent=None, role='ゴゴ droite (pulse)',
             box=dict(rect=(325, 790, 542, 1015), hue=(175, 220), sat=60),
             pivot=(440, 900), anim=lambda t: dict(sx=1 + pulse(t, 0.08, n=8), sy=1 + pulse(t, 0.08))),
    ]),

    # 3. Le cadran sur le torse (image agrandie ×3) : l'aiguille bat la mesure
    'E3': dict(file='e3_cadran.jpg', upscale=3, clean_under=['aiguille'], keep_boxes=[(825, 425, 905, 525)], ext=10, clean=3, near=12, absorb=True,
               bg_seeds=[(20, 30), (60, 20), (120, 40), (330, 20), (20, 120), (10, 260), (15, 90), (45, 86),
                         (100, 84), (130, 80)],
               parts=[
        dict(name='corps', order=2, parent=None, role='corps, veste, tuyaux (respiration)',
             seeds=[(250, 230), (180, 300), (300, 300), (150, 250), (260, 400), (310, 200), (120, 300), (60, 260),
                    (90, 400), (200, 200), (285, 255), (230, 285)],
             pivot=(200, 400), anim=still),
        dict(name='boule', order=3, parent='corps', role='boule du stand (pulse)',
             seeds=[(90, 140), (110, 120), (80, 170), (120, 170), (100, 105)],
             pivot=(95, 150), anim=lambda t: dict(sx=1 + pulse(t, 0.03), sy=1 + pulse(t, 0.03))),
        dict(name='visage', order=4, parent='corps', role='tête',
             seeds=[(205, 75), (240, 90), (225, 110), (192, 82), (250, 70)],
             pivot=(225, 125), anim=lambda t: dict(rot=1.2 * sin(t, 0.7) + kick(t, [0], -1.5))),
        dict(thin=True, name='cheveux', order=5, parent='visage', role='cheveux',
             seeds=[(230, 22), (262, 30), (200, 40), (275, 58), (250, 15)],
             pivot=(240, 50), anim=still,
             wave=dict(root=(235, 60), length=60, dir=(0.2, -1), amp=1.2, lam=50, freq=1.8, ph=0.0)),
        dict(sfx=True, name='aiguille', order=6, parent='corps', role='aiguille du cadran (bat sur les temps)',
             box=dict(poly=[(187, 386), (310, 157), (302, 153), (175, 380)], circle=(217, 318, 11), all=True),
             pivot=(217, 318),
             anim=lambda t: dict(rot=-34 * (ease_io(t / 0.08) - 0.7 * ease_io((t - 0.12) / 0.3))
                                 + kick(t, [B], -28) + kick(t, [2 * B], -18))),
        dict(sfx=True, name='gogo', order=7, parent=None, role='ゴゴ en bas (pulse)',
             box=dict(rect=(0, 380, 350, 452), hue=(185, 235), sat=30),
             pivot=(200, 420), anim=lambda t: dict(sx=1 + pulse(t, 0.06), sy=1 + pulse(t, 0.06))),
    ]),

    # 4. Gros plan, blessé, cadran à gauche : l'aiguille passe à la verticale
    'E4': dict(file='e4_blesse.jpg', ext=30, clean=7, near=30, absorb=True,
               bg_seeds=[(80, 100), (300, 60), (1000, 100), (1100, 400), (1050, 600), (150, 320), (950, 320)],
               parts=[
        dict(name='corps', order=2, parent=None, role='corps, tuyaux, jambe (respiration)',
             seeds=[(450, 600), (550, 700), (400, 750), (600, 550), (480, 520), (850, 800), (900, 900), (750, 1000),
                    (800, 1100), (300, 900), (200, 800), (550, 1050), (650, 620), (900, 450), (950, 250),
                    (300, 1100), (100, 1000)],
             pivot=(600, 1100), anim=lambda t: dict(sx=1 + 0.003 * sin(t, 0.8), sy=1 + 0.007 * sin(t, 0.8))),
        dict(name='boule', order=4, parent='corps', role='boule du stand',
             seeds=[(250, 250), (330, 300), (400, 250), (300, 200), (220, 330), (420, 350), (350, 150)],
             pivot=(320, 400), anim=lambda t: dict(sx=1 + pulse(t, 0.025), sy=1 + pulse(t, 0.025),
                                                   rot=1.0 * sin(t, 0.6))),
        dict(name='visage', order=5, parent='corps', role='visage + cou',
             seeds=[(700, 280), (760, 330), (650, 330), (720, 380), (775, 255), (640, 260), (700, 440)],
             pivot=(700, 480), anim=lambda t: dict(rot=1.0 * sin(t, 0.55, 0.5) + kick(t, [0], 1.6))),
        dict(thin=True, name='cheveux', order=6, parent='visage', role='cheveux au vent',
             seeds=[(650, 80), (720, 100), (800, 110), (560, 150), (600, 200), (700, 60), (860, 90), (540, 230)],
             pivot=(640, 200), anim=lambda t: dict(rot=0.6 * sin(t, 1.2)),
             wave=dict(root=(600, 200), length=330, dir=(1, -0.35), amp=6, lam=220, freq=2.0, ph=0.0)),
        dict(sfx=True, name='aiguille', order=7, parent=None, role='aiguille du cadran (tremble sur les temps)',
             box=dict(poly=[(22, 447), (33, 447), (44, 1000), (52, 1022), (27, 1048), (3, 1022), (12, 1000)], all=True),
             pivot=(27, 1022), anim=lambda t: dict(rot=kick(t, [0, 2 * B], 4.0) + kick(t, [B, 3 * B], -3.0))),
    ]),

    # 5. De dos à la fenêtre, rais de lumière (cartouches vides repeints)
    'E5': dict(file='e5_fenetre.jpg', ext=34, clean=7, near=40, absorb=True, inpaint_boxes=True,
               bg_seeds=[(200, 300), (150, 600), (300, 1500), (200, 1700), (1050, 600), (1030, 1300), (380, 950),
                         (300, 450), (700, 60)],
               parts=[
        dict(name='jambes', order=2, parent=None, role='pantalon, bottes',
             seeds=[(520, 1300), (480, 1500), (450, 1700), (850, 1400), (900, 1600), (800, 1800), (530, 1150),
                    (880, 1250), (430, 1850)],
             pivot=(680, 1000), anim=still),
        dict(name='torse', order=3, parent=None, role='dos, gilet (respiration)',
             seeds=[(650, 450), (750, 550), (620, 620), (800, 650), (700, 700), (580, 480), (700, 300),
                    (820, 300), (600, 250), (520, 920), (600, 1000)],
             pivot=(700, 900), anim=lambda t: dict(sy=1 + 0.008 * sin(t, 0.8))),
        dict(name='ceinture', order=4, parent='torse', role='ceinture, holster, revolver',
             seeds=[(520, 790), (620, 840), (700, 860), (480, 780), (800, 950), (820, 1050), (780, 890)],
             pivot=(700, 900), anim=still),
        dict(name='bras_gauche', order=5, parent='torse', role='bras gauche (côté fenêtre)',
             seeds=[[(520, 480), (512, 600), (505, 700)]],
             pivot=(525, 440), anim=lambda t: dict(rot=1.4 * sin(t, 0.9, 0.5) + kick(t, [0, 2 * B], 1.2))),
        dict(name='bras_droit', order=5, parent='torse', role='bras droit (peau, main vers le holster)',
             seeds=[[(905, 500), (920, 650), (912, 800), (900, 950)]],
             pivot=(900, 450), anim=lambda t: dict(rot=-1.6 * sin(t, 0.9, 1.4) + kick(t, [B], -1.4))),
        dict(thin=True, name='cheveux', order=6, parent='torse', role='cheveux',
             seeds=[(720, 160), (780, 150), (680, 200), (820, 180)],
             pivot=(740, 260), anim=lambda t: dict(rot=0.8 * sin(t, 1.1)),
             wave=dict(root=(760, 230), length=180, dir=(0.3, -1), amp=4, lam=140, freq=1.8, ph=0.0)),
    ]),

    # 6. Face-à-face dans la grange, ゴゴゴ
    'E6': dict(file='e6_face_a_face.jpg', bg_lowres=512, ext=22, clean=5, near=24, absorb=True,
               bg_seeds=[(30, 300), (60, 600), (690, 740), (700, 400), (120, 220), (560, 140), (90, 780),
                         (400, 180), (650, 300)],
               parts=[
        dict(name='gyro', order=2, parent=None, role='personnage de droite (chapeau, cheveux)',
             seeds=[(460, 260), (470, 350), (440, 420), (480, 500), (460, 580), (470, 700), (500, 780), (410, 400),
                    (430, 520), (520, 300), (560, 420), (450, 640), (575, 450), (570, 560), (580, 700),
                    (590, 780), (560, 620)],
             pivot=(480, 800), anim=lambda t: dict(rot=0.5 * sin(t, 0.6), sy=1 + 0.006 * sin(t, 0.8, 1.0))),
        dict(thin=True, name='cape', order=3, parent='gyro', role='cape (ondule)',
             seeds=[(640, 450), (650, 520), (670, 580), (680, 640), (620, 400)],
             pivot=(570, 330), anim=lambda t: dict(rot=0.8 * sin(t, 0.8)),
             wave=dict(root=(570, 330), length=420, dir=(0.25, 1), amp=6, lam=260, freq=1.4, ph=0.5)),
        dict(name='jambes', order=4, parent=None, role='pantalon, pan de veste',
             seeds=[(230, 650), (280, 700), (350, 700), (380, 780), (220, 780), (250, 560), (300, 600)],
             pivot=(280, 500), anim=still),
        dict(name='torse', order=5, parent=None, role='dos, chemise (respiration)',
             seeds=[(220, 260), (260, 300), (200, 350), (270, 380), (250, 420), (300, 250), (180, 240)],
             pivot=(260, 480), anim=lambda t: dict(sy=1 + 0.008 * sin(t, 0.8))),
        dict(name='ceinture', order=6, parent='torse', role='ceinture, holster',
             seeds=[(230, 460), (280, 470), (330, 490), (200, 470)],
             pivot=(260, 480), anim=still),
        dict(name='bras_gauche', order=7, parent='torse', role='bras gauche',
             seeds=[[(150, 320), (145, 400), (152, 480)]],
             pivot=(160, 260), anim=lambda t: dict(rot=1.5 * sin(t, 0.9, 0.3) + kick(t, [B], 1.2))),
        dict(name='bras_droit', order=7, parent='torse', role='bras droit',
             seeds=[[(345, 230), (355, 300), (365, 370), (370, 430)]],
             pivot=(335, 200), anim=lambda t: dict(rot=-1.4 * sin(t, 0.9, 1.2) + kick(t, [0], -1.6))),
        dict(name='main_droite', order=8, parent='bras_droit', role='main sur le revolver',
             seeds=[(375, 500), (380, 530), (365, 520)],
             pivot=(372, 465), anim=lambda t: dict(rot=-2.0 * sin(t, 0.9, 1.8))),
        dict(thin=True, name='cheveux', order=9, parent='torse', role='cheveux',
             seeds=[(270, 130), (300, 125), (250, 145)],
             pivot=(280, 170), anim=still,
             wave=dict(root=(280, 170), length=80, dir=(0, -1), amp=2, lam=70, freq=1.8, ph=0.0)),
        dict(sfx=True, name='gogo', order=10, parent=None, role='ゴゴゴ (pulse)',
             box=dict(rect=(55, 0, 720, 165), hue=(170, 225), sat=15, val=150, white=True),
             pivot=(380, 80), anim=lambda t: dict(sx=1 + pulse(t, 0.06), sy=1 + pulse(t, 0.06))),
    ]),
}


def _scale(cfg, k):
    """Multiplie toutes les coordonnées d'une config par k (image agrandie)."""
    def sp(v):
        if isinstance(v, tuple):
            return tuple(sp(x) for x in v)
        if isinstance(v, list):
            return [sp(x) for x in v]
        if isinstance(v, (int, float)):
            return round(v * k)
        return v
    out = dict(cfg)
    out['bg_seeds'] = sp(cfg.get('bg_seeds', []))
    out['ext'] = round(cfg['ext'] * k)
    out['near'] = round(cfg['near'] * k)
    out['clean'] = cfg['clean'] * k | 1
    parts = []
    for p in cfg['parts']:
        q = dict(p)
        for key in ('seeds', 'pivot'):
            if key in q:
                q[key] = sp(q[key])
        if 'box' in q:
            b = dict(q['box'])
            for key in ('rect', 'line', 'circle', 'poly'):
                if key in b:
                    b[key] = sp(b[key])
            if 'width' in b:
                b['width'] = round(b['width'] * k)
            q['box'] = b
        if 'wave' in q:
            w = dict(q['wave'])
            w['root'] = sp(w['root'])
            for key in ('length', 'amp', 'lam'):
                w[key] = w[key] * k
            q['wave'] = w
        a0 = q['anim']
        q['anim'] = (lambda f: (lambda t: {kk: (vv * k if kk in ('dx', 'dy') else vv) for kk, vv in f(t).items()}))(a0)
        parts.append(q)
    out['parts'] = parts
    return out


# ----------------------------------------------------------------- masques par couleur


def colour_mask(rgb, spec):
    """Onomatopée / aiguille : pixels de la teinte donnée dans une zone, + leur contour d'encre."""
    h, w = rgb.shape[:2]
    zone = np.zeros((h, w), np.uint8)
    if 'rect' in spec:
        x0, y0, x1, y1 = spec['rect']
        zone[y0:y1, x0:x1] = 1
    if 'line' in spec:
        cv2.line(zone, tuple(spec['line'][0]), tuple(spec['line'][1]), 1, spec['width'])
    if 'circle' in spec:
        x, y, r = spec['circle']
        cv2.circle(zone, (x, y), r, 1, -1)
    if 'poly' in spec:
        cv2.fillPoly(zone, [np.array(spec['poly'], np.int32)], 1)
    if spec.get('all'):
        return zone > 0
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.int16)   # teinte 0..255
    hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    lo, hi = spec['hue']
    hue_ok = (hh >= lo) & (hh <= hi) if lo <= hi else (hh >= lo) | (hh <= hi)
    m = hue_ok & (ss >= spec.get('sat', 60)) & (vv >= spec.get('val', 60))
    if spec.get('white'):
        m |= (ss < 30) & (vv > 225)
    m = (m & (zone > 0)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    min_area = max(12, int(spec.get('min_area', 0.00004 * h * w)))
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= min_area:
            keep[lab == i] = 1
    # contour d'encre noir autour du remplissage
    r = max(2, int(round(0.004 * max(h, w))))
    dil = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    dark = (vv < 90).astype(np.uint8)
    keep = keep | (dil & dark & (zone > 0))
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    return keep > 0


_EXACT = []


def _sfx_mask(rgb, box):
    m = colour_mask(rgb, box)
    _EXACT.append(m)
    return m


_label_parts = partseg.label_parts


def _label_exact(rgb, matte, parts, bg_seeds=(), **kw):
    """Watershed, puis les parties à masque couleur restent exactement leur masque :
    ce qu'elles ont gagné en plus est rendu à la partie voisine la plus proche."""
    lab = _label_parts(rgb, matte, parts, bg_seeds, **kw)
    exact_ids = [i for i, (_, sd) in enumerate(parts, start=1) if isinstance(sd, np.ndarray)]
    for i, (_, seeds) in enumerate(parts, start=1):
        if not isinstance(seeds, np.ndarray):
            continue
        extra = (lab == i) & ~seeds
        lab[seeds & (lab > 0)] = i
        lab[seeds & (matte < 0.12)] = i
        if extra.any():
            other = (lab != i) & ~extra
            _, idx = cv2.distanceTransformWithLabels((~other).astype(np.uint8), cv2.DIST_L2, 5,
                                                     labelType=cv2.DIST_LABEL_PIXEL)
            ys, xs = np.nonzero(other)
            lut = np.zeros(idx.max() + 1, np.int32)
            lut[idx[ys, xs]] = lab[ys, xs]
            lab[extra] = lut[idx[extra]]
    gd = _CUR.get('cfg', {}).get('grab_dark')
    if gd:
        # trait noir du contour d'une main ou d'un avant-bras que le watershed a donné à la partie de derrière :
        # rendu à la main, sinon ce contour reste en place (tache sombre) quand la main bouge
        names = [nm for nm, _ in parts]
        tid = [names.index(n) + 1 for n in gd['targets']]
        did = [names.index(n) + 1 for n in gd['donors']]
        tgt = np.isin(lab, tid)
        d, idx = cv2.distanceTransformWithLabels((~tgt).astype(np.uint8), cv2.DIST_L2, 5,
                                                 labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(tgt)
        lut = np.zeros(idx.max() + 1, np.int32)
        lut[idx[ys, xs]] = lab[ys, xs]
        dark = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) < 80
        sel = np.isin(lab, did) & dark & (d <= gd['radius'])
        lab[sel] = lut[idx[sel]]
    # bouts détachés : un petit morceau isolé d'une partie revient à la partie qui l'entoure (ou au décor),
    # sinon il reste « collé » au mauvais calque et flotte quand ce calque bouge
    for i in range(1, len(parts) + 1):
        if i in exact_ids:
            continue
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab == i).astype(np.uint8), connectivity=8)
        if n <= 2:
            continue
        big = st[1:, cv2.CC_STAT_AREA].max()
        for j in range(1, n):
            if st[j, cv2.CC_STAT_AREA] < max(150, 0.06 * big):
                comp = cc == j
                ring = cv2.dilate(comp.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~comp
                vals = lab[ring]
                vals = vals[vals != i]
                lab[comp] = np.bincount(vals).argmax() if len(vals) else 0
    # petits trous de fond enfermés dans le personnage (encre sombre que le matte rejette)
    h, w = lab.shape
    n, cc, st, _ = cv2.connectedComponentsWithStats((lab == 0).astype(np.uint8), connectivity=4)
    for j in range(1, n):
        x, y, ww, hh, a = st[j]
        if a < 0.002 * h * w and x > 0 and y > 0 and x + ww < w and y + hh < h:
            comp = cc == j
            if cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)[comp].mean() > 70:     # vrai fond vu entre deux parties
                continue
            ring = cv2.dilate(comp.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~comp
            vals = lab[ring]
            vals = vals[(vals > 0) & ~np.isin(vals, exact_ids)]
            if len(vals):
                lab[comp] = np.bincount(vals).argmax()
    return lab


_CUR = {}
layers._sfx_mask = _sfx_mask
partseg.label_parts = _label_exact


# ----------------------------------------------------------------- préparation des sources


def upscale(rgb, k):
    up = cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4)
    up = cv2.bilateralFilter(up, 0, 18, 2.0)
    bl = cv2.GaussianBlur(up, (0, 0), 1.2)
    return cv2.addWeighted(up, 1.45, bl, -0.45, 0)


def white_boxes(rgb):
    """Cartouches de texte vides : grands rectangles presque blancs et uniformes."""
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    m = ((g > 225) & (rgb.max(2).astype(np.int16) - rgb.min(2) < 40)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    out = np.zeros_like(m)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a > 6000 and a > 0.8 * w * h:          # rectangle plein
            out[y:y + h, x:x + w] = 1
    return cv2.dilate(out, np.ones((15, 15), np.uint8))


def inpaint_tiles(rgb, mask, model, tile=512):
    """LaMa à pleine résolution, par tuiles 512 qui avancent dans le trou."""
    out = rgb.copy()
    todo = mask.copy()
    h, w = mask.shape
    for _ in range(12):
        ys, xs = np.nonzero(todo)
        if len(xs) == 0:
            break
        # tuile centrée sur le bord supérieur-gauche du reste du trou, avec du contexte autour
        cy, cx = ys.min() + tile // 3, int(np.median(xs[ys < ys.min() + 40]))
        y0 = int(np.clip(cy - tile // 2, 0, h - tile))
        x0 = int(np.clip(cx - tile // 2, 0, w - tile))
        sub = out[y0:y0 + tile, x0:x0 + tile]
        sm = todo[y0:y0 + tile, x0:x0 + tile].copy()
        # ne repeindre que la moitié haute de la tuile pour garder du contexte en dessous au tour suivant
        res = segment.lama_inpaint(sub, sm * 255, model)
        upto = tile if ys.max() < y0 + tile else tile * 2 // 3
        sm[upto:] = 0
        out[y0:y0 + tile, x0:x0 + tile][sm > 0] = res[sm > 0]
        todo[y0:y0 + tile, x0:x0 + tile][sm > 0] = 0
    return out


def lowres_background(rgb, ls, model, H=512):
    """Décor derrière le personnage repeint par LaMa à basse résolution (~512 px de haut) :
    à cette échelle LaMa prolonge les vraies structures (planches, cadre de porte, poutres)
    au lieu d'une tache lisse. Hors du trou, l'image d'origine reste intacte."""
    hole = np.zeros(rgb.shape[:2], np.uint8)
    for L in ls.layers:
        hole |= (L['alpha'] > 0.012).astype(np.uint8)
    hole = cv2.dilate(hole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    h, w = hole.shape
    k = H / h
    sm = cv2.resize(rgb, (round(w * k), H), interpolation=cv2.INTER_AREA)
    hm = (cv2.resize(hole, (round(w * k), H), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)
    hm = cv2.dilate(hm, np.ones((3, 3), np.uint8))
    up = cv2.resize(segment.lama_inpaint(sm, hm * 255, model), (w, h), interpolation=cv2.INTER_CUBIC)
    hf = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 2)[..., None]
    return np.clip(rgb * (1 - hf) + up * hf, 0, 255).astype(np.uint8)


def lama_underpaint(ls, rgb, model):
    """Ce qu'il y a SOUS une partie placée devant (bras devant le torse, main devant la hanche…) :
    repeint par LaMa à partir du dessin autour, au lieu d'étaler les couleurs du bord (Telea),
    qui faisait des taches et des bavures quand le bras s'écarte."""
    lab, names = ls.labels, ls.label_names
    order = {L['p']['name']: L['p']['order'] for L in ls.layers}
    for L in ls.layers:
        n = L['p']['name']
        if n not in names:
            continue
        own = lab == names.index(n) + 1
        ext = (L['alpha'] > 0.01) & ~own
        if ext.sum() < 40:
            continue
        front = np.isin(lab, [names.index(q) + 1 for q in names if order[q] > order[n]])
        hole = (cv2.dilate(front.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~own
        ys, xs = np.nonzero(ext)
        pad = 64
        y0, y1 = max(0, ys.min() - pad), min(rgb.shape[0], ys.max() + pad)
        x0, x1 = max(0, xs.min() - pad), min(rgb.shape[1], xs.max() + pad)
        fill = segment.lama_inpaint(rgb[y0:y1, x0:x1], hole[y0:y1, x0:x1].astype(np.uint8) * 255, model)
        col = L['rgb'].copy()
        sub = ext[y0:y1, x0:x1]
        col[y0:y1, x0:x1][sub] = fill[sub]
        L['rgb'] = col


def prepare(src_dir, name, models):
    cfg = PARTS6[name]
    rgb = cv2.cvtColor(cv2.imread(os.path.join(src_dir, cfg['file'])), cv2.COLOR_BGR2RGB)
    if cfg.get('upscale'):
        rgb = upscale(rgb, cfg['upscale'])
    if cfg.get('inpaint_boxes'):
        m = white_boxes(rgb)
        rgb = inpaint_tiles(rgb, m, os.path.join(models, 'lama_fp32.onnx'))
    return rgb


def build(src_dir, models, out_root, only=None):
    man_path = os.path.join(out_root, 'layer-manifest.json')
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    for name, cfg in PARTS6.items():
        if only and name not in only:
            continue
        if cfg.get('upscale'):
            layers.PARTS[name] = _scale(cfg, cfg['upscale'])
        rgb = prepare(src_dir, name, models)
        _CUR['cfg'] = cfg
        os.makedirs(out_root, exist_ok=True)
        cv2.imwrite(os.path.join(out_root, f'{name}_source_preparee.png'), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        matte = segment.character_matte(rgb, os.path.join(models, 'isnet-anime.onnx'))
        ls = layers.LayerSet(name).build(rgb, matte, os.path.join(models, 'lama_fp32.onnx'))
        lama_underpaint(ls, rgb, os.path.join(models, 'lama_fp32.onnx'))
        if cfg.get('clean_under'):
            # fond sous l'aiguille : image d'origine, seule l'aiguille est repeinte (LaMa sur un cadre serré),
            # pour que la zone découverte quand elle tourne ressemble au dessin autour
            ids = [i for i, n in enumerate(ls.label_names, start=1) if n in cfg['clean_under']]
            m = cv2.dilate(np.isin(ls.labels, ids).astype(np.uint8), np.ones((19, 19), np.uint8))
            for x0k, y0k, x1k, y1k in cfg.get('keep_boxes', []):    # repères du cadran à garder intacts
                m[y0k:y1k, x0k:x1k] = 0
            ys, xs = np.nonzero(m)
            pad = 60
            y0, y1 = max(0, ys.min() - pad), min(rgb.shape[0], ys.max() + pad)
            x0, x1 = max(0, xs.min() - pad), min(rgb.shape[1], xs.max() + pad)
            base = rgb.copy()
            base[y0:y1, x0:x1] = segment.lama_inpaint(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1] * 255,
                                                      os.path.join(models, 'lama_fp32.onnx'))
            ls.base = base
            mf = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)
            for L in ls.layers:                  # le corps (immobile) laisse voir ce fond repeint
                if L['p']['name'] == 'corps':
                    L['alpha'] = (L['alpha'] * (1 - mf)).astype(np.float32)
        if cfg.get('bg_lowres'):
            ls.base = lowres_background(rgb, ls, os.path.join(models, 'lama_fp32.onnx'), cfg['bg_lowres'])
        hc = cfg.get('hull_clip', [])
        for pn in (ls.label_names if hc == 'all' else hc):
            # le prolongement d'une partie sous les membres qui bougent reste dans sa silhouette
            # (sinon des taches sombres apparaissent à côté du corps quand le bras s'écarte)
            own = (ls.labels == ls.label_names.index(pn) + 1).astype(np.uint8)
            hm = np.zeros_like(own)
            cv2.fillConvexPoly(hm, cv2.convexHull(cv2.findNonZero(own)), 1)
            hm = cv2.GaussianBlur(hm.astype(np.float32), (0, 0), 1.5)
            for L in ls.layers:
                if L['p']['name'] == pn:
                    L['alpha'] = np.where(own > 0, L['alpha'], L['alpha'] * hm).astype(np.float32)
        for pn, lim in cfg.get('ext_limit', {}).items():
            # prolongement court : au-delà de `lim` px de la partie, on voit le décor reconstruit
            own = (ls.labels == ls.label_names.index(pn) + 1).astype(np.uint8)
            d = cv2.distanceTransform(1 - own, cv2.DIST_L2, 5)
            k = np.clip((lim - d) / (0.4 * lim) + 1, 0, 1)
            for L in ls.layers:
                if L['p']['name'] == pn:
                    L['alpha'] = (L['alpha'] * k).astype(np.float32)
        manifest[name] = dict(source=cfg['file'], **ls.export(os.path.join(out_root, name), dur=4 * BEAT))
        print(name, 'écart recomposition', manifest[name]['rebuild_mean_abs_diff'], flush=True)
    with open(man_path, 'w') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)


# ----------------------------------------------------------------- animations v2 (amples)
# Retour utilisateur : « on ne voit pas que le personnage bouge ». Les mouvements des parties
# sont donc nettement plus grands, calés sur le temps (balancier des bras sur 2 temps,
# squash & stretch du corps sur chaque frappe, tête qui se relève), comme les presets
# squash / sway / breathe du skill alight-motion-edit, mais appliqués aux calques découpés.

SWING = 1 / (2 * BEAT)          # un aller-retour de bras = 2 temps


def bounce(t, amp, n=8, dec=0.13, per=0.30):
    """Squash sur chaque temps : écrasement immédiat puis rebond amorti."""
    v = 0.0
    for k in range(n):
        x = t - k * BEAT
        if x >= 0:
            v += amp * math.exp(-x / dec) * math.cos(2 * math.pi * x / per)
    return v


def body(t):
    b = bounce(t, 1.0)
    return dict(sx=1 + 0.030 * b, sy=1 - 0.048 * b, rot=1.4 * sin(t, 0.55))


STRONG = {
    'E1': dict(
        jambes=dict(pivot=(520, 1540), anim=body),
        torse=dict(pivot=(520, 1540), anim=body),
        bras_gauche=dict(anim=lambda t: dict(rot=-9.0 * sin(t, SWING, 0.3) + kick(t, [0, 2 * B], -3.0))),
        avant_bras_gauche=dict(anim=lambda t: dict(rot=-7.0 * sin(t, SWING, -0.5))),
        main_gauche=dict(anim=lambda t: dict(rot=-8.0 * sin(t, SWING, -1.3))),
        journal=dict(anim=lambda t: dict(rot=4.5 * sin(t, SWING, -2.0))),
        bras_droit=dict(anim=lambda t: dict(rot=9.0 * sin(t, SWING, 0.3) + kick(t, [B, 3 * B], 3.0))),
        avant_bras_droit=dict(anim=lambda t: dict(rot=7.0 * sin(t, SWING, -0.5))),
        main_droite=dict(anim=lambda t: dict(rot=8.0 * sin(t, SWING, -1.3))),
        visage=dict(anim=lambda t: dict(rot=4.0 * sin(t, 0.6, 0.4) + kick(t, [0, 2 * B], -2.5),
                                        dy=-24 * ease_io(t / (2 * B)) + 10 * bounce(t, 1.0, dec=0.10))),
        cheveux=dict(anim=lambda t: dict(rot=2.5 * sin(t, 1.3)),
                     wave=dict(root=(512, 260), length=260, dir=(0, 1), amp=10, lam=200, freq=2.0, ph=0.0)),
        onomatopee=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.18), sy=1 + pulse(t, 0.18), rot=6 * pulse(t, 1.0))),
    ),
    'E2': dict(
        torse=dict(anim=lambda t: dict(sy=1 + 0.018 * sin(t, 0.85) - 0.03 * bounce(t, 1.0))),
        bras_droit=dict(anim=lambda t: dict(rot=5.0 * sin(t, SWING, 0.2) + kick(t, [0, 2 * B], 3.0))),
        avant_bras_droit=dict(anim=lambda t: dict(rot=-3.0 * sin(t, SWING, 0.8))),
        main_gauche=dict(anim=lambda t: dict(rot=7.0 * sin(t, SWING, 1.4) + kick(t, [B], 4.0))),
        visage=dict(anim=lambda t: dict(rot=4.0 * sin(t, 0.6, 0.4) + kick(t, [0, B, 2 * B], -3.0))),
        cheveux=dict(wave=dict(root=(400, 190), length=120, dir=(1, -0.2), amp=6, lam=120, freq=2.0, ph=0.0)),
        gogo_gauche=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.16), sy=1 + pulse(t, 0.16), rot=5 * pulse(t, 1.0))),
        gogo_droite=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.16), sy=1 + pulse(t, 0.16), rot=-5 * pulse(t, 1.0))),
    ),
    'E3': dict(
        boule=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.07), sy=1 + pulse(t, 0.07), rot=3 * sin(t, 0.8))),
        visage=dict(anim=lambda t: dict(rot=3.0 * sin(t, 0.7) + kick(t, [0, B], -3.5))),
        cheveux=dict(wave=dict(root=(235, 60), length=60, dir=(0.2, -1), amp=3, lam=50, freq=2.0, ph=0.0)),
        gogo=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.12), sy=1 + pulse(t, 0.12), rot=4 * pulse(t, 1.0))),
    ),
    'E4': dict(
        corps=dict(anim=lambda t: dict(sx=1 + 0.006 * sin(t, 0.8), sy=1 + 0.016 * sin(t, 0.8) - 0.02 * bounce(t, 1.0))),
        boule=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.06), sy=1 + pulse(t, 0.06), rot=3.0 * sin(t, 0.6))),
        visage=dict(anim=lambda t: dict(rot=3.5 * sin(t, 0.6, 0.5) + kick(t, [0, 2 * B], 4.0),
                                        dy=6 * bounce(t, 1.0, dec=0.1))),
        cheveux=dict(anim=lambda t: dict(rot=2.0 * sin(t, 1.2)),
                     wave=dict(root=(600, 200), length=330, dir=(1, -0.35), amp=14, lam=220, freq=2.2, ph=0.0)),
    ),
    'E5': dict(
        torse=dict(anim=lambda t: dict(sy=1 + 0.016 * sin(t, 0.8) - 0.025 * bounce(t, 1.0))),
        bras_gauche=dict(anim=lambda t: dict(rot=6.0 * sin(t, SWING, 0.5) + kick(t, [0, 2 * B], 3.0))),
        bras_droit=dict(anim=lambda t: dict(rot=-7.0 * sin(t, SWING, 0.5) + kick(t, [B], -3.0))),
        cheveux=dict(anim=lambda t: dict(rot=3.0 * sin(t, 1.1)),
                     wave=dict(root=(760, 230), length=180, dir=(0.3, -1), amp=9, lam=140, freq=2.0, ph=0.0)),
    ),
    'E6': dict(
        gyro=dict(anim=lambda t: dict(rot=1.8 * sin(t, 0.6), sy=1 + 0.016 * sin(t, 0.8, 1.0))),
        cape=dict(anim=lambda t: dict(rot=3.0 * sin(t, 0.8)),
                  wave=dict(root=(570, 330), length=420, dir=(0.25, 1), amp=16, lam=260, freq=1.6, ph=0.5)),
        torse=dict(anim=lambda t: dict(sy=1 + 0.016 * sin(t, 0.8) - 0.025 * bounce(t, 1.0))),
        bras_gauche=dict(anim=lambda t: dict(rot=5.5 * sin(t, SWING, 0.3) + kick(t, [B], 3.0))),
        bras_droit=dict(anim=lambda t: dict(rot=-5.0 * sin(t, SWING, 1.2) + kick(t, [0], -3.5))),
        main_droite=dict(anim=lambda t: dict(rot=-6.0 * sin(t, SWING, 1.8))),
        gogo=dict(anim=lambda t: dict(sx=1 + pulse(t, 0.14), sy=1 + pulse(t, 0.14), rot=4 * pulse(t, 1.0))),
    ),
}
ANIM_LEVEL = os.environ.get('EDIT6_ANIM', 'strong')
if ANIM_LEVEL == 'strong':
    for _img, _over in STRONG.items():
        for _p in PARTS6[_img]['parts']:
            if _p['name'] in _over:
                _p.update(_over[_p['name']])


def register():
    """Rend les configs visibles au moteur de calques (layers.PARTS)."""
    for name, cfg in PARTS6.items():
        layers.PARTS[name] = _scale(cfg, cfg['upscale']) if cfg.get('upscale') else cfg


register()

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--models', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    build(a.src, a.models, a.out, a.only.split(',') if a.only else None)
