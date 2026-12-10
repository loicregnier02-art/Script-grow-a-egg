"""Example: pirate captain (reference-style R6 avatar) modelled ON the base R6 with CLOTHES AS SHELLS:
olive jacket + sleeves (cloth), cuffs/collar (ring), buttons, red shoulder scarf, suspenders with metal V buckles,
pouch belt, pants + boots, shoulder-length messy hair, full beard, metal eyepatch, cel-shaded folds.
Run: python3 ../tools/decals.py face OUT/face.png --eyes angry --iris '#e8d23a' --brows thick --mouth line --extra patch_right
     blender -b --factory-startup -P example_captain.py -- OUT
In Roblox: import FBX, TextureID = atlas, Decal(face.png, Face=Front) on Head, then R6Rig.build(model)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *

reset(); OUT = out_dir()
skin   = toon('skin', '#d99a6c', shade='#a8673f', light='#f2b88a', ink=.2, rim=.1)
jacket = toon('jacket', '#5f6a3a', shade='#353d1f', light='#808c50', folds=.8, fold_scale=3.2, ink=.6, rim=.2)
cuffs  = toon('cuffs', '#b9b6ad', shade='#7d7a72', light='#dcd9d0', folds=.4, ink=.5)
scarfm = toon('scarf', '#c8202a', shade='#7a0c14', light='#ee4a44', folds=.7, fold_scale=2.5, ink=.5)
gold   = toon('gold', '#e0a92a', shade='#8a5a10', light='#ffe08a', ink=.5, rim=.5)
leather= toon('leather', '#6b4024', shade='#3a2010', light='#8f5a34', ink=.6, rim=.3)
metal  = toon('metal', '#a9adb5', shade='#5d626b', light='#e6e9ee', ink=.6, rim=.6)
pants  = toon('pants', '#3d3a3c', shade='#1f1d1f', light='#57534f', folds=.7, fold_scale=3, ink=.5)
boot   = toon('boot', '#3a2518', shade='#1c110a', light='#5a3a26', ink=.6, rim=.3)
hairm  = toon('hair', '#c8732a', shade='#7a3c12', light='#eea050', root='#5a2a0c', grad='attr', sheen=.5, ink=.3, rim=0, ao=.35)

ch = Character('PirateCaptain')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pants})
T = 'Torso'
ch.add(T, 'jacket', [cloth(ch, 'jacket', T, jacket, inflate=.05), ring('collar', T, .95, cuffs, h=.16, inflate=.1)]
       + buttons('btn', T, gold, n=4, z=(.55, -.45)))
ch.add(T, 'scarf', scarf('scarf', scarfm, drape=.6))
for sx, side in ((1, 'L'), (-1, 'R')):  # suspenders with metal V buckles
    ch.add(T, 'susp' + side, [strap('susp' + side, at(T, (.55 * sx, -.58, .95)), at(T, (.5 * sx, -.58, -.7)), leather, w=.2),
                              face_plate('buckle' + side, T, 'front', chevron(.2, .16 if sx > 0 else .16, .12, .07), metal, depth=.06, lift=.06,
                                         center=at(T, (.5 * sx, 0, 0)), size=(.5, 1.0, 1.0))])
ch.add(T, 'belt', pouch_belt('belt', boot, leather, buckle=metal, z=-.78, n=7))
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, jacket, inflate=.06, z0=-.62), ring('cuff' + side, A, -.62, cuffs, h=.22, inflate=.09),
                         rbox('epaul' + side, at(A, (0, 0, .97)), (1.16, 1.16, .12), gold, .04, 2)])
    Lg = f'{side} Leg'
    ch.add(Lg, 'boot', [cloth(ch, 'boot' + side, Lg, boot, inflate=.06, z1=-.35), ring('bootTop' + side, Lg, -.35, boot, h=.16, inflate=.1),
                        rbox('toe' + side, at(Lg, (0, -.52, -.86)), (1.08, .3, .28), boot, .1, 2)])
ch.add('Head', 'hair', hair_cap('cap', hairm)
       + flowing('locks', hairm, HEAD_C + Vector((0, .2, .45)), (0, .4, -1), count=16, length=(1.0, 1.4), width=(.38, .5),
                 spread=(.55, .1), gravity=.4, sway=.2, wisps=.2, seed=3)
       + flowing('sideL', hairm, HEAD_C + Vector((.5, -.05, .35)), (.25, .05, -1), count=5, length=(.9, 1.2), width=(.38, .48),
                 spread=(.12, .15), gravity=.2, sway=.15, wisps=0, seed=4)
       + flowing('sideR', hairm, HEAD_C + Vector((-.5, -.05, .35)), (-.25, .05, -1), count=5, length=(.9, 1.2), width=(.38, .48),
                 spread=(.12, .15), gravity=.2, sway=-.15, wisps=0, seed=5)
       + bangs('bang', hairm, count=5, length=.55, width=.36, spread=.55, faceted=False))
ch.add('Head', 'beard', beard('beard', hairm, length=.75, count=14))
ch.add('Head', 'eyepatch', [face_plate('patch', 'Head', 'front', [(-.75, .45), (-.1, .42), (-.05, -.05), (-.4, -.25), (-.8, 0)], metal, depth=.06, lift=.02, bevel=.025),
                            rbox('patchband', HEAD_C + Vector((0, 0, .18)), (1.3, 1.3, .07), leather, .03, 1, rot=(0, 14, 0))])
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
