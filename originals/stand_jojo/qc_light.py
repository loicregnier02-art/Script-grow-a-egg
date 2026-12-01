"""Controles mesures (adaptes au lanceur multi-personnages) :
 - moved : un dessin ne doit pas etre le precedent simplement translate (cut-out interdit) ;
 - pops  : deplacement 2D d'articulation > 3x la mediane entre deux dessins consecutifs (hors coupes camera / impacts voulus).
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def mask(p):
    a = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 128
    return a[::4, ::4]


def best_shift_iou(a, b, r=12):
    best = 0.0
    for dy in range(-r, r + 1, 2):
        for dx in range(-r, r + 1, 2):
            s = np.roll(np.roll(a, dy, 0), dx, 1)
            inter = (s & b).sum(); uni = (s | b).sum()
            if uni:
                best = max(best, inter / uni)
    return best


def qc(cut, allow=()):
    d = os.path.join(HERE, "cuts", cut)
    info = json.load(open(os.path.join(d, "drawings.json")))
    fr = sorted({x["f"] for x in info["drawings"]})
    res = {"cut": cut, "drawings": len(fr), "moved": [], "pops": []}
    prev = None
    disp = []
    J = None
    for f in fr:
        m = mask(os.path.join(d, "cels", f"{f:04d}_final.png"))
        j = json.load(open(os.path.join(d, "cels", f"{f:04d}_j2d.json")))
        if prev is not None:
            pm, pj, pf = prev
            if best_shift_iou(pm, m) > 0.995:
                res["moved"].append([pf, f])
            keys = [k for k in j if k in pj]
            dd = max(np.hypot(j[k][0] - pj[k][0], j[k][1] - pj[k][1]) for k in keys)
            disp.append((pf, f, dd))
        prev = (m, j, f)
    med = float(np.median([x[2] for x in disp])) if disp else 0
    res["median_px"] = round(med, 1)
    res["pops"] = [[a, b, round(x, 1)] for a, b, x in disp if x > 3 * med and not any(a <= q <= b for q in allow)]
    res["moved_pass"] = not res["moved"]
    return res


if __name__ == "__main__":
    allow = {"C02": (14, 36, 44), "C03": (18,), "C04": ()}
    out = [qc(c, allow.get(c, ())) for c in sys.argv[1:]]
    for r in out:
        print(json.dumps(r))
    json.dump(out, open(os.path.join(HERE, "13_EXPORT", "qc_report.json"), "w"), indent=1)
