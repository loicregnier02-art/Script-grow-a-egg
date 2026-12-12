# Head check renders (fiche 04-05): the head from front, both 3/4, profile, back, above, plus the full figure, all
# with the same unlit look as the outfit preview. --magenta paints the R6 head magenta and hides the face decal:
# any magenta that shows through the hair is exposed scalp to cover (then re-run without it).
# Usage: "<blender>" -b --factory-startup --python head_check.py -- <file.blend> <out_dir> [--magenta]
#        python -I join_sweep_sheet.py <out_dir>      (labelled contact sheet -> out_dir/sweep_sheet.png)
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; sc.render.resolution_x = sc.render.resolution_y = 520
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.view_settings.view_transform = "Standard"
if hasattr(sc.eevee, "taa_render_samples"): sc.eevee.taa_render_samples = 16   # unlit look: few samples are enough
sc.world = sc.world or bpy.data.worlds.new("World"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.035, 0.05, 1)
if "Icosphere" in bpy.data.objects: bpy.data.objects["Icosphere"].hide_render = True
if "--magenta" in a:
    m = bpy.data.materials.new("diag_magenta"); m.use_nodes = True; nt = m.node_tree; e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (1, 0, 1, 1); nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    h = bpy.data.objects["Object_18"]; h.data.materials.clear(); h.data.materials.append(m)
    if "Head_Face" in bpy.data.objects: bpy.data.objects["Head_Face"].hide_render = True
K = bpy.data.objects["Object_4"].matrix_world.to_scale()[0]
cam = bpy.data.objects.new("HeadCam", bpy.data.cameras.new("HeadCam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.clip_end = 1000
HEAD = Vector((0, 0, 2.45))
VIEWS = [("01 front", 0, 6, HEAD, 1.9), ("02 three-quarter (screen left)", -35, 8, HEAD, 1.9),
         ("03 three-quarter (screen right)", 35, 8, HEAD, 1.9), ("04 profile", -90, 4, HEAD, 1.9),
         ("05 back", 180, 6, HEAD, 1.9), ("06 above", -20, 55, HEAD, 1.9), ("07 below", 10, -35, HEAD, 1.9),
         ("08 full figure front", 0, 5, Vector((0, 0, 0.6)), 5.6), ("09 full figure 3-4", -35, 8, Vector((0, 0, 0.6)), 5.6)]
for name, az, el, tgt, size in VIEWS:
    t, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(t) * math.cos(e), -math.cos(t) * math.cos(e), math.sin(e)))
    p = tgt * K; cam.data.ortho_scale = size * K
    cam.location = p + d * 30 * K; cam.rotation_euler = (p - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
print("HEADCHECK", len(VIEWS), "views ->", OUT)
