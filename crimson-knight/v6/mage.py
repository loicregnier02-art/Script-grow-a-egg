"""v6 : Mage d'ombre — refait de zéro d'après la photo de référence, PAR-DESSUS l'avatar R6 de base.
Cheveux noirs en bataille avec frange (rbx_hair, mèches sculptées), t-shirt blanc à col large, long manteau bleu
nuit ouvert qui descend aux chevilles et s'évase (un seul pan sur le Torso : il est animé en mouvement secondaire
et repoussé par les jambes), capuche baissée, manches retroussées aux coudes (avant-bras nus), pantalon noir,
baskets montantes, dague dentelée rouge à garde dorée dans la main droite.
Pièces dynamiques : Head__hair, Torso__coat_skirt, Torso__hood.
blender -b --factory-startup -P mage.py -- OUT"""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get('RBX_KIT', os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender'))
sys.path[:0] = [os.path.join(HERE, 'tools'), KIT]
import bpy, bmesh
from mathutils import Vector
from rbx_blender import reset, out_dir, toon, assign, _link
from rbx_r6kit import base_body, rbox, ring
from rbx_character import Character
from rbx_hair import hair_mat, hairdo
import rbx_premium as P

reset(); OUT = out_dir(); NAME = 'ShadowMage'

coat  = toon('coat', '#2c3566', ink=.3, rim=.3)
coatl = toon('coat_trim', '#3a4580', ink=.3, rim=.3)
lining= toon('lining', '#1c1f3a', ink=.3, rim=0)
tee   = toon('tee', '#ebebf2', ink=.25, rim=.1)
skin  = toon('skin', '#f2c9a6', ink=.15, rim=.05)
pants = toon('pants', '#24222c', ink=.25, rim=.2)
shoe  = toon('shoe', '#3c4258', ink=.4, rim=.35)
shoel = toon('shoe_lt', '#8f97ad', ink=.4, rim=.3)
sole  = toon('sole', '#f2f2f6', ink=.3)
blade = toon('blade', '#b8162c', ink=.5, rim=.6)
bladd = toon('blade_dk', '#4a0612', ink=.4)
gold  = toon('gold', '#d8a63c', ink=.5, rim=.6)
grip  = toon('grip', '#3a302c', ink=.5)
hairm = hair_mat('hair', '#262838', root='#0a0a12', tip='#3c405a', shine='#8a92c0')
hairu = hair_mat('hair_under', '#171822', root='#07070c', tip='#262838', ring=.2)

ch = Character(NAME)
base_body(ch, {'Torso': tee, 'Head': skin, 'arms': skin, 'legs': pants})
T = 'Torso'

# ---------------------------------------------------------------- manteau : haut ouvert sur le t-shirt, pan long évasé, capuche baissée
ch.add(T, 'coat', P.coat_torso('coat', coat, lining, opening=(.36, .42), folds=7, seed=3))
ch.add(T, 'teecol', ring('teecol', T, .93, tee, h=.1, inflate=.02))
ch.add(T, 'coat_skirt', P.coat_skirt('skirt', coat, lining, top=2.12, hem=.42, margin=.07, flare=.55, opening=(.14, .62),
                                     folds=13, amp=(.004, .1), back_drop=.14, seed=7, split=False)['Torso'])
ch.add(T, 'hood', P.hood_down('hood', coat, lining))
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    # manche retroussée : s'arrête au-dessus du coude, bourrelet épais (cuff) = tissu roulé
    ch.add(A, 'sleeve', P.sleeve('sl' + side, A, coat, lining, wrist=2.72, folds=6, cuff=coatl, cuff_h=.24,
                                 seed=11 if side == 'Left' else 12))
    ch.add(f'{side} Leg', 'shoe', P.sneaker('sh' + side, f'{side} Leg', shoe, sole, lace=sole, top=.72))
    ch.add(f'{side} Leg', 'shoe_panel', [rbox('heel' + side, (.5 if side == 'Left' else -.5, .5, .38), (.7, .1, .42), shoel, .04, 2)])

# ---------------------------------------------------------------- cheveux en bataille + frange (mèches sculptées rbx_hair)
ch.add('Head', 'hair', hairdo('hair', hairm, style='messy', seed=7, under=hairu, volume=1.1, length=.55))

# ---------------------------------------------------------------- dague dentelée (main droite, lame vers le bas)
def slab(name, pts, mat, x=0.0, t=0.06):
    # plat face caméra (plan xz) : la silhouette dentelée se lit de face comme sur la photo
    bm = bmesh.new(); vs = [bm.verts.new((x + a, -t / 2, b)) for a, b in pts]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=Vector((0, t, 0)), verts=[g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = _link(bpy.data.objects.new(name, me))
    b = o.modifiers.new('bev', 'BEVEL'); b.width = .012; b.segments = 1; b.limit_method = 'ANGLE'
    return assign(o, mat)

hz, hx = 2.0, -1.5
blade_pts = [(-.1, hz - .38), (.12, hz - .38), (.26, hz - .66), (.12, hz - .66), (.26, hz - .98), (.08, hz - .98),
             (.18, hz - 1.3), (-.02, hz - 1.62), (-.16, hz - 1.24), (-.04, hz - 1.2), (-.18, hz - .9),
             (-.06, hz - .86), (-.18, hz - .56)]
ch.add('Right Arm', 'dagger', [
    rbox('grip', (hx, 0, hz - .02), (.13, .13, .46), grip, .03, 1),
    slab('guard', [(-.32, hz - .26), (.32, hz - .26), (.28, hz - .34), (.4, hz - .2), (.12, hz - .4), (-.12, hz - .4),
                   (-.4, hz - .2), (-.28, hz - .34)], gold, x=hx, t=.1),
    slab('blade', blade_pts, blade, x=hx, t=.07),
    slab('bladeCore', [(-.05, hz - .42), (.06, hz - .42), (.06, hz - 1.2), (0, hz - 1.4), (-.06, hz - 1.2)], bladd, x=hx, t=.09)])

# ---------------------------------------------------------------- visage (Decal) + contrôles + export
face = os.path.join(OUT, f'{NAME}_face.png')
if not os.path.exists(face):
    subprocess.run([sys.executable if False else 'python3', os.path.join(KIT, '..', 'tools', 'decals.py'), 'face', face,
                    '--eyes', 'sharp', '--iris', '#4a5f9a', '--brows', 'calm', '--mouth', 'line'], check=False)
if os.environ.get('QUICK'):
    from quick_view import quick_view, hexrgb
    cols = {k: hexrgb(v) for k, v in dict(coat='#2c3566', coat_trim='#3a4580', lining='#1c1f3a', tee='#ebebf2', skin='#f2c9a6',
            pants='#24222c', shoe='#3c4258', shoe_lt='#8f97ad', sole='#f2f2f6', blade='#b8162c', blade_dk='#4a0612',
            gold='#d8a63c', grip='#3a302c', hair='#262838', hair_under='#171822').items()}
    quick_view(ch, os.path.join(OUT, f'{NAME}_quick.png'), cols); sys.exit(0)
P.check_fit(ch, skip=('dagger', 'hair', 'coat_skirt'), report=os.path.join(OUT, f'{NAME}_fit.json'))
DYN = {'Head__hair': {'preset': 'HAIR'},
       'Torso__coat_skirt': {'preset': 'COAT', 'collide': ['Left Leg', 'Right Leg']},
       'Torso__hood': {'preset': 'HOOD', 'collide': ['Torso', 'Head']}}
json.dump(DYN, open(os.path.join(OUT, f'{NAME}_dynamics.json'), 'w'), indent=1)
ch.build(OUT, atlas=1024, max_tris=19000, face=face if os.path.exists(face) else None,
         views=((25, 8), (155, 8), (90, 5), (0, 4)))
