#!/usr/bin/env python3
"""qc.py - controles automatiques MESURES (complement, jamais substitut, de l'inspection visuelle).

  python qc.py SHOTDIR [--json report.json]

Controles :
  1. bones      longueur 3D des os constante (hors images 'smear')        seuil : 2 %
  2. contacts   pieds/genoux/mains en appui ne glissent pas                seuil : tolerance_px du plan
  3. pops       saut brutal entre deux dessins consecutifs (articulations) > 3x la mediane
  4. moved      deux dessins differents qui ne sont qu'une TRANSLATION     -> interdit (regle E1)
  5. flicker    variation de traits entre images d'un meme dessin tenu     -> doit etre 0
  6. timing     dessins tenus > 24 images sans intention, nb de dessins/s
Sortie : tableau PASS/FAIL ; code retour 1 si un controle bloquant echoue.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image


def load(shotdir):
    m = json.load(open(os.path.join(shotdir, "drawings.json")))
    m["by"] = {d["index"]: d for d in m["drawings"]}
    return m


def check_bones(m):
    res = []
    ds = [d for d in m["drawings"] if not d["smear"]]
    if not ds:
        return True, "aucun dessin"
    ref = ds[0]["joints3d"]
    par = m.get("parents") or {}
    pairs = [(j, p) for j, p in par.items() if p and j in ref and p in ref]
    worst = 0.0
    for d in ds:
        for a, b in pairs:
            L0 = np.linalg.norm(np.array(ref[a]) - np.array(ref[b]))
            L1 = np.linalg.norm(np.array(d["joints3d"][a]) - np.array(d["joints3d"][b]))
            err = abs(L1 - L0) / max(L0, 1e-6)
            if err > worst:
                worst = err
            if err > 0.02:
                res.append(f"{d['cel']} {a}-{b} {err * 100:.1f}%")
    return not res, f"ecart max {worst * 100:.2f}%" + ("" if not res else " | " + "; ".join(res[:6]))


def check_contacts(m):
    msgs, ok = [], True
    for c in m.get("contacts", []):
        j, (f0, f1) = c["joint"], c["frames"]
        tol = c.get("tolerance_px", 6)
        pts = []
        for f in range(f0, min(f1, len(m["frames"])) + 1):
            d = m["by"].get(m["frames"][f - 1])
            if d and j in d["joints2d"]:
                pts.append(d["joints2d"][j])
        if len(pts) < 2:
            continue
        P = np.array(pts)
        drift = float(np.max(np.linalg.norm(P - P[0], axis=1)))
        status = drift <= tol
        ok &= status
        msgs.append(f"{j} img {f0}-{f1}: glissement {drift:.1f}px ({'ok' if status else 'TROP'} / {tol}px)")
    return ok, "; ".join(msgs) or "aucun contact declare"


def check_pops(m):
    seq, last = [], None
    for di in m["frames"]:
        if di != last and di in m["by"]:
            seq.append(m["by"][di])
        last = di
    if len(seq) < 3:
        return True, "trop peu de dessins"
    moves = []
    for a, b in zip(seq, seq[1:]):
        dj = [np.linalg.norm(np.array(b["joints2d"][k]) - np.array(a["joints2d"][k])) for k in a["joints2d"]]
        moves.append((a["cel"], b["cel"], float(np.mean(dj)), b["smear"] or a["smear"], b["key"]))
    med = np.median([x[2] for x in moves]) + 1e-6
    flags = [f"{a}->{b} x{v / med:.1f}" for a, b, v, sm, key in moves if v > 3 * med and not sm]
    return not flags, f"mediane {med:.1f}px/dessin" + ("" if not flags else " | sauts : " + ", ".join(flags) +
                                                       " (OK seulement si impact/coupe voulue)")


def _phase_shift(a, b):
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    R = A * np.conj(B)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    h, w = a.shape
    if y > h // 2:
        y -= h
    if x > w // 2:
        x -= w
    return x, y


def check_moved(shotdir, m):
    """Detecte un dessin qui n'est qu'un autre dessin deplace (cut-out interdit)."""
    cels = [d["cel"] for d in m["drawings"]]
    flags = []
    prev = None
    for c in cels:
        p = os.path.join(shotdir, "cels", f"{c}_line.png")
        if not os.path.exists(p):
            continue
        a = np.asarray(Image.open(p).convert("RGBA").resize((320, 180)))[..., 3].astype(np.float32) / 255
        if prev is not None and a.sum() > 0:
            dx, dy = _phase_shift(a, prev[1])
            moved = np.roll(np.roll(prev[1], dy, 0), dx, 1)
            diff = np.abs(moved - a).sum() / (a.sum() + 1e-6)
            same = np.abs(prev[1] - a).sum() / (a.sum() + 1e-6)
            if diff < 0.05 and same > 0.05:
                flags.append(f"{prev[0]}->{c} (translation {dx},{dy})")
        prev = (c, a)
    return not flags, "aucun" if not flags else "DESSINS DEPLACES : " + ", ".join(flags)


def check_flicker(shotdir, m):
    fs = sorted(glob.glob(os.path.join(shotdir, "genga", "*.png")))
    bad = []
    for i in range(1, len(fs)):
        if m["frames"][i] == m["frames"][i - 1]:
            a = np.asarray(Image.open(fs[i]).convert("L").resize((320, 180)), np.float32)
            b = np.asarray(Image.open(fs[i - 1]).convert("L").resize((320, 180)), np.float32)
            if np.abs(a - b).mean() > 0.5:
                bad.append(i + 1)
    return not bad, "stable" if not bad else (f"variation sur dessins tenus aux images {bad[:10]} "
                                              "(normal si un effet s'anime pendant la tenue ; sinon : boiling involontaire)")


def check_timing(m, fps=24):
    runs, last, n = [], None, 0
    for di in m["frames"]:
        if di == last:
            n += 1
        else:
            if last is not None:
                runs.append(n)
            n, last = 1, di
    runs.append(n)
    ndraw = len(set(m["frames"]))
    secs = len(m["frames"]) / fps
    long_holds = [r for r in runs if r > fps]
    return not long_holds, (f"{ndraw} dessins / {secs:.2f}s = {ndraw / secs:.1f} dessins/s ; "
                            f"expositions {min(runs)}-{max(runs)} images" +
                            ("" if not long_holds else f" | tenues > 1s : {long_holds}"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shotdir")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    m = load(a.shotdir)
    checks = [
        ("bones", True, check_bones(m)),
        ("contacts", True, check_contacts(m)),
        ("pops", False, check_pops(m)),
        ("moved", True, check_moved(a.shotdir, m)),
        ("flicker", False, check_flicker(a.shotdir, m)),
        ("timing", False, check_timing(m)),
    ]
    fail = False
    rep = {}
    for name, blocking, (ok, msg) in checks:
        tag = "PASS" if ok else ("FAIL" if blocking else "WARN")
        fail |= blocking and not ok
        print(f"[{tag}] {name:9s} {msg}")
        rep[name] = {"status": tag, "detail": msg}
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
