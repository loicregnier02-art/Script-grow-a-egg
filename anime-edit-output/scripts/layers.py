"""Reconstruction en calques : segmentation réelle, fond reconstruit, rig.

Pour chaque image :
  1. matte personnage / fond : ISNet-anime (réseau de segmentation d'illustrations) ;
  2. parties du corps : ligne de partage des eaux (watershed) guidée par des graines
     placées à la main dans chaque partie ; les frontières se calent sur les traits
     d'encre, donc cheveux / peau / vêtements ne se mélangent pas ;
  3. fond : tout le personnage est retiré puis reconstruit par LaMa (inpainting) ;
  4. bords : alpha doux du matte + décontamination des couleurs (le fond d'origine
     est retiré des pixels de bord) ;
  5. recouvrement : chaque calque est prolongé de quelques pixels sous les calques
     placés devant lui, pour qu'aucun trou n'apparaisse quand une partie bouge ;
  6. hiérarchie (parent), pivot (articulation) et animation par calque.

Coordonnées : pixels de l'image source d'origine.
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import partseg  # noqa: E402
import rig  # noqa: E402
from rig import dart, ease_io, sin  # noqa: E402


def _pulse(t, hits, amp, dec=0.18):
    v = 0.0
    for h in hits:
        if t >= h:
            v += amp * math.exp(-(t - h) / dec) * math.cos(10 * (t - h))
    return v


def still(t):
    return {}


# ----------------------------------------------------------------- définition des calques
# seeds : graines du watershed (points (x, y) ou traits [(x, y), ...]) -> partie segmentée
# circle + clip : détail du visage (iris) limité à la forme de l'œil
# sfx : onomatopée isolée par sa couleur
# order : ordre d'empilement (1 = fond). parent : calque dont il hérite le mouvement.
# anim(τ) -> dict(rot=deg, dx=px, dy=px, sx=1, sy=1)   (τ = secondes depuis le début du plan)
# wave : ondulation secondaire (cheveux, cape, queue)
# ext  : largeur (px source) du prolongement de chaque calque sous ceux de devant

PARTS = {
    'A': dict(file='img1_hat_crouch.jpg', scale=1.4, ext=30, clean=9, near=600,
              bg_seeds=[(900, 100), (1100, 300), (1150, 480), (60, 120), (30, 350), (150, 1600), (400, 1650),
                        (950, 1520), (1100, 1380), (300, 1800), (1050, 1800), (600, 1620), (950, 1700),
                        (1150, 1300), (30, 1350), (250, 1530), (560, 1500), (900, 1300), (1000, 1290),
                        (480, 1800), (40, 1800), (200, 1700), (500, 1550), (40, 230), (100, 160), (20, 180),
                        # bandes de sol entre les traits de rochers (le matte ISNet y déborde)
                        [(880, 1330), (1190, 1290)], [(880, 1450), (1190, 1420)], [(880, 1550), (1100, 1520)],
                        [(870, 1650), (1050, 1640)], [(880, 1780), (1050, 1760)], [(100, 1480), (330, 1470)],
                        [(480, 1480), (640, 1470)], [(30, 1560), (630, 1560)], [(30, 1650), (635, 1650)],
                        [(30, 1760), (630, 1760)], [(30, 1840), (610, 1840)], [(20, 1330), (90, 1400)]],
              parts=[
        dict(thin=True, name='cape', order=2, parent='torse', role='cape (tissu, arrière)',
             seeds=[(150, 800), (60, 1000), (200, 1000), (120, 1150), (30, 1250), [(80, 650), (220, 640)]],
             pivot=(255, 580), anim=lambda t: dict(rot=1.6 * sin(t, 0.9, 0.5)),
             wave=dict(root=(255, 600), length=650, dir=(-0.25, 1), amp=6, lam=360, freq=1.6, ph=1.0)),
        dict(name='jambe_gauche', order=3, parent=None, role='jambe gauche (repliée, arrière) + pantalon',
             seeds=[(200, 1300), (250, 1400), (180, 1420), (330, 1200), (340, 1300),
                    [(320, 1060), (330, 1150), (340, 1250), (360, 1320)]],
             pivot=(300, 1250), anim=still),
        dict(name='jambe_droite', order=3, parent=None, role='jambe droite (tendue, à droite)',
             seeds=[(950, 1000), (1050, 1080), (1150, 1100), (900, 1150), (1000, 1200), (1150, 1200)],
             pivot=(900, 1050), anim=still),
        dict(name='jambe_avant', order=4, parent=None, role='jambe avant (genou levé) + botte',
             seeds=[[(760, 950), (760, 1400), (760, 1600)], (720, 1700), (780, 1780), (820, 1250), (720, 1100)],
             pivot=(760, 1500), anim=still),
        dict(name='torse', order=5, parent=None, role='torse (gilet violet, respiration)',
             seeds=[(550, 600), (650, 700), (480, 760), (600, 800), (430, 650), (700, 620), (520, 540),
                    (640, 560), (560, 880), (760, 820), (800, 560), (430, 850)],
             pivot=(620, 1150), anim=lambda t: dict(sx=1 + 0.004 * sin(t, 0.9), sy=1 + 0.010 * sin(t, 0.9))),
        dict(name='ceinture', order=6, parent='torse', role='boucle de ceinture (verte)',
             seeds=[(630, 1040), (640, 1090)],
             pivot=(630, 1000), anim=still),
        dict(name='bras_gauche', order=7, parent='torse', role='bras gauche (épaule + bras rayé)',
             seeds=[[(240, 540), (270, 600), (290, 680), (300, 760), (290, 820)], [(270, 850), (290, 940), (320, 1020)],
                    (330, 800)],
             pivot=(270, 560), anim=lambda t: dict(rot=-1.2 * sin(t, 0.8, 0.4))),
        dict(name='avant_bras_gauche', order=8, parent='torse', role='avant-bras gauche',
             seeds=[[(530, 920), (540, 1100), (470, 1250), (420, 1320)], (440, 980)],
             pivot=(520, 920), anim=lambda t: dict(rot=-1.8 * sin(t, 0.8, 0.4))),
        dict(name='main_gauche', order=9, parent='avant_bras_gauche', role='main gauche',
             seeds=[(400, 1400), (380, 1440), (440, 1420)],
             pivot=(430, 1345), anim=lambda t: dict(rot=-3.0 * sin(t, 1.0, 1.0))),
        dict(name='bras_droit', order=7, parent='torse', role='bras droit (épaule + bras rayé)',
             seeds=[[(880, 420), (900, 500), (930, 600), (900, 700)]],
             pivot=(925, 465), anim=lambda t: dict(rot=2.0 * sin(t, 0.9, 1.2))),
        dict(name='main_droite', order=8, parent='bras_droit', role='main droite (sur le genou)',
             seeds=[(880, 820), (950, 860), (980, 800), (850, 880)],
             pivot=(900, 770), anim=lambda t: dict(rot=2.5 * sin(t, 1.1, 0.3))),
        dict(thin=True, name='cheveux', order=10, parent='visage', role='cheveux au vent',
             seeds=[(130, 330), (220, 360), (300, 320), (150, 450), (260, 470), (360, 470), (90, 520), (330, 540),
                    (720, 500), (700, 560), [(60, 300), (300, 340)]],
             pivot=(458, 400), anim=lambda t: dict(rot=2.2 * sin(t, 1.2)),
             wave=dict(root=(458, 400), length=420, dir=(-1, 0.12), amp=8, lam=230, freq=2.4, ph=0.0)),
        dict(name='visage', order=11, parent='torse', role='tête (visage sous le chapeau)',
             seeds=[(580, 430), (640, 430), (530, 420)],
             pivot=(600, 495), anim=lambda t: dict(rot=1.8 * sin(t, 0.75, 0.3) - 1.4 * ease_io(t / 0.4))),
        dict(name='chapeau', order=12, parent='visage', role='chapeau + lunettes',
             seeds=[(600, 110), (600, 200), (420, 260), (780, 240), (470, 390), (720, 380), (450, 310),
                    (720, 300), (600, 40), (380, 200), (800, 170)],
             pivot=(600, 495), anim=still),
    ]),
    'B': dict(file='img2_face.jpg', scale=1.3, ext=30, near=30, absorb=True,
              bg_seeds=[(40, 50), (50, 250), (40, 450), (150, 120), (100, 330)],
              parts=[
        dict(name='vetements', order=2, parent=None, role='manteau + col en cuir (respiration)',
             seeds=[(450, 1250), (400, 1450), (600, 1550), (950, 1550), (1000, 1467), (250, 1350), (257, 1164), (214, 1450),
                    (57, 1279), (86, 1540), (240, 1190),
                    (330, 1150), (500, 1580)],
             pivot=(700, 1617), anim=lambda t: dict(sy=1 + 0.008 * sin(t, 0.8))),
        dict(name='cou', order=3, parent='vetements', role='cou',
             seeds=[(720, 1300), (820, 1380), (900, 1440), (640, 1260)],
             pivot=(750, 1450), anim=still),
        dict(name='visage', order=4, parent='cou', role='visage (peau, bouche)',
             seeds=[(650, 760), (700, 900), (560, 1000), (650, 1000), (800, 1000), (650, 1120), (800, 1130),
                    (900, 950), (400, 950), (600, 640), (850, 760), (505, 640), (880, 625), (700, 650),
                    [(400, 600), (550, 585), (700, 590), (850, 585), (950, 600)],
                    [(310, 690), (320, 800), (340, 950), (380, 1050)], [(950, 700), (950, 850)]],
             pivot=(700, 1350), anim=lambda t: dict(rot=1.0 * sin(t, 0.45, 0.5))),
        dict(name='iris_gauche', order=5, parent='visage', role='iris gauche',
             circle=(503, 633, 38), clip='oeil_gauche',
             pivot=(503, 633), anim=lambda t: dict(dx=-8 * dart(t, .32, .45, (.95, 1.15, .45)), dy=1.5 * dart(t, .32, .45))),
        dict(name='iris_droit', order=6, parent='visage', role='iris droit',
             circle=(872, 612, 37), clip='oeil_droit',
             pivot=(872, 612), anim=lambda t: dict(dx=-8 * dart(t, .32, .45, (.95, 1.15, .45)), dy=1.5 * dart(t, .32, .45))),
        dict(name='monocle', order=7, parent='visage', role='monocle (métal)',
             seeds=[(480, 730), (420, 760), (540, 800), (470, 850)],
             pivot=(480, 790), anim=still),
        dict(name='pupille_monocle', order=8, parent='monocle', role='pupille du monocle',
             circle=(430, 796, 26), clip='monocle',
             pivot=(430, 796), anim=lambda t: dict(dx=-6 * dart(t, .34, .48, (.95, 1.15, .45)), dy=1.2 * dart(t, .34, .48))),
        dict(name='chapeau', order=9, parent='visage', role='chapeau + lunettes',
             seeds=[(250, 250), (400, 220), (800, 250), (950, 300), (100, 520), (300, 480), (700, 520), (950, 480),
                    (600, 80), (550, 300), (200, 560), (400, 50), (800, 40)],
             pivot=(700, 1350), anim=still),
        dict(thin=True, name='cheveux_gauche', order=10, parent='visage', role='mèches gauches',
             seeds=[(80, 750), (150, 900), (100, 1100), (300, 1550), (190, 1380), (143, 993),
                    [(30, 720), (60, 900), (50, 1100)], [(130, 700), (150, 850), (140, 1050), (120, 1200)],
                    [(29, 979), (86, 1164), (171, 1321), (286, 1493)], (200, 1040), (170, 1000)],
             pivot=(300, 650), anim=lambda t: dict(rot=1.2 * sin(t, 0.8)),
             wave=dict(root=(300, 650), length=750, dir=(-0.2, 1), amp=7, lam=300, freq=1.8, ph=0.0)),
        dict(thin=True, name='cheveux_droite', order=11, parent='visage', role='mèches droites',
             seeds=[(1030, 500), (1050, 700), (1000, 900), (1060, 1100)],
             pivot=(950, 450), anim=lambda t: dict(rot=-1.0 * sin(t, 0.9, 1)),
             wave=dict(root=(950, 450), length=720, dir=(0.15, 1), amp=6, lam=280, freq=2.0, ph=2.0)),
    ], clips={'oeil_gauche': dict(ellipse=(503, 635, 66, 27, -6)),
              'oeil_droit': dict(ellipse=(880, 620, 62, 25, -6)),
              'monocle': dict(ellipse=(445, 790, 70, 70, 0))}),
    'C': dict(file='img3_kneel.jpg', scale=2.0, ext=20, near=18, absorb=True,
              bg_seeds=[(100, 100), (600, 300), (600, 600), (60, 450), (650, 880), (40, 900), (30, 750),
                        (600, 915), (200, 570), (60, 600), (150, 705), (110, 700), (70, 680), (230, 565)],
              free=[[(55, 550), (235, 550), (245, 630), (260, 640), (260, 672), (245, 725), (55, 715)]],
              parts=[
        dict(thin=True, name='stand', order=7, parent=None, role='stand (dinosaure)',
             seeds=[(120, 580), [(110, 600), (160, 620), (220, 650)], (90, 640), (200, 690),
                    [(255, 648), (350, 652), (455, 662)]],
             pivot=(170, 630), anim=lambda t: dict(dx=0.6 * sin(t, 1.5, 1), dy=3.5 * sin(t, 1.5)),
             wave=dict(root=(170, 630), length=300, dir=(1, 0), amp=3, lam=120, freq=2.0, ph=0.4)),
        dict(thin=True, name='jambe_arriere', order=3, parent=None, role='jambe arrière + botte + éperon',
             seeds=[(180, 850), (250, 800), (320, 830), (140, 880), (230, 780), (250, 820), (310, 745)],
             pivot=(250, 850), anim=still),
        dict(name='jambe_avant', order=4, parent=None, role='jambe avant (pantalon + botte)',
             seeds=[(380, 700), (450, 760), (540, 830), (470, 870), (520, 880), (450, 800), (350, 620), (420, 630),
                    (320, 680), (400, 700)],
             pivot=(450, 800), anim=still),
        dict(name='ceinture', order=5, parent=None, role='taille / ceinture',
             seeds=[[(295, 520), (293, 600), (296, 640)]],
             pivot=(320, 610), anim=still),
        dict(name='torse', order=6, parent=None, role='torse + bras (chemise, respiration)',
             seeds=[[(260, 320), (300, 305), (350, 310)], [(250, 380), (320, 370), (370, 360)],
                    [(245, 440), (330, 440), (400, 450)], [(270, 500), (340, 500), (420, 500)],
                    [(320, 560), (380, 560), (430, 550)], [(400, 400), (430, 470), (450, 520)], (430, 525)],
             pivot=(340, 610), anim=lambda t: dict(sx=1 + 0.004 * sin(t, 0.9), sy=1 + 0.011 * sin(t, 0.9))),
        dict(name='avant_bras', order=8, parent='torse', role='avant-bras (manchette cuir)',
             seeds=[(455, 555), (470, 575)],
             pivot=(455, 545), anim=lambda t: dict(rot=3.0 * sin(t, 0.8, 0.6))),
        dict(name='main', order=9, parent='avant_bras', role='main gantée',
             seeds=[(505, 625), (530, 680), (545, 650), (490, 600)],
             pivot=(495, 612), anim=lambda t: dict(rot=3.5 * sin(t, 1.0, 1.4))),
        dict(thin=True, name='cheveux', order=10, parent='visage', role='cheveux arrière',
             seeds=[[(295, 268), (340, 252), (380, 240), (420, 228)], (350, 275), (400, 262)],
             pivot=(394, 262), anim=lambda t: dict(rot=2.0 * sin(t, 1.3)),
             wave=dict(root=(394, 262), length=150, dir=(-1, 0.35), amp=3.5, lam=90, freq=2.4, ph=0.0)),
        dict(name='visage', order=11, parent='torse', role='visage (peau ; cou caché par le menton)',
             seeds=[(422, 282), (445, 300), (458, 288), (420, 305)],
             pivot=(392, 338), anim=lambda t: dict(rot=-3.0 * ease_io((t - 0.35) / 0.8) + 0.6 * sin(t, 1.1))),
        dict(name='casquette', order=12, parent='visage', role='casquette',
             seeds=[(400, 185), (450, 180), (490, 200), (430, 212)],
             pivot=(392, 338), anim=still),
    ]),
    'D': dict(file='img4_closeup.jpg', scale=3.6, ext=20, near=14, absorb=True,
              bg_seeds=[(30, 150), (40, 250), (72, 184), (20, 120), (60, 330)],
              parts=[
        dict(name='vetements', order=2, parent=None, role='col (vêtement)',
             seeds=[(620, 200), (700, 170), (560, 380), (190, 390), (184, 240), (650, 300), (520, 400)],
             pivot=(600, 414), anim=still),
        dict(name='visage', order=3, parent=None, role='visage (peau + tatouage)',
             seeds=[(420, 230), (500, 280), (330, 320), (450, 370), (300, 200), (430, 190), (380, 150),
                    (192, 135), (250, 160), (550, 200), (400, 100), (200, 105), (250, 255), (230, 280)],
             pivot=(350, 414), anim=lambda t: dict(rot=0.7 * sin(t, 0.5, 0.2))),
        dict(name='iris_droit', order=4, parent='visage', role='iris (œil avec étincelle)',
             circle=(383, 121, 22), clip='oeil_droit',
             pivot=(383, 121), anim=lambda t: dict(dx=-3.0 * dart(t, .45, .55), dy=0.6 * dart(t, .45, .55))),
        dict(name='iris_gauche', order=5, parent='visage', role='iris (œil gauche)',
             circle=(192, 132, 12), clip='oeil_gauche',
             pivot=(192, 132), anim=lambda t: dict(dx=-2.4 * dart(t, .45, .55), dy=0.5 * dart(t, .45, .55))),
        dict(thin=True, name='cheveux', order=6, parent='visage', role='mèches devant le visage',
             seeds=[(110, 200), (150, 180), [(100, 120), (110, 200), (130, 280)], [(150, 190), (220, 205), (300, 225)],
                    (160, 110), (150, 150), (340, 45), (420, 40)],
             pivot=(95, 118), anim=lambda t: dict(rot=1.1 * sin(t, 1.0)),
             wave=dict(root=(95, 118), length=260, dir=(1, 0.6), amp=2.4, lam=120, freq=2.0, ph=0.0)),
        dict(name='chapeau', order=7, parent='visage', role='chapeau + sangle',
             seeds=[(80, 40), (200, 20), (600, 30), (700, 40), (680, 85), (140, 60), [(10, 60), (120, 40), (250, 15)]],
             pivot=(350, 414), anim=still),
        dict(name='onomatopee_droite', order=8, parent=None, role='onomatopée ドド (droite)', sfx=True,
             box=(590, 195, 736, 395),
             # placée comme dans la référence : 87 px plus à gauche que sur le dessin
             pivot=(668, 300), anim=lambda t: dict(dx=-87, dy=-2, sx=1 + _pulse(t, [0.0, 0.667], 0.12),
                                                  sy=1 + _pulse(t, [0.0, 0.667], 0.12))),
        dict(name='onomatopee_gauche', order=9, parent=None, role='onomatopée ドド (gauche)', sfx=True,
             box=(0, 215, 120, 400),
             pivot=(45, 310), anim=lambda t: dict(sx=1 + _pulse(t, [0.05, 0.7], 0.10),
                                                 sy=1 + _pulse(t, [0.05, 0.7], 0.10))),
    ], clips={'oeil_droit': dict(ellipse=(386, 123, 46, 16, -12)),
              'oeil_gauche': dict(ellipse=(194, 133, 24, 11, -8))}),
}


# ----------------------------------------------------------------- outils de masque


def _shape_mask(shape, spec):
    m = np.zeros(shape, np.uint8)
    if 'circle' in spec:
        x, y, r = spec['circle']
        cv2.circle(m, (x, y), r, 255, -1, cv2.LINE_AA)
    if 'ellipse' in spec:
        x, y, a, b, ang = spec['ellipse']
        cv2.ellipse(m, (x, y), (a, b), ang, 0, 360, 255, -1, cv2.LINE_AA)
    return m


def _sfx_mask(rgb, box):
    """Onomatopée : remplissage clair (blanc / cyan) + son contour noir."""
    x0, y0, x1, y1 = box
    sub = rgb[y0:y1, x0:x1].astype(np.int16)
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    light = ((g > 140) & (b > 130) & (r < 235) & (g - r > 20)) | ((r > 215) & (g > 215) & (b > 215))
    light = light.astype(np.uint8) * 255
    light = cv2.morphologyEx(light, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(light)
    keep = np.zeros_like(light)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 25:
            keep[lab == i] = 255
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))   # + contour noir
    m = np.zeros(rgb.shape[:2], bool)
    m[y0:y1, x0:x1] = keep > 0
    return m


def _extend(col, known, region, ext):
    """Prolonge les couleurs de `known` dans `region` (Telea, rayon ext)."""
    ys, xs = np.nonzero(region)
    if len(xs) == 0:
        return col
    h, w = known.shape
    x0, y0 = max(0, xs.min() - ext - 4), max(0, ys.min() - ext - 4)
    x1, y1 = min(w, xs.max() + ext + 5), min(h, ys.max() + ext + 5)
    sub = col[y0:y1, x0:x1].copy()
    kn = known[y0:y1, x0:x1]
    ring = cv2.dilate(kn.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4 * ext + 1, 4 * ext + 1)))
    unknown = ((ring > 0) & ~kn).astype(np.uint8)
    filled = cv2.inpaint(sub, unknown, 3, cv2.INPAINT_TELEA)
    out = col.copy()
    r = region[y0:y1, x0:x1]
    out[y0:y1, x0:x1][r] = filled[r]
    return out


# ----------------------------------------------------------------- construction


class LayerSet:
    """Calques d'un plan. Chaque calque : rgb (H, W, 3) uint8, alpha (H, W) float32."""

    def __init__(self, name):
        self.name = name
        self.cfg = PARTS[name]
        self.parts = sorted(self.cfg['parts'], key=lambda q: q['order'])

    # ------------------------------------------------------------- découpe

    def build(self, rgb, matte, lama_model):
        cfg = self.cfg
        self.rgb = rgb
        self.h, self.w = h, w = rgb.shape[:2]
        ext = cfg['ext']
        clips = {k: _shape_mask((h, w), v) for k, v in cfg.get('clips', {}).items()}

        seg = [p for p in self.parts if 'seeds' in p or p.get('sfx')]
        markers = [(p['name'], _sfx_mask(rgb, p['box']) if p.get('sfx') else p['seeds']) for p in seg]
        lab = partseg.label_parts(rgb, matte, markers, cfg.get('bg_seeds', []), free=cfg.get('free', []))
        lab = partseg.clean(lab, cfg.get('clean', 5),
                            keep_thin={i for i, p in enumerate(seg, start=1) if p.get('thin') or p.get('sfx')})
        if cfg.get('absorb'):
            # mèches fines / traits à faible matte autour du personnage : rattachés à la partie la plus proche
            near = cv2.dilate((lab > 0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0
            cand = (lab == 0) & near & (matte > 0.05)
            if cand.any():
                _, idx = cv2.distanceTransformWithLabels((lab == 0).astype(np.uint8), cv2.DIST_L2, 5,
                                                         labelType=cv2.DIST_LABEL_PIXEL)
                ys, xs = np.nonzero(lab > 0)
                lut = np.zeros(idx.max() + 1, np.int32)
                lut[idx[ys, xs]] = lab[ys, xs]
                lab = np.where(cand, lut[idx], lab)
        self.labels = lab
        self.label_names = [p['name'] for p in seg]

        # alpha global du personnage : bord doux du matte, limité aux zones étiquetées
        char = (lab > 0).astype(np.float32)
        soft = cv2.GaussianBlur(char, (0, 0), 0.8)
        m2 = np.clip((matte - 0.06) / 0.80, 0, 1)
        sfx_zone = np.zeros((h, w), np.uint8)
        for i, p in enumerate(seg, start=1):
            if p.get('sfx'):
                sfx_zone[lab == i] = 1
        sfx_zone = cv2.dilate(sfx_zone, np.ones((5, 5), np.uint8)) > 0
        inner = cv2.erode(char, np.ones((5, 5), np.uint8))          # loin du bord : opaque
        a_char = np.where(sfx_zone, soft, np.minimum(soft, np.maximum(m2, inner)))

        # fond reconstruit : le personnage entier est retiré puis repeint par LaMa
        r = max(5, ext // 2)
        hole = cv2.dilate((a_char > 0.01).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        self.base = _background(rgb, hole, lama_model, cfg.get('near', 30))
        # au-delà de 5 px du personnage, on garde le fond d'origine (net, sans perte)
        keep = cv2.dilate((a_char > 0.01).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) == 0
        kf = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.2)[..., None]
        self.base = (rgb * kf + self.base * (1 - kf)).astype(np.uint8)

        # décontamination des bords : F = B + (I - B) / alpha
        A = a_char[..., None]
        I, B = rgb.astype(np.float32), self.base.astype(np.float32)
        # alpha >= 0.5 : on retire le fond (amplification limitée à x2) ; en dessous, la couleur vient de
        # l'intérieur du personnage (sinon le bruit est amplifié : points bleus / cyan autour du contour)
        Fd = B + (I - B) / np.maximum(A, 0.5)
        solid = (A[..., 0] > 0.95).astype(np.float32)
        sb = cv2.GaussianBlur(solid, (0, 0), 3)[..., None]
        inside = cv2.GaussianBlur(I * solid[..., None], (0, 0), 3) / np.maximum(sb, 1e-4)
        inside = np.where(sb > 0.02, inside, Fd)
        F = np.where(A < 0.97, np.where(A >= 0.5, Fd, inside), I)
        F = np.clip(F, 0, 255).astype(np.uint8)

        # poids doux de chaque partie (frontières internes anti-crénelées)
        ind = [cv2.GaussianBlur((lab == i).astype(np.float32), (0, 0), 0.7) for i in range(1, len(seg) + 1)]
        tot = np.maximum(sum(ind), 1e-6)

        self.layers = []
        for i, p in enumerate(seg, start=1):
            own = lab == i
            alpha = a_char * ind[i - 1] / tot
            col = F
            # prolongement sous les calques placés devant (aucun trou quand la partie bouge)
            front = np.zeros((h, w), bool)
            for j, q in enumerate(seg, start=1):
                if q['order'] > p['order']:
                    front |= lab == j
            d = cv2.distanceTransform((~own).astype(np.uint8), cv2.DIST_L2, 5)
            region = front & (d < ext) & (d > 0)
            if region.any():
                col = _extend(F, own & (alpha > 0.4), region, ext)
                ramp = np.clip((ext - d) / (0.2 * ext), 0, 1) * a_char
                alpha = np.where(region, np.maximum(alpha, ramp), alpha)
            self.layers.append(dict(p=p, rgb=col, alpha=alpha.astype(np.float32)))

        # détails clippés (iris) : calque propre + zone repeinte dans le calque parent
        for p in self.parts:
            if 'clip' not in p:
                continue
            m = np.minimum(_shape_mask((h, w), p), clips[p['clip']]).astype(np.float32) / 255
            m = cv2.GaussianBlur(m, (0, 0), 0.6)
            par = next(L for L in self.layers if L['p']['name'] == p['parent'])
            hole_i = cv2.dilate((m > 0.02).astype(np.uint8), np.ones((5, 5), np.uint8))
            filled = cv2.inpaint(par['rgb'], hole_i, 4, cv2.INPAINT_TELEA)
            # dans l'ouverture de l'œil : blanc de l'œil (couleur médiane de la sclère visible)
            ck = clips[p['clip']] > 127
            hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
            scl = ck & (hole_i == 0) & (hsv[..., 2] > 170) & (hsv[..., 1] < 70)
            if scl.sum() > 20:
                white = np.median(rgb[scl], axis=0)
                k = cv2.GaussianBlur((ck & (hole_i > 0)).astype(np.float32), (0, 0), 1.2)[..., None]
                filled = (filled * (1 - k) + white * k).astype(np.uint8)
            par['rgb'] = filled
            self.layers.append(dict(p=p, rgb=F, alpha=(m * a_char).astype(np.float32)))
        self.layers.sort(key=lambda L: L['p']['order'])
        return self

    # ------------------------------------------------------------- export / chargement

    def export(self, out_dir, dur=1.3):
        os.makedirs(out_dir, exist_ok=True)
        for f in os.listdir(out_dir):
            if f.endswith('.png'):
                os.remove(os.path.join(out_dir, f))
        files = []
        cv2.imwrite(os.path.join(out_dir, '01_fond.png'), cv2.cvtColor(self.base, cv2.COLOR_RGB2BGR))
        files.append(dict(file='01_fond.png', order=1, name='fond',
                          role='arrière-plan reconstruit (personnage retiré ; LaMa près des bords, remplissage lisse au centre)',
                          parent=None, pivot_px=None))
        for i, L in enumerate(self.layers, start=2):
            p = L['p']
            fn = f'{i:02d}_{p["name"]}.png'
            a8 = np.clip(L['alpha'] * 255 + 0.5, 0, 255).astype(np.uint8)
            rgb = L['rgb'].copy()
            rgb[a8 == 0] = 0
            cv2.imwrite(os.path.join(out_dir, fn), cv2.cvtColor(np.dstack([rgb, a8]), cv2.COLOR_RGBA2BGRA))
            keys = []
            for k in range(int(dur * 10) + 1):
                t = k / 10
                a = dict(rot=0.0, dx=0.0, dy=0.0, sx=1.0, sy=1.0)
                a.update(p['anim'](t))
                keys.append(dict(t=round(t, 2), rotation_deg=round(a['rot'], 2),
                                 position_offset_px=[round(a['dx'], 1), round(a['dy'], 1)],
                                 scale_pct=[round(100 * a['sx'], 1), round(100 * a['sy'], 1)]))
            px, py = p['pivot']
            files.append(dict(file=fn, order=i, name=p['name'], role=p['role'], parent=p['parent'],
                              pivot_px=[px, py], pivot_pct=[round(100 * px / self.w, 1), round(100 * py / self.h, 1)],
                              clip=p.get('clip'), wave=p.get('wave'), keyframes=keys,
                              alpha_coverage_pct=round(100 * float((L['alpha'] > 0.5).mean()), 2)))
        cv2.imwrite(os.path.join(out_dir, '00_masque_parties.png'), self.label_preview())
        self.prepare(1.0)
        comp = self.compose(0.0, 0.0).astype(np.uint8)
        cv2.imwrite(os.path.join(out_dir, '00_apercu_recompose.png'), cv2.cvtColor(comp, cv2.COLOR_RGB2BGR))
        diff = float(np.abs(comp.astype(np.int16) - self.rgb.astype(np.int16)).mean())
        return dict(canvas=[self.w, self.h], layers=files, rebuild_mean_abs_diff=round(diff, 3))

    def label_preview(self):
        n = len(self.label_names)
        hsv = np.array([[[int(180 * ((i * 0.618) % 1)), 230, 255] for i in range(n + 1)]], np.uint8)
        pal = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)[0].astype(np.int32)
        pal[0] = (0, 0, 0)
        vis = (self.rgb * 0.3 + pal[self.labels] * 0.7).astype(np.uint8)
        edges = cv2.morphologyEx(self.labels.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
        vis[edges] = 255
        s = max(0.4, min(self.w, self.h) / 900)
        for i, n in enumerate(self.label_names, start=1):
            ys, xs = np.nonzero(self.labels == i)
            if len(xs):
                o = np.argsort(ys * self.w + xs)[len(xs) // 2]
                cv2.putText(vis, n, (int(xs[o]) - 20, int(ys[o])), 0, s, (0, 0, 0), 3)
                cv2.putText(vis, n, (int(xs[o]) - 20, int(ys[o])), 0, s, (255, 255, 255), 1)
        return cv2.cvtColor(vis, cv2.COLOR_RGB2BGR)

    @classmethod
    def load(cls, name, d):
        self = cls(name)
        files = sorted(f for f in os.listdir(d) if f.endswith('.png') and not f.startswith('00_'))
        self.base = cv2.cvtColor(cv2.imread(os.path.join(d, files[0])), cv2.COLOR_BGR2RGB)
        self.h, self.w = self.base.shape[:2]
        byname = {p['name']: p for p in self.parts}
        self.layers = []
        for f in files[1:]:
            im = cv2.imread(os.path.join(d, f), cv2.IMREAD_UNCHANGED)
            self.layers.append(dict(p=byname[f[3:-4]], rgb=cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB),
                                    alpha=im[..., 3].astype(np.float32) / 255))
        self.layers.sort(key=lambda L: L['p']['order'])
        return self

    # ------------------------------------------------------------- animation

    def set_canvas(self, size, place=(1.0, 0.0, 0.0), plates=None):
        """Toile plus grande que l'image (décor élargi) : size en unités toile,
        place = (s, tx, ty) : toile = s * image + t, plates = {nom: image RVB du décor}."""
        self.canvas = (size, place, plates)

    def prepare(self, f):
        """Pré-calcule les calques (prémultipliés, recadrés) à l'échelle de travail f."""
        size, (s, tx, ty), plates = getattr(self, 'canvas', ((self.w, self.h), (1.0, 0.0, 0.0), None))
        self.f = f
        self.fl = fl = f * s                     # échelle des calques
        W, H = round(size[0] * f), round(size[1] * f)
        self.W, self.H = W, H

        def up(img, sharpen=True, k=fl):
            if k == 1.0:
                return img.astype(np.float32)
            hh, ww = img.shape[:2]
            u = cv2.resize(img, (round(ww * k), round(hh * k)),
                           interpolation=cv2.INTER_LANCZOS4 if k > 1 else cv2.INTER_AREA)
            if sharpen and k > 1.3:
                bl = cv2.GaussianBlur(u, (0, 0), 0.55 * k)
                u = cv2.addWeighted(u, 1.6, bl, -0.6, 0)
            return u.astype(np.float32)

        if plates:
            self.plates_w = {k: cv2.resize(v, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
                             for k, v in plates.items()}
            self.base_w = next(iter(self.plates_w.values()))
        else:
            self.plates_w = None
            self.base_w = cv2.resize(up(self.base, k=f), (W, H))
        self.layers_w = []
        for L in self.layers:
            a = L['alpha']
            x, y, w, h = cv2.boundingRect((a > 0.003).astype(np.uint8))
            if w == 0:
                continue
            m = 4
            x0, y0 = max(0, x - m), max(0, y - m)
            x1, y1 = min(self.w, x + w + m), min(self.h, y + h + m)
            col = np.clip(up(L['rgb'][y0:y1, x0:x1]), 0, 255)
            al = np.clip(up(a[y0:y1, x0:x1], sharpen=False), 0, 1)
            if col.shape[:2] != al.shape[:2]:
                al = cv2.resize(al, (col.shape[1], col.shape[0]))
            pad = int(0.12 * max(col.shape[:2])) + 6          # marge pour la rotation / l'ondulation
            pre = np.dstack([col * al[..., None], al])
            pre = cv2.copyMakeBorder(pre, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
            self.layers_w.append(dict(p=L['p'], pre=pre,
                                      off=(round(x0 * fl + tx * f) - pad, round(y0 * fl + ty * f) - pad)))

    def _local(self, p, t, amp):
        a = dict(rot=0.0, dx=0.0, dy=0.0, sx=1.0, sy=1.0)
        a.update(p['anim'](t))
        f = self.fl
        s0, tx, ty = getattr(self, 'canvas', (None, (1.0, 0.0, 0.0), None))[1]
        px, py = p['pivot'][0] * f + tx * self.f, p['pivot'][1] * f + ty * self.f
        th = math.radians(a['rot'] * amp)
        sx, sy = 1 + (a['sx'] - 1) * amp, 1 + (a['sy'] - 1) * amp
        c, s = math.cos(th), math.sin(th)
        A = np.array([[c * sx, -s * sy], [s * sx, c * sy]])
        tvec = np.array([px + a['dx'] * f * amp, py + a['dy'] * f * amp]) - A @ np.array([px, py])
        M = np.eye(3)
        M[:2, :2], M[:2, 2] = A, tvec
        return M

    def compose(self, t, amp=1.0, plate=None):
        """Recompose l'image au temps t (secondes du plan). amp=0 -> pose de repos."""
        local = {L['p']['name']: self._local(L['p'], t, amp) for L in self.layers_w}
        parent = {L['p']['name']: L['p']['parent'] for L in self.layers_w}
        world = {}

        def wm(n):
            if n not in world:
                world[n] = local[n] if not parent[n] else wm(parent[n]) @ local[n]
            return world[n]

        out = (self.plates_w[plate] if plate else self.base_w).copy()
        for L in self.layers_w:
            p = L['p']
            x0, y0 = L['off']
            T = wm(p['name']) @ np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1]], np.float64)
            src = L['pre']
            if p.get('wave') and amp > 0:
                src = self._wave(src, p['wave'], t, (x0, y0), amp)
            h, w = src.shape[:2]
            cr = T @ np.array([[0, w, 0, w], [0, 0, h, h], [1, 1, 1, 1]], np.float64)
            bx0, by0 = max(0, int(cr[0].min()) - 2), max(0, int(cr[1].min()) - 2)
            bx1, by1 = min(self.W, int(cr[0].max()) + 3), min(self.H, int(cr[1].max()) + 3)
            if bx1 <= bx0 or by1 <= by0:
                continue
            Tr = np.array([[1, 0, -bx0], [0, 1, -by0], [0, 0, 1]], np.float64) @ T
            if np.allclose(Tr[:2, :2], np.eye(2)) and np.allclose(Tr[:2, 2], np.round(Tr[:2, 2])):
                # translation entière : copie exacte, sans rééchantillonnage
                tx, ty = int(round(Tr[0, 2])), int(round(Tr[1, 2]))
                warped = np.zeros((by1 - by0, bx1 - bx0, 4), np.float32)
                sx0, sy0, dx0, dy0 = max(0, -tx), max(0, -ty), max(0, tx), max(0, ty)
                ww, hh = min(w - sx0, warped.shape[1] - dx0), min(h - sy0, warped.shape[0] - dy0)
                if ww > 0 and hh > 0:
                    warped[dy0:dy0 + hh, dx0:dx0 + ww] = src[sy0:sy0 + hh, sx0:sx0 + ww]
            else:
                warped = cv2.warpAffine(src, Tr[:2], (bx1 - bx0, by1 - by0), flags=cv2.INTER_CUBIC,
                                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            alpha = np.clip(warped[..., 3:4], 0, 1)
            out[by0:by1, bx0:bx1] = warped[..., :3] + out[by0:by1, bx0:bx1] * (1 - alpha)
        return np.clip(out, 0, 255)

    def frame(self, t, plate=None, overlay=None):
        """Image recomposée (uint8) + version réduite pour les plans larges.
        overlay(comp) : effet ajouté sur la toile avant la caméra (ex. halo)."""
        comp = self.compose(t, 1.0, plate)
        if overlay is not None:
            comp = overlay(comp)
        comp = np.clip(comp, 0, 255).astype(np.uint8)
        small = cv2.resize(comp, (max(1, round(self.W * 0.6)), max(1, round(self.H * 0.6))), interpolation=cv2.INTER_AREA)
        return [(self.f, comp), (self.f * 0.6, small)]

    def _wave(self, src, wv, t, off, amp):
        h, w = src.shape[:2]
        f = self.fl
        _, tx, ty = getattr(self, 'canvas', (None, (1.0, 0.0, 0.0), None))[1]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        X, Y = (xx + off[0] - tx * self.f) / f, (yy + off[1] - ty * self.f) / f
        sx, sy = wv['dir']
        n = math.hypot(sx, sy)
        sx, sy = sx / n, sy / n
        rx, ry = wv['root']
        u = (X - rx) * sx + (Y - ry) * sy
        wgt = np.clip(np.sqrt((X - rx) ** 2 + (Y - ry) ** 2) / wv['length'], 0, 1) ** 0.8
        a = wv['amp'] * amp * f * wgt * np.sin(2 * math.pi * (u / wv['lam'] - wv['freq'] * t) + wv['ph'])
        return cv2.remap(src, xx + a * sy, yy - a * sx, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# ----------------------------------------------------------------- pipeline


def _background(rgb, hole, model, near):
    import segment
    return segment.reconstruct_background(rgb, hole, model, near)


def prepare_source(src_dir, name, stats):
    cfg = PARTS[name]
    raw = cv2.cvtColor(cv2.imread(os.path.join(src_dir, cfg['file'])), cv2.COLOR_BGR2RGB)
    rgb = rig.smooth_tones(raw)
    if stats is not None:
        rgb = rig.color_transfer(rgb, stats[name], {'A': .5, 'B': .4, 'C': .35, 'D': .35}[name])
    return raw, rgb


def build_all(src_dir, stats, models, out_root, only=None):
    """Segmente, reconstruit le fond et exporte les calques des 4 plans."""
    import segment
    man_path = os.path.join(out_root, '..', 'layer-manifest.json')
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    for name in PARTS:
        if only and name not in only:
            continue
        raw, rgb = prepare_source(src_dir, name, stats)
        matte = segment.character_matte(raw, os.path.join(models, 'isnet-anime.onnx'))
        ls = LayerSet(name).build(rgb, matte, os.path.join(models, 'lama_fp32.onnx'))
        manifest[name] = dict(source=PARTS[name]['file'], **ls.export(os.path.join(out_root, f'plan_{name}')))
        print(name, 'écart recomposition', manifest[name]['rebuild_mean_abs_diff'], flush=True)
    with open(man_path, 'w') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    return manifest


def load_all(root):
    return {name: LayerSet.load(name, os.path.join(root, f'plan_{name}')) for name in PARTS}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Découpe les 4 images en calques (PNG) + fond reconstruit.')
    ap.add_argument('--ref', required=True, help='vidéo de référence (palette)')
    ap.add_argument('--src', required=True)
    ap.add_argument('--models', required=True, help='dossier avec isnet-anime.onnx et lama_fp32.onnx')
    ap.add_argument('--out', required=True, help='ex. assets/layers')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    import render_edit
    build_all(a.src, render_edit.ref_color_stats(a.ref), a.models, a.out, a.only.split(',') if a.only else None)
