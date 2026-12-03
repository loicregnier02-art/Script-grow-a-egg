"""Animation des personnages par parties du corps (déformation type « marionnette »).

Chaque partie (tête, bras, iris, mèches, cape, torse) a un masque doux dans
l'image source et un mouvement : rotation autour d'une articulation, translation,
respiration (échelle) ou ondulation (cheveux / tissu). Les déplacements sont
additionnés en un champ D(x, y, t) appliqué au moment de l'échantillonnage,
sans trou ni découpe visible.

Coordonnées : pixels de l'image source d'origine.
"""
import math

import cv2
import numpy as np

G = 0.5          # résolution de la grille de déformation (fraction de l'original)


def ease_io(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ----------------------------------------------------------------- masques


def ellipse(cx, cy, rx, ry, ang=0.0, feather=10):
    return ('E', cx, cy, rx, ry, ang, feather)


def poly(pts, feather=10):
    return ('P', pts, feather)


def build_mask(spec, w, h):
    W, H = int(math.ceil(w * G)), int(math.ceil(h * G))
    m = np.zeros((H, W), np.float32)
    if spec[0] == 'E':
        _, cx, cy, rx, ry, ang, fe = spec
        cv2.ellipse(m, (int(cx * G), int(cy * G)), (max(1, int(rx * G)), max(1, int(ry * G))),
                    ang, 0, 360, 1.0, -1, cv2.LINE_AA)
    else:
        _, pts, fe = spec
        cv2.fillPoly(m, [np.array([[x * G, y * G] for x, y in pts], np.int32)], 1.0, cv2.LINE_AA)
    s = max(0.5, fe * G / 2)
    return cv2.GaussianBlur(m, (0, 0), s)


# ----------------------------------------------------------------- contrôles
# rot    : pivot, angle(τ) en degrés
# trans  : vecteur(τ)
# breath : pivot, (sx(τ), sy(τ))
# wave   : racine, direction de la mèche, amplitude, longueur d'onde, fréquence, phase


def C(kind, mask, **kw):
    return dict(kind=kind, mask=mask, **kw)


def dart(t, t0, t1, back=None):
    """Regard qui se déplace (0 -> 1 vite) puis revient partiellement."""
    v = ease_io((t - t0) / max(1e-3, t1 - t0))
    if back:
        b0, b1, lvl = back
        v = v - (1 - lvl) * ease_io((t - b0) / max(1e-3, b1 - b0))
    return v


def sin(t, f, ph=0.0):
    return math.sin(2 * math.pi * f * t + ph)


RIGS = {
    # Personnage accroupi au chapeau (plan A, 1,28 s)
    'A': [
        C('wave', poly([(20, 290), (200, 275), (330, 295), (470, 325), (475, 470), (360, 565),
                        (240, 525), (120, 475), (30, 565), (0, 470)], 28),
          root=(455, 400), length=420, dir=(-1, 0.12), amp=8, lam=230, freq=2.4, ph=0.0),
        C('wave', poly([(0, 560), (150, 540), (265, 700), (285, 1000), (255, 1265), (0, 1255)], 34),
          root=(265, 600), length=650, dir=(-0.25, 1), amp=7, lam=360, freq=1.6, ph=1.0),
        C('rot', ellipse(600, 255, 265, 255, 0, 34), pivot=(600, 500),
          angle=lambda t: 1.3 * sin(t, 0.75, 0.3) - 0.6 * ease_io(t / 0.4)),
        C('rot', poly([(835, 705), (1015, 690), (1030, 905), (850, 910)], 26), pivot=(990, 715),
          angle=lambda t: 2.4 * sin(t, 0.9, 1.2)),
        C('rot', poly([(325, 1245), (505, 1255), (525, 1505), (375, 1505)], 26), pivot=(385, 1250),
          angle=lambda t: -2.2 * sin(t, 0.8, 0.4)),
        C('breath', ellipse(625, 760, 330, 330, 0, 70), pivot=(620, 1100),
          s=lambda t: (1 + 0.004 * sin(t, 0.9), 1 + 0.010 * sin(t, 0.9))),
    ],
    # Visage au monocle (plan B, 1,33 s) : regard, tête, mèches
    'B': [
        C('trans', ellipse(505, 636, 60, 22, -6, 6), vec=lambda t: (-7 * dart(t, .32, .45, (.95, 1.15, .45)), 1.2 * dart(t, .32, .45))),
        C('trans', ellipse(880, 621, 56, 21, -6, 6), vec=lambda t: (-7 * dart(t, .32, .45, (.95, 1.15, .45)), 1.2 * dart(t, .32, .45))),
        C('trans', ellipse(430, 795, 28, 28, 0, 5), vec=lambda t: (-5 * dart(t, .34, .48, (.95, 1.15, .45)), 1.0 * dart(t, .34, .48))),
        C('rot', ellipse(650, 700, 560, 720, 0, 90), pivot=(700, 1350),
          angle=lambda t: 0.9 * sin(t, 0.45, 0.5)),
        C('wave', poly([(0, 640), (330, 620), (365, 1000), (335, 1560), (0, 1610)], 32),
          root=(300, 650), length=750, dir=(-0.2, 1), amp=7, lam=300, freq=1.8, ph=0.0),
        C('wave', poly([(900, 440), (1080, 440), (1080, 1400), (950, 1350), (980, 900)], 26),
          root=(950, 450), length=720, dir=(0.15, 1), amp=6, lam=280, freq=2.0, ph=2.0),
        C('wave', poly([(740, 1180), (1080, 1150), (1080, 1360), (740, 1345)], 20),
          root=(1080, 1250), length=340, dir=(-1, 0.3), amp=6, lam=200, freq=2.2, ph=0.7),
        C('breath', ellipse(700, 1450, 450, 260, 0, 60), pivot=(700, 1617),
          s=lambda t: (1.0, 1 + 0.010 * sin(t, 0.8))),
    ],
    # Personnage agenouillé (plan C, 1,30 s) : tête qui se relève, avant-bras, cheveux, stand
    'C': [
        C('rot', ellipse(447, 255, 108, 98, 0, 18), pivot=(392, 338),
          angle=lambda t: -2.2 * ease_io((t - 0.35) / 0.8) + 0.5 * sin(t, 1.1)),
        C('wave', poly([(248, 198), (330, 188), (402, 228), (392, 302), (302, 322), (255, 292)], 14),
          root=(392, 262), length=150, dir=(-1, 0.35), amp=3.5, lam=90, freq=2.4, ph=0.0),
        C('rot', poly([(443, 518), (532, 538), (572, 618), (562, 732), (498, 732), (468, 642), (428, 562)], 14),
          pivot=(455, 545), angle=lambda t: 2.8 * sin(t, 0.8, 0.6)),
        C('trans', ellipse(168, 625, 98, 72, 0, 22), vec=lambda t: (0.6 * sin(t, 1.5, 1), 3.5 * sin(t, 1.5))),
        C('wave', poly([(225, 628), (475, 638), (475, 672), (225, 668)], 12),
          root=(470, 650), length=250, dir=(-1, 0), amp=3, lam=120, freq=2.0, ph=0.4),
        C('breath', ellipse(340, 470, 125, 145, 0, 30), pivot=(340, 600),
          s=lambda t: (1 + 0.004 * sin(t, 0.9), 1 + 0.011 * sin(t, 0.9))),
    ],
    # Gros plan visage + onomatopée (plan D, 1,2 s) : mèches sur le visage, regard, tête
    'D': [
        C('wave', poly([(95, 92), (245, 98), (335, 198), (348, 252), (300, 305), (200, 282), (128, 242), (88, 160)], 12),
          root=(95, 118), length=260, dir=(1, 0.6), amp=3.2, lam=120, freq=2.0, ph=0.0),
        C('trans', ellipse(385, 122, 40, 14, -12, 3), vec=lambda t: (-2.6 * dart(t, .45, .55), 0.5 * dart(t, .45, .55))),
        C('trans', ellipse(195, 132, 22, 10, -8, 2), vec=lambda t: (-2.2 * dart(t, .45, .55), 0.4 * dart(t, .45, .55))),
        C('rot', ellipse(330, 200, 330, 235, 0, 45), pivot=(350, 414),
          angle=lambda t: 0.7 * sin(t, 0.5, 0.2)),
    ],
}

SPARKLE = {'D': (455, 78)}   # étincelle de l'image 4 (scintillement)


class Rig:
    def __init__(self, name, w, h):
        self.w, self.h = w, h
        self.ctrl = RIGS.get(name, [])
        Hc, Wc = int(math.ceil(h * G)), int(math.ceil(w * G))
        yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32)
        self.px, self.py = xx / G, yy / G          # coordonnées d'origine de la grille
        self.masks = [build_mask(c['mask'], w, h) for c in self.ctrl]
        self.wave_w = []
        for c, m in zip(self.ctrl, self.masks):
            if c['kind'] == 'wave':
                rx, ry = c['root']
                d = np.sqrt((self.px - rx) ** 2 + (self.py - ry) ** 2) / c['length']
                self.wave_w.append(m * np.clip(d, 0, 1) ** 0.8)
            else:
                self.wave_w.append(None)

    def field(self, t):
        """Champ de déplacement (dx, dy) en pixels d'origine sur la grille G."""
        dx = np.zeros_like(self.px)
        dy = np.zeros_like(self.px)
        for c, m, ww in zip(self.ctrl, self.masks, self.wave_w):
            k = c['kind']
            if k == 'rot':
                th = math.radians(c['angle'](t))
                cx, cy = c['pivot']
                X, Y = self.px - cx, self.py - cy
                ux = X * math.cos(th) - Y * math.sin(th) - X
                uy = X * math.sin(th) + Y * math.cos(th) - Y
                dx += m * ux
                dy += m * uy
            elif k == 'trans':
                vx, vy = c['vec'](t)
                dx += m * vx
                dy += m * vy
            elif k == 'breath':
                sx, sy = c['s'](t)
                cx, cy = c['pivot']
                dx += m * (sx - 1) * (self.px - cx)
                dy += m * (sy - 1) * (self.py - cy)
            elif k == 'wave':
                sx, sy = c['dir']
                n = math.hypot(sx, sy)
                sx, sy = sx / n, sy / n
                u = (self.px - c['root'][0]) * sx + (self.py - c['root'][1]) * sy
                ph = 2 * math.pi * (u / c['lam'] - c['freq'] * t) + c['ph']
                a = c['amp'] * ww * np.sin(ph).astype(np.float32)
                dx += a * -sy
                dy += a * sx
        return dx, dy


# ----------------------------------------------------------------- look (qualité)


def smooth_tones(rgb):
    """Atténue la trame manga (points / hachures fines) en gardant les contours."""
    out = cv2.bilateralFilter(rgb, d=0, sigmaColor=28, sigmaSpace=2.2)
    return out


def lab_stats(rgb):
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32).reshape(-1, 3)
    return lab.mean(0), lab.std(0) + 1e-3


def color_transfer(rgb, ref_stats, alpha):
    """Rapproche la palette (Lab moyenne/écart-type) de celle du plan de référence."""
    mu_r, sd_r = ref_stats
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    mu_s, sd_s = lab.reshape(-1, 3).mean(0), lab.reshape(-1, 3).std(0) + 1e-3
    sd_ratio = np.clip(sd_r / sd_s, 0.6, 1.6)
    t = (lab - mu_s) * sd_ratio + mu_r
    t[..., 0] = lab[..., 0] + (t[..., 0] - lab[..., 0]) * 0.5     # luminance : transfert modéré
    out = lab + (t - lab) * alpha
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
