# Izuku (hero suit) on the standard R6: Cel Paint clothing shapes + the ChatGPT sheet projected panel by panel.
# Rig space: studs, Z up, front -Y, torso z 0..2. Front view: screen-right = +X (character's left).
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
# sheet panels (x0, y0, x1, y1) in pixels, from connected components + split of the joined top-middle blob
PNL = {
    "sleeve_outer_R": (12, 16, 231, 468), "sleeve_front_R": (248, 7, 389, 469), "jacket_front": (395, 7, 722, 469),
    "sleeve_front_L": (728, 7, 866, 469), "jacket_back": (880, 12, 1263, 467), "sleeve_outer_L": (1273, 17, 1523, 468),
    "pants_outer_R": (13, 499, 193, 1008), "pants_inner": (208, 499, 340, 1008), "pants_front": (352, 496, 778, 1008),
    "pants_outer_L": (784, 499, 986, 1008), "belt": (1005, 491, 1523, 575),
    "shoe_toeleft": (1039, 686, 1252, 812), "shoe_toeright": (1282, 686, 1492, 812),
    "sole_L": (1031, 822, 1258, 912), "sole_R": (1276, 822, 1504, 912),
    "cuff": (1026, 922, 1253, 961), "collar": (455, 9, 665, 58),
}
def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v   # skip the drawing's outline at panel edges: it made dark seams where pieces meet
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

# the sneaker drawing is a high-top on a box-shaped boot: each column's own sole-to-top span (measured by
# flood-filling the black background, references/shoe_columns.json) is stretched over the boot height, so no
# background pixels land on the boot
import json as _json
SHOE_COLS = _json.load(open(D + "references/shoe_columns.json"))
def col_uv(img, u, vz):
    u = min(max(u, 0.0), 1.0); bot, top = SHOE_COLS[img][min(int(u * 64), 63)]
    return uv_in(img, u, bot + vz * (top - bot))


# ---------- clothing shapes from the Cel Paint model ----------
TAKE = ["Cloth_Jacket", "Cloth_Collar", "Cloth_Sleeve_Left", "Cloth_Sleeve_Right", "Cloth_Pants_Left", "Cloth_Pants_Right",
        "Cloth_AnkleWrap_Left", "Cloth_AnkleWrap_Right", "Cloth_Shoe_Left", "Cloth_Shoe_Right"]
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = TAKE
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

# Izuku's suit ends at the waist: squash the jacket below z 0.45 so its hem sits at ~0.0 (the Cel Paint jacket hangs to -0.48)
for v in O["Cloth_Jacket"].data.vertices:
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * (0.45 / (0.45 + 0.48))

# sleeves reach over the hands (the R6 arm is one tall face, so the hand can't be coloured on its own);
# the gloves drawn at the bottom of the sheet's sleeve panels become the gloves
for n in ("Cloth_Sleeve_Left", "Cloth_Sleeve_Right"):
    for v in O[n].data.vertices:
        if v.co.z < 0.7: v.co.z = 0.7 + (v.co.z - 0.7) * (0.72 / 0.5)

# ---------- belt: ring just outside the jacket hem ----------
jv = np.array([v.co[:] for v in O["Cloth_Jacket"].data.vertices]); hem = jv[(jv[:, 2] > -0.05) & (jv[:, 2] < 0.25)]
ang = np.arctan2(hem[:, 1], hem[:, 0]); rad = np.hypot(hem[:, 0], hem[:, 1])
bins = np.linspace(-np.pi, np.pi, 49); idx = np.clip(np.digitize(ang, bins) - 1, 0, 47)
rmax = np.array([rad[idx == i].max() if np.any(idx == i) else np.nan for i in range(48)])
ok = ~np.isnan(rmax); rmax = np.interp(np.arange(48), np.arange(48)[ok], rmax[ok])
bm = bmesh.new(); rings = []
for z, add in ((0.17, 0.02), (0.15, 0.05), (0.01, 0.05), (-0.01, 0.02)):
    rings.append([bm.verts.new((math.cos(bins[i] + math.pi / 48) * (rmax[i] + add), math.sin(bins[i] + math.pi / 48) * (rmax[i] + add), z)) for i in range(48)])
for a, b in zip(rings, rings[1:]):
    for i in range(48): bm.faces.new((a[i], a[(i + 1) % 48], b[(i + 1) % 48], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("Cloth_Belt"); bm.to_mesh(me); bm.free()
belt = bpy.data.objects.new("Cloth_Belt", me); bpy.context.scene.collection.objects.link(belt)
belt.parent = ARM; belt.matrix_parent_inverse.identity()
belt.vertex_groups.new(name="Torso_00").add(list(range(len(me.vertices))), 1.0, 'REPLACE')
belt.modifiers.new("Subdivision", 'SUBSURF').levels = 1; belt.modifiers["Subdivision"].render_levels = 1
belt.modifiers.new("Armature", 'ARMATURE').object = ARM
for p in me.polygons: p.use_smooth = True
O["Cloth_Belt"] = belt

# ---------- UVs: each face picks a sheet panel by its normal ----------
def bbox(names):
    P = np.concatenate([np.array([v.co[:] for v in O[n].data.vertices]) for n in names]); return P.min(0), P.max(0)

def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"

def lin(val, lo, hi): return (val - lo) / (hi - lo)

def tube_angle_uv(co, cx, cy):  # angle around the piece, front (-Y) at 0.5
    return (math.atan2(co.x - cx, -(co.y - cy)) + math.pi) / (2 * math.pi)

def map_piece(name):
    ob = O[name]; me = ob.data
    lo, hi = bbox([name]); cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    uvl = me.uv_layers.new(name="SheetUV")
    left = cx > 0
    for p in me.polygons:
        s = side_of(p.normal)
        loops = list(p.loop_indices)
        cos = [me.vertices[me.loops[li].vertex_index].co for li in loops]
        uvs = []
        for co in cos:
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2])
                if s == "front": uv = uv_in("jacket_front", lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in("jacket_front", lin(co.x, lo[0], hi[0]), 0.86 + 0.1 * lin(co.y, hi[1], lo[1]))   # shoulders: a 2D strip, not one smeared row
                elif s == "back": uv = uv_in("jacket_back", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "bottom": uv = uv_in("jacket_front", lin(co.x, lo[0], hi[0]), 0.01)
                else:  # torso sides: the outer strips of the back panel
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("jacket_back", 0.08 * t if s == "nx" else 1 - 0.08 * t, v)
            elif name.startswith("Cloth_Sleeve"):
                v = lin(co.z, lo[2], hi[2]); outer = "sleeve_outer_L" if left else "sleeve_outer_R"; front = "sleeve_front_L" if left else "sleeve_front_R"
                if s in ("front", "bottom"): uv = uv_in(front, lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in(outer, 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in(outer, lin(co.y, lo[1], hi[1]), 0.84 + 0.12 * (lin(co.x, lo[0], hi[0]) if left else lin(co.x, hi[0], lo[0])))   # shoulder cap: a 2D strip
                elif (s == "px") == left: uv = uv_in(outer, lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in(front, 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                plo, phi = bbox(["Cloth_Pants_Left", "Cloth_Pants_Right"])
                v = lin(co.z, plo[2], phi[2] + 0.22)          # the panel's belt strip lands above the pants (under the 3D belt)
                if s in ("front", "top", "bottom"): uv = uv_in("pants_front", lin(co.x, plo[0], phi[0]), v)
                elif s == "back": uv = uv_in("pants_front", 1 - lin(co.x, plo[0], phi[0]), v)   # sheet has no back panel
                elif (s == "px") == left: uv = uv_in("pants_outer_L" if left else "pants_outer_R", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("pants_inner", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Shoe") or name.startswith("Cloth_AnkleWrap"):
                blo, bhi = bbox(["Cloth_Shoe_Left" if left else "Cloth_Shoe_Right", "Cloth_AnkleWrap_Left" if left else "Cloth_AnkleWrap_Right"])
                vz = lin(co.z, blo[2], bhi[2])                 # shoe + wrap share the drawing's height
                L = lin(co.y, blo[1], bhi[1])                  # 0 = toe (-Y), 1 = heel
                img = "shoe_toeleft" if left else "shoe_toeright"
                uL = L if img == "shoe_toeleft" else 1 - L
                if s == "bottom": uv = uv_in("sole_L" if left else "sole_R", uL, lin(co.x, blo[0], bhi[0]))
                elif s == "top": uv = col_uv(img, 0.3 + 0.4 * uL, 1.0)
                elif s == "front":   # toe columns of the drawing, each stretched sole-to-top over the boot height
                    t = lin(co.x, blo[0], bhi[0]); uv = col_uv(img, 0.06 + 0.14 * t if img == "shoe_toeleft" else 0.94 - 0.14 * t, vz)
                elif s == "back":    # heel columns
                    t = lin(co.x, blo[0], bhi[0]); uv = col_uv(img, 0.90 - 0.12 * t if img == "shoe_toeleft" else 0.10 + 0.12 * t, vz)
                else: uv = col_uv(img, uL if (s == "px") == left else 1 - uL, vz)
            elif name in ("Cloth_Collar", "Cloth_Belt"):
                u = tube_angle_uv(co, cx, cy); v = lin(co.z, lo[2], hi[2])
                uv = uv_in({"Cloth_Collar": "collar", "Cloth_Belt": "belt"}[name], u, v)
            uvs.append(uv)
        # wrap-around faces (angle maps) crossing the back seam: keep them inside one side of the strip
        if name in ("Cloth_Collar", "Cloth_Belt"):
            us = [a[0] for a in uvs]
            if max(us) - min(us) > 0.1: uvs = [(min(us), a[1]) for a in uvs]
        for li, uv in zip(loops, uvs): uvl.data[li].uv = uv
    uvl.active = True; uvl.active_render = True

for n in O: map_piece(n)

# ---------- material: sheet -> Emission (flat, unlit), Principled wired for export ----------
img = bpy.data.images.load(D + "references/clothing-sheet-padded.png" if os.path.exists(D + "references/clothing-sheet-padded.png") else D + "references/clothing-sheet.png"); img.pack()
mat = bpy.data.materials.new("Izuku_Sheet"); mat.use_nodes = True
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
skin = flat("Skin_Plain", (231, 183, 147)); glove = flat("Glove_White", (226, 222, 214))
for ob in (BODY, HEAD):
    ob.data.materials.append(skin); i_skin = len(ob.data.materials) - 1
    if ob is BODY: ob.data.materials.append(glove); i_glove = len(ob.data.materials) - 1
    for p in ob.data.polygons:
        p.material_index = i_skin
        if ob is BODY and abs(p.center.x) > 0.99 and p.center.z < 0.35: p.material_index = i_glove
    ob.visible_shadow = False
g = BODY.vertex_groups.new(name="RoundHands"); g.add([v.index for v in BODY.data.vertices if abs(v.co.x) > 0.99 and v.co.z < 0.35], 1.0, 'REPLACE')
b = BODY.modifiers.new("RoundHands", 'BEVEL'); b.width = 0.09; b.segments = 3; b.limit_method = 'VGROUP'; b.vertex_group = "RoundHands"
BODY.modifiers.move(len(BODY.modifiers) - 1, 0)

sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_izuku.blend")
print("BUILT", sorted(O))
