"""ink.py - moteur de traits "a la main" (numpy + Pillow uniquement).

Principe : comme un moteur de pinceau (Krita), un trait = une suite de *dabs*
(tampons ronds) le long d'une courbe lissee, avec une epaisseur variable
(pression). Les traits sont accumules dans un masque, puis composes avec une
couleur, une opacite et une texture de papier (crayon) ou en aplat (encre).

Toutes les coordonnees sont en pixels du canevas de travail (supersample).
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# --------------------------------------------------------------------------
# Courbes
# --------------------------------------------------------------------------

def catmull_rom(pts, n=10, closed=False):
    """Courbe lisse passant par tous les points (Catmull-Rom uniforme)."""
    P = np.asarray(pts, dtype=float)
    if len(P) < 2:
        return P
    if len(P) == 2:
        t = np.linspace(0, 1, max(2, n))[:, None]
        return P[0] * (1 - t) + P[1] * t
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    t2, t3 = t * t, t * t * t
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t
                          + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out = np.vstack(out)
    if not closed:
        out = np.vstack([out, P[-2]])
    return out


def resample(path, step):
    """Re-echantillonne une polyligne a pas constant (en px)."""
    P = np.asarray(path, float)
    if len(P) < 2:
        return P
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    if L[-1] < 1e-6:
        return P[:1]
    n = max(2, int(L[-1] / max(step, 0.25)) + 1)
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])], 1)


def path_normals(P, closed=False):
    P = np.asarray(P, float)
    if closed:
        d = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return n


def smooth_closed(P, win=5, iters=2):
    P = np.asarray(P, float)
    for _ in range(iters):
        acc = np.zeros_like(P)
        for k in range(-(win // 2), win // 2 + 1):
            acc += np.roll(P, k, 0)
        P = acc / win
    return P


# --------------------------------------------------------------------------
# Profils de pression
# --------------------------------------------------------------------------

def taper(n, start=0.15, end=0.25, floor=0.05):
    """Profil d'epaisseur 0..1 : attaque fine, plein, sortie fine."""
    t = np.linspace(0, 1, n)
    a = np.clip(t / max(start, 1e-6), 0, 1) if start > 0 else np.ones(n)
    b = np.clip((1 - t) / max(end, 1e-6), 0, 1) if end > 0 else np.ones(n)
    prof = np.sin(a * np.pi / 2) * np.sin(b * np.pi / 2)
    return floor + (1 - floor) * prof


def wobble(n, amp=0.12, seed=0, freq=3.0):
    """Variation basse frequence de pression (main humaine)."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, n)
    ph = rng.uniform(0, 2 * np.pi, 3)
    w = (np.sin(2 * np.pi * freq * t + ph[0]) * 0.6
         + np.sin(2 * np.pi * freq * 2.3 * t + ph[1]) * 0.3
         + np.sin(2 * np.pi * freq * 0.5 * t + ph[2]) * 0.1)
    return 1 + amp * w


# --------------------------------------------------------------------------
# Canevas / couches
# --------------------------------------------------------------------------

def paper_grain(h, w, seed=1, scale=1.0):
    """Texture de grain (0..1) pour le rendu crayon."""
    rng = np.random.default_rng(seed)
    g = rng.random((h, w)).astype(np.float32)
    img = Image.fromarray((g * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.6 * scale))
    g = np.asarray(img, np.float32) / 255.0
    g = (g - g.min()) / (g.max() - g.min() + 1e-6)
    return g


class StrokeMask:
    """Masque de traits (L) ; on y tamponne des dabs ronds."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new("L", (w, h), 0)
        self.draw = ImageDraw.Draw(self.img)
        self.log = []      # traits enregistres (pour rejouer dans Krita via MCP)
        self.fills = []    # formes pleines enregistrees

    def stroke(self, path, width, pressure=None, closed=False, spacing=0.25,
               smooth=True, n_sub=8):
        """Trace un trait. width = epaisseur max (px) ; pressure = profil 0..1
        (meme longueur que le chemin re-echantillonne, ou callable(t))."""
        P = np.asarray(path, float)
        if len(P) < 2:
            return
        if smooth and len(P) >= 3:
            P = catmull_rom(P, n=n_sub, closed=closed)
        if closed:
            P = np.vstack([P, P[:1]])
        P = resample(P, max(0.35, width * spacing))
        n = len(P)
        if pressure is None:
            pr = np.ones(n)
        elif callable(pressure):
            pr = np.asarray(pressure(np.linspace(0, 1, n)), float)
        else:
            src = np.asarray(pressure, float)
            pr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(src)), src)
        r = np.maximum(0.25, width * pr / 2.0)
        self.log.append((P.copy(), np.clip(pr, 0, 1), float(width)))
        d = self.draw
        for (x, y), rr in zip(P, r):
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=255)

    def polygon(self, pts, fill=255):
        pts = [tuple(map(float, p)) for p in np.asarray(pts)]
        if len(pts) >= 3:
            self.fills.append(np.asarray(pts, float))
            self.draw.polygon(pts, fill=fill)

    def array(self):
        return np.asarray(self.img, np.float32) / 255.0


def new_layer(w, h):
    return np.zeros((h, w, 4), np.float32)


def comp_over(dst, rgb, alpha):
    """Compose une couleur (rgb 0..1 ou image HxWx3) avec un alpha HxW sur dst RGBA (premultiplie non)."""
    a = np.clip(alpha, 0, 1)[..., None]
    rgb = np.asarray(rgb, np.float32)
    if rgb.ndim == 1:
        rgb = rgb[None, None, :]
    da = dst[..., 3:4]
    out_a = a + da * (1 - a)
    dst[..., :3] = (rgb * a + dst[..., :3] * da * (1 - a)) / np.maximum(out_a, 1e-6)
    dst[..., 3:4] = out_a
    return dst


def layer_over(dst, src):
    return comp_over(dst, src[..., :3], src[..., 3])


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def to_image(layer, bg=None):
    arr = layer.copy()
    if bg is not None:
        base = np.ones_like(arr)
        base[..., :3] = hexrgb(bg) if isinstance(bg, str) else bg
        arr = layer_over(base, arr)
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")


def downsample(img, factor):
    if factor == 1:
        return img
    return img.resize((img.width // factor, img.height // factor), Image.LANCZOS)


# --------------------------------------------------------------------------
# Remplissages "crayon de couleur" (indications d'ombre du genga)
# --------------------------------------------------------------------------

def pencil_fill(mask, color, grain, angle=-35, spacing=3.0, opacity=0.75, seed=0):
    """Remplissage hachure au crayon de couleur, comme les zones d'ombre
    coloriees a la main sur un genga. Retourne une couche RGBA."""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = xx * math.cos(a) + yy * math.sin(a)
    rng = np.random.default_rng(seed)
    jitter = rng.uniform(0, spacing)
    hatch = 0.5 + 0.5 * np.cos(2 * np.pi * (u + jitter) / spacing)
    tex = np.clip(0.55 + 0.45 * hatch * (0.6 + 0.4 * grain), 0, 1)
    alpha = mask.astype(np.float32) * tex * opacity
    lay = new_layer(w, h)
    return comp_over(lay, hexrgb(color) if isinstance(color, str) else color, alpha)


def hatch_lines(mask, spacing, angle, width_px, color, grain=None, opacity=1.0):
    """Hachures nettes a l'encre (ombres 'gekiga') dans un masque."""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = xx * math.cos(a) + yy * math.sin(a)
    m = np.abs(((u / spacing) % 1.0) - 0.5) * spacing
    line = np.clip((width_px / 2 + 0.5 - m), 0, 1)
    alpha = line * mask.astype(np.float32) * opacity
    if grain is not None:
        alpha *= 0.8 + 0.2 * grain
    lay = new_layer(w, h)
    return comp_over(lay, hexrgb(color) if isinstance(color, str) else color, alpha)


# --------------------------------------------------------------------------
# Morphologie simple sur masques booleens (sans scipy)
# --------------------------------------------------------------------------

def shift(mask, dx, dy, fill=False):
    """Echantillonne mask en (x-dx, y-dy) : le contenu se deplace de (dx,dy)."""
    dx, dy = int(round(dx)), int(round(dy))
    h, w = mask.shape
    out = np.full_like(mask, fill)
    xs0, xs1 = max(0, -dx), min(w, w - dx)
    ys0, ys1 = max(0, -dy), min(h, h - dy)
    if xs1 > xs0 and ys1 > ys0:
        out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = mask[ys0:ys1, xs0:xs1]
    return out


def dilate(mask, r):
    img = Image.fromarray((mask * 255).astype(np.uint8))
    k = int(r) * 2 + 1
    return np.asarray(img.filter(ImageFilter.MaxFilter(k if k % 2 else k + 1))) > 127


def erode(mask, r):
    img = Image.fromarray((mask * 255).astype(np.uint8))
    k = int(r) * 2 + 1
    return np.asarray(img.filter(ImageFilter.MinFilter(k if k % 2 else k + 1))) > 127


def blur(arr, radius):
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255.0


def shade_crescent(mask, light, d):
    """Ombre portee 'propre' (cel) : pixels du masque dont le voisin situe a d px
    *a l'oppose* de la lumiere est hors du masque. light = vecteur 2D vers la lumiere."""
    lx, ly = light
    away = shift(mask, lx * d, ly * d, fill=False)  # contenu pousse vers la lumiere
    return mask & ~away


# --------------------------------------------------------------------------
# Contour d'un masque (trace de Moore) -> polyligne fermee
# --------------------------------------------------------------------------

_NB = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def trace_outer(mask, max_steps=400000):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    y0, x0 = ys.min(), xs.min()
    y1, x1 = ys.max(), xs.max()
    sub = np.zeros((y1 - y0 + 3, x1 - x0 + 3), bool)
    sub[1:-1, 1:-1] = mask[y0:y1 + 1, x0:x1 + 1]
    sy, sx = np.nonzero(sub)
    i = np.lexsort((sx, sy))[0]
    start = (int(sx[i]), int(sy[i]))
    back = (start[0] - 1, start[1])
    cur = start
    pts = [cur]
    first_back = back
    for _ in range(max_steps):
        dx, dy = back[0] - cur[0], back[1] - cur[1]
        di = _NB.index((dx, dy))
        nxt = None
        for k in range(1, 9):
            idx = (di + k) % 8
            nx, ny = cur[0] + _NB[idx][0], cur[1] + _NB[idx][1]
            if sub[ny, nx]:
                nxt = (nx, ny)
                pb = _NB[(idx - 1) % 8]
                back = (cur[0] + pb[0], cur[1] + pb[1])
                break
        if nxt is None:
            break
        cur = nxt
        if cur == start and back == first_back:
            break
        pts.append(cur)
        if len(pts) > 3 and cur == start:
            break
    P = np.array(pts, float)
    P[:, 0] += x0 - 1
    P[:, 1] += y0 - 1
    return P


def contour_path(mask, step=3.0, smooth_win=5):
    P = trace_outer(mask)
    if P is None or len(P) < 8:
        return None
    P = P[::2]
    P = smooth_closed(P, win=smooth_win, iters=2)
    P = resample(np.vstack([P, P[:1]]), step)[:-1]
    return P


# --------------------------------------------------------------------------
# Texte manuscrit (numeros de cellules, notes) + reperes de timing
# --------------------------------------------------------------------------

_FONT_CACHE = {}


def font(size):
    size = int(size)
    if size not in _FONT_CACHE:
        try:
            _FONT_CACHE[size] = ImageFont.load_default(size=size)
        except TypeError:
            _FONT_CACHE[size] = ImageFont.load_default()
    return _FONT_CACHE[size]


def hand_text(img, xy, text, size, color=(60, 60, 75), angle=-4):
    """Ecrit un texte legerement incline (aspect note au crayon)."""
    f = font(size)
    bbox = f.getbbox(text)
    tw, th = bbox[2] - bbox[0] + 8, bbox[3] - bbox[1] + 8
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((4 - bbox[0], 4 - bbox[1]), text, font=f, fill=color + (230,))
    tile = tile.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(tile, (int(xy[0]), int(xy[1])))
    return tile.size


def cel_number(img, xy, label, size, key=False, color=(60, 60, 75), width=2):
    """Numero de dessin facon feuille d'animation : 'A12' ; les cles sont
    entourees d'un cercle (convention : cle = cercle)."""
    w, h = hand_text(img, xy, label, size, color)
    if key:
        d = ImageDraw.Draw(img)
        cx, cy = xy[0] + w / 2, xy[1] + h / 2
        r = max(w, h) * 0.62
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color + (220,), width=width)


def timing_chart(img, xy, length, fractions, color=(60, 60, 75), width=2,
                 vertical=False, label=None, size=18):
    """Charte d'espacement (tsume) : trait entre deux cles, petites barres aux
    positions des intervalles. fractions = positions 0..1 des dessins."""
    d = ImageDraw.Draw(img)
    x, y = xy
    if vertical:
        d.line((x, y, x, y + length), fill=color + (230,), width=width)
        for i, f in enumerate(fractions):
            yy = y + f * length
            big = i == 0 or i == len(fractions) - 1
            s = 10 if big else 6
            d.line((x - s, yy, x + s, yy), fill=color + (230,), width=width)
    else:
        d.line((x, y, x + length, y), fill=color + (230,), width=width)
        for i, f in enumerate(fractions):
            xx = x + f * length
            big = i == 0 or i == len(fractions) - 1
            s = 10 if big else 6
            d.line((xx, y - s, xx, y + s), fill=color + (230,), width=width)
    if label:
        hand_text(img, (x, y - size * 2.2), label, size, color)


# --------------------------------------------------------------------------
# Pixels de bord -> traces vectoriels (pour que TOUT trait soit rejouable)
# --------------------------------------------------------------------------

def edge_paths(edge, min_len=6, step=2.0):
    """Convertit un masque de pixels de bord (fins) en polylignes ordonnees."""
    ys, xs = np.nonzero(edge)
    if len(xs) == 0:
        return []
    pts = set(zip(xs.tolist(), ys.tolist()))
    nb8 = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]

    def neigh(p):
        return [(p[0] + dx, p[1] + dy) for dx, dy in nb8 if (p[0] + dx, p[1] + dy) in pts]

    paths = []
    while pts:
        # partir d'une extremite si possible
        start = next(iter(pts))
        for _ in range(2000):
            n = neigh(start)
            if len(n) <= 1:
                break
            start = n[0]
            if start == next(iter(pts)):
                break
        path = [start]
        pts.discard(start)
        cur, d = start, None
        while True:
            n = neigh(cur)
            if not n:
                break
            if d is not None:
                n.sort(key=lambda q: -((q[0] - cur[0]) * d[0] + (q[1] - cur[1]) * d[1]))
            nxt = n[0]
            d = (nxt[0] - cur[0], nxt[1] - cur[1])
            pts.discard(nxt)
            # avaler les pixels voisins (bords epais de 2 px)
            for q in neigh(nxt):
                if (q[0] - cur[0]) * d[0] + (q[1] - cur[1]) * d[1] <= 0:
                    pts.discard(q)
            path.append(nxt)
            cur = nxt
        if len(path) >= min_len:
            P = np.array(path, float)
            P = P[::2] if len(P) > 6 else P
            if len(P) >= 3:
                k = np.ones(3) / 3
                P = np.stack([np.convolve(np.pad(P[:, i], 1, mode="edge"), k, "valid") for i in (0, 1)], 1)
            P = resample(P, step)
            if len(P) >= 3:
                paths.append(P)
    return paths
