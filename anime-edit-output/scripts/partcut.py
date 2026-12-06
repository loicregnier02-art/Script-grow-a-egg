#!/usr/bin/env python3
"""Découpe PRÉCISE d'une partie (tête, bras, main...) d'une illustration, pour l'animer avec Bend.

Pourquoi : SAM sur l'image entière (réduite à 1024 px) donne des contours grossiers qui débordent sur le
fond (flammes, autre perso). Ici :
  1. SAM tourne sur un RECADRAGE serré autour de la partie (pleine résolution de la partie),
     guidé par des points positifs (dans la partie) et négatifs (fond, autre membre) ;
  2. le masque est limité par un polygone `--clip` : c'est lui qui fait la coupe nette à
     l'articulation (cou, épaule, hanche) et qui interdit tout ce qui est hors de la partie ;
  3. les bords sont recollés aux lignes du dessin avec GrabCut dans une bande de quelques px ;
  4. on garde le morceau principal, on bouche les trous, bord anti-aliasé de 1 px.
Sortie : <out>_mask.png (blanc = la partie, taille de l'image) + <out>_check.png (la partie sur damier
et son contour rouge sur l'image) pour vérifier à l'œil.

  python3 partcut.py image.png --out dir/tete --crop 600,0,900,750 --pos "1000,300;1150,200" \
      --neg "700,150;1400,500" --clip "650,60;1400,60;1400,640;650,640"
"""
import argparse
import os
import sys

import cv2
import numpy as np

SKILL = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '.claude', 'skills',
                                      'alight-motion-edit', 'scripts'))
sys.path.insert(0, SKILL)
import cutout  # noqa: E402


def pts(s):
    if not s:
        return []
    return [tuple(float(v) for v in p.split(',')) for p in s.split(';') if p.strip()]


def cut(img, crop, pos, neg, clip=None, band=6, keep=1, grab=True, extra=None, bgcol=(), thr=14.0, warm=False, redge=None, opening=0, rblob=False):
    """Retourne le masque float (0-1) de la partie, taille de l'image."""
    H, W = img.shape[:2]
    x0, y0, cw, ch = crop
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x0 + cw)), min(H, int(y0 + ch))
    sub = img[y0:y1, x0:x1, :3]
    poly = None
    if clip:
        poly = np.zeros((H, W), np.uint8)
        cv2.fillPoly(poly, [np.array(clip, np.int32)], 1)
    # boîte SAM = boîte du polygone (ou des points positifs) dans le recadrage
    if clip:
        cx, cy, bw, bh = cv2.boundingRect(np.array(clip, np.int32))
    elif pos:
        a = np.array(pos)
        cx, cy = a.min(0)
        bw, bh = a.max(0) - a.min(0)
    box = (max(0, cx - x0), max(0, cy - y0), bw, bh)
    if pos:
        prompts = [(px - x0, py - y0, 1) for px, py in pos] + [(px - x0, py - y0, 0) for px, py in neg]
        cutout._SAM_EMB.clear()
        m = cutout.sam_segment(np.ascontiguousarray(sub[..., ::-1]), box, prompts)   # SAM attend du RGB
        full = np.zeros((H, W), np.float32)
        full[y0:y1, x0:x1] = m
        hard = full > 0.5
    else:            # contour tracé à la main : il sert de base, GrabCut recolle le bord aux traits
        hard = poly.astype(bool)
    if extra is not None:
        hard |= extra
    if poly is not None:
        hard &= poly.astype(bool)
    if grab and hard.any():
        # GrabCut dans une bande autour du bord : colle le contour aux traits du dessin
        k = np.ones((2 * band + 1, 2 * band + 1), np.uint8)
        inner = cv2.erode(hard.astype(np.uint8), k) > 0
        outer = cv2.dilate(hard.astype(np.uint8), k) > 0
        gm = np.full((H, W), cv2.GC_BGD, np.uint8)
        gm[outer] = cv2.GC_PR_BGD
        gm[hard] = cv2.GC_PR_FGD
        gm[inner] = cv2.GC_FGD
        for px, py in neg:
            cv2.circle(gm, (int(px), int(py)), 6, cv2.GC_BGD, -1)
        for px, py in pos:
            cv2.circle(gm, (int(px), int(py)), 6, cv2.GC_FGD, -1)
        if poly is not None:
            gm[poly == 0] = cv2.GC_BGD
        ys, xs = np.nonzero(outer)
        bx0, by0 = max(0, xs.min() - 20), max(0, ys.min() - 20)
        bx1, by1 = min(W, xs.max() + 20), min(H, ys.max() + 20)
        g = gm[by0:by1, bx0:bx1].copy()
        bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(np.ascontiguousarray(img[by0:by1, bx0:bx1, :3]), g, None, bgm, fgm, 4, cv2.GC_INIT_WITH_MASK)
        hard = np.zeros((H, W), bool)
        hard[by0:by1, bx0:bx1] = (g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)
    # couleurs du fond (points --bgcol) : les zones de cette couleur qui touchent le BORD de la découpe
    # (fond entre les mèches, flammes collées au bras) sont retirées ; l'intérieur n'est jamais touché
    if bgcol and hard.any():
        lab_img = cv2.cvtColor(img[..., :3], cv2.COLOR_BGR2LAB).astype(np.float32)
        refs = [lab_img[int(y), int(x)] for x, y in bgcol]
        d = np.min([np.linalg.norm(lab_img - r, axis=2) for r in refs], axis=0)
        cand = hard & (d < thr)
        for _ in range(3):
            n, lab, st, _ = cv2.connectedComponentsWithStats(cand.astype(np.uint8), 8)
            edge = (cv2.dilate((~hard).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
            touch = np.unique(lab[edge & cand])
            rm = np.isin(lab, touch[touch > 0])
            if not rm.any():
                break
            hard &= ~rm
            cand &= ~rm
    # partie froide (costume lavande) : tout ce qui est « chaud » (rose, orange, rouge : R > B) et touche le
    # bord est du fond ou un autre perso -> retiré
    if (warm or redge) and hard.any():
        b_, r_ = img[..., 0].astype(int), img[..., 2].astype(int)
        # warm : partie froide -> rose/orange/rouge retirés ; redge : partie SOMBRE (gant) -> tout ce qui est
        # clair (rouge > redge : peau, rose, blanc) et touche le bord est retiré
        bad = ((r_ > b_ + 12) & (r_ > 45)) if warm else np.zeros(r_.shape, bool)
        if redge:
            bad |= r_ > redge
        for _ in range(4):
            cand = hard & bad
            n, lab, st, _ = cv2.connectedComponentsWithStats(cand.astype(np.uint8), 8)
            edge = cv2.dilate((~hard).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            t = np.unique(lab[edge & cand])
            rm = np.isin(lab, t[t > 0])
            if not rm.any():
                break
            hard &= ~rm
    if redge and rblob and hard.any():
        # taches claires À L'INTÉRIEUR d'une partie sombre (rose entre les doigts du gant) ; les traits fins
        # (lignes de vitesse blanches du dessin) restent : seules les taches épaisses partent
        r_ = img[..., 2].astype(int)
        blob = cv2.morphologyEx(((r_ > redge) & hard).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
        if blob.any():
            blob = cv2.dilate(blob, np.ones((5, 5), np.uint8)) & ((r_ > redge) & hard).astype(np.uint8)
            hard &= ~blob.astype(bool)
    if opening:
        # retire les traits fins qui dépassent (contours d'un autre dessin collés au bord)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (opening, opening))
        hard = cv2.morphologyEx(hard.astype(np.uint8), cv2.MORPH_OPEN, k) > 0
    # morceau(x) principal(aux) + trous bouchés
    n, lab, st, _ = cv2.connectedComponentsWithStats(hard.astype(np.uint8), 8)
    if n > 1:
        order = np.argsort(-st[1:, cv2.CC_STAT_AREA])[:keep] + 1
        hard = np.isin(lab, order)
    inv = (~hard).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 4)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if x > 0 and y > 0 and x + w < W and y + h < H and a < 0.02 * hard.sum():
            if redge and a > 400 and (img[..., 2][lab == i] > redge).mean() > 0.5:
                continue          # tache claire volontairement retirée : on ne la rebouche pas
            hard[lab == i] = True
    m = cv2.GaussianBlur(hard.astype(np.float32), (0, 0), 0.7)
    return np.clip(m * 1.5 - 0.25, 0, 1)


def check(img, m, path, pad=40):
    ys, xs = np.nonzero(m > 0.5)
    x0, y0 = max(0, xs.min() - pad), max(0, ys.min() - pad)
    x1, y1 = min(img.shape[1], xs.max() + pad), min(img.shape[0], ys.max() + pad)
    sub = img[y0:y1, x0:x1, :3].copy()
    mm = m[y0:y1, x0:x1]
    yy, xx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
    chk = np.where(((yy // 24 + xx // 24) % 2)[..., None] == 0, 200, 120).astype(np.uint8)
    chk = np.repeat(chk, 3, 2)
    a = mm[..., None]
    left = (sub * a + chk * (1 - a)).astype(np.uint8)
    right = sub.copy()
    cnt, _ = cv2.findContours((mm > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(right, cnt, -1, (0, 0, 255), max(2, sub.shape[1] // 400))
    both = np.hstack([left, right])
    s = min(1.0, 1400 / both.shape[1])
    cv2.imwrite(path, cv2.resize(both, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('img')
    ap.add_argument('--out', required=True)
    ap.add_argument('--crop', required=True, help='x,y,w,h zone où SAM travaille (serrée autour de la partie)')
    ap.add_argument('--pos', default='', help='points dans la partie (SAM) ; vide = contour --clip tracé à la main')
    ap.add_argument('--neg', default='')
    ap.add_argument('--clip', help='polygone x,y;x,y;... limite de la partie (coupe à l\'articulation)')
    ap.add_argument('--band', type=int, default=6)
    ap.add_argument('--keep', type=int, default=1)
    ap.add_argument('--no-grab', action='store_true')
    ap.add_argument('--bgcol', default='', help='x,y;... points du FOND dont la couleur est retirée sur les bords')
    ap.add_argument('--open', dest='opening', type=int, default=0, help='retire les traits fins qui dépassent (px)')
    ap.add_argument('--rblob', action='store_true', help='avec --redge : retire aussi les taches claires épaisses à l\'intérieur')
    ap.add_argument('--redge', type=int, help='partie sombre : retire du bord tout ce dont le rouge dépasse cette valeur')
    ap.add_argument('--warm', action='store_true', help='partie froide (bleu/lavande) : retire le rose/orange/rouge des bords')
    ap.add_argument('--thr', type=float, default=14.0, help='écart de couleur (Lab) accepté pour --bgcol')
    a = ap.parse_args()
    img = cv2.imread(a.img, cv2.IMREAD_COLOR)
    m = cut(img, [float(v) for v in a.crop.split(',')], pts(a.pos), pts(a.neg), pts(a.clip) or None, a.band, a.keep,
            not a.no_grab, bgcol=pts(a.bgcol), thr=a.thr, warm=a.warm, redge=a.redge, opening=a.opening, rblob=a.rblob)
    cv2.imwrite(a.out + '_mask.png', (m * 255).astype(np.uint8))
    check(img, m, a.out + '_check.png')
    print(a.out, 'pixels :', int((m > 0.5).sum()))


if __name__ == '__main__':
    main()
