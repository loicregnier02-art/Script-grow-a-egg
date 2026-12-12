# Modelled sneakers (the user: "make the shoes not as an image but designed into the model").
# Replaces the projected shoe + ankle-wrap pieces with real parts: sole, tread, high-top upper, strap, laces,
# side stripes. Each part's UVs sit on one flat colour patch of the sheet's own sneaker drawing, so it stays
# one material and one texture for Roblox. Run after build_izuku.py, before add_hair_face.py.
# Raw rig space: studs, Z up, front -Y, legs x 0..1 (+X leg) and -1..0, ground z -2.
import bpy, bmesh
from mathutils import Vector
import os
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"   # project folder: this script sits in it
SKILL = (os.environ.get("R6_SKILL_DIR") or next((p for p in (os.path.expanduser("~/.claude/skills/roblox-character-modeling"), os.path.expanduser("~/.claude/skills/roblox-game-studio/anime-r6")) if os.path.isdir(p)), os.path.expanduser("~/.claude/skills/roblox-character-modeling"))).replace("\\", "/") + "/"
bpy.ops.wm.open_mainfile(filepath=D + "r6_izuku.blend")
ARM = bpy.data.objects["Object_4"]; SHEET = bpy.data.materials["Izuku_Sheet"]; W, H = 1536, 1024
PATCH = {"red": (1118, 773), "red2": (1140, 746), "white": (1091, 792), "black": (1210, 746), "tread": (1241, 790), "dark": (1085, 781)}
for n in [o.name for o in bpy.data.objects if o.name.startswith(("Cloth_Shoe", "Cloth_AnkleWrap"))]:
    bpy.data.objects.remove(bpy.data.objects[n])

def loft(secs):
    """secs: (y, half_width, z_bot, z_top) along Y -> closed box-section tube, verts [x, y, z] (x centred on 0)."""
    vs, fs = [], []
    for y, hw, zb, zt in secs: vs += [(-hw, y, zb), (hw, y, zb), (hw, y, zt), (-hw, y, zt)]
    for i in range(len(secs) - 1):
        a, b = 4 * i, 4 * i + 4
        for k in range(4): fs.append((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k))
    fs.append((3, 2, 1, 0)); n = 4 * (len(secs) - 1); fs.append((n, n + 1, n + 2, n + 3))
    return vs, fs

def slab(pts_yz, x, thick):
    """flat quad in the YZ plane at x (side stripe), given 4 (y, z) corners, with thickness outward."""
    s = 1 if x > 0 else -1
    vs = [(x, y, z) for y, z in pts_yz] + [(x + s * thick, y, z) for y, z in pts_yz]
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return vs, fs

# Low sneaker sized like the Cel Paint shoes (0.2-0.4 studs visible under the pant hem), one rounded shoe per foot
# with a gap between them (user: "too thick and high", "no split between them").
SPLIT = 0.03     # each shoe moves out by this much: 0.06 gap between the inner walls before the bevel rounds them
SOLE = [(-0.79, 0.30, -2.0, -1.94), (-0.75, 0.45, -2.0, -1.94), (-0.64, 0.50, -2.0, -1.94), (0.52, 0.50, -2.0, -1.94), (0.60, 0.40, -2.0, -1.94)]
TREAD = [(y, hw - 0.015, -2.03, -2.0) for y, hw, _, _ in SOLE]
UPPER = [(-0.76, 0.28, -1.94, -1.88), (-0.72, 0.43, -1.94, -1.83), (-0.63, 0.48, -1.94, -1.79), (-0.53, 0.485, -1.94, -1.75),
         (-0.515, 0.485, -1.94, -1.58), (0.48, 0.485, -1.94, -1.58), (0.55, 0.45, -1.94, -1.60), (0.585, 0.36, -1.94, -1.66)]
GUARD = [(y, hw + 0.01, -1.945, -1.895) for y, hw, _, _ in UPPER]          # darker mudguard band above the sole
STRAP = [(-0.53, 0.497, -1.72, -1.655), (0.49, 0.497, -1.72, -1.655), (0.56, 0.46, -1.72, -1.655)]

def part(name, verts, faces, xc, colour, bevel=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata([(x + xc, y, z) for x, y, z in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="SheetUV"); px, py = PATCH[colour]
    for k, l in enumerate(uv.data):   # spread over a 5x5 px patch so the paint grain survives
        l.uv = ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)
    me.materials.append(SHEET)
    for p in me.polygons: p.use_smooth = False
    if bevel:
        m = ob.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    ob.vertex_groups.new(name="Left Leg_04" if xc > 0 else "Right Leg_05").add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM
    ob.visible_shadow = False
    return ob

made = []
for side, xc in (("Left", 0.5), ("Right", -0.5)):
    xc = xc + SPLIT * (1 if xc > 0 else -1)
    made.append(part(f"Shoe_{side}_Sole", *loft(SOLE), xc, "white", 0.03))
    made.append(part(f"Shoe_{side}_Tread", *loft(TREAD), xc, "tread", 0.012))
    made.append(part(f"Shoe_{side}_Upper", *loft(UPPER), xc, "red", 0.05))
    made.append(part(f"Shoe_{side}_Guard", *loft(GUARD), xc, "dark", 0.02))
    made.append(part(f"Shoe_{side}_Strap", *loft(STRAP), xc, "red2", 0.015))
    for i in range(2):                          # crossed laces on the instep, below the pant hem
        z = -1.725 + i * 0.05
        for sgn in (1, -1):
            c = [(-0.15, z - 0.018 * sgn), (0.15, z + 0.018 * sgn)]
            vs = [(x + dx, y, zz + dz) for (x, zz) in c for y in (-0.545, -0.522) for dx, dz in ((0, -0.009), (0, 0.009))]
            fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            made.append(part(f"Shoe_{side}_Lace{i}{'a' if sgn > 0 else 'b'}", vs, fs, xc, "white"))
    for sx in (0.49, -0.49):                    # black stripe on both sides, heel-low to instep
        made.append(part(f"Shoe_{side}_Stripe{'O' if sx * xc > 0 else 'I'}", *slab([(0.40, -1.89), (0.28, -1.89), (-0.30, -1.73), (-0.18, -1.73)], sx, 0.008), xc, "black"))
# the split between the shoes showed the bare R6 legs: a recessed dark strip fills it, so it reads as shadow
made.append(part("Shoe_SplitShade", *loft([(-0.515, 0.055, -2.0, -1.60), (0.515, 0.055, -2.0, -1.60)]), 0.0001, "black"))
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_izuku.blend")
print("SHOES", len(made))
