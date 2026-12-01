"""Genga reel — « Combat de Stand » (60 s). Original characters: Enzo & VERDE LAMA,
Vito & FERRO ROSSO. Every character/Stand/FX drawing is a pencil key drawn in Krita
(production/key_animation, production/effects). This script only does the camera:
layout parallax, whip pans with sub-frame motion blur, crash zooms, rotations, shakes,
impact flashes, key-number annotations and sound timing. It draws no character."""
import math, os, sys, wave, subprocess
import numpy as np
import skia
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
sys.path.insert(0, os.path.join(HERE, "..", "reveil"))
from anim.core import keys, lerp, clamp, EASE, Rng, image_to_np, C, paint, with_alpha, draw_text, FONT_SUB, FONT_JP  # noqa: E402
W, H = 1920, 1080
CELS = os.path.join(HERE, "production", "cels")
BGS = os.path.join(HERE, "production", "backgrounds")
_IMG = {}


def img(path):
    if path not in _IMG:
        _IMG[path] = skia.Image.open(path)
    return _IMG[path]


def cel(name):
    return img(os.path.join(CELS, name + ".png"))


def put(cv, im, x, y, s=1.0, rot=0.0, alpha=1.0, flip=False, sx=1.0):
    cv.save(); cv.translate(x, y); cv.rotate(rot); cv.scale(s * sx * (-1 if flip else 1), s)
    cv.translate(-im.width() / 2, -im.height() / 2)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(alpha))
    cv.drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    cv.restore()


def camera(cv, cx, cy, z, rot, depth, sh=(0, 0)):
    """Parallax camera: depth 0 = far (moves little), 1 = character plane."""
    zz = 1 + (z - 1) * depth
    cv.translate(W / 2 + sh[0] * depth, H / 2 + sh[1] * depth); cv.rotate(rot * (0.6 + 0.4 * depth)); cv.scale(zz, zz)
    cv.translate(-(W / 2 + (cx - W / 2) * depth), -(H / 2 + (cy - H / 2) * depth))


def shake(f, f0, amp, dur, seed=1):
    t = f - f0
    if t < 0 or t > dur:
        return (0, 0)
    r = Rng(seed * 997 + int(f)); k = (1 - t / dur) ** 2
    return (r.uniform(-amp, amp) * k, r.uniform(-amp, amp) * k)


# ------------------------------------------------------------------ shots
# each shot: dur, blur, bg (layout name or None=paper), cam keys -> (cx,cy,z,rot), layers [(cel, fn(f)->(x,y,s,rot,alpha))],
# key labels shown, shakes [(f0, amp, dur)], flashes [frames], sound [(f, kind)]
def K(*ks):
    return lambda f: keys(f, list(ks))


SHOTS = [
 dict(name="C-01", dur=120, blur=1, bg="layout_plaza_wide", label="LO", cam=K((0, (900, 560, 1.0, -2)), (120, (1080, 540, 1.14, 1), "io")),
      layers=[("fx_speed", lambda f: (960, 540, 2.0, 0, .18))], text=("ゴ ゴ ゴ", 0), sound=[(0, "drone")]),
 dict(name="C-02", dur=96, blur=1, bg=None, label="A1", cam=K((0, (960, 560, 1.0, 0)), (96, (960, 520, 1.18, 0), "io")),
      layers=[("genga_A1", lambda f: (960, 540, 1.0, 0, 1))], sound=[(0, "menace")]),
 dict(name="C-03", dur=48, blur=1, bg=None, label="B1", cam=K((0, (960, 560, 1.05, 4)), (48, (960, 540, 1.25, -2), "io")),
      layers=[("genga_B1", lambda f: (960, 540, 1.0, 0, 1))], sound=[]),
 dict(name="C-04", dur=48, blur=1, bg=None, label="B3", cam=K((0, (980, 560, 1.1, -6)), (6, (980, 540, 1.3, -8), "snap"), (48, (980, 540, 1.35, -9))),
      layers=[("genga_B3", lambda f: (960, 540, 1.0, 0, 1))], shakes=[(0, 14, 10)], sound=[(0, "impact")]),
 dict(name="C-05", dur=96, blur=1, bg="layout_plaza_wide", label="S1", cam=K((0, (900, 880, 1.25, 3)), (96, (900, 420, 1.05, 0), "io")),
      layers=[("stand_verde_lama", lambda f: (900, 420, 1.15, 0, keys(f, [(8, 0), (30, .9, "out")]))),
              ("enzo_v2_sheet", lambda f: (900, 640, .62, 0, 1))], sound=[(10, "spirit")]),
 dict(name="C-06", dur=96, blur=1, bg="layout_plaza_wide", label="S2", cam=K((0, (1100, 520, 1.0, -10)), (96, (1100, 500, 1.22, -6), "io")),
      layers=[("stand_ferro_rosso", lambda f: (1260, 400, 1.15, 0, keys(f, [(6, 0), (26, .9, "out")]))),
              ("genga_A1", lambda f: (900, 560, 1.0, 0, 1))], shakes=[(30, 8, 30)], sound=[(8, "growl")]),
 dict(name="C-07", dur=48, blur=1, bg=None, label="B2", cam=K((0, (960, 560, .9, 0)), (5, (960, 540, 1.4, 0), "snap"), (48, (960, 540, 1.45, 2))),
      layers=[("genga_B2", lambda f: (960, 540, 1.0, 0, 1))], shakes=[(5, 16, 12)], sound=[(4, "sting")]),
 dict(name="C-08", dur=72, blur=3, bg="layout_plaza_wide", label="S3", cam=K((0, (700, 540, 1.0, 0)), (18, (1500, 360, 1.35, 8), "out5"), (72, (1560, 340, 1.4, 9))),
      layers=[("stand_ferro_rosso", lambda f: (1100, 520, 1.3, 0, 1)),
              ("fx_speed", lambda f: (1500, 320, 1.4, -32, keys(f, [(14, 0), (20, 1, "snap"), (60, .6)])))],
      shakes=[(18, 12, 14)], sound=[(0, "whoosh"), (18, "clash")]),
 dict(name="C-09", dur=48, blur=3, bg="layout_plaza_wide", label="E1",
      cam=lambda f: (lerp(500, 1300, EASE["io"](f / 48)), 520 - 60 * math.sin(math.pi * f / 48), 1.15, lerp(-6, 6, f / 48)),
      layers=[("key_enzo_leap", lambda f: (lerp(500, 1300, EASE["io"](f / 48)), 560 - 160 * math.sin(math.pi * f / 48), 1.0, lerp(-20, 25, f / 48), 1)),
              ("fx_speed", lambda f: (lerp(400, 1200, EASE["io"](f / 48)), 520, 1.2, 0, .5))], sound=[(0, "whoosh")]),
 dict(name="C-10", dur=144, blur=2, bg="layout_plaza_wide", label="S4",
      cam=lambda f: (960 + 60 * math.sin(f * .2), 480, 1.25 + .05 * math.sin(f * .5), 8 * math.sin(f * .09)),
      layers=[("stand_ferro_rosso", lambda f: (1240, 520, 1.1, -4 + 3 * math.sin(f * 1.3), 1)),
              ("stand_verde_lama", lambda f: (700 + (f % 4) * 18, 480, 1.1, 2, 1)),
              ("stand_verde_lama", lambda f: (740 + ((f + 2) % 4) * 18, 470, 1.1, -6, .35)),
              ("stand_verde_lama", lambda f: (780 + ((f + 1) % 4) * 18, 490, 1.1, 8, .25)),
              ("fx_impact", lambda f: (1060, 380, .5 + .15 * (f % 3), f * 7, .9 if f % 4 < 2 else .4))],
      shakes=[(i * 8, 10, 8) for i in range(18)], flashes=[24, 48, 72, 96, 120], sound=[(0, "rush"), (24, "impact"), (48, "impact"), (72, "impact"), (96, "impact"), (120, "impact")]),
 dict(name="C-11", dur=48, blur=1, bg=None, label="A2", cam=K((0, (700, 560, 1.15, 2)), (48, (700, 540, 1.3, -1), "io")),
      layers=[("genga_A2", lambda f: (960, 540, 1.0, 0, 1))], sound=[(0, "whoosh")]),
 dict(name="C-12", dur=6, blur=3, bg=None, label="A3", cam=K((0, (800, 520, 1.3, -3)), (6, (960, 460, 1.5, -6))),
      layers=[("genga_A3", lambda f: (960, 540, 1.0, 0, 1))], sound=[]),
 dict(name="C-13", dur=20, blur=1, bg=None, label="A4", cam=K((0, (1050, 360, 1.9, -8)), (20, (1000, 420, 1.5, -4), "out")),
      layers=[("genga_A4", lambda f: (960, 540, 1.0, 0, 1))], shakes=[(0, 34, 16)], flashes=[0, 1, 3], sound=[(0, "impact_big")]),
 dict(name="C-14", dur=24, blur=2, bg=None, label="A5", cam=K((0, (1100, 520, 1.3, 4)), (24, (1250, 480, 1.15, 8))),
      layers=[("genga_A5", lambda f: (960, 540, 1.0, 0, 1))], sound=[(0, "whoosh")]),
 dict(name="C-15", dur=96, blur=1, bg=None, label="A6", cam=K((0, (1300, 760, 1.4, 0)), (10, (1300, 760, 1.35, 0)), (96, (960, 560, 1.0, 0), "io")),
      layers=[("genga_A6", lambda f: (960, 540, 1.0, 0, 1))], shakes=[(0, 18, 12)], sound=[(0, "crumble")]),
 dict(name="C-16", dur=72, blur=1, bg="layout_rubble_low", label="V1", cam=K((0, (900, 860, 1.3, 6)), (72, (900, 560, 1.1, 2), "io")),
      layers=[("stand_ferro_rosso", lambda f: (1050, 420, 1.2, 0, keys(f, [(20, 0), (50, .85, "out")]))),
              ("key_vito_kneel", lambda f: (900, 620, 1.05, 0, 1))], sound=[(20, "growl")]),
 dict(name="C-17", dur=48, blur=3, bg="layout_plaza_wide", label="X0",
      cam=lambda f: (lerp(400, 1500, EASE["in3"](f / 48)), 520, 1.1 + .3 * f / 48, lerp(-4, 10, f / 48)),
      layers=[("key_enzo_leap", lambda f: (lerp(300, 820, f / 48), 560, 1.0, 10, 1)), ("stand_ferro_rosso", lambda f: (lerp(1700, 1180, f / 48), 520, 1.1, 0, 1)),
              ("fx_speed", lambda f: (960, 540, 2.0, 0, .55))], sound=[(0, "rush")]),
 dict(name="C-18", dur=96, blur=1, bg=None, label="X1",
      cam=lambda f: (960, 520, keys(f, [(0, 1.0), (6, 1.35, "snap"), (72, 1.2)]), keys(f, [(0, 0), (6, -12, "snap"), (72, 14, "io")])),
      layers=[("stand_verde_lama", lambda f: (650, 520, 1.15, 6, 1)), ("stand_ferro_rosso", lambda f: (1300, 520, 1.15, -6, 1)),
              ("fx_impact", lambda f: (980, 360, keys(f, [(6, .3), (14, 1.3, "out")]), f * 2, keys(f, [(0, 0), (6, 1), (60, .6)])))],
      shakes=[(6, 46, 30)], flashes=[6, 7, 9, 12], sound=[(6, "impact_big"), (6, "eclipse"), (10, "shatter")]),
 dict(name="C-19", dur=120, blur=1, bg="layout_plaza_wide", label="E2",
      cam=lambda f: (900, keys(f, [(0, 900), (60, 520, "io")]), keys(f, [(0, 1.3), (120, 1.0, "io")]), keys(f, [(0, -8), (120, 0, "io")])),
      layers=[("stand_verde_lama", lambda f: (900, 420, 1.15, 0, keys(f, [(0, .9), (80, 0)]))), ("enzo_v2_sheet", lambda f: (900, 640, .62, 0, 1))],
      sound=[(0, "drone_end")]),
 dict(name="FIN", dur=82, blur=1, bg=None, label="—", cam=K((0, (960, 540, 1.0, 0)), (72, (960, 540, 1.04, 0))),
      layers=[], text=("終  —  原画  C-01 ~ C-19", 1), sound=[]),
]


def timeline():
    t, out = 0, []
    for s in SHOTS:
        out.append((t, s)); t += s["dur"]
    return out, t


def draw(cv, shot, f):
    cx, cy, z, rot = shot["cam"](f)
    sh = (0, 0)
    for f0, amp, dur in shot.get("shakes", []):
        s2 = shake(f, f0, amp, dur, int(f0) + 3); sh = (sh[0] + s2[0], sh[1] + s2[1])
    cv.clear(C("#fbfaf6"))
    if shot["bg"]:
        cv.save(); camera(cv, cx, cy, z, rot, .55, sh); put(cv, img(os.path.join(BGS, shot["bg"] + ".png")), W / 2, H / 2, .8); cv.restore()
    for name, fn in shot["layers"]:
        x, y, s, r, a = fn(f)
        if a > 0:
            cv.save(); camera(cv, cx, cy, z, rot, 1.0, sh); put(cv, cel(name), x, y, s, r, a); cv.restore()
    if shot.get("text"):
        txt, kind = shot["text"]
        if kind == 0:
            for i, ch in enumerate(txt.split()):
                draw_text(cv, ch, 1450 + i * 120, 250 + i * 110, 130, with_alpha(C("#d8352f"), clamp(f / 24 - i * .2)), fpath=FONT_JP)
        else:
            draw_text(cv, txt, W / 2, H / 2, 70, C("#2e2b36"), fpath=FONT_JP)
    # sheet annotations (frame line, cut / key numbers)
    cv.drawRect(skia.Rect.MakeLTRB(60, 40, W - 60, H - 40), paint(C("#d8352f"), stroke=3))
    cv.drawCircle(W - 160, 130, 70, paint(C("#2e2b36"), stroke=4))
    draw_text(cv, shot["label"], W - 160, 152, 56, C("#2e2b36"))
    draw_text(cv, shot["name"] + "   « Combat de Stand »   原画", 90, 90, 32, C("#2e2b36"), fpath=FONT_JP, align="left")


def render(g):
    tl, _ = timeline()
    for start, shot in reversed(tl):
        if g >= start:
            f, n = g - start, shot["blur"]
            acc = None
            for k in range(n):
                surf = skia.Surface(W, H); cv = surf.getCanvas()
                draw(cv, shot, f + (k / n - (n - 1) / (2 * n) if n > 1 else 0))
                a = image_to_np(surf.makeImageSnapshot()).astype(np.float32)
                acc = a if acc is None else acc + a
            arr = (acc / n).astype(np.uint8)
            if f in shot.get("flashes", []):
                lum = arr[..., :3].astype(np.float32) @ np.array([.3, .59, .11])
                v = np.where(lum < 200, 251, 30).astype(np.uint8)
                arr[..., 0] = v; arr[..., 1] = (v * (0.25 if int(f) % 2 else 1)).astype(np.uint8); arr[..., 2] = (v * (0.25 if int(f) % 2 else 1)).astype(np.uint8)
            return arr


def job(g):
    from PIL import Image
    Image.fromarray(render(g)[..., :3]).save(os.path.join(HERE, "production", "exports", "frames", f"{g:05d}.png"), compress_level=1)
    return g


def audio(path, total):
    import run as R
    GEN = dict(R.GEN)
    GEN.update({"menace": lambda d: R.A.s_drone(3, 36), "spirit": lambda d: R.s_hum(1.2), "rush": lambda d: R.A.mixs(R.s_clash() * .3, R.A.s_crackle(2.5) * .4)})
    sr = R.SR; mix = np.zeros(int(sr * total / 24) + sr)
    tl, _ = timeline()
    for start, shot in tl:
        for f, kind in shot.get("sound", []):
            s = GEN[kind](shot["dur"] - f if kind in ("drone", "drone_end", "crumble", "growl", "eclipse") else 1)
            p = int(sr * (start + f) / 24); e = min(len(mix), p + len(s)); mix[p:e] += s[:e - p]
    mix = np.tanh(mix[:int(sr * total / 24)] * 1.2); mix /= (np.abs(mix).max() + 1e-6) / .88
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    _, total = timeline()
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        from PIL import Image
        fs = [int(x) for x in sys.argv[2:]]
        ims = [Image.fromarray(render(g)[..., :3]).resize((480, 270)) for g in fs]
        c = Image.new("RGB", (1920, 270 * ((len(ims) + 3) // 4)))
        for i, im in enumerate(ims): c.paste(im, ((i % 4) * 480, (i // 4) * 270))
        c.save("/tmp/claude-0/-home-user-Script-grow-a-egg/d91c4648-8b10-5288-915e-954e0dc4e360/scratchpad/reel_check.jpg", quality=85)
        print("total", total); sys.exit()
    d = os.path.join(HERE, "production", "exports", "frames"); os.makedirs(d, exist_ok=True)
    with Pool(4) as p:
        list(p.imap_unordered(job, range(total), chunksize=4))
    wav = os.path.join(HERE, "production", "exports", "audio.wav"); audio(wav, total)
    mp4 = os.path.join(HERE, "production", "exports", "combat_stand_genga.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(d, "%05d.png"), "-i", wav, "-c:v", "libx264",
                    "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", mp4], check=True)
    print("VIDEO", mp4, total)
