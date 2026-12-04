#!/usr/bin/env python3
"""Generate a DRAFT plan in the "meme intro -> beat drop" anime edit style.

  python3 auto_plan.py --audio song.mp3 --media clip1.mp4 img2.png ... \
      --caption "SOUNDMAN BEING A PICKY EATER IN THE ANIME" --out plan.json \
      [--max-duration 16] [--audio-start 0] [--character perso.png] [--signature "-MONPSEUDO-"]
      [--intensity 1.0] [--cut-every 2] [--fps 30] [--style drop|smooth|hype]

Structure produced (see references/style_guide.md):
  INTRO   : 1-2 calm clips + meme caption, fade from black, slow push-in
  PRE-DROP: zoom/blur build-up into the drop
  DROP    : white flash + impact + glitch transition
  BODY    : a new clip every N beats with alternating transitions
            (zoom-through, whip slide, glitch, spin), an impact (zoom punch +
            shake + directional blur) on every beat / hit, flash on bar starts
  OUTRO   : last impact, white flash, old-TV switch-off to black
The draft is meant to be refined: edit the JSON (or ask Claude) then run
build_am_xml.py and preview_plan.py.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beatmap  # noqa: E402

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp")


def media_duration(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                              "default=nw=1:nk=1", path], capture_output=True, text=True, timeout=30).stdout
        return float(out.strip())
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--media", nargs="+", required=True, help="clips/images in order (relative to --media-dir)")
    ap.add_argument("--media-dir", default=".")
    ap.add_argument("--caption", default="")
    ap.add_argument("--character", action="append", default=[], help="PNG cutout(s) of a character to animate on top")
    ap.add_argument("--signature", default="", help="small watermark text at the bottom")
    ap.add_argument("--out", default="plan.json")
    ap.add_argument("--title", default="Edit")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--max-duration", type=float, default=16.0)
    ap.add_argument("--audio-start", type=float, default=0.0, help="start of the music excerpt (s)")
    ap.add_argument("--cut-every", type=int, default=0, help="beats per clip after the drop (0 = auto)")
    ap.add_argument("--intensity", type=float, default=1.0, help="0.5 soft .. 1.5 very aggressive")
    ap.add_argument("--style", choices=["drop", "smooth", "hype"], default="drop")
    a = ap.parse_args()

    apath = os.path.join(a.media_dir, a.audio)
    full = media_duration(apath) or a.max_duration
    end = min(full, a.audio_start + a.max_duration)
    bm = beatmap.analyze(apath, a.audio_start, end)
    shift = lambda arr: [round(t - a.audio_start, 3) for t in arr if a.audio_start <= t <= end]  # noqa: E731
    beats, hits, downs = shift(bm["beats"]), shift(bm["hits"]), shift(bm["downbeats"])
    dur = round(end - a.audio_start, 3)
    bpm = bm["bpm"]
    drop = (bm["drop"] - a.audio_start) if bm["drop"] is not None else None
    if drop is None or drop < 1.5 or drop > dur - 3:
        # no clear drop: use the downbeat closest to 30% of the excerpt
        target = dur * 0.3
        drop = min(downs or beats, key=lambda t: abs(t - target))
    k = a.intensity
    every = a.cut_every or (2 if bpm < 135 else 4)
    if a.style == "smooth":
        every *= 2
    impact_step = 1 if bpm < 140 else 2
    if a.style == "smooth":
        impact_step *= 2
    W, H = a.width, a.height

    media = list(a.media)
    kind = lambda m: "video" if m.lower().endswith(VIDEO_EXT) else "image"  # noqa: E731

    plan = {"title": a.title, "fps": a.fps, "width": W, "height": H, "duration": dur,
            "audio": a.audio, "audio_start": a.audio_start, "bpm": bpm, "drop": round(drop, 3),
            "beats": beats, "hits": hits, "downbeats": downs,
            "bookmarks": [round(drop, 3)] + [b for b in beats if b > drop][::impact_step],
            "layers": [], "camera": [], "fx": []}
    L = plan["layers"]

    # ---------------- INTRO
    intro_clips = 2 if drop > 5 and len(media) > 2 else 1
    mi = 0
    intro_cuts = [0.0]
    if intro_clips == 2:
        mid = min(downs or beats, key=lambda t: abs(t - drop / 2)) if (downs or beats) else drop / 2
        intro_cuts.append(round(mid, 3))
    intro_cuts.append(round(drop, 3))
    for i in range(len(intro_cuts) - 1):
        s, e = intro_cuts[i], intro_cuts[i + 1]
        m = media[mi % len(media)]
        mi += 1
        anim = [{"p": "zoom_in", "start": s, "end": e, "amount": 1.0 + 0.08 * k}]
        if i == 0:
            anim.append({"p": "fade_in", "at": 0, "dur": 0.35})
        else:
            anim.append({"p": "zoom_transition_in", "at": s, "amount": 1.15, "dur": 0.25})
        if i == len(intro_cuts) - 2:
            anim.append({"p": "zoom_transition_out", "at": e, "amount": 1.0 + 0.6 * k, "dur": 0.3})
        L.append({"type": kind(m), "src": m, "label": f"INTRO {i + 1} - {m}", "start": s, "end": e,
                  "anim": anim, "motion_blur": 1.6})
    if a.caption:
        L_caption = {"type": "text", "text": a.caption.upper(), "label": "CAPTION", "start": 0.0,
                     "end": round(drop, 3), "y": round(H * 0.62), "size": 62, "weight": 800,
                     "font": "Montserrat", "outline": 6, "color": "#ffffffff",
                     "anim": [{"p": "fade_in", "at": 0.15, "dur": 0.3}],
                     "motion_blur": None,
                     "style_note": "blanc, gras, contour noir 6-8 px + ombre portée douce (Bordure & Ombre)"}
    else:
        L_caption = None

    # ---------------- BODY (after drop)
    body_beats = [b for b in beats if b >= drop - 0.02]
    outro_at = dur - 0.45
    cuts = [round(drop, 3)]
    for i, b in enumerate(body_beats):
        if i and i % every == 0 and b < outro_at - 0.8:
            cuts.append(round(b, 3))
    cuts.append(round(dur, 3))
    transitions = ["zoom", "slide_left", "glitch", "slide_right", "zoom", "spin", "slide_up", "glitch"]
    if a.style == "smooth":
        transitions = ["zoom", "slide_left", "zoom", "slide_right"]
    for i in range(len(cuts) - 1):
        s, e = cuts[i], cuts[i + 1]
        m = media[mi % len(media)]
        mi += 1
        anim = []
        tr = "drop" if i == 0 else transitions[(i - 1) % len(transitions)]
        nxt = transitions[i % len(transitions)] if i < len(cuts) - 2 else "end"
        # incoming transition
        if tr in ("drop", "zoom"):
            anim.append({"p": "zoom_transition_in", "at": s, "amount": 1.0 + 0.7 * k, "dur": 0.3})
        elif tr.startswith("slide"):
            frm = {"slide_left": "right", "slide_right": "left", "slide_up": "bottom"}[tr]
            anim.append({"p": "slide_in", "at": s, "frm": frm, "dur": 0.28})
        elif tr == "spin":
            anim.append({"p": "spin_in", "at": s, "deg": -120, "amount": 0.6, "dur": 0.35})
        # outgoing transition
        if nxt == "zoom":
            anim.append({"p": "zoom_transition_out", "at": e, "amount": 1.0 + 0.6 * k, "dur": 0.22})
        elif nxt.startswith("slide"):
            to = {"slide_left": "left", "slide_right": "right", "slide_up": "top"}[nxt]
            anim.append({"p": "slide_out", "at": e, "to": to, "dur": 0.22})
        elif nxt == "spin":
            anim.append({"p": "spin_out", "at": e, "deg": 90, "amount": 1.4, "dur": 0.25})
        # slow drift inside the shot so it never looks static
        anim.append({"p": "drift", "start": s, "end": e, "dx": 0, "dy": -25 if i % 2 else 25})
        L.append({"type": kind(m), "src": m, "label": f"CLIP {i + 1} - {m}", "start": s, "end": e,
                  "anim": anim, "motion_blur": 1.8})
        if nxt == "glitch":
            plan["fx"].append({"p": "glitch", "at": e, "dur": 0.25, "mag": round(260 * k)})
            plan["fx"].append({"p": "rgb", "at": e, "dur": 0.25, "strength": 0.12 * k})

    # ---------------- impacts on the beat (camera = every clip on screen)
    for j, b in enumerate(body_beats[::impact_step]):
        if b > outro_at - 0.1:
            break
        on_cut = any(abs(b - c) < 0.02 for c in cuts)
        if not on_cut:
            plan["camera"].append({"p": "zoom_punch", "at": b, "amount": round(1.0 + 0.14 * k, 3), "dur": 0.3})
        plan["camera"].append({"p": "shake", "at": b, "dur": 0.3, "amp": round(22 * k), "rot": round(2 * k, 2)})
        plan["fx"].append({"p": "dblur", "at": b, "dur": 0.18, "strength": round(0.14 * k, 3), "angle": 0})
    for d in downs:
        if drop + 0.1 < d < outro_at - 0.2:
            plan["fx"].append({"p": "flash", "at": d, "dur": 0.22, "strength": round(0.45 * k, 2)})

    # ---------------- DROP
    plan["fx"].append({"p": "flash", "at": drop, "dur": 0.35, "strength": round(1.2 * k, 2)})
    plan["fx"].append({"p": "glitch", "at": drop, "dur": 0.3, "mag": round(320 * k)})
    plan["fx"].append({"p": "zoomblur", "at": drop, "dur": 0.3, "strength": 0.09})
    plan["fx"].append({"p": "blur_out", "at": drop, "dur": 0.25, "strength": 0.35})
    plan["fx"].append({"p": "blur_in", "at": drop, "dur": 0.2, "strength": 0.35})

    # ---------------- characters (cutouts) pop over the body
    for ci, ch in enumerate(a.character):
        s = cuts[min(1 + ci, len(cuts) - 2)] if len(cuts) > 2 else drop
        e = min(dur - 0.45, s + every * 60 / bpm * 2)
        anim = [{"p": "pop_in", "at": s, "dur": 0.35}, {"p": "float", "start": s + 0.35, "end": e, "amp": 12},
                {"p": "breathe", "start": s + 0.35, "end": e}]
        for b in body_beats:
            if s + 0.4 < b < e - 0.2:
                anim.append({"p": "squash", "at": b, "amount": 0.08 * k, "dur": 0.3})
        anim.append({"p": "pop_out", "at": e, "dur": 0.2})
        L.append({"type": "image", "src": ch, "label": f"PERSO {ci + 1}", "fit": "contain", "scale": 0.8,
                  "y": round(H * 0.58), "start": s, "end": e, "anim": anim, "motion_blur": 1.2,
                  "mirror_edges": False, "no_camera": True,
                  "note": "PNG détouré. Ajoute un Glow/Contour lumineux dans l'app pour le style 'aura'."})

    # ---------------- OUTRO: flash + TV off
    plan["fx"].append({"p": "flash", "at": round(outro_at, 3), "dur": 0.15, "strength": round(1.4 * k, 2)})
    for lay in L:
        if lay["type"] in ("image", "video") and lay["end"] >= dur - 1e-3 and not lay.get("no_camera"):
            lay["anim"].append({"p": "tv_off", "at": round(dur - 0.05, 3), "dur": 0.4})
    if L_caption:
        L.append(L_caption)
    if a.signature:
        L.append({"type": "text", "text": a.signature, "label": "SIGNATURE", "start": 0, "end": dur,
                  "y": round(H * 0.93), "size": 30, "weight": 600, "opacity": 0.55, "motion_blur": None})
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
    print(f"plan -> {a.out}  | {dur:.1f}s, BPM {bpm}, drop {drop:.2f}s, {len(cuts) - 1} plans après le drop, "
          f"{len(plan['camera'])} mouvements caméra, {len(plan['fx'])} effets FX")


if __name__ == "__main__":
    main()
