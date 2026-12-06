#!/usr/bin/env python3
"""Smart framing of images/videos for a vertical edit: never black bars, never a cut head.

  python3 framing.py clip.mp4 img.png ... [--width 1080 --height 1920] [--check DIR]

For each media:
  * content box  : detects bars baked into the source (black/flat letterbox or pillarbox,
                   TikTok re-uploads, 4:3 in 16:9...) -> they are pushed off-screen.
  * focus point  : where the character is (AI mask with rembg if installed, else a
                   saliency map), biased toward the head -> the 9:16 crop is centred on it.
  * result       : size (px, for the AM layer) and the x/y offset to apply so the content
                   covers the screen with a small margin for shakes.

build_am_xml.py and preview_plan.py call prepare_media() automatically for every
image/video layer with fit "cover" (default). Layer fields to override:
  "crop": [x0, y0, x1, y1]   content box in source pixels
  "focus": [fx, fy]          focus point, 0-1 in the source (0.5,0.3 = centre, upper third)
  "frame_margin": 1.06       extra zoom so shakes never reveal an edge (1 = none)
  "head_top": 0.12           y (0-1 in the source) of the top of the head: kept on screen
  "auto_frame": false        disable (plain cover, centred)
Zooms and rotations of a framed layer turn around its subject (pivot = focus on screen).
Results are cached in <media_dir>/.am_framing.json.
"""
import argparse
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi")
_MASK_SESSION = None


def is_video(path):
    return path.lower().endswith(VIDEO_EXT)


def video_duration(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                              "default=nw=1:nk=1", path], capture_output=True, text=True, timeout=30).stdout
        return float(out.strip())
    except Exception:
        return 0.0


def grab_frame(path, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path, "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    if not raw:
        return None
    return Image.open(io.BytesIO(raw)).convert("RGB")


def sample_frames(path, t0=None, t1=None, n=6):
    if not is_video(path):
        return [Image.open(path).convert("RGB")]
    dur = video_duration(path)
    a = 0.0 if t0 is None else t0
    b = dur if t1 is None else min(dur, t1) if dur else t1
    if not b or b <= a:
        b = a + 1.0
    ts = [a + (b - a) * (i + 0.5) / n for i in range(n)]
    frames = [f for f in (grab_frame(path, t) for t in ts) if f is not None]
    return frames


# ------------------------------------------------------------------ bars
def content_box(frames, tol=14.0):
    """Bounding box of the real picture (removes flat bars on any side)."""
    arr = np.stack([np.asarray(f.convert("L"), dtype=np.float32) for f in frames])  # n,h,w
    n, h, w = arr.shape

    def flat_lines(axis):
        # a row/col is "bar" if, in every frame, it is nearly uniform and dark-ish/flat,
        # and it does not change over time
        if axis == 0:  # rows
            std_in = arr.std(axis=2).max(axis=0)
            mean = arr.mean(axis=2)
        else:
            std_in = arr.std(axis=1).max(axis=0)
            mean = arr.mean(axis=1)
        std_t = mean.std(axis=0)
        return (std_in < tol) & (std_t < tol)

    rows, cols = flat_lines(0), flat_lines(1)

    def run(mask):
        a = 0
        while a < len(mask) and mask[a]:
            a += 1
        b = len(mask)
        while b > a and mask[b - 1]:
            b -= 1
        return a, b

    y0, y1 = run(rows)
    x0, x1 = run(cols)
    # ignore tiny "bars" (compression noise) and absurd results
    if y0 < h * 0.015:
        y0 = 0
    if h - y1 < h * 0.015:
        y1 = h
    if x0 < w * 0.015:
        x0 = 0
    if w - x1 < w * 0.015:
        x1 = w
    if (x1 - x0) < w * 0.25 or (y1 - y0) < h * 0.25:
        return 0, 0, w, h
    # step 2px inside to drop the soft edge of the bar
    if x0:
        x0 += 2
    if x1 < w:
        x1 -= 2
    if y0:
        y0 += 2
    if y1 < h:
        y1 -= 2
    return int(x0), int(y0), int(x1), int(y1)


# ------------------------------------------------------------------ focus
def _ai_mask(img):
    global _MASK_SESSION
    try:
        from rembg import new_session, remove
    except ImportError:
        return None
    try:
        if _MASK_SESSION is None:
            _MASK_SESSION = new_session(os.environ.get("AM_REMBG_MODEL_NAME", "isnet-anime"))
        small = img.copy()
        small.thumbnail((512, 512))
        m = remove(small, session=_MASK_SESSION, only_mask=True, post_process_mask=False)
        return np.asarray(m.convert("L"), dtype=np.float32) / 255.0
    except Exception:
        return None


def _saliency(img):
    """Spectral-residual saliency (Hou & Zhang 2007) at 64 px + centre prior."""
    g = np.asarray(img.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float32)
    F = np.fft.fft2(g)
    logA = np.log(np.abs(F) + 1e-6)
    ph = np.angle(F)
    k = np.ones((3, 3)) / 9
    pad = np.pad(logA, 1, mode="wrap")
    avg = sum(pad[i:i + 64, j:j + 64] * k[i, j] for i in range(3) for j in range(3))
    sal = np.abs(np.fft.ifft2(np.exp(logA - avg + 1j * ph))) ** 2
    sal = np.asarray(Image.fromarray((sal / sal.max() * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR),
                     dtype=np.float32) / 255
    try:
        import cv2
        sal = cv2.GaussianBlur(sal, (0, 0), max(img.size) / 40)
    except ImportError:
        pass
    h, w = sal.shape
    yy, xx = np.mgrid[0:h, 0:w]
    prior = np.exp(-(((xx / w - 0.5) / 0.35) ** 2 + ((yy / h - 0.45) / 0.45) ** 2))
    return sal * prior


def focus_point(frames, box, use_ai=True, want_top=False):
    """Return (fx, fy) normalised in the source frame: centre of the subject, head-biased.
    want_top=True -> (fx, fy, top): top = normalised y of the top of the subject (head), or None."""
    x0, y0, x1, y1 = box
    pts = []
    tops = []
    for f in frames[:4]:
        crop = f.crop(box)
        m = _ai_mask(crop) if use_ai else None
        # a mask covering most of the picture (busy manga panel) says nothing about the subject
        if m is not None and 0.01 < (m > 0.5).mean() < 0.6:
            hard = m > 0.5
            ys, xs = np.nonzero(hard)
            top, bot = ys.min(), ys.max()
            # ignore thin stray bits at the top: first row holding 2 % of the subject's width
            rows = hard.sum(axis=1)
            ok = np.nonzero(rows > 0.02 * hard.shape[1])[0]
            if len(ok):
                tops.append(ok[0] / m.shape[0])
            # horizontal: mass centre of the upper half of the subject (face/torso)
            upper = ys < top + (bot - top) * 0.5
            cx = xs[upper].mean() if upper.any() else xs.mean()
            cy = top + (bot - top) * 0.32
            pts.append((cx / m.shape[1], cy / m.shape[0], 2.0))
        else:
            s = _saliency(crop)
            thr = np.quantile(s, 0.9)
            ys, xs = np.nonzero(s >= thr)
            wts = s[ys, xs]
            pts.append((float((xs * wts).sum() / wts.sum()) / s.shape[1],
                        float((ys * wts).sum() / wts.sum()) / s.shape[0], 1.0))
    W0, H0 = frames[0].size
    if not pts:
        return (0.5, 0.45, None) if want_top else (0.5, 0.45)
    a = np.array(pts)
    fx = float((a[:, 0] * a[:, 2]).sum() / a[:, 2].sum())
    fy = float((a[:, 1] * a[:, 2]).sum() / a[:, 2].sum())
    # back to full-frame normalised coordinates
    res = ((x0 + fx * (x1 - x0)) / W0, (y0 + fy * (y1 - y0)) / H0)
    if not want_top:
        return res
    top = (y0 + min(tops) * (y1 - y0)) / H0 if tops else None
    return res + (top,)


# ------------------------------------------------------------------ layout
def layout(src_wh, box, focus, W, H, margin=1.0, top=None, headroom=0.06):
    """Scale + offset so the content box covers W x H, focus as central as possible,
    and the top of the subject (head, normalised `top`) at least `headroom`*H below the
    top of the screen whenever the picture allows it. Returns (half_w, half_h, dx, dy, scale)."""
    w, h = src_wh
    x0, y0, x1, y1 = box
    cw, ch = x1 - x0, y1 - y0
    s = max(W / cw, H / ch) * margin
    ccx, ccy = (x0 + x1) / 2, (y0 + y1) / 2
    fx, fy = focus[0] * w, focus[1] * h
    # room to slide while still covering the screen
    rx = max(0.0, cw * s / 2 - W / 2)
    ry = max(0.0, ch * s / 2 - H / 2)
    sx = float(np.clip((ccx - fx) * s, -rx, rx))
    sy = float(np.clip((ccy - fy) * s, -ry, ry))
    # offset of the image centre relative to the screen centre
    dx = -(ccx - w / 2) * s + sx
    dy = -(ccy - h / 2) * s + sy
    if top is None and ch * s > H * 1.12:
        # vertical crop without a reliable subject mask: faces are usually in the upper part
        top = y0 / h + 0.04 * ch / h
    if top is not None:
        y_top = H / 2 + dy + (top * h - h / 2) * s          # screen y of the head
        if y_top < headroom * H:
            dy_max = -H / 2 - (y0 - h / 2) * s               # box top must stay at/above the screen top
            dy = min(dy + headroom * H - y_top, dy_max)
    return w * s / 2, h * s / 2, dx, dy, s


class Cache:
    def __init__(self, media_dir):
        self.path = os.path.join(media_dir, ".am_framing.json")
        try:
            self.d = json.load(open(self.path))
        except Exception:
            self.d = {}

    def key(self, path, t0, t1):
        st = os.stat(path)
        return f"{os.path.basename(path)}|{st.st_size}|{int(st.st_mtime)}|{t0}|{t1}"

    def save(self):
        try:
            json.dump(self.d, open(self.path, "w"), indent=0)
        except OSError:
            pass


def analyze(path, t0=None, t1=None, use_ai=True, cache=None):
    k = cache.key(path, t0, t1) if cache else None
    if cache and k in cache.d and "top" in cache.d[k]:
        return cache.d[k]
    frames = sample_frames(path, t0, t1)
    if not frames:
        return None
    box = content_box(frames)
    fx, fy, top = focus_point(frames, box, use_ai, want_top=True)
    res = {"size": list(frames[0].size), "box": list(box), "focus": [round(fx, 4), round(fy, 4)],
           "top": None if top is None else round(top, 4)}
    if cache:
        cache.d[k] = res
    return res


def prepare_media(plan, media_dir, use_ai=True, log=print):
    """Fill size/x/y of every image/video layer with fit cover so nothing is ever empty."""
    W, H = plan["width"], plan["height"]
    cache = Cache(media_dir)
    for L in plan.get("layers", []):
        if L.get("type") not in ("image", "video") or L.get("_framed") or L.get("frame_with"):
            continue
        if L.get("size") or L.get("fit", "cover") != "cover" or L.get("auto_frame") is False:
            continue
        path = os.path.join(media_dir, L.get("src", ""))
        if not os.path.exists(path):
            continue
        t0 = L.get("in", 0.0) if L.get("type") == "video" else None
        t1 = None
        if t0 is not None and "start" in L and "end" in L:
            try:
                import am_core as core
                t1 = t0 + core.resolve_time(plan, L["end"]) - core.resolve_time(plan, L["start"])
            except Exception:
                t1 = None
        info = analyze(path, t0, t1, use_ai, cache)
        if not info:
            continue
        box = L.get("crop") or info["box"]
        focus = L.get("focus") or info["focus"]
        sw, sh = info["size"]
        bars = box != [0, 0, sw, sh] and list(box) != [0, 0, sw, sh]
        margin = L.get("frame_margin", 1.06 if bars else 1.03)
        top = L.get("head_top", info.get("top"))
        hw, hh, dx, dy, s = layout((sw, sh), box, focus, W, H, margin, top=top)
        L["size"] = [round(2 * hw, 1), round(2 * hh, 1)]
        L["x"] = L.get("x", W / 2) + dx
        L["y"] = L.get("y", H / 2) + dy
        # zooms / rotations happen around the SUBJECT (its face), not the screen centre:
        # a push-in goes towards the character instead of cutting its head off
        px = L["x"] + (focus[0] * sw - sw / 2) * s
        py = L["y"] + (focus[1] * sh - sh / 2) * s
        piv = [round(float(np.clip(px, 0.2 * W, 0.8 * W)), 1), round(float(np.clip(py, 0.22 * H, 0.65 * H)), 1)]
        L["_framed"] = {"box": box, "focus": focus, "scale": round(s, 3), "dx": round(dx, 1), "dy": round(dy, 1),
                        "bars": bars, "top": top, "pivot": piv}
        if bars:
            log(f"  cadrage {L.get('label', L['src'])}: bandes détectées {box} sur {sw}x{sh} -> rognées")
    # layers that must show EXACTLY the same framing as another one (inset transitions:
    # the small box that grows becomes the next shot without any jump)
    by_label = {L.get("label"): L for L in plan.get("layers", [])}
    for L in plan.get("layers", []):
        ref = by_label.get(L.get("frame_with"))
        if not ref or L.get("_framed"):
            continue
        for k in ("size", "x", "y", "crop", "_framed"):
            if k in ref:
                L[k] = json.loads(json.dumps(ref[k]))
    cache.save()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", nargs="+")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--no-ai", action="store_true")
    ap.add_argument("--check", help="folder for check images (crop drawn on the source)")
    a = ap.parse_args()
    for p in a.media:
        info = analyze(p, use_ai=not a.no_ai)
        if not info:
            print(p, ": illisible")
            continue
        sw, sh = info["size"]
        hw, hh, dx, dy, s = layout((sw, sh), info["box"], info["focus"], a.width, a.height, 1.03,
                                   top=info.get("top"))
        print(f"{os.path.basename(p)}: {sw}x{sh} contenu={info['box']} focus={info['focus']} "
              f"-> taille {2 * hw:.0f}x{2 * hh:.0f}, décalage ({dx:+.0f},{dy:+.0f})")
        if a.check:
            os.makedirs(a.check, exist_ok=True)
            f = sample_frames(p, n=1)[0]
            d = ImageDraw.Draw(f)
            d.rectangle(info["box"], outline=(255, 0, 0), width=4)
            # visible window in source coordinates
            vw, vh = a.width / s, a.height / s
            cx = sw / 2 - dx / s
            cy = sh / 2 - dy / s
            d.rectangle([cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2], outline=(0, 255, 0), width=5)
            fx, fy = info["focus"][0] * sw, info["focus"][1] * sh
            d.ellipse([fx - 12, fy - 12, fx + 12, fy + 12], outline=(255, 255, 0), width=4)
            if info.get("top") is not None:
                ty = info["top"] * sh
                d.line([(0, ty), (sw, ty)], fill=(0, 200, 255), width=3)   # top of the head
            out = os.path.join(a.check, os.path.splitext(os.path.basename(p))[0] + "_cadrage.png")
            f.save(out)
            print("   ", out)


if __name__ == "__main__":
    sys.exit(main())
