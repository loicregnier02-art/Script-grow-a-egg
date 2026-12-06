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


def maxpool(x, k=1):
    out = x.copy()
    for d in range(1, k + 1):
        out[d:] = np.maximum(out[d:], x[:-d])
        out[:-d] = np.maximum(out[:-d], x[d:])
    return out


def fit_grid(track, lag, fr):
    """Best (period, phase) in frames for a regular beat grid.

    The period is refined to 1/50 frame (a 1-frame error drifts ~0.2 s over 15 s)
    and the phase is chosen so the grid sits on the KICKS (edits hit on the kick,
    not on the hi-hats between them)."""
    pooled = maxpool(track, 1)
    n = len(track)
    idx = np.arange(n)
    best = (-1, lag, 0.0)
    for period in np.arange(lag - 1.5, lag + 1.5, 0.02):
        ks = np.arange(0, n / period)
        for phase in np.arange(0, period, 0.25):
            pos = phase + ks * period
            pos = pos[pos < n - 1]
            sc = np.interp(pos, idx, pooled).mean()
            if sc > best[0]:
                best = (sc, period, phase)
    return best[1], best[2]


def find_drop(y, fr, beats, downbeats_candidates):
    """Drop = biggest rise of SUSTAINED energy (3 s medians), snapped to a beat."""
    hop = int(SR * 0.1)
    rms = np.sqrt(np.array([np.mean(y[i:i + hop] ** 2) for i in range(0, len(y) - hop, hop)]) + 1e-12)
    w = 30  # 3 s
    if len(rms) < 2 * w + 2:
        w = max(5, len(rms) // 3)
    if len(rms) < 2 * w + 2:
        return None
    loud = np.percentile(rms, 90)
    best, bi = 0.0, None
    for i in range(w, len(rms) - w // 2):
        before = np.median(rms[i - w:i])
        after_win = rms[i:i + w]
        after = np.percentile(after_win, 35)  # must stay loud, not one burst
        r = (after + 1e-4) / (before + 1e-4)
        if after > 0.55 * loud and r > best:
            best, bi = r, i
    if bi is None or best < 1.3:
        return None
    t = bi * 0.1
    # the rise starts within the 0.1 s slot: snap to the nearest beat at or after t-0.15
    cand = [b for b in beats if b >= t - 0.25]
    return float(min(cand, key=lambda b: abs(b - t))) if cand else t


def analyze(path, start=0.0, end=None):
    y = load_audio(path, start, end)
    dur = len(y) / SR
    mag = stft_mag(y)
    fr = SR / HOP
    env, low = onset_envelope(mag)
    track = low / (low.max() + 1e-9) + 0.5 * env
    bpm, lag = tempo(track, fr)
    period, phase = fit_grid(track, lag, fr)
    bpm = 60 * fr / period
    grid = np.arange(phase, len(env) - 1, period)
    # snap each grid beat to the transient within +-2 frames (+-23 ms)
    beats_f = []
    for g in grid:
        a, b = max(0, int(g) - 2), min(len(track), int(g) + 3)
        j = a + int(np.argmax(track[a:b]))
        beats_f.append(j if track[j] > 1.3 * track[int(round(g)) if int(round(g)) < len(track) else -1] else g)
    beats_f = np.array(beats_f, dtype=float)
    beats = beats_f / fr

    # strong hits: prominent onsets (kick+broadband), at least ~1/4 beat apart
    combo = 0.6 * env + 0.4 * low
    thr = np.percentile(combo, 97) * 0.55
    hit_f = peaks(combo, int(lag / 4), thr)
    hit_f = hit_f[hit_f > int(0.08 * fr)]  # ignore the click at 0
    hits = hit_f / fr

    drop = find_drop(y, fr, list(beats), None)

    # downbeats (bar starts): anchored on the drop when there is one, else the
    # phase (0..3) carrying the most kick energy
    bi = np.round(beats_f).astype(int).clip(0, len(low) - 1)
    if drop is not None and len(beats):
        j = int(np.argmin(np.abs(beats - drop)))
        ph = j % 4
    elif len(beats) >= 8:
        ph = int(np.argmax([low[bi[p::4]].mean() for p in range(4)]))
    else:
        ph = 0
    downbeats = beats[ph::4]
    rms = np.sqrt(np.convolve(y ** 2, np.ones(SR // 4) / (SR // 4), mode="same"))[::HOP]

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

    # per beat: ACCENT (how hard the beat itself hits) and BUSYNESS (density of transients
    # until the next beat: fast hi-hats, vocals, rolls). The edit shakes where the music is busy
    # and lets the picture breathe where it is sparse, like the reference edits.
    p95 = np.percentile(combo, 95) + 1e-9
    acc, busy = [], []
    for k, f in enumerate(beats_f):
        i = int(round(f))
        a, b = max(0, i - 1), min(len(combo), i + 2)
        acc.append(min(1.0, float(combo[a:b].max() / p95)))
        nxt = int(round(beats_f[k + 1])) if k + 1 < len(beats_f) else int(i + period)
        seg = env[i + 2:max(i + 3, nxt - 1)]
        busy.append(float(seg.mean()) if len(seg) else 0.0)
    busy = np.array(busy)
    if len(busy) and busy.max() > 0:
        busy = np.clip(busy / (np.percentile(busy, 90) + 1e-9), 0, 1)
    r = lambda arr: [round(float(v) + start, 3) for v in arr]  # noqa: E731
    return {"file": path, "duration": round(dur + start, 3), "bpm": round(float(bpm), 1),
            "beat_period": round(60 / bpm, 4), "beats": r(beats), "downbeats": r(downbeats),
            "hits": r(hits), "drop": None if drop is None else round(drop + start, 3), "sections": sections,
            "beat_accent": [round(v, 2) for v in acc], "beat_busy": [round(float(v), 2) for v in busy]}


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
