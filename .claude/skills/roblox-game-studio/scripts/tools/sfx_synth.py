#!/usr/bin/env python3
"""Procedural game SFX (no samples, no licence issues). Writes .ogg (via ffmpeg) or .wav.

usage: python3 sfx_synth.py OUT_DIR [name ...] [--seed N] [--wav]     (no names = all)
names: punch heavy_impact whoosh slash beam_charge beam_fire explosion sparkle coin
       egg_crack hatch_fanfare ui_click ui_pop level_up portal grab_thud ground_slam
Variations: run with different --seed and pick the best; in Roblox randomise PlaybackSpeed 0.9-1.1.
For realistic foley prefer an SFX library/connector if available; use this for stylized/anime hits."""
import sys, os, subprocess, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(1)

def t(d): return np.arange(int(SR * d)) / SR
def env(n, a=.005, d=.3, curve=4):
    x = np.arange(n) / SR; e = np.minimum(1, x / max(a, 1e-4)) * np.exp(-curve * np.maximum(0, x - a) / max(d, 1e-4))
    return e
def noise(d): return rng.uniform(-1, 1, int(SR * d))
def sine_sweep(d, f0, f1, curve=2.0):
    x = t(d); f = f0 + (f1 - f0) * (x / d) ** (1 / curve); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def saw(d, f): x = t(d); return 2 * ((x * f) % 1) - 1
def lp(x, cutoff):
    """One-pole low-pass; cutoff may be a float or per-sample array (filter sweeps)."""
    c = np.broadcast_to(np.asarray(cutoff, float), x.shape); a = 1 - np.exp(-2 * np.pi * c / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s += a[i] * (x[i] - s); y[i] = s
    return y
def hp(x, cutoff): return x - lp(x, cutoff)
def bp(x, lo, hi): return hp(lp(x, hi), lo)
def verb(x, size=.6, mix=.25):
    ir = rng.uniform(-1, 1, int(SR * size)) * np.exp(-np.arange(int(SR * size)) / (SR * size / 6))
    L = len(x) + len(ir); w = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    w /= np.max(np.abs(w)) + 1e-9; y = np.pad(x, (0, len(ir))); return (1 - mix) * y + mix * w
def mix(*parts):
    n = max(len(p) for p in parts); return sum(np.pad(p, (0, n - len(p))) for p in parts)
def at(x, delay): return np.pad(x, (int(SR * delay), 0))
def dist(x, k=3): return np.tanh(k * x) / np.tanh(k)

def punch():
    body = sine_sweep(.25, 160, 45) * env(int(SR * .25), .002, .08)
    snap = hp(noise(.06), 2000) * env(int(SR * .06), .001, .015) * .6
    return dist(mix(body, snap), 2.5)
def heavy_impact():
    boom = sine_sweep(.9, 110, 28) * env(int(SR * .9), .002, .35)
    crack = bp(noise(.4), 400, 5000) * env(int(SR * .4), .001, .06)
    return verb(dist(mix(boom, crack * .8), 4), .8, .2)
def whoosh():
    d = .45; n = noise(d); sweep = 300 + 3500 * np.sin(np.pi * t(d) / d) ** 2
    return lp(n, sweep) * np.sin(np.pi * t(d) / d) ** 1.5 * 1.6
def slash():
    d = .3; n = hp(noise(d), 1500); sh = lp(n, 2000 + 9000 * (1 - t(d) / d)) * env(len(n), .01, .08)
    ring = np.sin(2 * np.pi * 3100 * t(.5)) * env(int(SR * .5), .001, .12) * .25
    return mix(sh * 1.4, at(ring, .02))
def beam_charge():
    d = 1.4; f = sine_sweep(d, 120, 900, 1.2); buzz = lp(saw(d, 55) * (t(d) / d), 1200) * .4
    shimmer = hp(noise(d), 4000) * (t(d) / d) ** 3 * .3
    return mix(f * (t(d) / d) * .7, buzz, shimmer)
def beam_fire():
    d = 1.2; core = lp(saw(d, 70) + saw(d, 70.7), 2500) * .4; roar = lp(noise(d), 1800) * .8
    e = np.minimum(1, t(d) / .03) * np.minimum(1, (d - t(d)) / .4)
    return verb(dist(mix(core, roar) * e, 3), .5, .2)
def explosion():
    d = 1.6; n = lp(noise(d), 900 * np.exp(-t(d) * 2) + 120) * env(int(SR * d), .003, .5, 3)
    return verb(dist(mix(n * 1.5, sine_sweep(.6, 80, 30) * env(int(SR * .6), .002, .25)), 3), 1.0, .25)
def sparkle():
    out = np.zeros(1)
    for i, f in enumerate((2093, 2637, 3136, 4186)):
        out = mix(out, at(np.sin(2 * np.pi * f * t(.6)) * env(int(SR * .6), .002, .2) * .4, i * .05))
    return verb(out, .5, .3)
def coin():
    a = np.sin(2 * np.pi * 988 * t(.08)) * env(int(SR * .08), .001, .5)
    b = np.sin(2 * np.pi * 1319 * t(.35)) * env(int(SR * .35), .001, .12)
    return mix(a * .5, at(b * .5, .07))
def egg_crack():
    out = np.zeros(1)
    for k in range(6):
        c = bp(noise(.03), 1500, 7000) * env(int(SR * .03), .0005, .006) * rng.uniform(.4, 1)
        out = mix(out, at(c, k * rng.uniform(.03, .09)))
    return out
def hatch_fanfare():
    out = np.zeros(1)
    for i, f in enumerate((523, 659, 784, 1047)):
        tone = (np.sin(2 * np.pi * f * t(.5)) + .3 * np.sin(4 * np.pi * f * t(.5))) * env(int(SR * .5), .005, .25)
        out = mix(out, at(tone * .35, i * .09))
    return verb(mix(out, at(sparkle() * .6, .3)), .6, .3)
def ui_click(): return bp(noise(.02), 2000, 6000) * env(int(SR * .02), .0005, .004)
def ui_pop(): return sine_sweep(.09, 300, 900, .5) * env(int(SR * .09), .002, .04) * .7
def level_up():
    out = np.zeros(1)
    for i, f in enumerate((392, 523, 659, 784, 1047)):
        out = mix(out, at(np.sign(np.sin(2 * np.pi * f * t(.18))) * .15 * env(int(SR * .18), .002, .1), i * .07))
    return verb(lp(out, 5000), .5, .25)
def portal():
    d = 1.5; x = t(d); f = 200 + 150 * np.sin(2 * np.pi * 3 * x)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / d)
    return verb(mix(tone * .5, lp(noise(d), 600) * np.sin(np.pi * x / d) * .4), .9, .35)
def grab_thud():
    cloth = bp(noise(.15), 300, 2500) * env(int(SR * .15), .01, .05) * .6
    return mix(cloth, at(punch() * .8, .06))
def ground_slam():
    return mix(heavy_impact(), at(lp(noise(1.2), 500) * env(int(SR * 1.2), .01, .45) * .7, .02))

ALL = {k: v for k, v in globals().items() if callable(v) and k in __doc__.split('names:')[1].split('Variations')[0].split()}

def write(x, path, as_wav):
    x = x / (np.max(np.abs(x)) + 1e-9) * .89
    fade = min(len(x), int(SR * .01)); x[-fade:] *= np.linspace(1, 0, fade)
    wav = path + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    if as_wav:
        return wav
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libvorbis', '-q:a', '5', path + '.ogg'], check=True)
    os.remove(wav); return path + '.ogg'

if __name__ == '__main__':
    args = sys.argv[1:]; as_wav = '--wav' in args; args = [a for a in args if a != '--wav']
    if '--seed' in args:
        i = args.index('--seed'); rng = np.random.default_rng(int(args[i + 1])); del args[i:i + 2]
    out = args[0] if args else 'sfx'; os.makedirs(out, exist_ok=True)
    for name in (args[1:] or ALL):
        print('wrote', write(ALL[name](), os.path.join(out, name), as_wav))
