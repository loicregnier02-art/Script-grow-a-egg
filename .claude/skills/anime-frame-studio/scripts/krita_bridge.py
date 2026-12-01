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

  python krita_bridge.py kritapilot SHOTDIR PKGDIR [--name afs_C-01] [--mode ink|brush]
                         [--keys-only] [--abs-root /chemin/absolu/du/workspace]
      PAQUET KRITAPILOT : a creer DANS le dossier de travail KritaPilot (~/KritaMCP par
      defaut, voir krita_status). Contient les sequences d'images et des fichiers
      d'operations pour l'outil `batch(operations_file=...)` : document, timeline,
      calques animes, puis chaque dessin rejoue trait par trait sur sa cle de timeline
      (`ink_stroke` avec pression, ou `brush_stroke` + vrai preset si Krita >= 5.3).
      Lire PKGDIR/MANIFEST.md pour l'ordre des appels.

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


# --------------------------------------------------------------------------
# Paquet KritaPilot (outils reels : document_new, animation_set, keyframe,
# ink_stroke, brush_stroke, set_selection, fill_selection, import_frames,
# update_layer, save_document, export_animation_frames, render_video, batch)
# --------------------------------------------------------------------------

BRUSH_PRESETS_53 = {"pencil": "Pencil-2", "red": "Pencil-2", "ink": "Ink-3 Gpen"}
LAYER_NAMES = {"pencil": "GENGA_CRAYON", "red": "GENGA_ROUGE", "ink": "ENCRE"}
MAX_OPS = 180          # batch accepte 200 operations max
MAX_POINTS = 15000     # ink_stroke accepte 20000 points max par appel


def _chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def kritapilot_package(shotdir, pkgdir, name=None, mode="ink", keys_only=False, abs_root=None):
    import shutil
    shotdir = os.path.abspath(shotdir)
    meta = json.load(open(os.path.join(shotdir, "drawings.json")))
    frames = meta["frames"]
    drawings = {d["index"]: d for d in meta["drawings"]}
    name = name or os.path.basename(os.path.normpath(pkgdir))
    os.makedirs(pkgdir, exist_ok=True)
    root = (abs_root.rstrip("/") + "/" + name) if abs_root else name   # chemin vu par KritaPilot

    def wpath(*parts):
        return "/".join([root] + list(parts))

    # 1) images : sequences finales/genga + cels (couleur, kage) par dessin
    for sub in ("final", "genga"):
        os.makedirs(os.path.join(pkgdir, "frames", sub), exist_ok=True)
        for f in sorted(os.listdir(os.path.join(shotdir, sub))):
            shutil.copy(os.path.join(shotdir, sub, f), os.path.join(pkgdir, "frames", sub, f))
    os.makedirs(os.path.join(pkgdir, "cels"), exist_ok=True)
    for f in os.listdir(os.path.join(shotdir, "cels")):
        if f.endswith(("_color.png", "_kage.png", "_genga.png")):
            shutil.copy(os.path.join(shotdir, "cels", f), os.path.join(pkgdir, "cels", f))
    W, H = Image.open(os.path.join(shotdir, "final", sorted(os.listdir(os.path.join(shotdir, "final")))[0])).size
    n = len(frames)
    first = {}
    for f, di in enumerate(frames):
        first.setdefault(di, f)       # images Krita indexees a partir de 0
    ops_dir = os.path.join(pkgdir, "ops")
    os.makedirs(ops_dir, exist_ok=True)
    manifest = []

    def write_ops(fname, ops, what):
        for k, part in enumerate(_chunks(ops, MAX_OPS)):
            fn = fname if k == 0 else fname.replace(".json", f"_{k + 1}.json")
            json.dump({"operations": part}, open(os.path.join(ops_dir, fn), "w"))
            manifest.append((fn, what if k == 0 else what + f" (suite {k + 1})", len(part)))

    # 2) mise en place : document, timeline, sequences de reference et de couleur
    seq = lambda kind: [wpath("cels", f"{drawings[di]['cel']}_{kind}.png") for di in frames if di in drawings]
    setup = [
        {"tool": "document_new", "args": {"width": W, "height": H, "name": name, "background": "#FBFAF6"}},
        {"tool": "animation_set", "args": {"fps": 24, "start": 0, "end": n - 1, "frame": 0}},
        {"tool": "import_frames", "args": {"paths": [wpath("frames", "final", f) for f in sorted(os.listdir(os.path.join(pkgdir, "frames", "final")))], "first_frame": 0, "step": 1}},
        {"tool": "update_layer", "args": {"name": "REF_FINAL", "visible": False}},
        {"tool": "import_frames", "args": {"paths": seq("color"), "first_frame": 0, "step": 1}},
        {"tool": "update_layer", "args": {"name": "COULEUR", "visible": False}},
        {"tool": "import_frames", "args": {"paths": seq("kage"), "first_frame": 0, "step": 1}},
        {"tool": "update_layer", "args": {"name": "GENGA_KAGE", "opacity": 0.8}},
    ]
    for kind in ("pencil", "red", "ink"):
        setup.append({"tool": "create_layer", "args": {"name": LAYER_NAMES[kind], "type": "paintlayer"}})
    write_ops("00_setup.json", setup, "document 1280x720 24 i/s, calques REF_FINAL / COULEUR / GENGA_KAGE (sequences importees), calques de traits vides")

    # 3) chaque dessin : cle blanche a sa 1re image d'exposition puis traits
    order = sorted(first, key=lambda di: first[di])
    for di in order:
        d = drawings.get(di)
        if d is None or (keys_only and not d["key"]):
            continue
        cel = d["cel"]
        S = json.load(open(os.path.join(shotdir, "strokes", f"{cel}.json")))
        f0 = first[di]
        ops = [{"tool": "animation_set", "args": {"frame": f0}}]
        for kind in ("pencil", "red", "ink"):
            strokes = S["layers"].get(kind, [])
            if not strokes:
                continue
            layer = LAYER_NAMES[kind]
            ops.append({"tool": "keyframe", "args": {"frame": f0, "kind": "blank", "layer": layer}})
            color = LAYER_COLORS[kind]
            if mode == "brush":
                for s in strokes:
                    P = np.array(s["points"], float)
                    idx = rdp(P, 0.4)
                    pr = np.array(s["pressure"], float)[idx]
                    pts = [[round(P[i][0], 1), round(P[i][1], 1), round(float(p), 3)] for i, p in zip(idx, pr)]
                    if len(pts) < 2:
                        continue
                    ops.append({"tool": "brush_stroke", "args": {
                        "points": pts, "preset": BRUSH_PRESETS_53[kind], "size": round(max(1.0, s["width"]), 1),
                        "color": color, "layer": layer, "smooth": True}})
            else:
                batch_strokes, count = [], 0
                for s in strokes:
                    P = np.array(s["points"], float)
                    idx = rdp(P, 0.3)
                    if len(idx) < 3:   # ink_stroke ignore les traits de moins de 3 points
                        idx = sorted(set([0, len(P) // 2, len(P) - 1]))
                        if len(idx) < 3:
                            continue
                    pr = np.array(s["pressure"], float)[idx]
                    pts = [[round(P[i][0], 1), round(P[i][1], 1), round(float(p), 3)] for i, p in zip(idx, pr)]
                    batch_strokes.append({"points": pts, "width": round(max(0.8, s["width"]), 2), "color": color,
                                          "taper_start": 0.0, "taper_end": 0.0,
                                          "opacity": 0.9 if kind != "ink" else 1.0})
                    count += len(pts)
                    if count > MAX_POINTS:
                        ops.append({"tool": "ink_stroke", "args": {"strokes": batch_strokes, "layer": layer, "smoothing": 2, "min_width": 0.4}})
                        batch_strokes, count = [], 0
                if batch_strokes:
                    ops.append({"tool": "ink_stroke", "args": {"strokes": batch_strokes, "layer": layer, "smoothing": 2, "min_width": 0.4}})
        # formes pleines (iris, bouche, sourcils) sur le calque encre
        for poly in S.get("fills", []):
            if len(poly) >= 3:
                ops.append({"tool": "set_selection", "args": {"kind": "polygon", "points": [[round(x, 1), round(y, 1)] for x, y in poly]}})
                ops.append({"tool": "fill_selection", "args": {"color": LAYER_COLORS["ink"], "layer": LAYER_NAMES["ink"]}})
        ops.append({"tool": "set_selection", "args": {"kind": "none"}})
        ops.append({"tool": "canvas_snapshot", "args": {"max_size": 1024, "frame": f0}})
        write_ops(f"10_{f0:04d}_{cel}.json", ops,
                  f"dessin {cel} ({d['kind']}) a l'image {f0} : traits {'brush_stroke' if mode == 'brush' else 'ink_stroke'} + snapshot")

    # 4) fin : sauvegarde, export, video
    finish = [
        {"tool": "save_document", "args": {"path": wpath(f"{name}.kra")}},
        {"tool": "export_animation_frames", "args": {"folder": wpath("export_krita"), "prefix": "frame"}},
        {"tool": "animation_contact_sheet", "args": {"start": 0, "end": n - 1, "step": max(1, n // 24)}},
        {"tool": "render_video", "args": {"path": wpath(f"{name}_krita.mp4")}},
    ]
    write_ops("90_finish.json", finish, "enregistre le .kra, exporte les images, planche contact, video")

    lines = [f"# Paquet KritaPilot : {name}", "",
             f"Plan : {n} images a 24 i/s, {len(drawings)} dessins, mode de trait : **{mode}**.",
             "Ce dossier doit se trouver DANS le dossier de travail KritaPilot (`krita_status` donne son chemin).",
             "", "## Ordre des appels (un appel `batch` par ligne)", "",
             "| # | Appel | Contenu | ops |", "|---|---|---|---|"]
    for k, (fn, what, cnt) in enumerate(manifest, 1):
        lines.append(f"| {k} | `batch(operations_file=\"{root}/ops/{fn}\")` | {what} | {cnt} |")
    lines += ["", "## Apres chaque appel",
              "- Lire le resultat : `stop_on_error` arrete au premier echec ; noter l'operation fautive.",
              "- Regarder le `canvas_snapshot` renvoye par chaque fichier de dessin (Read de l'image) ;",
              "  comparer a `cels/<CEL>_genga.png` ; retoucher a la main (ink_stroke/brush_stroke) si besoin.",
              "- Si `import_frames` a renomme/active un autre calque que prevu : `list_layers` puis `update_layer`.",
              "- Mode `brush` : uniquement Krita >= 5.3 (en 5.2, `brush_stroke` echoue : paintAbility).",
              "- Pelure d'oignon : `krita_action(name=\"toggle_onion_skin\", layer=\"GENGA_CRAYON\")`."]
    open(os.path.join(pkgdir, "MANIFEST.md"), "w").write("\n".join(lines) + "\n")
    print(f"ok {pkgdir} : {len(manifest)} fichiers d'operations (voir MANIFEST.md)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("strokes"); p.add_argument("out")
    p.add_argument("--max-points", type=int, default=48); p.add_argument("--min-len", type=float, default=4.0)
    o = sub.add_parser("ora"); o.add_argument("shotdir"); o.add_argument("cel"); o.add_argument("out")
    s = sub.add_parser("script"); s.add_argument("shotdir"); s.add_argument("out")
    s.add_argument("--kra", default=None); s.add_argument("--fps", type=int, default=24)
    k = sub.add_parser("kritapilot"); k.add_argument("shotdir"); k.add_argument("pkgdir")
    k.add_argument("--name", default=None); k.add_argument("--mode", default="ink", choices=["ink", "brush"])
    k.add_argument("--keys-only", action="store_true"); k.add_argument("--abs-root", default=None)
    a = ap.parse_args()
    if a.cmd == "plan":
        plan(a.strokes, a.out, a.max_points, a.min_len)
    elif a.cmd == "kritapilot":
        kritapilot_package(a.shotdir, a.pkgdir, a.name, a.mode, a.keys_only, a.abs_root)
    elif a.cmd == "ora":
        ora_for_cel(a.shotdir, a.cel, a.out)
    else:
        krita_script(a.shotdir, a.out, a.kra, a.fps)
