#!/usr/bin/env python3
"""Generate a DRAFT plan in the "meme intro -> beat drop" anime edit style.

  python3 auto_plan.py --audio song.mp3 --media clip1.mp4 img2.png ... \
      --caption "SOUNDMAN BEING A PICKY EATER IN THE ANIME" --out plan.json \
      [--scene cut/img2_cutout.json] [--character perso.png] [--signature=-MONPSEUDO-] \
      [--max-duration 16] [--audio-start 0] [--intensity 1.0] [--cut-every 0] \
      [--style drop|smooth|hype] [--grade punchy|clean|dark|bw|none]

Structure (measured on the reference edits, see references/style_guide.md):
  INTRO    : 1-2 calm clips + meme caption, fade from black, slow push-in, the last
             beat before the drop accelerates into the cut (zoom-through + blur)
  DROP     : short white flash (5-6 frames) + violent hit + zoom-through landing
  BODY     : shots as long as in the refs (shorter where it shakes, longer where calm);
             transitions: hard cut / zoom-through / whip (slide + directional blur) /
             glitch (RGB split) / spin; small exposure flash on the cuts only
  SCENE    : (--scene, from cutout.py) the cut-out part sits exactly on its repainted
             background, same camera moves, and BENDS (Bend effect) on some beats
  OUTRO    : ends ON a downbeat: last hit, flash, old-TV switch-off (no black tail)
  GRADE    : contrast + saturation + sharpen + vignette (adjustment layer), levels from the profile
  PROFILE  : --profile profile.json (review_edit.py --refs ... --save-profile) sets shot length,
             share of shaken bars, shake strength and grade from the reference edits;
             default = assets/profiles/default.json (the user's reference edits)
  PHRASES  : bars of 4 beats are shaken (a jolt on EVERY beat) or calm (slow move), the busiest
             bars of the music being shaken; shots differ (hard cuts, long landings, zoom steps)
Video clips: the most usable segment (sharp, not black/white, moving) is picked
automatically ("in"), avoiding burned-in text (credits, subtitles) and passages already used. The draft is meant to be refined: edit the JSON (or ask
Claude) then run build_am_xml.py and preview_plan.py.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beatmap  # noqa: E402
import am_core as core  # noqa: E402

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp")


def media_duration(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                              "default=nw=1:nk=1", path], capture_output=True, text=True, timeout=30).stdout
        return float(out.strip())
    except Exception:
        return None


def text_track(path, dur):
    """text_score() of one frame per second (None if the detector is unavailable)."""
    try:
        import quality
    except ImportError:
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=1,scale=640:-2", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split(",")
    try:
        w0, h0 = int(probe[0]), int(probe[1])
    except (ValueError, IndexError):
        return None
    h = int(round(h0 * 640 / w0 / 2) * 2)
    n = len(raw) // (640 * h * 3)
    if not n:
        return None
    fr = np.frombuffer(raw[:n * 640 * h * 3], np.uint8).reshape(n, h, 640, 3)
    return np.array([quality.text_score(f) for f in fr])


def best_in(path, need, rate=4, avoid=()):
    """Start time of the best `need`-second window of a video: sharp, colourful,
    not a black/white frame, some motion, avoiding the very start/end."""
    dur = media_duration(path) or 0
    if dur <= need + 0.4:
        return 0.0
    w, h = 64, 64
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={rate},scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    if n < 3:
        return 0.0
    fr = np.frombuffer(raw[:n * w * h * 3], np.uint8).reshape(n, h, w, 3).astype(np.float32)
    g = fr.mean(axis=3)
    sharp = np.array([np.abs(np.diff(x, axis=0)).mean() + np.abs(np.diff(x, axis=1)).mean() for x in g])
    luma = g.mean(axis=(1, 2))
    color = (fr.max(axis=3) - fr.min(axis=3)).mean(axis=(1, 2))
    motion = np.r_[0, np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))]
    score = sharp / (sharp.max() + 1e-6) + 0.5 * color / (color.max() + 1e-6) \
        + 0.3 * np.minimum(motion / (np.median(motion) + 1e-6), 2) / 2
    score[(luma < 25) | (luma > 235)] -= 2  # black / white frames
    # burned-in text (credits, subtitles, logos): avoid those passages
    txt = text_track(path, dur)
    if txt is not None:
        idx = np.minimum((np.arange(n) / rate).astype(int), len(txt) - 1)
        score -= 1.5 * np.minimum(txt[idx], 2.0)
    win = max(1, int(round(need * rate)))
    best, best_t = -1e9, 0.0
    for i in range(0, n - win + 1):
        t = i / rate
        if t < 0.3 and n - win > 2:
            continue
        s = score[i:i + win].mean()
        if any(t < b_ and t + need > a_ for a_, b_ in avoid):   # passage already used in the edit
            s -= 3
        if s > best:
            best, best_t = s, t
    return round(min(best_t, max(0.0, dur - need - 0.05)), 2)


def load_profile(path, period):
    """Turn the references' measured profile into planning knobs."""
    if not path:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "profiles", "default.json")
        if not os.path.exists(path):
            return {}
    m = json.load(open(path)).get("metrics", {})
    med = lambda k, d: m.get(k, {}).get("median", d)  # noqa: E731
    out = {}
    sm = med("shot_median", 0)
    if sm:
        # the median shot of the refs mixes shaken (short) and calm (long) shots
        out["every"] = int(min(8, max(1, round(sm / period / 1.15))))
    if "shaken" in m:
        out["shaken"] = float(np.clip(med("shaken", 0.72), 0.4, 0.95))
    out["amp_scale"] = float(np.clip(med("jolt_median", 4.3) / 4.3, 0.6, 1.5))
    out["rot_scale"] = float(np.clip(med("rot_median", 1.6) / 1.6, 0.6, 1.5))
    sat, det = med("sat", 90), med("detail", 7.5)
    out["grade"] = [{"effect": "brightcont", "brightness": 0.0, "contrast": 0.08},
                    {"effect": "saturation", "saturation": round(float(np.clip((sat - 90) / 120, -0.25, 0.2)), 2),
                     "vib": 1.0},
                    {"effect": "sharpen", "radius": 1.2, "strength": round(float(np.clip(det / 60, 0.06, 0.2)), 2)},
                    {"effect": "vignette", "strength": 0.3, "scale": 1.4, "feather": 1.0}]
    return out


def scene_layers(info_path, s, e, W, H, beats, k, media_dir, seed=0):
    """Picture with the cut-out part repainted + the part on top at EXACTLY its place.
    Both get the same camera moves around the same pivot = the character's FACE (never
    the screen centre, which zoomed into the feet) so they never come apart; the part is
    animated with BEND (it bends like a real limb/body), never rotated."""
    import random
    rnd = random.Random(seed)
    info = json.load(open(info_path))
    base = os.path.relpath(os.path.dirname(os.path.abspath(info_path)), os.path.abspath(media_dir))
    rel = (lambda f: f if base == "." else os.path.join(base, f))  # noqa: E731
    sw, sh = info["size"]
    P = info["perso"]
    if not info.get("fond"):
        raise SystemExit(f"{info_path}: pas de fond repeint (cutout.py --no-bg ?) -> la découpe laisserait le "
                         "personnage d'origine visible derrière (fantôme). Relance cutout.py sans --no-bg.")
    face = info.get("focus") or [P["x"], P["y"] - 0.3 * P["h"]]
    sc = max(W / sw, H / sh) * 1.04
    rx, ry = max(0, sw * sc / 2 - W / 2), max(0, sh * sc / 2 - H / 2)
    # the face goes to the upper-middle of the screen (where the refs keep it)
    dx = float(np.clip((sw / 2 - face[0]) * sc, -rx, rx))
    dy = float(np.clip(0.38 * H - H / 2 + (sh / 2 - face[1]) * sc, -ry, ry))
    fx, fy = W / 2 + dx, H / 2 + dy
    piv = [round(float(np.clip(fx + (face[0] - sw / 2) * sc, 0.2 * W, 0.8 * W)), 1),
           round(float(np.clip(fy + (face[1] - sh / 2) * sc, 0.2 * H, 0.6 * H)), 1)]
    px, py = fx + (P["x"] - sw / 2) * sc, fy + (P["y"] - sh / 2) * sc
    is_part = info.get("part", False)
    origin = info.get("bend_origin", "bottom")
    fond = {"type": "image", "src": rel(info["fond"]), "label": "SCENE FOND",
            "start": s, "end": e, "size": [round(sw * sc, 1), round(sh * sc, 1)], "x": round(fx, 1),
            "y": round(fy, 1), "pivot": piv, "motion_blur": 1.4, "anim": [], "_source": rel(info["source"]),
            "note": "image d'origine avec la partie découpée REPEINTE (cutout.py) : quand la partie se plie, "
                    "on voit le décor repeint derrière, pas un trou"}
    fx_list = []
    amp = (22 if is_part else 10) * k
    sgn = 1 if rnd.random() < 0.5 else -1
    for i, b in enumerate([b for b in beats if s + 0.1 < b < e - 0.25]):
        if i % 2 == 1 and rnd.random() < 0.6:
            continue  # not on every beat: irregular, like a real gesture
        ang = round(sgn * amp * rnd.uniform(0.7, 1.0), 1)
        fx_list.append({"p": "bend", "at": b, "angle": ang, "dur": 0.22, "back": 0.32,
                        "start": 0.0 if is_part else 0.35, "origin": origin})
        sgn = -sgn
    perso = {"type": "image", "src": rel(P["file"]), "label": "SCENE " + ("PARTIE" if is_part else "PERSO"),
             "start": s, "end": e, "size": [round(P["w"] * sc, 1), round(P["h"] * sc, 1)], "x": round(px, 1),
             "y": round(py, 1), "fit": "none", "pivot": piv, "anim": [], "fx": fx_list,
             "motion_blur": 1.4, "mirror_edges": False,
             "note": "découpe précise (cutout.py) posée EXACTEMENT sur sa place, même taille, mêmes mouvements de "
                     "caméra que le décor. Animation = effet BEND (Plier), côté fixe = "
                     f"{dict(bottom='bas', top='haut', left='gauche', right='droite')[origin]} (l'articulation) : "
                     "elle se plie comme un vrai membre au lieu de tourner comme un morceau collé."}
    return [fond, perso]


INSET_LEAD = core.INSET_LEAD
STRIP_DUR = core.STRIP_DUR
inset_layer = core.make_inset


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--media", nargs="+", required=True, help="clips/images in order (relative to --media-dir)")
    ap.add_argument("--media-dir", default=".")
    ap.add_argument("--caption", default="")
    ap.add_argument("--scene", action="append", default=[],
                    help="<name>_cutout.json from cutout.py: character pops out of its repainted background")
    ap.add_argument("--character", action="append", default=[], help="PNG cutout(s) to float over the body")
    ap.add_argument("--signature", default="", help="small watermark text at the bottom (use --signature=-X-)")
    ap.add_argument("--out", default="plan.json")
    ap.add_argument("--title", default="Edit")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--max-duration", type=float, default=16.0)
    ap.add_argument("--audio-start", type=float, default=0.0, help="start of the music excerpt (s)")
    ap.add_argument("--cut-every", type=int, default=0, help="beats per shot after the drop (0 = auto ~2 s)")
    ap.add_argument("--intensity", type=float, default=1.0, help="0.5 soft .. 1.5 very aggressive")
    ap.add_argument("--style", choices=["drop", "smooth", "hype"], default="drop")
    ap.add_argument("--grade", default=None, help="punchy|clean|dark|bw|none (default: from --profile, else punchy)")
    ap.add_argument("--seed", type=int, default=7, help="variation of the camera moves (change it for another draft)")
    ap.add_argument("--profile", help="profile.json of the reference edits (review_edit.py --refs ... --save-profile): "
                                      "shot length, share of shaken bars, shake strength and grade follow the refs")
    a = ap.parse_args()

    apath = os.path.join(a.media_dir, a.audio)
    full = media_duration(apath) or a.max_duration
    end = min(full, a.audio_start + a.max_duration)
    bm = beatmap.analyze(apath, a.audio_start, end)
    shift = lambda arr: [round(t - a.audio_start, 3) for t in arr if a.audio_start <= t <= end]  # noqa: E731
    beats, hits, downs = shift(bm["beats"]), shift(bm["hits"]), shift(bm["downbeats"])
    bpm = bm["bpm"]
    period = 60.0 / bpm
    dur0 = round(end - a.audio_start, 3)
    drop = (bm["drop"] - a.audio_start) if bm["drop"] is not None else None
    if drop is None or drop < 1.5 or drop > dur0 - 3:
        target = dur0 * 0.3
        drop = min(downs or beats, key=lambda t: abs(t - target))
    drop = round(drop, 3)
    # end ON a downbeat (+ the TV switch-off), never a black tail
    tail = 0.35
    cands = [d for d in (downs or beats) if drop + 3 < d <= dur0 - tail]
    last = cands[-1] if cands else dur0 - tail
    dur = round(last + tail, 3)
    beats = [b for b in beats if b <= dur]
    hits = [h for h in hits if h <= dur]
    downs = [d for d in downs if d <= dur]

    k = a.intensity
    prof = load_profile(a.profile, period)
    every = a.cut_every or prof.get("every") or int(min(4, max(2, round(2.0 / period))))
    if a.style == "smooth":
        every *= 2
    if a.style == "hype":
        every = max(1, every // 2)
    impact_step = 1 if bpm < 145 else 2
    if a.style == "smooth":
        impact_step *= 2
    W, H = a.width, a.height
    media = list(a.media)
    kind = lambda m: "video" if m.lower().endswith(VIDEO_EXT) else "image"  # noqa: E731

    plan = {"title": a.title, "fps": a.fps, "width": W, "height": H, "duration": dur,
            "audio": a.audio, "audio_start": a.audio_start, "bpm": bpm, "drop": drop,
            "beats": beats, "hits": hits, "downbeats": downs,
            "bookmarks": [drop] + [b for b in beats if b > drop][::impact_step],
            "layers": [], "camera": [], "fx": []}
    if a.grade is None:
        plan["grade"] = prof.get("grade") or "punchy"
    elif a.grade != "none":
        plan["grade"] = a.grade
    L = plan["layers"]

    used = {}

    def add_media(m, s, e, label, anim, mb=1.3):
        lay = {"type": kind(m), "src": m, "label": f"{label} - {m}", "start": round(s, 3), "end": round(e, 3),
               "anim": anim, "motion_blur": mb}
        if lay["type"] == "video":
            lay["in"] = best_in(os.path.join(a.media_dir, m), e - s, avoid=used.get(m, []))
            used.setdefault(m, []).append((lay["in"], lay["in"] + e - s))
        L.append(lay)
        return lay

    # ---------------- INTRO
    intro_clips = 2 if drop > 5 and len(media) > 2 else 1
    mi = 0
    intro_cuts = [0.0]
    if intro_clips == 2:
        mid = min(downs or beats, key=lambda t: abs(t - drop / 2)) if (downs or beats) else drop / 2
        intro_cuts.append(round(mid, 3))
    intro_cuts.append(drop)
    for i in range(len(intro_cuts) - 1):
        s, e = intro_cuts[i], intro_cuts[i + 1]
        m = media[mi % len(media)]
        mi += 1
        anim = [{"p": "zoom_in", "start": s, "end": e - 0.25, "amount": round(1.0 + 0.07 * k, 3)}]
        if i == 0:
            anim.append({"p": "fade_in", "at": 0, "dur": 0.3})
        else:
            anim.append({"p": "zoom_transition_in", "at": s, "amount": 1.25, "dur": 0.22})
            plan["camera"].append({"p": "hit", "at": s, "amp": round(35 * k), "rot": round(2.5 * k, 1),
                                   "dur": 0.17, "zoom": 1.0})
        if i == len(intro_cuts) - 2:
            # build-up: accelerate into the drop
            anim.append({"p": "zoom_transition_out", "at": e, "amount": round(1.0 + 0.7 * k, 2), "dur": 0.28})
        add_media(m, s, e, f"INTRO {i + 1}", anim, 1.6)
    plan["fx"].append({"p": "blur_out", "at": drop, "dur": 0.22, "strength": 0.25})
    plan["fx"].append({"p": "rgb", "at": drop - 0.12, "dur": 0.12, "strength": round(0.08 * k, 3)})
    L_caption = None
    if a.caption:
        L_caption = {"type": "text", "text": a.caption.upper(), "label": "CAPTION", "start": 0.0,
                     "end": drop, "y": round(H * 0.64), "size": 60, "weight": 800, "wrap": int(W * 0.82),
                     "font": "Montserrat", "outline": 6, "color": "#ffffffff",
                     "anim": [{"p": "pop_in", "at": 0.12, "dur": 0.3}],
                     "motion_blur": None,
                     "style_note": "blanc, gras, contour noir 6-8 px + ombre portée douce (Bordure & Ombre)"}

    # ---------------- BODY (after drop)
    # Measured on the reference edits (motion_curves.py / review_edit.py):
    #  * shakes come in PHRASES: whole bars shaken on every beat, then whole bars calm, the
    #    busy parts of the music being shaken (never a random beat out of two);
    #  * calm bars = longer shots with slow moves (long landing, slow rock, slow push);
    #  * landings are LONG: zoomed 140-190 % + tilted, settling over most of the shot;
    #  * staircase zooms (one step per beat that holds), pushes, rocking;
    #  * cuts are often HARD (no zoom spike); zoom-through / whip / glitch / spin only sometimes.
    import random
    rnd = random.Random(a.seed)
    body_beats = [b for b in beats if b >= drop - 0.02]
    acc = dict(zip(bm["beats"], bm.get("beat_accent") or []))
    busy = dict(zip(bm["beats"], bm.get("beat_busy") or []))
    accent = lambda b: acc.get(round(b + a.audio_start, 3), 1.0)  # noqa: E731
    busyness = lambda b: busy.get(round(b + a.audio_start, 3), 0.5)  # noqa: E731
    # bars of 4 beats from the drop -> shaken or calm
    bars = [body_beats[i:i + 4] for i in range(0, len(body_beats), 4)]
    bars = [br for br in bars if br and br[0] < last - 0.05]
    target = prof.get("shaken", 0.72)
    nshake = max(1, int(round(target * len(bars))))
    score = [np.mean([busyness(b) for b in br]) + rnd.uniform(0, 0.12) for br in bars]
    order = sorted(range(len(bars)), key=lambda j: -score[j])
    shaken_bars = set(order[:nshake]) | {0}            # the drop bar always explodes
    if len(bars) >= 4 and len(shaken_bars) == len(bars):
        shaken_bars.discard(next(j for j in reversed(order) if j != 0))   # always at least one breath
    bar_of = {}
    for j, br in enumerate(bars):
        for b in br:
            bar_of[b] = j
    is_shaken = lambda b: bar_of.get(b, len(bars) - 1) in shaken_bars  # noqa: E731
    # cuts: dense where it shakes, longer shots where it is calm
    cuts = [drop]
    i = 0
    while True:
        b0 = body_beats[i]
        step = every if is_shaken(b0) else max(every + 1, int(round(every * 1.75)))
        i += step
        if i >= len(body_beats) or body_beats[i] >= last - 0.9:
            break
        cuts.append(round(body_beats[i], 3))
    cuts.append(dur)
    # inset = the next shot appears as a small box that grows then fills the screen (refs);
    # strip = the next shot opens from a thin vertical strip in the middle
    TRANS = [("cut", 0.30), ("zoom", 0.22), ("inset", 0.16), ("strip", 0.06), ("whip_left", 0.07),
             ("whip_right", 0.07), ("whip_up", 0.05), ("glitch", 0.05), ("spin", 0.03)]
    if a.style == "smooth":
        TRANS = [("cut", 0.3), ("zoom", 0.4), ("whip_left", 0.15), ("whip_right", 0.15)]
    def pick_transition(prev):
        opts = [(t, w) for t, w in TRANS if t != prev or t == "cut"]
        r, acc_w = rnd.random() * sum(w for _, w in opts), 0.0
        for t, w in opts:
            acc_w += w
            if r <= acc_w:
                return t
        return opts[-1][0]
    trans = ["drop"]
    for j in range(len(cuts) - 2):
        t_ = pick_transition(trans[-1])
        if t_ == "inset" and cuts[j + 1] - cuts[j] < INSET_LEAD + 0.35:
            t_ = "cut"          # the box needs time to grow over the previous shot
        trans.append(t_)
    trans.append("end")
    F = 1.0 / plan["fps"]
    prev_shot = []
    WHIP = {"whip_left": ("right", "left", 0), "whip_right": ("left", "right", 0), "whip_up": ("bottom", "top", 90)}
    scenes = list(a.scene)
    scene_shot = 1 if len(cuts) > 2 else 0
    last_recipe = None
    tilt_sign = 1 if rnd.random() < 0.5 else -1
    jk, rk = prof.get("amp_scale", 1.0) * k, prof.get("rot_scale", 1.0) * k
    for i in range(len(cuts) - 1):
        s, e = cuts[i], cuts[i + 1]
        sb = [b for b in body_beats if s - 0.02 <= b < e - 0.05]
        shaken = is_shaken(sb[0]) if sb else True
        tr, nxt = trans[i], trans[i + 1]
        if scenes and i >= scene_shot:
            shot = scene_layers(scenes.pop(0), s, e, W, H, body_beats, k, a.media_dir, seed=a.seed + i)
            L.extend(shot)
        else:
            m = media[mi % len(media)]
            mi += 1
            shot = [add_media(m, s, e, f"PLAN {i + 1}", [])]
        if tr == "inset":
            L.append(inset_layer(shot, s, W, H, F))
        elif tr == "strip":
            for lay in prev_shot:          # the previous shot stays visible at the sides
                lay["end"] = round(lay["end"] + STRIP_DUR, 3)
        prev_shot = shot
        moves, fxs = [], []
        tilt_sign = -tilt_sign
        long_land = round(min(1.6, max(0.5, (e - s) * rnd.uniform(0.6, 0.85))), 2)
        # --- landing (incoming)
        if tr == "drop" or tr == "zoom" or (tr == "cut" and rnd.random() < 0.45):
            moves.append({"p": "zoom_settle", "at": s, "amount": round(1.0 + rnd.uniform(0.45, 0.85) * k, 2),
                          "deg": round(tilt_sign * rnd.uniform(6, 13) * rk, 1), "dur": long_land})
        elif tr in WHIP:
            frm, _, ang = WHIP[tr]
            moves.append({"p": "slide_in", "at": s, "frm": frm, "dur": 0.16})
            fxs.append({"p": "dblur", "at": s, "dur": 0.16, "strength": 0.18, "angle": ang})
        elif tr == "spin":
            moves.append({"p": "zoom_settle", "at": s, "amount": round(1.0 + 0.45 * k, 2),
                          "deg": round(tilt_sign * 70, 1), "dur": min(0.7, long_land)})
        elif tr == "glitch":
            moves.append({"p": "zoom_settle", "at": s, "amount": round(1.0 + 0.3 * k, 2), "deg": 0, "dur": 0.35})
        elif tr == "strip":
            moves.append({"p": "keys", "prop": "scale", "keys": [[s, [0.04, 1.0]], [s + STRIP_DUR, [1.0, 1.0], "expo_out"]]})
            fxs.append({"p": "dblur", "at": s, "dur": STRIP_DUR, "strength": 0.14, "angle": 0})
        landed = any(mv["p"] == "zoom_settle" for mv in moves)
        # --- inside the shot: shaken shots get steps / push / rock, calm shots a slow move
        exit_t = e - (0.45 if nxt == "zoom" else 0.15)
        if shaken:
            recipes = ["steps", "push", "rock", "steps_rock", "none"] if len(sb) >= 3 else ["push", "none"]
        else:
            recipes = ["slow_rock", "slow_push", "drift"]
        recipe = rnd.choice([r for r in recipes if r != last_recipe] or recipes)
        last_recipe = recipe
        first = 2 if landed else 1          # let a landing finish before stacking moves
        if recipe in ("steps", "steps_rock") and len(sb) > first:
            st = [b for b in sb[first:] if b < exit_t - 0.1]
            if st:
                moves.append({"p": "zoom_steps", "beats": st, "step": round(rnd.uniform(0.05, 0.08) * k, 3),
                              "deg": round(rnd.uniform(0, 3) * rk, 1)})
        if recipe == "push" and len(sb) > first:
            moves.append({"p": "push", "at": sb[first], "amount": round(1.0 + rnd.uniform(0.12, 0.2) * k, 3),
                          "deg": round(rnd.choice([-1, 1]) * rnd.uniform(0, 5) * rk, 1)})
        if recipe in ("rock", "steps_rock") and len(sb) > first:
            rs = sb[first]
            if exit_t - rs > 0.3:
                moves.append({"p": "rock", "start": rs, "end": round(exit_t, 3), "beats": [b for b in sb if b >= rs],
                              "deg": round(rnd.uniform(4, 7) * rk, 1), "zoom": round(0.1 * k, 3), "seed": a.seed + i})
        if recipe == "slow_rock" and exit_t - s > 0.6:
            moves.append({"p": "rock", "start": s, "end": round(exit_t, 3), "beats": sb[::2] or None,
                          "deg": round(rnd.uniform(3, 6) * rk, 1), "zoom": round(0.06 * k, 3), "seed": a.seed + i})
        if recipe == "slow_push":
            moves.append({"p": "push", "at": s + 0.05, "amount": round(1.0 + rnd.uniform(0.08, 0.14) * k, 3),
                          "dur": round(max(0.6, e - s - 0.3), 2), "ease": "inout"})
        if recipe == "drift" or recipe == "none":
            moves.append({"p": "drift", "start": s, "end": e, "dx": rnd.choice([-1, 1]) * 14,
                          "dy": rnd.choice([-1, 1]) * 18})
        # --- exit (outgoing)
        if nxt == "zoom":
            moves.append({"p": "zoom_transition_out", "at": e, "amount": round(1.0 + rnd.uniform(0.5, 0.7) * k, 2),
                          "dur": 0.4})
        elif nxt in WHIP:
            _, to, ang = WHIP[nxt]
            moves.append({"p": "slide_out", "at": e, "to": to, "dur": 0.14})
        elif nxt == "spin":
            moves.append({"p": "spin_out", "at": e, "deg": 60, "amount": 1.3, "dur": 0.16})
        elif nxt == "inset":
            pass                           # the outgoing shot keeps playing under the growing box
        elif nxt == "glitch":
            plan["fx"].append({"p": "glitch", "at": e, "dur": 0.16, "mag": round(220 * k)})
            plan["fx"].append({"p": "rgb", "at": e, "dur": 0.2, "strength": round(0.1 * k, 3)})
        for lay in shot:   # same moves on every layer of the shot (scene: background + part stay glued)
            lay.setdefault("anim", []).extend(json.loads(json.dumps(moves)))
            if fxs:
                lay.setdefault("fx", []).extend(json.loads(json.dumps(fxs)))

    # ---------------- shakes: every beat of a shaken bar, strength = the beat's accent
    for b in body_beats[::impact_step]:
        if b > last + 0.01:
            break
        on_cut = any(abs(b - c) < 0.02 for c in cuts[:-1])
        ac = accent(b)
        if is_shaken(b):
            if on_cut:
                plan["camera"].append({"p": "burst", "at": b, "amp": round(rnd.uniform(85, 110) * jk),
                                       "rot": round(rnd.uniform(2.4, 3.4) * rk, 1), "dur": 0.2})
            else:
                strong = b in downs or ac > 0.8
                # every beat of a shaken bar must REALLY shake (refs: no weak beat in a run)
                amp = (rnd.uniform(75, 95) if strong else rnd.uniform(55, 70)) * (0.85 + 0.15 * ac)
                plan["camera"].append({"p": "hit", "at": b, "amp": round(amp * jk),
                                       "rot": round((1.5 if strong else 1.0) * rk, 1),
                                       "dur": 0.17 if strong else 0.13, "zoom": 1.0})
        elif on_cut and rnd.random() < 0.5:
            plan["camera"].append({"p": "hit", "at": b, "amp": round(45 * jk), "rot": round(2 * rk, 1),
                                   "dur": 0.13, "zoom": 1.0})
    # flashes only on cuts of the shaken parts (a flash in the middle of a shot looks like a bug)
    for c in cuts[1:-1]:
        if is_shaken(min(body_beats, key=lambda b: abs(b - c))):
            plan["fx"].append({"p": "flash", "at": c, "dur": 0.1, "strength": round(0.35 * k, 2)})
    plan["_phrases"] = "".join("#" if j in shaken_bars else "." for j in range(len(bars)))

    # ---------------- DROP
    plan["fx"].append({"p": "flash", "at": drop, "dur": 0.2, "strength": round(1.0 * k, 2)})
    plan["fx"].append({"p": "rgb", "at": drop, "dur": 0.2, "strength": round(0.12 * k, 3)})
    plan["fx"].append({"p": "zoomblur", "at": drop, "dur": 0.2, "strength": 0.06})

    # ---------------- floating characters (plain PNG cutouts)
    for ci, ch in enumerate(a.character):
        s = cuts[min(1 + ci, len(cuts) - 2)] if len(cuts) > 2 else drop
        e = min(last, s + every * period * 2)
        anim = [{"p": "pop_in", "at": s, "dur": 0.3}, {"p": "float", "start": s + 0.3, "end": e, "amp": 12},
                {"p": "breathe", "start": s + 0.3, "end": e}]
        for b in body_beats:
            if s + 0.35 < b < e - 0.2:
                anim.append({"p": "squash", "at": b, "amount": round(0.08 * k, 3), "dur": 0.3})
        anim.append({"p": "pop_out", "at": e, "dur": 0.2})
        L.append({"type": "image", "src": ch, "label": f"PERSO {ci + 1}", "fit": "contain", "scale": 0.8,
                  "y": round(H * 0.58), "start": s, "end": e, "anim": anim, "motion_blur": 1.2,
                  "mirror_edges": False, "no_camera": True,
                  "note": "PNG détouré (cutout.py). Ajoute un Contour/Glow dans l'app pour le style 'aura'."})

    # ---------------- OUTRO: last hit on the downbeat, flash, TV off
    plan["fx"].append({"p": "flash", "at": round(last, 3), "dur": 0.1, "strength": round(1.2 * k, 2)})
    for lay in L:
        if lay["type"] in ("image", "video") and lay["end"] >= dur - 1e-3:
            lay["anim"].append({"p": "tv_off", "at": dur, "dur": tail - 0.02})
    if L_caption:
        L.append(L_caption)
    if a.signature:
        L.append({"type": "text", "text": a.signature, "label": "SIGNATURE", "start": 0, "end": dur,
                  "y": round(H * 0.93), "size": 30, "weight": 600, "opacity": 0.55, "motion_blur": None})
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
    print(f"plan -> {a.out}  | {dur:.2f}s (fin sur le temps fort {last:.2f}s), BPM {bpm}, drop {drop:.2f}s, "
          f"{len(cuts) - 1} plans après le drop (1 toutes les {every} temps), "
          f"{len(plan['camera'])} mouvements caméra, {len(plan['fx'])} effets FX")


if __name__ == "__main__":
    main()
