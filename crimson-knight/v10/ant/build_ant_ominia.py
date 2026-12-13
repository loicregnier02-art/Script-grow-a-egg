# Fourmi d'ombre, rebuilt with the Ominia skill (roblox-character-modeling): standard R6 rig + the skill's Cel Paint
# cloth shapes re-used as chitin shells + a clothing sheet (references/clothing-sheet.png, Ominia layout, painted by
# make_sheet.py) projected panel by panel, exactly as knight/build_knight.py does for the armour.
#   jacket -> thorax to the hip with a pinched waist, sleeves -> slim segmented arms down to the wrist,
#   trousers -> slim legs tapering at the shin, down into the modelled feet;
#   modelled parts (skill rule: shoes, heads and hard add-ons are modelled): insect head with V eyes, mandibles,
#   antennae and crown spikes, spiky pauldrons, arm/hip/shin/spine blades, red elbow gems, clawed hands and bird-like
#   feet, folded wings, pale loincloth. They come from build_ant.py run with ANT_OMINIA=1 (its closed body shells and
#   the plates now painted on the sheet are skipped) and keep their baked cel ramp.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_ant_ominia.py   (Blender 5.x); then make_sheet.py must have run.
import bpy, math, os, runpy
import numpy as np
from mathutils import Matrix
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
os.environ["ANT_OMINIA"] = "1"
G = runpy.run_path(D + "build_ant.py")                       # opens the R6 rig, builds the modelled parts, saves nothing
ARM, O = G["ARM"], G["O"]

img = bpy.data.images.load(D + "references/clothing-sheet-padded.png"); W, H = img.size; img.pack()
PNL = {
    "arm_A": (6, 10, 123, 393), "cuir_front": (129, 12, 419, 393), "cuir_back": (438, 12, 755, 391), "arm_B": (763, 11, 894, 393),
    "belt": (955, 18, 1225, 60),
    "leg_side_A": (2, 405, 118, 838), "leg_front_R": (137, 404, 257, 836), "leg_front_L": (290, 404, 410, 836),
    "leg_back_L": (445, 405, 575, 838), "leg_back_R": (623, 405, 757, 837), "leg_side_B": (775, 405, 891, 838),
}
def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = 0.03 + 0.94 * min(max(u, 0.0), 1.0); v = 0.02 + 0.96 * min(max(v, 0.0), 1.0)
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)
def lin(val, lo, hi): return (val - lo) / (hi - lo)

# ---------- chitin shells from the Cel Paint cloth shapes ----------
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

def smooth01(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
# thorax: hem at the hip, broad chest, pinched waist (the reference's thin insect waist), a touch slimmer front-back
J = S["Cloth_Jacket"]; z_lo0 = min(v.co.z for v in J.data.vertices); HEM = -0.12
for v in J.data.vertices:
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * ((0.45 - HEM) / (0.45 - z_lo0))
    pinch = math.exp(-((v.co.z - 0.42) / 0.42) ** 2)            # narrowest at z 0.42
    sx = 0.96 - 0.26 * pinch; sy = 0.86 - 0.12 * pinch
    v.co.x *= sx; v.co.y *= sy
# arms: slimmer round segments, down to the wrist (the modelled hand hangs below)
for n, cx in (("Cloth_Sleeve_Left", 1.5), ("Cloth_Sleeve_Right", -1.5)):
    me = S[n].data; s0 = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        if v.co.z < 0.7: v.co.z = 0.7 + (v.co.z - 0.7) * ((0.7 + 0.02) / (0.7 - s0))
        k = 0.8 - 0.06 * math.exp(-((v.co.z - 1.05) / 0.12) ** 2)  # elbow pinch
        v.co.x = cx + (v.co.x - cx) * k; v.co.y *= k
# legs: slim thighs, thinner shins, down into the feet
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    me = S[n].data; s0 = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        if v.co.z < -0.2: v.co.z = -0.2 + (v.co.z + 0.2) * ((-0.2 + 1.86) / (-0.2 - s0))
        k = 0.84 - 0.2 * smooth01((-0.9 - v.co.z) / 0.5) - 0.05 * math.exp(-((v.co.z + 0.95) / 0.1) ** 2)
        v.co.x = cx + (v.co.x - cx) * k; v.co.y *= k

# ---------- UVs: each face picks a sheet panel by its normal (knight/build_knight.py map_piece) ----------
def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"
def map_piece(name):
    me = S[name].data; P = np.array([v.co[:] for v in me.vertices]); lo, hi = P.min(0), P.max(0)
    left = (lo[0] + hi[0]) / 2 > 0
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2])
                if s == "front": uv = uv_in("cuir_front", lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in("cuir_front", lin(co.x, lo[0], hi[0]), 0.9 + 0.08 * lin(co.y, hi[1], lo[1]))
                elif s == "back": uv = uv_in("cuir_back", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "bottom": uv = uv_in("cuir_back", 1 - lin(co.x, lo[0], hi[0]), 0.08)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("cuir_back", 0.1 * t if s == "px" else 1 - 0.1 * t, v)
            elif name.startswith("Cloth_Sleeve"):
                v = lin(co.z, lo[2], hi[2]); pnl = "arm_B" if left else "arm_A"
                if s in ("front", "bottom"): uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in(pnl, 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), 1.0)
                else: uv = uv_in(pnl, lin(co.y, lo[1], hi[1]) if (s == "px") == left else 1 - lin(co.y, lo[1], hi[1]), v)
            else:
                v = lin(co.z, lo[2], hi[2])
                if s in ("front", "top", "bottom"): uv = uv_in("leg_front_L" if left else "leg_front_R", lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in("leg_back_L" if left else "leg_back_R", 1 - lin(co.x, lo[0], hi[0]), v)
                elif (s == "px") == left: uv = uv_in("leg_side_B" if left else "leg_side_A", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("leg_side_A" if left else "leg_side_B", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
    uvl.active = True; uvl.active_render = True
for n in TAKE: map_piece(n)

# ---------- unlit sheet material (base colour for export, emission for the preview) ----------
mat = bpy.data.materials.new("Ant_Sheet")
if not mat.node_tree: mat.use_nodes = True
nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.extension = 'EXTEND'
nt.links.new(uvn.outputs[0], tex.inputs[0]); nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
for n in TAKE:
    ob = S[n]; ob.data.materials.clear(); ob.data.materials.append(mat); ob.visible_shadow = False
    for p in ob.data.polygons: p.use_smooth = True
    O[n] = ob

# ---------- modelled add-ons pushed out onto the (wider) Cel Paint surface ----------
def nudge(name, dx=0.0, dy=0.0, sg=1):
    ob = O.get(name)
    if ob:
        for v in ob.data.vertices: v.co.x += dx * sg; v.co.y += dy
for s, sg in (("L", 1), ("R", -1)):                              # L = +X
    nudge(f"Arm{s}_Spines", dx=0.06, sg=sg); nudge(f"Arm{s}_UpperSpines", dx=0.06, sg=sg); nudge(f"Arm{s}_Gem", dx=0.08, sg=sg)
    nudge(f"Leg{s}_ShinSpines", dy=0.06); nudge(f"Leg{s}_HipSpines", dx=0.02, sg=sg)
nudge("Torso_Spine", dy=0.05)

for ob in O.values():                                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_ant_ominia.blend")
print("BUILT", len(O), "pieces")
