"""Segmentation des parties du corps par ligne de partage des eaux (watershed) guidée par graines.

Les graines (points / traits) sont placées à la main dans chaque partie ; la frontière
entre deux parties se cale automatiquement sur le trait d'encre du dessin.
Le fond est imposé par le matte ISNet (pixels de fond = graine « fond »).
"""
import cv2
import numpy as np


def _draw(markers, seeds, lab, seed_r):
    for s in seeds:
        if isinstance(s, list):
            cv2.polylines(markers, [np.array(s, np.int32)], False, lab, seed_r * 2)
        else:
            cv2.circle(markers, (int(s[0]), int(s[1])), seed_r, lab, -1)


def label_parts(rgb, matte, parts, bg_seeds=(), bg_thresh=0.12, seed_r=3, free=()):
    """parts : liste de (nom, graines) ; graines = liste de (x, y) ou de traits [(x, y), ...],
    ou un masque booléen (zone imposée, ex. onomatopée).
    Retourne labels (0 = fond, i+1 = parts[i])."""
    h, w = matte.shape
    markers = np.zeros((h, w), np.int32)
    bgm = (matte < bg_thresh).astype(np.uint8)
    for poly in free:          # zones où le matte se trompe (dessin transparent) : graines seules
        cv2.fillPoly(bgm, [np.array(poly, np.int32)], 0)
    markers[bgm > 0] = 1                                 # fond
    _draw(markers, bg_seeds, 1, seed_r + 2)
    for i, (_, seeds) in enumerate(parts):
        lab = i + 2
        if isinstance(seeds, np.ndarray):
            markers[seeds] = lab
            continue
        _draw(markers, seeds, lab, seed_r)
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


def clean(lab, k, keep_thin=()):
    """Retire les fils fins qui partent d'une partie dans le fond (lignes du décor
    happées par le watershed) : ouverture morphologique par partie, et les morceaux
    retirés qui touchent le fond repassent dans le fond. `keep_thin` : labels
    (cheveux...) dont les mèches fines sont gardées."""
    out = lab.copy()
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    bg = cv2.dilate((lab == 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for i in range(1, int(lab.max()) + 1):
        if i in keep_thin:
            continue
        m = (lab == i).astype(np.uint8)
        removed = m & (1 - cv2.morphologyEx(m, cv2.MORPH_OPEN, ker))
        n, cc, st, _ = cv2.connectedComponentsWithStats(removed, connectivity=8)
        for j in range(1, n):
            comp = cc == j
            if (comp & bg).any():
                out[comp] = 0
        # îlots détachés qui touchent le fond
        n, cc, st, _ = cv2.connectedComponentsWithStats((out == i).astype(np.uint8), connectivity=8)
        if n > 2:
            big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            for j in range(1, n):
                if j != big and st[j, cv2.CC_STAT_AREA] < min(0.08 * st[big, cv2.CC_STAT_AREA], 0.0015 * lab.size):
                    comp = cc == j
                    if (comp & bg).sum() > 0.3 * cv2.countNonZero(cv2.dilate(comp.astype(np.uint8), np.ones((3, 3))) - comp):
                        out[comp] = 0
    return out
