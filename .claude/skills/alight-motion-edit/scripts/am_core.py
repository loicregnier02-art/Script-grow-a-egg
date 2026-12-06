#!/usr/bin/env python3
"""Core engine shared by build_am_xml.py, preview_plan.py and auto_plan.py.

* Easing curves (Alight Motion stores `cubicBezier x1 y1 x2 y2` on the keyframe
  the motion ARRIVES at).
* Animation presets (zoom, shake, slide, spin, squash, jump, tv_off, ...) that
  produce keyframe "tracks" in an offset domain, so several presets can be
  stacked on the same layer (a shake on top of a zoom punch, etc.).
* Effect presets (flash, directional blur, rgb split, glitch, shake2, ...) that
  animate parameters of real Alight Motion effects.
* compile_layer(): turns a plan layer into final per-property keyframes.

The plan format is documented in references/plan_format.md.
Pure Python, no dependency.
"""
import json
import math
import os
import random

# --------------------------------------------------------------------------
# Easing
# --------------------------------------------------------------------------
# name -> cubic bezier (x1, y1, x2, y2). None = linear.
EASES = {
    "linear": None,
    "ease": (0.25, 0.1, 0.25, 1.0),
    "in": (0.55, 0.0, 1.0, 0.45),
    "out": (0.0, 0.55, 0.45, 1.0),
    "inout": (0.65, 0.0, 0.35, 1.0),
    "expo_in": (0.7, 0.0, 0.84, 0.0),
    "expo_out": (0.16, 1.0, 0.3, 1.0),
    "expo_inout": (0.87, 0.0, 0.13, 1.0),
    "snap": (0.0, 0.75, 0.15, 1.0),        # very fast start, soft landing (impacts)
    "velocity": (0.85, 0.0, 0.15, 1.0),    # "velocity edit" curve: slow - FAST - slow
    "overshoot": (0.34, 1.56, 0.64, 1.0),  # goes past the target then settles
    "anticipate": (0.36, 0.0, 0.66, -0.56),  # pulls back before leaving
    "sine": (0.37, 0.0, 0.63, 1.0),        # smooth loops (breathing, float)
}

EASE_FR = {
    "linear": "Linéaire",
    "ease": "Ease (doux)",
    "in": "Ease In (accélère)",
    "out": "Ease Out (ralentit)",
    "inout": "Ease In-Out",
    "expo_in": "Ease In fort (expo)",
    "expo_out": "Ease Out fort (expo)",
    "expo_inout": "Ease In-Out fort (expo)",
    "snap": "Snap (départ instantané)",
    "velocity": "Velocity (lent-RAPIDE-lent)",
    "overshoot": "Overshoot (dépasse puis revient)",
    "anticipate": "Anticipation (recule avant)",
    "sine": "Sinus (boucle douce)",
}


def ease_string(name):
    """Alight Motion `e` attribute for an ease name (None for linear)."""
    if name is None or name == "linear":
        return None
    if isinstance(name, (list, tuple)):
        b = name
    else:
        if name not in EASES:
            raise ValueError(f"ease inconnu: {name} (choix: {', '.join(EASES)})")
        b = EASES[name]
    return "cubicBezier " + " ".join(_fmt_num(v) for v in b)


def _fmt_num(v):
    s = f"{float(v):.6f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def bezier_y(curve, x):
    """Evaluate a CSS-style cubic bezier easing at progress x (0..1)."""
    if curve is None:
        return x
    x1, y1, x2, y2 = curve
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0

    def bx(t):
        return 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3

    def by(t):
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3

    lo, hi, t = 0.0, 1.0, x
    for _ in range(40):  # bisection: robust for all valid curves
        v = bx(t)
        if abs(v - x) < 1e-6:
            break
        if v < x:
            lo = t
        else:
            hi = t
        t = (lo + hi) / 2
    return by(t)


def ease_curve(name):
    if isinstance(name, (list, tuple)):
        return tuple(name)
    return EASES.get(name or "linear")


# --------------------------------------------------------------------------
# Tracks: a list of (time_s, value_tuple, ease_name) in an offset domain
# --------------------------------------------------------------------------
# property -> (identity value, combine mode)
PROPS = {
    "pos": ((0.0, 0.0), "add"),
    "scale": ((1.0, 1.0), "mul"),
    "rot": ((0.0,), "add"),
    "opacity": ((1.0,), "mul"),
}


def eval_track(track, t):
    if not track:
        return None
    if t <= track[0][0]:
        return track[0][1]
    if t >= track[-1][0]:
        return track[-1][1]
    for (t0, v0, _), (t1, v1, e1) in zip(track, track[1:]):
        if t0 <= t <= t1:
            if t1 - t0 < 1e-9:
                return v1
            y = bezier_y(ease_curve(e1), (t - t0) / (t1 - t0))
            return tuple(a + (b - a) * y for a, b in zip(v0, v1))
    return track[-1][1]


def combine(mode, base, offsets):
    out = list(base)
    for off in offsets:
        if off is None:
            continue
        for i, o in enumerate(off):
            if mode == "add":
                out[i] += o
            else:
                out[i] *= o
    return tuple(out)


def to_frame(t, fps):
    """Time -> frame index. Always rounds .5 up (Python's round() is banker's
    rounding, which can put two keys one frame apart on the same frame)."""
    return int(math.floor(t * fps + 0.5 + 1e-9))


def merge_tracks(base, mode, tracks, fps, t_min, t_max):
    """Merge stacked preset tracks into final keyframes [(frame, value, ease)].

    Keyframes of every track are kept. Where two or more tracks change at the
    same time, the result is sampled every frame (linear) so the sum stays exact.
    """
    # snap every key to a frame first (Alight Motion works in frames)
    snapped = []
    for tr in tracks:
        if not tr:
            continue
        keys = {}
        for t, v, e in sorted(tr, key=lambda k: k[0]):
            keys[to_frame(t, fps)] = (v, e)
        snapped.append([(f / fps, v, e) for f, (v, e) in sorted(keys.items())])
    tracks = snapped
    if not tracks:
        return []
    f_min, f_max = to_frame(t_min, fps), to_frame(t_max, fps)
    owner = {}  # frame -> ease
    for tr in tracks:
        for t, _, e in tr:
            f = min(max(to_frame(t, fps), f_min), f_max)
            owner[f] = e

    # "slow" tracks (long smooth moves: drift, slow zoom) are just evaluated at
    # the other tracks' keys; only overlapping FAST tracks need per-frame keys.
    def is_fast(tr):
        return len(tr) > 1 and (tr[-1][0] - tr[0][0]) / (len(tr) - 1) < 0.75

    spans = [(to_frame(tr[0][0], fps), to_frame(tr[-1][0], fps)) for tr in tracks if is_fast(tr)]
    dense = set()
    for f in range(f_min, f_max + 1):
        if sum(1 for a, b in spans if a < f < b) >= 2:
            dense.add(f)
    frames = sorted(set(owner) | dense)
    out = []
    for f in frames:
        t = f / fps
        val = combine(mode, base, [eval_track(tr, t) for tr in tracks])
        e = "linear" if f in dense else owner.get(f, "linear")
        out.append((f, val, e))
    # drop redundant middle keys (same value as both neighbours)
    cleaned = []
    for i, k in enumerate(out):
        if 0 < i < len(out) - 1 and _same(k[1], out[i - 1][1]) and _same(k[1], out[i + 1][1]):
            continue
        cleaned.append(k)
    return cleaned


def _same(a, b, eps=1e-6):
    return all(abs(x - y) < eps for x, y in zip(a, b))


# --------------------------------------------------------------------------
# Animation presets (transform). Every preset returns {prop: [(t, value, ease)]}
# Times are absolute seconds on the timeline. `F` = one frame.
# --------------------------------------------------------------------------
class Ctx:
    def __init__(self, fps, width, height, layer=None):
        self.fps = fps
        self.F = 1.0 / fps
        self.W = width
        self.H = height
        self.layer = layer or {}


def _p_zoom_in(c, start, end, amount=1.15, ease="inout"):
    return {"scale": [(start, (1, 1), "linear"), (end, (amount, amount), ease)]}


def _p_zoom_out(c, start, end, amount=1.15, ease="inout"):
    return {"scale": [(start, (amount, amount), "linear"), (end, (1, 1), ease)]}


def _p_zoom_punch(c, at, amount=1.25, dur=0.35, ease="expo_out"):
    """Beat hit: instant jump to `amount`, then settles back to 1."""
    return {"scale": [(at - c.F, (1, 1), "linear"), (at, (amount, amount), "linear"),
                      (at + dur, (1, 1), ease)]}


def _p_zoom_pulse(c, at, amount=1.12, dur=0.3, ease="overshoot"):
    """Softer bump: grows on the beat and comes back with a bounce."""
    return {"scale": [(at - c.F, (1, 1), "linear"), (at + dur * 0.3, (amount, amount), "out"),
                      (at + dur, (1, 1), ease)]}


def _p_zoom_transition_out(c, at, amount=1.8, dur=0.3, ease="expo_in"):
    """On the OUTGOING clip: accelerating zoom that ends exactly on the cut."""
    return {"scale": [(at - dur, (1, 1), "linear"), (at, (amount, amount), ease)]}


def _p_zoom_transition_in(c, at, amount=1.8, dur=0.35, ease="expo_out"):
    """On the INCOMING clip: starts big and lands at 1 (pairs with zoom_transition_out)."""
    return {"scale": [(at, (amount, amount), "linear"), (at + dur, (1, 1), ease)]}


def _p_velocity_zoom(c, start, end, amount=1.35, ease="velocity"):
    return {"scale": [(start, (1, 1), "linear"), (end, (amount, amount), ease)]}


def _p_shake(c, at, dur=0.4, amp=28, rot=2.5, step=None, decay=True, seed=None):
    """Camera shake: random jitter of position (+rotation) that dies out.

    amp in px (on a 1080 wide canvas), rot in degrees, step = seconds between
    jitter keys (default 2 frames)."""
    rnd = random.Random(seed if seed is not None else int(at * 1000))
    step = step or 2 * c.F
    n = max(2, int(round(dur / step)))
    pos, ro = [(at - c.F, (0, 0), "linear")], [(at - c.F, (0,), "linear")]
    for i in range(n):
        k = 1 - i / n if decay else 1
        sx = 1 if i % 2 == 0 else -1  # alternate sides so it reads as a shake
        pos.append((at + i * step, (sx * rnd.uniform(0.4, 1) * amp * k, rnd.uniform(-1, 1) * amp * k), "linear"))
        ro.append((at + i * step, (rnd.uniform(-1, 1) * rot * k,), "linear"))
    pos.append((at + n * step, (0, 0), "out"))
    ro.append((at + n * step, (0,), "out"))
    return {"pos": pos, "rot": ro} if rot else {"pos": pos}


def _p_hit(c, at, amp=70, rot=5, dur=0.2, zoom=1.06, seed=None):
    """Beat hit as in the reference edits: a VIOLENT jolt on the beat, one key per
    frame (big position + rotation, alternating sides), dead after ~6 frames, plus a
    small zoom punch. With motion blur it gives the smeared "impact" frames, then the
    picture is sharp and still until the next beat."""
    rnd = random.Random(seed if seed is not None else int(at * 1000) + 17)
    n = max(3, int(round(dur / c.F)))
    pos, ro = [(at - c.F, (0, 0), "linear")], [(at - c.F, (0,), "linear")]
    ang = rnd.uniform(0, 2 * math.pi)
    for i in range(n):
        k = (1 - i / n) ** 1.6
        sgn = 1 if i % 2 == 0 else -1
        a = ang + rnd.uniform(-0.6, 0.6)
        pos.append((at + i * c.F, (sgn * math.cos(a) * amp * k, sgn * math.sin(a) * amp * k * 0.8), "linear"))
        ro.append((at + i * c.F, (sgn * rot * k * rnd.uniform(0.6, 1),), "linear"))
    pos.append((at + n * c.F, (0, 0), "out"))
    ro.append((at + n * c.F, (0,), "out"))
    r = {"pos": pos, "rot": ro}
    if zoom and abs(zoom - 1) > 1e-3:
        r["scale"] = [(at - c.F, (1, 1), "linear"), (at, (zoom, zoom), "linear"),
                      (at + dur + 0.12, (1, 1), "expo_out")]
    return r


def _p_burst(c, at, amp=120, rot=7, dur=0.2, zoom=1.0, seed=None):
    """Strong shake burst of the references (3-9 frames, 6-28 % of the width per frame)."""
    return _p_hit(c, at, amp=amp, rot=rot, dur=dur, zoom=zoom, seed=seed)


def _p_zoom_settle(c, at, amount=1.7, deg=0.0, dur=0.5, ease="expo_out"):
    """THE main move of the reference edits: on the beat the shot starts zoomed in
    (140-190 %) and tilted (+-20-30 deg) and lands at 100 % / 0 deg, fast then slower
    (measured: -27 to -67 % of zoom over 12-18 frames, rotation over 13-21 frames)."""
    r = {"scale": [(at - c.F, (1, 1), "linear"), (at, (amount, amount), "linear"), (at + dur, (1, 1), ease)]}
    if deg:
        r["rot"] = [(at - c.F, (0,), "linear"), (at, (deg,), "linear"), (at + dur * 1.25, (0,), ease)]
    return r


def _p_push(c, at, amount=1.16, dur=0.32, deg=0.0, ease="expo_out"):
    """Punch-in that STAYS (refs: +15-20 % over 9-10 frames on a beat, no return)."""
    r = {"scale": [(at - c.F, (1, 1), "linear"), (at, (1, 1), "linear"), (at + dur, (amount, amount), ease)]}
    if deg:
        r["rot"] = [(at - c.F, (0,), "linear"), (at, (0,), "linear"), (at + dur, (deg,), ease)]
    return r


def _p_rock(c, start, end, beats=None, period=0.46, deg=10, zoom=0.14, seed=None):
    """Camera rocking from beat to beat (refs: alternating +-16-23 deg swings and
    +-20-30 % zooms, ease in-out, one swing per beat). `beats` = list of times."""
    rnd = random.Random(seed if seed is not None else int(start * 1000) + 5)
    ts = [t for t in (beats or []) if start <= t < end - 0.05]
    if not ts:
        n = max(1, int((end - start) / period))
        ts = [start + i * period for i in range(n)]
    rot = [(start, (0,), "linear")]
    sc = [(start, (1, 1), "linear")]
    sgn = 1 if rnd.random() < 0.5 else -1
    for i, t in enumerate(ts[1:] + [end], 1):
        k = rnd.uniform(0.75, 1.0)
        rot.append((t, (sgn * deg * k,), "inout"))
        z = 1 + zoom * (k if i % 2 else 0.25)
        sc.append((t, (z, z), "inout"))
        sgn = -sgn
    return {"rot": rot, "scale": sc}


def _p_zoom_steps(c, beats, step=0.07, snap=2, deg=0.0, ease="expo_out", max_zoom=1.3):
    """Staircase zoom (refs): on each beat the picture jumps in by `step` in `snap` frames
    and HOLDS until the next beat (100 -> 107 -> 114 -> 122 %...). `deg` adds a small
    alternating tilt on each step. Never climbs above `max_zoom` (a staircase that keeps
    climbing ends up framing a hand or the feet)."""
    ts = sorted(beats or [])
    if not ts:
        return {}
    sc = [(ts[0] - c.F, (1, 1), "linear")]
    rot = [(ts[0] - c.F, (0,), "linear")]
    z, sgn = 1.0, 1
    for t in ts:
        if z * (1 + step) > max_zoom + 1e-6:
            break
        sc.append((t, (z, z), "linear"))
        z *= 1 + step
        sc.append((t + snap * c.F, (z, z), ease))
        if deg:
            rot.append((t, (rot[-1][1][0],), "linear"))
            rot.append((t + snap * c.F, (sgn * deg,), ease))
            sgn = -sgn
    r = {"scale": sc}
    if deg:
        r["rot"] = rot
    return r


def _p_impact(c, at, amount=1.22, amp=30, dur=0.4, rot=3):
    a = _p_zoom_punch(c, at, amount=amount, dur=dur)
    b = _p_shake(c, at, dur=dur, amp=amp, rot=rot)
    a.update(b)
    return a


def _dir(c, d):
    return {"left": (-c.W, 0), "right": (c.W, 0), "top": (0, -c.H), "bottom": (0, c.H)}[d]


def _p_slide_in(c, at, dur=0.3, frm="left", dx=None, dy=None, ease="expo_out"):
    """Whip/slide in from a side (frm = left/right/top/bottom) or from (dx, dy) px."""
    ox, oy = _dir(c, frm)
    dx, dy = (ox if dx is None else dx), (oy if dy is None else dy)
    return {"pos": [(at, (dx, dy), "linear"), (at + dur, (0, 0), ease)]}


def _p_slide_out(c, at, dur=0.3, to="right", dx=None, dy=None, ease="expo_in"):
    """Leaves the screen; `at` = moment it is fully out (the cut)."""
    ox, oy = _dir(c, to)
    dx, dy = (ox if dx is None else dx), (oy if dy is None else dy)
    return {"pos": [(at - dur, (0, 0), "linear"), (at, (dx, dy), ease)]}


def _p_drift(c, start, end, dx=0, dy=-40, ease="linear"):
    """Slow pan (parallax / Ken Burns)."""
    return {"pos": [(start, (0, 0), "linear"), (end, (dx, dy), ease)]}


def _p_spin_in(c, at, dur=0.4, deg=-180, amount=0.3, ease="expo_out"):
    return {"rot": [(at, (deg,), "linear"), (at + dur, (0,), ease)],
            "scale": [(at, (amount, amount), "linear"), (at + dur, (1, 1), ease)]}


def _p_spin_out(c, at, dur=0.35, deg=180, amount=0.3, ease="expo_in"):
    return {"rot": [(at - dur, (0,), "linear"), (at, (deg,), ease)],
            "scale": [(at - dur, (1, 1), "linear"), (at, (amount, amount), ease)]}


def _p_tilt(c, at, deg=6, dur=0.45, ease="overshoot"):
    """Snap to an angle on the beat then come back (3D-ish camera kick)."""
    return {"rot": [(at - c.F, (0,), "linear"), (at, (deg,), "linear"), (at + dur, (0,), ease)]}


def _p_fade_in(c, at, dur=0.4, ease="out"):
    return {"opacity": [(at, (0,), "linear"), (at + dur, (1,), ease)]}


def _p_fade_out(c, at, dur=0.4, ease="in"):
    """`at` = moment the layer is fully invisible."""
    return {"opacity": [(at - dur, (1,), "linear"), (at, (0,), ease)]}


def _p_flash(c, at, dur=0.25, peak=1.0, ease="out"):
    """For a white/black solid layer: invisible -> visible on the beat -> fades."""
    return {"opacity": [(at - c.F, (0,), "linear"), (at, (peak,), "linear"), (at + dur, (0,), ease)]}


def _p_pop_in(c, at, dur=0.35, ease="overshoot"):
    return {"scale": [(at, (0, 0), "linear"), (at + dur, (1, 1), ease)]}


def _p_pop_out(c, at, dur=0.3, ease="anticipate"):
    return {"scale": [(at - dur, (1, 1), "linear"), (at, (0, 0), ease)]}


def _p_squash(c, at, amount=0.18, dur=0.45):
    """Cartoon squash & stretch (landing, impact, surprise)."""
    a = amount
    return {"scale": [(at - c.F, (1, 1), "linear"), (at, (1 + a, 1 - a), "linear"),
                      (at + dur * 0.4, (1 - a / 2, 1 + a / 2), "out"), (at + dur, (1, 1), "overshoot")]}


def _p_jump(c, at, height=180, dur=0.55, squash=0.15):
    """Character jump: anticipation squash, rise, fall, landing squash."""
    up = at + dur * 0.45
    land = at + dur
    r = {"pos": [(at, (0, 0), "linear"), (up, (0, -height), "out"), (land, (0, 0), "in")]}
    s = _p_squash(c, land, amount=squash, dur=0.35)["scale"]
    r["scale"] = [(at - 0.12, (1, 1), "linear"), (at - 0.02, (1 + squash / 2, 1 - squash / 2), "out"),
                  (at + 0.08, (1 - squash / 2, 1 + squash / 2), "out"), (up, (1, 1), "out")] + s[1:]
    return r


def _osc(c, start, end, period, fn, ease="sine"):
    keys, t, i = [], start, 0
    half = period / 2
    while t <= end + 1e-6:
        keys.append((t, fn(i), ease if i else "linear"))
        t += half
        i += 1
    return keys


def _p_breathe(c, start, end, amount=0.025, period=1.8):
    """Idle character: subtle vertical breathing (scale)."""
    return {"scale": _osc(c, start, end, period, lambda i: (1, 1 + (amount if i % 2 else 0)))}


def _p_float(c, start, end, amp=14, period=2.2):
    """Idle character / object floating up and down."""
    return {"pos": _osc(c, start, end, period, lambda i: (0, -amp if i % 2 else 0))}


def _p_sway(c, start, end, deg=3, period=2.0):
    """Rotation back and forth (head bob, idle sway, hanging object)."""
    return {"rot": _osc(c, start, end, period, lambda i: ((deg if i % 2 else -deg),))}


def _p_walk(c, start, end, step=0.28, bob=12, deg=2.5):
    """Walk cycle on a cutout: bounce each step + small alternating tilt."""
    pos, rot, t, i = [], [], start, 0
    while t <= end + 1e-6:
        pos.append((t, (0, 0 if i % 2 == 0 else -bob), "sine" if i else "linear"))
        rot.append((t, ((deg if (i // 2) % 2 else -deg) if i % 2 else 0,), "sine" if i else "linear"))
        t += step / 2
        i += 1
    return {"pos": pos, "rot": rot}


def _p_wiggle(c, start, end, amp=6, rot=0.8, step=0.12, seed=1):
    """Continuous handheld-camera jitter (smooth random)."""
    rnd = random.Random(seed)
    pos, ro, t = [], [], start
    while t <= end + 1e-6:
        pos.append((t, (rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)), "sine"))
        ro.append((t, (rnd.uniform(-rot, rot),), "sine"))
        t += step
    return {"pos": pos, "rot": ro}


def _p_tv_off(c, at, dur=0.3):
    """Old-TV switch-off ending: squash to a horizontal line, then to a dot."""
    mid = at - dur * 0.45
    return {"scale": [(at - dur, (1, 1), "linear"), (mid, (1.04, 0.006), "expo_in"), (at, (0.0, 0.006), "expo_in")]}


def _p_keys(c, prop, keys):
    """Raw keyframes: keys = [[t, value(s), ease], ...] as offsets/factors."""
    out = []
    for k in keys:
        t, v = k[0], k[1]
        e = k[2] if len(k) > 2 else "linear"
        v = tuple(v) if isinstance(v, (list, tuple)) else (v,) if prop in ("rot", "opacity") else (v, v)
        out.append((t, v, e))
    return {prop: out}


ANIM_PRESETS = {
    "zoom_in": _p_zoom_in, "zoom_out": _p_zoom_out, "zoom_punch": _p_zoom_punch,
    "zoom_pulse": _p_zoom_pulse, "zoom_transition_out": _p_zoom_transition_out,
    "zoom_transition_in": _p_zoom_transition_in, "velocity_zoom": _p_velocity_zoom,
    "shake": _p_shake, "impact": _p_impact, "hit": _p_hit, "burst": _p_burst, "wiggle": _p_wiggle,
    "zoom_settle": _p_zoom_settle, "push": _p_push, "rock": _p_rock, "zoom_steps": _p_zoom_steps,
    "slide_in": _p_slide_in, "slide_out": _p_slide_out, "drift": _p_drift,
    "spin_in": _p_spin_in, "spin_out": _p_spin_out, "tilt": _p_tilt,
    "fade_in": _p_fade_in, "fade_out": _p_fade_out, "flash": _p_flash,
    "pop_in": _p_pop_in, "pop_out": _p_pop_out, "squash": _p_squash, "jump": _p_jump,
    "breathe": _p_breathe, "float": _p_float, "sway": _p_sway, "walk": _p_walk,
    "tv_off": _p_tv_off, "keys": _p_keys,
}

# --------------------------------------------------------------------------
# Effects: real Alight Motion effect ids + parameters (seen in AM 5.0.273
# exports). Parameter tuples: (name, type, default).
# --------------------------------------------------------------------------
P = "com.alightcreative.effects."
EFFECTS = {
    "lift": (P + "lift", [("fill", "float", 0.0)]),
    "tile": (P + "tile", [("scale", "float", 1.0), ("phase", "float", 0.0), ("mirror", "bool", True),
                          ("vertoffs", "bool", False), ("angle", "float", 0.0)]),
    "motionblur": (P + "motionblur4", [("tune", "float", 1.5), ("usePos", "bool", True),
                                       ("useScale", "bool", True), ("useAngle", "bool", True)]),
    "exposure": (P + "exposure", [("exposure", "float", 0.0), ("gamma", "float", 1.0), ("offset", "float", 0.0)]),
    "dblur": (P + "dblur", [("angle", "float", 90.0), ("strength", "float", 0.0)]),
    "zoomblur": (P + "zoomblur3", [("strength", "float", 0.0), ("adaptive", "bool", True)]),
    "gaussianblur": (P + "gaussianblur", [("strength", "float", 0.0)]),
    "rgbsep": (P + "rgbsep", [("strength", "float", 0.0), ("angle", "float", 0.0),
                              ("centerChannel", "int", 1), ("mode", "int", 2)]),
    "shake": (P + "shake2", [("mag", "float", 0.0), ("freq", "float", 2.0), ("evolution", "float", 0.0),
                             ("seed", "float", 0.0), ("angle", "float", 45.0), ("slack", "float", 0.25),
                             ("zshake", "float", 0.0)]),
    "glitch": (P + "randomdisplace", [("mag", "float", 0.0), ("evolution", "float", 0.0),
                                      ("seed", "float", 0.0), ("scatter", "float", 0.0)]),
    "saturation": (P + "satvib", [("saturation", "float", 0.0), ("vib", "float", 1.0)]),
    "brightcont": (P + "brightcont2", [("brightness", "float", 0.0), ("contrast", "float", 0.0)]),
    "vignette": (P + "vignette", [("feather", "float", 1.0), ("roundness", "float", 0.6), ("scale", "float", 1.3),
                                  ("strength", "float", 0.8), ("tint", "float", 0.2),
                                  ("overlaycolor", "color", "#ff000000"), ("punchout", "bool", False)]),
    "stretch": (P + "stretch2", [("scale", "float", 1.0), ("angle", "float", 0.0), ("contentOnly", "bool", False)]),
    "wave": (P + "wavewarp2", [("a1d", "float", 90.0), ("m1", "float", 40.0), ("m2", "float", 0.0),
                               ("phase", "float", 0.0), ("a2d", "float", 90.0), ("damping", "float", 0.0),
                               ("dampingSpace", "float", 0.0), ("dampingOrigin", "float", 0.5),
                               ("screenSpace", "bool", False)]),
    "oscillate": (P + "oscillate3", [("direction", "int", 0), ("angle", "float", 90.0), ("freq", "float", 0.5),
                                     ("mag", "float", 0.0), ("type", "int", 0), ("phase", "float", 0.0)]),
    "swing": (P + "swing2", [("freq", "float", 1.0), ("a1", "float", -3.0), ("a2", "float", 3.0),
                             ("phase", "float", 0.0), ("type", "int", 0)]),
    "spinblur": (P + "spinblur2", [("angle", "float", 0.0)]),
    "hueshift": (P + "hueshift", [("hue", "float", 0.0)]),
    "sharpen": (P + "sharpen", [("radius", "float", 1.5), ("strength", "float", 0.2)]),
    # Bend (Plier): bends the layer along an arc from its fixed side. Parameter ids from the
    # app's own effect definition (assets/effects/bend.xml): originType 0 left / 1 right /
    # 2 top / 3 bottom, amount = Angle (-180..180), offset = Start (0-1), oppositeType =
    # Before Start (0 freeze), highLimit / lowLimit = Tune Head / Tail. PREMIUM effect.
    "bend": (P + "bendwarp", [("originType", "int", 3), ("amount", "float", 0.0), ("offset", "float", 0.0),
                              ("oppositeType", "int", 0), ("highLimit", "float", 0.75),
                              ("lowLimit", "float", 0.25)]),
}

# effects whose XML property names are not verified on a real export: build_am_xml.py
# writes them only through a learned snippet (inspect_am_xml.py --learn on an export of
# the user's app containing the effect), otherwise the guide says to add them by hand.
UNVERIFIED_EFFECTS = set()
BEND_ORIGINS = {"left": 0, "right": 1, "top": 2, "bottom": 3}
# effects reserved to Alight Motion members (tag "membersOnly" in the app's definitions):
# without the subscription the app shows them but they do not render on export
PREMIUM_EFFECTS = {"bend", "zoomblur", "wave", "spinblur"}
PREMIUM_FALLBACK = {
    "bend": "sans abonnement : supprime l'effet — la partie reste à sa place et suit la caméra "
            "(ne la fais JAMAIS tourner à la place : ça donne un membre arraché)",
    "zoomblur": "sans abonnement : remplace-le par Flou directionnel (Directional Blur), même timing",
    "spinblur": "sans abonnement : remplace-le par Flou directionnel (Directional Blur), même timing",
    "wave": "sans abonnement : supprime-le (ou Décalage RVB court au même moment)",
}

# FX presets: animate effect parameters. RULE: an FX track must start AND end at
# its neutral value (0), because values are held before the first / after the
# last key and the global FX layer lasts the whole edit.
# FX presets: animate effect parameters. Return {(effect_key, param): [(t, (v,), ease)]}
# Values are OFFSETS added to the parameter default (so several hits can stack).


def _fx_flash(c, at, dur=0.25, strength=1.0, ease="out"):
    return {("exposure", "exposure"): [(at - c.F, (0,), "linear"), (at, (strength,), "linear"), (at + dur, (0,), ease)]}


def _fx_dark_hit(c, at, dur=0.2, strength=-0.6, ease="out"):
    return _fx_flash(c, at, dur, strength, ease)


def _fx_dblur(c, at, dur=0.22, strength=0.2, angle=None, ease="snap"):
    r = {("dblur", "strength"): [(at - c.F, (0,), "linear"), (at, (strength,), "linear"), (at + dur, (0,), ease)]}
    return r


def _fx_zoomblur(c, at, dur=0.25, strength=0.08, ease="snap"):
    return {("zoomblur", "strength"): [(at - c.F, (0,), "linear"), (at, (strength,), "linear"), (at + dur, (0,), ease)]}


def _fx_blur_in(c, at, dur=0.4, strength=0.6, ease="out"):
    return {("gaussianblur", "strength"): [(at - c.F, (0,), "linear"), (at, (strength,), "linear"),
                                            (at + dur, (0,), ease)]}


def _fx_blur_out(c, at, dur=0.3, strength=0.6, ease="in"):
    # back to 0 on the next frame (the cut): an FX track must end at its neutral value
    return {("gaussianblur", "strength"): [(at - dur, (0,), "linear"), (at, (strength,), ease),
                                            (at + c.F, (0,), "linear")]}


def _fx_rgb(c, at, dur=0.25, strength=0.12, ease="out"):
    return {("rgbsep", "strength"): [(at - c.F, (0,), "linear"), (at, (strength,), "linear"), (at + dur, (0,), ease)]}


def _fx_glitch(c, at, dur=0.25, mag=260, ease="linear"):
    """Slice/displacement glitch (the "bands that slide sideways" transition)."""
    return {("glitch", "mag"): [(at - dur / 2, (0,), "linear"), (at, (mag,), ease), (at + dur / 2, (0,), ease)],
            ("glitch", "evolution"): [(at - dur / 2, (0,), "linear"), (at + dur / 2, (3.0,), "linear")]}


def _fx_shake(c, at, dur=0.35, mag=120, ease="snap"):
    """Alight Motion's own Shake effect, magnitude keyed to die out."""
    return {("shake", "mag"): [(at - c.F, (0,), "linear"), (at, (mag,), "linear"), (at + dur, (0,), ease)]}


def _fx_bw(c, start, end):
    """Black & white section (saturation -1)."""
    return {("saturation", "saturation"): [(start - c.F, (0,), "linear"), (start, (-1,), "linear"),
                                            (end, (-1,), "linear"), (end + c.F, (0,), "linear")]}


def _fx_stretch(c, at, dur=0.3, scale=1.7, ease="snap"):
    return {("stretch", "scale"): [(at - c.F, (0,), "linear"), (at, (scale - 1,), "linear"), (at + dur, (0,), ease)]}


def _fx_wave(c, at, dur=0.4, mag=6, ease="out"):
    return {("wave", "m2"): [(at - c.F, (0,), "linear"), (at, (mag,), "linear"), (at + dur, (0,), ease)],
            ("wave", "phase"): [(at, (0,), "linear"), (at + dur, (1.5,), "linear"), (at + dur + c.F, (0,), "linear")]}


def _fx_bend(c, at, angle=25, dur=0.35, back=0.3, start=0.25, origin="bottom", ease="expo_out",
             back_ease="overshoot"):
    """Bend a (cut-out) limb or character on the beat: 0 -> angle -> 0. Bending looks
    natural (like a real arm/body) where a rotation looks like a cut-out piece."""
    r = {("bend", "amount"): [(at - c.F, (0,), "linear"), (at + dur, (angle,), ease)]}
    if back:
        r[("bend", "amount")].append((at + dur + back, (0,), back_ease))
    return r


def _fx_bend_keys(c, keys, start=0.25, origin="bottom"):
    """Free bend keyframes: keys = [[t, angle, ease], ...] (start with 0, end with 0)."""
    return {("bend", "amount"): [(k[0], (k[1],), k[2] if len(k) > 2 else "inout") for k in keys]}


def _fx_spinblur(c, at, dur=0.3, angle=8, ease="snap"):
    return {("spinblur", "angle"): [(at - c.F, (0,), "linear"), (at, (angle,), "linear"), (at + dur, (0,), ease)]}


FX_PRESETS = {
    "flash": _fx_flash, "dark_hit": _fx_dark_hit, "dblur": _fx_dblur, "zoomblur": _fx_zoomblur,
    "blur_in": _fx_blur_in, "blur_out": _fx_blur_out, "rgb": _fx_rgb, "glitch": _fx_glitch,
    "shake_fx": _fx_shake, "bw": _fx_bw, "stretch": _fx_stretch, "wave": _fx_wave, "spinblur": _fx_spinblur,
    "bend": _fx_bend, "bend_keys": _fx_bend_keys,
}
# fx presets whose extra args are static params of the effect (not keyframed)
FX_STATIC_ARGS = {"bend": {"start": ("bend", "offset"), "origin": ("bend", "originType")},
                  "bend_keys": {"start": ("bend", "offset"), "origin": ("bend", "originType")}}

# what the editor sees in the app (French UI names may vary a bit by version)
EFFECT_UI = {
    "lift": "Lift (Soulever) — fill 0 = calque d'ajustement",
    "tile": "Tile (Mosaïque/Répéter) — Miroir ON",
    "motionblur": "Motion Blur (Flou de mouvement)",
    "exposure": "Exposure (Exposition)",
    "dblur": "Directional Blur (Flou directionnel)",
    "zoomblur": "Zoom Blur (Flou radial / zoom)",
    "gaussianblur": "Gaussian Blur (Flou gaussien)",
    "rgbsep": "RGB Separation / Chromatic (Séparation RVB)",
    "shake": "Shake (Secousse)",
    "glitch": "Random Displace (Déplacement aléatoire)",
    "saturation": "Saturation & Vibrance",
    "brightcont": "Brightness & Contrast",
    "vignette": "Vignette",
    "stretch": "Stretch (Étirer)",
    "wave": "Wave Warp (Onde)",
    "oscillate": "Oscillate (Osciller)",
    "swing": "Swing (Balancer)",
    "spinblur": "Spin Blur (Flou rotatif)",
    "hueshift": "Hue Shift (Teinte)",
    "sharpen": "Sharpen (Netteté)",
    "bend": "Bend (Plier / Courber)",
}

# --------------------------------------------------------------------------
# Plan helpers
# --------------------------------------------------------------------------


def resolve_time(plan, v):
    """Times may be seconds (float) or beat references: "b12" (beat 12),
    "h3" (hit 3), "drop" , "drop+0.5", "b4-0.1"."""
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    off = 0.0
    for sep in ("+", "-"):
        if sep in s[1:]:
            i = s.index(sep, 1)
            off = float(s[i:])
            s = s[:i]
            break
    if s == "drop":
        return float(plan["drop"]) + off
    if s[0] in "bh" and s[1:].isdigit():
        arr = plan.get("beats" if s[0] == "b" else "hits") or []
        idx = int(s[1:])
        if idx >= len(arr):
            raise ValueError(f"référence {v}: seulement {len(arr)} éléments")
        return float(arr[idx]) + off
    return float(s) + off


TIME_KEYS = ("at", "start", "end")


def resolve_args(plan, args):
    out = {}
    for k, v in args.items():
        out[k] = resolve_time(plan, v) if k in TIME_KEYS else v
    return out


def layer_times(plan, layer):
    start = resolve_time(plan, layer.get("start", 0))
    end = resolve_time(plan, layer.get("end", plan["duration"]))
    return start, end


def compile_layer(plan, layer):
    """Returns dict with:
       times: (start, end) seconds (frame snapped)
       props: {prop: [(frame, value, ease)]} or {prop: value} when static
       effects: [(key, {param: static or [(frame, (v,), ease)]})]
    """
    fps = plan["fps"]
    W, H = plan["width"], plan["height"]
    c = Ctx(fps, W, H, layer)
    start, end = layer_times(plan, layer)
    start = to_frame(start, fps) / fps
    end = to_frame(end, fps) / fps
    if end <= start:
        raise ValueError(f"calque {layer.get('label')}: fin <= début")

    sc = layer.get("scale", 1.0)
    sc = (sc, sc) if isinstance(sc, (int, float)) else tuple(sc)
    base = {
        "pos": (float(layer.get("x", W / 2)), float(layer.get("y", H / 2))),
        "scale": (float(sc[0]), float(sc[1])),
        "rot": (float(layer.get("rotation", 0.0)),),
        "opacity": (float(layer.get("opacity", 1.0)),),
    }
    tracks = {p: [] for p in PROPS}
    for a in layer.get("anim", []):
        a = dict(a)
        name = a.pop("p")
        if name not in ANIM_PRESETS:
            raise ValueError(f"preset d'animation inconnu: {name}")
        a = resolve_args(plan, a)
        if isinstance(a.get("beats"), list):
            a["beats"] = [resolve_time(plan, b) for b in a["beats"]]
        if name == "keys":
            a["keys"] = [[resolve_time(plan, k[0])] + list(k[1:]) for k in a["keys"]]
        for prop, tr in ANIM_PRESETS[name](c, **a).items():
            tracks[prop].append(tr)

    # zoom around a pivot (default for auto-framed media: the screen centre) instead of
    # the layer centre: each scale track gets a matching position track.
    piv = layer.get("pivot")
    if piv is None and layer.get("_framed"):
        piv = layer["_framed"].get("pivot") or (W / 2, H / 2)
    if piv is not None:
        ox, oy = base["pos"][0] - float(piv[0]), base["pos"][1] - float(piv[1])
        if abs(ox) + abs(oy) > 0.5:
            for tr in list(tracks["scale"]):
                tracks["pos"].append([(t, (ox * (v[0] - 1), oy * (v[1] - 1)), e) for t, v, e in tr])
            for tr in list(tracks["rot"]):
                pt = []
                for t, v, e in tr:
                    a = math.radians(v[0])
                    pt.append((t, (ox * (math.cos(a) - 1) - oy * math.sin(a), ox * math.sin(a) + oy * (math.cos(a) - 1)), e))
                tracks["pos"].append(pt)

    props = {}
    for prop, (ident, mode) in PROPS.items():
        merged = merge_tracks(base[prop], mode, tracks[prop], fps, start, end)
        props[prop] = merged if merged else base[prop]

    effects = compile_effects(plan, layer, c, start, end)
    return {"times": (start, end), "props": props, "effects": effects}


def compile_effects(plan, layer, c, start, end):
    fps = plan["fps"]
    order = []          # effect keys in stack order
    static = {}         # key -> {param: value}
    tracks = {}         # (key, param) -> [track, ...]

    def use(key):
        if key not in order:
            order.append(key)
            static[key] = {}

    kind = layer.get("type")
    if kind == "adjust":
        use("lift")
    if layer.get("mirror_edges", kind in ("image", "video")):
        use("tile")
    for fx in layer.get("fx", []):
        fx = dict(fx)
        if "effect" in fx:          # static effect with explicit params
            key = fx.pop("effect")
            if key not in EFFECTS:
                raise ValueError(f"effet inconnu: {key} (choix: {', '.join(EFFECTS)})")
            use(key)
            static[key].update(fx)
            continue
        name = fx.pop("p")
        if name not in FX_PRESETS:
            raise ValueError(f"preset d'effet inconnu: {name} (choix: {', '.join(FX_PRESETS)})")
        fx = resolve_args(plan, fx)
        if name == "bend_keys":
            fx["keys"] = [[resolve_time(plan, k[0])] + list(k[1:]) for k in fx["keys"]]
        extra_angle = fx.get("angle") if name == "dblur" else None
        for arg, (skey, sparam) in FX_STATIC_ARGS.get(name, {}).items():
            use(skey)
            val = fx.get(arg, {"start": 0.25, "origin": "bottom"}.get(arg))
            static[skey][sparam] = BEND_ORIGINS.get(val, val) if sparam == "originType" else val
        for (key, param), tr in FX_PRESETS[name](c, **fx).items():
            use(key)
            tracks.setdefault((key, param), []).append(tr)
            if extra_angle is not None and key == "dblur":
                static[key]["angle"] = extra_angle
    mb = layer.get("motion_blur", 1.5 if kind in ("image", "video", "text") else None)
    if mb:
        use("motionblur")
        static["motionblur"]["tune"] = mb

    result = []
    for key in order:
        params = {}
        for pname, ptype, default in EFFECTS[key][1]:
            val = static[key].get(pname, default)
            trs = tracks.get((key, pname))
            if trs and ptype == "float":
                merged = merge_tracks((float(val),), "add", trs, fps, start, end)
                params[pname] = merged
            else:
                params[pname] = val
        result.append((key, params))
    return result


def fmt_time(t, fps):
    f = to_frame(t, fps)
    s = f / fps
    m = int(s // 60)
    return f"{m}:{s - 60 * m:05.2f} (image {f})"


# --------------------------------------------------------------------------
# Plan expansion: scene-level "camera" moves and "fx" become layer content
# --------------------------------------------------------------------------
# global looks for plan["grade"] (static effects on an adjustment layer under FX GLOBAL)
GRADES = {
    # crisp, saturated anime look of most "meme intro -> drop" edits
    "punchy": [{"effect": "brightcont", "brightness": 0.0, "contrast": 0.1},
               {"effect": "saturation", "saturation": 0.1, "vib": 1.0},
               {"effect": "sharpen", "radius": 1.2, "strength": 0.12},
               {"effect": "vignette", "strength": 0.35, "scale": 1.4, "feather": 1.0}],
    "clean": [{"effect": "sharpen", "radius": 1.2, "strength": 0.12},
              {"effect": "saturation", "saturation": 0.08, "vib": 1.0}],
    "dark": [{"effect": "brightcont", "brightness": -0.06, "contrast": 0.2},
             {"effect": "saturation", "saturation": -0.15, "vib": 1.0},
             {"effect": "sharpen", "radius": 1.2, "strength": 0.15},
             {"effect": "vignette", "strength": 0.6, "scale": 1.25, "feather": 1.0}],
    "bw": [{"effect": "saturation", "saturation": -1.0, "vib": 1.0},
           {"effect": "brightcont", "brightness": 0.0, "contrast": 0.25},
           {"effect": "sharpen", "radius": 1.2, "strength": 0.2}],
}


ROTATING_PRESETS = {"spin_in", "spin_out", "tilt", "sway", "wiggle", "walk", "rock", "shake", "hit", "burst",
                    "impact", "zoom_settle", "zoom_steps", "push"}


def _anim_sig(layer):
    """Moves of a layer, used to check that the parts of a scene stay glued."""
    return json.dumps([a for a in layer.get("anim", [])], sort_keys=True)


def lint_plan(plan, media_dir="."):
    """Mistakes that make an edit look amateur, found BEFORE building / rendering.
    Returns (errors, warnings): lists of French messages.
      * cut-out character / part shown over the ORIGINAL picture (the original stays
        visible behind -> "ghost", a second copy of the character),
      * cut-out part without its repainted background, or not glued to it (different
        position, size, pivot or moves -> it comes apart from the picture),
      * a body part ROTATED (looks torn off) instead of bent with the Bend effect,
      * zooms that end up too far in (feet / hands framed instead of the face)."""
    errors, warns = [], []
    W, H = plan.get("width", 1080), plan.get("height", 1920)
    layers = [L for L in plan.get("layers", []) if L.get("type") in ("image", "video")]

    def t(L):
        try:
            return layer_times(plan, L)
        except Exception:
            return (0.0, 0.0)

    def overlap(a, b):
        (s0, e0), (s1, e1) = t(a), t(b)
        return min(e0, e1) - max(s0, s1) > 1.0 / plan.get("fps", 30)

    cut_infos = {}
    for L in layers:
        src = L.get("src", "")
        if not src.endswith("_perso.png"):
            continue
        name = src[:-len("_perso.png")]
        jp = os.path.join(media_dir, name + "_cutout.json")
        info = None
        if os.path.exists(jp):
            try:
                info = json.load(open(jp))
            except Exception:
                info = None
        d = os.path.dirname(src)
        rel = (lambda f: os.path.join(d, f) if d else f)  # noqa: E731
        fond = rel(info["fond"]) if info and info.get("fond") else name + "_fond.png"
        originals = {name + "_source.png"}
        if info:
            originals |= {rel(info.get("source", "")), info.get("original", ""), rel(os.path.basename(info.get("original", "")))}
        cut_infos[src] = info
        lab = L.get("label", src)
        mates = [M for M in layers if M is not L and overlap(L, M)]
        ghosts = [M for M in mates if M.get("src") in originals]
        if ghosts:
            errors.append(f"FANTÔME : « {lab} » (découpe) est affiché par-dessus l'image D'ORIGINE "
                          f"« {ghosts[0].get('label', ghosts[0].get('src'))} » : le personnage reste visible derrière. "
                          f"Mets le fond repeint {fond} sous la découpe (jamais l'original).")
        bg = [M for M in mates if M.get("src") == fond]
        is_part = bool(info and info.get("part")) or "PARTIE" in str(lab).upper()
        moving = bool(L.get("fx")) or bool(L.get("anim"))
        if not bg and (info is None or info.get("fond") or is_part):
            if is_part or not L.get("no_camera"):
                errors.append(f"« {lab} » : pas de fond repeint ({fond}) en dessous pendant qu'elle est affichée : "
                              "quand elle bouge on voit un trou ou le personnage d'origine. "
                              "Relance cutout.py sans --no-bg et pose le fond au même endroit.")
        for M in bg:
            # the part must lie ON its background (centre inside the background's rectangle);
            # a fixed 400 px radius wrongly refused the legs of a tall (9:16) picture
            msz = M.get("size") or [W, H]
            same = all(abs(float(M.get(k, W / 2 if k == "x" else H / 2)) - float(L.get(k, W / 2 if k == "x" else H / 2)))
                       < max(400.0, float(msz[j]) / 2) for j, k in enumerate(("x", "y")))
            if (M.get("pivot") != L.get("pivot")) or _anim_sig(M) != _anim_sig(L) or not same \
                    or abs(t(M)[0] - t(L)[0]) > 1e-3:
                errors.append(f"« {lab} » et son fond « {M.get('label', fond)} » n'ont pas le même pivot / les mêmes "
                              "mouvements / le même début : la découpe va se décoller de l'image. Donne-leur "
                              "exactement les mêmes 'anim', 'pivot' et 'start'.")
        if is_part:
            own = [a.get("p") for a in L.get("anim", [])]
            fond_moves = {a.get("p") for M in bg for a in M.get("anim", [])}
            rot = [p for p in own if p in ROTATING_PRESETS - fond_moves or p in ("spin_in", "spin_out", "tilt",
                                                                                  "sway", "wiggle", "walk")]
            if any(a.get("p") == "keys" and a.get("prop") == "rot" for a in L.get("anim", [])) or rot:
                errors.append(f"« {lab} » est une PARTIE du corps qu'on fait TOURNER ({', '.join(rot) or 'keys rot'}) : "
                              "ça donne l'impression qu'on lui arrache le membre. Une partie se PLIE avec l'effet "
                              "Bend (fx 'bend' / 'bend_keys', côté fixe = l'articulation), elle ne tourne jamais.")
            if moving and not any(f.get("p") in ("bend", "bend_keys") for f in L.get("fx", [])):
                warns.append(f"« {lab} » : partie découpée sans effet Bend : elle ne fait que suivre la caméra.")
    # zooms
    for L in plan.get("layers", []):
        if L.get("type") not in ("image", "video") or L.get("no_camera"):
            continue
        try:
            c = compile_layer(plan, L)
        except Exception as ex:  # noqa: BLE001
            errors.append(f"« {L.get('label')} » : {ex}")
            continue
        sc = c["props"]["scale"]
        if isinstance(sc, list) and sc:
            s0, s1 = c["times"]
            hold = []
            fps_ = plan.get("fps", 30)
            base_sc = L.get("scale", 1.0)
            base_sc = float(base_sc if isinstance(base_sc, (int, float)) else base_sc[0]) or 1.0
            for i, (f, v, _) in enumerate(sc):
                # a HOLD = the value stays (almost) the same until the next key / the end
                nf, nv = (sc[i + 1][0], sc[i + 1][1][0]) if i + 1 < len(sc) else (int(s1 * fps_), v[0])
                if (nf - f) / fps_ > 0.35 and abs(nv - v[0]) < 0.03 * v[0]:
                    hold.append(v[0] / base_sc)
            if hold and max(hold) > 1.45:
                warns.append(f"« {L.get('label')} » reste zoomé à {max(hold) * 100:.0f} % pendant plus de 0,35 s : "
                             "trop serré (on risque de cadrer les pieds / une main). Garde les zooms qui TIENNENT "
                             "sous ~130 % ; les gros zooms (150-190 %) seulement en atterrissage qui revient à 100 %.")
        piv = L.get("pivot") or (L.get("_framed") or {}).get("pivot")
        if piv and float(piv[1]) > 0.7 * H:
            warns.append(f"« {L.get('label')} » : pivot des zooms très bas ({piv[1]:.0f}/{H}) : les zooms "
                         "partent vers le bas du personnage (pieds). Mets le pivot sur son VISAGE.")
    return errors, warns


def check_plan(plan, media_dir=".", force=False, log=print):
    """Prints the lint and stops (SystemExit) on errors unless force=True."""
    errors, warns = lint_plan(plan, media_dir)
    for w in warns:
        log("  ⚠ " + w)
    for e in errors:
        log("  ✗ " + e)
    if errors and not force:
        raise SystemExit(f"{len(errors)} erreur(s) bloquante(s) dans le plan (corrige-les, ou --force pour passer outre).")
    return errors, warns


INSET_LEAD = 0.4     # the box appears this long before the cut (refs: ~12 frames)
STRIP_DUR = 0.2


def make_inset(shot, s, W, H, F):
    """Reference transition: the NEXT shot appears small (about a quarter of the screen,
    lower-middle, a bit blurred), grows fast then slower to about half the screen while the
    current shot keeps playing behind, and on the cut fills the screen in 3 frames with
    motion blur. It ends EXACTLY framed like the next shot, so the hand-over is invisible."""
    main = shot[0]
    lay = {"type": main["type"], "label": f"INSET -> {main['label']}", "start": round(s - INSET_LEAD, 3),
           "end": round(s, 3), "pivot": [W / 2, H / 2], "mirror_edges": False, "no_camera": True,
           "motion_blur": 1.6,
           "anim": [{"p": "keys", "prop": "scale", "keys": [[s - INSET_LEAD, 0.26], [s - 3 * F, 0.52, "out"],
                                                            [s, 1.0, "expo_in"]]},
                    {"p": "keys", "prop": "pos", "keys": [[s - INSET_LEAD, [0, round(0.12 * H)]],
                                                          [s - 3 * F, [0, round(0.06 * H)], "out"],
                                                          [s, [0, 0], "expo_in"]]}],
           "fx": [{"p": "blur_in", "at": s - INSET_LEAD, "dur": 0.12, "strength": 0.3}],
           "note": "TRANSITION INSET (réf.) : le plan suivant apparaît en petit cadre en bas au centre, "
                   "grandit vite puis ralentit (~50 % de l'écran) pendant que le plan actuel continue derrière, "
                   "puis remplit l'écran en 3 images avec flou de mouvement. Même cadrage que le plan suivant."}
    if main.get("_source"):          # scene: the inset shows the ORIGINAL picture (character included)
        lay["src"] = main["_source"]
        for k in ("size", "x", "y"):
            lay[k] = main[k]
        lay["fit"] = "none"
    else:
        lay["src"] = main["src"]
        lay["frame_with"] = main["label"]
        if main.get("in") is not None:
            lay["in"] = round(max(0.0, main["in"] - INSET_LEAD), 3)
    return lay


def _apply_transitions(p):
    """Layer shortcut "transition_in": "inset" | "strip" (hand-written plans get exactly
    the same transitions as auto_plan.py): inset = an extra layer of this shot, small box
    that grows over the previous shot; strip = this shot opens from a thin vertical strip
    while the shots ending at its start stay visible STRIP_DUR longer."""
    W, H, F = p["width"], p["height"], 1.0 / p["fps"]
    out = []
    layers = p["layers"]
    for L in layers:
        tr = L.get("transition_in")
        if tr and L.get("type") in ("image", "video"):
            s = layer_times(p, L)[0]
            if tr == "inset":
                L.setdefault("label", L.get("src", "plan"))
                out.append(make_inset([L], s, W, H, F))
            elif tr == "strip":
                L.setdefault("anim", []).append({"p": "keys", "prop": "scale",
                                                 "keys": [[s, [0.04, 1.0]], [s + STRIP_DUR, [1.0, 1.0], "expo_out"]]})
                for M in layers:
                    if M is not L and M.get("type") in ("image", "video") and abs(layer_times(p, M)[1] - s) < F / 2:
                        M["end"] = round(layer_times(p, M)[1] + STRIP_DUR, 3)
            else:
                raise ValueError(f"transition_in inconnue: {tr} (choix: inset, strip)")
            L.pop("transition_in", None)
        out.append(L)
    p["layers"] = out


def expand_plan(plan):
    """Returns a copy of the plan where:
    * plan["camera"] presets are added to every image/video layer visible at that time
      (a camera move = the same move on every clip on screen),
    * plan["fx"] presets go on a full-screen adjustment layer "FX GLOBAL" on top.
    """
    import copy
    p = copy.deepcopy(plan)
    p.setdefault("fps", 30)
    p.setdefault("width", 1080)
    p.setdefault("height", 1920)
    p.setdefault("layers", [])
    _apply_transitions(p)
    layers = p["layers"]
    for cam in p.get("camera", []):
        a = resolve_args(p, {k: v for k, v in cam.items()})
        t0 = a.get("at", a.get("start"))
        t1 = a.get("end", t0)
        for L in layers:
            if L.get("type") not in ("image", "video") or L.get("no_camera"):
                continue
            s, e = layer_times(p, L)
            if s - 1e-6 <= t1 and t0 < e - 1e-6:
                L.setdefault("anim", []).append(dict(cam))
    grade = p.get("grade")
    if isinstance(grade, str):
        if grade not in GRADES:
            raise ValueError(f"grade inconnu: {grade} (choix: {', '.join(GRADES)})")
        grade = GRADES[grade]
    if grade:
        layers.append({"type": "adjust", "label": "ETALONNAGE", "start": 0, "end": p["duration"],
                       "fx": [dict(g) for g in grade], "motion_blur": None, "mirror_edges": False,
                       "note": "étalonnage global (contraste, saturation, netteté, vignette)"})
    if p.get("fx"):
        layers.append({"type": "adjust", "label": "FX GLOBAL", "start": 0, "end": p["duration"],
                       "fx": p["fx"], "motion_blur": None, "mirror_edges": False})
    return p
