"""Example: old sailor / elder swordsman (original, RELL-Seas-like island NPC) on the base R6 — the HAIR reference.
White hair combed straight back flat on the skull, gathered at the nape in a leather tie + ponytail, long full beard
and moustache (rbx_hair locks: grooves, forked tips, painted strands). Olive shirt with a deep V and rope lacing,
oversized PUFFY sleeves that overhang the arms, studded leather bracers, leather corset with criss-cross lacing,
knotted sash with hanging tails, baggy pants, boots. Light baked: every layer stands off the one under it.
Run: python3 ../tools/decals.py face OUT/face.png --eyes tired --iris '#5a4a3a' --brows thick --mouth line --extra scar --hair '#dcd5c2' --skin '#b98058'
     blender -b --factory-startup -P example_elder.py -- OUT
In Roblox: import FBX, R6Rig.build(model, {textures = {Head=, Torso=, Arms=, Legs=, Hair=}}) with the 5 PNGs,
Decal(face.png, Face=Front) on Head."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *
from rbx_hair import hair_mat, hairdo, beard_locks

reset(); OUT = out_dir()
skin    = toon('skin', '#b98058', shade='#8a5634', light='#dca27a', ink=.2, rim=.1)
shirt   = toon('shirt', '#6b7428', ink=.25, rim=.25)
leather = toon('leather', '#5a3a26', shade='#2e1c10', light='#7e5638', ink=.55, rim=.3)
rope    = toon('rope', '#d8cba6', shade='#9a8c68', light='#f2e8c8', ink=.4)
sash    = toon('sash', '#c9bfa6', ink=.25, rim=.2)
stud    = toon('stud', '#c9c4b8', shade='#6e6a62', light='#f4f2ec', ink=.6, rim=.6)
pants   = toon('pants', '#5a5248', ink=.25)
boot    = toon('boot', '#33241a', shade='#1a120c', light='#4e3828', ink=.6, rim=.3)
hairm   = hair_mat('hair', '#dcd5c2', root='#8e8674', tip='#f6f1e4', shine='#ffffff', strands=.5)
hairu   = hair_mat('hair_under', '#bdb49c', root='#7a725f', tip='#dcd5c2', ring=.2)

ch = Character('ElderSailor')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pants})
T = 'Torso'; f = -0.5                                   # torso front face (y)
ch.add(T, 'shirt', [cloth(ch, 'shirt', T, shirt, inflate=.1, folds=.4, puff=.04, flare=.05, open_front=.32, thick=.06),
                    *lapels('collar', shirt, gap=.32, width=.2, length=.55, lift=.14)])
# rope lacing across the V-neck (3 crosses) and a rope cord round the neck
for i, z in enumerate((.75, .5, .25)):
    ch.add(T, f'lace{i}', [strap(f'laceA{i}', at(T, (-.2, f - .17, z + .1)), at(T, (.2, f - .17, z - .12)), rope, w=.06, t=.05),
                           strap(f'laceB{i}', at(T, (.2, f - .17, z + .1)), at(T, (-.2, f - .17, z - .12)), rope, w=.06, t=.05)])
# leather corset over the shirt (lower torso) with criss-cross lacing
ch.add(T, 'corset', [cloth(ch, 'corset', T, leather, inflate=.19, z0=-.95, z1=-.12, folds=.15, thick=.07),
                     ring('corsetTop', T, -.12, leather, h=.1, inflate=.21)])
for i, z in enumerate((-.25, -.5)):
    ch.add(T, f'cl{i}', [strap(f'clA{i}', at(T, (-.18, f - .3, z + .1)), at(T, (.18, f - .3, z - .1)), rope, w=.06, t=.05),
                         strap(f'clB{i}', at(T, (.18, f - .3, z + .1)), at(T, (-.18, f - .3, z - .1)), rope, w=.06, t=.05)])
# knotted sash + hanging tails
ch.add(T, 'sash', [ring('sash', T, -.9, sash, h=.3, inflate=.25),
                   rbox('knot', at(T, (.12, f - .33, -.88)), (.3, .16, .26), sash, .08, 2),
                   strap('tailA', at(T, (.08, f - .34, -.95)), at(T, (.0, f - .36, -1.65)), sash, w=.2, t=.05),
                   strap('tailB', at(T, (.2, f - .34, -.95)), at(T, (.28, f - .35, -1.5)), sash, w=.17, t=.05)])
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    # oversized puffy sleeve that overhangs the arm, studded leather bracer below it
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, shirt, inflate=.17, z0=-.28, folds=.5, bunch=.45, bunch_h=.5, puff=.2,
                               flare=.06, dome=.08, thick=.06),
                         cloth(ch, 'brc' + side, A, leather, inflate=.12, z0=-.92, z1=-.36, bunch=.2, thick=.06, lod=1000),
                         ring('brcTop' + side, A, -.36, leather, h=.09, inflate=.15),
                         *buttons('stud' + side, A, stud, n=2, z=(-.5, -.78), r=.055, lift=.16)])
    Lg = f'{side} Leg'
    ch.add(Lg, 'boot', [cloth(ch, 'pnt' + side, Lg, pants, inflate=.08, z0=-.5, folds=.45, bunch=.8, bunch_h=.5, puff=.08),
                        cloth(ch, 'boot' + side, Lg, boot, inflate=.08, z1=-.45, bunch=.3, bunch_h=.4, thick=.06, lod=1200),
                        ring('bootTop' + side, Lg, -.45, boot, h=.14, inflate=.11),
                        rbox('toe' + side, at(Lg, (0, -.52, -.86)), (1.08, .3, .28), boot, .1, 2)])
ch.add('Head', 'hair', hairdo('hair', hairm, style='slick', seed=5, under=hairu, ponytail=1.3, tie_mat=leather))
ch.add('Head', 'beard', beard_locks('beard', hairm, length=.7))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
