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

# ------------------------------------------------------------------ assembly / export
class Character:
    def __init__(self, name):
        self.name = name; self.pieces = []  # (part, piece_name, [objs])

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

    def build(self, out_dir, atlas=1024, samples=24, max_tris=18000, views=((25, 8), (155, 8), (90, 5)), face=None):
        """Apply, tag, join, unwrap, bake one atlas, split back into named MeshParts, export FBX + previews.
        face: PNG from tools/decals.py, shown on the head in the preview only (in Roblox it is a Decal, Face=Front)."""
        os.makedirs(out_dir, exist_ok=True); all_objs = []; names = []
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
                all_objs.append(o)
        _select_only(all_objs); bpy.ops.object.join(); big = bpy.context.object; big.name = self.name
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
        bpy.ops.object.mode_set(mode='OBJECT')
        tex = os.path.join(out_dir, f'{self.name}_atlas.png'); self._bake(big, tex, atlas, samples)
        # split by piece index
        me = big.data; idxs = sorted({p.value for p in me.attributes['piece'].data}); parts = []
        for i in idxs:
            _select_only([big]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
            bpy.ops.object.mode_set(mode='OBJECT')
            vals = big.data.attributes['piece'].data
            for p, v in zip(big.data.polygons, vals):
                p.select = (v.value == i)
            if not any(p.select for p in big.data.polygons):
                continue
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
            new = [o for o in bpy.context.selected_objects if o != big][0]
            new.name = new.data.name = names[i]; parts.append(new)
            bpy.ops.object.select_all(action='DESELECT')
        bpy.data.objects.remove(big)
        for o in parts:
            _select_only([o]); bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        tris = sum(tri_count(o) for o in parts)
        for o in parts:
            if tri_count(o) > max_tris:
                print(f'[rbx] WARNING {o.name}: {tri_count(o)} tris > {max_tris} (Roblox limit 20k per MeshPart)')
        export_fbx(parts, os.path.join(out_dir, f'{self.name}.fbx'))
        print(f'[rbx] {self.name}: {len(parts)} MeshParts, {tris} tris, atlas {tex}')
        if face:
            _face_plane(face)
        prev = preview(os.path.join(out_dir, f'{self.name}_preview'), views=views, res=(700, 800))
        return parts, prev

    def _bake(self, obj, out_png, size, samples):
        s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples
        s.cycles.device = 'CPU'; s.cycles.use_denoising = False
        img = bpy.data.images.new(os.path.basename(out_png), size, size, alpha=False)
        for m in obj.data.materials:
            n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
        _select_only([obj]); bpy.ops.object.bake(type='EMIT', margin=4)
        img.filepath_raw = out_png; img.file_format = 'PNG'; img.save()
        glow = {i for i, m in enumerate(obj.data.materials) if m.get('rbx_emit', 0) > 0}
        final = bpy.data.materials.new(self.name + '_final'); final.use_nodes = True
        nt = final.node_tree; bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.85
        bsdf.inputs['Specular IOR Level'].default_value = 0.15  # Roblox Plastic-like: no white sheen washing colours
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.links.new(tx.outputs[0], bsdf.inputs['Base Color'])
        glowm = bpy.data.materials.new(self.name + '_glow'); glowm.use_nodes = True
        gb = glowm.node_tree.nodes['Principled BSDF']; gb.inputs['Emission Strength'].default_value = 6
        nt2 = glowm.node_tree; tx2 = nt2.nodes.new('ShaderNodeTexImage'); tx2.image = img
        nt2.links.new(tx2.outputs[0], gb.inputs['Base Color']); nt2.links.new(tx2.outputs[0], gb.inputs['Emission Color'])
        for p in obj.data.polygons:
            p.material_index = 1 if p.material_index in glow else 0
        obj.data.materials.clear(); obj.data.materials.append(final); obj.data.materials.append(glowm)
        print(f'[rbx] baked {out_png}')


# ------------------------------------------------------------------ premium cloth / hood generators (v1)
# v1 kept for compatibility. For main characters use rbx_premium.py (v2): built on the R6 base GLB, fit-checked,
# hood with a real opening + rim, hair that hugs the skull. See example_shadow_mage_premium_v2.py.
def _premium_panel_mesh(name, origin, width, length, mat, *,
                        y_front=-0.64, y_back=-0.42, folds=5,
                        fold_depth=0.075, flare=0.16, taper=0.10,
                        nx=24, nz=28, thickness=0.045, hem=0.035,
                        seed=11, smooth=True):
    """Create a real, thick, draped cloth panel with non-uniform sculpted folds.

    origin is the panel's top-centre in world coordinates. The panel hangs down -Z;
    front is -Y. Fold ridges are baked into the mesh, not painted into a texture.
    The panel is suitable for coat tails, tabards and robe fronts. It remains a
    separate MeshPart when added to Character under the chosen R6 body part.
    """
    rnd = random.Random(seed)
    origin = Vector(origin)
    bm = bmesh.new()
    grid = []
    phase = rnd.uniform(-math.pi, math.pi)
    for j in range(nz + 1):
        v = j / nz
        row = []
        # Cloth widens toward the hem, with a subtle tailored taper and asymmetry.
        half = width * 0.5 * (1.0 + flare * v - taper * (1.0 - v))
        for i in range(nx + 1):
            u = i / nx - 0.5
            x = u * 2.0 * half
            # A few broad folds, varied in phase/amplitude; no evenly repeated corrugation.
            wave = (math.sin((u + 0.5) * math.pi * folds * 2.0 + phase + v * 1.4)
                    + 0.32 * math.sin((u + 0.5) * math.pi * (folds + 1) * 2.0 - v * 2.1))
            envelope = (0.22 + 0.78 * v) * (0.65 + 0.35 * math.cos(u * math.pi))
            y = y_front + (y_back - y_front) * v + fold_depth * wave * envelope
            # Gentle gravity bow and a slightly irregular hem.
            y += 0.055 * math.sin(v * math.pi) * math.cos(u * math.pi * 1.5)
            z = -length * v
            if j == nz:
                z += rnd.uniform(-hem, hem)
            # y_front/y_back are already absolute (torso-centred): adding origin.y placed the tails 1.3 stud
            # away from the body (bug of the first premium release)
            row.append(bm.verts.new(Vector((origin.x + x, y, origin.z + z))))
        grid.append(row)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = _link(bpy.data.objects.new(name, me))
    solid = obj.modifiers.new("cloth_thickness", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 0.0
    bevel = obj.modifiers.new("soft_hem_edges", "BEVEL")
    bevel.width = min(0.018, thickness * 0.4)
    bevel.segments = 2
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    obj["rbx_geometry_type"] = "sculpted_cloth_panel"
    obj["rbx_fold_count"] = folds
    return assign(obj, mat)


def hood(name, part="Head", mat=None, lining=None, trim=None,
         width=1.48, depth=1.62, height=1.55, opening=0.48):
    """Build a 3D hood shell around the R6 head, with a real face opening,
    inner lining and optional raised rim. Front of the character is -Y.

    All returned objects should be registered to the Head with Character.add().
    """
    if mat is None:
        raise ValueError("hood() requires an outer cloth material")
    c = at(part)
    # Start from a UV shell and remove the front-facing cap to form a face aperture.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1,
                                         location=c + Vector((0, 0.10, 0.13)))
    outer = bpy.context.object
    outer.name = name + "_outer"
    outer.scale = (width * 0.5, depth * 0.5, height * 0.5)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new()
    bm.from_mesh(outer.data)
    # Open a generous front window while retaining crown, sides and back of the hood.
    remove = []
    for face in bm.faces:
        center = face.calc_center_median()
        if center.y < -opening and center.z > -0.12:
            remove.append(face)
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='FACES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(outer.data)
    bm.free()
    sol = outer.modifiers.new("hood_fabric_thickness", "SOLIDIFY")
    sol.thickness = 0.055
    sol.offset = 0.0
    bev = outer.modifiers.new("hood_soft_edges", "BEVEL")
    bev.width = 0.018
    bev.segments = 2
    for p in outer.data.polygons:
        p.use_smooth = True
    assign(outer, mat)
    outer["rbx_geometry_type"] = "hood_shell_with_face_opening"
    out = [outer]

    # Inner lining: a slightly smaller shell, offset inward and clipped at the same face.
    if lining:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1,
                                             location=c + Vector((0, 0.115, 0.13)))
        inner = bpy.context.object
        inner.name = name + "_lining"
        inner.scale = (width * 0.455, depth * 0.455, height * 0.455)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bm = bmesh.new()
        bm.from_mesh(inner.data)
        remove = [f for f in bm.faces
                  if f.calc_center_median().y < -opening * 0.92
                  and f.calc_center_median().z > -0.12]
        if remove:
            bmesh.ops.delete(bm, geom=remove, context='FACES')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(inner.data)
        bm.free()
        sol = inner.modifiers.new("lining_thickness", "SOLIDIFY")
        sol.thickness = 0.025
        assign(inner, lining)
        inner["rbx_geometry_type"] = "hood_inner_lining"
        out.append(inner)

    # Face aperture rim follows the oval opening as a raised curve.
    if trim:
        curve = bpy.data.curves.new(name + "_rim_curve", type='CURVE')
        curve.dimensions = '3D'
        curve.resolution_u = 16
        curve.bevel_depth = 0.035
        curve.bevel_resolution = 3
        spline = curve.splines.new('POLY')
        pts = []
        # U-shaped rim around the opening, left temple -> brow -> right temple -> chin.
        for i in range(25):
            t = i / 24
            x = (t - 0.5) * width * 0.84
            z = 0.34 + 0.42 * math.cos((t - 0.5) * math.pi)
            y = -depth * 0.5 * math.sqrt(max(0.12, 1 - (x / (width * 0.5)) ** 2)) - 0.018
            pts.append((c.x + x, c.y + y, c.z + z, 1))
        spline.points.add(len(pts) - 1)
        for p, co in zip(spline.points, pts):
            p.co = co
        rim_c = _link(bpy.data.objects.new(name + "_rim_c", curve))
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(rim_c.evaluated_get(dg))
        bpy.data.objects.remove(rim_c)
        rim = _link(bpy.data.objects.new(name + "_rim", me))
        assign(rim, trim)
        out.append(rim)
    return out


def premium_coat(name, mat, lining=None, trim=None, length=1.65,
                 width=2.08, folds=6, hood_mat=None, hood_lining=None):
    """High-detail R6 coat assembly: shaped torso shell, two separated front tails,
    one broad back tail, sculpted fold geometry, raised lapels, cuffs and optional hood.

    This is a geometry generator (not a prompt preset). Register torso pieces with
    Character.add('Torso', ...); register hood pieces separately to Head.
    """
    t = at("Torso")
    out = []
    # Tail panels sit just outside the R6 torso and have actual folded surfaces.
    panel_w = width * 0.47
    for side in (-1, 1):
        x = side * width * 0.255
        panel = _premium_panel_mesh(
            f"{name}_front_tail_{'L' if side > 0 else 'R'}",
            t + Vector((x, -0.625, -0.78)), panel_w, length, mat,
            y_front=-0.70, y_back=-0.48, folds=max(3, folds - 1),
            fold_depth=0.065, flare=0.22, taper=0.06,
            seed=17 + side, nx=18, nz=30, thickness=0.055)
        out.append(panel)
        if lining:
            # Thin contrasting inner edge panel; visible through the split and on motion.
            inner = _premium_panel_mesh(
                f"{name}_lining_{'L' if side > 0 else 'R'}",
                t + Vector((x, -0.585, -0.80)), panel_w * 0.88, length * 0.985, lining,
                y_front=-0.455, y_back=-0.43, folds=max(3, folds - 1),
                fold_depth=0.025, flare=0.19, taper=0.06,
                seed=31 + side, nx=16, nz=26, thickness=0.025)
            out.append(inner)

    back = _premium_panel_mesh(
        name + "_back_tail", t + Vector((0, 0.57, -0.78)),
        width * 0.98, length * 1.02, mat,
        y_front=0.40, y_back=0.58, folds=folds,
        fold_depth=0.09, flare=0.28, taper=0.04,
        seed=23, nx=28, nz=32, thickness=0.06)
    out.append(back)

    # Layered lapels: broad curved strips, deliberately distinct from the torso shell.
    for side in (-1, 1):
        lapel = _premium_panel_mesh(
            f"{name}_lapel_{side}", t + Vector((side * 0.34, -0.685, 0.92)),
            0.48, 1.12, trim or mat,
            y_front=-0.755, y_back=-0.67, folds=2,
            fold_depth=0.018, flare=-0.08, taper=0.12,
            seed=41 + side, nx=10, nz=18, thickness=0.045)
        out.append(lapel)

    # Raised collar layer, with a dark/lining accent behind the neck.
    collar = rbox(name + "_raised_collar", t + Vector((0, 0.12, 0.98)),
                  (1.48, 0.96, 0.38), trim or mat, 0.12, 4)
    out.append(collar)
    # A compact upper torso shell gives the coat a fitted, tailored silhouette.
    shell_obj = rbox(name + "_upper_shell", t, (2.12, 1.16, 1.72), mat, 0.16, 5)
    out.insert(0, shell_obj)
    return out


def hair_premium(name, mat, style="swept", count=18, length=0.95,
                 width=0.42, seed=29, part="Head", accent=None):
    """Create layered, broad anime hair locks with a scalp volume and controlled silhouette.
    Unlike random needle spikes, each lock is a tapered, curved ribbon with a broad root,
    a mid-lock ridge and a deliberate tip direction. Uses real mesh geometry.
    """
    rnd = random.Random(seed)
    c = at(part)
    out = [blob(name + "_scalp", c + Vector((0, 0.04, 0.16)),
                (0.69, 0.70, 0.57), mat, subdiv=2, segs=24)]
    # Back mass ensures the scalp is never visible between separated locks.
    out.append(blob(name + "_back_mass", c + Vector((0, 0.34, -0.08)),
                    (0.67, 0.42, 0.53), mat, subdiv=2, segs=20))
    for i in range(count):
        az = (2 * math.pi * i / count) + rnd.uniform(-0.10, 0.10)
        root = c + Vector((0.48 * math.cos(az), 0.48 * math.sin(az), 0.40))
        # Main silhouette direction: swept backwards and slightly down, with controlled variation.
        side = 1 if math.cos(az) >= 0 else -1
        if style == "long":
            direction = Vector((0.28 * side, 0.58, -0.78))
            L = length * rnd.uniform(1.0, 1.35)
        elif style == "spiky":
            direction = Vector((0.28 * side, 0.12, 0.95))
            L = length * rnd.uniform(0.72, 1.08)
        else:
            direction = Vector((0.25 * side, 0.78, 0.36))
            L = length * rnd.uniform(0.78, 1.12)
        direction = (direction + Vector((rnd.uniform(-0.08, 0.08),
                                         rnd.uniform(-0.08, 0.08),
                                         rnd.uniform(-0.06, 0.06)))).normalized()
        p0 = root
        p1 = root + direction * (L * 0.34) + Vector((0, -0.02, 0.08))
        p2 = root + direction * (L * 0.72) + Vector((0, 0.02, 0.02))
        p3 = root + direction * L
        # Smooth cubic curve sampled to give a shaped, tapered lock.
        pts = []
        for j in range(8):
            t = j / 7
            q = (1-t)**3*p0 + 3*(1-t)**2*t*p1 + 3*(1-t)*t*t*p2 + t**3*p3
            pts.append(q)
        widths = [width * (0.96 - 0.78 * (j / 7) ** 1.35) for j in range(8)]
        lock = strand(f"{name}_lock_{i:02d}", pts, widths, accent or mat,
                      thickness=0.58, center=c, segs=8, smooth=1)
        out.append(lock)
    # Broad fringe pieces frame the face; they are curved locks, not spikes.
    for side in (-1, 1):
        root = c + Vector((side * 0.30, -0.54, 0.50))
        pts = [root,
               root + Vector((side * 0.08, -0.13, -0.14)),
               root + Vector((side * 0.18, -0.08, -0.36)),
               root + Vector((side * 0.22, 0.02, -0.48))]
        out.append(strand(f"{name}_fringe_{side}", pts,
                          [0.40, 0.34, 0.22, 0.035], mat,
                          thickness=0.62, center=c, segs=8, smooth=1))
    return out


def premium_materials(prefix="Premium", cloth="#17151d", lining="#49306b",
                      metal="#9b8a73", leather="#30252a", glow="#8b55ff"):
    """Consistent semi-realistic dark-fantasy material set with distinct roughness/metal response."""
    return {
        "cloth": painted(prefix + "_cloth", cloth, bottom="#08080d",
                         ao=0.48, noise=0.025, rough=0.92, metal=0.0, lines=0.10),
        "lining": painted(prefix + "_lining", lining, bottom="#171022",
                          ao=0.36, noise=0.018, rough=0.78, metal=0.0),
        "metal": painted(prefix + "_metal", metal, bottom="#39343b",
                         ao=0.58, noise=0.025, rough=0.32, metal=0.72, edge=0.18),
        "leather": painted(prefix + "_leather", leather, bottom="#100d12",
                           ao=0.5, noise=0.04, rough=0.82, metal=0.0),
        "glow": painted(prefix + "_glow", glow, bottom="#27134d",
                        ao=0.2, noise=0.0, rough=0.28, metal=0.0, emit=1.0)
    }
