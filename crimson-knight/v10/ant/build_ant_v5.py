# Fourmi d'ombre v5, from the user's character sheet (references/character-sheet.png), Ominia method
# (roblox-character-modeling): blocky R6 build as on the sheet, with the skill's Cel Paint shells over the R6 blocks.
# The sheet's own front / side / back views are projected panel by panel (make_sheet_concept.py cuts them into
# references/clothing-sheet-v5.png). The modelled parts follow the sheet:
#   - faceted insect head with glowing red V eyes and small mandibles (from build_ant.py, run with ANT_OMINIA=1);
#   - segmented antennae that rise from the crown, kink outwards and drop to the shoulders;
#   - two long narrow lilac wings hanging from the upper back down to the knees, splayed a little outwards.
# Dropped from the earlier creature build (not on the sheet): pauldron spikes, blades, claws, bird feet, loincloth.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: python -I make_sheet_concept.py <dir>, then blender -b --factory-startup --python build_ant_v5.py
import bpy, json, math, os, runpy
import numpy as np
from mathutils import Matrix, Vector as V
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
os.environ["ANT_OMINIA"] = "1"
os.environ["ANT_SKIP_EXTRA"] = "Head_Spike,Head_Antenna,Torso_Spine,Loincloth,Arm,Pauldron,Hand,Leg,Foot"
G = runpy.run_path(D + "build_ant.py")                       # R6 rig + head pieces (keel, brows, cheeks, mandibles, eyes)
ARM, O, RC, finish = G["ARM"], G["O"], G["RC"], G["finish"]
TMP = bpy.data.materials.new("tmp_v5")                            # build_ant.py removed its own placeholder
for n in ("WingL", "WingR"):                                   # re-made below with the sheet's shape
    ob = O.pop(n); me = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)

J = json.load(open(D + "references/clothing-sheet-v5.json")); W, H = J["size"]; PNL = J["panels"]
img = bpy.data.images.load(D + "references/clothing-sheet-v5.png"); img.pack()
def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = 0.01 + 0.98 * min(max(u, 0.0), 1.0); v = 0.01 + 0.98 * min(max(v, 0.0), 1.0)
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)
def lin(val, lo, hi): return (val - lo) / (hi - lo)

# ---------- Cel Paint shells over the R6 blocks ----------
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
S = {o.name: o for o in dst.objects}

def stretch_below(me, z_pivot, z_new_bottom):
    s0 = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        if v.co.z < z_pivot: v.co.z = z_pivot + (v.co.z - z_pivot) * ((z_pivot - z_new_bottom) / (z_pivot - s0))
stretch_below(S["Cloth_Jacket"].data, 0.45, -0.06)              # the sheet's torso ends on a belt band at the hip
for n in ("Cloth_Sleeve_Left", "Cloth_Sleeve_Right"): stretch_below(S[n].data, 0.7, -0.02)   # blocky arm down to the fist
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"): stretch_below(S[n].data, -0.2, -2.0)     # straight legs to the floor

# ---------- UVs: each face takes the sheet view it faces ----------
def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"
def map_piece(name):
    me = S[name].data; P = np.array([v.co[:] for v in me.vertices]); lo, hi = P.min(0), P.max(0)
    left = (lo[0] + hi[0]) / 2 > 0; kind = "torso" if name == "Cloth_Jacket" else ("arm" if "Sleeve" in name else "leg")
    sfx = "L" if left else "R"
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            ux, uy, v = lin(co.x, lo[0], hi[0]), lin(co.y, lo[1], hi[1]), lin(co.z, lo[2], hi[2])
            if kind == "torso":
                if s == "front": uv = uv_in("torso_front", ux, v)
                elif s == "top": uv = uv_in("torso_front", ux, 0.97)
                elif s == "back": uv = uv_in("torso_back", 1 - ux, v)
                elif s == "bottom": uv = uv_in("torso_front", ux, 0.02)
                else: uv = uv_in("torso_back", 0.06 * uy if s == "px" else 1 - 0.06 * uy, v)
            else:
                front, back, side = f"{kind}_front_{sfx}", f"{kind}_back_{sfx}", f"{kind}_side"
                if s == "front": uv = uv_in(front, ux, v)
                elif s == "back": uv = uv_in(back, 1 - ux, v)
                elif s == "top": uv = uv_in(front, ux, 0.98)
                elif s == "bottom": uv = uv_in(front, ux, 0.02)
                elif s == "px": uv = uv_in(side, uy, v)                # seen from +X: front (-Y) on the left
                else: uv = uv_in(side, 1 - uy, v)                     # seen from -X: front on the right
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
    uvl.active = True; uvl.active_render = True
# ---------- triangle budget: the whole character <= 20,000 triangles (body shells ~16k, the rest ~3.4k) ----------
BUDGET = {"Cloth_Jacket": 4200, "Cloth_Sleeve_Left": 2900, "Cloth_Sleeve_Right": 2900, "Cloth_Pants_Left": 2900, "Cloth_Pants_Right": 2900}
def evaluated_tris(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    t = sum(len(p.vertices) - 2 for p in me.polygons); ob.evaluated_get(dg).to_mesh_clear(); return t
def decimate(ob, target):
    """Bake the Cel Paint subdivision (1 level instead of 2) + a symmetric collapse into the mesh, at about `target` tris."""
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
for n, t in BUDGET.items(): decimate(S[n], t)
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
mat = unlit("Ant_Sheet_v5", image=img)
for n in TAKE:
    ob = S[n]; ob.data.materials.clear(); ob.data.materials.append(mat); ob.visible_shadow = False
    for p in ob.data.polygons: p.use_smooth = True
    O[n] = ob
BODY = G["BODY"]; BODY.hide_render = False; BODY.hide_viewport = False   # closes the open shell ends (hands, soles)
BODY.data.materials.clear(); BODY.data.materials.append(unlit("Ant_Under", rgb=(14, 12, 20)))
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = 0
BODY.visible_shadow = False

# ---------- antennae: segmented rods, up from the crown, kink outwards, down to the shoulders ----------
for sg, sx in ((1, "L"), (-1, "R")):
    knots = [V((sg * .16, -.3, 3.42)), V((sg * .42, -.24, 3.98)), V((sg * .95, -.12, 4.12)), V((sg * 1.42, -.1, 3.7)), V((sg * 1.62, -.16, 2.95))]
    pts, rad = [], []
    for i in range(len(knots) - 1):
        for k in range(6):
            t = k / 6; pts.append(knots[i].lerp(knots[i + 1], t))
            r = .042 - .006 * i; rad.append(r * (1.45 if k == 0 else 1.0))   # thicker ring at every joint
    pts.append(knots[-1]); rad.append(.012)
    RC.loft(f"Antenna{sx}", pts, rad, TMP, sides=6, subdiv=0)
    finish(bpy.data.objects[f"Antenna{sx}"], "Head_01", "plate", .08)

# ---------- wings: long narrow membranes from the upper back to the knees, splayed outwards ----------
def wing(sg, sx):
    root, tip = V((sg * .3, .62, 1.72)), V((sg * 1.45, .9, -1.1))
    N, Mv = 16, 4; ax = tip - root; L = ax.length; ax.normalize()
    side = V((0, 1, 0)).cross(ax).normalized()
    if side.x * sg < 0: side = -side
    vs, uvs, fs = [], [], []
    for i in range(N + 1):
        u = i / N; w = .5 * math.sin(math.pi * min(1, u * 1.02)) ** .7 * (1 - .3 * u) + .02
        for j in range(Mv + 1):
            v = j / Mv
            vs.append(tuple(root + ax * (L * u) + side * ((v - .5) * w) + V((0, .08 * math.sin(math.pi * u), 0)))); uvs.append((u, v))
    for i in range(N):
        for j in range(Mv):
            a = i * (Mv + 1) + j; fs.append((a, a + 1, a + Mv + 2, a + Mv + 1))
    me = bpy.data.meshes.new(f"Wing{sx}"); me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(f"Wing{sx}", me); bpy.context.scene.collection.objects.link(ob)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        for li in p.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(G["WMAT"])
    ob.parent = ARM; ob.matrix_parent_inverse.identity()
    ob.vertex_groups.new(name="Torso_00").add(list(range(len(vs))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False; O[ob.name] = ob
wing(1, "L"); wing(-1, "R")

# ---------- head as on the sheet: near-black chitin, glowing red eyes ----------
for n, ob in O.items():                                         # darker: slide the baked ramp UV toward the shadow end
    if n.startswith(("Head_", "Antenna")) and not n.startswith("Head_Eye"):
        for l in ob.data.uv_layers["SheetUV"].data: l.uv = (l.uv[0] * 0.72, l.uv[1])
eye = unlit("Ant_EyeGlow", rgb=(255, 38, 58))
for n in ("Head_EyeL", "Head_EyeR"): O[n].data.materials.clear(); O[n].data.materials.append(eye)

for ob in O.values():                                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
if TMP.users == 0: bpy.data.materials.remove(TMP)
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_ant_v5.blend")
print("BUILT", len(O), "pieces")
