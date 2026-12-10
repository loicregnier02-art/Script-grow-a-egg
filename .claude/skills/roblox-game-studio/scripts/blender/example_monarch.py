"""Example: "shadow monarch" hunter (original, dark-fantasy hunter look) on the base R6 — the 3D-CLOTH reference.
Long black coat that STANDS OFF the body: open front showing the shirt, folded lapels with purple lining,
lowered hood (big soft volume on the shoulders), sleeves with gravity folds + bunched cuffs, coat tails per leg
(flared, deep folds, move with the legs), pants bunching over boots, messy black hair. Light baked into the atlas.
Run: python3 ../tools/decals.py face OUT/face.png --eyes sharp --iris '#a06bff' --brows calm --mouth line
     blender -b --factory-startup -P example_monarch.py -- OUT"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *

reset(); OUT = out_dir()
skin  = toon('skin', '#efcfb4', ink=.2, rim=.1)
shirt = toon('shirt', '#454857', ink=.25, rim=.2)
coat  = toon('coat', '#2f3140', ink=.2, rim=.35)   # dark blue-grey reads as black once lit; folds are GEOMETRY
lining = toon('lining', '#4b2f7a', ink=.5, rim=.3)
pants = toon('pants', '#2c2e38', ink=.2, rim=.25)
boot  = toon('boot', '#25262d', ink=.3, rim=.5)
sole  = toon('sole', '#55565e', ink=.4, rim=.3)
hairm = toon('hair', '#262833', root='#0c0c12', grad='attr', sheen=.55, ink=.4, rim=0, ao=.3)

ch = Character('ShadowMonarch')
base_body(ch, {'Torso': shirt, 'Head': skin, 'arms': skin, 'legs': pants})
T = 'Torso'
ch.add(T, 'coat', [cloth(ch, 'coat', T, coat, inflate=.11, folds=.45, open_front=.55, thick=.07, puff=.03),
                   ring('shirtcol', T, .93, shirt, h=.16, inflate=.03)]
       + lapels('lapel', lining, gap=.55, width=.2, length=.95, lift=.12) + hood('hood', coat))
for side in ('Left', 'Right'):
    A, Lg = f'{side} Arm', f'{side} Leg'
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, coat, inflate=.11, z0=-.74, folds=.55, bunch=.8, bunch_h=.7,
                               flare=.07, dome=.07, thick=.07, seed=2 if side == 'Left' else 5),
                         ring('cuff' + side, A, -.72, lining, h=.12, inflate=.23)])
    ch.add(Lg, 'tails', cloth(ch, 'tail' + side, Lg, coat, inflate=.15, z0=-.3, folds=1.0, flare=.32, open_inner=True,
                              thick=.07, seed=3 if side == 'Left' else 9))
    ch.add(Lg, 'pants', cloth(ch, 'pnt' + side, Lg, pants, inflate=.06, z0=-.62, z1=-.1, bunch=1.0, bunch_h=.5, puff=.03))
    ch.add(Lg, 'boot', [cloth(ch, 'boot' + side, Lg, boot, inflate=.07, z1=-.6, bunch=.4, bunch_h=.3, thick=.06),
                        rbox('sole' + side, at(Lg, (0, -.1, -.97)), (1.16, 1.32, .12), sole, .04),
                        rbox('toe' + side, at(Lg, (0, -.6, -.86)), (1.08, .3, .3), boot, .12, 3)])
ch.add('Head', 'hair', hair_cap('cap', hairm) + spiky('spk', hairm, count=20, length=(.35, .6), width=(.42, .56),
       lift=.12, back=.75, seed=11) + bangs('bang', hairm, count=7, length=.6, width=.32, spread=.62)
       + flowing('nape', hairm, HEAD_C + Vector((0, .5, .15)), (0, .55, -1), count=9, length=(.55, .8), width=(.38, .48),
                 spread=(.55, .12), gravity=.3, sway=.1, wisps=0, seed=6))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
