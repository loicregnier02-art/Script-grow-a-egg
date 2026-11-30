"""Blender 4.0 — builds the 3D sets (décors) for JJK 256 and renders BG plates.

Run:  blender -b -P build_sets.py -- <out_dir> [set_name ...]
Every set is built procedurally (stairs, stone-block wall, plaza, building
facade) and rendered with Cycles + Freestyle so the plates carry ink lines.
The 2D compositor then posterises them into anime cel tones.
"""
import bpy, bmesh, sys, math, random
from mathutils import Vector

_mats = {}
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/plates"
WANT = set(argv[1:])
W, H = 2400, 1350   # oversize plates: room for pans / shakes at 1920x1080

def reset():
    _mats.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 2.2
    vl = sc.view_layers[0]
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(140)
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("Ink")
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_edge_mark = True
    ls.select_material_boundary = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.color = (0.06, 0.05, 0.07)
    ls.linestyle.thickness = 2.2
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.72, 0.70, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    return sc


def mat(name, rgb, rough=0.9):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    _mats[name] = m; return m

def box(name, loc, size, material, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    if bevel > 0:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 1
    return o

def stone_wall(x0, x1, y, z0, z1, depth, seed, axis="x", lean=0.0, missing=None, mat_list=None):
    """Wall of irregular stone blocks along an axis, with mortar gaps."""
    rnd = random.Random(seed)
    row_h = 0.42
    z = z0; row = 0
    while z < z1 - 0.05:
        h = min(row_h * rnd.uniform(0.85, 1.15), z1 - z)
        u = x0 - (rnd.uniform(0, 0.5) if row % 2 else 0)
        while u < x1:
            wdt = rnd.uniform(0.55, 1.05)
            a, b = max(u, x0), min(u + wdt, x1)
            if b - a > 0.08 and not (missing and missing(a, b, z)):
                m = rnd.choice(mat_list)
                cx = (a + b) / 2; cz = z + h / 2
                d = depth * rnd.uniform(0.9, 1.0)
                off = rnd.uniform(-0.03, 0.03)
                if axis == "x":
                    box("st", (cx, y + off, cz), (b - a - 0.035, d, h - 0.035), m, bevel=0.02)
                else:
                    box("st", (y + off, cx, cz), (d, b - a - 0.035, h - 0.035), m, bevel=0.02)
            u += wdt
        z += h; row += 1

def camera(loc, look, lens=28, roll=0.0):
    cam = bpy.data.cameras.new("C"); cam.lens = lens
    o = bpy.data.objects.new("Cam", cam); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    d = Vector(look) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    o.rotation_euler.rotate_axis("Z", math.radians(roll))
    bpy.context.scene.camera = o
    return o

def sun(rot, energy=3.2, color=(1, 0.95, 0.88)):
    l = bpy.data.lights.new("S", "SUN"); l.energy = energy; l.color = color; l.angle = math.radians(2)
    o = bpy.data.objects.new("Sun", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]

def render(name):
    sc = bpy.context.scene
    sc.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)

def stones():
    return [mat("stoneA", (0.62, 0.60, 0.57)), mat("stoneB", (0.55, 0.54, 0.52)),
            mat("stoneC", (0.68, 0.65, 0.60)), mat("stoneD", (0.50, 0.49, 0.48))]

# ---------------------------------------------------------------- STAIRS
def build_stairs():
    reset()
    S = stones()
    step = mat("step", (0.66, 0.64, 0.61))
    n, rise, run, width = 22, 0.19, 0.38, 9.0
    for i in range(n):
        box(f"step{i}", (0, i * run + run / 2, i * rise + rise / 2 - n * 0), (width, run, rise * (i + 1)), step)
        # bring each step down to ground for a solid stair block
    for o in [o for o in bpy.data.objects if o.name.startswith("step")]:
        i = int(o.name[4:].split(".")[0])
        o.location.z = (rise * (i + 1)) / 2
    # side stone wall (right side), climbs with the stairs
    top = n * rise
    def wall_missing(a, b, z):
        return False
    for seg in range(12):
        y0 = seg * 0.75
        zb = max(0, (seg * 0.75 / run) * rise - 0.3)
        stone_wall(y0, y0 + 0.75, width / 2 + 0.3, zb, zb + 4.2, 0.6, 100 + seg, axis="y", mat_list=S)
    # back wall at top of stairs
    stone_wall(-width / 2, width / 2 + 0.6, n * run + 0.4, top, top + 3.6, 0.6, 7, axis="x", mat_list=S)
    # metal railing + ladder on the left
    metal = mat("metal", (0.25, 0.26, 0.28), 0.4)
    for i in range(0, n, 4):
        box("post", (-width / 2 + 0.3, i * run + 0.2, i * rise + rise + 0.5), (0.06, 0.06, 1.0), metal)
    L = math.hypot(n * run, n * rise); ang = math.atan2(rise, run)
    box("rail", (-width / 2 + 0.3, n * run / 2, n * rise / 2 + 1.05), (0.07, L, 0.07), metal, rot=(ang, 0, 0))
    for k in range(10):
        box("rung", (-width / 2 + 0.3, n * run + 0.1, top + 0.3 + k * 0.35), (0.6, 0.05, 0.05), metal)
    for dx in (-0.3, 0.3):
        box("lad", (-width / 2 + 0.3 + dx, n * run + 0.1, top + 1.9), (0.05, 0.05, 3.6), metal)
    ground = box("ground", (0, -6, -0.05), (40, 12, 0.1), mat("ground", (0.58, 0.57, 0.55)))
    sun((50, 10, 140))
    # S06 wide — dutch angle across the stairs toward the side wall
    camera((-2.6, -1.5, 1.6), (2.6, 4.0, 2.4), lens=22, roll=-14)
    render("stairs_wide")
    # S07 close — facing the side wall, stairs at the bottom, low angle
    camera((0.6, 2.4, 2.7), (4.8, 3.4, 3.3), lens=24, roll=10)
    render("wall_close")

# ---------------------------------------------------------------- PLAZA
def build_plaza():
    reset()
    S = stones()
    tile = mat("tile", (0.70, 0.68, 0.64))
    g = box("ground", (0, 0, -0.05), (60, 60, 0.1), tile)
    # tile grid as edge marks
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=40, location=(0, 0, 0.001))
    grid = bpy.context.object; grid.data.materials.append(tile)
    bm = bmesh.new(); bm.from_mesh(grid.data)
    grid.data.update()
    for e in grid.data.edges:
        e.use_freestyle_mark = True
    bm.free()
    # building facade
    wallm = mat("facade", (0.80, 0.79, 0.76)); glass = mat("glass", (0.30, 0.36, 0.40), 0.15)
    frame = mat("frame", (0.33, 0.34, 0.36), 0.5)
    box("bldg", (2, 10, 7), (22, 4, 14), wallm)
    box("canopy", (-3.5, 7.6, 4.4), (8, 1.2, 0.6), wallm)
    box("sign", (-3.5, 7.0, 4.4), (6, 0.05, 0.35), frame)
    for i in range(6):
        box("glass", (3.0 + i * 1.3, 7.95, 2.0), (1.2, 0.1, 4.0), glass)
        box("mull", (2.35 + i * 1.3, 7.9, 2.0), (0.12, 0.2, 4.0), frame)
        box("handle", (3.25 + i * 1.3, 7.85, 1.2), (0.05, 0.08, 1.2), frame)
    box("transom", (6.25, 7.9, 4.05), (8.0, 0.2, 0.12), frame)
    # entrance tunnel (left)
    box("tunL", (-7.2, 7, 1.8), (0.4, 6, 3.6), wallm)
    box("tunT", (-4.7, 7, 3.8), (5.4, 6, 0.6), wallm)
    box("tunBack", (-4.7, 9.6, 1.8), (5.0, 0.2, 3.6), mat("dark", (0.12, 0.12, 0.14)))
    # arched glass roof far back-left
    for k in range(7):
        bpy.ops.mesh.primitive_torus_add(major_radius=5, minor_radius=0.08, location=(-12 + k * 1.6, 16, 9),
                                         rotation=(0, math.radians(90), 0))
        bpy.context.object.data.materials.append(frame)
    # low stone wall, foreground right (gets smashed in S10)
    def miss(a, b, z):
        return 1.2 < a < 3.4 and z > 0.4
    stone_wall(0.5, 9, -1.0, 0, 1.4, 0.8, 42, axis="x", mat_list=S, missing=miss)
    rnd = random.Random(3)
    for k in range(14):   # rubble
        box("rub", (rnd.uniform(1.0, 3.8), rnd.uniform(-2.2, -0.2), 0.12), (rnd.uniform(0.2, 0.6),) * 2 + (rnd.uniform(0.15, 0.35),),
            rnd.choice(S), rot=(rnd.random(), rnd.random(), rnd.random()), bevel=0.02)
    sun((48, 0, 210))
    camera((-1.5, -9.0, 4.2), (0.5, 4.0, 1.4), lens=26, roll=0)
    render("plaza_wide")
    camera((-0.6, -4.2, 0.55), (2.4, -0.8, 1.0), lens=20, roll=-6)
    render("rubble_low")
    # S01 — low heroic angle up at the building, destroyed city feeling
    camera((-2.0, -7.5, 0.7), (1.0, 8.0, 3.2), lens=22, roll=3)
    render("ruins_low")

if __name__ == "__main__":
    import os; os.makedirs(OUT, exist_ok=True)
    if not WANT or "stairs" in WANT: build_stairs()
    if not WANT or "plaza" in WANT: build_plaza()
