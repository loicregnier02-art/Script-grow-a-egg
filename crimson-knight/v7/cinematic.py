"""Cinématique « Éveil » v7 : salle du trône (arena.py) + persos v7 (skill E) + anims summon_* du skill (lint OK)
+ VFX d'ombre à l'ENCRE (flaque, fissures, tentacules, flammes et volutes noires à liseré froid ; pas de cercle violet,
pas d'éclairs fins, pas de flash blanc) + mouvement secondaire (tools/rbx_dynamics.py) + étalonnage au compositeur.
blender -b --factory-startup -P cinematic.py -- OUT_DIR [--res 1280x720] [--samples 16] [--stills 30,90] [--blend]

Beat sheet (24 fps, O = 1.6 s de marche avant la recette d'invocation du skill)
 t          frames    caméra                               lanceur                invoqué              VFX
 0.0-1.6    1-39      large 3/4 face, contre-plongée, salle entre par le tapis    sous terre           braseros, poussière dans les rayons
 1.6-2.5    39-61     3/4 face plan moyen                  s'arrête, tête plonge  -                    -
 2.5-3.95   61-95     contre-plongée basse, flaque devant  ShadowGather (main)    -                    Gather : flaque d'encre, volutes qui rampent, étalonnage froid
 3.95-4.22  95-102    gros plan buste 3/4                  AriseLoad              -                    -
 4.22-5.0   102-120   large bas derrière l'épaule du mage  AriseApex / Hold       émerge (Emerge)      Arise : flash SOMBRE, impact frame, fissures, tentacules, flammes noires, anneau de vent noir
 5.0-6.6    121-159   face sur l'invoqué, trône derrière   Hold                   RiseTall -> genou    flammes d'ombre sur le torse, poussière (Land, Kneel)
 6.6-7.6    159-183   gros plan casque                     -                      tête relevée         EyesGlow : yeux + éclat
 7.6-10.0   183-240   large latéral, trône, salle          SovereignStand         genou à terre        volutes qui retombent, flaque qui se résorbe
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
VFX = os.path.join(HERE, 'vfx')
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



# ------------------------------------------------------------------ décor : salle du trône (arena.py) + éclairage des persos
KP = Vector((0, -7, 0))          # point d'émergence (cercle du tapis), Blender
sys.path.insert(0, HERE); import arena as AR

def build_set():
    w = bpy.data.worlds.new('hall'); S.world = w; w.use_nodes = True; N = w.node_tree.nodes
    N['Background'].inputs[0].default_value = hexcol('#05050a'); N['Background'].inputs[1].default_value = 1
    vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = .011
    vol.inputs['Color'].default_value = hexcol('#a4a8c8'); w.node_tree.links.new(vol.outputs[0], N['World Output'].inputs['Volume'])
    info = AR.build_blender(kit=os.path.join(KIT, 'blender'))
    def L(name, kind, loc, energy, col, look=None, **kw):
        o = link(bpy.data.objects.new(name, bpy.data.lights.new(name, kind))); o.location = loc
        o.data.energy = energy; o.data.color = hexcol(col)[:3]
        for k, v in kw.items():
            setattr(o.data, k, v)
        if look:
            o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    # persos : key doux + liseré froid de dos (lecture de silhouette dans une salle sombre), sans rouge sur le mage
    L('MageKey', 'AREA', (4.5, -4.5, 6.5), 420, '#c8ccff', look=(0, 0, 3.2), size=5)
    L('MageRim', 'SPOT', (-1.5, 7, 7.5), 2600, '#9fb4ff', look=(0, 0, 3.2), spot_size=math.radians(30), spot_blend=.5)
    kk = L('KnightKey', 'AREA', (-5.5, -2.5, 6.5), 0, '#ffd8d0', look=(0, -7, 3), size=5)
    kr = L('KnightRim', 'SPOT', (1.5, -15, 8), 0, '#8fa8ff', look=(0, -7, 3), spot_size=math.radians(28), spot_blend=.5)
    pool = L('PoolGlow', 'POINT', (0, -7, .6), 0, '#6a4cff', shadow_soft_size=3)
    # braseros : flamme qui vacille (bruit sur l'énergie)
    for o in info['lights']:
        if o.name.startswith('Braz'):
            o.data.keyframe_insert('energy', frame=1)
            fc = o.data.animation_data.action.fcurves[0]; n = fc.modifiers.new('NOISE')
            n.scale = 3; n.strength = o.data.energy * .35; n.phase = rnd.uniform(0, 100)
    return info, kk, kr, pool


# ------------------------------------------------------------------ feux des braseros (flipbook, en boucle)
def brazier_fires(fires):
    fire = smat('fire_flipbook_fire', 'add', strength=2.6, flip=True)
    for name, p in fires:
        for f in range(-14, F1, 3):
            L = rnd.randint(13, 17); s = rnd.uniform(1.5, 2.1); x = rnd.uniform(-.25, .25)
            o = sprite(fire, p + Vector((x, rnd.uniform(-.25, .25), .55)))
            keys(o, [(max(1, f), s, 1, max(0, (1 - f) / L) if f < 1 else 0, rnd.uniform(-.02, .02), None),
                     (f + L, s * 1.15, .9, .99, rnd.uniform(-.04, .04), p + Vector((x * 1.4, 0, 1.0)))])


# ------------------------------------------------------------------ matériaux encre (meshes) : noir + liseré froid (coque inversée)
def ink_mesh_mats(o, rim='#6a4cff', rim_w=.05, body='#06040a'):
    m = bpy.data.materials.new('ink_body'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexcol(body); b.inputs['Roughness'].default_value = .35
    b.inputs['Specular IOR Level'].default_value = .3
    e = bpy.data.materials.new('ink_rim'); e.use_nodes = True; nt = e.node_tree; nt.nodes.clear(); e.use_backface_culling = True
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexcol(rim); em.inputs['Strength'].default_value = 2.2
    oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], oo.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m); o.data.materials.append(e)
    sm = o.modifiers.new('hull', 'SOLIDIFY'); sm.thickness = rim_w; sm.offset = 1; sm.use_flip_normals = True
    sm.material_offset = 1; sm.use_rim = False
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ------------------------------------------------------------------ recettes VFX d'ombre (encre), alignées sur les marqueurs
def vfx(hand, kJ, mk, mageJ):
    import vfx_meshes as VM
    fG, fA, fL, fK, fE = fr(mk['Gather']), fr(mk['Arise']), fr(mk['Land']), fr(mk['Kneel']), fr(mk['EyesGlow'])
    # --- Gather : flaque d'encre qui s'étale sous le point d'émergence, puis qui se résorbe lentement
    ink = smat('ink_pool_dark', 'alpha', strength=1)
    o = sprite(ink, KP + Vector((0, 0, .07)), face=False)
    keys(o, [(fG, .5, 1, 0, 0, None), (fG + 10, 4.5, 1, 0, .02, None), (fA - 4, 8.5, 1, 0, .06, None), (fA + 2, 15, 1, 0, .08, None),
             (fA + 30, 13, 1, 0, .1, None), (F1, 9, 1, 0, .14, None)], interp='BEZIER')
    o2 = sprite(ink, KP + Vector((.4, .6, .075)), face=False)       # seconde couche décalée : bord irrégulier
    keys(o2, [(fG + 6, .5, .9, 0, .3, None), (fA - 2, 7, .9, 0, .27, None), (fA + 3, 12, .9, 0, .25, None), (F1, 8, .8, 0, .2, None)])
    # traînée d'encre qui relie le lanceur à la flaque (la cause avant l'effet)
    for k in range(7):
        t = (k + 1) / 8; p = Vector((0, 0, 0)).lerp(KP, t) + Vector((rnd.uniform(-.4, .4), 0, .065 + .001 * k))
        o = sprite(ink, p, face=False)
        keys(o, [(fG + 3 + k * 2, .2, 1, 0, rnd.random(), None), (fG + 9 + k * 2, rnd.uniform(1.4, 2.4), 1, 0, rnd.random(), None),
                 (fA + 40, rnd.uniform(1.6, 2.4), 1, 0, rnd.random(), None), (fA + 70, .3, 0, 0, rnd.random(), None)])
    # volutes noires qui rampent de la flaque vers le lanceur, au ras du sol (moving hold de la main)
    wisp = smat('shadow_wisp_dark', 'alpha', strength=1); wispP = smat('shadow_wisp_purple', 'alpha', strength=1.3)
    for f in range(fG, fA - 2, 2):
        a = rnd.uniform(0, 2 * math.pi); p0 = KP + Vector((math.cos(a) * 3, math.sin(a) * 2, .4))
        p1 = Vector((rnd.uniform(-1, 1), rnd.uniform(-.5, .5), rnd.uniform(1.2, 2.6)))
        o = sprite(wisp if rnd.random() < .8 else wispP, p0); L = rnd.randint(18, 26); s = rnd.uniform(1.0, 1.8)
        keys(o, [(f, (s * .5, s), 0, 0, rnd.uniform(-.1, .1), p0), (f + 4, (s * .6, s * 1.4), 1, 0, 0, None),
                 (f + L, (s * .3, s * 2), 0, 0, rnd.uniform(-.1, .1), p1)])
    # volutes qui s'élèvent de la flaque (montée de la tension)
    for f in range(fG + 8, fA, 2):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.5, 3.5); p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, .2))
        o = sprite(wisp, p0); L = rnd.randint(16, 24); s = rnd.uniform(.9, 1.6)
        keys(o, [(f, (s * .5, s), 0, 0, 0, p0), (f + 3, (s * .6, s * 1.6), 1, 0, 0, None),
                 (f + L, (s * .4, s * 2.4), 0, 0, rnd.uniform(-.05, .05), p0 + Vector((0, 0, rnd.uniform(2.5, 5))))])
    # ombre autour de la main du lanceur (encre, pas de lueur)
    flameD = smat('shadow_flame_flipbook_dark', 'alpha', strength=1, flip=True)
    for f in range(fG + 4, fA + 30, 3):
        o = sprite(flameD, Vector((rnd.uniform(-.15, .15), rnd.uniform(-.15, .15), .1)), parent=hand)
        L = rnd.randint(12, 16); s = rnd.uniform(.9, 1.4)
        keys(o, [(f, s * .6, 1, 0, rnd.uniform(-.05, .05), None), (f + L, s, .9, .99, rnd.uniform(-.1, .1), None)])

    # --- Arise : fissures lumineuses, anneau de vent NOIR, tentacules à liseré, gerbe de flammes et volutes d'encre
    cr = smat('shadow_cracks_purple', 'add', strength=2.4)
    o = sprite(cr, KP + Vector((0, 0, .09)), face=False)
    keys(o, [(fA - 2, 6, 0, 0, 0, None), (fA, 16, 1, 0, .03, None), (fA + 3, 19, 1, 0, .04, None), (fA + 30, 19, .45, 0, .05, None),
             (fK + 20, 19, .18, 0, .06, None), (F1, 19, .1, 0, .07, None)])
    wr = smat('wind_ring', 'alpha', tint='#000000', strength=0)
    for k, (d0, d1, L) in enumerate(((5, 30, 12), (3, 20, 16))):
        o = sprite(wr, KP + Vector((0, 0, .3 + .25 * k)), face=False)
        keys(o, [(fA + k * 2, d0, .95, 0, 0, None), (fA + k * 2 + L, d1, 0, 0, .3, None)])
    glow = smat('glow', 'add', tint='#7a5aff', strength=1.2)                    # halo faible (le noir reste roi)
    o = sprite(glow, KP + Vector((0, 0, 2.5))); keys(o, [(fA - 6, 2, 0, 0, 0, None), (fA, 12, .35, 0, 0, None), (fA + 26, 10, 0, 0, 0, None)])
    for seed, n, sc, rot, delay in ((5, 7, 2.3, 0, 0), (11, 6, 1.6, 40, 2)):
        o = VM.ALL['tendrils'](n=n, seed=seed); link_to_scene(o); ink_mesh_mats(o, rim_w=.05 / sc)
        o.location = KP; o.rotation_euler.z = math.radians(rot)
        f0 = fA + delay
        for f, sz, rz in ((f0 - 1, .01, 0), (f0, .25, 0), (f0 + 5, 1.18, .05), (f0 + 9, 1.0, .08), (fL + 4, .96, .16),
                          (fL + 12, .2, .2), (fL + 13, .01, .2)):
            o.scale = (sc * (.6 + .4 * min(sz, 1)), sc * (.6 + .4 * min(sz, 1)), sc * sz); o.keyframe_insert('scale', frame=f)
            o.rotation_euler.z = math.radians(rot) + rz; o.keyframe_insert('rotation_euler', frame=f)
    pil = VM.ALL['ink_pillar'](); link_to_scene(pil); ink_mesh_mats(pil, rim='#5a40e0', rim_w=.04)
    pil.location = KP
    for f, sxy, sz in ((fA - 1, .01, .01), (fA, 1.6, .8), (fA + 3, 1.9, 2.4), (fA + 8, 1.4, 2.8), (fA + 14, .6, 3.0), (fA + 16, .01, 3.0)):
        pil.scale = (sxy, sxy, sz); pil.keyframe_insert('scale', frame=f)
    for f in range(fA, fA + 26):                                                # gerbe de flammes noires
        for _ in range(3 if f < fA + 8 else 1):
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.3, 2.8); p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(.6, 3)))
            L = rnd.randint(12, 18); s = rnd.uniform(3, 5.5)
            o = sprite(flameD, p0)
            keys(o, [(f, s * .6, 1, 0, rnd.uniform(-.03, .03), p0), (f + L, s, .85, .99, rnd.uniform(-.06, .06), p0 + Vector((0, 0, rnd.uniform(1, 3))))])
    for i in range(26):                                                         # volutes d'encre qui montent haut
        f = fA + rnd.randint(0, 20); a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.5, 4.5)
        p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(1.5, 4))); L = rnd.randint(26, 40); s = rnd.uniform(1.2, 2.6)
        o = sprite(wisp if i % 4 else wispP, p0)
        keys(o, [(f, (s * .4, s * 1.2), 1, 0, rnd.uniform(-.05, .05), p0), (f + L, (s * .3, s * 2.6), 0, 0, rnd.uniform(-.08, .08),
                                                                              p0 + Vector((0, 0, rnd.uniform(5, 9))))])
    # éclats de dalles arrachés par l'émergence
    from rbx_character import rbox
    rock = bpy.data.materials.new('Tile'); rock.use_nodes = True
    rock.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = hexcol('#2a1a1c')
    for i in range(16):
        o = rbox(f'Debris{i}', (0, 0, 0), (rnd.uniform(.3, .7), rnd.uniform(.3, .7), .18), rock, .04, 1)
        a = rnd.uniform(0, 2 * math.pi); v = Vector((math.cos(a) * rnd.uniform(.12, .35), math.sin(a) * rnd.uniform(.12, .35), rnd.uniform(.3, .6)))
        p = KP + Vector((math.cos(a) * 1.2, math.sin(a) * 1.2, .2)); spin = Vector([rnd.uniform(-.4, .4) for _ in range(3)])
        o.location = p - Vector((0, 0, 3)); o.keyframe_insert('location', frame=fA - 1)
        for k in range(0, 40, 2):
            q = p + v * k + Vector((0, 0, -.5 * .035 * k * k))
            if q.z < .1:
                q.z = .1; o.location = q; o.keyframe_insert('location', frame=fA + k); break
            o.location = q; o.keyframe_insert('location', frame=fA + k)
            o.rotation_euler = spin * k; o.keyframe_insert('rotation_euler', frame=fA + k)

    # --- Emerge : flammes d'ombre accrochées au torse du chevalier (1.3 s), puis aura qui retombe
    flameP = smat('shadow_flame_flipbook_purple', 'alpha', strength=1.2, flip=True)
    for f in range(fA + 2, fK + 10, 2):
        o = sprite(flameD if rnd.random() < .75 else flameP, Vector((rnd.uniform(-1.1, 1.1), rnd.uniform(-.5, .6), rnd.uniform(-1, 1.6))),
                   parent=kJ['Torso'])
        L = rnd.randint(12, 18); s = rnd.uniform(1.6, 2.8) * (1.0 if f < fL + 12 else .6)
        keys(o, [(f, s * .6, .95, 0, rnd.uniform(-.03, .03), None), (f + L, s, .8, .99, rnd.uniform(-.06, .06), None)])
    dust = smat('smoke_flipbook', 'alpha', tint='#3a3440', strength=1, flip=True)
    for fx0, n, rr in ((fL, 14, 2.2), (fK, 10, 1.8)):
        for i in range(n):
            a = i / n * 2 * math.pi; p0 = KP + Vector((math.cos(a) * rr * .5, math.sin(a) * rr * .5, .5))
            p1 = KP + Vector((math.cos(a) * rr * 2, math.sin(a) * rr * 2, 1.1)); L = rnd.randint(20, 30); s = rnd.uniform(1.6, 2.6)
            o = sprite(dust, p0); keys(o, [(fx0 + 1, s, .7, 0, rnd.random(), p0), (fx0 + L, s * 2.2, 0, .99, rnd.random(), p1)])
    # volutes résiduelles qui retombent lentement jusqu'à la fin
    for f in range(fK, F1 - 10, 4):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1, 4); p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(.1, .6)))
        o = sprite(wisp, p0); L = rnd.randint(30, 44); s = rnd.uniform(.8, 1.4)
        keys(o, [(f, (s * .4, s), 0, 0, 0, p0), (f + 6, (s * .5, s * 1.3), .8, 0, 0, None),
                 (f + L, (s * .3, s * 1.8), 0, 0, rnd.uniform(-.05, .05), p0 + Vector((0, 0, rnd.uniform(1.5, 3))))])

    # --- EyesGlow : 2 yeux blancs + éclat en étoile
    eye = smat('eye_glow_purple', 'add', strength=2.5); spr = smat('sparkle', 'add', tint='#f2ecff', strength=4)
    for s_ in (1, -1):
        p = Vector((.3 * s_, -.95, .14))
        o = sprite(eye, p, parent=kJ['Head'])
        keys(o, [(fE - 1, .05, 0, 0, 0, None), (fE + 1, .42, 1, 0, 0, None), (fE + 12, .3, .8, 0, 0, None), (F1, .28, .7, 0, 0, None)])
        o = sprite(spr, p, parent=kJ['Head'])
        keys(o, [(fE, .15, 1, 0, 0, None), (fE + 3, .7, 1, 0, .02, None), (fE + 14, .3, .6, 0, .05, None), (fE + 24, 0, 0, 0, .08, None)])
    return fG, fA, fE


def link_to_scene(o):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    S.collection.objects.link(o); return o


# ------------------------------------------------------------------ caméra : 3/4 face, contre-plongée sur les gestes clés (cinematics.md)
#          f0   f1   cam départ             cam fin                cible départ        cible fin          focale
SHOTS = [(1, 38, (5.2, -4.4, 1.5), (4.2, -5.2, 1.7), (0, 6.0, 3.6), (0, 1.4, 3.3), 20),      # entrée : salle, portes, mage qui avance
         (39, 60, (4.4, -6.4, 2.3), (4.0, -6.0, 2.3), (0, 0, 3.4), (0, 0, 3.4), 28),          # 3/4 face plan moyen
         (61, 94, (-6.2, -5.0, 1.0), (-5.8, -4.6, 1.0), (0, -2.4, 2.4), (0, -2.8, 2.5), 24),  # Gather : contre-plongée, mage + flaque
         (95, 101, (3.9, -5.6, 3.1), (3.8, -5.4, 3.1), (0, -.3, 3.4), (0, -.3, 3.5), 28),     # Load : plan buste
         (102, 120, (6.8, -1.6, 1.1), (6.4, -1.9, 1.2), (0, -4.4, 3.2), (0, -4.6, 3.6), 22),  # Arise : 3/4 face sur les deux, contre-plongée
         (121, 158, (-2.6, -1.2, 1.2), (-2.3, -2.0, 1.3), (0, -7.5, 3.6), (0, -7.5, 3.0), 26),# invoqué de face, trône derrière
         (159, 182, (1.6, -1.2, 2.3), (1.5, -1.4, 2.3), (0, -6.2, 2.9), (0, -6.2, 2.95), 40), # gros plan casque (yeux), télé
         (183, 240, (6.4, 3.4, 5.6), (5.6, 2.2, 5.0), (0, -6, 2.4), (0, -7, 2.6), 22)]        # large final : mage de dos, chevalier, trône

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
    for f0, f1, amp in ((70, 94, .015), (102, 114, .2), (118, 126, .06), (140, 146, .05)):   # secousses
        for fc in cam.animation_data.action.fcurves:
            n = fc.modifiers.new('NOISE'); n.scale = 1.2; n.strength = amp; n.phase = fc.array_index * 17 + f0
            n.use_restricted_range = True; n.frame_start = f0; n.frame_end = f1; n.blend_out = (f1 - f0) * .6


# ------------------------------------------------------------------ étalonnage (compositeur) : froid pendant Gather, flash SOMBRE + impact frame à Arise
def grading(fG, fA):
    S.use_nodes = True; nt = S.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
    rl = N.new('CompositorNodeRLayers'); comp = N.new('CompositorNodeComposite')
    hs = N.new('CompositorNodeHueSat'); Lk.new(rl.outputs['Image'], hs.inputs['Image'])
    cb = N.new('CompositorNodeColorBalance'); cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.gain = (.92, .96, 1.08); cb.lift = (1.0, 1.0, 1.02); Lk.new(hs.outputs[0], cb.inputs['Image'])
    ex = N.new('CompositorNodeExposure'); Lk.new(cb.outputs[0], ex.inputs['Image'])
    # impact frame : silhouettes (seuil de luminance) noir sur violet pâle puis blanc-violet sur noir, 1 frame chacune
    bw = N.new('CompositorNodeRGBToBW'); Lk.new(rl.outputs['Image'], bw.inputs[0])
    ramp = N.new('CompositorNodeValToRGB'); Lk.new(bw.outputs[0], ramp.inputs[0])
    ramp.color_ramp.interpolation = 'CONSTANT'; e0, e1 = ramp.color_ramp.elements
    e0.position = 0; e0.color = (.02, .015, .03, 1); e1.position = .06; e1.color = (.78, .74, 1.0, 1)
    ramp2 = N.new('CompositorNodeValToRGB'); Lk.new(bw.outputs[0], ramp2.inputs[0])
    ramp2.color_ramp.interpolation = 'CONSTANT'; g0, g1 = ramp2.color_ramp.elements
    g0.position = 0; g0.color = (.86, .82, 1.0, 1); g1.position = .06; g1.color = (.02, .015, .03, 1)
    m1 = N.new('CompositorNodeMixRGB'); Lk.new(ex.outputs[0], m1.inputs[1]); Lk.new(ramp2.outputs[0], m1.inputs[2])
    m2 = N.new('CompositorNodeMixRGB'); Lk.new(m1.outputs[0], m2.inputs[1]); Lk.new(ramp.outputs[0], m2.inputs[2])
    Lk.new(m2.outputs[0], comp.inputs['Image'])
    sat = hs.inputs['Saturation']; expo = ex.inputs['Exposure']
    for f, sv, ev in ((1, 1.0, 0), (fG - 2, 1.0, 0), (fG + 8, .5, -.25), (fA - 1, .45, -.35), (fA, .3, -1.6), (fA + 3, .4, -1.0),
                      (fA + 10, .55, -.45), (fA + 19, .8, -.15), (fA + 40, .85, -.1), (F1, .85, -.1)):
        sat.default_value = sv; sat.keyframe_insert('default_value', frame=f)
        expo.default_value = ev; expo.keyframe_insert('default_value', frame=f)
    for node, fon in ((m1, fA), (m2, fA + 1)):
        fac = node.inputs['Fac']
        for f, v in ((1, 0), (fon - 1, 0), (fon, 1), (fon + 1, 0)):
            fac.default_value = v; fac.keyframe_insert('default_value', frame=f)
        for fc in nt.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                if fc.data_path.startswith(f'nodes["{node.name}"]'):
                    k.interpolation = 'CONSTANT'


# ------------------------------------------------------------------ assemblage
info, kKey, kRim, pool = build_set(); camera()
brazier_fires(info['fires'])
mageJ, mageGlow = load_char('ShadowMage', 6)
kJ, kGlow = load_char('CrimsonKnight', 0)
sim = D.Secondary(fps=FPS, frames=F1)
add_dynamics(sim, 'ShadowMage', mageJ); add_dynamics(sim, 'CrimsonKnight', kJ)
mk = drive(mageJ, 'Caster.json', (0, 0, 0), 0)
mk.update(drive(kJ, 'Knight.json', (0, 0, -7), 180))
for jn, mats in MATS.items():
    sim.track(jn.rsplit('_J', 1)[0], mats)
for nm in ('ShadowMage', 'CrimsonKnight'):
    for part, c in D.R6_REST.items():
        sim.rest[f'{nm}:{part}'] = np.array(Matrix.Translation(c))
D.R6_BOX.update({f'{nm}:{p}': b for nm in ('ShadowMage', 'CrimsonKnight') for p, b in list(D.R6_BOX.items()) if ':' not in p})
tG, tA, tL = mk['Gather'], mk['Arise'], mk['Land']
KPn = np.array(KP[:])

def wind(t, X):
    """Vent (studs/s²) : courant d'air de la salle + turbulence, aspiration en spirale vers la flaque pendant Gather,
    souffle radial + colonne ascendante à Arise, plus faible à Land."""
    d = X - KPn; d[:, 2] = 0; r = np.linalg.norm(d, axis=1, keepdims=True) + 1e-3; out = d / r
    tang = np.stack([-out[:, 1], out[:, 0], np.zeros(len(X))], 1)
    a = np.zeros_like(X)
    a[:, 1] += 4 * np.sin(1.1 * t) + 2.5 * np.sin(3.7 * t + X[:, 2])           # courant d'air portes -> trône
    a += 3.5 * np.sin(6 * t + X[:, [2, 0, 1]] * 1.7)
    ch = np.clip((t - tG) / max(tA - tG, 1e-3), 0, 1) * (t < tA + .05)
    fall = 1 / (1 + (r / 7) ** 2)
    a += (-out * 45 + tang * 35) * (ch * fall) + np.array([0, 0, 30.0]) * (ch * np.exp(-r / 3))
    for t0, amp, up in ((tA, 800, 600), (tL, 220, 100)):
        if t >= t0:
            k = np.exp(-(t - t0) / .14)
            a += out * (amp * k / (1 + (r / 5) ** 2)) + np.array([0, 0, up]) * (k * np.exp(-r / 2.5))
    return a
sim.wind = wind
print('\n'.join(sim.run(os.path.join(OUT, '_cache'), report=os.path.join(OUT, 'dynamics_report.txt'))))
hand = link(bpy.data.objects.new('Hand', None)); hand.location = (-1.5, -.2, 1.8)
bpy.context.view_layer.update()
S.frame_set(1); hand.parent = mageJ['Right Arm']; hand.matrix_parent_inverse = Matrix.Translation(-Vector((-1.5, 0, 3)))
fG, fA, fE = vfx(hand, kJ, mk, mageJ)
# l'invoqué est sous le sol jusqu'à Emerge : panache et cape dépasseraient du dallage -> invisible avant
for o in bpy.data.objects:
    if o.name.startswith('CrimsonKnight:') and o.type == 'MESH':
        for f, hd in ((1, True), (fA - 1, True), (fA, False)):
            o.hide_render = hd; o.keyframe_insert('hide_render', frame=f)
# lumières de l'invoqué et de la flaque, calées sur les marqueurs
for lt, ks in ((kKey, ((1, 0), (fA - 2, 0), (fA + 2, 900), (F1, 900))), (kRim, ((1, 0), (fA - 2, 0), (fA + 2, 2800), (F1, 2400))),
               (pool, ((1, 0), (fG, 0), (fG + 20, 220), (fA - 1, 380), (fA, 2600), (fA + 8, 600), (fA + 40, 180), (F1, 120)))):
    for f, v in ks:
        lt.data.energy = v; lt.data.keyframe_insert('energy', frame=f)
# yeux / agrafes : éteints -> braise à l'émergence -> embrasement au marqueur EyesGlow
for m in kGlow:
    gs = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, v in ((1, 0), (fA - 10, 0), (fA, 2), (fE - 1, 1.2), (fE + 2, 10), (fE + 14, 5), (F1, 5)):
        gs.default_value = v; gs.keyframe_insert('default_value', frame=f)
grading(fG, fA)

e = S.eevee
w, h = map(int, opt.get('--res', '1280x720').split('x')); S.render.resolution_x, S.render.resolution_y = w, h
e.taa_render_samples = int(opt.get('--samples', 16)); e.use_bloom = True; e.bloom_threshold = .9; e.bloom_intensity = .05
e.bloom_radius = 6; e.use_gtao = True; e.use_soft_shadows = True; e.use_volumetric_lights = True; e.use_ssr = True
e.volumetric_tile_size = '16'; e.volumetric_end = 80; e.use_motion_blur = True; e.motion_blur_shutter = .45
e.shadow_cube_size = '1024'; e.shadow_cascade_size = '2048'
S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'Medium High Contrast'
S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(OUT, 'f_')
if '--blend' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'eveil_v7.blend'))
if '--stills' in opt:
    for f in map(int, opt['--stills'].split(',')):
        S.frame_set(f); S.render.filepath = os.path.join(OUT, f'still_{f:03d}.png'); bpy.ops.render.render(write_still=True)
elif '--no-render' not in argv:
    bpy.ops.render.render(animation=True)
