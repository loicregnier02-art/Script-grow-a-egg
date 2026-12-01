"""Key poses (hand-set) for the frame-by-frame punch, then one Krita batch drawing every frame."""
import json, math, sys
sys.path.insert(0, '.')
import stroke_rig as S

E, V = S.load()
# --- Enzo keys (degrees / px). bu/bf = punching (back) arm; fu/ff = guard arm; bt/bs/ft/fs legs
def arm_angles(rig, side, tor, up_dir, fore_dir):
    """Key-pose helper: world directions (deg, screen) for upper arm / forearm -> rig params."""
    J = rig.J; S_, E_, W_ = (side + "S", side + "E", side + "W")
    a_up = S.ang(S.sub(J[E_], J[S_])); a_fo = S.ang(S.sub(J[W_], J[E_]))
    a1 = up_dir - a_up - tor; a2 = fore_dir - a_fo - tor - a1
    return a1, a2
TOR = 9 + 6
fu, ff = arm_angles(E, "F", TOR, -12, -6)          # lead arm straight at the jaw
bu, bf = arm_angles(E, "B", TOR, 75, -95)           # rear fist chambered at the chin
PUNCH = dict(dx=0, dy=8, r0=9, rs=6, fu=fu, ff=ff, bu=bu, bf=bf, ft=-24, fs=18, bt=20, bs=-10, rh=-2)
# solve the lunge so the fist lands on Vito's jaw (key-pose placement, like aligning a key on the layout)
jaw = (V.J["H"][0] - 36, V.J["H"][1] + 44)
_, X = E.deform(PUNCH); PUNCH["dx"] = jaw[0] - X["FW"][0] - 6; PUNCH["dy"] += jaw[1] - X["FW"][1]
ENZO = [(0, {}, "io"),
        (10, dict(dx=-14, dy=18, r0=-6, rs=-8, fu=22, ff=-18, bu=6, bf=4, ft=8, fs=-14, bt=-8, bs=12, rh=6), "io"),       # anticipation
        (15, dict(dx=-20, dy=22, r0=-7, rs=-10, fu=30, ff=-24, bu=8, bf=6, ft=10, fs=-16, bt=-10, bs=14, rh=7), "snap"),  # hold, max coil
        (19, PUNCH, "out"),                                                                                     # strike (fast)
        (21, {**PUNCH, "dx": PUNCH["dx"] + 14, "r0": 12, "rs": 9, "fu": fu - 3, "ff": ff + 2}, "io"),              # overshoot
        (30, {**PUNCH, "dx": PUNCH["dx"] - 6, "r0": 6, "fu": fu + 10, "ff": ff - 8}, "io"),                           # settle
        (44, dict(dx=PUNCH["dx"] - 60, dy=4, r0=0, rs=0, rh=0), "io"),                                          # back to guard
        (60, dict(dx=PUNCH["dx"] - 60, dy=0), "io")]
VITO = [(0, {}, "io"), (18, dict(rh=-2), "io"),
        (19, dict(rh=-2), "snap"),
        (21, dict(dx=24, rh=34, rs=12, r0=4, fu=26, ff=30, bu=-18, bf=-12, ft=-6, bt=8), "out"),               # snap back
        (28, dict(dx=120, dy=6, rh=40, rs=18, r0=20, fu=44, ff=24, bu=-30, bf=-16, ft=-30, fs=10, bt=20), "io"),
        (36, dict(dx=230, dy=50, rh=40, rs=20, r0=48, fu=58, ff=18, bu=-40, ft=-50, fs=30, bt=10, bs=-20), "in"),
        (44, dict(dx=300, dy=210, rh=30, rs=16, r0=82, fu=66, ff=10, bu=-44, ft=-60, fs=40, bt=0, bs=-10), "out"),
        (48, dict(dx=310, dy=225, rh=26, rs=14, r0=86, fu=64, bu=-42, ft=-58, fs=38), "io"),
        (60, dict(dx=310, dy=225, rh=24, rs=14, r0=86, fu=64, bu=-42, ft=-58, fs=38), "io")]
# exposure: on 2s, on 1s around the hit (frames 16..28)
FRAMES = [f for f in range(0, 61) if (16 <= f <= 28) or f % 2 == 0]

RED = []
def radial(cx, cy, r0, r1, n, w):
    out = []
    for i in range(n):
        a = i / n * 6.283 + (i % 3) * 0.05; rr1 = r1 * (0.7 + 0.3 * ((i * 7) % 5) / 4)
        out.append({"points": [[cx + math.cos(a) * (r0 + (rr1 - r0) * t), cy + math.sin(a) * (r0 + (rr1 - r0) * t)] for t in (0, .35, .7, 1)],
                    "width": w, "taper_start": .05, "taper_end": .9})
    return out

ops = [{"tool": "document_new", "args": {"width": 1920, "height": 1080, "name": "punch_anim", "background": "#fbfaf6"}},
       {"tool": "animation_set", "args": {"fps": 24, "start": 0, "end": 60}},
       {"tool": "create_layer", "args": {"name": "ROUGE"}},
       {"tool": "create_layer", "args": {"name": "LINE"}}]
prev_e = None
for f in FRAMES:
    qe = S.interp(ENZO, f); qv = S.interp(VITO, f)
    lag_e = -(qe.get("dx", 0) - S.interp(ENZO, f - 2).get("dx", 0)) * 0.12 - (qe.get("rh", 0) - S.interp(ENZO, f - 2).get("rh", 0)) * 1.2
    stretch = {"ff": 1.25, "fu": 1.08} if f in (17, 18) else None
    se, XE = E.deform(qe, hair_lag=max(-25, min(25, lag_e)), stretch=stretch)
    sv, XV = V.deform(qv)
    strokes = sv + se
    if f in (17, 18):            # smear: hand-placed trailing ghosts of the striking forearm (previous positions)
        for k, back in enumerate((0.35, 0.7)):
            g, _ = E.deform(S.interp(ENZO, f - back))
            ghosts = [dict(s, opacity=0.45 - 0.15 * k, width=s.get("width", 2) * 0.7) for i, s in enumerate(g) if E.bind[i] and E.bind[i][0][0][0] in ("ff",)]
            strokes += ghosts
    ops += [{"tool": "animation_set", "args": {"frame": f}},
            {"tool": "keyframe", "args": {"frame": f, "kind": "blank", "layer": "LINE"}},
            {"tool": "ink_stroke", "args": {"layer": "LINE", "color": "#2e2b36", "smoothing": 3, "taper_start": .08, "taper_end": .12, "strokes": strokes}}]
    if 19 <= f <= 24:
        if f == 19: HIT = XE["FW"]
        fist = HIT
        ops += [{"tool": "keyframe", "args": {"frame": f, "kind": "blank", "layer": "ROUGE"}},
                {"tool": "ink_stroke", "args": {"layer": "ROUGE", "color": "#d8352f", "smoothing": 1,
                                                "strokes": radial(fist[0] + 30, fist[1] - 10, 40 + (f - 19) * 16, 150 + (f - 19) * 22, 16, 2.6 - (f - 19) * .3)}}]
    if f == 26:
        ops += [{"tool": "keyframe", "args": {"frame": f, "kind": "blank", "layer": "ROUGE"}}]
ops += [{"tool": "save_document", "args": {"path": "/root/KritaMCP/punch_anim.kra"}},
        {"tool": "export_animation_frames", "args": {"folder": "punch_frames", "prefix": "punch", "start": 0, "end": 60}},
        {"tool": "animation_contact_sheet", "args": {"start": 0, "end": 47, "step": 1, "cell_size": 240, "columns": 8}}]
json.dump({"operations": ops}, open("/root/KritaMCP/ops_punch_anim.json", "w"))
print(len(FRAMES), "drawings,", len(ops), "operations; lunge dx", round(PUNCH["dx"]))
