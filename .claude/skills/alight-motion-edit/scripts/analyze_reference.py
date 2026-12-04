#!/usr/bin/env python3
"""Reverse-engineer a reference edit (TikTok / Reels video).

  python3 analyze_reference.py ref.mp4 --out DIR [--sheet-fps 4] [--zoom 4.5-8.0]

Writes to DIR:
  sheet_XX.png       contact sheets (numbered frames with timestamps) to LOOK at
  zoom_A-B.png       10 fps sheet of a time range (--zoom, repeatable) for transitions
  events.json        per-frame metrics + detected events
  report.md          timeline: cuts, flashes, blur hits, shakes, zoom moves, black/white
                     frames, aligned with the music beats (beatmap.py)
Needs ffmpeg + numpy (Pillow optional for frame labels).
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    st = d["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return st["width"], st["height"], float(num) / float(den), float(d["format"]["duration"])


def gray_frames(path, w=96):
    W, H, fps, dur = probe(path)
    h = int(round(H * w / W / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32) / 255
    return arr, fps, dur, (W, H)


def metrics(fr):
    n = len(fr)
    luma = fr.mean(axis=(1, 2))
    # sharpness: variance of laplacian
    lap = (fr[:, 1:-1, 1:-1] * 4 - fr[:, :-2, 1:-1] - fr[:, 2:, 1:-1] - fr[:, 1:-1, :-2] - fr[:, 1:-1, 2:])
    sharp = lap.var(axis=(1, 2))
    # directional blur hint: ratio of horizontal vs vertical gradient energy
    gx = np.abs(np.diff(fr, axis=2)).mean(axis=(1, 2))
    gy = np.abs(np.diff(fr, axis=1)).mean(axis=(1, 2))
    diff = np.zeros(n)
    diff[1:] = np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))
    # histogram distance (cuts)
    hist = np.stack([np.histogram(f, bins=16, range=(0, 1))[0] for f in fr]).astype(np.float32)
    hist /= hist.sum(axis=1, keepdims=True)
    hd = np.zeros(n)
    hd[1:] = 0.5 * np.abs(hist[1:] - hist[:-1]).sum(axis=1)
    # global motion (shift) between frames by phase correlation -> shakes / slides
    shift = np.zeros((n, 2))
    win = np.outer(np.hanning(fr.shape[1]), np.hanning(fr.shape[2]))
    F_prev = None
    for i in range(n):
        F = np.fft.fft2(fr[i] * win)
        if F_prev is not None:
            R = F * np.conj(F_prev)
            R /= np.abs(R) + 1e-9
            c = np.abs(np.fft.ifft2(R))
            y, x = np.unravel_index(np.argmax(c), c.shape)
            if y > fr.shape[1] // 2:
                y -= fr.shape[1]
            if x > fr.shape[2] // 2:
                x -= fr.shape[2]
            shift[i] = (x, y)
        F_prev = F
    # scale change hint: correlation of center crop vs slightly zoomed previous
    return dict(luma=luma, sharp=sharp, gx=gx, gy=gy, diff=diff, hist=hd, shift=shift)


def rolling_median(x, k=15):
    pad = np.pad(x, (k // 2, k // 2), mode="edge")
    return np.array([np.median(pad[i:i + k]) for i in range(len(x))])


def detect(m, fps):
    n = len(m["luma"])
    ev = []
    med_sharp = rolling_median(m["sharp"], 21)
    med_luma = rolling_median(m["luma"], 21)
    sh_mag = np.hypot(m["shift"][:, 0], m["shift"][:, 1])
    for i in range(n):
        t = i / fps
        if m["hist"][i] > 0.35 and m["diff"][i] > 0.06:
            ev.append((t, i, "CUT/transition", f"hist {m['hist'][i]:.2f}"))
        if m["luma"][i] > 0.85:
            ev.append((t, i, "frame blanche (flash)", f"luma {m['luma'][i]:.2f}"))
        elif m["luma"][i] - med_luma[i] > 0.15:
            ev.append((t, i, "flash / exposition", f"+{m['luma'][i] - med_luma[i]:.2f}"))
        if m["luma"][i] < 0.04:
            ev.append((t, i, "frame noire", ""))
        if m["sharp"][i] < 0.45 * med_sharp[i] and med_sharp[i] > 1e-4:
            d = "horizontal" if m["gx"][i] < 0.7 * m["gy"][i] else "vertical" if m["gy"][i] < 0.7 * m["gx"][i] else "radial/global"
            ev.append((t, i, "flou de mouvement", d))
    # shakes: several consecutive frames with alternating shifts
    sx = m["shift"][:, 0]
    sy = m["shift"][:, 1]
    i = 1
    while i < n - 2:
        if sh_mag[i] >= 1.5:
            j = i
            flips = 0
            while j + 1 < n and sh_mag[j + 1] >= 1.0 and m["hist"][j + 1] < 0.35:
                if np.sign(sx[j + 1]) != np.sign(sx[j]) or np.sign(sy[j + 1]) != np.sign(sy[j]):
                    flips += 1
                j += 1
            if j - i >= 2:
                kind = "SHAKE" if flips >= 2 else "glissement/pan (slide)"
                ev.append((i / fps, i, kind, f"{(j - i + 1) / fps:.2f}s, amplitude ~{sh_mag[i:j + 1].max():.1f}px@96"))
                i = j
        i += 1
    ev.sort()
    # merge consecutive same-type events
    merged = []
    for e in ev:
        if merged and merged[-1][2] == e[2] and e[1] - merged[-1][4] <= 2:
            merged[-1][4] = e[1]
            continue
        merged.append([e[0], e[1], e[2], e[3], e[1]])
    return [{"t": round(a, 3), "frame": b, "end_frame": f, "type": c, "info": d} for a, b, c, d, f in merged]


def sheets(path, out, fps_sheet, dur, cols=6, rows=6, width=200):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        Image = None
    tmp = os.path.join(out, "_frames")
    os.makedirs(tmp, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps={fps_sheet},scale={width}:-2",
                    os.path.join(tmp, "f_%05d.png")], check=True)
    files = sorted(os.listdir(tmp))
    made = []
    per = cols * rows
    for s in range(0, len(files), per):
        chunk = files[s:s + per]
        if Image is None:
            break
        ims = [Image.open(os.path.join(tmp, f)) for f in chunk]
        w, h = ims[0].size
        sheet = Image.new("RGB", (cols * w, rows * h), "black")
        d = ImageDraw.Draw(sheet)
        for k, im in enumerate(ims):
            x, y = (k % cols) * w, (k // cols) * h
            sheet.paste(im, (x, y))
            t = (s + k) / fps_sheet
            d.rectangle([x, y, x + 58, y + 14], fill="black")
            d.text((x + 2, y + 1), f"{t:5.2f}s", fill="yellow")
        p = os.path.join(out, f"sheet_{s // per:02d}.png")
        sheet.save(p)
        made.append(p)
    for f in files:
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    return made


def zoom_sheet(path, out, a, b, fps=10, width=180):
    p = os.path.join(out, f"zoom_{a:.2f}-{b:.2f}.png")
    n = int((b - a) * fps)
    cols = 6
    rows = max(1, (n + cols - 1) // cols)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", path, "-vf",
                    f"fps={fps},scale={width}:-2,drawtext=text='%{{pts\\:flt}}':x=3:y=3:fontcolor=yellow:fontsize=12:box=1:boxcolor=black,"
                    f"tile={cols}x{rows}", "-frames:v", "1", p], check=False,
                   capture_output=True)
    if not os.path.exists(p):  # drawtext may be missing: retry without labels
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", path, "-vf",
                        f"fps={fps},scale={width}:-2,tile={cols}x{rows}", "-frames:v", "1", p], check=False)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sheet-fps", type=float, default=4)
    ap.add_argument("--zoom", action="append", default=[], help="time range A-B (s) for a 10 fps sheet")
    ap.add_argument("--no-audio", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    fr, fps, dur, (W, H) = gray_frames(a.video)
    m = metrics(fr)
    events = detect(m, fps)

    beats = None
    if not a.no_audio:
        try:
            import beatmap
            beats = beatmap.analyze(a.video)
        except Exception as e:  # no audio track etc.
            print("beatmap: ", e)

    made = sheets(a.video, a.out, a.sheet_fps, dur)
    for z in a.zoom:
        s, e = (float(v) for v in z.split("-"))
        made.append(zoom_sheet(a.video, a.out, s, e))

    def near_beat(t):
        if not beats:
            return ""
        b = np.array(beats["beats"])
        h = np.array(beats["hits"]) if beats["hits"] else np.array([1e9])
        i = int(np.argmin(np.abs(b - t)))
        dt = t - b[i]
        tag = f"b{i}{dt:+.2f}s"
        if np.min(np.abs(h - t)) < 0.05:
            tag += " (impact)"
        return tag

    lines = [f"# Analyse de référence — {os.path.basename(a.video)}", "",
             f"- {W}×{H}, {fps:.0f} i/s, {dur:.2f} s"]
    if beats:
        lines.append(f"- Musique : BPM ≈ {beats['bpm']}, drop ≈ {beats['drop']} s, "
                     f"{len(beats['beats'])} temps")
    cuts = [e for e in events if e["type"].startswith("CUT")]
    if cuts and beats:
        bt = np.array(beats["beats"])
        on = sum(1 for e in cuts if np.min(np.abs(bt - e["t"])) < 0.07)
        lines.append(f"- {len(cuts)} coupes/transitions, dont {on} à moins de 70 ms d'un temps")
    if cuts:
        gaps = np.diff([0] + [e["t"] for e in cuts] + [dur])
        lines.append(f"- Durée moyenne d'un plan : {np.mean(gaps):.2f} s (min {np.min(gaps):.2f}, max {np.max(gaps):.2f})")
    lines += ["", "| Temps | Image | Événement | Détail | Sur le beat ? |", "|---|---|---|---|---|"]
    for e in events:
        span = f"{e['frame']}-{e['end_frame']}" if e["end_frame"] != e["frame"] else str(e["frame"])
        lines.append(f"| {e['t']:.2f}s | {span} | {e['type']} | {e['info']} | {near_beat(e['t'])} |")
    lines += ["", "Planches à regarder : " + ", ".join(os.path.basename(p) for p in made),
              "", "Rappel : ces détections sont des INDICES. Regarde les planches pour confirmer "
              "(zoom, rotation, glow, texte, halftone... ne se détectent pas automatiquement)."]
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    json.dump({"fps": fps, "duration": dur, "events": events, "beats": beats,
               "luma": [round(float(v), 3) for v in m["luma"]],
               "sharpness": [round(float(v), 5) for v in m["sharp"]],
               "shift": [[round(float(x), 1), round(float(y), 1)] for x, y in m["shift"]]},
              open(os.path.join(a.out, "events.json"), "w"))
    print("\n".join(lines[:8]))
    print(f"... {len(events)} événements -> {os.path.join(a.out, 'report.md')}")
    print("planches:", *made, sep="\n  ")


if __name__ == "__main__":
    main()
