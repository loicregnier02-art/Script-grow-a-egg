#!/usr/bin/env python3
"""Procedural game SFX (no samples, no licence issues). Writes .ogg (via ffmpeg) or .wav.

usage: python3 sfx_synth.py OUT_DIR [name ...] [--seed N] [--wav] [--sheet]     (no names = all)
--sheet : spectrogram + loudness/peak/length report PNG (you cannot hear: LOOK at it — punchy hit = bright
          vertical transient at t=0 + dense low band that dies fast; mud = flat grey smear; hiss = bright top band).
names: punch heavy_impact whoosh slash beam_charge beam_fire explosion sparkle coin
       egg_crack hatch_fanfare ui_click ui_pop level_up portal grab_thud ground_slam
       hit_light hit_heavy dash sword_swing sword_clash armor_clank wind_burst dark_riser
       summon_boom electric_crackle fire_burst blood_splat cape_flutter rock_debris
       punch_anime kick_anime black_flash block parry body_fall footstep land_heavy teleport charge_up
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
def tail(x, ms=6):
    """Fade the last ms to 0: a layer that stops abruptly = audible click (vertical line on the spectrogram)."""
    k = min(len(x), int(SR * ms / 1000)); x = np.array(x, float)
    if k > 1:
        x[-k:] *= np.linspace(1, 0, k) ** 2
    return x
def mix(*parts):
    n = max(len(p) for p in parts); return sum(np.pad(tail(p), (0, n - len(p))) for p in parts)
def at(x, delay): return np.pad(x, (int(SR * delay), 0))
def dist(x, k=3): return np.tanh(k * x) / np.tanh(k)

def _fft_filter(x, resp):
    L = 1 << int(np.ceil(np.log2(len(x) + 1))); X = np.fft.rfft(x, L); f = np.fft.rfftfreq(L, 1 / SR)
    return tail(np.fft.irfft(X * resp(np.maximum(f, 1e-3)), L)[:len(x)])
def lpf(x, fc, order=4): return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))
def hpf(x, fc, order=4): return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (fc / f) ** (2 * order)))
def bpf(x, lo, hi, order=4): return hpf(lpf(x, hi, order), lo, order)
def pink(d):
    """Pink noise (-3 dB/oct): fuller, less hissy than white noise for bodies, wind, debris."""
    return _fft_filter(rng.standard_normal(int(SR * d)), lambda f: 1 / np.sqrt(f / 20)) * 6
def thump(d, f0, f1, decay, click=.3):
    """Kick-drum body: fast pitch drop + tiny click. The core of every punchy hit."""
    x = t(d); f = f1 + (f0 - f1) * np.exp(-x * 38); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / decay)
    return mix(y, hpf(noise(.004), 4000) * click)

def compress(x, thr=.3, ratio=4, att=.002, rel=.08):
    """Feed-forward compressor (peak envelope). Keeps the transient, lifts the body = 'punch'."""
    a, r = np.exp(-1 / (SR * att)), np.exp(-1 / (SR * rel)); e = 0.0; g = np.empty_like(x); ax = np.abs(x)
    for i in range(len(x)):
        c = a if ax[i] > e else r; e = c * e + (1 - c) * ax[i]
        g[i] = 1.0 if e <= thr else (thr + (e - thr) / ratio) / e
    return x * g
def master(x, wide=.12):
    """Mastering for game SFX: compress, normalise the LOUDEST 50 ms to -10 dBFS RMS, soft-limit to -1 dBFS,
    decorrelated stereo room (wide=0 -> mono, for UI). Returns (n, 2)."""
    x = compress(x / (np.max(np.abs(x)) + 1e-9))
    w = int(SR * .05); rms = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same')).max() + 1e-9
    x = x * (10 ** (-10 / 20) / rms); x = np.tanh(x / .89) * .89
    if wide <= 0:
        return np.stack([x, x], 1)
    side = [lpf(np.convolve(x, rng.standard_normal(int(SR * .03)) * np.exp(-np.arange(int(SR * .03)) / (SR * .008)))[:len(x)], 6000)
            for _ in range(2)]
    side = [sd / (np.max(np.abs(sd)) + 1e-9) * wide for sd in side]
    out = np.stack([x + side[0], x + side[1]], 1); return out / max(1, np.max(np.abs(out)) / .89)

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

def punch_anime():
    """Battlegrounds punch: snap + mid 'thwack' + sub thump + bone crunch, very short room."""
    snap = hpf(noise(.015), 3500) * env(int(SR * .015), .0002, .003)
    thwack = dist(bpf(pink(.12), 800, 3200) * env(int(SR * .12), .0005, .03), 4) * 1.3
    body = thump(.35, 260, 48, .09)
    crunch = bpf(noise(.06), 1800, 7000) * (rng.uniform(0, 1, int(SR * .06)) > .55) * env(int(SR * .06), .0005, .015) * .9
    return verb(dist(mix(snap * 1.2, thwack, body * 1.1, at(crunch, .004)), 2.5), .35, .12, 2500)
def kick_anime():
    sw = lpf(hpf(pink(.16), 300), 3000) * np.sin(np.pi * t(.16) / .16) ** 2 * .6
    return mix(sw, at(punch_anime() * 1.1, .12), at(thump(.5, 120, 36, .16) * .7, .12))
def black_flash():
    """Black-Flash style: reverse suck-in, distorted electric crack, heavy sub drop, red-hot sizzle tail."""
    crack = mix(*[at(hpf(rng.uniform(-1, 1, L), 2000) * env(L, .0002, L / SR / 4), rng.uniform(0, .05))
                  for L in rng.integers(300, 3000, 12)])
    sub = thump(1.2, 140, 30, .3, click=0) * 1.4
    mid = dist(bpf(pink(.3), 200, 1500) * env(int(SR * .3), .0005, .07), 6)
    sizzle = bpf(noise(1.2), 3000, 9000) * (rng.uniform(0, 1, int(SR * 1.2)) > .8) * env(int(SR * 1.2), .01, .35, 3) * .35
    hit = verb(dist(mix(crack * 1.2, sub, mid, sizzle), 3), 1.1, .22, 3000)
    return mix(reverse_swell(mix(crack, mid) * .5, .45), at(hit, .45))
def block():
    """Blocked hit: muffled knock (mid 300-1500 Hz, audible on phones) + cloth + low thud, no crack."""
    knock = dist(bpf(pink(.08), 300, 1500) * env(int(SR * .08), .0005, .02), 3)
    return mix(knock * 1.2, lpf(thump(.25, 200, 70, .05), 900), bpf(pink(.12), 900, 3500) * env(int(SR * .12), .002, .03) * .35)
def parry():
    ting = metal(1.4, 1900, decay=.9) * .7
    flash = hpf(noise(.03), 5000) * env(int(SR * .03), .0002, .006)
    return verb(mix(flash, ting, punch_anime() * .4), .8, .25, 6000)
def body_fall():
    a = lpf(thump(.4, 110, 45, .1), 1200); b = bpf(pink(.25), 150, 1500) * env(int(SR * .25), .003, .07)
    return mix(a, b * .7, at(lpf(thump(.3, 90, 40, .07), 900) * .6, .14), at(rock_debris() * .15, .05))
def footstep():
    return mix(bpf(pink(.09), 120, 2500) * env(int(SR * .09), .001, .02), lpf(thump(.12, 120, 60, .03, 0), 800) * .5)
def land_heavy():
    return mix(lpf(thump(.8, 140, 30, .25), 1500) * 1.3, bpf(pink(.5), 80, 1200) * env(int(SR * .5), .002, .12),
               at(rock_debris() * .35, .03))
def teleport():
    d = .35; x = t(d) / d; zap = lp(hpf(noise(d), 1500), 2000 + 12000 * (1 - x)) * env(int(SR * d), .002, .08)
    blip = sine_sweep(.18, 2400, 300, .5) * env(int(SR * .18), .001, .05) * .5
    return verb(mix(zap, blip, at(thump(.2, 300, 80, .04) * .5, .01)), .5, .25, 6000)
def charge_up():
    d = 1.6; x = t(d) / d; f = 80 + 900 * x ** 2
    tone = sum(np.sin(2 * np.pi * np.cumsum(f * k) / SR) / k for k in (1, 2, 3.01)) * x ** 1.5 * .3
    air = lp(hpf(pink(d), 500), 800 + 9000 * x ** 2) * x ** 2 * .9
    crackle = hpf(noise(d), 4000) * (rng.uniform(0, 1, int(SR * d)) > .985) * x * .8
    return verb(mix(tone, air, crackle), .6, .2, 5000)

ALL = {k: v for k, v in globals().items() if callable(v) and k in __doc__.split('names:')[1].split('Variations')[0].split()}

UI = {'ui_click', 'ui_pop', 'coin', 'level_up', 'sparkle'}

def write(x, path, as_wav, wide=.12):
    x = master(x, wide)
    fade = min(len(x), int(SR * .01)); x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    wav = path + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    if as_wav:
        return wav, x
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libvorbis', '-q:a', '6', path + '.ogg'], check=True)
    os.remove(wav); return path + '.ogg', x

def report(items, out):
    """Spectrogram strip per sound (log freq 40 Hz..16 kHz, 0..1.5 s) + numbers. Read the PNG."""
    from PIL import Image, ImageDraw
    W, H, rows = 600, 120, []
    for name, x in items:
        m = x.mean(1); n = 1024; hop = 256; frames = max(1, (len(m) - n) // hop)
        S = np.abs(np.array([np.fft.rfft(m[i * hop:i * hop + n] * np.hanning(n)) for i in range(frames)])) + 1e-9
        db = np.clip((20 * np.log10(S / S.max()) + 70) / 70, 0, 1)
        fq = np.fft.rfftfreq(n, 1 / SR); ys = np.geomspace(40, 16000, H)[::-1]
        img = np.array([np.interp(ys, fq, col) for col in db]).T
        cols = int(W * min(1, len(m) / SR / 1.5)); img = np.array(Image.fromarray((img * 255).astype(np.uint8)).resize((max(cols, 1), H)))
        rgb = np.zeros((H, W, 3), np.uint8); v = img / 255.0
        rgb[:, :cols] = (np.stack([v ** .7, v ** 1.6, v ** 3], -1) * 255).astype(np.uint8)
        peak = 20 * np.log10(np.abs(x).max() + 1e-9); rms = 20 * np.log10(np.sqrt((m ** 2).mean()) + 1e-9)
        cen = float((fq[None] * S).sum() / S.sum())
        im = Image.fromarray(rgb); d = ImageDraw.Draw(im)
        d.text((4, 3), f'{name}  {len(m) / SR:.2f}s  peak {peak:.1f} dB  rms {rms:.1f} dB  centroid {cen:.0f} Hz', fill=(255, 255, 255))
        rows.append(im)
    sh = Image.new('RGB', (W, (H + 4) * len(rows)), (20, 20, 24))
    for i, im in enumerate(rows):
        sh.paste(im, (0, i * (H + 4)))
    p = os.path.join(out, '_spectro.png'); sh.save(p); return p

if __name__ == '__main__':
    args = sys.argv[1:]; as_wav = '--wav' in args; sheet = '--sheet' in args
    args = [a for a in args if a not in ('--wav', '--sheet')]
    if '--seed' in args:
        i = args.index('--seed'); rng = np.random.default_rng(int(args[i + 1])); del args[i:i + 2]
    out = args[0] if args else 'sfx'; os.makedirs(out, exist_ok=True); done = []
    for name in (args[1:] or ALL):
        p, x = write(ALL[name](), os.path.join(out, name), as_wav, 0 if name in UI else .12); done.append((name, x))
        print('wrote', p)
    if sheet:
        print('sheet', report(done, out))
