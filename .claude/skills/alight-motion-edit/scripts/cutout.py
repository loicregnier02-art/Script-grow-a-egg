#!/usr/bin/env python3
"""Precise cutout of ONLY what will be animated + the picture with that hole repainted.

  python3 cutout.py image.png --out DIR                     # whole character
  python3 cutout.py image.png --out DIR --part 410,380,260,330 [--joint 430,400]
                                                            # ONLY a limb (arm, head, ...)
  python3 cutout.py clip.mp4 --at 5.2 --out DIR [--model isnet-anime] [--keep 1] [--rect x,y,w,h]

RULE: cut out only what moves. A shot that is not animated is NOT cut out (camera
moves are done on the whole picture). To move an arm, cut out the arm only (--part,
coordinates in the picture, use the _source.png / check sheet to read them) and BEND it
(Bend effect, fixed side = the joint) instead of rotating a piece.
--part: the cut follows the character's real outline inside the box; the side of the box
where the limb is attached to the body is detected (or given by --joint) and written in
the json as "bend_origin" (the side that must stay fixed in Bend).

Writes in DIR:
  <name>_perso.png   character, transparent background, cropped to its bounding box
                     (+ margin). Small detached fragments ("bouts") removed, edges
                     de-haloed (no coloured fringe from the old background).
  <name>_fond.png    the ORIGINAL picture with the cut-out part removed and the hole
                     repainted (LaMa AI inpainting if available, else OpenCV).
  <name>_mask.png    the final mask (white = character).
  <name>_source.png  the picture used (black bars removed) = what the json coordinates refer to.
  <name>_check.png   check sheet: cutout on checkerboard / on magenta / repainted
                     background. LOOK AT IT before using the cutout.
  <name>_cutout.json position of the cutout in the original picture (to place it
                     exactly over the background in a plan: x, y, w, h).

Needs: numpy, Pillow, opencv-python-headless, and for the AI mask `rembg` +
`onnxruntime` (model isnet-anime for anime/cartoon, isnet-general-use or u2net for
photos; downloaded once into ~/.u2net). Without rembg: OpenCV GrabCut inside --rect.
Precise outline: SAM ViT-B ONNX (Segment Anything, vietanhdev/segment-anything-onnx-models on
Hugging Face, ~375 MB, downloaded once into ~/.cache/am_skill/ or folder in $AM_SAM_DIR),
prompted by a box (--part / --rect, or the box of the rembg mask). Without it: rembg only.
Repainting: LaMa ONNX (Carve/LaMa-ONNX on Hugging Face, ~200 MB, downloaded once into
~/.cache/am_skill/ or path in $AM_LAMA_MODEL). Without it: OpenCV (smeared on big holes).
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


def inpaint_background(img, mask, grow=0.012):
    """Repaint the hole left by the cut-out part: LaMa (AI) if available, else multi-scale
    OpenCV (smooth but smeared on big holes)."""
    a = np.asarray(img)[:, :, ::-1].copy()
    h, w = a.shape[:2]
    g = max(3, int(min(h, w) * grow))
    hole = cv2.dilate((mask > 0.05).astype(np.uint8) * 255, np.ones((g, g), np.uint8))
    res = lama_inpaint(a, hole)
    if res is not None:
        return Image.fromarray(res[:, :, ::-1]), "lama"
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
    return Image.fromarray(out[:, :, ::-1]), "opencv"


def face_focus(img, alpha, part):
    """Where the character's face is (px). Whole character: top of its mask. Part (arm,
    head...): the whole character is found again (AI mask of the picture) because the part
    alone says nothing about where the face is."""
    W, H = img.size
    hard = alpha > 0.5
    if not part and hard.any():
        ys, xs = np.nonzero(hard)
        top, bot = ys.min(), ys.max()
        upper = ys < top + (bot - top) * 0.3
        return float(xs[upper].mean()), float(top + (bot - top) * 0.18)
    try:
        import framing
        fx, fy, top = framing.focus_point([img], (0, 0, W, H), use_ai=True, want_top=True)
        if top is not None:
            fy = min(fy, top + 0.12)
        return fx * W, fy * H
    except Exception:  # noqa: BLE001
        return W / 2, H * 0.35


SAM_URL = "https://huggingface.co/vietanhdev/segment-anything-onnx-models/resolve/main/sam_vit_b_01ec64.zip"
_SAM = None


def sam_sessions():
    global _SAM
    if _SAM is not None:
        return _SAM or None
    _SAM = False
    try:
        import onnxruntime as ort
    except ImportError:
        return None
    d = os.environ.get("AM_SAM_DIR") or os.path.expanduser("~/.cache/am_skill/sam_vit_b")
    enc, dec = os.path.join(d, "sam_vit_b_01ec64.encoder.onnx"), os.path.join(d, "sam_vit_b_01ec64.decoder.onnx")
    if not (os.path.exists(enc) and os.path.exists(dec)):
        try:
            import urllib.request
            import zipfile
            os.makedirs(d, exist_ok=True)
            print("téléchargement de SAM (détourage précis, ~375 Mo, une seule fois)…")
            z = os.path.join(d, "sam.zip")
            urllib.request.urlretrieve(SAM_URL, z)
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():
                    if n.endswith(".onnx"):
                        with open(os.path.join(d, os.path.basename(n)), "wb") as fh:
                            fh.write(zf.read(n))
            os.remove(z)
        except Exception as e:
            print(f"SAM indisponible ({e}) -> détourage rembg seul")
            return None
    _SAM = (ort.InferenceSession(enc, providers=["CPUExecutionProvider"]),
            ort.InferenceSession(dec, providers=["CPUExecutionProvider"]))
    return _SAM


_SAM_EMB = {}


def sam_segment(img, box, points=()):
    """Mask (float 0/1) of the object inside box=(x,y,w,h); points=[(x,y,1|0)] to add/remove."""
    ss = sam_sessions()
    if ss is None:
        return None
    enc, dec = ss
    a = np.asarray(img)
    h, w = a.shape[:2]
    # the ONNX encoder only maps prompts correctly on a SQUARE picture: on a tall / wide one the
    # masks came out shifted (another object than the one in the box). Pad to a square at the
    # top-left (prompt coordinates unchanged) and crop the mask back.
    n = max(h, w)
    sc = 1024 / n
    key = (a.shape, int(a[::37, ::37].sum()))
    if _SAM_EMB.get("key") != key:
        sq = np.zeros((n, n, 3), np.uint8)
        sq[:h, :w] = a[..., :3]
        r = cv2.resize(sq, (1024, 1024), interpolation=cv2.INTER_AREA)
        _SAM_EMB.update(key=key, emb=enc.run(None, {"input_image": r.astype(np.float32)})[0])
    emb = _SAM_EMB["emb"]
    x, y, bw, bh = box
    coords = [[x, y], [x + bw, y + bh]]
    labels = [2, 3]
    for px, py, lab in points:
        coords.append([px, py])
        labels.append(lab)
    m, iou, _ = dec.run(None, {"image_embeddings": emb, "point_coords": np.array([coords], np.float32) * sc,
                               "point_labels": np.array([labels], np.float32),
                               "mask_input": np.zeros((1, 1, 256, 256), np.float32),
                               "has_mask_input": np.zeros(1, np.float32),
                               "orig_im_size": np.array([n, n], np.float32)})
    mk = (m[0, int(np.argmax(iou[0]))][:h, :w] > 0).astype(np.float32)
    # crisp outline with a 1-px anti-aliased edge (no semi-transparent areas)
    return np.clip(cv2.GaussianBlur(mk, (0, 0), 0.8) * 1.4 - 0.2, 0, 1).astype(np.float32)


def joint_side(img, part, hard):
    """Side of the part box where the BODY continues (shoulder, neck, hip...) = the side
    that must stay fixed in Bend. Segments the whole character around the part with SAM
    and counts body pixels in a strip just outside each side, next to the part."""
    W, H = img.size
    px, py, pw, ph = part
    big = (max(0, px - pw), max(0, py - ph // 2), min(W, px + 2 * pw) - max(0, px - pw),
           min(H, py + ph + ph // 2) - max(0, py - ph // 2))
    ys, xs = np.nonzero(hard)
    if not len(xs):
        return None
    whole = sam_segment(img, big, [(float(xs.mean()), float(ys.mean()), 1)])
    if whole is None:
        return None
    body = (whole > 0.5) & ~hard
    # principal axis of the limb; its two ends; the end that touches the body = the joint
    pts = np.stack([xs, ys], 1).astype(np.float32)
    c = pts.mean(0)
    u = np.linalg.eigh(np.cov((pts - c).T))[1][:, -1]
    proj = (pts - c) @ u
    span = proj.max() - proj.min()
    sw = max(5, int(0.05 * span))
    k = np.ones((2 * sw + 1, 2 * sw + 1), np.uint8)
    score = {}
    for end in (proj < proj.min() + 0.15 * span, proj > proj.max() - 0.15 * span):
        em = np.zeros_like(hard, np.uint8)
        em[ys[end], xs[end]] = 1
        ring = (cv2.dilate(em, k) > 0) & ~hard
        v = (pts[end].mean(0) - c)
        side = ("right" if v[0] > 0 else "left") if abs(v[0]) > abs(v[1]) else ("bottom" if v[1] > 0 else "top")
        score[side] = (body & ring).sum() / max(1, ring.sum())
    best = max(score, key=score.get)
    print("articulation (corps qui continue) :", {k_: round(float(v_), 2) for k_, v_ in score.items()})
    return best if score[best] > 0.05 else None


LAMA_URL = "https://huggingface.co/Carve/LaMa-ONNX/resolve/main/lama_fp32.onnx"
_LAMA = None


def lama_session():
    global _LAMA
    if _LAMA is not None:
        return _LAMA or None
    _LAMA = False
    try:
        import onnxruntime as ort
    except ImportError:
        return None
    path = os.environ.get("AM_LAMA_MODEL") or os.path.expanduser("~/.cache/am_skill/lama_fp32.onnx")
    if not os.path.exists(path):
        try:
            import urllib.request
            os.makedirs(os.path.dirname(path), exist_ok=True)
            print("téléchargement du modèle LaMa (repeint IA, ~200 Mo, une seule fois)…")
            urllib.request.urlretrieve(LAMA_URL, path + ".part")
            os.replace(path + ".part", path)
        except Exception as e:  # offline / blocked
            print(f"LaMa indisponible ({e}) -> repeint OpenCV")
            return None
    _LAMA = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    return _LAMA


def lama_inpaint(bgr, hole):
    """Repaint `hole` (uint8 0/255) with LaMa on a crop around it (keeps full resolution
    outside the hole). Returns BGR uint8 or None."""
    sess = lama_session()
    if sess is None:
        return None
    h, w = hole.shape
    ys, xs = np.nonzero(hole)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = int(max(x1 - x0, y1 - y0) * 2.0) + 32          # context around the hole
    side = min(side, max(h, w))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    X0 = int(np.clip(cx - side // 2, 0, max(0, w - side)))
    Y0 = int(np.clip(cy - side // 2, 0, max(0, h - side)))
    X1, Y1 = min(w, X0 + side), min(h, Y0 + side)
    crop = bgr[Y0:Y1, X0:X1]
    hm = hole[Y0:Y1, X0:X1]
    im = cv2.resize(crop[:, :, ::-1], (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    mk = (cv2.resize(hm, (512, 512), interpolation=cv2.INTER_NEAREST) > 0).astype(np.float32)
    out = sess.run(None, {"image": im.transpose(2, 0, 1)[None], "mask": mk[None, None]})[0][0]
    out = np.clip(out.transpose(1, 2, 0), 0, 255).astype(np.uint8)[:, :, ::-1]
    out = cv2.resize(out, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_CUBIC)
    feather = cv2.GaussianBlur(hm.astype(np.float32) / 255, (0, 0), 2)[..., None]
    feather = np.maximum(feather, (hm > 0)[..., None].astype(np.float32))
    res = bgr.copy()
    res[Y0:Y1, X0:X1] = (out * feather + crop * (1 - feather)).astype(np.uint8)
    return res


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
    ap.add_argument("--part", help="x,y,w,h: cut out ONLY this part (arm, head...) of the character")
    ap.add_argument("--joint", help="x,y of the joint (shoulder, neck...) = fixed side of the Bend")
    ap.add_argument("--add", help="x,y;x,y... points that BELONG to the part (hair, hand...) when the box "
                                  "alone misses a piece")
    ap.add_argument("--remove", help="x,y;x,y... points that must NOT be in the part (background, other limb)")
    ap.add_argument("--mask", help="PNG (white / alpha = the part) to use INSTEAD of SAM: for very busy drawings "
                                   "where SAM keeps picking the wrong object (outline traced by hand)")
    ap.add_argument("--margin", type=float, default=0.004, help="transparent margin around the PNG")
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

    part = tuple(int(v) for v in a.part.split(",")) if a.part else None
    alpha, method = None, ""
    box = part or rect
    if box is None:
        rough = ai_mask(img, a.model)
        if rough is not None:
            rough = clean_mask(rough, a.keep)
            ys, xs = np.nonzero(rough > 0.5)
            if len(xs) and (rough > 0.5).mean() < 0.6:
                box = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min()), int(ys.max() - ys.min()))
            else:
                print("⚠ le masque automatique prend presque toute l'image (dessin chargé) : "
                      "donne la zone du perso avec --rect x,y,w,h")
            alpha, method = rough, f"rembg/{a.model}"
    pts = [(float(x), float(y), 1) for x, y in (q.split(",") for q in (a.add or "").split(";") if q)]
    pts += [(float(x), float(y), 0) for x, y in (q.split(",") for q in (a.remove or "").split(";") if q)]
    if a.mask:
        mk = Image.open(a.mask)
        mk = mk.split()[-1] if mk.mode in ("RGBA", "LA") else mk.convert("L")
        if mk.size != img.size:
            mk = mk.resize(img.size, Image.LANCZOS)
        alpha, method = np.asarray(mk, np.float32) / 255.0, "masque fourni"
        if box is None:
            ys, xs = np.nonzero(alpha > 0.5)
            box = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min()) + 1, int(ys.max() - ys.min()) + 1)
            if a.part is None and a.joint:
                part = box
    elif box is not None:
        sm = sam_segment(img, box, pts)
        if sm is not None:
            alpha, method = sm, "sam" + ("+rembg" if method else "")
    if alpha is None:
        alpha = ai_mask(img, a.model)
        method = f"rembg/{a.model}"
        if alpha is None:
            print("rembg absent -> GrabCut (moins précis). Installe: pip install rembg onnxruntime")
            alpha = grabcut_mask(img, rect)
            method = "grabcut"
        if box is not None:
            x, y, w, h = box
            lim = np.zeros_like(alpha)
            lim[y:y + h, x:x + w] = 1
            alpha = alpha * lim
    alpha = clean_mask(alpha, 1 if part else a.keep)
    if alpha.max() < 0.5:
        sys.exit("rien trouvé (essaie --rect / --part, ou --model u2net)")
    origin = None
    if part:
        px, py, pw_, ph_ = part
        hard = alpha > 0.5
        # side where the limb is attached = the box side the mask touches the most
        sides = {"top": hard[py, px:px + pw_].sum() if py > 0 else 0,
                 "bottom": hard[min(H - 1, py + ph_ - 1), px:px + pw_].sum() if py + ph_ < H else 0,
                 "left": hard[py:py + ph_, px].sum() if px > 0 else 0,
                 "right": hard[py:py + ph_, min(W - 1, px + pw_ - 1)].sum() if px + pw_ < W else 0}
        if a.joint:
            jx, jy = (float(v) for v in a.joint.split(","))
            dist = {"top": abs(jy - py), "bottom": abs(jy - (py + ph_)), "left": abs(jx - px),
                    "right": abs(jx - (px + pw_))}
            origin = min(dist, key=dist.get)
        else:
            origin = joint_side(img, part, hard) or max(sides, key=sides.get)
        print(f"partie découpée : côté fixe (articulation) = {origin}")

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
    repaint = None
    if not a.no_bg:
        bg, repaint = inpaint_background(img, alpha, grow=0.02 if a.part else 0.012)
        # ghost check: if the repainted hole still looks like the character, it would stay
        # visible BEHIND the cut-out when it moves -> repaint again with a wider hole
        inside = alpha > 0.5
        if inside.any():
            diff = np.abs(np.asarray(bg, np.float32) - np.asarray(img, np.float32)).mean(axis=2)[inside].mean()
            if diff < 14:
                print(f"  ⚠ fond repeint trop proche de l'original (écart {diff:.1f}) : on repeint plus large")
                bg, repaint = inpaint_background(img, alpha, grow=0.045)
                diff = np.abs(np.asarray(bg, np.float32) - np.asarray(img, np.float32)).mean(axis=2)[inside].mean()
                if diff < 14:
                    print("  ⚠ le personnage se devine encore dans le fond repeint : vérifie *_check.png "
                          "(sinon : ne fais pas bouger la découpe hors de sa place)")
        bg.save(os.path.join(a.out, f"{name}_fond.png"))
        files.append(f"{name}_fond.png")

    focus = face_focus(img, alpha, bool(a.part))
    info = {"source": f"{name}_source.png", "original": a.src, "method": method, "size": [W, H],
            "perso": {"file": f"{name}_perso.png", "x": (x0 + x1) / 2, "y": (y0 + y1) / 2,
                      "w": x1 - x0, "h": y1 - y0},
            "fond": f"{name}_fond.png" if bg else None, "repaint": repaint,
            "part": bool(a.part), "bend_origin": origin or "bottom",
            "coverage": round(float((alpha > 0.5).mean()), 3),
            # face of the WHOLE character (px in the source): zooms / rotations of the scene
            # turn around it, never around the screen centre (which zoomed into the feet)
            "focus": [round(focus[0], 1), round(focus[1], 1)]}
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
