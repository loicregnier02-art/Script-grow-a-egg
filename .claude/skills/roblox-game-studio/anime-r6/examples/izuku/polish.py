# Join polish found by the join sweep (tools/join_sweep.py). Run last, after add_hair_face.py.
import bpy, math
from mathutils import Vector
import os
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"   # project folder: this script sits in it
SKILL = (os.environ.get("R6_SKILL_DIR") or next((p for p in (os.path.expanduser("~/.claude/skills/roblox-character-modeling"), os.path.expanduser("~/.claude/skills/roblox-game-studio/anime-r6")) if os.path.isdir(p)), os.path.expanduser("~/.claude/skills/roblox-character-modeling"))).replace("\\", "/") + "/"
bpy.ops.wm.open_mainfile(filepath=D + "r6_izuku.blend")
fixes = []
# 1. open sleeve bottoms showed the bare R6 hand from below: paint the body's down-facing arm faces glove white
body = bpy.data.objects["Object_19"]; me = body.data
glove = bpy.data.materials.get("Glove_Bottom") or bpy.data.materials.new("Glove_Bottom"); glove.use_nodes = True
nt = glove.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
em = nt.nodes.get("Emission") or nt.nodes.new("ShaderNodeEmission"); col = (0.80, 0.74, 0.72, 1)   # sheet glove white (232,223,220) as linear
em.inputs["Color"].default_value = col; bs.inputs["Base Color"].default_value = col; bs.inputs["Roughness"].default_value = 1
nt.links.new(em.outputs[0], out.inputs["Surface"])
if glove.name not in [m.name for m in me.materials if m]: me.materials.append(glove)
gi = [m.name for m in me.materials if m].index(glove.name); n = 0
for p in me.polygons:
    c = p.center
    if abs(c.x) > 0.95: p.material_index = gi; n += 1   # whole arm: it is inside the sleeve, only its bottom shows (through the open cuff), and the bevel corners copy the side faces
fixes.append(f"arm bottoms -> glove white: {n} faces")
# the body Bevel modifier's rounded strips copied the skin of the tall side faces: give them the glove white too
# torso and legs are covered by the jacket, pants and shoes; only slivers show (under the hem, from below): dark inner cloth
dark = bpy.data.materials.get("Inner_Dark") or bpy.data.materials.new("Inner_Dark"); dark.use_nodes = True
dn = dark.node_tree; dem = dn.nodes.get("Emission") or dn.nodes.new("ShaderNodeEmission"); dc = (0.006, 0.03, 0.018, 1)   # sheet's dark fold green
dem.inputs["Color"].default_value = dc; dn.nodes["Principled BSDF"].inputs["Base Color"].default_value = dc
dn.links.new(dem.outputs[0], dn.nodes["Material Output"].inputs["Surface"])
if dark.name not in [m.name for m in me.materials if m]: me.materials.append(dark)
di = [m.name for m in me.materials if m].index(dark.name); nd = 0
for p in me.polygons:
    if abs(p.center.x) <= 0.95: p.material_index = di; nd += 1
fixes.append(f"torso + legs -> inner dark: {nd} faces")
# the body Bevel modifier's rounded strips copy the tall side faces' material: make them the dark (reads as an outline at the cuff)
for md in body.modifiers:
    if md.type == "BEVEL": md.material = gi; fixes.append("body bevel strips -> glove white (dark made a stripe across the glove bottom)")
# 2. belt stuck out past the arms in side view (depth 0.82): bring its depth in to just over the jacket hem
#    (squashing it to the sleeve depth hid the buckle inside the jacket front, so the hem is the limit)
belt = bpy.data.objects["Cloth_Belt"]; jk = bpy.data.objects["Cloth_Jacket"]
bz0 = min(v.co.z for v in belt.data.vertices); bz1 = max(v.co.z for v in belt.data.vertices)
hem_d = max(abs(v.co.y) for v in jk.data.vertices if bz0 - 0.05 <= v.co.z <= bz1 + 0.05)
bd = max(abs(v.co.y) for v in belt.data.vertices); k = min(1.0, (hem_d + 0.025) / bd)
for v in belt.data.vertices: v.co.y *= k
fixes.append(f"belt depth {bd:.3f} -> {bd * k:.3f} (jacket hem depth {hem_d:.3f})")
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_izuku.blend")
print("POLISH", fixes)
