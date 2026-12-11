# Join sweep: close-up renders of every place where two pieces meet on an R6 outfit, so seams, gaps, black
# background, floating parts and pieces that "don't connect" are caught before anything is shown to the user.
# Usage: blender -b --factory-startup --python join_sweep.py -- <file.blend> <out_dir>
# Then:  python -I join_sweep_sheet.py <out_dir>   (labelled contact sheet: out_dir/sweep_sheet.png)
# Spots are in the standard rig's raw space (studs, Z up, front -Y, torso z 0..2, head z 1.9..3.1,
# arms x +-1..2, legs z -2..0). Camera is orthographic; size = studs across the frame.
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; sc.render.resolution_x = sc.render.resolution_y = 420
sc.world = sc.world or bpy.data.worlds.new("World"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.035, 0.05, 1)
# the rig pose cancels the armature rotation, so world = armature scale x raw (measured: 0.3127 on the standard rig)
K = bpy.data.objects["Object_4"].matrix_world.to_scale()[0]
cam = bpy.data.objects.new("SweepCam", bpy.data.cameras.new("SweepCam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
SPOTS = [  # name, look-at point, view direction (from point toward camera), frame size in studs
    ("01 neck front", (0, -0.5, 2.15), (0, -1, 0.15), 1.6),
    ("02 neck side", (0.5, 0, 2.15), (1, 0, 0.15), 1.6),
    ("03 neck back", (0, 0.5, 2.2), (0, 1, 0.25), 1.6),
    ("04 neck from above", (0, 0, 2.0), (0.2, -0.6, 1), 2.0),
    ("05 shoulder top (+X, his left)", (1.5, 0, 2.0), (0.3, -1, 0.9), 1.6),
    ("06 shoulder top (-X, his right)", (-1.5, 0, 2.0), (-0.3, -1, 0.9), 1.6),
    ("07 sleeve-torso front (+X, his left)", (1.0, -0.5, 1.2), (0.25, -1, 0.1), 1.6),
    ("08 sleeve-torso side (+X, his left)", (1.0, -0.2, 1.2), (1, -0.6, 0.1), 1.8),
    ("09 sleeve-torso back (+X, his left)", (1.0, 0.5, 1.2), (0.25, 1, 0.1), 1.6),
    ("10 underarm (+X, his left)", (1.0, 0, 0.6), (0.6, -1, -0.5), 1.6),
    ("11 cuff/glove (+X, his left)", (1.5, -0.3, 0.3), (0.3, -1, 0.1), 1.4),
    ("12 cuff/glove (-X, his right)", (-1.5, -0.3, 0.3), (-0.3, -1, 0.1), 1.4),
    ("13 hand from below (+X, his left)", (1.5, 0, -0.1), (0.3, -0.5, -1), 1.4),
    ("14 belt front", (0, -0.5, 0.05), (0, -1, 0.1), 2.4),
    ("15 belt end (+X, his left)", (1.0, -0.2, 0.05), (1, -1, 0.1), 1.4),
    ("16 belt back", (0, 0.5, 0.05), (0, 1, 0.1), 2.4),
    ("17 hip-leg front", (0, -0.5, -0.3), (0, -1, 0.05), 2.2),
    ("18 hip-leg side (+X, his left)", (1.0, 0, -0.3), (1, 0, 0.05), 1.8),
    ("18b crotch / inner legs", (0, -0.3, -1.2), (0, -1, 0.05), 1.4),
    ("19 ankle-shoe front", (0, -0.6, -1.75), (0, -1, 0.2), 2.4),
    ("20 ankle-shoe side (+X, his left)", (1.0, 0, -1.75), (1, 0, 0.15), 1.8),
    ("21 ankle-shoe back", (0, 0.6, -1.75), (0, 1, 0.2), 2.4),
    ("22 from below", (0, 0, -1.0), (0.1, -0.35, -1), 4.2),
    ("23 hair-nape back", (0, 0.5, 2.4), (0, 1, 0.2), 1.8),
    ("24 head from above", (0, 0, 3.0), (0.1, -0.4, 1), 2.6),
]
for name, p, d, size in SPOTS:
    p = Vector(p) * K; d = Vector(d).normalized()
    cam.data.ortho_scale = size * K
    cam.location = p + d * 20 * K; cam.rotation_euler = (p - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_end = 1000
    sc.render.filepath = os.path.join(OUT, name.replace("/", "-") + ".png"); bpy.ops.render.render(write_still=True)
print("SWEEP", len(SPOTS), "views ->", OUT)
