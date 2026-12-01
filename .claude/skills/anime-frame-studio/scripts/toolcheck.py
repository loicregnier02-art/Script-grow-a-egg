#!/usr/bin/env python3
"""toolcheck.py - audit REEL de l'environnement local (partie Python/CLI).

  python toolcheck.py [--out capabilities.md]

Teste vraiment (pas seulement 'import') : dessine un trait et verifie les pixels,
encode une video de 3 images, ecrit un ORA et le relit. Le MCP Krita, lui, s'audite
depuis l'agent (liste de ses outils + test de trait) : voir references/krita_mcp.md.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def row(name, ok, how):
    return f"| {name} | {'Oui' if ok else 'NON'} | {how} |"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = ["| Capacite | Disponible | Verification |", "|---|---|---|"]
    tmp = tempfile.mkdtemp(prefix="afs_check_")
    # numpy / pillow
    try:
        import numpy as np
        from PIL import Image
        import ink
        sm = ink.StrokeMask(200, 100)
        sm.stroke([[10, 50], [60, 20], [120, 70], [190, 40]], 8, pressure=ink.taper(50))
        px = int((sm.array() > 0.5).sum())
        rows.append(row("Moteur de traits Python (ink.py)", px > 300, f"trait test : {px} pixels peints"))
    except Exception as e:  # noqa: BLE001
        rows.append(row("Moteur de traits Python (ink.py)", False, f"erreur : {e}"))
    try:
        import rig
        import json
        here = os.path.dirname(os.path.abspath(__file__))
        ch = rig.load_character(os.path.join(here, "..", "examples", "character_hero.json"))
        cam = rig.Camera(scale=40, center=(100, 120))
        dr = rig.render_character(ch, {}, cam, [-0.6, -0.8], 200, 340, ss=1)
        n = int(dr.mask.sum())
        rows.append(row("Construction personnage (rig.py)", n > 2000, f"silhouette : {n} px, {sum(len(v) for v in dr.strokes.values())} traits"))
    except Exception as e:  # noqa: BLE001
        rows.append(row("Construction personnage (rig.py)", False, f"erreur : {e}"))
    ff = shutil.which("ffmpeg")
    ok = False
    if ff:
        try:
            from PIL import Image
            for i in range(3):
                Image.new("RGB", (64, 64), (i * 80, 0, 0)).save(os.path.join(tmp, f"{i:03d}.png"))
            subprocess.run([ff, "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(tmp, "%03d.png"),
                            "-pix_fmt", "yuv420p", os.path.join(tmp, "t.mp4")], check=True)
            ok = os.path.getsize(os.path.join(tmp, "t.mp4")) > 0
        except Exception:  # noqa: BLE001
            ok = False
    rows.append(row("Export video (ffmpeg)", ok, ff or "introuvable"))
    try:
        import krita_bridge
        from PIL import Image
        import zipfile
        im = Image.new("RGBA", (32, 32), (255, 0, 0, 255))
        p = os.path.join(tmp, "t.ora")
        krita_bridge.write_ora([("a", im)], (32, 32), p)
        ok = "stack.xml" in zipfile.ZipFile(p).namelist()
        rows.append(row("Export OpenRaster (.ora, ouvrable par Krita)", ok, "ecrit + relu"))
    except Exception as e:  # noqa: BLE001
        rows.append(row("Export OpenRaster", False, str(e)))
    for exe in ("krita", "kritarunner"):
        w = shutil.which(exe)
        rows.append(row(f"Binaire {exe} (ligne de commande)", bool(w), w or "absent du PATH (normal si Krita pilote via MCP)"))
    rows.append(row("MCP Krita", False, "A AUDITER PAR L'AGENT : krita_status, list_brush_presets, test ink_stroke + brush_stroke + canvas_snapshot (references/krita_mcp.md)"))
    txt = "\n".join(rows)
    print(txt)
    if a.out:
        open(a.out, "w").write("# Table de capacites\n\n" + txt + "\n")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
