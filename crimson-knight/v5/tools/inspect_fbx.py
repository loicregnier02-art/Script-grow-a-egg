"""Re-import an exported character FBX (what Roblox Studio's 3D importer receives) and:
  * simulates Roblox's 1024 px texture cap (renders use the downscaled atlas; saves <atlas>_roblox1024.png)
  * checks it: MeshPart names (<Part> / <Part>__<piece>), the 6 R6 parts present, triangles per MeshPart
    (< 20k Roblox limit), UV map present, texture found, bounds (feet on the ground, height)
  * renders an 8-angle turntable sheet + head close-ups with Roblox-like lighting (ambient + sun + rim)
blender -b --factory-startup -P inspect_fbx.py -- CHAR.fbx OUT_PREFIX [face.png]"""
import sys, os, math, json
import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
FBX, PRE = os.path.abspath(a[0]), os.path.abspath(a[1]); FACE = a[2] if len(a) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
R6 = ['Head', 'Torso', 'Left Arm', 'Right Arm', 'Left Leg', 'Right Leg']
rep = {'fbx': os.path.basename(FBX), 'meshparts': {}, 'errors': []}
tex = set()
for o in objs:
    me = o.data; tris = sum(len(p.vertices) - 2 for p in me.polygons)
    base = o.name.split('__')[0]
    rep['meshparts'][o.name] = {'tris': tris, 'uv': bool(me.uv_layers), 'mats': [m.name for m in me.materials if m]}
    if base not in R6:
        rep['errors'].append(f'{o.name}: not attached to an R6 part name')
    if tris > 20000:
        rep['errors'].append(f'{o.name}: {tris} tris > 20000')
    if not me.uv_layers:
        rep['errors'].append(f'{o.name}: no UV')
    for m in me.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    tex.add((n.image.name, n.image.size[0], n.image.size[1], n.image.has_data))
# Roblox caps uploaded images at 1024x1024: show what Studio will really display and save the upload copy
for img in {n.image for o in objs for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes
            if n.type == 'TEX_IMAGE' and n.image}:
    if max(img.size) > 1024:
        rep.setdefault('notes', []).append(f'{img.name} {img.size[0]}px -> 1024 (Roblox limit), upload copy saved')
        img.scale(1024, 1024)
        dst = os.path.join(os.path.dirname(FBX), os.path.splitext(img.name)[0] + '_roblox1024.png')
        img.filepath_raw = dst; img.file_format = 'PNG'; img.save()
for p in R6:
    if p not in rep['meshparts']:
        rep['errors'].append(f'missing R6 part {p}')
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
rep['bounds'] = [list(map(lambda x: round(x, 3), lo)), list(map(lambda x: round(x, 3), hi))]
rep['textures'] = [list(t) for t in tex]; rep['total_tris'] = sum(v['tris'] for v in rep['meshparts'].values())
if not tex:
    rep['errors'].append('no texture found on import')
print('[inspect]', json.dumps(rep, indent=1))
with open(PRE + '_export_check.json', 'w') as f:
    json.dump(rep, f, indent=1)

# -------------------------------------------------------------- face decal (Roblox: Decal on Head, Face=Front)
if FACE and os.path.exists(FACE):
    head = bpy.data.objects.get('Head')
    hb = [head.matrix_world @ Vector(c) for c in head.bound_box]
    hc = sum(hb, Vector()) / 8; ymin = min(p.y for p in hb)
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(hc.x, ymin - 0.004, hc.z), rotation=(math.pi / 2, 0, 0))
    pl = bpy.context.object; m = bpy.data.materials.new('face'); m.use_nodes = True; m.blend_method = 'BLEND'
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.abspath(FACE)); nt.links.new(t.outputs[0], b.inputs['Base Color'])
    nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = 1
    b.inputs['Specular IOR Level'].default_value = 0; pl.data.materials.append(m)

# -------------------------------------------------------------- lighting close to Roblox (ambient + sun)
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = 32
s.eevee.use_gtao = True; s.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.58, 0.66, 1); bg.inputs[1].default_value = 0.9
def light(name, kind, energy, rot, color=(1, 1, 1)):
    L = bpy.data.lights.new(name, kind); L.energy = energy; L.color = color
    o = bpy.data.objects.new(name, L); s.collection.objects.link(o); o.rotation_euler = [math.radians(x) for x in rot]
    return o
light('sun', 'SUN', 2.6, (50, 0, 35)); light('rim', 'SUN', 1.2, (60, 0, 200), (0.75, 0.8, 1.0))
for o in objs:  # Roblox SmoothPlastic-ish: no strong spec
    for m in o.data.materials:
        if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
            m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.2
            m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
# backdrop colour via film: transparent + composite on grey later is overkill -> plain world colour is fine
def shot(path, target, dist, az, el, res=(600, 760), lens=50):
    s.render.resolution_x, s.render.resolution_y = res; cam.data.lens = lens
    a_, e_ = math.radians(az), math.radians(el)
    cam.location = target + Vector((math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_))) * dist
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = path; bpy.ops.render.render(write_still=True); return path

ctr = (lo + hi) / 2; H = hi.z - lo.z
paths = [shot(f'{PRE}_turn_{i}.png', ctr, H * 2.25, az, 8) for i, az in enumerate(range(0, 360, 45))]
hc = Vector((0, 0, 4.55))
close = [shot(f'{PRE}_head_{i}.png', hc, 4.2, az, el, res=(700, 700), lens=60)
         for i, (az, el) in enumerate(((0, 6), (35, 12), (90, 4), (150, 18)))]
print('[inspect] renders', paths + close)
