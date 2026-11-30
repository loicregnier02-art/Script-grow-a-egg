"""Procedural sound design, synced on the shots' cue sheets (frame-accurate)."""
import wave
import numpy as np
from .core import FPS
from .shots import timeline

SR = 44100
rng = np.random.default_rng(256)


def mixs(*xs):
    n = max(len(x) for x in xs)
    out = np.zeros(n)
    for x in xs:
        out[:len(x)] += x
    return out


def env(n, a=.005, r=.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def noise(n):
    return rng.standard_normal(n)


def lp_fast(x, width):
    w = max(1, int(width))
    c = np.cumsum(np.concatenate([[0], x]))
    y = (c[w:] - c[:-w]) / w
    return np.concatenate([y, np.zeros(len(x) - len(y))])


def sweep(n, f0, f1, decay):
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / (n / SR))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / decay)


def s_whoosh(d=.45):
    n = int(SR * d)
    t = np.linspace(0, 1, n)
    x = noise(n)
    lo = lp_fast(x, 40) * 4
    hi = x - lp_fast(x, 6)
    shape = np.sin(np.pi * t) ** 2
    return (lo * .7 + hi * .15) * shape * .6


def s_impact(big=False):
    n = int(SR * (1.6 if big else .8))
    thump = sweep(n, 120 if big else 160, 35, .35 if big else .2) * (1.4 if big else 1.0)
    crack = noise(n) * env(n, .001, .04 if not big else .07)
    body = lp_fast(noise(n), 25) * 4 * env(n, .002, .25 if big else .12)
    return thump + crack * .7 + body * .6


def s_crumble(d=1.2):
    n = int(SR * d)
    x = np.zeros(n)
    for _ in range(int(60 * d)):
        p = rng.integers(0, n - 3000)
        L = rng.integers(400, 2800)
        x[p:p + L] += noise(L) * env(L, .0005, .01) * rng.uniform(.2, .9)
    rumble = lp_fast(noise(n), 120) * 8 * np.linspace(1, 0, n) ** 1.5
    return mixs(x * .5, rumble * .6)


def s_crackle(d=1.0):
    n = int(SR * d)
    x = np.zeros(n)
    for _ in range(int(140 * d)):
        p = rng.integers(0, n - 600)
        L = rng.integers(40, 500)
        x[p:p + L] += noise(L) * rng.uniform(.3, 1.0)
    buzz = np.sign(np.sin(2 * np.pi * 55 * np.arange(n) / SR)) * .08
    return (x * .55 + buzz) * np.linspace(1, 0, n) ** .7


def s_drone(d, f0=46):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f0 * t) + .5 * np.sin(2 * np.pi * f0 * 1.5 * t + 1) + .3 * np.sin(2 * np.pi * f0 * 2.02 * t))
    x += lp_fast(noise(n), 200) * 3
    fade = np.minimum(1, np.minimum(t / .3, (d - t) / .4))
    return x * fade * .18


def s_tension(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 220 * t) * np.sin(2 * np.pi * .7 * t) * .05 + np.sin(2 * np.pi * 233 * t) * .04
    x += lp_fast(noise(n), 60) * .5
    fade = np.minimum(1, np.minimum(t / .1, (d - t) / .2))
    return x * fade * .5


def s_sting():
    n = int(SR * 1.4)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) for f in (311, 466, 622)) * np.exp(-t / .5) * .12
    return mixs(x, s_impact() * .35)


def s_dododo(d):
    n = int(SR * d)
    x = np.zeros(n)
    step = int(SR * .19)
    for p in range(0, n - step, step):
        x[p:p + step] += sweep(step, 70, 45, .09) * .7
    return mixs(x, s_drone(d, 38) * .6)


def s_run(d):
    n = int(SR * d)
    x = np.zeros(n)
    step = int(SR * .16)
    for p in range(0, n - 3000, step):
        x[p:p + 3000] += lp_fast(noise(3000), 8) * env(3000, .001, .03) * 2
    return x


def s_skid(d):
    n = int(SR * d)
    x = noise(n) - lp_fast(noise(n), 3)
    x = lp_fast(x, 3) * np.linspace(1, 0, n) ** .8
    return mixs(x * .35, s_crumble(d)[:n] * .3)


def s_knuckle():
    n = int(SR * .4)
    x = np.zeros(n)
    for k in range(3):
        p = int(SR * .07 * k)
        L = 900
        x[p:p + L] += noise(L) * env(L, .0003, .006) * .8
    return x


GEN = {
    "whoosh": lambda d: s_whoosh(),
    "impact": lambda d: s_impact(False),
    "impact_big": lambda d: s_impact(True),
    "crumble": lambda d: s_crumble(max(.6, d / FPS)),
    "shatter": lambda d: mixs(s_crumble(.7) * 1.2, s_impact(False) * .5),
    "bf_crackle": lambda d: s_crackle(d / FPS),
    "drone": lambda d: s_drone(d / FPS),
    "drone_end": lambda d: s_drone(d / FPS, 41),
    "boom_low": lambda d: s_impact(True) * 1.2,
    "tension": lambda d: s_tension(d / FPS),
    "sting": lambda d: s_sting(),
    "dododo": lambda d: s_dododo(d / FPS),
    "run": lambda d: s_run(d / FPS),
    "land": lambda d: s_impact(False) * .9,
    "skid": lambda d: s_skid(d / FPS),
    "knuckle": lambda d: s_knuckle(),
}


def build(path, total_frames):
    n = int(SR * total_frames / FPS) + SR
    mix = np.zeros(n)
    tl, _ = timeline()
    for start, shot in tl:
        for f, kind, d in shot.cues:
            snd = GEN[kind](d)
            p = int(SR * (start + f) / FPS)
            e = min(n, p + len(snd))
            mix[p:e] += snd[:e - p]
    mix = mix[:int(SR * total_frames / FPS)]
    mix = np.tanh(mix * 1.2)
    mix = mix / (np.abs(mix).max() + 1e-6) * .89
    st = np.stack([mix, mix], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
