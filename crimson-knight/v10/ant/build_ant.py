# Fourmi d'ombre (shadow ant soldier), inspired by the user's reference (references/character-photo.jpg): an insect
# knight in black chitin. Built on the standard R6 rig of the roblox-game-studio skill (anime-r6 / Ominia assets),
# fully MODELLED (no clothing sheet: no image-generation credits left), with the creature kit of the skill
# (scripts/blender/rbx_creature.py: loft, horn, spike_row, CREST / BLADE sections).
#   - silhouette from the reference: pointed insect head with V-shaped red eyes, central ridge and mandibles, two long
#     whip antennae over the shoulders, spiky pauldrons, segmented chest and abs, thin waist, long arms with spined
#     forearms, red elbow gems and hooked claws, translucent lavender wings folded behind, pale loincloth, long spiky
#     legs with knee spikes and bird-like clawed feet;
#   - the R6 body blocks are hidden: every part is a closed shell (the waist can be thinner than the R6 torso);
#   - colour = lighting BAKED into the texture (skill rule): each face gets a UV on a cel ramp (ramp.png) chosen from
#     its rest normal against a key light, so the black chitin shows hard purple-grey highlights like the manhwa;
#     wings use their own painted texture (wing.png, veins, alpha). Unlit emission preview, base colour for export.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_ant.py   (Blender 5.x)
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-game-studio/anime-r6")).replace("\\", "/") + "/"
KIT = os.path.expanduser("~/.claude/skills/roblox-game-studio/scripts/blender")
sys.path.insert(0, KIT)
import rbx_creature as RC

bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico:
    ico.hide_render = True; ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
for ob in (BODY, HEAD):                                         # every part is a modelled shell
    ob.hide_render = True; ob.hide_viewport = True
O = {}
rnd = random.Random(7)
# ANT_OMINIA=1 (set by build_ant_ominia.py): the body shells come from the skill's Cel Paint shapes + the clothing
# sheet instead, so the closed chitin shells and the plates painted on the sheet are dropped here and nothing is saved.
OMINIA = bool(os.environ.get("ANT_OMINIA"))
SKIP = {"Torso_Shell", "Torso_PecL", "Torso_PecR", "Torso_Collar", "Torso_Waist"} | {f"Torso_Ab{s}{i}" for s in "LR" for i in range(3)} | \
       {f"{k}{s}_{p}" for s in "LR" for k, p in (("Arm", "Shell"), ("Arm", "Guard"), ("Arm", "Upper"), ("Leg", "Shell"), ("Leg", "Thigh"),
                                                    ("Leg", "Knee"), ("Leg", "ShinKeel"))} if OMINIA else set()
SKIP_PREFIX = tuple(x for x in os.environ.get("ANT_SKIP_EXTRA", "").split(",") if x)   # more pieces to drop (name prefixes)
V = Vector

# ---------------------------------------------------------------- cel ramp atlas (lighting baked into the texture)
RAMPS = {   # row: list of (start, hex) steps, left (shadow) -> right (light)
    "chitin": [(0, "#050409"), (.55, "#0c0b14"), (.74, "#1a1928"), (.87, "#323049"), (.96, "#5d5a7c")],
    "plate":  [(0, "#06050b"), (.5, "#100f1a"), (.7, "#222134"), (.85, "#403e5a"), (.95, "#77749a")],
    "claw":   [(0, "#050408"), (.55, "#121119"), (.8, "#2c2b3a"), (.93, "#5a586e")],
    "eye":    [(0, "#ff2e3e"), (.6, "#ff5a64"), (.9, "#ffc0c4")],
    "gem":    [(0, "#2c050b"), (.4, "#6a0f1c"), (.75, "#b0283a"), (.92, "#ff7080")],
    "cloth":  [(0, "#5f6c86"), (.45, "#8f9db4"), (.68, "#bccad9"), (.86, "#e6edf4")],
    "membrane": [(0, "#2a2440"), (.5, "#3c3458")],
}
ROW = {k: i for i, k in enumerate(RAMPS)}; RW, RH, NR = 256, 8, len(RAMPS)
def hexrgb(h): h = h.lstrip("#"); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def make_ramp():
    px = np.zeros((NR * RH, RW, 4), np.float32)
    for k, steps in RAMPS.items():
        r = ROW[k]
        for x in range(RW):
            u = x / (RW - 1); c = steps[0][1]
            for s, h in steps:
                if u >= s: c = h
            px[r * RH:(r + 1) * RH, x, :3] = np.array(hexrgb(c)) / 255; px[r * RH:(r + 1) * RH, x, 3] = 1
    px = px[::-1]                                               # Blender images are stored bottom row first
    img = bpy.data.images.new("ant_ramp", RW, NR * RH, alpha=True); img.pixels = px.ravel().tolist()
    img.filepath_raw = D + "references/ramp.png"; img.file_format = 'PNG'; img.save(); img.pack(); return img

def make_wing_tex(n=512):
    """Lavender membrane: darker root, lighter edge band, dark veins along the wing, dark rim. alpha ~0.62."""
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1)                      # u along the wing (root 0 -> tip 1), v across
    u, v = xx, yy
    base = np.stack([.52 + .25 * u, .46 + .22 * u, .72 + .18 * u], -1)
    vein = np.zeros_like(u)
    for c0, c1 in ((.5, .5), (.3, .2), (.7, .8), (.4, .05), (.6, .95), (.15, .35), (.85, .65)):
        cv = c0 + (c1 - c0) * u ** 1.2
        vein = np.maximum(vein, np.clip(1 - np.abs(v - cv) / (.012 + .01 * (1 - u)), 0, 1))
    for k in range(1, 6):                                       # cross veins
        cu = k / 6 + .03 * np.sin(v * 7 + k)
        vein = np.maximum(vein, np.clip(1 - np.abs(u - cu) / .008, 0, 1) * .8)
    edge = np.clip(1 - np.minimum(v, 1 - v) / .05, 0, 1)
    col = base * (1 - .75 * vein[..., None]) * (1 - .6 * edge[..., None])
    a = np.clip(.58 + .35 * vein + .4 * edge, 0, 1)
    px = np.concatenate([col, a[..., None]], -1)[::-1].astype(np.float32)
    img = bpy.data.images.new("ant_wing", n, n, alpha=True); img.pixels = px.ravel().tolist()
    img.filepath_raw = D + "references/wing.png"; img.file_format = 'PNG'; img.save(); img.pack(); return img

def tex_mat(name, image, blend=False):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree: mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'; tex.interpolation = 'Closest'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if blend:
        tex.interpolation = 'Linear'
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
        try:
            mat.surface_render_method = 'BLENDED'
        except Exception:
            pass
        mat.use_backface_culling = False
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat

RAMP = make_ramp(); WING = make_wing_tex()
MAT = tex_mat("Ant_Ramp", RAMP); WMAT = tex_mat("Ant_Wing", WING, blend=True)
TMP = bpy.data.materials.new("tmp")

# ---------------------------------------------------------------- piece pipeline: build -> freeze -> bake shade UV -> rig
KEY = V((-.45, -.72, .55)).normalized(); RIM = V((.55, .6, .35)).normalized()
def finish(ob, group, kind, extra_light=0.0):
    """Apply modifiers, give every face a ramp UV from its normal (key light + a little back rim), parent to bone."""
    if ob.name in SKIP or (SKIP_PREFIX and ob.name.startswith(SKIP_PREFIX)):
        me = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return None
    smooth = any(m.type == 'SUBSURF' for m in ob.modifiers)       # shells: smooth cel bands; spikes/plates: facets
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world); old = ob.data; ob.data = me; ob.matrix_world = Matrix.Identity(4)
    for m in list(ob.modifiers): ob.modifiers.remove(m)
    if old.users == 0: bpy.data.meshes.remove(old)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    bpy.context.scene.collection.objects.link(ob)
    for uvl in list(me.uv_layers): me.uv_layers.remove(uvl)
    uvl = me.uv_layers.new(name="SheetUV"); r = ROW[kind]; v = 1 - (r + .5) / NR
    def shade(n):
        s = .5 + .5 * n.dot(KEY); s = s ** 1.35 + .3 * max(0, n.dot(RIM)) ** 3 + extra_light
        return min(max(s, .0), .995)
    vsh = [shade(vt.normal) for vt in me.vertices] if smooth else None
    for p in me.polygons:
        fs = shade(p.normal)
        for li in p.loop_indices: uvl.data[li].uv = (vsh[me.loops[li].vertex_index] if smooth else fs, v)
        p.use_smooth = smooth
    me.materials.clear(); me.materials.append(MAT)
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.vertex_groups.new(name=group).add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False
    O[ob.name] = ob; return ob

def shell(name, secs, sides=28, power=2.6, close_top=True, close_bot=True):
    """Closed shell from horizontal superellipse sections (z, half-width, front depth, back depth[, y shift])."""
    bm = bmesh.new(); rings = []
    for sec in secs:
        z, a, bf, bb = sec[:4]; yc = sec[4] if len(sec) > 4 else 0.0
        if a < 1e-4:
            rings.append([bm.verts.new((0, yc, z))]); continue
        ring = []
        for k in range(sides):
            t = 2 * math.pi * k / sides; c, s = math.cos(t), math.sin(t)
            x = a * math.copysign(abs(c) ** (2 / power), c); yy = math.copysign(abs(s) ** (2 / power), s)
            y = yc + (yy * bb if yy > 0 else yy * bf)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(sides):
            k1 = (k + 1) % sides
            if len(A) == 1: bm.faces.new((A[0], B[k], B[k1]))
            elif len(B) == 1: bm.faces.new((A[k], A[k1], B[0]))
            else: bm.faces.new((A[k], A[k1], B[k1], B[k]))
    if close_bot and len(rings[0]) > 2: bm.faces.new(rings[0])
    if close_top and len(rings[-1]) > 2: bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("sub", 'SUBSURF').levels = 1; return ob

def wedge(name, pts, thick):
    P = [V(p) for p in pts]; n = (P[1] - P[0]).cross(P[2] - P[0]).normalized() * thick / 2
    vs = [tuple(p - n) for p in P] + [tuple(p + n) for p in P]; k = len(P)
    fs = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    b = ob.modifiers.new("bev", 'BEVEL'); b.width = min(.02, thick * .3); b.segments = 1; return ob

def mirror(fn, *a, **k):
    for sg, sfx in ((1, "L"), (-1, "R")):
        fn(sg, sfx, *a, **k)

# ================================================================ HEAD (Head_01)
# insect head: narrow chin, wide at the eyes, pointed crown; covers the R6 head box (x/y +-0.6, z 1.9..3.1)
finish(shell("Head_Shell", [(1.86, .2, .3, .3), (2.05, .4, .56, .46), (2.32, .6, .66, .6), (2.62, .68, .68, .64),
                            (2.9, .64, .64, .64), (3.12, .5, .56, .6, .03), (3.34, .3, .4, .46, .06), (3.52, .1, .2, .26, .1),
                            (3.62, 0, 0, 0, .14)], power=2.3), "Head_01", "chitin")
# central ridge from the chin up over the crown (reference: vertical keel between the eyes)
finish(wedge("Head_Keel", [(0, -.36, 1.88), (0, -.72, 2.35), (0, -.73, 2.8), (0, -.62, 3.2), (0, -.36, 3.5), (0, -.1, 3.66),
                           (0, .1, 3.62), (0, -.25, 3.3), (0, -.5, 2.8), (0, -.45, 2.2)], .07), "Head_01", "plate", .08)
# brow plates in a V over the eyes (angry), cheek plates, jaw plates
for sg in (1, -1):
    sx = "L" if sg > 0 else "R"
    finish(wedge(f"Head_Brow{sx}", [(sg * .06, -.74, 2.86), (sg * .62, -.6, 3.06), (sg * .66, -.52, 2.96), (sg * .1, -.7, 2.76)], .06), "Head_01", "plate", .06)
    finish(wedge(f"Head_Cheek{sx}", [(sg * .2, -.7, 2.5), (sg * .66, -.5, 2.62), (sg * .62, -.42, 2.2), (sg * .3, -.58, 2.12)], .05), "Head_01", "chitin")
    # mandibles: hooked BLADE horns from the jaw sides, curling in under the chin
    RC.horn(f"Head_Mandible{sx}", (sg * .42, -.5, 2.12), (sg * .44, -.9, 1.86), (sg * .1, -.86, 1.7), .1, TMP, n=7, sides=6,
            shape=RC.BLADE, subdiv=0, up=(0, 0, 1))
    finish(bpy.data.objects[f"Head_Mandible{sx}"], "Head_01", "claw")
    # eyes: slanted almonds rising outward (the V of the reference), glowing red, just proud of the face
    eye = [(sg * .08, -.75, 2.64), (sg * .3, -.72, 2.76), (sg * .52, -.62, 2.86), (sg * .42, -.66, 2.7), (sg * .2, -.72, 2.6)]
    finish(wedge(f"Head_Eye{sx}", eye, .04), "Head_01", "eye", 1.0)
    # antenna: thin whip from the forehead, up, out over the shoulder and down past the elbow
    pts = [V((sg * .14, -.5, 3.3))]
    c = [V((sg * .14, -.5, 3.3)), V((sg * .5, -.6, 4.3)), V((sg * 2.0, -.25, 3.9)), V((sg * 2.45, -.05, 1.1))]
    pts = [c[0] * (1 - t) ** 3 + c[1] * 3 * t * (1 - t) ** 2 + c[2] * 3 * t * t * (1 - t) + c[3] * t ** 3 for t in (k / 23 for k in range(24))]
    RC.loft(f"Head_Antenna{sx}", pts, [.05 - .035 * (k / 23) for k in range(24)], TMP, sides=6, subdiv=0)
    finish(bpy.data.objects[f"Head_Antenna{sx}"], "Head_01", "plate", .1)
# crown spikes: a short row raking back from the point
for i, (y, z, L) in enumerate(((.05, 3.55, .35), (.3, 3.35, .3), (.48, 3.08, .25))):
    RC.horn(f"Head_Spike{i}", (0, y, z), (0, y + L * .7, z + L * .5), (0, y + L * 1.3, z + L * .2), .09, TMP, n=5, sides=6, subdiv=0)
    finish(bpy.data.objects[f"Head_Spike{i}"], "Head_01", "plate")

# ================================================================ TORSO (Torso_00)
finish(shell("Torso_Shell", [(-.08, .7, .46, .46), (.25, .62, .42, .42), (.62, .74, .48, .48), (1.05, .92, .54, .52),
                             (1.48, 1.02, .58, .54), (1.82, 1.0, .56, .52), (2.02, .82, .48, .46), (2.12, .45, .36, .36)],
                   power=2.8), "Torso_00", "chitin")
def pec(sg, sx):
    ob = shell(f"Torso_Pec{sx}", [(1.26, .3, .05, .05), (1.4, .4, .12, .1), (1.7, .42, .13, .1), (1.92, .32, .06, .05)], sides=16, power=3)
    ob.location = (sg * .46, -.52, 0); ob.rotation_euler = (0, sg * math.radians(-8), 0); finish(ob, "Torso_00", "plate", .05)
mirror(pec)
def abs_plates(sg, sx):
    for i, z in enumerate((.42, .7, .98)):
        ob = shell(f"Torso_Ab{sx}{i}", [(z, .22, .04, .03), (z + .06, .25, .08, .05), (z + .19, .25, .08, .05), (z + .24, .2, .03, .03)], sides=12, power=3.5)
        ob.location = (sg * .25, -.47 + .03 * i, 0); finish(ob, "Torso_00", "plate", .02 * i)
mirror(abs_plates)
# collar plates and the spine ridge
finish(wedge("Torso_Collar", [(-.5, -.46, 2.06), (.5, -.46, 2.06), (.36, -.55, 1.86), (0, -.62, 1.74), (-.36, -.55, 1.86)], .08), "Torso_00", "plate")
RC.spike_row("Torso_Spine", [V((0, .5, .3)), V((0, .56, 1.0)), V((0, .56, 1.6)), V((0, .48, 2.0))], [.1, .12, .12, .1], TMP, 5, .32,
             up=(0, 1, 0), lean=.5, hook=.1, seed=3)
finish(bpy.data.objects["Torso_Spine"], "Torso_00", "plate")
# segmented waist band + the pale loincloth hanging in front between the legs
finish(shell("Torso_Waist", [(.02, .76, .5, .5), (.1, .8, .53, .53), (.2, .74, .48, .48)], sides=24, power=2.4), "Torso_00", "plate")
cl_v, cl_f = [], []
for j in range(9):
    t = j / 8; z = .08 - t * 1.62; w = .3 - .16 * t; y = -.56 - .12 * math.sin(t * math.pi * .8) + .05 * t
    sway = .04 * math.sin(t * 5)
    cl_v += [(-w + sway, y, z), (sway, y - .03, z), (w + sway, y, z)]
cl_v.append((.02, -.5, -1.66))                                   # torn point
for j in range(8):
    a = 3 * j
    cl_f += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
me = bpy.data.meshes.new("Loincloth"); me.from_pydata(cl_v, [], cl_f); me.update()
cloth = bpy.data.objects.new("Loincloth", me); bpy.context.scene.collection.objects.link(cloth)
cloth.modifiers.new("sol", 'SOLIDIFY').thickness = .03
finish(cloth, "Torso_00", "cloth", -.05)

# wings: a pair of long membranes folded down the back, wider than the torso so they show beside it and below the arms
def wing(sg, sx):
    root, tip = V((sg * .34, .62, 1.82)), V((sg * 2.45, 1.0, -.25))
    vs, uvs, fs = [], [], []
    N, M = 14, 4
    ax = (tip - root); L = ax.length; ax.normalize(); side = V((0, 1, 0)).cross(ax).normalized()
    if side.x * sg < 0: side = -side
    for i in range(N + 1):
        u = i / N; w = .7 * math.sin(math.pi * min(1, u * 1.08)) ** .8 * (1 - .25 * u) + .03
        for j in range(M + 1):
            v = j / M; off = (v - .5) * w
            p = root + ax * (L * u) + side * off + V((0, .12 * math.sin(math.pi * u) + .05 * (v - .5), 0))
            vs.append(tuple(p)); uvs.append((u, v))
    for i in range(N):
        for j in range(M):
            a = i * (M + 1) + j; fs.append((a, a + 1, a + M + 2, a + M + 1))
    me = bpy.data.meshes.new(f"Wing{sx}"); me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(f"Wing{sx}", me); bpy.context.scene.collection.objects.link(ob)
    uvl = me.uv_layers.new(name="SheetUV")
    for p in me.polygons:
        for li in p.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(WMAT)
    ob.parent = ARM; ob.matrix_parent_inverse.identity()
    ob.vertex_groups.new(name="Torso_00").add(list(range(len(vs))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False; O[ob.name] = ob
mirror(wing)

# ================================================================ ARMS (Left Arm_02 = +X)
def arm(sg, sx):
    g = "Left Arm_02" if sg > 0 else "Right Arm_03"; X = sg * 1.5
    # upper arm + elbow pinch + flared forearm, one closed shell
    ob = shell(f"Arm{sx}_Shell", [(-.02, .3, .32, .32), (.15, .44, .46, .44), (.5, .52, .52, .48), (.85, .48, .48, .46), (1.05, .36, .38, .36),
                                  (1.2, .4, .42, .4), (1.6, .44, .45, .43), (1.95, .42, .43, .41), (2.05, .26, .28, .28)], sides=20, power=2.7)
    ob.location = (X, 0, 0); finish(ob, g, "chitin")
    # forearm guard plate on the outer side with a row of jagged spines (reference: blades along the forearm)
    ob = shell(f"Arm{sx}_Guard", [(.1, .14, .3, .3), (.3, .2, .44, .42), (.8, .2, .46, .44), (1.0, .12, .3, .3)], sides=12, power=3)
    ob.location = (X + sg * .42, 0, 0); finish(ob, g, "plate", .04)
    RC.spike_row(f"Arm{sx}_Spines", [V((X + sg * .5, 0, .12)), V((X + sg * .56, 0, .55)), V((X + sg * .5, 0, 1.0))], [.15, .18, .15], TMP, 4, .46,
                 up=(sg, 0, 0), lean=.65, hook=.2, seed=11 + sg)
    finish(bpy.data.objects[f"Arm{sx}_Spines"], g, "plate")
    # raised plate on the outer upper arm with two short blades (segmented armour, not a smooth sleeve)
    ob = shell(f"Arm{sx}_Upper", [(1.2, .12, .3, .28), (1.35, .18, .42, .4), (1.7, .18, .42, .4), (1.82, .1, .28, .26)], sides=12, power=3)
    ob.location = (X + sg * .36, 0, 0); finish(ob, g, "plate", .03)
    RC.spike_row(f"Arm{sx}_UpperSpines", [V((X + sg * .5, 0, 1.25)), V((X + sg * .55, 0, 1.5)), V((X + sg * .5, 0, 1.75))], [.1, .12, .1], TMP, 2, .3,
                 up=(sg, 0, 0), lean=.5, hook=.15, seed=41 + sg)
    finish(bpy.data.objects[f"Arm{sx}_UpperSpines"], g, "plate")
    # red gem at the elbow, outer side
    ob = shell(f"Arm{sx}_Gem", [(.98, .0, 0, 0), (1.02, .08, .14, .14), (1.12, .1, .17, .17), (1.22, .08, .14, .14), (1.26, 0, 0, 0)], sides=10, power=2)
    for vtx in ob.data.vertices:                               # shell axis (z) -> outward X, on the outer elbow
        x, y, z = vtx.co; vtx.co = (X + sg * (.4 + (z - .98) * .5), y - .02, 1.12 + x)
    finish(ob, g, "gem", .05)
    # spiky pauldron: domed shell over the shoulder + jagged spikes raking up and out
    ob = shell(f"Pauldron{sx}", [(1.62, .5, .52, .5), (1.8, .6, .58, .56), (2.02, .58, .56, .54), (2.18, .42, .44, .42), (2.26, 0, 0, 0)],
               sides=20, power=2.2)
    ob.location = (X + sg * .12, 0, 0); finish(ob, g, "plate", .03)
    for i, (dz, dy, out_, up_, L) in enumerate(((2.2, -.25, .9, .5, .75), (2.05, .1, 1.0, .25, .85), (1.85, -.05, 1.0, -.05, .6),
                                                (2.32, .2, .55, .8, .5), (1.75, .38, .8, .1, .45))):
        r0 = V((X + sg * .62, dy, dz)); d = V((sg * out_, dy * .5, up_)).normalized()
        RC.horn(f"Pauldron{sx}_Spike{i}", r0, r0 + d * L * .55 + V((0, 0, .08)), r0 + d * L + V((0, 0, L * .25)), .13, TMP, n=6, sides=6, subdiv=0,
                shape=RC.BLADE, up=(0, 1, 0))
        finish(bpy.data.objects[f"Pauldron{sx}_Spike{i}"], g, "plate")
    # hand: knuckle block + four hooked claws curling forward and in
    ob = shell(f"Hand{sx}", [(-.42, .26, .3, .26), (-.3, .36, .38, .34), (-.08, .38, .4, .36), (.02, .3, .32, .3)], sides=16, power=2.8)
    ob.location = (X, -.04, 0); finish(ob, g, "chitin")
    for i, (dx, dy, L) in enumerate(((-.24, -.22, .62), (-.04, -.3, .72), (.18, -.24, .66), (.3, .12, .5))):
        base = V((X + sg * dx, dy, -.36))
        RC.horn(f"Hand{sx}_Claw{i}", base, base + V((sg * dx * .2, -.12, -L * .7)), base + V((-sg * .08, -.38, -L)), .09, TMP, n=6, sides=6,
                subdiv=0, shape=RC.BLADE, up=(1, 0, 0))
        finish(bpy.data.objects[f"Hand{sx}_Claw{i}"], g, "claw")
mirror(arm)

# ================================================================ LEGS (Left Leg_04 = +X)
def leg(sg, sx):
    g = "Left Leg_04" if sg > 0 else "Right Leg_05"; X = sg * .5
    ob = shell(f"Leg{sx}_Shell", [(-1.92, .22, .26, .3), (-1.6, .3, .32, .38), (-1.2, .34, .36, .42), (-.98, .3, .34, .36),
                                  (-.8, .4, .44, .44), (-.4, .48, .5, .48), (-.05, .48, .5, .48), (.08, .38, .42, .4)], sides=20, power=2.6)
    ob.location = (X, 0, 0); finish(ob, g, "chitin")
    # thigh plate and knee cap with a forward spike
    ob = shell(f"Leg{sx}_Thigh", [(-.78, .34, .08, .06), (-.6, .42, .12, .1), (-.18, .42, .12, .1), (-.02, .34, .06, .05)], sides=14, power=3)
    ob.location = (X, -.5, 0); finish(ob, g, "plate", .03)
    ob = shell(f"Leg{sx}_Knee", [(-1.14, .22, .08, .06), (-1.02, .3, .16, .1), (-.86, .28, .14, .1), (-.78, .18, .06, .05)], sides=12, power=2.4)
    ob.location = (X, -.44, 0); finish(ob, g, "plate", .05)
    RC.horn(f"Leg{sx}_KneeSpike", (X, -.6, -.92), (X, -.95, -.78), (X + sg * .05, -1.05, -.5), .12, TMP, n=6, sides=6, subdiv=0, shape=RC.BLADE, up=(1, 0, 0))
    finish(bpy.data.objects[f"Leg{sx}_KneeSpike"], g, "plate")
    # shin keel: a raised ridge plate down the front of the shin
    finish(wedge(f"Leg{sx}_ShinKeel", [(X, -.36, -1.12), (X, -.42, -1.4), (X, -.36, -1.82), (X, -.26, -1.82), (X, -.3, -1.4), (X, -.3, -1.12)], .16),
           g, "plate", .05)
    # spines down the back of the shin and on the outer thigh
    RC.spike_row(f"Leg{sx}_ShinSpines", [V((X, .4, -1.75)), V((X, .46, -1.4)), V((X, .44, -1.05))], [.1, .12, .1], TMP, 3, .36, up=(0, 1, 0),
                 lean=-.4, hook=.15, seed=21 + sg)
    finish(bpy.data.objects[f"Leg{sx}_ShinSpines"], g, "plate")
    RC.spike_row(f"Leg{sx}_HipSpines", [V((X + sg * .46, 0, -.7)), V((X + sg * .5, 0, -.35)), V((X + sg * .46, 0, 0))], [.1, .12, .1], TMP, 2, .32,
                 up=(sg, 0, 0), lean=.6, hook=.2, seed=31 + sg)
    finish(bpy.data.objects[f"Leg{sx}_HipSpines"], g, "plate")
    # bird-like foot: three long toes forward and one back, BLADE claws to the floor (z = -2)
    ob = shell(f"Foot{sx}", [(-2.0, .3, .5, .3), (-1.9, .34, .56, .34), (-1.78, .28, .44, .3)], sides=14, power=2.4)
    ob.location = (X, -.05, 0); finish(ob, g, "chitin")
    for i, (dx, ang, L) in enumerate(((-.22, -18, .78), (0, 0, .95), (.22, 18, .78))):
        a = math.radians(ang); d = V((math.sin(a) * sg, -math.cos(a), 0))
        base = V((X + sg * dx, -.45, -1.86))
        RC.horn(f"Foot{sx}_Toe{i}", base, base + d * L * .6 + V((0, 0, .08)), base + d * L + V((0, 0, -.14)), .12, TMP, n=6, sides=6, subdiv=0,
                shape=RC.BLADE, up=(0, 0, 1))
        finish(bpy.data.objects[f"Foot{sx}_Toe{i}"], g, "claw")
    base = V((X, .22, -1.88))
    RC.horn(f"Foot{sx}_Heel", base, base + V((0, .3, 0)), base + V((0, .5, -.12)), .1, TMP, n=5, sides=6, subdiv=0, shape=RC.BLADE)
    finish(bpy.data.objects[f"Foot{sx}_Heel"], g, "claw")
mirror(leg)

for ob in O.values():                                           # deform last
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)
if TMP.users == 0: bpy.data.materials.remove(TMP)
sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
if not OMINIA:
    bpy.ops.wm.save_as_mainfile(filepath=D + "r6_ant.blend")
    print("BUILT", len(O), "pieces")
