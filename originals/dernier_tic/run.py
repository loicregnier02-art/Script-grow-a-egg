"""Render « Le dernier tic ».
  python3 run.py sheet S07 out.jpg 0 10 20     # contact sheet
  python3 run.py video                          # -> out/le_dernier_tic.mp4
"""
import os
import sys
import wave
import subprocess
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
import skia  # noqa: E402
from anim.core import W, H, FPS, image_to_np  # noqa: E402
from anim import fx  # noqa: E402
from anim import audio as A  # noqa: E402
from shots import SHOTS, timeline  # noqa: E402

OUT = os.path.join(HERE, "out")


def render_local(shot, f):
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(skia.ColorBLACK)
    shot.draw(cv, f)
    return shot.post(image_to_np(surf.makeImageSnapshot()), f)


def _job(g):
    from PIL import Image
    tl, _ = timeline()
    for start, s in reversed(tl):
        if g >= start:
            arr = fx.grain(render_local(s, g - start), g, 4)
            Image.fromarray(arr[..., :3]).save(os.path.join(OUT, "frames", f"{g:05d}.png"), compress_level=1)
            return g


def sheet(name, out, fs):
    from PIL import Image
    s = next(x for x in SHOTS if type(x).__name__ == name)
    ims = [Image.fromarray(render_local(s, int(f))[..., :3]).resize((640, 360)) for f in fs]
    c = Image.new("RGB", (1920, 360 * ((len(ims) + 2) // 3)))
    for i, im in enumerate(ims):
        c.paste(im, ((i % 3) * 640, (i // 3) * 360))
    c.save(out, quality=88)


# ---------------------------------------------------------------- sound
SR = A.SR
rng = np.random.default_rng(7)


def s_drip():
    n = int(SR * .5)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (900 + 1400 * np.exp(-t * 30)) * t) * np.exp(-t * 14) * .25


def s_step():
    n = int(SR * .25)
    return A.lp_fast(rng.standard_normal(n), 6) * A.env(n, .001, .04) * 1.6 + A.sweep(n, 90, 50, .05) * .5


def s_tick():
    n = int(SR * .12)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * t) + .5 * np.sin(2 * np.pi * 3700 * t)) * np.exp(-t * 90) * .35


def s_rewind(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 300 + 2600 * (t / d) ** 2
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * .12 * np.sin(np.pi * t / d) + A.s_crackle(d)[:n] * .3


def s_creak(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 120 + 40 * np.sin(2 * np.pi * .7 * t)
    saw = ((np.cumsum(f) / SR) % 1.0) * 2 - 1
    return A.lp_fast(saw, 12) * .25 * np.sin(np.pi * t / d)


def s_growl(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    am = .6 + .4 * np.sin(2 * np.pi * 23 * t)
    x = A.lp_fast(rng.standard_normal(n), 30) * 6 * am + np.sin(2 * np.pi * 55 * t) * .4
    return x * np.minimum(1, np.minimum(t / .2, (d - t) / .3)) * .35


def s_ink():
    n = int(SR * .35)
    x = rng.standard_normal(n)
    hi = x - A.lp_fast(x, 4)
    return hi * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * .5 + A.s_whoosh(.35)[:n] * .5


def s_clash():
    return A.mixs(A.s_impact(False) * .6, A.s_crackle(.3) * .5)


def s_hum(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((110, .3), (165, .2), (220, .15), (331, .08)))
    return x * np.minimum(1, t / (d * .6)) * .4


def s_heartbeat(d):
    n = int(SR * d)
    x = np.zeros(n)
    for p in np.arange(0, d, .9):
        for o, a in ((0, 1.0), (.22, .7)):
            i = int(SR * (p + o))
            if i + 6000 < n:
                x[i:i + 6000] += A.sweep(6000, 70, 40, .07) * a
    return x * .9


def s_eclipse(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    rev = A.s_whoosh(.6)[::-1]
    x = np.zeros(n)
    x[:len(rev)] += rev * .6
    x += np.sin(2 * np.pi * 40 * t) * np.exp(-t * 1.5) * .8
    x += A.lp_fast(rng.standard_normal(n), 80) * 6 * np.exp(-t * 1.2)
    return x


def s_ash(d):
    n = int(SR * d)
    x = rng.standard_normal(n)
    return (x - A.lp_fast(x, 2)) * .05 * np.sin(np.pi * np.linspace(0, 1, n))


GEN = dict(A.GEN)
GEN.update({
    "drip": lambda d: s_drip(), "step": lambda d: s_step(), "tick": lambda d: s_tick(), "silence": lambda d: np.zeros(1),
    "rewind": lambda d: s_rewind(d / FPS), "creak": lambda d: s_creak(d / FPS), "growl": lambda d: s_growl(d / FPS),
    "eye": lambda d: A.s_sting() * .5, "ink": lambda d: s_ink(), "clash": lambda d: s_clash(),
    "ink_rise": lambda d: A.mixs(s_hum(d / FPS) * .4, s_ash(d / FPS) * 3), "hum": lambda d: s_hum(d / FPS),
    "heartbeat": lambda d: s_heartbeat(d / FPS), "eclipse": lambda d: s_eclipse(d / FPS), "ash": lambda d: s_ash(d / FPS),
})


def s_menace(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = A.s_drone(d, 36) * 1.2 + np.sin(2 * np.pi * 73 * t) * .08 * (.5 + .5 * np.sin(2 * np.pi * 1.5 * t))
    return x[:n]


def s_spirit():
    n = int(SR * 1.2)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((392, .2), (494, .15), (587, .12), (784, .08)))
    return x * np.minimum(1, t / .05) * np.exp(-t * 2.2)


def s_glass(d):
    n = int(SR * d)
    x = np.zeros(n)
    for _ in range(int(40 * d)):
        p = rng.integers(0, max(1, n - 4000))
        L = rng.integers(800, 4000)
        tt = np.arange(L) / SR
        x[p:p + L] += np.sin(2 * np.pi * rng.uniform(2500, 6500) * tt) * np.exp(-tt * 40) * rng.uniform(.1, .4)
    return x


def s_rush(d):
    n = int(SR * d)
    x = np.zeros(n)
    step = int(SR * .055)
    for p in range(0, n - 3000, step):
        x[p:p + 3000] += A.s_impact(False)[:3000] * rng.uniform(.25, .5)
    return x


def s_tac():
    n = int(SR * .9)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 60) * .6 + A.sweep(n, 200, 30, .4) * 1.2


GEN.update({
    "wind": lambda d: s_ash(d / FPS) * 3, "menace": lambda d: s_menace(d / FPS), "spirit": lambda d: s_spirit(),
    "glass": lambda d: s_glass(d / FPS), "rush": lambda d: s_rush(d / FPS), "volta": lambda d: s_rush(d / FPS) * .4,
    "tac": lambda d: s_tac(),
})


def build_audio(path, total):
    n = int(SR * total / FPS) + SR
    mix = np.zeros(n)
    tl, _ = timeline()
    for start, shot in tl:
        for f, kind, d in shot.cues:
            snd = GEN[kind](d)
            p = int(SR * (start + f) / FPS)
            e = min(n, p + len(snd))
            mix[p:e] += snd[:e - p]
    mix = np.tanh(mix[:int(SR * total / FPS)] * 1.2)
    mix = mix / (np.abs(mix).max() + 1e-6) * .89
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())


def video(name="le_dernier_tic"):
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    _, total = timeline()
    with Pool(4) as pool:
        for i, _ in enumerate(pool.imap_unordered(_job, range(total), chunksize=4)):
            if i % 120 == 0:
                print(f"frame {i}/{total}", flush=True)
    wav = os.path.join(OUT, "audio.wav")
    build_audio(wav, total)
    mp4 = os.path.join(OUT, f"{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(OUT, "frames", "%05d.png"),
                    "-i", wav, "-vf", "hqdn3d=2:2:6:6", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    print("VIDEO", mp4, total, "frames")


if __name__ == "__main__":
    if sys.argv[1] == "sheet":
        sheet(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        video()
