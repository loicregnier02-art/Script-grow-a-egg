"""Prepares the hand-drawn production in Krita (layout -> genga hand-off).

Renders, per shot (cut), two image sequences on 2s:
  * bg/  : the background pass only (plates + camera), no characters, no FX
  * ref/ : the full v1 layout (characters + FX) used as a drawing guide
They are then assembled into one Krita document per cut by krita_build.py.

  python3 -m anim.krita_prep <out_dir> [step]
"""
import os
import sys
from collections import defaultdict
from PIL import Image
from . import shots as S
from . import fx
from .render import render_local


def _noop(*a, **k):
    # shots read joint positions from draw_character's return value
    return defaultdict(lambda: (0.0, 0.0))


BG_ONLY_PATCH = {
    (S, "draw_character"): _noop, (S, "portrait"): _noop, (S, "draw_multiples"): _noop, (S, "rope"): _noop,
    (S, "sweat"): _noop, (S, "blood_streak"): _noop, (S, "draw_text"): _noop,
    (fx, "black_flash"): _noop, (fx, "sparks"): _noop, (fx, "shockwave"): _noop, (fx, "dust_burst"): _noop,
    (fx, "cracks"): _noop, (fx, "sfx"): _noop, (fx, "subtitle"): _noop, (fx, "speed_lines"): _noop,
    (fx, "parallel_lines"): _noop, (fx.Debris, "draw"): _noop, (fx.Smoke, "draw"): _noop,
}


class bg_only:
    def __enter__(self):
        self.saved = {k: getattr(*k) for k in BG_ONLY_PATCH}
        for (mod, name), fn in BG_ONLY_PATCH.items():
            setattr(mod, name, fn)
        self.post = {s: s.post for s in S.SHOTS}
        for s in S.SHOTS:
            s.post = lambda arr, f: arr
        return self

    def __exit__(self, *a):
        for (mod, name), fn in self.saved.items():
            setattr(mod, name, fn)
        for s, p in self.post.items():
            s.post = p


def main(out, step=2):
    for shot in S.SHOTS:
        name = type(shot).__name__
        for sub in ("ref", "bg"):
            os.makedirs(os.path.join(out, name, sub), exist_ok=True)
        frames = list(range(0, shot.dur, step))
        for f in frames:
            Image.fromarray(render_local(shot, f)[..., :3]).save(os.path.join(out, name, "ref", f"ref_{f:04d}.png"))
        with bg_only():
            for f in frames:
                Image.fromarray(render_local(shot, f)[..., :3]).save(os.path.join(out, name, "bg", f"bg_{f:04d}.png"))
        print("PASS", name, len(frames), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2)
