"""ARISE v10 : le Mage d'ombre (mage/r6_mage.blend, tête v3) relève le Chevalier écarlate (knight/r6_knight.blend)
dans la salle du trône. Écrit pour Blender 5.2 (bpy), rendu Eevee, étalonnage + impact frames en post (post.py).

  blender -b --factory-startup -P arise.py -- OUT_DIR [--res 1280x720] [--samples 24] [--stills 100,140] [--range 1-240]

Réutilise, du round v7 : la salle (v7/arena.py, recolorée ici d'après la case du chevalier : hautes fenêtres gris-bleu,
piliers sombres cerclés d'or, escalier mauve, trône clair, brume), les anims d'invocation (v7/anims, dérivées de
anim_examples/summon_*.json du skill, lint OK) et les textures d'encre. Les VFX suivent vfx-pro (LESSONS + Quality Bar) :
UN effet dense par moment, une texture différente par couche, valeurs sombres (encre noire à liseré froid, pas de
brouillard violet), flash SOMBRE de quelques images, anneaux d'arcs de textures différentes dont un au ralenti,
aiguilles violentes puis figées, étincelles avec gravité, fumée qui vieillit, débris, lumière-flash.

Beat sheet (24 fps)
 t          frames    caméra                               lanceur                invoqué              VFX
 0.0-1.6    1-39      large 3/4 face, contre-plongée        entre sur le tapis     sous terre           braseros, brume
 1.6-2.5    39-61     3/4 face plan moyen                   s'arrête, tête plonge  -                    -
 2.5-3.95   61-95     contre-plongée basse, flaque devant   ShadowGather           -                    flaque, volutes, points aspirés
 3.95-4.22  95-102    gros plan buste 3/4                   AriseLoad              -                    flammes noires à la main
 4.22-5.0   102-120   3/4 face sur les deux, contre-plongée AriseApex / Hold       émerge               ARISE : flash sombre, gerbe, arcs, aiguilles
 5.0-6.6    121-159   face sur l'invoqué, trône derrière    Hold                   se dresse -> genou   flammes d'ombre, poussière
 6.6-7.6    159-183   gros plan casque                      -                      tête relevée         yeux qui s'allument + éclat
 7.6-10.0   183-240   large, trône, salle                   SovereignStand         genou à terre        volutes qui retombent
"""
import sys, os, math, random, json
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
V10 = os.path.dirname(HERE); V7 = os.path.join(os.path.dirname(V10), 'v7')
KIT = os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts')
sys.path[:0] = [os.path.join(KIT, 'tools'), os.path.join(KIT, 'blender'), V7]
import rbx_anim as RA
from rbx_blender import hexcol

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'frames'); os.makedirs(OUT, exist_ok=True)
opt = {argv[i]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith('--')}
FPS, F1 = 24, 240
rnd = random.Random(5)
VFX = os.path.join(HERE, 'vfx'); ANIMS = os.path.join(V7, 'anims')
P = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)   # Roblox (x, y haut, -z avant) -> Blender (x, z haut, -y avant)
def rb(v): return Vector(P @ np.asarray(v, float))
def fr(t): return int(round(t * FPS)) + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.fps = FPS; S.frame_start, S.frame_end = 1, F1
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'


def link(o):
    S.collection.objects.link(o); return o


def fcurves(idb):
    """F-curves d'un datablock animé (actions à slots de Blender 4.4+ / 5.x, ou API ancienne)."""
    ad = idb.animation_data; act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
    return list(cb.fcurves) if cb else []


def set_interp(idb, frame, interp):
    for fc in fcurves(idb):
        for k in fc.keyframe_points:
            if abs(k.co[0] - frame) < .01:
                k.interpolation = interp


# ------------------------------------------------------------------ décor : salle du trône v7 recolorée d'après la case
import arena as AR
AR.MATS.update({
    'floor':    ('#433036', .3, 0, 'Slate', 0),
    'stone':    ('#4a4f5e', .75, 0, 'Limestone', 0),      # piliers gris-bleu sombre (case : fûts sombres, arêtes or)
    'stone_dk': ('#2a2d38', .85, 0, 'Slate', 0),
    'step':     ('#8a6c74', .7, 0, 'Limestone', 0),       # escalier mauve rosé
    'gold':     ('#c49a5c', .32, .9, 'Metal', 0),
    'window':   ('#c6d2e2', .5, 0, 'Glass', 3.2),         # hautes fenêtres claires gris-bleu
    'throne':   ('#d9cbc2', .5, 0, 'Marble', 0),          # trône clair à dossier en ogive
    'statue':   ('#6a6c78', .85, 0, 'Concrete', 0),
    'ceiling':  ('#15161c', .9, 0, 'Slate', 0),
})
KP = Vector((0, -7, 0))          # point d'émergence (cercle du tapis)


def L(name, kind, loc, energy, col, look=None, **kw):
    o = link(bpy.data.objects.new(name, bpy.data.lights.new(name, kind))); o.location = loc
    o.data.energy = energy; o.data.color = hexcol(col)[:3]
    for k, v in kw.items():
        setattr(o.data, k, v)
    if look:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def build_set():
    w = bpy.data.worlds.new('hall'); S.world = w; w.use_nodes = True; N = w.node_tree.nodes
    N['Background'].inputs[0].default_value = hexcol('#0b0c12'); N['Background'].inputs[1].default_value = 1
    vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = .010
    vol.inputs['Color'].default_value = hexcol('#b4bccc'); w.node_tree.links.new(vol.outputs[0], N['World Output'].inputs['Volume'])
    info = AR.build_blender(kit=os.path.join(KIT, 'blender'))
    # brume basse sur l'escalier et au pied du trône (la case : fumée qui monte des marches)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -22, 1.6)); mist = bpy.context.object; mist.name = 'StairMist'
    mist.scale = (30, 26, 3.6)
    mm = bpy.data.materials.new('mist'); mm.use_nodes = True; nt = mm.node_tree; nt.nodes.clear()
    vp = nt.nodes.new('ShaderNodeVolumePrincipled'); vp.inputs['Color'].default_value = hexcol('#c8cedc')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    fall = nt.nodes.new('ShaderNodeMapRange'); fall.inputs[1].default_value = 0; fall.inputs[2].default_value = 1
    fall.inputs[3].default_value = .09; fall.inputs[4].default_value = 0; nt.links.new(sep.outputs['Z'], fall.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(fall.outputs[0], mul.inputs[0]); nt.links.new(nz.outputs['Fac'], mul.inputs[1])
    nt.links.new(mul.outputs[0], vp.inputs['Density'])
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vp.outputs[0], o.inputs['Volume']); mist.data.materials.append(mm)
    # persos : key doux + liseré froid de dos (silhouettes lisibles), lumière du jour par les fenêtres (pas de lavis violet)
    L('MageKey', 'AREA', (4.5, -4.5, 6.5), 380, '#e8ecff', look=(0, 0, 3.2), size=5)
    L('MageFill', 'AREA', (-5, 3, 4), 120, '#ffd9b0', look=(0, 0, 3), size=6)
    L('MageRim', 'SPOT', (-1.5, 7, 7.5), 2400, '#b8c8ff', look=(0, 0, 3.2), spot_size=math.radians(30), spot_blend=.5)
    kk = L('KnightKey', 'AREA', (-5.5, -2.5, 6.5), 0, '#fff0e8', look=(0, -7, 3), size=5)
    kr = L('KnightRim', 'SPOT', (1.5, -15, 8), 0, '#c0d0ff', look=(0, -7, 3), spot_size=math.radians(28), spot_blend=.5)
    pool = L('PoolGlow', 'POINT', (0, -7, .6), 0, '#7b5cff', shadow_soft_size=3)
    for o in info['lights']:
        if o.name.startswith('Braz'):
            o.data.keyframe_insert('energy', frame=1)
            n = fcurves(o.data)[0].modifiers.new('NOISE'); n.scale = 3; n.strength = o.data.energy * .35; n.phase = rnd.uniform(0, 100)
    return info, kk, kr, pool


# ------------------------------------------------------------------ personnages v10 (rig R6 skinné) pilotés comme Roblox
BONE = {'Torso': 'Torso_00', 'Head': 'Head_01', 'Left Arm': 'Left Arm_02', 'Right Arm': 'Right Arm_03',
        'Left Leg': 'Left Leg_04', 'Right Leg': 'Right Leg_05'}
REST = {'Torso': (0, 0, 1), 'Head': (0, 0, 2.5), 'Left Arm': (1.5, 0, 1), 'Right Arm': (-1.5, 0, 1),
        'Left Leg': (.5, 0, -1), 'Right Leg': (-.5, 0, -1)}       # centres des parties du rig v10 (pieds à z = -2)
JREST = {k: Vector(v) + Vector((0, 0, 2)) for k, v in REST.items()}   # mêmes centres, pieds au sol (convention du kit)


STUD = 3.2   # les .blend Ominia sont à l'échelle Sketchfab (1 stud = 0.3125) : on les remet en studs


def load_char(blend, tag):
    """Ajoute le perso (armature + enfants + chaîne de parents) sous un empty <tag>:Root qui le remet en studs.
    Au repos chargé, les parties sont alors aux centres REST (pieds à z = -2)."""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    arm = next(o for o in objs if o.type == 'ARMATURE')
    chain = []; c = arm
    while c is not None:
        chain.append(c); c = c.parent
    def under(o):
        while o is not None:
            if o is arm:
                return True
            o = o.parent
        return False
    keep = [o for o in objs if under(o) or o in chain]
    col = bpy.data.collections.new(tag); S.collection.children.link(col)
    for o in objs:
        if o in keep:
            col.objects.link(o); o.name = f'{tag}:{o.name}'
        else:
            bpy.data.objects.remove(o)
    root = link(bpy.data.objects.new(f'{tag}:Root', None)); root.scale = (STUD,) * 3
    chain[-1].parent = root
    arm.animation_data_clear()
    joints = {}
    for part, c in JREST.items():
        e = link(bpy.data.objects.new(f'{tag}:{part}_J', None)); e.location = c; e.rotation_mode = 'QUATERNION'
        joints[part] = e
    bpy.context.view_layer.update()
    meshes = [o for o in keep if o.type == 'MESH']
    dg = bpy.context.evaluated_depsgraph_get(); zs = []
    for o in meshes:
        if o.name.endswith(('Object_19', 'Object_18')):
            oe = o.evaluated_get(dg); me = oe.to_mesh(); zs += [(oe.matrix_world @ v.co).z for v in me.vertices]; oe.to_mesh_clear()
    print(tag, 'body z range (attendu -2 .. 3.1):', round(min(zs), 3), round(max(zs), 3))
    return arm, meshes, joints


def drive(arm, joints, spec_file, pos, yaw):
    """Échantillonne l'anim comme Roblox (easing + slerp) ; clé les os du rig et des empties-jointures (pour les VFX).
    Chaque partie reçoit la transformation rigide M = T_partie . T(-centre de repos), appliquée PAR-DESSUS la pose chargée :
    pose voulue (espace armature) = A^-1 . M . A . pose_chargée."""
    spec = json.load(open(os.path.join(ANIMS, spec_file)))
    tr = RA.Track(spec, RA.load_library())
    rootR = RA.euler(0, yaw, 0); rootp = np.array(pos, float) + [0, RA.HIP, 0]
    bpy.context.view_layer.update()
    A = arm.matrix_world.copy(); Ai = A.inverted(); bones = arm.data.bones; pbs = arm.pose.bones
    P0 = {pb.name: pb.matrix.copy() for pb in pbs}
    for pb in pbs:
        pb.rotation_mode = 'QUATERNION'
    prevq = {}
    for f in range(1, F1 + 1):
        w = RA.r6_world(tr.sample((f - 1) / FPS)[0], rootR, rootp)
        Pm = {}
        for part, (R, p) in w.items():
            if part not in BONE:
                continue
            T = Matrix.Translation(rb(p)) @ Matrix(P @ R @ P.T).to_4x4()
            joints[part].matrix_world = T
            joints[part].keyframe_insert('location', frame=f); joints[part].keyframe_insert('rotation_quaternion', frame=f)
            M = T @ Matrix.Translation(-Vector(REST[part]))
            Pm[BONE[part]] = Ai @ M @ A @ P0[BONE[part]]
            if part == 'Torso' and '_rootJoint' in P0:
                Pm['_rootJoint'] = Ai @ M @ A @ P0['_rootJoint']
        for b in bones:                                            # base = (pose parent . repos relatif)^-1 . pose voulue
            if b.name not in Pm:
                continue
            par = b.parent
            if par is not None and par.name in Pm:
                base = (Pm[par.name] @ par.matrix_local.inverted() @ b.matrix_local).inverted() @ Pm[b.name]
            else:
                base = b.matrix_local.inverted() @ Pm[b.name]
            loc, q, _ = base.decompose()
            if b.name in prevq and prevq[b.name].dot(q) < 0:
                q = -q
            prevq[b.name] = q
            pb = pbs[b.name]; pb.location = loc; pb.rotation_quaternion = q
            pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)
    return {m['name']: m['t'] for m in spec.get('markers', [])}


# ------------------------------------------------------------------ sprites texturés (couleur objet : R = âge flipbook, G = rotation, A = opacité)
_quad = None
def quad():
    global _quad
    if _quad is None:
        bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; _quad = o.data; bpy.data.objects.remove(o); _quad.materials.append(None)
    return _quad


_mats = {}
def smat(tex, mode='add', tint='#ffffff', strength=3.0, flip=False):
    """mode 'add' = énergie (émission additive) ; 'alpha' = matière (encre, fumée) : couleur opaque, pas de lueur."""
    key = (tex, mode, tint, strength, flip)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f'fx_{tex}_{mode}'); m.use_nodes = True
    m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    nt = m.node_tree; N, Lk = nt.nodes, nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    sc = N.new('ShaderNodeSeparateColor'); Lk.new(oi.outputs['Color'], sc.inputs[0])
    ang = N.new('ShaderNodeMath'); ang.operation = 'MULTIPLY'; ang.inputs[1].default_value = 2 * math.pi; Lk.new(sc.outputs['Green'], ang.inputs[0])
    vr = N.new('ShaderNodeVectorRotate'); vr.rotation_type = 'Z_AXIS'; vr.inputs['Center'].default_value = (.5, .5, 0)
    Lk.new(tc.outputs['UV'], vr.inputs['Vector']); Lk.new(ang.outputs[0], vr.inputs['Angle'])
    uv = vr.outputs[0]
    img = N.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(os.path.join(VFX, tex + '.png'), check_existing=True)
    img.extension = 'CLIP'
    if flip:  # flipbook 4x4 : case = floor(âge * 16), lue de haut en bas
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
    em = N.new('ShaderNodeEmission'); Lk.new(tint_n.outputs[2], em.inputs['Color']); trn = N.new('ShaderNodeBsdfTransparent')
    if mode == 'add':
        st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength; Lk.new(a.outputs[0], st.inputs[0])
        Lk.new(st.outputs[0], em.inputs['Strength']); sh = N.new('ShaderNodeAddShader')
        Lk.new(trn.outputs[0], sh.inputs[0]); Lk.new(em.outputs[0], sh.inputs[1])
    else:
        em.inputs['Strength'].default_value = strength; sh = N.new('ShaderNodeMixShader')
        Lk.new(a.outputs[0], sh.inputs[0]); Lk.new(trn.outputs[0], sh.inputs[1]); Lk.new(em.outputs[0], sh.inputs[2])
    Lk.new(sh.outputs[0], out.inputs['Surface'])
    _mats[key] = m; return m


CAM = None
NFX = [0]
def sprite(mat, loc, face=True, parent=None, rot=(0, 0, 0)):
    NFX[0] += 1
    o = link(bpy.data.objects.new('fx', quad()))
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    o.visible_shadow = False
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        o.parent = parent; o.location = loc
    if face:
        c = o.constraints.new('TRACK_TO'); c.target = CAM; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
    return o


def keys(o, ks, interp=None):
    """ks: [(frame, size, opacité, âge, tours, loc|None)] ; masqué hors de sa vie."""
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


def link_to_scene(o):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    S.collection.objects.link(o); return o


def ink_mesh_mats(o, rim='#6a4cff', rim_w=.05, body='#06040a'):
    m = bpy.data.materials.new('ink_body'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexcol(body); b.inputs['Roughness'].default_value = .35
    e = bpy.data.materials.new('ink_rim'); e.use_nodes = True; nt = e.node_tree; nt.nodes.clear(); e.use_backface_culling = True
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexcol(rim); em.inputs['Strength'].default_value = 2.2
    oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], oo.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m); o.data.materials.append(e)
    sm = o.modifiers.new('hull', 'SOLIDIFY'); sm.thickness = rim_w; sm.offset = 1; sm.use_flip_normals = True
    sm.material_offset = 1; sm.use_rim = False
    for p in o.data.polygons:
        p.use_smooth = True
    o.visible_shadow = False
    return o


def brazier_fires(fires):
    fire = smat('fire_flipbook_fire', 'add', strength=2.6, flip=True)
    for name, p in fires:
        for f in range(-14, F1, 3):
            Lf = rnd.randint(13, 17); s = rnd.uniform(1.5, 2.1); x = rnd.uniform(-.25, .25)
            o = sprite(fire, p + Vector((x, rnd.uniform(-.25, .25), .45)))          # flammes étroites et hautes
            keys(o, [(max(1, f), (s * .55, s * .9), 1, max(0, (1 - f) / Lf) if f < 1 else 0, rnd.uniform(-.02, .02), None),
                     (f + Lf, (s * .5, s * 1.2), .85, .99, rnd.uniform(-.04, .04), p + Vector((x * 1.4, 0, .9)))])


def ring(p):
    return Vector((math.cos(p), math.sin(p), 0))


# ------------------------------------------------------------------ l'effet ARISE (un seul effet dense, calé sur les marqueurs)
def vfx(hand, kJ, mk, eyes):
    import vfx_meshes as VM
    fG, fA, fL, fK, fE = fr(mk['Gather']), fr(mk['Arise']), fr(mk['Land']), fr(mk['Kneel']), fr(mk['EyesGlow'])
    ink = smat('ink_pool_dark', 'alpha', strength=1)
    wisp = smat('shadow_wisp_dark', 'alpha', strength=1); wispP = smat('shadow_wisp_purple', 'alpha', strength=1.3)
    flameD = smat('shadow_flame_flipbook_dark', 'alpha', tint='#4a4060', strength=1, flip=True)   # liserés internes atténués (pas d'éclairs)
    flameP = smat('shadow_flame_flipbook_purple', 'alpha', strength=1.2, flip=True)
    speckP = smat('speck', 'add', tint='#b49cff', strength=30)
    speckW = smat('speck', 'add', tint='#e8e0ff', strength=45)
    # ---------- GATHER (2.5-4.2 s) : la cause avant l'effet
    o = sprite(ink, KP + Vector((0, 0, .07)), face=False)                                        # 1 flaque
    keys(o, [(fG, .5, 1, 0, 0, None), (fG + 10, 4.5, 1, 0, .02, None), (fA - 4, 8.5, 1, 0, .06, None), (fA + 2, 15, 1, 0, .08, None),
             (fA + 30, 13, 1, 0, .1, None), (F1, 9, 1, 0, .14, None)], interp='BEZIER')
    o2 = sprite(ink, KP + Vector((.4, .6, .075)), face=False)                                    # 2 bord irrégulier
    keys(o2, [(fG + 6, .5, .9, 0, .3, None), (fA - 2, 7, .9, 0, .27, None), (fA + 3, 12, .9, 0, .25, None), (F1, 8, .8, 0, .2, None)])
    for k in range(7):                                                                           # 3 traînée lanceur -> flaque
        t = (k + 1) / 8; p = Vector((0, 0, 0)).lerp(KP, t) + Vector((rnd.uniform(-.4, .4), 0, .065 + .001 * k))
        o = sprite(ink, p, face=False)
        keys(o, [(fG + 3 + k * 2, .2, 1, 0, rnd.random(), None), (fG + 9 + k * 2, rnd.uniform(1.4, 2.4), 1, 0, rnd.random(), None),
                 (fA + 40, rnd.uniform(1.6, 2.4), 1, 0, rnd.random(), None), (fA + 70, .3, 0, 0, rnd.random(), None)])
    for f in range(fG, fA - 2, 2):                                                               # 4 volutes qui rampent
        a = rnd.uniform(0, 2 * math.pi); p0 = KP + Vector((math.cos(a) * 3, math.sin(a) * 2, .4))
        p1 = Vector((rnd.uniform(-1, 1), rnd.uniform(-.5, .5), rnd.uniform(1.2, 2.6)))
        o = sprite(wisp, p0); Lf = rnd.randint(18, 26); s = rnd.uniform(1.0, 1.8)
        keys(o, [(f, (s * .5, s), 0, 0, rnd.uniform(-.1, .1), p0), (f + 4, (s * .6, s * 1.4), 1, 0, 0, None),
                 (f + Lf, (s * .3, s * 2), 0, 0, rnd.uniform(-.1, .1), p1)])
    for f in range(fG + 8, fA, 2):                                                               # 5 volutes qui montent de la flaque
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.5, 3.5); p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, .2))
        o = sprite(wisp, p0); Lf = rnd.randint(16, 24); s = rnd.uniform(.9, 1.6)
        keys(o, [(f, (s * .5, s), 0, 0, 0, p0), (f + 3, (s * .6, s * 1.6), 1, 0, 0, None),
                 (f + Lf, (s * .4, s * 2.4), 0, 0, rnd.uniform(-.05, .05), p0 + Vector((0, 0, rnd.uniform(2.5, 5))))])
    for f in range(fG + 4, fA - 1):                                                              # 6 points de lumière aspirés vers la flaque
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(5, 9); p0 = KP + ring(a) * r + Vector((0, 0, rnd.uniform(.3, 4)))
        Lf = rnd.randint(10, 16); s = rnd.uniform(.12, .22)
        o = sprite(speckP, p0)
        keys(o, [(f, s, 0, 0, rnd.random(), p0), (f + 3, s, 1, 0, rnd.random(), None),
                 (f + Lf, s * .5, 0, 0, rnd.random(), KP + ring(a + .9) * rnd.uniform(.3, 1.2) + Vector((0, 0, .3)))], interp='SINE')
    sr = smat('smoke_ring.flipbook', 'alpha', tint='#14101c', strength=1, flip=True)                       # 7 anneau de fumée qui se referme (inverse)
    for k in range(3):
        f0 = fG + 6 + k * 10; o = sprite(sr, KP + Vector((0, 0, .25 + .05 * k)), face=False)
        keys(o, [(f0, 16, 0, .99, k * .2, None), (f0 + 4, 13, .8, .7, k * .2 + .03, None), (f0 + 20, 4, 0, .1, k * .2 + .08, None)])
    for f in range(fG + 4, fA + 30, 3):                                                          # 8 flammes noires à la main
        o = sprite(flameD, Vector((rnd.uniform(-.15, .15), rnd.uniform(-.15, .15), .1)), parent=hand)
        Lf = rnd.randint(12, 16); s = rnd.uniform(.9, 1.4)
        keys(o, [(f, s * .6, 1, 0, rnd.uniform(-.05, .05), None), (f + Lf, s, .9, .99, rnd.uniform(-.1, .1), None)])
    for f in range(fA - 9, fA, 2):                                                               # 9 charge : éclats violets à la main
        o = sprite(speckW, Vector((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(-.2, .3))), parent=hand)
        keys(o, [(f, .1, 1, 0, rnd.random(), None), (f + 5, .35, 0, 0, rnd.random(), None)])

    # ---------- ARISE (4.22 s) : 20+ couches, toutes différentes, dans UN effet
    df = smat('dark_flare', 'alpha', tint='#000000', strength=0)                                 # 10 méga-flash SOMBRE (0.08 s)
    o = sprite(df, KP + Vector((0, 0, 2.5)))
    keys(o, [(fA, 26, 1, 0, 0, None), (fA + 1, 30, .9, 0, .01, None), (fA + 2, 9, 0, 0, .02, None)])
    o = sprite(df, KP + Vector((0, 0, 2.4)))                                                     # 11 flash qui se contracte (99 -> 0)
    keys(o, [(fA + 1, 16, 1, 0, .1, None), (fA + 4, 0.2, 1, 0, .12, None)])
    glow = smat('glow', 'add', tint='#7a5aff', strength=1.2)                                     # 12 halo froid faible (le noir reste roi)
    o = sprite(glow, KP + Vector((0, 0, 2.5))); keys(o, [(fA - 6, 2, 0, 0, 0, None), (fA, 12, .35, 0, 0, None), (fA + 26, 10, 0, 0, 0, None)])
    cr = smat('shadow_cracks_purple', 'add', strength=1.3)                                       # 13 fissures lumineuses
    o = sprite(cr, KP + Vector((0, 0, .09)), face=False)
    keys(o, [(fA - 2, 6, 0, 0, 0, None), (fA, 16, 1, 0, .03, None), (fA + 3, 19, 1, 0, .04, None), (fA + 30, 19, .3, 0, .05, None),
             (fK + 20, 19, .06, 0, .06, None), (F1, 19, 0, 0, .07, None)])
    ib = smat('ink_burst.flipbook', 'alpha', tint='#07050c', strength=1, flip=True)                       # 14 gerbe d'encre au sol (flipbook)
    o = sprite(ib, KP + Vector((0, 0, .12)), face=False)
    keys(o, [(fA, 9, 1, 0, 0, None), (fA + 16, 17, 1, .99, .03, None)])
    o = sprite(ib, KP + Vector((0, 0, 2)))                                                       # 15 gerbe d'encre de face
    keys(o, [(fA, 5, 1, 0, .4, None), (fA + 12, 11, .95, .99, .42, None)])
    for k, (tex, d0, d1, Lf, spin, slow) in enumerate((('arc_ring_a', 3, 24, 10, .25, False),   # 16-18 anneaux d'arcs, 3 textures
                                                       ('arc_ring_b', 2, 30, 14, -.4, False),
                                                       ('arc_ring_c', 4, 18, 26, .15, True))):   #   le dernier au ralenti
        m = smat(tex, 'add', tint='#8f74ff' if k != 1 else '#c8bcff', strength=2.2 if k != 1 else 3.5)
        o = sprite(m, KP + Vector((0, 0, .35 + .4 * k)), face=False)
        mid = d0 + (d1 - d0) * (.55 if slow else .8)
        keys(o, [(fA + k, d0, 1, 0, rnd.random(), None), (fA + k + max(2, Lf // 4), mid, .9, 0, spin * .5, None),
                 (fA + k + Lf, d1, 0, 0, spin, None)])
    wr = smat('wind_ring', 'alpha', tint='#000000', strength=0)                                  # 19-20 anneaux de vent NOIRS
    for k, (d0, d1, Lf) in enumerate(((5, 30, 12), (3, 20, 16))):
        o = sprite(wr, KP + Vector((0, 0, .3 + .25 * k)), face=False)
        keys(o, [(fA + k * 2, d0, .95, 0, 0, None), (fA + k * 2 + Lf, d1, 0, 0, .3, None)])
    srA = smat('smoke_ring.flipbook', 'alpha', tint='#0d0a14', strength=1, flip=True)                     # 21 anneau de fumée au ralenti
    o = sprite(srA, KP + Vector((0, 0, .5)), face=False)
    keys(o, [(fA + 2, 6, .95, 0, 0, None), (fA + 40, 26, 0, .99, .06, None)])
    nd = smat('needle', 'add', tint='#a890ff', strength=6); ndD = smat('needle', 'alpha', tint='#050308', strength=1)
    for i in range(18):                                                                          # 22-23 aiguilles : violentes puis figées
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.4, 3.2); p0 = KP + ring(a) * r + Vector((0, 0, .2))
        h = rnd.uniform(3, 8); w_ = rnd.uniform(.25, .5); f0 = fA + rnd.randint(0, 3)
        o = sprite(nd if i % 3 == 0 else ndD, p0)
        keys(o, [(f0, (w_, .5), 1, 0, 0, p0), (f0 + 2, (w_, h), 1, 0, 0, p0 + Vector((0, 0, h * .5))),
                 (f0 + 7, (w_ * .9, h * 1.05), .9, 0, 0, p0 + Vector((0, 0, h * .55))), (f0 + 12, (w_ * .3, h * 1.1), 0, 0, 0, p0 + Vector((0, 0, h * .6)))])
    for i in range(60):                                                                          # 24 étincelles chaudes + gravité
        a = rnd.uniform(0, 2 * math.pi); v = ring(a) * rnd.uniform(.25, .6) + Vector((0, 0, rnd.uniform(.3, .75)))
        p = KP + Vector((0, 0, rnd.uniform(.5, 2.5))); f0 = fA + rnd.randint(0, 5); Lf = rnd.randint(14, 30); s = rnd.uniform(.08, .2)
        ks = []
        for k in range(0, Lf + 1, 3):
            q = p + v * k + Vector((0, 0, -.5 * .02 * k * k)); q.z = max(q.z, .12)
            ks.append((f0 + k, s * (1 - .5 * k / Lf), 1 - (k / Lf) ** 2, 0, rnd.random(), q))
        keys(o := sprite(speckP if i % 2 else speckW, p), ks)
    for seed, n, sc, rot, delay in ((5, 7, 1.15, 0, 0), (11, 6, .8, 40, 2)):                     # 25-26 tentacules d'encre à liseré
        o = VM.ALL['tendrils'](n=n, seed=seed); link_to_scene(o); ink_mesh_mats(o, rim_w=.05 / sc)
        o.location = KP; o.rotation_euler.z = math.radians(rot); f0 = fA + delay
        for f, sz, rz in ((f0 - 1, .01, 0), (f0, .25, 0), (f0 + 5, 1.18, .05), (f0 + 9, 1.0, .08), (fL + 4, .96, .16),
                          (fL + 12, .2, .2), (fL + 13, .01, .2)):
            o.scale = (sc * (.6 + .4 * min(sz, 1)), sc * (.6 + .4 * min(sz, 1)), sc * sz); o.keyframe_insert('scale', frame=f)
            o.rotation_euler.z = math.radians(rot) + rz; o.keyframe_insert('rotation_euler', frame=f)
    pil = VM.ALL['ink_pillar'](); link_to_scene(pil); ink_mesh_mats(pil, rim='#5a40e0', rim_w=.04)  # 27 colonne d'encre
    pil.location = KP
    for f, sxy, sz in ((fA - 1, .01, .01), (fA, 1.6, .8), (fA + 3, 1.9, 2.4), (fA + 8, 1.4, 2.8), (fA + 14, .6, 3.0), (fA + 16, .01, 3.0)):
        pil.scale = (sxy, sxy, sz); pil.keyframe_insert('scale', frame=f)
    for f in range(fA, fA + 26):                                                                 # 28 gerbe de flammes noires
        for _ in range(3 if f < fA + 8 else 1):
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.3, 2.8); p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(.6, 3)))
            Lf = rnd.randint(12, 18); s = rnd.uniform(3, 5.5)
            o = sprite(flameD, p0)
            keys(o, [(f, s * .6, 1, 0, rnd.uniform(-.03, .03), p0), (f + Lf, s, .85, .99, rnd.uniform(-.06, .06), p0 + Vector((0, 0, rnd.uniform(1, 3))))])
    for i in range(14):                                                                          # 29 volutes d'encre qui montent haut
        f = fA + rnd.randint(0, 20); a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.5, 4.5)
        p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(1.5, 4))); Lf = rnd.randint(26, 40); s = rnd.uniform(1.2, 2.6)
        o = sprite(wisp, p0)
        keys(o, [(f, (s * .4, s * 1.2), .75, 0, rnd.uniform(-.05, .05), p0), (f + Lf, (s * .3, s * 2.6), 0, 0, rnd.uniform(-.08, .08),
                                                                              p0 + Vector((0, 0, rnd.uniform(5, 9))))])
    from rbx_character import rbox                                                               # 30 éclats de dalles (gravité)
    rock = bpy.data.materials.new('Tile'); rock.use_nodes = True
    rock.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = hexcol('#3a282c')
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

    # ---------- EMERGE / LAND / KNEEL : l'ombre colle au chevalier, poussière qui vieillit
    for f in range(fA + 2, fK + 10, 3):
        o = sprite(flameD, Vector((rnd.uniform(-1.1, 1.1), rnd.uniform(-.5, .6), rnd.uniform(-1, 1.6))), parent=kJ['Torso'])
        Lf = rnd.randint(12, 18); s = rnd.uniform(1.6, 2.8) * (1.0 if f < fL + 12 else .6)
        keys(o, [(f, s * .6, .95, 0, rnd.uniform(-.03, .03), None), (f + Lf, s, .8, .99, rnd.uniform(-.06, .06), None)])
    dust = smat('smoke_flipbook', 'alpha', tint='#4a4450', strength=1, flip=True)
    for fx0, n, rr in ((fL, 14, 2.2), (fK, 10, 1.8)):
        for i in range(n):
            a = i / n * 2 * math.pi; p0 = KP + Vector((math.cos(a) * rr * .5, math.sin(a) * rr * .5, .5))
            p1 = KP + Vector((math.cos(a) * rr * 2, math.sin(a) * rr * 2, 1.1)); Lf = rnd.randint(20, 30); s = rnd.uniform(1.6, 2.6)
            o = sprite(dust, p0); keys(o, [(fx0 + 1, s, .7, 0, rnd.random(), p0), (fx0 + Lf, s * 2.2, 0, .99, rnd.random(), p1)])
    for f in range(fK, F1 - 10, 4):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1, 4); p0 = KP + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(.1, .6)))
        o = sprite(wisp, p0); Lf = rnd.randint(30, 44); s = rnd.uniform(.8, 1.4)
        keys(o, [(f, (s * .4, s), 0, 0, 0, p0), (f + 6, (s * .5, s * 1.3), .8, 0, 0, None),
                 (f + Lf, (s * .3, s * 1.8), 0, 0, rnd.uniform(-.05, .05), p0 + Vector((0, 0, rnd.uniform(1.5, 3))))])
    for f in range(fK, F1, 2):                                                                   # braises froides qui montent (aura)
        a = rnd.uniform(0, 2 * math.pi); p0 = KP + ring(a) * rnd.uniform(.5, 2) + Vector((0, 0, rnd.uniform(.2, 2)))
        o = sprite(speckP, p0); Lf = rnd.randint(20, 34)
        keys(o, [(f, .1, 0, 0, rnd.random(), p0), (f + 4, .12, .9, 0, rnd.random(), None), (f + Lf, .05, 0, 0, rnd.random(), p0 + Vector((rnd.uniform(-.5, .5), 0, rnd.uniform(2, 4))))])

    # ---------- EYES : les yeux blancs s'allument + éclat (la case : yeux blancs dans le heaume)
    eye = smat('eye_glow_purple', 'add', tint='#eef2ff', strength=2.8); spr = smat('sparkle', 'add', tint='#f4f0ff', strength=4)
    for p in eyes:
        o = sprite(eye, p, parent=kJ['Head'])
        keys(o, [(fE - 1, .05, 0, 0, 0, None), (fE + 1, .5, 1, 0, 0, None), (fE + 12, .34, .85, 0, 0, None), (F1, .32, .75, 0, 0, None)])
        o = sprite(spr, p, parent=kJ['Head'])
        keys(o, [(fE, .15, 1, 0, 0, None), (fE + 3, .9, 1, 0, .02, None), (fE + 14, .35, .6, 0, .05, None), (fE + 24, 0, 0, 0, .08, None)])
    return fG, fA, fL, fK, fE


# ------------------------------------------------------------------ caméra : 3/4 face, contre-plongée sur les gestes clés (cinematics.md)
SHOTS = [(1, 38, (5.2, -4.4, 1.5), (4.2, -5.2, 1.7), (0, 6.0, 3.6), (0, 1.4, 3.3), 20),
         (39, 60, (4.4, -6.4, 2.3), (4.0, -6.0, 2.3), (0, 0, 3.4), (0, 0, 3.4), 28),
         (61, 94, (-6.2, -5.0, 1.0), (-5.8, -4.6, 1.0), (0, -2.4, 2.4), (0, -2.8, 2.5), 24),
         (95, 101, (3.9, -5.6, 3.1), (3.8, -5.4, 3.1), (0, -.3, 3.4), (0, -.3, 3.5), 28),
         (102, 120, (6.6, -10.4, 1.3), (6.3, -10.0, 1.4), (0, -3.4, 3.0), (0, -3.6, 3.4), 20),
         (121, 158, (-2.6, -1.2, 1.2), (-2.3, -2.0, 1.3), (0, -7.5, 3.6), (0, -7.5, 3.0), 26),
         (159, 182, (1.6, -1.2, 2.3), (1.5, -1.4, 2.3), (0, -6.2, 2.9), (0, -6.2, 2.95), 40),
         (183, 240, (-6.6, -.8, 3.3), (-5.9, -1.7, 3.0), (0, -5.0, 2.6), (0, -5.2, 2.6), 22)]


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
        for fc in fcurves(cam):
            n = fc.modifiers.new('NOISE'); n.scale = 1.2; n.strength = amp; n.phase = fc.array_index * 17 + f0
            n.use_restricted_range = True; n.frame_start = f0; n.frame_end = f1; n.blend_out = (f1 - f0) * .6


# ------------------------------------------------------------------ assemblage
info, kKey, kRim, pool = build_set(); camera()
brazier_fires(info['fires'])
mArm, mMesh, mageJ = load_char(os.path.join(V10, 'mage', 'r6_mage.blend'), 'ShadowMage')
kArm, kMesh, kJ = load_char(os.path.join(V10, 'knight', 'r6_knight.blend'), 'CrimsonKnight')
EYES0 = []
_he = bpy.data.objects.get('CrimsonKnight:Helm_Eyes')
if _he is not None:
    _oe = _he.evaluated_get(bpy.context.evaluated_depsgraph_get()); _me = _oe.to_mesh()
    for _p in _me.polygons:
        _c = _oe.matrix_world @ _p.center; EYES0.append(Vector((_c.x, _c.y - .05, _c.z - REST['Head'][2])))
    _oe.to_mesh_clear()
mk = drive(mArm, mageJ, 'Caster.json', (0, 0, 0), 0)
mk.update(drive(kArm, kJ, 'Knight.json', (0, 0, -7), 180))

# yeux du heaume : centres des faces de Helm_Eyes au repos (rig v10), exprimés dans la jointure Head (repère du kit)
eyes = []
he = bpy.data.objects.get('CrimsonKnight:Helm_Eyes')
if he is not None:
    eyes = EYES0
    eyem = bpy.data.materials.new('eyes_glow'); eyem.use_nodes = True; nt = eyem.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexcol('#eef2ff')
    oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], oo.inputs[0])
    he.data.materials.clear(); he.data.materials.append(eyem); EYE_EM = em.inputs['Strength']
else:
    eyes = [Vector((.3, -.62, .1)), Vector((-.3, -.62, .1))]; EYE_EM = None
print('EYES', [tuple(round(x, 2) for x in e) for e in eyes])

hand = link(bpy.data.objects.new('Hand', None)); hand.parent = mageJ['Right Arm']; hand.location = (0, -.2, -1.2)
bpy.context.view_layer.update()
fG, fA, fL, fK, fE = vfx(hand, kJ, mk, eyes)
for o in kMesh:                                   # l'invoqué est sous le sol jusqu'à l'émergence
    for f, hd in ((1, True), (fA - 1, True), (fA, False)):
        o.hide_render = hd; o.keyframe_insert('hide_render', frame=f)
for lt, ks in ((kKey, ((1, 0), (fA - 2, 0), (fA + 2, 520), (F1, 520))), (kRim, ((1, 0), (fA - 2, 0), (fA + 2, 2800), (F1, 2400))),
               (pool, ((1, 0), (fG, 0), (fG + 20, 220), (fA - 1, 380), (fA, 3200), (fA + 8, 600), (fA + 40, 180), (F1, 120)))):
    for f, v in ks:
        lt.data.energy = v; lt.data.keyframe_insert('energy', frame=f)
if EYE_EM is not None:
    for f, v in ((1, 0), (fA - 10, 0), (fA, 2), (fE - 1, 1.2), (fE + 2, 14), (fE + 14, 6), (F1, 6)):
        EYE_EM.default_value = v; EYE_EM.keyframe_insert('default_value', frame=f)
json.dump({'Gather': fG, 'Arise': fA, 'Land': fL, 'Kneel': fK, 'EyesGlow': fE, 'frames': F1, 'fps': FPS, 'fx_sprites': NFX[0]},
          open(os.path.join(OUT, 'markers.json'), 'w'))
print('MARKERS', fG, fA, fL, fK, fE, 'sprites', NFX[0])

e = S.eevee
w, h = map(int, opt.get('--res', '1280x720').split('x')); S.render.resolution_x, S.render.resolution_y = w, h
e.taa_render_samples = int(opt.get('--samples', 24))
for k, v in (('use_shadows', True), ('use_volumetric_shadows', True), ('volumetric_end', 80), ('volumetric_tile_size', '8'),
             ('use_raytracing', True), ('fast_gi_method', 'GLOBAL_ILLUMINATION')):
    try:
        setattr(e, k, v)
    except Exception as ex:
        print('[eevee]', k, ex)
S.render.use_motion_blur = True; S.render.motion_blur_shutter = .45
S.view_settings.view_transform = 'AgX'
try:
    S.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(OUT, 'f_')
if '--blend' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'arise_v10.blend'))
if '--stills' in opt:
    for f in map(int, opt['--stills'].split(',')):
        S.frame_set(f); S.render.filepath = os.path.join(OUT, f'still_{f:03d}.png'); bpy.ops.render.render(write_still=True)
elif '--no-render' not in argv:
    if '--range' in opt:
        a, b = map(int, opt['--range'].split('-')); S.frame_start, S.frame_end = a, b
    bpy.ops.render.render(animation=True)
