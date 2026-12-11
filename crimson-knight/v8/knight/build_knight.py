# Chevalier écarlate (crimson knight) on the standard R6, Ominia method: Cel Paint cloth shapes worn as armour,
# with the clothing sheet (references/clothing-sheet.png, made with Higgsfield from the photo + the skill's templates)
# projected panel by panel: breastplate front/back, four arm strips (gauntlets), leg strips with knee spikes, belt with
# its silver buckle, torn shoulder cowl, pauldron tops. Modelled helmet (sheet-textured) with glowing slits, crest, side
# horns and a long sweeping red plume; flat black cape; sabatons with the sheet's brown soles; gauntlet claws.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_knight.py   (needs Blender 5.2: the skill's .blend files are 5.x)
import bpy, bmesh, math, sys, os, random, numpy as np
from mathutils import Matrix, Vector
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
KIT = os.path.expanduser("~/.claude/skills/roblox-game-studio/scripts")   # strand-lock generator for the plume (earlier skill)
SRC = SKILL + "assets/naruto_cel_paint.blend"
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico: ico.hide_render = True; ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
W, H = 1536, 1024
PNL = {   # (x0, y0, x1, y1) on the sheet, measured with panels.py. "A" = the screen-left drawing.
    "arm_front_A": (23, 11, 163, 494), "arm_back_A": (182, 11, 324, 442), "arm_back_B": (1232, 11, 1374, 442), "arm_front_B": (1387, 11, 1527, 494),
    "chest_front": (323, 22, 784, 474), "chest_back": (802, 15, 1246, 474),
    "leg_side_A": (8, 497, 192, 1011), "leg_front_A": (185, 498, 333, 1020), "leg_front_B": (383, 498, 531, 1020),
    "leg_back": (581, 497, 925, 1015), "leg_side_B": (942, 497, 1104, 1012),
    "belt": (1106, 504, 1529, 551), "belt_plain": (1110, 506, 1240, 549), "torn": (1106, 570, 1529, 671),
    "pauldron_A": (1337, 683, 1430, 802), "pauldron_B": (1442, 682, 1534, 802),
    "helm_front": (498, 150, 618, 440), "helm_back": (955, 150, 1095, 440), "helm_side": (40, 130, 150, 400),
    "plume": (650, 505, 858, 615),
}
PATCH = {"red": (838, 512), "dark": (834, 586), "silver": (1298, 492), "sole": (1352, 834), "belt": (1168, 518)}
UNDER_RGB = (70, 18, 22); CAPE_RGB = (20, 8, 10)

def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

def patch_uv(name, k):
    px, py = PATCH[name]; return ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)

def lin(val, lo, hi): return (val - lo) / (hi - lo)

def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"

# ---------- armour shells from the Cel Paint cloth shapes ----------
TAKE = ["Cloth_Jacket", "Cloth_Collar", "Cloth_Sleeve_Left", "Cloth_Sleeve_Right", "Cloth_Pants_Left", "Cloth_Pants_Right"]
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
O = {o.name: o for o in dst.objects}

def pull_in(x, xmax, top):
    ax = abs(x)
    return x if ax <= 0.85 else math.copysign(0.85 + (ax - 0.85) * (xmax - 0.85) / (top - 0.85), x)

# breastplate: the jacket shape closed and snug, ending at the hips (cuirass skirt edge just below the belt)
J = O["Cloth_Jacket"]; JX = max(abs(v.co.x) for v in J.data.vertices)
for v in J.data.vertices:
    if v.co.z < 0.2: v.co.z = 0.2 + (v.co.z - 0.2) * (0.42 / 0.62)        # hem at z -0.22
    k = min(max((0.9 - v.co.z) / 0.4, 0.0), 1.0)
    if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.04, JX) - v.co.x) * k
    if v.co.y < 0 and 1.0 < v.co.z < 1.85: v.co.y -= 0.05 * math.sin((v.co.z - 1.0) / 0.85 * math.pi) * max(0.0, 1 - abs(v.co.x) / 0.9)  # chest swell
# gorget: the collar ring as a high neck guard
col = O["Cloth_Collar"]; zs = [v.co.z for v in col.data.vertices]; z0, z1 = min(zs), max(zs)
for v in col.data.vertices: v.co.z = 1.94 + (v.co.z - z0) * (0.2 / (z1 - z0)); v.co.x *= 0.95; v.co.y *= 0.95
# vambraces / gauntlets: the full-length sleeves slimmed a little; the hand below is the dark under-armour
for n, cx in (("Cloth_Sleeve_Left", 1.5), ("Cloth_Sleeve_Right", -1.5)):
    for v in O[n].data.vertices:
        f = 0.97 if v.co.z > 0.9 else 0.97 + 0.03 * (0.9 - v.co.z) / 0.7
        v.co.x = cx + (v.co.x - cx) * f; v.co.y *= f
# greaves: the trouser legs taken down to the sabatons (bottom -1.9)
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    for v in O[n].data.vertices:
        if v.co.z < 0: v.co.z = v.co.z * (1.9 / 1.6)
        v.co.x = cx + (v.co.x - cx) * 0.95; v.co.y *= 0.95
PX = max(abs(v.co.x) for n in ("Cloth_Pants_Left", "Cloth_Pants_Right") for v in O[n].data.vertices)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"):
    for v in O[n].data.vertices:
        k = min(max((v.co.z + 0.3) / 0.25, 0.0), 1.0)
        if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.0, PX) - v.co.x) * k

def bbox(names):
    P = np.concatenate([np.array([v.co[:] for v in O[n].data.vertices]) for n in names]); return P.min(0), P.max(0)

def map_piece(name):
    ob = O[name]; me = ob.data
    lo, hi = bbox([name]); cx = (lo[0] + hi[0]) / 2; left = cx > 0
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2]); u = lin(co.x, lo[0], hi[0])
                if s in ("front", "bottom"): uv = uv_in("chest_front", u, v)
                elif s == "top": uv = uv_in("chest_front" if p.center.y < 0 else "chest_back", u if p.center.y < 0 else 1 - u, 0.97)
                elif s == "back": uv = uv_in("chest_back", 1 - u, v)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("chest_front", 0.03 + 0.06 * t if s == "nx" else 0.97 - 0.06 * t, v)
            elif name == "Cloth_Collar":
                a = (math.atan2(co.x, -co.y) + math.pi) / (2 * math.pi)        # front = 0.5
                uv = uv_in("chest_front", 0.3 + 0.4 * a, 0.86 + 0.12 * lin(co.z, lo[2], hi[2]))
            elif name.startswith("Cloth_Sleeve"):
                v = 0.17 + 0.83 * lin(co.z, lo[2], hi[2]); u = lin(co.x, lo[0], hi[0])
                fr, bk = ("arm_front_B", "arm_back_B") if left else ("arm_front_A", "arm_back_A")
                if s in ("front", "bottom"): uv = uv_in(fr, u, v)
                elif s == "back": uv = uv_in(bk, 1 - u, lin(co.z, lo[2], hi[2]))
                elif s == "top": uv = uv_in(fr, u, 0.97)
                else: uv = uv_in(fr, 0.1 + 0.8 * lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                v = lin(co.z, lo[2], hi[2] + 0.04); u = lin(co.x, lo[0], hi[0])
                if s in ("front", "top", "bottom"): uv = uv_in("leg_front_B" if left else "leg_front_A", u, v)
                elif s == "back":
                    plo, phi = bbox(["Cloth_Pants_Left", "Cloth_Pants_Right"]); uv = uv_in("leg_back", 1 - lin(co.x, plo[0], phi[0]), v)
                elif (s == "px") == left: uv = uv_in("leg_side_B" if left else "leg_side_A", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("leg_front_B" if left else "leg_front_A", 0.04 if s == "nx" else 0.96, v)
            uvs.append(uv)
        if name == "Cloth_Collar":
            us = [a[0] for a in uvs]
            if max(us) - min(us) > 0.1: uvs = [(min(us), a[1]) for a in uvs]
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

def mesh(name, verts, faces, group, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.uv_layers.new(name="SheetUV")
    for p in me.polygons: p.use_smooth = smooth
    attach(ob, group); O[name] = ob; return ob

def part(name, verts, faces, group, colour, bevel=0.0, smooth=False):
    ob = mesh(name, verts, faces, group, smooth)
    for k, l in enumerate(ob.data.uv_layers[0].data): l.uv = patch_uv(colour, k)
    if bevel: m = ob.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'; ob.modifiers.move(1, 0)
    return ob

def recalc(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()

def rings_mesh(rings, cx=0.0, cy=0.0, NB=32, cap_top=False):
    """rings: list of (z, f(angle)->radius) or (z, rx, ry). angle 0 = front (-Y). Returns verts, faces."""
    vs, fs = [], []
    for z, rf in rings:
        for i in range(NB):
            a = 2 * math.pi * i / NB; r = rf(a) if callable(rf) else rf
            rx, ry = (r, r) if not isinstance(r, tuple) else r
            vs.append((cx + math.sin(a) * rx, cy - math.cos(a) * ry, z))
    for j in range(len(rings) - 1):
        for i in range(NB): fs.append((j * NB + i, j * NB + (i + 1) % NB, (j + 1) * NB + (i + 1) % NB, (j + 1) * NB + i))
    if cap_top:
        vs.append((cx, cy, rings[-1][0])); c = len(vs) - 1; b = (len(rings) - 1) * NB
        for i in range(NB): fs.append((b + i, b + (i + 1) % NB, c))
    return vs, fs

def cone(p0, p1, r0, n=6, r1=0.0):
    p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0).normalized()
    t = ax.orthogonal().normalized(); b = ax.cross(t); vs = []
    for i in range(n):
        a = 2 * math.pi * i / n; vs.append(p0 + (t * math.cos(a) + b * math.sin(a)) * r0)
    if r1 > 0:
        for i in range(n):
            a = 2 * math.pi * i / n; vs.append(p1 + (t * math.cos(a) + b * math.sin(a)) * r1)
        fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    else:
        vs.append(p1); fs = [(i, (i + 1) % n, n) for i in range(n)] + [tuple(range(n))[::-1]]
    return [tuple(v) for v in vs], fs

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

ALPHA_PIECES = []      # pieces drawn with the alpha-clipped copy of the sheet (torn cloth edges, pauldron outlines)

# ---------- belt with the silver buckle (front of the strip centred on the buckle) ----------
bv, bf = rings_mesh([(-0.3, (1.13, 0.75)), (-0.06, (1.13, 0.75))], NB=40)
belt = mesh("Belt", bv, bf, "Torso_00"); recalc(belt)
for p in belt.data.polygons:
    for li in p.loop_indices:
        co = belt.data.vertices[belt.data.loops[li].vertex_index].co; v = lin(co.z, -0.3, -0.06)
        if p.normal.y < -0.5 and abs(co.x) < 1.0: uvv = uv_in("belt", 0.5 + 0.5 * co.x / 1.75, v)   # buckle at x 0
        else: uvv = uv_in("belt_plain", (math.atan2(co.x, co.y) / math.pi) % 1.0, v)
        belt.data.uv_layers[0].data[li].uv = uvv

# ---------- torn cowl over the shoulders (the sheet's torn strip, alpha-clipped at the ragged edge) ----------
cv, cf = rings_mesh([(1.5, (1.17, 0.86)), (1.78, (1.1, 0.83)), (2.04, (0.94, 0.76)), (2.26, (0.78, 0.66))], NB=40)
cowl = mesh("Cowl", cv, cf, "Torso_00", smooth=True); recalc(cowl)
for p in cowl.data.polygons:
    us = []
    for li in p.loop_indices:
        co = cowl.data.vertices[cowl.data.loops[li].vertex_index].co
        us.append(((math.atan2(co.x, -co.y) + math.pi) / (2 * math.pi), lin(co.z, 1.5, 2.26)))
    if max(u for u, _ in us) - min(u for u, _ in us) > 0.5: us = [((u + 1) if u < 0.5 else u, v) for u, v in us]
    for li, (u, v) in zip(p.loop_indices, us): cowl.data.uv_layers[0].data[li].uv = uv_in("torn", (u * 2) % 1.0001, v)
sol = cowl.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.03; cowl.modifiers.move(1, 0)
ALPHA_PIECES.append(cowl)

# ---------- pauldrons: domes textured with the sheet's top views, a spike on each ----------
for side, cx, pnl in (("Left", 1.52, "pauldron_B"), ("Right", -1.52, "pauldron_A")):
    grp = "Left Arm_02" if side == "Left" else "Right Arm_03"
    rings = [(1.62 + 0.7 * math.sin(math.radians(t)) * 0.75, (0.7 * math.cos(math.radians(t)), 0.66 * math.cos(math.radians(t)))) for t in range(0, 90, 10)]
    pv, pf = rings_mesh(rings, cx=cx, NB=28, cap_top=True)
    pd = mesh(f"Pauldron_{side}", pv, pf, grp, smooth=True); recalc(pd)
    for p in pd.data.polygons:
        for li in p.loop_indices:
            co = pd.data.vertices[pd.data.loops[li].vertex_index].co
            u = lin(co.x, cx - 0.72, cx + 0.72); u = u if cx > 0 else 1 - u
            pd.data.uv_layers[0].data[li].uv = uv_in(pnl, u, lin(co.y, -0.68, 0.68))
    s = pd.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = 0.04; pd.modifiers.move(1, 0)
    sgn = 1 if cx > 0 else -1
    part(f"Pauldron_{side}_Spike", *cone((cx + 0.18 * sgn, 0.05, 2.1), (cx + 0.5 * sgn, 0.15, 2.62), 0.13, n=5), grp, "dark", smooth=False)
    # gauntlet claws: four curved points under the hand
    for k, y in enumerate((-0.33, -0.11, 0.11, 0.33)):
        part(f"Claw_{side}{k}", *cone((cx + 0.32 * sgn, y - 0.05, 0.08), (cx + 0.4 * sgn, y - 0.2, -0.3), 0.08, n=4), grp, "dark")
for p in [o for n, o in O.items() if n.startswith("Pauldron_") and "Spike" not in n]: ALPHA_PIECES.append(p)

# ---------- sabatons: pointed armoured feet over the greave ends, brown soles from the sheet ----------
SOLE = [(-0.86, 0.12, -2.0, -1.95), (-0.72, 0.36, -2.0, -1.95), (-0.55, 0.47, -2.0, -1.95), (0.5, 0.47, -2.0, -1.95), (0.56, 0.38, -2.0, -1.95)]
FOOT = [(-0.84, 0.10, -1.95, -1.9), (-0.7, 0.33, -1.95, -1.8), (-0.55, 0.45, -1.95, -1.68), (-0.4, 0.47, -1.95, -1.6), (0.42, 0.47, -1.95, -1.62), (0.52, 0.4, -1.95, -1.66)]
for side, xc in (("Left", 0.53), ("Right", -0.53)):
    grp = "Left Leg_04" if side == "Left" else "Right Leg_05"
    part(f"Sabaton_{side}_Sole", *shift(loft(SOLE), xc), grp, "sole", 0.02)
    part(f"Sabaton_{side}", *shift(loft(FOOT), xc), grp, "red", 0.04)
    for i, y in enumerate((-0.62, -0.48)):                     # overlapping toe lames
        part(f"Sabaton_{side}_Lame{i}", *shift(loft([(y - 0.05, 0.36 - 0.06 * i, -1.85 + 0.06 * i, -1.72 + 0.06 * i), (y + 0.06, 0.4 - 0.05 * i, -1.82 + 0.06 * i, -1.66 + 0.06 * i)]), xc), grp, "dark", 0.015)

# ---------- cape: flat black, hanging from the shoulder line, with the torn strip as a ragged hem ----------
NX, NZ = 14, 18; cvs, cfs = [], []
for j in range(NZ + 1):
    t = j / NZ; z = 1.95 - 3.9 * t
    hw = 1.02 + 0.5 * t; yb = 0.56 + 0.62 * t ** 1.3
    for i in range(NX + 1):
        s = -1 + 2 * i / NX; x = s * hw
        cvs.append((x, yb + 0.1 * (1 - s * s) * min(1, t * 3) + 0.04 * math.sin(s * 9 + t * 5) * t, z))
for j in range(NZ):
    for i in range(NX): cfs.append((j * (NX + 1) + i, (j + 1) * (NX + 1) + i, (j + 1) * (NX + 1) + i + 1, j * (NX + 1) + i + 1))
cape = mesh("Cape", cvs, cfs, "Torso_00", smooth=True)
s = cape.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = 0.04; cape.modifiers.move(1, 0)
hv, hf = [], []
for j in range(2):
    t = 1.0 - 0.17 * (1 - j)
    for i in range(NX + 1):
        s_ = -1 + 2 * i / NX; hw = 1.02 + 0.5 * t; yb = 0.56 + 0.62 * t ** 1.3
        hv.append((s_ * hw, yb + 0.1 * (1 - s_ * s_) + 0.04 * math.sin(s_ * 9 + t * 5) * t + 0.03, 1.95 - 3.9 * t - 0.12))
for i in range(NX): hf.append((i, NX + 1 + i, NX + 2 + i, i + 1))
hem = mesh("Cape_Hem", hv, hf, "Torso_00", smooth=True)
for p in hem.data.polygons:
    for li in p.loop_indices:
        vi = hem.data.loops[li].vertex_index; hem.data.uv_layers[0].data[li].uv = uv_in("torn", (vi % (NX + 1)) / NX, 1 - vi // (NX + 1))
s = hem.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = 0.05; s.offset = 0; hem.modifiers.move(1, 0)
ALPHA_PIECES.append(hem)

# ---------- helmet: closed great-helm over the round head, sheet-textured, pointed crest ----------
def helm_r(z):
    def f(a):
        front = max(0.0, math.cos(a)) ** 6                  # a keel down the face plate
        r = 0.66 + 0.05 * front
        if z > 3.0: r *= max(0.0, 1 - ((z - 3.0) / 0.5) ** 2) ** 0.5
        return max(r, 0.02)
    return f
HZ = [1.98, 2.1, 2.3, 2.5, 2.7, 2.9, 3.0, 3.12, 3.22, 3.31, 3.38, 3.44, 3.48]
hv, hf = rings_mesh([(z, helm_r(z)) for z in HZ], NB=36, cap_top=True)
helm = mesh("Helmet", hv, hf, "Head_01", smooth=True); recalc(helm)
for p in helm.data.polygons:
    s_ = side_of(p.normal)
    for li in p.loop_indices:
        co = helm.data.vertices[helm.data.loops[li].vertex_index].co; v = lin(co.z, 1.98, 3.5)
        if s_ in ("front", "bottom"): uv = uv_in("helm_front", lin(co.x, -0.72, 0.72), v)
        elif s_ == "back": uv = uv_in("helm_back", lin(-co.x, -0.72, 0.72), v)
        elif s_ == "top": uv = uv_in("helm_front", lin(co.x, -0.72, 0.72), 0.85 + 0.12 * lin(-co.y, -0.7, 0.7))
        else: uv = uv_in("helm_side", lin(co.y if s_ == "px" else -co.y, -0.7, 0.7), v)
        helm.data.uv_layers[0].data[li].uv = uv
s = helm.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = 0.04; helm.modifiers.move(1, 0)
# crest fin along the top, front point to back
prof = [(-0.62, 3.0), (-0.5, 3.5), (-0.2, 3.92), (0.05, 3.72), (0.3, 3.55), (0.55, 3.25), (0.62, 2.95)]
cvz = [(-0.035, y, z) for y, z in prof] + [(0.035, y, z) for y, z in prof] + [(-0.035, 0.0, 3.0), (0.035, 0.0, 3.0)]
n = len(prof); cfz = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
cfz = [tuple(list(range(n)) + [2 * n])[::-1], tuple(list(range(n, 2 * n)) + [2 * n + 1])] + [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
part("Helmet_Crest", cvz, cfz, "Head_01", "red", 0.0)
for sgn in (1, -1):                                             # swept side horns + cheek spikes
    part(f"Helmet_Horn{sgn}", *cone((0.55 * sgn, 0.05, 3.0), (0.9 * sgn, 0.25, 3.7), 0.13, n=6), "Head_01", "dark")
    part(f"Helmet_Cheek{sgn}", *cone((0.6 * sgn, -0.2, 2.3), (0.86 * sgn, 0.05, 2.55), 0.1, n=5), "Head_01", "dark")
# eye slits: an angry V of glowing slits on a dark visor band
for sgn in (1, -1):
    xi, xo = 0.07 * sgn, 0.36 * sgn; zi, zo = 2.6, 2.74
    vsl = [(xi, -0.735, zi - 0.03), (xo, -0.7, zo - 0.02), (xo, -0.7, zo + 0.03), (xi, -0.735, zi + 0.035)]
    mesh(f"Visor{sgn}", [(x * 1.12, y + 0.005, z + (0.025 if k > 1 else -0.03)) for k, (x, y, z) in enumerate(vsl)], [(0, 1, 2, 3)], "Head_01")
    mesh(f"Eye{sgn}", [(x, y - 0.012, z) for x, y, z in vsl], [(0, 1, 2, 3)], "Head_01")

# ---------- plume: long red sweeping locks out of the crest (earlier skill's strand generator) ----------
sys.path.insert(0, os.path.join(KIT, "blender"))
from rbx_hair import hair_mat, lock
hm = hair_mat("plume_tmp", "#a02a26"); rr = random.Random(5); locks = []
def bez3(p0, p1, p2, p3, n=18):
    return [(1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3 for t in (i / (n - 1) for i in range(n))]
for k in range(16):                                    # kit space = rig space + 2 in z
    j = rr.uniform(-1, 1); s_ = rr.uniform(0.75, 1.15)
    p0 = Vector((0.03 * j, 0.0 + 0.2 * rr.random(), 5.45))
    p1 = Vector((0.15 * j, 0.15 + 0.3 * rr.random(), 5.6 + 1.05 * s_))
    p2 = Vector((0.35 * j + 0.2, 1.25 + 0.4 * rr.random(), 5.75 + 0.8 * s_))
    p3 = Vector((0.5 * j + 0.35, 1.9 + 0.5 * rr.random(), 5.4 - 3.6 * s_ * rr.uniform(0.6, 1.0)))
    locks.append(lock(f"plume{k}", bez3(p0, p1, p2, p3), rr.uniform(0.28, 0.42), hm, thick=0.45, grooves=2, groove=0.3, tip_w=0.12, lod=160))
dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
for ob in locks:
    if ob.type != 'MESH': continue
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(ob.matrix_world)
    if me.uv_layers:
        for l in me.uv_layers[0].data: l.uv = uv_in("plume", 0.05 + 0.9 * (l.uv[0] % 1.0), min(max(l.uv[1], 0), 1))
        me.uv_layers[0].name = "SheetUV"
    bm.from_mesh(me); bpy.data.meshes.remove(me)
for ob in locks: bpy.data.objects.remove(ob)
bmesh.ops.translate(bm, vec=(0, 0, -2.0), verts=bm.verts)
pme = bpy.data.meshes.new("Plume"); bm.to_mesh(pme); bm.free()
plume = bpy.data.objects.new("Plume", pme); bpy.context.scene.collection.objects.link(plume)
for u in [u for u in pme.uv_layers if u.name != "SheetUV"]: pme.uv_layers.remove(u)
for p in pme.polygons: p.use_smooth = True
attach(plume, "Head_01"); O["Plume"] = plume

# ---------- materials ----------
def srgb(rgb): return tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
def sheet_mat(name, image, clip=False):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree: mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if clip:      # ragged edges: the sheet's black background is cut away (alpha from the filled panel mask)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs["Alpha"], gt.inputs[0]); nt.links.new(gt.outputs[0], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat
def flat(name, rgb, strength=1.0):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; c = srgb(rgb); m.diffuse_color = c
    nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c; e.inputs[1].default_value = strength
    if strength > 1: nt.nodes["Principled BSDF"].inputs["Emission Color"].default_value = c; nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m

img = bpy.data.images.load(D + "references/clothing-sheet-padded.png"); img.pack()
aimg = bpy.data.images.load(D + "references/clothing-sheet-alpha.png"); aimg.pack()
mat = sheet_mat("Knight_Sheet", img); amat = sheet_mat("Knight_Sheet_Cut", aimg, clip=True)
cape_m = flat("Cape_Black", CAPE_RGB); visor_m = flat("Visor_Dark", (8, 4, 6)); eye_m = flat("Eye_Glow", (236, 240, 255), 3.0)
under = flat("Under_Armour", UNDER_RGB)
for n, ob in O.items():
    ob.data.materials.clear(); ob.visible_shadow = False
    if n == "Cape": ob.data.materials.append(cape_m)
    elif n.startswith("Visor"): ob.data.materials.append(visor_m)
    elif n.startswith("Eye"): ob.data.materials.append(eye_m)
    elif ob in ALPHA_PIECES: ob.data.materials.append(amat)
    else: ob.data.materials.append(mat)
for ob in (BODY, HEAD):
    base = len(ob.data.materials); ob.data.materials.append(under)
    for p in ob.data.polygons: p.material_index = base
    ob.visible_shadow = False
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = BODY.data.materials.find("Under_Armour")
g = BODY.vertex_groups.new(name="RoundHands"); g.add([v.index for v in BODY.data.vertices if abs(v.co.x) > 0.99 and v.co.z < 0.35], 1.0, 'REPLACE')
b = BODY.modifiers.new("RoundHands", 'BEVEL'); b.width = 0.09; b.segments = 3; b.limit_method = 'VGROUP'; b.vertex_group = "RoundHands"
BODY.modifiers.move(len(BODY.modifiers) - 1, 0)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_knight.blend")
print("BUILT", len(O), "pieces")
