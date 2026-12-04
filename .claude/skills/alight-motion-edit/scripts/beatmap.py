#!/usr/bin/env python3
"""Beat map of a song (or of a video's soundtrack) for editing on the beat.

  python3 beatmap.py song.mp3 [--fps 30] [--start 0] [--end 30] [--json out.json] [--md out.md]

Finds: tempo (BPM), every beat, the strong hits (kicks / snares / accents to put
zooms & shakes on), the DROP (biggest energy jump) and quiet moments.
Needs ffmpeg + numpy only.

Output JSON (use it directly in a plan):
  {"bpm":..., "beats":[s...], "downbeats":[s...], "hits":[s...], "drop":s, "duration":s,
   "sections":[{"start":s,"end":s,"energy":0-1}]}
"""
import argparse
import json
import subprocess
import sys

import numpy as np

SR = 22050
HOP = 256


def load_audio(path, start=0.0, end=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)]
    if end:
        cmd += ["-t", str(end - start)]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    y = np.frombuffer(raw, dtype=np.float32)
    if y.size == 0:
        sys.exit("pas d'audio trouvé dans " + path)
    return y


def stft_mag(y, n_fft=1024):
    pad = np.pad(y, (n_fft // 2, n_fft // 2))
    n = 1 + (len(pad) - n_fft) // HOP
    idx = np.arange(n_fft)[None, :] + HOP * np.arange(n)[:, None]
    frames = pad[idx] * np.hanning(n_fft)[None, :]
    return np.abs(np.fft.rfft(frames, axis=1))


def onset_envelope(mag):
    lm = np.log1p(100 * mag)
    flux = np.maximum(0, np.diff(lm, axis=0)).sum(axis=1)
    freqs = np.fft.rfftfreq((mag.shape[1] - 1) * 2, 1 / SR)
    low = np.maximum(0, np.diff(lm[:, freqs < 150], axis=0)).sum(axis=1)  # kicks / 808
    flux = np.concatenate([[0], flux])
    low = np.concatenate([[0], low])
    # remove slow trend
    k = 16
    trend = np.convolve(flux, np.ones(k) / k, mode="same")
    env = np.maximum(0, flux - trend)
    return env / (env.max() + 1e-9), low / (low.max() + 1e-9)


def tempo(env, fr):
    ac = np.correlate(env - env.mean(), env - env.mean(), mode="full")[len(env) - 1:]
    lags = np.arange(len(ac)) / fr
    bpms = 60 / np.maximum(lags, 1e-9)
    ok = (bpms >= 70) & (bpms <= 180)
    # gentle preference for 90-140 BPM (most edit songs)
    w = np.exp(-0.5 * (np.log2(np.where(ok, bpms, 1) / 120) / 0.8) ** 2)
    score = np.where(ok, ac * w, -np.inf)
    lag = int(np.argmax(score))
    return 60 * fr / lag, lag


def track_beats(env, period, tightness=100.0):
    """Dynamic-programming beat tracker (Ellis 2007)."""
    n = len(env)
    score = env.copy()
    back = -np.ones(n, dtype=int)
    lo, hi = int(round(period * 0.5)), int(round(period * 2))
    for i in range(n):
        a, b = i - hi, i - lo
        if b <= 0:
            continue
        js = np.arange(max(0, a), b)
        pen = -tightness * (np.log((i - js) / period)) ** 2
        cand = score[js] + pen
        j = int(np.argmax(cand))
        score[i] = env[i] + cand[j]
        back[i] = js[j]
    # start from the best score in the last period
    i = int(np.argmax(score[max(0, n - int(period)):])) + max(0, n - int(period))
    beats = []
    while i >= 0:
        beats.append(i)
        i = back[i]
    return np.array(beats[::-1])


def peaks(x, min_dist, thr):
    out = []
    for i in range(1, len(x) - 1):
        if x[i] >= thr and x[i] >= x[i - 1] and x[i] > x[i + 1]:
            if out and i - out[-1] < min_dist:
                if x[i] > x[out[-1]]:
                    out[-1] = i
                continue
            out.append(i)
    return np.array(out, dtype=int)


def analyze(path, start=0.0, end=None):
    y = load_audio(path, start, end)
    dur = len(y) / SR
    mag = stft_mag(y)
    fr = SR / HOP
    env, low = onset_envelope(mag)
    bpm, lag = tempo(env, fr)
    beats_f = track_beats(env, lag)
    # phase fix: if the kicks (low band) sit between the tracked beats, the
    # tracker locked on the snare/hats -> shift by half a beat (edits hit on the kick)
    half = int(round(lag / 2))
    shifted = beats_f + half
    shifted = shifted[shifted < len(env)]
    if len(shifted) > 4 and low[shifted].mean() > 1.3 * low[beats_f].mean():
        beats_f = np.concatenate([[beats_f[0] - half] if beats_f[0] - half >= 0 else [], shifted]).astype(int)
    beats = beats_f / fr

    # downbeats: phase (0..3) whose beats carry the most low-end energy
    if len(beats_f) >= 8:
        strength = [low[beats_f[p::4]].mean() for p in range(4)]
        ph = int(np.argmax(strength))
        downbeats = beats[ph::4]
    else:
        downbeats = beats[::4]

    # strong hits: prominent onsets (kick+broadband), at least ~1/4 beat apart
    combo = 0.6 * env + 0.4 * low
    thr = np.percentile(combo, 97) * 0.55
    hit_f = peaks(combo, int(lag / 4), thr)
    hit_f = hit_f[hit_f > int(0.08 * fr)]  # ignore the click at 0
    hits = hit_f / fr

    # energy curve (RMS per 0.25s) -> drop = largest rise between 1.5s windows
    rms = np.sqrt(np.convolve(y ** 2, np.ones(SR // 4) / (SR // 4), mode="same"))[::HOP]
    w = int(1.5 * fr)
    drop = None
    if len(rms) > 2 * w:
        before = np.convolve(rms, np.ones(w) / w, mode="full")[:len(rms)]
        after = np.convolve(rms[::-1], np.ones(w) / w, mode="full")[:len(rms)][::-1]
        ratio = (after + 1e-4) / (before + 1e-4)
        ratio[: w] = 0
        ratio[-w:] = 0
        i = int(np.argmax(ratio))
        if ratio[i] > 1.35:
            # snap to nearest beat
            j = int(np.argmin(np.abs(beats - i / fr))) if len(beats) else None
            drop = float(beats[j]) if j is not None else i / fr

    # sections of 2 bars with normalized energy
    sections = []
    bar = 8 * 60 / bpm
    t = 0.0
    emax = rms.max() + 1e-9
    while t < dur - 0.5:
        a, b = int(t * fr), int(min(dur, t + bar) * fr)
        sections.append({"start": round(t + start, 3), "end": round(min(dur, t + bar) + start, 3),
                         "energy": round(float(rms[a:b].mean() / emax), 2)})
        t += bar

    r = lambda arr: [round(float(v) + start, 3) for v in arr]  # noqa: E731
    return {"file": path, "duration": round(dur + start, 3), "bpm": round(float(bpm), 1),
            "beat_period": round(60 / bpm, 4), "beats": r(beats), "downbeats": r(downbeats),
            "hits": r(hits), "drop": None if drop is None else round(drop + start, 3), "sections": sections}


def to_markdown(r, fps):
    def tc(t):
        f = round(t * fps)
        return f"{int(t // 60)}:{t % 60:05.2f} (img {f})"
    hits = set(round(h, 2) for h in r["hits"])
    downs = set(round(d, 2) for d in r["downbeats"])
    L = [f"# Beat map — {r['file']}", "",
         f"- BPM ≈ **{r['bpm']}** (1 temps = {r['beat_period']:.3f} s = {r['beat_period'] * fps:.1f} images à {fps} i/s)",
         f"- Drop : **{tc(r['drop']) if r['drop'] is not None else 'pas de drop net'}**",
         f"- {len(r['beats'])} temps, {len(r['hits'])} impacts forts", "",
         "| # | Temps | Type |", "|---|---|---|"]
    for i, b in enumerate(r["beats"]):
        typ = []
        if round(b, 2) in downs:
            typ.append("1er temps (mesure)")
        if any(abs(b - h) < 0.06 for h in r["hits"]):
            typ.append("**IMPACT**")
        if r["drop"] is not None and abs(b - r["drop"]) < 0.01:
            typ.append("**DROP**")
        L.append(f"| b{i} | {tc(b)} | {', '.join(typ)} |")
    off = [h for h in r["hits"] if not any(abs(h - b) < 0.06 for b in r["beats"])]
    if off:
        L += ["", "Impacts hors temps (contretemps, accents) : " + ", ".join(tc(h) for h in off)]
    L += ["", "Énergie par 2 mesures : " + " | ".join(f"{s['start']:.1f}s:{s['energy']:.2f}" for s in r["sections"])]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float)
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    r = analyze(a.audio, a.start, a.end)
    if a.json:
        json.dump(r, open(a.json, "w"), indent=1)
    md = to_markdown(r, a.fps)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(md)
    print(f"BPM {r['bpm']} | drop {r['drop']} | {len(r['beats'])} beats | {len(r['hits'])} hits | durée {r['duration']}s")
    print("beats:", " ".join(f"{b:.2f}" for b in r["beats"][:48]), "..." if len(r["beats"]) > 48 else "")
    print("hits :", " ".join(f"{h:.2f}" for h in r["hits"][:48]))


if __name__ == "__main__":
    main()
