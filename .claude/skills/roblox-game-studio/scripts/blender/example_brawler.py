"""Example: shonen brawler (original) on the base R6: swept-back shonen hair (rbx_hair, broad grooved locks), open gi jacket (V-neck shows skin),
wide baggy pants (sculpted folds + bunching + puff), knotted sash with hanging ends, wrist wraps, sneakers.
Run: python3 ../tools/decals.py face OUT/face.png --eyes sharp --iris '#ff4040' --brows angry --mouth teeth --extra marks --hair '#ff7aa8' --skin '#f0c79a'
     blender -b --factory-startup -P example_brawler.py -- OUT"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *
from rbx_hair import hair_mat, hairdo

reset(); OUT = out_dir()
skin  = toon('skin', '#f0c79a', shade='#c48d60', light='#ffe0bd', ink=.2, rim=.1)
gi    = toon('gi', '#2f7a4c', ink=.25, rim=.25)
pantm = toon('pants', '#2f354c', ink=.25, rim=.2)
sash  = toon('sash', '#b83a5a', ink=.3)
wrap  = toon('wrap', '#e9e4da', folds=.5, fold_axis='X', fold_scale=6, ink=.4)
shoe  = toon('shoe', '#e0532a', shade='#8a2a10', light='#ff8a5a', ink=.6, rim=.4)
hairm = hair_mat('hair', '#ff7aa8', root='#7a1a44', tip='#ffb6cf', shine='#ffe0ec')

ch = Character('Brawler')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pantm})
T = 'Torso'
ch.add(T, 'gi', [cloth(ch, 'gi', T, gi, inflate=.08, folds=.4, puff=.03, flare=.05),
                 face_plate('vneck', T, 'front', [(-.42, 1.02), (.42, 1.02), (0, -.15)], skin, depth=.02, lift=.14, bevel=0),
                 face_plate('lapelL', T, 'front', [(.42, 1.02), (.62, 1.02), (.08, -.25), (0, -.15)], gi, depth=.05, lift=.15),
                 face_plate('lapelR', T, 'front', [(-.62, 1.02), (-.42, 1.02), (0, -.15), (-.08, -.25)], gi, depth=.05, lift=.15)])
ch.add(T, 'sash', [ring('sash', T, -.72, sash, h=.3, inflate=.2),
                   face_plate('knot', T, 'front', [(-.2, -.55), (.25, -.6), (.2, -.9), (-.22, -.86)], sash, depth=.12, lift=.2),
                   face_plate('tail1', T, 'front', [(.05, -.85), (.28, -.86), (.42, -1.5), (.2, -1.55)], sash, depth=.06, lift=.21),
                   face_plate('tail2', T, 'front', [(-.2, -.85), (0, -.85), (-.05, -1.4), (-.28, -1.42)], sash, depth=.06, lift=.2)])
for side in ('Left', 'Right'):
    A = f'{side} Arm'; Lg = f'{side} Leg'
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, gi, inflate=.1, z0=.1, folds=.5, flare=.06, dome=.06), ring('wrap' + side, A, -.72, wrap, h=.42, inflate=.04)])
    ch.add(Lg, 'pants', [cloth(ch, 'pant' + side, Lg, pantm, inflate=.14, z0=-.82, folds=.9, bunch=1.0, bunch_h=.6, puff=.12), ring('hem' + side, Lg, -.8, pantm, h=.12, inflate=.16)])
    ch.add(Lg, 'shoe', [cloth(ch, 'shoe' + side, Lg, shoe, inflate=.05, z1=-.82), rbox('sole' + side, at(Lg, (0, -.12, -.97)), (1.12, 1.3, .1), wrap, .03),
                        rbox('toe' + side, at(Lg, (0, -.55, -.88)), (1.05, .25, .24), shoe, .1, 2)])
ch.add('Head', 'hair', hairdo('hair', hairm, style='swept', seed=8))   # shonen volume, broad locks (no needle spikes)
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
