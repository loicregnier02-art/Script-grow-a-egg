# Chevalier écarlate v10 (crimson knight), rebuilt from zero with the Ominia skill (roblox-character-modeling):
# standard R6 rig + Cel Paint cloth shapes re-used as armour shells + the v10 clothing sheet
# (references/clothing-sheet.png, Higgsfield, made from the manhwa panel + the skill's templates) projected panel by panel.
# Started from examples/izuku/build_izuku.py, with the skill's long-coat / full-armour note:
#   jacket -> cuirass to the hip, full sleeves -> arm plates over the hands (gauntlet cuff at the wrist),
#   trousers -> leg plates down to the sabatons; belt ring OUTSIDE the cuirass with the sheet's buckle centred;
#   tasset skirt + ragged cape on an alpha copy of the sheet (alpha clip, the torn hems stay torn);
#   modelled pauldrons, sabatons (skill rule: shoes are modelled parts), helmet with keel, side fins, crest,
#   glowing eye slits, and a long red plume (the sheet prompt forbids head pieces, so the head is modelled).
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_knight.py   (Blender 5.x)
import bpy, bmesh, math, os, random, numpy as np
from mathutils import Matrix, Vector
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
SRC = SKILL + "assets/naruto_cel_paint.blend"
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico:
    ico.hide_render = True
    ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
img = bpy.data.images.load(D + "references/clothing-sheet-padded.png"); W, H = img.size; img.pack()
aimg = bpy.data.images.load(D + "references/clothing-sheet-alpha.png"); aimg.pack()
# panel boxes (x0, y0, x1, y1): connected components of the unpadded sheet (1264 x 848)
PNL = {
    "arm_A": (6, 10, 123, 393), "cuir_front": (129, 12, 419, 393), "cuir_back": (438, 12, 755, 391), "arm_B": (763, 11, 894, 393),
    "belt": (955, 18, 1225, 60), "tassets": (922, 60, 1257, 197), "cape": (902, 209, 1259, 672),
    "leg_side_A": (2, 405, 118, 838), "leg_front_R": (137, 404, 257, 836), "leg_front_L": (290, 404, 410, 836),
    "leg_back_L": (445, 405, 575, 838), "leg_back_R": (623, 405, 757, 837), "leg_side_B": (775, 405, 891, 838),
    "boot": (895, 647, 1061, 838), "sole": (1073, 756, 1258, 836),
}
ARM_PAULDRON = 0.70     # arm panels: the rounded pauldron drawing is the top 30%, plates + gauntlet cuff below
# clean flat patches (lowest-variance 6x6 near the wanted colour, measured on the sheet)
PATCH = {"red": (1026, 726), "red_dk": (1048, 808), "red_hi": (994, 700), "sole": (1117, 816), "sole_dk": (1199, 802),
         "cape": (960, 575), "cape_dk": (1114, 277), "plate": (299, 72), "black": (351, 368)}
UNDER_RGB = (30, 16, 15); GAUNT_RGB = (96, 28, 30); LINING_RGB = (14, 6, 6); EYE_RGB = (235, 245, 255)

def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

def patch_uv(name, k):
    px, py = PATCH[name]; return ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)

def lin(val, lo, hi): return (val - lo) / (hi - lo)

# ---------- armour shells from the Cel Paint cloth shapes ----------
TAKE = ["Cloth_Jacket", "Cloth_Sleeve_Left", "Cloth_Sleeve_Right", "Cloth_Pants_Left", "Cloth_Pants_Right"]
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = list(TAKE)
BONE = {"Torso": "Torso_00", "Head": "Head_01", "Left Arm": "Left Arm_02", "Right Arm": "Right Arm_03", "Left Leg": "Left Leg_04", "Right Leg": "Right Leg_05"}
for ob in dst.objects:
    par = ob.parent
    M = (par.matrix_world if par else Matrix.Identity(4)) @ ob.matrix_parent_inverse @ ob.matrix_basis
    bpy.context.scene.collection.objects.link(ob)
    ob.data.transform(M); ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis = Matrix.Identity(4)
    for g in ob.vertex_groups:
        if g.name in BONE: g.name = BONE[g.name]
    for m in ob.modifiers:
        if m.type == 'ARMATURE': m.object = ARM
for o in [o for o in bpy.data.objects if o.name in ("r6Rig", "rig") and not o.users_collection]: bpy.data.objects.remove(o)
O = {o.name: o for o in dst.objects}

def pull_in(x, xmax, top):
    ax = abs(x)
    return x if ax <= 0.85 else math.copysign(0.85 + (ax - 0.85) * (xmax - 0.85) / (top - 0.85), x)

# cuirass: hem at the hip (z -0.15, under the belt), squeezed out of the hanging hands
J = O["Cloth_Jacket"]; z_lo0 = min(v.co.z for v in J.data.vertices); CHEM = -0.15
for v in J.data.vertices:
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * ((0.45 - CHEM) / (0.45 - z_lo0))
JX = max(abs(v.co.x) for v in J.data.vertices)
for v in J.data.vertices:
    k = min(max((0.9 - v.co.z) / 0.3, 0.0), 1.0)
    if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.03, JX) - v.co.x) * k
# arm plates over the hands (gauntlets): the Cel Paint sleeves stretched down to the hand bottom (Izuku)
for n in ("Cloth_Sleeve_Left", "Cloth_Sleeve_Right"):
    s0 = min(v.co.z for v in O[n].data.vertices)
    for v in O[n].data.vertices:
        if v.co.z < 0.7: v.co.z = 0.7 + (v.co.z - 0.7) * ((0.7 + 0.03) / (0.7 - s0))
# leg plates down into the sabatons, a little slimmer at the shin
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    s0 = min(v.co.z for v in O[n].data.vertices)
    for v in O[n].data.vertices:
        if v.co.z < -0.2: v.co.z = -0.2 + (v.co.z - (-0.2)) * ((-0.2 + 1.62) / (-0.2 - s0))
        s = 0.96 if v.co.z < -0.9 else 1.0
        v.co.x = cx + (v.co.x - cx) * s; v.co.y *= s
PX = max(abs(v.co.x) for n in ("Cloth_Pants_Left", "Cloth_Pants_Right") for v in O[n].data.vertices)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"):
    for v in O[n].data.vertices:
        k = min(max((v.co.z + 0.3) / 0.25, 0.0), 1.0)
        if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.0, PX) - v.co.x) * k

# ---------- UVs: each face picks a sheet panel by its normal ----------
def bbox(names):
    P = np.concatenate([np.array([v.co[:] for v in O[n].data.vertices]) for n in names]); return P.min(0), P.max(0)

def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"

def map_piece(name):
    ob = O[name]; me = ob.data
    lo, hi = bbox([name]); cx = (lo[0] + hi[0]) / 2
    uvl = me.uv_layers.new(name="SheetUV"); left = cx > 0
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = 0.1 + 0.9 * lin(co.z, lo[2], hi[2])          # the panels' bottom 10% is the dark under-layer
                if s == "front": uv = uv_in("cuir_front", lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in("cuir_front", lin(co.x, lo[0], hi[0]), 0.88 + 0.1 * lin(co.y, hi[1], lo[1]))
                elif s == "back": uv = uv_in("cuir_back", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "bottom": uv = uv_in("cuir_back", 1 - lin(co.x, lo[0], hi[0]), 0.12)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("cuir_back", 0.1 * t if s == "px" else 1 - 0.1 * t, v)
            elif name.startswith("Cloth_Sleeve"):
                v = ARM_PAULDRON * lin(co.z, lo[2], hi[2]); pnl = "arm_B" if left else "arm_A"
                if s in ("front", "bottom"): uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in(pnl, 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), ARM_PAULDRON)
                else: uv = uv_in(pnl, lin(co.y, lo[1], hi[1]) if (s == "px") == left else 1 - lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                v = lin(co.z, lo[2], hi[2])
                if s in ("front", "top", "bottom"): uv = uv_in("leg_front_L" if left else "leg_front_R", lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in("leg_back_L" if left else "leg_back_R", 1 - lin(co.x, lo[0], hi[0]), v)
                elif (s == "px") == left: uv = uv_in("leg_side_B" if left else "leg_side_A", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("leg_side_A" if left else "leg_side_B", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
for n in TAKE: map_piece(n)
for ob in O.values():
    for u in [u for u in ob.data.uv_layers if u.name != "SheetUV"]: ob.data.uv_layers.remove(u)
    ob.data.uv_layers["SheetUV"].active = True; ob.data.uv_layers["SheetUV"].active_render = True

# ---------- helpers for modelled parts ----------
def attach(ob, group):
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.vertex_groups.new(name=group).add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False

def mesh_ob(name, verts, faces, group, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.uv_layers.new(name="SheetUV")
    for p in me.polygons: p.use_smooth = smooth
    attach(ob, group); O[name] = ob; return ob

def part(name, verts, faces, group, colour, bevel=0.0):
    ob = mesh_ob(name, verts, faces, group)
    for k, l in enumerate(ob.data.uv_layers["SheetUV"].data): l.uv = patch_uv(colour, k)
    if bevel:
        m = ob.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return ob

def grid(nu, nv, fn):
    """(nu+1) x (nv+1) vertex grid from fn(i/nu, j/nv) -> (x, y, z); returns verts, faces, per-vertex (u, v)."""
    vs, uvs, fs = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1): vs.append(fn(i / nu, j / nv)); uvs.append((i / nu, j / nv))
    for j in range(nv):
        for i in range(nu): fs.append((j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i))
    return vs, fs, uvs

def set_uv(ob, vuv, fn):
    me = ob.data; uvl = me.uv_layers["SheetUV"]
    for p in me.polygons:
        for li in p.loop_indices: uvl.data[li].uv = fn(*vuv[me.loops[li].vertex_index])

def loft(secs):
    vs, fs = [], []
    for y, hw, zb, zt in secs: vs += [(-hw, y, zb), (hw, y, zb), (hw, y, zt), (-hw, y, zt)]
    for i in range(len(secs) - 1):
        a, b = 4 * i, 4 * i + 4
        for k in range(4): fs.append((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k))
    fs.append((3, 2, 1, 0)); n = 4 * (len(secs) - 1); fs.append((n, n + 1, n + 2, n + 3))
    return vs, fs

def shift(vf, dx):
    vs, fs = vf; return [(x + dx, y, z) for x, y, z in vs], fs

def ring_radius(ob, z0, z1, nb=48):                              # per-angle max radius of a piece between two heights
    P = np.array([v.co[:] for v in ob.data.vertices]); P = P[(P[:, 2] > z0) & (P[:, 2] < z1)]
    ang = np.arctan2(P[:, 0], -P[:, 1]); rad = np.hypot(P[:, 0], P[:, 1])
    bins = np.linspace(-np.pi, np.pi, nb + 1); idx = np.clip(np.digitize(ang, bins) - 1, 0, nb - 1)
    r = np.array([rad[idx == i].max() if np.any(idx == i) else np.nan for i in range(nb)]); ok = ~np.isnan(r)
    return np.interp(np.arange(nb), np.arange(nb)[ok], r[ok]), bins

# ---------- belt (outside the cuirass, buckle centred) + tasset skirt ----------
rr_, bins = ring_radius(J, -0.2, 0.25); NB = 48
def ring_piece(name, rows, group, uvfn):
    """rows: list of (z, extra_radius); u = angle around (front = 0.5), v = row index."""
    vs = []
    for z, add in rows:
        for i in range(NB + 1):
            a = bins[i % NB] + math.pi / NB if i < NB else bins[0] + math.pi / NB + 2 * math.pi
            r = rr_[i % NB] + add; vs.append((math.sin(a) * min(r, 1.04 if abs(math.sin(a)) > 0.8 else 9), -math.cos(a) * r, z))
    fs = [(j * (NB + 1) + i, j * (NB + 1) + i + 1, (j + 1) * (NB + 1) + i + 1, (j + 1) * (NB + 1) + i) for j in range(len(rows) - 1) for i in range(NB)]
    ob = mesh_ob(name, vs, fs, group, smooth=True)
    vuv = [((i % (NB + 1)) / NB, (k // (NB + 1)) / (len(rows) - 1)) for k, i in enumerate(range(len(vs)))]
    set_uv(ob, vuv, uvfn); return ob
def cut_back(ob, ymax):                                          # the cape covers the back: drop the ring's back faces there
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > ymax], context='FACES')
    bm.to_mesh(ob.data); bm.free()
belt = ring_piece("Belt", [(0.10, 0.05), (0.08, 0.07), (-0.10, 0.07), (-0.12, 0.05)], "Torso_00",
                  lambda u, v: uv_in("belt", u, 0.05 + 0.9 * (1 - v)))
tass = ring_piece("Tassets", [(-0.08, 0.06), (-0.3, 0.10), (-0.55, 0.15), (-0.8, 0.2)], "Torso_00",
                  lambda u, v: uv_in("tassets", u, 1 - v))
cut_back(tass, 0.35); cut_back(belt, 0.35)

# ---------- pauldrons: rounded domes over the shoulders, from the pauldron drawing on each arm panel ----------
for side, cx in (("Left", 1.5), ("Right", -1.5)):
    pnl = "arm_B" if cx > 0 else "arm_A"
    def dome(u, v, cx=cx):
        a = math.radians(-180 + 360 * u); b = math.radians(90 - 105 * v)      # v 0 = top .. 1 = 15 deg under the rim
        r = 0.74 + 0.06 * v
        return (cx + math.sin(a) * math.cos(b) * r * 0.95, -math.cos(a) * math.cos(b) * r * 0.92, 1.8 + max(math.sin(b), -0.3) * 0.52)
    vs, fs, vuv = grid(24, 7, dome)
    ob = mesh_ob(f"Pauldron_{side}", vs, fs, f"{side} Arm_0{2 if side == 'Left' else 3}", smooth=True)
    set_uv(ob, vuv, lambda u, v, pnl=pnl: uv_in(pnl, 0.5 + 0.45 * math.sin(math.radians(-180 + 360 * u)) * (0.3 + 0.7 * v), 1.0 - 0.3 * v))

# ---------- cape: hangs from the back of the shoulders, ragged hem (alpha), black lining ----------
def cape_pt(u, v):
    x = -1 + 2 * u; w = 1 + 0.35 * v                          # widens toward the hem
    z = 2.02 - 3.85 * v
    y = 0.64 + 0.3 * v + 0.2 * v * v - 0.08 * (1 - x * x) * (1 - v)    # falls back, slight curve
    if v < 0.12:                                              # top edge wraps forward over the shoulder tops (mantle)
        k = (0.12 - v) / 0.12; y -= 0.55 * k * abs(x) ** 1.5
    return (x * w, y + 0.06 * abs(x) * v, z)
vs, fs, vuv = grid(14, 18, cape_pt)
cape = mesh_ob("Cape", vs, fs, "Torso_00", smooth=True)
set_uv(cape, vuv, lambda u, v: uv_in("cape", u, 1 - v))

# ---------- sabatons: modelled from the boot drawing's colours ----------
SPLIT = 0.03
SOLE = [(-0.80, 0.32, -2.0, -1.92), (-0.74, 0.47, -2.0, -1.92), (-0.62, 0.52, -2.0, -1.92), (0.52, 0.52, -2.0, -1.92), (0.60, 0.44, -2.0, -1.92)]
UPPER = [(-0.78, 0.26, -1.92, -1.86), (-0.72, 0.44, -1.92, -1.80), (-0.62, 0.5, -1.92, -1.74), (-0.52, 0.505, -1.92, -1.66),
         (-0.50, 0.505, -1.92, -1.52), (0.50, 0.505, -1.92, -1.52), (0.56, 0.47, -1.92, -1.54)]
TOE = [(-0.79, 0.24, -1.9, -1.85), (-0.73, 0.42, -1.9, -1.79), (-0.66, 0.46, -1.9, -1.76)]
for side, xc in (("Left", 0.5), ("Right", -0.5)):
    xc = xc + SPLIT * (1 if xc > 0 else -1); grp = "Left Leg_04" if side == "Left" else "Right Leg_05"
    part(f"Sabaton_{side}_Sole", *shift(loft(SOLE), xc), grp, "sole", 0.03)
    part(f"Sabaton_{side}_Upper", *shift(loft(UPPER), xc), grp, "red", 0.05)
    part(f"Sabaton_{side}_Toe", *shift(loft(TOE), xc), grp, "red_hi", 0.03)
    for i, z in enumerate((-1.74, -1.64)):                    # overlapping lames across the instep
        part(f"Sabaton_{side}_Lame{i}", *shift(loft([(-0.545 + 0.02 * i, 0.515, z - 0.05, z + 0.03), (0.2, 0.515, z - 0.05, z + 0.03)]), xc), grp, "red_dk", 0.02)
    part(f"Sabaton_{side}_Cuff", *shift(loft([(-0.52, 0.52, -1.58, -1.5), (0.52, 0.52, -1.58, -1.5)]), xc), grp, "red_dk", 0.02)
    half = loft([(-0.515, 0.0275, -2.0, -1.55), (0.515, 0.0275, -2.0, -1.55)])
    part(f"Sabaton_{side}_SplitShade", *shift(half, 0.0275 * (1 if xc > 0 else -1)), grp, "black")

# ---------- helmet: rings round the head, keel at the front, crest, side fins, eye slits ----------
PROF = [(1.84, 0.66), (2.05, 0.68), (2.3, 0.69), (2.55, 0.69), (2.8, 0.665), (3.02, 0.6), (3.2, 0.48), (3.33, 0.3), (3.4, 0.1)]
NH = 40
def helm_pt(u, v):
    a = math.radians(-180 + 360 * u); fi = v * (len(PROF) - 1); j = min(int(fi), len(PROF) - 2); t = fi - j
    z = PROF[j][0] + (PROF[j + 1][0] - PROF[j][0]) * t; r = PROF[j][1] + (PROF[j + 1][1] - PROF[j][1]) * t
    keel = max(math.cos(a), 0) ** 6 * (0.2 if z < 2.9 else 0.2 * (3.4 - z) / 0.5)   # pointed prow down the face
    r += keel
    if z < 2.0: r -= 0.04 * (1 - max(math.cos(a), 0)) ** 2                          # nape tucks in a little
    return (math.sin(a) * r, -math.cos(a) * r, z)
vs, fs, vuv = grid(NH, len(PROF) - 1, helm_pt)
helm = mesh_ob("Helmet", vs, fs, "Head_01", smooth=False)
def helm_uv(u, v):
    a = math.radians(-180 + 360 * u)
    if math.cos(a) > 0:     # front half: the cuirass front's centre ridge + chevrons read as the helmet face
        return uv_in("cuir_front", 0.5 + 0.3 * math.sin(a), 0.14 + 0.5 * v)   # under the star clasps
    return uv_in("cuir_back", 0.5 - 0.3 * math.sin(a), 0.35 + 0.55 * v)
set_uv(helm, vuv, helm_uv)
bm = bmesh.new(); bm.from_mesh(helm.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
top = [v for v in bm.verts if v.co.z > 3.39]
if len(top) > 2: bmesh.ops.contextual_create(bm, geom=top)
bm.to_mesh(helm.data); bm.free()
sol = helm.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.03; sol.offset = 1
helm.modifiers.move(len(helm.modifiers) - 1, 0)
# crest blade along the top front + side fins (flat wedges with thickness), all on the plate red
def wedge(pts, thick):
    """pts: 3..n (x, y, z) outline in a plane; extruded by thick along its normal."""
    P = [Vector(p) for p in pts]; n = (P[1] - P[0]).cross(P[2] - P[0]).normalized() * thick / 2
    vs = [tuple(p - n) for p in P] + [tuple(p + n) for p in P]; k = len(P)
    fs = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    return vs, fs
part("Helm_Crest", *wedge([(0, -0.86, 2.9), (0, -0.55, 3.55), (0, -0.3, 3.75), (0, -0.25, 3.45), (0, 0.1, 3.38)], 0.06), "Head_01", "plate", 0.01)
for sg in (1, -1):
    for i, (z, yb, ln) in enumerate(((2.55, -0.2, 0.42), (2.85, -0.05, 0.36), (3.1, 0.12, 0.3))):
        x0 = sg * 0.66
        part(f"Helm_Fin_{'L' if sg > 0 else 'R'}{i}", *wedge([(x0, yb - 0.16, z - 0.1), (x0, yb + 0.16, z - 0.06), (x0 + sg * ln * 0.5, yb + 0.2, z + ln * 0.9)], 0.05), "Head_01", "red_dk", 0.01)
# glowing eyes: sharp slits just in front of the visor (photo), separate unlit white material
eye_vs, eye_fs = [], []
for sg in (1, -1):
    b = len(eye_vs)
    for x, z in ((0.07, 2.47), (0.3, 2.56), (0.26, 2.5), (0.1, 2.43)):
        X = sg * x; a = math.asin(max(-1, min(1, X / 0.8))); r = 0.69 + max(math.cos(a), 0) ** 6 * 0.2 + 0.06
        eye_vs.append((math.sin(a) * r, -math.cos(a) * r, z))
    eye_fs.append((b, b + 1, b + 2, b + 3) if sg < 0 else (b + 3, b + 2, b + 1, b))
eyes = mesh_ob("Helm_Eyes", eye_vs, eye_fs, "Head_01")

# ---------- plume: long red horsehair from the helmet top, up then sweeping back and down behind the cape ----------
rr = random.Random(5); pv, pf, puv = [], [], []
def bez(ps, t):
    n = len(ps) - 1; return sum((p * (math.comb(n, i) * (1 - t) ** (n - i) * t ** i) for i, p in enumerate(ps)), Vector())
for k in range(9):
    s = (k - 4) / 4.0
    ps = [Vector((0.03 * s, 0.05, 3.42)), Vector((0.1 * s, -0.25 + rr.uniform(-.1, .1), 4.4 + rr.uniform(-.15, .1))),
          Vector((0.25 * s, 1.3 + rr.uniform(-.1, .2), 4.5 + rr.uniform(-.2, .1))), Vector((0.35 * s + rr.uniform(-.1, .1), 2.1 + rr.uniform(-.2, .2), 2.4)),
          Vector((0.4 * s + rr.uniform(-.15, .15), 1.7 + rr.uniform(-.2, .2), 0.4 + rr.uniform(-.4, .3)))]
    N = 22; w0 = rr.uniform(0.16, 0.22); base = len(pv)
    P = [bez(ps, i / N) for i in range(N + 1)]
    for i in range(N + 1):
        t = i / N; T = (P[min(i + 1, N)] - P[max(i - 1, 0)]).normalized()
        side = T.cross(Vector((0, 0, 1)) if abs(T.z) < 0.9 else Vector((1, 0, 0))).normalized()
        if side.x < 0: side = -side
        up = side.cross(T).normalized(); w = w0 * (0.5 + 0.9 * math.sin(min(t / 0.3, 1) * math.pi / 2)) * (1 - t) ** 0.8 + 0.01
        pv += [tuple(P[i] - side * w / 2), tuple(P[i] + up * w * 0.35), tuple(P[i] + side * w / 2)]
        puv += [(0.0, t), (0.5, t), (1.0, t)]
    for i in range(N):
        a, b = base + 3 * i, base + 3 * i + 3
        pf += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1), (a + 2, a, b, b + 2)]
plume = mesh_ob("Plume", pv, pf, "Head_01", smooth=True)
set_uv(plume, puv, lambda u, v: uv_in("cape", 0.35 + 0.3 * u, 0.92 - 0.55 * v))

# ---------- materials ----------
def sheet_mat(name, image, clip=False):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree: mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if clip:                                                  # alpha clip at 0.5: torn hems stay torn
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(gt.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat
def flat(name, rgb):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree
    c = tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
    m.diffuse_color = c; nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m
mat = sheet_mat("Knight_Sheet", img); amat = sheet_mat("Knight_Sheet_Alpha", aimg, clip=True)
lining = flat("Knight_Lining", LINING_RGB); glow = flat("Knight_EyeGlow", EYE_RGB)
for n, ob in O.items():
    ob.data.materials.clear()
    ob.data.materials.append(glow if n == "Helm_Eyes" else (amat if n in ("Cape", "Tassets") else mat)); ob.visible_shadow = False
for ob in (cape, tass):
    s = ob.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = 0.03; s.offset = -1 if ob is tass else 1
    s.material_offset = 1; s.material_offset_rim = 1; ob.data.materials.append(amat if ob is tass else lining)
for ob in O.values():                                         # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
under = flat("Under_Black", UNDER_RGB); gaunt = flat("Gauntlet_Red", GAUNT_RGB)
for ob in (BODY, HEAD):
    base = len(ob.data.materials); ob.data.materials.append(under); ob.data.materials.append(gaunt)
    for p in ob.data.polygons: p.material_index = base + 1 if (ob is BODY and abs(p.center.x) > 0.95) else base
    ob.visible_shadow = False
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = BODY.data.materials.find("Gauntlet_Red")

sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_knight.blend")
print("BUILT", sorted(O))
