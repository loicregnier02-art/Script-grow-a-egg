"""compose.py - transforme un dessin (rig.Drawing) en feuille GENGA et en cellule FINALE."""
from __future__ import annotations

import numpy as np
from PIL import Image

import ink
from rig import DEFAULT_STYLE


def genga_layer(dr, style=None, kage=True, paper="#FBFAF6", lines=True):
    """Feuille d'animation : traits crayon graphite + indications d'ombres au
    crayon de couleur (bleu = ombre 1, vert = ombre 2/noir) + traits rouges.
    Retourne une couche RGBA (fond transparent ; poser sur papier)."""
    st = dict(DEFAULT_STYLE, **(style or {}))
    h, w = dr.mask.shape
    grain = getattr(dr, "grain", ink.paper_grain(h, w))
    lay = ink.new_layer(w, h)
    if paper:  # un dessin sur papier est opaque : il masque ce qui est dessous
        ink.comp_over(lay, ink.hexrgb(paper), dr.mask.astype(np.float32))
    if kage:
        sh = dr.kage_shade & ~dr.kage_dark
        lay = ink.layer_over(lay, ink.pencil_fill(sh, st["kage_shade"], grain, angle=-35, spacing=3.2, opacity=0.8, seed=1))
        lay = ink.layer_over(lay, ink.pencil_fill(dr.kage_dark, st["kage_dark"], grain, angle=-30, spacing=3.0, opacity=0.85, seed=2))
    if not lines:  # calque d'ombres seul (pour Krita : les traits sont rejoues a part)
        return lay
    # graphite : un peu transparent, grain du papier, trait gris-bleute
    a = np.clip(dr.pencil * (0.62 + 0.38 * grain), 0, 1) * 0.92
    ink.comp_over(lay, ink.hexrgb(st["pencil"]), a)
    r = np.clip(dr.red * (0.6 + 0.4 * grain), 0, 1) * 0.9
    ink.comp_over(lay, ink.hexrgb(st["trace_red"]), r)
    return lay


def final_layer(dr, style=None):
    """Cellule finale : aplats + ombres + blancs des yeux + encre."""
    st = dict(DEFAULT_STYLE, **(style or {}))
    lay = dr.color.copy()
    ink.comp_over(lay, ink.hexrgb("#F4F1EA"), dr.eye_white.astype(np.float32))
    lay = ink.layer_over(lay, dr.shade)
    ink.comp_over(lay, ink.hexrgb(st["ink"]), np.clip(dr.ink, 0, 1))
    return lay


def on_paper(layer, paper="#FBFAF6"):
    return ink.to_image(layer, bg=paper)
