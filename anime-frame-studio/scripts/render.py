#!/usr/bin/env python3
"""render.py - lanceur de production.

  python render.py turnaround CHAR.json OUT.png [--expr '{"brow":-1}']
  python render.py shot SHOT.json OUTDIR [--keys-only] [--frames 1-24]

Sorties d'un plan (OUTDIR) :
  xsheet.txt               feuille d'exposition
  drawings.json            poses, articulations 2D/3D, types (pour qc.py)
  cels/A12_genga.png       dessin genga seul (fond transparent)
  cels/A12_line.png        traits encre seuls      \
  cels/A12_color.png       aplats + ombres         |-> calques pour Krita / ORA
  cels/A12_kage.png        indications d'ombre    /
  strokes/A12.json         traits vectoriels + pression (rejouables via MCP Krita)
  genga/0001.png           feuille genga par image (numeros, charte de timing)
  final/0001.png           image finale compositee par image
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ink  # noqa: E402
import rig  # noqa: E402
import compose  # noqa: E402
import xsheet  # noqa: E402
import fx  # noqa: E402


def _arr(img):
    return np.asarray(img.convert("RGBA"), np.float32) / 255.0


def _down_layer(layer, ss):
    return _arr(ink.downsample(ink.to_image(layer), ss))


def _down_mask(m, ss):
    img = Image.fromarray((m.astype(np.uint8) * 255))
    return np.asarray(ink.downsample(img, ss), np.float32) / 255.0


def turnaround(char_path, out_path, expr=None, views=(0, 35, 90, 180), size=(520, 900), ss=2):
    ch = rig.load_character(char_path)
    pose = ch.get("rest_pose", {"shoulder_L": [0, 0, 12], "shoulder_R": [0, 0, -12],
                                "elbow_L": [-15, 0, 0], "elbow_R": [-15, 0, 0]})
    W, H = size
    sheet = Image.new("RGBA", (W * len(views), H * 2), "white")
    for i, yaw in enumerate(views):
        cam = rig.Camera(yaw=yaw, pitch=4, scale=105 * ss, center=(W * ss / 2, H * ss * 0.47))
        dr = rig.render_character(ch, pose, cam, [-0.6, -0.8], W * ss, H * ss, ss=ss, expr=expr)
        g = ink.downsample(compose.on_paper(compose.genga_layer(dr)), ss)
        f = ink.downsample(compose.on_paper(compose.final_layer(dr), paper="#C9CED6"), ss)
        sheet.paste(g, (i * W, 0))
        sheet.paste(f, (i * W, H))
        ink.hand_text(sheet, (i * W + 14, 10), f"yaw {yaw}", 22)
    sheet.convert("RGB").save(out_path)
    print("ok", out_path)


def run_shot(shot_path, outdir, keys_only=False, frame_range=None):
    with open(shot_path) as f:
        shot = json.load(f)
    base = os.path.dirname(os.path.abspath(shot_path))
    ch = rig.load_character(os.path.join(base, shot["character"]))
    W, H = shot.get("size", [1280, 720])
    ss = shot.get("ss", 2)
    camd = shot.get("camera", {})
    cam = rig.Camera(yaw=camd.get("yaw", 0), pitch=camd.get("pitch", 8),
                     scale=camd.get("scale", 80) * ss,
                     center=(camd.get("center", [W / 2, H / 2])[0] * ss, camd.get("center", [W / 2, H / 2])[1] * ss))
    light = shot.get("light", [-0.6, -0.8])
    frames, drawings = xsheet.expand(shot)
    for sub in ("cels", "strokes", "genga", "final"):
        os.makedirs(os.path.join(outdir, sub), exist_ok=True)
    with open(os.path.join(outdir, "xsheet.txt"), "w") as f:
        f.write(xsheet.xsheet_table(frames, drawings, shot.get("fps", 24)))

    # ---------- 1) dessiner chaque dessin unique ----------
    cache = {}
    prev_head = None
    meta = []
    todo = range(len(drawings))
    if keys_only:
        todo = [i for i, d in enumerate(drawings) if d["key"]]
    elif frame_range:  # ne redessiner que les dessins exposes dans la plage
        a, b = frame_range
        todo = sorted(set(frames[max(0, a - 2):b]))
    first_frame = {}
    for f, di in enumerate(frames):
        first_frame.setdefault(di, f + 1)
    pins = [c for c in shot.get("contacts", []) if c.get("pin")]
    pin_target = {}
    for i in todo:
        d = drawings[i]
        pose = d["pose"]
        Wj = rig.fk(ch, pose)
        # epinglage des appuis : la racine est compensee pour que l'articulation
        # en contact reste fixe (anti-glissement), comme un pin en animation
        f0 = first_frame.get(i, 1)
        for c in pins:
            if c["frames"][0] <= f0 <= c["frames"][1]:
                j = c["joint"]
                if id(c) not in pin_target:
                    pin_target[id(c)] = Wj[j][0].copy()
                else:
                    off = pin_target[id(c)] - Wj[j][0]
                    root = pose.setdefault("root", {})
                    root["pos"] = (np.array(root.get("pos", [0, 0, 0]), float) + off).tolist()
                    Wj = rig.fk(ch, pose)
                break
        head = Wj["head"][0]
        lag = np.zeros(3)
        if prev_head is not None:
            lag = np.clip(-(head - prev_head) * shot.get("hair_lag", 0.9), -0.6, 0.6)
        prev_head = head
        dr = rig.render_character(ch, pose, cam, light, W * ss, H * ss, ss=ss,
                                  expr=pose.get("expr"), hair_lag=lag, seed=i)
        cel = d["cel"]
        gl = compose.genga_layer(dr)
        fl = compose.final_layer(dr)
        ink.downsample(ink.to_image(gl), ss).save(os.path.join(outdir, "cels", f"{cel}_genga.png"))
        line = ink.new_layer(W * ss, H * ss)
        ink.comp_over(line, ink.hexrgb(rig.DEFAULT_STYLE["ink"]), np.clip(dr.ink, 0, 1))
        ink.downsample(ink.to_image(line), ss).save(os.path.join(outdir, "cels", f"{cel}_line.png"))
        col = ink.layer_over(dr.color.copy(), dr.shade)
        ink.comp_over(col, ink.hexrgb("#F4F1EA"), dr.eye_white.astype(np.float32))
        ink.downsample(ink.to_image(col), ss).save(os.path.join(outdir, "cels", f"{cel}_color.png"))
        kg = compose.genga_layer(dr, lines=False, paper=None)  # ombres au crayon de couleur seules
        ink.downsample(ink.to_image(kg), ss).save(os.path.join(outdir, "cels", f"{cel}_kage.png"))
        # traits vectoriels (coordonnees de SORTIE) pour rejouer dans Krita
        strokes = {k: [{**s, "points": (np.array(s["points"]) / ss).round(2).tolist(),
                        "width": round(s["width"] / ss, 2)} for s in v]
                   for k, v in dr.strokes.items()}
        with open(os.path.join(outdir, "strokes", f"{cel}.json"), "w") as f:
            json.dump({"cel": cel, "size": [W, H], "layers": strokes,
                       "fills": [(np.array(p) / ss).round(2).tolist() for p in dr.fills]}, f)
        cache[i] = {
            "genga": _down_layer(gl, ss),
            "final": _down_layer(fl, ss),
            "mask": _down_mask(dr.mask, ss),
            "j2d": {k: (np.array(v) / ss).tolist() for k, v in dr.joints2d.items()},
        }
        meta.append({"index": i, "cel": cel, "kind": d["kind"], "key": d["key"], "smear": d["smear"],
                     "joints2d": cache[i]["j2d"], "joints3d": dr.joints3d, "pose": pose})
        print(f"dessin {cel} ({d['kind']}) ok", flush=True)
    with open(os.path.join(outdir, "drawings.json"), "w") as f:
        json.dump({"frames": frames, "drawings": meta, "contacts": shot.get("contacts", []),
                   "parents": {j["name"]: j["parent"] for j in ch["joints"]}}, f)

    # ---------- 2) composer chaque image ----------
    bg = fx.rock_ground(W, H, seed=shot.get("bg", {}).get("seed", 3))
    fxl = shot.get("fx", [])
    crack_cache = {}
    shake = {}
    for e in fxl:
        if e["type"] == "shake":
            offs = fx.shake_offsets(e["frames"], e["amp"], seed=e.get("seed", 0))
            for k, o in enumerate(offs):
                shake[e["frame"] + k] = o
    nF = len(frames)
    rng_frames = range(1, nF + 1)
    if frame_range:
        a, b = frame_range
        rng_frames = range(a, min(b, nF) + 1)
    last_cel = drawings[frames[-1]]["cel"]
    for fno in rng_frames:
        di = frames[fno - 1]
        if di not in cache:
            continue
        C = cache[di]
        d = drawings[di]
        # --- FINAL ---
        img = bg.copy()
        genga = np.ones((H, W, 4), np.float32)
        genga[..., :3] = ink.hexrgb("#FBFAF6")
        under_g, over_g = [], []
        under_f, over_f = [], []
        for e in fxl:
            t = e["type"]
            if t == "cracks" and fno >= e["frame"]:
                key = id(e)
                if key not in crack_cache:
                    src = cache.get(frames[e["frame"] - 1])
                    org = src["j2d"][e["at"]] if src else [W / 2, H * 0.8]
                    org = [org[0] + e.get("offset", [0, 0])[0], org[1] + e.get("offset", [0, 0])[1]]
                    crack_cache[key] = fx.crack_paths(org, e.get("length", 240), e.get("branches", 9), e.get("seed", 0))
                prog = min(1.0, (fno - e["frame"] + 1) / max(1, e.get("grow", 6)))
                under_f.append(fx.draw_cracks(W, H, crack_cache[key], prog, light))
                under_g.append(fx.draw_cracks(W, H, crack_cache[key], prog, light, genga=True))
            elif t == "aura" and e.get("from", 1) <= fno <= e.get("to", nF):
                s = e.get("strength", 1.0)
                fl_ = e.get("flare")
                if fl_ and fl_["frame"] <= fno < fl_["frame"] + fl_["frames"]:
                    k = 1 - (fno - fl_["frame"]) / fl_["frames"]
                    s *= 1 + (fl_["mul"] - 1) * k
                m = C["mask"] > 0.5
                tt = fno // 2  # flamme animee en 2s
                under_f.append(fx.aura(m, e.get("color", "#58E1FF"), s, tt, seed=e.get("seed", 0)))
                over_g.append(fx.aura(m, "#E0475A", s, tt, seed=e.get("seed", 0), genga=True))
            elif t == "dust" and e["frame"] <= fno < e["frame"] + e.get("frames", 16):
                src = cache.get(frames[e["frame"] - 1])
                org = src["j2d"][e["at"]] if src else [W / 2, H * 0.8]
                over_f.append(fx.dust(W, H, org, fno - e["frame"], e.get("count", 16), e.get("seed", 0)))
            elif t == "speedlines" and fno in e["frames"]:
                trail = []
                for back in range(e.get("trail", 6), -1, -1):
                    ff = max(1, fno - back)
                    src = cache.get(frames[ff - 1])
                    if src:
                        trail.append(src["j2d"][e["joint"]])
                over_f.append(fx.speed_lines(W, H, trail))
                over_g.append(fx.speed_lines(W, H, trail, genga=True))
        for lay in under_f:
            img = ink.layer_over(img, lay)
        # ombre de contact au sol (sous le personnage)
        m = C["mask"]
        shadow = ink.blur(np.clip(ink.shift(m, 18, 10, fill=0) * 1.0, 0, 1), 9) * 0.35
        ink.comp_over(img, ink.hexrgb("#1E1A22"), shadow * (1 - m))
        img = ink.layer_over(img, C["final"])
        for lay in over_f:
            img = ink.layer_over(img, lay)
        for e in fxl:
            if e["type"] == "impact" and fno in e["frames"]:
                src = cache.get(frames[e["frames"][0] - 1], C)
                org = src["j2d"].get(e.get("at", "fist_R"), [W / 2, H / 2])
                img = fx.impact_frame(img, C["mask"], org, e.get("accent", "#E8452F"), seed=fno)
        if fno in shake:
            dx, dy = shake[fno]
            img = fx.translate(img, int(dx), int(dy))
        # --- GENGA (feuille) ---
        for lay in under_g:
            genga = ink.layer_over(genga, lay)
        genga = ink.layer_over(genga, C["genga"])
        for lay in over_g:
            genga = ink.layer_over(genga, lay)
        gimg = ink.to_image(genga)
        ink.cel_number(gimg, (W - 150, 26), d["cel"], 30, key=d["key"])
        if d.get("chart"):
            ink.timing_chart(gimg, (60, 110), 170, d["chart"], vertical=True,
                             label=f"-> {d.get('chart_to', '')}", size=18)
        if d["key"] and d.get("key_name"):
            ink.hand_text(gimg, (W - 150, 78), f"({d['key_name']})", 18)
        if d["cel"] == last_cel:
            ink.hand_text(gimg, (W - 110, H - 60), "END", 26)
        ink.hand_text(gimg, (24, 18), shot.get("cut", "C-01"), 22)
        gimg.convert("RGB").save(os.path.join(outdir, "genga", f"{fno:04d}.png"))
        ink.to_image(img).convert("RGB").save(os.path.join(outdir, "final", f"{fno:04d}.png"))
    print("plan termine :", outdir, f"({nF} images, {len(drawings)} dessins)")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("turnaround")
    t.add_argument("char")
    t.add_argument("out")
    t.add_argument("--expr", default=None)
    s = sub.add_parser("shot")
    s.add_argument("shot")
    s.add_argument("outdir")
    s.add_argument("--keys-only", action="store_true")
    s.add_argument("--frames", default=None, help="ex. 1-24")
    a = ap.parse_args()
    if a.cmd == "turnaround":
        turnaround(a.char, a.out, json.loads(a.expr) if a.expr else None)
    else:
        fr = tuple(int(x) for x in a.frames.split("-")) if a.frames else None
        run_shot(a.shot, a.outdir, a.keys_only, fr)


if __name__ == "__main__":
    main()
