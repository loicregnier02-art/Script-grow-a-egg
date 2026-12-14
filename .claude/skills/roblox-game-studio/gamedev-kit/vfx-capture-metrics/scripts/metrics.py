"""VFX capture metrics: numbers a critic can grade.

Compare a capture WITH the effect against a clean plate (same camera, same floor, no effect).
The pixels that changed are the effect. Reports coverage, body luma vs floor luma (the gap),
hue count, clipped white, dark backing, and for a frame sequence: flash frames, peak time, end time.

Usage:
  python metrics.py still  <plate.png> <shot.png> [--grey out.png]
  python metrics.py seq    <plate.png> <frames_dir> --fps 60 [--flash-luma 225 --flash-cover 0.08]
  python metrics.py selftest
Python: any Python 3 with numpy and Pillow.
"""
import sys, os, json, glob
import numpy as np
from PIL import Image

DIFF = 18  # a pixel belongs to the effect if any channel moved by more than this (0-255)


def load(p, size=None):
    im = Image.open(p).convert("RGB")
    if size and im.size != size:
        im = im.resize(size)
    return np.asarray(im).astype(np.float32)


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def still(plate, shot):
    mask = np.abs(shot - plate).max(axis=2) > DIFF
    n = int(mask.sum())
    out = {"coverage": round(n / mask.size, 4)}
    if n == 0:
        out["note"] = "no effect pixels"
        return out
    ls, lp = luma(shot)[mask], luma(plate)[mask]
    out["body_luma_median"] = round(float(np.median(ls)), 1)
    out["floor_luma_median"] = round(float(np.median(lp)), 1)
    out["luma_gap"] = round(abs(out["body_luma_median"] - out["floor_luma_median"]), 1)
    # signed: + = the effect is lighter than the floor, - = darker (a dark smudge can "pass" the unsigned gap)
    out["signed_gap"] = round(out["body_luma_median"] - out["floor_luma_median"], 1)
    hot = ls >= 240
    out["core_share"] = round(float(hot.mean()), 3)  # share of effect pixels that reach white (>= 240 luma)
    # no 'core gap': pixels already >= 240 on a ~175 floor can never fail it (critic finding). Gate on signed_gap and core_share.
    out["clipped_white_share"] = round(float((shot[mask].min(axis=1) >= 245).mean()), 3)
    out["dark_backing_share"] = round(float((ls < lp - 20).mean()), 3)
    px = shot[mask] / 255.0
    mx, mn = px.max(axis=1), px.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    col = sat > 0.2
    bins = np.bincount((h[col] // 30).astype(int) % 12, minlength=12) if col.any() else np.zeros(12)
    share = bins / max(col.sum(), 1)
    out["hues_over_5pct"] = int((share > 0.05).sum())
    out["dominant_hue_deg"] = int(np.argmax(bins) * 30 + 15) if col.any() else None
    out["saturated_share"] = round(float(col.mean()), 3)
    return out


def seq(plate_p, frames_dir, fps=60, flash_luma=225, flash_cover=0.08):
    frames = sorted(glob.glob(os.path.join(frames_dir, "*.png")) + glob.glob(os.path.join(frames_dir, "*.jpg")))
    if not frames:
        raise SystemExit("no frames in " + frames_dir)
    first = Image.open(frames[0]).size
    plate = load(plate_p, first)
    rows = []
    for i, f in enumerate(frames):
        s = still(plate, load(f, first))
        flash = s["coverage"] >= flash_cover and s.get("body_luma_median", 0) >= flash_luma
        rows.append({"i": i, "t": round(i / fps, 4), "cover": s["coverage"], "luma": s.get("body_luma_median"), "flash": flash})
    flashes, run = [], 0
    for r in rows:
        if r["flash"]:
            run += 1
        elif run:
            flashes.append(run); run = 0
    if run:
        flashes.append(run)
    peak = max(rows, key=lambda r: r["cover"])
    live = [r for r in rows if r["cover"] > 0.01]
    return {
        "frames": len(rows), "fps": fps,
        "flash_runs_frames": flashes,
        "flashes_per_second": round(len(flashes) / (len(rows) / fps), 2),
        "peak_frame": peak["i"], "peak_time_s": peak["t"], "peak_coverage": peak["cover"],
        "first_visible_s": live[0]["t"] if live else None,
        "last_visible_s": live[-1]["t"] if live else None,
        "rows": rows,
    }


def selftest():
    plate = np.full((100, 100, 3), 200, np.float32)
    shot = plate.copy()
    shot[40:60, 40:60] = (242, 207, 107)  # gold square on a light floor
    s = still(plate, shot)
    assert abs(s["coverage"] - 0.04) < 1e-6, s
    assert s["luma_gap"] < 15, s  # gold on a light floor: tiny gap, as measured in Studio
    assert s["core_share"] == 0, s
    assert s["hues_over_5pct"] == 1 and 30 <= s["dominant_hue_deg"] <= 60, s
    dark = plate * 0.1
    dark[40:60, 40:60] = (242, 207, 107)
    assert still(plate * 0.1, dark)["luma_gap"] > 150
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "selftest":
        selftest()
    elif a[0] == "still":
        plate, shot = load(a[1]), None
        shot = load(a[2], Image.open(a[1]).size)
        r = still(plate, shot)
        if "--grey" in a:
            Image.fromarray(luma(shot).clip(0, 255).astype(np.uint8)).save(a[a.index("--grey") + 1])
        print(json.dumps(r, indent=1))
    elif a[0] == "seq":
        def opt(k, d):
            return float(a[a.index(k) + 1]) if k in a else d
        r = seq(a[1], a[2], int(opt("--fps", 60)), opt("--flash-luma", 225), opt("--flash-cover", 0.08))
        rows = r.pop("rows")
        print(json.dumps(r, indent=1))
        print("t      cover  luma flash")
        for row in rows:
            print(f"{row['t']:6.3f} {row['cover']:.3f} {row['luma'] or 0:5.0f} {'X' if row['flash'] else ''}")
