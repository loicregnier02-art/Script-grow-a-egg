# Small cel-shading kit for modelled R6 add-ons (taken from ant/build_ant.py): lighting baked into the texture.
# Every piece gets a UV on one row of a ramp atlas, chosen from its rest normal against a key light (+ a little back
# rim), so it reads like the anime cel style of the projected outfit. Unlit emission for the preview, base colour for
# export. Shapes: superellipse shells, thick wedges. All pieces are frozen, then rigged to one R6 bone.
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector as V

KEY = V((-.45, -.72, .55)).normalized(); RIM = V((.55, .6, .35)).normalized()
_S = {}

def hexrgb(h): h = h.lstrip("#"); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]

def tex_mat(name, image, uv="SheetUV", closest=False, clip=False):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree: mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = uv
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = image; tex.extension = 'EXTEND'
    if closest: tex.interpolation = 'Closest'
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(tex.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    if clip:                                                     # alpha clip at 0.5 (decals)
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(gt.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat

def init(arm, ramps, ramp_path, prefix):
    """ramps: {kind: [(start 0..1, hex), ...]} left = shadow .. right = light."""
    row = {k: i for i, k in enumerate(ramps)}; RW, RH, NR = 256, 8, len(ramps)
    px = np.zeros((NR * RH, RW, 4), np.float32)
    for k, steps in ramps.items():
        r = row[k]
        for x in range(RW):
            u = x / (RW - 1); c = steps[0][1]
            for s, h in steps:
                if u >= s: c = h
            px[r * RH:(r + 1) * RH, x, :3] = np.array(hexrgb(c)) / 255; px[r * RH:(r + 1) * RH, x, 3] = 1
    img = bpy.data.images.new(prefix + "_ramp", RW, NR * RH, alpha=True); img.pixels = px[::-1].ravel().tolist()
    img.filepath_raw = ramp_path; img.file_format = 'PNG'; img.save(); img.pack()
    _S.update(arm=arm, row=row, nr=NR, mat=tex_mat(prefix + "_Ramp", img, closest=True))
    return _S["mat"]

def attach(ob, group):
    arm = _S["arm"]
    ob.parent = arm; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.vertex_groups.new(name=group).add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Armature", 'ARMATURE').object = arm; ob.visible_shadow = False
    return ob

def freeze(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world); old = ob.data; ob.data = me; ob.matrix_world = Matrix.Identity(4)
    for m in list(ob.modifiers): ob.modifiers.remove(m)
    if old.users == 0: bpy.data.meshes.remove(old)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    bpy.context.scene.collection.objects.link(ob); return me

def finish(ob, group, kind, extra_light=0.0, smooth=None):
    """Apply modifiers, give every vertex (smooth) or face a ramp UV from its normal, parent to the bone."""
    if smooth is None: smooth = any(m.type == 'SUBSURF' for m in ob.modifiers)
    me = freeze(ob)
    for uvl in list(me.uv_layers): me.uv_layers.remove(uvl)
    uvl = me.uv_layers.new(name="SheetUV"); v = 1 - (_S["row"][kind] + .5) / _S["nr"]
    def shade(n):
        s = .5 + .5 * n.dot(KEY); s = s ** 1.35 + .3 * max(0, n.dot(RIM)) ** 3 + extra_light
        return min(max(s, .0), .995)
    vsh = [shade(vt.normal) for vt in me.vertices] if smooth else None
    for p in me.polygons:
        fs = shade(p.normal)
        for li in p.loop_indices: uvl.data[li].uv = (vsh[me.loops[li].vertex_index] if smooth else fs, v)
        p.use_smooth = smooth
    me.materials.clear(); me.materials.append(_S["mat"])
    return attach(ob, group)

def shell(name, secs, sides=24, power=2.6, close_top=True, close_bot=True, subdiv=1):
    """Shell from horizontal superellipse sections (z, half-width, front depth, back depth[, y shift[, x shift]])."""
    bm = bmesh.new(); rings = []
    for sec in secs:
        z, a, bf, bb = sec[:4]; yc = sec[4] if len(sec) > 4 else 0.0; xc = sec[5] if len(sec) > 5 else 0.0
        if a < 1e-4:
            rings.append([bm.verts.new((xc, yc, z))]); continue
        ring = []
        for k in range(sides):
            t = 2 * math.pi * k / sides; c, s = math.cos(t), math.sin(t)
            x = xc + a * math.copysign(abs(c) ** (2 / power), c); yy = math.copysign(abs(s) ** (2 / power), s)
            ring.append(bm.verts.new((x, yc + (yy * bb if yy > 0 else yy * bf), z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(sides):
            k1 = (k + 1) % sides
            if len(A) == 1: bm.faces.new((A[0], B[k], B[k1]))
            elif len(B) == 1: bm.faces.new((A[k], A[k1], B[0]))
            else: bm.faces.new((A[k], A[k1], B[k1], B[k]))
    if close_bot and len(rings[0]) > 2: bm.faces.new(rings[0])
    if close_top and len(rings[-1]) > 2: bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if subdiv: ob.modifiers.new("sub", 'SUBSURF').levels = subdiv
    return ob

def wedge(name, pts, thick, bevel=True):
    P = [V(p) for p in pts]; n = (P[1] - P[0]).cross(P[2] - P[0]).normalized() * thick / 2
    vs = [tuple(p - n) for p in P] + [tuple(p + n) for p in P]; k = len(P)
    fs = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if bevel:
        b = ob.modifiers.new("bev", 'BEVEL'); b.width = min(.02, thick * .3); b.segments = 1
    return ob

def disc(name, centre, normal, rx, rz, thick=.02, sides=16):
    """flat oval plate facing `normal` (eye sockets, nostrils, buckle)."""
    n = V(normal).normalized(); up = V((0, 0, 1)) if abs(n.z) < .9 else V((0, 1, 0))
    a = up.cross(n).normalized(); b = n.cross(a).normalized(); c = V(centre)
    pts = [c + a * (rx * math.cos(2 * math.pi * i / sides)) + b * (rz * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    vs = [tuple(p) for p in pts] + [tuple(p - n * thick) for p in pts]
    fs = [tuple(range(sides)), tuple(range(2 * sides - 1, sides - 1, -1))] + [(i, sides + i, sides + (i + 1) % sides, (i + 1) % sides) for i in range(sides)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
