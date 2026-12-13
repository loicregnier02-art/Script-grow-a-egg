# Agent en costume (suited agent), from the user's photo (references/character-photo.jpg), Ominia method
# (roblox-character-modeling): standard R6 rig + the skill's Cel Paint shells + the clothing sheet
# (references/clothing-sheet.png, painted by make_sheet.py) projected panel by panel; each face takes the panel it faces.
#   - single-breasted dark suit jacket to the hip, white shirt + black tie in the V, sleeves to the wrist with a
#     white shirt cuff, bare hands (R6 skin);
#   - straight dark trousers down onto the shoes;
#   - modelled brown derby shoes (skill rule: shoes are modelled parts, never a projected picture);
#   - head (spiky red-orange hair, face): the skill's anime head generator, run after this build (make_head.sh).
# Triangle budget: the body shells are baked at 1 subdivision and decimated (BUDGET), so the whole character with its
# hair stays near 20k triangles.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: python -I make_sheet.py <dir>; blender -b --factory-startup --python build_suit.py; then make_head.sh
import bpy, json, math, os
import numpy as np
from mathutils import Matrix
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico: ico.hide_render = True; ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
SKIN = (218, 182, 148)

J = json.load(open(D + "references/clothing-sheet.json")); W, H = J["size"]; PNL = J["panels"]
img = bpy.data.images.load(D + "references/clothing-sheet.png"); img.pack()
def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = 0.01 + 0.98 * min(max(u, 0.0), 1.0); v = 0.01 + 0.98 * min(max(v, 0.0), 1.0)
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)
def lin(val, lo, hi): return (val - lo) / (hi - lo)

# ---------- Cel Paint shells ----------
TAKE = ["Cloth_Jacket", "Cloth_Sleeve_Left", "Cloth_Sleeve_Right", "Cloth_Pants_Left", "Cloth_Pants_Right"]
with bpy.data.libraries.load(SKILL + "assets/naruto_cel_paint.blend", link=False) as (src, dst):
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

def stretch_below(me, z_pivot, z_new_bottom):
    s0 = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        if v.co.z < z_pivot: v.co.z = z_pivot + (v.co.z - z_pivot) * ((z_pivot - z_new_bottom) / (z_pivot - s0))
# the jacket keeps the Cel Paint hip length (hem ~ -0.48, the photo's jacket ends at the crotch); a slimmer cut
for n, cx in (("Cloth_Sleeve_Left", 1.5), ("Cloth_Sleeve_Right", -1.5)):
    me = O[n].data; stretch_below(me, 0.7, 0.36)                # sleeve ends at the wrist: the hand shows below
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    me = O[n].data; stretch_below(me, -0.2, -1.74)              # trousers break on the shoe

# ---------- triangle budget: bake 1 subdivision level + a collapse into the mesh ----------
BUDGET = {"Cloth_Jacket": 3000, "Cloth_Sleeve_Left": 1500, "Cloth_Sleeve_Right": 1500, "Cloth_Pants_Left": 1300, "Cloth_Pants_Right": 1300}
def evaluated_tris(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    t = sum(len(p.vertices) - 2 for p in me.polygons); ob.evaluated_get(dg).to_mesh_clear(); return t
def bake(ob, target):
    arms = [m for m in ob.modifiers if m.type == 'ARMATURE']
    for m in arms: m.show_viewport = False                      # bake the rest shape, not the posed one
    for m in ob.modifiers:
        if m.type == 'SUBSURF': m.levels = m.render_levels = 1
    tris = evaluated_tris(ob)
    if tris > target:
        d = ob.modifiers.new("Decimate", 'DECIMATE'); d.decimate_type = 'COLLAPSE'; d.ratio = target / tris
        d.use_symmetry = ob.name == "Cloth_Jacket"; d.symmetry_axis = 'X'; d.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data; ob.data = me
    for m in [m for m in ob.modifiers if m.type in ('SUBSURF', 'DECIMATE')]: ob.modifiers.remove(m)
    if old.users == 0: bpy.data.meshes.remove(old)
    for m in arms: m.show_viewport = True
for n, t in BUDGET.items(): bake(O[n], t)

# ---------- UVs: each face takes the panel it faces ----------
def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"
def map_piece(name):
    me = O[name].data; P = np.array([v.co[:] for v in me.vertices]); lo, hi = P.min(0), P.max(0)
    kind = "jacket" if name == "Cloth_Jacket" else ("sleeve" if "Sleeve" in name else "pants")
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            ux, uy, v = lin(co.x, lo[0], hi[0]), lin(co.y, lo[1], hi[1]), lin(co.z, lo[2], hi[2])
            if kind == "jacket":
                if s == "front": uv = uv_in("jacket_front", ux, v)
                elif s == "top": uv = uv_in("jacket_back", ux, 0.98)
                elif s == "back": uv = uv_in("jacket_back", 1 - ux, v)
                elif s == "bottom": uv = uv_in("jacket_back", ux, 0.01)
                else: uv = uv_in("jacket_back", 0.08 * uy if s == "px" else 1 - 0.08 * uy, v)   # sides: plain cloth
            elif kind == "sleeve":
                if s in ("front", "back", "bottom"): uv = uv_in("sleeve", ux if s != "back" else 1 - ux, v)
                elif s == "top": uv = uv_in("sleeve", ux, 0.98)
                else: uv = uv_in("sleeve", uy if s == "px" else 1 - uy, v)
            else:
                if s in ("front", "top", "bottom"): uv = uv_in("pants_front", ux, v)
                elif s == "back": uv = uv_in("pants_back", 1 - ux, v)
                else: uv = uv_in("pants_side", uy if s == "px" else 1 - uy, v)
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
    uvl.active = True; uvl.active_render = True
for n in TAKE: map_piece(n)

def unlit(name, image=None, rgb=None):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; em = nt.nodes.new("ShaderNodeEmission")
    if image:
        uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
        nt.links.new(uvn.outputs[0], tex.inputs[0]); nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); nt.links.new(tex.outputs[0], em.inputs[0])
    else:
        c = tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
        m.diffuse_color = c; bs.inputs["Base Color"].default_value = c; em.inputs[0].default_value = c
    bs.inputs["Roughness"].default_value = 1.0
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m
mat = unlit("Suit_Sheet", image=img)
for n in TAKE:
    ob = O[n]; ob.data.materials.clear(); ob.data.materials.append(mat); ob.visible_shadow = False
    for p in ob.data.polygons: p.use_smooth = True
skin = unlit("Skin", rgb=SKIN); under = unlit("Suit_Under", rgb=(30, 32, 38))
HEAD.data.materials.clear(); HEAD.data.materials.append(skin); HEAD.visible_shadow = False
BODY.data.materials.clear(); BODY.data.materials.append(under); BODY.data.materials.append(skin); BODY.visible_shadow = False
for p in BODY.data.polygons:                                     # R6 body: arms = skin (the sleeve covers all but the
    c = p.center; p.material_index = 1 if (abs(c.x) > 0.98 and c.z > -0.05) else 0   # hand), torso + legs suit-dark
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = 0

# ---------- modelled derby shoes ----------
def attach(ob, group):
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    ob.vertex_groups.new(name=group).add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False
def loft(secs):
    """secs: (y, half width, z bottom, z top) boxes along the foot, front (-Y) first."""
    vs, fs = [], []
    for y, hw, zb, zt in secs: vs += [(-hw, y, zb), (hw, y, zb), (hw, y, zt), (-hw, y, zt)]
    for i in range(len(secs) - 1):
        a, b = 4 * i, 4 * i + 4
        for k in range(4): fs.append((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k))
    fs.append((3, 2, 1, 0)); n = 4 * (len(secs) - 1); fs.append((n, n + 1, n + 2, n + 3))
    return vs, fs
SHOE = {"sole": (40, 22, 20), "upper": (104, 50, 38), "upper_dk": (70, 33, 27), "toe": (132, 68, 52), "lace": (34, 18, 16)}
SM = {k: unlit(f"Shoe_{k}", rgb=c) for k, c in SHOE.items()}
def part(name, vf, xc, group, mat, bevel=0.0):
    vs, fs = vf; me = bpy.data.meshes.new(name); me.from_pydata([(x + xc, y, z) for x, y, z in vs], [], fs); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat)
    if bevel:
        b = ob.modifiers.new("Bevel", 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    attach(ob, group); O[name] = ob; return ob
for side, xc in (("Left", 0.5), ("Right", -0.5)):
    g = "Left Leg_04" if side == "Left" else "Right Leg_05"
    part(f"Shoe_{side}_Sole", loft([(-.86, .3, -2.0, -1.93), (-.8, .43, -2.0, -1.93), (-.62, .47, -2.0, -1.93), (.5, .47, -2.0, -1.93), (.56, .42, -2.0, -1.93)]),
         xc, g, SM["sole"], .02)
    part(f"Shoe_{side}_Upper", loft([(-.84, .24, -1.93, -1.86), (-.78, .38, -1.93, -1.78), (-.6, .45, -1.93, -1.7), (-.3, .46, -1.93, -1.62),
                                     (.2, .46, -1.93, -1.56), (.5, .44, -1.93, -1.56), (.54, .38, -1.93, -1.6)]), xc, g, SM["upper"], .04)
    part(f"Shoe_{side}_Toe", loft([(-.85, .2, -1.92, -1.87), (-.79, .34, -1.92, -1.8), (-.68, .4, -1.92, -1.75)]), xc, g, SM["toe"], .02)
    part(f"Shoe_{side}_Quarter", loft([(.05, .475, -1.92, -1.6), (.52, .455, -1.92, -1.58)]), xc, g, SM["upper_dk"], .02)
    part(f"Shoe_{side}_Laces", loft([(-.5, .16, -1.66, -1.62), (-.2, .16, -1.6, -1.56)]), xc, g, SM["lace"], .0)

for ob in O.values():                                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_suit.blend")
print("BUILT", len(O), "pieces")
