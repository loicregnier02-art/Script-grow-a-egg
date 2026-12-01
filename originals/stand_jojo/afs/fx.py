"""fx.py - decor et effets dessines (fissures, aura, poussiere, impact, tremblement).

Tout fonctionne a la resolution de sortie, avec numpy + Pillow.
Les effets sont DESSINES (traits/formes generes), pas des filtres plaques :
chaque effet a sa version genga (crayon / crayon rouge) et sa version finale.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import ink


# --------------------------------------------------------------------------
# Bruit
# --------------------------------------------------------------------------

def value_noise(h, w, cell, seed):
    rng = np.random.default_rng(seed)
    gh, gw = max(2, int(h / cell) + 2), max(2, int(w / cell) + 2)
    g = (rng.random((gh, gw)) * 255).astype(np.uint8)
    img = Image.fromarray(g).resize((int(gw * cell), int(gh * cell)), Image.BICUBIC)
    return np.asarray(img, np.float32)[:h, :w] / 255.0


def fbm(h, w, base=160, octaves=5, seed=0):
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        acc += amp * value_noise(h, w, max(2, base / (2 ** o)), seed + o * 17)
        tot += amp
        amp *= 0.5
    return acc / tot


# --------------------------------------------------------------------------
# Decor : sol rocheux peint (plongee)
# --------------------------------------------------------------------------

def rock_ground(w, h, seed=3):
    n = fbm(h, w, base=w / 5, octaves=6, seed=seed)
    n2 = fbm(h, w, base=w / 14, octaves=4, seed=seed + 50)
    y = np.linspace(0, 1, h)[:, None]
    fine = fbm(h, w, base=6, octaves=2, seed=seed + 99)
    light = 0.62 + 0.3 * n + 0.08 * (1 - y) + 0.08 * (fine - 0.5)
    col = np.stack([light * 0.92, light * 0.92, light * 0.95], -1)
    # zones sombres (creux, terre humide)
    dark = np.clip((0.42 - n2) * 6, 0, 1) * np.clip((n - 0.35) * 4, 0, 1)
    col = col * (1 - 0.55 * dark[..., None])
    # touches de pinceau : posterisation douce
    col = np.round(col * 16) / 16
    col = ink.blur(col[..., 0], 0.8)[..., None] * np.array([0.98, 0.98, 1.02])
    # herbe sur les bords
    g = fbm(h, w, base=w / 10, octaves=4, seed=seed + 9)
    xx = np.linspace(-1, 1, w)[None, :]
    edge = np.clip((np.abs(xx) - 0.62) * 3 + (g - 0.5) * 2.2, 0, 1) * np.clip(1.2 - y * 0.9, 0, 1)
    grass = np.stack([0.28 + 0.2 * g, 0.42 + 0.22 * g, 0.24 + 0.1 * g], -1)
    col = col * (1 - edge[..., None]) + grass * edge[..., None]
    rgba = np.concatenate([np.clip(col, 0, 1), np.ones((h, w, 1), np.float32)], -1)
    return rgba


# --------------------------------------------------------------------------
# Fissures dessinees
# --------------------------------------------------------------------------

def crack_paths(origin, length, branches=9, seed=0, squash=0.55):
    """Genere des branches de fissure (marches aleatoires guidees)."""
    rng = np.random.default_rng(seed)
    paths = []

    def walk(p, ang, L, depth):
        pts = [np.array(p, float)]
        steps = max(3, int(L / 14))
        for i in range(steps):
            ang += rng.normal(0, 0.35)
            seg = L / steps * rng.uniform(0.7, 1.3)
            d = np.array([math.cos(ang), math.sin(ang) * squash])
            pts.append(pts[-1] + d * seg)
            if depth < 2 and rng.random() < 0.22:
                walk(pts[-1], ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1),
                     L * rng.uniform(0.25, 0.45), depth + 1)
        paths.append((np.array(pts), depth))

    for k in range(branches):
        a = 2 * math.pi * k / branches + rng.normal(0, 0.25)
        walk(origin, a, length * rng.uniform(0.55, 1.0), 0)
    return paths


def draw_cracks(w, h, paths, progress, light=(-0.6, -0.8), ss=2, genga=False):
    """Retourne une couche RGBA des fissures, revelees selon progress (0..1)."""
    sm = ink.StrokeMask(w * ss, h * ss)
    rim = ink.StrokeMask(w * ss, h * ss)
    for P, depth in paths:
        n = max(2, int(len(P) * np.clip(progress * (1.25 - 0.25 * depth), 0, 1)))
        Q = P[:n] * ss
        if len(Q) < 2:
            continue
        width = (7 - depth * 2.2) * ss
        sm.stroke(Q, width, pressure=ink.taper(64, 0.0, 0.8, floor=0.15), smooth=True)
        rim.stroke(Q + np.array([light[0], light[1]]) * -2.5 * ss, width * 0.5,
                   pressure=ink.taper(64, 0.0, 0.8, floor=0.1))
    a = ink.downsample(sm.img, ss)
    r = ink.downsample(rim.img, ss)
    a = np.asarray(a, np.float32) / 255
    r = np.asarray(r, np.float32) / 255 * (1 - a)
    lay = ink.new_layer(w, h)
    if genga:
        ink.comp_over(lay, ink.hexrgb("#3C3C48"), np.clip(a * 1.2, 0, 1) * 0.85)
    else:
        ink.comp_over(lay, ink.hexrgb("#E9E6E2"), r * 0.8)
        ink.comp_over(lay, ink.hexrgb("#221C1B"), a)
    return lay


# --------------------------------------------------------------------------
# Aura (effet d'energie autour du personnage)
# --------------------------------------------------------------------------

def aura(mask, color, strength, t, seed=0, genga=False):
    """mask = silhouette (bool, resolution de sortie). t = indice d'image
    (anime la flamme). En genga : contour de flamme au crayon rouge."""
    h, w = mask.shape
    m = mask.astype(np.float32)
    grow = max(2, int(10 * strength))
    big = ink.dilate(mask, grow)
    # langues de flamme : deplacement vertical par bruit qui monte
    nz = value_noise(h, w, 18, seed + t * 3)
    flame = ink.blur(big.astype(np.float32), 6)
    flame = np.clip(flame * (0.7 + 0.9 * nz) - 0.35, 0, 1)
    up = ink.shift(flame, 0, -int(4 + 3 * strength))
    flame = np.maximum(flame, up * 0.8)
    if genga:
        edge = (flame > 0.25) & ~ink.erode(flame > 0.25, 2)
        lay = ink.new_layer(w, h)
        ink.comp_over(lay, ink.hexrgb("#E0475A"), ink.blur(edge.astype(np.float32), 0.7) * 0.9)
        return lay
    glow = ink.blur(flame, 10) * 0.9 + flame * 0.6
    glow = np.clip(glow * strength, 0, 1) * (1 - m * 0.85)
    lay = ink.new_layer(w, h)
    ink.comp_over(lay, ink.hexrgb(color), glow)
    core = (flame > 0.55) & ~mask
    ink.comp_over(lay, np.array([1, 1, 1], np.float32), ink.blur(core.astype(np.float32), 1.5) * 0.5 * strength)
    return lay


# --------------------------------------------------------------------------
# Poussiere / debris
# --------------------------------------------------------------------------

def dust(w, h, origin, age, count=16, seed=0, color="#CFC8C0"):
    rng = np.random.default_rng(seed)
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    for i in range(count):
        ang = rng.uniform(math.pi * 0.95, math.pi * 2.05)
        sp = rng.uniform(1.5, 5.0)
        x = origin[0] + math.cos(ang) * sp * age * 3.5
        y = origin[1] + math.sin(ang) * sp * age * 1.2 - age * rng.uniform(0.5, 1.5)
        r = 6 + age * rng.uniform(1.2, 2.5)
        a = int(255 * max(0, 1 - age / 18) * rng.uniform(0.4, 0.8))
        d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=a)
    a = np.asarray(img.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    lay = ink.new_layer(w, h)
    return ink.comp_over(lay, ink.hexrgb(color), a * 0.8)


# --------------------------------------------------------------------------
# Image d'impact, tremblement, lignes de vitesse
# --------------------------------------------------------------------------

def impact_frame(rgb, mask, origin, accent="#E8452F", seed=0):
    """Image d'impact facon anime : fond sombre a rayons, personnage en
    silhouette claire ou seuls les traits et ombres profondes restent noirs."""
    h, w = mask.shape
    out = np.zeros_like(rgb)
    out[..., 3] = 1
    out[..., :3] = ink.hexrgb("#120D10")
    # rayons depuis le point d'impact
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.arctan2(yy - origin[1], xx - origin[0])
    rng = np.random.default_rng(seed)
    freq = rng.integers(18, 26)
    ray = (np.sin(ang * freq + rng.uniform(0, 6)) * np.sin(ang * freq * 0.37 + 1.3)) > 0.35
    out[ray, :3] = ink.hexrgb(accent)
    lum = rgb[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    m = mask > 0.5
    inside = m & (lum > 0.16)
    out[m, :3] = ink.hexrgb("#120D10")
    out[inside, :3] = ink.hexrgb("#F6F1E8")
    return out


def shake_offsets(n, amp, seed=0, decay=0.82, on=2):
    """Tremblement de camera (decroissant), tenu en 2s comme en anime."""
    rng = np.random.default_rng(seed)
    offs = []
    a = amp
    cur = (0, 0)
    for i in range(n):
        if i % on == 0:
            cur = (rng.uniform(-1, 1) * a, rng.uniform(-1, 1) * a * 0.7)
            a *= decay
        offs.append(cur)
    return offs


def speed_lines(w, h, trail, ss=2, color="#FFFFFF", genga=False):
    """Trainees de mouvement le long d'une trajectoire (liste de points)."""
    sm = ink.StrokeMask(w * ss, h * ss)
    P = np.asarray(trail, float) * ss
    if len(P) < 2:
        return ink.new_layer(w, h)
    for k, off in enumerate(np.linspace(-18, 18, 5)):
        nrm = ink.path_normals(P)
        Q = P + nrm * off * ss
        sm.stroke(Q, (3 - abs(off) / 9) * ss, pressure=ink.taper(32, 0.8, 0.05))
    a = np.asarray(ink.downsample(sm.img, ss), np.float32) / 255
    lay = ink.new_layer(w, h)
    return ink.comp_over(lay, ink.hexrgb("#E0475A" if genga else color), a * 0.85)


def translate(rgba, dx, dy, zoom=1.04):
    """Tremblement de camera : leger zoom (comme un recadrage camera) + decalage,
    bords repliques -> jamais de bande vide."""
    h, w = rgba.shape[:2]
    ys = np.clip(((np.arange(h) - h / 2) / zoom + h / 2 - dy).round().astype(int), 0, h - 1)
    xs = np.clip(((np.arange(w) - w / 2) / zoom + w / 2 - dx).round().astype(int), 0, w - 1)
    return rgba[ys][:, xs].copy()
