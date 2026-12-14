# Gobelin chaman v2, from the user's second picture (references/character-photo-2.jpg), Ominia method
# (roblox-character-modeling): standard R6 rig + the skill's Cel Paint shells as bare olive skin + the sheet
# (references/clothing-sheet.png, painted by make_sheet.py) projected panel by panel; modelled parts on top
# (skill rule: shoes, heads and hard add-ons are modelled), cel-shaded with a baked ramp (celkit.py):
#   - a big pointed bone worn as a helmet (hood open on the face, dark marks), glowing orange eyes, bony nose
#     ridge, tall open laughing mouth (face decal) with modelled canines and a pointed chin; muscles painted on the sheet;
#     long pointed ears with dark spots and green earrings;
#   - long messy dark purple hair down to the thighs, a few spiky strands sticking out;
#   - brown shaggy mantle open on the chest, three rows of hanging fringe;
#   - bone necklace with two small white skulls and bone fragments;
#   - torn brown-mauve wrap skirt with a rope belt, pink wrist wraps, grey leggings with pink leg warmers;
#   - wooden staff held in the right hand.
# v1 (first picture: skull mask with horns) is build_goblin.v1.bak.py. Whole character kept under 20,000 triangles.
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
    "skin":  [(0, "#3e4a1c"), (.42, "#5f6e2a"), (.62, "#8a9a3a"), (.85, "#a8b84e"), (.96, "#c4d06a")],
    "bone":  [(0, "#7c7a70"), (.4, "#aeaba0"), (.62, "#d6d3c8"), (.84, "#eeece4"), (.95, "#fbfaf6")],
    "spot":  [(0, "#2e2c26"), (.6, "#46423a")],
    "glow":  [(0, "#ff5a22"), (.5, "#ff9a50")],
    "hair":  [(0, "#16101f"), (.4, "#241b36"), (.65, "#382b4e"), (.86, "#4e3f6c"), (.96, "#66558a")],
    "cloth": [(0, "#2e2014"), (.42, "#4a3422"), (.66, "#644a30"), (.88, "#7e6040")],
    "cuff":  [(0, "#5e3a36"), (.42, "#8a5852"), (.66, "#ae7a72"), (.88, "#c89890")],
    "wrap":  [(0, "#2c2a30"), (.45, "#45424c"), (.7, "#5e5a66"), (.9, "#787482")],
    "rope":  [(0, "#3a2a24"), (.45, "#5a463a"), (.7, "#7a6454")],
    "wood":  [(0, "#2e1e10"), (.42, "#4e341c"), (.66, "#6e4e2c"), (.88, "#8e6c40")],
    "jade":  [(0, "#163e22"), (.45, "#2a6e3c"), (.75, "#4aa05c"), (.92, "#7cd08a")],
    "dark":  [(0, "#120c0c"), (.6, "#221616")],
}
K.init(ARM, RAMPS, D + "references/ramp.png", "Goblin")
def fin(ob, group, kind, extra=0.0, smooth=None):
    K.finish(ob, group, kind, extra, smooth); O[ob.name] = ob; return ob
def horn(name, p0, p1, p2, r, group, kind, n=7, sides=8, flat=1.0):
    RC.horn(name, V(p0), V(p1), V(p2), r, TMP, n=n, sides=sides, flat=flat, subdiv=0); return fin(bpy.data.objects[name], group, kind, smooth=True)
def loft(name, pts, radii, group, kind, sides=6, flat=1.0, up=(0, 0, 1), extra=0.0):
    RC.loft(name, [V(p) for p in pts], radii, TMP, sides=sides, flat=flat, up=up, subdiv=0); return fin(bpy.data.objects[name], group, kind, extra, smooth=True)
def ring_pt(a, bf, bb, t, p=2.2):
    """point of a K.shell section (half-width a, front / back depth) at parameter t (0 = +X, pi/2 = back)."""
    c, s = math.cos(t), math.sin(t)
    x = a * math.copysign(abs(c) ** (2 / p), c); y = math.copysign(abs(s) ** (2 / p), s)
    return V((x, y * (bb if y > 0 else bf), 0))
def solid(ob, t=.03):
    ob.modifiers.new("sol", 'SOLIDIFY').thickness = t; return ob
def plane(name, vs, fs):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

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
stretch_below(S["Cloth_Jacket"].data, 0.45, -0.1)                # bare torso down under the skirt
for n in ("Cloth_Sleeve_Left", "Cloth_Sleeve_Right"): stretch_below(S[n].data, 0.7, -0.02)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"): stretch_below(S[n].data, -0.2, -1.82)   # into the feet

BUDGET = {"Cloth_Jacket": 1800, "Cloth_Sleeve_Left": 1000, "Cloth_Sleeve_Right": 1000, "Cloth_Pants_Left": 900, "Cloth_Pants_Right": 900}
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
skin = flat("Goblin_Skin", (138, 154, 58))
for ob in (BODY, HEAD):
    ob.data.materials.clear(); ob.data.materials.append(skin); ob.visible_shadow = False
    for md in ob.modifiers:
        if md.type == "BEVEL": md.material = 0

# ================================================================ HEAD (Head_01)
# face decal: thin card on the R6 head front, alpha-clipped (glowing eyes, brows, wide laughing mouth with fangs)
me = bpy.data.meshes.new("Face"); me.from_pydata([(-.6, -.607, 1.9), (.6, -.607, 1.9), (.6, -.607, 3.1), (-.6, -.607, 3.1)], [], [(0, 1, 2, 3)])
uvl = me.uv_layers.new(name="SheetUV")
for li, uv in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = uv
fimg = bpy.data.images.load(D + "references/face.png"); fimg.pack()
me.materials.append(K.tex_mat("Goblin_Face", fimg, clip=True))
face = bpy.data.objects.new("Face", me); bpy.context.scene.collection.objects.link(face); K.attach(face, "Head_01"); O["Face"] = face
# bony triangular nose ridge from under the hood down to the upper lip
horn("Nose", (0, -.6, 2.86), (0, -.84, 2.68), (0, -.8, 2.47), .11, "Head_01", "skin", n=8, sides=8, flat=.85)
# modelled canines over the decal's, pointed chin under the mouth
for sg, sx in ((1, "L"), (-1, "R")):
    horn(f"Fang{sx}_Up", (sg * .22, -.6, 2.42), (sg * .22, -.64, 2.34), (sg * .23, -.635, 2.26), .04, "Head_01", "bone", n=5, sides=6)
    horn(f"Fang{sx}_Low", (sg * .2, -.6, 2.03), (sg * .2, -.635, 2.09), (sg * .21, -.63, 2.15), .032, "Head_01", "bone", n=5, sides=6)
fin(K.wedge("Chin", [(-.42, -.6, 2.0), (.42, -.6, 2.0), (.12, -.62, 1.86), (0, -.63, 1.76), (-.12, -.62, 1.86)], .08), "Head_01", "skin", -.1)
# bone helmet: a big pointed bone worn as a hood over the head, open on the face, thick rim, irregular dark marks
HS = [(2.0, .68, .71, .72), (2.4, .71, .74, .74), (2.8, .71, .76, .74), (3.1, .63, .7, .66), (3.35, .49, .56, .5, -.02),
      (3.6, .31, .38, .3, -.05), (3.85, .14, .18, .12, -.09), (4.08, 0, 0, 0, -.14)]
def smooth_secs(secs, k=2):                                         # extra in-between rings (Catmull-Rom), no subdivision
    out = []; pad = [secs[0]] + secs + [secs[-1]]
    for i in range(len(secs) - 1):
        a, b, c, d = [list(x) + [0.0] * (5 - len(x)) for x in pad[i:i + 4]]
        for j in range(k):
            t = j / k; out.append(tuple(.5 * (2 * b[m] + (-a[m] + c[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * t * t
                                              + (-a[m] + 3 * b[m] - 3 * c[m] + d[m]) * t ** 3) for m in range(5)))
    return out + [secs[-1]]
hood = K.shell("Mask", smooth_secs(HS), sides=36, power=2.2, close_bot=False, subdiv=0)
K.freeze(hood); bm = bmesh.new(); bm.from_mesh(hood.data)
def in_face(c): return c.y < -.25 and abs(c.x) < .54 and c.z < 2.88 + .1 * abs(c.x) / .54
bmesh.ops.delete(bm, geom=[f for f in bm.faces if in_face(f.calc_center_median())], context='FACES'); bm.to_mesh(hood.data); bm.free()
sol = hood.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = .06; sol.use_rim = True
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromObject(hood, bpy.context.evaluated_depsgraph_get())
def blotch(name, c, n, r, k=9):
    n = V(n).normalized(); up = V((0, 0, 1)) if abs(n.z) < .9 else V((0, 1, 0)); a = up.cross(n).normalized(); b = n.cross(a)
    pts = [c + (a * math.cos(2 * math.pi * i / k) * 1.3 + b * math.sin(2 * math.pi * i / k) * .8) * r * rnd.uniform(.55, 1.25) for i in range(k)]
    vs = [tuple(p) for p in pts] + [tuple(p - n * .02) for p in pts]
    fs = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)]
    ob = plane(name, vs, fs); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); bm.free()
    return fin(ob, "Head_01", "spot")
for k, (th, z, r) in enumerate([(-38, 3.02, .07), (30, 3.14, .055), (8, 3.45, .05), (-12, 3.7, .04), (62, 2.7, .06), (-66, 3.3, .065),
                                (90, 3.05, .05), (-95, 2.55, .07), (120, 2.3, .05), (140, 3.25, .06), (180, 2.9, .07), (-150, 2.45, .06),
                                (-165, 3.5, .05), (45, 3.62, .04), (-120, 2.95, .05), (160, 2.25, .055)]):
    t = math.radians(th); d = V((math.sin(t), -math.cos(t), 0))
    hit, nrm, _, _ = bvh.ray_cast(V((0, 0, z)) + d * 3, -d)
    if hit and hit.xy.dot(d.xy) > 0: blotch(f"Mask_Spot{k}", hit + nrm * .012, nrm, r)
fin(hood, "Head_01", "bone")
for sg, sx in ((1, "L"), (-1, "R")):
    # long pointed ears sticking out sideways, dark spots, green earring
    fin(K.wedge(f"Ear{sx}", [(sg * .56, -.2, 2.42), (sg * .58, .16, 2.66), (sg * 1.62, .0, 2.86), (sg * .98, -.12, 2.56)], .07), "Head_01", "skin")
    for i, (x, z, r) in enumerate(((.9, 2.62, .05), (1.18, 2.72, .04), (1.36, 2.8, .03))):
        fin(K.disc(f"Ear{sx}_Spot{i}", (sg * x, -.15 + .04 * (x - .9), z), (0, -1, 0), r, r * .8, .02, 8), "Head_01", "spot")
    ring = [(sg * (.84 + .07 * math.sin(a)), -.14, 2.44 - .07 * math.cos(a)) for a in [2 * math.pi * k / 10 for k in range(11)]]
    loft(f"Ear{sx}_Ring", ring, [.022] * 11, "Head_01", "jade", sides=5)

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
def around(x, y): return math.atan2(x, -y) / (2 * math.pi) + .5           # .5 = front, seam at the back
def open_front(x, y): return y < -.25 and abs(x) < .8
# shaggy mantle over the shoulders, open on the chest
MSEC = [(1.12, 2.24, .76, .8), (1.5, 2.28, .78, .82), (1.88, 2.26, .76, .8), (2.1, 2.08, .72, .76), (2.2, 1.4, .64, .7), (2.27, .66, .52, .6, .04)]
MPOW = 4
mant = K.shell("Mantle", MSEC, sides=48, power=MPOW, subdiv=0, close_top=False, close_bot=False)
K.freeze(mant); bm = bmesh.new(); bm.from_mesh(mant.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if open_front(*f.calc_center_median()[:2])], context='FACES'); bm.to_mesh(mant.data); bm.free()
textured(solid(mant), "Torso_00", lambda x, y, z: uv_in("mantle", around(x, y), lin(z, 1.12, 2.22)))
# hanging fringe: three rows of ragged strips
def fringe(name, z, a, bf, bb, n, lmin, lmax, w, push=1.03, pw=MPOW):
    vs, fs = [], []
    for k in range(n):
        t = 2 * math.pi * (k + .5 * (z > 1.5)) / n; p = ring_pt(a, bf, bb, t, pw) * push; p.z = z
        if open_front(p.x, p.y): continue
        tg = (ring_pt(a, bf, bb, t + .01, pw) - ring_pt(a, bf, bb, t - .01, pw)).normalized(); L = rnd.uniform(lmin, lmax)
        o = V((p.x, p.y, 0)).normalized() * .05 * L / lmax; b = p + o + V((0, 0, -L))
        i = len(vs); hw = w * rnd.uniform(.8, 1.15) / 2
        vs += [tuple(p - tg * hw), tuple(p + tg * hw), tuple(b + tg * hw * .8 + V((0, 0, rnd.uniform(.02, .1)))), tuple(b), tuple(b - tg * hw * .8 + V((0, 0, rnd.uniform(.02, .1))))]
        fs.append((i, i + 1, i + 2, i + 3, i + 4))
    return fin(solid(plane(name, vs, fs), .025), "Torso_00", "cloth", smooth=False)
fringe("Mantle_Fringe0", 1.15, 2.24, .76, .8, 44, .28, .5, .28, 1.03)
fringe("Mantle_Fringe1", 1.52, 2.28, .78, .82, 44, .3, .44, .28, 1.05)
fringe("Mantle_Fringe2", 1.9, 2.26, .76, .8, 44, .28, .4, .28, 1.07)
# ================================================================ HAIR (Torso_00: long, it hangs over the back)
def mantle_back(x, z):
    """back surface y of the mantle at (x, z) (0 above / beside it)."""
    if z > MSEC[-1][0] or z < MSEC[0][0] - .5: return 0.0
    z = max(z, MSEC[0][0])
    for A, B in zip(MSEC, MSEC[1:]):
        if A[0] <= z <= B[0]:
            f = (z - A[0]) / (B[0] - A[0]); a = A[1] + (B[1] - A[1]) * f; bb = A[3] + (B[3] - A[3]) * f
            if abs(x) >= a: return 0.0
            return bb * (1 - abs(x / a) ** MPOW) ** (1 / MPOW)
    return 0.0
def hair_strand(name, th, zend, flare=1.0, w=.13, drift=0.0):
    t = math.radians(th); out = V((math.sin(t), -math.cos(t), 0)); xs = 1.65 * math.sin(t)
    pts = [V((0, 0, 2.92)) + out * .55, V((0, 0, 2.4)) + out * .95]
    n = 8
    for i in range(1, n + 1):
        f = i / n; z = 2.4 + (zend - 2.4) * f; x = (.95 * math.sin(t)) + (xs - .95 * math.sin(t)) * min(1, f * 2.2)
        x = x * (1 + .1 * f * flare) + drift * f * f; y = max(-math.cos(t) * .95, mantle_back(x, z) + .13 + .1 * f * flare)
        pts.append(V((x, y, z)))
    radii = [w * .7, w] + [w * (1 - i / n) ** .8 for i in range(1, n + 1)]
    return loft(name, pts, radii, "Torso_00", "hair", sides=5, flat=2.4, up=tuple(out), extra=.12)
for k, th in enumerate(range(96, 266, 10)):
    back = 1 - abs(th - 180) / 90                                  # 1 at the back, 0 at the sides
    zend = .7 - 1.7 * back + rnd.uniform(-.25, .2)
    hair_strand(f"Hair{k}", th + rnd.uniform(-4, 4), zend, flare=1 + (1 - back), w=.13 + .03 * back, drift=rnd.uniform(-.15, .15))
for k, (th, tip) in enumerate([(84, (1.55, .35, 2.95)), (100, (1.6, .5, 2.4)), (-84, (-1.55, .35, 2.95)), (-100, (-1.62, .5, 2.35)),
                              (150, (.9, 1.1, 3.25)), (-150, (-.9, 1.1, 3.2)), (110, (1.7, .8, 2.6)), (-112, (-1.7, .8, 2.55))]):
    t = math.radians(th); out = V((math.sin(t), -math.cos(t), 0)); r0 = V((0, 0, 2.86)) + out * .56
    horn(f"Hair_Spike{k}", r0, (r0 + V(tip)) / 2 + V((0, 0, .1)), tip, .1, "Head_01", "hair", n=6, sides=5, flat=2.0)

# bone necklace: two cords, two small skulls, bone fragments
def skull(name, c, r):
    cx, cy, cz = c
    fin(K.shell(name, [(cz - .95 * r, .42 * r, .5 * r, .4 * r, cy, cx), (cz - .55 * r, .62 * r, .8 * r, .6 * r, cy, cx), (cz - .2 * r, .8 * r, .9 * r, .7 * r, cy, cx),
                       (cz + .3 * r, .9 * r, .95 * r, .8 * r, cy, cx), (cz + .75 * r, .7 * r, .75 * r, .65 * r, cy, cx), (cz + r, 0, 0, 0, cy, cx)],
                sides=12, power=2.2), "Torso_00", "bone", .06)
    for sg in (-1, 1):
        fin(K.disc(f"{name}_Eye{'L' if sg > 0 else 'R'}", (cx + sg * .36 * r, cy - .9 * r, cz + .02 * r), (0, -1, -.15), .24 * r, .26 * r, .02, 8), "Torso_00", "dark")
    fin(K.disc(f"{name}_Nose", (cx, cy - .88 * r, cz - .38 * r), (0, -1, -.3), .08 * r, .12 * r, .02, 6), "Torso_00", "dark")
    for i in range(-2, 3): fin(K.disc(f"{name}_Tooth{i + 2}", (cx + i * .14 * r, cy - .72 * r, cz - .72 * r), (0, -1, -.2), .045 * r, .1 * r, .02, 4), "Torso_00", "dark")
cord1 = [(-.62, -.42, 2.02), (-.42, -.6, 1.75), (-.14, -.64, 1.58), (.14, -.64, 1.6), (.42, -.6, 1.78), (.62, -.42, 2.02)]
cord2 = [(-.78, -.4, 2.0), (-.6, -.6, 1.5), (-.3, -.64, 1.18), (.12, -.66, 1.12), (.46, -.64, 1.3), (.7, -.58, 1.62), (.8, -.4, 2.0)]
loft("Necklace_Cord0", cord1, [.018] * len(cord1), "Torso_00", "rope", sides=5)
loft("Necklace_Cord1", cord2, [.018] * len(cord2), "Torso_00", "rope", sides=5)
skull("Necklace_Skull0", (-.04, -.7, 1.5), .12)
skull("Necklace_Skull1", (.14, -.74, .98), .18)
for i, (cord, f) in enumerate([(cord1, .18), (cord1, .82), (cord2, .14), (cord2, .3), (cord2, .7), (cord2, .86)]):
    k = f * (len(cord) - 1); j = min(int(k), len(cord) - 2); a, b = V(cord[j]), V(cord[j + 1]); p = a.lerp(b, k - j) + V((0, -.03, 0))
    tg = (b - a).normalized(); dn = V((0, 0, -1))
    horn(f"Necklace_Bone{i}", p, p + dn * .08 + tg * .02, p + dn * .17 + tg * .05 + V((0, -.02, 0)), .035, "Torso_00", "bone", n=5, sides=6)
# rope belt, torn wrap skirt (legs swing under it)
fin(K.shell("Belt", [(.1, 1.1, .64, .64), (.26, 1.1, .64, .64)], sides=28, power=5, close_top=False, close_bot=False, subdiv=0), "Torso_00", "rope", smooth=True)
sk = K.shell("Skirt", [(.18, 1.06, .62, .62), (-.3, 1.12, .66, .66), (-.8, 1.18, .7, .7), (-1.15, 1.22, .72, .72)], sides=36, power=4,
             close_top=False, close_bot=False, subdiv=0)
for v in sk.data.vertices:
    if v.co.z < -1.1:
        k = v.index % 36; front = max(0, -v.co.y / .72) * max(0, 1 - abs(v.co.x) / .7)
        v.co.z += (-.16 if k % 2 else .06) + rnd.uniform(-.12, .1) - .35 * front
textured(solid(sk, .025), "Torso_00", lambda x, y, z: uv_in("skirt", around(x, y), lin(z, -1.6, .26)))
fin(K.wedge("Skirt_Knot", [(.42, -.68, .24), (.62, -.67, .22), (.66, -.7, -.12), (.5, -.71, -.4), (.38, -.7, -.02)], .04), "Torso_00", "cloth", .05)

# ================================================================ ARMS: pink wrist wraps, staff in the right hand
for sg, sx in ((1, "L"), (-1, "R")):
    g = "Left Arm_02" if sg > 0 else "Right Arm_03"; X = sg * 1.5
    fin(K.shell(f"Wrist{sx}", [(.06, .54, .54, .54, 0, X), (.18, .555, .555, .555, 0, X), (.32, .54, .54, .54, 0, X)], sides=20, power=4,
                close_top=False, close_bot=False, subdiv=0), g, "cuff", smooth=True)
    fin(K.shell(f"Wrist{sx}_Band", [(.22, .57, .57, .57, 0, X), (.28, .57, .57, .57, 0, X)], sides=20, power=4,
                close_top=False, close_bot=False, subdiv=0), g, "cuff", -.1, smooth=True)
SX, SY = -1.5, -.68
staff = [(SX + .05, SY + .02, -1.95), (SX + .02, SY, -1.2), (SX - .02, SY - .01, -.4), (SX, SY, .2), (SX + .03, SY - .02, .9),
         (SX - .01, SY, 1.6), (SX + .04, SY + .02, 2.1), (SX + .07, SY + .02, 2.35), (SX + .05, SY, 2.5), (SX + .1, SY + .03, 2.66), (SX + .14, SY + .05, 2.74)]
loft("Staff", staff, [.06, .065, .07, .07, .07, .075, .08, .11, .09, .06, 0], "Right Arm_03", "wood", sides=7)
for i, (z, r) in enumerate(((.95, .085), (1.75, .09))):
    fin(K.shell(f"Staff_Knot{i}", [(z - .05, r, r, r, SY, SX + .02), (z + .05, r, r, r, SY, SX + .02)], sides=8, power=2, subdiv=0), "Right Arm_03", "wood", -.1, smooth=True)
fin(K.shell("Staff_Grip", [(.04, .16, .13, .18, SY + .08, SX), (.14, .19, .15, .2, SY + .08, SX), (.28, .18, .14, .19, SY + .08, SX), (.36, .12, .1, .14, SY + .08, SX)],
            sides=12, power=2.4), "Right Arm_03", "skin")

# ================================================================ LEGS: pink leg warmers, wrapped feet
for sg, sx in ((1, "L"), (-1, "R")):
    g = "Left Leg_04" if sg > 0 else "Right Leg_05"; X = sg * .5
    fin(K.shell(f"Warmer{sx}", [(-1.98, .53, .56, .54, 0, X), (-1.8, .57, .6, .58, 0, X), (-1.6, .55, .58, .56, 0, X), (-1.42, .58, .61, .59, 0, X),
                                (-1.28, .54, .57, .55, 0, X)], sides=20, power=3.2, close_top=False, close_bot=False), g, "cuff", smooth=True)
    fin(K.shell(f"Foot{sx}", [(-2.0, .42, .78, .42, -.06, X), (-1.9, .45, .82, .45, -.06, X), (-1.78, .36, .54, .4, 0, X)], sides=16, power=2.4), g, "wrap")

for ob in O.values():                                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
if TMP.users == 0: bpy.data.materials.remove(TMP)
sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_goblin.blend")
print("BUILT", len(O), "pieces")
