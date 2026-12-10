"""ARÈNE DE L'ÉVEIL : salle du trône gothique (design original, inspiré du fond de la réf. : piliers très hauts cerclés
d'or, hautes fenêtres bleu-gris, large escalier qui monte à un trône à dossier en ogive, brume, sol rouge-brun).

Une seule source de vérité : la liste PIECES (boîtes orientées) + LIGHTS + FIRES.
  - build_blender()  -> le décor de la cinématique (matériaux PBR, biseaux, brume, rayons de lumière, feux animés)
  - write_luau(path) -> roblox/luau/ArenaData.luau (mêmes pièces en coordonnées Roblox), construit en jeu par
                        ArenaGen.luau (Parts + matériaux Roblox + PointLights + Fire + Atmosphere)
Coordonnées Blender : 1 unité = 1 stud, Z en haut. Le lanceur est à l'origine et regarde -Y (vers le trône).
Le cercle d'invocation est sur le tapis en (0, -7) ; l'escalier commence en y = -19.

  blender -b --factory-startup -P arena.py -- OUT      # aperçus + ArenaData.luau
"""
import math, os, sys, random

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ palette (hex de la réf. salle_analysis)
# key: (couleur, rugosité, métal, matériau Roblox, émission)
MATS = {
    'floor':   ('#3a2326', .32, 0, 'Slate', 0),
    'stone':   ('#6c5a60', .8, 0, 'Limestone', 0),
    'stone_dk':('#3a3038', .85, 0, 'Slate', 0),
    'step':    ('#6c4f54', .7, 0, 'Limestone', 0),
    'gold':    ('#b89058', .35, .9, 'Metal', 0),
    'carpet':  ('#601812', .95, 0, 'Fabric', 0),
    'carpet_b':('#b08a50', .6, .5, 'Fabric', 0),
    'window':  ('#9fb2cc', .5, 0, 'Glass', 2.2),
    'mullion': ('#1c1a22', .7, 0, 'Metal', 0),
    'wood':    ('#24161a', .7, 0, 'Wood', 0),
    'throne':  ('#2a1418', .45, .2, 'Marble', 0),
    'cushion': ('#7a1418', .9, 0, 'Fabric', 0),
    'iron':    ('#1a1a20', .5, .8, 'Metal', 0),
    'statue':  ('#5a5560', .85, 0, 'Concrete', 0),
    'ceiling': ('#141016', .9, 0, 'Slate', 0),
    'ember':   ('#ff7a2a', .5, 0, 'Neon', 6.0),
    'banner':  ('#4a0e12', .95, 0, 'Fabric', 0),
}

PIECES, LIGHTS, FIRES = [], [], []
W, Y0, Y1, H = 15.0, 21.0, -36.0, 30.0           # demi-largeur, mur des portes, mur du fond, hauteur
STAIR_Y, STEPS, RISE, RUN = -19.0, 9, .55, .72   # escalier vers l'estrade
DAIS_Z = STEPS * RISE
PILLAR_Y = (15, 9, 3, -3, -9, -15)


def box(name, c, s, mat, rot=(0, 0, 0), bevel=.06):
    PIECES.append(dict(name=name, c=tuple(c), s=tuple(s), rot=tuple(rot), mat=mat, bevel=bevel))


def arch(name, x, ya, yb, z, rise, mat, th=(1.4, .8), n=9):
    """Arc en ogive entre deux piliers (dans le plan yz) : n voussoirs orientés le long d'un arc brisé."""
    pts = [(ya + (yb - ya) * (i / n), z + rise * (1 - abs(2 * i / n - 1) ** 1.6)) for i in range(n + 1)]   # ogive
    for i in range(n):
        (y0, z0), (y1, z1) = pts[i], pts[i + 1]
        L = math.hypot(y1 - y0, z1 - z0); ang = math.degrees(math.atan2(z1 - z0, y1 - y0))
        box(f'{name}_{i}', (x, (y0 + y1) / 2, (z0 + z1) / 2), (th[0], L + .12, th[1]), mat, rot=(ang, 0, 0), bevel=.05)


def layout():
    PIECES.clear(); LIGHTS.clear(); FIRES.clear()
    # sol, plafond, murs
    box('Floor', (0, (Y0 + Y1) / 2, -.5), (2 * W + 6, Y0 - Y1 + 4, 1), 'floor', bevel=0)
    box('Ceiling', (0, (Y0 + Y1) / 2, H + .5), (2 * W + 6, Y0 - Y1 + 4, 1), 'ceiling', bevel=0)
    for sx in (1, -1):
        box(f'Wall{sx}', (sx * (W + 1), (Y0 + Y1) / 2, H / 2), (2, Y0 - Y1 + 4, H), 'stone_dk', bevel=0)
        box(f'Wainscot{sx}', (sx * (W - .1), (Y0 + Y1) / 2, 1.2), (.6, Y0 - Y1, 2.4), 'stone', bevel=.08)
    box('WallDoors', (0, Y0 + 1, H / 2), (2 * W + 4, 2, H), 'stone_dk', bevel=0)
    box('WallBack', (0, Y1 - 1, H / 2), (2 * W + 4, 2, H), 'stone_dk', bevel=0)

    # colonnade : 2 rangées de piliers cerclés d'or + arcs brisés + nervures du plafond
    for sx in (1, -1):
        x = sx * 9.0
        for k, y in enumerate(PILLAR_Y):
            n = f'P{sx}_{k}'
            box(n + 'base', (x, y, .6), (3.2, 3.2, 1.2), 'stone', bevel=.1)
            box(n + 'base2', (x, y, 1.5), (2.7, 2.7, .6), 'gold', bevel=.06)
            box(n + 'shaft', (x, y, 11.8), (2.2, 2.2, 20), 'stone', bevel=.15)
            for cx, cy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):          # bandeaux dorés verticaux sur les arêtes
                box(n + f'gold{cx}{cy}', (x + cx * 1.06, y + cy * 1.06, 11.8), (.3, .3, 20), 'gold', bevel=.04)
            for z in (5.0, 18.5):
                box(n + f'ring{z}', (x, y, z), (2.5, 2.5, .35), 'gold', bevel=.04)
            box(n + 'cap', (x, y, 22.2), (3.0, 3.0, .9), 'gold', bevel=.08)
            box(n + 'cap2', (x, y, 23.0), (3.4, 3.4, .7), 'stone', bevel=.08)
        for k in range(len(PILLAR_Y) - 1):
            arch(f'Arch{sx}_{k}', x, PILLAR_Y[k] - 1.2, PILLAR_Y[k + 1] + 1.2, 23.3, 4.2, 'stone')
        # arcs doubleaux qui traversent la nef (nervures du plafond)
    for k, y in enumerate(PILLAR_Y):
        for sx in (1, -1):
            pts = [(sx * 9.0 * (1 - i / 6), 23.4 + 5.2 * (1 - (1 - i / 6) ** 1.8)) for i in range(7)]
            for i in range(6):
                (x0, z0), (x1, z1) = pts[i], pts[i + 1]
                L = math.hypot(x1 - x0, z1 - z0); ang = math.degrees(math.atan2(z1 - z0, x1 - x0))
                box(f'Rib{k}{sx}_{i}', ((x0 + x1) / 2, y, (z0 + z1) / 2), (L + .12, .9, .7), 'stone_dk', rot=(0, -ang, 0), bevel=.04)

    # hautes fenêtres en ogive sur les murs, entre les piliers + rayons de lumière froids
    for sx in (1, -1):
        for k in range(len(PILLAR_Y) - 1):
            y = (PILLAR_Y[k] + PILLAR_Y[k + 1]) / 2; x = sx * (W - .05); n = f'Win{sx}_{k}'
            box(n, (x, y, 13), (.3, 3.4, 15), 'window', bevel=0)
            for i in range(5):                                           # pointe en ogive
                box(n + f'top{i}', (x, y, 20.5 + i * .45), (.3, 3.4 * (1 - (i + 1) / 6) ** .7, .46), 'window', bevel=0)
            box(n + 'mv', (x - sx * .05, y, 15), (.35, .22, 19), 'mullion', bevel=0)
            for z in (8.5, 13, 17.5):
                box(n + f'mh{z}', (x - sx * .05, y, z), (.35, 3.4, .2), 'mullion', bevel=0)
            box(n + 'sill', (x - sx * .3, y, 5.3), (.8, 4.0, .4), 'stone', bevel=.05)
            if k in (1, 2, 3):
                LIGHTS.append(dict(kind='SPOT', name=f'Shaft{sx}_{k}', pos=(x - sx * 1, y, 19), look=(-sx * 6, y - 3, 0),
                                   color='#9fb4ff', energy=16000, spot=30, range=60))

    # tapis rouge à liseré or, des portes au pied de l'escalier, puis sur les marches
    box('Carpet', (0, (Y0 + STAIR_Y) / 2, .03), (4.4, Y0 - STAIR_Y, .06), 'carpet', bevel=0)
    for sx in (1, -1):
        box(f'CarpetB{sx}', (sx * 2.35, (Y0 + STAIR_Y) / 2, .035), (.3, Y0 - STAIR_Y, .07), 'carpet_b', bevel=0)

    # escalier large + estrade + tapis sur les marches
    for i in range(STEPS):
        y = STAIR_Y - RUN * i - RUN / 2; z = RISE * (i + 1) / 2
        box(f'Step{i}', (0, y - (STEPS - i) * 0, z), (16 - i * .3, RUN + .02, RISE * (i + 1)), 'step', bevel=.04)
        box(f'StepCarpet{i}', (0, y, RISE * (i + 1) + .02), (4.4, RUN + .02, .05), 'carpet', bevel=0)
        box(f'StepNose{i}', (0, y + RUN / 2 - .05, RISE * (i + 1) - .04), (16 - i * .3 + .1, .16, .14), 'gold', bevel=.02)
    dy0 = STAIR_Y - RUN * STEPS
    box('Dais', (0, (dy0 + Y1) / 2, DAIS_Z / 2), (18, dy0 - Y1, DAIS_Z), 'step', bevel=.05)
    box('DaisCarpet', (0, (dy0 + Y1 + 6) / 2, DAIS_Z + .02), (4.4, dy0 - Y1 - 6, .05), 'carpet', bevel=0)
    for sx in (1, -1):                                                   # rampes / piédestaux de l'escalier
        box(f'Balus{sx}', (sx * 8.3, STAIR_Y - RUN * STEPS / 2, DAIS_Z / 2 + .4), (1.0, RUN * STEPS + .4, DAIS_Z + .8), 'stone', bevel=.08)
        box(f'Ped{sx}', (sx * 8.3, STAIR_Y + .6, 1.4), (1.8, 1.8, 2.8), 'stone', bevel=.1)
        box(f'PedG{sx}', (sx * 8.3, STAIR_Y + .6, 2.9), (2.0, 2.0, .3), 'gold', bevel=.04)

    # trône : assise, accoudoirs, haut dossier en lames qui finissent en ogive (silhouette de la réf.)
    ty, tz = -30.5, DAIS_Z
    box('ThroneStep', (0, ty + .5, tz + .3), (6.5, 5, .6), 'stone', bevel=.06)
    box('ThroneSeat', (0, ty + .6, tz + 1.6), (4.2, 3.4, 2.0), 'throne', bevel=.12)
    box('Cushion', (0, ty + .7, tz + 2.75), (3.6, 2.9, .4), 'cushion', bevel=.15)
    for sx in (1, -1):
        box(f'Arm{sx}', (sx * 2.2, ty + .6, tz + 3.1), (.7, 3.6, .5), 'gold', bevel=.08)
        box(f'ArmPost{sx}', (sx * 2.2, ty + 1.9, tz + 2.3), (.7, .7, 1.6), 'throne', bevel=.08)
    for i, (x, h) in enumerate(((0, 11.5), (1.1, 9.6), (-1.1, 9.6), (2.05, 7.6), (-2.05, 7.6))):
        box(f'Back{i}', (x, ty - 1.0, tz + 2.6 + h / 2), (.95, .7, h), 'throne', bevel=.1)
        box(f'BackG{i}', (x, ty - .62, tz + 2.6 + h / 2), (.3, .1, h - .6), 'gold', bevel=.02)
        for j in range(3):                                               # pointe en ogive (3 crans qui s'affinent)
            box(f'BackTip{i}_{j}', (x, ty - 1.0, tz + 2.6 + h + .35 + j * .5), (.95 * (1 - (j + 1) / 4), .7, .5), 'gold', bevel=.03)
    box('Backdrop', (0, Y1 + .2, 15), (10, .4, 24), 'banner', bevel=0)
    for sx in (1, -1):
        box(f'BackdropG{sx}', (sx * 5.1, Y1 + .3, 15), (.35, .5, 24), 'gold', bevel=.03)
    LIGHTS.append(dict(kind='SPOT', name='ThroneTop', pos=(0, -24, 27), look=(0, ty, tz + 4), color='#c8d4ff', energy=7000, spot=26, range=50))

    # portes monumentales (derrière le lanceur), entrouvertes : lumière froide qui entre
    for sx in (1, -1):
        box(f'Door{sx}', (sx * 3.4, Y0 - .3, 8), (5.6, .6, 16), 'wood', rot=(0, 0, sx * 14), bevel=.1)
        for z in (3, 7, 11, 15):
            box(f'DoorBand{sx}{z}', (sx * 3.4, Y0 - .65, z), (5.6, .1, .3), 'iron', rot=(0, 0, sx * 14), bevel=0)
    box('DoorFrame', (0, Y0 - .2, 16.6), (13, 1.2, 1.2), 'gold', bevel=.08)
    box('DoorLight', (0, Y0 + .2, 8), (1.6, .2, 15.5), 'window', bevel=0)
    LIGHTS.append(dict(kind='AREA', name='DoorGlow', pos=(0, Y0 - 1.0, 8), look=(0, 0, 0), color='#a8bcff', energy=2500, size=6, range=40))

    # braseros le long du tapis (feu animé + lumière chaude)
    for k, (x, y) in enumerate(((4.2, 12), (-4.2, 12), (4.2, 5.5), (-4.2, 5.5), (5.2, -13), (-5.2, -13))):
        n = f'Braz{k}'
        box(n + 'foot', (x, y, .25), (1.4, 1.4, .5), 'iron', bevel=.05)
        box(n + 'leg', (x, y, 1.7), (.4, .4, 2.6), 'iron', bevel=.04)
        box(n + 'bowl', (x, y, 3.2), (1.6, 1.6, .6), 'iron', bevel=.12)
        box(n + 'coal', (x, y, 3.5), (1.2, 1.2, .1), 'ember', bevel=0)
        FIRES.append(dict(name=n, pos=(x, y, 3.6)))
        LIGHTS.append(dict(kind='POINT', name=n + 'L', pos=(x, y, 4.6), color='#ff8a3a', energy=420, range=22, flicker=True))

    # statues de chevaliers agenouillés (pierre) entre les piliers, tournées vers le tapis
    for sx in (1, -1):
        for k, y in enumerate((12, 6, 0, -6, -12)):
            x = sx * 12.6; n = f'St{sx}_{k}'; f = -sx      # face vers le centre
            box(n + 'plinth', (x, y, .7), (3.2, 3.2, 1.4), 'stone', bevel=.08)
            z0 = 1.4
            box(n + 'legB', (x - f * .2, y - .5, z0 + .5), (1.0, 2.0, 1.0), 'statue', bevel=.05)        # genou arrière au sol
            box(n + 'legF', (x + f * .5, y + .5, z0 + 1.0), (1.0, 1.0, 2.0), 'statue', bevel=.05)       # jambe avant
            box(n + 'torso', (x - f * .1, y, z0 + 2.9), (1.0, 2.0, 2.0), 'statue', rot=(0, f * -8, 0), bevel=.06)
            box(n + 'head', (x + f * .15, y, z0 + 4.55), (1.2, 1.2, 1.2), 'statue', bevel=.12)
            box(n + 'helm', (x + f * .15, y, z0 + 5.35), (.25, 1.3, .5), 'statue', bevel=.03)
            box(n + 'arm', (x + f * .6, y + 1.0, z0 + 2.8), (1.0, 1.0, 2.0), 'statue', rot=(0, f * 25, 0), bevel=.05)
            box(n + 'arm2', (x + f * .6, y - 1.0, z0 + 2.8), (1.0, 1.0, 2.0), 'statue', rot=(0, f * 25, 0), bevel=.05)
            box(n + 'sword', (x + f * 1.2, y, z0 + 1.5), (.18, .5, 3.6), 'statue', bevel=.02)
            box(n + 'guard', (x + f * 1.2, y, z0 + 3.2), (.25, 1.4, .25), 'statue', bevel=.02)

    # bannières rouges suspendues entre les fenêtres
    for sx in (1, -1):
        for k, y in enumerate(PILLAR_Y[1:-1]):
            box(f'Ban{sx}_{k}', (sx * (W - .5), y, 12), (.15, 2.4, 9), 'banner', bevel=0)
            box(f'BanG{sx}_{k}', (sx * (W - .5), y, 16.6), (.3, 2.8, .3), 'gold', bevel=.03)
    return PIECES


# ------------------------------------------------------------------ Blender
def _hex(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1.0,)


def _materials():
    import bpy
    out = {}
    for k, (col, rough, metal, _, emit) in MATS.items():
        m = bpy.data.materials.new('arena_' + k); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = _hex(col); b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if emit:
            key = 'Emission Color' if 'Emission Color' in b.inputs else 'Emission'
            b.inputs[key].default_value = _hex(col); b.inputs['Emission Strength'].default_value = emit
        if k in ('floor', 'stone_dk', 'step'):     # dalles / pierre : brique + bruit (variation)
            br = nt.nodes.new('ShaderNodeTexBrick'); tc = nt.nodes.new('ShaderNodeTexCoord')
            nt.links.new(tc.outputs['Object' if k != 'floor' else 'Generated'], br.inputs['Vector'])
            br.inputs['Scale'].default_value = .5 if k == 'floor' else .35
            br.inputs['Mortar Size'].default_value = .01; br.offset = .5
            br.inputs['Color1'].default_value = _hex(col)
            c2 = [min(1, x * 1.25) for x in _hex(col)[:3]] + [1]; br.inputs['Color2'].default_value = c2
            br.inputs['Mortar'].default_value = _hex('#0c080a')
            nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = .25
            nt.links.new(br.outputs['Color'], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7])
            nt.links.new(mx.outputs[2], b.inputs['Base Color'])
            if k == 'floor':
                tc2 = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
                mp.inputs['Scale'].default_value = (.08 * 60, .08 * 60, 1)
                nt.links.new(tc2.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
        elif k in ('stone', 'statue', 'throne'):                       # pierre taillée : variation douce, pas de joints
            nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 6
            ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = [x * .7 for x in _hex(col)[:3]] + [1]
            ramp.color_ramp.elements[1].color = [min(1, x * 1.15) for x in _hex(col)[:3]] + [1]
            nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        out[k] = m
    return out


def build_blender(collection=None, kit=None):
    """Construit le décor dans la scène courante. Renvoie {'lights': [...], 'fires': [(name, Vector)], 'objects': [...]}."""
    import bpy
    from mathutils import Vector, Euler
    kit = kit or os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/blender')
    if kit not in sys.path:
        sys.path.insert(0, kit)
    from rbx_character import rbox
    layout(); mats = _materials(); objs = []
    col = collection or bpy.data.collections.new('Arena')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for p in PIECES:
        o = rbox('A_' + p['name'], p['c'], p['s'], mats[p['mat']], min(p['bevel'], min(p['s']) * .45), 2 if p['bevel'] else 0,
                 rot=p['rot']) if p['bevel'] > 0 else None
        if o is None:
            bpy.ops.mesh.primitive_cube_add(size=1, location=p['c']); o = bpy.context.object; o.name = 'A_' + p['name']
            o.scale = p['s']; o.rotation_euler = Euler([math.radians(a) for a in p['rot']]); o.data.materials.append(mats[p['mat']])
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o); objs.append(o)
    lights = []
    for L in LIGHTS:
        ld = bpy.data.lights.new(L['name'], L['kind']); o = bpy.data.objects.new(L['name'], ld); col.objects.link(o)
        o.location = L['pos']; ld.energy = L['energy']; ld.color = _hex(L['color'])[:3]
        if L['kind'] == 'SPOT':
            ld.spot_size = math.radians(L['spot']); ld.spot_blend = .35; ld.shadow_soft_size = .4
        if L['kind'] == 'AREA':
            ld.size = L.get('size', 4)
        if L['kind'] == 'POINT':
            ld.shadow_soft_size = .5
        if 'look' in L:
            o.rotation_euler = (Vector(L['look']) - Vector(L['pos'])).to_track_quat('-Z', 'Y').to_euler()
        lights.append(o)
    return {'lights': lights, 'fires': [(f['name'], Vector(f['pos'])) for f in FIRES], 'objects': objs}


# ------------------------------------------------------------------ Roblox
def _roblox_cframe(c, rot):
    """Blender (x, y, z-up, euler XYZ degrés) -> CFrame Roblox. P = Roblox->Blender = [[-1,0,0],[0,0,1],[0,1,0]]."""
    from mathutils import Euler, Matrix
    Rb = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()
    P = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    Rr = P @ Rb @ P; pr = P @ __import__('mathutils').Vector(c)
    return pr, Rr


def write_luau(path):
    layout()
    L = ['--!strict', '-- GÉNÉRÉ par crimson-knight/v7/arena.py : ne pas éditer à la main (relancer le script).',
         '-- Arène de l\'éveil (salle du trône) : pièces en coordonnées Roblox, centrées sur le cercle d\'invocation',
         '-- du tapis = (0, 0, -7) ; lanceur en (0, 0, 0) regardant -Z (vers le trône).', 'return {', '\tmaterials = {']
    for k, (col, rough, metal, rmat, emit) in MATS.items():
        L.append(f'\t\t{k} = {{ color = "{col}", material = "{rmat}", neon = {"true" if emit else "false"} }},')
    L.append('\t},'); L.append('\tparts = {')
    for p in PIECES:
        pr, R = _roblox_cframe(p['c'], p['rot']); s = p['s']
        size = (s[0], s[2], s[1])
        rs = ', '.join(f'{R[i][j]:.4f}' for i in range(3) for j in range(3))
        L.append(f'\t\t{{ "{p["name"]}", "{p["mat"]}", {{{pr.x:.3f}, {pr.y:.3f}, {pr.z:.3f}}}, {{{size[0]:.3f}, {size[1]:.3f}, {size[2]:.3f}}}, {{{rs}}} }},')
    L.append('\t},'); L.append('\tlights = {')
    for Lt in LIGHTS:
        x, y, z = Lt['pos']
        L.append(f'\t\t{{ kind = "{Lt["kind"]}", pos = {{{-x:.2f}, {z:.2f}, {y:.2f}}}, color = "{Lt["color"]}", range = {Lt.get("range", 20)}, '
                 f'look = {{{-Lt.get("look", (x, y, z - 1))[0]:.2f}, {Lt.get("look", (x, y, z - 1))[2]:.2f}, {Lt.get("look", (x, y, z - 1))[1]:.2f}}} }},')
    L.append('\t},'); L.append('\tfires = {')
    for f in FIRES:
        x, y, z = f['pos']; L.append(f'\t\t{{{-x:.2f}, {z:.2f}, {y:.2f}}},')
    L.append('\t},'); L.append('}')
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w').write('\n'.join(L) + '\n')
    print('[arena]', len(PIECES), 'parts ->', path)


if __name__ == '__main__':
    import bpy
    if '--' in sys.argv:
        from mathutils import Vector
        OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); os.makedirs(OUT, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
        info = build_blender()
        write_luau(os.path.join(HERE, 'roblox', 'luau', 'ArenaData.luau'))
        S.render.engine = 'BLENDER_EEVEE'; e = S.eevee; e.use_ssr = True; e.use_gtao = True; e.use_bloom = True
        e.use_soft_shadows = True; e.use_volumetric_lights = True; e.volumetric_end = 80; e.volumetric_tile_size = '8'
        e.taa_render_samples = 24; S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'Medium High Contrast'
        w = bpy.data.worlds.new('hall'); S.world = w; w.use_nodes = True; N = w.node_tree.nodes
        N['Background'].inputs[0].default_value = _hex('#06060a')
        vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = .012
        vol.inputs['Color'].default_value = _hex('#9a9ab8'); w.node_tree.links.new(vol.outputs[0], N['World Output'].inputs['Volume'])
        S.render.resolution_x, S.render.resolution_y = 1280, 720
        cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); S.collection.objects.link(cam); S.camera = cam
        for i, (pos, tgt, lens) in enumerate((((6, 16, 3.2), (0, -22, 6), 20), ((-4.5, -2, 1.6), (0, -26, 7), 24),
                                              ((0, 17, 15), (0, -14, 2), 22))):
            cam.location = pos; cam.data.lens = lens
            cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
            S.render.filepath = os.path.join(OUT, f'arena_{i}.png'); bpy.ops.render.render(write_still=True)
