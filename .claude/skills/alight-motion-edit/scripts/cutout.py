#!/usr/bin/env python3
"""Clean character cutout + background with the hole repainted.

  python3 cutout.py image.png --out DIR [--model isnet-anime] [--keep 1] [--rect x,y,w,h]
  python3 cutout.py clip.mp4 --at 5.2 --out DIR          # cut a frame of a video

Writes in DIR:
  <name>_perso.png   character, transparent background, cropped to its bounding box
                     (+ margin). Small detached fragments ("bouts") removed, edges
                     de-haloed (no coloured fringe from the old background).
  <name>_fond.png    the ORIGINAL picture with the character removed and the hole
                     repainted (inpainting) -> usable as a parallax background.
  <name>_mask.png    the final mask (white = character).
  <name>_source.png  the picture used (black bars removed) = what the json coordinates refer to.
  <name>_check.png   check sheet: cutout on checkerboard / on magenta / repainted
                     background. LOOK AT IT before using the cutout.
  <name>_cutout.json position of the cutout in the original picture (to place it
                     exactly over the background in a plan: x, y, w, h).

Needs: numpy, Pillow, opencv-python-headless, and for the AI mask `rembg` +
`onnxruntime` (model isnet-anime for anime/cartoon, isnet-general-use or u2net for
photos; downloaded once into ~/.u2net). Without rembg: OpenCV GrabCut inside --rect.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

try:
    import cv2
except ImportError:
    sys.exit("pip install opencv-python-headless  (nécessaire pour cutout.py)")


def load_input(path, at):
    if path.lower().endswith((".mp4", ".mov", ".m4v", ".webm", ".mkv")):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at or 0), "-i", path, "-frames:v", "1",
                              "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
        import io
        return Image.open(io.BytesIO(raw)).convert("RGB")
    return Image.open(path).convert("RGB")


def ai_mask(img, model):
    try:
        from rembg import new_session, remove
    except ImportError:
        return None
    local = os.environ.get("AM_REMBG_MODEL")  # path to a .onnx already downloaded
    if local and os.path.exists(local):
        os.environ.setdefault("U2NET_HOME", os.path.dirname(local))
    sess = new_session(model)
    m = remove(img, session=sess, only_mask=True, post_process_mask=False)
    return np.asarray(m.convert("L"), dtype=np.float32) / 255.0


def grabcut_mask(img, rect):
    a = np.asarray(img)[:, :, ::-1].copy()
    h, w = a.shape[:2]
    if rect is None:
        rect = (int(w * 0.12), int(h * 0.05), int(w * 0.76), int(h * 0.93))
    mask = np.zeros((h, w), np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(a, mask, rect, bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
    return np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1.0, 0.0).astype(np.float32)


def clean_mask(alpha, keep=1, min_part=0.04):
    """Remove fragments, fill pin-holes, keep soft edges."""
    h, w = alpha.shape
    hard = (alpha > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    if n <= 1:
        return alpha
    areas = stats[1:, cv2.CC_STAT_AREA]
    order = np.argsort(-areas)
    big = areas[order[0]]
    keep_ids = set()
    main = np.zeros_like(hard)
    for rank, i in enumerate(order):
        if rank < keep or areas[i] >= min_part * big:
            keep_ids.add(i + 1)
    for i in keep_ids:
        main[lab == i] = 1
    # parts attached to the main body by a thin bridge stay; isolated crumbs go
    # fill small holes only (keep real gaps between arms/legs)
    inv = (1 - main).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv, 4)
    for i in range(1, n2):
        x, y, ww, hh, area = st2[i]
        touches = x == 0 or y == 0 or x + ww >= w or y + hh >= h
        if not touches and area < 0.002 * h * w:
            main[lab2 == i] = 1
    # soft edge: keep the AI alpha near the edge, 0 elsewhere
    near = cv2.dilate(main, np.ones((5, 5), np.uint8))
    soft = np.where(near > 0, alpha, 0.0)
    soft = np.where(main > 0, np.maximum(soft, 0.0), soft)
    # shave 1 px of halo, then feather 1 px
    k = max(1, round(min(h, w) / 900))
    er = cv2.erode(soft, np.ones((2 * k + 1, 2 * k + 1), np.uint8))
    out = cv2.GaussianBlur(er, (0, 0), k * 0.8)
    return np.clip(out, 0, 1)


def decontaminate(rgb, alpha):
    """Replace semi-transparent edge colours by colours pulled from inside the character
    (removes the halo of the old background around hair/edges)."""
    solid = (alpha > 0.95).astype(np.float32)
    bn = cv2.GaussianBlur(rgb * solid[..., None], (0, 0), 4)
    bd = cv2.GaussianBlur(solid, (0, 0), 4)[..., None]
    inside = bn / np.maximum(bd, 1e-4)
    edge = (alpha > 0.02) & (alpha < 0.95) & (bd[..., 0] > 0.02)
    out = rgb.copy()
    out[edge] = inside[edge]
    return out


def inpaint_background(img, mask, grow=0.02):
    """Repaint the hole left by the character (multi-scale so big holes stay smooth)."""
    a = np.asarray(img)[:, :, ::-1].copy()
    h, w = a.shape[:2]
    g = max(3, int(min(h, w) * grow))
    hole = cv2.dilate((mask > 0.05).astype(np.uint8) * 255, np.ones((g, g), np.uint8))
    # 1) coarse fill at 1/4 res (fills large areas with surrounding colours)
    sc = 0.25
    small = cv2.resize(a, (max(8, int(w * sc)), max(8, int(h * sc))), interpolation=cv2.INTER_AREA)
    hs = cv2.resize(hole, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
    hs = cv2.dilate(hs, np.ones((3, 3), np.uint8))
    fill_small = cv2.inpaint(small, hs, 7, cv2.INPAINT_TELEA)
    coarse = cv2.resize(fill_small, (w, h), interpolation=cv2.INTER_CUBIC)
    base = a.copy()
    base[hole > 0] = coarse[hole > 0]
    # 2) fine pass on a thin ring at full res for crisp continuation of edges
    ring = cv2.subtract(hole, cv2.erode(hole, np.ones((g, g), np.uint8)))
    fine = cv2.inpaint(base, ring, 5, cv2.INPAINT_TELEA)
    # 3) soften the repainted area a bit and add grain so it does not look smeared
    soft = cv2.GaussianBlur(fine, (0, 0), max(1.5, g / 6))
    m = cv2.GaussianBlur(hole.astype(np.float32) / 255, (0, 0), g / 3)[..., None]
    out = fine * (1 - m * 0.6) + soft * (m * 0.6)
    noise = np.random.default_rng(0).normal(0, 3.0, out.shape)
    out = np.where(hole[..., None] > 0, out + noise, out)
    out = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(out[:, :, ::-1])


def checker(w, h, s=24):
    im = Image.new("RGB", (w, h), (200, 200, 200))
    d = ImageDraw.Draw(im)
    for y in range(0, h, s):
        for x in range(0, w, s):
            if (x // s + y // s) % 2:
                d.rectangle([x, y, x + s - 1, y + s - 1], fill=(150, 150, 150))
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--out", required=True)
    ap.add_argument("--at", type=float, help="time (s) when src is a video")
    ap.add_argument("--model", default="isnet-anime",
                    help="isnet-anime (anime/cartoon), isnet-general-use, u2net, u2net_human_seg")
    ap.add_argument("--keep", type=int, default=1, help="number of separate characters/objects to keep")
    ap.add_argument("--rect", help="x,y,w,h zone of the character (GrabCut fallback, or to limit the AI mask)")
    ap.add_argument("--margin", type=float, default=0.04)
    ap.add_argument("--no-bg", action="store_true", help="do not repaint the background")
    ap.add_argument("--keep-bars", action="store_true", help="do not remove black bars baked in the picture")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    name = os.path.splitext(os.path.basename(a.src))[0] + (f"_{a.at:g}s" if a.at is not None else "")
    img = load_input(a.src, a.at)
    if not a.keep_bars:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from framing import content_box
        box = content_box([img])
        if box != (0, 0) + img.size:
            print(f"bandes noires retirées : {img.size} -> {box}")
            img = img.crop(box)
    W, H = img.size
    rect = tuple(int(v) for v in a.rect.split(",")) if a.rect else None

    alpha = ai_mask(img, a.model)
    method = f"rembg/{a.model}"
    if alpha is None:
        print("rembg absent -> GrabCut (moins précis). Installe: pip install rembg onnxruntime")
        alpha = grabcut_mask(img, rect)
        method = "grabcut"
    elif rect:
        x, y, w, h = rect
        lim = np.zeros_like(alpha)
        lim[y:y + h, x:x + w] = 1
        alpha = alpha * lim
    alpha = clean_mask(alpha, a.keep)
    if alpha.max() < 0.5:
        sys.exit("aucun personnage trouvé (essaie --model u2net ou --rect)")

    rgb = np.asarray(img, dtype=np.float32)
    rgb2 = decontaminate(rgb, alpha)
    rgba = np.dstack([rgb2, alpha * 255]).clip(0, 255).astype(np.uint8)
    ys, xs = np.where(alpha > 0.02)
    m = int(max(W, H) * a.margin)
    x0, y0 = int(max(0, xs.min() - m)), int(max(0, ys.min() - m))
    x1, y1 = int(min(W, xs.max() + m + 1)), int(min(H, ys.max() + m + 1))
    perso = Image.fromarray(rgba, "RGBA").crop((x0, y0, x1, y1))
    perso.save(os.path.join(a.out, f"{name}_perso.png"))
    Image.fromarray((alpha * 255).astype(np.uint8)).save(os.path.join(a.out, f"{name}_mask.png"))

    img.save(os.path.join(a.out, f"{name}_source.png"))
    files = [f"{name}_perso.png", f"{name}_mask.png", f"{name}_source.png"]
    bg = None
    if not a.no_bg:
        bg = inpaint_background(img, alpha)
        bg.save(os.path.join(a.out, f"{name}_fond.png"))
        files.append(f"{name}_fond.png")

    info = {"source": f"{name}_source.png", "original": a.src, "method": method, "size": [W, H],
            "perso": {"file": f"{name}_perso.png", "x": (x0 + x1) / 2, "y": (y0 + y1) / 2,
                      "w": x1 - x0, "h": y1 - y0},
            "fond": f"{name}_fond.png" if bg else None,
            "coverage": round(float((alpha > 0.5).mean()), 3)}
    json.dump(info, open(os.path.join(a.out, f"{name}_cutout.json"), "w"), indent=1)

    # check sheet
    tw = 360
    th = int(H * tw / W)
    pw, ph = perso.size
    sc = min(tw / pw, th / ph)
    p_small = perso.resize((max(1, int(pw * sc)), max(1, int(ph * sc))), Image.LANCZOS)
    cells = []
    for bgc in (checker(tw, th), Image.new("RGB", (tw, th), (255, 0, 255))):
        c = bgc.copy()
        c.paste(p_small, ((tw - p_small.width) // 2, (th - p_small.height) // 2), p_small)
        cells.append(c)
    cells.append((bg or img).resize((tw, th)))
    cells.append(img.resize((tw, th)))
    sheet = Image.new("RGB", (tw * len(cells), th + 18), "black")
    d = ImageDraw.Draw(sheet)
    for i, (c, lab) in enumerate(zip(cells, ["detoure (damier)", "detoure (magenta)", "fond repeint", "original"])):
        sheet.paste(c, (i * tw, 18))
        d.text((i * tw + 4, 3), lab, fill="yellow")
    sheet.save(os.path.join(a.out, f"{name}_check.png"))
    files.append(f"{name}_check.png")
    print(f"{method} | personnage {x1 - x0}x{y1 - y0} px, {info['coverage'] * 100:.0f}% de l'image")
    print("fichiers:", *[os.path.join(a.out, f) for f in files], sep="\n  ")


if __name__ == "__main__":
    main()
