"""v7 : Mage d'ombre — repris d'après la fiche ref/FICHE.md (skill E : coat_skirt RELL, capuche dressée), PAR-DESSUS l'avatar R6 de base.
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
from rbx_r6kit import base_body, rbox, ring, coat_skirt, cloth, lapels
from rbx_character import Character
from rbx_hair import hair_mat, hairdo, lock
import rbx_premium as P

reset(); OUT = out_dir(); NAME = 'ShadowMage'

coat  = toon('coat', '#2a2c44', shade='#15162a', light='#424870', ink=.4, rim=.35)     # hex de la réf.
coatl = toon('coat_trim', '#464c74', shade='#2a2d48', light='#5a6290', ink=.35, rim=.35)
lining= toon('lining', '#1c1f3a', ink=.3, rim=0)
tee   = toon('tee', '#ebebf2', ink=.25, rim=.1)
skin  = toon('skin', '#f2c9a6', ink=.15, rim=.05)
pants = toon('pants', '#24222c', ink=.25, rim=.2)
shoe  = toon('shoe', '#3c4258', ink=.4, rim=.35)
shoel = toon('shoe_lt', '#8f97ad', ink=.4, rim=.3)
sole  = toon('sole', '#f2f2f6', ink=.3)
blade = toon('blade', '#b8162c', ink=.5, rim=.6)
bladd = toon('blade_dk', '#4a0612', ink=.4)
teeth = toon('blade_teeth', '#ff7a2a', shade='#c83a10', light='#ffc070', ink=.4, rim=.6)
gold  = toon('gold', '#d8a63c', ink=.5, rim=.6)
grip  = toon('grip', '#3a302c', ink=.5)
hairm = hair_mat('hair', '#262838', root='#0a0a12', tip='#3c405a', shine='#8a92c0')
hairu = hair_mat('hair_under', '#171822', root='#07070c', tip='#262838', ring=.2)

ch = Character(NAME)
base_body(ch, {'Torso': tee, 'Head': skin, 'arms': skin, 'legs': pants})
T = 'Torso'

# ---------------------------------------------------------------- manteau : haut ouvert sur le t-shirt, pan long évasé, capuche baissée
ch.add(T, 'coat', P.coat_torso('coat', coat, lining, opening=(.36, .42), folds=7, seed=3))
# t-shirt AMPLE (vraie coque de tissu, plis souples, ourlet qui dépasse un peu sous le manteau) + col rond
ch.add(T, 'tee', cloth(ch, 'tee', T, tee, inflate=.05, folds=.4, fold_spacing=.5, flare=.05, thick=.04, lod=1400, seed=3))
ch.add(T, 'teecol', ring('teecol', T, .93, tee, h=.1, inflate=.08))
# revers : bord avant du manteau retourné, épais, un ton plus clair (lit la découpe du manteau ouvert)
ch.add(T, 'lapels', lapels('lapel', coatl, gap=.74, width=.17, length=1.55, depth=.07, lift=.2))
# pans aux CHEVILLES, ouverts devant (les jambes passent), traîne vers l'arrière, 6 gros plis, liseré à peine plus clair
ch.add(T, 'coat_skirt', coat_skirt('skirt', coat, trim=coatl, top=-.86, length=1.86, inflate=.2, flare=.62,
                                   open_front=.55, open_hem=1.9, slit=.45, slit_open=.35, folds=1.0, n_folds=6,
                                   drape=.55, trim_w=.07, thick=.07, seed=7))

def hood_up_back(name, mat, lin):
    """Capuche DRESSÉE derrière la tête (réf.) : coque en demi-ellipse qui part du col, remonte derrière le crâne et
    finit en pointe arrière à hauteur du sommet de la tête. Bord avant roulé."""
    import math
    rows = []
    nv, nu = 12, 30
    for j in range(nv + 1):
        v = j / nv; row = []
        z = 4.02 + 1.2 * v
        w = .94 * math.sin(math.pi * (.5 + .45 * v)) ** .6 * (1 - .55 * v ** 2.2)     # se resserre vers la pointe
        for i in range(nu + 1):
            u = i / nu; ph = math.pi * (u - .5) * (1.0 - .25 * v)
            x = math.sin(ph) * w
            y = .12 + math.cos(ph) * (.74 + .16 * v) - .05 * (1 - v)                 # derrière la tête (R6 head r .6)
            y += .38 * v ** 2                                                         # pointe qui part en arrière
            zz = z - .10 * (1 - math.cos(ph)) * (1 - v) + .05 * math.sin(5 * ph + 1.3) * v * (1 - v)
            row.append(Vector((x, y, zz)))
        rows.append(row)
    shell = P._surface(name + '_shell', rows, [mat, lin], thickness=.06, outward=lambda c: Vector((0, 1, .2)))
    import math as m
    pts = [Vector((m.sin(m.pi * (t - .5)) * .9, .1 + m.cos(m.pi * (t - .5)) * .74, 4.08)) for t in [k / 20 for k in range(21)]]
    roll = P._tube_along(name + '_roll', pts, .12, mat, closed=False, segs=10, squash=.7,
                         outward=lambda p: Vector((p.x, p.y - .1, .5)).normalized())
    return [shell, roll]
ch.add(T, 'hood', hood_up_back('hood', coat, lining))
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    # manche retroussée : s'arrête au-dessus du coude, bourrelet épais (cuff) = tissu roulé
    ch.add(A, 'sleeve', P.sleeve('sl' + side, A, coat, lining, wrist=2.72, folds=6, cuff=coatl, cuff_h=.24,
                                 seed=11 if side == 'Left' else 12))
    # pantalon slim : coque avec quelques plis et tissu tassé au-dessus des baskets
    ch.add(f'{side} Leg', 'pants', cloth(ch, 'pnt' + side, f'{side} Leg', pants, inflate=.045, z0=-.32, folds=.3,
                                        fold_spacing=.55, bunch=.9, bunch_h=.42, thick=.04, lod=1000, seed=5))
    ch.add(f'{side} Leg', 'shoe', P.sneaker('sh' + side, f'{side} Leg', shoe, sole, lace=sole, top=.8))
    ch.add(f'{side} Leg', 'shoe_panel', [rbox('heel' + side, (.5 if side == 'Left' else -.5, .5, .38), (.7, .1, .42), shoel, .04, 2)])

# ---------------------------------------------------------------- cheveux en bataille + frange (mèches sculptées rbx_hair)
hair = hairdo('hair', hairm, style='messy', seed=7, under=hairu, volume=1.3, length=.74, fringe=True)
import random as _r, math as _m
rr = _r.Random(21)
def _bez(p0, p1, p2, n=10):
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in (i / (n - 1) for i in range(n))]
for k in range(8):                                  # mèches dressées en épis au sommet, couchées vers l'arrière
    a = -1.2 + 2.4 * k / 7 + rr.uniform(-.12, .12); r0 = rr.uniform(.15, .45)
    p0 = Vector((_m.sin(a) * r0, -_m.cos(a) * r0 * .6 + .05, 5.22))
    p1 = p0 + Vector((_m.sin(a) * .08, .1 + rr.uniform(-.05, .1), rr.uniform(.2, .28)))
    p2 = p0 + Vector((_m.sin(a) * .16, rr.uniform(.3, .45), rr.uniform(.22, .32)))
    hair.append(lock(f'spike{k}', _bez(p0, p1, p2), rr.uniform(.2, .26), hairm, thick=.55, grooves=2, groove=.3, tip_w=.1, lod=140))
for k, x in enumerate((-.42, -.16, .1, .36)):        # frange en pointes qui tombe sur le front, entre les yeux
    p0 = Vector((x, -.5, 5.15)); p1 = Vector((x * 1.05 + .04, -.74, 4.98)); p2 = Vector((x * .9 + .1 * (k % 2), -.7, rr.uniform(4.62, 4.76)))
    hair.append(lock(f'fringe{k}', _bez(p0, p1, p2), rr.uniform(.2, .26), hairm, thick=.5, grooves=2, groove=.3, tip_w=.08, lod=120))
ch.add('Head', 'hair', hair)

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
    slab('bladeCore', [(-.05, hz - .42), (.06, hz - .42), (.06, hz - 1.2), (0, hz - 1.4), (-.06, hz - 1.2)], bladd, x=hx, t=.09),
    *[slab(f'tooth{i}', [(x0, z0), (x0 + .14, z0 + .02), (x0 + .02, z0 - .14)], teeth, x=hx, t=.075)
      for i, (x0, z0) in enumerate(((.14, hz - .62), (.14, hz - .94), (.08, hz - 1.26), (-.2, hz - 1.18), (-.2, hz - .86), (-.2, hz - .52)))],
    *[rbox(f'wrap{i}', (hx, 0, hz + .16 - i * .1), (.16, .16, .045), gold if i in (0, 3) else bladd, .015, 1) for i in range(4)],
    slab('pommel', [(-.08, hz + .22), (.08, hz + .22), (.16, hz + .34), (.04, hz + .3), (0, hz + .4), (-.04, hz + .3), (-.16, hz + .34)], gold, x=hx, t=.09)])

# ---------------------------------------------------------------- visage (Decal) + contrôles + export
face = os.path.join(OUT, f'{NAME}_face.png')
if not os.path.exists(face):
    subprocess.run([sys.executable if False else 'python3', os.path.join(KIT, '..', 'tools', 'decals.py'), 'face', face,
                    '--eyes', 'sharp', '--iris', '#5c74b0', '--brows', 'calm', '--mouth', 'line'], check=False)
if os.environ.get('QUICK'):
    from quick_view import quick_view, hexrgb
    cols = {k: hexrgb(v) for k, v in dict(coat='#2a2c44', coat_trim='#464c74', lining='#1c1f3a', tee='#ebebf2', skin='#f2c9a6',
            pants='#24222c', shoe='#3c4258', shoe_lt='#8f97ad', sole='#f2f2f6', blade='#b8162c', blade_dk='#4a0612',
            gold='#d8a63c', grip='#3a302c', blade_teeth='#ff7a2a', hair='#262838', hair_under='#171822').items()}
    quick_view(ch, os.path.join(OUT, f'{NAME}_quick.png'), cols); sys.exit(0)
P.check_fit(ch, skip=('dagger', 'hair', 'coat_skirt', 'lapels'), report=os.path.join(OUT, f'{NAME}_fit.json'))
DYN = {'Head__hair': {'preset': 'HAIR'},
       'Torso__coat_skirt': {'preset': 'COAT', 'collide': ['Left Leg', 'Right Leg']},
       'Torso__hood': {'preset': 'HOOD', 'collide': ['Torso', 'Head']}}
json.dump(DYN, open(os.path.join(OUT, f'{NAME}_dynamics.json'), 'w'), indent=1)
ch.build(OUT, atlas=1024, max_tris=19000, face=face if os.path.exists(face) else None,
         views=((25, 8), (155, 8), (90, 5), (0, 4)))
