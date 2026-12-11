"""Example: fur-collared sea admiral (original, RELL-Seas-like boss NPC) on the base R6 — the RELL GARMENT reference.
What makes it read as RELL (see references/reference-analysis.md): an OVERSIZED silhouette that leaves the body —
long coat tails to the shins with few thick hard folds and a gold trim on every edge (coat_skirt), the coat worn
WIDE OPEN on a bare muscular chest, a chunky cream FUR stole on the shoulders (fur_collar), a wide-brim hat with a
dented crown (wide_hat), a wrapped crimson sash with a knot and tails (sash_wrap), puffy pants bunched on boots.
Run: python3 ../tools/decals.py face OUT/face.png --eyes sharp --iris '#d8b040' --brows thick --mouth smirk --extra scar --hair '#2a2430' --skin '#c58457'
     blender -b --factory-startup -P example_admiral.py -- OUT
In Roblox: import FBX, R6Rig.build(model, {textures = {Head=, Torso=, Arms=, Legs=, Hair=}}) with the 5 PNGs,
Decal(face.png, Face=Front) on Head. Variant: mantle('cape', white, trim=gold) = the coat worn on the shoulders."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, toon, blob
from rbx_r6kit import *
from rbx_hair import hair_mat, hairdo

reset(); OUT = out_dir()
skin  = toon('skin', '#c58457', shade='#8e5430', light='#e8a878', ink=.25, rim=.12)
coat  = toon('coat', '#1f2640', shade='#0e1222', light='#364268', ink=.45, rim=.35)     # deep navy
lining= toon('lining', '#6a1420', shade='#3a0810', light='#8e2430', ink=.4)              # crimson inside
gold  = toon('gold', '#e2b13c', shade='#8a5e12', light='#ffe69a', ink=.5, rim=.6)
sashm = toon('sash', '#a3202c', shade='#5e0c14', light='#d0404a', ink=.35, rim=.25)
pants = toon('pants', '#d9d0bc', shade='#a39880', light='#f4eee0', ink=.3)
boot  = toon('boot', '#1c1614', shade='#0c0908', light='#3a302a', ink=.6, rim=.35)
hatm  = toon('hat', '#26201c', shade='#100c0a', light='#4a3e36', ink=.5, rim=.35)
fur   = hair_mat('fur', '#efe6d2', root='#a89a80', tip='#fffaf0', shine='#ffffff', strands=.55, ring=.25)
hairm = hair_mat('hair', '#2a2430', root='#0e0a12', tip='#4a4058', shine='#8a80a0')

ch = Character('SeaAdmiral')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pants})
T = 'Torso'; f = -0.5
# bare chest: broad flat pecs as low relief (the baked light turns them into painted muscle shading). No ab
# "buttons": small round blobs read as studs, not muscles.
ch.add(T, 'chest', [blob(f'pec{sx}', (.4 * sx, f + .005, 3.5), (.44, .05, .3), skin, rot=(0, 8 * sx, 0), subdiv=1, segs=16)
                    for sx in (1, -1)])
# coat body: WIDE open front (chest shows), hard folds, folded-back gold lapels
ch.add(T, 'coat', [cloth(ch, 'coat', T, coat, inflate=.13, open_front=1.05, folds=.55, flare=.04, thick=.08),
                   *lapels('lapel', gold, gap=1.05, width=.16, length=1.35, lift=.2, depth=.05)])
# long coat tails: to the shins, back slit, gold trim (hidden join under the sash)
ch.add(T, 'coatTails', coat_skirt('tails', coat, trim=gold, top=-.72, length=1.8, inflate=.22, flare=.5,
                                  open_front=.9, open_hem=1.5, folds=1.0, n_folds=7, drape=.2))
# sash inflate .34 > tails inflate .22 + bake cage .07: otherwise its red is baked onto the tails under it
ch.add(T, 'sash', sash_wrap(ch, 'sash', sashm, z0=-1.0, z1=-.6, inflate=.34, knot=.45, tails=(1.05, .8)))
ch.add(T, 'fur', fur_collar('fur', fur, radius=(1.14, .8), tube=.42))       # front dips: the face stays visible
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    # wide coat sleeves with a flared gold cuff (the hand shows), shoulder dome under the fur
    ch.add(A, 'sleeve', [cloth(ch, 'slv' + side, A, coat, inflate=.13, z0=-.55, folds=.35, bunch=.25, bunch_h=.4,
                               flare=.1, dome=.07, thick=.06),
                         cloth(ch, 'cuff' + side, A, gold, inflate=.27, z0=-.62, z1=-.3, flare=.05, thick=.06, lod=600)])
    Lg = f'{side} Leg'
    ch.add(Lg, 'pants', [cloth(ch, 'pnt' + side, Lg, pants, inflate=.1, z0=-.5, folds=.4, bunch=.9, bunch_h=.5, puff=.12),
                         cloth(ch, 'boot' + side, Lg, boot, inflate=.09, z1=-.42, bunch=.25, bunch_h=.35, thick=.06, lod=1200),
                         ring('bootTop' + side, Lg, -.42, gold, h=.12, inflate=.13),
                         rbox('toe' + side, at(Lg, (0, -.52, -.86)), (1.08, .3, .28), boot, .1, 2)])
ch.add('Head', 'hair', hairdo('hair', hairm, style='messy', seed=11, length=.7, fringe=True, detail=.8))
ch.add('Head', 'hat', wide_hat('hat', hatm, band=sashm, brim=(1.65, 1.5), crown=(.94, .9), crown_h=.72, curl=.34,
                               tilt=(-8, 0, 4)))
face = os.path.join(OUT, 'face.png')
ch.build(OUT, atlas=1024, face=face if os.path.exists(face) else None)
