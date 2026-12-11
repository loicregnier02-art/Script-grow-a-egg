# Mage d'ombre v10 (shadow mage), rebuilt from zero with the Ominia skill (roblox-character-modeling):
# standard R6 rig + Cel Paint cloth shapes + the v10 clothing sheet (references/clothing-sheet.png, Higgsfield, made from
# the character photo + the skill's 3 templates + finished example) projected panel by panel (photo-to-sheet 2b/2c).
# Started from examples/izuku/build_izuku.py (closed jacket / long pants / sneakers), then:
#   - long open coat to the calf (Luffy open front, lengthened; long-coat note), tee between the lapels from the
#     sheet's own coat-front panel, sleeves pushed up below the elbow (bare forearms, photo), hood lying on the back;
#   - slim trousers with their own front / back / side panels; modelled high-top sneakers (Izuku add_shoes method)
#     on flat patches of the sheet's sneaker drawing;
#   - hair modelled in Blender (anime-hair.md, PyroDev): mage_hair.py + painted atlas paint_hair.py;
#   - painted face decal: paint_face.py.
# Rig space: studs, Z up, front -Y, torso z 0..2, legs z -2..0, head z 1.9..3.1. Front view: screen-right = +X.
# Run: blender -b --factory-startup --python build_mage.py   (Blender 5.x: the skill's .blend files are 5.x)
import bpy, bmesh, math, sys, os, subprocess, numpy as np
from mathutils import Matrix, Vector
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
SKILL = os.environ.get("R6_SKILL_DIR", os.path.expanduser("~/.claude/skills/roblox-character-modeling")).replace("\\", "/") + "/"
SRC = SKILL + "assets/naruto_cel_paint.blend"
PY = os.environ.get("R6_PYTHON", sys.executable if "python" in os.path.basename(sys.executable) else "python3")
bpy.ops.wm.open_mainfile(filepath=SKILL + "assets/standard_r6_rigged.blend")
bpy.data.objects["Sketchfab_model"].rotation_euler[0] = math.radians(90)
ico = bpy.data.objects.get("Icosphere")
if ico:
    ico.hide_render = True
    ico.hide_viewport = True
ARM = bpy.data.objects["Object_4"]; BODY = bpy.data.objects["Object_19"]; HEAD = bpy.data.objects["Object_18"]
SHEET = D + "references/clothing-sheet-padded.png"
img = bpy.data.images.load(SHEET); W, H = img.size; img.pack()
# panel boxes (x0, y0, x1, y1) in sheet pixels: connected components of the unpadded sheet (1264 x 848)
PNL = {
    "sleeve_A": (4, 20, 166, 345), "coat_front": (137, 7, 478, 426), "coat_back": (547, 17, 906, 425),
    "sleeve_B": (900, 20, 1070, 345), "sleeve_C": (1090, 19, 1259, 345), "belt": (933, 374, 1256, 404),
    "pants_side_A": (7, 442, 161, 838), "pants_front": (171, 441, 442, 838), "pants_back": (486, 440, 758, 838),
    "pants_side_B": (762, 442, 916, 838), "tee_front": (929, 438, 1090, 598), "tee_back": (1096, 438, 1256, 598),
    "shoe": (934, 695, 1155, 839), "sole": (1163, 616, 1248, 838),
}
# inside the coat-front panel: the tee shows between the lapels from x 257..346, y 55..285 (white runs per row)
TEE_U = ((257 - 137) / 341 + 0.02, (346 - 137) / 341 - 0.02); TEE_V = ((426 - 285) / 419 + 0.02, (426 - 58) / 419)
# flat colour patches on the sheet's sneaker drawing and coat (sheet px)
PATCH = {"shoe_light": (1025, 790), "shoe_mid": (955, 790), "shoe_dark": (1115, 800), "sole": (1052, 752),
         "tread": (1205, 745), "lace": (1050, 750), "shoe_collar": (970, 727), "pants": (300, 700), "navy": (700, 300)}
SKIN_RGB = (250, 214, 190); TEE_RGB = (244, 252, 254); PANTS_RGB = (30, 28, 34); LINING_RGB = (24, 26, 44)

def uv_in(name, u, v):
    x0, y0, x1, y1 = PNL[name]
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    u = 0.03 + 0.94 * u; v = 0.02 + 0.96 * v          # skip the drawing's outline (dark seams where pieces meet)
    return ((x0 + u * (x1 - x0)) / W, 1 - (y0 + (1 - v) * (y1 - y0)) / H)

def patch_uv(name, k):
    px, py = PATCH[name]; return ((px + 1 + (k % 5) * 0.8) / W, 1 - (py + 1 + (k // 5 % 5) * 0.8) / H)

def lin(val, lo, hi): return (val - lo) / (hi - lo)

px = np.array(img.pixels[:]).reshape(H, W, 4)[::-1]            # row 0 = top, for the patch check
print("PATCHES", {k: tuple(int(c * 255) for c in px[y, x, :3]) for k, (x, y) in PATCH.items()})

# ---------- clothing shapes from the Cel Paint model ----------
TAKE = ["Cloth_Jacket", "Cloth_Sleeve_Left", "Cloth_Sleeve_Right", "Cloth_Pants_Left", "Cloth_Pants_Right"]
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = list(TAKE)                                     # a copy: load() fills the list in place
BONE = {"Torso": "Torso_00", "Head": "Head_01", "Left Arm": "Left Arm_02", "Right Arm": "Right Arm_03", "Left Leg": "Left Leg_04", "Right Leg": "Right Leg_05"}
for ob in dst.objects:
    par = ob.parent
    M = (par.matrix_world if par else Matrix.Identity(4)) @ ob.matrix_parent_inverse @ ob.matrix_basis
    bpy.context.scene.collection.objects.link(ob)
    ob.data.transform(M); ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis = Matrix.Identity(4)
    for g in ob.vertex_groups:
        if g.name in BONE: g.name = BONE[g.name]
    for m in ob.modifiers:
        if m.type == 'ARMATURE': m.object = ARM
for o in [o for o in bpy.data.objects if o.name in ("r6Rig", "rig") and not o.users_collection]: bpy.data.objects.remove(o)
O = {o.name: o for o in dst.objects}

def pull_in(x, xmax, top):                                       # Luffy: squeeze cloth out of the hanging hands
    ax = abs(x)
    return x if ax <= 0.85 else math.copysign(0.85 + (ax - 0.85) * (xmax - 0.85) / (top - 0.85), x)

# ---------- slim trousers (first: the tee hem is placed in front of them) ----------
for n, cx in (("Cloth_Pants_Left", 0.5), ("Cloth_Pants_Right", -0.5)):
    for v in O[n].data.vertices:
        s = 0.92 if v.co.z < -0.35 else 0.92 + 0.08 * min((v.co.z + 0.35) / 0.3, 1.0)
        if v.co.z < -1.3: s -= 0.03
        v.co.x = cx + (v.co.x - cx) * s; v.co.y *= s
PX = max(abs(v.co.x) for n in ("Cloth_Pants_Left", "Cloth_Pants_Right") for v in O[n].data.vertices)
for n in ("Cloth_Pants_Left", "Cloth_Pants_Right"):
    for v in O[n].data.vertices:
        k = min(max((v.co.z + 0.3) / 0.25, 0.0), 1.0)
        if k: v.co.x = v.co.x + (pull_in(v.co.x, 1.0, PX) - v.co.x) * k
PANTS_FRONT = min(v.co.y for n in ("Cloth_Pants_Left", "Cloth_Pants_Right") for v in O[n].data.vertices if -0.4 < v.co.z < 0.1)
print("PANTS front y", round(PANTS_FRONT, 3))

# ---------- long open coat ----------
HEM = -1.5; OPEN = 0.42; TEE_HEM = -0.28
J = O["Cloth_Jacket"]
z_lo0 = min(v.co.z for v in J.data.vertices)
for v in J.data.vertices:                                        # lengthen: everything under z 0.45 stretched to the calf
    if v.co.z < 0.45: v.co.z = 0.45 + (v.co.z - 0.45) * ((0.45 - HEM) / (0.45 - z_lo0))
JX = max(abs(v.co.x) for v in J.data.vertices)
def tee_y(z):                                                    # tee surface: near the chest, in front of the trousers at the hip
    k = min(max((0.15 - z) / 0.25, 0.0), 1.0); return -0.535 + (PANTS_FRONT - 0.035 + 0.535) * k
for v in J.data.vertices:
    k = min(max((0.75 - v.co.z) / 0.3, 0.0), 1.0)                # out of the hanging hands, then flare under them
    if k and v.co.z > -0.1: v.co.x = v.co.x + (pull_in(v.co.x, 1.03, JX) - v.co.x) * k
    if v.co.z < -0.1:
        t = (-0.1 - v.co.z) / (-0.1 - HEM); v.co.x = pull_in(v.co.x, 1.03, JX) * (1 + 0.24 * t); v.co.y *= 1 + 0.3 * t
    if v.co.y < -0.5 and v.co.z >= TEE_HEM - 0.05:               # tee between the lapels: pushed back to the tee surface
        k = min(max((OPEN + 0.07 - abs(v.co.x)) / 0.12, 0.0), 1.0)
        v.co.y = v.co.y + (tee_y(v.co.z) - v.co.y) * k
bm = bmesh.new(); bm.from_mesh(J.data)                           # open under the tee hem: the trousers show
dead = [f for f in bm.faces if f.calc_center_median().z < TEE_HEM + 0.05 and abs(f.calc_center_median().x) < OPEN
        and f.calc_center_median().y < -0.25]
bmesh.ops.delete(bm, geom=dead, context='FACES')
for v in bm.verts:                                               # straight tee hem (no hanging tab of tee)
    if abs(v.co.x) < OPEN - 0.02 and v.co.y < -0.4 and v.co.z < TEE_HEM + 0.05:
        v.co.z = TEE_HEM + 0.05
bm.to_mesh(J.data); bm.free()

# sleeves pushed up just under the elbow (bottom z 0.95), the cuff bunched wider (photo)
for n, cx in (("Cloth_Sleeve_Left", 1.5), ("Cloth_Sleeve_Right", -1.5)):
    zs = [v.co.z for v in O[n].data.vertices]; s0 = min(zs)
    for v in O[n].data.vertices:
        if v.co.z < 2.0: v.co.z = 2.0 - (2.0 - v.co.z) * ((2.0 - 0.95) / (2.0 - s0))
        if v.co.z < 1.25:
            f = 1 + 0.05 * (1.25 - v.co.z) / 0.3
            v.co.x = cx + (v.co.x - cx) * f; v.co.y *= f

# ---------- UVs: each face picks a sheet panel by its normal ----------
def bbox(names):
    P = np.concatenate([np.array([v.co[:] for v in O[n].data.vertices]) for n in names]); return P.min(0), P.max(0)

def side_of(n):
    if abs(n.z) > 0.75: return "top" if n.z > 0 else "bottom"
    if abs(n.y) >= abs(n.x): return "front" if n.y < 0 else "back"
    return "px" if n.x > 0 else "nx"

def map_piece(name):
    ob = O[name]; me = ob.data
    lo, hi = bbox([name]); cx = (lo[0] + hi[0]) / 2
    uvl = me.uv_layers.new(name="SheetUV"); left = cx > 0
    for p in me.polygons:
        s = side_of(p.normal); pc = p.center; uvs = []
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if name == "Cloth_Jacket":
                v = lin(co.z, lo[2], hi[2])
                tee = abs(pc.x) < OPEN and pc.y > -0.62 and pc.z > TEE_HEM
                if (s == "front" or (s == "top" and pc.y < -0.2)) and tee:
                    uv = uv_in("coat_front", TEE_U[0] + (TEE_U[1] - TEE_U[0]) * lin(co.x, -OPEN, OPEN),
                               TEE_V[0] + (TEE_V[1] - TEE_V[0]) * lin(co.z, TEE_HEM, hi[2]))
                elif s == "front":                               # lapels: the panel's outer parts either side of the tee
                    if pc.x < 0: uv = uv_in("coat_front", (TEE_U[0] - 0.03) * lin(co.x, lo[0], -OPEN), v)
                    else: uv = uv_in("coat_front", TEE_U[1] + 0.03 + (0.97 - TEE_U[1]) * lin(co.x, OPEN, hi[0]), v)
                elif s == "top": uv = uv_in("coat_back", 1 - lin(co.x, lo[0], hi[0]), 0.86 + 0.1 * lin(co.y, lo[1], hi[1]))
                elif s == "back": uv = uv_in("coat_back", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "bottom": uv = uv_in("coat_back", 1 - lin(co.x, lo[0], hi[0]), 0.01)
                else:
                    t = lin(co.y, lo[1], hi[1]); uv = uv_in("coat_back", 0.08 * t if s == "px" else 1 - 0.08 * t, v)
            elif name.startswith("Cloth_Sleeve"):
                v = lin(co.z, lo[2], hi[2]); pnl = "sleeve_C" if left else "sleeve_A"
                if s in ("front", "bottom"): uv = uv_in(pnl, lin(co.x, lo[0], hi[0]) if left else lin(co.x, lo[0], hi[0]), v)
                elif s == "back": uv = uv_in("sleeve_B", 1 - lin(co.x, lo[0], hi[0]), v)
                elif s == "top": uv = uv_in(pnl, lin(co.x, lo[0], hi[0]), 0.86 + 0.1 * lin(co.y, lo[1], hi[1]))
                else: uv = uv_in("sleeve_B" if (s == "px") == left else pnl, 0.2 + 0.6 * lin(co.y, lo[1], hi[1]), v)
            elif name.startswith("Cloth_Pants"):
                plo, phi = bbox(["Cloth_Pants_Left", "Cloth_Pants_Right"])
                v = lin(co.z, plo[2], phi[2] + 0.04)
                if s in ("front", "top", "bottom"): uv = uv_in("pants_front", lin(co.x, plo[0], phi[0]), v)
                elif s == "back": uv = uv_in("pants_back", 1 - lin(co.x, plo[0], phi[0]), v)
                elif (s == "px") == left: uv = uv_in("pants_side_B" if left else "pants_side_A", lin(co.y, lo[1], hi[1]) if left else 1 - lin(co.y, lo[1], hi[1]), v)
                else: uv = uv_in("pants_side_A" if left else "pants_side_B", 1 - lin(co.y, lo[1], hi[1]) if left else lin(co.y, lo[1], hi[1]), v)
            uvs.append(uv)
        for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
for n in TAKE: map_piece(n)
for ob in O.values():
    for u in [u for u in ob.data.uv_layers if u.name != "SheetUV"]: ob.data.uv_layers.remove(u)
    ob.data.uv_layers["SheetUV"].active = True; ob.data.uv_layers["SheetUV"].active_render = True

# ---------- modelled parts on one sheet patch each ----------
def attach(ob, group):
    ob.parent = ARM; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.vertex_groups.new(name=group).add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = ARM; ob.visible_shadow = False

def part(name, verts, faces, group, colour, bevel=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="SheetUV")
    for k, l in enumerate(uv.data): l.uv = patch_uv(colour, k)
    for p in me.polygons: p.use_smooth = False
    if bevel:
        m = ob.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    attach(ob, group); O[name] = ob; return ob

def loft(secs):
    vs, fs = [], []
    for y, hw, zb, zt in secs: vs += [(-hw, y, zb), (hw, y, zb), (hw, y, zt), (-hw, y, zt)]
    for i in range(len(secs) - 1):
        a, b = 4 * i, 4 * i + 4
        for k in range(4): fs.append((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k))
    fs.append((3, 2, 1, 0)); n = 4 * (len(secs) - 1); fs.append((n, n + 1, n + 2, n + 3))
    return vs, fs

def shift(vf, dx):
    vs, fs = vf; return [(x + dx, y, z) for x, y, z in vs], fs

# sneakers: grey / white high-tops, colours from the sheet's sneaker drawing (Izuku add_shoes; low toe, high collar)
SPLIT = 0.03
SOLE = [(-0.79, 0.30, -2.0, -1.93), (-0.75, 0.45, -2.0, -1.93), (-0.64, 0.50, -2.0, -1.93), (0.52, 0.50, -2.0, -1.93), (0.60, 0.40, -2.0, -1.93)]
TREAD = [(y, hw - 0.015, -2.03, -2.0) for y, hw, _, _ in SOLE]
UPPER = [(-0.76, 0.28, -1.93, -1.87), (-0.72, 0.43, -1.93, -1.82), (-0.63, 0.48, -1.93, -1.78), (-0.53, 0.485, -1.93, -1.74),
         (-0.515, 0.485, -1.93, -1.48), (0.48, 0.485, -1.93, -1.48), (0.55, 0.45, -1.93, -1.50), (0.585, 0.36, -1.93, -1.56)]
TOECAP = [(y, hw + 0.008, zb, min(zt, -1.80) + 0.006) for y, hw, zb, zt in UPPER[:4]]
COLLAR = [(-0.53, 0.497, -1.60, -1.48), (0.49, 0.497, -1.60, -1.48), (0.56, 0.46, -1.60, -1.50)]
HEEL = [(0.20, 0.497, -1.93, -1.66), (0.49, 0.497, -1.93, -1.66), (0.56, 0.46, -1.93, -1.68)]
SWOOP = [(-0.30, 0.497, -1.86, -1.76), (0.05, 0.497, -1.86, -1.70), (0.25, 0.497, -1.80, -1.66)]   # mid-grey side panel (original shape)
for side, xc in (("Left", 0.5), ("Right", -0.5)):
    xc = xc + SPLIT * (1 if xc > 0 else -1); grp = "Left Leg_04" if side == "Left" else "Right Leg_05"
    part(f"Shoe_{side}_Sole", *shift(loft(SOLE), xc), grp, "lace", 0.03)
    part(f"Shoe_{side}_Tread", *shift(loft(TREAD), xc), grp, "tread", 0.012)
    part(f"Shoe_{side}_Upper", *shift(loft(UPPER), xc), grp, "shoe_light", 0.05)
    part(f"Shoe_{side}_Toe", *shift(loft(TOECAP), xc), grp, "shoe_mid", 0.02)
    part(f"Shoe_{side}_Collar", *shift(loft(COLLAR), xc), grp, "shoe_collar", 0.02)
    part(f"Shoe_{side}_Heel", *shift(loft(HEEL), xc), grp, "shoe_dark", 0.015)
    part(f"Shoe_{side}_Panel", *shift(loft(SWOOP), xc), grp, "shoe_mid", 0.012)
    for i in range(3):                                           # crossed white laces up the tongue
        z = -1.76 + i * 0.07
        for sgn in (1, -1):
            c = [(-0.14, z - 0.02 * sgn), (0.14, z + 0.02 * sgn)]
            vs = [(x + dx + xc, y, zz + dz) for (x, zz) in c for y in (-0.545, -0.52) for dx, dz in ((0, -0.01), (0, 0.01))]
            fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            part(f"Shoe_{side}_Lace{i}{'a' if sgn > 0 else 'b'}", vs, fs, grp, "lace")
    # the gap between the shoes: a recessed dark strip, one half per leg (v9 lesson: a Torso-weighted strip floats in poses)
    half = loft([(-0.515, 0.0275, -2.0, -1.55), (0.515, 0.0275, -2.0, -1.55)])
    part(f"Shoe_{side}_SplitShade", *shift(half, 0.0275 * (1 if xc > 0 else -1)), grp, "shoe_dark")
part("Pants_Gusset", *loft([(-0.53, 0.16, -0.35, 0.09), (0.45, 0.16, -0.35, 0.09)]), "Torso_00", "pants")   # fly gap

# ---------- hood lying on the upper back (photo), modelled: a bowl against the back of the neck ----------
hv, hf = [], []; NU, NV = 16, 9; HC = Vector((0, 0.8, 2.0)); HR = (0.56, 0.26, 0.34)
for j in range(NV + 1):
    b = math.radians(-80 + 160 * j / NV)                         # -80 (bottom tip) .. +80 (top rim)
    for i in range(NU + 1):
        a = math.radians(-90 + 180 * i / NU)                     # across the back, -X .. +X
        x = HR[0] * math.sin(a) * math.cos(b); y = HR[1] * math.cos(a) * math.cos(b); z = HR[2] * math.sin(b)
        if b < 0: z *= 1.35; x *= 1 - 0.35 * (-b / math.radians(80))   # pointed bottom of the hood
        hv.append((HC.x + x, HC.y + max(y, -0.1), HC.z + z))
for j in range(NV):
    for i in range(NU): hf.append((j * (NU + 1) + i, j * (NU + 1) + i + 1, (j + 1) * (NU + 1) + i + 1, (j + 1) * (NU + 1) + i))
hme = bpy.data.meshes.new("Coat_Hood"); hme.from_pydata(hv, [], hf); hme.update()
hood = bpy.data.objects.new("Coat_Hood", hme); bpy.context.scene.collection.objects.link(hood)
huv = hme.uv_layers.new(name="SheetUV")
for p in hme.polygons:
    for li in p.loop_indices:
        vi = hme.loops[li].vertex_index; huv.data[li].uv = uv_in("sleeve_B", 0.1 + 0.8 * (vi % (NU + 1)) / NU, 0.15 + 0.7 * (vi // (NU + 1)) / NV)   # folded cloth: reads apart from the coat back
    p.use_smooth = True
hme.flip_normals() if sum((p.normal.y for p in hme.polygons)) < 0 else None   # outer face out (else the lining shows)
attach(hood, "Torso_00"); O["Coat_Hood"] = hood

# ---------- hair: modelled (anime-hair.md): cap fitted on the real head + triangle-section locks; painted atlas ----------
sys.path.insert(0, D); import mage_hair as MH
hair_png = D + "references/hair_atlas.png"
subprocess.run([PY, "-I", D + "paint_hair.py", hair_png], check=True)
hd = MH.Head(MH.head_bvh(HEAD, ARM)); hcap = MH.build_cap(hd); hlocks = MH.build_locks(hd)
bpy.ops.object.select_all(action='DESELECT'); hcap.select_set(True); hlocks.select_set(True)
bpy.context.view_layer.objects.active = hlocks; bpy.ops.object.join(); hair = hlocks; hair.name = "Hair"
attach(hair, "Head_01"); O["Hair"] = hair

# ---------- face: painted decal on a thin curved shell in front of the round head ----------
face_png = D + "references/face.png"
subprocess.run([PY, "-I", D + "paint_face.py", face_png], check=True)
fv, ff = [], []; NA, NZ = 12, 6
for j in range(NZ + 1):
    for i in range(NA + 1):
        a = math.radians(-62 + 124 * i / NA); z = 2.0 + 1.0 * j / NZ
        fv.append((math.sin(a) * 0.606, -math.cos(a) * 0.606, z))
for j in range(NZ):
    for i in range(NA): ff.append((j * (NA + 1) + i, j * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i))
fme = bpy.data.meshes.new("Face"); fme.from_pydata(fv, [], ff); fme.update()
face = bpy.data.objects.new("Face", fme); bpy.context.scene.collection.objects.link(face)
fuv = fme.uv_layers.new(name="SheetUV")
for p in fme.polygons:
    for li in p.loop_indices:
        vi = fme.loops[li].vertex_index; fuv.data[li].uv = ((vi % (NA + 1)) / NA, (vi // (NA + 1)) / NZ)
    p.use_smooth = True
attach(face, "Head_01")

# ---------- materials: sheet -> Emission (flat, unlit), Principled wired for export ----------
def sheet_mat(name, image, alpha=False):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree: mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "SheetUV"
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if alpha:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat
def flat(name, rgb):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree
    c = tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb) + (1,)
    m.diffuse_color = c; nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); return m
mat = sheet_mat("Mage_Sheet", img)
himg = bpy.data.images.load(hair_png); himg.pack(); hmat = sheet_mat("Mage_Hair", himg)
fimg = bpy.data.images.load(face_png); fimg.pack(); fmat = sheet_mat("Mage_Face", fimg, alpha=True)
lining = flat("Coat_Lining", LINING_RGB)
for n, ob in O.items():
    ob.data.materials.clear(); ob.data.materials.append(hmat if n == "Hair" else mat); ob.visible_shadow = False
face.data.materials.append(fmat); face.visible_shadow = False
for md in J.modifiers:                                           # Roblox MeshPart limit 20k tris: the solidified coat at
    if md.type == 'SUBSURF':                                     # subdivision 2 was 33k, at 1 it is well under
        md.levels = 1; md.render_levels = 1
# coat + hood: real thickness with a dark lining (seen through the open front, from below, inside the hood)
for ob in (J, hood):
    sol = ob.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.035; sol.offset = -1; sol.material_offset = 1; sol.material_offset_rim = 1
    ob.data.materials.append(lining)
    for md in [m for m in ob.modifiers if m.type == 'ARMATURE']: ob.modifiers.move(list(ob.modifiers).index(md), len(ob.modifiers) - 1)

skin = flat("Skin_Plain", SKIN_RGB); tee = flat("Under_Tee", TEE_RGB); pants = flat("Under_Pants", PANTS_RGB)
for ob in (BODY, HEAD):
    base = len(ob.data.materials)
    for m in (skin, tee, pants): ob.data.materials.append(m)
    for p in ob.data.polygons:
        c = p.center
        if ob is BODY and abs(c.x) < 1.0 and c.z > -0.05: p.material_index = base + 1      # torso under the coat: tee white
        elif ob is BODY and c.z < 0.0 and abs(c.x) < 1.0: p.material_index = base + 2      # legs under the trousers
        else: p.material_index = base                                                     # arms (bare forearms), hands, head
    ob.visible_shadow = False
for md in BODY.modifiers:
    if md.type == "BEVEL": md.material = BODY.data.materials.find("Skin_Plain")
g = BODY.vertex_groups.new(name="RoundHands"); g.add([v.index for v in BODY.data.vertices if abs(v.co.x) > 0.99 and v.co.z < 0.35], 1.0, 'REPLACE')
b = BODY.modifiers.new("RoundHands", 'BEVEL'); b.width = 0.09; b.segments = 3; b.limit_method = 'VGROUP'; b.vertex_group = "RoundHands"
BODY.modifiers.move(len(BODY.modifiers) - 1, 0)

sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=D + "r6_mage.blend")
print("BUILT", sorted(O))
