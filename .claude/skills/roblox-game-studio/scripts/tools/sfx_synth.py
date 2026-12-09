#!/usr/bin/env python3
"""Procedural game SFX (no samples, no licence issues). Writes .ogg (via ffmpeg) or .wav.

usage: python3 sfx_synth.py OUT_DIR [name ...] [--seed N] [--wav]     (no names = all)
names: punch heavy_impact whoosh slash beam_charge beam_fire explosion sparkle coin
       egg_crack hatch_fanfare ui_click ui_pop level_up portal grab_thud ground_slam
       hit_light hit_heavy dash sword_swing sword_clash armor_clank wind_burst dark_riser
       summon_boom electric_crackle fire_burst blood_splat cape_flutter rock_debris
Variations: run with different --seed and pick the best; in Roblox randomise PlaybackSpeed 0.9-1.1.
Pro rule: every important event = 3 layers (transient click/crack + body thump/whoosh + tail reverb/debris).
The 'hit_heavy', 'summon_boom', 'dark_riser' sounds are already layered; combine others in Lua with Kit.sound.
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
def verb(x, size=.6, mix=.25, tone=3500):
    """Convolution reverb with a darkened noise IR (bright IR = hiss)."""
    ir = lp(rng.uniform(-1, 1, int(SR * size)), tone) * np.exp(-np.arange(int(SR * size)) / (SR * size / 6))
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

def metal(d, f0, ratios=(1, 2.76, 5.40, 8.93, 13.34), decay=.5):
    """Modal metal (inharmonic bar partials): sword ring, armor, chains."""
    x = t(d); out = np.zeros_like(x)
    for i, r in enumerate(ratios):
        f = f0 * r * rng.uniform(.99, 1.01)
        out += np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) * np.exp(-x / (decay / (1 + i * .8))) / (1 + i * .5)
    return out
def reverse_swell(x, d=.8):
    """Reverse-reverb swell into an impact (anime 'suck-in' before a boom)."""
    w = verb(x, d, 1.0)[::-1]; return w[-int(SR * d):] * np.linspace(0, 1, int(SR * d)) ** 2
def hit_light():
    click = hp(noise(.012), 3000) * env(int(SR * .012), .0003, .003)
    body = sine_sweep(.18, 220, 70) * env(int(SR * .18), .001, .05)
    tail = bp(noise(.2), 600, 3000) * env(int(SR * .2), .002, .04) * .5
    return dist(mix(click * .9, body, tail), 3)
def hit_heavy():
    pre = whoosh()[int(SR * .2):] * .5
    crack = bp(noise(.25), 800, 7000) * env(int(SR * .25), .0005, .03)
    body = sine_sweep(.5, 140, 38) * env(int(SR * .5), .001, .16)
    sub = np.sin(2 * np.pi * 42 * t(1.0)) * env(int(SR * 1.0), .005, .4) * .8
    ring = metal(.6, 900, decay=.25) * .12
    hit = dist(mix(crack * 1.1, body * 1.2, sub, ring), 4)
    return mix(pre, at(verb(hit, .9, .18), .25))
def dash():
    d = .28; n = noise(d); sw = 600 + 6000 * (t(d) / d) ** .5
    return lp(hp(n, 400), sw) * np.sin(np.pi * t(d) / d) ** 2 * 1.8
def sword_swing():
    d = .35; n = noise(d); x = t(d) / d
    return bp(n, 900, 1200 + 6000 * np.sin(np.pi * x)) * np.sin(np.pi * x) ** 3 * 2.2
def sword_clash():
    clang = metal(1.2, 1250, decay=.7) * .6
    scrape = bp(noise(.35), 2500, 9000) * env(int(SR * .35), .001, .1) * .5
    spark = hp(noise(.05), 5000) * env(int(SR * .05), .0003, .01)
    return verb(dist(mix(spark, clang, scrape), 1.5), .7, .2)
def armor_clank():
    out = np.zeros(1)
    for k in range(3):
        c = metal(.25, rng.uniform(500, 900), decay=.12) * rng.uniform(.5, 1)
        out = mix(out, at(mix(c, bp(noise(.04), 1500, 6000) * env(int(SR * .04), .0005, .01) * .4), k * rng.uniform(.04, .09)))
    return out
def wind_burst():
    d = 1.1; x = t(d) / d; n = noise(d)
    body = lp(n, 4000 * np.exp(-x * 3) + 250) * env(len(n), .01, .35, 3) * 1.8
    return verb(mix(body, sine_sweep(.4, 90, 40) * env(int(SR * .4), .003, .15) * .6), .6, .25)
def dark_riser():
    d = 2.4; x = t(d) / d; f = 45 * (1 + 2.5 * x ** 2)
    pad = sum(np.sin(2 * np.pi * np.cumsum(f * k * (1 + dt)) / SR) / k for k in (1, 2, 3) for dt in (-.006, 0, .007))
    air = lp(hp(noise(d), 800), 1500 + 7000 * x ** 2) * x ** 2.5 * .7
    growl = lp(saw(d, 38), 300) * .35 * x
    return verb(mix(pad * .25 * x ** 1.5, air, growl), 1.0, .3)
def summon_boom():
    boom = sine_sweep(1.6, 90, 25) * env(int(SR * 1.6), .003, .7) * 1.2
    crack = bp(noise(.4), 300, 6000) * env(int(SR * .4), .0005, .06)
    choir = sum(np.sin(2 * np.pi * f * t(2.2)) for f in (110, 164.8, 220.5, 329.6)) * env(int(SR * 2.2), .08, 1.0, 2) * .12
    hit = verb(dist(mix(boom, crack, choir), 3), 1.4, .3)
    return mix(reverse_swell(crack * .6, .7), at(hit, .7))
def electric_crackle():
    d = .9; out = np.zeros(int(SR * d))
    for _ in range(60):
        i = rng.integers(0, len(out) - 600); L = rng.integers(40, 600)
        out[i:i + L] += hp(rng.uniform(-1, 1, L), 2500) * rng.uniform(.3, 1)
    buzz = lp(saw(d, 120), 3000) * (rng.uniform(0, 1, int(SR * d)) > .6) * .2
    return dist(mix(out, buzz) * env(int(SR * d), .002, .4, 2), 2)
def fire_burst():
    d = 1.0; roar = lp(noise(d), 700) * env(int(SR * d), .02, .45, 3) * 1.4
    crackle = np.zeros(int(SR * d))
    for _ in range(40):
        i = rng.integers(0, len(crackle) - 300); crackle[i:i + 200] += hp(rng.uniform(-1, 1, 200), 2000) * env(200, .0002, .002) * rng.uniform(.2, .8)
    return mix(whoosh() * .6, roar, crackle * env(int(SR * d), .01, .5, 2))
def blood_splat():
    wet = bp(noise(.18), 300, 2500) * env(int(SR * .18), .001, .05)
    squish = sine_sweep(.12, 260, 90) * env(int(SR * .12), .001, .04) * .6
    drops = mix(*[at(bp(noise(.03), 800, 3000) * env(int(SR * .03), .0005, .008) * .4, rng.uniform(.08, .35)) for _ in range(5)])
    return mix(wet, squish, drops)
def cape_flutter():
    d = .7; x = t(d); am = .5 + .5 * np.sin(2 * np.pi * (9 + 6 * x / d) * x) ** 2
    return bp(noise(d), 250, 2200) * am * np.sin(np.pi * x / d) * 1.4
def rock_debris():
    out = np.zeros(1)
    for _ in range(14):
        c = bp(noise(.05), rng.uniform(300, 900), rng.uniform(2000, 5000)) * env(int(SR * .05), .0005, .012) * rng.uniform(.3, 1)
        out = mix(out, at(c, rng.uniform(0, .9) ** 1.5))
    return mix(lp(noise(.8), 300) * env(int(SR * .8), .01, .3) * .6, out)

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
