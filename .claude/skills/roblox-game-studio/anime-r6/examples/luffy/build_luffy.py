# Luffy-style straw-hat pirate on the standard R6 (Ominia sheet-panel projection, same method as build_izuku.py).
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0. Front view: screen-right = +X (character's left).
# Run: blender -b --factory-startup --python build_luffy.py
import bpy, bmesh, math, numpy as np
from mathutils import Matrix, Vector
import os
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"   # project folder: this script sits in it
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-game-studio/anime-r6")).replace("\\", "/") + "/"
SRC = SKILL + "assets/naruto_cel_paint.blend"
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico: ico.hide_render = True; ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
W, H = 1536, 1024
# panel boxes (x0, y0, x1, y1) measured on references/clothing-sheet.png (connected components + colour rows)
PNL = {
    "shirt_R": (192, 15, 357, 408), "chest": (324, 56, 560, 410), "shirt_L": (529, 15, 692, 409), "shirt_back": (713, 15, 1117, 405),
    "sleeve_R": (7, 37, 191, 391), "sleeve_L": (1124, 37, 1309, 391),
    "pants_side_R": (30, 440, 210, 752), "pants_front": (225, 440, 570, 795), "pants_back": (579, 441, 904, 795), "pants_side_L": (916, 440, 1093, 752),
    "sash_band": (1130, 440, 1365, 512), "sash_knot": (1368, 432, 1452, 512), "sash_tail": (1368, 515, 1512, 712),
    "fur": (1112, 547, 1345, 608), "sole_R": (1107, 834, 1309, 944), "sole_L": (1316, 834, 1516, 944),
}
PATCH = {"strap": (1259, 760), "tan": (1233, 786), "sole": (1185, 870)}   # flattest 6x6 px spots (patches.py)
SKIN_RGB = (244, 182, 136)

def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v   # skip the drawing's dark outline at panel edges (Izuku seam fix)
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

def patch_uv(name, k):
    px, py = PATCH[name]; return ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)

def lin(val, lo, hi): return (val - lo) / (hi - lo)

# ---------- clothing shapes from the Cel Paint model ----------
TAKE = ["Cloth_Jacket", "Cloth_Sleeve_Left", "Cloth_Sleeve_Right", "Cloth_Pants_Left", "Cloth_Pants_Right"]
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = list(TAKE)   # copy: Blender fills this list with the loaded objects in place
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

# shirt: hem up to 0.08 (the sash covers it), and the open front: chest between the lapels pushed back near the torso
HEM = 0.08; OPEN = 0.47                      # half-width of the opening, studs (sheet: halves 165 px, chest 236 px)
for v in O["Cloth_Jacket"].data.vertices:
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * ((0.45 - HEM) / (0.45 + 0.48))
    if v.co.y < -0.53:
        k = min(max((OPEN + 0.06 - abs(v.co.x)) / 0.12, 0.0), 1.0)   # 1 inside the opening, 0 under the shirt halves
        v.co.y = v.co.y + (-0.53 - v.co.y) * k

def pull_in(x, xmax, top):   # sides past 0.85 squeezed so the widest point (top) lands at xmax: keeps cloth out of the hands
    ax = abs(x)
    return x if ax <= 0.85 else math.copysign(0.85 + (ax - 0.85) * (xmax - 0.85) / (top - 0.85), x)
JX = max(abs(v.co.x) for v in O["Cloth_Jacket"].data.vertices)
for v in O["Cloth_Jacket"].data.vertices:   # hem at hand height (join sweep 10/11/13): blend to torso width below z 0.7
    k = min(max((0.7 - v.co.z) / 0.3, 0.0), 1.0)
    if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.02, JX) - v.co.x) * k

# sleeves: short, ending at the elbow (z 1.0) and flared like the sheet's ruffled cuff
for n, cx in (("Cloth_Sleeve_Left", 1.5), ("Cloth_Sleeve_Right", -1.5)):
    for v in O[n].data.vertices:
        if v.co.z < 2.0: v.co.z = 2.0 - (2.0 - v.co.z) * (1.0 / 1.8)
        if v.co.z < 1.45:
            f = 1 + 0.30 * (1.45 - v.co.z) / 0.45
            v.co.x = cx + (v.co.x - cx) * f; v.co.y *= f

# shorts: knee length (bottom -1.12), a little looser at the hem
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    for v in O[n].data.vertices:
        v.co.z = 0.05 + (v.co.z - 0.05) * (1.17 / 1.67)
        if v.co.z < -0.6:
            f = 1 + 0.06 * (-0.6 - v.co.z) / 0.52
            v.co.x = cx + (v.co.x - cx) * f; v.co.y *= f
PX = max(abs(v.co.x) for n in ("Cloth_Pants_Left", "Cloth_Pants_Right") for v in O[n].data.vertices)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"):   # waist cut through the arm bottoms (sweep 15/18): torso width above z -0.3
    for v in O[n].data.vertices:
        k = min(max((v.co.z + 0.3) / 0.25, 0.0), 1.0)
        if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.0, PX) - v.co.x) * k

# ---------- ring pieces (sash, fur cuffs) built on the measured cloth radius per angle ----------
NB = 48
def radius_profile(obs, zlo, zhi, cx):
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in obs])
    P = P[(P[:, 2] > zlo) & (P[:, 2] < zhi)]
    ang = np.arctan2(P[:, 1], P[:, 0] - cx); rad = np.hypot(P[:, 0] - cx, P[:, 1])
    bins = np.linspace(-np.pi, np.pi, NB + 1); idx = np.clip(np.digitize(ang, bins) - 1, 0, NB - 1)
    r = np.array([rad[idx == i].max() if np.any(idx == i) else np.nan for i in range(NB)])
    ok = ~np.isnan(r); return np.interp(np.arange(NB), np.arange(NB)[ok], r[ok])

def box_radius(half):   # radius of a square leg/torso box at each bin angle
    a = np.linspace(-np.pi, np.pi, NB + 1)[:-1] + np.pi / NB
    return half / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a)))

def ring_piece(name, cx, rings, group, panel):
    """rings: list of (z, radius array). u = angle around (front = 0.5), v = height."""
    bm = bmesh.new(); vs = []
    a = np.linspace(-np.pi, np.pi, NB + 1)[:-1] + np.pi / NB
    for z, r in rings: vs.append([bm.verts.new((cx + math.cos(a[i]) * r[i], math.sin(a[i]) * r[i], z)) for i in range(NB)])
    for p, q in zip(vs, vs[1:]):
        for i in range(NB): bm.faces.new((p[i], p[(i + 1) % NB], q[(i + 1) % NB], q[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.parent = ARM; ob.matrix_parent_inverse.identity()
    ob.vertex_groups.new(name=group).add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    zs = [z for z, _ in rings]; zlo, zhi = min(zs), max(zs)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = (math.atan2(co.x - cx, -co.y) + math.pi) / (2 * math.pi)
            uvs.append([u, lin(co.z, zlo, zhi)])
        us = [x[0] for x in uvs]
        if max(us) - min(us) > 0.5: uvs = [[x[0] + (1 if x[0] < 0.5 else 0), x[1]] for x in uvs]   # seam at the back
        for li, (u, v) in zip(p.loop_indices, uvs):
            u = u % 1.0001
            uvl.data[li].uv = uv_in(panel, (u * 3) % 1.0 if panel == "fur" else u, v)   # the fur strip repeats 3x around the leg
    ob.modifiers.new("Subdivision", 'SUBSURF').levels = 1; ob.modifiers["Subdivision"].render_levels = 1
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM
    for p in me.polygons: p.use_smooth = True
    O[name] = ob; return ob

# fur cuffs: tucked into the shorts hem at the top, closing onto the leg box at the bottom
for side, cx, grp in (("Left", 0.5, "Left Leg_04"), ("Right", -0.5, "Right Leg_05")):
    pr = radius_profile([O[f"Cloth_Pants_{side}"]], -1.15, -0.95, cx); lb = box_radius(0.5)
    ring_piece(f"Fur_Cuff_{side}", cx, [(-0.98, pr - 0.03), (-1.05, pr + 0.06), (-1.17, pr + 0.10), (-1.29, pr + 0.07),
                                         (-1.36, np.maximum(lb + 0.03, pr - 0.05)), (-1.37, lb + 0.01)], grp, "fur")

# sash: around the shirt hem and the shorts top
wr = np.maximum(radius_profile([O["Cloth_Jacket"]], 0.0, 0.32, 0.0), radius_profile([O["Cloth_Pants_Left"], O["Cloth_Pants_Right"]], -0.15, 0.06, 0.0))
sash = ring_piece("Sash", 0.0, [(0.31, wr - 0.01), (0.28, wr + 0.05), (0.04, wr + 0.06), (-0.09, wr + 0.04), (-0.12, wr - 0.01)], "Torso_00", "sash_band")
SX = max(abs(v.co.x) for v in sash.data.vertices)
for v in sash.data.vertices: v.co.x = pull_in(v.co.x, 1.06, SX)   # was x +-1.34, cutting into the arms

# knot + hanging tail on his left front (+X, -Y), as in the photo
AZ = math.radians(40); d = Vector((math.sin(AZ), -math.cos(AZ), 0))
ai = int(((math.atan2(d.y, d.x) + math.pi) / (2 * math.pi)) * NB) % NB; rk = wr[ai] + 0.06
def textured_mesh(name, verts, faces, panel, uvfun, group, subsurf=1, solid=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        for li in p.loop_indices:
            uvl.data[li].uv = uv_in(panel, *uvfun(me.vertices[me.loops[li].vertex_index].co))
        p.use_smooth = True
    ob.parent = ARM; ob.matrix_parent_inverse.identity()
    ob.vertex_groups.new(name=group).add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    if solid: s = ob.modifiers.new("Solidify", 'SOLIDIFY'); s.thickness = solid; s.offset = -1
    if subsurf: m = ob.modifiers.new("Subdivision", 'SUBSURF'); m.levels = subsurf; m.render_levels = subsurf
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM
    O[name] = ob; return ob

kc = d * rk + Vector((0, 0, 0.11)); side = Vector((d.y * -1, d.x, 0)).normalized()   # side = tangent, pointing toward +X-ish
if side.x < 0: side = -side
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
kv = [(kc + side * (v.co.x * 0.17) + d * (v.co.y * 0.09) + Vector((0, 0, v.co.z * 0.15)))[:] for v in bm.verts]
kf = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
kmin = [min(c[i] for c in kv) for i in range(3)]; kmax = [max(c[i] for c in kv) for i in range(3)]
textured_mesh("Sash_Knot", kv, kf, "sash_knot", lambda co: ((co - kc).dot(side) / 0.34 + 0.5, (co.z - kmin[2]) / (kmax[2] - kmin[2])), "Torso_00")
# tail: 4 x 7 grid hanging from the knot to z -0.85, widening, drifting outward so it clears the thigh
R, C = 8, 4; tv = []
for i in range(R):
    t = i / (R - 1); z = 0.05 - t * 0.90; wdt = 0.30 + 0.14 * t; out = rk + 0.05 + 0.16 * t
    for j in range(C):
        s = (j / (C - 1) - 0.5) * wdt
        tv.append((d * out + side * (s + 0.04 * t) + Vector((0, 0, z)))[:])
tf = [(i * C + j, i * C + j + 1, (i + 1) * C + j + 1, (i + 1) * C + j) for i in range(R - 1) for j in range(C - 1)]
c0 = d * (rk + 0.05)
textured_mesh("Sash_Tail", tv, tf, "sash_tail",
              lambda co: (((co - c0).dot(side) + 0.22) / 0.44, (co.z + 0.85) / 0.90), "Torso_00", solid=0.03)

# ---------- UVs for the Cel Paint pieces: each face picks a sheet panel by its normal ----------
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
        s = side_of(p.normal); pc = p.center
        uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2])
                if s == "front" or (s == "top" and pc.y < -0.2 and abs(pc.x) < OPEN):
                    vv = v if s == "front" else 0.97
                    if pc.x < -OPEN: uv = uv_in("shirt_R", lin(co.x, lo[0], -OPEN), vv)       # screen-left half
                    elif pc.x > OPEN: uv = uv_in("shirt_L", lin(co.x, OPEN, hi[0]), vv)
                    else: uv = uv_in("chest", lin(co.x, -OPEN, OPEN), vv)
                elif s == "top": uv = uv_in("shirt_back", 1 - lin(co.x, lo[0], hi[0]), 0.86 + 0.1 * lin(co.y, lo[1], hi[1]))
                elif s == "back": uv = uv_in("shirt_back", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "bottom": uv = uv_in("shirt_back", 1 - lin(co.x, lo[0], hi[0]), 0.01)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("shirt_back", 0.08 * t if s == "px" else 1 - 0.08 * t, v)
            elif name.startswith("Cloth_Sleeve"):
                v = lin(co.z, lo[2], hi[2]); pnl = "sleeve_L" if left else "sleeve_R"
                if s in ("front", "bottom"): uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in(pnl, 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), 0.88 + 0.1 * lin(co.y, lo[1], hi[1]))
                else: uv = uv_in(pnl, 0.25 + 0.5 * lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                plo, phi = bbox(["Cloth_Pants_Left", "Cloth_Pants_Right"])
                v = lin(co.z, plo[2], phi[2] + 0.08)
                if s in ("front", "top", "bottom"): uv = uv_in("pants_front", lin(co.x, plo[0], phi[0]), v)
                elif s == "back": uv = uv_in("pants_back", 1 - lin(co.x, plo[0], phi[0]), v)
                elif (s == "px") == left: uv = uv_in("pants_side_L" if left else "pants_side_R", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("pants_side_R" if left else "pants_side_L", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
for n in TAKE: map_piece(n)
for ob in O.values():
    for u in [u for u in ob.data.uv_layers if u.name != "SheetUV"]: ob.data.uv_layers.remove(u)
    ob.data.uv_layers["SheetUV"].active = True; ob.data.uv_layers["SheetUV"].active_render = True

# ---------- sandals: modelled parts (sole + thong straps), never a projected picture ----------
def part(name, verts, faces, group, uvsel, bevel=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        for k, li in enumerate(p.loop_indices): uvl.data[li].uv = uvsel(p, me.vertices[me.loops[li].vertex_index].co, k)
        p.use_smooth = False
    if bevel: m = ob.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    ob.parent = ARM; ob.matrix_parent_inverse.identity()
    ob.vertex_groups.new(name=group).add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False
    O[name] = ob; return ob

def box(x0, x1, y0, y1, z0, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; return v, f

def beam(a, b, wdt, thk, normal):
    """thin strap from point a to b lying on a surface with the given outward normal."""
    a, b, n = Vector(a), Vector(b), Vector(normal).normalized(); t = (b - a).normalized(); s = t.cross(n).normalized() * wdt / 2
    q = [a - s, a + s, b + s, b - s]; v = [p[:] for p in q] + [(p + n * thk)[:] for p in q]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; return v, f

for sd, xc, grp in (("Left", 0.5, "Left Leg_04"), ("Right", -0.5, "Right Leg_05")):
    sole = "sole_L" if xc > 0 else "sole_R"
    def sole_uv(p, co, k, xc=xc, sole=sole):
        if p.normal.z < -0.5: return uv_in(sole, lin(co.y, 0.60, -0.64), lin(co.x, xc - 0.55, xc + 0.55))   # toe at the drawing's left
        return patch_uv("sole" if abs(p.normal.z) < 0.5 else "tan", k)
    part(f"Sandal_{sd}_Sole", *box(xc - 0.55, xc + 0.55, -0.64, 0.60, -2.06, -1.98), grp, sole_uv, 0.04)
    strap = lambda p, co, k: patch_uv("strap", k)
    part(f"Sandal_{sd}_Post", *box(xc - 0.03, xc + 0.03, -0.545, -0.505, -1.99, -1.93), grp, strap)
    for sgn, tag in ((1, "O"), (-1, "I")):
        ex = xc + sgn * 0.505
        part(f"Sandal_{sd}_StrapFront{tag}", *beam((xc, -0.505, -1.95), (ex - sgn * 0.03, -0.505, -1.83), 0.07, 0.03, (0, -1, 0)), grp, strap)
        part(f"Sandal_{sd}_StrapSide{tag}", *beam((ex, -0.53, -1.83), (ex, -0.08, -1.90), 0.07, 0.03, (sgn, 0, 0)), grp, strap)
        part(f"Sandal_{sd}_Anchor{tag}", *box(ex - 0.02, ex + 0.02, -0.12, -0.04, -1.99, -1.88), grp, strap)

# ---------- materials: sheet -> Emission (flat, unlit), Principled wired for export ----------
img = bpy.data.images.load(D + "references/clothing-sheet-padded.png"); img.pack()   # pad_sheet.py: no black background to bleed in
mat = bpy.data.materials.new("Luffy_Sheet"); mat.use_nodes = True
nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.extension = 'EXTEND'
nt.links.new(uvn.outputs[0], tex.inputs[0])
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
nt.links.new(em.outputs[0], out.inputs["Surface"])
for ob in O.values():
    ob.data.materials.clear(); ob.data.materials.append(mat); ob.visible_shadow = False

def flat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    c = tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
    m.diffuse_color = c; nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m
skin = flat("Skin_Plain", SKIN_RGB)
for ob in (BODY, HEAD):
    ob.data.materials.append(skin); i = len(ob.data.materials) - 1
    for p in ob.data.polygons: p.material_index = i
    ob.visible_shadow = False
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = BODY.data.materials.find("Skin_Plain")
g = BODY.vertex_groups.new(name="RoundHands"); g.add([v.index for v in BODY.data.vertices if abs(v.co.x) > 0.99 and v.co.z < 0.35], 1.0, 'REPLACE')
b = BODY.modifiers.new("RoundHands", 'BEVEL'); b.width = 0.09; b.segments = 3; b.limit_method = 'VGROUP'; b.vertex_group = "RoundHands"
BODY.modifiers.move(len(BODY.modifiers) - 1, 0)

sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_luffy.blend")
print("BUILT", sorted(O))
