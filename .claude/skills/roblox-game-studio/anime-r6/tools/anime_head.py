# Anime head for an Ominia R6 build: modelled hair + painted face, rigged to the head, unlit like the outfit.
# Use it when no catalog hair/face fits (or the Studio step can't run), or when the catalog one misses the reference.
# Follows the style guide (fiche section 04-05): one continuous crown fitted to the head, front locks shaped from
# their outlines, roots buried in the crown, middles swelling, sharp varied tips, outer layers turned toward the
# nape; cel shading painted into the texture (key light from the upper front, overlap shadows, a broken highlight
# band); face = transparent decal on its own thin shell over the R6 head (the R6 skin shows through).
#
# Usage (after the outfit build, on the project .blend):
#   python -I <skill>/tools/anime_face.py <proj>/face.png --iris "#9a6ad8" --hair "#e9c977" --eyes sharp --lashes female
#   "<blender>" -b --factory-startup --python <skill>/tools/anime_head.py -- <proj>/r6_<name>.blend <proj>/head.json [out.blend]
#   "<blender>" -b --factory-startup --python <skill>/tools/head_check.py -- <proj>/r6_<name>.blend <proj>/headcheck
# head.json (all keys optional except hair.preset):
#   {"hair": {"preset": "bob", "color": "#e9c977", "part": "right", "length": 1.0, "volume": 1.0, "bangs": 1.0,
#             "seed": 3, "outline": 0, "drop": [], "locks": []},
#    "face": "face.png", "skin": "#f6d3b8"}
# presets: bob, parted, short, spiky, long, ponytail. "part" = side of the parting seen from the FRONT view
# ("left"/"right"/"center"). length 1 = chin (bob) / preset's own length; volume scales how far locks stand off the
# head; bangs scales the fringe length (1 = brow line). "drop": names of preset groups to leave out
# ("bangs", "frame", "side", "back", "top"). "locks": extra locks, same keys as below.
# Lock keys: root [theta, phi], tip [theta, phi] (degrees: theta 0 = front, +90 = the character's left = screen right
# in the front view, 180 = back; phi 0 = crown top, 90 = side equator (z 2.5), >90 = hanging below it, 140 ~ chin,
# 200 ~ shoulders), w (root width, studs), vol (stand-off at the middle), curl (tip tucks inward, studs), sway (degrees
# of sideways bend), lift (spike: grows outward), group (name).
import bpy, bmesh, math, json, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# ---------------------------------------------------------------- head surface (analytic, fitted to the R6 head)
class Head:
    def __init__(self, ob):
        vs = np.array([v.co[:] for v in ob.data.vertices])
        lo, hi = vs.min(0), vs.max(0)
        self.c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
        self.r = Vector(((hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2))
        # superellipsoid exponent from the corner rounding: distance of the farthest vertex along the (1,1,1) diagonal
        d = np.abs((vs - np.array(self.c[:])) / np.array(self.r[:]))
        m = d.min(1).max()                       # = (1/3)^(1/n) on a superellipsoid
        self.n = max(2.0, min(12.0, math.log(1 / 3) / math.log(max(m, 1e-3))))
        # make the surface enclose every head vertex (the hair must never be pierced by the head)
        F = (np.abs(d) ** self.n).sum(1).max()
        if F > 1: self.r = self.r * F ** (1 / self.n)
    def surf(self, d):
        """Point and outward normal of the head surface along unit direction d from the centre."""
        a, b, c, n = self.r.x, self.r.y, self.r.z, self.n
        s = (abs(d.x / a) ** n + abs(d.y / b) ** n + abs(d.z / c) ** n) ** (-1 / n)
        p = d * s
        g = Vector((math.copysign(abs(p.x / a) ** (n - 1) / a, p.x), math.copysign(abs(p.y / b) ** (n - 1) / b, p.y),
                    math.copysign(abs(p.z / c) ** (n - 1) / c, p.z)))
        if g.length < 1e-9: g = d.copy()
        return self.c + p, g.normalized()

def sdir(th, ph):
    t, p = math.radians(th), math.radians(min(ph, 90))
    return Vector((math.sin(p) * math.sin(t), -math.sin(p) * math.cos(t), math.cos(p))).normalized()

def hair_point(H, th, ph, off):
    """Hair surface: the head surface pushed out by `off` above the equator; below it (ph > 90) the hair hangs
    straight down from the equator (it never wraps under the chin). 90 degrees of phi below = one head height."""
    if ph <= 90:
        p, nrm = H.surf(sdir(th, ph)); return p + nrm * off, nrm
    p, nrm = H.surf(sdir(th, 90)); nrm = Vector((nrm.x, nrm.y, 0)).normalized()
    return p + nrm * off - Vector((0, 0, (ph - 90) / 90 * 2 * H.r.z)), nrm

# ---------------------------------------------------------------- locks
def lock_mesh(bm, H, L, rnd, uvl, rl, vol=1.0, rings=16, sides=8, al=None, cell=None):
    th0, ph0 = L["root"]; th1, ph1 = L["tip"]
    w = L.get("w", .28); off0 = L.get("off", .0); vm = L.get("vol", .05) * vol; curl = L.get("curl", 0.0)
    sway = L.get("sway", 0.0); lift = L.get("lift", 0.0); thick = L.get("thick", .3); layer = L.get("layer", 0.0)
    layer_end = L.get("layer_end", layer)   # stand-off at the tip: lower it to tuck the tip under the layer below
    tipw = L.get("tipw", .55)            # tip sharpness: lower = longer taper
    lr = rnd.random()
    P, N = [], []
    for i in range(rings):
        t = i / (rings - 1); e = t * t * (3 - 2 * t)
        th = th0 + (th1 - th0) * e + sway * math.sin(math.pi * t)
        ph = ph0 + (ph1 - ph0) * t
        off = off0 + .012 + layer + (layer_end - layer) * t ** 1.5 + vm * math.sin(math.pi * min(1.0, t / .85)) ** .7
        p, nrm = hair_point(H, th, ph, off)
        if lift: p = p + nrm * lift * t ** 1.6
        if curl and t > .6:                                    # tip tucks in toward the head axis
            k = ((t - .6) / .4) ** 2; radial = Vector((p.x - H.c.x, p.y - H.c.y, 0))
            if radial.length > 1e-6: p = p - radial.normalized() * curl * k
        P.append(p); N.append(nrm)
    rings_v = []
    for i, p in enumerate(P):
        t = i / (rings - 1)
        T = (P[min(i + 1, rings - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = (N[i] - T * N[i].dot(T)).normalized(); S = T.cross(nrm).normalized()
        wi = w * (.8 + .45 * math.sin(math.pi * min(1.0, t / .7) * .5 + .35)) * (1 - t) ** tipw
        if i == rings - 1: wi = 0.0
        th_ = max(wi * thick, .004 if i < rings - 1 else 0)
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides; x = math.cos(a); y = math.sin(a)
            Y = (y * th_ * (1 + .25 * (1 - abs(x))) if y > 0 else y * th_ * .45) + th_ * .45
            ring.append(bm.verts.new(p + S * (x * wi / 2) + nrm * Y))
        rings_v.append(ring)
    faces = []
    for i in range(rings - 1):
        for k in range(sides):
            a, b = rings_v[i][k], rings_v[i][(k + 1) % sides]; c, d = rings_v[i + 1][(k + 1) % sides], rings_v[i + 1][k]
            try: faces.append((bm.faces.new((a, b, c, d)), i, k))
            except ValueError: pass
    try:
        cap = bm.faces.new(rings_v[0][::-1])
        for lp in cap.loops:
            lp[uvl].uv = (.5, 0); lp[rl].uv = (lr, 0)
            if al is not None: lp[al].uv = (cell[0] + cell[2] * .4, cell[1] + cell[3] * .01)
    except ValueError: pass
    half = sides // 2
    for f, i, k in faces:                                       # LockUV: u across the lock (0..1 over the top face, mirrored
        for lp, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):   # underneath), v root -> tip
            u = kk / half if kk <= half else 2 - kk / half
            lp[uvl].uv = (u, ii / (rings - 1)); lp[rl].uv = (lr, 0)
            if al is not None:                                  # atlas: the lock's own cell, top face 82 % of its width
                x0, y0, cw, ch = cell; pad = 1.5 / 1024
                fx = .82 * kk / half if kk <= half else .82 + .18 * (kk - half) / half
                lp[al].uv = (x0 + pad + (cw - 2 * pad) * fx, y0 + pad + (ch - 2 * pad) * ii / (rings - 1))
    return len(faces)

def atlas_cells(n, y1=.775):
    """One cell per lock in the band y 0..y1 of the texture, cells about 3x taller than wide (a lock is long)."""
    best = None
    for r in range(1, 12):
        c = math.ceil(n / r); asp = (y1 / r) / (1 / c)
        if best is None or abs(math.log(asp / 3)) < best[0]: best = (abs(math.log(asp / 3)), r, c)
    _, r, c = best
    return [((i % c) / c, (i // c) * y1 / r, 1 / c, y1 / r) for i in range(n)]

def crown_mesh(bm, H, line, uvl, rl, off=.03, vol=1.0, al=None, y0=.78):
    """Continuous crown cap over the head down to the hairline line(theta) (phi limit, degrees)."""
    nt, nph = 48, 26; grid = []
    for j in range(nph + 1):
        row = []
        for i in range(nt):
            th = i * 360 / nt; ph = max(2.0, line(th) * j / nph)
            p, nrm = hair_point(H, th, ph, off + .008 * vol * math.sin(math.pi * j / nph))
            row.append(bm.verts.new(p))
        grid.append(row)
    top = bm.verts.new(H.surf(Vector((0, 0, 1)))[0] + Vector((0, 0, off + .005)))
    for i in range(nt):
        f = bm.faces.new((top, grid[0][i], grid[0][(i + 1) % nt]))
        for lp in f.loops:
            lp[uvl].uv = (.5, 0); lp[rl].uv = (2.5, 0)            # LockRnd x >= 2 marks the crown
            if al is not None: lp[al].uv = ((i + .5) / nt, 1 - 1.5 / 1024)
        if al is not None:
            for lp, ii in zip(f.loops[1:], (i, i + 1)): lp[al].uv = (ii / nt, 1 - 6 / 1024)
    for j in range(nph):
        for i in range(nt):
            f = bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][(i + 1) % nt], grid[j][(i + 1) % nt]))
            for lp, (jj, ii) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                lp[uvl].uv = ((ii - (i // 4) * 4) / 4, jj / nph); lp[rl].uv = (2 + ((i // 4) * .37) % 1, 0)   # 12 clumps of 4 quads, u 0..1 each
                if al is not None:                               # atlas: crown band y0..1, theta across, crown top at the top
                    lp[al].uv = (ii / nt, 1 - 6 / 1024 - (1 - 6 / 1024 - y0 - 1.5 / 1024) * jj / nph)

# ---------------------------------------------------------------- presets (lists of locks)
def jitter(rnd, a, s): return a + (rnd.random() * 2 - 1) * s

def preset(name, P):
    rnd = random.Random(P.get("seed", 3)); L = []
    part = P.get("part", "right"); sd = {"right": 1, "left": -1}.get(part, 0)
    ln = P.get("length", 1.0); bl = P.get("bangs", 1.0)
    def add(group, **k): k["group"] = group; L.append(k)
    if name in ("bob", "parted", "short", "long", "ponytail"):
        chin = {"bob": 140, "parted": 128, "short": 108, "long": 215, "ponytail": 112}[name]
        tip = 90 + (chin - 90) * ln
        # back: hangs to the nape / tip line, tips tuck in (bob) or fall straight (long)
        nb = 11
        for i in range(nb):
            th = 100 + 160 * i / (nb - 1)
            if name == "ponytail":
                add("back", root=[th, 30], tip=[180 + (th - 180) * .25, 70], w=.34, vol=.03, tipw=.9); continue
            add("back", root=[jitter(rnd, th, 4), 26], tip=[jitter(rnd, th, 6), jitter(rnd, tip - 6, 5)], w=.33,
                vol=.06, curl=.08 if name == "bob" else .02, sway=jitter(rnd, 0, 4))
        # sides: from the crown over the temple, tips drifting slightly toward the face
        for s in (-1, 1):
            for i, th in enumerate((95, 80, 66)):
                add("side", root=[s * (th + 10), 22], tip=[s * jitter(rnd, th - 6, 3), jitter(rnd, tip, 4)], w=.3,
                    vol=.04, curl=.08 if name == "bob" else .02, layer=.006 * i)
            # face-framing lock at the front corner (stays outside the eyes)
            add("frame", root=[s * 30, 20], tip=[s * 47, jitter(rnd, tip - 2, 3)], w=.26, vol=.045,
                curl=.05 if name == "bob" else .0, sway=-s * 3, layer=.014)
        # bangs from the parting across the forehead (swept) or two curtains (center part)
        bang_tip = 90 - 16 * bl
        if sd:
            pth = sd * 26
            for i in range(7):
                f = i / 6
                add("bangs", root=[jitter(rnd, pth - sd * 6 * f, 2), 10], tip=[pth - sd * (12 + 64 * f), jitter(rnd, bang_tip + 6 * f, 3)],
                    w=.33 - .03 * f, vol=.04, sway=-sd * (8 + 6 * f), layer=.02 + .004 * i, tipw=.5)
            for i in range(2):
                add("bangs", root=[pth + sd * 4, 12], tip=[pth + sd * (18 + 12 * i), bang_tip + 8 + 6 * i], w=.2, vol=.05,
                    sway=sd * 6, layer=.018, tipw=.5)
        else:
            for s in (-1, 1):
                for i in range(3):
                    f = i / 2
                    add("bangs", root=[s * 4, 10], tip=[s * (12 + 22 * f), jitter(rnd, bang_tip + 2 + 4 * f, 2)], w=.24,
                        vol=.04, sway=s * 6, layer=.02 + .004 * i, tipw=.5)
        # top: locks radiating from the parting over the crown (strand direction on top)
        pth = sd * 26
        for i in range(7):                                   # roots spread along the parting (no knot), lying on the crown
            th = pth + 180 + (i - 3) * 40
            add("top", root=[pth + (i - 3) * 9, 9], tip=[th, 50], w=.3, vol=.03, layer=.004, tipw=.8)
        if name != "ponytail":                               # back of the crown: locks from the whorl down the back (no bare cap)
            for i in range(5):
                th = 180 + (i - 2) * 34
                add("crownback", root=[th, 3], tip=[jitter(rnd, th, 6), 48], w=.3, vol=.03, layer=.002, tipw=.8)
        if name == "ponytail":
            for i in range(6):
                a = i * 60
                add("tail", root=[180 + 8 * math.cos(math.radians(a)), 66 + 6 * math.sin(math.radians(a))],
                    tip=[180 + 7 * math.cos(math.radians(a)), 70 + 120 * ln], w=.3, vol=.12 + .04 * (i % 2), lift=.06, tipw=.6)
            add("tie", root=[180, 64], tip=[180, 73], w=.34, vol=.0, off=.1, thick=.9, tipw=.1)   # hair tie over the gathered root
        line = lambda th, chin=chin: 50 + 45 * min(1, abs(((th + 180) % 360) - 180) / 75) ** 1.2 + max(0, abs(((th + 180) % 360) - 180) - 90) / 90 * (min(chin, 130) - 95)
    elif name == "spiky":
        for i in range(26):                                       # big spikes over the crown, pointing up / back / out
            th = rnd.uniform(-180, 180); ph = rnd.uniform(8, 70)
            add("spike", root=[th, ph * .5], tip=[th, ph + 20], w=rnd.uniform(.3, .42), vol=.06, lift=rnd.uniform(.35, .7), tipw=.7)
        for i in range(12):                                       # lower ring: sides and back, sweeping down and out (no bare band)
            th = 60 + 240 * i / 11 + rnd.uniform(-8, 8)
            add("spike", root=[th, 55], tip=[th, rnd.uniform(105, 125)], w=rnd.uniform(.34, .44), vol=.07, lift=rnd.uniform(.12, .25), tipw=.7)
        for i in range(5):
            f = i / 4
            add("bangs", root=[-40 + 80 * f, 20], tip=[-50 + 100 * f, 78], w=.28, vol=.05, lift=.08, tipw=.6, layer=.02)
        line = lambda th: 55 + 40 * min(1, abs(((th + 180) % 360) - 180) / 75) + max(0, abs(((th + 180) % 360) - 180) - 90) / 90 * 15
    else:
        raise SystemExit(f"unknown hair preset {name}")
    if P.get("style", "rell") == "rell": L = rellify(L, rnd, name)
    drop = set(P.get("drop", []))
    L = [l for l in L if l["group"] not in drop] + [dict(l, group=l.get("group", "extra")) for l in P.get("locks", [])]
    return L, line

def rellify(L, rnd, name=""):
    """RELL Seas hair = many chunky locks in layers, ragged uneven tips, gaps that show a darker under-layer,
    hugging the head (no helmet). Narrow and thin the preset's locks, jitter their lengths, and add a thinner
    'stray' lock beside most of them (split / forked tips)."""
    out = []
    for l in L:
        g = l["group"]
        if g == "crownback":                                   # RELL: the back locks start at the whorl themselves
            continue
        if g == "top" and name != "ponytail":                   # top locks: tips dive UNDER the back locks' roots (a tip
            l = dict(l); th1, ph1 = l["tip"]                     # ending flat on the crown reads as a light scale; one
            out.append(dict(l, tip=[th1, 42], w=l.get("w", .3) * .9, tipw=.6, layer=.02, layer_end=-.02, vol=.03)); continue   # crossing the back layer chips)
        if g in ("top", "tie", "spike"):
            out.append(l); continue
        face = g in ("bangs", "frame")                          # around the face: never longer than the preset (eyes, chest)
        l = dict(l); l["vol"] = l.get("vol", .05) * .75; l["w"] = l.get("w", .28) * (1.1 if g == "frame" else .95)
        l["thick"] = l.get("thick", .3) * .75                     # flatter ribbons: a painted card, not a tube
        if g == "back" and name != "ponytail": l["root"] = [l["root"][0], 8]   # from the whorl: covers the back crown
        l["tipw"] = min(l.get("tipw", .55), .45)
        th1, ph1 = l["tip"]; l["tip"] = [th1, ph1 + (rnd.uniform(-6, 1) if face else rnd.uniform(-7, 5))]
        out.append(l)
        if g != "frame" and rnd.random() < .35:                 # a few only: many strays read as noodles                  # stray (none on the face-framing locks: they read as antennae): thinner, set beside the lock (longer at the back)
            sd = rnd.choice((-1, 1)); th0, ph0 = l["root"]
            out.append(dict(l, root=[th0 + sd * 6, ph0 + 2], tip=[th1 + sd * rnd.uniform(5, 9), l["tip"][1] + (rnd.uniform(-7, -1) if face else rnd.uniform(2, 9))],
                            w=l["w"] * rnd.uniform(.42, .55), vol=l["vol"] * .8, layer=l.get("layer", 0) - .004,   # under the lock: only its tip shows
                            sway=l.get("sway", 0) + sd * rnd.uniform(2, 6), tipw=.4, group=g))
    return out

# ---------------------------------------------------------------- colours / texture
def srgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def hue_shift(c, dark, toward):
    return np.clip(c * (1 - dark) + np.array(toward) * dark * .35, 0, 1)

def blur(a, r):
    """Box blur (separable, numpy only: Blender's Python has no scipy)."""
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="edge"), axis=ax)
        a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a

def bake(ob, kind, size, samples=16, passes=("DIRECT", "INDIRECT")):
    img = bpy.data.images.new(f"{ob.name}_{kind}", size, size, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    for m in ob.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
    sc = bpy.context.scene; sc.cycles.samples = samples
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if kind == "DIFFUSE":
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=set(passes), margin=8)
    else:
        bpy.ops.object.bake(type=kind, margin=8)
    a = np.array(img.pixels[:]).reshape(size, size, 4)[..., :3].copy()
    for m in ob.data.materials:
        nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes) if n.type == "TEX_IMAGE" and n.image == img]
    bpy.data.images.remove(img)
    return a

def rell_paint(color, light, ao, u, v, r, size, crown=None):
    """RELL Seas painted hair (round 13): one cohesive mass of locks, each painted like a hand-painted hair card:
    fine strands along the lock (each strand a slightly different value, thin dark gaps between them, a gentle wave),
    darker lock edges and roots, soft light from above, deep occlusion where locks overlap, a broken anime highlight
    band across the upper third, lighter tips. Needs the per-lock atlas (each lock ~50 px wide) to hold the strands."""
    base = srgb(color); lum = float(base @ np.array([.3, .59, .11]))
    if lum > .5:   # light hair: warm brown-orange shadows, deep = caramel (never olive or grey)
        dark = np.clip(base * np.array([.66, .5, .36]), 0, 1); deep = np.clip(base * np.array([.4, .26, .17]), 0, 1)
    else:
        dark = np.clip(base * np.array([.55, .52, .66]) + .012, 0, 1); deep = np.clip(base * np.array([.25, .24, .34]) + .006, 0, 1)
    hil = np.clip(base + (1 - base) * (.6 if lum > .5 else .38), 0, 1)
    m = light > 0
    lo, hi = np.percentile(light[m], 5), np.percentile(light[m], 95)
    lit = np.clip((light - lo) / max(1e-4, hi - lo), 0, 1)
    a0, a1 = np.percentile(ao[m], 4), np.percentile(ao[m], 70)
    occ = np.clip((ao - a0) / max(1e-4, a1 - a0), 0, 1) ** 1.3
    uc = np.clip(u, 0, 1)
    edge = np.clip(1 - np.minimum(uc, 1 - uc) / .16, 0, 1) ** 1.5                     # lock edges turn away: darker
    root = np.clip(v / .28, 0, 1) ** .8
    # strands: 7-11 per lock (5-7 px each in the atlas), wavy, one value each, thin dark gap between neighbours
    ns = np.where(crown, 6.0, 7 + 4 * r) if crown is not None else 7 + 4 * r
    sc = uc * ns + .35 * np.sin(v * 7 + r * 13) * (1 - v * .5)
    sid = np.floor(sc); fr = sc - sid
    h = np.modf(np.abs(np.sin(sid * 12.9898 + r * 78.233)) * 43758.5453)[0]
    gd = np.modf(np.abs(np.sin(sid * 7.13 + r * 31.7)) * 9187.31)[0]                  # each gap its own depth: no corduroy
    gap = np.clip(1 - np.minimum(fr, 1 - fr) / .1, 0, 1) * (.35 + .65 * gd)
    strand = (.86 + .22 * h) * (1 - .22 * gap)
    shade = (.5 + .5 * lit) * (.32 + .68 * occ) * (.62 + .38 * root) * (1 - .32 * edge) * strand
    if crown is not None: shade = np.where(crown, shade * .78, shade)                # the cap is the under-layer
    t = np.clip(shade * 1.3, 0, 1.25)
    lo_t = np.clip(t / .5, 0, 1)[..., None]; hi_t = np.clip((t - .5) / .5, 0, 1)[..., None]
    img = deep[None, None] * (1 - lo_t) + dark[None, None] * lo_t
    img = img + (base - img) * hi_t
    img = img + (hil - img) * (np.clip(t - 1, 0, .25) / .25 * .55)[..., None]
    # highlight band: across the upper third, broken per strand (ragged top and bottom edge), only where lit
    vc = .3 + .08 * r + .05 * (h - .5); hw = .06 + .03 * h
    band = np.clip(1 - np.abs(v - vc) / hw, 0, 1) ** .7 * (h > .3) * (1 - gap) * (1 - edge) * np.clip((lit - .35) / .4, 0, 1)
    if crown is not None: band = np.where(crown, 0, band)
    img = img + (hil - img) * (band * .7)[..., None]
    tip = np.clip((v - .82) / .18, 0, 1) * .2
    img = img + (hil - img) * (tip * lit * (1 - gap))[..., None]
    return np.clip(img, 0, 1)

def hair_texture(ob, color, size=1024, style="rell"):
    """Cel texture: bake light + AO + lock coordinates, then paint base / shadow / deep / highlight in numpy."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    if hasattr(sc.cycles, "use_denoising"): sc.cycles.use_denoising = False
    # temporary bake materials
    keep = list(ob.data.materials)
    white = bpy.data.materials.new("hair_bake_white"); white.use_nodes = True
    white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
    white.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    coord = bpy.data.materials.new("hair_bake_coord"); coord.use_nodes = True; nt = coord.node_tree
    nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    u1 = nt.nodes.new("ShaderNodeUVMap"); u1.uv_map = "LockUV"; u2 = nt.nodes.new("ShaderNodeUVMap"); u2.uv_map = "LockRnd"
    s1 = nt.nodes.new("ShaderNodeSeparateXYZ"); s2 = nt.nodes.new("ShaderNodeSeparateXYZ"); cc = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u1.outputs[0], s1.inputs[0]); nt.links.new(u2.outputs[0], s2.inputs[0])
    nt.links.new(s1.outputs[0], cc.inputs[0]); nt.links.new(s1.outputs[1], cc.inputs[1]); nt.links.new(s2.outputs[0], cc.inputs[2])
    nt.links.new(cc.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    # light rig: key from the upper front, screen-left (the anime convention); soft sky
    sun = bpy.data.objects.new("hair_key", bpy.data.lights.new("hair_key", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 3.0; sun.data.angle = math.radians(8)
    kd = Vector((-0.5, -0.8, 1.7)).normalized(); sun.rotation_euler = (-kd).to_track_quat('-Z', 'Y').to_euler()
    wo = sc.world or bpy.data.worlds.new("World"); sc.world = wo; wo.use_nodes = True
    bg = wo.node_tree.nodes.get("Background"); old_bg = tuple(bg.inputs[0].default_value), bg.inputs[1].default_value
    bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .6
    ob.data.materials.clear(); ob.data.materials.append(white)
    light = blur(bake(ob, "DIFFUSE", size, 64)[..., 0], 2)       # small blur: locks sit side by side in the atlas
    # occlusion = how much white sky each point sees (sun hidden). The Cycles AO pass came back flat (all 1) in Blender 5.3.
    sun.hide_render = True; bg.inputs[1].default_value = 1.0
    ao = blur(bake(ob, "DIFFUSE", size, 96, passes=("DIRECT",))[..., 0], 3)   # direct sky only: fast; 96 samples = no grain
    sun.hide_render = False
    ob.data.materials.clear(); ob.data.materials.append(coord)
    co = bake(ob, "EMIT", size, samples=1)
    ob.data.materials.clear(); [ob.data.materials.append(m) for m in keep]
    bpy.data.objects.remove(sun); bg.inputs[0].default_value = old_bg[0]; bg.inputs[1].default_value = old_bg[1]
    bpy.data.materials.remove(white); bpy.data.materials.remove(coord)
    u, v, r = co[..., 0], co[..., 1], co[..., 2]
    crown = r >= 1.5; r = r % 1
    if os.environ.get("HAIR_BAKE_DUMP"): np.savez(os.environ["HAIR_BAKE_DUMP"], light=light, ao=ao, co=co)
    if style == "rell":
        img = rell_paint(color, light, ao, u, v, r, size, crown)
        tex = bpy.data.images.new(f"{ob.name}_paint", size, size, alpha=False)
        tex.pixels.foreach_set(np.concatenate([img, np.ones((size, size, 1))], -1).astype(np.float32).ravel()); tex.pack()
        return tex
    # palette from the hair colour (sRGB, painted look): base, light, shadow (cooler, darker), deep (overlap)
    base = srgb(color); lum = float(base @ np.array([.3, .59, .11]))
    hil = np.clip(base + (1 - base) * (.62 if lum > .5 else .42), 0, 1)
    if lum > .5:   # blonde / light hair: warm tan-orange shadows (never olive)
        shadow = np.clip(base * np.array([.9, .76, .64]), 0, 1); deep = np.clip(base * np.array([.8, .6, .48]), 0, 1)
    else:          # dark / saturated hair: cooler, deeper shadows
        shadow = np.clip(base * np.array([.72, .7, .82]) + .01, 0, 1); deep = np.clip(base * np.array([.5, .48, .62]) + .01, 0, 1)
    L = light / max(1e-4, np.percentile(light[light > 0], 97))
    tone = np.clip((L - .5) / .07, 0, 1)                         # cel step (soft by a few px): top lit, undersides in shadow
    img = shadow[None, None] * (1 - tone[..., None]) + base[None, None] * tone[..., None]
    occ = np.clip((.5 - ao) / .07, 0, 1)                         # overlap / root shadow: a crisp cel shape, not a smudge
    img = img * (1 - occ[..., None]) + deep[None, None] * occ[..., None]
    strand = .97 + .03 * np.cos((u * (3 + 2 * r) + r * 5) * 2 * math.pi)   # very faint strand lines along each lock
    edge = 1 - .14 * np.clip(1 - np.minimum(u, 1 - u) / .09, 0, 1)
    img = img * (strand * edge)[..., None]
    tipl = np.clip((v - .82) / .18, 0, 1) * .12                 # tips catch a little light
    img = img + (hil - img) * tipl[..., None] * tone[..., None]
    # highlight band: 1-2 thin pointed streaks per lock in its upper third, only where lit
    vc = .22 + .14 * r; hv = .07 + .04 * ((r * 7) % 1)
    for uc, wd in ((.38 + .2 * ((r * 3) % 1), .12), (.68 - .15 * ((r * 5) % 1), .07)):
        prof = np.clip(1 - np.abs(v - vc) / hv, 0, 1)
        m = np.clip(1 - np.abs(u - uc) / (wd * prof + 1e-4), 0, 1) * (prof > 0)
        img = img + (hil - img) * (np.clip(m * 3, 0, 1) * np.clip((L - .55) / .15, 0, 1))[..., None]
    img = np.clip(img, 0, 1)
    tex = bpy.data.images.new(f"{ob.name}_cel", size, size, alpha=False)
    px = np.concatenate([img, np.ones((size, size, 1))], -1).astype(np.float32)   # byte sRGB image: pixels are sRGB values
    tex.pixels.foreach_set(px.ravel()); tex.pack()
    return tex

def unlit(name, tex=None, rgb=None, alpha=False):
    """Emission preview (Ominia's flat look) + Principled wired for export (export.py reads the emission colour)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]; em = nt.nodes.new("ShaderNodeEmission")
    bs.inputs["Roughness"].default_value = 1.0
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = tex; t.interpolation = "Linear"
        uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; nt.links.new(uvn.outputs[0], t.inputs[0])
        nt.links.new(t.outputs["Color"], em.inputs["Color"]); nt.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    else:
        c = tuple(lin(np.array(rgb))) + (1,); em.inputs["Color"].default_value = c; bs.inputs["Base Color"].default_value = c
    if alpha and tex:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(t.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"]); nt.links.new(t.outputs["Alpha"], bs.inputs["Alpha"])
        m.blend_method = "BLEND"
        if hasattr(m, "surface_render_method"): m.surface_render_method = "BLENDED"
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m

# ---------------------------------------------------------------- objects
def rig_to_head(ob, arm, bone="Head_01"):
    ob.parent = arm; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    ob.visible_shadow = False

def build_hair(H, spec, arm):
    name = spec.get("preset", "bob"); locks, line = preset(name, spec)
    vol = spec.get("volume", 1.0); rnd = random.Random(spec.get("seed", 3))
    me = bpy.data.meshes.new("Hair"); bm = bmesh.new()
    al = bm.loops.layers.uv.new("UVMap")                       # first UV = the one Roblox reads: hand-packed atlas
    uvl = bm.loops.layers.uv.new("LockUV"); rl = bm.loops.layers.uv.new("LockRnd")
    crown_mesh(bm, H, line, uvl, rl, off=.022 if spec.get("style", "rell") == "rell" else .03, vol=vol, al=al)
    cells = atlas_cells(len(locks))
    for L, cell in zip(locks, cells):                          # each lock gets its own strip of texture (~50 x 190 px)
        lock_mesh(bm, H, L, rnd, uvl, rl, vol=vol, al=al, cell=cell)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Hair", me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    me.uv_layers.active = me.uv_layers["UVMap"]
    if hasattr(me.uv_layers["UVMap"], "active_render"): me.uv_layers["UVMap"].active_render = True
    tmp = bpy.data.materials.new("hair_tmp"); tmp.use_nodes = True; me.materials.append(tmp)
    rig_to_head(ob, arm)   # keep the armature on: the rig pose is what stands the character upright in world space
    tex = hair_texture(ob, spec.get("color", "#3a2a22"), spec.get("tex", 1024), spec.get("style", "rell"))
    me.materials.clear(); me.materials.append(unlit("Hair_Cel", tex))
    bpy.data.materials.remove(tmp)
    for uv in [u for u in me.uv_layers if u.name != "UVMap"]: me.uv_layers.remove(uv)   # Roblox reads the first UV only
    print("HAIR", name, len(locks), "locks,", len(me.polygons), "faces")
    ow = spec.get("outline", 0)
    if ow:                                                     # inverted-hull outline (Roblox culls backfaces)
        bm = bmesh.new(); bm.from_mesh(me)
        for v in bm.verts: v.co += v.normal * ow
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); me2 = bpy.data.meshes.new("Hair_Outline"); bm.to_mesh(me2); bm.free()
        me2.materials.clear()
        dark = srgb(spec.get("color", "#3a2a22")) * .22
        mo = unlit("Hair_Outline", rgb=dark); mo.use_backface_culling = True; me2.materials.append(mo)
        o2 = bpy.data.objects.new("Hair_Outline", me2); bpy.context.scene.collection.objects.link(o2); rig_to_head(o2, arm)
    return ob

def build_face(head, png, arm):
    """Thin shell over the front of the R6 head carrying the transparent face decal (planar front UVs)."""
    bm = bmesh.new(); bm.from_mesh(head.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)      # split verts would open slits when offset (lines across the eyes)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > -.3], context="FACES")
    for v in bm.verts: v.co += v.normal * .004
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    vs = np.array([v.co[:] for v in head.data.vertices]); x0, x1 = vs[:, 0].min(), vs[:, 0].max(); z0, z1 = vs[:, 2].min(), vs[:, 2].max()
    for l in list(bm.loops.layers.uv.values()): bm.loops.layers.uv.remove(l)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops: lp[uvl].uv = ((lp.vert.co.x - x0) / (x1 - x0), (lp.vert.co.z - z0) / (z1 - z0))
    me = bpy.data.meshes.new("Head_Face"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    img = bpy.data.images.load(png); img.name = "face_decal"; img.pack()
    me.materials.append(unlit("Face_Decal", img, alpha=True))
    ob = bpy.data.objects.new("Head_Face", me); bpy.context.scene.collection.objects.link(ob); rig_to_head(ob, arm)
    print("FACE", png)
    return ob

def main():
    blend, spec_path = ARGS[0], ARGS[1]; out = ARGS[2] if len(ARGS) > 2 else blend
    spec = json.load(open(spec_path)); base = os.path.dirname(os.path.abspath(spec_path))
    bpy.ops.wm.open_mainfile(filepath=blend)
    arm = bpy.data.objects["Object_4"]; head = bpy.data.objects["Object_18"]
    for n in ("Hair", "Hair_Outline", "Head_Face"):               # re-runs replace the previous head
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    H = Head(head); print("HEAD", tuple(round(x, 3) for x in H.c), tuple(round(x, 3) for x in H.r), "n", round(H.n, 2))
    if spec.get("hair"): build_hair(H, spec["hair"], arm)
    if spec.get("face"): build_face(head, os.path.join(base, spec["face"]), arm)
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: sc.render.engine = eng; break
        except TypeError: pass
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("HEAD ADDED ->", out)

if __name__ == "__main__":
    main()
