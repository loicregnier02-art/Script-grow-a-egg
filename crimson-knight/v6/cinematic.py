"""Cinématique « Éveil » v6 : persos v6 (FBX, 5 textures à lumière cuite) + anims rbx_anim + VFX en sprites
+ MOUVEMENT SECONDAIRE (tools/rbx_dynamics.py) : cheveux, manteau, capuche, panache, cape, mantelet et lambeaux
simulés à partir du mouvement du corps et d'un vent piloté par les VFX (aspiration du cercle, souffle de l'impact).
blender -b --factory-startup -P cinematic.py -- OUT_DIR [--res 1280x720] [--samples 16] [--stills 30,90] [--blend]

Beat sheet (24 fps)            caméra                 mage                 chevalier              VFX / SFX
 0.00-1.25 f1-30    3/4 avant, suit la marche    arrive en marchant   sous terre             manteau et cheveux qui balancent
 1.25-2.35 f31-56   large derrière le mage       ouvre le cercle      sous terre             cercle runique (Circle 1.35), aspiration / dark_riser
 2.35-3.58 f57-86   latéral bas sur le cercle    bras au-dessus       émerge (casque)        aura sombre, vent, fissures / summon_boom (aspiration)
 3.60      f87      IMPACT (Arise)               CommandForward snap  jaillit (PowerUp)      impact frame, dôme, onde, cratère, étincelles, titre
 3.60-4.95 f87-119  contre-plongée chevalier     ordonne              SuperLand (Land 3.9)   débris, poussière, braises / armor_clank
 4.95-6.85 f120-164 3/4 moyen                    ordonne              se relève              fumée résiduelle, aura qui s'éteint / cape_flutter
 6.85-8.15 f165-195 gros plan casque             -                    relève la tête         yeux (EyesGlow 7.2) + éclat / sparkle
 8.15-10.0 f196-240 large latéral                baisse le bras       genou à terre (9.0)    braises, cercle qui s'éteint / armor_clank
"""
import sys, os, math, random, json
import bpy
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts')
sys.path.insert(0, os.path.join(KIT, 'tools')); sys.path.insert(0, os.path.join(KIT, 'blender'))
import rbx_anim as RA
from rbx_blender import hexcol

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'frames'); os.makedirs(OUT, exist_ok=True)
opt = {argv[i]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith('--')}
FPS, F1 = 24, 240
rnd = random.Random(5)
VFX = os.path.join(HERE, '..', 'v2', 'vfx')
CHARS = os.path.abspath(os.environ.get('CHARS_DIR', os.path.join(HERE, 'chars')))
sys.path.insert(0, os.path.join(HERE, 'tools')); import rbx_dynamics as D
MATS = {}   # joint name -> [Matrix world per frame] (pour la simulation secondaire)
ANIMS = os.path.abspath(os.environ.get('ANIMS_DIR', os.path.join(HERE, 'anims')))
P = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)   # Roblox (x, y up, -z avant) -> Blender (x, z up, -y avant)
def rb(v): return Vector(P @ np.asarray(v, float))
def fr(t): return int(round(t * FPS)) + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.fps = FPS; S.frame_start, S.frame_end = 1, F1
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'


def link(o):
    S.collection.objects.link(o); return o


def set_interp(idblock, frame, interp):
    for fc in idblock.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            if abs(k.co[0] - frame) < .01:
                k.interpolation = interp


# ------------------------------------------------------------------ personnages (FBX du kit) + rig rigide R6
def load_char(name, glow_strength):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(CHARS, f'{name}.fbx'))
    objs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    made, glows = {}, []
    def mat_for(group, is_glow):  # une texture par groupe (Head/Torso/Arms/Legs/Hair), lumière déjà cuite dedans
        key = (group, is_glow)
        if key in made:
            return made[key]
        img = bpy.data.images.load(os.path.join(CHARS, f'{name}_{group}.png'), check_existing=True)
        m = bpy.data.materials.new(f'{name}_{group}' + ('_glow' if is_glow else '')); m.use_nodes = True; nt = m.node_tree
        b = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
        nt.links.new(tx.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = float(os.environ.get('CHAR_ROUGH', .6))
        b.inputs['Specular IOR Level'].default_value = float(os.environ.get('CHAR_SPEC', .25))
        if is_glow:
            nt.links.new(tx.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow_strength
            glows.append(m)
        made[key] = m; return m
    parts = {}
    for o in objs:
        part = o.name.split('__')[0].split('.')[0]
        slots = []
        for ms in o.data.materials:
            mn = ms.name.split('.')[0][len(name) + 1:] if ms else 'Torso'
            is_glow = mn.endswith('_glow'); grp = mn[:-5] if is_glow else mn
            slots.append(mat_for(grp, is_glow))
        o.name = f'{name}:{o.name}'
        o.data.materials.clear()
        for m in slots:
            o.data.materials.append(m)
        parts.setdefault(part, []).append(o)
    joints = {}
    for part, pieces in parts.items():
        e = link(bpy.data.objects.new(f'{name}:{part}_J', None))
        e.location = Vector({'Torso': (0, 0, 3), 'Head': (0, 0, 4.5), 'Left Arm': (1.5, 0, 3),
                                                                 'Right Arm': (-1.5, 0, 3), 'Left Leg': (.5, 0, 1), 'Right Leg': (-.5, 0, 1)}[part])
        e.rotation_mode = 'QUATERNION'; bpy.context.view_layer.update()
        for o in pieces:
            mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
        joints[part] = e
    face = os.path.join(CHARS, f'{name}_face.png')
    joints['_glows'] = glows
    if os.path.exists(face) and 'Head' in joints:  # visage anime = Decal (face avant de la tête)
        bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, -.615, 4.52), rotation=(math.pi / 2, 0, 0))
        fp = bpy.context.object; fp.name = f'{name}:face'
        fm = bpy.data.materials.new(name + '_face'); fm.use_nodes = True; fm.blend_method = 'CLIP'
        nt = fm.node_tree; b = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(face); nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
        nt.links.new(tx.outputs['Alpha'], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .6
        fp.data.materials.append(fm); fp.parent = joints['Head']; fp.matrix_parent_inverse = joints['Head'].matrix_world.inverted()
    glows = joints.pop('_glows')
    return joints, glows


def add_dynamics(sim, name, joints):
    """Pièces listées dans <Name>_dynamics.json -> simulées (à appeler AVANT drive : pose de repos)."""
    path = os.path.join(CHARS, f'{name}_dynamics.json')
    if not os.path.exists(path):
        return
    for piece, cfg in json.load(open(path)).items():
        o = bpy.data.objects.get(f'{name}:{piece}')
        if o is None:
            print('[dyn] missing', piece); continue
        part = piece.split('__')[0]; preset = dict(getattr(D, cfg.get('preset', 'CAPE')))
        over = {k: (tuple(v) if isinstance(v, list) else v) for k, v in cfg.items() if k not in ('preset', 'collide')}
        sim.add(o, f'{name}:{part}', preset, collide=[f'{name}:{c}' for c in cfg.get('collide', [])], **over)


def drive(joints, spec_file, pos, yaw):
    """Échantillonne l'anim comme Roblox (easing + slerp) et clé chaque membre à chaque frame."""
    spec = json.load(open(os.path.join(ANIMS, spec_file)))
    tr = RA.Track(spec, RA.load_library())
    rootR = RA.euler(0, yaw, 0); rootp = np.array(pos, float) + [0, RA.HIP, 0]
    for f in range(1, F1 + 1):
        w = RA.r6_world(tr.sample((f - 1) / FPS)[0], rootR, rootp)
        for part, e in joints.items():
            R, p = w[part]
            e.matrix_world = Matrix.Translation(rb(p)) @ Matrix(P @ R @ P.T).to_4x4()
            MATS.setdefault(e.name, []).append(e.matrix_world.copy())
            e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
    return {m['name']: m['t'] for m in spec.get('markers', [])}


# ------------------------------------------------------------------ décor
def build_set():
    w = bpy.data.worlds.new('night'); S.world = w; w.use_nodes = True; N = w.node_tree.nodes
    N['Background'].inputs[0].default_value = hexcol('#0c0c14'); N['Background'].inputs[1].default_value = 1
    vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = .008
    vol.inputs['Color'].default_value = hexcol('#9a96b8'); w.node_tree.links.new(vol.outputs[0], N['World Output'].inputs['Volume'])
    bpy.ops.mesh.primitive_plane_add(size=220); g = bpy.context.object; g.name = 'Ground'
    m = bpy.data.materials.new('Ground'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = .12; br.inputs['Mortar Size'].default_value = .012
    br.inputs['Color1'].default_value = hexcol('#2a2933'); br.inputs['Color2'].default_value = hexcol('#1f1e27')
    br.inputs['Mortar'].default_value = hexcol('#0b0b10')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .4
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = .35
    nt.links.new(br.outputs['Color'], mix.inputs[6]); nt.links.new(nz.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .75
    g.data.materials.append(m)
    sys.path.insert(0, os.path.join(KIT, 'blender')); from rbx_character import rbox
    stone = bpy.data.materials.new('Stone'); stone.use_nodes = True
    stone.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = hexcol('#2c2a33')
    for i in range(16):  # ruines en cercle, silhouettes dans le brouillard
        a = i / 16 * 2 * math.pi + rnd.uniform(-.1, .1); d = rnd.uniform(20, 30); h = rnd.uniform(4, 13)
        o = rbox(f'Pillar{i}', (math.cos(a) * d, -4.5 + math.sin(a) * d, h / 2), (1.8, 1.8, h), stone, .2, 2,
                 rot=(rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(0, 90)))
    def L(name, kind, loc, energy, col, look=None, **kw):
        o = link(bpy.data.objects.new(name, bpy.data.lights.new(name, kind))); o.location = loc
        o.data.energy = energy; o.data.color = hexcol(col)[:3]
        for k, v in kw.items():
            setattr(o.data, k, v)
        if look:
            o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    moon = L('Moon', 'SUN', (0, 0, 30), 1.6, '#9fb0ff'); moon.rotation_euler = (math.radians(55), 0, math.radians(200))
    rim = L('RimRed', 'SPOT', (0, -19, 8), 2500, '#ff3a4a', look=(0, -9, 3), spot_size=math.radians(50))
    for f, e in ((1, 0), (80, 0), (88, 2500)):  # pas de liseré rouge sur le mage avant que le chevalier n'émerge
        rim.data.energy = e; rim.data.keyframe_insert('energy', frame=f)
    L('KnightKey', 'AREA', (-6, -3, 7), float(os.environ.get('KNIGHT_KEY', 1700)), '#ffc4b8', look=(0, -9, 3), size=4)
    L('MageKey', 'AREA', (5, -5, 6), 500, '#a0a8ff', look=(0, 0, 3), size=4)
    pool = L('CircleGlow', 'POINT', (0, -9, 1.2), 0, '#9b4dff', shadow_soft_size=3)
    for f, e in ((1, 0), (11, 0), (20, 900), (80, 2600), (87, 22000), (96, 3500), (150, 1200), (240, 400)):
        pool.data.energy = e; pool.data.keyframe_insert('energy', frame=f)


# ------------------------------------------------------------------ sprites texturés (couleur objet : R=âge flipbook, G=rotation, A=opacité)
_quad = None
def quad():
    global _quad
    if _quad is None:
        bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; _quad = o.data; bpy.data.objects.remove(o)
    return _quad

_mats = {}
def smat(tex, mode='add', tint='#ffffff', strength=3.0, flip=False):
    key = (tex, mode, tint, strength, flip)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f'fx_{tex}_{mode}'); m.use_nodes = True; m.blend_method = 'BLEND'
    m.shadow_method = 'NONE'; m.use_backface_culling = False; nt = m.node_tree; N, Lk = nt.nodes, nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    sc = N.new('ShaderNodeSeparateColor'); Lk.new(oi.outputs['Color'], sc.inputs[0])
    # rotation UV autour du centre (angle = G tours)
    ang = N.new('ShaderNodeMath'); ang.operation = 'MULTIPLY'; ang.inputs[1].default_value = 2 * math.pi; Lk.new(sc.outputs['Green'], ang.inputs[0])
    vr = N.new('ShaderNodeVectorRotate'); vr.rotation_type = 'Z_AXIS'; vr.inputs['Center'].default_value = (.5, .5, 0)
    Lk.new(tc.outputs['UV'], vr.inputs['Vector']); Lk.new(ang.outputs[0], vr.inputs['Angle'])
    uv = vr.outputs[0]
    img = N.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(os.path.join(VFX, tex + '.png'), check_existing=True)
    img.extension = 'CLIP'
    if flip:  # flipbook 4x4 : frame = floor(âge * 16)
        c0 = N.new('ShaderNodeVectorMath'); c0.operation = 'MAXIMUM'; c0.inputs[1].default_value = (.01, .01, 0); Lk.new(uv, c0.inputs[0])
        c1 = N.new('ShaderNodeVectorMath'); c1.operation = 'MINIMUM'; c1.inputs[1].default_value = (.99, .99, 0); Lk.new(c0.outputs[0], c1.inputs[0])
        dd = N.new('ShaderNodeVectorMath'); dd.operation = 'DISTANCE'; Lk.new(uv, dd.inputs[0]); Lk.new(c1.outputs[0], dd.inputs[1])
        inside = N.new('ShaderNodeMath'); inside.operation = 'LESS_THAN'; inside.inputs[1].default_value = 1e-4; Lk.new(dd.outputs['Value'], inside.inputs[0])
        k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 15.99; Lk.new(sc.outputs['Red'], k.inputs[0])
        fl = N.new('ShaderNodeMath'); fl.operation = 'FLOOR'; Lk.new(k.outputs[0], fl.inputs[0])
        col = N.new('ShaderNodeMath'); col.operation = 'MODULO'; col.inputs[1].default_value = 4; Lk.new(fl.outputs[0], col.inputs[0])
        row = N.new('ShaderNodeMath'); row.operation = 'DIVIDE'; row.inputs[1].default_value = 4; Lk.new(fl.outputs[0], row.inputs[0])
        rowf = N.new('ShaderNodeMath'); rowf.operation = 'FLOOR'; Lk.new(row.outputs[0], rowf.inputs[0])
        vy = N.new('ShaderNodeMath'); vy.operation = 'SUBTRACT'; vy.inputs[0].default_value = 3; Lk.new(rowf.outputs[0], vy.inputs[1])
        cb = N.new('ShaderNodeCombineXYZ'); Lk.new(col.outputs[0], cb.inputs['X']); Lk.new(vy.outputs[0], cb.inputs['Y'])
        ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; Lk.new(c1.outputs[0], ad.inputs[0]); Lk.new(cb.outputs[0], ad.inputs[1])
        dv = N.new('ShaderNodeVectorMath'); dv.operation = 'SCALE'; dv.inputs['Scale'].default_value = .25; Lk.new(ad.outputs[0], dv.inputs[0])
        uv = dv.outputs[0]
    Lk.new(uv, img.inputs['Vector'])
    tint_n = N.new('ShaderNodeMix'); tint_n.data_type = 'RGBA'; tint_n.blend_type = 'MULTIPLY'; tint_n.inputs['Factor'].default_value = 1
    Lk.new(img.outputs['Color'], tint_n.inputs[6]); tint_n.inputs[7].default_value = hexcol(tint)
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; Lk.new(img.outputs['Alpha'], a.inputs[0]); Lk.new(oi.outputs['Alpha'], a.inputs[1])
    if flip:   # masque hors case + fondu radial (les flammes touchent le haut de leur case)
        a2 = N.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; Lk.new(a.outputs[0], a2.inputs[0]); Lk.new(inside.outputs[0], a2.inputs[1])
        dc = N.new('ShaderNodeVectorMath'); dc.operation = 'DISTANCE'; dc.inputs[1].default_value = (.5, .42, 0); Lk.new(c1.outputs[0], dc.inputs[0])
        fd = N.new('ShaderNodeMapRange'); fd.inputs[1].default_value = .28; fd.inputs[2].default_value = .5
        fd.inputs[3].default_value = 1; fd.inputs[4].default_value = 0; Lk.new(dc.outputs['Value'], fd.inputs[0])
        a3 = N.new('ShaderNodeMath'); a3.operation = 'MULTIPLY'; Lk.new(a2.outputs[0], a3.inputs[0]); Lk.new(fd.outputs[0], a3.inputs[1]); a = a3
    em = N.new('ShaderNodeEmission'); Lk.new(tint_n.outputs[2], em.inputs['Color']); tr = N.new('ShaderNodeBsdfTransparent')
    if mode == 'add':   # énergie : additif
        st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength; Lk.new(a.outputs[0], st.inputs[0])
        Lk.new(st.outputs[0], em.inputs['Strength']); sh = N.new('ShaderNodeAddShader')
        Lk.new(tr.outputs[0], sh.inputs[0]); Lk.new(em.outputs[0], sh.inputs[1])
    else:               # fumée / poussière / fissures : alpha, pas de glow
        em.inputs['Strength'].default_value = strength; sh = N.new('ShaderNodeMixShader')
        Lk.new(a.outputs[0], sh.inputs[0]); Lk.new(tr.outputs[0], sh.inputs[1]); Lk.new(em.outputs[0], sh.inputs[2])
    Lk.new(sh.outputs[0], out.inputs['Surface'])
    _mats[key] = m; return m


CAM = None
def sprite(mat, loc, face=True, parent=None, rot=(0, 0, 0)):
    o = link(bpy.data.objects.new('fx', quad()))
    o.active_material = mat; o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        o.parent = parent; o.location = loc   # loc en local du parent
    if face:
        c = o.constraints.new('TRACK_TO'); c.target = CAM; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
    return o


def keys(o, ks, interp=None):
    """ks: [(frame, size, opacity, age, spin_turns, loc|None)] ; masqué hors de sa vie."""
    f0 = ks[0][0]
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f0 - 1)
    for f, s, a, age, spin, loc in ks:
        sx, sy = (s, s) if not isinstance(s, tuple) else s
        o.scale = (sx, sy, 1); o.keyframe_insert('scale', frame=f)
        if o.constraints:
            o.color = (age, (.5 + spin) % 1.0, 0, a)
        else:
            o.color = (age, .5, 0, a); o.rotation_euler.z = spin * 2 * math.pi; o.keyframe_insert('rotation_euler', frame=f)
        o.keyframe_insert('color', frame=f)
        if loc is not None:
            o.location = loc; o.keyframe_insert('location', frame=f)
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=ks[-1][0] + 1)
    set_interp(o, f0 - 1, 'CONSTANT'); set_interp(o, ks[-1][0], 'CONSTANT')
    if interp:
        for f, *_ in ks[:-1]:
            set_interp(o, f, interp)
    return o


# ------------------------------------------------------------------ recettes VFX (alignées sur les marqueurs)
KPOS = rb((0, 0, -9))    # chevalier (Blender)
def vfx(hand, knight_head, mk):
    fC, fA, fL, fE, fK = fr(mk['Circle']), fr(mk['Arise']), fr(mk['Land']), fr(mk['EyesGlow']), fr(mk['Kneel'])
    circ = smat('magic_circle_purple', 'add', strength=5)
    # cercle runique : claque (0.12 s, dépasse) puis tourne ; second cercle contra-rotatif
    for d, sp, z, a0 in ((16, .9, .04, 1), (8.5, -1.6, .06, .9)):
        o = sprite(circ, KPOS + Vector((0, 0, z)), face=False)
        keys(o, [(fC, 1, 0, 0, 0, None), (fC + 3, d * 1.12, a0, 0, .02 * sp, None), (fC + 6, d, a0, 0, .05 * sp, None),
                 (fA - 1, d, a0, 0, sp * .9, None), (fA + 1, d * 1.15, 1, 0, sp * .93, None), (fA + 30, d * 1.05, a0 * .8, 0, sp * 1.2, None),
                 (fK + 10, d * 1.05, .5, 0, sp * 1.8, None), (F1, d * 1.05, 0, 0, sp * 2, None)])
    # fissures au sol qui s'étendent
    cr = smat('cracks', 'alpha', tint='#000000', strength=0)
    o = sprite(cr, KPOS + Vector((0, 0, .03)), face=False)
    keys(o, [(fC + 10, 2, 0, 0, 0, None), (fA - 5, 9, .9, 0, .05, None), (fA + 1, 15, 1, 0, .05, None), (F1, 15, .85, 0, .05, None)])
    crg = smat('cracks', 'add', tint='#b070ff', strength=2)   # lueur violette dans les fissures
    o = sprite(crg, KPOS + Vector((0, 0, .035)), face=False)
    keys(o, [(fC + 10, 2, 0, 0, 0, None), (fA - 5, 9, .5, 0, .05, None), (fA + 1, 15, 1, 0, .05, None), (fA + 40, 15, .3, 0, .05, None), (F1, 15, .1, 0, .05, None)])

    # main du mage : orbe + aura violette (flipbook) + étincelles
    glow = smat('glow', 'add', tint='#c79bff', strength=6); aura = smat('smoke_flipbook', 'add', tint='#9a4dff', strength=2.2, flip=True)
    o = sprite(glow, Vector((0, 0, 0)), parent=hand)
    keys(o, [(fC, .2, 0, 0, 0, None), (fC + 6, 2.2, 1, 0, 0, None), (fA - 1, 3.2, 1, 0, 0, None), (fA + 1, 5, 1, 0, 0, None),
             (fA + 20, 2, .8, 0, 0, None), (fr(8.5), 0, 0, 0, 0, None)])
    for f in range(fC + 2, fr(8.2), 5):
        o = sprite(aura, Vector((rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), .2)), parent=hand)
        L = rnd.randint(14, 20); s = rnd.uniform(1.6, 2.4)
        keys(o, [(f, s * .6, .9, 0, rnd.uniform(-.05, .05), None), (f + L, s, 0, .99, rnd.uniform(-.1, .1), None)])

    # fumée noire (flipbook alpha) qui monte du cercle, de plus en plus dense
    smoke = smat('smoke_flipbook', 'alpha', tint='#0d0716', strength=1, flip=True)
    smoke2 = smat('smoke_flipbook', 'alpha', tint='#2a1446', strength=1, flip=True)
    for f in range(fC + 4, fA + 30):
        n = 1 if f < fC + 30 else 2 if f < fA else 1
        for _ in range(n):
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.5, 5.5); L = rnd.randint(30, 48); s = rnd.uniform(2.2, 4)
            p0 = KPOS + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(.2, 1)))
            p1 = p0 + Vector((-math.sin(a) * 1.2, math.cos(a) * 1.2, rnd.uniform(3, 6)))
            o = sprite(rnd.choice((smoke, smoke, smoke2)), p0)
            sp = rnd.uniform(-.25, .25)
            keys(o, [(f, s, 0, 0, 0, p0), (f + 5, s * 1.2, .85, .25, sp * .2, None), (f + L, s * 2.2, 0, .99, sp, p1)])
    # aura sombre (flammes) autour du point d'émergence
    auraD = smat('smoke_flipbook', 'add', tint='#8a3cff', strength=1.6, flip=True)   # lueur violette dans la fumée noire
    for f in range(fC + 30, fA + 50, 2):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, 2.2); L = rnd.randint(16, 24); s = rnd.uniform(3, 5)
        z = 1.5 if f < fA else 3.2
        p = KPOS + Vector((math.cos(a) * r, math.sin(a) * r, z))
        o = sprite(auraD, p)
        keys(o, [(f, s * .7, .95, 0, 0, None), (f + L, s, 0, .99, rnd.uniform(-.03, .03), p + Vector((0, 0, 1.5)))])
    # vent blanc qui tourbillonne pendant la charge
    wind = smat('wind', 'add', tint='#e8dcff', strength=1.2)
    for f in range(fC + 40, fA, 4):
        z = rnd.uniform(.3, 4)
        o = sprite(wind, KPOS + Vector((0, 0, z)), face=rnd.random() < .5, rot=(rnd.uniform(-20, 20), rnd.uniform(-20, 20), 0))
        s = rnd.uniform(4, 8); L = rnd.randint(8, 12); t0 = rnd.random()
        keys(o, [(f, s, 0, 0, -.4, None), (f + 2, s * 1.1, .7, 0, -.3, None), (f + L, s * 1.6, 0, 0, .45, None)])
    # éclairs : 2-3 frames, rotation aléatoire, plus fréquents à l'approche de l'impact
    lig = smat('lightning_purple', 'add', strength=7)
    for f in sorted(rnd.sample(range(fC + 20, fA), 16) + list(range(fA - 8, fA, 2)) + [fA + 2, fA + 5, fA + 9]):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1, 5)
        o = sprite(lig, KPOS + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(1, 5))))
        sp = rnd.random(); s = rnd.uniform(5, 10)
        keys(o, [(f, s, 1, 0, sp, None), (f + 2, s * 1.05, 0, 0, sp, None)], interp='CONSTANT')

    # ---------------- IMPACT (Arise) : flash cœur + étoile + onde + dôme + étincelles + cratère + poussière
    core = KPOS + Vector((0, 0, 3))
    o = sprite(smat('glow', 'add', strength=14), core); keys(o, [(fA, 6, 1, 0, 0, None), (fA + 3, 18, 0, 0, 0, None)])
    imp = smat('impact_purple', 'add', strength=8)
    for k in range(2):
        o = sprite(imp, core); keys(o, [(fA + k, 6, 1, 0, rnd.random(), None), (fA + 2 + k, 16, 1, 0, rnd.random(), None), (fA + 5 + k, 20, 0, 0, rnd.random(), None)])
    shock = smat('shock_soft', 'add', tint='#d8c4ff', strength=3)
    o = sprite(shock, core); keys(o, [(fA, 4, 1, 0, 0, None), (fA + 12, 36, 0, 0, .1, None)])
    wr = smat('wind_ring', 'add', tint='#ffffff', strength=2.5)
    for k, (d0, d1, L) in enumerate(((6, 46, 14), (4, 30, 18))):
        o = sprite(wr, KPOS + Vector((0, 0, .15 + .1 * k)), face=False)
        keys(o, [(fA + k * 2, d0, 1, 0, 0, None), (fA + k * 2 + L, d1, 0, 0, .35, None)])
    # dôme : coque fresnel translucide qui gonfle
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.5, location=KPOS + Vector((0, 0, .5)))
    dome = bpy.context.object; bpy.ops.object.shade_smooth()
    dm = bpy.data.materials.new('Dome'); dm.use_nodes = True; dm.blend_method = 'BLEND'; dm.shadow_method = 'NONE'
    nt = dm.node_tree; N, Lk = nt.nodes, nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .2
    oi = N.new('ShaderNodeObjectInfo'); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    Lk.new(lw.outputs['Facing'], mu.inputs[0]); Lk.new(oi.outputs['Alpha'], mu.inputs[1])
    st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 6; Lk.new(mu.outputs[0], st.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexcol('#a867ff'); Lk.new(st.outputs[0], em.inputs['Strength'])
    ad = N.new('ShaderNodeAddShader'); Lk.new(N.new('ShaderNodeBsdfTransparent').outputs[0], ad.inputs[0]); Lk.new(em.outputs[0], ad.inputs[1])
    Lk.new(ad.outputs[0], out.inputs['Surface']); dome.data.materials.append(dm)
    for f, s, a in ((fA - 1, 0, 0), (fA, 2, 1), (fA + 4, 16, .9), (fA + 12, 24, 0), (fA + 13, 0, 0)):
        dome.scale = (s, s, s * .85); dome.keyframe_insert('scale', frame=f); dome.color = (0, 0, 0, a); dome.keyframe_insert('color', frame=f)
    # étincelles étirées dans le plan caméra du plan 4 (orientées selon leur vitesse)
    spk = smat('spark_purple', 'add', strength=6)
    cl, ct = SHOTS[3][2], SHOTS[3][4]
    fwd = (Vector(ct) - Vector(cl)).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd)
    for i in range(46):
        th = rnd.uniform(0, 2 * math.pi); v = (right * math.cos(th) + up * abs(math.sin(th)) * 1.2) * rnd.uniform(.6, 1.6)
        p0 = core + Vector((0, 0, rnd.uniform(-1, 1))); L = rnd.randint(6, 12)
        o = sprite(spk, p0)
        rot = -(th - math.pi / 2) / (2 * math.pi)
        keys(o, [(fA, (.35, 2.6), 1, 0, rot, p0), (fA + L, (.12, 1.2), 0, 0, rot, p0 + v * L * .9)])
    # braises (lentes, longues)
    emb = smat('glow', 'add', tint='#b27bff', strength=12)
    for i in range(260):
        f = rnd.randint(fA, F1 - 6); L = rnd.randint(30, 70)
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.5, 8)
        p0 = KPOS + Vector((math.cos(a) * r, math.sin(a) * r * 1.3 + (4 if f > fr(8) else 0), rnd.uniform(0, 2)))
        p1 = p0 + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(2, 6)))
        s = rnd.uniform(.15, .35)
        o = sprite(emb, p0); keys(o, [(f, s, 0, 0, 0, p0), (f + 4, s, 1, 0, 0, None), (f + L, s * .3, 0, 0, 0, p1)])
    # cratère : anneau de rochers qui jaillit + débris balistiques + poussière
    from rbx_character import rbox
    rock = bpy.data.materials.new('Rock'); rock.use_nodes = True
    rock.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = hexcol('#36333e')
    for i in range(18):
        a = i / 18 * 2 * math.pi + rnd.uniform(-.1, .1); d = rnd.uniform(3.2, 4.4); h = rnd.uniform(1, 2.2)
        o = rbox(f'Crater{i}', (0, 0, 0), (rnd.uniform(1, 1.6), rnd.uniform(.8, 1.3), h), rock, .15, 2)
        out_dir = Vector((math.cos(a), math.sin(a), 0))
        o.rotation_euler = (math.radians(-35) * math.sin(a), math.radians(35) * math.cos(a), a)
        for f, z in ((fA - 1, -h), (fA + 2, h * .25), (fA + 4, h * .15), (fK, h * .15), (F1, h * .1)):
            o.location = KPOS + out_dir * d + Vector((0, 0, z)); o.keyframe_insert('location', frame=f)
    for i in range(34):
        o = rbox(f'Debris{i}', (0, 0, 0), [rnd.uniform(.2, .5)] * 3, rock, .08, 1)
        a = rnd.uniform(0, 2 * math.pi); v = Vector((math.cos(a) * rnd.uniform(.15, .45), math.sin(a) * rnd.uniform(.15, .45), rnd.uniform(.35, .7)))
        p = KPOS + Vector((0, 0, .5)); spin = Vector([rnd.uniform(-.4, .4) for _ in range(3)])
        o.location = p - Vector((0, 0, 3)); o.keyframe_insert('location', frame=fA - 1)
        for k in range(0, 40, 2):
            q = p + v * k + Vector((0, 0, -.5 * .035 * k * k))
            if q.z < .2:
                q.z = .2; o.location = q; o.keyframe_insert('location', frame=fA + k); break
            o.location = q; o.keyframe_insert('location', frame=fA + k)
            o.rotation_euler = spin * k; o.keyframe_insert('rotation_euler', frame=fA + k)
    dust = smat('smoke_flipbook', 'alpha', tint='#5c566a', strength=1, flip=True)
    for fx0, n, rr in ((fA, 26, 4.5), (fL, 14, 2.5), (fK, 10, 2)):
        for i in range(n):
            a = i / n * 2 * math.pi; p0 = KPOS + Vector((math.cos(a) * rr * .5, math.sin(a) * rr * .5, .6))
            p1 = KPOS + Vector((math.cos(a) * rr * 2, math.sin(a) * rr * 2, 1.2)); L = rnd.randint(22, 34); s = rnd.uniform(2, 3.2)
            o = sprite(dust, p0)
            keys(o, [(fx0 + 1, s, .8, 0, rnd.random(), p0), (fx0 + L, s * 2.2, 0, .99, rnd.random(), p1)])
    o = sprite(wr, KPOS + Vector((0, 0, .1)), face=False); keys(o, [(fL, 3, .8, 0, 0, None), (fL + 12, 16, 0, 0, .2, None)])
    o = sprite(wr, KPOS + Vector((0, -1, .1)), face=False); keys(o, [(fK, 2, .6, 0, 0, None), (fK + 12, 10, 0, 0, .2, None)])
    # yeux : éclat en étoile (sparkle) + glow devant le casque
    spr = smat('sparkle', 'add', tint='#efe0ff', strength=4)
    for s_ in (1, -1):
        o = sprite(spr, Vector((.3 * s_, -.95, .14)), parent=knight_head)
        keys(o, [(fE, .25, 1, 0, 0, None), (fE + 3, 1.0, 1, 0, .02, None), (fE + 14, .45, .6, 0, .05, None), (fE + 24, 0, 0, 0, .08, None)])
    return fA, fE


# ------------------------------------------------------------------ caméra : un seul objet, coupes franches (clés CONSTANT)
#          f0   f1   cam départ            cam fin                cible départ        cible fin          focale
SHOTS = [(1, 30, (8.6, -3.4, 3.0), (6.4, -8.4, 2.8), (0, 2.6, 2.6), (0, .2, 2.7), 26),
         (31, 56, (7.5, 9.5, 5.2), (6.0, 7.8, 4.6), (0, -6, 1.8), (0, -6, 1.6), 30),
         (57, 86, (12.5, -4.5, 2.0), (10.5, -5.2, 2.2), (0, -9, 1.6), (0, -9, 2.0), 30),
         (87, 119, (4.2, -17.5, .8), (3.6, -16.5, 1.0), (0, -9, 2.8), (0, -8.5, 2.2), 22),
         (120, 164, (-9.0, -2.2, 4.4), (-7.4, -3.2, 3.7), (0, -9, 2.6), (0, -9, 3.2), 30),
         (165, 195, (1.4, -4.3, 5.0), (.8, -4.9, 4.8), (0, -9, 4.5), (0, -9, 4.5), 38),
         (196, 240, (15.5, -1.5, 3.4), (14.0, -3.2, 3.0), (0, -4.2, 2.5), (0, -4.6, 2.3), 28)]

def camera():
    global CAM
    cam = link(bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))); tgt = link(bpy.data.objects.new('CamT', None))
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    S.camera = cam; cam.data.clip_end = 500; CAM = cam
    for f0, f1, c0, c1, t0, t1, lens in SHOTS:
        for f, cp, tp in ((f0, c0, t0), (f1, c1, t1)):
            cam.location = cp; cam.keyframe_insert('location', frame=f); tgt.location = tp; tgt.keyframe_insert('location', frame=f)
            cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
        set_interp(cam, f1, 'CONSTANT'); set_interp(tgt, f1, 'CONSTANT'); set_interp(cam.data, f1, 'CONSTANT')
    for f0, f1, amp in ((60, 86, .03), (87, 104, .22), (94, 100, .1), (217, 224, .05)):  # secousses
        for fc in cam.animation_data.action.fcurves:
            n = fc.modifiers.new('NOISE'); n.scale = 1.2; n.strength = amp; n.phase = fc.array_index * 17 + f0
            n.use_restricted_range = True; n.frame_start = f0; n.frame_end = f1; n.blend_out = (f1 - f0) * .6


# ------------------------------------------------------------------ assemblage
build_set(); camera()
mageJ, mageGlow = load_char('ShadowMage', 6)
kJ, kGlow = load_char('CrimsonKnight', 0)
sim = D.Secondary(fps=FPS, frames=F1)
add_dynamics(sim, 'ShadowMage', mageJ); add_dynamics(sim, 'CrimsonKnight', kJ)
mk = drive(mageJ, 'Caster.json', (0, 0, 0), 0)
mk.update(drive(kJ, 'Knight.json', (0, 0, -9), 180))
for jn, mats in MATS.items():
    sim.track(jn.rsplit('_J', 1)[0], mats)
for nm in ('ShadowMage', 'CrimsonKnight'):
    for part, c in D.R6_REST.items():
        sim.rest[f'{nm}:{part}'] = np.array(Matrix.Translation(c))
D.R6_BOX.update({f'{nm}:{p}': b for nm in ('ShadowMage', 'CrimsonKnight') for p, b in list(D.R6_BOX.items()) if ':' not in p})
tC, tA, tL = mk['Circle'], mk['Arise'], mk['Land']
KP = np.array([0.0, -9.0, 0.0])

def wind(t, X):
    """Vent des VFX (studs/s²) : brise + rafales, aspiration en spirale vers le cercle pendant la charge,
    souffle radial + colonne ascendante à l'impact (Arise) et à l'atterrissage (Land)."""
    d = X - KP; d[:, 2] = 0; r = np.linalg.norm(d, axis=1, keepdims=True) + 1e-3; out = d / r
    tang = np.stack([-out[:, 1], out[:, 0], np.zeros(len(X))], 1)
    a = np.zeros_like(X)
    a[:, 0] += 5 * np.sin(1.3 * t) + 3 * np.sin(4.1 * t + X[:, 2])            # brise latérale
    a += 4 * np.sin(6 * t + X[:, [2, 0, 1]] * 1.7)                              # turbulence (flottement)
    ch = np.clip((t - tC) / max(tA - tC, 1e-3), 0, 1) * (t < tA + .05)
    fall = 1 / (1 + (r / 7) ** 2)
    a += (-out * 55 + tang * 45) * (ch * fall) + np.array([0, 0, 40.0]) * (ch * np.exp(-r / 3))
    for t0, amp, up in ((tA, 900, 700), (tL, 260, 120)):
        if t >= t0:
            k = np.exp(-(t - t0) / .14)
            a += out * (amp * k / (1 + (r / 5) ** 2)) + np.array([0, 0, up]) * (k * np.exp(-r / 2.5))
    return a
sim.wind = wind
print('\n'.join(sim.run(os.path.join(OUT, '_cache'), report=os.path.join(OUT, 'dynamics_report.txt'))))
hand = link(bpy.data.objects.new('Hand', None)); hand.location = (-1.5, -.2, 1.8)
bpy.context.view_layer.update()
S.frame_set(1); hand.parent = mageJ['Right Arm']; hand.matrix_parent_inverse = Matrix.Translation(-Vector((-1.5, 0, 3)))
fA, fE = vfx(hand, kJ['Head'], mk)
# yeux / gemme : éteints -> braise à l'émergence -> embrasement au marqueur EyesGlow
for m in kGlow:
    gs = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, v in ((1, 0), (fA - 10, 0), (fA, 3), (fE - 1, 1.5), (fE + 2, 10), (fE + 14, 5), (F1, 5)):
        gs.default_value = v; gs.keyframe_insert('default_value', frame=f)

e = S.eevee
w, h = map(int, opt.get('--res', '1280x720').split('x')); S.render.resolution_x, S.render.resolution_y = w, h
e.taa_render_samples = int(opt.get('--samples', 16)); e.use_bloom = True; e.bloom_threshold = .85; e.bloom_intensity = .06
e.bloom_radius = 6; e.use_gtao = True; e.use_soft_shadows = True; e.use_volumetric_lights = True
e.volumetric_tile_size = '16'; e.volumetric_end = 90; e.use_motion_blur = True; e.motion_blur_shutter = .45
e.shadow_cube_size = '1024'; e.shadow_cascade_size = '2048'
S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'Medium High Contrast'
S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(OUT, 'f_')
if '--blend' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'eveil_v6.blend'))
if '--stills' in opt:
    for f in map(int, opt['--stills'].split(',')):
        S.frame_set(f); S.render.filepath = os.path.join(OUT, f'still_{f:03d}.png'); bpy.ops.render.render(write_still=True)
elif '--no-render' not in argv:
    bpy.ops.render.render(animation=True)
