#!/usr/bin/env python3
"""review.py - outils d'inspection visuelle.

  python review.py contact SHOTDIR OUT.png [--src final|genga] [--cols 8] [--every 1]
      planche contact (toutes les images, numerotees) : lecture du rythme d'un coup d'oeil
  python review.py onion SHOTDIR OUT_DIR [--src genga] [--range 2]
      pelure d'oignon : dessin courant en noir, precedents en rouge, suivants en vert
  python review.py silhouettes SHOTDIR OUT.png
      silhouettes noires des dessins cles (test de lisibilite)
  python review.py arcs SHOTDIR OUT.png --joints fist_R,head
      trajectoires des articulations, un point par image (espacement + arcs)
  python review.py gif SHOTDIR OUT.gif [--src final] [--scale 0.5]
      apercu anime leger
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _font(n=18):
    try:
        return ImageFont.load_default(size=n)
    except TypeError:
        return ImageFont.load_default()


def contact(shotdir, out, src="final", cols=8, every=1, thumb=320):
    fs = sorted(glob.glob(os.path.join(shotdir, src, "*.png")))[::every]
    if not fs:
        raise SystemExit("aucune image")
    im0 = Image.open(fs[0])
    tw = thumb
    th = int(im0.height * tw / im0.width)
    rows = (len(fs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 22)), "white")
    d = ImageDraw.Draw(sheet)
    meta = _meta(shotdir)
    for i, f in enumerate(fs):
        x, y = (i % cols) * tw, (i // cols) * (th + 22)
        sheet.paste(Image.open(f).convert("RGB").resize((tw, th)), (x, y + 22))
        fno = int(os.path.splitext(os.path.basename(f))[0])
        lab = f"{fno}"
        if meta:
            dr = meta["drawings_by_index"].get(meta["frames"][fno - 1])
            if dr:
                lab += f"  {dr['cel']} {dr['kind']}"
        d.text((x + 4, y + 3), lab, fill="black", font=_font(15))
    sheet.save(out)
    print("ok", out)


def _meta(shotdir):
    p = os.path.join(shotdir, "drawings.json")
    if not os.path.exists(p):
        return None
    m = json.load(open(p))
    m["drawings_by_index"] = {d["index"]: d for d in m["drawings"]}
    return m


def onion(shotdir, outdir, src="genga", rng=2):
    os.makedirs(outdir, exist_ok=True)
    fs = sorted(glob.glob(os.path.join(shotdir, src, "*.png")))
    # une image par DESSIN (premiere exposition, d'apres la feuille d'exposition)
    arrs = [np.asarray(Image.open(f).convert("L"), np.float32) / 255 for f in fs]
    meta = _meta(shotdir)
    uniq, last = [], None
    if meta:
        for i, di in enumerate(meta["frames"][:len(arrs)]):
            if di != last:
                uniq.append(i)
            last = di
    else:
        for i, a in enumerate(arrs):
            if last is None or np.abs(a - last).mean() > 1e-4:
                uniq.append(i)
                last = a
    for k, i in enumerate(uniq):
        ink = 1 - arrs[i]
        rgb = np.ones(arrs[i].shape + (3,), np.float32)
        for off in range(1, rng + 1):
            for j, col in ((k - off, (1, 0.35, 0.35)), (k + off, (0.3, 0.8, 0.4))):
                if 0 <= j < len(uniq):
                    a = (1 - arrs[uniq[j]]) * (0.55 / off)
                    rgb = rgb * (1 - a[..., None]) + np.array(col) * a[..., None]
        rgb = rgb * (1 - ink[..., None])
        Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(
            os.path.join(outdir, f"onion_{i + 1:04d}.png"))
    print("ok", outdir, len(uniq), "dessins")


def silhouettes(shotdir, out, thumb=260):
    meta = _meta(shotdir)
    cels = sorted(glob.glob(os.path.join(shotdir, "cels", "*_color.png")))
    keys = {d["cel"] for d in meta["drawings"] if d["key"]} if meta else None
    cels = [c for c in cels if keys is None or os.path.basename(c).split("_")[0] in keys]
    ims = []
    for c in cels:
        a = np.asarray(Image.open(c).convert("RGBA"))[..., 3] > 10
        s = Image.fromarray(np.where(a, 0, 255).astype(np.uint8))
        bb = Image.fromarray(a.astype(np.uint8) * 255).getbbox()
        if bb:
            s = s.crop(bb)
        s.thumbnail((thumb, thumb))
        ims.append((os.path.basename(c).split("_")[0], s))
    sheet = Image.new("RGB", (len(ims) * (thumb + 10), thumb + 30), "white")
    d = ImageDraw.Draw(sheet)
    for i, (lab, s) in enumerate(ims):
        sheet.paste(s.convert("RGB"), (i * (thumb + 10) + (thumb - s.width) // 2, 28))
        d.text((i * (thumb + 10) + 4, 4), lab, fill="black", font=_font(16))
    sheet.save(out)
    print("ok", out)


def arcs(shotdir, out, joints, bg_src="final"):
    meta = _meta(shotdir)
    frames = meta["frames"]
    fs = sorted(glob.glob(os.path.join(shotdir, bg_src, "*.png")))
    base = Image.open(fs[0]).convert("L").convert("RGB")
    base = Image.blend(base, Image.new("RGB", base.size, "white"), 0.6)
    d = ImageDraw.Draw(base)
    cols = [(220, 40, 60), (30, 120, 220), (20, 160, 80), (200, 120, 0)]
    for k, j in enumerate(joints):
        pts, last = [], None
        for di in frames:
            if di == last:
                continue
            last = di
            dr = meta["drawings_by_index"].get(di)
            if dr and j in dr["joints2d"]:
                pts.append((tuple(dr["joints2d"][j]), dr["key"]))
        c = cols[k % len(cols)]
        for (a, _), (b, _) in zip(pts, pts[1:]):
            d.line([a, b], fill=c, width=2)
        for (p, key) in pts:
            r = 7 if key else 4
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), outline=c, width=2, fill=None if key else c)
        d.text((10, 10 + 20 * k), j, fill=c, font=_font(18))
    base.save(out)
    print("ok", out)


def gif(shotdir, out, src="final", scale=0.5, fps=24):
    fs = sorted(glob.glob(os.path.join(shotdir, src, "*.png")))
    ims = []
    for f in fs:
        im = Image.open(f).convert("RGB")
        ims.append(im.resize((int(im.width * scale), int(im.height * scale))))
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0)
    print("ok", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("contact"); c.add_argument("shotdir"); c.add_argument("out")
    c.add_argument("--src", default="final"); c.add_argument("--cols", type=int, default=8)
    c.add_argument("--every", type=int, default=1)
    o = sub.add_parser("onion"); o.add_argument("shotdir"); o.add_argument("outdir")
    o.add_argument("--src", default="genga"); o.add_argument("--range", type=int, default=2)
    s = sub.add_parser("silhouettes"); s.add_argument("shotdir"); s.add_argument("out")
    a = sub.add_parser("arcs"); a.add_argument("shotdir"); a.add_argument("out")
    a.add_argument("--joints", default="fist_R,head")
    g = sub.add_parser("gif"); g.add_argument("shotdir"); g.add_argument("out")
    g.add_argument("--src", default="final"); g.add_argument("--scale", type=float, default=0.5)
    x = ap.parse_args()
    if x.cmd == "contact":
        contact(x.shotdir, x.out, x.src, x.cols, x.every)
    elif x.cmd == "onion":
        onion(x.shotdir, x.outdir, x.src, x.range)
    elif x.cmd == "silhouettes":
        silhouettes(x.shotdir, x.out)
    elif x.cmd == "arcs":
        arcs(x.shotdir, x.out, x.joints.split(","))
    else:
        gif(x.shotdir, x.out, x.src, x.scale)
