"""Frame-by-frame redraw of MY pencil drawings (Enzo A1, Vito guard) on a skeleton.
Each frame = a new drawing whose strokes follow the posed bones (linear blend skinning),
from hand-set key poses with ease/arcs/overshoot, plus hair follow-through and smear ghosts.
Output: one Krita batch that draws every frame on an animated layer."""
import json, math, sys
sys.path.insert(0, '.')
from scale_ops import scale

def R(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return lambda v: (v[0] * c - v[1] * s, v[0] * s + v[1] * c)
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def ang(v): return math.degrees(math.atan2(v[1], v[0]))

def ease(t, kind="io"):
    t = max(0.0, min(1.0, t))
    return {"io": 3 * t * t - 2 * t ** 3, "out": 1 - (1 - t) ** 3, "in": t ** 3, "snap": 1 - (1 - t) ** 6, "lin": t}[kind]

def interp(keys, f):
    """keys: [(frame, {param: value}, ease)] -> params at f (missing params = 0)."""
    names = set(k for _, p, *_ in keys for k in p)
    if f <= keys[0][0]: return {n: keys[0][1].get(n, 0.0) for n in names}
    for i in range(len(keys) - 1):
        f0, p0 = keys[i][0], keys[i][1]; f1, p1 = keys[i + 1][0], keys[i + 1][1]
        e = keys[i][2] if len(keys[i]) > 2 else "io"
        if f0 <= f <= f1:
            t = ease((f - f0) / (f1 - f0), e)
            return {n: p0.get(n, 0.0) + (p1.get(n, 0.0) - p0.get(n, 0.0)) * t for n in names}
    return {n: keys[-1][1].get(n, 0.0) for n in names}

class Rig:
    def __init__(self, J, strokes, head_idx, hair_idx):
        self.J, self.strokes = J, strokes
        self.bones = {"spine": ("P", "C"), "head": ("N", "H"), "bu": ("BS", "BE"), "bf": ("BE", "BW"), "fu": ("FS", "FE"), "ff": ("FE", "FW"),
                      "bt": ("BH", "BK"), "bs": ("BK", "BA"), "ft": ("FH", "FK"), "fs": ("FK", "FA")}
        self.head_idx, self.hair_idx = head_idx, hair_idx
        NB = {"spine": {"bu", "fu", "bt", "ft"}, "bu": {"spine", "bf"}, "fu": {"spine", "ff"}, "bf": {"bu"}, "ff": {"fu"},
              "bt": {"spine", "bs"}, "ft": {"spine", "fs"}, "bs": {"bt"}, "fs": {"ft"}}
        self.bind = []
        for si, s in enumerate(strokes):
            if si in head_idx:
                self.bind.append([[("head", 1.0)] for _ in s["points"]]); continue
            near = [min((self.seg_dist(p, *[J[n] for n in self.bones[k]]), k) for k in self.bones if k != "head")[1] for p in s["points"]]
            dom = max(set(near), key=near.count)
            allowed = {dom} | NB[dom]
            b = []
            for p in s["points"]:
                d = sorted((self.seg_dist(p, *[J[n] for n in self.bones[k]]), k) for k in allowed)
                d1, k1 = d[0]
                if len(d) > 1 and d[1][0] < d1 * 1.35 + 6:
                    d2, k2 = d[1]; w1 = d2 / (d1 + d2 + 1e-6); b.append([(k1, w1), (k2, 1 - w1)])
                else:
                    b.append([(k1, 1.0)])
            self.bind.append(b)

    @staticmethod
    def seg_dist(p, a, b):
        ab = sub(b, a); t = max(0, min(1, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / (ab[0] ** 2 + ab[1] ** 2 + 1e-6)))
        q = (a[0] + ab[0] * t, a[1] + ab[1] * t); return math.hypot(p[0] - q[0], p[1] - q[1])

    def pose(self, q):
        J = self.J; P = J["P"]; Pn = (P[0] + q.get("dx", 0), P[1] + q.get("dy", 0))
        r0, rs = q.get("r0", 0), q.get("rs", 0)
        def T(pt, a, piv=P, npiv=Pn): return add(npiv, R(a)(sub(pt, piv)))
        X = {"P": Pn}
        for n in ("C", "N", "BS", "FS"): X[n] = T(J[n], r0 + rs)
        X["H"] = add(X["N"], R(r0 + rs + q.get("rh", 0))(sub(J["H"], J["N"])))
        for s in ("B", "F"):
            a1 = r0 + rs + q.get(s.lower() + "u", 0)
            X[s + "E"] = add(X[s + "S"], R(a1)(sub(J[s + "E"], J[s + "S"])))
            a2 = a1 + q.get(s.lower() + "f", 0)
            X[s + "W"] = add(X[s + "E"], R(a2)(sub(J[s + "W"], J[s + "E"])))
            X[s + "H"] = T(J[s + "H"], r0)
            a3 = r0 + q.get(s.lower() + "t", 0)
            X[s + "K"] = add(X[s + "H"], R(a3)(sub(J[s + "K"], J[s + "H"])))
            a4 = a3 + q.get(s.lower() + "s", 0)
            X[s + "A"] = add(X[s + "K"], R(a4)(sub(J[s + "A"], J[s + "K"])))
        return X

    def deform(self, q, hair_lag=0.0, stretch=None):
        X = self.pose(q); J = self.J; M = {}
        for k, (a, b) in self.bones.items():
            th = ang(sub(X[b], X[a])) - ang(sub(J[b], J[a]))
            sc = (stretch or {}).get(k, 1.0)
            M[k] = (J[a], X[a], th, sc, sub(J[b], J[a]))
        out = []
        for si, s in enumerate(self.strokes):
            pts = []
            for pi, p in enumerate(s["points"]):
                x = y = 0.0
                for k, w in self.bind[si][pi]:
                    A, An, th, sc, ab = M[k]
                    v = sub(p, A)
                    if sc != 1.0:
                        L = math.hypot(*ab); u = (ab[0] / L, ab[1] / L); along = v[0] * u[0] + v[1] * u[1]
                        v = (v[0] + u[0] * along * (sc - 1), v[1] + u[1] * along * (sc - 1))
                    v = R(th)(v); x += (An[0] + v[0]) * w; y += (An[1] + v[1]) * w
                if si in self.hair_idx and hair_lag:
                    N = X["N"]; v = R(hair_lag * min(1, math.hypot(x - N[0], y - N[1]) / 120))(sub((x, y), N)); x, y = N[0] + v[0], N[1] + v[1]
                pts.append([round(x, 1), round(y, 1)])
            d = dict(s); d["points"] = pts; out.append(d)
        return out, X

def load():
    P = json.load(open('lib/genga_poses.json'))
    EH = json.load(open('lib/enzo_head.json'))['strokes']; VH = json.load(open('lib/vito_head.json'))['strokes']
    A1 = [op for op in json.load(open('genga/A1_enzo.json'))['ops'] if op['tool'] == 'ink_stroke' and op['args']['layer'] == 'ENZO' and 'include' not in op][0]['args']['strokes']
    eh = scale(json.loads(json.dumps(EH)), 603, 250, 605, 285, .62, .85, 0)
    enzo = eh + A1
    EJ = {"P": (592, 590), "C": (602, 400), "N": (606, 348), "H": (605, 285), "BS": (540, 380), "BE": (574, 480), "BW": (636, 405),
          "FS": (668, 380), "FE": (708, 486), "FW": (732, 404), "BH": (565, 605), "BK": (512, 775), "BA": (480, 955),
          "FH": (625, 605), "FK": (712, 765), "FA": (736, 955)}
    DX = -340
    vh = scale(json.loads(json.dumps(VH)), 520, 470, 1318 + DX, 288, .24, .9, 0)
    vbody = scale(json.loads(json.dumps(P["vito_guard"])), 0, 0, DX, 0, 1, 1, 0)
    vito = vh + vbody
    VJ = {k: (v[0] + DX, v[1]) for k, v in {"P": (1330, 580), "C": (1330, 400), "N": (1326, 350), "H": (1318, 288), "FS": (1262, 392), "FE": (1225, 480),
          "FW": (1200, 410), "BS": (1394, 400), "BE": (1378, 488), "BW": (1322, 420), "FH": (1290, 600), "FK": (1250, 800), "FA": (1240, 955),
          "BH": (1400, 600), "BK": (1430, 800), "BA": (1455, 955)}.items()}
    return (Rig(EJ, enzo, set(range(len(eh))), set(range(29, len(eh)))),
            Rig(VJ, vito, set(range(len(vh))), set()))
