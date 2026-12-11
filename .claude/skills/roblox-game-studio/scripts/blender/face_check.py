"""Face decal check on the real R6 head (round 9): judge a decals.py face AS IT WILL LOOK in game, not on a flat swatch.
Run: blender -b --factory-startup -P face_check.py -- FACE.png OUT.png [--skin #hex] [--ref REF.jpg]
Renders the R6 base head (assets/r6_base.glb) with the decal projected on the front (Roblox Decal Face=Front maps the
image onto the front face of the head), front + 3/4 views under a soft key light, and, with --ref, puts a RELL face
crop on the left of the sheet for a side-by-side comparison. Read the sheet; fix the decal; render again."""
import bpy, sys, os, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
FACE, OUT = os.path.abspath(a[0]), os.path.abspath(a[1])
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
SKIN, REF = opt('--skin', '#d29a6e'), opt('--ref', None)
HERE = os.path.dirname(os.path.abspath(__file__))
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '..', 'assets', 'r6_base.glb'))
head = None
for o in list(bpy.context.scene.objects):
    nm = (o.name + ' ' + (o.parent.name if o.parent else '')).lower()
    if o.type == 'MESH' and 'head' in nm and head is None:
        head = o
for o in list(bpy.context.scene.objects):
    if o is not head and o.type == 'MESH':
        o.hide_render = True
bpy.context.view_layer.update()
mw = head.matrix_world.copy(); head.parent = None; head.matrix_world = mw
bpy.ops.object.select_all(action='DESELECT'); head.select_set(True); bpy.context.view_layer.objects.active = head
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)     # object space == world axes
bpy.context.view_layer.update()
bb = [head.matrix_world @ Vector(c) for c in head.bound_box]
lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)]); C = (lo + hi) / 2
# the head may face +Y or -Y: put the decal on the side the camera looks at (-Y), mirrored if needed
size = hi - lo
m = bpy.data.materials.new('skin'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
bs = N['Principled BSDF']; bs.inputs['Base Color'].default_value = lin(SKIN); bs.inputs['Roughness'].default_value = .65
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
img = N.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(FACE); img.extension = 'CLIP'
# object coords -> decal UV: u = x across the front, v = z up; the decal spans the head front square
inv = head.matrix_world.inverted(); lo_o = inv @ lo; hi_o = inv @ hi
cx, cz = (lo_o.x + hi_o.x) / 2, (lo_o.z + hi_o.z) / 2; sx, sz = abs(hi_o.x - lo_o.x), abs(hi_o.z - lo_o.z)
span = max(sx, sz) * .98
mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = 1 / span; mu.inputs[2].default_value = .5 - cx / span
mv = N.new('ShaderNodeMath'); mv.operation = 'MULTIPLY_ADD'; mv.inputs[1].default_value = 1 / span; mv.inputs[2].default_value = .5 - cz / span
L.new(sep.outputs['X'], mu.inputs[0]); L.new(sep.outputs['Z'], mv.inputs[0])
cmb = N.new('ShaderNodeCombineXYZ'); L.new(mu.outputs[0], cmb.inputs['X']); L.new(mv.outputs[0], cmb.inputs['Y']); L.new(cmb.outputs[0], img.inputs[0])
# only on the front half (normal facing -Y in world)
geo = N.new('ShaderNodeNewGeometry'); sn = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sn.inputs[0])
fr = N.new('ShaderNodeMath'); fr.operation = 'LESS_THAN'; fr.inputs[1].default_value = -.15; L.new(sn.outputs['Y'], fr.inputs[0])
k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(fr.outputs[0], k.inputs[0]); L.new(img.outputs['Alpha'], k.inputs[1])
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(k.outputs[0], mx.inputs['Factor'])
mx.inputs[6].default_value = lin(SKIN); L.new(img.outputs['Color'], mx.inputs[7]); L.new(mx.outputs[2], bs.inputs['Base Color'])
head.data.materials.clear(); head.data.materials.append(m)
for p in head.data.polygons:
    p.use_smooth = True
s = bpy.context.scene
for _e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: s.render.engine = _e; break
    except TypeError: pass
s.render.resolution_x = s.render.resolution_y = 600
s.view_settings.view_transform = 'Standard'
if hasattr(s.eevee, 'use_gtao'): s.eevee.use_gtao = True
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.06, .06, .07, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 4.0
for nm, rot, e in (('key', (55, 0, -30), 3.0), ('rim', (60, 0, 160), 1.2)):
    l = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN')); l.data.energy = e; bpy.context.scene.collection.objects.link(l)
    l.rotation_euler = [math.radians(v) for v in rot]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 85
paths = []
for i, az in enumerate((0, 28)):
    d = max(size) * 3.6; r = math.radians(az)
    cam.location = C + Vector((math.sin(r) * d, -math.cos(r) * d, size.z * .05))
    cam.rotation_euler = (C - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = OUT[:-4] + f'_{i}.png'; bpy.ops.render.render(write_still=True); paths.append(s.render.filepath)
try:
    from PIL import Image
    ims = [Image.open(p).convert('RGB') for p in paths]
    if REF:
        r = Image.open(REF).convert('RGB'); r = r.resize((int(r.width * 600 / r.height), 600)); ims.insert(0, r)
    W = sum(i.width for i in ims); sheet = Image.new('RGB', (W, 600)); x = 0
    for i in ims:
        sheet.paste(i, (x, 0)); x += i.width
    sheet.save(OUT)
except ImportError:
    pass
print('[face_check]', OUT)
