"""Brings the hand-drawn Krita cuts back into the pipeline (compositing).

Expected input, one folder per cut, exported from Krita with
File > Render Animation > Image sequence, PNG with alpha, BG and REF hidden:

    krita/drawn/S07_Pin/S07_Pin_0000.png ... (one PNG per frame, 0-based)

For each frame: BG pass (Blender plate + camera, on 1s) + hand-drawn layer,
then the cut's impact-frame / chroma post, grain, sound, H.264 export.
A cut with no drawn folder falls back to the v1 layout, so partial
deliveries still produce a full-length video.

    python3 -m anim.composite            # -> out/jjk256_drawn.mp4
"""
import os
import re
import subprocess
import numpy as np
from PIL import Image
from . import fx
from .render import render_local, OUT, HERE
from .shots import SHOTS, timeline
from .krita_prep import bg_only

DRAWN = os.path.join(HERE, "krita", "drawn")


def drawn_frames(shot_name):
    d = os.path.join(DRAWN, shot_name)
    if not os.path.isdir(d):
        return None
    out = {}
    for fn in os.listdir(d):
        m = re.search(r"(\d+)\.png$", fn)
        if m:
            out[int(m.group(1))] = os.path.join(d, fn)
    return out or None


def comp_frame(shot, f, drawn):
    if drawn is None:
        return render_local(shot, f)
    with bg_only():
        bg = render_local(shot, f)
    keys = [k for k in drawn if k <= f]
    if keys:
        layer = np.asarray(Image.open(drawn[max(keys)]).convert("RGBA").resize((bg.shape[1], bg.shape[0]))).astype(np.float32)
        a = layer[..., 3:4] / 255.0
        rgb = bg[..., :3].astype(np.float32) * (1 - a) + layer[..., :3] * a
        bg = np.concatenate([rgb.astype(np.uint8), bg[..., 3:4]], -1)
    return shot.post(bg, f)


def main(name="jjk256_drawn"):
    from .audio import build
    tl, total = timeline()
    fdir = os.path.join(OUT, "drawn_frames")
    os.makedirs(fdir, exist_ok=True)
    for start, shot in tl:
        sname = type(shot).__name__
        drawn = drawn_frames(sname)
        print(sname, "dessiné" if drawn else "layout v1", flush=True)
        for f in range(shot.dur):
            arr = fx.grain(comp_frame(shot, f, drawn), start + f, 5)
            Image.fromarray(arr[..., :3]).save(os.path.join(fdir, f"{start + f:05d}.png"), compress_level=1)
    wav = os.path.join(OUT, "audio.wav")
    build(wav, total)
    mp4 = os.path.join(OUT, f"{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(fdir, "%05d.png"), "-i", wav,
                    "-vf", "hqdn3d=2:2:6:6", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    print("VIDEO", mp4)


if __name__ == "__main__":
    main()
