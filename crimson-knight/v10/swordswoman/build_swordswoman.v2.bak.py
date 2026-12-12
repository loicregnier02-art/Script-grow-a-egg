# Épéiste écarlate v10 (inspired swordswoman: blonde bob, violet eyes, fitted red uniform), Ominia skill
# (roblox-character-modeling): standard R6 rig + Cel Paint cloth shapes + the v10 clothing sheet
# (references/clothing-sheet.png, Higgsfield nano_banana, made from the character photo + the skill's templates)
# projected panel by panel. Started from examples/izuku/build_izuku.py and the v10 knight build:
#   jacket -> fitted uniform top to the hip (front panel: collar, zip, frog clasps, the white front panel's V);
#   sleeves -> red sleeves + silver elbow / forearm plates + gauntlets, stretched over the hands (sheet draws the hands);
#   trousers -> red leggings + knee-high silver greaves (painted), with modelled knee guards from the sheet's own drawing;
#   white front tabard flap from the hip to the knee point (outline measured on the sheet, so the gold trim stays on the edge);
#   two long pale-silver tails behind the hips (alpha copy of the sheet: their curved outline and points stay);
#   modelled pauldrons: dome (silver plates + gold band) + alpha fringe skirt + alpha fin cards (gold fins);
#   high collar ring; modelled shoes (skill rule) on flat patches of the sheet's shoe drawing;
#   hair modelled in Blender (anime-hair.md): sword_hair.py (cap + bob locks) + painted atlas paint_hair.py;
#   painted face decal: paint_face.py.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_swordswoman.py   (Blender 5.x)
import bpy, bmesh, math, sys, os, subprocess, numpy as np
from mathutils import Matrix, Vector
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
SRC = SKILL + "assets/naruto_cel_paint.blend"
PY = os.environ.get("R6_PYTHON", sys.executable if "python" in os.path.basename(sys.executable) else "python3")
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico:
    ico.hide_render = True
    ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
img = bpy.data.images.load(D + "references/clothing-sheet-padded.png"); W, H = img.size; img.pack()
aimg = bpy.data.images.load(D + "references/clothing-sheet-alpha.png"); aimg.pack()
# panel boxes (x0, y0, x1, y1): connected components of the unpadded sheet (1264 x 848); the front jacket, its right
# arm, the front leggings and the tabard are one component, split by eye on a 20 px grid
PNL = {
    "arm_R": (4, 11, 121, 416), "jac_front": (130, 8, 345, 420), "arm_L": (343, 28, 437, 416),
    "jac_back": (440, 6, 672, 349), "arm_side_C": (679, 10, 778, 416), "arm_side_D": (778, 10, 892, 415),
    "leg_front_R": (100, 422, 200, 838), "leg_front_L": (270, 422, 372, 838), "leg_back": (417, 422, 532, 838),
    "leg_side_A": (657, 422, 771, 839), "leg_side_B": (785, 422, 898, 839),
    "paul_A": (936, 8, 1077, 173), "paul_B": (1089, 8, 1230, 173),
    "tail_A": (909, 186, 1074, 683), "tail_B": (1092, 186, 1257, 683), "collar": (515, 6, 600, 40),
}
# tabard outline on the sheet: (row y, left x, right x) of its white + gold-trim run (scan from the centre line out to
# the red leggings), tip at (236, 717)
TABARD = [(400, 164, 307), (420, 173, 298), (440, 180, 292), (460, 187, 285), (480, 190, 280), (500, 194, 278),
          (520, 197, 276), (540, 199, 274), (560, 200, 274), (580, 203, 268), (600, 204, 267), (620, 204, 266),
          (640, 205, 266), (660, 205, 265), (680, 213, 258), (700, 224, 247), (717, 236, 236)]
# knee guard outline on the screen-left leg (sheet px), centre first; the right leg's is the same shifted +171 px
KNEE = [(149, 646), (147, 591), (187, 632), (185, 672), (149, 702), (112, 672), (110, 635)]
# clean flat patches (lowest-variance 6x6 near the wanted colour, measured on the sheet)
PATCH = {"silver": (1015, 674), "silver_dk": (1223, 740), "silver_hi": (1141, 726), "gold": (1024, 32),
         "black": (356, 201), "red": (481, 580), "white": (250, 490), "sole": (1202, 793)}
SKIN_RGB = (250, 218, 196); RED_RGB = (185, 46, 69); GLOVE_RGB = (40, 36, 44)

def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

def pxuv(x, y): return (x / W, 1 - y / H)

def patch_uv(name, k):
    px, py = PATCH[name]; return ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)

def lin(val, lo, hi): return (val - lo) / (hi - lo)

px = np.array(img.pixels[:]).reshape(H, W, 4)[::-1]
print("PATCHES", {k: tuple(int(c * 255) for c in px[y, x, :3]) for k, (x, y) in PATCH.items()})

# ---------- uniform shapes from the Cel Paint cloth ----------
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

# fitted top: hem at the hip (z -0.15), squeezed out of the hanging hands
J = O["Cloth_Jacket"]; z_lo0 = min(v.co.z for v in J.data.vertices); CHEM = -0.15
for v in J.data.vertices:
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * ((0.45 - CHEM) / (0.45 - z_lo0))
JX = max(abs(v.co.x) for v in J.data.vertices)
for v in J.data.vertices:
    k = min(max((0.9 - v.co.z) / 0.3, 0.0), 1.0)
    if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.03, JX) - v.co.x) * k
# sleeves over the hands (the sheet's arm panels end with the gloved hand)
for n in ("Cloth_Sleeve_Left", "Cloth_Sleeve_Right"):
    s0 = min(v.co.z for v in O[n].data.vertices)
    for v in O[n].data.vertices:
        if v.co.z < 0.7: v.co.z = 0.7 + (v.co.z - 0.7) * ((0.7 + 0.03) / (0.7 - s0))
# leggings down into the shoes, slimmer at the shin (greaves)
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    s0 = min(v.co.z for v in O[n].data.vertices)
    for v in O[n].data.vertices:
        if v.co.z < -0.2: v.co.z = -0.2 + (v.co.z - (-0.2)) * ((-0.2 + 1.86) / (-0.2 - s0))
        s = 0.95 if v.co.z < -0.9 else 1.0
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

def leg_y(z): return 424 + min(max(-z, 0.0), 1.98) * 208          # leg panels: z 0 -> y 422, z -2 -> y 838 (208 px/stud)

def map_piece(name):
    ob = O[name]; me = ob.data
    lo, hi = bbox([name]); cx = (lo[0] + hi[0]) / 2
    uvl = me.uv_layers.new(name="SheetUV"); left = cx > 0
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2])
                if s == "front": uv = uv_in("jac_front", lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in("jac_front", lin(co.x, lo[0], hi[0]), 0.86 + 0.08 * lin(co.y, hi[1], lo[1]))
                elif s == "back": uv = uv_in("jac_back", 1 - lin(co.x, lo[0], hi[0]), min(v, 0.88))
                elif s == "bottom": uv = uv_in("jac_back", 1 - lin(co.x, lo[0], hi[0]), 0.1)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("jac_back", 0.06 + 0.1 * t if s == "px" else 0.94 - 0.1 * t, min(v, 0.88))
            elif name.startswith("Cloth_Sleeve"):
                v = lin(co.z, lo[2], hi[2]); fr = "arm_L" if left else "arm_R"
                outer, inner = ("arm_side_D", "arm_side_C") if left else ("arm_side_C", "arm_side_D")
                if s in ("front", "bottom", "top"): uv = uv_in(fr, lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in(fr, 1 - lin(co.x, lo[0], hi[0]), v)
                elif (s == "px") == left: uv = uv_in(outer, lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in(inner, 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                y = leg_y(co.z)
                def box(pn, u):
                    x0, _, x1, _ = PNL[pn]; u = 0.03 + 0.94 * min(max(u, 0), 1); return pxuv(x0 + u * (x1 - x0), y)
                if s in ("front", "top", "bottom"): uv = box("leg_front_L" if left else "leg_front_R", lin(co.x, lo[0], hi[0]))
                elif s == "back": uv = box("leg_back", 1 - lin(co.x, lo[0], hi[0]) if left else lin(co.x, lo[0], hi[0]))
                elif (s == "px") == left: uv = box("leg_side_B" if left else "leg_side_A", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]))
                else: uv = box("leg_side_A" if left else "leg_side_B", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]))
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

def face_out(ob, axis, sign):                                   # make the grid's faces point along +-axis on average
    if sum(p.normal[axis] for p in ob.data.polygons) * sign < 0: ob.data.flip_normals()

def solidify(ob, t, offset=1.0, mat_off=0):
    s = ob.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = t; s.offset = offset
    s.material_offset = mat_off; s.material_offset_rim = mat_off; ob.modifiers.move(len(ob.modifiers) - 1, 0); return s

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

def front_y(obs, z0, z1, x0, x1):                               # frontmost (min y) of pieces in a box
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in obs])
    m = (P[:, 2] > z0) & (P[:, 2] < z1) & (P[:, 0] > x0) & (P[:, 0] < x1); return P[m, 1].min()

def back_y(obs, z0, z1, x0, x1):
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in obs])
    m = (P[:, 2] > z0) & (P[:, 2] < z1) & (P[:, 0] > x0) & (P[:, 0] < x1); return P[m, 1].max()

PANTS = [O["Cloth_Pants_Left"], O["Cloth_Pants_Right"]]

# ---------- tabard: white front flap from under the hem to the knee point, outline measured on the sheet ----------
SX = 100.0                                                      # sheet px per stud across (jacket front: 215 px ~ 2.1 studs)
YF = front_y(PANTS, -1.5, 0.0, -0.7, 0.7) - 0.05
tv, tf, tuv = [], [], []
NC = 8
for j, (y, l, r) in enumerate(TABARD):
    z = -(y - 422) / 208.0; t = max(0.0, (y - 420) / 297.0)
    for i in range(NC + 1):
        u = i / NC; pxx = l + (r - l) * u; x = (pxx - 237) / SX
        tv.append((x, YF - 0.06 * t + 0.1 * x * x, z)); tuv.append((pxx + (1 - 2 * u) * 1.0 if r > l else pxx, y))
for j in range(len(TABARD) - 1):
    for i in range(NC): tf.append((j * (NC + 1) + i, j * (NC + 1) + i + 1, (j + 1) * (NC + 1) + i + 1, (j + 1) * (NC + 1) + i))
tab = mesh_ob("Tabard", tv, tf, "Torso_00", smooth=True)
set_uv(tab, tuv, pxuv); face_out(tab, 1, -1)
bm = bmesh.new(); bm.from_mesh(tab.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(tab.data); bm.free()
solidify(tab, 0.02)

# ---------- high collar: black band with the white rim (back panel's collar) ----------
NB = 40
def collar_pt(u, v):
    a = 2 * math.pi * u; r = 0.63 + 0.03 * v; return (math.sin(a) * r, -math.cos(a) * r * 0.97, 1.93 + 0.2 * v)
vs, fs, vuv = grid(NB, 3, collar_pt)
collar = mesh_ob("Collar", vs, fs, "Torso_00", smooth=True)
set_uv(collar, vuv, lambda u, v: uv_in("collar", 0.5 + 0.45 * math.sin(2 * math.pi * u), 0.15 + 0.85 * v))
bm = bmesh.new(); bm.from_mesh(collar.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(collar.data); bm.free()
solidify(collar, 0.025, -1.0)

# ---------- pauldrons: dome (silver plates + gold band) + fringe skirt (alpha) + gold fin cards (alpha) ----------
PAUL = []
for side, cx in (("Left", 1.5), ("Right", -1.5)):
    pn = "paul_B" if cx > 0 else "paul_A"; x0, y0, x1, y1 = PNL[pn]; pc = (x0 + x1) / 2
    grp = f"{side} Arm_0{2 if side == 'Left' else 3}"
    def dome(u, v, cx=cx):
        a = math.radians(-180 + 360 * u); b = math.radians(90 - 100 * v)
        r = 0.8 + 0.04 * v                                       # sleeve half-width is 0.62 x / 0.68 y: clear it
        return (cx + math.sin(a) * math.cos(b) * r, -math.cos(a) * math.cos(b) * r * 0.95, 1.78 + max(math.sin(b), -0.3) * 0.5)
    vs, fs, vuv = grid(24, 7, dome)
    ob = mesh_ob(f"Pauldron_{side}", vs, fs, grp, smooth=True)
    set_uv(ob, vuv, lambda u, v, pc=pc: pxuv(pc + 46 * math.sin(math.radians(-180 + 360 * u)) * (0.35 + 0.65 * v), 60 + 50 * v))
    PAUL.append(ob)
    # fringe skirt under the rim
    def fringe(u, v, cx=cx):
        a = math.radians(-180 + 360 * u); r = (0.82 + 0.05 * v)
        return (cx + math.sin(a) * r, -math.cos(a) * r * 0.95, 1.7 - 0.38 * v)
    vs, fs, vuv = grid(24, 3, fringe)
    fr = mesh_ob(f"Pauldron_{side}_Fringe", vs, fs, grp, smooth=True)
    set_uv(fr, vuv, lambda u, v, x0=x0, x1=x1: pxuv(x0 + 18 + (x1 - x0 - 36) * (0.5 + 0.5 * math.sin(math.radians(-180 + 360 * u))), 112 + 60 * v))
    PAUL.append(fr)
    # two crossed fin cards on top (the sheet's fan of gold fins), the card bottom sinks into the dome
    for k, (ax, nm) in enumerate(((0, "F"), (1, "S"))):
        def card(u, v, cx=cx, ax=ax):
            w = -0.62 + 1.24 * u; z = 2.42 - 0.5 * v
            return (cx + w, 0.0, z) if ax == 0 else (cx, w, z)
        vs, fs, vuv = grid(4, 4, card)
        cd = mesh_ob(f"Pauldron_{side}_Fins{nm}", vs, fs, grp)
        flip = (ax == 1) and cx < 0
        set_uv(cd, vuv, lambda u, v, x0=x0, x1=x1, flip=flip: pxuv(x0 + 3 + (x1 - x0 - 6) * ((1 - u) if flip else u), 8 + 64 * v))
        PAUL.append(cd)

# ---------- knee guards: the sheet's pointed hexagon plate, modelled in front of each knee ----------
KNEES = []
for side, cxl, off in (("Left", 0.5, 171), ("Right", -0.5, 0)):
    grp = "Left Leg_04" if side == "Left" else "Right Leg_05"
    yk = front_y([O[f"Cloth_Pants_{side}"]], -1.4, -0.75, cxl - 0.4, cxl + 0.4) - 0.04
    kv, kuv = [], []
    for i, (qx, qy) in enumerate(KNEE):
        bulge = 0.06 if i == 0 else 0.0
        kv.append((cxl + (qx - 149) / SX, yk - bulge, -(qy - 422) / 208.0)); kuv.append((qx + off, qy))
    kf = [(0, i, i % 6 + 1) for i in range(1, 7)]
    ob = mesh_ob(f"KneeGuard_{side}", kv, kf, grp, smooth=False)
    set_uv(ob, kuv, pxuv); face_out(ob, 1, -1); solidify(ob, 0.04)
    KNEES.append(ob)

# ---------- tails: two long pale-silver tails from under the back hem, alpha outline ----------
JY = back_y([J], -0.15, 0.4, -0.9, 0.9)
TAILS = []
for side, sg, pn in (("Left", 1, "tail_B"), ("Right", -1, "tail_A")):
    x0, y0, x1, y1 = PNL[pn]
    def tail(u, v, sg=sg):
        xi = 0.08 + 0.82 * (u if sg > 0 else 1 - u)               # inner edge near the spine, outer edge flares
        o = (xi - 0.08) / 0.82                                     # 0 inner .. 1 outer edge: the outer edge wraps forward
        return (sg * xi * (1 + 0.3 * v), JY + 0.03 + 0.3 * v + 0.1 * v * v - 0.22 * o * o * (0.4 + 0.6 * v), 0.22 - 2.0 * v)
    vs, fs, vuv = grid(8, 20, tail)
    ob = mesh_ob(f"Tail_{side}", vs, fs, "Torso_00", smooth=True)
    set_uv(ob, vuv, lambda u, v, x0=x0, x1=x1, y0=y0, y1=y1: pxuv(x0 + 2 + (x1 - x0 - 4) * u, y0 + 2 + (y1 - y0 - 4) * v))
    face_out(ob, 1, 1); TAILS.append(ob)

# ---------- shoes: modelled from the shoe drawing's colours (silver upper, dark strap + heel, grey sole) ----------
SPLIT = 0.03
SOLE = [(-0.78, 0.30, -2.0, -1.94), (-0.72, 0.44, -2.0, -1.94), (-0.6, 0.5, -2.0, -1.94), (0.5, 0.5, -2.0, -1.94), (0.58, 0.42, -2.0, -1.94)]
UPPER = [(-0.76, 0.24, -1.94, -1.89), (-0.7, 0.42, -1.94, -1.83), (-0.6, 0.48, -1.94, -1.78), (-0.5, 0.49, -1.94, -1.7),
         (-0.48, 0.49, -1.94, -1.62), (0.48, 0.49, -1.94, -1.62), (0.54, 0.45, -1.94, -1.64)]
TOE = [(-0.77, 0.22, -1.92, -1.88), (-0.71, 0.4, -1.92, -1.82), (-0.64, 0.44, -1.92, -1.8)]
for side, xc in (("Left", 0.5), ("Right", -0.5)):
    xc = xc + SPLIT * (1 if xc > 0 else -1); grp = "Left Leg_04" if side == "Left" else "Right Leg_05"
    part(f"Shoe_{side}_Sole", *shift(loft(SOLE), xc), grp, "sole", 0.03)
    part(f"Shoe_{side}_Upper", *shift(loft(UPPER), xc), grp, "silver", 0.05)
    part(f"Shoe_{side}_Toe", *shift(loft(TOE), xc), grp, "silver_hi", 0.03)
    part(f"Shoe_{side}_Strap", *shift(loft([(-0.52, 0.505, -1.8, -1.72), (-0.2, 0.505, -1.8, -1.72)]), xc), grp, "black", 0.02)
    part(f"Shoe_{side}_Heel", *shift(loft([(0.22, 0.47, -2.06, -1.94), (0.56, 0.4, -2.06, -1.94)]), xc), grp, "silver_dk", 0.02)
    part(f"Shoe_{side}_Cuff", *shift(loft([(-0.5, 0.5, -1.68, -1.6), (0.5, 0.5, -1.68, -1.6)]), xc), grp, "gold", 0.02)
    half = loft([(-0.495, 0.0275, -2.0, -1.62), (0.495, 0.0275, -2.0, -1.62)])
    part(f"Shoe_{side}_SplitShade", *shift(half, 0.0275 * (1 if xc > 0 else -1)), grp, "black")

# ---------- hair: modelled (anime-hair.md): cap fitted on the real head + flat triangle-section bob locks ----------
sys.path.insert(0, D); import sword_hair as SH
hair_png = D + "references/hair_atlas.png"
subprocess.run([PY, "-I", D + "paint_hair.py", hair_png], check=True)
hd = SH.Head(SH.head_bvh(HEAD, ARM)); hcap = SH.build_cap(hd); hlocks = SH.build_locks(hd)
bpy.ops.object.select_all(action='DESELECT'); hcap.select_set(True); hlocks.select_set(True)
bpy.context.view_layer.objects.active = hlocks; bpy.ops.object.join(); hair = hlocks; hair.name = "Hair"
attach(hair, "Head_01"); O["Hair"] = hair

# ---------- face: painted decal on a thin curved shell in front of the round head ----------
face_png = D + "references/face.png"
subprocess.run([PY, "-I", D + "paint_face.py", face_png], check=True)
fv, ff = [], []; NA, NZ = 12, 6
for j in range(NZ + 1):
    for i in range(NA + 1):
        a = math.radians(-62 + 124 * i / NA); z = 2.0 + 1.0 * j / NZ
        fv.append((math.sin(a) * 0.606, -math.cos(a) * 0.606, z))
for j in range(NZ):
    for i in range(NA): ff.append((j * (NA + 1) + i, j * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i))
fme = bpy.data.meshes.new("Face"); fme.from_pydata(fv, [], ff); fme.update()
face = bpy.data.objects.new("Face", fme); bpy.context.scene.collection.objects.link(face)
fuv = fme.uv_layers.new(name="SheetUV")
for p in fme.polygons:
    for li in p.loop_indices:
        vi = fme.loops[li].vertex_index; fuv.data[li].uv = ((vi % (NA + 1)) / NA, (vi // (NA + 1)) / NZ)
    p.use_smooth = True
attach(face, "Head_01")

# ---------- materials: sheet -> Emission (flat, unlit), Principled wired for export ----------
def sheet_mat(name, image, mode=None):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree: mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if mode:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader"); fac = tex.outputs["Alpha"]
        if mode == "clip":                                     # alpha clip at 0.5: outlines stay sharp
            gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
            nt.links.new(fac, gt.inputs[0]); fac = gt.outputs[0]
        nt.links.new(fac, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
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
mat = sheet_mat("Sword_Sheet", img); amat = sheet_mat("Sword_Sheet_Alpha", aimg, "clip")
himg = bpy.data.images.load(hair_png); himg.pack(); hmat = sheet_mat("Sword_Hair", himg)
fimg = bpy.data.images.load(face_png); fimg.pack(); fmat = sheet_mat("Sword_Face", fimg, "blend")
ALPHA = set(o.name for o in TAILS) | set(o.name for o in PAUL if "Fringe" in o.name or "Fins" in o.name)
for n, ob in O.items():
    ob.data.materials.clear(); ob.data.materials.append(hmat if n == "Hair" else (amat if n in ALPHA else mat)); ob.visible_shadow = False
face.data.materials.append(fmat); face.visible_shadow = False
for n in ALPHA:                                                # thin, two-sided, same alpha on both faces
    solidify(O[n], 0.02 if n.startswith("Tail") else 0.012)
for ob in list(O.values()) + [face]:                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)

skin = flat("Skin_Plain", SKIN_RGB); red = flat("Under_Red", RED_RGB); glove = flat("Glove_Black", GLOVE_RGB)
for ob in (BODY, HEAD):
    base = len(ob.data.materials)
    for m in (skin, red, glove): ob.data.materials.append(m)
    for p in ob.data.polygons:
        c = p.center
        if ob is HEAD: p.material_index = base
        elif abs(c.x) > 0.95 and c.z < 0.5: p.material_index = base + 2      # hands: black gloves (under the gauntlets)
        else: p.material_index = base + 1                                  # torso, upper arms, legs: red uniform
    ob.visible_shadow = False
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = BODY.data.materials.find("Under_Red")

sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_swordswoman.blend")
print("BUILT", sorted(O))
