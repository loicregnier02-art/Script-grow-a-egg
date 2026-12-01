#!/usr/bin/env python3
"""compare.py - video "genga vs final" (format vertical reseaux sociaux).

  python compare.py SHOTDIR OUT.mp4 [--fps 24] [--loops 2] [--layout stack|side|wipe]
                    [--width 1080] [--height 1920] [--hold-end 12]

stack : genga en haut, final en bas, bandes noires (format de la reference).
side  : cote a cote (16:9).
wipe  : un seul cadre, volet qui revele le final sur le genga.
"""
from __future__ import annotations

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image


def fit(img, w, h):
    r = min(w / img.width, h / img.height)
    return img.resize((int(img.width * r), int(img.height * r)), Image.LANCZOS)


def build(shotdir, out, fps=24, loops=2, layout="stack", W=1080, H=1920, hold_end=12):
    gs = sorted(glob.glob(os.path.join(shotdir, "genga", "*.png")))
    fs = sorted(glob.glob(os.path.join(shotdir, "final", "*.png")))
    assert gs and len(gs) == len(fs), "genga/ et final/ doivent avoir le meme nombre d'images"
    tmp = tempfile.mkdtemp(prefix="afs_cmp_")
    seq = list(range(len(gs))) + [len(gs) - 1] * hold_end
    seq = seq * loops
    for k, i in enumerate(seq):
        g, f = Image.open(gs[i]).convert("RGB"), Image.open(fs[i]).convert("RGB")
        if layout == "stack":
            canvas = Image.new("RGB", (W, H), "black")
            gg, ff = fit(g, W, H // 2), fit(f, W, H // 2)
            top = (H - gg.height - ff.height) // 2
            canvas.paste(gg, ((W - gg.width) // 2, top))
            canvas.paste(ff, ((W - ff.width) // 2, top + gg.height))
        elif layout == "side":
            canvas = Image.new("RGB", (W, H), "black")
            gg, ff = fit(g, W // 2, H), fit(f, W // 2, H)
            canvas.paste(gg, (0, (H - gg.height) // 2))
            canvas.paste(ff, (W // 2, (H - ff.height) // 2))
        else:  # wipe
            canvas = fit(g, W, H)
            ff = fit(f, W, H)
            x = int(canvas.width * ((k % len(gs)) / max(1, len(gs) - 1)))
            canvas.paste(ff.crop((0, 0, x, ff.height)), (0, 0))
        canvas.save(os.path.join(tmp, f"{k:05d}.png"))
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "%05d.png"),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)
    print("ok", out, f"({len(seq)} images a {fps} i/s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("shotdir")
    ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--loops", type=int, default=2)
    ap.add_argument("--layout", default="stack", choices=["stack", "side", "wipe"])
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--hold-end", type=int, default=12)
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg introuvable : installer ffmpeg ou exporter la video depuis Krita")
    build(a.shotdir, a.out, a.fps, a.loops, a.layout, a.width, a.height, a.hold_end)
