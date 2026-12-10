"""Example: crimson shadow knight (original design, concept-art style) modelled ON the base R6.
Angular armour plates with gaps showing the black under-suit, angular helm with glowing slits, big flowing
plume, tattered cape, light baked into 4 atlases (Head/Torso/Arms/Legs). Run: blender -b --factory-startup -P example_knight.py -- OUT
In Roblox: import FBX, R6Rig.build(model, {textures = {Head=, Torso=, Arms=, Legs=}})."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *

reset(); OUT = out_dir()
suit  = toon('suit', '#2a1822', shade='#120a10', light='#40283a', ink=.4, rim=.15)
armor = toon('armor', '#a8102a', shade='#4a0412', light='#e3243e', line='#16040a', ink=.8, rim=.45)
dark  = toon('dark', '#3a0d18', shade='#16040a', light='#64182a', ink=.6, rim=.3)
plume = toon('plume', '#e01a2c', shade='#7a0614', light='#ff6b5e', root='#4a0410', grad='attr', sheen=.55, ink=.3, rim=0, ao=.35)
capem = toon('cape', '#8a0e20', ink=.3)
glow  = toon('glow', '#eef4ff', shade='#cfe0ff', light='#ffffff', ink=0, rim=0, ao=0, emit=1)

ch = Character('CrimsonKnight')
base_body(ch, {'Torso': suit, 'Head': suit, 'arms': suit, 'legs': suit})

# torso: chest V plate, abs chevrons, waist band with V, side plates, back plates
T = 'Torso'
ch.add(T, 'chest', [face_plate('chest', T, 'front', [(-.95, .96), (.95, .96), (.95, .38), (.12, -.02), (0, -.14), (-.12, -.02), (-.95, .38)], armor, depth=.1, panel=.16),
                    face_plate('abs1', T, 'front', chevron(-.2, .72, .22, .17), armor, depth=.07),
                    face_plate('abs2', T, 'front', chevron(-.47, .6, .2, .15), armor, depth=.07),
                    face_plate('waist', T, 'front', [(-1, -.7), (1, -.7), (1, -.96), (.16, -.96), (0, -1.12), (-.16, -.96), (-1, -.96)], dark, depth=.09),
                    face_plate('sideL', T, 'left', shield(.8, .9, -.75, .4), armor, depth=.06, panel=.22),
                    face_plate('sideR', T, 'right', shield(.8, .9, -.75, .4), armor, depth=.06, panel=.22),
                    face_plate('back', T, 'back', shield(.92, .95, -.55, .5), armor, depth=.08, panel=.2),
                    face_plate('back2', T, 'back', chevron(-.62, .7, .18, .16), armor, depth=.06)])
ch.add(T, 'cape', cape('cape', capem, width=2.0, length=3.4, folds=6, tatter=.45, flare=.7))

# arms: angular pauldron (top + outer face), mid chevrons, bracer with V notch
for side, outer in (('Left', 'left'), ('Right', 'right')):
    A = f'{side} Arm'
    ch.add(A, 'pauldron', band('pal' + side, A, .5, 1.0, armor, inflate=.1, notch='down', notch_mat=armor)
           + [face_plate('palTop' + side, A, 'top', [(-1.05, -1.05), (1.05, -1.05), (1.05, 1.05), (-1.05, 1.05)], armor, depth=.08, lift=.08),
              face_plate('palOut' + side, A, outer, shield(.95, 1.0, .1, .5), armor, depth=.06, lift=.1, panel=.22)])
    ch.add(A, 'plates', [face_plate('armV' + side, A, outer, chevron(.18, .85, .25, .2), armor, depth=.06),
                         face_plate('armV2' + side, A, 'front', chevron(.18, .8, .22, .18), armor, depth=.05)])
    ch.add(A, 'bracer', band('brc' + side, A, -.92, -.38, armor, inflate=.07, notch='up', notch_mat=dark))

# legs: thigh plate, knee chevron, shin plate, calf plate, sabaton
for side in ('Left', 'Right'):
    Lg = f'{side} Leg'
    ch.add(Lg, 'thigh', [face_plate('thigh' + side, Lg, 'front', shield(.8, .92, .15, .6), armor, depth=.07, panel=.2),
                         face_plate('knee' + side, Lg, 'front', chevron(.05, .85, .3, .22, up=True), armor, depth=.1),
                         face_plate('shin' + side, Lg, 'front', [(-.8, -.25), (.8, -.25), (.8, -.6), (0, -.85), (-.8, -.6)], armor, depth=.07),
                         face_plate('calfo' + side, Lg, 'left' if side == 'Left' else 'right', chevron(-.3, .8, .25, .2), armor, depth=.05)])
    ch.add(Lg, 'sabaton', band('sab' + side, Lg, -1.0, -.72, dark, inflate=.06, notch='up', notch_mat=armor))

# head: angular helm, glowing slits, plume flowing back and to the character's right
ch.add('Head', 'helm', angular_helm('helm', armor, dark, glow, crest=armor))
ch.add('Head', 'eyes_glow', eye_slits('eye', glow))
ch.add('Head', 'plume', flowing('plume', plume, HEAD_C + Vector((0, .3, .85)), (-.2, .9, .9), count=26, length=(2.6, 3.6),
                                width=(.5, .75), spread=(.28, .15), gravity=1.5, sway=-.6, wisps=.3, seed=11))
ch.build(OUT, atlas=1024)
