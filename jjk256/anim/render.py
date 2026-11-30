"""Render driver.

  python3 -m anim.render frames            # all frames -> out/frames/*.png
  python3 -m anim.render sheet S06 0 10 20 # contact sheet of shot frames
  python3 -m anim.render video             # frames + audio -> out/*.mp4
"""
import os
import sys
import subprocess
import numpy as np
import skia
from multiprocessing import Pool
from .core import W, H, image_to_np
from .shots import SHOTS, timeline
from . import fx

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "out")


def render_local(shot, f):
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(skia.ColorBLACK)
    shot.draw(cv, f)
    arr = image_to_np(surf.makeImageSnapshot())
    arr = shot.post(arr, f)
    return arr


def render_global(g):
    tl, total = timeline()
    for start, s in reversed(tl):
        if g >= start:
            arr = render_local(s, g - start)
            arr = fx.grain(arr, g, 5)
            return arr
    raise IndexError(g)


def _job(g):
    from PIL import Image
    p = os.path.join(OUT, "frames", f"{g:05d}.png")
    Image.fromarray(render_global(g)[..., :3]).save(p, compress_level=1)
    return g


def frames(lo=0, hi=None, procs=4):
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    _, total = timeline()
    hi = total if hi is None else hi
    with Pool(procs) as pool:
        for i, g in enumerate(pool.imap_unordered(_job, range(lo, hi), chunksize=4)):
            if i % 48 == 0:
                print(f"frame {i}/{hi - lo}", flush=True)
    return total


def sheet(shot_name, fs, out):
    from PIL import Image
    s = next(x for x in SHOTS if type(x).__name__.startswith(shot_name))
    ims = [Image.fromarray(render_local(s, int(f))[..., :3]).resize((640, 360)) for f in fs]
    cols = 3
    rows = (len(ims) + cols - 1) // cols
    c = Image.new("RGB", (640 * cols, 360 * rows))
    for i, im in enumerate(ims):
        c.paste(im, ((i % cols) * 640, (i // cols) * 360))
    c.save(out, quality=88)


def video(name="jjk256_sequence"):
    from .audio import build
    total = frames()
    wav = os.path.join(OUT, "audio.wav")
    build(wav, total)
    mp4 = os.path.join(OUT, f"{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(OUT, "frames", "%05d.png"),
                    "-i", wav, "-vf", "hqdn3d=2:2:6:6", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    print("VIDEO", mp4)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "frames":
        frames(*(int(a) for a in sys.argv[2:4]))
    elif cmd == "sheet":
        sheet(sys.argv[2], sys.argv[4:], sys.argv[3])
    elif cmd == "video":
        video()
