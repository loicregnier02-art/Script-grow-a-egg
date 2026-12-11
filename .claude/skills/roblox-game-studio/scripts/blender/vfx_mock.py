"""VFX key-frame MOCK: compose the textures / meshes of an effect in a small 3D scene and render ONE still, to judge the
look BEFORE writing the Luau recipe (you cannot run Roblox: this is your eye). Layers behave like Roblox ones:
light 0 = ink (alpha blend, LightEmission 0), light 1 = additive glow (LightEmission 1).

  blender -b --factory-startup -P vfx_mock.py -- mock.json OUT.png [TEXTURE_DIR]

mock.json:
{ "camera": {"pos": [9, -14, 5], "target": [0, 0, 3], "lens": 35},
  "sky": "#5c6c88", "ground": "#6b6a70", "textures": "path/to/vfx_textures_out",      (PNG names without .png)
  "dummies": [{"pos": [0, 6, 0], "yaw": 180, "color": "#1d1f2a"}],                     R6 silhouettes (scale ref)
  "layers": [
    {"decal": "ink_pool_dark", "pos": [0, 0, 0], "size": 14, "light": 0, "rot": 20},
    {"billboard": "glow", "pos": [0, 0, 3], "size": 10, "light": 1, "bright": 0.4, "color": "#7a5aff"},
    {"billboard": "shadow_flame_flipbook_dark", "frame": 5, "grid": 4, "scatter": {"n": 14, "radius": 2.5, "z": [0.5, 7]},
     "size": [3, 6], "light": 0, "seed": 1},
    {"mesh": "tendrils", "pos": [0, 0, 0], "scale": 8, "color": "#06040a", "rim": "#6a4cff"}      (vfx_meshes.py builders)
  ] }
Coordinates: Blender Z up (Roblox Y up), 1 unit = 1 stud. Look at the PNG: ink reads black with a thin cold rim? layers
overlap into ONE silhouette? scale right next to the 5-stud R6 dummy? If it looks like a purple circle + lines, redo it."""
import sys, os, json, math, random
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector

def hexc(h, a=1.0):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

def mat_tex(name, img_path, light, bright=1.0, color='#ffffff', frame=None, grid=4):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.blend_method = 'BLEND'
    if hasattr(m, 'shadow_method'): m.shadow_method = 'NONE'
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(img_path); tex.extension = 'CLIP'
    if frame is not None:  # pick one flipbook cell
        uv = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        gy, gx = divmod(frame, grid); mp.inputs['Scale'].default_value = (1 / grid, 1 / grid, 1)
        mp.inputs['Location'].default_value = (gx / grid, 1 - (gy + 1) / grid, 0)
        nt.links.new(uv.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    tint = nt.nodes.new('ShaderNodeMixRGB'); tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = hexc(color); nt.links.new(tex.outputs['Color'], tint.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = bright * (2.0 if light else 1.0)
    nt.links.new(tint.outputs[0], em.inputs['Color']); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    if light:  # additive
        add = nt.nodes.new('ShaderNodeAddShader'); mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(tex.outputs['Alpha'], mul.inputs[0]); mul.inputs[1].default_value = 1.0
        em2 = nt.nodes.new('ShaderNodeEmission'); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'
        nt.links.new(tint.outputs[0], vm.inputs[0]); nt.links.new(mul.outputs[0], vm.inputs['Scale'])
        nt.links.new(vm.outputs[0], em2.inputs['Color']); em2.inputs['Strength'].default_value = bright * 2.0
        nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em2.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], out.inputs[0])
    else:
        mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(tex.outputs['Alpha'], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    return m

def plane(name, size, loc, mat, rot_z=0.0, face_cam=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object; o.name = name
    o.scale = (size[0], size[1], 1) if isinstance(size, (list, tuple)) else (size, size, 1); o.rotation_euler.z = math.radians(rot_z)
    o.data.materials.append(mat)
    if face_cam:
        o.rotation_euler = (math.pi / 2, 0, 0); c = o.constraints.new('TRACK_TO'); c.target = face_cam
        c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
    return o

def flat(name, rgba, rough=.8):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough; return m

def dummy(pos, yaw, color):
    m = flat('dummy', hexc(color)); parts = [((0, 0, 3), (2, 1, 2)), ((0, 0, 4.5), (1.2, 1.2, 1.2)), ((1.5, 0, 3), (1, 1, 2)),
                                             ((-1.5, 0, 3), (1, 1, 2)), ((.5, 0, 1), (1, 1, 2)), ((-.5, 0, 1), (1, 1, 2))]
    for p, s in parts:
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = s
        R = math.radians(yaw); x, y = p[0] * math.cos(R) - p[1] * math.sin(R), p[0] * math.sin(R) + p[1] * math.cos(R)
        o.location = (pos[0] + x, pos[1] + y, pos[2] + p[2]); o.rotation_euler.z = R; o.data.materials.append(m)

def main():
    argv = sys.argv[sys.argv.index('--') + 1:]; cfg = json.load(open(argv[0])); out = argv[1]
    base = os.path.dirname(os.path.abspath(argv[0])); texdir = argv[2] if len(argv) > 2 else os.path.join(base, cfg.get('textures', '.'))
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = cfg.get('res', [1280, 720])
    sc.view_settings.view_transform = 'Standard'; 
    if hasattr(sc.eevee, 'use_bloom'): sc.eevee.use_bloom = True; sc.eevee.bloom_intensity = .06
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc(cfg.get('sky', '#5c6c88'))
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = .8
    bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.object; g.data.materials.append(flat('ground', hexc(cfg.get('ground', '#6b6a70'))))
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(30))); bpy.context.object.data.energy = 3
    c = cfg['camera']; bpy.ops.object.camera_add(location=c['pos']); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = c.get('lens', 35); bpy.ops.object.empty_add(location=c.get('target', [0, 0, 3])); tgt = bpy.context.object
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    for d in cfg.get('dummies', []):
        dummy(d.get('pos', [0, 0, 0]), d.get('yaw', 0), d.get('color', '#1d1f2a'))
    for li, L in enumerate(cfg['layers']):
        light = L.get('light', 1); rnd = random.Random(L.get('seed', li))
        if 'mesh' in L:
            import vfx_meshes
            o = vfx_meshes.ALL[L['mesh']](); s = L.get('scale', 1); o.scale = (s, s, s) if not isinstance(s, list) else s
            o.location = L.get('pos', [0, 0, 0]); mm = flat('mesh', hexc(L.get('color', '#06040a')), .6)
            mm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level' if 'Specular IOR Level' in mm.node_tree.nodes['Principled BSDF'].inputs else 'Specular'].default_value = .05; o.data.materials.append(mm)
            if L.get('rim'):  # inverted-hull outline (2nd material on a flipped solidify shell) = thin cold rim
                em = bpy.data.materials.new('rim'); em.use_nodes = True; nt = em.node_tree; nt.nodes.clear(); em.use_backface_culling = True
                e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = hexc(L['rim']); e.inputs['Strength'].default_value = 1.5
                o2 = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o2.inputs[0]); o.data.materials.append(em)
                sm = o.modifiers.new('hull', 'SOLIDIFY'); sm.thickness = L.get('rim_w', .05) / max(o.scale); sm.offset = 1
                sm.use_flip_normals = True; sm.material_offset = 1; sm.use_rim = False
            continue
        key = L.get('decal') or L.get('billboard'); img = os.path.join(texdir, key + '.png')
        n = L.get('scatter', {}).get('n', 1)
        for k in range(n):
            mat = mat_tex(f'{key}{k}', img, light, L.get('bright', 1.0), L.get('color', '#ffffff'),
                          (L['frame'] + rnd.randint(0, 3)) % 16 if 'frame' in L else None, L.get('grid', 4))
            pos = list(L.get('pos', [0, 0, 0])); size = L.get('size', 4)
            if 'scatter' in L:
                S = L['scatter']; a = rnd.uniform(0, 2 * math.pi); r = S.get('radius', 2) * math.sqrt(rnd.random())
                pos = [pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r, rnd.uniform(*S.get('z', [0, 4]))]
            sz = rnd.uniform(*size) if isinstance(size, list) else size
            if 'decal' in L:
                plane(key, sz, (pos[0], pos[1], pos[2] + .02 + li * .005), mat, L.get('rot', rnd.uniform(0, 360)))
            else:
                o = plane(key, (sz, sz * L.get('stretch', 1)), pos, mat, face_cam=cam)
    sc.render.filepath = out; bpy.ops.render.render(write_still=True); print('[mock]', out)

main()
