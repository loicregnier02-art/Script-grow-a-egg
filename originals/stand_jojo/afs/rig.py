"""rig.py - construction du personnage en volumes et dessin d'une image.

Chaque image est REDESSINEE depuis la construction (squelette 3D + volumes) :
silhouettes, raccourcis, chevauchements, ombres et details sont recalcules
pour la pose de cette image. Ce n'est pas un decoupage deplace (cut-out).

Conventions
-----------
* Unite = 1 hauteur de tete. Monde : x = gauche du personnage, y = haut,
  z = vers la camera quand le personnage fait face.
* Rotation locale [rx, ry, rz] en degres, appliquee R = Ry @ Rx @ Rz.
  - rx > 0 fait tourner +y vers +z : un os qui pointe vers le haut (colonne,
    cou) se penche EN AVANT ; un os qui pointe vers le bas (bras, cuisse)
    part EN ARRIERE. Genou : rx > 0 plie normalement. Coude : rx < 0 plie.
  - rz > 0 fait tourner +x vers +y : un membre qui pend part vers +x
    (cote gauche du perso). Bras gauche : rz > 0 = abduction ; bras droit : rz < 0.
  - ry > 0 tourne la face vers +x.
* Camera orthographique : yaw (Ry) puis pitch (Rx, > 0 = plongee).
* Lumiere : vecteur 2D ECRAN pointant VERS la source (ex. [-0.6, -0.8] = haut-gauche).
"""
from __future__ import annotations

import json
import math
import copy
import numpy as np
from PIL import Image, ImageDraw

import ink

# --------------------------------------------------------------------------
# Maths
# --------------------------------------------------------------------------

def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def euler(r):
    rx, ry, rz = [math.radians(v) for v in (list(r) + [0, 0, 0])[:3]]
    return Ry(ry) @ Rx(rx) @ Rz(rz)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


# --------------------------------------------------------------------------
# Chargement du modele (avec miroir automatique _L -> _R)
# --------------------------------------------------------------------------

def _mirror_name(n):
    if n.endswith("_L"):
        return n[:-2] + "_R"
    return n


def _mirror_vec(v):
    return [-v[0], v[1], v[2]]


def load_character(path):
    with open(path) as f:
        ch = json.load(f)
    joints = []
    for j in ch["joints"]:
        joints.append(j)
        if ch.get("mirror", True) and j["name"].endswith("_L"):
            m = copy.deepcopy(j)
            m["name"] = _mirror_name(j["name"])
            m["parent"] = _mirror_name(j["parent"]) if j["parent"] else None
            m["offset"] = _mirror_vec(j["offset"])
            joints.append(m)
    ch["joints"] = joints
    groups = []
    for g in ch["groups"]:
        groups.append(g)
        if ch.get("mirror", True) and g["name"].endswith("_L"):
            m = copy.deepcopy(g)
            m["name"] = _mirror_name(g["name"])
            for p in m["prims"]:
                for k in ("joint", "a", "b"):
                    if k in p:
                        p[k] = _mirror_name(p[k])
                if "offset" in p:
                    p["offset"] = _mirror_vec(p["offset"])
                for bl in p.get("bulges", []):
                    bl["dir"] = _mirror_vec(bl["dir"])
            for d in m.get("details", []):
                for k in ("joint", "a", "b", "prim"):
                    if k in d:
                        d[k] = _mirror_name(d[k])
                if "uv" in d:
                    d["uv"] = [[-u, v] for u, v in d["uv"]]
            if "zbias_joint" in m:
                m["zbias_joint"] = _mirror_name(m["zbias_joint"])
            groups.append(m)
    ch["groups"] = groups
    ch["_jidx"] = {j["name"]: j for j in joints}
    return ch


def mirror_pose(pose):
    """Pose miroir (gauche<->droite) : utile pour les cycles."""
    out = {}
    for k, v in pose.items():
        if k.endswith("_L"):
            k2 = k[:-2] + "_R"
        elif k.endswith("_R"):
            k2 = k[:-2] + "_L"
        else:
            k2 = k
        if isinstance(v, list) and len(v) == 3:
            out[k2] = [v[0], -v[1], -v[2]]
        else:
            out[k2] = v
    return out


# --------------------------------------------------------------------------
# Cinematique directe
# --------------------------------------------------------------------------

def fk(ch, pose):
    """pose = {joint: [rx,ry,rz], 'root': {'pos':[..],'rot':[..]}, 'stretch': {joint: k}}"""
    root = pose.get("root", {})
    stretch = pose.get("stretch", {})
    W = {}
    for j in ch["joints"]:
        name = j["name"]
        local = euler(pose.get(name, [0, 0, 0]))
        if j["parent"] is None:
            rt = pose.get("roots", {}).get(name, root)
            pos = np.array(rt.get("pos", [0, 0, 0]), float)
            Rw = euler(rt.get("rot", [0, 0, 0])) @ local
        else:
            ppos, pR = W[j["parent"]]
            off = np.array(j["offset"], float) * stretch.get(name, 1.0)
            pos = ppos + pR @ off
            Rw = pR @ local
        W[name] = (pos, Rw)
    return W


class Camera:
    def __init__(self, yaw=0, pitch=0, scale=100, center=(0, 0)):
        self.R = Rx(math.radians(pitch)) @ Ry(math.radians(yaw))
        self.s = float(scale)
        self.c = np.array(center, float)

    def cam(self, p):
        return self.R @ np.asarray(p, float)

    def screen(self, p):
        q = self.cam(p)
        return np.array([self.c[0] + q[0] * self.s, self.c[1] - q[1] * self.s]), q[2]

    def vec2(self, v):
        """Projette un vecteur 3D monde en vecteur 2D ecran (meme echelle que s)."""
        q = self.R @ np.asarray(v, float)
        return np.array([q[0], -q[1]]) * self.s, q[2]


# --------------------------------------------------------------------------
# Primitives -> polygones 2D
# --------------------------------------------------------------------------

def ellipsoid_outline(cam, center, R, radii, n=48):
    M = R @ np.diag(radii)
    Mc = cam.R @ M
    P = Mc[:2]
    S = P @ P.T
    lam, V = np.linalg.eigh(S)
    E = V @ np.diag(np.sqrt(np.maximum(lam, 1e-12)))
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    circ = np.stack([np.cos(th), np.sin(th)])
    c2, depth = cam.screen(center)
    pts = (E @ circ).T * cam.s
    pts[:, 1] *= -1
    return c2 + pts, depth


def capsule_outline(cam, A, B, ra, rb, Ra, bulges=(), m=16, cap_n=10):
    a2, za = cam.screen(A)
    b2, zb = cam.screen(B)
    d = b2 - a2
    L = np.linalg.norm(d)
    dh = d / L if L > 1e-6 else np.array([0.0, 1.0])
    n = np.array([-dh[1], dh[0]])
    t = np.linspace(0, 1, m)
    rl = (ra + (rb - ra) * t) * cam.s
    rr = rl.copy()
    for bl in bulges:
        v2, _ = cam.vec2(Ra @ np.array(bl["dir"], float))
        vis = np.linalg.norm(v2) / cam.s
        if vis < 1e-3:
            continue
        side = float(np.dot(v2 / (np.linalg.norm(v2) + 1e-9), n))
        prof = np.exp(-((t - bl["t"]) / max(bl.get("w", 0.3), 1e-3)) ** 2 * 2.5)
        amp = bl["amp"] * cam.s * prof * vis
        if side > 0:
            rl += amp * side
        else:
            rr += amp * (-side)
    C = a2[None, :] + d[None, :] * t[:, None]
    left = C + n * rl[:, None]
    right = C - n * rr[:, None]
    capB = [b2 + rb * cam.s * (math.cos(th) * n + math.sin(th) * dh)
            for th in np.linspace(0, np.pi, cap_n)]
    capA = [a2 + ra * cam.s * (math.cos(th) * -n + math.sin(th) * -dh)
            for th in np.linspace(0, np.pi, cap_n)]
    poly = np.vstack([left, capB, right[::-1], capA])
    return poly, (za + zb) / 2


def surface_point(W, prim, u, v, scale=1.0):
    """Point et normale (monde) sur un ellipsoide, coordonnees (u,v) en degres.
    u = longitude (0 = face avant +z, + vers +x), v = latitude (+ vers le haut)."""
    pos, R = W[prim["joint"]]
    r = np.array(prim["radii"], float) * scale
    ur, vr = math.radians(u), math.radians(v)
    p = np.array([r[0] * math.sin(ur) * math.cos(vr), r[1] * math.sin(vr),
                  r[2] * math.cos(ur) * math.cos(vr)])
    nl = p / (r ** 2)
    off = np.array(prim.get("offset", [0, 0, 0]), float)
    return pos + R @ (off + p), R @ unit(nl)


def visible_runs(points2d, facing):
    """Decoupe une polyligne en segments visibles (facing > 0)."""
    runs, cur = [], []
    for p, f in zip(points2d, facing):
        if f > 0:
            cur.append(p)
        else:
            if len(cur) >= 2:
                runs.append(np.array(cur))
            cur = []
    if len(cur) >= 2:
        runs.append(np.array(cur))
    return runs


# --------------------------------------------------------------------------
# Rendu d'un dessin
# --------------------------------------------------------------------------

DEFAULT_STYLE = {
    "pencil_px": 1.5,        # epaisseur crayon genga (px de sortie)
    "ink_px": 2.6,           # epaisseur contour final (px de sortie)
    "detail_ratio": 0.6,     # traits internes / contour
    "light_weight": 0.9,     # surepaisseur du trait cote ombre
    "light_z": 0.55,         # composante z de la lumiere (0 = rasante, 1 = de face)
    "shade_th": 0.06,        # n.l < shade_th -> ombre 1
    "dark_th": -0.45,        # n.l < dark_th  -> ombre 2 / noire
    "occlusion_z": 0.09,     # saut de profondeur (en tetes) qui cree un trait interne
    "cast_px": 9,            # decalage des ombres portees (px de sortie)
    "kage_shade": "#79AEE8",  # crayon bleu = ombre 1
    "kage_dark": "#63CF73",   # crayon vert = ombre 2 / aplat noir
    "trace_red": "#E0475A",   # crayon rouge = trait couleur (iro-trace)
    "pencil": "#3C3C48",
    "ink": "#1D1418",
}


class Drawing:
    """Resultat d'un dessin : couches numpy a la resolution de travail."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.pencil = np.zeros((h, w), np.float32)    # traits crayon (genga)
        self.red = np.zeros((h, w), np.float32)       # traits rouges (iro-trace)
        self.ink = np.zeros((h, w), np.float32)       # traits encre (final)
        self.kage_shade = np.zeros((h, w), bool)
        self.kage_dark = np.zeros((h, w), bool)
        self.color = ink.new_layer(w, h)
        self.shade = ink.new_layer(w, h)
        self.mask = np.zeros((h, w), bool)
        self.owner = np.zeros((h, w), np.int8)       # proprietaire du pixel (1,2,3...) pour effets par personnage
        self.eye_white = np.zeros((h, w), bool)
        self.ndl = np.ones((h, w), np.float32)       # eclairage n.l (pour hachures)
        self.joints2d = {}
        self.joints3d = {}
        # traits vectoriels visibles, par couche : {"pencil": [...], "red": [...], "ink": [...]}
        # chaque trait = {"points": [[x,y],...], "pressure": [...], "width": px, "group": nom}
        self.strokes = {"pencil": [], "red": [], "ink": []}
        self.fills = []   # formes pleines (iris, bouche, sourcils) : listes de points


def _visible_strokes(sm, clip, off, group, min_pts=3):
    """Decoupe les traits enregistres d'un StrokeMask selon le masque de visibilite."""
    res = []
    h, w = clip.shape
    for P, pr, width in sm.log:
        xi = np.clip(P[:, 0].astype(int), 0, w - 1)
        yi = np.clip(P[:, 1].astype(int), 0, h - 1)
        ok = clip[yi, xi]
        start = None
        for i in range(len(P) + 1):
            if i < len(P) and ok[i]:
                if start is None:
                    start = i
            elif start is not None:
                if i - start >= min_pts:
                    res.append({"points": np.round(P[start:i] + off, 2).tolist(),
                                "pressure": np.round(pr[start:i], 3).tolist(),
                                "width": round(width, 2), "group": group})
                start = None
    return res


def _raster_poly(poly, x0, y0, w, h):
    img = Image.new("L", (w, h), 0)
    pts = [(float(p[0] - x0), float(p[1] - y0)) for p in poly]
    if len(pts) >= 3:
        ImageDraw.Draw(img).polygon(pts, fill=255)
    return np.asarray(img) > 0


def _pix_grid(x0, y0, w, h):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    return xs + x0 + 0.5, ys + y0 + 0.5


def _raster_ellipsoid(cam, c_world, R, radii, x0, y0, w, h, clip=None):
    """Lancer de rayons orthographique sur un ellipsoide : masque, profondeur,
    normale camera et coordonnees (u,v) en degres de chaque pixel."""
    X, Y = _pix_grid(x0, y0, w, h)
    cc = cam.R @ c_world
    Mc = cam.R @ R @ np.diag(radii)
    Mi = np.linalg.inv(Mc)
    dx = (X - cam.c[0]) / cam.s - cc[0]
    dy = -(Y - cam.c[1]) / cam.s - cc[1]
    a = [Mi[k, 0] * dx + Mi[k, 1] * dy for k in range(3)]
    b = Mi[:, 2]
    bb = float(b @ b)
    ab = a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    aa = a[0] ** 2 + a[1] ** 2 + a[2] ** 2
    disc = ab * ab - bb * (aa - 1)
    m = disc >= 0
    dz = (-ab + np.sqrt(np.maximum(disc, 0))) / bb
    uh = [a[k] + b[k] * dz for k in range(3)]
    n = [Mi[0, k] * uh[0] + Mi[1, k] * uh[1] + Mi[2, k] * uh[2] for k in range(3)]
    nl = np.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) + 1e-9
    N = np.stack([n[0] / nl, n[1] / nl, n[2] / nl])
    U = np.degrees(np.arctan2(uh[0], uh[2]))
    V = np.degrees(np.arcsin(np.clip(uh[1], -1, 1)))
    if clip is not None:
        h0, h1 = clip.get("hairline", [28, -30])
        au = np.minimum(np.abs(U) / 90.0, 1.0)
        line = np.where(np.abs(U) < 120, h0 + h1 * au ** 2, clip.get("nape", -45))
        m &= V > line
    return m, cc[2] + dz, N, U, V


def _raster_capsule(cam, P, x0, y0, w, h):
    poly, a2, b2, za, zb, ra, rb = P["poly"], P["a2"], P["b2"], P["za"], P["zb"], P["ra"], P["rb"]
    m = _raster_poly(poly, x0, y0, w, h)
    X, Y = _pix_grid(x0, y0, w, h)
    d = b2 - a2
    L2 = float(d @ d)
    if L2 < 1e-6:
        t = np.zeros_like(X)
    else:
        t = np.clip(((X - a2[0]) * d[0] + (Y - a2[1]) * d[1]) / L2, 0, 1)
    ex = X - (a2[0] + d[0] * t)
    ey = Y - (a2[1] + d[1] * t)
    dist = np.sqrt(ex ** 2 + ey ** 2) + 1e-6
    rt = (ra + (rb - ra) * t) * cam.s
    ratio = np.clip(dist / (rt * 1.08), 0, 0.985)
    nx = ex / dist * ratio
    ny = -ey / dist * ratio
    nz = np.sqrt(1 - ratio ** 2)
    z = za + (zb - za) * t + nz * rt / cam.s
    return m, z, np.stack([nx, ny, nz]), None, None


def _raster_blade(poly, z0, width_px, x0, y0, w, h):
    """Polygone libre (meche) : normale 'gonflee' depuis la silhouette."""
    m = _raster_poly(poly, x0, y0, w, h)
    if not m.any():
        return m, None, None, None, None
    b = ink.blur(m.astype(np.float32), max(1.0, width_px * 0.45))
    gy, gx = np.gradient(b)
    mag = np.sqrt(gx ** 2 + gy ** 2)
    k = 0.95 / (np.percentile(mag[m], 95) + 1e-6)
    nx = np.clip(-gx * k, -0.97, 0.97)
    ny = np.clip(gy * k, -0.97, 0.97)
    nn = np.sqrt(nx ** 2 + ny ** 2)
    s = np.where(nn > 0.97, 0.97 / (nn + 1e-9), 1.0)
    nx, ny = nx * s, ny * s
    nz = np.sqrt(np.maximum(0, 1 - nx ** 2 - ny ** 2))
    return m, z0 + 0.04 * nz, np.stack([nx, ny, nz]), None, None


def _in_poly(U, V, poly):
    """point-in-polygon (ray casting) sur une grille (u,v) en degres"""
    inside = np.zeros(U.shape, bool)
    n = len(poly)
    for i in range(n):
        u1, v1 = poly[i]; u2, v2 = poly[(i + 1) % n]
        crosses = ((v1 > V) != (v2 > V))
        xint = (u2 - u1) * (V - v1) / ((v2 - v1) if v2 != v1 else 1e-9) + u1
        inside ^= crosses & (U < xint)
    return inside


def _build_prims(ch, g, Wj, cam, hair_lag):
    prims = []
    for pr in g["prims"]:
        typ = pr["type"]
        if typ in ("ellipsoid", "scalp"):
            pos, R = Wj[pr["joint"]]
            radii = np.array(pr["radii"], float) * pr.get("scale", 1.0)
            c = pos + R @ np.array(pr.get("offset", [0, 0, 0]), float)
            poly, z = ellipsoid_outline(cam, c, R, radii)
            prims.append(dict(kind="ell", pr=pr, poly=poly, z=z, c=c, R=R, radii=radii,
                              rad=float(np.mean(radii[:2])),
                              clip=pr if typ == "scalp" else None))
        elif typ == "capsule":
            A, Ra = Wj[pr["a"]]
            B, _ = Wj[pr["b"]]
            poly, z = capsule_outline(cam, A, B, pr["r"][0], pr["r"][1], Ra, pr.get("bulges", []))
            a2, za = cam.screen(A)
            b2, zb = cam.screen(B)
            prims.append(dict(kind="cap", pr=pr, poly=poly, z=z, a2=a2, b2=b2, za=za, zb=zb,
                              ra=pr["r"][0], rb=pr["r"][1], rad=float(np.mean(pr["r"]))))
        elif typ == "spikes":
            for poly, z in hair_spikes(Wj, cam, pr, hair_lag):
                prims.append(dict(kind="blade", pr=pr, poly=poly, z=z,
                                  rad=float(pr["width"]), wpx=float(pr["width"]) * cam.s))
    return prims


def render_character(ch, pose, cam, light, W_px, H_px, ss=2, style=None,
                     expr=None, hair_lag=(0, 0, 0), seed=0):
    """Dessine le personnage pour UNE pose. Retourne un Drawing."""
    st = dict(DEFAULT_STYLE)
    st.update(ch.get("style", {}))
    st.update(style or {})
    expr = dict(ch.get("face", {}).get("neutral", {}), **(expr or {}))
    L = unit(light)
    l3 = unit([L[0], -L[1], st["light_z"]])
    Wj = fk(ch, pose)
    out = Drawing(W_px, H_px)
    for k, (p, _) in Wj.items():
        out.joints2d[k] = cam.screen(p)[0].tolist()
        out.joints3d[k] = p.tolist()
    pal = ch["palette"]
    cnames = list(pal.keys())
    cidx = {n: i + 1 for i, n in enumerate(cnames)}
    lut_base = np.zeros((len(cnames) + 1, 3), np.float32)
    lut_sh = np.zeros_like(lut_base)
    lut_dk = np.zeros_like(lut_base)
    for n, i in cidx.items():
        lut_base[i] = ink.hexrgb(pal[n]["base"])
        lut_sh[i] = ink.hexrgb(pal[n]["shade"])
        lut_dk[i] = ink.hexrgb(pal[n].get("dark", pal[n]["shade"]))

    groups = []
    for g in ch["groups"]:
        prims = _build_prims(ch, g, Wj, cam, hair_lag)
        if not prims:
            continue
        depth = float(np.mean([p["z"] for p in prims]))
        if "zbias" in g:
            jn = g.get("zbias_joint")
            Rb = Wj[jn][1] if jn else np.eye(3)
            depth += float((cam.R @ (Rb @ np.array(g["zbias"], float)))[2])
        groups.append(dict(g=g, prims=prims, depth=depth))
    groups.sort(key=lambda x: -x["depth"])  # du plus proche au plus loin

    occ = np.zeros((H_px, W_px), bool)
    grain = ink.paper_grain(H_px, W_px, seed=7, scale=ss)
    margin = int(14 * ss)
    lw_p0 = st["pencil_px"] * ss
    lw_i0 = st["ink_px"] * ss

    for G in groups:
        g = G["g"]
        allp = np.vstack([p["poly"] for p in G["prims"]])
        x0 = int(max(0, np.floor(allp[:, 0].min()) - margin))
        y0 = int(max(0, np.floor(allp[:, 1].min()) - margin))
        x1 = int(min(W_px, np.ceil(allp[:, 0].max()) + margin))
        y1 = int(min(H_px, np.ceil(allp[:, 1].max()) + margin))
        if x1 - x0 < 4 or y1 - y0 < 4:
            continue
        gw, gh = x1 - x0, y1 - y0
        sl = (slice(y0, y1), slice(x0, x1))
        Z = np.full((gh, gw), -1e9, np.float32)
        N = np.zeros((3, gh, gw), np.float32)
        PID = np.full((gh, gw), -1, np.int32)
        U = np.zeros((gh, gw), np.float32)
        V = np.zeros((gh, gw), np.float32)
        for k, P in enumerate(G["prims"]):
            if P["kind"] == "ell":
                m, z, n, u, v = _raster_ellipsoid(cam, P["c"], P["R"], P["radii"], x0, y0, gw, gh, P["clip"])
            elif P["kind"] == "cap":
                m, z, n, u, v = _raster_capsule(cam, P, x0, y0, gw, gh)
            else:
                m, z, n, u, v = _raster_blade(P["poly"], P["z"], P["wpx"], x0, y0, gw, gh)
            if z is None:
                continue
            win = m & (z > Z)
            Z[win] = z[win]
            N[:, win] = n[:, win]
            PID[win] = k
            if u is not None:
                U[win] = u[win]
                V[win] = v[win]
        mask = PID >= 0
        if not mask.any():
            continue
        vis = mask & ~occ[sl]
        if g.get("owner_id"):
            out.owner[sl][vis] = g["owner_id"]
        # ---- couleurs (avec aplats definis en (u,v) : ex. ouverture de veste) ----
        CI = np.zeros((gh, gw), np.int32)
        for k, P in enumerate(G["prims"]):
            CI[PID == k] = cidx.get(P["pr"].get("color", g.get("color", cnames[0])), 1)
        ids = {P["pr"].get("id"): k for k, P in enumerate(G["prims"]) if P["pr"].get("id")}
        for d in g.get("details", []):
            if d["type"] == "patch" and d["prim"] in ids:
                k = ids[d["prim"]]
                if "poly" in d:
                    cond = (PID == k) & _in_poly(U, V, d["poly"])
                else:
                    cond = (PID == k) & (U >= d["u"][0]) & (U <= d["u"][1]) & (V >= d["v"][0]) & (V <= d["v"][1])
                CI[cond] = cidx[d["color"]]
        # ---- eclairage cel : seuils sur n.l (normale 3D reelle) ----
        ndl = N[0] * l3[0] + N[1] * l3[1] + N[2] * l3[2]
        ndl = np.where(mask, ndl, 0.0)
        ndl_s = ink.blur((ndl + 1) / 2, 2.2 * ss) * 2 - 1    # bords d'ombre propres
        sh1 = (ndl_s < st["shade_th"] + g.get("shade_bias", 0)) & vis
        sh2 = (ndl_s < st["dark_th"] + g.get("shade_bias", 0)) & vis if g.get("dark", True) else np.zeros_like(vis)
        if g.get("receive_cast", True):
            cst = ink.shift(occ, -L[0] * st["cast_px"] * ss, -L[1] * st["cast_px"] * ss)[sl]
            sh1 |= cst & vis
        visf = vis.astype(np.float32)
        ink.comp_over(out.color[sl], lut_base[CI], visf)
        ink.comp_over(out.shade[sl], lut_sh[CI], sh1.astype(np.float32))
        ink.comp_over(out.shade[sl], lut_dk[CI], sh2.astype(np.float32))
        if g.get("highlight"):
            hl = (ndl_s > 0.86) & vis
            ink.comp_over(out.shade[sl], ink.hexrgb(g["highlight"]), hl.astype(np.float32))
        out.kage_shade[sl] |= sh1
        out.kage_dark[sl] |= sh2
        out.ndl[sl] = np.where(vis, ndl_s, out.ndl[sl])

        # ---- traits ----
        pm = ink.StrokeMask(gw, gh)
        im = ink.StrokeMask(gw, gh)
        rm = ink.StrokeMask(gw, gh)
        lm = g.get("line_mul", 1.0)
        path = ink.contour_path(mask, step=2.0 * ss)
        if path is not None and len(path) > 6:
            nrm = ink.path_normals(path, closed=True)
            j = len(path) // 4
            tx, ty = int(path[j, 0] + nrm[j, 0] * 3), int(path[j, 1] + nrm[j, 1] * 3)
            if 0 <= tx < gw and 0 <= ty < gh and mask[ty, tx]:
                nrm = -nrm
            dark_side = np.clip(-(nrm @ L), 0, 1)
            wob = ink.wobble(len(path), amp=0.15, seed=seed + sum(map(ord, g["name"])), freq=4)
            pr_i = (0.5 + st["light_weight"] * dark_side) * wob
            pr_p = (0.75 + 0.45 * dark_side) * wob
            im.stroke(path, lw_i0 * lm, pressure=pr_i / pr_i.max(), closed=True, smooth=False)
            pm.stroke(path, lw_p0 * lm, pressure=pr_p / pr_p.max(), closed=True, smooth=False)
        # traits de chevauchement internes (saut de profondeur entre volumes)
        zt = st["occlusion_z"]
        edge = np.zeros((gh, gw), bool)
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            Zs = ink.shift(Z, dx, dy, fill=-1e9)
            Ps = ink.shift(PID, dx, dy, fill=-1)
            e = mask & (Ps >= 0) & (Ps != PID) & (Z - Zs > zt)
            edge |= e
            e2 = mask & (Ps >= 0) & (Ps != PID) & (Zs - Z > zt)
            edge |= ink.shift(e2, dx, dy, fill=False)
        # traces vectoriels (et non pixels) -> rejouables dans Krita
        for run in ink.edge_paths(edge, min_len=int(4 * ss), step=1.5 * ss):
            prof = ink.taper(max(4, len(run) * 4), 0.25, 0.3)
            im.stroke(run, lw_i0 * 0.8, pressure=prof, smooth=True)
            pm.stroke(run, lw_p0 * 0.9, pressure=prof, smooth=True)
        # details internes (coord. globales -> locales)
        off = np.array([x0, y0], float)
        for run, wmul, red in group_details(Wj, cam, ch, g, expr, out, mask, hair_lag):
            run = np.asarray(run) - off
            prof = ink.taper(max(4, len(run) * 4), 0.2, 0.3)
            (rm if red else pm).stroke(run, lw_p0 * st["detail_ratio"] * wmul, pressure=prof)
            im.stroke(run, lw_i0 * st["detail_ratio"] * wmul, pressure=prof)
        for poly, kind in face_fills(Wj, cam, ch, g, expr):
            poly = np.asarray(poly) - off
            if kind == "eye_white":
                out.eye_white[sl] |= _raster_poly(poly + off, x0, y0, gw, gh) & vis
            else:
                im.polygon(poly)
                pm.polygon(poly)
        clip = (~occ[sl]).astype(np.float32)
        ia, pa = im.array(), pm.array()
        out.ink[sl] = np.maximum(out.ink[sl], ia * clip)
        out.pencil[sl] = np.maximum(out.pencil[sl], pa * clip)
        out.red[sl] = np.maximum(out.red[sl], rm.array() * clip)
        cb = clip > 0.5
        out.strokes["pencil"] += _visible_strokes(pm, cb, off, g["name"])
        out.strokes["red"] += _visible_strokes(rm, cb, off, g["name"])
        out.strokes["ink"] += _visible_strokes(im, cb, off, g["name"])
        out.fills += [(f + off).round(2).tolist() for f in im.fills]
        occ[sl] |= mask
    out.mask = occ
    out.grain = grain
    return out


# --------------------------------------------------------------------------
# Cheveux
# --------------------------------------------------------------------------

def hair_spikes(Wj, cam, pr, lag):
    """Meches : chaque meche = lame effilee courbe, ancree sur le crane.
    lag = vecteur monde (retard du au mouvement de la tete -> follow-through)."""
    pos, R = Wj[pr["joint"]]
    off = np.array(pr.get("offset", [0, 0, 0]), float)
    r = np.array(pr["radii"], float)
    if isinstance(lag, dict):
        lag = lag.get(pr.get("lag_joint", pr["joint"]), np.zeros(3))
    lag = np.asarray(lag, float) * pr.get("lag_mul", 1.0)
    res = []
    for sp in pr["list"]:
        u, v = math.radians(sp["uv"][0]), math.radians(sp["uv"][1])
        base_l = off + np.array([r[0] * math.sin(u) * math.cos(v), r[1] * math.sin(v),
                                 r[2] * math.cos(u) * math.cos(v)])
        dir_l = unit(sp["dir"])
        Lh = sp.get("len", pr.get("len", 0.6))
        curl = np.array(sp.get("curl", [0, 0, 0]), float)
        flex = sp.get("flex", 1.0)
        b = pos + R @ base_l
        wind = np.asarray(pr.get("_wind", [0, 0, 0]), float) * sp.get("wind", 1.0)
        mid = b + R @ (dir_l * Lh * 0.5 + curl * 0.35) + (lag * 0.4 * flex + wind * 0.35) * Lh
        tip = b + R @ (dir_l * Lh + curl) + (lag * 1.2 * flex + wind) * Lh
        q1 = b + R @ (dir_l * Lh * 0.25 + curl * 0.1) + (lag * 0.12 * flex + wind * 0.1) * Lh
        q3 = b + R @ (dir_l * Lh * 0.75 + curl * 0.7) + (lag * 0.8 * flex + wind * 0.68) * Lh
        p2 = np.array([cam.screen(p)[0] for p in (b, q1, mid, q3, tip)])
        path = ink.catmull_rom(p2, n=8)
        nrm = ink.path_normals(path)
        t = np.linspace(0, 1, len(path))
        tp = sp.get("taper", pr.get("taper", 0.85)); wend = sp.get("w_end", pr.get("w_end", 0.0))
        w = sp.get("w", pr["width"]) * cam.s * (wend + (1 - wend) * (1 - t) ** tp)
        poly = np.vstack([path + nrm * w[:, None], (path - nrm * w[:, None])[::-1]])
        res.append((poly, cam.screen(b)[1]))
    return res


def _find_prim(ch, pid):
    for g in ch["groups"]:
        for p in g["prims"]:
            if p.get("id") == pid:
                return p
    raise KeyError(pid)

# --------------------------------------------------------------------------
# Details : courbes de surface, anneaux (poignets, ourlets), plis aux articulations
# --------------------------------------------------------------------------

def surf_curve(Wj, cam, prim, uv, n=6, scale=1.0):
    uv = np.asarray(uv, float)
    dense = ink.catmull_rom(uv, n=n) if len(uv) > 2 else ink.resample(uv, 2.0)
    pts, facing = [], []
    for u, v in dense:
        p, nn = surface_point(Wj, prim, u, v, scale)
        pts.append(cam.screen(p)[0])
        facing.append((cam.R @ nn)[2])
    return visible_runs(pts, facing)


def ring(Wj, cam, d, ch):
    A, Ra = Wj[d["a"]]
    B, _ = Wj[d["b"]]
    t = d.get("t", 0.5)
    C = A + (B - A) * t
    ax = unit(B - A)
    e1 = unit(np.cross(ax, Ra @ np.array([0, 0, 1.0])))
    if np.linalg.norm(e1) < 1e-6:
        e1 = unit(np.cross(ax, [1, 0, 0]))
    e2 = np.cross(ax, e1)
    r = d["r"]
    droop = d.get("droop", 0.0)
    pts, facing = [], []
    for th in np.linspace(0, 2 * np.pi, 49):
        radial = math.cos(th) * e1 + math.sin(th) * e2
        p = C + radial * r + ax * droop * (0.5 + 0.5 * math.sin(th))
        pts.append(cam.screen(p)[0])
        facing.append((cam.R @ radial)[2] + 0.05)
    runs = visible_runs(pts, facing)
    # recoller le run qui traverse th=0
    if len(runs) >= 2 and facing[0] > 0 and facing[-1] > 0:
        runs = [np.vstack([runs[-1], runs[0]])] + runs[1:-1]
    return runs


def joint_creases(Wj, cam, d, frame_seed):
    """Plis de compression a l'interieur d'une articulation pliee.
    Nombre et taille proportionnels a l'angle de flexion."""
    A, _ = Wj[d["a"]]
    J, _ = Wj[d["joint"]]
    B, _ = Wj[d["b"]]
    u1, u2 = unit(A - J), unit(B - J)
    bend = 180 - math.degrees(math.acos(np.clip(np.dot(u1, u2), -1, 1)))
    if bend < d.get("min_bend", 25):
        return []
    inner = unit(u1 + u2)
    count = int(np.clip(bend / d.get("per", 35), 1, d.get("max", 4)))
    r = d["r"]
    rng = np.random.default_rng(abs(hash((d["joint"], int(bend // 15)))) % (2 ** 31))
    runs = []
    side = unit(np.cross(u1, u2))
    if np.linalg.norm(side) < 1e-6:
        return []
    for k in range(count):
        along = (k - (count - 1) / 2) * r * 0.45
        axis_dir = unit(u1 - u2)
        c = J + inner * r * 0.75 + axis_dir * along * 0.6
        half = r * (0.55 + 0.25 * rng.random()) * (1 - 0.15 * abs(k - (count - 1) / 2))
        p0 = c - side * half
        p1 = c + inner * r * 0.18 * (1 if k % 2 else -1)
        p2 = c + side * half * 0.8
        runs.append(np.array([cam.screen(p)[0] for p in (p0, p1, p2)]))
    return runs


def group_details(Wj, cam, ch, g, expr, out, mask, lag=(0, 0, 0)):
    res = []
    for d in g.get("details", []):
        t = d["type"]
        red = d.get("red", False)
        w = d.get("w", 1.0)
        if t == "surf":
            prim = _find_prim(ch, d["prim"])
            for run in surf_curve(Wj, cam, prim, d["uv"], scale=d.get("scale", 1.0)):
                res.append((run, w, red))
        elif t == "ring":
            for run in ring(Wj, cam, d, ch):
                res.append((run, w, red))
        elif t == "crease":
            for run in joint_creases(Wj, cam, d, 0):
                res.append((run, w, red))
        elif t == "face":
            res += face_lines(Wj, cam, ch, d, expr)
        elif t == "strands":
            pr = _find_prim(ch, d["prim"])
            for poly, _ in hair_spikes(Wj, cam, pr, lag):
                n = len(poly) // 2
                res.append((poly[int(n * 0.1):int(n * 0.65)], 0.7, red))
    return res


# --------------------------------------------------------------------------
# Visage (lignes + formes pleines), parametre par l'expression
# --------------------------------------------------------------------------

def _who_expr(F, d, e):
    """expression du personnage proprietaire de ce visage (pose['expr'] = {prefix: {...}})"""
    who = d.get("who")
    base = dict(F.get("neutral", {}))
    if who and isinstance(e, dict) and isinstance(e.get(who), dict):
        base.update(e[who]); return base
    base.update({k: v for k, v in (e or {}).items() if not isinstance(v, dict)})
    return base


def _face_prim(ch, g):
    for d in g.get("details", []):
        if d["type"] == "face":
            return _find_prim(ch, d["prim"]), d
    return None, None


def face_lines(Wj, cam, ch, d, e):
    prim = _find_prim(ch, d["prim"])
    F = d.get("cfg", ch.get("face"))
    e = _who_expr(F, d, e)
    res = []
    eu, ev = F["eye_u"], F["eye_v"]
    ew, eh = F["eye_w"], F["eye_h"] * e.get("eye_open", 1.0)
    brow = e.get("brow", 0.0)        # -1 colere (interieur bas) .. +1 surprise
    for s in (-1, 1):
        # paupiere superieure (epaisse) et inferieure (fine)
        up = [[s * (eu - ew * 0.55), ev + eh * 0.1], [s * eu, ev + eh * 0.55],
              [s * (eu + ew * 0.5), ev + eh * 0.25]]
        lo = [[s * (eu - ew * 0.45), ev - eh * 0.25], [s * eu, ev - eh * 0.45],
              [s * (eu + ew * 0.42), ev - eh * 0.2]]
        for run in surf_curve(Wj, cam, prim, up, scale=1.01):
            res.append((run, 2.2, False))
        for run in surf_curve(Wj, cam, prim, lo, scale=1.01):
            res.append((run, 0.9, False))
        # cernes / rides gekiga
        for run in surf_curve(Wj, cam, prim, [[s * (eu - ew * 0.2), ev - eh * 1.3],
                                              [s * (eu + ew * 0.3), ev - eh * 1.15]], scale=1.01):
            res.append((run, 0.6, False))
        # sourcil
        bi = F["brow_v"] - brow * 4 * -1 if brow > 0 else F["brow_v"] + brow * 5
        bo = F["brow_v"] + 2 + brow * 2
        br = [[s * (eu - ew * 0.6), bi], [s * eu, (bi + bo) / 2 + 1.5], [s * (eu + ew * 0.65), bo]]
        for run in surf_curve(Wj, cam, prim, br, scale=1.015):
            res.append((run, 2.6, False))
        # oreille
        ear = [[s * F["ear_u"], ev + 4], [s * (F["ear_u"] + 6), ev - 4], [s * F["ear_u"], ev - 14]]
        for run in surf_curve(Wj, cam, prim, ear, scale=1.0):
            res.append((run, 1.0, False))
        # ride naso-labiale
        nl = [[s * 9, F["nose_v"] - 2], [s * 13, F["nose_v"] - 9], [s * 13, F["mouth_v"] - 4]]
        for run in surf_curve(Wj, cam, prim, nl, scale=1.0):
            res.append((run, 0.6, False))
    # nez : arete + bout + narine (le bout sort du volume : decale avec le yaw)
    nose = [[0, ev - 2], [0.5, F["nose_v"] + 4], [0, F["nose_v"]]]
    for run in surf_curve(Wj, cam, prim, nose, scale=1.0):
        res.append((run, 0.8, False))
    tip, _ = surface_point(Wj, prim, 0, F["nose_v"], scale=1.1)
    al, _ = surface_point(Wj, prim, 5, F["nose_v"] - 3, scale=1.03)
    ar, _ = surface_point(Wj, prim, -5, F["nose_v"] - 3, scale=1.03)
    res.append((np.array([cam.screen(p)[0] for p in (ar, tip, al)]), 1.0, False))
    # bouche
    mo = e.get("mouth_open", 0.0)
    mw = F["mouth_w"] * e.get("mouth_wide", 1.0)
    curve = e.get("mouth_curve", 0.0)
    mv = F["mouth_v"]
    top = [[-mw / 2, mv + curve * 2], [0, mv + 1.0], [mw / 2, mv + curve * 2]]
    for run in surf_curve(Wj, cam, prim, top, scale=1.02):
        res.append((run, 1.6, False))
    if mo > 0.05:
        bot = [[-mw / 2 * 0.8, mv - 1], [0, mv - 4 - 9 * mo], [mw / 2 * 0.8, mv - 1]]
        for run in surf_curve(Wj, cam, prim, bot, scale=1.02):
            res.append((run, 1.2, False))
    # menton
    for run in surf_curve(Wj, cam, prim, [[-5, mv - 13], [0, mv - 14.5], [5, mv - 13]], scale=1.0):
        res.append((run, 0.6, False))
    return res


def face_fills(Wj, cam, ch, g, e):
    prim, d = _face_prim(ch, g)
    if prim is None:
        return []
    F = d.get("cfg", ch.get("face"))
    e = _who_expr(F, d, e)
    res = []
    eu, ev = F["eye_u"], F["eye_v"]
    ew, eh = F["eye_w"], F["eye_h"] * e.get("eye_open", 1.0)
    gu, gv = e.get("gaze", [0, 0])
    for s in (-1, 1):
        # blanc de l'oeil
        up = [[s * (eu - ew * 0.55), ev + eh * 0.1], [s * eu, ev + eh * 0.55],
              [s * (eu + ew * 0.5), ev + eh * 0.25]]
        lo = [[s * (eu + ew * 0.42), ev - eh * 0.2], [s * eu, ev - eh * 0.45],
              [s * (eu - ew * 0.45), ev - eh * 0.25]]
        pts, ok = [], True
        for u, v in ink.catmull_rom(up, 5).tolist() + ink.catmull_rom(lo, 5).tolist():
            p, n = surface_point(Wj, prim, u, v, 1.01)
            if (cam.R @ n)[2] < 0.05:
                ok = False
            pts.append(cam.screen(p)[0])
        if ok:
            res.append((np.array(pts), "eye_white"))
        # iris (petit, regard intense)
        ir = F.get("iris", 0.28) * eh * 1.6
        ring_pts, ok = [], True
        for th in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            u = s * eu + gu + ir * math.cos(th) * 0.8
            v = ev + gv + ir * math.sin(th)
            v = min(v, ev + eh * 0.45)
            v = max(v, ev - eh * 0.4)
            p, n = surface_point(Wj, prim, u, v, 1.012)
            if (cam.R @ n)[2] < 0.05:
                ok = False
            ring_pts.append(cam.screen(p)[0])
        if ok and eh > 1.0:
            res.append((np.array(ring_pts), "iris"))
    # sourcils pleins (formes)
    brow = e.get("brow", 0.0)
    for s in (-1, 1):
        bi = F["brow_v"] + (brow * 5 if brow < 0 else brow * 4)
        bo = F["brow_v"] + 2 + brow * 2
        top = [[s * (eu - ew * 0.6), bi + 1.6], [s * eu, (bi + bo) / 2 + 3.4], [s * (eu + ew * 0.7), bo + 0.6]]
        bot = [[s * (eu + ew * 0.7), bo - 0.4], [s * eu, (bi + bo) / 2 + 0.6], [s * (eu - ew * 0.6), bi - 1.0]]
        pts, ok = [], True
        for u, v in ink.catmull_rom(top, 5).tolist() + ink.catmull_rom(bot, 5).tolist():
            p, n = surface_point(Wj, prim, u, v, 1.015)
            if (cam.R @ n)[2] < 0.0:
                ok = False
            pts.append(cam.screen(p)[0])
        if ok:
            res.append((np.array(pts), "brow"))
    # bouche ouverte (forme sombre)
    mo = e.get("mouth_open", 0.0)
    if mo > 0.05:
        mw = F["mouth_w"] * e.get("mouth_wide", 1.0)
        mv = F["mouth_v"]
        curve = e.get("mouth_curve", 0.0)
        top = [[-mw / 2, mv + curve * 2], [0, mv + 1.0], [mw / 2, mv + curve * 2]]
        bot = [[mw / 2 * 0.8, mv - 1], [0, mv - 4 - 9 * mo], [-mw / 2 * 0.8, mv - 1]]
        pts = []
        for u, v in ink.catmull_rom(top, 5).tolist() + ink.catmull_rom(bot, 5).tolist():
            p, n = surface_point(Wj, prim, u, v, 1.02)
            pts.append(cam.screen(p)[0])
        res.append((np.array(pts), "mouth"))
    return res
