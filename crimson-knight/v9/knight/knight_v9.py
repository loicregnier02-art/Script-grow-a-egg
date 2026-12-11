"""Chevalier écarlate v9 (original design inspired by the user's reference: red layered plates with GOLD trim on
every edge, gold spikes, violet star clasps, navy belt with a gem, curled red plume). roblox-game-studio kit:
plates built ON the base R6 (rbx_r6kit), light baked into 4+1 textures (Character.build).
Reference analysis: REF_ANALYSIS.md. Run: blender -b --factory-startup -P knight_v9.py -- OUT   (FAST=1: shape preview only)"""
import sys, os, math, random
sys.path.insert(0, os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender'))
import bpy
from mathutils import Vector
from rbx_blender import reset, out_dir, toon, preview
from rbx_r6kit import *
from rbx_character import rbox, cape, at
from rbx_hair import hair_mat, lock

reset(); OUT = out_dir(); FAST = os.environ.get('FAST')
armor  = toon('armor', '#880a1c', shade='#4e0610', light='#e2283f', line='#16040a', ink=.7, rim=.6)
deep   = toon('deep', '#4c0812', shade='#30040a', light='#6e1020', ink=.6, rim=.3)
gold   = toon('gold', '#e8b86a', shade='#a8743a', light='#fff2cc', line='#3a2008', ink=.5, rim=.6)
suit   = toon('suit', '#251b23', shade='#120a10', light='#3c2c38', ink=.4, rim=.15)
violet = toon('violet', '#5b7fa6', shade='#2e4a68', light='#cde2f4', ink=.5, rim=.6)   # steel-blue clasps (manhwa)
navy   = toon('navy', '#1e2040', shade='#0e1020', light='#363a6c', ink=.5, rim=.3)
capem  = toon('cape', '#640a18', shade='#36040c', light='#8e1222', ink=.35)
glow   = toon('glow', '#eef4ff', shade='#cfe0ff', light='#ffffff', ink=0, rim=0, ao=0, emit=1)
plume  = hair_mat('plume', '#b81c2a', root='#4a0410', tip='#e8404a', shine='#ff8f80', strands=.5, ring=.5)

ch = Character('CrimsonKnight')
base_body(ch, {'Torso': suit, 'Head': suit, 'arms': suit, 'legs': suit})

def grow(pts, k):
    cx = sum(x for x, _ in pts) / len(pts); cy = sum(y for _, y in pts) / len(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]

def trimmed(name, part, face, pts, depth=.08, lift=0.0, k=1.04, top=None, panel=0.0, **kw):
    """Red plate over a slightly bigger GOLD plate: the gold shows as a rim on every edge (the reference's look)."""
    gp = [(x, y - .07) for x, y in grow(pts, k)]          # gold mostly peeks out under the lower edge (reference)
    return [face_plate(name + '_gold', part, face, gp, gold, depth=depth * .8, lift=lift, **kw)] + \
        _l(face_plate(name, part, face, pts, top or armor, depth=depth, lift=lift + depth * .35, panel=panel, **kw))

def recolor(objs, keys, mat):
    from rbx_blender import assign
    for o in objs:
        if any(k in o.name for k in keys): assign(o, mat)
    return objs

def _l(x): return x if isinstance(x, list) else [x]

def star(cx, cy, r, r2=.35):
    return [(cx + math.sin(a) * (r if i % 2 == 0 else r * r2), cy + math.cos(a) * (r if i % 2 == 0 else r * r2) * 2)
            for i, a in enumerate(i * math.pi / 4 for i in range(8))]

def spike(name, base, direction, length, r, mat, n=6):
    d = Vector(direction).normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=0, depth=length, location=Vector(base) + d * length / 2)
    o = bpy.context.object; o.name = name
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    from rbx_blender import assign
    return assign(o, mat)

def shell_plate(name, loc, scale, tilt, mat):
    """Half-ellipsoid armour shell (pauldron layer), tilted outward about Y, with thickness."""
    import bmesh
    from rbx_blender import assign
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=1, location=loc)
    o = bpy.context.object; o.name = name
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05], context='VERTS'); bm.to_mesh(o.data); bm.free()
    o.scale = scale; o.rotation_euler = (0, math.radians(tilt), 0)
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = .07
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = .025; bv.segments = 2
    bpy.ops.object.shade_smooth()
    return assign(o, mat)

T = 'Torso'
# ---- cuirass: chest plate with sternum V and star clasps, then stacked chevrons down to the belt
chest = [(-.98, .98), (.98, .98), (.98, .42), (.16, .1), (0, -.02), (-.16, .1), (-.98, .42)]
ch.add(T, 'chest', trimmed('chest', T, 'front', chest, depth=.1, panel=.14)
       + [face_plate('sternum', T, 'front', chevron(.98, .34, .42, .17), gold, depth=.06, lift=.15),
          face_plate('keel', T, 'front', [(-.07, .55), (.07, .55), (.06, -.78), (0, -.86), (-.06, -.78)], armor, depth=.08, lift=.12)]
       + sum([[face_plate(f'clasp{s}_rim', T, 'front', star(.48 * s, .36, .22), gold, depth=.05, lift=.17),
               face_plate(f'clasp{s}', T, 'front', star(.48 * s, .36, .17), violet, depth=.05, lift=.21)] for s in (1, -1)], []))
for i, (y, w) in enumerate(((.02, .96), (-.27, .9), (-.54, .84))):
    ch.add(T, f'row{i}', trimmed(f'row{i}', T, 'front', chevron(y, w, .3, .19), depth=.08, lift=.02 + .02 * i))
for f in ('left', 'right'):
    ch.add(T, 'side' + f, trimmed('side' + f, T, f, shield(.8, .92, -.7, .45), depth=.06, panel=.2))
ch.add(T, 'back', trimmed('back', T, 'back', shield(.94, .96, -.5, .55), depth=.08, panel=.18)
       + trimmed('back2', T, 'back', chevron(-.58, .8, .22, .17), depth=.06))
# belt: navy band, segment studs, violet diamond gem with a gold setting
ch.add(T, 'belt', [ring('belt', T, -.9, navy, h=.22, inflate=.12)]
       + [rbox(f'bseg{i}', at(T, (x, -.62, -.9)), (.07, .04, .16), gold, .01, 1) for i, x in enumerate((-.8, -.45, .45, .8))]
       + [face_plate('gem_rim', T, 'front', [(0, -.62), (.2, -.9), (0, -1.18), (-.2, -.9)], gold, depth=.05, lift=.12),
          face_plate('gem', T, 'front', [(0, -.68), (.14, -.9), (0, -1.12), (-.14, -.9)], violet, depth=.05, lift=.16)])
ch.add(T, 'cape', cape('cape', capem, width=2.0, length=3.2, folds=6, tatter=.55, flare=.6, seed=4))
def _sink(objs, dz=-.25):                 # the kit mantle rests at head height: sink it onto the torso top (helm stays readable)
    for o in objs: o.location.z += dz
    return objs
ch.add(T, 'mantle', _sink(mantle('mantle', capem, length=.32, shoulder=(2.05, 1.06), sh_frac=.7, sh_drop=.2, open_front=1.25,
                          open_hem=1.5, flare=.1, folds=.5, n_folds=7, tatter=1.0, teeth=15, collar=.08, thick=.05, seed=9)))   # ragged mantle (manhwa)

# ---- arms: stacked pauldron plates with gold rims + gold spikes, feathered plates, bracers
for side, outer, sx in (('Left', 'left', 1), ('Right', 'right', -1)):
    A = f'{side} Arm'; c = at(A); objs = []
    for i in range(3):                    # stacked curved shells, each over a slightly bigger gold shell (rim)
        loc = Vector((c.x + sx * (.02 + .16 * i), 0, 4.02 - .27 * i)); k = 1.0 + .04 * i; tilt = -sx * (12 + 8 * i)
        objs += [shell_plate(f'pal{side}{i}_g', loc + Vector((sx * .01, 0, -.04)), (.86 * k + .012, .8 * k + .012, .5 * k), tilt, gold),
                 shell_plate(f'pal{side}{i}', loc, (.86 * k, .8 * k, .5 * k), tilt, armor if i != 1 else deep)]
    for k, (dx, dz, ang, L) in enumerate(((.2, .25, 14, .75), (.55, .15, 26, .66), (.85, -.05, 38, .58), (1.0, -.33, 50, .46), (-.15, .22, 6, .48))):
        a = math.radians(ang); objs.append(spike(f'spk{side}{k}', (c.x + sx * dx, 0.1 - .08 * k, 4.3 + dz),
                                                 (sx * math.sin(a), .1, math.cos(a)), L, .1, gold))
    ch.add(A, 'pauldron', objs)
    ch.add(A, 'plates', trimmed('armV' + side, A, outer, chevron(.3, .85, .3, .22), depth=.06, lift=.07)
           + trimmed('armV2' + side, A, outer, chevron(-.05, .8, .28, .2), depth=.05, lift=.07)
           + trimmed('armF' + side, A, 'front', chevron(.15, .78, .26, .2), depth=.05, lift=.07))
    ch.add(A, 'upper', band('upr' + side, A, -.3, .5, deep, inflate=.06) + [ring('uprRim' + side, A, -.3, gold, h=.05, inflate=.08)])
    ch.add(A, 'bracer', band('brc' + side, A, -.95, -.35, armor, inflate=.08)
           + [ring('brcRim' + side, A, -.36, gold, h=.06, inflate=.1)])

# ---- legs: tassets, gold knee chevron + spike, shin plates, sabatons
for side, outer, sx in (('Left', 'left', 1), ('Right', 'right', -1)):
    Lg = f'{side} Leg'
    ch.add(Lg, 'thigh', trimmed('thigh' + side, Lg, 'front', shield(.82, .96, .12, .6), depth=.07, panel=.2)
           + trimmed('calf' + side, Lg, outer, shield(.75, .9, -.2, .5), depth=.05)
           + [face_plate('knee' + side, Lg, 'front', chevron(.02, .86, .32, .24, up=True), gold, depth=.1, lift=.05),
              spike('kneeSpk' + side, at(Lg, (0, -.62, -.02)), (0, -.5, 1), .45, .1, gold)]
           + trimmed('shin' + side, Lg, 'front', [(-.8, -.28), (.8, -.28), (.8, -.62), (0, -.88), (-.8, -.62)], depth=.07, lift=.06))
    ch.add(Lg, 'greave', band('grv' + side, Lg, -.72, -.3, deep, inflate=.05))
    ch.add(Lg, 'sabaton', band('sab' + side, Lg, -1.0, -.7, deep, inflate=.06, notch='up', notch_mat=armor)
           + [rbox('toe' + side, at(Lg, (0, -.56, -.88)), (1.0, .3, .22), armor, .08, 2)])

# ---- head: angular helm with gold crest and brow V, glowing slits, curled plume
ch.add('Head', 'helm', recolor(angular_helm('helm', armor, suit, glow, crest=armor), ('horn', 'crest'), deep)
       + [face_plate('browV', 'Head', 'front', chevron(.62, .55, .4, .2), gold, depth=.05, lift=.09, center=HEAD_C, size=(1.34, 1.36, 1.32))])
ch.add('Head', 'eyes_glow', eye_slits('eye', glow, w=.42, tilt=.12))
ch.add('Head', 'fins', [spike('crestT', (0, -.15, 5.12), (0, -.15, 1), .62, .13, deep, n=4)]
       + [spike(f'fin{sx}{i}', (sx * .66, .05 + .25 * i, 4.95 - .22 * i), (sx * .45, .35, 1 - .25 * i), .5 - .1 * i, .1, deep, n=4)
          for sx in (1, -1) for i in range(3)])
rr = random.Random(9); locks = []
def bez3(p0, p1, p2, p3, n=18):
    return [(1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3 for t in (i / (n - 1) for i in range(n))]
for k in range(16):                       # manhwa plume: up from the helm top, a big arc back, falling down the back
    j = rr.uniform(-1, 1); s = rr.uniform(.85, 1.15)
    p0 = Vector((.1 * j, .25, 5.15)); p1 = Vector((.18 * j + .1, .1, 6.6 * s ** .2))
    p2 = Vector((.4 * j + .7, 1.9 * s, 6.9 * s ** .1)); p3 = Vector((.6 * j + 1.1, 2.4 + .4 * rr.random(), 1.6 - .9 * rr.random()))
    locks.append(lock(f'plume{k}', bez3(p0, p1, p2, p3, n=28), rr.uniform(.72, .95), plume, thick=.42, grooves=3, groove=.35, fork=.3, tip_w=.32, swell=.3))
for k in range(3):                        # thin strands whipping forward at the top (manhwa)
    j = rr.uniform(-1, 1)
    p0 = Vector((.08 * j, .4, 6.2)); p3 = Vector((.2 * j, -.55 - .3 * k, 6.75 - .25 * k))
    locks.append(lock(f'plumeF{k}', bez3(p0, Vector((.1 * j, .2, 6.9)), Vector((.15 * j, -.3, 7.0)), p3, n=16), .22, plume, thick=.4, grooves=2, fork=.2))
ch.add('Head', 'mane_plume', locks)

if FAST:
    preview(os.path.join(OUT, 'fast'), views=((5, 6), (90, 5)), res=(1000, 1000))
else:
    ch.build(OUT, atlas=1024, views=((20, 8), (160, 8), (-35, 8), (90, 5)))
