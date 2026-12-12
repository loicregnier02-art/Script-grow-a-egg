# Adds the hair (catalog 82389494998411), straw hat (16442031662) and face head (18691494287), exported from Studio
# as OBJ, placed by Studio's own attachment points. Run after build_luffy.py.
# Studio handles were at hair (0,10,0), hat (14,10,0), face (28,10,0); OBJ verts come out in Studio world space with
# blender axes (studio X, -studio Z, studio Y). Fronts measured (facing.py / hairfront.py): hair and hat face -Y as
# exported, the face head faces +Y (dark/white texel normals 0.998 +Y) so it turns 180.
import bpy, math
from mathutils import Vector, Matrix
import os
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"   # project folder: this script sits in it
SKILL = (os.environ.get("R6_SKILL_DIR") or next((p for p in (os.path.expanduser("~/.claude/skills/roblox-character-modeling"), os.path.expanduser("~/.claude/skills/roblox-game-studio/anime-r6")) if os.path.isdir(p)), os.path.expanduser("~/.claude/skills/roblox-character-modeling"))).replace("\\", "/") + "/"
bpy.ops.wm.open_mainfile(filepath=D + "r6_luffy.blend")
ARM = bpy.data.objects["Object_4"]; HEAD_C = Vector((0, 0, 2.5)); HEAD_TOP = Vector((0, 0, 3.1))
def att(studio_handle, studio_att):   # studio coords -> blender coords of the attachment point
    p = Vector(studio_handle) + Vector(studio_att); return Vector((p.x, -p.z, p.y))
PARTS = [
    ("Head_Face", "face/luffy_face.obj", att((28, 10, 0), (0, 0, 0)), HEAD_C, math.pi),
    ("Hair", "hair/luffy_hair.obj", att((0, 10, 0), (0.0232, 0.3290, 0.1073)), HEAD_TOP, 0.0),
    ("Straw_Hat", "hat/luffy_hat.obj", att((14, 10, 0), (-0.05, -0.1794, -0.0469)), HEAD_TOP, 0.0),
]
for name, f, a, target, turn in PARTS:
    bpy.ops.wm.obj_import(filepath=D + "hairface/" + f)
    ob = bpy.context.selected_objects[0]; ob.name = name
    bpy.context.view_layer.update()
    ob.data.transform(Matrix.Translation(target) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(-a) @ ob.matrix_world)
    ob.matrix_world = Matrix()
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    ob.vertex_groups.new(name="Head_01").add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM
    ob.visible_shadow = False
    img = bpy.data.images.load(D + "hairface/" + f.split("/")[0] + "/Handle1_diff.png"); img.name = name + "_diff"; img.pack()
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"]); nt.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 1.0; nt.links.new(em.outputs[0], out.inputs["Surface"])
    if name != "Head_Face":   # alpha-cut texels (hair strands, hat weave gaps)
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
    mat.use_backface_culling = True   # these items carry an inverted-hull outline shell; Roblox culls backfaces, Blender must too (else the hat renders solid black)
    ob.data.materials.clear(); ob.data.materials.append(mat)
    cs = [v.co for v in ob.data.vertices]
    print("PLACED", name, [round(min(c[i] for c in cs), 2) for i in range(3)], [round(max(c[i] for c in cs), 2) for i in range(3)])
# the hair poked through the hat band and crown (join sweep 01/03/04/23/24): every hair vertex above the brim
# (z 2.84) is pulled inside the crown's inner radius (measured from the hat: 0.68 to z 3.2, narrowing to 0.19 at 3.7)
import numpy as np
hair = bpy.data.objects["Hair"]; ZB = 2.66   # from just under the brim (2.75-2.85): cards crossing the band poked out at 2.84
hv = np.array([v.co[:] for v in bpy.data.objects["Straw_Hat"].data.vertices])
CX, CY = (hv[:, 0].min() + hv[:, 0].max()) / 2, (hv[:, 1].min() + hv[:, 1].max()) / 2   # crown centre is off the head axis
LIM_Z = [ZB, 3.20, 3.40, 3.55, 3.70]; LIM_R = [0.62, 0.60, 0.50, 0.41, 0.14]
n = 0
for v in hair.data.vertices:
    if v.co.z > ZB:
        dx, dy = v.co.x - CX, v.co.y - CY; r = math.hypot(dx, dy); lim = float(np.interp(v.co.z, LIM_Z, LIM_R))
        if r > lim: v.co.x = CX + dx * lim / r; v.co.y = CY + dy * lim / r; n += 1
print("HAIR CLAMPED", n, "verts")
# the face mesh is a whole head: hide the plain one (kept in the file, skipped by export)
old = bpy.data.objects["Object_18"]; old.hide_render = True; old.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_luffy.blend")
print("HEAD ADDED")
