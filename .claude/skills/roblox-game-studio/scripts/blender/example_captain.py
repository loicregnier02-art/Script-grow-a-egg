"""Example: old sea captain brawler (original design) — R6 character WITHOUT armour: anime hair, big beard,
eyepatch, long coat with relief (lapels, collar, tails), puffy sleeves, sash belt, boots, face decal.
Run: python3 ../tools/decals.py face OUT/face.png --eyes angry --iris '#ffb02e' --brows thick --mouth teeth --extra patch_right,scar
     blender -b --factory-startup -P example_captain.py -- OUT
In Roblox: import FBX, TextureID = atlas, Decal(face.png, Face=Front) on Head, then R6Rig.build(model)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, painted
from rbx_character import *

reset(); OUT = out_dir()
skin  = painted('skin', '#f2b98c', '#b9764e', ao=.5)
shirt = painted('shirt', '#f4efe6', '#a99f92', ao=.6, lines=.1)
coatm = painted('coat', '#2d3f8f', '#101a45', ao=.65, edge=.25, lines=.12)
trim  = painted('trim', '#ffd56a', '#9a5f10', ao=.5, edge=.6, metal=.8, rough=.3)
sash  = painted('sash', '#d4283b', '#5c0815', ao=.6, lines=.2)
pants = painted('pants', '#3b3036', '#17121a', ao=.6)
boot  = painted('boot', '#5a3620', '#24130a', ao=.6, edge=.3)
hairm = painted('hair', '#f4f4f8', '#8d8fa3', grad='attr', ao=.45, lines=.3, noise=.08)
patch = painted('patch', '#1c1a1f', '#08070a', ao=.4)

ch = Character('SeaCaptain')
ch.body(torso=shirt, arms=skin, legs=pants, head=skin)
ch.add('Torso', 'coat', coat('coat', coatm, trim=trim, length=1.1))
ch.add('Torso', 'sash', belt('sash', sash, buckle=trim, z=-.8, h=.34, pad=.12))
for side in ('Left', 'Right'):
    ch.add(f'{side} Arm', 'sleeve', sleeve('slv' + side, f'{side} Arm', coatm, cuff=trim, z0=-.35))
ch.add('Left Leg', 'boot', [o for o in boots(boot, sole=patch) if o.name.startswith('L')])
ch.add('Right Leg', 'boot', [o for o in boots(boot, sole=patch) if o.name.startswith('R')])
ch.add('Head', 'hair', hair('hair', hairm, style='swept', length=.9))
ch.add('Head', 'beard', beard('beard', hairm, length=1.0))
ch.add('Head', 'eyepatch', eyepatch(patch, 'Right'))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
