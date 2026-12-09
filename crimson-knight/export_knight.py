"""Export Roblox du Chevalier Écarlate + planche personnage.
blender -b --factory-startup -P export_knight.py -- OUT_DIR
-> knight_r6.fbx (MeshParts nommés comme un rig R6 + Plume + Cape, pose de repos)
   knight_palette.png (1 texture 256x32 : une case de couleur par matériau -> TextureID de chaque MeshPart)
   sheet.png (face / 3/4 / dos / gros plan casque)"""
import sys, os, math
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import knight

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'export'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
K = knight.build_knight()
eye = bpy.data.materials['K_Eye'].node_tree.nodes['Principled BSDF']; eye.inputs['Emission Strength'].default_value = 20

# ---------------------------------------------------------------- planche (avant de figer les meshes : cape animée ok)
S = bpy.context.scene; S.render.engine = 'BLENDER_EEVEE'; S.render.resolution_x = S.render.resolution_y = 900
S.eevee.use_bloom = True; S.eevee.use_gtao = True; S.eevee.taa_render_samples = 32
S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'Medium High Contrast'
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = knight.hexcol('#1c1d24')
for nm, rot, e, col in (('key', (50, 0, -30), 4, '#fff2e6'), ('rim', (60, 0, 160), 6, '#ff5060'), ('fill', (70, 0, 60), 1.5, '#9aa0ff')):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN')); S.collection.objects.link(L)
    L.data.energy = e; L.data.color = knight.hexcol(col)[:3]; L.rotation_euler = [math.radians(a) for a in rot]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 50
shots = []
for i, (az, el, d, c) in enumerate(((0, 6, 15, (0, 0, 3.3)), (40, 10, 15, (0, 0, 3.3)), (180, 8, 15, (0, 0, 3.3)), (0, 3, 4.6, (0, 0, 4.75)))):
    c = Vector(c); a, e = math.radians(az), math.radians(el)
    cam.location = c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    S.render.filepath = os.path.join(OUT, f'_v{i}.png'); bpy.ops.render.render(write_still=True); shots.append(S.render.filepath)

# ---------------------------------------------------------------- palette + fusion par membre
mats = [m for m in bpy.data.materials if m.name.startswith('K_')]
N = len(mats); pal = bpy.data.images.new('knight_palette', N * 32, 32)
px = []
for y in range(32):
    for m in mats:
        c = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        if m.name == 'K_Eye':
            c = knight.hexcol('#e6d6ff')
        px += [c[0], c[1], c[2], 1.0] * 32
pal.pixels = px; pal.filepath_raw = os.path.join(OUT, 'knight_palette.png'); pal.file_format = 'PNG'; pal.save()
final = bpy.data.materials.new('KnightPalette'); final.use_nodes = True
tex = final.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = pal; tex.interpolation = 'Closest'
b = final.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = .3; b.inputs['Roughness'].default_value = .4
final.node_tree.links.new(tex.outputs[0], b.inputs['Base Color'])

PARTS = {'Torso': K['torso'], 'Head': K['head'], 'Right Arm': K['rarm'], 'Left Arm': K['larm'],
         'Right Leg': K['rleg'], 'Left Leg': K['lleg'], 'Plume': K['plume']}
owner = {}
for o in [o for o in S.objects if o.type == 'MESH']:
    p = o.parent
    while p and p not in PARTS.values():
        p = p.parent
    owner[o] = 'Cape' if o.name == 'K_Cape' else next(n for n, j in PARTS.items() if j == p)

dg = bpy.context.evaluated_depsgraph_get(); out_objs = []
for part in list(PARTS) + ['Cape']:
    srcs = [o for o, n in owner.items() if n == part]
    me = bpy.data.meshes.new(part); import bmesh; bm = bmesh.new()
    for o in srcs:
        ev = o.evaluated_get(dg); tmp = ev.to_mesh(); tmp.transform(o.matrix_world)
        mi = [mats.index(m) for m in o.data.materials]
        for p in tmp.polygons:
            p.material_index = mi[p.material_index]
        bm.from_mesh(tmp); ev.to_mesh_clear()
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(part, me); S.collection.objects.link(ob)
    uv = me.uv_layers.new(name='UV')
    for p in me.polygons:   # chaque face -> centre de la case palette de son matériau
        for li in p.loop_indices:
            uv.data[li].uv = ((p.material_index + .5) / N, .5)
    me.materials.clear(); me.materials.append(final)
    cap = 6000 if part in ('Plume', 'Cape') else 4000   # MeshPart max 20k ; on reste léger
    if len(me.polygons) > cap:
        bpy.context.view_layer.objects.active = ob
        d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = cap / len(me.polygons)
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.ops.object.modifier_apply(modifier='dec')
    # origine = centre de la boîte (comme une Part Roblox)
    ctr = sum((Vector(c) for c in ob.bound_box), Vector()) / 8
    me.transform(__import__('mathutils').Matrix.Translation(-ctr)); ob.location = ctr
    print(f'[rbx] {part}: {len(me.polygons)} tris, {tuple(round(v, 2) for v in ob.dimensions)} studs')
    out_objs.append(ob)

for o in list(S.objects):
    if o not in out_objs and o.type in ('MESH', 'EMPTY'):
        bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT')
for o in out_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = out_objs[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'knight_r6.fbx'), use_selection=True, object_types={'MESH'},
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                         mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False)

# ---------------------------------------------------------------- planche : grande vue + 3 vignettes (comme la référence)
import subprocess  # noqa: E402  (Pillow du python système : celui de Blender ne l'a pas toujours)
subprocess.run(['python3', '-c', f"""
from PIL import Image, ImageDraw
v = [Image.open(r'{OUT}/_v%d.png' % i) for i in range(4)]
W = Image.new('RGB', (1500, 1400), (28, 29, 36))
W.paste(v[0].resize((1000, 1000)).crop((100, 0, 900, 1000)).resize((1000, 1250)), (20, 80))
for k, im in enumerate((v[3], v[1], v[2])):
    W.paste(im if k == 0 else im.crop((200, 180, 700, 780)).resize((350, 420)), (1050 + 35 * (k > 0), 30 + k * 450)) if k else W.paste(im.resize((420, 420)), (1050, 30))
ImageDraw.Draw(W).rounded_rectangle((1048, 28, 1472, 452), 14, outline=(110, 110, 125), width=3)
W.save(r'{OUT}/sheet.png')
"""], check=True)
for i in range(4):
    os.remove(os.path.join(OUT, f'_v{i}.png'))
