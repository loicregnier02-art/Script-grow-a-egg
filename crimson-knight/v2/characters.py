"""Personnages originaux de la cinématique, construits avec le kit rbx_character (relief + atlas + MeshParts R6).
blender -b --factory-startup -P characters.py -- OUT knight|mage
-> OUT/<Nom>.fbx, <Nom>_atlas.png, previews. Dans Roblox : import FBX -> R6Rig.build(model, {texture=atlas})."""
import sys, os
KIT = os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender')
sys.path.insert(0, KIT)
from mathutils import Vector
from rbx_blender import reset, out_dir, painted, limb
from rbx_character import *

reset(); OUT = out_dir()
who = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else 'knight'

if who == 'knight':
    # Chevalier Écarlate : armure rouge à liserés or noirci, cornes, yeux violets, gemme d'ombre, panache, cape
    under = painted('under', '#2b2229', '#110c11', ao=.6)
    armor = painted('armor', '#d8263d', '#560714', ao=.7, edge=.5, rough=.35, metal=.6, mid='#a3132a')
    dark = painted('dark', '#3b3541', '#0f0d13', ao=.6, edge=.5, metal=.7)
    trim = painted('trim', '#e9b45a', '#6e3a0c', ao=.5, edge=.6, metal=.9, rough=.3)
    horn = painted('horn', '#2a2430', '#050307', ao=.4, edge=.6, metal=.5, rough=.25)
    plume = painted('plume', '#ff5a3d', '#4a0410', grad='attr', mid='#d11c2c', lines=.35, ao=.45, noise=.1)
    cloth = painted('cape', '#8f1424', '#2a040a', ao=.6, lines=.15)
    eyes = painted('eyes', '#f3e6ff', '#a35cff', ao=0, emit=1)
    gem = painted('gem', '#d9b3ff', '#7a2cff', ao=0, emit=1)

    ch = Character('CrimsonKnight')
    ch.body(torso=under, arms=under, legs=under, head=dark)
    ch.add('Torso', 'chest', plate('chest', at('Torso', (0, -.56, .32)), (1.9, .22, 1.2), armor, trim=trim, inset=.22, inner=armor))
    ch.add('Torso', 'abs', [rbox(f'lame{i}', at('Torso', (0, -.54, -.22 - .24 * i)), (1.6 - .1 * i, .16, .2), armor, .05) for i in range(2)])
    ch.add('Torso', 'gorget', rbox('gorget', at('Torso', (0, 0, 1.02)), (1.35, 1.15, .32), dark, .1))
    ch.add('Torso', 'back', plate('back', at('Torso', (0, .56, .2)), (1.9, .2, 1.4), armor, trim=trim))
    ch.add('Torso', 'belt', belt('belt', dark, buckle=trim, z=-.86))
    ch.add('Torso', 'gem_glow', rbox('gem', at('Torso', (0, -.66, -.86)), (.22, .1, .22), gem, .05, 1, rot=(0, 45, 0)))
    ch.add('Torso', 'cape', cape('cape', cloth, width=2.1, length=3.3, folds=6, tatter=.45))
    for side in ('Left', 'Right'):
        ch.add(f'{side} Arm', 'pauldron', pauldron(side, armor, trim=trim, layers=3, size=1.1, spikes_mat=horn))
        ch.add(f'{side} Arm', 'vambrace', shell('vamb' + side, f'{side} Arm', armor, z0=-.75, z1=.15, trim=trim))
        ch.add(f'{side} Arm', 'gauntlet', rbox('gaunt' + side, at(f'{side} Arm', (0, 0, -.84)), (1.14, 1.14, .36), dark, .1))
    for side, sx in (('Left', 1), ('Right', -1)):
        leg = f'{side} Leg'
        ch.add(leg, 'tasset', plate('tas' + side, at(leg, (.06 * sx, -.48, .62)), (1.0, .12, .72), armor, trim=trim, rot=(10, 0, 0)))
        ch.add(leg, 'greave', shell('greave' + side, leg, armor, z0=-1, z1=-.05, trim=trim))
        ch.add(leg, 'knee', plate('knee' + side, at(leg, (0, -.58, -.05)), (.62, .14, .5), armor, trim=trim, rot=(-8, 0, 0)))
        ch.add(leg, 'sabaton', rbox('sab' + side, at(leg, (0, -.22, -.92)), (1.12, 1.5, .26), dark, .1))
    ch.add('Head', 'helmet', helmet('helm', armor, trim=trim, visor=dark))
    ch.add('Head', 'eyes_glow', [rbox(f'eye{s}', at('Head', (.3 * s, -.79, .14)), (.36, .05, .09), eyes, .02, 1, rot=(0, 16 * s, 0))
                                 for s in (1, -1)])
    # cornes recourbées (signature du perso) : tubes épais effilés, pas des fils
    ch.add('Head', 'horns', [limb(f'horn{s}', [at('Head', p) for p in ((.62 * s, -.05, .25), (.98 * s, .05, .62), (1.08 * s, .3, 1.1), (.88 * s, .62, 1.42))],
                                  [.2, .16, .1, .03], horn) for s in (1, -1)])
    ch.add('Head', 'plume', mane('plume', at('Head', (0, .3, .82)), (0, 1, .9), plume, count=44, length=(2.2, 3.3),
                                 width=(.5, .78), spread=(.32, .14), gravity=1.6, curl=.15, center=at('Head', (0, 0, -.3))))
    ch.build(OUT, atlas=1024)

else:
    # Mage d'ombre : manteau long à capuche, liserés or, manches à revers, bottes, ombre sous la capuche
    coatm = painted('coat', '#40357a', '#0d0a1c', ao=.65, lines=.15, mid='#261f4a')
    inner = painted('inner', '#161320', '#060509', ao=.6)
    trim = painted('trim', '#f0c46a', '#7a4a10', ao=.5, edge=.6, metal=.9, rough=.3)
    leather = painted('leather', '#4a3326', '#1a100b', ao=.6, edge=.3)
    shade = painted('shade', '#050308', '#000000', ao=0)
    eyes = painted('eyes', '#efe2ff', '#9b5cff', ao=0, emit=1)
    rune = painted('rune', '#d9b3ff', '#7a2cff', ao=0, emit=1)

    ch = Character('ShadowMage')
    ch.body(torso=inner, arms=coatm, legs=inner, head=shade)
    ch.add('Torso', 'coat', coat('coat', coatm, trim=trim, length=1.6, open_front=True, collar=True))
    ch.add('Torso', 'belt', belt('belt', leather, buckle=trim, z=-.8, pouches=2, pouch_mat=leather, pad=.1))
    ch.add('Torso', 'rune_glow', rbox('rune', at('Torso', (0, -.66, .55)), (.2, .06, .2), rune, .04, 1, rot=(0, 45, 0)))
    for side in ('Left', 'Right'):
        ch.add(f'{side} Arm', 'sleeve', sleeve('sl' + side, f'{side} Arm', coatm, cuff=trim, z0=-.45, z1=1.0))
        ch.add(f'{side} Arm', 'glove', rbox('gl' + side, at(f'{side} Arm', (0, 0, -.82)), (1.08, 1.08, .4), leather, .12))
    ch.add('Torso', 'boots', boots(leather, sole=inner, height=.9))
    # capuche : coque arrondie qui dépasse de la tête + pointe tombante + bord or ; visage dans l'ombre
    hc = at('Head')
    ch.add('Head', 'hood', [rbox('hood', hc + Vector((0, .1, .08)), (1.55, 1.5, 1.5), coatm, .4, 4),
                            rbox('hood_tip', hc + Vector((0, .72, .3)), (.8, .6, .8), coatm, .3, 3, rot=(-35, 0, 0)),
                            rbox('rim_top', hc + Vector((0, -.66, .66)), (1.5, .14, .16), trim, .06, 2),
                            rbox('rim_l', hc + Vector((.7, -.66, -.02)), (.14, .14, 1.36), trim, .06, 2),
                            rbox('rim_r', hc + Vector((-.7, -.66, -.02)), (.14, .14, 1.36), trim, .06, 2)])
    ch.add('Head', 'eyes_glow', [rbox(f'eye{s}', at('Head', (.26 * s, -.66, .06)), (.28, .04, .08), eyes, .02, 1, rot=(0, -10 * s, 0))
                                 for s in (1, -1)])
    ch.add('Torso', 'cape', cape('mcape', coatm, width=2.0, length=2.6, folds=5, tatter=.2))
    ch.build(OUT, atlas=1024)
