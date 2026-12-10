"""Personnages v3 : le corps R6 de base vient du GLB fourni (base/roblox_r6_ik_rig.glb), et l'armure / les
vêtements sont modélisés PAR-DESSUS, plaqués sur les blocs (plaques anguleuses découpées, extrudées, à arête).
blender -b --factory-startup -P characters_rig.py -- OUT knight|mage
-> OUT/<Nom>.fbx, <Nom>_atlas.png, previews (mêmes noms de MeshParts R6 que la v2 : R6Rig.luau les soude)."""
import sys, os, math, random
KIT = os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender')
sys.path.insert(0, KIT)
import bpy, bmesh
from mathutils import Vector, Matrix
from rbx_blender import reset, out_dir, painted, assign, blob, limb, _link, hexcol
from rbx_character import *

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, 'base', 'roblox_r6_ik_rig.glb')

reset(); OUT = out_dir()
who = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else 'knight'

# ------------------------------------------------------------------ corps de base (GLB)
def load_base():
    """Importe le rig R6 du GLB, le tourne de 180° (il regarde +Y, le kit veut -Y avec Right Arm en -X),
    renomme ses 6 meshes en parties R6 et renvoie {part: obj} + boîtes réelles {part: (centre, demi-tailles)}."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.animation_data_clear()
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
    parts, boxes = {}, {}
    rot = Matrix.Rotation(math.pi, 4, 'Z')
    for o in [o for o in new if o.type == 'MESH']:
        name = o.parent.name.rsplit('_', 1)[0]           # 'Right Arm_31' -> 'Right Arm'
        mw = o.matrix_world.copy(); o.parent = None
        o.data = o.data.copy(); o.data.transform(rot @ mw); o.matrix_world = Matrix.Identity(4)
        o.name = o.data.name = name
        lo = Vector([min(v.co[i] for v in o.data.vertices) for i in range(3)])
        hi = Vector([max(v.co[i] for v in o.data.vertices) for i in range(3)])
        boxes[name] = ((lo + hi) / 2, (hi - lo) / 2)
        for p in o.data.polygons:
            p.use_smooth = False
        parts[name] = o
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    for n, (c, h) in sorted(boxes.items()):
        print(f'[base] {n:10s} centre {tuple(round(v, 2) for v in c)} demi {tuple(round(v, 2) for v in h)}')
    assert boxes['Right Arm'][0].x < 0 < boxes['Left Arm'][0].x, 'orientation du GLB inattendue'
    return parts, boxes

# ------------------------------------------------------------------ matériau peint pour plaques
def plate_mat(name, top, bottom, mid, edge=.8, shade=(.5, 1.25), **kw):
    """painted() + reflets d'arêtes calculés avec le nœud Bevel (indépendant de la densité du maillage,
    contrairement à Pointiness) + dégradé vertical propre à chaque plaque (haut clair, bas sombre) = look peint main."""
    m = painted(name, top, bottom, mid=mid, edge=0, **kw); nt = m.node_tree; N, L = nt.nodes, nt.links
    em = next(n for n in N if n.type == 'EMISSION'); src = em.inputs['Color'].links[0].from_socket
    at_ = N.new('ShaderNodeAttribute'); at_.attribute_name = 'grad'
    rng = N.new('ShaderNodeMapRange'); rng.inputs[3].default_value, rng.inputs[4].default_value = shade
    L.new(at_.outputs['Fac'], rng.inputs[0])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(src, mul.inputs[6]); L.new(rng.outputs[0], mul.inputs[7])
    bev = N.new('ShaderNodeBevel'); bev.samples = 8; bev.inputs['Radius'].default_value = .035
    geo = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(bev.outputs[0], dot.inputs[0]); L.new(geo.outputs['Normal'], dot.inputs[1])
    er = N.new('ShaderNodeMapRange'); er.inputs[1].default_value = .985; er.inputs[2].default_value = .85
    er.inputs[4].default_value = edge; L.new(dot.outputs['Value'], er.inputs[0])
    hi = N.new('ShaderNodeMix'); hi.data_type = 'RGBA'; hi.blend_type = 'SCREEN'
    L.new(er.outputs[0], hi.inputs['Factor']); L.new(mul.outputs[2], hi.inputs[6])
    hi.inputs[7].default_value = [c + (1 - c) * .55 for c in hexcol(top)[:3]] + [1]
    L.new(hi.outputs[2], em.inputs['Color'])
    return m

# ------------------------------------------------------------------ plaques anguleuses
FACES = {  # normal, U (droite vue de face), V (haut)
    'front': ((0, -1, 0), (1, 0, 0), (0, 0, 1)), 'back': ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    'left': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 'right': ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
    'top': ((0, 0, 1), (1, 0, 0), (0, 1, 0)), 'bottom': ((0, 0, -1), (1, 0, 0), (0, -1, 0))}

def jplate(name, box, face, poly, mat, t=0.08, ridge=0.0, lift=0.0, bevel=0.022, tilt=0.0):
    """Plaque découpée selon un polygone 2D (coordonnées normalisées -1..1 de la face, on peut déborder)
    posée sur la face `face` de la boîte `box` = (centre, demi-tailles) et extrudée de t vers l'extérieur.
    ridge : arête centrale (la face extérieure monte vers u=0) ; lift : décolle la plaque du bloc ;
    tilt : la plaque s'écarte du bloc vers le bas (v=-1) de tilt studs (jupes, tassettes)."""
    c, h = box; n, U, V = (Vector(a) for a in FACES[face])
    hn = abs(n.dot(h)); hu = abs(U.dot(h)); hv = abs(V.dot(h))
    pts = [Vector(p) for p in poly]
    area = sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts)))
    if area > 0:  # (sommets dans l'ordre horaire) -> CCW
        pts.reverse()
    umax = max(abs(p.x) for p in pts) or 1
    bm = bmesh.new()
    def P(p, off):
        sk = tilt * (1 - p.y) / 2
        return Vector(c) + n * (hn + lift + sk + off) + U * p.x * hu + V * p.y * hv
    bot = [bm.verts.new(P(p, -0.01)) for p in pts]
    top = [bm.verts.new(P(p, t + ridge * (1 - abs(p.x) / umax))) for p in pts]
    bm.faces.new(bot)
    bm.faces.new(list(reversed(top)))
    k = len(pts)
    for i in range(k):
        bm.faces.new((bot[i], bot[(i + 1) % k], top[(i + 1) % k], top[i]))
    if ridge:  # coupe le dessus en deux pans le long de l'arête (vrai biseau, pas une face tordue)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    vlo = min(p.y for p in pts); vhi = max(p.y for p in pts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    g = me.attributes.new('grad', 'FLOAT', 'POINT')
    for i, d in enumerate(g.data):
        d.value = (pts[i % k].y - vlo) / max(vhi - vlo, 1e-4)
    o = _link(bpy.data.objects.new(name, me))
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2
        b.limit_method = 'ANGLE'; b.angle_limit = math.radians(35); b.harden_normals = False
    return assign(o, mat)

def teeth(u0, u1, v, n, amp, seed, down=True):
    """Bord dentelé de u0 à u1 autour de v : dents irrégulières (amp>0 vers le bas si down)."""
    r = random.Random(seed); out = []
    for i in range(n * 2 + 1):
        u = u0 + (u1 - u0) * i / (n * 2)
        d = 0 if i % 2 == 0 else amp * r.uniform(.55, 1.15)
        out.append((u, v - d if down else v + d))
    return out

def band(name, box, v0, v1, mat, t=0.07, n=3, amp_lo=0.0, amp_hi=0.0, seed=1, faces=('front', 'back', 'left', 'right'), ridge=0.0, lift=0.0):
    """Anneau anguleux autour d'un bloc (4 plaques qui se recouvrent aux coins) entre v0 (bas) et v1 (haut),
    bords inférieur/supérieur dentelés."""
    out = []
    for j, f in enumerate(faces):
        n_, U, V = (Vector(a) for a in FACES[f]); hu = abs(U.dot(box[1]))
        e = 1 + (t + .01 + lift) / hu
        lo = teeth(-e, e, v0, n, amp_lo, seed + j, down=True)
        hi = teeth(e, -e, v1, n, amp_hi, seed + 10 + j, down=False)
        out.append(jplate(f'{name}_{f}', box, f, lo + hi, mat, t=t, ridge=ridge, lift=lift))
    return out

def mirror(poly):
    return [(-u, v) for u, v in reversed(poly)]

def chevron(v_top, depth, h, w=1.05, tip=0.0):
    """Chevron (V pointant vers le bas) sur toute la largeur : bord haut à v_top, pointe à v_top-depth."""
    return [(-w, v_top), (0, v_top - depth + tip), (w, v_top), (w, v_top - h), (0, v_top - depth - h), (-w, v_top - h)]

def sub(box, z0, z1):
    """Sous-boîte d'un bloc entre les hauteurs normalisées z0..z1."""
    c, h = box; zc = c.z + h.z * (z0 + z1) / 2
    return (Vector((c.x, c.y, zc)), Vector((h.x, h.y, h.z * (z1 - z0) / 2)))

def grow(box, d):
    return (box[0], box[1] + Vector((d, d, d)))

# ------------------------------------------------------------------ CHEVALIER ÉCARLATE
if who == 'knight':
    base, B = load_base()
    under = painted('under', '#2a1d26', '#070407', ao=.8, rough=.6)
    armor = plate_mat('armor', '#ff3048', '#3a040e', '#c0102a', edge=.85, ao=.8, rough=.3, metal=.5, noise=.1)
    armor2 = plate_mat('armor_dk', '#d01a34', '#1e0207', '#7a0a1c', edge=.7, ao=.8, rough=.35, metal=.5, noise=.1)
    plume = painted('plume', '#ff6a4a', '#5a0610', grad='attr', mid='#e01a2c', lines=.4, ao=.45, noise=.12)
    cloth = painted('cape', '#a8182c', '#22030a', ao=.65, lines=.2, mid='#6a0c1c')
    eyes = painted('eyes', '#ffffff', '#c49bff', ao=0, emit=1)
    gem = painted('gem', '#e6c8ff', '#8a3cff', ao=0, emit=1)

    ch = Character('CrimsonKnight')
    for part, o in base.items():                       # le corps du GLB = base noire sous l'armure
        assign(o, under); ch.pieces.append((part, None, [o]))

    T = B['Torso']; H = B['Head']
    # --- torse : plastron en chevrons, crocs latéraux, ceinture à boucle pointue + gemme
    ch.add('Torso', 'chest', [
        jplate('chest', T, 'front', [(-1.04, 1.04), (1.04, 1.04), (1.04, .38), (.55, .12), (0, -.22), (-.55, .12), (-1.04, .38)], armor, t=.1, ridge=.09),
        jplate('chest2', T, 'front', chevron(-.02, .42, .2, w=.86), armor, t=.08, ridge=.05),
        jplate('chestL', T, 'front', [(1.04, .18), (1.04, -.6), (.5, -.3)], armor2, t=.07),
        jplate('chestR', T, 'front', mirror([(1.04, .18), (1.04, -.6), (.5, -.3)]), armor2, t=.07),
        jplate('collar', T, 'top', [(-1.04, -1.04), (1.04, -1.04), (1.04, -.3), (.45, -.1), (-.45, -.1), (-1.04, -.3)], armor2, t=.06)])
    ch.add('Torso', 'back', [
        jplate('back', T, 'back', [(-1.04, 1.04), (1.04, 1.04), (1.04, -.1), (.4, -.45), (0, -.2), (-.4, -.45), (-1.04, -.1)], armor2, t=.07, ridge=.05),
        jplate('sideL', T, 'left', [(-1.1, 1.04), (1.1, 1.04), (1.1, .3), (0, .05), (-1.1, .3)], armor, t=.06),
        jplate('sideR', T, 'right', [(-1.1, 1.04), (1.1, 1.04), (1.1, .3), (0, .05), (-1.1, .3)], armor, t=.06)])
    ch.add('Torso', 'belt', band('belt', T, -.98, -.72, armor, t=.08, n=4, amp_hi=.08, seed=3) + [
        jplate('buckle', T, 'front', [(-.32, -.62), (.32, -.62), (.32, -.88), (0, -1.12), (-.32, -.88)], armor, t=.15, ridge=.06)])
    ch.add('Torso', 'gem_glow', jplate('gem', T, 'front', [(-.12, -.76), (0, -.66), (.12, -.76), (0, -.92)], gem, t=.2, ridge=.04, bevel=.01))
    ch.add('Torso', 'gorget', rbox('gorget', T[0] + Vector((0, .02, T[1].z + .1)), (1.3, 1.1, .26), armor2, .05, 2))
    ch.add('Torso', 'cape', cape('cape', cloth, width=2.3, length=3.7, folds=7, tatter=.75, flare=.55, seed=11))

    # --- bras : épaulière-boîte (dessus + 4 côtés à bord dentelé), bandes en dents, avant-bras, gantelet
    for side, sx in (('Left', 1), ('Right', -1)):
        A = B[f'{side} Arm']; arm = f'{side} Arm'; out = 'left' if sx > 0 else 'right'
        ch.add(arm, 'pauldron', band('paul' + side, A, .25, 1.06, armor, t=.11, n=3, amp_lo=.16, seed=20 + sx) + [
            jplate('paulTop' + side, A, 'top', [(-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, 1.2)], armor, t=.09, lift=.06, ridge=.0),
            jplate('paulFin' + side, A, out, [(-1.1, .95), (1.1, .95), (1.1, .5), (.4, .62), (0, .32), (-.4, .62), (-1.1, .5)], armor2, t=.07, lift=.11, ridge=.05)])
        ch.add(arm, 'bracer', band('brac' + side, A, -.3, .02, armor, t=.08, n=3, amp_lo=.1, amp_hi=.12, seed=30 + sx))
        ch.add(arm, 'gauntlet', band('gaunt' + side, A, -1.04, -.62, armor2, t=.09, n=3, amp_hi=.14, seed=40 + sx) + [
            jplate('knuck' + side, A, 'bottom', [(-1.15, -1.15), (1.15, -1.15), (1.15, 1.15), (-1.15, 1.15)], armor2, t=.05)])

    # --- jambes : tassettes, chevrons cuisse / genou / tibia, bandes, solerets
    for side, sx in (('Left', 1), ('Right', -1)):
        L = B[f'{side} Leg']; leg = f'{side} Leg'
        ch.add(leg, 'tasset', [jplate('tas' + side, L, 'front', [(-1.02, 1.0), (1.02, 1.0), (1.02, .55), (.5, .35), (0, .1), (-.5, .35), (-1.02, .55)], armor, t=.08, ridge=.06, tilt=.05),
                                jplate('tasS' + side, L, 'left' if sx > 0 else 'right', [(-1.0, 1.0), (1.0, 1.0), (1.0, .45), (0, .2), (-1.0, .45)], armor2, t=.07)])
        ch.add(leg, 'thigh', band('thigh' + side, L, .02, .22, armor2, t=.06, n=3, amp_lo=.08, seed=50 + sx))
        ch.add(leg, 'knee', [jplate('knee' + side, L, 'front', [(-.75, -.05), (0, .2), (.75, -.05), (.6, -.38), (0, -.5), (-.6, -.38)], armor, t=.13, ridge=.07)])
        ch.add(leg, 'greave', band('grv' + side, L, -.78, -.48, armor, t=.07, n=3, amp_hi=.14, seed=60 + sx) + [
            jplate('shin' + side, L, 'front', chevron(-.5, .3, .16, w=1.03), armor, t=.09, ridge=.05)])
        ch.add(leg, 'sabaton', band('sab' + side, L, -1.04, -.8, armor2, t=.09, n=2, amp_hi=.06, seed=70 + sx) + [
            jplate('toe' + side, L, 'front', [(-1.05, -.78), (1.05, -.78), (1.05, -1.04), (-1.05, -1.04)], armor, t=.18, ridge=.08)])

    # --- casque : coque anguleuse, visière en V (front + garde basse en pointe), fentes des yeux,
    #     crête pointue, ailerons-cornes balayés vers l'arrière (signature du perso), panache
    hc, hh = H; HB = (hc + Vector((0, 0, .03)), Vector((hh.x + .06, hh.y + .06, hh.z + .08)))
    ch.add('Head', 'helmet', [
        rbox('helm', HB[0], HB[1] * 2, armor2, .07, 2),
        jplate('brow', HB, 'front', [(-1.02, 1.02), (1.02, 1.02), (1.02, .34), (.14, .02), (0, -.06), (-.14, .02), (-1.02, .34)], armor, t=.1, ridge=.12),
        jplate('mask', HB, 'front', [(-1.02, .1), (-.2, -.3), (0, -.2), (.2, -.3), (1.02, .1), (1.02, -.6), (.32, -1.0), (0, -1.3), (-.32, -1.0), (-1.02, -.6)], armor, t=.1, ridge=.13),
        jplate('crest', HB, 'front', [(-.2, .7), (0, 1.75), (.2, .7)], armor, t=.12, ridge=.06),
        jplate('crestTop', HB, 'top', [(-.14, -1.05), (.14, -1.05), (.1, .9), (-.1, .9)], armor, t=.16, ridge=.06),
        jplate('helmBack', HB, 'back', [(-1.02, 1.02), (1.02, 1.02), (1.02, -.4), (.5, -.8), (0, -.55), (-.5, -.8), (-1.02, -.4)], armor, t=.06)])
    ch.add('Head', 'horns', [jplate('horn' + s, HB, s, [(-.95, .2), (-.6, .62), (.05, 1.05), (.75, 2.05), (.45, 1.0), (.95, .55), (.85, -.05), (-.1, -.15)] if s == 'left'
                                    else mirror([(-.95, .2), (-.6, .62), (.05, 1.05), (.75, 2.05), (.45, 1.0), (.95, .55), (.85, -.05), (-.1, -.15)]),
                                    armor, t=.13, ridge=.07, lift=.0) for s in ('left', 'right')])
    eye = [(.16, -.13), (.92, .2), (.9, .08), (.22, -.22)]
    ch.add('Head', 'eyes_glow', [jplate('eyeL', HB, 'front', eye, eyes, t=.05, bevel=.008),
                                 jplate('eyeR', HB, 'front', mirror(eye), eyes, t=.05, bevel=.008)])
    top = hc + Vector((0, .3, hh.z + .2))
    ch.add('Head', 'plume', mane('plume', top, (0, .7, 1), plume, count=64, length=(3.0, 4.2), width=(.6, 1.0),
                                 spread=(.26, .1), gravity=3.2, curl=0, seed=9, center=hc + Vector((0, 0, -.3))))
    ch.build(OUT, atlas=2048, max_tris=19000)

# ------------------------------------------------------------------ MAGE D'OMBRE
else:
    base, B = load_base()
    skin = painted('skin', '#f2c9a0', '#b07a55', ao=.6)
    shirt = painted('shirt', '#2a2540', '#0d0b16', ao=.65, lines=.12)
    coatm = painted('coat', '#5a49a8', '#140f2c', ao=.7, lines=.22, mid='#33296a', noise=.08)
    trim = painted('trim', '#ffd27a', '#7a4a10', ao=.5, edge=.6, metal=.9, rough=.3)
    leather = painted('leather', '#6a4630', '#1e120b', ao=.65, edge=.35, lines=.1)
    scarf = painted('scarf', '#9a4dff', '#2a0a5a', ao=.6, lines=.25, mid='#6a26c4')
    shade = painted('shade', '#07050b', '#000000', ao=0)
    eyes = painted('eyes', '#f4ecff', '#a56cff', ao=0, emit=1)
    rune = painted('rune', '#e0c2ff', '#7a2cff', ao=0, emit=1)

    ch = Character('ShadowMage')
    mats = {'Torso': shirt, 'Head': shade, 'Left Arm': skin, 'Right Arm': skin, 'Left Leg': shirt, 'Right Leg': shirt}
    for part, o in base.items():
        assign(o, mats[part]); ch.pieces.append((part, None, [o]))
    T = B['Torso']; H = B['Head']
    # manteau : coque sur le torse + pans + revers dorés ; écharpe-cape sur les épaules (comme la réf. pirate)
    ch.add('Torso', 'coat', coat('coat', coatm, trim=trim, length=1.7, open_front=True, collar=False))
    ch.add('Torso', 'scarf', [rbox('scarf', T[0] + Vector((0, .05, .98)), (2.3, 1.3, .34), scarf, .14, 3),
                              jplate('scarfV', grow(T, .1), 'front', [(-1.1, 1.0), (1.1, 1.0), (0, .05)], scarf, t=.12, ridge=.06, bevel=.05),
                              jplate('scarfB', grow(T, .1), 'back', [(-1.1, 1.0), (1.1, 1.0), (.4, .25), (0, .45), (-.4, .25)], scarf, t=.1, bevel=.05)])
    # bretelles cuir à boucles + ceinturon garni de sacoches
    for s in (1, -1):  # bretelles cuir plaquées sur le manteau, boucle dorée
        ch.add('Torso', f'strap{s}', [jplate(f'strap{s}', grow(T, .08), 'front', [(.42 * s - .1, 1.05), (.42 * s + .1, 1.05), (.42 * s + .1, -.75), (.42 * s - .1, -.75)], leather, t=.06, bevel=.015),
                                      jplate(f'clip{s}', grow(T, .14), 'front', [(.42 * s - .14, .3), (.42 * s + .14, .3), (.42 * s + .14, .14), (.42 * s - .14, .14)], trim, t=.05, bevel=.012)])
    ch.add('Torso', 'belt', belt('belt', leather, buckle=trim, z=-.82, pouches=5, pouch_mat=leather, pad=.12))
    ch.add('Torso', 'rune_glow', jplate('rune', grow(T, .08), 'front', [(-.12, .3), (0, .45), (.12, .3), (0, .15)], rune, t=.06, bevel=.01))
    for side in ('Left', 'Right'):
        arm = f'{side} Arm'
        # manche retroussée au coude (avant-bras nu, comme les réfs) + gant cuir
        ch.add(arm, 'sleeve', sleeve('sl' + side, arm, coatm, cuff=coatm, z0=-.05, z1=1.0, pad=.1))
        ch.add(arm, 'cuffband', shell('cb' + side, arm, trim, pad=.16, z0=-.12, z1=-.02, bevel=.03))
        ch.add(arm, 'glove', rbox('gl' + side, at(arm, (0, 0, -.82)), (1.1, 1.1, .4), leather, .1))
    ch.add('Torso', 'boots', boots(leather, sole=shade, height=.9))
    hc = H[0]
    ch.add('Head', 'hood', [rbox('hood', hc + Vector((0, .1, .08)), (1.6, 1.55, 1.5), coatm, .4, 4),
                            rbox('hood_tip', hc + Vector((0, .75, .3)), (.8, .6, .8), coatm, .3, 3, rot=(-35, 0, 0)),
                            rbox('rim_top', hc + Vector((0, -.69, .66)), (1.56, .2, .2), coatm, .08, 2),
                            rbox('rim_l', hc + Vector((.72, -.69, -.02)), (.2, .2, 1.4), coatm, .08, 2),
                            rbox('rim_r', hc + Vector((-.72, -.69, -.02)), (.2, .2, 1.4), coatm, .08, 2)])
    ch.add('Head', 'eyes_glow', [rbox(f'eye{s}', hc + Vector((.26 * s, -.7, .06)), (.28, .04, .08), eyes, .02, 1, rot=(0, -10 * s, 0)) for s in (1, -1)])
    ch.build(OUT, atlas=2048)
