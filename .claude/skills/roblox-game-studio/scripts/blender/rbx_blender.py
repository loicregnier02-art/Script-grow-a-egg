"""rbx_blender — Blender (4.x) helpers to build stylized Roblox-ready assets headless.

Usage inside a build script run with:
    blender -b --factory-startup -P my_asset.py -- <out_dir>

    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # or the kit dir
    from rbx_blender import *

Conventions: 1 Blender unit = 1 Roblox stud, Z up in Blender (exported as Y up), creature faces -Y
in Blender (= Roblox front, -Z look vector after export).
Pipeline: blob()/limb()/spikes() -> painted() materials -> finalize() -> bake_painted() -> export_fbx() -> preview().
"""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix

# ---------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1.0
    return s

def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj

def _select_only(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

def hexcol(h, a=1.0):
    """'#ff5533' -> linear RGBA (Blender colors are linear)."""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)

# ---------------------------------------------------------------- materials
def painted(name, top, bottom=None, ao=0.6, noise=0.06, rough=0.7, metal=0.0, emit=0.0,
            grad='normal', edge=0.0, lines=0.0, mid=None):
    """Hand-painted look baked into the albedo: colour gradient x AO (+ edge highlights, strand lines).
    grad='normal' : bottom colour on down-facing surfaces, top colour on up-facing ones (bodies, armour).
    grad='attr'   : gradient along the float attribute 'grad' (0 root -> 1 tip), set by strand()/mane().
    edge  : 0..0.6 bright worn edges on convex corners (armour, wood) — needs beveled geometry.
    lines : 0..0.5 dark strand lines (hair, fur, cloth folds).  mid : optional middle colour.
    Feeds an Emission socket that bake_painted()/bake_atlas() bakes into the colour map, so the
    stylized shading survives in Roblox (which only gets ColorMap/Roughness/Metalness)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes; L = nt.links
    out = N.new('ShaderNodeOutputMaterial')
    geo = N.new('ShaderNodeNewGeometry')
    ramp = N.new('ShaderNodeValToRGB'); els = ramp.color_ramp.elements
    els[0].color = hexcol(bottom or top); els[1].color = hexcol(top)
    if grad == 'attr':
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'grad'; L.new(at.outputs['Fac'], ramp.inputs[0])
        els[0].position, els[1].position = 0.0, 1.0
    else:
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sep.inputs[0])
        rng = N.new('ShaderNodeMapRange'); rng.inputs[1].default_value = -1; rng.inputs[2].default_value = 1
        L.new(sep.outputs['Z'], rng.inputs[0]); L.new(rng.outputs[0], ramp.inputs[0])
        els[0].position, els[1].position = 0.25, 0.75
    if mid:
        e = els.new(0.5 if grad == 'attr' else 0.5); e.color = hexcol(mid)
    col = ramp.outputs[0]
    def mix(a, b, fac, blend):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = blend
        if isinstance(fac, (int, float)):
            mx.inputs['Factor'].default_value = fac
        else:
            L.new(fac, mx.inputs['Factor'])
        L.new(a, mx.inputs[6])
        if isinstance(b, tuple):
            mx.inputs[7].default_value = b
        else:
            L.new(b, mx.inputs[7])
        return mx.outputs[2]
    if lines:
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 6
        wv.inputs['Detail'].default_value = 3
        tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], wv.inputs['Vector'])
        r2 = N.new('ShaderNodeMapRange'); r2.inputs[1].default_value = 0.0; r2.inputs[2].default_value = 1.0
        r2.inputs[3].default_value = 1.0; r2.inputs[4].default_value = 1.0 - lines
        L.new(wv.outputs['Fac'], r2.inputs[0])
        col = mix(col, r2.outputs[0], 1.0, 'MULTIPLY')
    aon = N.new('ShaderNodeAmbientOcclusion'); aon.samples = 16; aon.inputs['Distance'].default_value = 0.6
    col = mix(col, aon.outputs['Color'], ao, 'MULTIPLY')
    if edge:
        er = N.new('ShaderNodeMapRange'); er.inputs[1].default_value = 0.52; er.inputs[2].default_value = 0.62
        L.new(geo.outputs['Pointiness'], er.inputs[0])
        sc = N.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = edge
        L.new(er.outputs[0], sc.inputs[0])
        hi = [c + (1 - c) * 0.5 for c in hexcol(top)[:3]] + [1]  # highlight = lighter version of the colour
        col = mix(col, tuple(hi), sc.outputs[0], 'SCREEN')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6
    col = mix(col, nz.outputs['Color'], noise, 'OVERLAY')
    em = N.new('ShaderNodeEmission'); L.new(col, em.inputs['Color'])
    L.new(em.outputs[0], out.inputs['Surface'])
    m['rbx_rough'] = rough; m['rbx_metal'] = metal; m['rbx_emit'] = emit
    return m

def assign(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    return obj

# ---------------------------------------------------------------- shapes
def blob(name, loc, scale, mat, rot=(0, 0, 0), subdiv=2, segs=24):
    """Smooth ellipsoid (body, shell, head, eye...). scale = radii in studs."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale; o.rotation_euler = [math.radians(a) for a in rot]
    bpy.ops.object.shade_smooth()
    if subdiv:
        o.modifiers.new('sub', 'SUBSURF').levels = subdiv
    return assign(o, mat)

def prim(kind, name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0, **kw):
    """Hard-surface primitive: kind in cube|cylinder|cone|torus. bevel>0 gives chunky stylized edges."""
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(location=loc, **kw)
    o = bpy.context.object; o.name = name; o.scale = scale; o.rotation_euler = [math.radians(a) for a in rot]
    if bevel:
        bpy.ops.object.transform_apply(scale=True)
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2
    return assign(o, mat)

def limb(name, points, radii, mat, subdiv=2, smooth=True):
    """Organic tube through points with per-point radius (legs, arms, tails, necks, eye stalks).
    Built with a Skin modifier -> smooth, joint-friendly topology."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(p) for p in points], [(i, i + 1) for i in range(len(points) - 1)], [])
    o = _link(bpy.data.objects.new(name, me))
    sk = o.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = smooth
    for v, r in zip(me.skin_vertices[0].data, radii):
        v.radius = (r, r) if not isinstance(r, (tuple, list)) else r
    me.skin_vertices[0].data[0].use_root = True
    if subdiv:
        o.modifiers.new('sub', 'SUBSURF').levels = subdiv
    return assign(o, mat)

def mirror_x(obj):
    """Duplicate obj mirrored across X (left/right symmetric parts)."""
    c = obj.copy(); c.data = obj.data.copy(); _link(c)
    c.location.x = -obj.location.x
    c.scale.x = -obj.scale.x if obj.scale.x != 0 else obj.scale.x
    c.rotation_euler.y = -obj.rotation_euler.y; c.rotation_euler.z = -obj.rotation_euler.z
    c.name = obj.name.replace('_R', '_L') if '_R' in obj.name else obj.name + '_L'
    _select_only([c]); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # negative scale flips normals; fix after apply
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    return c

def spikes(target, count, length, radius, mat, seed=1, where=None, tilt=0.0, name='spikes'):
    """Scatter cone spikes on target's evaluated surface, aligned to normals.
    where(co, normal) -> bool filters placement (e.g. lambda c, n: n.z > 0.3 for top only)."""
    rnd = random.Random(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg); me = ev.to_mesh()
    mw = target.matrix_world; nm = mw.to_3x3().inverted().transposed()
    faces = [(mw @ p.center, (nm @ p.normal).normalized(), p.area) for p in me.polygons]
    ev.to_mesh_clear()
    if where:
        faces = [f for f in faces if where(f[0], f[1])]
    if not faces:
        return None
    weights = [f[2] for f in faces]
    bm = bmesh.new()
    for _ in range(count):
        co, n, _a = rnd.choices(faces, weights)[0]
        if tilt:
            n = (n + Vector((rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt)))).normalized()
        L = length * rnd.uniform(0.7, 1.3); R = radius * rnd.uniform(0.8, 1.2)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=R, radius2=0.0, depth=L)
        rot = n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(co + n * (L * 0.4)) @ rot, verts=res['verts'])
    me2 = bpy.data.meshes.new(name); bm.to_mesh(me2); bm.free()
    o = _link(bpy.data.objects.new(name, me2))
    for p in o.data.polygons:
        p.use_smooth = False
    return assign(o, mat)

# ---------------------------------------------------------------- finalize
def tri_count(obj):
    dg = bpy.context.evaluated_depsgraph_get(); ev = obj.evaluated_get(dg); me = ev.to_mesh()
    n = sum(len(p.vertices) - 2 for p in me.polygons); ev.to_mesh_clear(); return n

def finalize(objs, name, max_tris=12000, remesh=None):
    """Apply modifiers, join into one mesh, optionally voxel-remesh (fuse organic parts),
    decimate under max_tris (Roblox MeshPart hard limit is 20k tris; aim lower), triangulate, UV unwrap."""
    objs = [o for o in objs if o]
    _select_only(objs)
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    _select_only(objs); bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.data.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if remesh:
        r = o.modifiers.new('re', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = remesh
        bpy.ops.object.modifier_apply(modifier='re')
    t = tri_count(o)
    if t > max_tris:
        d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = max_tris / t * 0.97
        bpy.ops.object.modifier_apply(modifier='dec')
    tr = o.modifiers.new('tri', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='tri')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    print(f'[rbx] {name}: {tri_count(o)} tris, size(studs) = {tuple(round(v, 2) for v in o.dimensions)}')
    return o

def bake_painted(obj, out_png, size=1024, samples=24):
    """Bake the painted() emission colour into one albedo PNG (Roblox ColorMap / TextureID),
    then swap materials for a Principled one using it (what Roblox will render)."""
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    img = bpy.data.images.new(os.path.basename(out_png), size, size, alpha=False)
    for m in obj.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img
        m.node_tree.nodes.active = n
    _select_only([obj])
    bpy.ops.object.bake(type='EMIT', margin=8)
    img.filepath_raw = out_png; img.file_format = 'PNG'; img.save()
    rough = sum(m.get('rbx_rough', .7) for m in obj.data.materials) / max(1, len(obj.data.materials))
    final = bpy.data.materials.new(obj.name + '_final'); final.use_nodes = True
    bsdf = final.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = rough
    tex = final.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = img
    final.node_tree.links.new(tex.outputs[0], bsdf.inputs['Base Color'])
    obj.data.materials.clear(); obj.data.materials.append(final)
    print(f'[rbx] baked {out_png}')
    return out_png

def export_fbx(objs, path, anim=False):
    """FBX for Studio's 3D Importer (Avatar/Model). 1 BU = 1 stud; check size in the importer preview."""
    _select_only(objs if isinstance(objs, list) else [objs])
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH', 'ARMATURE'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', add_leaf_bones=False, mesh_smooth_type='FACE',
                             use_armature_deform_only=True, bake_anim=anim, bake_anim_use_all_actions=False,
                             bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0, path_mode='COPY',
                             embed_textures=False)
    print(f'[rbx] exported {path}')

# ---------------------------------------------------------------- rig + animation
def rig(obj, bones, name='Rig'):
    """bones: list of (bone_name, head(x,y,z), tail(x,y,z), parent_name|None). First bone = root.
    Skins obj with automatic weights. Returns the armature."""
    arm = bpy.data.armatures.new(name); ao = _link(bpy.data.objects.new(name, arm))
    _select_only([ao]); bpy.ops.object.mode_set(mode='EDIT')
    for bn, h, t, p in bones:
        b = arm.edit_bones.new(bn); b.head = h; b.tail = t
        if p:
            b.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); ao.select_set(True)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    return ao

def key_pose(arm, frame, pose):
    """pose: {bone: (rx, ry, rz) degrees} (+ optional 'loc': {bone: (x,y,z)}). Inserts keys at frame."""
    for bn, r in pose.items():
        if bn == 'loc':
            continue
        pb = arm.pose.bones[bn]; pb.rotation_mode = 'XYZ'
        pb.rotation_euler = [math.radians(a) for a in r]; pb.keyframe_insert('rotation_euler', frame=frame)
    for bn, l in pose.get('loc', {}).items():
        pb = arm.pose.bones[bn]; pb.location = l; pb.keyframe_insert('location', frame=frame)

# ---------------------------------------------------------------- preview
def preview(out_prefix, target=None, views=((35, 18), (-35, 18)), res=(800, 600), bg='#2b2b2b'):
    """Eevee renders on a flat dark-grey background (like reference sheets). Look at them
    with the Read tool to self-review the asset before exporting. Returns list of PNG paths."""
    s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y = res; s.render.film_transparent = False
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = hexcol(bg)
    s.eevee.use_gtao = True; s.eevee.use_soft_shadows = True; s.eevee.use_bloom = True; s.eevee.bloom_threshold = 1.5; s.eevee.bloom_intensity = 0.08
    s.view_settings.view_transform = 'Standard'
    objs = [target] if target else [o for o in s.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
    sun = bpy.data.objects.get('rbx_sun')
    if not sun:
        sun = _link(bpy.data.objects.new('rbx_sun', bpy.data.lights.new('rbx_sun', 'SUN')))
        sun.data.energy = 2.6; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    cam = bpy.data.objects.get('rbx_cam') or _link(bpy.data.objects.new('rbx_cam', bpy.data.cameras.new('rbx_cam')))
    cam.data.lens = 50; s.camera = cam
    paths = []
    for i, (az, el) in enumerate(views):
        a, e = math.radians(az), math.radians(el)
        d = rad / math.tan(math.radians(18)) * 1.15
        cam.location = ctr + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = f'{out_prefix}_{i}.png'
        bpy.ops.render.render(write_still=True); paths.append(s.render.filepath)
    print('[rbx] preview', paths)
    return paths

def out_dir():
    """Output dir passed after '--' on the blender command line (default ./out)."""
    import sys
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    d = os.path.abspath(a[0] if a else 'out'); os.makedirs(d, exist_ok=True); return d
