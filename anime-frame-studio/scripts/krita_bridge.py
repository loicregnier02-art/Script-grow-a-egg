#!/usr/bin/env python3
"""krita_bridge.py - passerelle vers Krita (MCP ou script Krita).

  python krita_bridge.py plan STROKES.json OUT.json [--max-points 48] [--min-len 4]
      Simplifie les traits d'un dessin (Ramer-Douglas-Peucker) et produit un PLAN DE
      REJEU : une liste ordonnee de traits par calque, avec pression 0..1, epaisseur et
      preset conseille. L'agent appelle ensuite l'outil "trait libre" du MCP Krita
      pour chaque entree (voir references/krita_mcp.md pour le mapping).

  python krita_bridge.py ora SHOTDIR CEL OUT.ora
      Fichier OpenRaster multi-calques (Krita l'ouvre nativement) pour UN dessin :
      genga, kage, color, line (+ fond si present).

  python krita_bridge.py script SHOTDIR OUT.py [--kra /chemin/plan.kra]
      Genere un script Python A EXECUTER DANS KRITA (outil 'executer du python' du MCP
      s'il existe, sinon Outils > Scripts > Scripter) : cree le document, regle les i/s,
      importe les sequences genga/final comme calques animes et enregistre le .kra.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import zipfile

import numpy as np
from PIL import Image

# Presets Krita 5 livres par defaut (a VERIFIER via le MCP : la liste reelle fait foi)
SUGGESTED_PRESETS = {
    "pencil": ["b) Pencil-2", "b) Pencil-1 Hard", "a) Eraser Soft"],
    "red": ["b) Pencil-2", "c) Pencil-3 Large 4B"],
    "ink": ["c) Pen Ink Inking-2", "c) Pencil-3 Large 4B", "b) Basic-5 Size"],
    "fill": ["b) Basic-1", "d) Ink-7 Brush Rough"],
}
LAYER_COLORS = {"pencil": "#3C3C48", "red": "#E0475A", "ink": "#1D1418"}


def rdp(P, eps):
    P = np.asarray(P, float)
    if len(P) < 3:
        return list(range(len(P)))
    a, b = P[0], P[-1]
    ab = b - a
    n = np.linalg.norm(ab)
    if n < 1e-9:
        d = np.linalg.norm(P - a, axis=1)
    else:
        d = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / n
    i = int(np.argmax(d))
    if d[i] > eps:
        left = rdp(P[:i + 1], eps)
        right = rdp(P[i:], eps)
        return left[:-1] + [x + i for x in right]
    return [0, len(P) - 1]


def plan(strokes_path, out, max_points=48, min_len=4.0):
    S = json.load(open(strokes_path))
    res = {"cel": S["cel"], "canvas": S["size"], "layers": []}
    total = 0
    for layer in ("pencil", "red", "ink"):
        items = []
        for s in S["layers"].get(layer, []):
            P = np.array(s["points"], float)
            if len(P) < 2:
                continue
            L = np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1))
            if L < min_len:
                continue
            eps = 0.35
            idx = rdp(P, eps)
            while len(idx) > max_points:
                eps *= 1.6
                idx = rdp(P, eps)
            pr = np.array(s["pressure"], float)
            items.append({
                "points": P[idx].round(1).tolist(),
                "pressure": pr[np.clip(idx, 0, len(pr) - 1)].round(3).tolist(),
                "max_width_px": s["width"],
                "group": s.get("group"),
            })
        # ordre de dessin : du plus long au plus court (contours avant details)
        items.sort(key=lambda it: -len(it["points"]))
        total += len(items)
        res["layers"].append({"layer": f"{S['cel']}_{layer}", "kind": layer,
                              "color": LAYER_COLORS[layer],
                              "suggested_presets": SUGGESTED_PRESETS[layer],
                              "strokes": items})
    res["fills"] = [{"points": f, "color": LAYER_COLORS["ink"]} for f in S.get("fills", [])]
    json.dump(res, open(out, "w"))
    print(f"ok {out} : {total} traits")


def write_ora(layers, size, out):
    """layers = [(nom, PIL RGBA)] du HAUT vers le BAS."""
    W, H = size
    buf = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "image/openraster", compress_type=zipfile.ZIP_STORED)
        stack = [f'<?xml version="1.0" encoding="UTF-8"?>\n<image w="{W}" h="{H}" version="0.0.3"><stack>']
        merged = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for i, (name, im) in enumerate(layers):
            p = f"data/{i:03d}_{name}.png"
            b = io.BytesIO()
            im.save(b, "PNG")
            z.writestr(p, b.getvalue())
            stack.append(f'<layer name="{name}" src="{p}" x="0" y="0" opacity="1.0" visibility="visible"/>')
        for name, im in reversed(layers):
            merged.alpha_composite(im)
        stack.append("</stack></image>")
        z.writestr("stack.xml", "".join(stack))
        b = io.BytesIO()
        merged.save(b, "PNG")
        z.writestr("mergedimage.png", b.getvalue())
        th = merged.copy()
        th.thumbnail((256, 256))
        b = io.BytesIO()
        th.save(b, "PNG")
        z.writestr("Thumbnails/thumbnail.png", b.getvalue())
    print("ok", out)


def ora_for_cel(shotdir, cel, out):
    names = ["line", "kage", "genga", "color"]
    layers = []
    for n in names:
        p = os.path.join(shotdir, "cels", f"{cel}_{n}.png")
        if os.path.exists(p):
            layers.append((f"{cel}_{n}", Image.open(p).convert("RGBA")))
    if not layers:
        raise SystemExit("aucun calque pour " + cel)
    size = layers[0][1].size
    paper = Image.new("RGBA", size, (251, 250, 246, 255))
    layers.append(("papier", paper))
    write_ora(layers, size, out)


KRITA_SCRIPT = r'''# --- a executer DANS Krita (MCP 'execute python' ou Outils > Scripts > Scripter) ---
from krita import Krita
import os, glob
SHOT = r"{shotdir}"
KRA = r"{kra}"
FPS = {fps}
app = Krita.instance()
genga = sorted(glob.glob(os.path.join(SHOT, "genga", "*.png")))
final = sorted(glob.glob(os.path.join(SHOT, "final", "*.png")))
from PIL import Image as _I  # si PIL absent dans Krita, remplacer par W,H fixes
W, H = {w}, {h}
doc = app.createDocument(W, H, "{cut}", "RGBA", "U8", "", 72.0)
if app.activeWindow() is not None:
    app.activeWindow().addView(doc)
doc.setFramesPerSecond(FPS)
doc.setFullClipRangeStartTime(0)
doc.setFullClipRangeEndTime(len(genga) - 1)
ok1 = doc.importAnimation(final, 0, 1)   # cree un calque anime (images finales)
ok2 = doc.importAnimation(genga, 0, 1)   # calque anime genga au-dessus
print("import final:", ok1, "import genga:", ok2)
for n in doc.topLevelNodes():
    print("calque:", n.name(), n.type(), "anime:", n.animated())
doc.saveAs(KRA)
print("enregistre :", KRA)
# Pelure d'oignon : se regle dans le docker 'Pelures d'oignon' (pas d'API fiable) ;
# activer l'icone ampoule du calque anime genga dans le docker Calques.
'''


def krita_script(shotdir, out, kra=None, fps=24):
    shotdir = os.path.abspath(shotdir)
    g = sorted(os.listdir(os.path.join(shotdir, "genga")))
    w, h = Image.open(os.path.join(shotdir, "genga", g[0])).size
    kra = kra or os.path.join(shotdir, "shot.kra")
    open(out, "w").write(KRITA_SCRIPT.replace("from PIL import Image as _I  # si PIL absent dans Krita, remplacer par W,H fixes\n", "")
                         .format(shotdir=shotdir, kra=kra, fps=fps, w=w, h=h, cut=os.path.basename(shotdir)))
    print("ok", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("strokes"); p.add_argument("out")
    p.add_argument("--max-points", type=int, default=48); p.add_argument("--min-len", type=float, default=4.0)
    o = sub.add_parser("ora"); o.add_argument("shotdir"); o.add_argument("cel"); o.add_argument("out")
    s = sub.add_parser("script"); s.add_argument("shotdir"); s.add_argument("out")
    s.add_argument("--kra", default=None); s.add_argument("--fps", type=int, default=24)
    a = ap.parse_args()
    if a.cmd == "plan":
        plan(a.strokes, a.out, a.max_points, a.min_len)
    elif a.cmd == "ora":
        ora_for_cel(a.shotdir, a.cel, a.out)
    else:
        krita_script(a.shotdir, a.out, a.kra, a.fps)
