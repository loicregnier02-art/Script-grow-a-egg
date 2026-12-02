"""Decalque vectoriel de la planche de l'utilisateur.
Encre (traits + aplats noirs) -> contours vectoriels lisses (remplissage pair-impair, trous respectes) x2.
Aplats de couleur -> palette reduite par personnage, regions nettoyees.
Sorties : 01_DECALQUE/encre.png, couleur.png, encre_vect.json"""
import json, os, sys
import numpy as np
import cv2
import skia
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "00_REFERENCES", "planche_chara.png")
OUT = os.path.join(HERE, "01_DECALQUE")
K = 2          # facteur de resolution du decalque
T = 40         # seuil d'encre (luminance)


def ink_mask():
    im = Image.open(REF).convert("RGB")
    im = im.resize((im.width * K, im.height * K), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    lum = cv2.GaussianBlur(lum, (0, 0), 0.7)
    loc = cv2.GaussianBlur(lum, (0, 0), 7)
    # un trait = encre noire OU nettement plus sombre que son voisinage (traits colores des cheveux, de la peau)
    m = ((lum < T) | ((lum < loc - 26) & (lum < 170))).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(n, bool); keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= 14
    return keep[lab].astype(np.uint8), np.asarray(im)


def smooth_contour(c, it=2):
    P = c[:, 0, :].astype(np.float32)
    if len(P) < 8:
        return P
    for _ in range(it):
        P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    ap = cv2.approxPolyDP(P.reshape(-1, 1, 2), 0.45, True)[:, 0, :]
    return ap


def vectorize(m):
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = []
    for c in cs:
        if len(c) < 3:
            continue
        polys.append(smooth_contour(c).round(2).tolist())
    return polys


def render_polys(polys, W, H, color=(26, 16, 22)):
    surf = skia.Surface(W, H)
    cv = surf.getCanvas(); cv.clear(skia.ColorTRANSPARENT)
    path = skia.Path(); path.setFillType(skia.PathFillType.kEvenOdd)
    for P in polys:
        if len(P) < 3:
            continue
        path.moveTo(*P[0])
        for q in P[1:]:
            path.lineTo(*q)
        path.close()
    cv.drawPath(path, skia.Paint(AntiAlias=True, Color=skia.Color(*color)))
    return surf.makeImageSnapshot()


def flats_regions(rgb, ink):
    """coloriste : chaque zone fermee par l'encre = 1 aplat (ou 2 tons base/ombre si la planche y met une ombre)"""
    H, W = ink.shape
    free = (1 - cv2.dilate(ink, np.ones((3, 3), np.uint8))).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(free, 4)
    out = np.zeros((H, W, 4), np.uint8)
    rgbf = rgb.astype(np.float32)
    order = np.argsort(lab.ravel(), kind="stable")
    cuts = np.searchsorted(lab.ravel()[order], np.arange(n + 1))
    flat = out.reshape(-1, 4)
    src = rgbf.reshape(-1, 3)
    for r in range(1, n):
        idx = order[cuts[r]:cuts[r + 1]]
        if len(idx) < 4:
            continue
        px = src[idx]
        med = np.median(px, 0)
        if med.sum() > 735:                 # fond blanc
            continue
        if len(idx) > 400 and px.std(0).mean() > 18:
            lum = px @ np.array([0.3, 0.59, 0.11], np.float32)
            th = np.median(lum)
            lo, hi = px[lum < th], px[lum >= th]
            c_lo, c_hi = np.median(lo, 0), np.median(hi, 0)
            sel = lum < th - 6
            col = np.where(sel[:, None], c_lo, c_hi)
        else:
            col = np.repeat(med[None], len(idx), 0)
        flat[idx, :3] = col.astype(np.uint8); flat[idx, 3] = 255
    out = flat.reshape(H, W, 4)
    # boucher les joints sous l'encre : etendre les aplats de quelques pixels (l'encre recouvre)
    a = out[..., 3] > 0
    for _ in range(3):
        grow = cv2.dilate(out, np.ones((3, 3), np.uint8))
        out = np.where(a[..., None], out, grow); a = out[..., 3] > 0
    # adoucir l'ombre en deux tons (bord net mais sans escaliers)
    return out


def flats_meanshift(ink):
    """aplats nets : segmentation mean-shift (bords de couleur preserves) + palette + nettoyage, fond blanc transparent"""
    src = np.asarray(Image.open(REF).convert("RGB"))
    ms = cv2.pyrMeanShiftFiltering(src, 9, 26, maxLevel=1)
    Z = ms.reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, lab, cen = cv2.kmeans(Z, 26, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    lab = lab.reshape(src.shape[:2]).astype(np.uint8)
    lab = cv2.medianBlur(lab, 3)
    H, W = ink.shape
    lab = cv2.resize(lab, (W, H), interpolation=cv2.INTER_NEAREST)
    lab = cv2.medianBlur(lab, 5)
    col = cen[lab].astype(np.uint8)
    lum = col.astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
    bg = (col.astype(int).min(2) > 232)
    # le fond blanc n'est transparent que s'il touche le bord (le blanc des yeux / reflets reste)
    n, cc = cv2.connectedComponents(bg.astype(np.uint8), connectivity=4)
    border = set(np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]]))) - {0}
    outside = np.isin(cc, list(border))
    alpha = np.where(outside, 0, 255).astype(np.uint8)
    return np.dstack([col, alpha])


def flats(rgb, ink):
    """aplats : quantification des couleurs hors encre, nettoyee (filtre de mode), encre exclue"""
    H, W = ink.shape
    small = cv2.resize(rgb, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    Z = small.reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, lab, cen = cv2.kmeans(Z, 18, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    lab = lab.reshape(small.shape[:2]).astype(np.uint8)
    lab = cv2.medianBlur(lab, 5)
    lab = cv2.resize(lab, (W, H), interpolation=cv2.INTER_NEAREST)
    col = cen[lab].astype(np.uint8)
    white = (col.astype(int).sum(2) > 720)
    alpha = np.where(white, 0, 255).astype(np.uint8)
    return np.dstack([col, alpha]), cen


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    m, rgb = ink_mask()
    H, W = m.shape
    polys = vectorize(m)
    json.dump({"size": [W, H], "scale": K, "polys": polys}, open(os.path.join(OUT, "encre_vect.json"), "w"))
    render_polys(polys, W, H).save(os.path.join(OUT, "encre.png"))
    fl = flats_meanshift(m)
    Image.fromarray(fl, "RGBA").save(os.path.join(OUT, "couleur.png"))
    print("contours:", len(polys), "points:", sum(len(p) for p in polys), "taille", W, H)
