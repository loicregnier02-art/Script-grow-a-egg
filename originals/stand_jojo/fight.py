"""Lanceur multi-personnages (Enzo + Vito + Stand) sur le moteur du skill anime-frame-studio.

Chaque image dessinee est RECONSTRUITE depuis la construction en volumes (pose interpolee,
camera 3D, retard des cheveux / tissus, vent) : aucun dessin n'est deplace tel quel.
Sorties par plan : cels/ (genga, final, owner), strokes/, genga/, final/, drawings.json.

  python3 fight.py C01 --keys        # cles seules (validation)
  python3 fight.py C01               # plan complet
"""
import copy, importlib, json, math, os, sys
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "afs"))
import rig, ink, compose, fx  # noqa: E402

CAST = {"E": "enzo_v1.json", "V": "vito_v1.json", "S": "verde_lama_v1.json"}
OWN = {"E": 1, "V": 2, "S": 3}
CAST_PATH = os.path.join(HERE, "01_CHARACTER", "cast_v1.json")
GROUND = -4.76
PREVIEW = 0.5 if "--preview" in sys.argv else 1


# ------------------------------------------------------------------ casting (fusion des fiches)
def merge():
    out = {"name": "cast (Enzo, Vito, Verde Lama)", "mirror": True, "joints": [], "palette": {}, "groups": []}
    for p, fn in CAST.items():
        c = json.load(open(os.path.join(HERE, "01_CHARACTER", fn)))
        pre = p + "_"
        for j in c["joints"]:
            out["joints"].append({"name": pre + j["name"], "parent": pre + j["parent"] if j["parent"] else None, "offset": j["offset"]})
        for k, v in c["palette"].items():
            out["palette"][pre + k] = v
        for g in c["groups"]:
            g = copy.deepcopy(g)
            g["name"] = pre + g["name"]; g["owner_id"] = OWN[p]; g["actor"] = p
            if "zbias_joint" in g: g["zbias_joint"] = pre + g["zbias_joint"]
            if "color" in g: g["color"] = pre + g["color"]
            for pr in g["prims"]:
                for k in ("joint", "a", "b", "lag_joint"):
                    if k in pr: pr[k] = pre + pr[k]
                if "id" in pr: pr["id"] = pre + pr["id"]
                if "color" in pr: pr["color"] = pre + pr["color"]
            for d in g.get("details", []):
                for k in ("joint", "a", "b", "prim"):
                    if k in d: d[k] = pre + d[k]
                if "color" in d: d["color"] = pre + d["color"]
                if d["type"] == "face":
                    d["cfg"] = c["face"]; d["who"] = p
            out["groups"].append(g)
    json.dump(out, open(CAST_PATH, "w"))
    return rig.load_character(CAST_PATH)


# ------------------------------------------------------------------ poses
EASE = {"lin": lambda t: t, "in": lambda t: t * t, "out": lambda t: 1 - (1 - t) ** 2, "io": lambda t: t * t * (3 - 2 * t),
        "in3": lambda t: t ** 3, "out3": lambda t: 1 - (1 - t) ** 3, "snap": lambda t: 1 - (1 - t) ** 5, "hold": lambda t: 0.0}


def blend(a, b, t):
    if isinstance(a, dict) or isinstance(b, dict):
        a, b = a or {}, b or {}
        return {k: blend(a.get(k, _zero(b.get(k))), b.get(k, _zero(a.get(k))), t) for k in set(a) | set(b)}
    if isinstance(a, (list, tuple)):
        return [x + (y - x) * t for x, y in zip(a, b)]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    return b if t >= 0.5 else a


def _zero(v):
    if isinstance(v, dict): return {}
    if isinstance(v, (list, tuple)): return [0.0] * len(v)
    if isinstance(v, (int, float)): return 0.0
    return v


def interp(keys, f):
    """keys = [(frame, pose, ease_vers_la_suivante)] ; 'stretch' (smear) n'existe que sur sa propre image."""
    if f <= keys[0][0]:
        p = copy.deepcopy(keys[0][1])
    elif f >= keys[-1][0]:
        p = copy.deepcopy(keys[-1][1])
    else:
        for (f0, p0, e), (f1, p1, _) in zip(keys, keys[1:]):
            if f0 <= f <= f1:
                t = EASE[e]((f - f0) / (f1 - f0))
                p = blend({k: v for k, v in p0.items() if k != "stretch"}, {k: v for k, v in p1.items() if k != "stretch"}, t)
                break
    exact = [k for k in keys if k[0] == f]
    p.pop("stretch", None)
    if exact and "stretch" in exact[0][1]:
        p["stretch"] = exact[0][1]["stretch"]
    return p


def mpose(P):
    out = {"roots": {}, "stretch": {}, "expr": {}}
    for a, pose in P.items():
        pre = a + "_"
        for k, v in pose.items():
            if k == "root":
                out["roots"][pre + "pelvis"] = v
            elif k == "stretch":
                out["stretch"].update({pre + kk: vv for kk, vv in v.items()})
            elif k == "expr":
                out["expr"][a] = v
            elif k == "hide":
                continue
            else:
                out[pre + k] = v
    return out


# ------------------------------------------------------------------ plan
def load_cut(name):
    m = importlib.import_module(f"cuts.{name}")
    return m.CUT


def drawing_frames(cut):
    """exposition : en 2 par defaut, en 1 sur les plages 'ones'."""
    n = cut["frames"]; ones = cut.get("ones", [])
    dmap = []
    for f in range(n):
        if any(a <= f <= b for a, b in ones):
            dmap.append(f)
        else:
            d = f - (f % 2)
            # ne pas tenir un dessin d'avant une plage en 1
            dmap.append(d)
    return dmap


def cam_at(cut, f):
    ks = cut["camera"]
    if f <= ks[0][0]: c = ks[0][1]
    elif f >= ks[-1][0]: c = ks[-1][1]
    else:
        for (f0, a, e), (f1, b, _) in zip(ks, ks[1:]):
            if f0 <= f <= f1:
                c = blend(a, b, EASE[e]((f - f0) / (f1 - f0))); break
    return c


def scene_pose(cut, f):
    P = {a: interp(k, f) for a, k in cut["actors"].items()}
    return P


def visible(cut, f):
    vis = set()
    for a, ks in cut["actors"].items():
        if not interp(ks, f).get("hide"):
            vis.add(a)
    return vis


def task_list(cut, keys_only=False):
    dmap = drawing_frames(cut)
    dframes = sorted(set(dmap))
    keyframes = sorted({k[0] for ks in cut["actors"].values() for k in ks})
    if keys_only:
        dframes = [f for f in dframes if f in keyframes] or keyframes
    ch = rig.load_character(CAST_PATH)
    tasks, prev = [], None
    track = [(a, j) for a in cut["actors"] for j in ("head", "pelvis", "chest")]
    for f in sorted(set(dmap) if not keys_only else dframes):
        P = scene_pose(cut, f)
        mp = mpose(P)
        Wj = rig.fk(ch, mp)
        pos = {f"{a}_{j}": Wj[f"{a}_{j}"][0] for a, j in track}
        lag = {}
        k = cut.get("hair_lag", 1.0)
        for n, p in pos.items():
            lag[n] = np.clip(-(p - prev[n]) * k, -0.9, 0.9).tolist() if prev else [0, 0, 0]
        prev = pos
        if keys_only and f not in dframes:
            continue
        cam = dict(cam_at(cut, f))
        tr = cut.get("track")
        if tr:  # camera qui suit un personnage (panoramique) : on recadre sur sa projection
            a, j, tx, ty, wgt = tr
            q = rig.Camera(yaw=cam["yaw"], pitch=cam["pitch"], scale=cam["scale"], center=(0, 0)).screen(Wj[f"{a}_{j}"][0])[0]
            cam["cx"] = cam["cx"] * (1 - wgt) + (tx - q[0]) * wgt
            cam["cy"] = cam["cy"] * (1 - wgt) + (ty - q[1]) * wgt
        w = cut.get("wind", [0, 0, 0])
        wind = w(f) if callable(w) else w
        tasks.append(dict(f=f, pose=mp, cam=cam, lag=lag, wind=list(wind), vis=sorted(visible(cut, f)),
                          key=f in keyframes))
    return tasks, dmap


def render_one(args):
    cutname, outdir, t, size, ss = args
    ch = rig.load_character(CAST_PATH)
    ch["groups"] = [g for g in ch["groups"] if g["actor"] in t["vis"]]
    for g in ch["groups"]:
        for pr in g["prims"]:
            if pr["type"] == "spikes":
                pr["_wind"] = t["wind"]
    W, H = size
    c = dict(t["cam"])
    pv = PREVIEW
    if pv != 1:
        W, H = int(W * pv), int(H * pv); c.update(scale=c["scale"] * pv, cx=c["cx"] * pv, cy=c["cy"] * pv)
    cam = rig.Camera(yaw=c["yaw"], pitch=c["pitch"], scale=c["scale"] * ss, center=(c["cx"] * ss, c["cy"] * ss))
    lag = {k: np.array(v) for k, v in t["lag"].items()}
    dr = rig.render_character(ch, t["pose"], cam, c.get("light", [-0.6, -0.8]), W * ss, H * ss, ss=ss,
                              expr=t["pose"]["expr"], hair_lag=lag, seed=t["f"])
    f = t["f"]
    gl = compose.genga_layer(dr)
    fl = compose.final_layer(dr)
    ink.downsample(ink.to_image(gl), ss).save(os.path.join(outdir, "cels", f"{f:04d}_genga.png"))
    ink.downsample(ink.to_image(fl), ss).save(os.path.join(outdir, "cels", f"{f:04d}_final.png"))
    own = Image.fromarray((dr.owner.astype(np.uint8) * 60)).resize((W, H), Image.NEAREST)
    own.save(os.path.join(outdir, "cels", f"{f:04d}_owner.png"))
    strokes = {k: [{**s, "points": (np.array(s["points"]) / ss).round(2).tolist(), "width": round(s["width"] / ss, 2)} for s in v]
               for k, v in dr.strokes.items()}
    json.dump({"frame": f, "size": [W, H], "layers": strokes}, open(os.path.join(outdir, "strokes", f"{f:04d}.json"), "w"))
    j2 = {k: (np.array(v) / ss).tolist() for k, v in dr.joints2d.items()}
    json.dump(j2, open(os.path.join(outdir, "cels", f"{f:04d}_j2d.json"), "w"))
    return f


def render_cut(name, keys_only=False, procs=4):
    cut = load_cut(name)
    outdir = os.path.join(HERE, "cuts", name + ("_keys" if keys_only else ""))
    for sub in ("cels", "strokes", "genga", "final"):
        os.makedirs(os.path.join(outdir, sub), exist_ok=True)
    tasks, dmap = task_list(cut, keys_only)
    size, ss = cut.get("size", [1280, 720]), (1 if PREVIEW != 1 else cut.get("ss", 2))
    with Pool(procs) as pool:
        for f in pool.imap_unordered(render_one, [(name, outdir, t, size, ss) for t in tasks]):
            print("dessin", f, flush=True)
    json.dump({"frames": dmap, "drawings": [{"f": t["f"], "key": t["key"], "cam": t["cam"]} for t in tasks]},
              open(os.path.join(outdir, "drawings.json"), "w"))
    import composite
    if PREVIEW != 1:
        cut = dict(cut, size=[int(v * PREVIEW) for v in cut.get("size", [1280, 720])])
        for t in tasks:
            t["cam"] = dict(t["cam"], scale=t["cam"]["scale"] * PREVIEW, cx=t["cam"]["cx"] * PREVIEW, cy=t["cam"]["cy"] * PREVIEW)
        cut["fx"] = [dict(e, pos=[[x * PREVIEW, y * PREVIEW] for x, y in e["pos"]]) if e.get("type") == "menacing" else e for e in cut.get("fx", [])]
    composite.compose_cut(name, outdir, cut, dmap, tasks, keys_only)
    return outdir


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    if not os.path.exists(CAST_PATH) or "--merge" in sys.argv:
        merge()
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        render_cut(sys.argv[1], keys_only="--keys" in sys.argv)
