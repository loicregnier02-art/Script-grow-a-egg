#!/usr/bin/env python3
"""Measure the CAMERA MOTION of an edit, frame by frame: zoom, rotation, position.

  python3 motion_curves.py edit.mp4 [--from 5 --to 9] [--csv out.csv] [--plot out.png]
                                    [--beats beats.json] [--summary]

For each pair of consecutive frames it estimates the global similarity transform
(scale, rotation, translation) with OpenCV ECC on a small grey copy, then integrates
it inside each shot (reset on cuts). Output = the actual curves a reference edit uses:
how big a zoom punch is, how many frames it lasts, how far / how often a shake jolts,
how much rotation, which easing. Use it to compare a reference with your edit:
  python3 motion_curves.py ref.mp4 --summary ; python3 motion_curves.py mine.mp4 --summary
Values are in % of the frame (translation) so 1:1, 4:5 and 9:16 edits compare.
"""
import argparse
import json
import math
import subprocess
import sys

import numpy as np

try:
    import cv2
except ImportError:
    sys.exit("pip install opencv-python-headless")


def read_frames(path, t0, t1, w=192):
    vf = f"scale={w}:-2"
    cmd = ["ffmpeg", "-v", "error"]
    if t0:
        cmd += ["-ss", str(t0)]
    cmd += ["-i", path]
    if t1:
        cmd += ["-t", str(t1 - (t0 or 0))]
    cmd += ["-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,r_frame_rate", "-of", "json", path],
                           capture_output=True, text=True).stdout
    st = json.loads(probe)["streams"][0]
    h = int(round(st["height"] * w / st["width"] / 2) * 2)
    num, den = st["r_frame_rate"].split("/")
    fps = float(num) / float(den)
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (w * h)
    return np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w), fps


def pair_transform(a, b):
    """Similarity a -> b: (scale, rot_deg, tx, ty) in pixels of the small frame, + confidence."""
    A = cv2.GaussianBlur(a.astype(np.float32) / 255, (0, 0), 1.0)
    B = cv2.GaussianBlur(b.astype(np.float32) / 255, (0, 0), 1.0)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        cc, warp = cv2.findTransformECC(A, B, warp, cv2.MOTION_AFFINE,
                                        (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4), None, 3)
    except cv2.error:
        return None
    m = warp[:, :2]
    s = math.sqrt(abs(np.linalg.det(m)))
    rot = math.degrees(math.atan2(m[1, 0] - m[0, 1], m[0, 0] + m[1, 1]))
    h, w = a.shape
    # translation of the frame centre
    c = np.array([w / 2, h / 2])
    tc = m @ c + warp[:, 2] - c
    return s, rot, float(tc[0]), float(tc[1]), float(cc)


def analyze(path, t0=None, t1=None):
    fr, fps = read_frames(path, t0, t1)
    n, h, w = fr.shape
    rows = []
    zoom, rot, x, y = 1.0, 0.0, 0.0, 0.0
    for i in range(1, n):
        a, b = fr[i - 1], fr[i]
        diff = np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()
        hist = cv2.compareHist(cv2.calcHist([a], [0], None, [32], [0, 256]),
                               cv2.calcHist([b], [0], None, [32], [0, 256]), cv2.HISTCMP_BHATTACHARYYA)
        sharp = cv2.Laplacian(b, cv2.CV_32F).var()
        r = pair_transform(a, b)
        cut = hist > 0.35 or r is None or r[4] < 0.55
        if cut:
            zoom, rot, x, y = 1.0, 0.0, 0.0, 0.0
            ds = dr = dx = dy = 0.0
        else:
            s, dr, tx, ty, _ = r
            ds = s - 1
            dx, dy = tx / w * 100, ty / w * 100
            zoom *= s
            rot += dr
            x += dx
            y += dy
        t = (t0 or 0) + i / fps
        rows.append({"t": round(t, 3), "frame": i, "cut": bool(cut), "dzoom%": round(ds * 100, 2),
                     "drot": round(dr, 2), "dx%": round(dx, 2), "dy%": round(dy, 2),
                     "zoom": round(zoom, 3), "rot": round(rot, 2), "x%": round(x, 2), "y%": round(y, 2),
                     "sharp": round(float(sharp), 1), "diff": round(float(diff), 1)})
    return rows, fps


def summary(rows, fps, beats=None):
    jolt = [r for r in rows if not r["cut"] and math.hypot(r["dx%"], r["dy%"]) > 2.0]
    zin = [r for r in rows if not r["cut"] and r["dzoom%"] > 1.5]
    zout = [r for r in rows if not r["cut"] and r["dzoom%"] < -1.5]
    rotj = [r for r in rows if not r["cut"] and abs(r["drot"]) > 1.0]
    calm = [r for r in rows if not r["cut"] and math.hypot(r["dx%"], r["dy%"]) < 0.3 and abs(r["dzoom%"]) < 0.3]
    sharp = np.array([r["sharp"] for r in rows])
    out = []
    out.append(f"images analysées : {len(rows)} ({len(rows) / fps:.1f} s), coupes : {sum(r['cut'] for r in rows)}")
    out.append(f"images 'calmes' (quasi immobiles) : {100 * len(calm) / max(1, len(rows)):.0f} %")
    if jolt:
        mags = [math.hypot(r["dx%"], r["dy%"]) for r in jolt]
        out.append(f"à-coups de position (>2 % de largeur / image) : {len(jolt)} images, "
                   f"médiane {np.median(mags):.1f} %, max {max(mags):.1f} % de la largeur par image")
    if rotj:
        out.append(f"à-coups de rotation (>1° / image) : {len(rotj)} images, médiane "
                   f"{np.median([abs(r['drot']) for r in rotj]):.1f}°, max {max(abs(r['drot']) for r in rotj):.1f}°")
    if zin:
        out.append(f"zoom avant rapide (>1.5 % / image) : {len(zin)} images, médiane "
                   f"{np.median([r['dzoom%'] for r in zin]):.1f} %/image, max {max(r['dzoom%'] for r in zin):.1f}")
    if zout:
        out.append(f"zoom arrière rapide : {len(zout)} images, médiane "
                   f"{np.median([-r['dzoom%'] for r in zout]):.1f} %/image")
    # events: runs of moving frames
    ev, cur = [], []
    for r in rows:
        moving = not r["cut"] and (math.hypot(r["dx%"], r["dy%"]) > 1.0 or abs(r["dzoom%"]) > 1.0
                                   or abs(r["drot"]) > 0.6)
        if moving:
            cur.append(r)
        elif cur:
            ev.append(cur)
            cur = []
    if cur:
        ev.append(cur)
    if ev:
        lens = [len(e) for e in ev]
        out.append(f"mouvements rapides : {len(ev)} événements, durée médiane {np.median(lens):.0f} images "
                   f"(min {min(lens)}, max {max(lens)})")
        if beats:
            offs = [min((e[0]["t"] - 1 / fps) - b for b in beats if abs((e[0]["t"] - 1 / fps) - b) < 0.3)
                    if any(abs((e[0]["t"] - 1 / fps) - b) < 0.3 for b in beats) else None for e in ev]
            on = [o for o in offs if o is not None]
            out.append(f"  dont {len(on)} démarrent à ±0.3 s d'un temps")
    out.append(f"netteté (Laplacien) médiane {np.median(sharp):.0f}, 10e centile {np.percentile(sharp, 10):.0f}")
    return "\n".join(out), ev


def plot(rows, out, beats=None, title=""):
    from PIL import Image, ImageDraw
    W, H = 1400, 620
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    t0, t1 = rows[0]["t"], rows[-1]["t"]
    X = lambda t: 50 + (t - t0) / max(1e-6, t1 - t0) * (W - 70)  # noqa: E731
    panels = [("dx%", "dy%", "position (% largeur / image)", 6), ("dzoom%", None, "zoom (% / image)", 6),
              ("drot", None, "rotation (° / image)", 5)]
    ph = (H - 40) // 3
    for k, (a, b, lab, rng) in enumerate(panels):
        y0 = 30 + k * ph
        mid = y0 + ph // 2
        d.line([(50, mid), (W - 20, mid)], fill=(200, 200, 200))
        d.text((55, y0 + 2), lab, fill="black")
        Y = lambda v: mid - max(-1, min(1, v / rng)) * (ph // 2 - 6)  # noqa: E731
        for key, col in ((a, (220, 40, 40)), (b, (40, 90, 220))):
            if not key:
                continue
            pts = [(X(r["t"]), Y(r[key])) for r in rows]
            d.line(pts, fill=col, width=2)
        for r in rows:
            if r["cut"]:
                d.line([(X(r["t"]), y0), (X(r["t"]), y0 + ph)], fill=(0, 160, 0))
        for bt in beats or []:
            if t0 <= bt <= t1:
                d.line([(X(bt), y0), (X(bt), y0 + 6)], fill=(0, 0, 0), width=2)
    d.text((50, 8), f"{title}   rouge=x  bleu=y  vert=coupe  tirets noirs=temps", fill="black")
    im.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--from", dest="t0", type=float)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--csv")
    ap.add_argument("--plot")
    ap.add_argument("--beats", help="beats.json from beatmap.py (to mark the beats)")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    rows, fps = analyze(a.video, a.t0, a.t1)
    beats = json.load(open(a.beats))["beats"] if a.beats else None
    if a.csv:
        import csv
        with open(a.csv, "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0]))
            wr.writeheader()
            wr.writerows(rows)
    if a.plot:
        plot(rows, a.plot, beats, a.video.split("/")[-1])
    txt, _ = summary(rows, fps, beats)
    print(txt)
    if not a.summary and not a.csv:
        for r in rows:
            if r["cut"] or abs(r["dzoom%"]) > 1 or abs(r["drot"]) > 0.6 or math.hypot(r["dx%"], r["dy%"]) > 1:
                print(f"{r['t']:6.2f}s {'CUT ' if r['cut'] else '    '}zoom {r['dzoom%']:+5.1f}%  rot {r['drot']:+5.1f}°  "
                      f"dx {r['dx%']:+5.1f}% dy {r['dy%']:+5.1f}%  net {r['sharp']:.0f}")


if __name__ == "__main__":
    main()
