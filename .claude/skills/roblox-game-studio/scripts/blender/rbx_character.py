"""rbx_character — R6 characters with RELIEF (3D armour, clothes, hair/mane, cape) for Roblox.

Layout = real R6 rest pose, ground at z=0, 1 unit = 1 stud, character faces -Y (Blender front view),
character's RIGHT side is -X (Blender .R convention).  Body parts are named exactly like R6 parts
("Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"); every extra piece is named
"<Part>__<piece>" (e.g. "Left Arm__pauldron", "Head__plume", "Head__eyes_glow").
In Roblox, luau/R6Rig.luau welds each piece to its part and builds the Motor6Ds -> every R6
animation (rbx_anim.py) plays on it.  Pieces whose name ends with "_glow" become Neon.

    ch = Character('Knight')
    ch.body(torso=shirt_mat, arms=skin_mat, legs=pants_mat, head=skin_mat)   # rounded R6 blocks
    ch.add('Torso', 'chest', plate('chest', at('Torso', (0, -.55, .25)), (1.7, .25, 1.1), red, trim=gold))
    ch.add('Head', 'plume', mane(...))      # or hair(...), beard(...), eyepatch(...)
    ch.build(OUT, atlas=1024)   # join -> UV -> bake ONE atlas -> split -> FBX + PNG + previews
Coordinates given to helpers are RELATIVE TO THE PART CENTRE (x left+, y back+, z up).
"""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix
from rbx_blender import (painted, assign, blob, prim, limb, spikes, _link, _select_only, hexcol, tri_count,
                         export_fbx, preview)

R6 = {  # part: (centre, size) in Blender coords (x = character's LEFT, y = back, z = up)
    'Torso': ((0, 0, 3), (2, 1, 2)), 'Head': ((0, 0, 4.5), (1.25, 1.25, 1.25)),
    'Left Arm': ((1.5, 0, 3), (1, 1, 2)), 'Right Arm': ((-1.5, 0, 3), (1, 1, 2)),
    'Left Leg': ((0.5, 0, 1), (1, 1, 2)), 'Right Leg': ((-0.5, 0, 1), (1, 1, 2))}

def at(part, rel=(0, 0, 0)):
    return Vector(R6[part][0]) + Vector(rel)

# ------------------------------------------------------------------ pieces
def rbox(name, loc, size, mat, bevel=0.12, segs=3, rot=(0, 0, 0)):
    """Rounded box (the soft blocky Roblox look). size = full extents."""
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.scale = [v / 2 for v in size]
    o.rotation_euler = [math.radians(a) for a in rot]
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = min(bevel, min(size) * 0.45); b.segments = segs
        b.limit_method = 'NONE'
    bpy.ops.object.shade_smooth()
    return assign(o, mat)

def plate(name, loc, size, mat, trim=None, trim_w=0.07, bevel=0.06, rot=(0, 0, 0), inset=0.0, inner=None):
    """Armour/cloth plate with optional gold trim rim (a slightly bigger plate behind) and an optional
    recessed inner panel (inset studs, inner material)."""
    objs = [rbox(name, loc, size, mat, bevel, 2, rot)]
    out = 1 if loc[1] > 0.2 else -1  # +1 = plate on the back (y+), -1 = on the front
    if trim:
        tsize = (size[0] + trim_w * 2, size[1] * 0.6, size[2] + trim_w * 2)
        r = Matrix.Rotation(math.radians(rot[2]), 3, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 3, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 3, 'X')
        objs.append(rbox(name + '_trim', Vector(loc) + r @ Vector((0, -out * size[1] * 0.25, 0)), tsize, trim, bevel, 2, rot))  # trim sits toward the body
    if inset and inner:
        isz = (size[0] - inset * 2, size[1] * 0.5, size[2] - inset * 2)
        r = Matrix.Rotation(math.radians(rot[2]), 3, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 3, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 3, 'X')
        objs.append(rbox(name + '_in', Vector(loc) + r @ Vector((0, out * size[1] * 0.35, 0)), isz, inner, bevel * .7, 2, rot))
    return objs

def rivets(name, points, mat, r=0.06):
    return [blob(f'{name}{i}', p, (r, r, r), mat, subdiv=1, segs=8) for i, p in enumerate(points)]

def shell(name, part, mat, pad=0.08, z0=-1.0, z1=1.0, bevel=0.14, trim=None):
    """Sleeve/greave/vambrace around a limb between relative heights z0..z1 (part spans -1..1 for limbs)."""
    c, s = R6[part]
    h = (z1 - z0) * s[2] / 2; zc = (z0 + z1) / 2 * s[2] / 2
    objs = [rbox(name, at(part, (0, 0, zc)), (s[0] + pad * 2, s[1] + pad * 2, h), mat, bevel)]
    if trim:
        objs.append(rbox(name + '_rim', at(part, (0, 0, zc + h / 2)), (s[0] + pad * 2 + .06, s[1] + pad * 2 + .06, .1), trim, .04))
    return objs

def pauldron(side, mat, trim=None, layers=3, size=1.0, spikes_mat=None):
    """Layered shoulder plates (stacked half-shells). side = 'Left' | 'Right'."""
    sx = 1 if side == 'Left' else -1; out = []
    base = at(f'{side} Arm', (0.05 * sx, 0, 0.95))
    for i in range(layers):
        k = size * (1 - i * 0.14)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=base + Vector((0.05 * sx * i, 0, -0.28 * i)))
        o = bpy.context.object; o.name = f'pauldron{side}{i}'
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05], context='VERTS'); bm.to_mesh(o.data); bm.free()
        o.scale = (0.82 * k, 0.78 * k, 0.55 * k); o.rotation_euler = (0, math.radians(-18 * sx), 0)
        so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.08
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.03; bv.segments = 2
        bpy.ops.object.shade_smooth()
        assign(o, trim if (trim and i == layers - 1) else mat); out.append(o)
    if spikes_mat:
        out.append(spikes(out[0], 3, .45, .1, spikes_mat, seed=7, where=lambda c, n: n.z > .6))
    return out

def belt(name, mat, buckle=None, z=-0.85, pouches=0, pouch_mat=None, h=0.28, pad=0.0):
    """pad: extra size when worn over a coat/armour (e.g. .1)."""
    c = at('Torso', (0, 0, z)); out = [rbox(name, c, (2.14 + pad, 1.14 + pad, h), mat, .05)]
    if buckle:
        out.append(rbox(name + '_buckle', c + Vector((0, -.6 - pad / 2, 0)), (.42, .1, h + .1), buckle, .04))
    for i in range(pouches):
        x = -0.75 + i * (1.5 / max(1, pouches - 1))
        out.append(rbox(f'{name}_pouch{i}', c + Vector((x, -.62, -.08)), (.32, .2, .36), pouch_mat or mat, .06))
    return out

def strap(name, p0, p1, mat, w=0.18, t=0.06):
    """Flat strap/suspender/baldric between two absolute points (lies on the body surface)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    o = rbox(name, (p0 + p1) / 2, (w, t, d.length), mat, .02)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return o

def cape(name, mat, width=2.1, length=3.0, folds=5, tatter=0.25, flare=0.5, seed=3):
    """Cloth cape hanging from the back of the shoulders, vertical folds, flared and tattered hem."""
    rnd = random.Random(seed); nx, nz = 18, 16
    bm = bmesh.new(); grid = []
    top = at('Torso', (0, 0.56, 0.95))
    for j in range(nz + 1):
        v = j / nz; row = []
        for i in range(nx + 1):
            u = i / nx - 0.5
            x = u * width * (1 + flare * v)
            y = 0.18 * math.sin(u * math.pi * folds) * (0.3 + v) + 0.35 * v * v
            z = -v * length
            if j == nz:
                z += rnd.uniform(0, tatter) * (1 if i % 2 else 0.4)
            row.append(bm.verts.new(top + Vector((x, y, z))))
        grid.append(row)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.05
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    for p in o.data.polygons:
        p.use_smooth = True
    return assign(o, mat)

def strand(name, points, widths, mat, thickness=0.35, up=(0, 0, 1), segs=6, center=None, smooth=0):
    """One hair/fur/plume LOCK: a flat tapered ribbon with thickness swept along points.
    widths per point (studs). Stores attribute 'grad' (0 root -> 1 tip) for painted(grad='attr').
    center: if given, each ribbon lies flat on the sphere around it (locks hug the head/back)
    instead of using the fixed `up` vector."""
    pts = [Vector(p) for p in points]; bm = bmesh.new(); rings = []; n = len(pts)
    lay = bm.verts.layers.float.new('grad')  # create layers BEFORE verts (adding one invalidates BMVerts)
    upv = Vector(up).normalized()
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if center is not None:
            upv = (p - Vector(center)).normalized()
        nrm = (upv - upv.dot(t) * t); nrm = nrm.normalized() if nrm.length > 1e-4 else t.orthogonal().normalized()
        b = t.cross(nrm); w = widths[i]
        ring = [bm.verts.new(p + b * math.cos(a) * w / 2 + nrm * math.sin(a) * w * thickness / 2)
                for a in (2 * math.pi * k / segs for k in range(segs))]
        rings.append(ring)
    for i in range(n - 1):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    for i, ring in enumerate(rings):
        for v in ring:
            v[lay] = i / (n - 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    # bmesh float layer -> mesh attribute named 'grad' (point domain) for the shader
    o = _link(bpy.data.objects.new(name, me))
    if smooth:
        o.modifiers.new('sub', 'SUBSURF').levels = smooth
    for p in o.data.polygons:
        p.use_smooth = True
    return assign(o, mat)

def mane(name, root, direction, mat, count=40, length=(2.2, 3.2), width=(0.45, 0.7), spread=(0.4, 0.2),
         gravity=1.4, curl=0.2, seed=5, steps=10, up=(0, 0, 1), center=None, base=True):
    """Plume / mane / long hair: many overlapping locks flowing from a root patch.
    root: absolute point; direction: initial flow (e.g. (0, 1, 0.4) = back and up);
    spread: (sideways, vertical) size of the root patch; gravity bends locks down; curl lifts tips;
    center: head/body centre so locks lie flat around it (recommended). ~100 tris per lock."""
    rnd = random.Random(seed); d0 = Vector(direction).normalized(); side = d0.cross(Vector((0, 0, 1)))
    # rules for a lush mane (not 'threads'): WIDE locks (0.4-0.8 studs) that overlap a lot, 30-60 of
    # them, a root volume so no gap shows, gravity so it falls over the back, darker root -> bright tip.
    side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    locks = []
    for k in range(count):
        o = Vector(root) + side * rnd.uniform(-spread[0], spread[0]) + Vector((0, 0, rnd.uniform(-spread[1], spread[1])))
        L = rnd.uniform(*length); w0 = rnd.uniform(*width)
        d = (d0 + Vector((rnd.uniform(-.25, .25), rnd.uniform(-.1, .1), rnd.uniform(-.15, .25)))).normalized()
        pts, ws, p = [], [], o.copy()
        for i in range(steps):
            t = i / (steps - 1); pts.append(p.copy())
            ws.append(w0 * (0.75 + 0.25 * math.sin(math.pi * min(1, t * 2) / 2)) * (1 - 0.8 * t ** 2.5))  # stays full, soft tip
            d = (d + Vector((0, 0, -gravity * 0.4 * t)) + Vector((0, 0, curl * 0.5 * t * t))).normalized()
            p = p + d * (L / steps)
        locks.append(strand(f'{name}{k}', pts, ws, mat, up=up, center=center))
    if base:  # root volume hides the lock roots
        locks.append(blob(name + '_root', Vector(root) + d0 * 0.15, (spread[0] + .2, .35, spread[1] + .2), mat, subdiv=1, segs=12))
    return locks

def helmet(name, mat, trim=None, visor=None, crest=True):
    """Knight great-helm: dome, V-shaped face plate with nose ridge, cheek guards, visor slit band.
    Add the glowing eyes as a separate 'Head__eyes_glow' piece (see example_knight.py)."""
    c = at('Head'); out = [rbox(name, c + Vector((0, .04, -.05)), (1.4, 1.42, 1.3), mat, .28, 4)]
    out.append(blob(name + '_dome', c + Vector((0, .04, .45)), (.72, .73, .5), mat, subdiv=1, segs=20))
    for sx in (1, -1):  # V face plates + cheek guards
        out.append(rbox(f'{name}_face{sx}', c + Vector((.3 * sx, -.7, -.22)), (.62, .14, .78), mat, .07, 2, rot=(0, 0, -14 * sx)))
        out.append(rbox(f'{name}_cheek{sx}', c + Vector((.7 * sx, -.25, -.3)), (.12, .7, .72), mat, .05, 2))
    out.append(rbox(name + '_nose', c + Vector((0, -.8, -.15)), (.14, .12, .7), trim or mat, .04, 2))
    if visor:
        out.append(rbox(name + '_visor', c + Vector((0, -.73, .14)), (1.25, .08, .2), visor, .03, 1))
    if trim:
        out.append(rbox(name + '_band', c + Vector((0, .02, -.68)), (1.48, 1.5, .14), trim, .05))
        if crest:
            out.append(rbox(name + '_crest', c + Vector((0, 0, .9)), (.16, 1.3, .22), trim, .06))
    return out

def hair(name, mat, style='spiky', count=None, length=1.0, seed=7, part='Head'):
    """Anime hair = scalp cap + CHUNKY locks lying on the head sphere (never thin cones / 'threads').
    style: 'spiky' (shonen spikes up/back), 'swept' (combed back, flowing), 'messy' (short tufts all round),
    'long' (falls to the shoulders). Locks get grad root->tip: use painted(..., grad='attr')."""
    rnd = random.Random(seed); c = at(part); out = [blob(name + '_cap', c + Vector((0, .06, .2)), (.7, .72, .55), mat, subdiv=1, segs=18)]
    if style != 'spiky':  # cover the back of the skull down to the neck
        out.append(blob(name + '_back', c + Vector((0, .3, -.1)), (.68, .42, .55), mat, subdiv=1, segs=14))
    # (count, length, width, gravity, flow blend a, back, lift): locks are WIDE (0.5-0.8) and overlap
    cfg = {'spiky': (22, (.6, 1.0), (.5, .75), 0.0, 1.0, .25, .5), 'swept': (24, (.9, 1.3), (.55, .8), .8, .35, 1.0, .25),
           'messy': (30, (.35, .6), (.45, .65), .2, 1.0, 0, 0), 'long': (34, (1.8, 2.6), (.5, .7), 1.6, .3, .8, 0)}[style]
    n = count or cfg[0]
    for k in range(n):
        # root on the scalp (top/back/sides, never the face): azimuth around head, elevation 10..80 deg
        az = rnd.uniform(-math.pi, math.pi)
        if math.sin(az) < -0.55 and style != 'messy':   # front (-Y): handled by the fringe
            continue
        el = math.radians(rnd.uniform(15, 80))
        dirv = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        root = c + Vector((0, .05, .15)) + Vector((dirv.x * .55, dirv.y * .55, dirv.z * .45))
        L = rnd.uniform(*cfg[1]) * length; w0 = rnd.uniform(*cfg[2]); grav = cfg[3]
        d = (dirv * cfg[4] + Vector((0, cfg[5], cfg[6]))).normalized(); pts, ws, p = [], [], root.copy()
        tip = .7 if style == 'spiky' else .45
        for i in range(7):
            t = i / 6; pts.append(p.copy())
            ws.append(w0 * max(.12, (1 - t) ** tip))
            d = (d + Vector((0, 0, -grav * .35 * t))).normalized(); p = p + d * (L / 6)
        out.append(strand(f'{name}{k}', pts, ws, mat, thickness=.5, center=c))
    # fringe: 3-5 wide locks hanging over the forehead
    for k in range(rnd.randint(3, 5)):
        x = rnd.uniform(-.45, .45); root = c + Vector((x, -.55, .55))
        pts = [root, root + Vector((x * .2, -.18, -.2)), root + Vector((x * .35, -.22, -.45 * length))]
        out.append(strand(f'{name}_fringe{k}', pts, [.42, .3, .04], mat, thickness=.45, center=c))
    return out

def beard(name, mat, length=0.8, count=16, seed=3, mustache=True):
    """Beard/goatee of wide locks hanging from the jaw (elder, pirate). length in studs below the chin."""
    c = at('Head'); out = mane(name, c + Vector((0, -.55, -.42)), (0, -.25, -1), mat, count=count,
                               length=(length * .7, length * 1.1), width=(.35, .5), spread=(.42, .1), gravity=.3,
                               curl=.0, seed=seed, steps=6, center=c + Vector((0, 0, .2)), base=False)
    out.append(blob(name + '_jaw', c + Vector((0, -.5, -.42)), (.62, .22, .22), mat, subdiv=1, segs=12))
    if mustache:
        for sx in (1, -1):
            out.append(strand(f'{name}_stache{sx}', [c + Vector((0, -.66, -.2)), c + Vector((.25 * sx, -.68, -.25)),
                                                       c + Vector((.45 * sx, -.62, -.42))], [.2, .18, .04], mat, thickness=.6))
    return out

def eyepatch(mat, side='Right'):
    """Pirate eyepatch on the character's Right (-X) or Left (+X) eye + strap round the head."""
    c = at('Head'); sx = -1 if side == 'Right' else 1
    patch = blob('eyepatch', c + Vector((.27 * sx, -.66, .08)), (.2, .06, .17), mat, subdiv=1, segs=10)
    band = rbox('eyepatch_band', c + Vector((0, 0, .14)), (1.32, 1.32, .07), mat, .04, 1, rot=(0, -12 * sx, 0))
    return [patch, band]

def coat(name, mat, trim=None, length=1.2, open_front=True, collar=True):
    """Long coat / jacket with RELIEF: shell over the torso + skirt panels below the belt + lapels/collar."""
    t = at('Torso'); out = [rbox(name, t, (2.16, 1.16, 2.06), mat, .14, 3)]
    for sx in (1, -1):  # coat tails (front split if open_front) and back panel
        out.append(rbox(f'{name}_tail{sx}', t + Vector((.55 * sx, -.02, -1 - length / 2)), (1.0, 1.18, length), mat, .08, 2, rot=(0, 4 * sx, 0)))
        if open_front:
            out.append(rbox(f'{name}_lapel{sx}', t + Vector((.38 * sx, -.6, .45)), (.34, .08, 1.0), trim or mat, .04, 2, rot=(0, -18 * sx, 0)))
    if collar:
        out.append(rbox(name + '_collar', t + Vector((0, .1, 1.08)), (1.5, 1.0, .3), trim or mat, .1, 2))
    if open_front:  # shirt opening shows underneath
        out.append(rbox(name + '_open', t + Vector((0, -.585, .2)), (.5, .02, 1.5), mat, .01, 1))
    return out

def sleeve(name, part, mat, cuff=None, z0=-.3, z1=1.0, pad=.09):
    """Puffy sleeve with a cuff (relief clothing on arms)."""
    out = shell(name, part, mat, pad=pad, z0=z0, z1=z1, bevel=.16)
    if cuff:
        c, s = R6[part]; zc = z0 * s[2] / 2
        out.append(rbox(name + '_cuff', at(part, (0, 0, zc)), (s[0] + pad * 2 + .1, s[1] + pad * 2 + .1, .22), cuff, .06))
    return out

def boots(mat, sole=None, height=.9):
    """Chunky boots with soles + folded tops on both legs."""
    out = []
    for leg in ('Left Leg', 'Right Leg'):
        out += shell(f'{leg[:1]}boot', leg, mat, pad=.08, z0=-1.0, z1=-1 + height, bevel=.12)
        out.append(rbox(f'{leg[:1]}boot_top', at(leg, (0, 0, -1 + height)), (1.26, 1.26, .22), mat, .08))
        out.append(rbox(f'{leg[:1]}boot_toe', at(leg, (0, -.55, -.85)), (1.06, .4, .32), mat, .12))
        if sole:
            out.append(rbox(f'{leg[:1]}sole', at(leg, (0, -.12, -.98)), (1.14, 1.4, .1), sole, .03))
    return out

def _face_plane(png):
    """Preview-only plane with the face decal on the head front (not exported)."""
    bpy.ops.mesh.primitive_plane_add(size=1.25, location=at('Head', (0, -.64, 0)), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = 'face_preview'
    m = bpy.data.materials.new('face_preview'); m.use_nodes = True; m.blend_method = 'BLEND'
    nt = m.node_tree; nt.nodes.clear(); img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(png)
    em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(img.outputs['Color'], em.inputs['Color']); nt.links.new(img.outputs['Alpha'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    o.data.materials.append(m)

def _s2a(hi):
    """High -> low bake settings (rays from just outside the low surface, inward, onto the sculpted high mesh)."""
    return dict(use_selected_to_active=True, cage_extrusion=0.07, max_ray_distance=0.25) if hi else {}

def _bake_light(obj, albedo, size, samples, hi=None, key=(0.6, -0.5, 0.62), soft=0.25, ambient=0.5, bevel=0.07,
                shadow=(0.42, 0.38, 0.56), high=(1.10, 1.05, 0.97), crisp=0.6,
                sheen_amt=0.15, sheen_col=(0.75, 0.8, 1.0)):
    """Painterly volume: bake diffuse lighting of the WHOLE character (white clay, bevel-rounded normals, one soft
    key light + sky) and multiply it into the albedo with a cool shadow tint / warm highlight. Gives the cast
    shadows (scarf on jacket, hair on face, plate over plate), the soft rounding of every box edge and the
    top-lit -> bottom-dark falloff that hand-painted Roblox avatars have. Glow materials are left untouched."""
    import numpy as np
    s = bpy.context.scene
    w = s.world or bpy.data.worlds.new('bake_w'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; old_bg = tuple(bg.inputs[0].default_value); old_st = bg.inputs[1].default_value
    bg.inputs[0].default_value = (ambient, ambient, ambient * 1.08, 1); bg.inputs[1].default_value = 1.0
    sun = _link(bpy.data.objects.new('bake_sun', bpy.data.lights.new('bake_sun', 'SUN')))
    sun.data.energy = 3.0; sun.data.angle = soft
    sun.rotation_euler = Vector(key).normalized().to_track_quat('Z', 'Y').to_euler()  # light travels along -Z
    fill = _link(bpy.data.objects.new('bake_fill', bpy.data.lights.new('bake_fill', 'SUN')))  # back/top fill: backs keep form
    fill.data.energy = 1.1; fill.data.angle = 0.6
    fill.rotation_euler = Vector((-key[0], -key[1] * 1.2, 0.9)).normalized().to_track_quat('Z', 'Y').to_euler()
    clay = bpy.data.materials.new('bake_clay'); clay.use_nodes = True; nt = clay.node_tree; nt.nodes.clear()
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); bv = nt.nodes.new('ShaderNodeBevel'); bv.samples = 4
    bv.inputs['Radius'].default_value = bevel; nt.links.new(bv.outputs[0], dif.inputs['Normal'])
    o1 = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(dif.outputs[0], o1.inputs[0])
    glowm = bpy.data.materials.new('bake_glow'); glowm.use_nodes = True; g = glowm.node_tree; g.nodes.clear()
    em = g.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 50
    o2 = g.nodes.new('ShaderNodeOutputMaterial'); g.links.new(em.outputs[0], o2.inputs[0])
    limg = bpy.data.images.new('bake_light', size, size, alpha=False, float_buffer=True); limg.colorspace_settings.name = 'Non-Color'
    for m in (clay, glowm):
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = limg; m.node_tree.nodes.active = n
    objs = [obj] + ([hi] if hi else [])
    saved = [[sl.material for sl in o.material_slots] for o in objs]
    clays = {}
    def clay_for(mt):  # per-material bevel radius (thin pieces: hair locks, fur) else the global one
        r = mt.get('rbx_bevel') if mt else None
        if r is None:
            return clay
        if r not in clays:
            c2 = clay.copy(); c2.node_tree.nodes['Bevel'].inputs['Radius'].default_value = r; clays[r] = c2
            c2.node_tree.nodes.active = next(n for n in c2.node_tree.nodes if n.type == 'TEX_IMAGE')
        return clays[r]
    for o in objs:
        for sl in o.material_slots:
            sl.material = glowm if (sl.material and sl.material.get('rbx_emit', 0) > 0) else clay_for(sl.material)
    s.cycles.samples = samples
    _select_only(objs); bpy.ops.object.bake(type='COMBINED', pass_filter={'DIRECT', 'INDIRECT', 'DIFFUSE', 'EMIT'}, margin=16, **_s2a(hi))
    for o, sv in zip(objs, saved):
        for sl, m in zip(o.material_slots, sv):
            sl.material = m
    for c2 in clays.values():
        bpy.data.materials.remove(c2)
    bpy.data.objects.remove(sun); bpy.data.objects.remove(fill); bg.inputs[0].default_value = old_bg; bg.inputs[1].default_value = old_st
    n = size * size
    A = np.empty(n * 4, np.float32); albedo.pixels.foreach_get(A); A = A.reshape(-1, 4)
    Lr = np.empty(n * 4, np.float32); limg.pixels.foreach_get(Lr); Lr = Lr.reshape(-1, 4)[:, :3].mean(1)
    glow = Lr > 8; valid = (Lr > 1e-4) & ~glow
    t = np.clip(Lr / (np.percentile(Lr[valid], 97) + 1e-6), 0, 1.25) if valid.any() else np.ones(n)
    sm = np.clip((t - 0.18) / 0.6, 0, 1); sm = sm * sm * (3 - 2 * sm)
    t = (1 - crisp) * np.clip(t, 0, 1) + crisp * sm + np.clip(t - 1, 0, .25)    # firmer shadow terminator
    S, H = np.array(shadow, np.float32), np.array(high, np.float32)
    k = np.clip(t / 0.62, 0, 1)[:, None]; k2 = np.clip((t - 0.62) / 0.5, 0, 1)[:, None]
    f = S + (1 - S) * k; f = f + (H - 1) * k2
    # additive sheen on lit ridges: dark fabrics (black coats) still show their folds, like anime painting
    hue = A[:, :3] / (A[:, :3].max(1, keepdims=True) + 1e-4)             # sheen takes the fabric's own hue
    tint = 0.35 * np.array(sheen_col, np.float32) + 0.65 * hue
    sheen = (np.clip((t - 0.62) / 0.38, 0, 1) ** 1.5 * sheen_amt)[:, None] * tint
    rgb = np.where(glow[:, None], A[:, :3], np.clip(A[:, :3] * f + sheen * (1 - A[:, :3]) * (0.4 + 0.6 * (1 - A[:, :3].max(1, keepdims=True))), 0, 1))
    A[:, :3] = rgb; albedo.pixels.foreach_set(A.ravel())
    bpy.data.images.remove(limg); print('[rbx] light baked into atlas')

# ------------------------------------------------------------------ assembly / export
class Character:
    def __init__(self, name, light=True):
        """light: True / dict(key=(x,y,z), soft=.25, ambient=.32, bevel=.07, shadow=(r,g,b), high=(r,g,b), crisp=.5)
        -> bake REAL lighting into the atlas (soft key light + cast shadows between pieces + rounded edges + AO).
        This is what makes clothes/armour read as 3D volumes in Roblox (hand-painted look of the references)."""
        self.name = name; self.pieces = []  # (part, piece_name, [objs])
        self.light = (light if isinstance(light, dict) else {}) if light else None

    def body(self, torso, arms=None, legs=None, head=None, bevel=0.14):
        for part, (c, s) in R6.items():
            mat = {'Torso': torso, 'Head': head or torso}.get(part) or (arms if 'Arm' in part else legs) or torso
            o = rbox(part, c, s, mat, bevel if part != 'Head' else 0.32, 4)
            self.pieces.append((part, None, [o]))

    def add(self, part, piece, objs):
        objs = [o for o in (objs if isinstance(objs, list) else [objs]) if o]
        flat = []
        for o in objs:
            flat.extend(o if isinstance(o, list) else [o])
        self.pieces.append((part, piece, flat)); return flat

    GROUPS = {'Head': ('Head',), 'Torso': ('Torso',), 'Arms': ('Left Arm', 'Right Arm'), 'Legs': ('Left Leg', 'Right Leg')}
    HAIR = ('hair', 'beard', 'mane', 'brows', 'fur', 'ponytail')  # pieces with their OWN 1024 texture ("Hair")

    def build(self, out_dir, atlas=1024, samples=24, max_tris=18000, views=((25, 8), (155, 8), (90, 5)), face=None,
              split=True):
        """Apply, tag, (decimate sculpted pieces), unwrap, bake, split back into named MeshParts, export FBX + previews.
        split=True : one 1024 atlas PER GROUP (Head, Torso, Arms, Legs) = 4x the texel density of a single atlas
                     (each MeshPart has its own TextureID in Roblox; R6Rig.build(model, {textures = {...}})).
                     Pieces named hair*/beard*/mane*/brows*/fur*/ponytail* get a 5th texture "Hair" (strands need
                     the texels: hair painted at half density looks like fur / burlap).
        Every group is baked from the FULL high-detail character, so shadows/folds cross groups correctly.
        face: PNG from tools/decals.py, shown on the head in the preview only (in Roblox it is a Decal, Face=Front)."""
        os.makedirs(out_dir, exist_ok=True); all_objs = []; names = []; highs = []; lods = 0
        for idx, (part, piece, objs) in enumerate(self.pieces):
            nm = part if piece is None else f'{part}__{piece}'
            names.append(nm)
            for o in objs:
                _select_only([o])
                for m in list(o.modifiers):
                    bpy.ops.object.modifier_apply(modifier=m.name)
                bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
                me = o.data
                a = me.attributes.get('piece') or me.attributes.new('piece', 'INT', 'FACE')
                for p in a.data:
                    p.value = idx
                if 'grad' not in me.attributes:
                    g = me.attributes.new('grad', 'FLOAT', 'POINT')
                o['rbx_part'] = part
                o['rbx_group'] = ('Hair' if split and piece and piece.lower().startswith(self.HAIR) else
                                  next((g for g, gp in self.GROUPS.items() if part in gp), 'Head') if split else 'atlas')
                if o['rbx_group'] != 'Hair':   # hair: baked on itself (thin forked tips break high->low rays)
                    hi = o.copy(); hi.data = o.data.copy(); _link(hi); highs.append(hi)   # bake source (full detail)
                if o.get('lod') and tri_count(o) > o['lod']:  # export copy: decimated, keeps the silhouette
                    dec = o.modifiers.new('dec', 'DECIMATE'); dec.ratio = max(0.02, o['lod'] / tri_count(o))
                    _select_only([o]); bpy.ops.object.modifier_apply(modifier='dec'); lods += 1
                all_objs.append(o)
        hi_obj = None
        if lods or split:
            _select_only(highs); bpy.ops.object.join(); hi_obj = bpy.context.object; hi_obj.name = self.name + '_HI'
        else:
            for h in highs:
                bpy.data.objects.remove(h, do_unlink=True)
        groups = (list(self.GROUPS) + ['Hair']) if split else ['atlas']
        parts = []; texs = {}
        by_group = {g: [o for o in all_objs if o['rbx_group'] == g] for g in groups}  # before joins kill refs
        for gname, objs in by_group.items():
            if not objs:
                continue
            for o in objs:                    # auto-unwrap, except pieces that bring their own UVs (hair lock strips)
                if not o.get('rbx_uv'):
                    _select_only([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
                    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.002)
                    bpy.ops.object.mode_set(mode='OBJECT')
            _select_only(objs); bpy.ops.object.join(); big = bpy.context.object; big.name = f'{self.name}_{gname}'
            bpy.context.scene.tool_settings.use_uv_select_sync = True   # pack ALL islands (own UVs are unselected)
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.average_islands_scale()
            bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
            bpy.ops.object.mode_set(mode='OBJECT')
            tex = os.path.join(out_dir, f'{self.name}_{gname}.png'); self._bake(big, tex, atlas, samples, None if gname == 'Hair' else hi_obj, gname)
            texs[gname] = tex
            me = big.data; idxs = sorted({p.value for p in me.attributes['piece'].data})
            for i in idxs:  # split back by piece index
                _select_only([big]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
                bpy.ops.object.mode_set(mode='OBJECT')
                for p, v in zip(big.data.polygons, big.data.attributes['piece'].data):
                    p.select = (v.value == i)
                if not any(p.select for p in big.data.polygons):
                    continue
                bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
                new = [o for o in bpy.context.selected_objects if o != big][0]
                new.name = new.data.name = names[i]; parts.append(new)
                bpy.ops.object.select_all(action='DESELECT')
            bpy.data.objects.remove(big)
        if hi_obj:
            bpy.data.objects.remove(hi_obj, do_unlink=True)
        for o in parts:
            _select_only([o]); bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        tris = sum(tri_count(o) for o in parts)
        for o in parts:
            if tri_count(o) > max_tris:
                print(f'[rbx] WARNING {o.name}: {tri_count(o)} tris > {max_tris} (Roblox limit 20k per MeshPart)')
        export_fbx(parts, os.path.join(out_dir, f'{self.name}.fbx'))
        print(f'[rbx] {self.name}: {len(parts)} MeshParts, {tris} tris, textures {", ".join(os.path.basename(t) for t in texs.values())}')
        if face:
            _face_plane(face)
        sc = float(os.environ.get('RBX_PREVIEW_SCALE', 1))
        prev = preview(os.path.join(out_dir, f'{self.name}_preview'), views=views, res=(int(700 * sc), int(800 * sc)))
        return parts, prev

    def _bake(self, obj, out_png, size, samples, hi=None, tag=''):
        s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples
        s.cycles.device = 'CPU'; s.cycles.use_denoising = False
        img = bpy.data.images.new(os.path.basename(out_png), size, size, alpha=False)
        for m in obj.data.materials:
            n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
        s.cycles.samples = 4  # flat emission: a few AA samples are enough
        _select_only([obj] + ([hi] if hi else [])); bpy.ops.object.bake(type='EMIT', margin=16, **_s2a(hi))
        if self.light is not None:
            _bake_light(obj, img, size, samples, hi=hi, **self.light)
        img.filepath_raw = out_png; img.file_format = 'PNG'; img.save()
        glow = {i for i, m in enumerate(obj.data.materials) if m.get('rbx_emit', 0) > 0}
        final = bpy.data.materials.new(f'{self.name}_{tag}'); final.use_nodes = True
        nt = final.node_tree; bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.85
        bsdf.inputs['Specular IOR Level'].default_value = 0.15  # Roblox Plastic-like: no white sheen washing colours
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.links.new(tx.outputs[0], bsdf.inputs['Base Color'])
        glowm = bpy.data.materials.new(f'{self.name}_{tag}_glow'); glowm.use_nodes = True
        gb = glowm.node_tree.nodes['Principled BSDF']; gb.inputs['Emission Strength'].default_value = 6
        nt2 = glowm.node_tree; tx2 = nt2.nodes.new('ShaderNodeTexImage'); tx2.image = img
        nt2.links.new(tx2.outputs[0], gb.inputs['Base Color']); nt2.links.new(tx2.outputs[0], gb.inputs['Emission Color'])
        for p in obj.data.polygons:
            p.material_index = 1 if p.material_index in glow else 0
        obj.data.materials.clear(); obj.data.materials.append(final); obj.data.materials.append(glowm)
        print(f'[rbx] baked {out_png}')
