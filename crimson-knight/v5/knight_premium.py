"""v5 : Chevalier Écarlate (version originale inspirée) "premium", construit PAR-DESSUS le R6 de base.
Armure v4 (plaques anguleuses face_plate / band, casque pointu, fentes lumineuses) + nouveaux générateurs
tools/rbx_premium.py : épaulières bombées à lames, mantelet de tissu déchiré, cape sculptée à doublure et bas
déchiré, jupe d'armure en tissu (2 pans riggés sur les jambes). Contrôles check_fit avant export.
blender -b --factory-startup -P knight_premium.py -- OUT"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get('RBX_KIT', os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender'))
sys.path[:0] = [os.path.join(HERE, 'tools'), KIT]
import bpy, bmesh
from mathutils import Vector
from rbx_blender import reset, out_dir, toon, assign, _link
from rbx_r6kit import base_body, face_plate, band, chevron, shield, flowing, rbox, HEAD_C
from rbx_character import Character
import rbx_premium as P

reset(); OUT = out_dir()

# ---------------------------------------------------------------- matériaux : armure rouge vif, tissu cramoisi sombre,
# sous-combinaison presque noire, argent -> lecture claire des volumes (v4 était rouge sur rouge)
suit  = toon('suit', '#1c0c12', shade='#0a0408', light='#34182a', ink=.4, rim=0)
armor = toon('armor', '#b4122c', shade='#4c0410', light='#f03448', line='#16040a', ink=.8, rim=0)
armd  = toon('armor_dk', '#6a0818', shade='#28020a', light='#9c1428', line='#16040a', ink=.7, rim=0)
cloth = toon('cloth', '#5e0a18', shade='#24030a', light='#8e1426', line='#0e0205', ink=.5, rim=.1, ao=.6)
lin   = toon('lining', '#1e060c', shade='#0c0205', light='#36101a', ink=.3, rim=0, ao=.7)
silv  = toon('silver', '#c8c4e4', shade='#6a6690', light='#ffffff', ink=.6, rim=.5, metal=.8, rough=.3)
plume = toon('plume', '#e0182c', shade='#7a0614', light='#ff6a50', root='#4a0410', grad='attr', sheen=.55, ink=.3, rim=0, ao=.35)
glow  = toon('glow', '#f4ecff', shade='#c49bff', light='#ffffff', ink=0, rim=0, ao=0, emit=1)
gem   = toon('gem', '#c88cff', shade='#7a2cff', light='#f0dcff', ink=0, rim=0, ao=0, emit=1)


def pyramid(name, center, half, height, mat):
    bm = bmesh.new(); c = Vector(center)
    base = [bm.verts.new(c + Vector((sx * half[0], sy * half[1], 0))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = bm.verts.new(c + Vector((0, 0, height))); bm.faces.new(base[::-1])
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = _link(bpy.data.objects.new(name, me))
    b = o.modifiers.new('bev', 'BEVEL'); b.width = .025; b.segments = 1
    return assign(o, mat)


def star(name, part, face, u, v, r, mat, lift):
    pts = []
    for i in range(8):
        a = math.pi / 2 - i * math.pi / 4; rr = r if i % 2 == 0 else r * .34
        pts.append((u + rr * math.cos(a), v + rr * math.sin(a)))
    return face_plate(name, part, face, pts, mat, depth=.05, lift=lift, bevel=.01)


ch = Character('CrimsonKnight')
base_body(ch, {'Torso': suit, 'Head': suit, 'arms': suit, 'legs': suit})
T = 'Torso'

# ---------------------------------------------------------------- torse (armure v4) + ceinture
ch.add(T, 'chest', [
    face_plate('chest', T, 'front', [(-.98, .98), (.98, .98), (.98, .1), (.45, -.08), (0, -.18), (-.45, -.08), (-.98, .1)], armor, depth=.1),
    face_plate('pecL', T, 'front', [(.04, .62), (.9, .74), (.9, .2), (.45, .05), (.04, -.06)], armor, depth=.05, lift=.1),
    face_plate('pecR', T, 'front', [(-.04, .62), (-.04, -.06), (-.45, .05), (-.9, .2), (-.9, .74)], armor, depth=.05, lift=.1),
    face_plate('ridge', T, 'front', [(-.05, .95), (.05, .95), (.05, -.1), (0, -.2), (-.05, -.1)], armor, depth=.06, lift=.15),
    face_plate('abs1', T, 'front', chevron(-.3, .82, .08, .18), armd, depth=.07),
    face_plate('abs2', T, 'front', chevron(-.5, .76, .08, .17), armd, depth=.07),
    face_plate('abs3', T, 'front', chevron(-.7, .7, .08, .16), armd, depth=.07),
    face_plate('sideL', T, 'left', shield(.85, .9, -.75, .45), armor, depth=.06),
    face_plate('sideR', T, 'right', shield(.85, .9, -.75, .45), armor, depth=.06),
    face_plate('back', T, 'back', shield(.92, .95, -.6, .5), armd, depth=.08)])
ch.add(T, 'belt', [face_plate('belt', T, f, [(-1.06, -.8), (1.06, -.8), (1.06, -.99), (-1.06, -.99)], suit, depth=.1) for f in ('front', 'back', 'left', 'right')]
       + [face_plate('buckle', T, 'front', [(-.24, -.72), (.24, -.72), (.22, -.92), (0, -1.12), (-.22, -.92)], silv, depth=.08, lift=.1)])
ch.add(T, 'gem_glow', face_plate('gem', T, 'front', [(-.07, -.8), (.07, -.8), (0, -.98)], gem, depth=.04, lift=.18, bevel=0))

# ---------------------------------------------------------------- tissu premium : mantelet déchiré, cape, jupe d'armure
ch.add(T, 'mantle', P.capelet('mantle', cloth, lin, margin=.16, front=3.45, back=3.1, tatter=.2, seed=5))
ch.add(T, 'clasps', [star('claspL', T, 'front', .45, .72, .17, silv, .3), star('claspR', T, 'front', -.45, .72, .17, silv, .3)])
ch.add(T, 'clasp_glow', [face_plate(f'cg{s}', T, 'front', [(.45 * s - .04, .72), (.45 * s, .77), (.45 * s + .04, .72), (.45 * s, .67)], gem,
                                    depth=.02, lift=.35, bevel=0) for s in (1, -1)])
ch.add(T, 'cape', P.cape('cape', cloth, lin, seed=11))
for leg, half in P.coat_skirt('fauld', cloth, lin, top=2.15, hem=0.95, margin=.12, flare=.22, opening=(.30, .62),
                              vent=.10, vent_from=.3, folds=10, amp=(.004, .05), back_drop=.15, tatter=.28,
                              tatter_n=11, seed=9, nv=12).items():
    ch.add(leg, 'fauld', half)

# ---------------------------------------------------------------- bras : épaulière bombée à 3 lames, brassard, gantelet
for side in ('Left', 'Right'):
    A = f'{side} Arm'
    ch.add(A, 'pauldron', P.pauldron('pl' + side, A, armor, trim=armd, lames=3))
    ch.add(A, 'bracer', band('brc' + side, A, -.42, .05, armor, inflate=.07, notch='down', notch_mat=armd))
    ch.add(A, 'gauntlet', band('gnt' + side, A, -.72, -.44, armor, inflate=.12, bevel=.04)
           + band('gnt2' + side, A, -1.0, -.72, armd, inflate=.06, bevel=.03))

# ---------------------------------------------------------------- jambes (armure v4)
for side, outer in (('Left', 'left'), ('Right', 'right')):
    Lg = f'{side} Leg'
    ch.add(Lg, 'thigh', [face_plate('th1' + side, Lg, 'front', [(-.9, .95), (.9, .95), (.9, .55), (0, .45), (-.9, .55)], armor, depth=.07),
                         face_plate('th2' + side, Lg, 'front', [(-.88, .5), (0, .4), (.88, .5), (.88, .2), (0, .1), (-.88, .2)], armor, depth=.07)])
    ch.add(Lg, 'knee', face_plate('knee' + side, Lg, 'front', [(-.85, .05), (0, .2), (.85, .05), (.6, -.3), (0, -.5), (-.6, -.3)], armor, depth=.12))
    ch.add(Lg, 'greave', band('grv' + side, Lg, -.78, -.3, armor, inflate=.07, notch='up', notch_mat=armd))
    ch.add(Lg, 'sabaton', band('sab' + side, Lg, -1.0, -.78, armd, inflate=.08, bevel=.03)
           + [face_plate('toe' + side, Lg, 'front', [(-1.05, -.8), (1.05, -.8), (1.05, -1.0), (-1.05, -1.0)], armor, depth=.12, lift=.08)])

# ---------------------------------------------------------------- casque (v4) + fentes lumineuses + panache plus court
S = (1.34, 1.36, 1.24); c = HEAD_C + Vector((0, 0, -.04))
helm = [rbox('helm', c, S, armor, .06, 2), pyramid('helmTop', c + Vector((0, 0, S[2] / 2 - .02)), (S[0] / 2, S[1] / 2), .62, armor),
        face_plate('hRidge', 'Head', 'front', [(-.06, 1.0), (.06, 1.0), (.06, -.95), (0, -1.08), (-.06, -.95)], armor, depth=.1, center=c, size=S),
        face_plate('hBrow', 'Head', 'front', [(-1, .62), (1, .62), (1, .34), (.1, .02), (0, -.04), (-.1, .02), (-1, .34)], armd, depth=.07, center=c, size=S),
        face_plate('hSlot', 'Head', 'front', [(-.95, .28), (.95, .28), (.95, -.16), (-.95, -.16)], suit, depth=.02, center=c, size=S),
        face_plate('hVisor', 'Head', 'front', [(-1, -.18), (-.12, -.12), (0, .0), (.12, -.12), (1, -.18), (.85, -.7), (0, -1.12), (-.85, -.7)], armor, depth=.08, center=c, size=S),
        face_plate('hBack', 'Head', 'back', [(-.06, 1.0), (.06, 1.0), (.06, -.95), (-.06, -.95)], armd, depth=.08, center=c, size=S)]
for f, sx in (('left', 1), ('right', -1)):
    hook = [(-.3, .7), (.25, .75), (.9, 1.45), (.2, 1.0)] if f == 'left' else [(.3, .7), (-.25, .75), (-.9, 1.45), (-.2, 1.0)]
    hook2 = [(-.4, -.2), (.2, -.1), (.75, .35), (.1, .15)] if f == 'left' else [(.4, -.2), (-.2, -.1), (-.75, .35), (-.1, .15)]
    helm += [face_plate(f'hHook{sx}', 'Head', f, hook, silv, depth=.08, center=c, size=S),
             face_plate(f'hHook2{sx}', 'Head', f, hook2, armor, depth=.06, center=c, size=S),
             face_plate(f'hCheek{sx}', 'Head', f, [(-1, .25), (.6, .25), (.3, -.8), (-1, -1)] if f == 'left' else [(1, .25), (-.6, .25), (-.3, -.8), (1, -1)], armd, depth=.05, center=c, size=S)]
ch.add('Head', 'helm', helm)
ch.add('Head', 'eyes_glow', [face_plate(f'eye{sx}', 'Head', 'front', ([(.1, .06), (.62, .24), (.6, .1), (.12, -.08)] if sx > 0 else [(-.12, -.08), (-.6, .1), (-.62, .24), (-.1, .06)]),
                                        glow, depth=.03, lift=.0, center=c, size=S, bevel=0) for sx in (1, -1)])
ch.add('Head', 'plume', flowing('plume', plume, c + Vector((0, .12, S[2] / 2 + .5)), (.25, .9, .45), count=26, length=(2.4, 3.3),
                                width=(.46, .7), spread=(.2, .1), gravity=4.6, sway=.35, wisps=.2, seed=13))

P.check_fit(ch, skip=('plume', 'eyes_glow', 'gem_glow', 'clasp_glow'), report=os.path.join(OUT, 'CrimsonKnight_fit.json'))
ch.build(OUT, atlas=2048, max_tris=19000, views=((25, 8), (155, 8), (90, 5), (0, 4)))
