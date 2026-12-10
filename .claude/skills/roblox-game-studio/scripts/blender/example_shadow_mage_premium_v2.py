"""example_shadow_mage_premium_v2 (rbx_premium v2) : Mage d'ombre "premium", construit PAR-DESSUS l'avatar R6 de base (assets/r6_base.glb) avec les
générateurs premium réécrits (tools/rbx_premium.py) : manteau long à plis sculptés (2 pans riggés sur les jambes),
revers roulés, manches à plis de compression, capuche relevée (ouverture ovale + doublure + ourlet roulé + col
qui repose sur les épaules) ou baissée, cheveux en mèches qui épousent le crâne.
blender -b --factory-startup -P mage_premium.py -- OUT [up|down]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # rbx_blender, rbx_r6kit, rbx_character, rbx_premium live next to this file
import bpy, bmesh, shutil
from mathutils import Vector
from rbx_blender import reset, out_dir, toon, assign, _link
from rbx_r6kit import base_body, rbox
from rbx_character import Character
import rbx_premium as P

reset(); OUT = out_dir()
args = sys.argv[sys.argv.index('--') + 1:]
mode = args[1] if len(args) > 1 else 'up'
NAME = 'ShadowMage' if mode == 'up' else 'ShadowMage_HoodDown'

# ---------------------------------------------------------------- materials (cel-shading, couleurs lisibles)
coat  = toon('coat', '#233056', shade='#19224a', light='#41558a', line='#05070f', ink=.55, rim=.12, ao=.55)
coatl = toon('coat_trim', '#2c3a63', shade='#121a33', light='#4f64a0', line='#05070f', ink=.5, rim=.15)
lining= toon('lining', '#2e2245', shade='#160e24', light='#4a3870', line='#07030c', ink=.4, rim=0, ao=.7)
tee   = toon('tee', '#e8e8ee', shade='#9fa2b4', light='#ffffff', line='#2a2a36', ink=.35, rim=0)
skin  = toon('skin', '#f2c9a6', shade='#e2b28e', light='#f2c9a6', ink=0, rim=0, ao=.2)  # Roblox heads are flat-faceted: no light band
pants = toon('pants', '#1a1a22', shade='#0a0a0e', light='#2e2e3c', ink=.4, rim=0)
shoe  = toon('shoe', '#6a7084', shade='#3a3e4e', light='#9aa0b4', ink=.6, rim=.3)
sole  = toon('sole', '#f0f0f6', shade='#b8b8c8', light='#ffffff', ink=.4)
hair  = toon('hair', '#1a1a26', shade='#06060a', light='#40405c', root='#050508', grad='attr', sheen=.45, ink=.45, rim=0)
blade = toon('blade', '#b0122a', shade='#3a0410', light='#ff7a5a', ink=.6, rim=.6, metal=.6, rough=.3)
gold  = toon('gold', '#d4a03a', shade='#7a5212', light='#ffe08a', ink=.5, rim=.5, metal=.9, rough=.3)
grip  = toon('grip', '#3a2e28', shade='#1a1412', light='#5a4a40', ink=.5)

ch = Character(NAME)
base_body(ch, {'Torso': tee, 'Head': skin, 'arms': skin, 'legs': pants})

# ---------------------------------------------------------------- manteau
ch.add('Torso', 'coat', P.coat_torso('coat', coat, lining, folds=7, seed=3))
ch.add('Torso', 'lapels', P.lapels('lapel', coatl))
for leg, half in P.coat_skirt('skirt', coat, lining, folds=12, seed=7).items():
    ch.add(leg, 'coat_skirt', half)
for side in ('Left', 'Right'):
    ch.add(f'{side} Arm', 'sleeve', P.sleeve('sl' + side, f'{side} Arm', coat, lining, cuff=coatl,
                                              seed=11 if side == 'Left' else 12))

# ---------------------------------------------------------------- capuche + cheveux
if mode == 'up':
    hood = ch.add('Head', 'hood', P.hood_up('hood', coat, lining, trim=coatl))
    # calotte serrée (ne traverse pas la capuche) + frange dont les racines sont cachées sous le bord
    ch.add('Head', 'hair', [P.scalp_cap('cap', hair, R=0.645)]
           + P.fringe('fr', hair, count=9, seed=4, root_el=30, length=(0.30, 0.40), span=(-40, 40)) + P.side_locks('sd', hair))
    hair_objs = [o for part, piece, objs in ch.pieces if piece == 'hair' for o in objs]
    P.tuck_under(hair_objs, hood[0])  # coins de l'ouverture: crâne R6 carré vs capuche ronde
else:
    ch.add('Torso', 'hood', P.hood_down('hood', coat, lining))
    ch.add('Head', 'hair', P.hair_layered('hr', hair, count=28, seed=21))

# ---------------------------------------------------------------- baskets (sous le manteau)
for side in ('Left', 'Right'):
    ch.add(f'{side} Leg', 'shoe', P.sneaker('sh' + side, f'{side} Leg', shoe, sole, lace=sole))

# ---------------------------------------------------------------- dague dentelée (main droite)
def slab(name, pts, mat, x=0.0, t=0.06):
    bm = bmesh.new(); vs = [bm.verts.new((x - t / 2, a, b)) for a, b in pts]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=Vector((t, 0, 0)), verts=[g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = _link(bpy.data.objects.new(name, me))
    b = o.modifiers.new('bev', 'BEVEL'); b.width = .012; b.segments = 1; b.limit_method = 'ANGLE'
    return assign(o, mat)

hz, hx = 2.0, -1.5
ch.add('Right Arm', 'dagger', [
    rbox('grip', (hx, 0, hz - .02), (.12, .12, .44), grip, .03, 1),
    slab('guard', [(-.3, hz - .26), (.3, hz - .26), (.26, hz - .34), (.36, hz - .22), (.1, hz - .38), (-.1, hz - .38),
                   (-.36, hz - .22), (-.26, hz - .34)], gold, x=hx, t=.1),
    slab('blade', [(-.1, hz - .38), (.12, hz - .38), (.24, hz - .7), (.12, hz - .68), (.22, hz - 1.0), (.06, hz - .98),
                   (.12, hz - 1.3), (-.02, hz - 1.55), (-.14, hz - 1.2), (-.04, hz - 1.18), (-.16, hz - .86),
                   (-.06, hz - .84), (-.16, hz - .56)], blade, x=hx, t=.07)])

# ---------------------------------------------------------------- contrôle des intersections puis build
P.check_fit(ch, skip=('dagger',), report=os.path.join(OUT, f'{NAME}_fit.json'))
if mode == 'up':
    P.check_contained(hair_objs, hood[0], label='cheveux')
face = os.path.join(OUT, f'{NAME}_face.png')
src_face = os.environ.get('RBX_FACE', '')  # optional face PNG from tools/decals.py
if src_face and not os.path.exists(face) and os.path.exists(src_face):
    shutil.copy(src_face, face)
ch.build(OUT, atlas=2048, max_tris=19000, face=face if os.path.exists(face) else None,
         views=((25, 8), (155, 8), (90, 5), (0, 4)))
