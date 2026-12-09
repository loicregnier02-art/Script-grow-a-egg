"""Example: crimson shadow knight (original design) — R6 character with relief armour, flowing plume,
cape and glowing eyes. Run: blender -b --factory-startup -P example_knight.py -- out/knight
Output: CrimsonKnight.fbx (named MeshParts), CrimsonKnight_atlas.png, previews.
In Roblox: import FBX as a Model, ColorMap/TextureID = atlas on every MeshPart, then R6Rig.build(model)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, painted
from rbx_character import *

reset(); OUT = out_dir()
under = painted('under', '#2b2229', '#120d12', ao=.6)
armor = painted('armor', '#d3243a', '#5c0815', ao=.7, edge=.45, rough=.35, metal=.6, mid='#a3132a')
dark  = painted('dark', '#45404c', '#15131a', ao=.6, edge=.5, metal=.7)
gold  = painted('gold', '#ffd56a', '#9a5f10', ao=.5, edge=.6, metal=.9, rough=.3)
plume = painted('plume', '#ff5a3d', '#4a0410', grad='attr', mid='#d11c2c', lines=.35, ao=.45, noise=.1)
cloth = painted('cape', '#9c1626', '#33060d', ao=.6, lines=.15)
eyes  = painted('eyes', '#f0d8ff', '#b46bff', ao=0, emit=1)

ch = Character('CrimsonKnight')
ch.body(torso=under, arms=under, legs=under, head=dark)

# torso: chest plate with gold trim + recessed panel, abdominal lames, gorget, back plate, belt
ch.add('Torso', 'chest', plate('chest', at('Torso', (0, -.56, .32)), (1.9, .22, 1.2), armor, trim=gold, inset=.22, inner=armor))
ch.add('Torso', 'abs', [rbox(f'lame{i}', at('Torso', (0, -.54, -.22 - .24 * i)), (1.6 - .1 * i, .16, .2), armor, .05) for i in range(2)])
ch.add('Torso', 'gorget', rbox('gorget', at('Torso', (0, 0, 1.02)), (1.35, 1.15, .32), dark, .1))
ch.add('Torso', 'back', plate('back', at('Torso', (0, .56, .2)), (1.9, .2, 1.4), armor, trim=gold))
ch.add('Torso', 'belt', belt('belt', dark, buckle=gold, z=-.86))
ch.add('Torso', 'cape', cape('cape', cloth, width=2.0, length=3.1, folds=5, tatter=.35))

# shoulders + arms
for side in ('Left', 'Right'):
    ch.add(f'{side} Arm', 'pauldron', pauldron(side, armor, trim=gold, layers=3, size=1.05, spikes_mat=dark))
    ch.add(f'{side} Arm', 'vambrace', shell('vamb' + side, f'{side} Arm', armor, z0=-.75, z1=.15, trim=gold))
    ch.add(f'{side} Arm', 'gauntlet', rbox('gaunt' + side, at(f'{side} Arm', (0, 0, -.84)), (1.14, 1.14, .36), dark, .1))
# legs: tasset, greave, knee cop, sabaton
for side, sx in (('Left', 1), ('Right', -1)):
    leg = f'{side} Leg'
    ch.add(leg, 'tasset', plate('tas' + side, at(leg, (.06 * sx, -.48, .62)), (1.0, .12, .72), armor, trim=gold, rot=(10, 0, 0)))
    ch.add(leg, 'greave', shell('greave' + side, leg, armor, z0=-1, z1=-.05, trim=gold))
    ch.add(leg, 'knee', plate('knee' + side, at(leg, (0, -.58, -.05)), (.62, .14, .5), armor, trim=gold, rot=(-8, 0, 0)))
    ch.add(leg, 'sabaton', rbox('sab' + side, at(leg, (0, -.22, -.92)), (1.12, 1.5, .26), dark, .1))

# head: great-helm, glowing eye slits, flowing plume of hair-like locks
ch.add('Head', 'helmet', helmet('helm', armor, trim=gold, visor=dark))
ch.add('Head', 'eyes_glow', [rbox(f'eye{s}', at('Head', (.3 * s, -.79, .14)), (.34, .05, .09), eyes, .02, 1, rot=(0, 14 * s, 0)) for s in (1, -1)])
ch.add('Head', 'plume', mane('plume', at('Head', (0, .3, .8)), (0, 1, .9), plume, count=42, length=(2.0, 3.0),
                             width=(.5, .75), spread=(.32, .14), gravity=1.6, curl=.15, center=at('Head', (0, 0, -.3))))
ch.build(OUT, atlas=1024)
