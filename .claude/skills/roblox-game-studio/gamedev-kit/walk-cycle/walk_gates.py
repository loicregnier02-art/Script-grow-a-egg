"""Numeric gates for a looping walk/run cycle (walk-cycle skill). Pure Python, no installs.

Input JSON (one loop, frame N is NOT repeated; frame 0 follows frame N-1):
{
  "fps": 60,
  "channels": {"LeftUpperLeg.x": [deg per frame], "RightUpperArm.x": [...], "Root.z": [studs per frame], ...},
  "mirror_pairs": [["LeftUpperLeg.x", "RightUpperLeg.x"], ...],     # optional: right = left shifted half a cycle
  "feet": {"L": [[x, y, z], ...], "R": [[x, y, z], ...]},          # optional: sole positions in character space, y = forward, z = up
  "ground_speed": 8.0                                              # optional: studs/s the clip is meant to play at (rate 1)
}
Run:  python walk_gates.py clip.json      -> prints a table and PASS/FAIL per gate, exit 1 on any FAIL.

Gates (thresholds are start values, the critic may tighten):
  reversals   direction changes per loop per rotation channel <= 4 (walk channels 2-4; a noisy fit gave 17-36)
  speed       max joint speed <= 15 deg/frame at 60 fps (scaled for other fps)
  seam        loop seam step <= 1.5x the largest step inside the loop (no pop at frame N-1 -> 0)
  mirror      |left(f) - right(f + N/2)| <= 0.5 deg (sign handled: tries + and - and keeps the better)
  slide       planted foot (lowest 0.05 stud band) moves backward at ground_speed: |speed - v| / v <= 5 %
  float       lowest sole height spread over the loop <= 0.01 stud
"""
import json, sys, math


def _diff(a, i):
    n = len(a)
    return a[(i + 1) % n] - a[i]


def reversals(a, dead=0.05):
    signs = []
    for i in range(len(a)):
        d = _diff(a, i)
        if abs(d) > dead:
            signs.append(1 if d > 0 else -1)
    if not signs:
        return 0
    return sum(1 for i in range(len(signs)) if signs[i] != signs[i - 1])


def main(path):
    d = json.load(open(path))
    fps = d.get("fps", 60)
    ch = d["channels"]
    fails = []
    speed_cap = 15.0 * 60.0 / fps
    print(f"{'channel':34s} {'rev':>4s} {'max/f':>7s} {'seam':>6s}")
    for name, a in ch.items():
        n = len(a)
        steps = [abs(_diff(a, i)) for i in range(n)]
        inner = max(steps[:-1]) if n > 1 else 0
        seam = steps[-1]
        rot = not name.lower().startswith("root")          # Root.* channels are positions (studs), not rotations
        rv = reversals(a)
        print(f"{name:34s} {rv:4d} {max(steps):7.2f} {seam:6.2f}")
        if rot:
            if rv > 4:
                fails.append(f"reversals {name}: {rv} > 4")
            if max(steps) > speed_cap:
                fails.append(f"speed {name}: {max(steps):.1f} deg/frame > {speed_cap:.1f}")
        if inner > 0 and seam > 1.5 * inner + 1e-6:
            fails.append(f"seam {name}: step {seam:.2f} > 1.5 x inner max {inner:.2f}")
    for l, r in d.get("mirror_pairs", []):
        a, b = ch[l], ch[r]
        n = len(a); h = n // 2
        e_pos = max(abs(a[f] - b[(f + h) % n]) for f in range(n))
        e_neg = max(abs(a[f] + b[(f + h) % n]) for f in range(n))
        e = min(e_pos, e_neg)
        print(f"mirror {l} ~ {r}: {e:.2f} deg ({'same sign' if e_pos <= e_neg else 'opposite sign'})")
        if e > 0.5:
            fails.append(f"mirror {l}/{r}: {e:.2f} deg > 0.5")
    feet = d.get("feet")
    if feet:
        v = d.get("ground_speed")
        lows = []
        for side, pts in feet.items():
            n = len(pts)
            zmin = min(p[2] for p in pts)
            planted = [i for i in range(n) if pts[i][2] <= zmin + 0.05 and pts[(i + 1) % n][2] <= zmin + 0.05]
            lows.append(zmin)
            if not planted:
                fails.append(f"slide {side}: no planted frames"); continue
            sp = [-(pts[(i + 1) % n][1] - pts[i][1]) * fps for i in planted]   # backward speed, studs/s
            mean = sum(sp) / len(sp)
            print(f"foot {side}: planted {len(planted)}/{n} frames ({100*len(planted)/n:.0f} %), backward speed {mean:.2f} studs/s")
            if v:
                ratio = abs(mean - v) / v
                print(f"   slide vs ground speed {v}: {100*ratio:.1f} %  (play rate that plants it: {v/mean:.2f}x)")
                if ratio > 0.05:
                    fails.append(f"slide {side}: {100*ratio:.1f} % > 5 % (plays planted at {mean:.2f} studs/s)")
        per_frame_low = [min(feet[s][i][2] for s in feet) for i in range(len(next(iter(feet.values()))))]
        spread = max(per_frame_low) - min(per_frame_low)
        print(f"lowest sole spread over loop: {spread:.3f} stud")
        if spread > 0.01:
            fails.append(f"float: lowest sole moves {spread:.3f} > 0.01 stud (root height not solved)")
    print()
    if fails:
        print("FAIL"); [print(" -", f) for f in fails]; return 1
    print("PASS"); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
