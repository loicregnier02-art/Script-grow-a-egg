"""xsheet.py - feuille d'exposition : cles + timing -> liste d'images.

Format "sequence" (dans le shot JSON) :
  {"key": "K1", "hold": 8}                      cle exposee 8 images
  {"to": "K2", "frames": 6, "on": 2,             intervalles vers K2 sur 6 images, en 2s
   "ease": "in" | "out" | "inout" | "linear",   (ou "spacing": [0.1, 0.35, 0.8] explicite)
   "via": {"pose": "BD1", "at": 0.5},           breakdown (pose dessinee) au milieu
   "drag": {"wrist_R": 1, "head": 1},           retard en dessins (overlap/follow-through)
   "arc": 0.2}                                   arc vertical ajoute a la racine
  {"to": "K2", "frames": 1, "smear": true, ...} image de smear (pose avec 'stretch')

Les cles ne sont PAS repetees automatiquement : ecrire {"key": "K2", "hold": n} apres le "to".
Chaque dessin recoit un numero de cellule (A1, A2, ...). Les cles sont marquees key=True.
"""
from __future__ import annotations

import copy
import numpy as np

EASES = {
    "linear": lambda t: t,
    "in": lambda t: t * t,                      # depart lent (slow-in au depart de la cle A)
    "out": lambda t: 1 - (1 - t) ** 2,           # arrivee lente sur la cle B
    "inout": lambda t: 3 * t * t - 2 * t * t * t,
    "in3": lambda t: t ** 3,
    "out3": lambda t: 1 - (1 - t) ** 3,
}


def _lerp(a, b, t):
    return a + (b - a) * t


def blend_pose(pa, pb, t, drag=None, ti_func=None):
    """Interpole deux poses. drag = {joint: dt} (dt en fraction de segment)."""
    out = {}
    keys = set(pa) | set(pb)
    for k in keys:
        if k in ("root", "stretch", "expr", "smear", "name", "hair_lag"):
            continue
        a = np.array(pa.get(k, [0, 0, 0]), float)
        b = np.array(pb.get(k, [0, 0, 0]), float)
        tk = t
        if drag:
            for j, dt in drag.items():
                if k.startswith(j):
                    tk = float(np.clip(t - dt, 0, 1))
        out[k] = _lerp(a, b, tk).tolist()
    ra, rb = pa.get("root", {}), pb.get("root", {})
    out["root"] = {
        "pos": _lerp(np.array(ra.get("pos", [0, 0, 0]), float), np.array(rb.get("pos", [0, 0, 0]), float), t).tolist(),
        "rot": _lerp(np.array(ra.get("rot", [0, 0, 0]), float), np.array(rb.get("rot", [0, 0, 0]), float), t).tolist(),
    }
    # l'etirement (smear) ne s'interpole PAS : les intervalles gardent des volumes
    # stables ; seules les images marquees smear sont etirees (controle qc bones)
    sa, sb = pa.get("stretch", {}), pb.get("stretch", {})
    if sa and sb:
        out["stretch"] = {j: _lerp(sa.get(j, 1.0), sb.get(j, 1.0), t) for j in set(sa) | set(sb)}
    ea, eb = pa.get("expr", {}), pb.get("expr", {})
    ex = {}
    for j in set(ea) | set(eb):
        va, vb = ea.get(j, eb.get(j)), eb.get(j, ea.get(j))
        if isinstance(va, list):
            ex[j] = _lerp(np.array(va, float), np.array(vb, float), t).tolist()
        else:
            # les expressions basculent sur le dessin le plus proche (pas de "fondu" de visage)
            ex[j] = vb if t >= 0.5 else va
            if j in ("eye_open", "mouth_open"):
                ex[j] = _lerp(va, vb, t)
    out["expr"] = ex
    return out


def expand(shot):
    """Retourne (frames, drawings) :
    frames   = liste (par image a 24 i/s) de numeros de dessin
    drawings = liste de dicts {cel, pose, key, kind, chart, smear}"""
    keys = shot["keys"]
    letter = shot.get("cel_letter", "A")
    frames, drawings = [], []
    prev_key = None

    def add_drawing(pose, kind, name=None, chart=None, smear=False):
        num = len(drawings) + 1
        drawings.append({"cel": f"{letter}{num}", "pose": pose, "key": kind == "key",
                         "kind": kind, "key_name": name, "chart": chart, "smear": smear})
        return len(drawings) - 1

    for item in shot["sequence"]:
        if "key" in item:
            name = item["key"]
            pose = copy.deepcopy(keys[name])
            di = add_drawing(pose, "key", name, smear=pose.get("smear", False))
            frames += [di] * int(item.get("hold", 2))
            prev_key = name
        elif "to" in item:
            assert prev_key is not None, "un 'to' doit suivre une cle"
            pa, pb = keys[prev_key], keys[item["to"]]
            on = int(item.get("on", 2))
            nfr = int(item["frames"])
            n = max(1, nfr // on)
            if "spacing" in item:
                ts = list(item["spacing"])
                n = len(ts)
                on = max(1, nfr // n)
            else:
                f = EASES[item.get("ease", "linear")]
                ts = [f((i + 1) / (n + 1)) for i in range(n)]
            via = item.get("via")
            drag = item.get("drag")
            drag_t = {j: d / (n + 1) for j, d in (drag or {}).items()}
            chart = [0.0] + [round(t, 3) for t in ts] + [1.0]
            # la charte se dessine sur la feuille de la CLE de depart (convention genga)
            for dd in reversed(drawings):
                if dd["key"] and dd["key_name"] == prev_key:
                    dd["chart"] = chart
                    dd["chart_to"] = item["to"]
                    break
            for i, t in enumerate(ts):
                if via:
                    pv = keys[via["pose"]]
                    at = via.get("at", 0.5)
                    if t <= at:
                        pose = blend_pose(pa, pv, t / at, drag_t)
                    else:
                        pose = blend_pose(pv, pb, (t - at) / (1 - at), drag_t)
                else:
                    pose = blend_pose(pa, pb, t, drag_t)
                if item.get("arc"):
                    pose["root"]["pos"][1] += item["arc"] * np.sin(np.pi * t)
                kind = "breakdown" if via and abs(t - via.get("at", 0.5)) < 0.5 / (n + 1) else "inbetween"
                if item.get("smear"):
                    kind = "smear"
                    pose["smear"] = True
                    for j, k in item.get("stretch", {}).items():
                        pose.setdefault("stretch", {})[j] = k
                di = add_drawing(pose, kind, smear=bool(item.get("smear")))
                frames += [di] * on
            # le reste (si frames non multiple de on) va au dernier dessin
            frames += [frames[-1]] * (nfr - n * on) if nfr > n * on else []
        elif "hold_last" in item:
            frames += [frames[-1]] * int(item["hold_last"])
    return frames, drawings


def xsheet_table(frames, drawings, fps=24):
    """Feuille d'exposition texte (colonne par seconde, comme une vraie X-sheet)."""
    lines = ["frame | cel   | type", "------+-------+-----------"]
    last = None
    for f, di in enumerate(frames):
        d = drawings[di]
        mark = d["cel"] if di != last else "  |"
        typ = d["kind"] if di != last else ""
        lines.append(f"{f + 1:5d} | {mark:5s} | {typ}")
        if (f + 1) % fps == 0:
            lines.append(f"------ {((f + 1) // fps)} s ------")
        last = di
    return "\n".join(lines)
