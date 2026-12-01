"""« Premier coup » — 12.5 s, original characters Enzo & Vito.

The characters are the KEY DRAWINGS made in Krita (cels/). This file is the
compositing stage: it places the cels, moves the camera (whip pans, crash
zooms, tracking, orbit, shakes, real motion blur by sub-frame accumulation),
and adds impact frames, VFX, lettering and sound.  It draws no character.

  python3 scene.py sheet S04 out.jpg 0 10 20
  python3 scene.py video
"""
import math
import os
import sys
import wave
import subprocess
import numpy as np
import skia
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "..", "..", "jjk256")
sys.path.insert(0, ENGINE)
sys.path.insert(0, os.path.join(HERE, "..", "reveil"))
from anim.core import (W, H, FPS, C, INK, paint, poly, catmull, keys, lerp, clamp, EASE, Rng, with_alpha,  # noqa: E402
                       draw_text, FONT_SFX, FONT_SUB, FONT_JP, image_to_np)
from anim import fx  # noqa: E402

PLATES = os.path.join(ENGINE, "plates")
_CELS = {}


def cel_img(name):
    if name not in _CELS:
        _CELS[name] = skia.Image.open(os.path.join(HERE, "cels", name + ".png"))
    return _CELS[name]


def cel(cv, name, x, y, s=1.0, rot=0.0, alpha=1.0, anchor=None, sx=1.0, flip=False):
    """Place a hand-drawn cel: anchor point lands on (x, y)."""
    img = cel_img(name)
    ax, ay = anchor if anchor else (img.width() / 2, img.height() / 2)
    cv.save()
    cv.translate(x, y)
    cv.rotate(rot)
    cv.scale(s * sx * (-1 if flip else 1), s)
    cv.translate(-ax, -ay)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    cv.drawImageRect(img, skia.Rect.MakeWH(img.width(), img.height()),
                     skia.SamplingOptions(skia.FilterMode.kLinear), p)
    cv.restore()


def cam(cv, cx, cy, z, rot=0.0, sh=(0, 0)):
    cv.translate(W / 2 + sh[0], H / 2 + sh[1])
    cv.rotate(rot)
    cv.scale(z, z)
    cv.translate(-cx, -cy)


def plate(cv, name, grade):
    cv.drawImage(fx.plate(name, grade, root=PLATES), 0, 0)


def field(cv, a, b, angle=-18):
    cv.drawRect(skia.Rect.MakeWH(W, H), paint(C(a)))
    cv.save()
    cv.translate(W / 2, H / 2)
    cv.rotate(angle)
    cv.drawRect(skia.Rect.MakeXYWH(-W, 80, W * 2, H), paint(C(b)))
    cv.restore()
    for y in range(0, H + 40, 32):
        for x in range(0, W + 40, 32):
            cv.drawCircle(x + (16 if (y // 32) % 2 else 0), y, 2 + 6 * (y / H), paint(with_alpha(INK, .10)))


def menace(cv, f, x, y, n, size, col, glyph="ゴ", seed=0):
    for i in range(n):
        fx.sfx(cv, glyph, x + i * size * .7, y + i * size * .55, size, f / 24 - i * .12, angle=-8, fill=col,
               fpath=FONT_JP, jitter=4, seed=seed + i, f=f, skew=0)


def smear(cv, name, path, f, s, rot=0.0, n=5, step=1.0, sx=1.0):
    """Afterimages along the motion path (anime 'multiples')."""
    for k in range(n, 0, -1):
        x, y = path(f - k * step)
        cel(cv, name, x, y, s, rot, alpha=.13 * (n - k + 1) / n, sx=sx)


class Shot:
    dur, blur, cues = 24, 1, []

    def draw(self, cv, f):
        pass

    def post(self, arr, f):
        return arr


# ======================================================================= S1 whip pan + crash zoom
class S1(Shot):
    dur, blur = 40, 3
    cues = [(0, "whoosh", 1), (10, "impact", 1), (12, "menace", 28)]

    def draw(self, cv, f):
        cx = keys(f, [(0, 450), (10, 1480, "out5"), (40, 1500)])
        z = keys(f, [(0, .85), (10, .9), (15, 1.45, "snap"), (19, 1.32, "io"), (40, 1.38)])
        rot = keys(f, [(0, -10), (10, 3, "out"), (18, -2, "io"), (40, -1)])
        cy = keys(f, [(0, 760), (15, 640, "snap"), (40, 620)])
        cv.save()
        cam(cv, cx, cy, z, rot, fx.shake(f, 15, 22, 10, 1))
        plate(cv, "plaza_wide", "araki_dusk")
        cel(cv, "enzo_full", 1500, 640, 1.0)
        cv.restore()
        if f < 12:
            fx.parallel_lines(cv, f, 0, 70, C("#FFF1E0"), (2, 7), 11, .55)
        if f >= 14:
            menace(cv, f - 14, 1260, 120, 3, 150, "#C85A8C", seed=3)
        fx.vignette(cv, .5, "#1A0A20")


# ======================================================================= S2 Enzo close-up
class S2(Shot):
    dur, blur = 40, 1
    cues = [(0, "tension", 40), (22, "sting", 1)]

    def draw(self, cv, f):
        field(cv, "#1E5A5C", "#0C1E24", 16)
        fx.speed_lines(cv, f, (W / 2, 430), 360, 1500, 80, C("#2F7E78"), (2, 7), 21, .8, on=2)
        z = keys(f, [(0, 1.0), (40, 1.16, "io")])
        rot = keys(f, [(0, 3), (40, -2, "io")])
        cel(cv, "enzo_face_CU_v1", W / 2 + 20, H / 2 + 120, 1.12 * z, rot)
        if 22 <= f <= 32:        # eye glint
            a = clamp(1 - abs(f - 25) / 7)
            for ex, ey in ((W / 2 - 110 * z, 440), (W / 2 + 70 * z, 434)):
                cv.drawCircle(ex, ey, 70, paint(with_alpha(C("#8FFFF0"), .5 * a), blur=30))
                cv.drawLine(ex - 160 * a, ey, ex + 160 * a, ey, paint(with_alpha(C("#FFFFFF"), a), stroke=4))
        fx.subtitle(cv, "Tu as déjà perdu, Vito.", f / 24 - .15, 1.6)
        fx.letterbox(cv, 60)


# ======================================================================= S3 Vito close-up
class S3(Shot):
    dur, blur = 30, 1
    cues = [(0, "impact", 1), (2, "growl", 28)]

    def draw(self, cv, f):
        field(cv, "#B82A2A", "#2A0A10", -22)
        fx.speed_lines(cv, f, (W / 2, H / 2), 300, 1500, 110, C("#5A0A14"), (3, 10), 31, 1, on=1)
        z = keys(f, [(0, .78), (5, 1.06, "snap"), (30, 1.12)])
        sh = Rng(f).uniform(-9, 9), Rng(f + 99).uniform(-9, 9)
        cel(cv, "vito_face_CU_v1", W / 2 + sh[0], H / 2 + 70 + sh[1], 1.55 * z, 10)
        fx.sfx(cv, "ゴォ", 300, 260, 200, f / 24, angle=-12, fill="#F0C24E", fpath=FONT_JP, skew=0, jitter=6, f=f)
        fx.subtitle(cv, "LA FERME !!", f / 24 - .05, 1.2)
        fx.letterbox(cv, 60)

    def post(self, arr, f):
        return fx.chroma_shift(arr, 10) if f in (5, 6) else arr


# ======================================================================= S4 dash (tracking shot)
class S4(Shot):
    dur, blur = 36, 3
    cues = [(0, "whoosh", 1), (4, "rush", 26), (30, "whoosh", 1)]

    @staticmethod
    def enzo(f):
        t = clamp(f / 28)
        return lerp(-300, 1700, EASE["io"](t)), 700 - 40 * math.sin(math.pi * t)

    def draw(self, cv, f):
        ex, ey = self.enzo(f)
        fist = (ex + 117, ey - 94)            # fist position inside the punch cel
        cx = keys(f, [(0, 760), (24, 1500, "io"), (30, 1817, "out"), (36, 1817)])
        cy = keys(f, [(0, 720), (24, 680, "io"), (30, 606, "out"), (36, 606)])
        if f >= 26:
            cx, cy = lerp(cx, fist[0], clamp((f - 26) / 4)), lerp(cy, fist[1], clamp((f - 26) / 4))
        z = keys(f, [(0, 1.0), (26, 1.08), (34, 2.3, "in3"), (36, 2.6)])
        rot = keys(f, [(0, 5), (28, -5, "io"), (36, -9)])
        cv.save()
        cam(cv, cx, cy, z, rot)
        plate(cv, "plaza_wide", "araki_dusk")
        if 2 <= f < 30:
            smear(cv, "enzo_punch_v1", self.enzo, f, .78, n=5, step=1.2, sx=1.15)
        cel(cv, "enzo_punch_v1", ex, ey, .78, sx=1.0 + .25 * math.sin(math.pi * clamp(f / 28)))
        cv.restore()
        fx.parallel_lines(cv, f, 180, 90, C("#FFF1E0"), (2, 8), 41, .6, length=(400, 1400))
        if f >= 28:
            fx.speed_lines(cv, f, (W / 2, H / 2), 200, 1500, 120, INK, (3, 10), 42, 1, on=1)


# ======================================================================= S5 IMPACT
class S5(Shot):
    dur, blur = 10, 1
    cues = [(0, "impact_big", 1), (0, "eclipse", 30)]

    def draw(self, cv, f):
        field(cv, "#F6B28A", "#C85A8C", -30)
        s = fx.shake(f, 0, 40, 10, 5)
        cv.save()
        cv.translate(W / 2 + s[0], H / 2 + s[1])
        cv.rotate(-6 + f * .8)
        cv.scale(1.25 + f * .02, 1.25 + f * .02)
        cv.translate(-W / 2, -H / 2)
        cel(cv, "vito_hit_v1", 1150, 560, .8, 8)
        cel(cv, "enzo_punch_v1", 760, 600, .8)
        cv.restore()
        fx.speed_lines(cv, f, (1000, 430), 120, 1600, 160, INK, (4, 12), 51, 1, on=1)
        fx.shockwave(cv, f, 0, (1000, 430), 1400, 10, "#FFFFFF", 40, .8)
        fx.black_flash(cv, f, (1000, 430), 520, keys(f, [(0, 1.0), (10, .4)]), seed=51, glow="#FFB0D0", mid="#FFFFFF")
        fx.sfx(cv, "DOGOOM!!", W / 2, 180, 190, f / 24, angle=-8, fill="#FFE7A8")

    def post(self, arr, f):
        if f in (0, 2):
            return fx.impact_frame(arr, 0)
        if f == 1:
            return fx.impact_frame(arr, 1, red=True)
        if f == 3:
            return fx.impact_frame(arr, 1)
        if f in (4, 5):
            return fx.chroma_shift(arr, 18 - (f - 4) * 8)
        return arr


# ======================================================================= S6 slow-mo orbit, Vito flies away
class S6(Shot):
    dur, blur = 48, 2
    cues = [(0, "silence", 1), (0, "heartbeat", 30), (34, "whoosh", 1)]

    def __init__(self):
        self.deb = fx.Debris(61, 40, (1200, 620), (300, -500), (900, 500), (8, 26), col="#F6D77A", shade="#8A4A2A", shard=True,
                             grav=900)

    def draw(self, cv, f):
        t = f / self.dur
        slow = EASE["in3"](t)               # slow-mo that accelerates at the end
        rot = keys(f, [(0, -12), (48, 18, "io")])
        z = keys(f, [(0, 1.35), (48, .95, "io")])
        cv.save()
        cam(cv, 1200, 680, z, rot)
        plate(cv, "plaza_wide", "araki_teal")
        self.deb.draw(cv, t * .9)
        vx, vy = lerp(1100, 1900, slow), lerp(560, 430, slow)
        vs = lerp(.95, .32, slow)
        for k in range(4, 0, -1):          # motion trail
            tt = EASE["in3"](max(0, t - k * .025))
            cel(cv, "vito_hit_v1", lerp(1100, 1900, tt), lerp(560, 430, tt), lerp(.95, .32, tt), 8 + 50 * tt, alpha=.12 * (5 - k))
        cel(cv, "vito_hit_v1", vx, vy, vs, 8 + 50 * slow)
        cv.restore()
        fx.speed_lines(cv, f, (W / 2 + 200, H / 2 - 80), 260, 1500, 60, C("#DDF7FF"), (2, 6), 62, .5, on=2)
        cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=with_alpha(C("#183048"), .25 * (1 - t)),
                                                       BlendMode=skia.BlendMode.kColor))
        fx.letterbox(cv, int(90 * (1 - t)))


# ======================================================================= S7 wall slam
class S7(Shot):
    dur, blur = 40, 1
    cues = [(6, "impact_big", 1), (7, "crumble", 34)]

    def __init__(self):
        self.deb = fx.Debris(71, 40, (900, 760), (-300, -900), (900, 500), (14, 40), col="#D2864A", shade="#6B2E5A")

    def draw(self, cv, f):
        cv.save()
        cam(cv, keys(f, [(0, 1300), (6, 1050, "snap"), (40, 1000)]), 820, keys(f, [(0, 1.0), (6, 1.18, "snap"), (40, 1.08)]),
            keys(f, [(0, 6), (6, -5, "snap"), (40, -2)]), fx.shake(f, 6, 46, 22, 7))
        plate(cv, "rubble_low", "araki_gold")
        if f >= 6:
            fx.cracks(cv, (900, 760), 400, 72, 13, 9, clamp((f - 6) / 4))
        vx = keys(f, [(0, 1700), (6, 960, "in")])
        cel(cv, "vito_hit_v1", vx, 720, .62, keys(f, [(0, 40), (6, 70, "snap")]))
        if f >= 6:
            self.deb.draw(cv, (f - 6) / 24, floor=1350)
            fx.dust_burst(cv, f, 6, (920, 900), 1.5, 72)
        cv.restore()
        if f < 6:
            fx.parallel_lines(cv, f, 180, 60, C("#FFFFFF"), (2, 6), 73, .6)
        if f >= 6:
            fx.sfx(cv, "KRAKK!!", 1350, 230, 170, (f - 6) / 24, angle=-10, fill="#FFE7A8")
        fx.vignette(cv, .5, "#1A0A10")

    def post(self, arr, f):
        if f in (6, 7):
            return fx.impact_frame(arr, 0 if f == 6 else 1)
        return fx.chroma_shift(arr, 12) if f == 8 else arr


# ======================================================================= S8 final pose
class S8(Shot):
    dur, blur = 66, 1
    cues = [(0, "drone_end", 66), (6, "spirit", 1)]

    def draw(self, cv, f):
        field(cv, "#F6B28A", "#4B2A6E", -20)
        for k in range(14):                 # rising aura wisps
            rng = Rng(k * 7 + f // 2)
            x = W / 2 + rng.uniform(-260, 260)
            y = H - ((f * 9 + k * 70) % 900)
            cv.drawPath(catmull([(x, y), (x + rng.uniform(-30, 30), y - 60), (x + rng.uniform(-20, 20), y - 130)], False),
                        paint(with_alpha(C("#C9F2E8"), .5), stroke=10, blur=4))
        menace(cv, f, 160, 140, 3, 150, "#4B2A6E", glyph="ド", seed=8)
        z = keys(f, [(0, 1.0), (40, 1.12, "io")])
        rot = keys(f, [(0, -6), (40, 0, "io")])
        cel(cv, "enzo_full", W / 2 + 120, H / 2 + 260, .95 * z, rot)
        if f >= 40:
            a = clamp((f - 40) / 10)
            cv.drawRect(skia.Rect.MakeWH(W, H), paint(with_alpha(C("#12061A"), a * .82)))
            draw_text(cv, "PREMIER COUP", W / 2, H / 2, 110, with_alpha(C("#FFE7A8"), a), outline=with_alpha(INK, a), ow=10,
                      fpath=FONT_SFX)
            draw_text(cv, "scène originale — dessins clés faits dans Krita", W / 2, H / 2 + 70, 34, with_alpha(C("#C9F2E8"), a))


SHOTS = [S1(), S2(), S3(), S4(), S5(), S6(), S7(), S8()]


def timeline():
    t, out = 0, []
    for s in SHOTS:
        out.append((t, s))
        t += s.dur
    return out, t


def render_local(shot, f):
    """Real motion blur: average `shot.blur` sub-frames."""
    acc = None
    n = shot.blur
    for k in range(n):
        surf = skia.Surface(W, H)
        cv = surf.getCanvas()
        cv.clear(skia.ColorBLACK)
        shot.draw(cv, f + k / n - (n - 1) / (2 * n) if n > 1 else f)
        a = image_to_np(surf.makeImageSnapshot()).astype(np.float32)
        acc = a if acc is None else acc + a
    arr = (acc / n).astype(np.uint8)
    return shot.post(arr, f)


OUT = os.path.join(HERE, "out")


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


def build_audio(path, total):
    import run as R          # sound generators of « Le réveil » (+ engine's)
    GEN = dict(R.GEN)
    sys.path.insert(0, os.path.join(HERE, "..", "dernier_tic"))
    n = int(R.SR * total / FPS) + R.SR
    mix = np.zeros(n)
    tl, _ = timeline()
    extra = {"menace": lambda d: R.A.s_drone(d / FPS, 36), "rush": lambda d: R.A.mixs(R.s_clash() * .2, R.A.s_crackle(d / FPS) * .3),
             "spirit": lambda d: R.s_hum(1.2)}
    for start, shot in tl:
        for f, kind, d in shot.cues:
            snd = (extra.get(kind) or GEN[kind])(d)
            p = int(R.SR * (start + f) / FPS)
            e = min(n, p + len(snd))
            mix[p:e] += snd[:e - p]
    mix = np.tanh(mix[:int(R.SR * total / FPS)] * 1.2)
    mix = mix / (np.abs(mix).max() + 1e-6) * .89
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(R.SR)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())


def video(name="premier_coup"):
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    _, total = timeline()
    if len(os.listdir(os.path.join(OUT, "frames"))) != total:
        with Pool(4) as pool:
            list(pool.imap_unordered(_job, range(total), chunksize=2))
    wav = os.path.join(OUT, "audio.wav")
    build_audio(wav, total)
    mp4 = os.path.join(OUT, f"{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(OUT, "frames", "%05d.png"),
                    "-i", wav, "-vf", "hqdn3d=2:2:6:6", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    print("VIDEO", mp4, total)


if __name__ == "__main__":
    if sys.argv[1] == "sheet":
        sheet(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        video()
