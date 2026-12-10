#!/usr/bin/env python3
"""Procedural game SFX v3 (numpy only, no samples, no licence issues). Writes .ogg (via ffmpeg) or .wav.

usage:
  python3 sfx_synth.py OUT_DIR [name ...] [--seed N] [--wav] [--sheet]   (no names = all)
  python3 sfx_synth.py --check FILE [FILE ...]          QA of any wav/ogg/mp3/mp4 (your preview video too!)
  python3 sfx_synth.py --scene cues.json OUT.wav [--mux video.mp4 OUT.mp4]   render a whole timed soundtrack
--sheet : spectrogram + QA report PNG. YOU CANNOT HEAR: read the PNG and the QA lines printed for every sound.
QA flags (any flag = rework the sound, never ship it):
  NOISE_BLOCK  long flat wide-band noise (the 'grey rectangle' = TV static). Filter + shape every noise layer.
  HARD_CUT     sound or layer stops abruptly (vertical edge) -> tail()/mix().
  NO_BODY      impact without low end (< 250 Hz).   PHONE_DEAD  nothing in 300-3000 Hz (inaudible on phones).
  HARSH        too much > 8 kHz (fizz).  CLIP  peaks clipped.  SILENT_GAP  dead air inside a one-shot.
names: punch heavy_impact whoosh slash beam_charge beam_fire explosion sparkle coin
       egg_crack hatch_fanfare ui_click ui_pop level_up portal grab_thud ground_slam
       hit_light hit_heavy dash sword_swing sword_clash armor_clank wind_burst dark_riser
       summon_boom electric_crackle fire_burst blood_splat cape_flutter rock_debris
       punch_anime kick_anime black_flash block parry body_fall footstep land_heavy teleport charge_up
       shadow_gather shadow_rise shadow_tendril shadow_burst arise eye_shing knight_kneel aura_loop ghost_whisper
       sword_unsheathe cloth_rustle coat_swish wave_crash water_splash ship_creak cannon_fire lightning_strike
       fire_whoosh magma_burst ice_shatter haki_pulse
Variations: --seed 2, --seed 3 ... ; in Roblox randomise PlaybackSpeed 0.92-1.08.
Pro rule: every important event = 3 layers (transient + body + tail) and its OWN character layer
(metal, cloth, water, voice, fire ...). Generic 'noise + sine sweep' is what sounds cheap.
For realistic foley prefer a SFX connector or the Creator Store (sfx_search.py); use this for stylized hits."""
import sys, os, subprocess, wave, json
import numpy as np

SR = 44100
rng = np.random.default_rng(1)

# ---------------------------------------------------------------- basic generators
def t(d): return np.arange(int(SR * d)) / SR
def N(d): return int(SR * d)
def env(n, a=.005, d=.3, curve=4):
    """Attack-decay envelope over n samples (a, d in seconds)."""
    x = np.arange(n) / SR
    return np.minimum(1, x / max(a, 1e-4)) * np.exp(-curve * np.maximum(0, x - a) / max(d, 1e-4))
def adsr(n, a=.01, h=0., r=.2, curve=2.):
    """Attack, hold, smooth release: shapes for swells and textures (no rectangles)."""
    x = np.arange(n) / SR; e = np.minimum(1, x / max(a, 1e-4)) ** 1.5
    rel = np.clip((x - a - h) / max(r, 1e-4), 0, 1); return e * (1 - rel) ** curve
def bell(n, peak=.5, p=2.):
    """Smooth hump 0 -> 1 -> 0, peak position 0..1 (whooshes, pass-bys)."""
    x = np.linspace(0, 1, n); k = np.where(x < peak, x / max(peak, 1e-3), (1 - x) / max(1 - peak, 1e-3))
    return np.sin(np.pi / 2 * np.clip(k, 0, 1)) ** p
def noise(d): return rng.uniform(-1, 1, N(d))
def sine_sweep(d, f0, f1, curve=2.0):
    x = t(d); f = f0 + (f1 - f0) * (x / d) ** (1 / curve); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def osc(freq, kind='sine'):
    """Oscillator from a per-sample frequency array (vibrato, glides). kind: sine|saw|square|tri."""
    ph = np.cumsum(freq) / SR + rng.uniform(0, 1)
    if kind == 'saw':
        return 2 * (ph % 1) - 1
    if kind == 'square':
        return np.sign(np.sin(2 * np.pi * ph))
    if kind == 'tri':
        return 2 * np.abs(2 * (ph % 1) - 1) - 1
    return np.sin(2 * np.pi * ph)
def saw(d, f): x = t(d); return 2 * ((x * f) % 1) - 1

# ---------------------------------------------------------------- filters
def lp(x, cutoff):
    """One-pole low-pass; cutoff float or per-sample array (gentle sweeps)."""
    c = np.broadcast_to(np.asarray(cutoff, float), x.shape); a = 1 - np.exp(-2 * np.pi * c / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s += a[i] * (x[i] - s); y[i] = s
    return y
def hp(x, cutoff): return x - lp(x, cutoff)
def bp(x, lo, hi): return hp(lp(x, hi), lo)
def _fft_filter(x, resp):
    L = 1 << int(np.ceil(np.log2(len(x) + 1))); X = np.fft.rfft(x, L); f = np.fft.rfftfreq(L, 1 / SR)
    return tail(np.fft.irfft(X * resp(np.maximum(f, 1e-3)), L)[:len(x)])
def lpf(x, fc, order=4): return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))
def hpf(x, fc, order=4): return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (fc / f) ** (2 * order)))
def bpf(x, lo, hi, order=4): return hpf(lpf(x, hi, order), lo, order)
def _colored(d, slope):
    """Noise with a 1/f^slope spectrum, flat below 20 Hz then cut (no DC/infrasound blow-up), unit-ish peak."""
    x = _fft_filter(rng.standard_normal(N(d)), lambda f: (np.maximum(f, 20) / 20) ** -slope / np.sqrt(1 + (18 / f) ** 8))
    return x / (np.std(x) * 3.5 + 1e-12)
def pink(d):
    """Pink noise (-3 dB/oct): fuller than white noise. White noise alone = static."""
    return _colored(d, .5)
def brown(d):
    """Brown noise (-6 dB/oct): rumble, magma, shadow ink, sea swell."""
    return _colored(d, 1.)

_NF, _HOP = 1024, 256
def shape(x, fn):
    """Time-varying spectral filter (STFT). fn(f[1,F], t[T,1]) -> gain[T,F]. Vectorised, any curve:
    resonant sweeps, formants (vowels), doppler, tilts. The swiss-army knife of v3."""
    w = np.hanning(_NF); L = len(x); pad = np.pad(x, (_NF, _NF + _HOP))
    T = 1 + (len(pad) - _NF) // _HOP; idx = np.arange(_NF)[None] + _HOP * np.arange(T)[:, None]
    S = np.fft.rfft(pad[idx] * w, axis=1)
    f = np.fft.rfftfreq(_NF, 1 / SR)[None, :]; tt = ((np.arange(T) * _HOP - _NF + _NF / 2) / SR)[:, None]
    fr = np.fft.irfft(S * fn(np.maximum(f, 1.), tt), _NF, axis=1) * w
    out = np.zeros(len(pad)); norm = np.zeros(len(pad))
    for i in range(T):
        out[i * _HOP:i * _HOP + _NF] += fr[i]; norm[i * _HOP:i * _HOP + _NF] += w * w
    return (out / np.maximum(norm, 1e-3))[_NF:_NF + L]
def reso(f, fc, q):
    """Resonant band-pass magnitude (peak 1 at fc). q 0.7 = wide, 8 = whistling."""
    return 1 / np.sqrt(1 + q * q * (f / fc - fc / f) ** 2)
def sweep(x, fc, q=2.5, floor=.04):
    """Resonant band-pass whose centre follows fc(t) (function of seconds): THE whoosh/air/riser tool."""
    return shape(x, lambda f, tt: reso(f, fc(tt), q) + floor)
VOWELS = {'a': ((800, 1, 1.0), (1150, 1, .5), (2900, 1, .25)), 'o': ((450, 1, 1.), (800, 1, .4), (2830, 1, .1)),
          'u': ((325, 1, 1.), (700, 1, .25), (2700, 1, .05)), 'e': ((400, 1, 1.), (1700, 1, .5), (2600, 1, .3)),
          'i': ((270, 1, 1.), (2140, 1, .3), (2950, 1, .25))}
def formant(x, v0='a', v1=None, q=6.):
    """Vowel filter (morphs v0 -> v1 over the sound): choirs, ghost whispers, monster breath."""
    a, b = VOWELS[v0], VOWELS[v1 or v0]; dur = len(x) / SR
    def fn(f, tt):
        k = np.clip(tt / dur, 0, 1); g = 0
        for (fa, _, ga), (fb, _, gb) in zip(a, b):
            g = g + (ga + (gb - ga) * k) * reso(f, fa + (fb - fa) * k, q)
        return g
    return shape(x, fn)
def tilt(x, db_per_oct=-3., pivot=1000.):
    """Spectral tilt: negative = darker (pro SFX are rarely bright)."""
    return shape(x, lambda f, tt: (f / pivot) ** (db_per_oct / 6.02) + 0 * tt)

# ---------------------------------------------------------------- dynamics, space, mixing
def tail(x, ms=6):
    """Fade the last ms to 0: a layer that stops abruptly = click (HARD_CUT)."""
    k = min(len(x), int(SR * ms / 1000)); x = np.array(x, float)
    if k > 1:
        x[-k:] *= np.linspace(1, 0, k) ** 2
    return x
def mix(*parts):
    n = max(len(p) for p in parts); return sum(np.pad(tail(p), (0, n - len(p))) for p in parts)
def at(x, delay): return np.pad(x, (int(SR * delay), 0))
def dist(x, k=3): return np.tanh(k * x) / np.tanh(k)
def fold(x, k=2.): return np.sin(k * x * np.pi / 2) / k + x * (1 - 1 / k)
def flange(x, d0=.0005, d1=.004, rate=None, mix_=.6):
    """Moving comb (jet/air character): delay glides d0 -> d1 (or LFO at rate Hz)."""
    n = len(x); i = np.arange(n)
    d = (d0 + (d1 - d0) * (.5 - .5 * np.cos(2 * np.pi * rate * i / SR))) if rate else np.linspace(d0, d1, n)
    return (x + mix_ * np.interp(i - d * SR, i, x, left=0)) / (1 + mix_)
def verb(x, size=.6, mix=.25, tone=3500, pre=.012, early=.5):
    """Room/hall reverb: predelay, early reflections, frequency-dependent decay (highs die first),
    dark tone. size = RT60-ish seconds. mix 0.1 punchy room ... 0.4 cathedral."""
    L = N(size * 1.2) + 1; tt = t(L / SR); n0 = rng.standard_normal(L)
    def decay(f, tq):  # T60 shrinks with frequency, plus tone roll-off
        T60 = size * np.clip(1.15 - .25 * np.log2(np.maximum(f, 200) / 500), .25, 1.2)
        return np.exp(-6.9 * np.maximum(tq, 0) / T60) / np.sqrt(1 + (f / tone) ** 4)
    ir = shape(n0, decay) * np.minimum(1, tt / .008)
    for _ in range(8):  # early reflections
        k = int(SR * rng.uniform(.004, .045)); ir[k:k + 1] += rng.uniform(.3, .9) * early * np.sign(rng.standard_normal())
    ir = np.pad(ir, (int(SR * pre), 0)); Lc = len(x) + len(ir)
    w = np.fft.irfft(np.fft.rfft(x, Lc) * np.fft.rfft(ir, Lc), Lc)
    w *= (np.max(np.abs(x)) + 1e-9) / (np.max(np.abs(w)) + 1e-9); y = np.pad(x, (0, len(ir)))
    return tail((1 - mix) * y + mix * w, 40)
def reverse_swell(x, d=.8, size=None):
    """Reverse-reverb swell into an impact (anime 'suck-in' before a boom)."""
    w = verb(x, size or d, 1.0)[::-1]; w = w[-N(d):] if len(w) >= N(d) else np.pad(w, (N(d) - len(w), 0))
    return w * np.linspace(0, 1, N(d)) ** 2
def grains(d, rate, make, jitter=1.):
    """Scatter short grains (make() -> array) at ~rate per second: crackle, debris, bubbles, droplets."""
    out = np.zeros(N(d) + SR)
    for _ in range(int(rate * d)):
        g = make(); i = int(rng.uniform(0, d) ** jitter / d ** (jitter - 1) * SR) if jitter != 1 else rng.integers(0, N(d))
        out[i:i + len(g)] += g[:len(out) - i]
    return out[:N(d)]
def thump(d, f0, f1, decay, click=.3):
    """Kick-drum body: fast pitch drop + tiny click. The core of every punchy hit. (d auto-extends so it never cuts.)"""
    d = max(d, decay * 7); x = t(d); f = f1 + (f0 - f1) * np.exp(-x * 38); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / decay)
    return mix(y, hpf(noise(.004), 4000) * click)
def metal(d, f0, ratios=(1, 2.76, 5.40, 8.93, 13.34), decay=.5, beat=1.5):
    """Modal metal (inharmonic partials, each mode a detuned PAIR = shimmering beat): blades, armour, bells."""
    x = t(d); out = np.zeros_like(x)
    for i, r in enumerate(ratios):
        f = f0 * r * rng.uniform(.995, 1.005); a = 1 / (1 + i * .5); dec = decay / (1 + i * .8)
        for df in (0, beat * (1 + i * .3)):
            out += np.sin(2 * np.pi * (f + df) * x + rng.uniform(0, 6)) * np.exp(-x / dec) * a * .5
    return out
def choir(d, notes=(55, 82.4, 110, 164.8), vowel='a', vowel2='o', vib=5., voices=3):
    """Dark choir pad: detuned saw voices with vibrato through vowel formants (not plain sines)."""
    x = t(d); out = np.zeros_like(x)
    for f0 in notes:
        for v in range(voices):
            vb = 1 + .006 * np.sin(2 * np.pi * (vib + rng.uniform(-.7, .7)) * x + rng.uniform(0, 6))
            out += osc(np.full_like(x, f0 * (1 + (v - (voices - 1) / 2) * .007)) * vb, 'saw')
    return formant(out / (len(notes) * voices), vowel, vowel2, 5)
def compress(x, thr=.3, ratio=4, att=.002, rel=.08):
    """Feed-forward compressor (peak envelope). Keeps the transient, lifts the body = 'punch'."""
    a, r = np.exp(-1 / (SR * att)), np.exp(-1 / (SR * rel)); e = 0.0; g = np.empty_like(x); ax = np.abs(x)
    for i in range(len(x)):
        c = a if ax[i] > e else r; e = c * e + (1 - c) * ax[i]
        g[i] = 1.0 if e <= thr else (thr + (e - thr) / ratio) / e
    return x * g
def master(x, wide=.12):
    """Game-SFX mastering: DC/sub clean (< 28 Hz), compress, loudest 50 ms at -10 dBFS RMS, soft limit -1 dBFS,
    decorrelated stereo room (wide=0 -> mono, UI). Returns (n, 2)."""
    x = hpf(x - np.mean(x), 28, 2)
    x = compress(x / (np.max(np.abs(x)) + 1e-9))
    w = int(SR * .05); rms = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same')).max() + 1e-9
    x = x * (10 ** (-10 / 20) / rms); x = np.tanh(x / .89) * .89
    if wide <= 0:
        return np.stack([x, x], 1)
    side = [lpf(np.convolve(x, rng.standard_normal(int(SR * .03)) * np.exp(-np.arange(int(SR * .03)) / (SR * .008)))[:len(x)], 6000)
            for _ in range(2)]
    side = [sd / (np.max(np.abs(sd)) + 1e-9) * wide for sd in side]
    out = np.stack([x + side[0], x + side[1]], 1); return out / max(1, np.max(np.abs(out)) / .89)

# ---------------------------------------------------------------- classic set (v2, upgraded where weak)
def smack(d=.09, lo=700, hi=3500, k=4, dec=.022):
    """Mid 'smack' (skin/leather slap 0.7-3.5 kHz): what makes a hit audible on phones and laptops."""
    return dist(bpf(pink(d), lo, hi) * env(N(d), .0004, dec), k)
def punch():
    body = thump(.25, 170, 50, .05, 0) * .35
    snap = hpf(pink(.06), 2000) * env(N(.06), .001, .015) * .6
    return dist(mix(body, smack() * 1.8, snap), 2.5)
def heavy_impact():
    boom = thump(1.0, 120, 30, .35, 0)
    crack = bpf(pink(.4), 400, 5000) * env(N(.4), .001, .06)
    return verb(dist(mix(boom * 1.2, crack * .8, at(rock_debris() * .3, .02)), 4), .8, .2)
def whoosh():
    """Air pass-by: pink noise through a RESONANT band sweeping up then down + jet flange + amplitude bell."""
    d = .5; x = pink(d)
    y = sweep(x, lambda tt: 700 + 2400 * np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 2, 3.)
    return flange(y * bell(len(y), .55, 1.6), .0004, .003) * 2.2
def slash():
    d = .3; sh = sweep(hpf(pink(d), 1200), lambda tt: 9000 - 6000 * np.clip(tt / d, 0, 1), 2.) * bell(N(d), .25, 1.2)
    ring = metal(.6, 3100, ratios=(1, 1.48, 2.3), decay=.18) * .25
    return mix(sh * 1.8, at(ring, .03))
def beam_charge():
    d = 1.4; x = t(d) / d; f = 120 + 780 * x ** 1.6
    tone = sum(osc(f * k, 'saw') / k for k in (1, 1.5, 2.01)) * .2
    tone = shape(tone, lambda fr, tt: reso(fr, 300 + 3000 * np.clip(tt / d, 0, 1) ** 2, 1.5) + .05)
    air = sweep(pink(d), lambda tt: 600 + 7000 * np.clip(tt / d, 0, 1) ** 2, 4) * x ** 2 * .8
    return mix(tone * adsr(N(d), .4, .9, .1), air)
def beam_fire():
    d = 1.2; core = lpf(saw(d, 70) + saw(d, 70.7) + saw(d, 105.3) * .5, 2500) * .4; roar = lpf(brown(d), 1500) * .9
    e = np.minimum(1, t(d) / .03) * np.minimum(1, (d - t(d)) / .4)
    return verb(dist(mix(core, roar, flange(bpf(pink(d), 1500, 6000), .001, .0002) * .3) * e, 3), .5, .2)
def explosion():
    d = 1.8
    body = shape(brown(d), lambda f, tt: 1 / np.sqrt(1 + (f / (150 + 1500 * np.exp(-np.maximum(tt, 0) * 3))) ** 4))
    body = body * env(N(d), .003, .6, 3)
    crack = bpf(pink(.3), 600, 6000) * env(N(.3), .0005, .05)
    return verb(dist(mix(body * 1.6, crack, thump(.8, 90, 28, .3, 0) * 1.2, at(rock_debris() * .4, .05)), 3), 1.1, .25)
def sparkle():
    out = np.zeros(1)
    for i, f in enumerate((2093, 2637, 3136, 4186)):
        out = mix(out, at(metal(.6, f, ratios=(1, 2.01, 3.9), decay=.2) * .4, i * .05))
    return verb(out, .5, .3, 6000)
def coin():
    a = metal(.1, 988, ratios=(1, 2.0, 3.0), decay=.15)
    b = metal(.4, 1319, ratios=(1, 2.0, 3.0), decay=.12)
    return mix(a * .5, at(b * .5, .07))
def egg_crack():
    return grains(.4, 18, lambda: bpf(noise(.03), 1500, 7000) * env(N(.03), .0005, .006) * rng.uniform(.4, 1))
def hatch_fanfare():
    out = np.zeros(1)
    for i, f in enumerate((523, 659, 784, 1047)):
        tone = (np.sin(2 * np.pi * f * t(.5)) + .3 * np.sin(4 * np.pi * f * t(.5))) * env(N(.5), .005, .25)
        out = mix(out, at(tone * .35, i * .09))
    return verb(mix(out, at(sparkle() * .6, .3)), .6, .3)
def ui_click(): return bpf(noise(.02), 2000, 6000) * env(N(.02), .0005, .004)
def ui_pop(): return sine_sweep(.09, 300, 900, .5) * env(N(.09), .002, .04) * .7
def level_up():
    out = np.zeros(1)
    for i, f in enumerate((392, 523, 659, 784, 1047)):
        out = mix(out, at(np.sign(np.sin(2 * np.pi * f * t(.18))) * .15 * env(N(.18), .002, .1), i * .07))
    return verb(lpf(out, 5000), .5, .25)
def portal():
    d = 1.6; x = t(d); f = 180 + 60 * np.sin(2 * np.pi * 2.5 * x)
    tone = mix(osc(f, 'saw') * .3, osc(f * 1.502, 'saw') * .2)
    tone = shape(tone, lambda fr, tt: reso(fr, 500 + 400 * np.sin(2 * np.pi * 1.3 * tt), 3) + .03)
    swirl = flange(sweep(pink(d), lambda tt: 800 + 600 * np.sin(2 * np.pi * 2 * tt), 4), rate=.7, d0=.001, d1=.006)
    return verb(mix(tone, swirl * .6) * bell(N(d), .4, 1), .9, .35)
def grab_thud():
    return mix(cloth_rustle() * .5, at(punch() * .8, .06))
def ground_slam():
    return mix(heavy_impact(), at(lpf(brown(1.2), 500) * env(N(1.2), .01, .45) * .7, .02))
def hit_light():
    click = hpf(noise(.012), 3000) * env(N(.012), .0003, .003)
    body = thump(.2, 240, 70, .04, 0) * .3
    tl = bpf(pink(.2), 600, 3000) * env(N(.2), .002, .04) * .5
    return dist(mix(click * .9, smack(.08, 900, 4000) * 1.2, body, tl), 3)
def hit_heavy():
    pre = whoosh()[N(.25):] * .5
    crack = bpf(pink(.25), 800, 7000) * env(N(.25), .0005, .03)
    body = thump(.5, 150, 38, .16, 0); sub = np.sin(2 * np.pi * 42 * t(1.0)) * env(N(1.0), .005, .4) * .8
    ring = metal(.6, 900, decay=.25) * .12
    hit = dist(mix(crack * 1.1, body * 1.2, sub, ring), 4)
    return mix(pre, at(verb(hit, .9, .18), .25))
def dash():
    d = .3; y = sweep(pink(d), lambda tt: 500 + 5000 * np.clip(tt / d, 0, 1) ** .6, 2.5)
    return flange(y * bell(N(d), .6, 1.4), .003, .0004) * 2.4
def sword_swing():
    """Blade cutting air: narrow resonant whistle (q 7) riding a pink whoosh, pitch follows blade speed."""
    d = .38; sp = lambda tt: np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 2
    whistle = sweep(pink(d), lambda tt: 900 + 2600 * sp(tt), 7)
    air = sweep(pink(d), lambda tt: 500 + 1800 * sp(tt), 2)
    return flange(mix(whistle * 1.6, air) * bell(N(d), .5, 1.8), .0003, .002) * 2
def sword_clash():
    clang = metal(1.2, 1250, decay=.7) * .6
    scrape = sweep(hpf(pink(.35), 2500), lambda tt: 7000 - 3000 * tt / .35, 3) * env(N(.35), .001, .1) * .6
    spark = hpf(noise(.05), 5000) * env(N(.05), .0003, .01)
    return verb(dist(mix(spark, clang, scrape, thump(.15, 400, 150, .03, 0) * .5), 1.5), .7, .2)
def armor_clank():
    out = np.zeros(1)
    for k in range(3):
        c = metal(.3, rng.uniform(450, 800), decay=.12) * rng.uniform(.5, 1)
        out = mix(out, at(mix(c, bpf(pink(.04), 1500, 6000) * env(N(.04), .0005, .01) * .5), k * rng.uniform(.04, .09)))
    return mix(out, lpf(thump(.15, 200, 80, .04, 0), 900) * .5)
def wind_burst():
    d = 1.1; y = sweep(pink(d), lambda tt: 300 + 2500 * np.exp(-np.maximum(tt, 0) * 3), 1.5)
    return verb(mix(flange(y * env(N(d), .015, .4, 3), .002, .0005) * 2, thump(.4, 90, 40, .15, 0) * .6), .6, .25)
def dark_riser():
    """2.4 s rise: detuned low saw pad opening through a resonant filter + air rising + reversed shimmer."""
    d = 2.4; x = t(d) / d; f = 46 * (1 + 1.5 * x ** 2)
    pad = sum(osc(f * k * (1 + dt), 'saw') / k for k in (1, 1.5, 2) for dt in (-.006, 0, .007)) / 6
    pad = shape(pad, lambda fr, tt: reso(fr, 120 + 1800 * np.clip(tt / d, 0, 1) ** 2.5, 2) + .02)
    air = sweep(pink(d), lambda tt: 700 + 7000 * np.clip(tt / d, 0, 1) ** 2.2, 4) * x ** 2.5 * .7
    air = air * (1 + .35 * np.sin(2 * np.pi * (2 + 6 * x) * t(d)))
    return verb(mix(pad * x ** 1.2 * .9, air), .9, .25)
def summon_boom():
    boom = thump(1.6, 90, 25, .7, 0) * 1.3
    crack = bpf(pink(.4), 300, 6000) * env(N(.4), .0005, .06)
    ch = choir(2.2, (55, 82.4, 110), 'o', 'a') * adsr(N(2.2), .08, .2, 1.8) * .7
    hit = verb(dist(mix(boom, crack, ch), 3), 1.4, .3)
    return mix(reverse_swell(crack * .6, .7), at(hit, .7))
def electric_crackle():
    """Arcing electricity: sparse sparks through a JUMPING resonance (never static fizz) + mains buzz + zap body."""
    d = .9
    sparks = grains(d, 70, lambda: hpf(rng.uniform(-1, 1, int(rng.integers(40, 600))), 1200) * rng.uniform(.3, 1))
    jump = rng.uniform(900, 4000, 40)
    sparks = shape(sparks, lambda f, tt: reso(f, jump[np.clip((tt * 40 / d).astype(int), 0, 39)], 2.5) + .08)
    buzz = shape(saw(d, 120) + saw(d, 180.5), lambda f, tt: reso(f, 700 + 500 * np.sin(2 * np.pi * 7 * tt), 2) + 0 * tt)
    buzz = buzz * (rng.uniform(0, 1, N(d)) > .5) * .35
    return dist(mix(sparks, buzz, thump(.2, 300, 120, .04, 0) * .4) * env(N(d), .002, .4, 2), 2)
def fire_burst():
    d = 1.0; roar = shape(brown(d), lambda f, tt: reso(f, 250 + 500 * np.exp(-np.maximum(tt, 0) * 2), .8)) * env(N(d), .02, .45, 3) * 1.6
    crackle = grains(d, 45, lambda: hpf(rng.uniform(-1, 1, 200), 2000) * env(200, .0002, .002) * rng.uniform(.2, .8))
    return mix(fire_whoosh() * .5, roar, crackle * env(N(d), .01, .5, 2))
def blood_splat():
    wet = bpf(pink(.18), 300, 2500) * env(N(.18), .001, .05)
    squish = sine_sweep(.12, 260, 90) * env(N(.12), .001, .04) * .6
    drops = grains(.4, 14, lambda: bpf(noise(.03), 800, 3000) * env(N(.03), .0005, .008) * .4)
    return mix(wet, squish, at(drops, .06))
def cape_flutter():
    """Heavy cloth flapping: amplitude-modulated (flaps) band of pink noise + low 'fwump' per flap."""
    d = .8; x = t(d); rate = 7 + 6 * x / d; ph = np.cumsum(rate) / SR
    flap = (.5 + .5 * np.sin(2 * np.pi * ph)) ** 3
    cloth = shape(pink(d), lambda f, tt: reso(f, 700, .9) + .05) * flap
    return mix(cloth * bell(N(d), .35, 1) * 1.8, lpf(pink(d), 250) * flap * .5 * bell(N(d), .35, 1))
def rock_debris():
    pebbles = grains(.9, 16, lambda: bpf(noise(.05), rng.uniform(300, 900), rng.uniform(2000, 5000))
                     * env(N(.05), .0005, .012) * rng.uniform(.3, 1), jitter=1.6)
    return mix(lpf(brown(.8), 300) * env(N(.8), .01, .3) * .6, pebbles)

def punch_anime():
    """Battlegrounds punch: snap + mid 'thwack' + sub thump + bone crunch, very short room."""
    snap = hpf(noise(.015), 3500) * env(N(.015), .0002, .003)
    thwack = smack(.12, 800, 3200, 4, .03) * 1.8
    body = thump(.35, 260, 48, .09) * .7
    crunch = bpf(noise(.06), 1800, 7000) * (rng.uniform(0, 1, N(.06)) > .55) * env(N(.06), .0005, .015) * .9
    return verb(dist(mix(snap * 1.2, thwack, body * 1.1, at(crunch, .004)), 2.5), .35, .12, 2500)
def kick_anime():
    sw = dash() * .5
    return mix(sw, at(punch_anime() * 1.1, .12), at(thump(.5, 120, 36, .16) * .7, .12))
def black_flash():
    """Black-Flash style: reverse suck-in, distorted electric crack, heavy sub drop, red-hot sizzle tail."""
    crack = mix(*[at(hpf(rng.uniform(-1, 1, L), 2000) * env(L, .0002, L / SR / 4), rng.uniform(0, .05))
                  for L in rng.integers(300, 3000, 12)])
    sub = thump(1.2, 140, 30, .3, click=0) * 1.4
    mid = dist(bpf(pink(.3), 200, 1500) * env(N(.3), .0005, .07), 6)
    sizzle = grains(1.2, 60, lambda: hpf(noise(.006), 2500) * env(N(.006), .0003, .002) * rng.uniform(.2, 1), jitter=1.5)
    sizzle = sweep(sizzle, lambda tt: 7000 - 4000 * np.clip(tt / 1.2, 0, 1), 1.5) * .5
    hit = verb(dist(mix(crack * 1.2, sub, mid, sizzle), 3), 1.1, .22, 3000)
    return mix(reverse_swell(mix(crack, mid) * .5, .45), at(hit, .45))
def block():
    knock = smack(.08, 400, 1800, 3, .02)
    return mix(knock * 2, lpf(thump(.25, 200, 70, .04), 900) * .3, bpf(pink(.12), 900, 3500) * env(N(.12), .002, .03) * .5)
def parry():
    ting = metal(1.4, 1900, decay=.9) * .7
    flash = hpf(noise(.03), 5000) * env(N(.03), .0002, .006)
    return verb(mix(flash, ting, punch_anime() * .4), .8, .25, 6000)
def body_fall():
    a = lpf(thump(.4, 110, 45, .1), 1200); b = bpf(pink(.25), 150, 1500) * env(N(.25), .003, .07)
    return mix(a, b * .7, at(lpf(thump(.3, 90, 40, .07), 900) * .6, .14), at(rock_debris() * .15, .05), at(cloth_rustle() * .3, .02))
def footstep():
    return mix(bpf(pink(.09), 300, 3500) * env(N(.09), .001, .02) * 1.3, grains(.08, 60, lambda: bpf(noise(.004), 1500, 5000) * .15),
               lpf(thump(.12, 120, 60, .03, 0), 800) * .3)
def land_heavy():
    return mix(lpf(thump(.8, 140, 30, .25), 1500) * 1.3, bpf(pink(.5), 80, 1200) * env(N(.5), .002, .12),
               at(rock_debris() * .35, .03))
def teleport():
    d = .35; zap = sweep(hpf(pink(d), 1500), lambda tt: 12000 - 10000 * np.clip(tt / d, 0, 1), 3) * env(N(d), .002, .08)
    blip = sine_sweep(.18, 2400, 300, .5) * env(N(.18), .001, .05) * .5
    return verb(mix(zap * 1.5, blip, at(thump(.2, 300, 80, .04) * .5, .01)), .5, .25, 6000)
def charge_up():
    d = 1.6; x = t(d) / d; f = 80 + 900 * x ** 2
    tone = sum(osc(f * k, 'saw') / k for k in (1, 2, 3.01)) * x ** 1.5 * .15
    tone = shape(tone, lambda fr, tt: reso(fr, 300 + 3500 * np.clip(tt / d, 0, 1) ** 2, 2) + .05)
    air = sweep(pink(d), lambda tt: 800 + 9000 * np.clip(tt / d, 0, 1) ** 2, 4) * x ** 2 * .9
    crackle = grains(d, 30, lambda: hpf(noise(.004), 4000) * .8, jitter=.5)
    return verb(mix(tone, air, crackle * x), .6, .2, 5000)

# ---------------------------------------------------------------- shadow / summon set (Solo Leveling, RELL bosses)
def shadow_gather():
    """1.8 s: dark ink crawling toward the caster: brown rumble + bubbling low grains + rising whisper."""
    d = 1.8; x = t(d) / d
    rumble = shape(brown(d), lambda f, tt: reso(f, 70 + 90 * np.clip(tt / d, 0, 1), 1.2)) * adsr(N(d), .5, 1, .3) * 1.4
    bubbles = grains(d, 22, lambda: sine_sweep(.06, rng.uniform(90, 220), rng.uniform(40, 80), .5) * env(N(.06), .003, .02) * rng.uniform(.3, .8), jitter=.7)
    whisper = formant(pink(d), 'u', 'a', 7) * x ** 2 * np.minimum(1, (1 - x) / .25) * .5
    ink = grains(d, 40, lambda: shape(pink(.05), lambda f, tt: reso(f, rng.uniform(500, 1400), 5) + 0 * tt) * env(N(.05), .004, .015) * rng.uniform(.2, .6), jitter=.8)
    return verb(mix(rumble, bubbles * .8, whisper * 1.8, ink * (.3 + x)), 1.0, .3, 2500)
def shadow_rise():
    """2.6 s: shadow pillar rising out of the ground: inky surge + choir swelling + tearing 'shhhrrr' + low groan."""
    d = 2.6; x = t(d) / d
    surge = shape(brown(d), lambda f, tt: reso(f, 60 + 260 * np.clip(tt / d, 0, 1) ** 1.5, 1)) * adsr(N(d), 1.2, .9, .5) * 1.4
    end = np.minimum(1, (1 - x) / .2)
    tear = sweep(pink(d), lambda tt: 300 + 2200 * np.clip(tt / d, 0, 1) ** 1.6, 3) * x ** 2 * end * (1 + .5 * np.sin(2 * np.pi * 13 * t(d))) * .7
    ch = choir(d, (41.2, 61.7, 82.4, 123.5), 'u', 'a') * x ** 1.8 * end * .9
    groan = shape(osc(38 + 8 * np.sin(2 * np.pi * .6 * t(d)), 'saw'), lambda f, tt: reso(f, 160, 2) + 0 * tt) * adsr(N(d), .8, .6, 1.) * .5
    return verb(mix(surge, tear, ch, groan), 1.4, .32, 2400)
def shadow_tendril():
    """0.6 s: a shadow tendril whips out: wet resonant sweep down + slap + squelch tail."""
    d = .6; whip = sweep(pink(d), lambda tt: 4000 * np.exp(-np.maximum(tt, 0) * 7) + 200, 5) * env(N(d), .01, .18) * 2
    slap = dist(bpf(pink(.08), 400, 2500) * env(N(.08), .0005, .02), 3)
    sq = shape(pink(.3), lambda f, tt: reso(f, 500 - 1000 * np.clip(tt, 0, .3), 6) + .02) * env(N(.3), .01, .1) * .6
    return verb(mix(whip, at(slap, .12), at(sq, .16), at(thump(.25, 160, 50, .06, 0) * .7, .12)), .7, .22, 3000)
def shadow_burst():
    """Shadow explosion (soldiers erupting): suck-in, ink boom, tearing cloth-like shreds, choir hit."""
    hit = mix(thump(1.4, 110, 26, .5, 0) * 1.4, dist(bpf(brown(.6), 80, 900) * env(N(.6), .002, .2), 4),
              grains(.9, 30, lambda: bpf(pink(.05), 600, 3500) * env(N(.05), .001, .015) * rng.uniform(.2, .7), jitter=1.8),
              choir(1.8, (55, 65.4, 82.4), 'a', 'o') * env(N(1.8), .01, .9, 2) * .9)
    return mix(reverse_swell(bpf(pink(.4), 300, 3000) * env(N(.4), .001, .1), .5), at(verb(hit, 1.3, .3, 2500), .5))
def arise():
    """The 'ARISE' downbeat: reverse suck-in 0.6 s -> massive sub drop + distorted mid slam + dark choir chord
    + metal shing + long hall. Anchor: the boom lands at t = 0.6 s (start the sound 0.6 s BEFORE the marker)."""
    pre = reverse_swell(mix(bpf(pink(.5), 200, 4000) * env(N(.5), .001, .15), metal(.5, 700, decay=.3) * .4), .6)
    sub = thump(2.2, 95, 24, .55, 0) * 1.4
    slam = dist(bpf(brown(.5), 60, 1200) * env(N(.5), .001, .14), 5) * 1.1
    ch = choir(3., (36.7, 55, 73.4, 110, 146.8), 'o', 'a') * adsr(N(3.), .03, .4, 2.4) * 1.6
    shing = metal(1.6, 2400, ratios=(1, 1.51, 2.92), decay=.8) * .18
    hit = verb(dist(mix(sub, slam, ch, at(shing, .02)), 2.2), 2.2, .35, 2200)
    return mix(pre, at(hit, .6))
def eye_shing():
    """Glowing eyes ignite: high bright metallic 'shing' with reverse lead-in + airy shimmer."""
    s = metal(1.4, 3200, ratios=(1, 1.47, 2.09, 2.83), decay=.7, beat=4)
    air = sweep(hpf(pink(.6), 3000), lambda tt: 9000 - 3000 * np.clip(tt / .6, 0, 1), 3) * env(N(.6), .002, .2) * .5
    return verb(mix(reverse_swell(s * .3, .25), at(mix(s * .7, air), .25)), 1.0, .3, 7000)
def knight_kneel():
    """Armoured knight drops to one knee: cloth swish, plate rattle, knee + fist hitting stone."""
    return mix(coat_swish() * .6, at(armor_clank(), .12), at(thump(.5, 130, 40, .14) * 1.2, .3),
               at(metal(.4, 520, decay=.15) * .35, .31), at(rock_debris() * .25, .32), at(armor_clank() * .5, .55))
def aura_loop():
    """3 s SEAMLESS loop (set Looped=true): dark energy hum + slow throb + sparse crackle. Ends == starts."""
    d = 3.; x = t(d)
    hum = mix(osc(np.full_like(x, 55), 'saw') * .5, osc(np.full_like(x, 55.4), 'saw') * .5, osc(np.full_like(x, 110.3), 'saw') * .25)
    hum = lpf(hum, 600) * (.7 + .3 * np.sin(2 * np.pi * x / d * 3))
    air = shape(pink(d), lambda f, tt: reso(f, 900 + 300 * np.sin(2 * np.pi * tt / d * 2), 3) + .02) * .5
    cr = grains(d, 12, lambda: hpf(noise(.01), 3000) * env(N(.01), .0003, .003) * rng.uniform(.1, .5))
    y = mix(hum, air, cr)[:N(d)]; k = N(.25)
    y[:k] = y[:k] * np.linspace(0, 1, k) + y[-k:] * np.linspace(1, 0, k); return y[:-k]
def ghost_whisper():
    """Breathy multi-voice whisper ('haaah'): formant-filtered noise with moving vowels, no words."""
    d = 1.8; out = np.zeros(N(d))
    for v0, v1, dl in (('u', 'a', 0), ('o', 'e', .25), ('a', 'i', .5)):
        w = formant(hpf(pink(d - dl), 300), v0, v1, 8) * adsr(N(d - dl), .3, .4, .6) * rng.uniform(.6, 1)
        out[N(dl):N(dl) + len(w)] += w[:N(d) - N(dl)]
    return verb(out, 1.2, .4, 5000)
def sword_unsheathe():
    """Blade drawn from scabbard: friction scrape rising + final ring."""
    d = .55; scrape = sweep(hpf(pink(d), 1500), lambda tt: 2500 + 5000 * np.clip(tt / d, 0, 1), 6) * adsr(N(d), .05, .4, .1) * 1.3
    return verb(mix(scrape, at(metal(1.2, 2100, ratios=(1, 2.32, 4.25), decay=.6) * .5, .45)), .7, .2, 7000)
def cloth_rustle():
    d = .35; x = pink(d) * (1 + .8 * np.sin(2 * np.pi * rng.uniform(15, 25) * t(d)))
    return shape(x, lambda f, tt: reso(f, 1400, .8) + 0 * tt) * bell(N(d), .4, 1.2) * 1.5
def coat_swish():
    """Big coat / cape swing (RELL style long coats): low heavy whoosh + cloth snap at the end."""
    d = .55; body = sweep(pink(d), lambda tt: 250 + 900 * np.sin(np.pi * np.clip(tt / d, 0, 1)), 1.4) * bell(N(d), .55, 1.3) * 2
    snap = dist(bpf(pink(.06), 500, 3000) * env(N(.06), .0005, .015), 3) * .6
    return mix(body, at(snap, .42))
def wave_crash():
    """Sea wave: rising surge, crash, foam hiss decay (RELL Seas coast/ship)."""
    d = 3.; x = t(d) / d
    surge = shape(brown(d), lambda f, tt: reso(f, 150 + 300 * np.clip(tt / 1.2, 0, 1), .8)) * adsr(N(d), 1.1, .1, 1.6)
    crash = shape(pink(d - 1.1), lambda f, tt: 1 / np.sqrt(1 + (f / (5000 * np.exp(-np.maximum(tt, 0) * 1.6) + 300)) ** 2)) * env(N(d - 1.1), .02, 1.1, 2.5) * 1.2
    foam = grains(d - 1.2, 120, lambda: bpf(noise(.01), 2500, 8000) * env(N(.01), .0005, .003) * rng.uniform(.05, .25), jitter=1.7)
    foam = foam * (1 + .6 * np.sin(2 * np.pi * .9 * t(d - 1.2)))
    return verb(mix(surge * 1.2, at(crash, 1.1), at(foam, 1.2)), .8, .2, 4000)
def water_splash():
    d = .9; body = dist(bpf(pink(.3), 200, 2500) * env(N(.3), .001, .08), 2)
    drops = grains(.8, 30, lambda: sine_sweep(.025, rng.uniform(900, 2200), rng.uniform(1800, 4000), .5) * env(N(.025), .001, .008) * rng.uniform(.1, .4), jitter=1.5)
    return mix(thump(.2, 180, 70, .04, 0) * .6, body * 1.2, at(drops, .04), at(lpf(pink(d), 3000) * env(N(d), .01, .3) * .4, .02))
def ship_creak():
    """Wooden hull creak: slow stick-slip friction (pulse train with gliding rate) through wood resonances."""
    d = 1.4; x = t(d); rate = 30 + 25 * np.sin(np.pi * x / d)
    pulses = (np.diff(np.floor(np.cumsum(rate) / SR), prepend=0) > 0).astype(float) * rng.uniform(.5, 1, N(d))
    res = shape(pulses, lambda f, tt: reso(f, 320, 6) + .6 * reso(f, 780, 8) + .3 * reso(f, 1650, 8) + 0 * tt)
    return verb(res * bell(N(d), .5, .8) * 4, .5, .2, 3000)
def cannon_fire():
    blast = dist(mix(thump(1.2, 110, 30, .3, 0) * 1.1, smack(.4, 250, 2500, 5, .08) * 1.8, bpf(pink(.3), 200, 4000) * env(N(.3), .0005, .06) * 1.2), 4)
    return verb(mix(blast, at(lpf(brown(2.), 700) * env(N(2.), .02, .9, 3) * .6, .02), at(rock_debris() * .2, .1)), 1.6, .3, 3000)
def lightning_strike():
    crack = dist(mix(*[at(hpf(rng.uniform(-1, 1, int(L)), 1500) * env(int(L), .0002, L / SR / 3), rng.uniform(0, .03))
                       for L in rng.integers(400, 4000, 14)]), 3)
    rumble = shape(brown(2.5), lambda f, tt: reso(f, 70 + 40 * np.sin(2 * np.pi * 3 * tt), 1)) * env(N(2.5), .05, 1.2, 2.5) * 1.3
    return verb(mix(crack * 1.3, thump(.6, 160, 35, .2, 0), at(rumble, .05)), 1.5, .3, 4000)
def fire_whoosh():
    d = .8; roar = shape(brown(d), lambda f, tt: reso(f, 200 + 700 * np.sin(np.pi * np.clip(tt / d, 0, 1)), .9)) * bell(N(d), .4, 1.3) * 2
    lick = flange(sweep(pink(d), lambda tt: 900 + 2500 * np.sin(np.pi * np.clip(tt / d, 0, 1)), 2), .002, .0005) * bell(N(d), .45, 2) * .6
    return mix(roar, lick, grains(d, 25, lambda: hpf(noise(.004), 2500) * rng.uniform(.1, .5)))
def magma_burst():
    return mix(fire_burst(), at(shape(brown(1.5), lambda f, tt: reso(f, 90, 1.5) + 0 * tt) * env(N(1.5), .02, .6, 2) * 1.2, .02),
               grains(1.2, 18, lambda: sine_sweep(.08, rng.uniform(60, 120), 40) * env(N(.08), .003, .03) * .6, jitter=1.3))
def ice_shatter():
    shards = grains(.8, 40, lambda: metal(.15, rng.uniform(2500, 6000), ratios=(1, 2.7, 5.1), decay=.05) * rng.uniform(.2, .7), jitter=1.8)
    return verb(mix(dist(bpf(pink(.1), 1000, 6000) * env(N(.1), .0005, .02), 3), thump(.3, 200, 60, .08, 0) * .7, shards), .9, .3, 8000)
def haki_pulse():
    """Conqueror-style pressure wave: deep sub swell + low choir + wind push + heartbeat thump."""
    d = 1.6; swell = thump(d, 70, 30, .8, 0) * 1.2
    ch = choir(d, (46.2, 69.3, 92.5), 'o', 'u') * env(N(d), .05, .8, 2) * .7
    push = sweep(pink(d), lambda tt: 200 + 1500 * np.exp(-np.maximum(tt, 0) * 2.5), 1.5) * env(N(d), .02, .5, 3) * 1.2
    return verb(mix(reverse_swell(push * .5, .35), at(mix(swell, ch, push, at(thump(.3, 100, 45, .08, 0) * .6, .45)), .35)), 1.3, .28, 2500)

ALL = {k: v for k, v in globals().items() if callable(v) and k in __doc__.split('names:')[1].split('Variations')[0].split()}
UI = {'ui_click', 'ui_pop', 'coin', 'level_up', 'sparkle'}
IMPACT = {'punch', 'heavy_impact', 'ground_slam', 'hit_light', 'hit_heavy', 'punch_anime', 'kick_anime', 'black_flash', 'block',
          'body_fall', 'land_heavy', 'summon_boom', 'explosion', 'arise', 'shadow_burst', 'cannon_fire', 'knight_kneel', 'haki_pulse'}

# ---------------------------------------------------------------- QA (you cannot hear: these numbers are your ears)
def analyze(x, name='', kind=None):
    """Return (stats, flags). x mono or (n,2). kind 'impact' requires low-end body."""
    m = x.mean(1) if x.ndim == 2 else x; n, hop = 2048, 512; flags = []
    if len(m) < n:
        m = np.pad(m, (0, n - len(m)))
    fr = np.lib.stride_tricks.sliding_window_view(m, n)[::hop] * np.hanning(n)
    S = np.abs(np.fft.rfft(fr, axis=1)) ** 2 + 1e-12; f = np.fft.rfftfreq(n, 1 / SR)
    tot = S.sum(1); level = 10 * np.log10(tot / tot.max() + 1e-12); loud = level > -30
    band = lambda lo, hi: S[:, (f >= lo) & (f < hi)].sum(1)
    E = S[loud].sum() if loud.any() else S.sum()
    share = lambda lo, hi: float(band(lo, hi)[loud].sum() / E) if loud.any() else 0.
    low = share(20, 250)
    f2 = np.maximum(f, 1.) ** 2   # A-weighting: how loud each band SOUNDS (a 40 Hz sub is felt, not heard on phones)
    A = (12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))) ** 2
    SA = S * A[None]; EA = SA[loud].sum() if loud.any() else SA.sum()
    shareA = lambda lo, hi: float(SA[:, (f >= lo) & (f < hi)][loud].sum() / EA) if loud.any() else 0.
    mid, high = shareA(300, 3000), shareA(8000, 22050)
    sel = (f > 200) & (f < 16000)
    flat = np.exp(np.mean(np.log(S[:, sel]), 1)) / np.mean(S[:, sel], 1)
    # NOISE_BLOCK: >= 0.3 s of noisy frames whose spectral SHAPE does not move (std of 24 band levels < 3 dB):
    # static hiss/rumble = the 'grey rectangle'. Good noise layers always move (sweep, flutter, decay).
    edges = np.geomspace(150, 16000, 25)
    B = np.stack([S[:, (f >= a) & (f < b)].mean(1) for a, b in zip(edges[:-1], edges[1:])], 1)
    Lb = 10 * np.log10(B); Lb -= Lb.mean(1, keepdims=True); W = 26; hit = np.zeros(len(S), bool)
    for i in range(0, len(S) - W):
        sg = slice(i, i + W)
        if (level[sg] > -30).all() and (flat[sg] > .15).all() and Lb[sg].std(0).mean() < 3.:
            hit[sg] = True
    if hit.any():
        flags.append(f'NOISE_BLOCK {hit.sum() * hop / SR:.2f}s from {np.argmax(hit) * hop / SR:.2f}s')
    env_ = np.sqrt(np.convolve(m ** 2, np.ones(64) / 64, 'same')) + 1e-9; pk = env_.max(); db = 20 * np.log10(env_ / pk)
    if db[-int(SR * .004):].max() > -35:
        flags.append('HARD_CUT end')
    d1 = db[::32]; drops = np.where((d1[:-3] > -20) & (d1[3:] < d1[:-3] - 30))[0]
    if len(drops):
        flags.append(f'HARD_CUT at {drops[0] * 32 / SR:.2f}s')
    La = 10 * np.log10(B / B.max())   # a single band falling 30 dB in ~25 ms = a layer cut dead (vertical edge)
    K = 12   # only a band SUSTAINED ~140 ms then dropping 30 dB in ~25 ms counts (fast natural decays are fine)
    cut = np.zeros((max(len(La) - 2, 0), La.shape[1]), bool)
    for i in range(K, len(La) - 2):
        w = La[i - K:i + 1]
        cut[i] = (w.min(0) > -30) & (w.max(0) - w.min(0) < 8) & (La[i + 2] < La[i] - 30)
    if cut.any() and not any(fl.startswith('HARD_CUT') for fl in flags):
        i = np.argwhere(cut)[0]; flags.append(f'HARD_CUT band {edges[i[1]]:.0f}Hz at {i[0] * hop / SR:.2f}s')
    if (kind == 'impact') and low < .12:
        flags.append(f'NO_BODY low {low:.0%}')
    if mid + shareA(3000, 8000) < .3:
        flags.append(f'PHONE_DEAD mid {mid:.0%}')
    if high > .3:
        flags.append(f'HARSH high {high:.0%}')
    if np.mean(np.abs(m) > .995) > .002:
        flags.append('CLIP')
    on = np.where(db > -40)[0]
    if len(on) and kind != 'scene':
        gap = np.diff(on).max(initial=0) / SR
        if gap > .35:
            flags.append(f'SILENT_GAP {gap:.2f}s')
    cen = float((f[None] * S).sum() / S.sum())
    stats = dict(dur=len(m) / SR, low=low, mid=mid, high=high, centroid=cen, flat=float(np.median(flat[loud])) if loud.any() else 0)
    return stats, flags
def qa_line(name, x, kind=None):
    s, fl = analyze(x, name, kind)
    return (f"{name:16s} {s['dur']:.2f}s low {s['low']:.0%} mid {s['mid']:.0%} high {s['high']:.0%} "
            f"centroid {s['centroid']:.0f}Hz  " + ('OK' if not fl else 'FLAGS: ' + ', '.join(fl))), fl

def write(x, path, as_wav, wide=.12):
    x = master(tail(x, 30), wide)
    fade = min(len(x), int(SR * .03)); x[-fade:] *= (np.linspace(1, 0, fade) ** 2)[:, None]
    wav = path + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    if as_wav:
        return wav, x
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libvorbis', '-q:a', '6', path + '.ogg'], check=True)
    os.remove(wav); return path + '.ogg', x

def load(path):
    """Decode any audio/video file to mono float at SR (ffmpeg)."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<i2').astype(float) / 32768

def report(items, out, secs=None):
    """Spectrogram strip per sound (log freq 40 Hz..16 kHz) + numbers + QA flags (red). Read the PNG."""
    from PIL import Image, ImageDraw
    W, H, rows = 720, 120, []
    for name, x, fl in items:
        m = x.mean(1) if x.ndim == 2 else x; n = 1024; hop = 256; m = np.pad(m, (0, max(0, n - len(m) + 1)))
        frames = max(1, (len(m) - n) // hop)
        S = np.abs(np.array([np.fft.rfft(m[i * hop:i * hop + n] * np.hanning(n)) for i in range(frames)])) + 1e-9
        db = np.clip((20 * np.log10(S / S.max()) + 70) / 70, 0, 1)
        fq = np.fft.rfftfreq(n, 1 / SR); ys = np.geomspace(40, 16000, H)[::-1]
        img = np.array([np.interp(ys, fq, col) for col in db]).T
        span = secs or max(1.5, len(m) / SR)
        cols = int(W * min(1, len(m) / SR / span)); img = np.array(Image.fromarray((img * 255).astype(np.uint8)).resize((max(cols, 1), H)))
        rgb = np.zeros((H, W, 3), np.uint8); v = img / 255.0
        rgb[:, :cols] = (np.stack([v ** .7, v ** 1.6, v ** 3], -1) * 255).astype(np.uint8)
        im = Image.fromarray(rgb); d = ImageDraw.Draw(im)
        for s in range(int(span) + 1):
            d.line([(int(W * s / span), H - 6), (int(W * s / span), H)], fill=(90, 160, 255))
        d.text((4, 3), f'{name}  {len(m) / SR:.2f}s', fill=(255, 255, 255))
        d.text((4, 16), 'OK' if not fl else ' / '.join(fl), fill=(120, 255, 120) if not fl else (255, 80, 80))
        rows.append(im)
    sh = Image.new('RGB', (W, (H + 4) * len(rows)), (20, 20, 24))
    for i, im in enumerate(rows):
        sh.paste(im, (0, i * (H + 4)))
    p = os.path.join(out, '_spectro.png') if os.path.isdir(out) else out; sh.save(p); return p

def scene(cfg_path, out_wav, mux=None):
    """Render a timed soundtrack from a cue list, same timing table as the animation/VFX markers:
    {"length": 10, "cues": [{"t": 0.4, "sound": "shadow_gather", "gain": -4, "pitch": 1.0, "seed": 2},
                            {"t": 3.1, "sound": "arise", "anchor": 0.6},       # anchor: hit point inside the sound
                            {"t": 5.0, "file": "assets/sfx/x.ogg", "gain": -6}],
     "ambience": "wave_crash"}   optional bed under everything (-18 dB, looped)
    anchor lets you put the IMPACT of a sound with a pre-swell exactly on the marker (arise 0.6, black_flash 0.45,
    summon_boom 0.7, shadow_burst 0.5, haki_pulse 0.35)."""
    global rng
    cfg = json.load(open(cfg_path)); L = N(cfg['length']); bus = np.zeros(L + SR * 4)
    if cfg.get('ambience'):
        a = ALL[cfg['ambience']](); a = a / (np.abs(a).max() + 1e-9) * 10 ** (-18 / 20)
        for s in range(0, L, len(a) - SR // 2):
            seg = a.copy(); seg[:SR // 2] *= np.linspace(0, 1, SR // 2); bus[s:s + len(seg)] += seg[:len(bus) - s]
    for c in cfg['cues']:
        if 'seed' in c:
            rng = np.random.default_rng(c['seed'])
        x = load(c['file']) if 'file' in c else master(ALL[c['sound']](), 0)[:, 0]
        p = c.get('pitch', 1.0)
        if p != 1.0:
            x = np.interp(np.arange(0, len(x) - 1, p), np.arange(len(x)), x)
        x = tail(x * 10 ** (c.get('gain', -6) / 20), 120 if c.get('sound') == 'aura_loop' else 30)
        s = int(SR * (c['t'] - c.get('anchor', 0) / p))
        if s < 0:
            x = x[-s:]; s = 0
        bus[s:s + len(x)] += x[:len(bus) - s]
    bus = bus[:L]; k = min(L, N(cfg.get('fade_out', .4))); bus[-k:] *= np.linspace(1, 0, k) ** 2
    bus = compress(bus / max(1, np.abs(bus).max()), .35, 3, .003, .15)
    bus = np.tanh(bus / np.abs(bus).max() * 1.1) * .89
    with wave.open(out_wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((bus * 32767).astype('<i2').tobytes())
    line, fl = qa_line(os.path.basename(out_wav), bus, 'scene'); print(line)
    print('sheet', report([('scene ' + os.path.basename(out_wav), bus, fl)], out_wav[:-4] + '_spectro.png', cfg['length']))
    if mux:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mux[0], '-i', out_wav, '-map', '0:v', '-map', '1:a',
                        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', mux[1]], check=True)
        print('muxed', mux[1])

if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--check':
        items = []
        for p in args[1:]:
            x = load(p); line, fl = qa_line(os.path.basename(p)[:16], x, 'scene' if len(x) > SR * 4 else None); print(line)
            items.append((os.path.basename(p), x, fl))
        print('sheet', report(items, os.path.splitext(args[1])[0] + '_qa.png', max(len(i[1]) for i in items) / SR))
        sys.exit(0)
    if args and args[0] == '--scene':
        mux = args[args.index('--mux') + 1:args.index('--mux') + 3] if '--mux' in args else None
        scene(args[1], args[2], mux); sys.exit(0)
    as_wav = '--wav' in args; sheet = '--sheet' in args
    args = [a for a in args if a not in ('--wav', '--sheet')]
    if '--seed' in args:
        i = args.index('--seed'); rng = np.random.default_rng(int(args[i + 1])); del args[i:i + 2]
    out = args[0] if args else 'sfx'; os.makedirs(out, exist_ok=True); done = []; nflag = 0
    for name in (args[1:] or ALL):
        p, x = write(ALL[name](), os.path.join(out, name), as_wav, 0 if name in UI else .12)
        line, fl = qa_line(name, x, 'impact' if name in IMPACT else None); nflag += bool(fl)
        print(line); done.append((name, x, fl))
    if sheet:
        print('sheet', report(done, out))
    print(f'{len(done)} sounds, {nflag} flagged' + ('' if not nflag else ' -> fix them (see docstring)'))
