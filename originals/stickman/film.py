"""Cadre de rendu : plans (camera, acteurs a pistes de cles, effets monde/ecran, post-traitement),
trainees de lame et images fantomes calculees a partir des positions precedentes, son synthetise."""
import math, os, wave, subprocess
import numpy as np
import skia
import stick as S

FW, FH = S.FW, S.FH


class Actor:
    def __init__(self, keys, col=S.HERO, katana=True, ghost=True, smear=True, visible=None, glint=None, extra=None):
        self.keys, self.col, self.katana, self.ghost, self.smear = keys, col, katana, ghost, smear
        self.visible = visible or (lambda f: True)
        self.glint = glint or (lambda f: 0.0)
        self.extra = extra

    def pose(self, f):
        P = S.track(self.keys, f)
        if self.extra:
            P = self.extra(P, f)
        return P


class Shot:
    def __init__(self, name, n, cam, actors=(), fx_world=None, fx_screen=None, post=None, bg=None, ones=True):
        self.name, self.n, self.cam, self.actors = name, n, cam, list(actors)
        self.fx_world, self.fx_screen, self.post, self.bg, self.ones = fx_world, fx_screen, post, bg, ones

    def render(self, f):
        d = f if self.ones else f - f % 2
        surf = skia.Surface(FW, FH); cv = surf.getCanvas()
        cam = self.cam(d)
        if self.bg:
            self.bg(cv, cam, d)
        else:
            S.background(cv, cam)
        cv.save(); S.cam_apply(cv, cam)
        if self.fx_world:
            self.fx_world(cv, d, "under")
        for a in self.actors:
            if not a.visible(d):
                continue
            P = a.pose(d)
            if a.smear and a.katana and P.get("sword"):
                tips, bases = [], []
                for k in np.linspace(-1.6, 0, 6):
                    J = S.skel(a.pose(d + k))
                    tips.append(J["tip"]); bases.append(J["guard"] + (J["tip"] - J["guard"]) * 0.35)
                sp = np.linalg.norm(tips[-1] - tips[-2]) * 3
                if sp > 40:
                    S.swept(cv, tips, bases, "#F2F2F2" if a.col == S.HERO else "#DADADA", min(0.85, sp / 160))
                    S.brush_streaks(cv, tips[0], tips[-1], 18, d, "#FFFFFF", 6, 0.7)
            if a.ghost:
                J0 = S.skel(a.pose(d - 1)); J1 = S.skel(P)
                v = np.linalg.norm(J1["pel"] - J0["pel"])
                if v > 28:
                    for k, al in ((0.66, 0.22), (0.33, 0.12)):
                        S.draw_stick(cv, a.pose(d - k * 2), a.col, al, a.katana)
                    S.brush_streaks(cv, J0["pel"] - (J1["pel"] - J0["pel"]) * 2, J1["pel"], 60, d, "#FFFFFF" if a.col == S.HERO else "#E0E0E0", 10, 0.5)
            S.draw_stick(cv, P, a.col, 1.0, a.katana, a.glint(d))
        if self.fx_world:
            self.fx_world(cv, d, "over")
        cv.restore()
        if self.fx_screen:
            self.fx_screen(cv, d)
        arr = np.array(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
        if self.post:
            arr = self.post(arr, d)
        return arr


def shake_cam(cam_fn, events):
    """events = [(frame, amplitude, duree)]"""
    def f(d):
        cx, cy, z, rot = cam_fn(d)
        for f0, amp, n in events:
            if f0 <= d < f0 + n:
                k = (f0 + n - d) / n
                rng = np.random.default_rng(d * 31 + f0)
                dx, dy = rng.uniform(-1, 1, 2) * amp * k
                cx += dx / z; cy += dy / z; rot += rng.uniform(-1, 1) * amp * 0.04 * k
        return cx, cy, z, rot
    return f


def cam_keys(ks):
    tr = [(f, dict(cx=c[0], cy=c[1], z=c[2], r=c[3]), e) for f, c, e in ks]
    def fn(d):
        P = S.track(tr, d)
        return (P["cx"], P["cy"], P["z"], P["r"])
    return fn


def render_film(shots, outdir, name, cues, procs=4):
    from multiprocessing import Pool
    os.makedirs(os.path.join(outdir, "frames"), exist_ok=True)
    jobs, g = [], 0
    for si, sh in enumerate(shots):
        for f in range(sh.n):
            jobs.append((si, f, g)); g += 1
    global _SHOTS, _OUT
    _SHOTS, _OUT = shots, outdir
    with Pool(procs) as pool:
        for k, _ in enumerate(pool.imap_unordered(_job, jobs, chunksize=6)):
            if k % 120 == 0:
                print(name, k, "/", len(jobs), flush=True)
    starts, g = {}, 0
    for sh in shots:
        starts[sh.name] = g; g += sh.n
    mix = mixdown(g, starts, cues)
    wav = os.path.join(outdir, name + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
    mp4 = os.path.join(outdir, name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(outdir, "frames", "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], check=True)
    return mp4, g


_SHOTS, _OUT = None, None


def _job(a):
    si, f, g = a
    arr = _SHOTS[si].render(f)
    skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType).save(os.path.join(_OUT, "frames", f"{g:05d}.png"))
    return g


# ------------------------------------------------------------------ son
SR = 44100


def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def _noise(n, seed):
    return np.random.default_rng(seed).normal(0, 1, n)


def lowpass(x, k):
    y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)):
        acc += k * (x[i] - acc); y[i] = acc
    return y


def snd(kind, seed=0):
    if kind == "whoosh":
        n = int(SR * 0.35); x = _noise(n, seed); x = lowpass(x, 0.25) * np.sin(np.linspace(0, math.pi, n)) ** 2
        return x * 1.6
    if kind == "slash":
        n = int(SR * 0.25); x = _noise(n, seed) * env(n, 0.002, 0.06)
        t = np.arange(n) / SR
        return x * 0.6 + np.sin(2 * math.pi * 3200 * t) * env(n, 0.001, 0.08) * 0.25
    if kind == "clang":
        n = int(SR * 1.2); t = np.arange(n) / SR
        return sum(np.sin(2 * math.pi * f0 * t) * a for f0, a in ((1180, 0.5), (1730, 0.35), (2650, 0.25), (3900, 0.15))) * env(n, 0.001, 0.25)
    if kind == "thud":
        n = int(SR * 0.5); t = np.arange(n) / SR
        return np.sin(2 * math.pi * 70 * t * (1 - t)) * env(n, 0.001, 0.12) + _noise(n, seed) * env(n, 0.001, 0.03) * 0.3
    if kind == "boom":
        n = int(SR * 2.0); t = np.arange(n) / SR
        return np.sin(2 * math.pi * 42 * t * (1 - 0.4 * t)) * env(n, 0.002, 0.6) * 1.2 + lowpass(_noise(n, seed), 0.05) * env(n, 0.01, 0.8) * 3
    if kind == "shing":
        n = int(SR * 1.0); t = np.arange(n) / SR
        return (np.sin(2 * math.pi * 2400 * t) + 0.5 * np.sin(2 * math.pi * 3600 * t)) * env(n, 0.05, 0.35) * 0.35 + _noise(n, seed) * env(n, 0.3, 0.2) * 0.08
    if kind == "step":
        n = int(SR * 0.12); return lowpass(_noise(n, seed), 0.3) * env(n, 0.001, 0.03) * 1.5
    if kind == "rumble":
        n = int(SR * 3.0); return lowpass(_noise(n, seed), 0.02) * env(n, 0.5, 1.5) * 5
    if kind == "wind":
        n = int(SR * 4.0); return lowpass(_noise(n, seed), 0.04) * np.sin(np.linspace(0, math.pi, n)) * 2.5
    if kind == "click":
        n = int(SR * 0.15); t = np.arange(n) / SR
        return (np.sin(2 * math.pi * 1800 * t) * env(n, 0.0005, 0.02) + _noise(n, seed) * env(n, 0.0005, 0.01) * 0.5)
    if kind == "drum":
        n = int(SR * 0.6); t = np.arange(n) / SR
        return np.sin(2 * math.pi * 95 * t * (1 - 0.6 * t)) * env(n, 0.001, 0.18) * 0.8
    if kind == "splat":
        n = int(SR * 0.3); return lowpass(_noise(n, seed), 0.4) * env(n, 0.001, 0.05)
    raise ValueError(kind)


def mixdown(total, starts, cues):
    mix = np.zeros(int(SR * total / 24) + SR * 3)
    for shot, f, kind, gain in cues:
        x = snd(kind, int(f * 13 + len(kind)))
        p = int(SR * (starts[shot] + f) / 24); e = min(len(mix), p + len(x)); mix[p:e] += x[:e - p] * gain
    mix = np.tanh(mix[:int(SR * total / 24)] * 1.1)
    mix /= (np.abs(mix).max() + 1e-6) / 0.88
    return mix
