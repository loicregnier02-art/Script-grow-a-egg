"""Example: shonen brawler (original) on the base R6: faceted SPIKY hair, open gi jacket (V-neck shows skin),
wide baggy pants (big inflate + low hem), knotted sash with hanging ends, wrist wraps, sneakers.
Run: python3 ../tools/decals.py face OUT/face.png --eyes sharp --iris '#ff4040' --brows angry --mouth teeth --extra marks
     blender -b --factory-startup -P example_brawler.py -- OUT"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *

reset(); OUT = out_dir()
skin  = toon('skin', '#f0c79a', shade='#c48d60', light='#ffe0bd', ink=.2, rim=.1)
gi    = toon('gi', '#2f7a4c', shade='#174a2b', light='#4fa06c', folds=.8, fold_scale=3.5, ink=.6, rim=.2)
pantm = toon('pants', '#2a2f44', shade='#141726', light='#454c6a', folds=.9, fold_scale=4, ink=.6)
sash  = toon('sash', '#b83a5a', shade='#6e1830', light='#e2607e', folds=.6, ink=.5)
wrap  = toon('wrap', '#e9e4da', shade='#a9a397', light='#ffffff', folds=.5, fold_axis='X', fold_scale=6, ink=.5)
shoe  = toon('shoe', '#e0532a', shade='#8a2a10', light='#ff8a5a', ink=.6, rim=.4)
hairm = toon('hair', '#ff7aa8', shade='#b43a6a', light='#ffc2d8', root='#7a1a44', grad='attr', sheen=.5, ink=.4, rim=0, ao=.3)

ch = Character('Brawler')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pantm})
T = 'Torso'
ch.add(T, 'gi', [cloth(ch, 'gi', T, gi, inflate=.06),
                 face_plate('vneck', T, 'front', [(-.42, 1.02), (.42, 1.02), (0, -.15)], skin, depth=.02, lift=.065, bevel=0),
                 face_plate('lapelL', T, 'front', [(.42, 1.02), (.62, 1.02), (.08, -.25), (0, -.15)], gi, depth=.05, lift=.065),
                 face_plate('lapelR', T, 'front', [(-.62, 1.02), (-.42, 1.02), (0, -.15), (-.08, -.25)], gi, depth=.05, lift=.065)])
ch.add(T, 'sash', [ring('sash', T, -.72, sash, h=.3, inflate=.12),
                   face_plate('knot', T, 'front', [(-.2, -.55), (.25, -.6), (.2, -.9), (-.22, -.86)], sash, depth=.12, lift=.12),
                   face_plate('tail1', T, 'front', [(.05, -.85), (.28, -.86), (.42, -1.5), (.2, -1.55)], sash, depth=.06, lift=.13),
                   face_plate('tail2', T, 'front', [(-.2, -.85), (0, -.85), (-.05, -1.4), (-.28, -1.42)], sash, depth=.06, lift=.12)])
for side in ('Left', 'Right'):
    A = f'{side} Arm'; Lg = f'{side} Leg'
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, gi, inflate=.08, z0=.1), ring('wrap' + side, A, -.72, wrap, h=.42, inflate=.04)])
    ch.add(Lg, 'pants', [cloth(ch, 'pant' + side, Lg, pantm, inflate=.14, z0=-.82), ring('hem' + side, Lg, -.8, pantm, h=.12, inflate=.16)])
    ch.add(Lg, 'shoe', [cloth(ch, 'shoe' + side, Lg, shoe, inflate=.05, z1=-.82), rbox('sole' + side, at(Lg, (0, -.12, -.97)), (1.12, 1.3, .1), wrap, .03),
                        rbox('toe' + side, at(Lg, (0, -.55, -.88)), (1.05, .25, .24), shoe, .1, 2)])
ch.add('Head', 'hair', hair_cap('cap', hairm, back_low=False) + spiky('spk', hairm, count=30, length=(.45, .8), width=(.3, .44), lift=.9, back=.35, seed=8)
       + bangs('bang', hairm, count=4, length=.45, width=.34, spread=.45))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
