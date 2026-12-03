"""Découpage des personnages en calques PNG transparents et animation par calques.

Pour chaque image :
  1. un masque par partie du corps (polygone tracé à la main sur l'image),
     affiné par GrabCut (OpenCV) dans une bande étroite autour du contour ;
  2. un calque RGBA par partie (fond transparent, bord anti-crénelé) ;
  3. un fond où seules les bandes que le mouvement peut révéler sont
     reconstruites par inpainting (cv2.inpaint) ;
  4. une hiérarchie (parent), un pivot (articulation) et des keyframes.

Le rendu recompose les calques à chaque image (rotation / translation /
échelle autour du pivot, héritées du parent, + ondulation pour cheveux / tissu).
Coordonnées : pixels de l'image source d'origine.
"""
import json
import math
import os

import cv2
import numpy as np

import rig
from rig import dart, ease_io, sin

# ----------------------------------------------------------------- définitions des calques
# order : ordre d'empilement (1 = fond). parent : calque dont il hérite le mouvement.
# anim(τ) -> dict(rot=deg, dx=px, dy=px, sx=1, sy=1)   (τ = secondes depuis le début du plan)
# wave  : ondulation secondaire (cheveux, cape, queue)
# clip  : nom d'un masque qui limite le calque (iris dans l'œil)
# refine: affiner le contour avec GrabCut


def _pulse(t, hits, amp, dec=0.18):
    v = 0.0
    for h in hits:
        if t >= h:
            v += amp * math.exp(-(t - h) / dec) * math.cos(10 * (t - h))
    return v


PARTS = {
    'A': dict(file='img1_hat_crouch.jpg', scale=1.4, parts=[
        dict(name='cape', order=2, parent='torse', role='cape (arrière)', refine=True,
             poly=[(0, 545), (120, 520), (235, 560), (270, 690), (292, 1000), (262, 1270), (0, 1262)],
             pivot=(255, 580), anim=lambda t: dict(rot=1.6 * sin(t, 0.9, 0.5)),
             wave=dict(root=(255, 600), length=650, dir=(-0.25, 1), amp=6, lam=360, freq=1.6, ph=1.0)),
        dict(name='torse', order=3, parent=None, role='torse + jambes (respiration)', refine=True,
             poly=[(230, 470), (420, 420), (800, 420), (960, 430), (1030, 600), (1060, 900), (1200, 1000),
                   (1200, 1480), (980, 1300), (880, 1560), (860, 1851), (640, 1851), (650, 1500),
                   (560, 1390), (520, 1520), (300, 1520), (150, 1420), (170, 1230), (260, 1000), (240, 700)],
             pivot=(620, 1150),
             anim=lambda t: dict(sx=1 + 0.004 * sin(t, 0.9), sy=1 + 0.010 * sin(t, 0.9))),
        dict(name='bras_gauche', order=4, parent='torse', role='avant-bras + main (bâton)', refine=False,
             poly=[(318, 1240), (512, 1250), (532, 1510), (370, 1512)],
             pivot=(385, 1250), anim=lambda t: dict(rot=-3.2 * sin(t, 0.8, 0.4))),
        dict(name='bras_droit', order=5, parent='torse', role='bras droit (main sur le genou)', refine=False,
             poly=[(868, 440), (965, 425), (1012, 560), (1034, 720), (1026, 905), (845, 912), (838, 735), (878, 600)],
             pivot=(925, 465), anim=lambda t: dict(rot=2.4 * sin(t, 0.9, 1.2))),
        dict(name='cheveux', order=6, parent='tete', role='cheveux au vent', refine=True,
             poly=[(15, 288), (200, 270), (330, 290), (475, 322), (478, 470), (362, 568), (240, 528),
                   (120, 478), (30, 568), (0, 470)],
             pivot=(458, 400), anim=lambda t: dict(rot=2.6 * sin(t, 1.2)),
             wave=dict(root=(458, 400), length=420, dir=(-1, 0.12), amp=8, lam=230, freq=2.4, ph=0.0)),
        dict(name='tete', order=7, parent='torse', role='tête + chapeau', refine=True,
             circle=(592, 252, 246), poly=[(470, 380), (720, 380), (705, 478), (600, 500), (500, 478)],
             pivot=(600, 495), anim=lambda t: dict(rot=1.8 * sin(t, 0.75, 0.3) - 1.4 * ease_io(t / 0.4))),
    ]),
    'B': dict(file='img2_face.jpg', scale=1.3, parts=[
        dict(name='corps', order=2, parent=None, role='cou + manteau (respiration)', refine=False,
             poly=[(0, 1080), (330, 1000), (520, 1140), (700, 1200), (900, 1150), (1080, 1100),
                   (1080, 1617), (0, 1617)],
             pivot=(700, 1617), anim=lambda t: dict(sy=1 + 0.010 * sin(t, 0.8))),
        dict(name='tete', order=3, parent='corps', role='visage + chapeau', refine=False,
             poly=[(0, 0), (1080, 0), (1080, 440), (1000, 640), (1010, 900), (930, 1110), (760, 1200),
                   (560, 1150), (420, 1060), (330, 900), (0, 650)],
             pivot=(700, 1300), anim=lambda t: dict(rot=1.2 * sin(t, 0.45, 0.5))),
        dict(name='iris_gauche', order=4, parent='tete', role='iris gauche', refine=False,
             circle=(503, 633, 36), clip='oeil_gauche',
             pivot=(503, 633), anim=lambda t: dict(dx=-8 * dart(t, .32, .45, (.95, 1.15, .45)), dy=1.5 * dart(t, .32, .45))),
        dict(name='iris_droit', order=5, parent='tete', role='iris droit', refine=False,
             circle=(878, 617, 34), clip='oeil_droit',
             pivot=(878, 617), anim=lambda t: dict(dx=-8 * dart(t, .32, .45, (.95, 1.15, .45)), dy=1.5 * dart(t, .32, .45))),
        dict(name='pupille_monocle', order=6, parent='tete', role='pupille du monocle', refine=False,
             circle=(430, 796, 26), clip='monocle',
             pivot=(430, 796), anim=lambda t: dict(dx=-6 * dart(t, .34, .48, (.95, 1.15, .45)), dy=1.2 * dart(t, .34, .48))),
        dict(name='cheveux_gauche', order=7, parent='tete', role='mèches gauches', refine=True,
             poly=[(0, 640), (300, 615), (360, 760), (365, 1000), (335, 1560), (0, 1610)],
             pivot=(300, 650), anim=lambda t: dict(rot=1.4 * sin(t, 0.8)),
             wave=dict(root=(300, 650), length=750, dir=(-0.2, 1), amp=7, lam=300, freq=1.8, ph=0.0)),
        dict(name='cheveux_droite', order=8, parent='tete', role='mèches droites', refine=True,
             poly=[(905, 440), (1080, 440), (1080, 1400), (950, 1350), (985, 900)],
             pivot=(950, 450), anim=lambda t: dict(rot=-1.2 * sin(t, 0.9, 1)),
             wave=dict(root=(950, 450), length=720, dir=(0.15, 1), amp=6, lam=280, freq=2.0, ph=2.0)),
    ], clips={'oeil_gauche': dict(ellipse=(503, 635, 66, 27, -6)),
              'oeil_droit': dict(ellipse=(880, 620, 62, 25, -6)),
              'monocle': dict(ellipse=(445, 790, 70, 70, 0))}),
    'C': dict(file='img3_kneel.jpg', scale=2.0, parts=[
        dict(name='stand', order=2, parent=None, role='stand (dinosaure)', refine=True,
             poly=[(88, 560), (230, 555), (300, 600), (475, 632), (478, 676), (300, 672), (235, 700),
                   (150, 705), (85, 670)],
             pivot=(170, 630), anim=lambda t: dict(dx=0.6 * sin(t, 1.5, 1), dy=3.5 * sin(t, 1.5)),
             wave=dict(root=(170, 630), length=300, dir=(1, 0), amp=3, lam=120, freq=2.0, ph=0.4)),
        dict(name='corps', order=3, parent=None, role='torse + jambes (respiration)', refine=True,
             poly=[(235, 330), (330, 300), (420, 330), (470, 420), (470, 520), (560, 600), (590, 760),
                   (600, 900), (95, 905), (110, 820), (200, 760), (280, 620), (230, 470)],
             pivot=(340, 610), anim=lambda t: dict(sx=1 + 0.004 * sin(t, 0.9), sy=1 + 0.011 * sin(t, 0.9))),
        dict(name='avant_bras', order=4, parent='corps', role='avant-bras + gant', refine=True,
             poly=[(440, 515), (534, 535), (574, 616), (566, 734), (496, 734), (466, 644), (426, 560)],
             pivot=(455, 545), anim=lambda t: dict(rot=3.6 * sin(t, 0.8, 0.6))),
        dict(name='cheveux', order=5, parent='tete', role='cheveux arrière', refine=True,
             poly=[(245, 196), (330, 186), (404, 226), (394, 304), (302, 324), (252, 294)],
             pivot=(394, 262), anim=lambda t: dict(rot=2.0 * sin(t, 1.3)),
             wave=dict(root=(394, 262), length=150, dir=(-1, 0.35), amp=3.5, lam=90, freq=2.4, ph=0.0)),
        dict(name='tete', order=6, parent='corps', role='tête + casquette', refine=True,
             poly=[(330, 205), (385, 152), (480, 148), (532, 196), (528, 262), (470, 300), (440, 345),
                   (398, 348), (372, 300), (350, 260)],
             pivot=(392, 338), anim=lambda t: dict(rot=-3.0 * ease_io((t - 0.35) / 0.8) + 0.6 * sin(t, 1.1))),
    ]),
    'D': dict(file='img4_closeup.jpg', scale=3.6, parts=[
        dict(name='iris_droit', order=2, parent=None, role='iris (œil avec étincelle)', refine=False,
             circle=(383, 121, 22), clip='oeil_droit',
             pivot=(383, 121), anim=lambda t: dict(dx=-3.0 * dart(t, .45, .55), dy=0.6 * dart(t, .45, .55))),
        dict(name='iris_gauche', order=3, parent=None, role='iris (œil gauche)', refine=False,
             circle=(192, 132, 12), clip='oeil_gauche',
             pivot=(192, 132), anim=lambda t: dict(dx=-2.4 * dart(t, .45, .55), dy=0.5 * dart(t, .45, .55))),
        dict(name='meches', order=4, parent=None, role='mèches devant le visage', refine=True,
             poly=[(92, 90), (245, 96), (336, 196), (350, 252), (302, 306), (198, 284), (126, 244), (86, 160)],
             exclude=[(194, 133, 34, 20, -8)],
             pivot=(95, 118), anim=lambda t: dict(rot=1.6 * sin(t, 1.0)),
             wave=dict(root=(95, 118), length=260, dir=(1, 0.6), amp=3.2, lam=120, freq=2.0, ph=0.0)),
        dict(name='onomatopee_droite', order=5, parent=None, role='onomatopée ドド (droite)', sfx=True,
             box=(590, 195, 736, 395),
             pivot=(668, 300), anim=lambda t: dict(sx=1 + _pulse(t, [0.0, 0.667], 0.12),
                                                  sy=1 + _pulse(t, [0.0, 0.667], 0.12))),
        dict(name='onomatopee_gauche', order=6, parent=None, role='onomatopée ドド (gauche)', sfx=True,
             box=(0, 225, 95, 395),
             pivot=(45, 310), anim=lambda t: dict(sx=1 + _pulse(t, [0.05, 0.7], 0.10),
                                                 sy=1 + _pulse(t, [0.05, 0.7], 0.10))),
    ], clips={'oeil_droit': dict(ellipse=(386, 123, 46, 16, -12)),
              'oeil_gauche': dict(ellipse=(194, 133, 24, 11, -8))}),
}


# ----------------------------------------------------------------- masques


def _shape_mask(shape, part):
    m = np.zeros(shape, np.uint8)
    if 'poly' in part:
        cv2.fillPoly(m, [np.array(part['poly'], np.int32)], 255, cv2.LINE_AA)
    if 'circle' in part:
        x, y, r = part['circle']
        cv2.circle(m, (x, y), r, 255, -1, cv2.LINE_AA)
    if 'ellipse' in part:
        x, y, a, b, ang = part['ellipse']
        cv2.ellipse(m, (x, y), (a, b), ang, 0, 360, 255, -1, cv2.LINE_AA)
    return (m > 127).astype(np.uint8) * 255


def _grabcut(bgr, m, band):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1, 2 * band + 1))
    inner, outer = cv2.erode(m, k), cv2.dilate(m, k)
    x, y, w, h = cv2.boundingRect(outer)
    sub = bgr[y:y + h, x:x + w]
    g = np.full((h, w), cv2.GC_BGD, np.uint8)
    g[outer[y:y + h, x:x + w] > 0] = cv2.GC_PR_BGD
    g[m[y:y + h, x:x + w] > 0] = cv2.GC_PR_FGD
    g[inner[y:y + h, x:x + w] > 0] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(sub, g, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return m
    out = np.zeros_like(m)
    out[y:y + h, x:x + w] = np.where((g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD), 255, 0)
    out = cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return np.maximum(out, inner)


def _sfx_mask(rgb, box):
    """Onomatopée : remplissage clair (blanc / cyan) + son contour noir."""
    x0, y0, x1, y1 = box
    sub = rgb[y0:y1, x0:x1].astype(np.int16)
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    light = ((g > 170) & (b > 160) & (r < 235) & (g - r > 25)) | ((r > 215) & (g > 215) & (b > 215))
    light = light.astype(np.uint8) * 255
    light = cv2.morphologyEx(light, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(light)
    keep = np.zeros_like(light)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 25:
            keep[lab == i] = 255
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))   # + contour noir
    m = np.zeros(rgb.shape[:2], np.uint8)
    m[y0:y1, x0:x1] = keep
    return m


# ----------------------------------------------------------------- construction


class LayerSet:
    def __init__(self, name, rgb):
        cfg = PARTS[name]
        self.name = name
        self.rgb = rgb
        self.h, self.w = rgb.shape[:2]
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        self.clips = {k: _shape_mask((self.h, self.w), v) for k, v in cfg.get('clips', {}).items()}
        self.parts = []
        for p in sorted(cfg['parts'], key=lambda q: q['order']):
            if p.get('sfx'):
                m = _sfx_mask(rgb, p['box'])
            else:
                m = _shape_mask((self.h, self.w), p)
                if p.get('refine'):
                    m = _grabcut(bgr, m, band=max(4, int(min(self.w, self.h) * 0.008)))
            for (ex, ey, ea, eb, ang) in p.get('exclude', []):
                cv2.ellipse(m, (ex, ey), (ea, eb), ang, 0, 360, 0, -1, cv2.LINE_AA)
            if p.get('clip'):
                m = np.minimum(m, self.clips[p['clip']])
            self.parts.append(dict(p, mask=m))
        self.base = self._make_base()

    def _make_base(self):
        """Fond : bandes révélables reconstruites (inpainting), le reste intact."""
        band = np.zeros((self.h, self.w), np.uint8)
        r = max(3, int(min(self.w, self.h) * 0.012))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        for p in self.parts:
            m = p['mask']
            if p.get('clip'):            # iris : on reconstruit tout l'iris (blanc de l'œil)
                band = np.maximum(band, cv2.dilate(m, np.ones((3, 3), np.uint8)))
            elif p.get('sfx'):           # onomatopée : tout l'emplacement
                band = np.maximum(band, cv2.dilate(m, np.ones((3, 3), np.uint8)))
            else:
                band = np.maximum(band, cv2.subtract(cv2.dilate(m, np.ones((3, 3), np.uint8)), cv2.erode(m, k)))
        bgr = cv2.cvtColor(self.rgb, cv2.COLOR_RGB2BGR)
        out = cv2.inpaint(bgr, band, max(3, r // 2), cv2.INPAINT_TELEA)
        return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)

    def rgba(self, p):
        a = cv2.GaussianBlur(p['mask'], (0, 0), 0.7)
        return np.dstack([self.rgb, a])

    # ------------------------------------------------------------- export

    def export(self, out_dir, fps=60, dur=1.3):
        os.makedirs(out_dir, exist_ok=True)
        files = []
        cv2.imwrite(os.path.join(out_dir, '01_fond.png'), cv2.cvtColor(self.base, cv2.COLOR_RGB2BGR))
        files.append(dict(file='01_fond.png', order=1, name='fond', role='arrière-plan (zones révélées reconstruites)',
                          parent=None, pivot_px=None))
        for i, p in enumerate(self.parts, start=2):
            fn = f'{i:02d}_{p["name"]}.png'
            cv2.imwrite(os.path.join(out_dir, fn), cv2.cvtColor(self.rgba(p), cv2.COLOR_RGBA2BGRA))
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
                              alpha_coverage_pct=round(100 * float((p['mask'] > 127).mean()), 2)))
        # aperçu recomposé
        comp = self.compose(0.0, 0.0).astype(np.uint8)
        cv2.imwrite(os.path.join(out_dir, '00_apercu_recompose.png'), cv2.cvtColor(comp, cv2.COLOR_RGB2BGR))
        diff = float(np.abs(comp.astype(np.int16) - self.rgb.astype(np.int16)).mean())
        return dict(canvas=[self.w, self.h], layers=files, rebuild_mean_abs_diff=round(diff, 3))

    # ------------------------------------------------------------- animation

    def prepare(self, f):
        """Pré-calcule les calques à l'échelle de travail f."""
        self.f = f
        W, H = round(self.w * f), round(self.h * f)
        self.W, self.H = W, H

        def up(img):
            u = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4 if f > 1 else cv2.INTER_AREA)
            if f > 1.3:
                bl = cv2.GaussianBlur(u, (0, 0), 0.55 * f)
                u = cv2.addWeighted(u, 1.6, bl, -0.6, 0)
            return u

        self.base_w = up(self.base).astype(np.float32)
        self.layers_w = []
        for p in self.parts:
            rgb = up(self.rgb).astype(np.float32) if not self.layers_w else self._rgb_w
            self._rgb_w = rgb
            a = cv2.resize(cv2.GaussianBlur(p['mask'], (0, 0), 0.7), (W, H), interpolation=cv2.INTER_LINEAR)
            a = a.astype(np.float32) / 255
            x, y, w, h = cv2.boundingRect((a > 0.003).astype(np.uint8))
            m = int(0.15 * max(w, h)) + 8
            x0, y0 = max(0, x - m), max(0, y - m)
            x1, y1 = min(W, x + w + m), min(H, y + h + m)
            pre = np.dstack([rgb[y0:y1, x0:x1] * a[y0:y1, x0:x1, None], a[y0:y1, x0:x1]])
            clip = None
            if p.get('clip'):
                c = cv2.resize(self.clips[p['clip']], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
                clip = cv2.GaussianBlur(c, (0, 0), 0.8 * f)
            self.layers_w.append(dict(p=p, pre=pre, off=(x0, y0), clip=clip))
        del self._rgb_w

    def _local(self, p, t, amp):
        a = dict(rot=0.0, dx=0.0, dy=0.0, sx=1.0, sy=1.0)
        a.update(p['anim'](t))
        f = self.f
        px, py = p['pivot'][0] * f, p['pivot'][1] * f
        th = math.radians(a['rot'] * amp)
        sx, sy = 1 + (a['sx'] - 1) * amp, 1 + (a['sy'] - 1) * amp
        c, s = math.cos(th), math.sin(th)
        A = np.array([[c * sx, -s * sy], [s * sx, c * sy]])
        tvec = np.array([px + a['dx'] * f * amp, py + a['dy'] * f * amp]) - A @ np.array([px, py])
        M = np.eye(3)
        M[:2, :2], M[:2, 2] = A, tvec
        return M

    def compose(self, t, amp=1.0, f=None):
        """Recompose l'image au temps t (secondes du plan). amp=0 -> pose de repos.
        Sans prepare() : à l'échelle d'origine (pour l'aperçu)."""
        if f is None and not hasattr(self, 'layers_w'):
            self.prepare(1.0)
        local = {L['p']['name']: self._local(L['p'], t, amp) for L in self.layers_w}
        parent = {L['p']['name']: L['p']['parent'] for L in self.layers_w}
        world = {}

        def wm(n):
            if n not in world:
                world[n] = local[n] if not parent[n] else wm(parent[n]) @ local[n]
            return world[n]

        out = self.base_w.copy()
        for L in self.layers_w:
            p = L['p']
            M = wm(p['name'])
            x0, y0 = L['off']
            T = M @ np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1]], np.float64)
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
            warped = cv2.warpAffine(src, Tr[:2], (bx1 - bx0, by1 - by0), flags=cv2.INTER_CUBIC,
                                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            alpha = np.clip(warped[..., 3:4], 0, 1)
            col = warped[..., :3]
            if L['clip'] is not None:
                c = L['clip'][by0:by1, bx0:bx1, None]
                alpha = alpha * c
                col = col * c
            roi = out[by0:by1, bx0:bx1]
            out[by0:by1, bx0:bx1] = col + roi * (1 - alpha)
        return np.clip(out, 0, 255)

    def frame(self, t):
        """Image recomposée (uint8) + version réduite pour les plans larges."""
        comp = self.compose(t, 1.0, f=self.f).astype(np.uint8)
        small = cv2.resize(comp, (max(1, round(self.W * 0.6)), max(1, round(self.H * 0.6))), interpolation=cv2.INTER_AREA)
        return [(self.f, comp), (self.f * 0.6, small)]

    def _wave(self, src, wv, t, off, amp):
        h, w = src.shape[:2]
        f = self.f
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        X, Y = (xx + off[0]) / f, (yy + off[1]) / f
        sx, sy = wv['dir']
        n = math.hypot(sx, sy)
        sx, sy = sx / n, sy / n
        rx, ry = wv['root']
        u = (X - rx) * sx + (Y - ry) * sy
        wgt = np.clip(np.sqrt((X - rx) ** 2 + (Y - ry) ** 2) / wv['length'], 0, 1) ** 0.8
        a = wv['amp'] * amp * f * wgt * np.sin(2 * math.pi * (u / wv['lam'] - wv['freq'] * t) + wv['ph'])
        return cv2.remap(src, xx + a * sy, yy - a * sx, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def build_all(src_dir, stats, out_root=None):
    """Construit (et exporte si out_root) les calques des 4 plans."""
    res, manifest = {}, {}
    for name, cfg in PARTS.items():
        rgb = cv2.cvtColor(cv2.imread(os.path.join(src_dir, cfg['file'])), cv2.COLOR_BGR2RGB)
        rgb = rig.smooth_tones(rgb)
        if stats is not None:
            rgb = rig.color_transfer(rgb, stats[name], {'A': .5, 'B': .4, 'C': .35, 'D': .35}[name])
        ls = LayerSet(name, rgb)
        if out_root:
            manifest[name] = dict(source=cfg['file'], **ls.export(os.path.join(out_root, f'plan_{name}')))
        res[name] = ls
    if out_root:
        with open(os.path.join(out_root, '..', 'layer-manifest.json'), 'w') as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1)
    return res, manifest
