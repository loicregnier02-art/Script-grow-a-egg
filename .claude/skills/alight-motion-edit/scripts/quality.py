#!/usr/bin/env python3
"""Small image-quality detectors shared by auto_plan.py and review_edit.py.

  text_boxes(img)      burned-in text lines (credits, subtitles, watermarks, UI) -> [(x,y,w,h), ...]
  text_score(img)      0 = no text ... >=1 = clearly text on the picture
  flash_frames(lumas)  indexes of white/black flash frames
"""
import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None


def _as_gray(img):
    a = np.asarray(img)
    if a.ndim == 3:
        a = cv2.cvtColor(a[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
    return a.astype(np.uint8)


def text_boxes(img, max_side=720):
    """Lines of small, high-contrast glyphs of the same height aligned horizontally
    (or vertically, for Japanese credits). Returns boxes in the image's pixel coords."""
    if cv2 is None:
        return []
    g = _as_gray(img)
    h0, w0 = g.shape
    sc = min(1.0, max_side / max(h0, w0))
    if sc < 1:
        g = cv2.resize(g, (int(w0 * sc), int(h0 * sc)), interpolation=cv2.INTER_AREA)
    H, W = g.shape
    k = max(3, int(0.03 * H)) | 1
    se = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
    boxes = []
    for mode in (cv2.MORPH_TOPHAT, cv2.MORPH_BLACKHAT):
        th = cv2.morphologyEx(g, mode, se)
        _, b = cv2.threshold(th, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        if (b > 0).mean() > 0.25 or th.max() < 60:
            continue
        n, lab, st, cen = cv2.connectedComponentsWithStats(b, 8)
        glyphs = []
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if not (0.009 * H <= h <= 0.05 * H) or w > 3.5 * h or w < 1:
                continue
            fill = a / float(w * h)
            if not 0.12 <= fill <= 0.92:
                continue
            # glyph must stand out from its surroundings (text is crisp)
            if th[y:y + h, x:x + w].max() < 70:
                continue
            glyphs.append((x, y, w, h))
        if len(glyphs) < 4:
            continue
        glyphs.sort()
        used = [False] * len(glyphs)
        for i, (x, y, w, h) in enumerate(glyphs):
            if used[i]:
                continue
            line = [i]
            cx1, cy, hh = x + w, y + h / 2, h
            for j in range(i + 1, len(glyphs)):
                if used[j]:
                    continue
                xj, yj, wj, hj = glyphs[j]
                if xj - cx1 > 1.6 * hh:
                    break
                if abs((yj + hj / 2) - cy) < 0.45 * hh and 0.55 < hj / hh < 1.8:
                    line.append(j)
                    cx1 = max(cx1, xj + wj)
            if len(line) >= 4:
                for j in line:
                    used[j] = True
                xs = [glyphs[j][0] for j in line]
                ys = [glyphs[j][1] for j in line]
                xe = [glyphs[j][0] + glyphs[j][2] for j in line]
                ye = [glyphs[j][1] + glyphs[j][3] for j in line]
                bw, bh = max(xe) - min(xs), max(ye) - min(ys)
                # a text line is long and thin, and its glyphs have similar heights
                hs = np.array([glyphs[j][3] for j in line], float)
                # glyphs of a text line are painted in ONE colour (drawings are not)
                inks = np.concatenate([g[glyphs[j][1]:glyphs[j][1] + glyphs[j][3],
                                         glyphs[j][0]:glyphs[j][0] + glyphs[j][2]][
                    b[glyphs[j][1]:glyphs[j][1] + glyphs[j][3], glyphs[j][0]:glyphs[j][0] + glyphs[j][2]] > 0]
                    for j in line])
                if bw > 2.5 * bh and hs.std() / hs.mean() < 0.45 and inks.size and inks.std() < 30:
                    boxes.append((min(xs) / sc, min(ys) / sc, bw / sc, bh / sc))
    return boxes


def text_score(img):
    """~0 no text, 1 = one subtitle line, more = credits / several lines."""
    bx = text_boxes(img)
    if not bx:
        return 0.0
    a = np.asarray(img)
    area = sum(w * h for _, _, w, h in bx) / float(a.shape[0] * a.shape[1])
    return round(len(bx) * 0.5 + area * 40, 2)


def flash_frames(lumas, jump=55):
    """Frames whose mean luma jumps up (white flash) or down (black flash) then comes back."""
    L = np.asarray(lumas, float)
    out = []
    for i in range(1, len(L) - 1):
        if (L[i] - L[i - 1] > jump and L[i] - L[i + 1] > jump * 0.4) or L[i] > 235:
            out.append(i)
    return out


if __name__ == "__main__":
    import sys
    from PIL import Image
    for p in sys.argv[1:]:
        im = Image.open(p).convert("RGB")
        print(p, text_score(im), [tuple(int(v) for v in b) for b in text_boxes(im)])
