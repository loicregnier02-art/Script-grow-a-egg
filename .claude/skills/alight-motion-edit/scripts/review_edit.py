#!/usr/bin/env python3
"""Quality control of a rendered edit, compared with the reference edits.

  # 1) once per set of references: their style profile (measured, not guessed)
  python3 review_edit.py --refs ref1.mp4 ref2.mp4 ... --save-profile profile.json
  # 2) after every preview render: what is wrong and how to fix it
  python3 review_edit.py preview.mp4 --profile profile.json [--plan plan.json]
                         [--out review.md] [--sheet review.png]

Measures, per shot and for the whole edit:
  camera   : % calm frames, % motion-blurred frames, shake jolts, rotations, zoom speed,
             shot length, cuts on the beat (with --plan)
  look     : saturation, contrast, detail/sharpening, brightness, burnt highlights
  defects  : burned-in text (credits, subtitles), head/subject cut at the top of the frame,
             white flashes in the middle of a shot, black frames, black bars, black tail
Then prints a list of PROBLEMS with the fix to apply in the plan (preset / parameter).
Exit code 1 if a blocking problem remains (use it as a loop: render -> review -> fix).
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion_curves as mc  # noqa: E402
import quality  # noqa: E402

try:
    import cv2
except ImportError:
    sys.exit("pip install opencv-python-headless")


def rgb_frames(path, w=320):
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height", "-of", "json", path],
                                   capture_output=True, text=True).stdout)["streams"][0]
    h = int(round(pr["height"] * w / pr["width"] / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw[:n * w * h * 3], np.uint8).reshape(n, h, w, 3)


def grab(path, t, w=720):
    """One frame at a readable size (text detection needs it)."""
    from PIL import Image
    import io
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path, "-frames:v", "1",
                          "-vf", f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True).stdout
    try:
        return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    except Exception:
        return np.zeros((16, 16, 3), np.uint8)


_MASK = None


def subject_mask(img):
    global _MASK
    try:
        from rembg import new_session, remove
        from PIL import Image
    except ImportError:
        return None
    try:
        if _MASK is None:
            _MASK = new_session(os.environ.get("AM_REMBG_MODEL_NAME", "isnet-anime"))
        m = remove(Image.fromarray(img), session=_MASK, only_mask=True, post_process_mask=False)
        return np.asarray(m, dtype=np.float32) / 255.0
    except Exception:
        return None


def shake_phrases(path, rows, move, cut):
    drot = np.array([r["drot"] for r in rows])
    sharp = np.array([r["sharp"] for r in rows])
    ref_sharp = np.percentile(sharp, 75) + 1e-6
    """Which beats after the drop are shaken ('#') or calm ('.'): refs shake in long runs."""
    try:
        import beatmap
        bm = beatmap.analyze(path)
    except Exception:
        return {}
    t = np.array([r["t"] for r in rows])
    beats = np.array(bm["beats"])
    drop = bm["drop"] or (beats[len(beats) // 3] if len(beats) else 0)
    pat = ""
    for i in range(len(beats) - 1):
        if beats[i] < drop - 0.05:
            continue
        msk = (t >= beats[i] - 0.03) & (t < beats[i + 1] - 0.03) & ~cut
        if msk.sum() < 3:
            continue
        dr = drot[msk]
        alt = int((np.sign(dr[1:]) * np.sign(dr[:-1]) < 0).sum()) if len(dr) > 1 else 0
        shaken = (np.percentile(move[msk], 90) > 2
                  or (np.percentile(np.abs(dr), 90) > 1.2 and alt >= 2)      # rotation jolts back and forth
                  or (sharp[msk] < 0.3 * ref_sharp).sum() >= 3)              # smeared impact frames
        pat += "#" if shaken else "."
    if not pat:
        return {}
    runs = [len(r) for r in pat.split(".") if r]
    switches = sum(1 for a_, b_ in zip(pat, pat[1:]) if a_ != b_)
    return {"pattern": pat, "shaken": pat.count("#") / len(pat),
            "shake_run": float(np.mean(runs)) if runs else 0.0,
            "choppy": switches / max(1, len(pat) - 1)}


def measure(path, deep=True):
    """All metrics of one video. deep=False skips the per-shot AI checks (refs)."""
    rows, fps = mc.analyze(path)
    fr = rgb_frames(path)
    n = min(len(fr) - 1, len(rows))
    rows = rows[:n]
    cut = np.array([r["cut"] for r in rows])
    sharp = np.array([r["sharp"] for r in rows])
    move = np.array([math.hypot(r["dx%"], r["dy%"]) for r in rows])
    dz = np.array([r["dzoom%"] for r in rows])
    drot = np.array([r["drot"] for r in rows])
    luma = fr[1:n + 1].mean(axis=(1, 2, 3))
    # shots
    bounds = [0] + [i for i in range(n) if cut[i]] + [n]
    shots = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < 3:
            continue
        s = sharp[a:b]
        ref = np.percentile(s, 90) + 1e-6
        shots.append({"a": a, "b": b, "t0": rows[a]["t"], "t1": rows[b - 1]["t"], "dur": (b - a) / fps,
                      "blurry": float((s < 0.35 * ref).mean()),
                      "calm": float(((move[a:b] < 0.3) & (np.abs(dz[a:b]) < 0.3)).mean())})
    blurry = sum(s["blurry"] * (s["b"] - s["a"]) for s in shots) / max(1, sum(s["b"] - s["a"] for s in shots))
    nc = ~cut
    calm = float(((move < 0.3) & (np.abs(dz) < 0.3) & nc).sum() / max(1, nc.sum()))
    jolts = move[(move > 2) & nc]
    rots = np.abs(drot[(np.abs(drot) > 1) & nc])
    zin = dz[(dz > 1.5) & nc]
    # look (skip near-black frames)
    looks = {"sat": [], "contrast": [], "detail": [], "luma": [], "burnt": []}
    for f in fr[::3]:
        g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32)
        if g.mean() < 20:
            continue
        looks["sat"].append(cv2.cvtColor(f, cv2.COLOR_RGB2HSV)[..., 1].mean())
        looks["contrast"].append(g.std())
        looks["detail"].append(np.abs(g - cv2.GaussianBlur(g, (0, 0), 2)).mean() * 320 / f.shape[1])
        looks["luma"].append(g.mean())
        looks["burnt"].append((f.min(axis=2) > 245).mean())
    look = {k: float(np.median(v)) if v else 0.0 for k, v in looks.items()}
    m = {"file": os.path.basename(path), "fps": fps, "duration": n / fps, "n_shots": len(shots),
         "shot_median": float(np.median([s["dur"] for s in shots])) if shots else 0.0,
         "calm": calm, "blurry": blurry,
         "jolt_median": float(np.median(jolts)) if len(jolts) else 0.0,
         "jolts_per_s": len(jolts) / max(1e-6, n / fps),
         "rot_median": float(np.median(rots)) if len(rots) else 0.0,
         "rot_per_s": len(rots) / max(1e-6, n / fps),
         "zoom_in_median": float(np.median(zin)) if len(zin) else 0.0, **look}
    m.update(shake_phrases(path, rows, move, cut))
    if not deep:
        return m
    # ---- defects
    problems = []
    # flashes in the middle of a shot
    fl = quality.flash_frames(luma)
    mid_fl = [i for i in fl if all(abs(i - c) > 3 for c in bounds)]
    m["mid_shot_flashes"] = [round(rows[i]["t"], 2) for i in mid_fl]
    # black tail / black frames
    tail = 0
    for v in luma[::-1]:
        if v < 12:
            tail += 1
        else:
            break
    m["black_tail_s"] = tail / fps
    m["black_frames"] = int((luma[:n - tail] < 12).sum())
    # per shot: text, cut head, burnt, too blurry
    for s in shots:
        mids = [s["a"] + (s["b"] - s["a"]) * k // 4 for k in (1, 2, 3)]
        s["text"] = max(quality.text_score(grab(path, rows[i]["t"])) for i in mids)
        s["burnt"] = float(np.median([(fr[i + 1].min(axis=2) > 245).mean() for i in mids]))
        # the calmest frame of the shot for the subject check
        j = s["a"] + int(np.argmax(sharp[s["a"]:s["b"]]))
        s["frame"] = j + 1
        mk = subject_mask(fr[j + 1])
        s["head_cut"] = False
        if mk is not None:
            hard = mk > 0.5
            cov = hard.mean()
            if 0.03 < cov < 0.55:
                top_row = hard[:max(2, hard.shape[0] // 60)].any(axis=0).mean()
                ys = np.nonzero(hard.any(axis=1))[0]
                # subject touches the top edge on a large width and its mass is in the upper part
                upper = hard[: hard.shape[0] // 2].sum() / max(1, hard.sum())
                s["head_cut"] = bool(top_row > 0.12 and ys[0] <= 1 and upper > 0.45)
    m["shots"] = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()} for s in shots]
    m["_frames"] = fr
    return m


KEYS = [  # metric, label, unit, how to fix when too LOW, too HIGH
    ("calm", "images calmes", "%", "ajoute des mouvements entre les temps : `rock`, `push`, plus de `hit`",
     "trop figé : `zoom_settle` à chaque coupe, `rock`/`push` dans les plans, `hit` sur plus de temps"),
    ("blurry", "images floues (impacts)", "%", "shakes trop doux : `hit`/`burst` amp plus forte ou motion_blur 1.6-1.9",
     "trop d'images floues : `hit` moins souvent (pas tous les temps), amp plus faible, motion_blur ≤ 1.6"),
    ("shot_median", "durée médiane d'un plan", "s", "plans trop courts : `--cut-every` plus grand",
     "plans trop longs : `--cut-every` plus petit (couper plus souvent, sur les temps)"),
    ("jolt_median", "force d'un à-coup", "% largeur", "shakes trop mous : amp de `hit`/`burst` ×1.3",
     "shakes trop violents : amp de `hit`/`burst` ×0.75"),
    ("jolts_per_s", "à-coups par seconde", "/s", "pas assez de shakes : `hit` sur plus de temps",
     "trop de shakes : `hit` sur moins de temps"),
    ("rot_median", "rotation par à-coup", "°", "rotations trop faibles : `rot` de `hit`, `deg` de `zoom_settle`/`rock` plus grands",
     "rotations trop fortes : baisse `rot`/`deg`"),
    ("zoom_in_median", "vitesse des zooms", "%/image", "zooms trop lents : `zoom_settle` amount 1.6-1.9, sorties `zoom_transition_out`",
     "zooms trop brusques : amount plus petit ou dur plus longue"),
    ("shaken", "temps secoués après le drop", "%", "pas assez de passages secoués : plus de mesures en shake",
     "trop de shakes partout : laisse des mesures calmes (zoom lent, balancement lent) là où la musique respire"),
    ("choppy", "shakes hachés (alternance secoué/calme)", "", "",
     "les shakes doivent venir en PHRASES (des mesures entières secouées, puis calmes), pas un temps sur deux au hasard"),
    ("sat", "saturation", "", "image trop terne : `saturation` +0.1 dans l'étalonnage",
     "trop saturé : saturation de l'étalonnage plus basse (`grade` clean ou `--profile`)"),
    ("contrast", "contraste", "", "image plate : `brightcont` contrast +0.1",
     "trop contrasté / dur : contrast plus bas"),
    ("detail", "netteté / détails", "", "image molle : `sharpen` 0.15-0.2 ou médias en meilleure qualité",
     "trop accentué (sharpen) : `sharpen` plus faible"),
    ("luma", "luminosité", "", "trop sombre : `brightcont` brightness +0.05", "trop clair : brightness −0.05"),
]


def profile_from(refs):
    ms = [measure(r, deep=False) for r in refs]
    prof = {"refs": [m["file"] for m in ms], "metrics": {}}
    for k, *_ in KEYS:
        if not all(k in m for m in ms):
            continue
        v = np.array([m[k] for m in ms], float)
        prof["metrics"][k] = {"min": float(v.min()), "max": float(v.max()), "median": float(np.median(v))}
    return prof, ms


def fmt(k, v):
    if k in ("calm", "blurry", "shaken"):
        return f"{100 * v:.0f} %"
    return f"{v:.2f}" if v < 10 else f"{v:.0f}"


def review(m, prof, plan=None):
    lines, probs = [], []
    lines.append(f"# Contrôle qualité : {m['file']}  ({m['duration']:.1f} s, {m['n_shots']} plans)\n")
    if m.get("pattern"):
        lines.append(f"Shakes par temps après le drop (# secoué, . calme) : `{m['pattern']}`\n")
    if prof:
        lines.append(f"Comparé aux références : {', '.join(prof['refs'])}\n")
        lines.append("| mesure | edit | références (min – max) | verdict |\n|---|---|---|---|")
        for k, lab, unit, low, high in KEYS:
            if k not in prof["metrics"] or k not in m:
                continue
            r = prof["metrics"][k]
            v = m[k]
            span = max(r["max"] - r["min"], 0.15 * abs(r["median"]) + 1e-6)
            lo, hi = r["min"] - 0.25 * span, r["max"] + 0.25 * span
            verdict = "✅"
            if v < lo:
                verdict = "⚠ trop bas"
                probs.append(("moyen", f"{lab} {fmt(k, v)} (réf {fmt(k, r['min'])}–{fmt(k, r['max'])}) → {low}"))
            elif v > hi:
                verdict = "⚠ trop haut"
                probs.append(("moyen", f"{lab} {fmt(k, v)} (réf {fmt(k, r['min'])}–{fmt(k, r['max'])}) → {high}"))
            lines.append(f"| {lab} | {fmt(k, v)} | {fmt(k, r['min'])} – {fmt(k, r['max'])} | {verdict} |")
        lines.append("")
    for s in m.get("shots", []):
        where = f"plan {s['t0']:.2f}–{s['t1']:.2f} s"
        if s["text"] >= 1.5:
            probs.append(("bloquant", f"{where} : texte incrusté (générique / sous-titres / logo) → prends un "
                                      f"autre passage du clip (`in`), ou recadre (`crop`) pour le sortir de l'écran"))
        if s["head_cut"]:
            probs.append(("bloquant", f"{where} : le sujet touche le haut de l'image (tête coupée ?) → "
                                      f"`\"head_top\": y` ou `\"focus\": [x, y]` sur le calque, ou zoom moins fort"))
        if s["burnt"] > 0.25:
            probs.append(("moyen", f"{where} : {100 * s['burnt']:.0f} % de l'image cramée en blanc → flash moins fort "
                                   f"sur ce plan, étalonnage moins contrasté, ou image moins claire"))
        if s["blurry"] > 0.6 and s["dur"] > 0.5:
            probs.append(("moyen", f"{where} : {100 * s['blurry']:.0f} % des images floues → le plan est illisible : "
                                   f"moins de `hit` dessus, ou motion_blur plus bas"))
    if m.get("mid_shot_flashes"):
        probs.append(("moyen", f"flashs blancs au milieu d'un plan à {m['mid_shot_flashes']} s → garde les flashs "
                               f"forts pour les coupes et le drop ; sur les temps, exposition ≤ 0.3"))
    if m.get("black_tail_s", 0) > 0.2:
        probs.append(("bloquant", f"{m['black_tail_s']:.1f} s de noir à la fin → fin sur un temps fort + `tv_off`"))
    if m.get("black_frames", 0) > 3:
        probs.append(("moyen", f"{m['black_frames']} images noires dans l'edit → vérifie les trous entre calques"))
    if plan:
        beats = plan.get("beats") or []
        cuts = [s["t0"] - 1 / m["fps"] for s in m.get("shots", [])[1:]]
        if beats and cuts:
            off = [min(abs(c - b) for b in beats) for c in cuts]
            bad = [round(c, 2) for c, o in zip(cuts, off) if o > 2.5 / m["fps"]]
            lines.append(f"Coupes sur un temps (±2 images) : {len(cuts) - len(bad)}/{len(cuts)}")
            # the plan's own cuts are on beats by construction; the others are cuts INSIDE a clip
            own = [core_time for lay in plan.get("layers", []) for core_time in (lay.get("start"), lay.get("end"))
                   if isinstance(core_time, (int, float))]
            bad_own = [c for c in bad if any(abs(c - o) < 0.1 for o in own)]
            inner = [c for c in bad if c not in bad_own]
            if bad_own:
                probs.append(("moyen", f"coupes hors temps à {bad_own} s → cale `start`/`end` sur `b…`"))
            if inner:
                lines.append(f"(coupes à l'intérieur des clips sources, hors temps : {inner} s — choisis un autre "
                             f"passage `in` si elles gênent)")
    lines.append("\n## Problèmes à corriger\n")
    if not probs:
        lines.append("Aucun 👍 — compare quand même à l'œil avec les références (planche).")
    order = {"bloquant": 0, "moyen": 1}
    for lvl, txt in sorted(probs, key=lambda p: order[p[0]]):
        lines.append(f"- **{lvl}** — {txt}")
    lines.append("\n## Plans\n\n| plan | durée | flou | calme | texte | tête coupée | cramé |\n|---|---|---|---|---|---|---|")
    for s in m.get("shots", []):
        lines.append(f"| {s['t0']:.2f}–{s['t1']:.2f} | {s['dur']:.2f} s | {100 * s['blurry']:.0f} % | "
                     f"{100 * s['calm']:.0f} % | {s['text']:.1f} | {'⚠' if s['head_cut'] else '–'} | "
                     f"{100 * s['burnt']:.0f} % |")
    return "\n".join(lines), probs


def sheet(m, out):
    from PIL import Image, ImageDraw
    fr = m["_frames"]
    shots = m["shots"]
    if not shots:
        return
    tw = 220
    th = int(fr.shape[1] * tw / fr.shape[2])
    cols = min(6, len(shots))
    rows = math.ceil(len(shots) / cols)
    im = Image.new("RGB", (cols * tw, rows * (th + 34)), "black")
    d = ImageDraw.Draw(im)
    for k, s in enumerate(shots):
        x, y = (k % cols) * tw, (k // cols) * (th + 34)
        im.paste(Image.fromarray(fr[s["frame"]]).resize((tw, th)), (x, y))
        flags = []
        if s["text"] >= 1.5:
            flags.append("TEXTE")
        if s["head_cut"]:
            flags.append("TETE?")
        if s["burnt"] > 0.25:
            flags.append("CRAME")
        if s["blurry"] > 0.6:
            flags.append("FLOU")
        d.text((x + 4, y + th + 2), f"{s['t0']:.2f}s {s['dur']:.1f}s", fill="white")
        d.text((x + 4, y + th + 16), " ".join(flags) or "ok", fill=(255, 80, 80) if flags else (120, 255, 120))
    im.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    ap.add_argument("--refs", nargs="+", default=[])
    ap.add_argument("--profile")
    ap.add_argument("--save-profile")
    ap.add_argument("--plan")
    ap.add_argument("--out")
    ap.add_argument("--sheet")
    a = ap.parse_args()
    prof = None
    if a.refs:
        prof, ms = profile_from(a.refs)
        for mm in ms:
            print(f"réf {mm['file'][:28]:28s} calme {100 * mm['calm']:.0f}%  flou {100 * mm['blurry']:.0f}%  "
                  f"plan {mm['shot_median']:.2f}s  à-coup {mm['jolt_median']:.1f}%  sat {mm['sat']:.0f}  "
                  f"contraste {mm['contrast']:.0f}  détail {mm['detail']:.1f}  shakes {mm.get('pattern', '')}")
        if a.save_profile:
            json.dump(prof, open(a.save_profile, "w"), indent=1)
            print("profil ->", a.save_profile)
    elif a.profile:
        prof = json.load(open(a.profile))
    if not a.video:
        return 0
    m = measure(a.video)
    plan = json.load(open(a.plan)) if a.plan else None
    txt, probs = review(m, prof, plan)
    print(txt)
    if a.out:
        open(a.out, "w").write(txt)
    if a.sheet:
        sheet(m, a.sheet)
        print("planche ->", a.sheet)
    return 1 if any(p[0] == "bloquant" for p in probs) else 0


if __name__ == "__main__":
    sys.exit(main())
