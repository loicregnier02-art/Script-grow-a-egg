"""v7 : Chevalier Écarlate — repris d'après la fiche ref/FICHE.md (rouge sang, panache en arche, épaulières en écailles), PAR-DESSUS l'avatar R6 de base.
Heaume en écu pointu (visière qui se termine en pointe sous le menton, crête centrale qui monte en pointe,
ailerons en flammes sur les tempes, fente sombre + yeux blancs lumineux), énorme panache de mèches sculptées
(rbx_hair.lock) qui monte puis retombe derrière jusqu'aux cuisses, mantelet déchiré, plastron musclé à lames,
2 fermoirs étoile argentés, ceinture noire + boucle en écu, lambeaux de tissu aux hanches, épaulières à lames,
brassards, gantelets à griffes, cuissards à lames, genouillères pointues, jambières, solerets, longue cape
déchirée, épée à tranchant doré dans la main droite.
Pièces dynamiques (mouvement secondaire dans l'anim) : Head__mane, Torso__cape, Torso__mantle, Torso__tasset.
blender -b --factory-startup -P knight.py -- OUT"""
import sys, os, math, json, random
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get('RBX_KIT', os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender'))
sys.path[:0] = [os.path.join(HERE, 'tools'), KIT]
import bpy, bmesh
from mathutils import Vector
from rbx_blender import reset, out_dir, toon, assign, _link
from rbx_r6kit import base_body, face_plate, band, chevron, shield, rbox, cloth as cloth_shell
from rbx_blender import blob
from rbx_character import Character
from rbx_hair import hair_mat, lock
import rbx_premium as P

reset(); OUT = out_dir(); NAME = 'CrimsonKnight'

# ---------------------------------------------------------------- matériaux (la lumière est cuite par Character)
# hex de la réf. : base #6f2629, reflets #d54147, creux #27080b, intérieur noir, métal froid #868996
suit  = toon('suit', '#140a0c', ink=.4, rim=.1)
armor = toon('armor', '#7a2226', shade='#2a080b', light='#d54147', ink=.8, rim=.55)        # v7b : plus sombre (réf. 34 % de noir)
capem = toon('cape', '#1a0b0e', shade='#060203', light='#4e1418', ink=.4, rim=.25)          # cape noire doublée de rouge (réf.)
armd  = toon('armor_dk', '#4e1418', shade='#27080b', light='#7a2629', ink=.6, rim=.3)
cloth = toon('cloth', '#6f2629', shade='#3a1014', light='#9a3a3c', ink=.45, rim=.2)
clotd = toon('cloth_dk', '#502024', shade='#27080b', light='#6f2629', ink=.4, rim=.1)
lin   = toon('lining', '#0c0507', ink=.3, rim=0)
silv  = toon('silver', '#8f9ab0', shade='#4a4a5c', light='#d0d8ea', ink=.6, rim=.6)
belt  = toon('belt', '#141018', ink=.4, rim=.2)
gold  = toon('gold', '#e0a83c', ink=.5, rim=.6)
steel = toon('blade_dk', '#3a2a22', ink=.4, rim=.3)
grip  = toon('grip', '#2a1c1a', ink=.4)
glow  = toon('glow', '#f6f2ff', ink=0, rim=0, emit=1)
gemg  = toon('gem', '#9fd4ff', ink=0, rim=0, emit=1)
mane  = hair_mat('mane', '#9a1e1e', root='#3a0606', tip='#c0342c', shine='#e8786a', strands=.5, ring=.3)   # rouge sang (réf.), pas orange
maneu = hair_mat('mane_under', '#5e0e0e', root='#240404', tip='#8a1c18', ring=.12)


def slab(name, pts, plane, depth, mat, off=0.0, bevel=0.025):
    """Polygon 2D extrudé : plane 'xz' (épaisseur selon y, de off à off+depth) ou 'yz' (selon x)."""
    bm = bmesh.new()
    def V(a, b, t):
        return Vector((a, off + t, b)) if plane == 'xz' else Vector((off + t, a, b))
    f0 = bm.faces.new([bm.verts.new(V(a, b, 0)) for a, b in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f0])
    mv = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=V(0, 0, depth) - V(0, 0, 0), verts=mv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = _link(bpy.data.objects.new(name, me))
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = min(bevel, depth * .45); b.segments = 2; b.limit_method = 'ANGLE'
    return assign(o, mat)


def star4(name, part, u, v, r, mat, lift):
    """Fermoir : étoile à 4 branches longues + 4 courtes (boussole) posée sur la face avant."""
    pts = []
    for i in range(16):
        a = math.pi / 2 - i * math.pi / 8
        rr = r if i % 4 == 0 else (r * .62 if i % 2 == 0 else r * .34)
        pts.append((u + rr * math.cos(a), v + rr * math.sin(a)))
    return face_plate(name, part, 'front', pts, mat, depth=.05, lift=lift, bevel=.01)


def ring2d(u, v, r, n=14):
    return [(u + r * math.cos(2 * math.pi * i / n), v + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


ch = Character(NAME)
base_body(ch, {'Torso': suit, 'Head': suit, 'arms': suit, 'legs': suit})
T, H = 'Torso', 'Head'

# ---------------------------------------------------------------- plastron musclé à lames
ch.add(T, 'chest', [
    # v7b : cuirasse BOMBÉE (vraie coque sculptée autour du torse, pas une plaque) + pectoraux arrondis + abdos en lames
    cloth_shell(ch, 'cuirass', T, armd, inflate=.09, z0=-.74, z1=1.0, thick=.07, dome=.05, puff=.04, detail=3, lod=1600, seed=2),
    *[blob(f'pec{sx}', (sx * .47, -.62, 3.5), (.43, .13, .33), armor, rot=(0, 0, -8 * sx), subdiv=1, segs=20) for sx in (1, -1)],
    face_plate('ridge', T, 'front', [(-.06, .97), (.06, .97), (.06, -.12), (0, -.26), (-.06, -.12)], armor, depth=.06, lift=.2),
    *[blob(f'ab{k}{sx}', (sx * .22, -.61, 2.86 - k * .19), (.19, .07, .085), armor, subdiv=1, segs=14)
      for k in range(3) for sx in (1, -1)],
    *[blob(f'blade{sx}', (sx * .5, .62, 3.4), (.4, .1, .42), armor, subdiv=1, segs=20) for sx in (1, -1)],
    face_plate('spine', T, 'back', [(-.07, .95), (.07, .95), (.07, -.6), (0, -.72), (-.07, -.6)], armor, depth=.06, lift=.14)])
ch.add(T, 'clasps', [star4('claspL', T, .46, .72, .26, silv, .36), star4('claspR', T, -.46, .72, .26, silv, .36),
                     face_plate('ringL', T, 'front', ring2d(.46, .72, .1), belt, depth=.03, lift=.41, bevel=0),
                     face_plate('ringR', T, 'front', ring2d(-.46, .72, .1), belt, depth=.03, lift=.41, bevel=0)])
ch.add(T, 'clasp_glow', [face_plate(f'cg{k}', T, 'front', ring2d(u, .72, .055, 8), gemg, depth=.02, lift=.44, bevel=0)
                         for k, u in enumerate((.46, -.46))])
ch.add(T, 'belt', [face_plate('belt' + f, T, f, [(-1.06, -.78), (1.06, -.78), (1.06, -.99), (-1.06, -.99)], belt, depth=.1) for f in ('front', 'back', 'left', 'right')]
       + [face_plate('buckle', T, 'front', [(-.12, -.7), (.12, -.7), (.42, -.6), (.36, -.76), (.2, -.84), (.16, -.98),
                                             (0, -1.2), (-.16, -.98), (-.2, -.84), (-.36, -.76), (-.42, -.6)], silv, depth=.08, lift=.1),
          face_plate('buckleIn', T, 'front', [(-.08, -.76), (.08, -.76), (.07, -.92), (0, -1.04), (-.07, -.92)], belt, depth=.03, lift=.18, bevel=0)])
ch.add(T, 'gem_glow', face_plate('gem', T, 'front', [(-.04, -.78), (.04, -.78), (0, -.92)], gemg, depth=.02, lift=.21, bevel=0))

# ---------------------------------------------------------------- tissu : mantelet déchiré, lambeaux aux hanches, cape
ch.add(T, 'mantle', P.capelet('mantle', cloth, lin, margin=.17, front=3.74, back=3.3, tatter=.24, tatter_n=16, seed=5))
tas = P.coat_skirt('tasset', clotd, lin, top=2.1, hem=1.05, margin=.13, flare=.2, opening=(.22, .30), folds=10,
                   amp=(.004, .04), back_drop=.05, tatter=.34, tatter_n=13, seed=9, nv=10, split=False)
rs = random.Random(4); strips = []
for k in range(7):                                          # lambeaux longs et déchirés qui pendent de la ceinture, côté droit
    x0 = -.35 - k * .11 + rs.uniform(-.03, .03); y0 = -.55 + k * .14
    L = rs.uniform(1.0, 1.55)
    pts = [Vector((x0 - .02 * i * rs.uniform(.5, 1.5), y0 - .02 * i, 2.05 - L * i / 9)) for i in range(10)]
    strips.append(lock(f'strip{k}', pts, rs.uniform(.16, .24), cloth if k % 2 else clotd, thick=.18, grooves=1, groove=.2,
                       fork=.5, tip_w=.05, lod=80))
ch.add(T, 'tasset', [tas['Torso']] + strips)
ch.add(T, 'cape', P.cape('cape', capem, cloth, top=4.05, hem=.16, width=(2.1, 3.1), back=(.66, 1.2), folds=7,
                         tatter=.5, tatter_n=8, seed=11))

# ---------------------------------------------------------------- bras : épaulière à lames, lames du bras, coude, brassard, gantelet à griffes
for side in ('Left', 'Right'):
    A = f'{side} Arm'; sx = 1 if side == 'Left' else -1; ax = 1.5 * sx
    ch.add(A, 'pauldron', P.pauldron('pl' + side, A, armor, trim=armd, lames=4, drop=.2, margin=.06, flare=.035, dome=.1, tilt=.3))
    ch.add(A, 'upper', [band(f'ua{k}{side}', A, z0, z0 + .13, armd if k % 2 else armor, inflate=.05 + .012 * k, bevel=.03)
                        for k, z0 in enumerate((-.1, .04, .18))]
           + [slab(f'pspk{k}{side}', [(sx * (x0 - .1), 4.08), (sx * (x0 + .1), 4.08), (sx * (x0 + .06 + .1 * k), 4.42 + .1 * k)],
                   'xz', .14 - .02 * k, armd, off=-.07 - .02 * k) for k, x0 in enumerate((1.25, 1.55, 1.85))])
    ch.add(A, 'bracer', band('brc' + side, A, -.62, -.12, armor, inflate=.08, notch='down', notch_mat=armd)
           + [blob('elb' + side, (ax + .02 * sx, .5, 2.96), (.36, .14, .28), armor, subdiv=1, segs=18),
              slab('elbspk' + side, [(-.1, 3.05), (.1, 3.05), (0, 2.6)], 'yz', .1, armd, off=ax - .05)])
    ch.add(A, 'gauntlet', band('gnt' + side, A, -.86, -.62, armd, inflate=.1, bevel=.03)
           + band('gnt2' + side, A, -1.0, -.86, armor, inflate=.06, bevel=.02))
    claws = []
    for k, x in enumerate((-.33, -.11, .11, .33)):
        bm = bmesh.new(); base = Vector((ax + x, -.42, 2.06))
        b0 = [bm.verts.new(base + Vector(d)) for d in ((-.06, -.05, 0), (.06, -.05, 0), (.06, .07, 0), (-.06, .07, 0))]
        tip = bm.verts.new(base + Vector((0, -.26, -.44))); bm.faces.new(b0[::-1])
        for i in range(4):
            bm.faces.new((b0[i], b0[(i + 1) % 4], tip))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f'claw{side}{k}'); bm.to_mesh(me); bm.free()
        claws.append(assign(_link(bpy.data.objects.new(me.name, me)), armd))
    ch.add(A, 'claws', claws)

# ---------------------------------------------------------------- jambes : cuissard à lames, genouillère pointue, jambière, soleret
for side in ('Left', 'Right'):
    Lg = f'{side} Leg'
    lx = .5 if side == 'Left' else -.5
    ch.add(Lg, 'thigh', [r for k, z0 in enumerate((.68, .38, .1))
                         for r in band(f'th{k}{side}', Lg, z0, z0 + .26, armor if k % 2 == 0 else armd, inflate=.06 - .012 * k,
                                       bevel=.03, notch='down', notch_mat=armd if k % 2 == 0 else armor)])
    ch.add(Lg, 'knee', [blob('kneeCop' + side, (lx, -.6, .98), (.4, .2, .3), armor, subdiv=1, segs=20),
                        face_plate('knee' + side, Lg, 'front', [(-.6, .1), (0, .32), (.6, .1), (.4, -.25), (0, -.55), (-.4, -.25)],
                                   armd, depth=.08, lift=.2)])
    ch.add(Lg, 'greave', band('grv' + side, Lg, -.8, -.32, armor, inflate=.07, notch='up', notch_mat=armd)
           + [face_plate('shin' + side, Lg, 'front', [(-.1, -.3), (.1, -.3), (.1, -.78), (-.1, -.78)], armd, depth=.04, lift=.08)])
    ch.add(Lg, 'sabaton', band('sab' + side, Lg, -1.0, -.8, armd, inflate=.08, bevel=.03)
           + [face_plate('toe' + side, Lg, 'front', [(-1.05, -.8), (1.05, -.8), (1.05, -1.0), (0, -1.06), (-1.05, -1.0)], armor, depth=.14, lift=.08)])

# ---------------------------------------------------------------- heaume : écu pointu, crête, ailerons en flammes, fente + yeux
S = (1.36, 1.38, 1.26); c = Vector((0, 0, 4.48))
helm = [rbox('helm', c, S, armor, .08, 3),
        face_plate('hBrow', H, 'front', [(-1, .7), (1, .7), (1, .36), (.12, .08), (0, .02), (-.12, .08), (-1, .36)], armd, depth=.07, center=c, size=S),
        face_plate('hSlot', H, 'front', [(-.96, .3), (.96, .3), (.96, -.14), (-.96, -.14)], belt, depth=.02, center=c, size=S),
        *face_plate('hVisor', H, 'front', [(-1, -.16), (-.14, -.1), (0, .02), (.14, -.1), (1, -.16), (.86, -.72), (0, -1.36), (-.86, -.72)],
                    armor, depth=.09, center=c, size=S, panel=.22, panel_mat=armd),
        face_plate('hRidge', H, 'front', [(-.07, 1.0), (.07, 1.0), (.07, -1.2), (0, -1.36), (-.07, -1.2)], armor, depth=.11, lift=.02, center=c, size=S),
        face_plate('hBack', H, 'back', [(-.08, 1.0), (.08, 1.0), (.08, -.95), (-.08, -.95)], armd, depth=.08, center=c, size=S)]
for f, sx in (('left', 1), ('right', -1)):
    helm.append(face_plate(f'hCheek{sx}', H, f, [(-1, .22), (.7, .22), (.4, -.85), (-1, -1)] if f == 'left' else
                           [(1, .22), (-.7, .22), (-.4, -.85), (1, -1)], armd, depth=.05, center=c, size=S))
# sommet en pointe (pyramide basse) puis crête : lame verticale (plan yz) qui monte en pointe à l'avant
top = c.z + S[2] / 2
bm = bmesh.new(); bs = [bm.verts.new(Vector((sx_ * (S[0] / 2 - .04), sy_ * (S[1] / 2 - .04), top - .03)))
                        for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
ap = bm.verts.new(Vector((0, -.08, top + .34))); bm.faces.new(bs[::-1])
for i in range(4):
    bm.faces.new((bs[i], bs[(i + 1) % 4], ap))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('helmTop'); bm.to_mesh(me); bm.free()
helm.append(assign(_link(bpy.data.objects.new('helmTop', me)), armor)); top += .3
helm.append(slab('crest', [(-.72, top - .36), (-.5, top + .78), (-.3, top + .42), (-.12, top + .5), (.1, top + .26), (.5, top + .02), (.7, top - .36)],
                 'yz', .22, armor, off=-.11))
helm.append(slab('crest2', [(-.6, top - .36), (-.42, top + .26), (-.2, top + .06), (.3, top - .02), (.6, top - .36)],
                 'yz', .3, armd, off=-.15))
# ailerons en flammes (plan xz, épaisseur en y) sur les tempes : 3 pointes qui montent vers l'extérieur
for sx in (1, -1):
    hx = S[0] / 2 - .04
    pts = [(hx, c.z - .3), (hx + .26, c.z - .05), (hx + .12, c.z + .02), (hx + .42, c.z + .38), (hx + .18, c.z + .36),
           (hx + .44, c.z + 1.02), (hx + .1, c.z + .66), (hx - .04, c.z + .5)]
    helm.append(slab(f'fin{sx}', [(x * sx, z) for x, z in (pts if sx > 0 else pts[::-1])], 'xz', .42, armd, off=-.18))
    helm.append(slab(f'fin2{sx}', [(x * sx, z) for x, z in ([(hx, c.z - .1), (hx + .2, c.z + .12), (hx + .05, c.z + .18), (hx + .22, c.z + .46), (hx - .03, c.z + .3)]
                                                           if sx > 0 else [(hx - .03, c.z + .3), (hx + .22, c.z + .46), (hx + .05, c.z + .18), (hx + .2, c.z + .12), (hx, c.z - .1)])],
                     'xz', .3, armor, off=-.11))
for k, (y0, h) in enumerate(((.5, .55), (.62, .4), (.7, .28))):     # flammes de crête à l'arrière du heaume
    helm.append(slab(f'bflame{k}', [(y0 - .12, top - .4 - .25 * k), (y0 + .1, top - .4 - .25 * k), (y0 + .35, top - .4 - .25 * k + h),
                                     (y0 + .12, top - .25 - .25 * k)], 'yz', .12, armd if k % 2 else armor, off=-.06))
for sx in (1, -1):                                             # cornes de sourcil qui balayent vers l'arrière
    helm.append(slab(f'horn{sx}', [(-.66, c.z + .42), (-.5, c.z + .58), (.2, c.z + .9), (.5, c.z + 1.2), (-.1, c.z + .62)],
                     'yz', .1, armor, off=sx * .5 - .05))
ch.add(H, 'helm', helm)
ch.add(H, 'eyes_glow', [face_plate(f'eye{sx}', H, 'front', ([(.1, .04), (.66, .26), (.64, .08), (.12, -.1)] if sx > 0 else
                                                            [(-.12, -.1), (-.64, .08), (-.66, .26), (-.1, .04)]),
                                   glow, depth=.03, lift=.0, center=c, size=S, bevel=0) for sx in (1, -1)])

# ---------------------------------------------------------------- panache : grosses mèches sculptées qui montent puis retombent derrière
rnd = random.Random(13); plume = []; root = Vector((0, .2, top + .28))
def bez(p0, p1, p2, p3, n=20):
    return [(1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3 for t in (i / (n - 1) for i in range(n))]
for k in range(32):
    # réf. : jaillit du sommet, monte haut, s'arque vers l'arrière et retombe en cascade jusqu'aux mollets (côté +x)
    u = k / 31; side = rnd.uniform(-.1, .8)
    rise = 1.3 + 1.0 * math.sin(u * math.pi) * rnd.uniform(.8, 1.1)
    fall = rnd.uniform(4.8, 6.4) if k % 4 else rnd.uniform(1.8, 2.8)      # quelques mèches courtes qui rebiquent
    p0 = root + Vector((rnd.uniform(-.12, .12), rnd.uniform(-.15, .15), 0))
    p1 = p0 + Vector((side * .25, -.35 + .4 * u, rise + .3))
    p2 = p0 + Vector((side * .9 + .2, 1.6 + .6 * u, rise + .5))
    p3 = p0 + Vector((side * 1.2 + .4, 1.5 + .9 * u, rise + .2 - fall))
    w = rnd.uniform(.6, .85) * (1.1 if k % 4 else .8)
    plume.append(lock(f'mane{k}', bez(p0, p1, p2, p3), w, mane if k % 3 else maneu, thick=.5, grooves=3, groove=.35,
                      fork=.3, swell=.45, tip_w=.48, cup=.2, lod=260))
plume.append(rbox('maneSocket', root + Vector((0, -.05, -.12)), (.34, .5, .3), armd, .08, 2))
plume.append(blob('maneRing', root + Vector((0, -.05, .04)), (.24, .3, .08), silv, subdiv=1, segs=16))
ch.add(H, 'mane', plume)

# ---------------------------------------------------------------- épée (main droite), lame sombre à tranchant doré
d = Vector((0, -math.sin(math.radians(52)), -math.cos(math.radians(52)))); hand = Vector((-1.5, -.06, 2.2))
xw = Vector((1, 0, 0)); sword = []
def quad_blade(name, a, b, wa, wb, mat, th):
    bm = bmesh.new()
    pts = [a - xw * wa, b - xw * wb, b + xw * wb, a + xw * wa] if wb > 0 else [a - xw * wa, b, a + xw * wa]
    n = d.cross(xw).normalized()
    lo = [bm.verts.new(p - n * th) for p in pts]; hi = [bm.verts.new(p + n * th) for p in pts]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return assign(_link(bpy.data.objects.new(name, me)), mat)
g0 = hand - d * .5; g1 = hand + d * .42
sword += [quad_blade('grip', g0, g1, .07, .07, grip, .07), quad_blade('pommel', g0 - d * .14, g0, .1, .1, silv, .1),
          quad_blade('guard', g1, g1 + d * .12, .42, .3, silv, .09),
          quad_blade('blade', g1 + d * .12, g1 + d * 2.7, .17, .14, gold, .035), quad_blade('tip', g1 + d * 2.7, g1 + d * 3.15, .14, 0, gold, .035),
          quad_blade('fuller', g1 + d * .2, g1 + d * 2.6, .06, .05, steel, .05)]
ch.add('Right Arm', 'sword', sword)

# ---------------------------------------------------------------- contrôles + export
if os.environ.get('QUICK'):
    from quick_view import quick_view, hexrgb
    cols = {k: hexrgb(v) for k, v in dict(suit='#140a0c', armor='#7a2226', armor_dk='#4e1418', cloth='#6f2629', cloth_dk='#502024',
            lining='#0c0507', silver='#8f9ab0', belt='#141018', gold='#e0a83c', blade_dk='#3a2a22', grip='#2a1c1a',
            glow='#f6f2ff', gem='#9fd4ff', cape='#1a0b0e', mane='#9a1e1e', mane_under='#5e0e0e').items()}
    quick_view(ch, os.path.join(OUT, f'{NAME}_quick.png'), cols); sys.exit(0)
P.check_fit(ch, skip=('mane', 'eyes_glow', 'gem_glow', 'sword', 'cape', 'claws', 'tasset'), report=os.path.join(OUT, f'{NAME}_fit.json'))
DYN = {'Head__mane': {'preset': 'PLUME', 'root': [0, .2, round(top + .28 - 4.5, 3)], 'collide': ['Torso', 'Head']},
       'Torso__cape': {'preset': 'CAPE', 'collide': ['Torso', 'Left Leg', 'Right Leg']},
       'Torso__mantle': {'preset': 'TATTERS', 'pin': .55, 'collide': ['Torso', 'Left Arm', 'Right Arm']},
       'Torso__tasset': {'preset': 'TATTERS', 'collide': ['Left Leg', 'Right Leg']}}
json.dump(DYN, open(os.path.join(OUT, f'{NAME}_dynamics.json'), 'w'), indent=1)
ch.build(OUT, atlas=1024, max_tris=19000, views=((25, 8), (155, 8), (90, 5), (0, 4)))
