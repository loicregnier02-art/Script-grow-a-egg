"""rbx_r6kit — MODEL ON TOP OF THE REAL ROBLOX R6 (the workflow of pro Roblox modelers).

Start from the official-shape R6 avatar (assets/r6_base.glb: rounded blocks + Roblox head), then build ON it:
  * clothes   = shells copied from the body part, inflated a little, cut at heights (sleeves, shirt, pants, boots),
                + collars, cuffs, belts, straps, pouches, buttons, scarves -> cel-shaded paint with folds (toon()).
  * armour    = ANGULAR plates drawn as 2D polygons on a face of a part and extruded (face_plate), bands around
                limbs with V-notches (band), angular helmet (angular_helm). Plates are a bit smaller than the face so
                the dark under-suit shows between them (concept-art look). Never puffy blobs.
  * hair      = scalp cap + CLUMPS (thick, faceted, pointed): spiky(), bangs(), flowing() (+ wisps), braid().
  * face      = tools/decals.py PNG as a Decal (preview with Character.build(face=...)).
Everything is joined, UV-unwrapped and baked into ONE atlas, then split back into named MeshParts
("Torso", "Left Arm"..., pieces "<Part>__<name>") -> luau/R6Rig.luau rigs it in Roblox.

Coordinates: character faces -Y, its LEFT is +X, up +Z, ground z=0, 1 unit = 1 stud (same as rbx_character).
face_plate() 2D coords: (u, v) in -1..1 across the face as SEEN FROM OUTSIDE (u+ = right on screen, v+ = up).

    from rbx_blender import reset, out_dir, toon
    from rbx_r6kit import *
    reset(); OUT = out_dir(); ch = Character('Hero')
    base_body(ch, {'Torso': shirt, 'Head': skin, 'arms': skin, 'legs': pants})
    ch.add('Torso', 'shirt', cloth(ch, 'shirt', 'Torso', jacket, inflate=.05))
    ch.add('Head', 'hair', hair_cap('cap', hair) + spiky('spk', hair) + bangs('bng', hair))
    ch.build(OUT, face=OUT + '/face.png')
"""
import bpy, bmesh, math, random, os
from mathutils import Vector
from rbx_blender import assign, blob, _link, _select_only, hexcol, toon, painted
from rbx_character import Character, R6, at, rbox, strand, cape, beard, belt, rivets

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_GLB = os.path.normpath(os.path.join(HERE, '..', '..', 'assets', 'r6_base.glb'))
HEAD_C = Vector((0, 0, 4.5)); HEAD_R = 0.6  # head centre / half size of the base head mesh

# face frames: (u axis = right on screen, v axis = up on screen, outward normal)
FACES = {'front': ((1, 0, 0), (0, 0, 1), (0, -1, 0)), 'back': ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
         'left': ((0, 1, 0), (0, 0, 1), (1, 0, 0)), 'right': ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
         'top': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 'bottom': ((1, 0, 0), (0, -1, 0), (0, 0, -1))}

# ------------------------------------------------------------------ base avatar
def base_body(ch, mats, glb=None):
    """Import the R6 base avatar as the 6 body parts. mats: {'Torso': m, 'Head': m, 'arms': m, 'legs': m}
    or per part ('Left Arm': m ...). Falls back to rounded boxes if the GLB is missing."""
    glb = glb or BASE_GLB
    def mat_for(p):
        return mats.get(p) or (mats.get('arms') if 'Arm' in p else mats.get('legs') if 'Leg' in p else None) or mats.get('Torso')
    if not os.path.exists(glb):
        print('[r6kit] base GLB missing, using rounded boxes'); ch.body(torso=mats.get('Torso'), arms=mats.get('arms'),
                                                                        legs=mats.get('legs'), head=mats.get('Head')); return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = {}
    for o in new:
        if o.type == 'MESH' and o.parent:
            part = o.parent.name.rsplit('_', 1)[0]
            if part in R6:
                meshes[part] = o
    for o in meshes.values():  # bake world transform into the mesh, drop the hierarchy
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        o.animation_data_clear()
    for o in new:
        if o not in meshes.values():
            bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    _select_only(list(meshes.values())); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if meshes['Right Arm'].data.vertices[0].co.x > 0:  # base faces +Y: turn it to face -Y like the kit
        for o in meshes.values():
            for v in o.data.vertices:
                v.co.x, v.co.y = -v.co.x, -v.co.y
    ch.base = {}
    for part, o in meshes.items():
        o.name = o.data.name = part; assign(o, mat_for(part))
        for p in o.data.polygons:
            p.use_smooth = False
        ch.pieces.append((part, None, [o])); ch.base[part] = o

# ------------------------------------------------------------------ clothes
def cloth(ch, name, part, mat, inflate=0.05, z0=-1.0, z1=1.0, thick=0.04):
    """Clothing shell: copy of the body part pushed out by `inflate`, kept between relative heights z0..z1
    (-1 = bottom of the part, 1 = top), with a rim thickness. Sleeves: z0=-.2; shorts: z0=0; boots: z1=-.4."""
    src = ch.base.get(part) if getattr(ch, 'base', None) else None
    c, s = R6[part]
    if src is None:
        return rbox(name, at(part, (0, 0, (z0 + z1) / 2 * s[2] / 2)), (s[0] + 2 * inflate, s[1] + 2 * inflate, (z1 - z0) * s[2] / 2), mat, .1)
    me = src.data.copy(); o = _link(bpy.data.objects.new(name, me))
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        d = v.co - Vector(c); k = Vector((max(abs(d.x) / (s[0] / 2), 1e-3), max(abs(d.y) / (s[1] / 2), 1e-3), max(abs(d.z) / (s[2] / 2), 1e-3)))
        v.co = v.co + Vector((math.copysign(inflate, d.x) * min(1, k.x * 1.2), math.copysign(inflate, d.y) * min(1, k.y * 1.2),
                              math.copysign(inflate, d.z) * min(1, k.z * 1.2)))
    for zc, keep_above in ((c[2] + z0 * s[2] / 2, True), (c[2] + z1 * s[2] / 2, False)):
        if (keep_above and z0 <= -0.999) or (not keep_above and z1 >= 0.999):
            continue
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, zc), plane_no=(0, 0, 1))
        dead = [f for f in bm.faces if (f.calc_center_median().z < zc) == keep_above]
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = False
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = thick; sol.offset = -1
    return assign(o, mat)

def ring(name, part, z, mat, h=0.16, inflate=0.1, bevel=0.03):
    """Collar / cuff / hem band around a part at relative height z (-1..1)."""
    c, s = R6[part]
    return rbox(name, at(part, (0, 0, z * s[2] / 2)), (s[0] + 2 * inflate, s[1] + 2 * inflate, h), mat, bevel, 2)

def buttons(name, part, mat, n=4, z=(0.75, -0.7), x=0.0, face='front', r=0.06):
    c, s = R6[part]; u, v, nrm = (Vector(a) for a in FACES[face]); out = []
    for i in range(n):
        zz = z[0] + (z[1] - z[0]) * i / max(1, n - 1)
        p = Vector(c) + nrm * (abs(nrm.dot(Vector(s))) / 2 + 0.06) + u * x + Vector((0, 0, zz * s[2] / 2))
        out.append(blob(f'{name}{i}', p, (r, r, r * .6) if face in ('front', 'back') else (r * .6, r, r), mat, subdiv=0, segs=10))
    return out

def strap(name, p0, p1, mat, w=0.16, t=0.05):
    """Flat strap/suspender between two absolute points (lies on the body)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; mid = (p0 + p1) / 2
    bpy.ops.mesh.primitive_cube_add(location=mid); o = bpy.context.object; o.name = name
    o.scale = (w / 2, t / 2, d.length / 2)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return assign(o, mat)

def pouch_belt(name, mat, pouch_mat, buckle=None, z=-0.8, n=6, pad=0.06):
    """Belt with a row of pouches (pirate / soldier)."""
    out = belt(name, mat, buckle=buckle, z=z, pad=pad, h=0.26)
    c = at('Torso', (0, 0, z))
    for i in range(n):
        x = -0.85 + 1.7 * i / max(1, n - 1)
        if buckle and abs(x) < 0.25:
            continue
        out.append(rbox(f'{name}_pouch{i}', c + Vector((x, -0.62 - pad, -0.05)), (0.26, 0.2, 0.34), pouch_mat, .05, 2))
        out.append(rbox(f'{name}_flap{i}', c + Vector((x, -0.73 - pad, 0.08)), (0.28, 0.05, 0.12), pouch_mat, .02, 1))
    return out

def scarf(name, mat, drape=0.55, back=True):
    """Shoulder scarf / mantle: thick roll around the neck + cloth drape on shoulders and down the back."""
    t = at('Torso'); out = [rbox(name + '_roll', t + Vector((0, 0, 1.02)), (1.6, 1.2, .3), mat, .14, 3)]
    for sx in (1, -1):
        out.append(rbox(f'{name}_sh{sx}', t + Vector((1.05 * sx, 0, 1.08)), (1.25, 1.3, .2), mat, .08, 2, rot=(0, -8 * sx, 0)))
        out.append(face_plate(f'{name}_fr{sx}', 'Torso', 'front', [(.05 * sx, 1), (.95 * sx, 1), (.25 * sx, 1 - drape)][::sx], mat, depth=.1, lift=.04))
    if back:
        out.append(face_plate(name + '_bk', 'Torso', 'back', [(-1, 1), (1, 1), (.7, .2), (0, -.1), (-.7, .2)], mat, depth=.08, lift=.03))
    return out

# ------------------------------------------------------------------ armour
def face_plate(name, part, face, pts, mat, depth=0.08, lift=0.0, bevel=0.02, center=None, size=None):
    """Extruded flat plate from a 2D polygon on a face of `part` (or of a custom box center/size).
    pts in -1..1 (u right on screen, v up). lift moves it off the surface (layering)."""
    c = Vector(center if center is not None else R6[part][0]); s = Vector(size if size is not None else R6[part][1])
    u, v, n = (Vector(a) for a in FACES[face])
    hu, hv, hn = abs(u.dot(s)) / 2, abs(v.dot(s)) / 2, abs(n.dot(s)) / 2
    o0 = c + n * (hn + lift - 0.012)
    bm = bmesh.new(); vs = [bm.verts.new(o0 + u * (x * hu) + v * (y * hv)) for x, y in pts]
    f = bm.faces.new(vs); f.normal_update()
    if f.normal.dot(n) < 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    moved = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=n * (depth + 0.012), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = min(bevel, depth * .45); b.segments = 1; b.limit_method = 'ANGLE'
    return assign(o, mat)

def chevron(y=0.0, w=1.0, dip=0.35, th=0.28, up=False):
    """V-shaped band polygon (pointing down, or up with up=True)."""
    s = -1 if up else 1
    return [(-w, y), (0, y - dip * s), (w, y), (w, y - th * s), (0, y - (dip + th) * s), (-w, y - th * s)][::s]

def shield(w=0.9, top=0.9, bottom=-0.9, shoulder=0.3):
    return [(-w, top), (w, top), (w, shoulder * bottom), (0, bottom), (-w, shoulder * bottom)]

def band(name, part, z0, z1, mat, inflate=0.07, bevel=0.025, notch=None, notch_mat=None):
    """Armour band around a limb between relative heights z0..z1, crisp edges; notch='down'/'up' adds a V
    point on the front (bracers, greaves, pauldron rims)."""
    c, s = R6[part]; h = (z1 - z0) * s[2] / 2; zc = (z0 + z1) / 2 * s[2] / 2
    out = [rbox(name, at(part, (0, 0, zc)), (s[0] + 2 * inflate, s[1] + 2 * inflate, h), mat, bevel, 1)]
    if notch:
        bs = (s[0] + 2 * inflate, s[1] + 2 * inflate, h)
        pts = [(-.8, 1), (.8, 1), (.8, -.2), (0, -1.9), (-.8, -.2)] if notch == 'down' else [(-.8, -1), (.8, -1), (.8, .2), (0, 1.9), (-.8, .2)]
        out.append(face_plate(name + '_v', part, 'front', pts, notch_mat or mat, depth=.05, center=at(part, (0, 0, zc)), size=bs))
    return out

def angular_helm(name, mat, dark, eyes, crest=None, horns=True):
    """Angular knight helm (concept-art style): crisp shell, V brow plate, pointed visor plate, glowing eye
    slits ('<name>' pieces; put the eyes in a separate '_glow' piece), crest fin, swept-back side horns."""
    c = HEAD_C; S = (1.34, 1.36, 1.32); out = [rbox(name, c, S, mat, .07, 2)]
    out.append(face_plate(name + '_slot', 'Head', 'front', [(-.95, .28), (.95, .28), (.95, -.12), (-.95, -.12)], dark, depth=.03, center=c, size=S))
    out.append(face_plate(name + '_brow', 'Head', 'front', [(-1, 1), (1, 1), (1, .32), (.12, .2), (0, .02), (-.12, .2), (-1, .32)], mat, depth=.09, center=c, size=S))
    out.append(face_plate(name + '_visor', 'Head', 'front', [(-1, -.16), (-.15, -.1), (0, .05), (.15, -.1), (1, -.16), (.8, -.7), (0, -1.12), (-.8, -.7)], mat, depth=.1, center=c, size=S))
    out.append(face_plate(name + '_ridge', 'Head', 'front', [(-.07, .9), (.07, .9), (.05, -.95), (0, -1.05), (-.05, -.95)], crest or mat, depth=.14, center=c, size=S))
    fin = [(-1.05, .75), (-.4, 1.25), (.5, 1.55), (1.05, 1.15), (.9, .85)]  # side profile: forward-pointing crest
    out.append(face_plate(name + '_crest', 'Head', 'left', fin, crest or mat, depth=.16, lift=-S[0] / 2 - .08, center=c, size=S, bevel=.03))
    if horns:
        for f, sx in (('left', 1), ('right', -1)):
            pts = [(-.5, .3), (.4, .35), (1.5, 1.9), (.2, .8)] if f == 'left' else [(.5, .3), (-.4, .35), (-1.5, 1.9), (-.2, .8)]
            out.append(face_plate(f'{name}_horn{sx}', 'Head', f, pts, dark, depth=.1, center=c, size=S))
            out.append(face_plate(f'{name}_cheek{sx}', 'Head', f, [(-1, .1), (.5, .1), (.2, -.8), (-1, -1)] if f == 'left' else [(1, .1), (-.5, .1), (-.2, -.8), (1, -1)], mat, depth=.06, center=c, size=S))
    return out

def eye_slits(name, mat, y=0.07, w=0.36, tilt=0.09):
    """Glowing angled eye slits for angular_helm (add as a separate '<...>_glow' piece)."""
    c = HEAD_C; S = (1.34, 1.36, 1.32); out = []
    for sx in (1, -1):
        pts = [(.1 * sx, y + .02), (.1 * sx + w * sx, y + tilt + .08), (.12 * sx + w * sx, y + tilt - .02), (.12 * sx, y - .08)]
        out.append(face_plate(f'{name}{sx}', 'Head', 'front', pts if sx > 0 else pts[::-1], mat, depth=.035, lift=.02, center=c, size=S, bevel=0))
    return out

# ------------------------------------------------------------------ hair (clumps, not threads)
def _bez(p0, p1, p2, n):
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in (i / (n - 1) for i in range(n))]

def clump(name, root, ctrl, tip, width, mat, thick=0.55, faceted=True, steps=8, bulge=0.15, center=None):
    """One anime hair clump: thick at the root, slight bulge, sharp tip, curved (quadratic bezier).
    faceted=True -> 4-sided diamond section (crisp shonen spikes); False -> 6 sides (soft flowing locks)."""
    pts = _bez(Vector(root), Vector(ctrl), Vector(tip), steps)
    ws = [width * (1 + bulge * math.sin(math.pi * min(1, t * 2.5))) * (1 - t) ** 0.9 + 0.004 for t in (i / (steps - 1) for i in range(steps))]
    return strand(name, pts, ws, mat, thickness=thick, segs=4 if faceted else 6, center=center or HEAD_C)

def _scalp(az, el, r=1.0):
    """Point on the scalp. az: 0 = character's left (+X), 90 = back (+Y), -90 = face. el: 0 = ear level."""
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    return HEAD_C + Vector((d.x * .62 * r, d.y * .62 * r, d.z * .6 * r + .08)), d

def hair_cap(name, mat, back_low=True):
    """Skull cap the clumps grow from (covers top/back/sides, leaves the face)."""
    out = [blob(name, HEAD_C + Vector((0, .07, .17)), (.69, .7, .56), mat, subdiv=1, segs=18)]
    if back_low:
        out.append(blob(name + '_nape', HEAD_C + Vector((0, .25, -.12)), (.66, .45, .5), mat, subdiv=1, segs=14))
    return out

def spiky(name, mat, count=26, length=(0.45, 0.85), width=(0.3, 0.46), lift=0.6, back=0.45, seed=3, faceted=True):
    """Shonen spiky hair: clumps radiating from the scalp, flicking up and back (Zoro/Sukuna-like volume)."""
    rnd = random.Random(seed); out = []
    for k in range(count):
        az = rnd.uniform(-60, 240); el = rnd.uniform(5, 80)
        if -125 < az < -55 and el < 45:   # keep the face clear
            continue
        root, d = _scalp(az, el)
        L = rnd.uniform(*length); w = rnd.uniform(*width)
        dirv = (d + Vector((0, back, lift))).normalized()
        tip = root + dirv * L + Vector((rnd.uniform(-.1, .1), rnd.uniform(-.1, .1), 0))
        ctrl = root + d * L * .45 + Vector((0, 0, .05))
        out.append(clump(f'{name}{k}', root - d * .08, ctrl, tip, w, mat, faceted=faceted))
    return out

def bangs(name, mat, count=5, length=0.55, width=0.34, spread=0.5, seed=5, faceted=True):
    """Fringe clumps falling over the forehead, curving to the sides."""
    rnd = random.Random(seed); out = []
    for k in range(count):
        x = -spread + 2 * spread * k / max(1, count - 1) + rnd.uniform(-.05, .05)
        root = HEAD_C + Vector((x * .9, -.45, .5)); side = math.copysign(1, x) if abs(x) > .1 else rnd.choice((-1, 1))
        tip = root + Vector((side * .12 + x * .2, -.22, -length * rnd.uniform(.8, 1.1)))
        ctrl = root + Vector((x * .1, -.25, -.1))
        out.append(clump(f'{name}{k}', root, ctrl, tip, width * rnd.uniform(.85, 1.1), mat, faceted=faceted))
    return out

def flowing(name, mat, root, direction, count=26, length=(2.2, 3.2), width=(0.32, 0.5), spread=(0.35, 0.2),
            gravity=1.0, sway=0.6, wisps=0.25, seed=7):
    """Long flowing hair / plume / ponytail: S-curved soft clumps with thin wisps at the tips (concept-art knight).
    root: absolute point; direction: initial flow; sway: sideways S amount (+ = character's left)."""
    rnd = random.Random(seed); d0 = Vector(direction).normalized(); side = d0.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0)); out = []
    for k in range(count):
        r = Vector(root) + side * rnd.uniform(-spread[0], spread[0]) + Vector((0, 0, rnd.uniform(-spread[1], spread[1])))
        L = rnd.uniform(*length); w = rnd.uniform(*width); s = sway * rnd.uniform(.6, 1.3)
        pts = []; p = r.copy(); d = (d0 + Vector((rnd.uniform(-.2, .2), rnd.uniform(-.1, .1), rnd.uniform(-.1, .25)))).normalized()
        for i in range(10):
            t = i / 9; pts.append(p.copy())
            d = (d + Vector((0, 0, -gravity * .32 * t)) + side * (s * .35 * math.cos(t * math.pi * 1.4))).normalized()
            p = p + d * (L / 9)
        ws = [w * (1 + .25 * math.sin(math.pi * min(1, t * 2))) * (1 - t) ** 0.45 + .01 for t in (i / 9 for i in range(10))]
        out.append(strand(f'{name}{k}', pts, ws, mat, thickness=.6, segs=6))
        if wisps and rnd.random() < wisps:  # thin secondary lock peeling off near the tip
            j = rnd.randint(5, 7); q0 = pts[j]; dd = (pts[j] - pts[j - 1]).normalized()
            q2 = q0 + (dd + side * rnd.uniform(-.4, .4) + Vector((0, 0, rnd.uniform(-.2, .2)))).normalized() * L * .25
            out.append(strand(f'{name}w{k}', _bez(q0, q0 + dd * L * .12, q2, 6), [w * .55 * (1 - i / 5) ** .6 + .005 for i in range(6)], mat, thickness=.55, segs=4))
    out.append(blob(name + '_root', Vector(root), (spread[0] + .15, .3, spread[1] + .15), mat, subdiv=1, segs=12))
    return out

def braid(name, mat, start, end, links=7, r=0.17):
    """Braid: chain of tilted ellipsoid links from start to end (absolute points)."""
    a, b = Vector(start), Vector(end); out = []
    for i in range(links):
        t = i / max(1, links - 1); p = a.lerp(b, t); rr = r * (1 - .35 * t)
        out.append(blob(f'{name}{i}', p, (rr * 1.05, rr * .8, rr * 1.35), mat, rot=(0, 25 if i % 2 else -25, 0), subdiv=1, segs=12))
    return out
