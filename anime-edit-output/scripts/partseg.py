"""Segmentation des parties du corps par ligne de partage des eaux (watershed) guidée par graines.

Les graines (points / traits) sont placées à la main dans chaque partie ; la frontière
entre deux parties se cale automatiquement sur le trait d'encre du dessin.
Le fond est imposé par le matte ISNet (pixels de fond = graine « fond »).
"""
import cv2
import numpy as np


def label_parts(rgb, matte, parts, bg_thresh=0.12, seed_r=3):
    """parts : liste de (nom, [graines]) ; graine = (x, y) ou [(x, y), ...] (trait).
    Retourne labels (0 = fond, i+1 = parts[i])."""
    h, w = matte.shape
    markers = np.zeros((h, w), np.int32)
    markers[matte < bg_thresh] = 1                       # fond
    for i, (_, seeds) in enumerate(parts):
        lab = i + 2
        for s in seeds:
            if isinstance(s, list):
                cv2.polylines(markers, [np.array(s, np.int32)], False, lab, seed_r * 2)
            else:
                cv2.circle(markers, (int(s[0]), int(s[1])), seed_r, lab, -1)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    bgr = cv2.bilateralFilter(bgr, 5, 30, 5)
    ws = cv2.watershed(bgr, markers.copy())
    # lignes de partage (-1) : attribuées au voisin le plus fréquent
    lab = ws.copy()
    lab[lab < 1] = 0
    for _ in range(3):
        holes = lab == 0
        if not holes.any():
            break
        dil = cv2.dilate(lab.astype(np.uint16), np.ones((3, 3), np.uint8)).astype(np.int32)
        lab[holes] = dil[holes]
    return lab - 1      # 0 = fond, k = parts[k-1]


def colorize(rgb, lab, n):
    rng = np.random.default_rng(3)
    pal = rng.integers(60, 255, (n + 1, 3))
    pal[0] = (0, 0, 0)
    col = pal[np.clip(lab, 0, n)]
    out = (rgb * 0.35 + col * 0.65).astype(np.uint8)
    edges = cv2.Canny(lab.astype(np.uint8) * 10, 1, 1) > 0
    out[edges] = (255, 255, 255)
    return out, pal
