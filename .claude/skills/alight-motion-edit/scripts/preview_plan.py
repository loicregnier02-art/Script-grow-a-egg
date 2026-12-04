#!/usr/bin/env python3
"""Render a quick MP4 preview of a plan (the same keyframes that go in the XML).

  python3 preview_plan.py plan.json --out preview.mp4 [--scale 0.5] [--media-dir DIR]
                          [--from 4 --to 9] [--frames-sheet sheet.png]

Purpose: check timing on the music, framing, motion and the feel of the hits
BEFORE the user rebuilds it in Alight Motion. Effects are APPROXIMATIONS of the
Alight Motion ones (flash, blurs, rgb split, glitch, shake, b&w, wave, motion blur,
mirror edges). Needs numpy + Pillow + ffmpeg.
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import am_core as core  # noqa: E402
from build_am_xml import fit_half_size, image_size, video_size  # noqa: E402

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
        self.src = None
        if self.kind in ("image", "video"):
            path = os.path.join(media_dir, L["src"])
            wh = None
            if os.path.exists(path):
                wh = image_size(path) if self.kind == "image" else video_size(path)
            self.half = (L["size"][0] / 2, L["size"][1] / 2) if L.get("size") else \
                fit_half_size(self.kind, wh, W, H, L.get("fit", "cover"))
            tw = max(8, int(2 * self.half[0] * S * 1.25))
            th = max(8, int(2 * self.half[1] * S * 1.25))
            if not os.path.exists(path):
                self.src = self._placeholder(tw, th, os.path.basename(path))
            elif self.kind == "image":
                im = Image.open(path).convert("RGBA")
                self.src = im.resize((tw, th), Image.LANCZOS).convert("RGBa")
            else:
                self.vsize = (tw - tw % 2, th - th % 2)
                self.vpath = path
                self.src = self._placeholder(*self.vsize, "video")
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
            self.src = im.convert("RGBa")
            self.half = (im.width / S / 2, im.height / S / 2)
        else:  # rect / adjust
            w, h = L.get("w", W), L.get("h", H)
            self.half = (w / 2, h / 2)
            col = _argb(L.get("color", "#ff000000" if self.kind == "adjust" else "#ffffffff"))
            self.src = Image.new("RGBA", (max(2, int(w * S)), max(2, int(h * S))), col).convert("RGBa")
        self._msrc = None

    def _placeholder(self, w, h, label):
        im = Image.new("RGBA", (w, h), (70, 70, 90, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 0, 255), width=4)
        d.text((10, 10), label, fill=(255, 255, 0, 255), font=find_font(max(10, w // 18)))
        return im.convert("RGBa")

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

    def open_video(self, t):
        """Start decoding at the right place the first time the layer is visible."""
        start, _ = self.comp["times"]
        ss = float(self.L.get("in", 0)) + max(0.0, t - start)
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", self.vpath, "-vf",
             f"fps={self.fps},scale={self.vsize[0]}:{self.vsize[1]}", "-f", "rawvideo",
             "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
        im = self._read_video()
        if im is not None:
            self.src, self._msrc = im, None

    def _read_video(self):
        n = self.vsize[0] * self.vsize[1] * 4
        buf = self.proc.stdout.read(n)
        if len(buf) < n:
            return None
        return Image.frombuffer("RGBa", self.vsize, buf, "raw", "RGBa", 0, 1)

    def active(self, t):
        s, e = self.comp["times"]
        return s - 1e-6 <= t < e - 1e-6

    def advance(self):
        if self.proc:
            im = self._read_video()
            if im is not None:
                self.src = im
                self._msrc = None

    def val(self, prop, t):
        tr = self.tracks[prop]
        return core.eval_track(tr, t) if isinstance(tr, list) else tr

    def fxval(self, pr, name, t):
        v = pr[name]
        return core.eval_track(v, t)[0] if isinstance(v, list) else v

    def render(self, t, size):
        """RGBA float array (H, W, 4) of this layer alone at time t."""
        if self.mblur:
            # motion blur: average sub-frames when the layer moves
            dt = 0.5 * self.mblur / self.fps
            a = self._xf(t)
            b = self._xf(t - dt)
            moving = (abs(a[0] - b[0]) + abs(a[1] - b[1]) > 3 or abs(a[2] - b[2]) > 0.01
                      or abs(a[3] - b[3]) > 0.01 or abs(a[4] - b[4]) > 0.5)
            if moving:
                n = 4
                acc = None
                for j in range(n):
                    img = self._draw(t - dt * j / (n - 1), size)
                    acc = img if acc is None else acc + img
                return acc / n
        return self._draw(t, size)

    def _xf(self, t):
        p = self.val("pos", t)
        s = self.val("scale", t)
        r = self.val("rot", t)
        o = self.val("opacity", t)
        return (p[0], p[1], s[0], s[1], r[0], o[0])

    def _draw(self, t, size):
        S = self.S
        px, py, sx, sy, rot, op = self._xf(t)
        if self.mirror and self._msrc is None:
            self._msrc = _mirror3(self.src)
        src = self._msrc if self.mirror else self.src
        sw, sh = self.src.size
        kx = (2 * self.half[0] * sx * S) / sw
        ky = (2 * self.half[1] * sy * S) / sh
        if abs(kx) < 1e-4 or abs(ky) < 1e-4 or op <= 0.001:
            return np.zeros((size[1], size[0], 4), np.float32)
        th = math.radians(rot)
        c, s_ = math.cos(th), math.sin(th)
        X, Y = px * S, py * S
        ox, oy = (sw, sh) if src is not self.src else (0, 0)
        cx, cy = sw / 2 + ox, sh / 2 + oy
        data = (c / kx, s_ / kx, -(c * X + s_ * Y) / kx + cx,
                -s_ / ky, c / ky, (s_ * X - c * Y) / ky + cy)
        out = src.transform(size, Image.AFFINE, data, resample=Image.BILINEAR)
        arr = np.asarray(out, dtype=np.float32) / 255.0
        if op < 0.999:
            arr = arr * op  # premultiplied alpha: scale every channel
        return arr


def _argb(s):
    s = s.lstrip("#")
    a, r, g, b = (int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    return (r, g, b, a)


def _mirror3(im):
    """3x3 mirrored tiling (what Alight Motion's Tile effect with Mirror ON shows at the edges)."""
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    fx = arr[:, ::-1]
    row = np.concatenate([fx, arr, fx], axis=1)
    big = np.concatenate([row[::-1], row, row[::-1]], axis=0)
    return Image.frombuffer("RGBa", (3 * w, 3 * h), np.ascontiguousarray(big).tobytes(), "raw", "RGBa", 0, 1)


# ------------------------------------------------------------- effect approximations
def apply_fx(arr, fx, layer, t, S, rnd):
    """arr: (H, W, 4) float. Returns processed array."""
    H, W = arr.shape[:2]
    for key, pr in fx:
        v = lambda n: layer.fxval(pr, n, t)  # noqa: E731
        if key == "exposure":
            e = v("exposure")
            if abs(e) > 1e-3:
                arr = arr.copy()
                arr[..., :3] = np.clip(arr[..., :3] * (2 ** (e * 2.0)) + max(0, e) * 0.35, 0, 1)
        elif key == "dblur":
            st = v("strength")
            if st > 1e-3:
                ang = math.radians(v("angle"))
                L = st * 500 * S
                arr = _avg_shift(arr, L * math.cos(ang), L * math.sin(ang))
        elif key == "zoomblur":
            st = v("strength")
            if st > 1e-3:
                arr = _zoom_avg(arr, st * 2.5)
        elif key == "gaussianblur":
            st = v("strength")
            if st > 1e-3:
                arr = _pil_filter(arr, ImageFilter.GaussianBlur(st * 50 * S))
        elif key == "rgbsep":
            st = v("strength")
            if abs(st) > 1e-3:
                d = int(round(st * 120 * S))
                arr = arr.copy()
                arr[..., 0] = np.roll(arr[..., 0], d, axis=1)
                arr[..., 2] = np.roll(arr[..., 2], -d, axis=1)
        elif key == "shake":
            m = v("mag")
            if m > 0.5:
                dx, dy = rnd.uniform(-1, 1) * m * 0.35 * S, rnd.uniform(-1, 1) * m * 0.35 * S
                arr = np.roll(np.roll(arr, int(dx), axis=1), int(dy), axis=0)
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
                g = arr[..., :3].mean(axis=2, keepdims=True)
                arr = arr.copy()
                arr[..., :3] = np.clip(g + (arr[..., :3] - g) * (1 + sat), 0, 1)
        elif key == "stretch":
            sc = v("scale")
            if abs(sc - 1) > 1e-3:
                im = Image.fromarray((arr * 255).astype(np.uint8), "RGBA")
                nw = int(W * sc)
                im = im.resize((nw, H), Image.BILINEAR).crop(((nw - W) // 2, 0, (nw - W) // 2 + W, H))
                arr = np.asarray(im, np.float32) / 255
        elif key == "wave":
            m = v("m2")
            if m > 0.05:
                ph = v("phase")
                arr = arr.copy()
                for y in range(0, H, 2):
                    arr[y:y + 2] = np.roll(arr[y:y + 2], int(math.sin(y / (40 * S) + ph * 6.28) * m * 4 * S), axis=1)
        elif key == "spinblur":
            a = v("angle")
            if abs(a) > 0.1:
                im = Image.fromarray((arr * 255).astype(np.uint8), "RGBA")
                acc = np.zeros_like(arr)
                for k in range(5):
                    acc += np.asarray(im.rotate(a * (k / 4 - 0.5), Image.BILINEAR), np.float32) / 255
                arr = acc / 5
        elif key == "vignette":
            yy, xx = np.mgrid[0:H, 0:W]
            r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
            k = np.clip(1 - (r - 0.6) * v("strength"), 0.25, 1)[..., None]
            arr = arr.copy()
            arr[..., :3] *= k
        elif key == "brightcont":
            b, c = v("brightness"), v("contrast")
            arr = arr.copy()
            arr[..., :3] = np.clip((arr[..., :3] - 0.5) * (1 + c) + 0.5 + b, 0, 1)
    return arr


def _avg_shift(arr, dx, dy, n=7):
    acc = np.zeros_like(arr)
    for k in range(n):
        f = k / (n - 1) - 0.5
        acc += np.roll(np.roll(arr, int(dx * f), axis=1), int(dy * f), axis=0)
    return acc / n


def _zoom_avg(arr, amount, n=6):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")
    W, H = im.size
    acc = np.zeros_like(arr)
    for k in range(n):
        s = 1 + amount * k / (n - 1)
        w, h = int(W * s), int(H * s)
        z = im.resize((w, h), Image.BILINEAR).crop(((w - W) // 2, (h - H) // 2, (w - W) // 2 + W, (h - H) // 2 + H))
        acc += np.asarray(z, np.float32) / 255
    return acc / n


def _pil_filter(arr, flt):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")
    return np.asarray(im.filter(flt), np.float32) / 255


def blend(dst, src, mode):
    """Composite a PREMULTIPLIED layer over the (opaque) canvas."""
    a = src[..., 3:4]
    c = src[..., :3]
    d = dst[..., :3]
    if mode == "screen":
        dst[..., :3] = d + c - d * c
    elif mode in ("linear-dodge", "add"):
        dst[..., :3] = np.minimum(d + c, 1)
    elif mode == "multiply":
        dst[..., :3] = d * (c + 1 - a)
    else:
        dst[..., :3] = c + d * (1 - a)
    return dst


def render(plan_path, out, scale=0.5, media_dir=None, t_from=None, t_to=None, sheet=None, audio=True):
    plan = core.expand_plan(json.load(open(plan_path, encoding="utf-8")))
    media_dir = media_dir or os.path.dirname(os.path.abspath(plan_path))
    fps, W, H = plan["fps"], plan["width"], plan["height"]
    S = scale
    size = (int(W * S) // 2 * 2, int(H * S) // 2 * 2)
    layers = [LayerR(plan, L, core.compile_layer(plan, L), S, media_dir) for L in plan["layers"]]
    f0 = int((t_from or 0) * fps)
    f1 = int((t_to if t_to is not None else plan["duration"]) * fps)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(fps), "-i", "-"]
    apath = os.path.join(media_dir, plan["audio"]) if plan.get("audio") else None
    if audio and apath and os.path.exists(apath):
        cmd += ["-ss", str(f0 / fps), "-i", apath, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    thumbs = []
    rnd = random.Random(7)
    for f in range(f0, f1):
        t = f / fps
        canvas = np.zeros((size[1], size[0], 4), np.float32)
        canvas[..., 3] = 1
        for lr in layers:
            if not lr.active(t):
                continue
            if lr.kind == "video" and lr.proc is None and hasattr(lr, "vpath"):
                lr.open_video(t)
            if lr.kind == "adjust":
                canvas = apply_fx(canvas, lr.fx, lr, t, S, rnd)
                continue
            img = lr.render(t, size)
            img = apply_fx(img, lr.fx, lr, t, S, rnd)
            canvas = blend(canvas, img, lr.L.get("blend"))
        for lr in layers:
            if lr.proc and lr.active(t):
                lr.advance()
            elif lr.proc and not lr.active(t):
                lr.proc.kill()
                lr.proc = False  # finished
        frame = (np.clip(canvas[..., :3], 0, 1) * 255).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
        if sheet and (f - f0) % max(1, fps // 4) == 0:
            thumbs.append((t, Image.fromarray(frame).resize((size[0] // 3, size[1] // 3))))
    enc.stdin.close()
    enc.wait()
    for lr in layers:
        if lr.proc:
            lr.proc.kill()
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
    print("preview ->", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", default="preview.mp4")
    ap.add_argument("--scale", type=float, default=0.4)
    ap.add_argument("--media-dir")
    ap.add_argument("--from", dest="t_from", type=float)
    ap.add_argument("--to", dest="t_to", type=float)
    ap.add_argument("--frames-sheet", help="also save a contact sheet (4 thumbnails / s)")
    ap.add_argument("--no-audio", action="store_true")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg est requis")
    render(a.plan, a.out, a.scale, a.media_dir, a.t_from, a.t_to, a.frames_sheet, not a.no_audio)


if __name__ == "__main__":
    main()
