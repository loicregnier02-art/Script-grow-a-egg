"""v4 : les deux persos de la planche concept (concept/concept_r6.png) modélisés PAR-DESSUS l'avatar R6 de base
(assets/r6_base.glb = le GLB fourni), kit rbx_r6kit + peinture cel-shading toon().
blender -b --factory-startup -P characters.py -- OUT knight|mage"""
import sys, os, math, random
KIT = os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender')
sys.path.insert(0, KIT)
import bpy, bmesh
from mathutils import Vector
from rbx_blender import reset, out_dir, toon, assign, blob, _link
from rbx_r6kit import *
from rbx_character import cape

reset(); OUT = out_dir()
who = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else 'knight'

def slab(name, pts, mat, x=0.0, t=0.06, axis='X', bevel=.012):
    """Pièce plate extrudée depuis un polygone 2D (y, z) dans le plan YZ (axis X) ou (x, z) dans le plan XZ (axis Y)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x - t / 2, a, b) if axis == 'X' else (a, x - t / 2, b)) for a, b in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    off = Vector((t, 0, 0)) if axis == 'X' else Vector((0, t, 0))
    bmesh.ops.translate(bm, vec=off, verts=[g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 1; b.limit_method = 'ANGLE'
    return assign(o, mat)

def pyramid(name, center, half, height, mat):
    """Toit pyramidal net (sommet pointu du casque)."""
    bm = bmesh.new(); c = Vector(center)
    base = [bm.verts.new(c + Vector((sx * half[0], sy * half[1], 0))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = bm.verts.new(c + Vector((0, 0, height)))
    bm.faces.new(base[::-1])
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    b = o.modifiers.new('bev', 'BEVEL'); b.width = .025; b.segments = 1
    return assign(o, mat)

def ragged(y0, n=9, amp=.22, seed=2, x0=-1.0, x1=1.0):
    """Bord inférieur déchiré (tissu) de x1 à x0 autour de v=y0."""
    r = random.Random(seed)
    return [(x1 - (x1 - x0) * i / n, y0 - (r.uniform(.5, 1) * amp if i % 2 else r.uniform(0, .25) * amp)) for i in range(n + 1)]

def star(name, part, face, u, v, r, mat, lift, size=None, center=None):
    pts = []
    for i in range(8):
        a = math.pi / 2 - i * math.pi / 4; rr = r if i % 2 == 0 else r * .34
        pts.append((u + rr * math.cos(a), v + rr * math.sin(a)))
    return face_plate(name, part, face, pts, mat, depth=.05, lift=lift, center=center, size=size, bevel=.01)

# ------------------------------------------------------------------ CHEVALIER ÉCARLATE
if who == 'knight':
    suit  = toon('suit', '#22121a', shade='#0e070b', light='#38202e', ink=.4, rim=0)
    armor = toon('armor', '#a80c22', shade='#45030d', light='#e0283c', line='#16040a', ink=.8, rim=0)
    armd  = toon('armor_dk', '#6e0818', shade='#2a0208', light='#a01428', line='#16040a', ink=.7, rim=0)
    mant  = toon('mantle', '#7a0a1a', shade='#2c030a', light='#b0182c', folds=.6, fold_scale=3, ink=.4, rim=0)
    silv  = toon('silver', '#c8c4e4', shade='#6a6690', light='#ffffff', ink=.6, rim=.5, metal=.8, rough=.3)
    plume = toon('plume', '#e0182c', shade='#7a0614', light='#ff6a50', root='#4a0410', grad='attr', sheen=.55, ink=.3, rim=0, ao=.35)
    capem = toon('cape', '#6a0a18', shade='#2c030a', light='#9c1426', folds=.75, fold_scale=2.5, ink=.3)
    glow  = toon('glow', '#f4ecff', shade='#c49bff', light='#ffffff', ink=0, rim=0, ao=0, emit=1)
    gem   = toon('gem', '#c88cff', shade='#7a2cff', light='#f0dcff', ink=0, rim=0, ao=0, emit=1)

    ch = Character('CrimsonKnight')
    base_body(ch, {'Torso': suit, 'Head': suit, 'arms': suit, 'legs': suit})
    T = 'Torso'
    # torse : plastron à arête, pectoraux en V, abdominaux en lames, ceinture + boucle argent, flancs, dos
    ch.add(T, 'chest', [
        face_plate('chest', T, 'front', [(-.98, .98), (.98, .98), (.98, .1), (.45, -.08), (0, -.18), (-.45, -.08), (-.98, .1)], armor, depth=.1),
        face_plate('pecL', T, 'front', [(.04, .62), (.9, .74), (.9, .2), (.45, .05), (.04, -.06)], armor, depth=.05, lift=.1),
        face_plate('pecR', T, 'front', [(-.04, .62), (-.04, -.06), (-.45, .05), (-.9, .2), (-.9, .74)], armor, depth=.05, lift=.1),
        face_plate('ridge', T, 'front', [(-.05, .95), (.05, .95), (.05, -.1), (0, -.2), (-.05, -.1)], armor, depth=.06, lift=.15),
        face_plate('abs1', T, 'front', chevron(-.3, .82, .08, .18), armor, depth=.07),
        face_plate('abs2', T, 'front', chevron(-.5, .76, .08, .17), armor, depth=.07),
        face_plate('abs3', T, 'front', chevron(-.7, .7, .08, .16), armor, depth=.07),
        face_plate('sideL', T, 'left', shield(.85, .9, -.75, .45), armor, depth=.06),
        face_plate('sideR', T, 'right', shield(.85, .9, -.75, .45), armor, depth=.06),
        face_plate('back', T, 'back', shield(.92, .95, -.6, .5), armd, depth=.08),
        face_plate('back2', T, 'back', chevron(-.65, .75, .1, .16), armd, depth=.06)])
    ch.add(T, 'belt', [face_plate('belt', T, f, [(-1.06, -.8), (1.06, -.8), (1.06, -.99), (-1.06, -.99)], suit, depth=.08) for f in ('front', 'back', 'left', 'right')]
           + [face_plate('buckle', T, 'front', [(-.24, -.72), (.24, -.72), (.22, -.92), (0, -1.12), (-.22, -.92)], silv, depth=.08, lift=.08)])
    ch.add(T, 'gem_glow', face_plate('gem', T, 'front', [(-.07, -.8), (.07, -.8), (0, -.98)], gem, depth=.04, lift=.16, bevel=0))
    # mantelet déchiré (devant, dos, dessus) + fermoirs étoile argent à pierre violette
    ch.add(T, 'mantle', [face_plate('mantF', T, 'front', [(-1.02, 1.0), (1.02, 1.0)] + ragged(.7, 10, .22, 3, -1.02, 1.02), mant, depth=.05, lift=.17),
                         face_plate('mantB', T, 'back', [(-1.02, 1.0), (1.02, 1.0)] + ragged(.35, 10, .3, 5, -1.02, 1.02), mant, depth=.05, lift=.1),
                         face_plate('mantT', T, 'top', [(-1.02, -1.06), (1.02, -1.06), (1.02, 1.06), (-1.02, 1.06)], mant, depth=.06)])
    ch.add(T, 'clasps', [star('claspL', T, 'front', .45, .72, .17, silv, .22), star('claspR', T, 'front', -.45, .72, .17, silv, .22)])
    ch.add(T, 'clasp_glow', [face_plate(f'cg{s}', T, 'front', [(.45 * s - .04, .72), (.45 * s, .77), (.45 * s + .04, .72), (.45 * s, .67)], gem, depth=.02, lift=.27, bevel=0) for s in (1, -1)])
    ch.add(T, 'cape', cape('cape', capem, width=2.2, length=3.7, folds=7, tatter=.6, flare=.6, seed=11))

    # bras : épaulière à 3 lames (bandes empilées), mantelet sur l'épaule, brassard, gantelet évasé
    for side, outer in (('Left', 'left'), ('Right', 'right')):
        A = f'{side} Arm'
        ch.add(A, 'pauldron', band('pl0' + side, A, .7, 1.02, armor, inflate=.17, bevel=.03)
               + band('pl1' + side, A, .42, .72, armd, inflate=.13, bevel=.03)
               + band('pl2' + side, A, .16, .44, armor, inflate=.09, bevel=.03)
               + [face_plate('plTop' + side, A, 'top', [(-1.1, -1.1), (1.1, -1.1), (1.1, 1.1), (-1.1, 1.1)], armor, depth=.06, lift=.16)])
        ch.add(A, 'mantle', [face_plate('mantA' + side, A, 'top', [(-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, 1.2)], mant, depth=.05, lift=.23),
                             face_plate('mantS' + side, A, outer, [(-1.2, 1.12), (1.2, 1.12)] + ragged(.72, 7, .2, 7 if side == 'Left' else 8, -1.2, 1.2), mant, depth=.05, lift=.17)])
        ch.add(A, 'bracer', band('brc' + side, A, -.42, .05, armor, inflate=.07, notch='down', notch_mat=armd))
        ch.add(A, 'gauntlet', band('gnt' + side, A, -.72, -.44, armor, inflate=.12, bevel=.04)
               + band('gnt2' + side, A, -1.0, -.72, armd, inflate=.06, bevel=.03))

    # jambes : cuissard à 2 lames, genouillère en pointe, grève, soleret segmenté
    for side, outer in (('Left', 'left'), ('Right', 'right')):
        Lg = f'{side} Leg'
        ch.add(Lg, 'thigh', [face_plate('th1' + side, Lg, 'front', [(-.9, .95), (.9, .95), (.9, .55), (0, .45), (-.9, .55)], armor, depth=.07),
                             face_plate('th2' + side, Lg, 'front', [(-.88, .5), (0, .4), (.88, .5), (.88, .2), (0, .1), (-.88, .2)], armor, depth=.07),
                             face_plate('thS' + side, Lg, outer, shield(.85, .95, .15, .55), armor, depth=.06),
                             face_plate('thB' + side, Lg, 'back', [(-.85, .95), (.85, .95), (.85, .3), (-.85, .3)], armd, depth=.05)])
        ch.add(Lg, 'knee', face_plate('knee' + side, Lg, 'front', [(-.85, .05), (0, .2), (.85, .05), (.6, -.3), (0, -.5), (-.6, -.3)], armor, depth=.12))
        ch.add(Lg, 'greave', band('grv' + side, Lg, -.78, -.3, armor, inflate=.07, notch='up', notch_mat=armor))
        ch.add(Lg, 'sabaton', band('sab' + side, Lg, -1.0, -.78, armd, inflate=.08, bevel=.03)
               + [face_plate('toe' + side, Lg, 'front', [(-1.05, -.8), (1.05, -.8), (1.05, -1.0), (-1.05, -1.0)], armor, depth=.12, lift=.08)])

    # casque : coque + toit pyramidal pointu, arête, sourcils en V, visière, crochets latéraux, fentes lumineuses
    S = (1.34, 1.36, 1.24); c = HEAD_C + Vector((0, 0, -.04))
    helm = [rbox('helm', c, S, armor, .06, 2), pyramid('helmTop', c + Vector((0, 0, S[2] / 2 - .02)), (S[0] / 2, S[1] / 2), .62, armor),
            face_plate('hRidge', 'Head', 'front', [(-.06, 1.0), (.06, 1.0), (.06, -.95), (0, -1.08), (-.06, -.95)], armor, depth=.1, center=c, size=S),
            face_plate('hBrow', 'Head', 'front', [(-1, .62), (1, .62), (1, .34), (.1, .02), (0, -.04), (-.1, .02), (-1, .34)], armor, depth=.07, center=c, size=S),
            face_plate('hSlot', 'Head', 'front', [(-.95, .28), (.95, .28), (.95, -.16), (-.95, -.16)], suit, depth=.02, center=c, size=S),
            face_plate('hVisor', 'Head', 'front', [(-1, -.18), (-.12, -.12), (0, .0), (.12, -.12), (1, -.18), (.85, -.7), (0, -1.12), (-.85, -.7)], armor, depth=.08, center=c, size=S),
            face_plate('hBack', 'Head', 'back', [(-.06, 1.0), (.06, 1.0), (.06, -.95), (-.06, -.95)], armor, depth=.08, center=c, size=S)]
    for f, sx in (('left', 1), ('right', -1)):
        hook = [(-.3, .7), (.25, .75), (.9, 1.45), (.2, 1.0)] if f == 'left' else [(.3, .7), (-.25, .75), (-.9, 1.45), (-.2, 1.0)]
        hook2 = [(-.4, -.2), (.2, -.1), (.75, .35), (.1, .15)] if f == 'left' else [(.4, -.2), (-.2, -.1), (-.75, .35), (-.1, .15)]
        helm += [face_plate(f'hHook{sx}', 'Head', f, hook, armor, depth=.08, center=c, size=S),
                 face_plate(f'hHook2{sx}', 'Head', f, hook2, armor, depth=.06, center=c, size=S),
                 face_plate(f'hCheek{sx}', 'Head', f, [(-1, .25), (.6, .25), (.3, -.8), (-1, -1)] if f == 'left' else [(1, .25), (-.6, .25), (-.3, -.8), (1, -1)], armd, depth=.05, center=c, size=S)]
    ch.add('Head', 'helm', helm)
    ch.add('Head', 'eyes_glow', [face_plate(f'eye{sx}', 'Head', 'front', ([(.1, .06), (.62, .24), (.6, .1), (.12, -.08)] if sx > 0 else [(-.12, -.08), (-.6, .1), (-.62, .24), (-.1, .06)]),
                                            glow, depth=.03, lift=.0, center=c, size=S, bevel=0) for sx in (1, -1)])
    # panache : queue de cheval épaisse qui monte du sommet puis retombe sur le côté gauche du perso et dans le dos
    ch.add('Head', 'plume', flowing('plume', plume, c + Vector((0, .12, S[2] / 2 + .5)), (.3, .9, .5), count=32, length=(3.2, 4.4),
                                    width=(.52, .8), spread=(.22, .12), gravity=4.2, sway=.45, wisps=.25, seed=13))
    ch.build(OUT, atlas=2048, max_tris=19000)

# ------------------------------------------------------------------ MAGE D'OMBRE
else:
    skin  = toon('skin', '#f2c69e', shade='#c8946a', light='#ffe2c4', ink=.25, rim=.1)
    tee   = toon('tee', '#e6e6f0', shade='#a8a8bc', light='#ffffff', folds=.5, fold_scale=2.5, ink=.35)
    coat  = toon('coat', '#2c3264', shade='#141834', light='#4a5290', folds=.8, fold_scale=2.8, ink=.6, rim=.2)
    coatl = toon('coat_edge', '#3c4480', shade='#1a1f44', light='#5a64a8', ink=.5, rim=.3)
    pants = toon('pants', '#241e2c', shade='#0e0b12', light='#3e3546', folds=.6, fold_axis='X', ink=.5)
    shoe  = toon('shoe', '#6a7084', shade='#3a3e4e', light='#9aa0b4', ink=.6, rim=.3)
    sole  = toon('sole', '#f0f0f6', shade='#b8b8c8', light='#ffffff', ink=.4)
    hair  = toon('hair', '#16161f', shade='#050508', light='#3a3a52', root='#050508', grad='attr', sheen=.45, ink=.4, rim=0)
    blade = toon('blade', '#b0122a', shade='#3a0410', light='#ff7a5a', ink=.6, rim=.6, metal=.6, rough=.3)
    gold  = toon('gold', '#d4a03a', shade='#7a5212', light='#ffe08a', ink=.5, rim=.5, metal=.9, rough=.3)
    grip  = toon('grip', '#3a2e28', shade='#1a1412', light='#5a4a40', ink=.5)

    ch = Character('ShadowMage')
    base_body(ch, {'Torso': tee, 'Head': skin, 'arms': skin, 'legs': pants})
    T = 'Torso'
    # manteau ouvert : coque sur dos/flancs + panneaux avant qui laissent voir le t-shirt, bords plus clairs
    ch.add(T, 'coat', [cloth(ch, 'coatS', T, coat, inflate=.07)] +
           [face_plate(f'coatF{s}', T, 'front', [(1.04 * s, 1.02), (.4 * s, 1.02), (.44 * s, .1), (.48 * s, -1.0), (1.04 * s, -1.0)][::s], coat, depth=.06, lift=.12) for s in (1, -1)] +
           [face_plate(f'coatE{s}', T, 'front', [(.4 * s, 1.0), (.5 * s, 1.0), (.56 * s, -1.0), (.46 * s, -1.0)][::s], coatl, depth=.04, lift=.17) for s in (1, -1)] +
           [face_plate('teeF', T, 'front', [(-.46, 1.0), (.46, 1.0), (.5, -1.0), (-.5, -1.0)], tee, depth=.03, lift=.09),
            face_plate('collar', T, 'front', [(-.3, 1.0), (.3, 1.0), (0, .78)], skin, depth=.02, lift=.12, bevel=0)])
    # pans longs du manteau (jusqu'aux chevilles, évasés, fendus devant)
    tails = []
    for s in (1, -1):
        tails.append(face_plate(f'tailF{s}', T, 'front', [(1.08 * s, -.98), (.5 * s, -.98), (.62 * s, -2.5), (1.0 * s, -2.75), (1.32 * s, -2.55), (1.22 * s, -1.6)][::s], coat, depth=.06, lift=.07))
        tails.append(face_plate(f'tailS{s}', T, 'left' if s > 0 else 'right', [(-1.1, -.98), (1.1, -.98), (1.35, -2.6), (0, -2.75), (-1.3, -2.6)], coat, depth=.06, lift=.07))
    tails.append(face_plate('tailB', T, 'back', [(-1.08, -.98), (1.08, -.98), (1.32, -2.55), (.6, -2.78), (0, -2.6), (-.6, -2.78), (-1.32, -2.55)], coat, depth=.06, lift=.07))
    ch.add(T, 'coat_tails', tails)
    # capuche rabattue : bourrelet autour du cou + poche de capuche dans le dos
    ch.add(T, 'hood', [rbox('hoodRoll', at(T, (0, .08, 1.06)), (1.6, 1.25, .3), coat, .13, 3),
                       blob('hoodBag', at(T, (0, .72, .62)), (.62, .2, .48), coat, subdiv=1, segs=16),
                       face_plate('hoodV', T, 'back', [(-.6, .98), (.6, .98), (0, .2)], coatl, depth=.04, lift=.2)])
    # manches retroussées aux 3/4 + revers épais, avant-bras nus
    for side in ('Left', 'Right'):
        A = f'{side} Arm'
        ch.add(A, 'sleeve', [cloth(ch, 'sl' + side, A, coat, inflate=.08, z0=-.05), ring('cuff' + side, A, -.08, coatl, h=.22, inflate=.12, bevel=.06)])
    # baskets : coque grise, semelle blanche, bout, lacets
    for side in ('Left', 'Right'):
        Lg = f'{side} Leg'
        ch.add(Lg, 'shoe', [cloth(ch, 'sh' + side, Lg, shoe, inflate=.06, z1=-.62), rbox('sole' + side, at(Lg, (0, -.06, -.95)), (1.14, 1.22, .12), sole, .03, 2),
                            rbox('toe' + side, at(Lg, (0, -.52, -.82)), (1.06, .3, .26), shoe, .08, 2)]
               + [face_plate(f'lace{side}{i}', Lg, 'front', [(-.35, z), (.35, z), (.35, z - .05), (-.35, z - .05)], sole, depth=.02, lift=.06, bevel=0) for i, z in enumerate((-.7, -.78))])
    # cheveux noirs en bataille : calotte + mèches en pics + frange
    ch.add('Head', 'hair', hair_cap('cap', hair) + spiky('spk', hair, count=24, length=(.38, .62), width=(.36, .5), lift=-.15, back=.35, seed=21)
           + bangs('bng', hair, count=6, length=.62, width=.34, spread=.55, seed=8))
    # dague dentelée dans la main droite (lame vers le bas, plat de la lame vers l'extérieur)
    hz = 2.0; hy = 0.0; hx = -1.5
    ch.add('Right Arm', 'dagger', [
        rbox('grip', (hx, hy, hz - .02), (.12, .12, .44), grip, .03, 1),
        slab('guard', [(-.3, hz - .26), (.3, hz - .26), (.26, hz - .34), (.36, hz - .22), (.1, hz - .38), (-.1, hz - .38), (-.36, hz - .22), (-.26, hz - .34)], gold, x=hx, t=.1, axis='X'),
        slab('blade', [(-.1, hz - .38), (.12, hz - .38), (.24, hz - .7), (.12, hz - .68), (.22, hz - 1.0), (.06, hz - .98), (.12, hz - 1.3),
                       (-.02, hz - 1.55), (-.14, hz - 1.2), (-.04, hz - 1.18), (-.16, hz - .86), (-.06, hz - .84), (-.16, hz - .56)], blade, x=hx, t=.07, axis='X')])
    ch.build(OUT, atlas=2048, face=os.path.join(OUT, 'face_mage.png'))
