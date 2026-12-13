# Triangle budget for the head generator's hair: run after make_head.sh. A symmetric collapse keeps the painted UVs.
# Run: blender -b --factory-startup --python budget_hair.py -- <blend> <target tris>
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); target = int(a[1])
ob = bpy.data.objects["Hair"]; arms = [m for m in ob.modifiers if m.type == 'ARMATURE']
for m in arms: m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
tris = sum(len(p.vertices) - 2 for p in me.polygons); ob.evaluated_get(dg).to_mesh_clear()
if tris > target:
    d = ob.modifiers.new("Decimate", 'DECIMATE'); d.decimate_type = 'COLLAPSE'; d.ratio = target / tris; d.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data; ob.data = new
    for m in [m for m in ob.modifiers if m.type in ('DECIMATE', 'SUBSURF')]: ob.modifiers.remove(m)
    if old.users == 0: bpy.data.meshes.remove(old)
for m in arms: m.show_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=a[0]); print("HAIR", tris, "->", sum(len(p.vertices) - 2 for p in ob.data.polygons))
