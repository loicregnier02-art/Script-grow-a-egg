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
def _smooth(me, angle=50):
    for p in me.polygons:
        p.use_smooth = True
    if hasattr(me, 'use_auto_smooth'):
        me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(angle)

def cloth(ch, name, part, mat, inflate=0.08, z0=-1.0, z1=1.0, thick=0.05, folds=0.0, fold_spacing=0.42, bunch=0.0,
          bunch_h=0.45, flare=0.0, puff=0.0, open_front=0.0, open_inner=False, open_back=0.0, dome=0.0, detail=4, lod=2400, seed=0):
    """Clothing shell with REAL 3D cloth (not a box sticker): copy of the body part pushed out by `inflate`,
    cut between relative heights z0..z1 (-1 bottom, 1 top), subdivided and sculpted:
      folds      : 0..1 vertical gravity folds (ridges + valleys, stronger toward the hem). Coats .7-1, shirts .3-.5.
      bunch      : 0..1 horizontal compression rings in the lowest `bunch_h` studs (pants on boots, sleeve at cuff).
      flare      : studs the hem opens outward (coat tails .2-.4, sleeve cuff .05-.1, bell pants .15).
      puff       : studs of bulge in the middle (puffy sleeves/pants .05-.12).
      open_front : width of an open front (open coat/jacket shows the shirt), open_back: back slit width.
      open_inner : legs: no cloth on the inner side (coat tails per leg that move with the leg).
      dome       : studs the top face bulges up (rounded shoulders on sleeves .05-.08).
      Details ON this cloth (straps, buttons, plates, scarf) need lift >= inflate + puff + flare + 0.05 or they sink in.
      detail/lod : sculpted at high resolution (simple subdiv `detail`), exported DECIMATED to ~`lod` tris; the
                   fine folds + their shadows are baked from the high mesh into the atlas (Character.build does it).
    Smooth shaded, rim thickness `thick` (the visible edge of the cloth = depth)."""
    src = ch.base.get(part) if getattr(ch, 'base', None) else None
    c, s = R6[part]; c = Vector(c)
    if src is None:
        return rbox(name, at(part, (0, 0, (z0 + z1) / 2 * s[2] / 2)), (s[0] + 2 * inflate, s[1] + 2 * inflate, (z1 - z0) * s[2] / 2), mat, .1)
    me = src.data.copy(); o = _link(bpy.data.objects.new(name, me))
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        d = v.co - c; k = Vector((max(abs(d.x) / (s[0] / 2), 1e-3), max(abs(d.y) / (s[1] / 2), 1e-3), max(abs(d.z) / (s[2] / 2), 1e-3)))
        v.co = v.co + Vector((math.copysign(inflate, d.x) * min(1, k.x * 1.2), math.copysign(inflate, d.y) * min(1, k.y * 1.2),
                              math.copysign(inflate, d.z) * min(1, k.z * 1.2)))
    if detail:  # dense grid for real folds (only the bake source keeps it; export is decimated to `lod`)
        bm.to_mesh(me); bm.free()
        sub = o.modifiers.new('sub', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = sub.render_levels = detail
        me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.remove(sub); o.data = me2; me = me2; bm = bmesh.new(); bm.from_mesh(me)
    for zc, keep_above in ((c.z + z0 * s[2] / 2, True), (c.z + z1 * s[2] / 2, False)):
        if (keep_above and z0 <= -0.999) or (not keep_above and z1 >= 0.999):
            continue
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, 1))
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().z < zc) == keep_above], context='FACES')
    def cut(co, no):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    dead = set()
    if open_front or open_back:  # straight vertical cuts -> clean opening edges
        g = (open_front or open_back) / 2
        cut((c.x + g, 0, 0), (1, 0, 0)); cut((c.x - g, 0, 0), (1, 0, 0))
        for f in bm.faces:
            m = f.calc_center_median() - c
            if abs(m.x) < g and ((open_front and m.y < -.3) or (open_back and m.y > .3 and m.z < 0)):
                dead.add(f)
    if open_inner:
        sx = 1 if part.startswith('Left') else -1          # Left Leg is at +X: its inner side faces -X
        xi = c.x - sx * (s[0] / 2 + inflate - 0.1)
        cut((xi, 0, 0), (1, 0, 0))
        for f in bm.faces:
            if (f.calc_center_median().x - xi) * sx < 0:
                dead.add(f)
    if dead:
        bmesh.ops.delete(bm, geom=list(dead), context='FACES')
    zt, zb = c.z + z1 * s[2] / 2, c.z + z0 * s[2] / 2; H = max(zt - zb, 1e-3)
    bm.normal_update(); rnd = random.Random(seed + len(name))
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    for v in bm.verts:
        d = v.co - c; t = min(1, max(0, (zt - v.co.z) / H))               # 0 top .. 1 hem
        out = Vector((d.x, d.y, 0)); out = out.normalized() if out.length > 1e-4 else Vector((0, 0, 0))
        nrm = v.normal.copy(); side = Vector((nrm.x, nrm.y, 0))
        disp = 0.0
        if folds:  # sharp ridges (abs-sine) whose phase wanders with height = hanging cloth folds
            u = (d.x + d.y) / fold_spacing * math.pi + 0.8 * math.sin(v.co.z * 2.1 + ph[0]) + ph[1]
            ridge = (1 - abs(math.sin(u))) ** 2.5 - 0.35
            disp += folds * 0.12 * ridge * (0.35 + 0.65 * t ** 1.3)
        if bunch:
            hb = (v.co.z - zb) / max(bunch_h, 1e-3)
            if hb < 1:
                w = 1 - hb; u2 = (v.co.z - zb) / 0.2 * math.pi + 0.6 * math.sin((d.x - d.y) * 3 + ph[2])
                disp += bunch * 0.09 * ((1 - abs(math.sin(u2))) ** 2 - 0.3) * w
        v.co += nrm * disp * (1 if side.length > .3 else .3)
        v.co += out * (flare * t ** 1.6 + puff * math.sin(math.pi * t))
        if dome and nrm.z > .5:
            r2 = min(1, (d.x / (s[0] / 2 + inflate)) ** 2 + (d.y / (s[1] / 2 + inflate)) ** 2)
            v.co.z += dome * (1 - r2)
    bm.to_mesh(me); bm.free(); _smooth(me)
    if detail:
        o['lod'] = lod
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = thick; sol.offset = -1; sol.use_even_offset = False  # even offset spikes on sharp fold ridges
    return assign(o, mat)

def hood(name, mat, back_drop=0.55, rim=0.17):
    """Lowered hood: thick fabric roll around the neck (open at the front) + the hood bag lying on the upper back.
    Big soft volumes = strong cast shadows on the coat after the light bake (reads as real cloth)."""
    t = Vector(R6['Torso'][0]); top = t.z + 1.0
    bpy.ops.mesh.primitive_torus_add(major_radius=.62, minor_radius=rim, major_segments=28, minor_segments=10,
                                     location=(0, .1, top + .05))
    o = bpy.context.object; o.name = name + '_roll'; o.scale = (1.3, 1.0, .8)
    bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.32], context='VERTS')   # open front
    bm.to_mesh(o.data); bm.free(); _smooth(o.data, 80); assign(o, mat)
    bag = blob(name + '_bag', (0, .6, top - back_drop * .55), (.72, .26, back_drop * .62), mat, rot=(-12, 0, 0), subdiv=1, segs=16)
    fold = blob(name + '_fold', (0, .66, top - .1), (.62, .22, .2), mat, subdiv=1, segs=14)
    return [o, bag, fold]

def lapels(name, mat, gap=0.5, width=0.22, depth=0.06, lift=0.1, length=1.0):
    """Folded-back lapels along an open front (coat/jacket): two long thick strips that stand off the coat."""
    out = []
    for sx in (1, -1):
        g = gap / 2 / 1.0  # torso half width = 1 stud -> face coords
        pts = [(g * sx, 1.0), ((g + width) * sx, 1.0), ((g + width * .55) * sx, 1 - length), (g * sx, 1 - length * 1.05)]
        out.append(face_plate(f'{name}{sx}', 'Torso', 'front', pts if sx > 0 else pts[::-1], mat, depth=depth, lift=lift, bevel=.02))
    return out

def ring(name, part, z, mat, h=0.16, inflate=0.1, bevel=0.03):
    """Collar / cuff / hem band around a part at relative height z (-1..1)."""
    c, s = R6[part]
    return rbox(name, at(part, (0, 0, z * s[2] / 2)), (s[0] + 2 * inflate, s[1] + 2 * inflate, h), mat, bevel, 2)

def buttons(name, part, mat, n=4, z=(0.75, -0.7), x=0.0, face='front', r=0.06, lift=0.06):
    c, s = R6[part]; u, v, nrm = (Vector(a) for a in FACES[face]); out = []
    for i in range(n):
        zz = z[0] + (z[1] - z[0]) * i / max(1, n - 1)
        p = Vector(c) + nrm * (abs(nrm.dot(Vector(s))) / 2 + lift) + u * x + Vector((0, 0, zz * s[2] / 2))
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
    """Belt with a row of pouches (pirate / soldier). pad = TOTAL extra width (over sculpted cloth: 2 x (inflate+puff+flare) + .1)."""
    out = belt(name, mat, buckle=buckle, z=z, pad=pad, h=0.26)
    c = at('Torso', (0, 0, z))
    for i in range(n):
        x = -0.85 + 1.7 * i / max(1, n - 1)
        if buckle and abs(x) < 0.25:
            continue
        yf = -(1.14 + pad) / 2  # front face of the belt band (pad = total extra width)
        out.append(rbox(f'{name}_pouch{i}', c + Vector((x, yf - 0.09, -0.05)), (0.26, 0.2, 0.34), pouch_mat, .05, 2))
        out.append(rbox(f'{name}_flap{i}', c + Vector((x, yf - 0.2, 0.08)), (0.28, 0.05, 0.12), pouch_mat, .02, 1))
    return out

def scarf(name, mat, drape=0.55, back=True, lift=0.04):
    """Shoulder scarf / mantle: thick roll around the neck + cloth drape on shoulders and down the back.
    lift: put it ABOVE the garment under it (sculpted cloth: inflate + puff + 0.05)."""
    t = at('Torso'); out = [rbox(name + '_roll', t + Vector((0, 0, 1.02)), (1.6, 1.2, .3), mat, .14, 3)]
    for sx in (1, -1):
        out.append(rbox(f'{name}_sh{sx}', t + Vector((1.05 * sx, 0, 1.08)), (1.25, 1.3, .2), mat, .08, 2, rot=(0, -8 * sx, 0)))
        out.append(face_plate(f'{name}_fr{sx}', 'Torso', 'front', [(.05 * sx, 1), (.95 * sx, 1), (.25 * sx, 1 - drape)][::sx], mat, depth=.1, lift=lift))
    if back:
        out.append(face_plate(name + '_bk', 'Torso', 'back', [(-1, 1), (1, 1), (.7, .2), (0, -.1), (-.7, .2)], mat, depth=.08, lift=lift - .01))
    return out

# ------------------------------------------------------------------ RELL garments (parametric drapes)
# What makes RELL Seas clothes read (ref sheets: captains, admirals, swordsmen): OVERSIZED silhouettes that leave
# the body - long coat tails to the shins, capes worn on the shoulders, chunky fur stoles, wide hats - with FEW,
# THICK, HARD folds (not many fine wrinkles), a contrasting TRIM (gold / white) on every edge, and open fronts.
# All of these are thick sheets (solidify) built from a surface S(v, s): v 0 top -> 1 hem, s 0 -> 1 around.
def _supers(th, a, b, n=4.0):
    """Point on a rounded-rectangle (superellipse) of radii a, b at angle th (0 = +X = character left)."""
    ct, st = math.cos(th), math.sin(th)
    return Vector((a * math.copysign(abs(ct) ** (2 / n), ct), b * math.copysign(abs(st) ** (2 / n), st), 0))

def _grid(bm, S, v0, v1, s0, s1, nv, ns):
    rows = [[bm.verts.new(S(v0 + (v1 - v0) * j / nv, s0 + (s1 - s0) * i / ns)) for i in range(ns + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(ns):
            bm.faces.new((rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]))
    return rows

def _sheet(name, mat, grids, thick=0.06, offset=-1.0, axis=(0, 0), lod=1600, inward=False):
    """grids: [(S, v0, v1, s0, s1, nv, ns)] -> one welded mesh, normals pointing away from the vertical `axis`
    (outward), smooth shaded, solidify `thick` (offset -1 = grows inward, toward the body)."""
    bm = bmesh.new()
    for g in grids:
        _grid(bm, *g)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update(); ax = Vector((axis[0], axis[1], 0))
    sgn = sum(f.normal.dot(Vector((*(f.calc_center_median() - ax).xy, 0))) * f.calc_area() for f in bm.faces)
    if (sgn < 0) != inward:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me)); _smooth(me, 70)
    if thick:
        so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = offset; so.use_even_offset = False
    if lod:
        o['lod'] = lod
    return assign(o, mat)

def _fold(th, v, n_folds, amp, ph):
    """Few, thick, HARD folds (RELL): rounded tubes separated by sharp creases that point INTO the cloth (a crease
    pointing out would self-intersect the solidify), wandering a little with height, deeper toward the hem."""
    u = th * n_folds / 2 + 0.45 * math.sin(v * 2.2 + ph[0] + th) + ph[1]
    return amp * (abs(math.sin(u)) ** 0.7 - 0.55) * (0.12 + 0.88 * v)

def _tooth(s, teeth, tj):
    k = s * teeth; i = int(k) % len(tj); f = k - int(k)
    return max(0.0, 1 - abs(f - .5 + tj[i] * .3) * 2) ** .8          # 0 at the points, 1 in the notches

def coat_skirt(name, mat, trim=None, top=-0.7, length=1.9, inflate=0.2, flare=0.5, open_front=0.45, open_hem=1.2,
               slit=0.5, slit_open=0.3, folds=1.0, n_folds=7, tatter=0.0, teeth=9, drape=0.18, trim_w=0.12,
               thick=0.07, seed=4):
    """LONG COAT TAILS below the waist, on the Torso (RELL captain / admiral / swordsman coats, to the shins).
    top: relative torso height where it starts (hide the join under a belt / sash / ring); length: studs down
    (1.9 = shins, 1.2 = knees); flare: hem opens outward (studs); open_front -> open_hem: width of the front
    opening at the top / at the hem (the legs show, it swings like a real coat); slit / slit_open: back slit height
    (fraction of the length) and how far it opens; folds/n_folds: hard fold depth / count; tatter: studs of
    torn zig-zag hem (0 = clean); drape: the back falls behind the legs; trim: material of the edge band
    (gold / white) along the front edges and the hem (trim_w wide). The legs pass inside it (they do in RELL).
    Returns [skirt, trim?] -> ch.add('Torso', 'coatTails', ...)."""
    c, s = R6['Torso']; z0 = c[2] + top * s[2] / 2; a0, b0 = s[0] / 2 + inflate, s[1] / 2 + inflate
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.3) for _ in range(3)]; tj = [rnd.uniform(-1, 1) for _ in range(31)]

    def S(v, u, off=0.0):
        g = (open_front + (open_hem - open_front) * v ** 1.3) / 2
        al = math.asin(min(.999, (g / a0) ** 2)) if g > 0 else 0.0
        th = -math.pi / 2 + al + u * (2 * math.pi - 2 * al)
        base = _supers(th, a0, b0); out = Vector((base.x / a0 ** 2, base.y / b0 ** 2, 0)).normalized()
        r = flare * v ** 1.5 + (_fold(th, v, n_folds, folds * .4, ph) if folds else 0)
        p = Vector((c[0], c[1], z0 - v * length)) + base + out * (r + off)
        p.y += drape * v * v * (1.0 if base.y > 0 else 0.35)
        if slit and v > 1 - slit:                                          # back slit opens toward the hem
            w = max(0.0, 1 - abs(u - .5) / .22); k = (v - (1 - slit)) / slit
            p.x += math.copysign(slit_open / 2 * k * w, .5 - u if u != .5 else (1 if S.side > 0 else -1))
        if tatter:
            p.z += tatter * _tooth(u, teeth, tj) * max(0.0, (v - .8) / .2) ** 2
        return p
    S.side = 1
    def half(sd):
        def f(v, u, off=0.0):
            S.side = sd; return S(v, u, off)
        return f
    grids = [(half(1), 0, 1, 0, .5, 22, 26), (half(-1), 0, 1, .5, 1, 22, 26)]
    out = [_sheet(name, mat, grids, thick=thick, axis=c[:2], lod=1800)]
    if trim:
        P = 2 * math.pi * math.sqrt((a0 * a0 + b0 * b0) / 2) + flare * 3; ws = trim_w / P
        tr = lambda sd: (lambda v, u: half(sd)(v, u, -thick / 2))
        hv = 1 - trim_w / length
        tgrids = [(tr(1), 0, 1, 0, ws, 22, 1), (tr(-1), 0, 1, 1 - ws, 1, 22, 1)]
        if not tatter:
            tgrids += [(tr(1), hv, 1, 0, .5, 1, 26), (tr(-1), hv, 1, .5, 1, 1, 26)]
        out.append(_sheet(name + '_trim', trim, tgrids, thick=thick + .05, offset=0, axis=c[:2], lod=900))
    return out

def mantle(name, mat, trim=None, length=3.1, neck=(0.86, 0.8), shoulder=(2.25, 0.98), sh_frac=0.26, sh_drop=0.6,
           open_front=0.7, open_hem=1.8, flare=0.35, folds=1.0, n_folds=9, tatter=0.0, teeth=11, collar=0.35,
           trim_w=0.12, thick=0.07, seed=6):
    """CAPE / COAT WORN ON THE SHOULDERS (RELL admirals, marine 'justice' coats, white-suit captain): it rests on
    the neck, rolls over the shoulders and the arms (wide enough to clear them) and hangs down to `length` studs
    under the shoulders, open in front (the chest shows), hard folds, flared hem, optional popped-up collar
    (`collar` studs high) and trim on every edge. Lives on the Torso: when an arm is raised it passes through
    the cape (as in RELL); for a fighting rig keep it short (length 1.6) or use cape() on the back only."""
    c, s = R6['Torso']; zt = c[2] + s[2] / 2 + 0.32   # neck ring wider than the head (.73)
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.3) for _ in range(3)]; tj = [rnd.uniform(-1, 1) for _ in range(31)]

    def prof(v):
        if v < sh_frac:
            t = v / sh_frac; e = math.sin(t * math.pi / 2)          # rolls over the shoulder: out fast, then down
            return (neck[0] + (shoulder[0] - neck[0]) * e, neck[1] + (shoulder[1] - neck[1]) * e,   # stays above
                    zt - .2 * t - sh_drop * max(0.0, (t - .72) / .28) ** 2, 0.0)                    # the arm tops
        t = (v - sh_frac) / (1 - sh_frac)
        return shoulder[0], shoulder[1], zt - .2 - sh_drop - t * (length - sh_drop), t

    def S(v, u, off=0.0):
        a, b, z, t = prof(v)
        g = (open_front + (open_hem - open_front) * t ** 1.2) / 2
        al = math.asin(min(.999, (g / a) ** 2))
        th = -math.pi / 2 + al + u * (2 * math.pi - 2 * al)
        base = _supers(th, a, b, 2.3); out = Vector((base.x / a ** 2, base.y / b ** 2, 0)).normalized()
        r = flare * t ** 1.5 + (_fold(th, t, n_folds, folds * .45, ph) if folds else 0)
        p = Vector((c[0], c[1], z)) + base + out * (r + off)
        p.y += .12 * t * t * (1 if base.y > 0 else .3)
        if tatter:
            p.z += tatter * _tooth(u, teeth, tj) * max(0.0, (t - .8) / .2) ** 2
        return p
    grids = [(S, 0, 1, 0, 1, 30, 56)]
    out = [_sheet(name, mat, grids, thick=thick, axis=c[:2], lod=2200)]
    if collar:
        def C(w, u, off=0.0):
            g = (open_front + .25 * w) / 2; a, b = neck[0] * (1 + .1 * w), neck[1] * (1 + .14 * w)
            al = math.asin(min(.999, (g / a) ** 2)); th = -math.pi / 2 + al + u * (2 * math.pi - 2 * al)
            base = _supers(th, a, b, 3.2); out_ = Vector((base.x / a ** 2, base.y / b ** 2, 0)).normalized()
            return Vector((c[0], c[1], zt + collar * w * (1 - .35 * max(0, -base.y / b)))) + base + out_ * off
        out.append(_sheet(name + '_collar', trim or mat, [(C, 0, 1, 0, 1, 4, 40)], thick=thick, axis=c[:2], lod=500))
    if trim:
        P = 2 * math.pi * math.sqrt((shoulder[0] ** 2 + shoulder[1] ** 2) / 2); ws = trim_w / P
        tr = lambda v, u: S(v, u, -thick / 2); hv = 1 - trim_w / length
        tg = [(tr, 0, 1, 0, ws, 30, 1), (tr, 0, 1, 1 - ws, 1, 30, 1)] + ([] if tatter else [(tr, hv, 1, 0, 1, 1, 56)])
        out.append(_sheet(name + '_trim', trim, tg, thick=thick + .05, offset=0, axis=c[:2], lod=900))
    return out

def high_collar(name, mat, height=0.5, neck=(0.84, 0.78), open_front=0.55, flare=0.2, back_rise=0.12, thick=0.07,
                trim=None, trim_w=0.08):
    """POPPED-UP COAT COLLAR (RELL hunters, captains, marine coats): a stiff band standing around the neck, open in
    front, flaring outward toward the top (flare studs) and a bit higher at the back (back_rise). Wider than the head
    (.73) so it never cuts into it. trim: edge band along the top. Put it on the Torso with the coat."""
    c, s = R6['Torso']; z0 = c[2] + s[2] / 2 - 0.05
    def C(w, u, off=0.0):
        g = (open_front + .35 * w) / 2; a, b = neck[0] + flare * w, neck[1] + flare * w * .8
        al = math.asin(min(.999, (g / a) ** 2)); th = -math.pi / 2 + al + u * (2 * math.pi - 2 * al)
        base = _supers(th, a, b, 3.0); out = Vector((base.x / a ** 2, base.y / b ** 2, 0)).normalized()
        back = max(0.0, base.y / b)
        return Vector((c[0], c[1], z0 + (height + back_rise * back) * w)) + base + out * off
    out = [_sheet(name, mat, [(C, 0, 1, 0, 1, 6, 48)], thick=thick, axis=c[:2], lod=700)]
    if trim:
        tw = trim_w / (height + back_rise)
        out.append(_sheet(name + '_trim', trim, [(lambda v, u: C(v, u, -thick / 2), 1 - tw, 1, 0, 1, 1, 48)],
                          thick=thick + .04, offset=0, axis=c[:2], lod=300))
    return out

def fur_collar(name, mat, radius=(1.12, 0.76), z=4.12, tube=0.4, lumps=9, tufts=22, tuft_len=0.44, front_drop=0.5,
               seed=7, lod=150):
    """CHUNKY FUR STOLE / COLLAR around the neck and on the shoulders (RELL: pink / red / white fur on admirals and
    captains). A lumpy ring (big rounded clumps, not a smooth torus) + short fat forked fur TUFTS (rbx_hair.lock)
    combed outward and down. Paint it with rbx_hair.hair_mat (strands, root -> tip). Name the piece 'fur...' so it
    gets the 1024 Hair texture: ch.add('Torso', 'fur', fur_collar('fur', hair_mat('fur', '#f2a8c0')))."""
    from rbx_hair import lock
    rnd = random.Random(seed); bm = bmesh.new()
    lg = bm.verts.layers.float.new('grad'); lh = bm.verts.layers.float.new('hu'); ll = bm.verts.layers.float.new('lid')
    NP, NC = 72, 12; ph = [rnd.uniform(0, 6.3) for _ in range(4)]; lids = [rnd.random() for _ in range(lumps + 1)]

    def centre(phi):                                     # phi 0 = left (+X), -pi/2 = front
        fr = max(0.0, -math.sin(phi)) ** 2
        return Vector((radius[0] * math.cos(phi), 0.05 + radius[1] * math.sin(phi), z - front_drop * fr))
    def rad(phi):
        k = (phi / (2 * math.pi)) * lumps + ph[0] / 6.3
        bump = (0.5 + 0.5 * math.cos(2 * math.pi * k)) ** 0.7
        return tube * (0.78 + 0.38 * bump + 0.08 * math.sin(phi * 7 + ph[1]))
    rings = []
    for i in range(NP):
        phi = 2 * math.pi * i / NP; C = centre(phi); R = rad(phi)
        T = (centre(phi + .01) - centre(phi - .01)).normalized(); out = Vector((C.x, C.y - .05, 0)).normalized()
        up = T.cross(out).normalized()
        if up.z < 0: up = -up
        ring = []
        for j in range(NC):
            a = 2 * math.pi * j / NC; dirv = out * math.cos(a) * 1.15 + up * math.sin(a) * 0.85
            co = C + dirv * R
            co.z = max(co.z, C.z - R * 0.45)          # flat underside: it SITS on the shoulders, no sinking
            vv = bm.verts.new(co); vv[lg] = 0.5 + 0.3 * max(0, math.cos(a)) + 0.15 * max(0, math.sin(a))
            vv[lh] = (i / NP * lumps * 3) % 1; vv[ll] = lids[int(i / NP * lumps)]; ring.append(vv)
        rings.append(ring)
    for i in range(NP):
        A, B = rings[i], rings[(i + 1) % NP]
        for j in range(NC):
            bm.faces.new((A[j], A[(j + 1) % NC], B[(j + 1) % NC], B[j]))
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me)); _smooth(me, 80); o['lod'] = 1200
    out_objs = [assign(o, mat)]
    up = Vector((0, 0, 1))
    for row, (a0, a1) in enumerate(((.55, 1.25), (-.25, .35))):   # 2 rows of PUFFY tufts: on top, on the outer side
        for k in range(tufts):                          # short, wide, round, barely forked: clumps, not claws
            phi = 2 * math.pi * (k + .5 * row + rnd.uniform(-.25, .25)) / tufts; C = centre(phi); R = rad(phi)
            out = Vector((C.x, C.y - .05, 0)).normalized(); a = rnd.uniform(a0, a1)
            root = C + (out * math.cos(a) * 1.1 + up * math.sin(a) * .85) * R * .9
            L = tuft_len * rnd.uniform(.8, 1.15); side = out.cross(up) * rnd.uniform(-.3, .3)
            d = (out * math.cos(a - 1.3) + up * math.sin(a - 1.3)).normalized()      # tangent: over the ring
            tip = root + (d + side).normalized() * L
            mid = root.lerp(tip, .5) + (out * math.cos(a - .65) + up * math.sin(a - .65)) * .1
            out_objs.append(lock(f'{name}_t{row}_{k}', [root, mid, tip], rnd.uniform(.5, .64), mat, thick=.55, grooves=2,
                                 groove=.3, fork=.14, swell=.5, tip_w=.6, cup=.35, lod=lod, flat_root=False))
    return out_objs

def wide_hat(name, mat, band=None, brim=(1.5, 1.4), crown=(0.8, 0.76), crown_h=0.7, curl=0.3, dip=0.06, dent=0.14,
             pinch=0.08, z=4.97, tilt=(-7, 0, 0), thick=0.06, band_h=0.15, droop=0.0):
    """WIDE-BRIM HAT (cowboy / captain / pirate-hunter, RELL): brim with curled-up sides (curl) and a slight front /
    back dip, crown with a centre crease (dent) and front pinches, a band. droop: soft brim that falls all
    around (straw / travel hat, use curl 0). Sits on the head (z = crown base, head top is ~5.12); tilt in degrees
    (x<0 = brim down over the eyes). Returns [crown, brim, band?] -> ch.add('Head', 'hat', ...)."""
    hc = Vector((0, 0, 4.55)); rot = Vector(tilt)
    from mathutils import Euler
    E = Euler([math.radians(a) for a in rot]).to_matrix()
    place = lambda p: hc + E @ (p - hc)
    r0 = 1.0

    def B(v, u, off=0.0):                               # brim: v 0 inner -> 1 outer edge, u around
        phi = 2 * math.pi * u; ox, oy = math.cos(phi), math.sin(phi)
        R = r0 + (1 - r0) * 0 + v
        x = (crown[0] + (brim[0] - crown[0]) * v) * ox * .98; y = (crown[1] + (brim[1] - crown[1]) * v) * oy * .98
        zz = z + curl * abs(ox) ** 2.2 * v ** 2 - dip * abs(oy) ** 1.5 * v - droop * v ** 1.6
        return place(Vector((x, y, zz + off)))
    def C(v, u, off=0.0):                               # crown: v 0 base -> 1 top centre
        phi = 2 * math.pi * u; ox, oy = math.cos(phi), math.sin(phi)
        if v < .72:
            t = v / .72; rx, ry = crown[0] * (1 - .07 * t), crown[1] * (1 - .07 * t); zz = z + crown_h * .82 * t
        else:
            t = (v - .72) / .28; k = math.cos(t * math.pi / 2)
            rx, ry = crown[0] * .93 * k + .01, crown[1] * .93 * k + .01; zz = z + crown_h * (.82 + .18 * math.sin(t * math.pi / 2))
        p = Vector((rx * math.copysign(abs(ox) ** .8, ox), ry * math.copysign(abs(oy) ** .8, oy), zz))
        top = max(0.0, (v - .55) / .45)
        p.z -= dent * math.exp(-(p.x / (.3 * crown[0])) ** 2) * top          # centre crease front -> back
        if oy < 0:                                                            # two front pinches
            p.x -= math.copysign(pinch * top * max(0, -oy) * math.exp(-((abs(ox) - .5) / .3) ** 2), ox)
        p += Vector((ox, oy, 0)) * off
        return place(p)
    out = [_sheet(name + '_crown', mat, [(C, 0, 1, 0, 1, 18, 48)], thick=thick, lod=900),
           _sheet(name + '_brim', mat, [(B, 0, 1, 0, 1, 8, 64)], thick=thick, offset=0, lod=700)]
    if band:
        out.append(_sheet(name + '_band', band, [(lambda v, u: C(v, u, .025), 0, band_h / crown_h * .72 / .82, 0, 1, 2, 48)],
                          thick=.05, lod=300))
    return out

def sash_wrap(ch, name, mat, z0=-1.0, z1=-0.62, inflate=0.24, knot=0.35, tails=(1.0, 0.75), knot_mat=None):
    """WRAPPED SASH / OBI (RELL swordsmen): thick cloth band with horizontal wrap folds, a knot on the side
    (knot = x in studs, 0 = centre) and two hanging tails with folds. Put it over the coat join (coat_skirt top)."""
    c, s = R6['Torso']; zc = c[2] + (z0 + z1) / 2 * s[2] / 2; h = (z1 - z0) * s[2] / 2
    out = [cloth(ch, name, 'Torso', mat, inflate=inflate, z0=z0, z1=z1, bunch=1.0, bunch_h=h + .1, thick=.08, lod=900)]
    km = knot_mat or mat; fy = c[1] - s[1] / 2 - inflate - .06
    out.append(blob(name + '_knot', (knot, fy - .08, zc), (.22, .14, .2), km, subdiv=1, segs=12))
    for k, L in enumerate(tails):
        x0 = knot + (-.08 if k == 0 else .1)
        def T(v, u, x0=x0, L=L, k=k):
            w = .2 - .04 * v; x = x0 + (u - .5) * w * 2 + (.06 if k else -.04) * v
            return Vector((x, fy - .1 - .06 * v + .03 * math.sin(u * 6.3), zc - .1 - v * L))
        out.append(_sheet(f'{name}_tail{k}', mat, [(T, 0, 1, 0, 1, 8, 4)], thick=.05, lod=200))
    return out

# ------------------------------------------------------------------ armour
def face_plate(name, part, face, pts, mat, depth=0.08, lift=0.0, bevel=0.02, center=None, size=None, panel=0.0, panel_mat=None):
    """Extruded flat plate from a 2D polygon on a face of `part` (or of a custom box center/size).
    pts in -1..1 (u right on screen, v up). lift moves it off the surface (layering).
    panel: 0.1-0.25 -> adds a RAISED INNER PANEL (polygon shrunk by that fraction, on top of the plate): two-level
    sculpted armour whose step catches light and casts a thin shadow after the light bake. Returns a list then."""
    if panel:
        cx = sum(x for x, _ in pts) / len(pts); cy = sum(y for _, y in pts) / len(pts)
        inner = [(cx + (x - cx) * (1 - panel), cy + (y - cy) * (1 - panel)) for x, y in pts]
        return [face_plate(name, part, face, pts, mat, depth, lift, bevel, center, size),
                face_plate(name + '_pn', part, face, inner, panel_mat or mat, depth * .5, lift + depth, bevel, center, size)]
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
        b = o.modifiers.new('bev', 'BEVEL'); b.width = min(bevel, depth * .45); b.segments = 2; b.limit_method = 'ANGLE'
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

def hair_cap(name, mat, back_low=True, hairline=True):
    """Skull cap the clumps grow from (covers top/back/sides, leaves the face). hairline: thick front tuft so the
    forehead is never a bald band between the bangs and the cap."""
    out = [blob(name, HEAD_C + Vector((0, .07, .17)), (.69, .7, .56), mat, subdiv=1, segs=18)]
    if hairline:
        out.append(blob(name + '_front', HEAD_C + Vector((0, -.4, .47)), (.66, .3, .2), mat, subdiv=1, segs=14))
    if back_low:
        out.append(blob(name + '_nape', HEAD_C + Vector((0, .25, -.12)), (.66, .45, .5), mat, subdiv=1, segs=14))
    for o in out:  # mid-length colour (not the dark root): a cap painted in root colour looks like a beret
        a = o.data.attributes.get('grad') or o.data.attributes.new('grad', 'FLOAT', 'POINT')
        for d in a.data:
            d.value = 0.6
    return out

def spiky(name, mat, count=24, length=(0.45, 0.8), width=(0.4, 0.56), lift=0.6, back=0.45, seed=3, faceted=True):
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
