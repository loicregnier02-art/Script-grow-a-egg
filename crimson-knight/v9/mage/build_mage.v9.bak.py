# Mage d'ombre (shadow mage) on the standard R6, Ominia method: Cel Paint cloth shapes + the clothing sheet
# (references/clothing-sheet.png, made with Higgsfield from the photo + the skill's templates) projected panel by panel.
# Long open navy coat (Luffy open-front technique, lengthened to the calf and opened below the waist), white tee,
# slim dark trousers, modelled high-top sneakers (Izuku add_shoes technique), modelled hair textured from the
# sheet's dark lining strip, painted face decal.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_mage.py   (needs Blender 5.2: the skill's .blend files are 5.x)
import bpy, bmesh, math, sys, os, random, subprocess, numpy as np
from mathutils import Matrix, Vector
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
KIT = os.path.expanduser("~/.claude/skills/roblox-game-studio/scripts")   # hair + face decal generators (same skill: rbx_hair, decals.py)
SRC = SKILL + "assets/naruto_cel_paint.blend"
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico: ico.hide_render = True; ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
W, H = 1536, 1024
# panel boxes (x0, y0, x1, y1), connected components on the sheet (panels.py). "A" = screen-left drawing.
PNL = {
    "sleeve_A": (6, 13, 159, 477), "coat_A": (163, 12, 388, 487), "tee": (402, 13, 726, 409), "coat_B": (740, 12, 965, 487),
    "coat_back": (977, 11, 1374, 490), "sleeve_B": (1377, 13, 1530, 477),
    "pants_front": (5, 498, 283, 1012), "pants_back": (300, 498, 619, 1012), "pants_side_A": (633, 498, 788, 1008),
    "pants_side_B": (804, 498, 959, 1008), "lining": (981, 497, 1077, 1008), "collar": (1132, 528, 1498, 625),
}
SLEEVE_NAVY = 0.31     # sleeve panels: bottom 31% is the bare forearm, the cloth starts above it (colour rows)
PATCH = {"coatlight": (186, 20), "coat": (308, 228), "coatdark": (170, 104), "navy": (1118, 722), "grey": (1195, 722), "grey2": (1118, 662), "white": (1138, 754), "tread": (1100, 804),
         "lace": (1232, 672), "dark": (1105, 740), "skin": (52, 352), "lining": (1013, 865), "pants": (150, 800)}
SKIN_RGB = (255, 214, 182); TEE_RGB = (245, 253, 255); PANTS_RGB = (34, 26, 28); LINING_RGB = (28, 29, 47)

def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

def patch_uv(name, k):
    px, py = PATCH[name]; return ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)

def lin(val, lo, hi): return (val - lo) / (hi - lo)

# ---------- clothing shapes from the Cel Paint model ----------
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
for o in [o for o in bpy.data.objects if o.name in ("r6Rig", "rig") and not o.users_collection]: bpy.data.objects.remove(o)
O = {o.name: o for o in dst.objects}

def pull_in(x, xmax, top):
    ax = abs(x)
    return x if ax <= 0.85 else math.copysign(0.85 + (ax - 0.85) * (xmax - 0.85) / (top - 0.85), x)

# ---------- long open coat ----------
HEM = -1.45; OPEN = 0.50; WAIST = 0.0
J = O["Cloth_Jacket"]
for v in J.data.vertices:                                   # lengthen: everything under z 0.45 stretched down to the calf
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * ((0.45 - HEM) / (0.45 + 0.42))
JX = max(abs(v.co.x) for v in J.data.vertices)
for v in J.data.vertices:
    k = min(max((0.75 - v.co.z) / 0.3, 0.0), 1.0)           # out of the hanging hands (Luffy pull_in), then flare below them
    if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.03, JX) - v.co.x) * k
    if v.co.z < -0.1:
        t = (-0.1 - v.co.z) / (-0.1 - HEM); v.co.x *= 1 + 0.20 * t; v.co.y *= 1 + 0.22 * t
    if v.co.y < -0.53 and v.co.z >= WAIST - 0.05:           # tee between the lapels: pushed back near the torso
        k = min(max((OPEN + 0.06 - abs(v.co.x)) / 0.12, 0.0), 1.0)
        v.co.y = v.co.y + (-0.53 - v.co.y) * k
bm = bmesh.new(); bm.from_mesh(J.data)                       # open below the waist: the trousers show between the coat halves
dead = [f for f in bm.faces if f.calc_center_median().z < WAIST + 0.06 and abs(f.calc_center_median().x) < OPEN and f.calc_center_median().y < -0.25]
bmesh.ops.delete(bm, geom=dead, context='FACES')
for v in bm.verts:                                           # tee hem: a straight edge just above the trouser waist (no hanging tab)
    if abs(v.co.x) < OPEN - 0.02 and v.co.y < -0.4 and v.co.z < WAIST + 0.06: v.co.z = WAIST + 0.06
bm.to_mesh(J.data); bm.free()

# sleeves: pushed up just below the elbow (bottom z 0.78), the cuff bunched a little wider
for n, cx in (("Cloth_Sleeve_Left", 1.5), ("Cloth_Sleeve_Right", -1.5)):
    for v in O[n].data.vertices:
        if v.co.z < 2.0: v.co.z = 2.0 - (2.0 - v.co.z) * (1.22 / 1.78)
        if v.co.z < 1.1:
            f = 1 + 0.10 * (1.1 - v.co.z) / 0.32
            v.co.x = cx + (v.co.x - cx) * f; v.co.y *= f

# slim trousers down to the sneaker tops, slightly gathered at the ankle
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    for v in O[n].data.vertices:
        s = 0.92 if v.co.z < -0.35 else 0.92 + 0.08 * min((v.co.z + 0.35) / 0.3, 1.0)
        if v.co.z < -1.3: s -= 0.03
        v.co.x = cx + (v.co.x - cx) * s; v.co.y *= s
PX = max(abs(v.co.x) for n in ("Cloth_Pants_Left", "Cloth_Pants_Right") for v in O[n].data.vertices)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"):
    for v in O[n].data.vertices:
        k = min(max((v.co.z + 0.3) / 0.25, 0.0), 1.0)
        if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.0, PX) - v.co.x) * k

# tee neckline: the Cel Paint collar squashed into a low crew neck under the chin (mouth stays visible)
col = O["Cloth_Collar"]; zs = [v.co.z for v in col.data.vertices]; z0, z1 = min(zs), max(zs)
for v in col.data.vertices:
    v.co.z = 1.95 + (v.co.z - z0) * (0.06 / (z1 - z0)); v.co.x *= 0.9; v.co.y *= 0.9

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
        s = side_of(p.normal); pc = p.center; uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2])
                if s == "front" or (s == "top" and pc.y < -0.2 and abs(pc.x) < OPEN):
                    if pc.x < -OPEN: uv = uv_in("coat_A", lin(co.x, lo[0], -OPEN), v)
                    elif pc.x > OPEN: uv = uv_in("coat_B", lin(co.x, OPEN, hi[0]), v)
                    else: uv = uv_in("tee", lin(co.x, -OPEN, OPEN), 0.16 + 0.84 * lin(co.z, WAIST, hi[2]) if s == "front" else 0.97)   # above the drawn round hem
                elif s == "top": uv = uv_in("coat_back", 1 - lin(co.x, lo[0], hi[0]), 0.86 + 0.1 * lin(co.y, lo[1], hi[1]))
                elif s == "back": uv = uv_in("coat_back", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "bottom": uv = uv_in("coat_back", 1 - lin(co.x, lo[0], hi[0]), 0.01)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("coat_back", 0.08 * t if s == "px" else 1 - 0.08 * t, v)
            elif name.startswith("Cloth_Sleeve"):
                v = SLEEVE_NAVY + (1 - SLEEVE_NAVY) * lin(co.z, lo[2], hi[2]); pnl = "sleeve_B" if left else "sleeve_A"
                if s in ("front", "bottom"): uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in(pnl, 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), 0.88 + 0.1 * lin(co.y, lo[1], hi[1]))
                else: uv = uv_in(pnl, 0.25 + 0.5 * lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                plo, phi = bbox(["Cloth_Pants_Left", "Cloth_Pants_Right"])
                v = lin(co.z, plo[2], phi[2] + 0.04)
                if s in ("front", "top", "bottom"): uv = uv_in("pants_front", lin(co.x, plo[0], phi[0]), v)
                elif s == "back": uv = uv_in("pants_back", 1 - lin(co.x, plo[0], phi[0]), v)
                elif (s == "px") == left: uv = uv_in("pants_side_B" if left else "pants_side_A", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("pants_side_A" if left else "pants_side_B", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            elif name == "Cloth_Collar":
                u = (math.atan2(co.x, -co.y) + math.pi) / (2 * math.pi); uv = uv_in("collar", u, lin(co.z, lo[2], hi[2]))
            uvs.append(uv)
        if name == "Cloth_Collar":
            us = [a[0] for a in uvs]
            if max(us) - min(us) > 0.1: uvs = [(min(us), a[1]) for a in uvs]
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
for n in TAKE: map_piece(n)
for ob in O.values():
    for u in [u for u in ob.data.uv_layers if u.name != "SheetUV"]: ob.data.uv_layers.remove(u)
    ob.data.uv_layers["SheetUV"].active = True; ob.data.uv_layers["SheetUV"].active_render = True

# ---------- generic helpers for modelled parts on one sheet patch ----------
def attach(ob, group):
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.vertex_groups.new(name=group).add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False

def part(name, verts, faces, group, colour, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="SheetUV")
    for k, l in enumerate(uv.data): l.uv = patch_uv(colour, k)
    for p in me.polygons: p.use_smooth = smooth
    if bevel: m = ob.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    attach(ob, group); O[name] = ob; return ob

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

# ---------- sneakers: modelled high-tops (Izuku add_shoes), colours from the sheet's own sneaker drawing ----------
SPLIT = 0.03
SOLE = [(-0.79, 0.30, -2.0, -1.93), (-0.75, 0.45, -2.0, -1.93), (-0.64, 0.50, -2.0, -1.93), (0.52, 0.50, -2.0, -1.93), (0.60, 0.40, -2.0, -1.93)]
TREAD = [(y, hw - 0.015, -2.03, -2.0) for y, hw, _, _ in SOLE]
UPPER = [(-0.76, 0.28, -1.93, -1.87), (-0.72, 0.43, -1.93, -1.82), (-0.63, 0.48, -1.93, -1.78), (-0.53, 0.485, -1.93, -1.74),
         (-0.515, 0.485, -1.93, -1.50), (0.48, 0.485, -1.93, -1.50), (0.55, 0.45, -1.93, -1.52), (0.585, 0.36, -1.93, -1.58)]
TOECAP = [(y, hw + 0.008, zb, min(zt, -1.80) + 0.006) for y, hw, zb, zt in UPPER[:4]]           # grey toe box
COLLAR = [(-0.53, 0.497, -1.62, -1.50), (0.49, 0.497, -1.62, -1.50), (0.56, 0.46, -1.62, -1.52)]   # grey ankle collar
HEEL = [(0.20, 0.497, -1.93, -1.64), (0.49, 0.497, -1.93, -1.64), (0.56, 0.46, -1.93, -1.66)]        # dark navy heel panel
for side, xc in (("Left", 0.5), ("Right", -0.5)):
    xc = xc + SPLIT * (1 if xc > 0 else -1); grp = "Left Leg_04" if side == "Left" else "Right Leg_05"
    part(f"Shoe_{side}_Sole", *shift(loft(SOLE), xc), grp, "white", 0.03)
    part(f"Shoe_{side}_Tread", *shift(loft(TREAD), xc), grp, "tread", 0.012)
    part(f"Shoe_{side}_Upper", *shift(loft(UPPER), xc), grp, "navy", 0.05)
    part(f"Shoe_{side}_Toe", *shift(loft(TOECAP), xc), grp, "grey", 0.02)
    part(f"Shoe_{side}_Collar", *shift(loft(COLLAR), xc), grp, "grey2", 0.02)
    part(f"Shoe_{side}_Heel", *shift(loft(HEEL), xc), grp, "dark", 0.015)
    for i in range(3):                                   # crossed grey laces up the tongue
        z = -1.76 + i * 0.065
        for sgn in (1, -1):
            c = [(-0.14, z - 0.02 * sgn), (0.14, z + 0.02 * sgn)]
            vs = [(x + dx + xc, y, zz + dz) for (x, zz) in c for y in (-0.545, -0.52) for dx, dz in ((0, -0.01), (0, 0.01))]
            fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            part(f"Shoe_{side}_Lace{i}{'a' if sgn > 0 else 'b'}", vs, fs, grp, "lace")
part("Pants_Gusset", *loft([(-0.53, 0.16, -0.35, 0.09), (0.45, 0.16, -0.35, 0.09)]), "Torso_00", "pants")   # fills the fly gap between the two trouser legs
for _side, _dx, _grp in (("L", 0.0275, "Left Leg_04"), ("R", -0.0275, "Right Leg_05")):   # one half per leg: it must follow the leg when it swings (fiche limb test)
    part(f"Shoe_SplitShade{_side}", *shift(loft([(-0.515, 0.0275, -2.0, -1.55), (0.515, 0.0275, -2.0, -1.55)]), _dx), _grp, "dark")

# ---------- hair: messy black-navy anime hair (earlier skill's generator), UVs on the sheet's dark lining strip ----------
sys.path.insert(0, os.path.join(KIT, "blender"))
from rbx_hair import hair_mat, hairdo, lock
hm = hair_mat("hair_tmp", "#262838")
pieces = hairdo("hair", hm, style="messy", seed=7, volume=1.18, length=.68, fringe=True, detail=1.9)   # dense: fiche magenta check
rr = random.Random(21)
def bez(p0, p1, p2, n=10):
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in (i / (n - 1) for i in range(n))]
for k, x in enumerate((-.38, -.12, .14, .38)):        # wide forked fringe locks falling between the eyes (no thin spikes)
    p0 = Vector((x, -.5, 5.15)); p1 = Vector((x * 1.05 + .04, -.74, 4.98)); p2 = Vector((x * .9 + .1 * (k % 2), -.7, rr.uniform(4.68, 4.8)))
    pieces.append(lock(f"fringe{k}", bez(p0, p1, p2), rr.uniform(.3, .36), hm, thick=.45, grooves=3, groove=.3, fork=.22, tip_w=.3, lod=160))
def sph(az, el, r=1.0):                              # point just outside the scalp support (radii .84/.88/.8 around the head)
    az, el = math.radians(az), math.radians(el)
    return Vector((math.sin(az) * math.cos(el) * .86 * r, -math.cos(az) * math.cos(el) * .9 * r, 4.5 + math.sin(el) * .82 * r))
covers = [("temple", sg * a0, e0, sg * a1, e1, sg * a2, e2, .38) for sg in (1, -1) for a0, e0, a1, e1, a2, e2 in ((48, 42, 66, 18, 72, -12), (62, 50, 85, 25, 92, -8))]
covers += [("crown", 180 + d, 82, 180 + d * 1.4, 50, 180 + d * 1.6, 18, .46) for d in (-35, -12, 12, 35)]
covers += [("nape", 180 + d, 25, 180 + d * 1.1, -5, 180 + d * 1.15, -32, .42) for d in (-75, -50, -25, 0, 25, 50, 75)]
covers += [("top", 0, 89, 180, 70, 180, 40, .5), ("top", 30, 80, 150, 55, 160, 25, .46)]
covers += [("fore", d, 72, d * 1.2, 42, d * 1.3, 20, .4) for d in (-8, 8)]             # round 2: parting gap above the forehead
covers += [("crown2", 180 + d, 68, 180 + d * 1.2, 42, 180 + d * 1.3, 12, .44) for d in (-28, 0, 28)]
covers += [("crown3", 180 + d, 86, 180 + d * 1.5, 60, 180 + d * 1.8, 30, .46) for d in (-20, 20)]   # round 3: crown whorl
covers += [("nape2", 180 + d, 14, 180 + d * 1.05, -10, 180 + d * 1.1, -30, .4) for d in (-40, -14, 14, 40)]
for k, (nm, a0, e0, a1, e1, a2, e2, w) in enumerate(covers):   # cover locks where the magenta check showed scalp
    pieces.append(lock(f"{nm}{k}", bez(sph(a0, e0, 1.03 if nm[-1] in '23' else 1.0), sph(a1, e1, 1.06 if nm[-1] in '23' else 1.04), sph(a2, e2, 1.04 if nm[-1] in '23' else 1.02)), w, hm, thick=.4, grooves=3, fork=.22, tip_w=.3, lod=160))
MAGENTA = os.environ.get("MAGENTA")                 # fiche hair check: show the scalp support in magenta
dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
for ob in pieces:                                    # bake every modifier and join into one mesh in head space (z - 2)
    if ob.type != 'MESH': continue
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(ob.matrix_world)
    if me.uv_layers:                                 # each lock's strip UVs (U across, V root->tip in studs) -> painted hair strip
        vmax = max([l.uv[1] for l in me.uv_layers[0].data] + [1e-3])
        for l in me.uv_layers[0].data: l.uv = (0.04 + 0.92 * (l.uv[0] % 1.0), 1 - min(max(l.uv[1] / vmax, 0), 1) * 0.97)
        me.uv_layers[0].name = "SheetUV"
    else:
        me.uv_layers.new(name="SheetUV")
    if "scalp" in ob.name:                           # tuck the support in at the temples (magenta check): skin shows beside the face
        sb = bmesh.new(); sb.from_mesh(me)
        bmesh.ops.delete(sb, geom=[f for f in sb.faces if (f.calc_center_median().y < -0.28 and f.calc_center_median().z < 4.98) or (f.calc_center_median().y < 0.35 and f.calc_center_median().z < 4.85) or (f.calc_center_median().y < 0.62 and f.calc_center_median().z < 4.78) or (f.calc_center_median().y < -0.42 and f.calc_center_median().z < 5.08)], context='FACES')
        sb.to_mesh(me); sb.free()
    if MAGENTA and "scalp" in ob.name:
        sme = me; continue
    bm.from_mesh(me); bpy.data.meshes.remove(me)
for ob in pieces: bpy.data.objects.remove(ob)
bmesh.ops.translate(bm, vec=(0, 0, -2.0), verts=bm.verts)
hme = bpy.data.meshes.new("Hair"); bm.to_mesh(hme); bm.free()
hair = bpy.data.objects.new("Hair", hme); bpy.context.scene.collection.objects.link(hair)
for u in [u for u in hme.uv_layers if u.name != "SheetUV"]: hme.uv_layers.remove(u)
for p in hme.polygons: p.use_smooth = True
attach(hair, "Head_01"); O["Hair"] = hair
if MAGENTA:
    sme.transform(Matrix.Translation((0, 0, -2.0))); sc_ob = bpy.data.objects.new("ScalpCheck", sme)
    bpy.context.scene.collection.objects.link(sc_ob); attach(sc_ob, "Head_01")

# ---------- modelled coat edges (fiche: edges that cast a shadow or change the outline get real thickness) ----------
JV = np.array([v.co[:] for v in J.data.vertices])
def coat_y(x, z):                                    # front surface of the coat near (x, z)
    m = (np.abs(JV[:, 0] - x) < 0.09) & (np.abs(JV[:, 2] - z) < 0.12)
    return float(JV[m, 1].min()) if m.any() else -0.6
for sgn in (1, -1):                                  # lapels: turned-back strips along the open front, wide at the chest
    zs_ = [0.16 + i * (1.8 / 9) for i in range(10)]; vs, fs = [], []
    for z in zs_:
        w = 0.05 + 0.2 * ((z - 0.16) / 1.8) ** 1.6; x0 = sgn * (OPEN + 0.01); x1 = sgn * (OPEN + 0.01 + w)
        y = min(coat_y(x0 + sgn * .1, z), -0.53) - 0.012
        vs += [(x0, y - 0.055, z), (x1, y - 0.04, z), (x1, y, z), (x0, y, z)]
    for i in range(len(zs_) - 1):
        a_, b_ = 4 * i, 4 * i + 4
        for k in range(4): fs.append((a_ + k, a_ + (k + 1) % 4, b_ + (k + 1) % 4, b_ + k))
    fs += [(3, 2, 1, 0), (len(vs) - 4, len(vs) - 3, len(vs) - 2, len(vs) - 1)]
    part(f"Coat_Lapel{'L' if sgn > 0 else 'R'}", vs, fs, "Torso_00", "coatlight", 0.012)
cv, cf = [], []; NA = 14                             # back collar standing behind the neck (open at the front)
for j, (z, rx, ry) in enumerate(((1.97, .8, .6), (2.12, .83, .64), (2.24, .87, .68))):
    for i in range(NA + 1):
        a_ = math.radians(55 + 250 * i / NA); cv.append((math.sin(a_) * rx, -math.cos(a_) * ry, z))
for j in range(2):
    for i in range(NA): cf.append((j * (NA + 1) + i, j * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i))
colr = part("Coat_Collar", cv, cf, "Torso_00", "coat", 0, smooth=True)
so = colr.modifiers.new("Solidify", 'SOLIDIFY'); so.thickness = 0.05; colr.modifiers.move(len(colr.modifiers) - 1, 0)
for side, cx in (("Left", 1.5), ("Right", -1.5)):    # rolled cuffs at the pushed-up sleeve ends
    SV = np.array([v.co[:] for v in O[f"Cloth_Sleeve_{side}"].data.vertices]); zb = SV[:, 2].min()
    low = SV[SV[:, 2] < zb + 0.12]; hx_ = np.abs(low[:, 0] - cx).max() + 0.025; hy_ = np.abs(low[:, 1]).max() + 0.025
    vs, fs = loft([(-hy_, hx_, zb - 0.02, zb + 0.11), (hy_, hx_, zb - 0.02, zb + 0.11)])
    part(f"Sleeve_Cuff_{side}", [(x + cx, y, z) for x, y, z in vs], fs, "Left Arm_02" if side == "Left" else "Right Arm_03", "coatdark", 0.03)

# ---------- face: painted decal on a thin curved shell in front of the round head ----------
face_png = D + "references/face.png"
if not os.path.exists(face_png):
    subprocess.run(["python3", "-I", os.path.join(KIT, "tools", "decals.py"), "face", face_png, "--eyes", "sharp",
                    "--iris", "#4a5a8c", "--brows", "calm", "--mouth", "line"], check=True)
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
img = bpy.data.images.load(D + "references/clothing-sheet-padded.png"); img.pack()
def sheet_mat(name, image, alpha=False):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree if mat.node_tree else None
    if nt is None: mat.use_nodes = True; nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if alpha:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
        mat.blend_method = 'BLEND' if hasattr(mat, "blend_method") else None
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat
mat = sheet_mat("Mage_Sheet", img)
def flat(name, rgb):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree
    c = tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
    m.diffuse_color = c; nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m
lining = flat("Coat_Lining", LINING_RGB)
himg = bpy.data.images.load(D + "references/hair_strip.png"); himg.pack(); hmat = sheet_mat("Mage_Hair", himg)
for n, ob in O.items():
    ob.data.materials.clear(); ob.data.materials.append(hmat if n == "Hair" else mat); ob.visible_shadow = False
if MAGENTA: sc_ob.data.materials.clear(); sc_ob.data.materials.append(flat("Magenta_Check", (255, 0, 255)))
# the coat has a real thickness and a dark lining inside (seen through the open front and from below)
sol = J.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.035; sol.offset = -1; sol.material_offset = 1; sol.material_offset_rim = 1
J.data.materials.append(lining)
for md in [m for m in J.modifiers if m.type == 'ARMATURE']: J.modifiers.move(list(J.modifiers).index(md), len(J.modifiers) - 1)
fimg = bpy.data.images.load(face_png); fimg.pack(); face.data.materials.append(sheet_mat("Mage_Face", fimg, alpha=True))

skin = flat("Skin_Plain", SKIN_RGB); tee = flat("Under_Tee", TEE_RGB); pants = flat("Under_Pants", PANTS_RGB)
for ob in (BODY, HEAD):
    base = len(ob.data.materials)
    for m in (skin, tee, pants): ob.data.materials.append(m)
    for p in ob.data.polygons:
        c = p.center
        if ob is BODY and abs(c.x) < 1.0 and c.z > -0.05: p.material_index = base + 1      # torso under the coat
        elif ob is BODY and c.z < 0.0 and abs(c.x) < 1.0: p.material_index = base + 2      # legs under the trousers
        else: p.material_index = base                                                     # arms, hands, head
    ob.visible_shadow = False
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = BODY.data.materials.find("Skin_Plain")
g = BODY.vertex_groups.new(name="RoundHands"); g.add([v.index for v in BODY.data.vertices if abs(v.co.x) > 0.99 and v.co.z < 0.35], 1.0, 'REPLACE')
b = BODY.modifiers.new("RoundHands", 'BEVEL'); b.width = 0.09; b.segments = 3; b.limit_method = 'VGROUP'; b.vertex_group = "RoundHands"
BODY.modifiers.move(len(BODY.modifiers) - 1, 0)

sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + ("r6_mage_magenta.blend" if MAGENTA else "r6_mage.blend"))
print("BUILT", sorted(O))
