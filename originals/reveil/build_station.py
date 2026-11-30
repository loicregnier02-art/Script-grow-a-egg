"""Blender 4.0 — abandoned underground station set for "Le réveil".
blender -b -P build_station.py -- <out_dir>
Reuses the set-building helpers of jjk256/blender/build_sets.py."""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jjk256", "blender"))
argv_backup = sys.argv
sys.argv = [a for a in sys.argv if a != "--"][:1]
import build_sets as B
sys.argv = argv_backup
OUT = sys.argv[sys.argv.index("--") + 1]
ONLY = set(sys.argv[sys.argv.index("--") + 2:])
B.OUT = OUT


def build():
    B.reset()
    sc = bpy.context.scene
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.19, 0.22, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    con = B.mat("concrete", (0.55, 0.54, 0.52))
    dark = B.mat("dark", (0.10, 0.10, 0.12))
    tile = B.mat("tile", (0.78, 0.80, 0.76))
    yellow = B.mat("yellow", (0.85, 0.70, 0.15))
    rail = B.mat("rail", (0.35, 0.33, 0.32), .3)
    wood = B.mat("sleeper", (0.30, 0.25, 0.22))
    trainm = B.mat("train", (0.62, 0.66, 0.66), .4)
    stripe = B.mat("stripe", (0.20, 0.42, 0.45), .4)
    glass = B.mat("glass", (0.15, 0.20, 0.24), .1)
    poster = [B.mat("posterA", (0.65, 0.30, 0.25)), B.mat("posterB", (0.25, 0.40, 0.55)), B.mat("posterC", (0.75, 0.68, 0.45))]
    lightm = bpy.data.materials.new("lamp"); lightm.use_nodes = True
    nt = lightm.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.92, 0.75, 1); em.inputs[1].default_value = 6
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    # platform + edge line
    B.box("platform", (0, 27, 0.5), (6, 64, 1.0), con)
    B.box("edge", (2.85, 27, 1.005), (0.3, 64, 0.01), yellow)
    # track bed, rails, sleepers
    B.box("bed", (5, 27, -0.05), (4, 64, 0.1), dark)
    for x in (4.3, 5.7):
        B.box("rail", (x, 27, 0.08), (0.08, 64, 0.16), rail)
    for i in range(0, 64, 1):
        B.box("sleeper", (5, i - 4, 0.03), (2.6, 0.25, 0.06), wood)
    # far platform
    B.box("platform2", (10, 27, 0.5), (6, 64, 1.0), con)
    # back wall with tile grid (edge marks) + posters
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=96, size=1, location=(-3.0, 27, 3.6), rotation=(0, math.radians(90), 0))
    g = bpy.context.object; g.scale = (5.2, 64, 1); bpy.ops.object.transform_apply(scale=True)
    g.data.materials.append(tile)
    for e in g.data.edges:
        e.use_freestyle_mark = True
    B.box("wallback", (-3.15, 27, 3.6), (0.2, 64, 5.2), tile)
    rnd = random.Random(4)
    for k in range(9):
        B.box("poster", (-2.93, -1 + k * 6.5, 2.4), (0.04, 1.4, 1.9), rnd.choice(poster))
        B.box("frame", (-2.95, -1 + k * 6.5, 2.4), (0.03, 1.55, 2.05), dark)
    # ceiling, beams, lamps
    B.box("ceiling", (5, 27, 6.4), (18, 64, 0.4), con)
    for i in range(22):
        y = -4 + i * 3
        B.box("beam", (5, y, 6.0), (18, 0.35, 0.5), con)
        if i % 2 == 0:
            B.box("lamp", (0.2, y + 1.5, 5.85), (0.25, 1.6, 0.12), lightm)
            B.box("lamp2", (10, y + 1.5, 5.85), (0.25, 1.6, 0.12), lightm)
    # pillars
    for i in range(11):
        y = -2 + i * 6
        B.box("pillar", (-1.3, y, 3.6), (0.7, 0.7, 5.6), con, bevel=0.02)
        B.box("pillar2", (9.5, y, 3.6), (0.7, 0.7, 5.6), con, bevel=0.02)
        B.box("sign", (-0.92, y, 3.4), (0.04, 0.5, 0.3), poster[1])
    # benches
    for i in range(5):
        y = 1 + i * 12
        B.box("seat", (-2.2, y, 1.45), (0.5, 2.0, 0.08), wood)
        B.box("legs", (-2.2, y, 1.22), (0.4, 1.8, 0.4), dark)
    # hanging station clock
    B.box("rod", (0.2, 12, 5.6), (0.05, 0.05, 0.6), dark)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=0.15, location=(0.2, 12, 4.9), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(B.mat("clockface", (0.92, 0.90, 0.84)))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.56, minor_radius=0.05, location=(0.2, 12, 4.9), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(dark)
    # abandoned train car on the track
    B.box("train", (5, 30, 2.0), (3.0, 20, 3.4), trainm, bevel=0.08)
    B.box("stripe", (3.48, 30, 1.6), (0.02, 20, 0.25), stripe)
    for k in range(8):
        B.box("win", (3.48, 21.5 + k * 2.4, 2.6), (0.03, 1.6, 1.0), glass)
    for k in range(3):
        B.box("door", (3.48, 22.7 + k * 7.2, 1.85), (0.03, 1.3, 2.5), B.mat("doorm", (0.5, 0.54, 0.55)))
    # dim cold fill + warm lamp lights
    B.sun((60, 0, 30), energy=0.6, color=(0.7, 0.8, 1.0))
    for i in range(0, 22, 2):
        l = bpy.data.lights.new("P", "POINT"); l.energy = 220; l.color = (1, .85, .6); l.shadow_soft_size = .5
        o = bpy.data.objects.new("P", l); sc.collection.objects.link(o); o.location = (0.5, -2.5 + i * 3, 5.4)
    sc.cycles.samples = 32 if ONLY else 64
    cams = {
        "st_wide": ((-0.6, -4.5, 2.7), (2.0, 22, 1.8), 22, 0),
        "st_low": ((0.6, 4.0, 1.18), (0.4, 14, 1.5), 18, 0),
        "st_ceiling": ((0.6, 13.0, 1.6), (0.6, 15.5, 6.3), 16, 0),
        "st_side": ((7.2, 14, 2.2), (-3.0, 14, 2.6), 22, 0),
        "st_side_far": ((8.8, 20, 2.6), (-3.0, 20, 2.4), 20, -4),
        "st_clock": ((0.2, 9.6, 4.6), (0.2, 12, 4.85), 45, 0),
    }
    for name, (loc, look, lens, roll) in cams.items():
        if ONLY and name not in ONLY:
            continue
        B.camera(loc, look, lens, roll)
        B.render(name)


os.makedirs(OUT, exist_ok=True)
build()
