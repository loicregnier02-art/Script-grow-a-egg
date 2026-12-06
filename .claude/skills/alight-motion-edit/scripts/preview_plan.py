#!/usr/bin/env python3
"""Render an MP4 of a plan (the same keyframes that go in the XML).

  python3 preview_plan.py plan.json --out preview.mp4            # quick check (scale 0.5)
  python3 preview_plan.py plan.json --out edit.mp4 --final       # full 1080x1920, all CPU cores, best quality
  (default = full resolution too; --fast = half resolution for quick checks only)
          [--scale 0.5] [--jobs 4] [--media-dir DIR] [--from 4 --to 9] [--frames-sheet sheet.png]

Purpose: check timing on the music, framing, motion and the feel of the hits, and
give the user a watchable render. Effects are close approximations of the Alight
Motion ones: mirror edges (Tile), motion blur (as many sub-frames as the motion
needs -> smooth streaks, no ghost copies), directional / zoom / spin / gaussian
blur, exposure flash, RGB split, glitch, shake, b&w, wave, stretch, sharpen,
contrast, saturation, vignette.
Needs numpy + Pillow + ffmpeg (+ opencv-python-headless, strongly recommended).
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import random
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    import cv2
    cv2.setNumThreads(1)
except ImportError:  # pragma: no cover
    sys.exit("pip install opencv-python-headless  (nécessaire pour preview_plan.py)")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import am_core as core  # noqa: E402
from build_am_xml import fit_half_size, image_size, video_size  # noqa: E402
import framing  # noqa: E402

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def find_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def keys_to_track(keys, fps):
    return [(f / fps, v, e) for f, v, e in keys]


def premul(im):
    """PIL RGBA -> premultiplied uint8 numpy array (h, w, 4)."""
    a = np.asarray(im.convert("RGBA"), dtype=np.uint16)
    out = a.copy()
    out[..., :3] = (a[..., :3] * a[..., 3:4] + 127) // 255
    return out.astype(np.uint8)


class LayerR:
    def __init__(self, plan, L, comp, S, media_dir):
        self.L, self.comp, self.S = L, comp, S
        self.kind = L.get("type", "image")
        self.fps = plan["fps"]
        W, H = plan["width"], plan["height"]
        self.tracks = {}
        for p, v in comp["props"].items():
            self.tracks[p] = keys_to_track(v, self.fps) if isinstance(v, list) else v
        self.fx = []
        for key, params in comp["effects"]:
            pr = {}
            for n, v in params.items():
                pr[n] = keys_to_track(v, self.fps) if isinstance(v, list) else v
            self.fx.append((key, pr))
        self.mirror = any(k == "tile" for k, _ in self.fx)
        self.mblur = next((p["tune"] for k, p in self.fx if k == "motionblur"), None)
        self.proc = None
        self.vpath = None
        if self.kind in ("image", "video"):
            path = os.path.join(media_dir, L["src"])
            wh = None
            if os.path.exists(path):
                wh = image_size(path) if self.kind == "image" else video_size(path)
            self.half = (L["size"][0] / 2, L["size"][1] / 2) if L.get("size") else \
                fit_half_size(self.kind, wh, W, H, L.get("fit", "cover"))
            # source kept at native resolution, capped at 1.3x what is displayed
            disp_w, disp_h = 2 * self.half[0] * S * 1.3, 2 * self.half[1] * S * 1.3
            if wh:
                k = min(1.0, disp_w / wh[0], disp_h / wh[1])
                tw, th = max(8, int(wh[0] * k)), max(8, int(wh[1] * k))
            else:
                tw, th = max(8, int(disp_w)), max(8, int(disp_h))
            if not os.path.exists(path):
                self.src = premul(self._placeholder(tw, th, os.path.basename(path)))
            elif self.kind == "image":
                im = Image.open(path).convert("RGBA")
                if im.size != (tw, th):
                    im = im.resize((tw, th), Image.LANCZOS)
                self.src = premul(im)
            else:
                self.vsize = (tw - tw % 2, th - th % 2)
                self.vpath = path
                self.src = premul(self._placeholder(*self.vsize, "video"))
        elif self.kind == "text":
            size = int(L.get("size", 64) * S)
            font = find_font(max(6, size))
            wrap = L.get("wrap", int(W * 0.85)) * S
            lines = self._wrap(L["text"], font, wrap)
            stroke = int(L.get("outline", 0) * S)
            dummy = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            boxes = [dummy.textbbox((0, 0), ln, font=font, stroke_width=stroke) for ln in lines]
            lh = max(b[3] - b[1] for b in boxes) + 4
            w = int(max(b[2] - b[0] for b in boxes)) + 8
            im = Image.new("RGBA", (w, lh * len(lines) + 8), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            col = _argb(L.get("color", "#ffffffff"))
            for i, ln in enumerate(lines):
                bw = boxes[i][2] - boxes[i][0]
                d.text(((w - bw) / 2, 4 + i * lh), ln, font=font, fill=col, stroke_width=stroke,
                       stroke_fill=(0, 0, 0, 255))
            if L.get("shadow", True):
                sh = im.split()[3].filter(ImageFilter.GaussianBlur(3 * S + 1))
                base = Image.new("RGBA", im.size, (0, 0, 0, 0))
                base.putalpha(sh.point(lambda a: int(a * 0.8)))
                base.alpha_composite(im)
                im = base
            self.src = premul(im)
            self.half = (im.width / S / 2, im.height / S / 2)
        else:  # rect / adjust
            w, h = L.get("w", W), L.get("h", H)
            self.half = (w / 2, h / 2)
            col = _argb(L.get("color", "#ff000000" if self.kind == "adjust" else "#ffffffff"))
            self.src = premul(Image.new("RGBA", (8, 8), col))

    def _placeholder(self, w, h, label):
        im = Image.new("RGBA", (w, h), (70, 70, 90, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 0, 255), width=4)
        d.text((10, 10), label, fill=(255, 255, 0, 255), font=find_font(max(10, w // 18)))
        return im

    def _wrap(self, text, font, maxw):
        out = []
        for para in text.split("\n"):
            cur = ""
            for word in para.split():
                trial = (cur + " " + word).strip()
                if font.getlength(trial) <= maxw or not cur:
                    cur = trial
                else:
                    out.append(cur)
                    cur = word
            out.append(cur)
        return out

    # ---------------------------------------------------------------- video
    def open_video(self, t):
        """Start decoding at the right place the first time the layer is visible."""
        start, _ = self.comp["times"]
        ss = float(self.L.get("in", 0)) + max(0.0, t - start)
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", self.vpath, "-vf",
             f"fps={self.fps},scale={self.vsize[0]}:{self.vsize[1]}:flags=lanczos", "-f", "rawvideo",
             "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
        self.advance()

    def advance(self):
        if not self.proc:
            return
        n = self.vsize[0] * self.vsize[1] * 4
        buf = self.proc.stdout.read(n)
        if len(buf) == n:
            self.src = np.frombuffer(buf, np.uint8).reshape(self.vsize[1], self.vsize[0], 4)

    def close(self):
        if self.proc:
            self.proc.kill()
            self.proc.wait()
        self.proc = False

    def active(self, t):
        s, e = self.comp["times"]
        return s - 1e-6 <= t < e - 1e-6

    # ---------------------------------------------------------------- transform
    def val(self, prop, t):
        tr = self.tracks[prop]
        return core.eval_track(tr, t) if isinstance(tr, list) else tr

    def fxval(self, pr, name, t):
        v = pr[name]
        return core.eval_track(v, t)[0] if isinstance(v, list) else v

    def matrix(self, t, pad=0):
        """2x3 affine matrix source px -> output px, and opacity (pad = margin added
        around the source by a deformation such as Bend)."""
        S = self.S
        p = self.val("pos", t)
        s = self.val("scale", t)
        r = self.val("rot", t)[0]
        op = self.val("opacity", t)[0]
        sh, sw = self.src.shape[:2]
        kx = (2 * self.half[0] * s[0] * S) / sw
        ky = (2 * self.half[1] * s[1] * S) / sh
        th = math.radians(r)
        c, si = math.cos(th), math.sin(th)
        X, Y = p[0] * S, p[1] * S
        cx, cy = sw / 2 + pad, sh / 2 + pad
        M = np.array([[c * kx, -si * ky, 0.0], [si * kx, c * ky, 0.0]])
        M[0, 2] = X - (M[0, 0] * cx + M[0, 1] * cy)
        M[1, 2] = Y - (M[1, 0] * cx + M[1, 1] * cy)
        return M, op, max(abs(kx), abs(ky))

    def _warp(self, M, size, k, fast=False, src=None):
        flags = cv2.INTER_CUBIC if (k > 1.15 and not fast) else cv2.INTER_LINEAR
        border = cv2.BORDER_REFLECT if self.mirror else cv2.BORDER_CONSTANT
        return cv2.warpAffine(self.src if src is None else src, M, size, flags=flags, borderMode=border,
                              borderValue=(0, 0, 0, 0))

    def bent(self, t):
        """Source deformed by the Bend effect at time t, or (None, 0)."""
        pr = next((p for k, p in self.fx if k == "bend"), None)
        if pr is None:
            return None, 0
        ang = self.fxval(pr, "amount", t)
        if abs(ang) < 0.05:
            return None, 0
        org = {v: k for k, v in core.BEND_ORIGINS.items()}.get(int(self.fxval(pr, "originType", t)), "bottom")
        return bend_image(self.src, ang, float(self.fxval(pr, "offset", t)), org)

    def render(self, t, size):
        """Premultiplied float32 (H, W, 4) of this layer alone at time t."""
        src, pad = self.bent(t)
        M, op, k = self.matrix(t, pad)
        if op <= 0.001 or k < 1e-4:
            return None
        n = 1
        if self.mblur:
            # shutter = tune * half a frame, trailing; sub-frames sized on the real motion
            dt = 0.5 * self.mblur / self.fps
            M2, _, _ = self.matrix(t - dt, pad)
            sh, sw = self.src.shape[:2]
            pts = np.array([[0, 0, 1], [sw, 0, 1], [0, sh, 1], [sw, sh, 1], [sw / 2, sh / 2, 1]], float).T
            disp = np.abs((M - M2) @ pts)
            # only what is on screen matters: clamp huge off-screen corners
            move = float(np.hypot(disp[0], disp[1]).clip(0, 4 * max(size)).max())
            # one sub-frame every ~2 px of motion (smooth streak), capped for speed
            cap = 24 if self.S >= 0.99 else 12
            if move > 2:
                n = int(min(cap, math.ceil(move / 2) + 1))
        if n == 1:
            out = self._warp(M, size, k, src=src).astype(np.float32)
        else:
            acc = np.zeros((size[1], size[0], 4), np.float32)
            for j in range(n):
                Mj, _, _ = self.matrix(t - dt * j / (n - 1), pad)
                acc += self._warp(Mj, size, k, fast=True, src=src)
            out = acc / n
        out *= op / 255.0
        return out


def bend_image(src, angle, start=0.25, origin="bottom"):
    """Alight-Motion-like Bend: the layer is bent along a circular arc, its `origin` side
    stays fixed, the part before `start` (0-1 of the length from the origin) is frozen.
    Returns (padded array, pad)."""
    k = {"bottom": 0, "left": 1, "top": 2, "right": 3}[origin]   # np.rot90 turns: origin -> bottom
    a = np.rot90(src, k) if k else src
    flip = angle < 0
    if flip:
        a = a[:, ::-1]
    h, w = a.shape[:2]
    A = math.radians(min(179.0, max(1e-3, abs(angle))))
    a0 = start * h
    L = max(1.0, h - a0)
    R = L / A
    # marge = ce dont le calque sort vraiment de sa boîte une fois plié (avant : 75 % de la taille à chaque
    # image, ce qui rendait les persos entiers en 4K extrêmement lents)
    pad = min(int(max(h, w) * 0.75), int(R * (1 - math.cos(A)) + w / 2 * math.sin(A) + 0.02 * h)) + 4
    H2, W2 = h + 2 * pad, w + 2 * pad
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    p0x, p0y = w / 2 + pad, h - a0 + pad           # where the bend starts (on the axis)
    cx, cy = p0x + R, p0y                          # centre of curvature (bends to the right)
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy)
    th = np.arctan2(-dy, -dx)
    b = R - r                                      # lateral offset from the axis
    along = th * R                                 # length along the axis after `start`
    mapx = (w / 2 + b).astype(np.float32)
    mapy = (h - a0 - along).astype(np.float32)
    bent_ok = (th >= 0) & (th <= A) & (yy <= p0y + 0.5)
    frozen = yy > p0y                               # before start: unchanged
    mapx = np.where(frozen, xx - pad, np.where(bent_ok, mapx, -10)).astype(np.float32)
    mapy = np.where(frozen, yy - pad, np.where(bent_ok, mapy, -10)).astype(np.float32)
    out = cv2.remap(np.ascontiguousarray(a), mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                    borderValue=(0, 0, 0, 0))
    if flip:
        out = out[:, ::-1]
    if k:
        out = np.rot90(out, -k)
    return np.ascontiguousarray(out), pad


def _argb(s):
    s = s.lstrip("#")
    a, r, g, b = (int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    return (r, g, b, a)


# ------------------------------------------------------------- effect approximations
def _line_kernel(length, angle_deg):
    L = max(3, int(round(length)) | 1)
    k = np.zeros((L, L), np.float32)
    c = L // 2
    a = math.radians(angle_deg)
    for i in range(L * 2):
        f = i / (L * 2 - 1) - 0.5
        x, y = c + f * (L - 1) * math.cos(a), c + f * (L - 1) * math.sin(a)
        k[int(round(y)), int(round(x))] = 1
    return k / k.sum()


def _scale_about_center(arr, s, flags=cv2.INTER_LINEAR):
    H, W = arr.shape[:2]
    M = np.array([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]], np.float64)
    return cv2.warpAffine(arr, M, (W, H), flags=flags, borderMode=cv2.BORDER_REFLECT)


def apply_fx(arr, fx, layer, t, S, rnd):
    """arr: premultiplied (H, W, 4) float32 in 0..1. Returns processed array."""
    H, W = arr.shape[:2]
    for key, pr in fx:
        v = lambda n: layer.fxval(pr, n, t)  # noqa: E731
        if key == "exposure":
            e = v("exposure")
            if abs(e) > 1e-3:
                arr = arr.copy()
                rgb = arr[..., :3] * (2 ** (e * 2.2))
                if e > 0:  # AM exposure blows highlights to white
                    rgb = rgb + e * 0.45 * arr[..., 3:4]
                arr[..., :3] = np.minimum(rgb, arr[..., 3:4])
        elif key == "dblur":
            st = v("strength")
            if st > 1e-3:
                L = st * 500 * S
                if L >= 2:
                    arr = cv2.filter2D(arr, -1, _line_kernel(L, v("angle")), borderType=cv2.BORDER_REFLECT)
        elif key == "zoomblur":
            st = v("strength")
            if st > 1e-3:
                amount = st * 2.5
                n = int(min(28, max(6, amount * max(W, H) / 4)))
                acc = np.zeros_like(arr)
                for j in range(n):
                    acc += _scale_about_center(arr, 1 + amount * j / (n - 1))
                arr = acc / n
        elif key == "gaussianblur":
            st = v("strength")
            if st > 1e-3:
                arr = cv2.GaussianBlur(arr, (0, 0), max(0.3, st * 50 * S), borderType=cv2.BORDER_REFLECT)
        elif key == "rgbsep":
            st = v("strength")
            if abs(st) > 1e-3:
                d = st * 120 * S
                arr = arr.copy()
                for ch, sgn in ((0, 1), (2, -1)):
                    M = np.array([[1, 0, sgn * d], [0, 1, 0]], np.float64)
                    arr[..., ch] = cv2.warpAffine(arr[..., ch], M, (W, H), borderMode=cv2.BORDER_REFLECT)
        elif key == "shake":
            m = v("mag")
            if m > 0.5:
                dx, dy = rnd.uniform(-1, 1) * m * 0.35 * S, rnd.uniform(-1, 1) * m * 0.35 * S
                M = np.array([[1, 0, dx], [0, 1, dy]], np.float64)
                arr = cv2.warpAffine(arr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        elif key == "glitch":
            m = v("mag")
            if m > 1:
                arr = arr.copy()
                y = 0
                while y < H:
                    h = rnd.randint(max(4, H // 40), max(8, H // 8))
                    arr[y:y + h] = np.roll(arr[y:y + h], int(rnd.uniform(-1, 1) * m * S), axis=1)
                    y += h
        elif key == "saturation":
            sat = v("saturation")
            if abs(sat) > 1e-3:
                g = (arr[..., :3] * np.array([0.299, 0.587, 0.114], np.float32)).sum(axis=2, keepdims=True)
                arr = arr.copy()
                arr[..., :3] = np.clip(g + (arr[..., :3] - g) * (1 + sat), 0, arr[..., 3:4])
        elif key == "stretch":
            sc = v("scale")
            if abs(sc - 1) > 1e-3:
                M = np.array([[sc, 0, W / 2 * (1 - sc)], [0, 1, 0]], np.float64)
                arr = cv2.warpAffine(arr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        elif key == "wave":
            m = v("m2")
            if m > 0.05:
                ph = v("phase")
                ys = np.arange(H, dtype=np.float32)
                shift = np.sin(ys / (40 * S) + ph * 6.28) * m * 4 * S
                mapx = (np.arange(W, dtype=np.float32)[None, :] - shift[:, None]).astype(np.float32)
                mapy = np.repeat(ys[:, None], W, axis=1)
                arr = cv2.remap(arr, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        elif key == "spinblur":
            a = v("angle")
            if abs(a) > 0.1:
                n = int(min(24, max(5, abs(a) / 0.6)))
                acc = np.zeros_like(arr)
                for j in range(n):
                    M = cv2.getRotationMatrix2D((W / 2, H / 2), a * (j / (n - 1) - 0.5), 1.0)
                    acc += cv2.warpAffine(arr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
                arr = acc / n
        elif key == "vignette":
            st = v("strength")
            if st > 1e-3:
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / max(0.3, v("scale"))
                k = np.clip(1 - np.clip(r - 0.45, 0, None) * st * 1.2, 0.15, 1)[..., None]
                arr = arr.copy()
                arr[..., :3] *= k
        elif key == "brightcont":
            b, c = v("brightness"), v("contrast")
            if abs(b) > 1e-3 or abs(c) > 1e-3:
                arr = arr.copy()
                a = arr[..., 3:4]
                arr[..., :3] = np.clip((arr[..., :3] - 0.5 * a) * (1 + c) + (0.5 + b) * a, 0, a)
        elif key == "sharpen":
            st = v("strength")
            if st > 1e-3:
                bl = cv2.GaussianBlur(arr, (0, 0), max(0.6, v("radius") * S))
                arr = arr + (arr - bl) * (st * 4)
                arr[..., :3] = np.clip(arr[..., :3], 0, np.clip(arr[..., 3:4], 0, 1))
                arr[..., 3] = np.clip(arr[..., 3], 0, 1)
        elif key == "hueshift":
            h = v("hue")
            if abs(h) > 1e-3:
                a = np.clip(arr[..., 3:4], 1e-4, 1)
                rgb = (np.clip(arr[..., :3] / a, 0, 1) * 255).astype(np.uint8)
                hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
                hsv[..., 0] = (hsv[..., 0].astype(int) + int(h / 2)) % 180
                arr = arr.copy()
                arr[..., :3] = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB).astype(np.float32) / 255 * a
    return arr


def blend(dst, src, mode):
    """Composite a PREMULTIPLIED layer over the (opaque) canvas, in place."""
    a = src[..., 3:4]
    c = src[..., :3]
    d = dst[..., :3]
    if mode == "screen":
        dst[..., :3] = d + c - d * c
    elif mode in ("linear-dodge", "add"):
        dst[..., :3] = np.minimum(d + c, 1)
    elif mode == "multiply":
        dst[..., :3] = d * (c + 1 - a)
    elif mode == "overlay":
        ca = np.where(a > 1e-4, c / np.maximum(a, 1e-4), 0)
        o = np.where(d < 0.5, 2 * d * ca, 1 - 2 * (1 - d) * (1 - ca))
        dst[..., :3] = d * (1 - a) + o * a
    else:
        dst[..., :3] = c + d * (1 - a)
    return dst


# ------------------------------------------------------------- rendering
def load(plan_path, media_dir, auto_frame, ai_framing, quiet=False):
    plan = core.expand_plan(json.load(open(plan_path, encoding="utf-8")))
    media_dir = media_dir or os.path.dirname(os.path.abspath(plan_path))
    if auto_frame:
        framing.prepare_media(plan, media_dir, use_ai=ai_framing, log=(lambda *a: None) if quiet else print)
    return plan, media_dir


def render_frames(plan, media_dir, S, f0, f1, write, sheet_every=0):
    fps, W, H = plan["fps"], plan["width"], plan["height"]
    size = (int(W * S) // 2 * 2, int(H * S) // 2 * 2)
    layers = [LayerR(plan, L, core.compile_layer(plan, L), S, media_dir) for L in plan["layers"]]
    thumbs = []
    for f in range(f0, f1):
        t = f / fps
        rnd = random.Random(f * 7919 + 7)
        canvas = np.zeros((size[1], size[0], 4), np.float32)
        canvas[..., 3] = 1
        for lr in layers:
            if not lr.active(t):
                if lr.proc:
                    lr.close()
                continue
            if lr.kind == "video" and lr.proc is None and lr.vpath:
                lr.open_video(t)
            elif lr.proc:
                lr.advance()
            if lr.kind == "adjust":
                canvas = apply_fx(canvas, lr.fx, lr, t, S, rnd)
                continue
            img = lr.render(t, size)
            if img is None:
                continue
            img = apply_fx(img, lr.fx, lr, t, S, rnd)
            canvas = blend(canvas, img, lr.L.get("blend"))
        frame = (np.clip(canvas[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)
        write(frame)
        if sheet_every and f % sheet_every == 0:
            thumbs.append((t, Image.fromarray(frame).resize((size[0] // 3, size[1] // 3))))
    for lr in layers:
        if lr.proc:
            lr.close()
    return size, thumbs


def _encoder(size, fps, out, crf):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
           "-pix_fmt", "yuv420p", out]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def _worker(args):
    plan_path, media_dir, S, f0, f1, out, crf, auto_frame, ai, sheet_every = args
    plan, media_dir = load(plan_path, media_dir, auto_frame, ai, quiet=True)
    fps, W, H = plan["fps"], plan["width"], plan["height"]
    size = (int(W * S) // 2 * 2, int(H * S) // 2 * 2)
    enc = _encoder(size, fps, out, crf)
    _, thumbs = render_frames(plan, media_dir, S, f0, f1, lambda fr: enc.stdin.write(fr.tobytes()), sheet_every)
    enc.stdin.close()
    enc.wait()
    return thumbs


def render(plan_path, out, scale=0.5, media_dir=None, t_from=None, t_to=None, sheet=None, audio=True,
           auto_frame=True, ai_framing=True, jobs=1, crf=None):
    plan, media_dir = load(plan_path, media_dir, auto_frame, ai_framing)  # also fills the framing cache
    fps = plan["fps"]
    f0 = int(round((t_from or 0) * fps))
    f1 = int(round((t_to if t_to is not None else plan["duration"]) * fps))
    crf = crf if crf is not None else (16 if scale >= 0.99 else 20)
    sheet_every = max(1, fps // 4) if sheet else 0
    jobs = max(1, min(jobs, (f1 - f0) // (fps * 2) or 1))
    tmp = tempfile.mkdtemp(prefix="amprev_")
    bounds = [f0 + (f1 - f0) * i // jobs for i in range(jobs + 1)]
    tasks = []
    for i in range(jobs):
        a, b = bounds[i], bounds[i + 1]
        tasks.append((plan_path, media_dir, scale, a, b, os.path.join(tmp, f"part{i:02d}.mp4"), crf,
                      auto_frame, ai_framing, sheet_every))
    if jobs == 1:
        results = [_worker(tasks[0])]
    else:
        print(f"rendu sur {jobs} processus…")
        with mp.get_context("fork").Pool(jobs) as pool:
            results = pool.map(_worker, tasks)
    thumbs = [th for r in results for th in r]
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        for task in tasks:
            fh.write(f"file '{task[5]}'\n")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst]
    apath = os.path.join(media_dir, plan["audio"]) if plan.get("audio") else None
    if audio and apath and os.path.exists(apath):
        cmd += ["-ss", f"{f0 / fps:.3f}", "-i", apath, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k",
                "-shortest"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if sheet and thumbs:
        cols = 8
        tw, th = thumbs[0][1].size
        rows = (len(thumbs) + cols - 1) // cols
        sh = Image.new("RGB", (cols * tw, rows * th))
        d = ImageDraw.Draw(sh)
        for i, (t, im) in enumerate(thumbs):
            x, y = (i % cols) * tw, (i // cols) * th
            sh.paste(im, (x, y))
            d.rectangle([x, y, x + 46, y + 13], fill="black")
            d.text((x + 2, y + 1), f"{t:5.2f}s", fill="yellow")
        sh.save(sheet)
        print("planche ->", sheet)
    print("rendu ->", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", default="preview.mp4")
    ap.add_argument("--scale", type=float, help="1 = full resolution (default), 0.5 = half")
    ap.add_argument("--fast", action="store_true", help="half resolution, quick check only (never deliver it)")
    ap.add_argument("--force", action="store_true", help="render even if the plan check finds blocking errors")
    ap.add_argument("--final", action="store_true", help="full resolution, all cores, high quality")
    ap.add_argument("--jobs", type=int, default=0, help="processes (default: all cores)")
    ap.add_argument("--crf", type=int)
    ap.add_argument("--media-dir")
    ap.add_argument("--from", dest="t_from", type=float)
    ap.add_argument("--to", dest="t_to", type=float)
    ap.add_argument("--frames-sheet", help="also save a contact sheet (4 thumbnails / s)")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--no-frame", action="store_true",
                    help="no smart framing (bars removal + subject focus) for cover media")
    ap.add_argument("--no-ai", action="store_true", help="framing without the AI mask (saliency only, faster)")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg est requis")
    scale = 1.0 if a.final else (a.scale or (0.5 if a.fast else 1.0))
    plan, md = load(a.plan, a.media_dir, not a.no_frame, not a.no_ai)
    print("vérification du plan (fantômes, parties qui tournent, zooms) :")
    core.check_plan(plan, md, force=a.force)
    jobs = a.jobs or os.cpu_count() or 1
    render(a.plan, a.out, scale, a.media_dir, a.t_from, a.t_to, a.frames_sheet, not a.no_audio,
           not a.no_frame, not a.no_ai, jobs, a.crf)


if __name__ == "__main__":
    main()
