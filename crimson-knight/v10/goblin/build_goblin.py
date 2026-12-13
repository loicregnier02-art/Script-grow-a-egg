# Gobelin chaman (goblin shaman), from the user's picture (references/character-photo.jpg), Ominia method
# (roblox-character-modeling): standard R6 rig + the skill's Cel Paint shells as bare green skin + the sheet
# (references/clothing-sheet.png, painted by make_sheet.py) projected panel by panel; modelled parts on top
# (skill rule: shoes, heads and hard add-ons are modelled), cel-shaded with a baked ramp (celkit.py):
#   - skull mask over the upper face: cranium, beak-like snout, dark eye sockets with a pale glow, nostrils,
#     two dark ridged horns sweeping up and back; long pointed goblin ears; grin full of sharp teeth (face decal);
#   - brown mantle round the shoulders with a zigzag band, small hood at the back, silver crescent pin, cape;
#   - leather belt with a round bronze buckle, a rope sash, loincloth front and back with a row of fangs, a pouch;
#   - wrist and shin wraps, a fang strap on the upper arms (painted on the sheet); bare clawed goblin feet.
# Whole character kept under 20,000 triangles (BUDGET for the shells).
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: python -I make_sheet.py <dir>; blender -b --factory-startup --python build_goblin.py
import bpy, bmesh, json, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector as V
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
sys.path.insert(0, D); sys.path.insert(0, os.path.expanduser("~/.claude/skills/roblox-game-studio/scripts/blender"))
import celkit as K
import rbx_creature as RC

bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico: ico.hide_render = True; ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
O = {}; TMP = bpy.data.materials.new("tmp_goblin"); rnd = random.Random(9)

RAMPS = {
    "skin":    [(0, "#244f2a"), (.42, "#3c7a3a"), (.62, "#5aa84e"), (.85, "#82c46e"), (.96, "#a6dc8e")],
    "bone":    [(0, "#46503f"), (.4, "#76836e"), (.62, "#a4b29a"), (.84, "#cbd6c0"), (.95, "#e6eedc")],
    "horn":    [(0, "#0e120c"), (.45, "#1d2618"), (.7, "#2f3b27"), (.88, "#4a5a3c")],
    "cloth":   [(0, "#2a261a"), (.45, "#3e3826"), (.65, "#544c36"), (.86, "#6e664c")],
    "leather": [(0, "#1e1a14"), (.45, "#2e2a22"), (.7, "#47423a"), (.88, "#625c50")],
    "bronze":  [(0, "#3a2a16"), (.42, "#6a5230"), (.66, "#9a7c4c"), (.85, "#c8a872"), (.95, "#eed8a8")],
    "metal":   [(0, "#40464a"), (.4, "#7c848a"), (.65, "#bcc4ca"), (.85, "#e6ecf0")],
    "tooth":   [(0, "#8c927e"), (.45, "#c8ceb8"), (.7, "#e8ecdc"), (.9, "#fafcf2")],
    "pouch":   [(0, "#3a3020"), (.45, "#5e4e34"), (.68, "#827050"), (.88, "#a48e68")],
    "dark":    [(0, "#060806"), (.6, "#101410")],
    "glow":    [(0, "#e4eca8"), (.5, "#f6fadc")],
}
K.init(ARM, RAMPS, D + "references/ramp.png", "Goblin")
def fin(ob, group, kind, extra=0.0, smooth=None):
    K.finish(ob, group, kind, extra, smooth); O[ob.name] = ob; return ob
def horn(name, p0, p1, p2, r, group, kind, n=7, sides=8):
    RC.horn(name, V(p0), V(p1), V(p2), r, TMP, n=n, sides=sides, subdiv=0); return fin(bpy.data.objects[name], group, kind, smooth=True)

# ---------------------------------------------------------------- sheet + Cel Paint skin shells
J = json.load(open(D + "references/clothing-sheet.json")); W, H = J["size"]; PNL = J["panels"]
img = bpy.data.images.load(D + "references/clothing-sheet.png"); img.pack()
SHEET = K.tex_mat("Goblin_Sheet", img)
def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = 0.01 + 0.98 * min(max(u, 0.0), 1.0); v = 0.01 + 0.98 * min(max(v, 0.0), 1.0)
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)
def lin(val, lo, hi): return (val - lo) / (hi - lo)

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
stretch_below(S["Cloth_Jacket"].data, 0.45, -0.1)                # bare torso down to the belt
for n in ("Cloth_Sleeve_Left", "Cloth_Sleeve_Right"): stretch_below(S[n].data, 0.7, -0.02)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"): stretch_below(S[n].data, -0.2, -1.82)   # into the feet

BUDGET = {"Cloth_Jacket": 3000, "Cloth_Sleeve_Left": 1500, "Cloth_Sleeve_Right": 1500, "Cloth_Pants_Left": 1300, "Cloth_Pants_Right": 1300}
def evaluated_tris(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    t = sum(len(p.vertices) - 2 for p in me.polygons); ob.evaluated_get(dg).to_mesh_clear(); return t
def bake(ob, target):
    arms = [m for m in ob.modifiers if m.type == 'ARMATURE']
    for m in arms: m.show_viewport = False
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
for n, t in BUDGET.items(): bake(S[n], t)

def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"
def map_piece(name):
    me = S[name].data; P = np.array([v.co[:] for v in me.vertices]); lo, hi = P.min(0), P.max(0)
    kind = "torso" if name == "Cloth_Jacket" else ("arm" if "Sleeve" in name else "leg")
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        s = side_of(p.normal); uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            ux, uy, v = lin(co.x, lo[0], hi[0]), lin(co.y, lo[1], hi[1]), lin(co.z, lo[2], hi[2])
            if kind == "torso":
                if s in ("front", "top", "bottom"): uv = uv_in("torso_front", ux, v)
                elif s == "back": uv = uv_in("torso_back", 1 - ux, v)
                else: uv = uv_in("torso_back", 0.08 * uy if s == "px" else 1 - 0.08 * uy, v)
            elif kind == "arm":
                if s in ("front", "back", "bottom", "top"): uv = uv_in("arm", ux if s != "back" else 1 - ux, v)
                else: uv = uv_in("arm", uy if s == "px" else 1 - uy, v)
            else:
                if s in ("front", "top", "bottom"): uv = uv_in("leg_front", ux, v)
                elif s == "back": uv = uv_in("leg_back", 1 - ux, v)
                else: uv = uv_in("leg_side", uy if s == "px" else 1 - uy, v)
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
    uvl.active = True; uvl.active_render = True
for n in TAKE:
    map_piece(n); ob = S[n]; ob.data.materials.clear(); ob.data.materials.append(SHEET); ob.visible_shadow = False
    for p in ob.data.polygons: p.use_smooth = True
    O[n] = ob

def flat(name, rgb):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; c = tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
    m.diffuse_color = c; nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m
skin = flat("Goblin_Skin", (90, 168, 78))
for ob in (BODY, HEAD):
    ob.data.materials.clear(); ob.data.materials.append(skin); ob.visible_shadow = False
    for md in ob.modifiers:
        if md.type == "BEVEL": md.material = 0

# ================================================================ HEAD (Head_01)
# face decal: thin card on the R6 head front, alpha-clipped (grin of sharp teeth)
me = bpy.data.meshes.new("Face"); me.from_pydata([(-.6, -.607, 1.9), (.6, -.607, 1.9), (.6, -.607, 3.1), (-.6, -.607, 3.1)], [], [(0, 1, 2, 3)])
uvl = me.uv_layers.new(name="SheetUV")
for li, uv in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = uv
fimg = bpy.data.images.load(D + "references/face.png"); fimg.pack()
me.materials.append(K.tex_mat("Goblin_Face", fimg, clip=True))
face = bpy.data.objects.new("Face", me); bpy.context.scene.collection.objects.link(face); K.attach(face, "Head_01"); O["Face"] = face
# skull mask: cranium over the top + upper face, beak-like snout over the nose, brow ridge
fin(K.shell("Mask_Cranium", [(2.5, .66, .69, .66), (2.75, .69, .71, .68), (3.0, .66, .69, .66), (3.2, .52, .56, .54),
                             (3.34, .3, .34, .34), (3.41, 0, 0, 0)], power=2.4, close_bot=False), "Head_01", "bone")
fin(K.shell("Mask_Snout", [(2.2, .06, .1, .06, -.7), (2.34, .18, .18, .12, -.66), (2.55, .34, .18, .16, -.62),
                           (2.72, .42, .14, .14, -.6), (2.8, .3, .08, .08, -.6)], sides=16, power=2.2), "Head_01", "bone", .04)
fin(K.wedge("Mask_Brow", [(-.6, -.71, 2.97), (.6, -.71, 2.97), (.52, -.76, 2.87), (0, -.79, 2.84), (-.52, -.76, 2.87)], .07), "Head_01", "bone", .06)
for sg, sx in ((1, "L"), (-1, "R")):
    fin(K.wedge(f"Mask_Socket{sx}", [(sg * .1, -.73, 2.83), (sg * .46, -.712, 2.86), (sg * .42, -.716, 2.62), (sg * .2, -.728, 2.6)], .02, False),
        "Head_01", "dark")                                       # angular sockets, slanting down to the snout
    fin(K.disc(f"Mask_Eye{sx}", (sg * .29, -.742, 2.71), (0, -1, 0), .05, .032, .01, 10), "Head_01", "glow")
    fin(K.disc(f"Mask_Nostril{sx}", (sg * .07, -.835, 2.42), (0, -.85, -.5), .028, .05, .01), "Head_01", "dark")
    fin(K.wedge(f"Mask_Crack{sx}", [(sg * .1, -.72, 3.18), (sg * .16, -.73, 3.0), (sg * .13, -.73, 3.0), (sg * .08, -.72, 3.16)], .012, False), "Head_01", "dark")
    # dark ridged horns sweeping up and back from the top of the skull
    horn(f"Mask_Horn{sx}", (sg * .28, .02, 3.26), (sg * .46, .12, 3.98), (sg * .3, .58, 4.6), .15, "Head_01", "horn", n=9)
    # long pointed ears out of the sides of the head, under the mask
    fin(K.wedge(f"Ear{sx}", [(sg * .56, -.2, 2.36), (sg * .58, .22, 2.62), (sg * 1.62, .14, 3.04), (sg * .96, -.08, 2.78)], .07), "Head_01", "skin")
    fin(K.wedge(f"Ear{sx}_Inner", [(sg * .7, -.15, 2.5), (sg * .72, .1, 2.64), (sg * 1.4, .06, 2.96)], .02, False), "Head_01", "skin", -.3)
    fin(K.disc(f"Ear{sx}_Ring", (sg * .8, -.12, 2.55), (0, -1, 0), .05, .05, .04, 8), "Head_01", "metal")

# ================================================================ TORSO (Torso_00)
def textured(ob, group, uvfn):
    """freeze a piece, give it sheet UVs from uvfn(x, y, z) per loop, sheet material, rig it."""
    me = K.freeze(ob)
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        uvs = [uvfn(*me.vertices[me.loops[li].vertex_index].co) for li in p.loop_indices]
        us = [u for u, _ in uvs]
        if max(us) - min(us) > .5: uvs = [((u + 1) if u < .5 else u, v) for u, v in uvs]   # across the back seam
        for li, (u, v) in zip(p.loop_indices, uvs): uvl.data[li].uv = (u, v)
        p.use_smooth = True
    me.materials.clear(); me.materials.append(SHEET); K.attach(ob, group); O[ob.name] = ob; return ob
def around(x, y): return math.atan2(x, -y) / (2 * math.pi) + .5           # .5 = front, seam at the back (under the cape)
def mantle_uv(z0, z1):
    return lambda x, y, z: uv_in("mantle", around(x, y), lin(z, z0, z1))
# mantle round the shoulders (zigzag band at its hem), small hood behind the head
textured(K.shell("Mantle", [(1.34, 1.2, .74, .74), (1.6, 1.32, .76, .76), (1.85, 1.28, .74, .74), (2.05, .98, .66, .72),
                            (2.18, .52, .5, .56, .05)], sides=28, power=2.2, close_top=False, close_bot=False), "Torso_00", mantle_uv(1.34, 2.18))
fin(K.shell("Mantle_Hood", [(1.95, .5, .05, .32, .55), (2.3, .48, .06, .34, .6), (2.58, .32, .05, .26, .62), (2.7, 0, 0, 0, .64)],
            sides=16, power=2.2), "Torso_00", "cloth")
arc = [V((.6 + .14 * math.sin(math.radians(a)), -.81, 1.72 + .14 * math.cos(math.radians(a)))) for a in range(40, 330, 18)]
RC.loft("Mantle_Pin", arc, [.012] + [.04] * (len(arc) - 2) + [.012], TMP, sides=6, subdiv=0)    # silver crescent pin
fin(bpy.data.objects["Mantle_Pin"], "Torso_00", "metal", .05, smooth=True)
# cape from the back of the shoulders, ragged hem
NU, NV = 12, 14; vs, fs = [], []
for j in range(NV + 1):
    t = j / NV
    for i in range(NU + 1):
        u = i / NU; x = (-1 + 2 * u) * (1.05 + .25 * t); z = 1.9 - 2.85 * t
        if j == NV: z += rnd.uniform(-.12, .14) if 0 < i < NU else 0
        vs.append((x, .74 + .25 * t + .12 * t * t, z))
for j in range(NV):
    for i in range(NU): a = j * (NU + 1) + i; fs.append((a, a + 1, a + NU + 2, a + NU + 1))
me = bpy.data.meshes.new("Cape"); me.from_pydata(vs, [], fs); me.update()
cape = bpy.data.objects.new("Cape", me); bpy.context.scene.collection.objects.link(cape)
cape.modifiers.new("sol", 'SOLIDIFY').thickness = .03
textured(cape, "Torso_00", lambda x, y, z: uv_in("mantle", (x + 1.3) / 2.6, .42 + .56 * lin(z, -.95, 1.9)))
# belt, rope sash, round buckle
fin(K.shell("Belt", [(-.1, 1.17, .69, .69), (.24, 1.17, .69, .69)], sides=28, power=5, close_top=False, close_bot=False, subdiv=0), "Torso_00", "leather", smooth=True)
fin(K.shell("Sash", [(-.26, 1.14, .67, .67), (-.13, 1.18, .7, .7)], sides=28, power=5, close_top=False, close_bot=False, subdiv=0), "Torso_00", "pouch", smooth=True)
fin(K.disc("Buckle", (0, -.73, .07), (0, -1, 0), .21, .21, .06, 20), "Torso_00", "bronze")
fin(K.disc("Buckle_Boss", (0, -.79, .07), (0, -1, 0), .1, .1, .04, 16), "Torso_00", "bronze", .12)
# loincloth front and back (fixed to the torso, legs swing under it), fangs along the front hem
def loin(name, y0, dy):
    vs, fs = [], []
    for j in range(7):
        t = j / 6; w = .44 - .1 * t
        for i in range(5): vs.append(((-1 + i / 2) * w, y0 + dy * t, -.12 - 1.02 * t))
    for j in range(6):
        for i in range(4): a = j * 5 + i; fs.append((a, a + 1, a + 6, a + 5))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("sol", 'SOLIDIFY').thickness = .03
    return textured(ob, "Torso_00", lambda x, y, z: uv_in("loin", .5 + x / .9, lin(z, -1.14, -.12)))
loin("Loin_Front", -.68, -.08); loin("Loin_Back", .68, .08)
for i, x in enumerate((-.28, -.14, 0, .14, .28)):
    horn(f"Loin_Fang{i}", (x, -.77, -1.1), (x, -.79, -1.22), (x + .02, -.8, -1.36 + .04 * abs(i - 2)), .05, "Torso_00", "tooth", n=5, sides=6)
# pouch on the left hip
fin(K.shell("Pouch", [(-.62, .1, .1, .1, -.3, .98), (-.5, .22, .2, .2, -.3, .98), (-.24, .25, .22, .22, -.3, .98),
                      (-.04, .16, .16, .16, -.3, .98)], sides=14, power=2.2), "Torso_00", "pouch")
fin(K.wedge("Pouch_Flap", [(.8, -.53, -.02), (1.16, -.53, -.02), (1.1, -.55, -.24), (.98, -.56, -.3), (.86, -.55, -.24)], .03), "Torso_00", "leather", .05)

# ================================================================ FEET: bare goblin feet with claws
for sg, sx in ((1, "L"), (-1, "R")):
    g = "Left Leg_04" if sg > 0 else "Right Leg_05"; X = sg * .5
    fin(K.shell(f"Foot{sx}", [(-2.0, .42, .8, .42, -.08, X), (-1.9, .45, .84, .45, -.08, X), (-1.78, .38, .56, .42, 0, X)],
                sides=16, power=2.4), g, "skin")
    for i, dx in enumerate((-.26, 0, .26)):
        horn(f"Foot{sx}_Claw{i}", (X + dx, -.86, -1.94), (X + dx, -.98, -1.95), (X + dx * 1.1, -1.08, -1.99), .055, g, "tooth", n=5, sides=6)

for ob in O.values():                                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
if TMP.users == 0: bpy.data.materials.remove(TMP)
sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_goblin.blend")
print("BUILT", len(O), "pieces")
