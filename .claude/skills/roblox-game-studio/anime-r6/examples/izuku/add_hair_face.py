# Adds the Deku hair (Studio 90121989998490) and face head (Studio 102979879993477), exported from Studio as OBJ,
# placed by Studio's own attachment points: FaceCenterAttachment -> head centre, HairAttachment -> head top.
# Run after build_izuku.py.
import bpy, math
from mathutils import Vector, Matrix
import os
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"   # project folder: this script sits in it
SKILL = (os.environ.get("R6_SKILL_DIR") or next((p for p in (os.path.expanduser("~/.claude/skills/roblox-character-modeling"), os.path.expanduser("~/.claude/skills/roblox-game-studio/anime-r6")) if os.path.isdir(p)), os.path.expanduser("~/.claude/skills/roblox-character-modeling"))).replace("\\", "/") + "/"
bpy.ops.wm.open_mainfile(filepath=D + "r6_izuku.blend")
ARM = bpy.data.objects["Object_4"]; HEAD_C = Vector((0, 0, 2.5))
R = Matrix()  # Studio OBJ export already lands front-to--Y here (checked in the v6 render; a 180 turn put the fringe on the back)
# where each handle was in Studio (blender axes: studio X, -studio Z, studio Y) plus its attachment offset
PARTS = [("Head_Face", "face/deku_face.obj", Vector((28, 0, 10)), HEAD_C, math.pi),  # face export faces +Y (eye-texel normals measured), the hair faces -Y
         ("Hair", "hair/deku_hair.obj", Vector((0, 0, 10)) + Vector((-0.018, 0, 0.214)), HEAD_C + Vector((0, 0, 0.6)), 0.0)]
for name, f, att, target, turn in PARTS:
    bpy.ops.wm.obj_import(filepath=D + "hairface/" + f)
    ob = bpy.context.selected_objects[0]; ob.name = name
    bpy.context.view_layer.update()
    ob.data.transform(Matrix.Translation(target) @ R @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(-att) @ ob.matrix_world)
    ob.matrix_world = Matrix()
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()  # same as the cloth pieces: raw rig space, the armature deform places it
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
    mat.use_backface_culling = True   # catalog items carry an inverted-hull outline shell; Roblox culls backfaces, Blender must too (Luffy lesson)
    ob.data.materials.clear(); ob.data.materials.append(mat)
    cs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    print("PLACED", name, [round(min(c[i] for c in cs), 2) for i in range(3)], [round(max(c[i] for c in cs), 2) for i in range(3)])
# collar top 2.24 hid the mouth: squash it to 2.08 from its base (as on the ninja)
col = bpy.data.objects["Cloth_Collar"]; zs = [v.co.z for v in col.data.vertices]; z0, z1 = min(zs), max(zs)
for v in col.data.vertices: v.co.z = z0 + (v.co.z - z0) * (2.08 - z0) / (z1 - z0)
# the face mesh is a whole head: hide the plain one (kept in the file, skipped by export)
old = bpy.data.objects["Object_18"]; old.hide_render = True; old.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_izuku.blend")
print("HAIRFACE ADDED")
