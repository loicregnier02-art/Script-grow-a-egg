"""Example: shadow hunter protagonist (original, RELL-Seas-like) — the HERO reference after eveil_v7.
eveil_v7's hero was refused as "pas assez RELL": plain purple coat as one shell, flat white shirt, no trim, no
accessories, flat face. What RELL heroes have (references/reference-analysis.md, visual-direction-rell-solo-leveling.md):
LAYERS that each stand off the one below, a TRIM on every edge, a popped-up COLLAR, long coat TAILS with hard folds,
straps / harness / buckles that break the big shapes, gloves and buckled boots, big styled hair with a coloured
sheen, the painted RELL face (decals.py --style rell). Palette: charcoal-navy coat, silver trim, deep violet lining
accent ONLY on the inside / collar, warm skin, black hair with a blue sheen.
Run: python3 ../tools/decals.py face OUT/face.png --eyes sharp --iris '#6a6cff' --brows calm --mouth line --hair '#1c1e2a' --skin '#d29a6e'
     blender -b --factory-startup -P example_shadow_hunter.py -- OUT
In Roblox: import FBX, R6Rig.build(model, {textures = {Head=, Torso=, Arms=, Legs=, Hair=}}), Decal(face.png) on Head,
and LIGHT IT like RELL: Look.apply("hall") + Look.rig(character) (luau/Look.luau, references/lighting-look.md)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *
from rbx_hair import hair_mat, hairdo

reset(); OUT = out_dir()
skin   = toon('skin', '#d29a6e', shade='#a06a44', light='#f0be92', ink=.22, rim=.12)
coat   = toon('coat', '#262a3a', shade='#12141e', light='#3e4560', ink=.45, rim=.35)       # charcoal navy
lining = toon('lining', '#3a2a66', shade='#1e1438', light='#5a44a0', ink=.4, rim=.3)      # violet accent (inside only)
silver = toon('silver', '#c9cdd8', shade='#6e7484', light='#f4f6fb', ink=.5, rim=.6)
shirt  = toon('shirt', '#9a9184', shade='#655d52', light='#c8beae', ink=.3, rim=.2)        # warm mid grey: value contrast
leather= toon('leather', '#4a3020', shade='#22140c', light='#7a5236', ink=.55, rim=.4)        # warm brown, not grey mud
pants  = toon('pants', '#22242c', shade='#101116', light='#383b48', ink=.3)
hairm  = hair_mat('hair', '#1c1e2a', root='#08090e', tip='#30364e', shine='#7a96ff', strands=.5, ring=.55)

ch = Character('ShadowHunter')
base_body(ch, {'Torso': shirt, 'Head': skin, 'arms': shirt, 'legs': pants})
T = 'Torso'; f = -0.5
# 1. fitted dark shirt with a V opening + leather harness (X straps) and a buckled belt
ch.add(T, 'shirt', [cloth(ch, 'shirt', T, shirt, inflate=.05, folds=.3, open_front=.3, thick=.05)])
ch.add(T, 'harness', [strap('hA', at(T, (-.62, f - .2, .9)), at(T, (.55, f - .2, -.55)), leather, w=.17, t=.05),
                      strap('hB', at(T, (.62, f - .2, .9)), at(T, (-.55, f - .2, -.55)), leather, w=.17, t=.05),
                      rbox('hRing', at(T, (0, f - .24, .18)), (.2, .06, .2), silver, .05, 2)])
# 2. long coat: open front, hard folds, violet lining lapels, POPPED COLLAR with silver trim
ch.add(T, 'coat', [cloth(ch, 'coat', T, coat, inflate=.14, open_front=.95, folds=.5, flare=.04, thick=.08),
                   *lapels('lapel', lining, gap=.95, width=.15, length=1.2, lift=.2, depth=.05)])
ch.add(T, 'collar', high_collar('collar', coat, height=.34, open_front=1.0, flare=.26, back_rise=.22, trim=silver))   # behind the jaw, mouth free
ch.add(T, 'coatTails', coat_skirt('tails', coat, trim=silver, top=-.72, length=1.75, inflate=.22, flare=.45,
                                  open_front=.7, open_hem=1.4, folds=1.0, n_folds=7, tatter=.12, teeth=12, drape=.2))
ch.add(T, 'belt', pouch_belt('belt', leather, leather, buckle=silver, z=-.8, n=4, pad=.56))
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    # coat sleeves with a folded silver-trimmed cuff, black leather gloves below
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, coat, inflate=.13, z0=-.5, folds=.35, bunch=.25, bunch_h=.4,
                               flare=.08, dome=.07, thick=.06),
                         cloth(ch, 'cuff' + side, A, coat, inflate=.25, z0=-.56, z1=-.3, flare=.04, thick=.06, lod=600),
                         ring('cuffTrim' + side, A, -.33, silver, h=.06, inflate=.31),
                         cloth(ch, 'glove' + side, A, leather, inflate=.06, z1=-.62, bunch=.3, bunch_h=.25, thick=.05, lod=600)])
    Lg = f'{side} Leg'
    ch.add(Lg, 'boot', [cloth(ch, 'pnt' + side, Lg, pants, inflate=.07, z0=-.45, folds=.4, bunch=.6, bunch_h=.4, puff=.06),
                        cloth(ch, 'boot' + side, Lg, leather, inflate=.08, z1=-.38, bunch=.25, bunch_h=.3, thick=.06, lod=1200),
                        ring('bootStrap' + side, Lg, -.55, leather, h=.09, inflate=.13),
                        rbox('bootBuckle' + side, at(Lg, (.3 if side == 'Left' else -.3, -.58, -.55)), (.14, .05, .12), silver, .02, 1),
                        ring('bootTop' + side, Lg, -.38, silver, h=.06, inflate=.12),
                        rbox('toe' + side, at(Lg, (0, -.52, -.86)), (1.08, .3, .28), leather, .1, 2)])
ch.add('Head', 'hair', hairdo('hair', hairm, style='messy', seed=7, length=1.0, volume=1.1, fringe=True))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
