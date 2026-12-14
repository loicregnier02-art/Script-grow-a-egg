"""Goblin shaman (original, inspired by a manhwa-style reference) on the base R6.
Reads as: green wiry body, white pointed cowl-mask with dark spots, long hooked nose, long pointed ears, wild
purple mane to the thighs, shaggy torn brown pelt on the shoulders, skull + bone necklace, torn dusky loincloth
to the shins, rolled pink leg wraps, wrist wraps, a long gnarled staff in the right hand.
Run: python3 ../tools/goblin_face.py OUT/face.png ; blender -b --factory-startup -P example_goblin_shaman.py -- OUT"""
import sys, os, math, random
import bpy, bmesh
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon, blob, prim, limb, assign, _link
from rbx_r6kit import *
from rbx_character import strand, mane
from rbx_hair import hair_mat, hairdo

reset(); OUT = out_dir()
skin  = toon('skin', '#8e9a38', shade='#525e1a', light='#bcc660', ink=.3, rim=.2)
legsk = toon('legskin', '#6c7240', shade='#3c4220', light='#8e9458', ink=.3, rim=.15)
maskm = toon('mask', '#ece8de', shade='#a8a49a', light='#ffffff', ink=.45, rim=.3)
spot  = toon('spot', '#2a2622', ink=.2)
bone  = toon('bone', '#efe8d6', shade='#a89e86', light='#fffdf4', ink=.55, rim=.4)
hole  = toon('hole', '#18120e', ink=.1)
cord  = toon('cord', '#4a3624', ink=.3)
loin  = toon('loin', '#5c4a4c', shade='#342628', light='#7c686a', ink=.4, rim=.2)
wrap  = toon('wrap', '#a86a60', shade='#6a3c36', light='#cc8e82', ink=.4, rim=.25)
wood  = toon('wood', '#5e3e24', shade='#30200f', light='#86603c', ink=.5, rim=.25)
pelt  = hair_mat('fur_pelt', '#6e4c30', root='#2e1e12', tip='#9a744c', shine='#b89068', strands=.6, ring=.15)
hairm = hair_mat('hair', '#3c2a52', root='#140c1e', tip='#5e4680', shine='#8a76b0', strands=.55)
hairu = hair_mat('hair_under', '#2a1c3a', root='#0c0812', tip='#44325e', ring=.15)

ch = Character('GoblinShaman')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': legsk})
T = 'Torso'; f = -0.5; H = Vector((0, 0, 4.5))

# ---- bare wiry chest: pecs + collarbones as low relief (baked light paints the muscle)
ch.add(T, 'chest', [blob(f'pec{sx}', (.42 * sx, f + .005, 3.45), (.44, .05, .28), skin, rot=(0, 10 * sx, 0), subdiv=1, segs=16)
                    for sx in (1, -1)] +
       [blob(f'ab{i}', (0, f + .004, 2.95 - .22 * i), (.3, .035, .1), skin, subdiv=1, segs=12) for i in range(3)])

# ---- skull + bone necklace on a cord
def skull(name, c, s):
    c = Vector(c)
    return [blob(name + 'cr', c + Vector((0, 0, .02 * s)), (.2 * s, .14 * s, .18 * s), bone, subdiv=2, segs=16),
            rbox(name + 'jaw', c + Vector((0, -.01 * s, -.15 * s)), (.22 * s, .18 * s, .12 * s), bone, .04, 2),
            *[blob(name + f'eye{k}', c + Vector((k * .075 * s, -.12 * s, .0)), (.06 * s, .03 * s, .065 * s), hole, subdiv=1, segs=10)
              for k in (-1, 1)],
            blob(name + 'nose', c + Vector((0, -.135 * s, -.07 * s)), (.025 * s, .02 * s, .035 * s), hole, subdiv=1, segs=8),
            *[blob(name + f'th{k}', c + Vector((k * .045 * s, -.1 * s, -.17 * s)), (.016 * s, .012 * s, .03 * s), hole, subdiv=0, segs=6)
              for k in (-1, 0, 1)]]
neck = [strap(f'cord{i}', a, b, cord, w=.045, t=.04) for i, (a, b) in enumerate((
    ((.62, f - .02, 4.0), (.25, f - .05, 3.55)), ((-.62, f - .02, 4.0), (-.25, f - .05, 3.55)),
    ((.25, f - .05, 3.55), (0, f - .06, 3.25)), ((-.25, f - .05, 3.55), (0, f - .06, 3.25))))]
rnd = random.Random(4); bones = []
for i, (x, z, a) in enumerate(((.5, 3.85, 60), (-.5, 3.85, -60), (.33, 3.62, 35), (-.36, 3.6, -40), (.16, 3.38, 20),
                              (-.18, 3.36, -25), (.62, 3.3, 80), (-.6, 3.25, -75))):
    L = rnd.uniform(.16, .26)
    bones += [rbox(f'bone{i}', (x, f - .07, z), (.06, .05, L), bone, .025, 2, rot=(0, a, 0))]
ch.add(T, 'necklace', neck + bones + skull('sk1', (0, f - .1, 3.82), .8) + skull('sk2', (0, f - .12, 3.12), 1.25))

# ---- torn loincloth to the shins over a rolled waist band
ch.add(T, 'loin', coat_skirt('loin', loin, top=-.78, length=2.25, inflate=.16, flare=.42, open_front=.12, open_hem=.7,
                             slit=.45, slit_open=.25, folds=1.0, n_folds=6, tatter=.42, teeth=13, drape=.18, seed=9))
ch.add(T, 'waist', [ring('waist', T, -.86, loin, h=.16, inflate=.2)])

# ---- shaggy pelt on the shoulders: torn fur cape + lumpy fur stole
from rbx_hair import lock
def fringe(n=46, seed=3):
    """Shaggy pelt = many flat torn strips hanging from the shoulders (front left open so the chest shows)."""
    rr = random.Random(seed); out = []
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-.05, .05)          # 0 = +X (left), -pi/2 = front
        x, y = math.cos(a), math.sin(a)
        if y < -.35 and abs(x) < .62:                             # open front: bare chest
            continue
        rx, ry = 1.0 + .95 * abs(x) ** .7, .62 + .12 * abs(y)       # root ring: wide over the arms
        root = Vector((x * rx * .9, y * ry, 4.08 + rr.uniform(-.04, .04)))
        out_d = Vector((x * .9, y * 1.2, 0)).normalized()
        L = rr.uniform(.85, 1.35) * (1.25 if y > .3 else 1.0)
        pts = [root, root + out_d * .25 + Vector((0, 0, -.12)), root + out_d * .38 + Vector((0, 0, -L * .5)),
               root + out_d * (.42 + rr.uniform(0, .12)) + Vector((rr.uniform(-.06, .06), 0, -L))]
        out.append(lock(f'fur_cape{k}', pts, rr.uniform(.34, .46), pelt, thick=.28, grooves=2, groove=.4,
                        fork=rr.uniform(.2, .4), tip_w=.3, cup=.15, lod=120))
    return out
ch.add(T, 'fur_cape', fringe())
ch.add(T, 'fur_stole', fur_collar('fur_stole', pelt, radius=(1.16, .8), tube=.32, tufts=30, tuft_len=.5, front_drop=.6, seed=5))

for side, sx in (('Left', 1), ('Right', -1)):
    A = f'{side} Arm'
    ch.add(A, 'wrap', [cloth(ch, 'wr' + side, A, wrap, inflate=.035, z0=-.9, z1=-.55, bunch=.5, bunch_h=.35, thick=.04, lod=700),
                       ring('wrTop' + side, A, -.55, wrap, h=.06, inflate=.06)])
    # 3 claws per hand
    ch.add(A, 'claws', [prim('cone', f'claw{side}{k}', at(A, (k * .28, -.36, -1.08)), (.06, .06, .14), bone, rot=(15, 0, 0))
                        for k in (-1, 0, 1)])
    Lg = f'{side} Leg'
    ch.add(Lg, 'wrap', [cloth(ch, 'lw' + side, Lg, wrap, inflate=.1, z1=-.3, bunch=1.0, bunch_h=.75, puff=.06, thick=.06, lod=1200),
                        ring('lwTop' + side, Lg, -.3, wrap, h=.16, inflate=.15),
                        rbox('toe' + side, at(Lg, (0, -.5, -.88)), (1.04, .3, .24), wrap, .1, 2)])

# ---- staff in the right hand (rotates with the arm)
st = [limb('staff', [(-1.5, -.62, .15), (-1.52, -.64, 2.0), (-1.55, -.6, 4.2), (-1.5, -.66, 6.1)], [.085, .1, .095, .12], wood, subdiv=1),
      blob('staffKnot', (-1.5, -.66, 6.18), (.16, .14, .18), wood, subdiv=1, segs=12),
      ring('grip', 'Right Arm', -.93, wrap, h=.1, inflate=.06)]
st += [rbox(f'stWrap{i}', (-1.52, -.63, z), (.25, .25, .09), wrap, .04, 2) for i, z in enumerate((5.4, 5.55))]
ch.add('Right Arm', 'staff', st)

# ---- head: long hooked nose, long pointed ears, white pointed cowl-mask with spots, wild long mane
nose = limb('nose', [(0, -.58, 4.74), (0, -.8, 4.6), (0, -1.02, 4.38)], [.13, .08, .02], skin, subdiv=1)
ears = []
for sx in (1, -1):
    ears.append(strand(f'ear{sx}', [(sx * .6, -.1, 4.52), (sx * 1.0, -.08, 4.64), (sx * 1.4, -.05, 4.8), (sx * 1.75, -.02, 4.95)],
                       [.4, .34, .2, .02], skin, thickness=.22, up=(0, 1, 0)))
    ears += [blob(f'earSpot{sx}{k}', (sx * (1.0 + .3 * k), -.2 + .03 * k, 4.66 + .1 * k), (.05, .03, .035), spot, subdiv=1, segs=8) for k in (0, 1)]

def cowl():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1.0, location=(0, 0, 0))
    o = bpy.context.object; o.name = 'cowl'; me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        d = v.co.copy(); d.x *= .9; d.y *= .9; d.z *= .86
        t = max(0.0, d.z / .86)                                    # 0 at the equator -> 1 at the top
        d.z += .62 * t ** 3; d.y += .1 * t ** 3                   # pointed peak, leaning back
        d.x *= 1 - .55 * t ** 2; d.y *= 1 - .45 * t ** 2
        v.co = d
    # face opening (front, below the brow) and the open bottom (neck)
    kill = []
    for fc in bm.faces:
        c = fc.calc_center_median()
        if (c.z < .24 - .32 * max(0.0, 1 - abs(c.x) / .2) and c.y < -.2 and abs(c.x) < .7) or c.z < -.25 or (c.z < .0 and c.y < .1):
            kill.append(fc)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(me); bm.free(); o.location = H
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = .06; so.offset = 1
    bpy.ops.object.shade_smooth(); return assign(o, maskm)
cw = cowl()
def on_cowl(az, z, out=.03):          # point on the cowl surface (az 0 = front), same deformation as cowl()
    tt = max(0.0, z / .86); r = .9 * math.sqrt(max(0, 1 - (z / .86) ** 2)) + out
    x = r * math.sin(az) * (1 - .55 * tt ** 2); y = -r * math.cos(az) * (1 - .45 * tt ** 2) + .1 * tt ** 3
    return H + Vector((x, y, z + .62 * tt ** 3))
spots = [blob(f'mspot{i}', on_cowl(math.radians(az), z), (.11, .1, .05), spot, rot=(90 - 60 * z, 0, -az), subdiv=1, segs=8)
         for i, (az, z) in enumerate(((28, .32), (-30, .45), (10, .62), (-12, .78), (55, .2), (-62, .3), (85, .5), (-95, .62),
                                   (125, .3), (-135, .45), (180, .55), (160, .75), (-40, .68)))]
ch.add('Head', 'mask', [nose, cw, *spots, *ears])
ch.add('Head', 'hair', hairdo('hair', hairm, style='long', seed=8, length=2.1, volume=1.35, fringe=False, under=hairu, detail=.9))
ch.add('Head', 'mane', mane('mane', (0, .62, 4.35), (0, .5, -1), hairm, count=26, length=(2.4, 3.2), width=(.45, .7),
                            spread=(.75, .3), gravity=2.2, curl=.1, seed=6, center=(0, 0, 3.4)))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, max_tris=24000, face=face if os.path.exists(face) else None)
from rbx_blender import preview
hd = bpy.data.objects.get('Head')
if hd:
    preview(os.path.join(OUT, 'head'), target=hd, views=((0, 6), (35, 10), (90, 5)), res=(600, 600))
