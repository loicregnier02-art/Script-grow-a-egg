# EEVEE renders of the unlit outfit, front / back / 3-4 / side. Args: blend out_prefix
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 700, 900
sc.world = sc.world or bpy.data.worlds.new("World"); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.03, 0.035, 0.05, 1)
pts = [ob.matrix_world @ Vector(c) for ob in sc.objects if ob.type == 'MESH' and ob.visible_get() for c in ob.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
ctr = (lo + hi) / 2
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = (hi.z - lo.z) * 1.15
for name, ang in (("front", 0), ("back", 180), ("q34", -35), ("side", -90)):
    t = math.radians(ang); d = Vector((math.sin(t), -math.cos(t), 0.12))
    cam.location = ctr + d * 10; cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{a[1]}_{name}.png"; bpy.ops.render.render(write_still=True)
