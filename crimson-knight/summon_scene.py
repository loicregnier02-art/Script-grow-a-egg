"""Cinématique "Éveil de l'ombre" : le Mage d'ombre relève le Chevalier Écarlate (personnages originaux).
blender -b --factory-startup -P summon_scene.py -- OUT_DIR [--frames a-b] [--res 1280x720] [--blend]
Rend des PNG ; make_video.sh assemble (impact frames + son)."""
import sys, os, math, random
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import knight
from knight import hexcol, _parent

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'frames'); os.makedirs(OUT, exist_ok=True)
opt = {argv[i]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith('--')}
F0, F1 = 1, 264
rnd = random.Random(11)
VIOLET, LILAC, BLACK = '#8b3dff', '#c9a8ff', '#06020c'

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
S = bpy.context.scene; S.render.fps = 24; S.frame_start, S.frame_end = F0, F1


def key(obj, path, f, val=None, interp=None):
    """Keyframe obj.path (déjà assigné par l'appelant) à la frame f ; interp optionnelle pour cette frame."""
    obj.keyframe_insert(path, frame=f)
    if interp:
        for fc in obj.id_data.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if kp.co[0] == f:
                    kp.interpolation = interp


def pose(j, f, rot=None, loc=None, interp='BEZIER'):
    if rot is not None:
        j.rotation_euler = [math.radians(a) for a in rot]; key(j, 'rotation_euler', f, j.rotation_euler, interp)
    if loc is not None:
        j.location = loc; key(j, 'location', f, j.location, interp)


def cam_side(a, w=.9):
    """Angle a (autour du chevalier) dans l'axe de la caméra du plan B ? -> on y évite la fumée/les grands pics."""
    return abs(math.atan2(math.sin(a + 1.0), math.cos(a + 1.0))) < w


def link(o):
    S.collection.objects.link(o); return o


# ------------------------------------------------------------------ matériaux VFX (pilotés par Object Color)
def fx_mat(name, strength=6.0, rim=None, zfade=False, rim_pow=.35):
    """Emission * (couleur objet), opacité = alpha objet (fondu par keyframe de obj.color)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.blend_method = 'BLEND'; m.shadow_method = 'NONE'; m.use_backface_culling = False
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); oi = N.new('ShaderNodeObjectInfo')
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    col = oi.outputs['Color']; alpha = oi.outputs['Alpha']
    if rim:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = rim_pow
        cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.inputs[7].default_value = hexcol(rim)
        L.new(lw.outputs['Facing'], cm.inputs['Factor']); L.new(col, cm.inputs[6]); col = cm.outputs[2]
    if zfade:
        g = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Generated'], sep.inputs[0])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(sep.outputs['Z'], inv.inputs[1])
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(alpha, mul.inputs[0]); L.new(inv.outputs[0], mul.inputs[1])
        alpha = mul.outputs[0]
    L.new(col, em.inputs['Color']); L.new(alpha, mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs['Surface'])
    return m


def obj_color(o, f, rgb, a, interp=None):
    o.color = (*hexcol(rgb)[:3], a); key(o, 'color', f, o.color, interp)


def mesh_obj(name, me, m, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, me)); o.location = loc
    if m and not me.materials:
        me.materials.append(m)
    return o


def ico_mesh(name, sub=2, r=1.0, lumpy=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r)
    o = bpy.context.object; me = o.data; me.name = name; bpy.data.objects.remove(o)
    if lumpy:   # bouffée nuageuse plutôt que bulle lisse
        from mathutils import noise
        for v in me.vertices:
            v.co *= 1 + lumpy * noise.noise(v.co * 1.8)
    for p in me.polygons:
        p.use_smooth = True
    return me


# ------------------------------------------------------------------ décor
def build_world():
    w = bpy.data.worlds.new('night'); S.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N['Background'].inputs[0].default_value = hexcol('#0a0a16'); N['Background'].inputs[1].default_value = 1.0
    vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = .008
    vol.inputs['Color'].default_value = hexcol('#8f8ab0')
    L.new(vol.outputs[0], N['World Output'].inputs['Volume'])

    # sol : pierre sombre + fissures violettes qui s'étendent depuis le centre (rayon animé)
    bpy.ops.mesh.primitive_plane_add(size=140); g = bpy.context.object; g.name = 'Ground'
    m = bpy.data.materials.new('Ground'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .8
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .35; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = hexcol('#0d0c12'); ramp.color_ramp.elements[1].color = hexcol('#2a2632')
    L.new(nz.outputs['Fac'], ramp.inputs[0]); L.new(ramp.outputs[0], b.inputs['Base Color'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .55
    L.new(tc.outputs['Object'], vo.inputs['Vector'])
    crack = N.new('ShaderNodeMapRange'); crack.inputs[1].default_value = 0; crack.inputs[2].default_value = .045
    crack.inputs[3].default_value = 1; crack.inputs[4].default_value = 0
    L.new(vo.outputs['Distance'], crack.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    R = N.new('ShaderNodeValue'); R.name = 'crackR'; R.outputs[0].default_value = 0
    sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L.new(R.outputs[0], sub.inputs[0]); L.new(ln.outputs['Value'], sub.inputs[1])
    rad = N.new('ShaderNodeMapRange'); rad.inputs[1].default_value = 0; rad.inputs[2].default_value = 2.5
    L.new(sub.outputs[0], rad.inputs[0])
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(crack.outputs[0], mm.inputs[0]); L.new(rad.outputs[0], mm.inputs[1])
    st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.name = 'crackI'; st.inputs[1].default_value = 8
    L.new(mm.outputs[0], st.inputs[0])
    b.inputs['Emission Color'].default_value = hexcol(VIOLET); L.new(st.outputs[0], b.inputs['Emission Strength'])
    g.data.materials.append(m)
    for f, r in ((F0, 0), (40, 0), (95, 7), (160, 13), (F1, 15)):
        R.outputs[0].default_value = r; R.outputs[0].keyframe_insert('default_value', frame=f)
    for f, s in ((F0, 8), (150, 8), (158, 30), (172, 10), (F1, 6)):
        st.inputs[1].default_value = s; st.inputs[1].keyframe_insert('default_value', frame=f)

    # ruines : piliers brisés en cercle (lecture du lieu, silhouettes dans le brouillard)
    stone = knight.mat('Stone', '#2b2833', rough=.9)
    for i in range(14):
        a = i / 14 * 2 * math.pi + rnd.uniform(-.1, .1); d = rnd.uniform(17, 26)
        h = rnd.uniform(3, 11)
        knight.box(f'Pillar{i}', (math.cos(a) * d, math.sin(a) * d, h / 2), (1.6, 1.6, h), stone,
                   rot=(rnd.uniform(-6, 6), rnd.uniform(-6, 6), rnd.uniform(0, 90)), bevel=.15)
    for i in range(10):
        a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(9, 20)
        knight.box(f'Rubble{i}', (math.cos(a) * d, math.sin(a) * d, .3), (rnd.uniform(.6, 1.6), rnd.uniform(.6, 1.4), .7),
                   stone, rot=(rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 90)), bevel=.1)


def build_lights():
    def L(name, kind, loc, energy, col, **kw):
        o = link(bpy.data.objects.new(name, bpy.data.lights.new(name, kind))); o.location = loc
        o.data.energy = energy; o.data.color = hexcol(col)[:3]
        for k, v in kw.items():
            setattr(o.data, k, v)
        return o
    moon = L('Moon', 'SUN', (0, 0, 20), 2.0, '#8fa6ff'); moon.rotation_euler = (math.radians(55), 0, math.radians(150))
    rim = L('RimRed', 'SPOT', (0, 9, 9), 3500, '#ff3045', spot_size=math.radians(45))
    rim.rotation_euler = (Vector((0, 0, 3)) - rim.location).to_track_quat('-Z', 'Y').to_euler()
    fill = L('Fill', 'AREA', (-8, -10, 8), 600, '#6b7bff', size=8)
    fill.rotation_euler = (Vector((0, 0, 2)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    key_ = L('KnightKey', 'AREA', (-5, -6, 7), 1800, '#ff5060', size=4)   # garde le rouge de l'armure lisible
    key_.rotation_euler = (Vector((0, 0, 3)) - key_.location).to_track_quat('-Z', 'Y').to_euler()
    pool = L('PoolGlow', 'POINT', (0, 0, 1.2), 0, VIOLET, shadow_soft_size=2)
    for f, e in ((F0, 0), (40, 0), (90, 2500), (150, 4000), (158, 25000), (170, 6000), (210, 2500), (F1, 2000)):
        pool.data.energy = e; pool.data.keyframe_insert('energy', frame=f)
    return pool


# ------------------------------------------------------------------ cercle de runes (procédural)
def rune_circle():
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1, fill_type='NGON', location=(0, 0, .03))
    o = bpy.context.object; o.name = 'RuneCircle'
    m = bpy.data.materials.new('Runes'); m.use_nodes = True; m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    r = ln.outputs['Value']
    ang = N.new('ShaderNodeMath'); ang.operation = 'ARCTAN2'; L.new(sep.outputs['Y'], ang.inputs[0]); L.new(sep.outputs['X'], ang.inputs[1])

    def band(a, b):
        g1 = N.new('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; L.new(r, g1.inputs[0]); g1.inputs[1].default_value = a
        l1 = N.new('ShaderNodeMath'); l1.operation = 'LESS_THAN'; L.new(r, l1.inputs[0]); l1.inputs[1].default_value = b
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(g1.outputs[0], mm.inputs[0]); L.new(l1.outputs[0], mm.inputs[1])
        return mm.outputs[0]

    def angular(freq, thr, src):
        s = N.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; L.new(ang.outputs[0], s.inputs[0]); s.inputs[1].default_value = freq
        sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'; L.new(s.outputs[0], sn.inputs[0])
        gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; L.new(sn.outputs[0], gt.inputs[0]); gt.inputs[1].default_value = thr
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(gt.outputs[0], mm.inputs[0]); L.new(src, mm.inputs[1])
        return mm.outputs[0]

    def add(a, b):
        m_ = N.new('ShaderNodeMath'); m_.operation = 'MAXIMUM'; L.new(a, m_.inputs[0]); L.new(b, m_.inputs[1]); return m_.outputs[0]

    mask = band(.95, .985)
    mask = add(mask, band(.88, .895))
    mask = add(mask, angular(48, .2, band(.9, .94)))        # glyphes
    mask = add(mask, band(.6, .62))
    mask = add(mask, angular(7, .55, band(.64, .86)))      # pointes d'étoile
    mask = add(mask, angular(20, -.3, band(.4, .43)))
    mask = add(mask, band(.12, .14))
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexcol('#b38cff'); em.inputs['Strength'].default_value = 6
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; L.new(mask, a.inputs[0]); L.new(oi.outputs['Alpha'], a.inputs[1])
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    L.new(a.outputs[0], mix.inputs[0]); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface']); o.data.materials.append(m)
    for f, s, al in ((F0, .01, 0), (18, .01, 0), (40, 6.5, 1), (150, 6.5, 1), (158, 8.5, 1), (175, 7, .9), (F1, 7.2, .7)):
        o.scale = (s, s, 1); key(o, 'scale', f, o.scale); obj_color(o, f, '#ffffff', al)
    o.rotation_euler.z = 0; key(o, 'rotation_euler', F0, o.rotation_euler)
    o.rotation_euler.z = math.radians(160); key(o, 'rotation_euler', F1, o.rotation_euler)
    # anneau intérieur contra-rotatif
    o2 = o.copy(); o2.animation_data_clear(); link(o2); o2.name = 'RuneCircle2'; o2.location.z = .04
    for f, s, al in ((F0, .01, 0), (35, .01, 0), (60, 3.2, 1), (158, 4.2, 1), (F1, 3.6, .8)):
        o2.scale = (s, s, 1); key(o2, 'scale', f, o2.scale); obj_color(o2, f, '#ffffff', al)
    o2.rotation_euler.z = 0; key(o2, 'rotation_euler', F0, o2.rotation_euler)
    o2.rotation_euler.z = math.radians(-260); key(o2, 'rotation_euler', F1, o2.rotation_euler)


# ------------------------------------------------------------------ flaque d'ombre
def shadow_pool():
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1, fill_type='NGON', location=(0, 0, .05))
    o = bpy.context.object; o.name = 'ShadowPool'
    m = bpy.data.materials.new('Pool'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = hexcol('#000000'); b.inputs['Roughness'].default_value = .08
    b.inputs['Coat Weight'].default_value = 1
    tc = N.new('ShaderNodeTexCoord'); ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    L.new(tc.outputs['Object'], ln.inputs[0])
    edge = N.new('ShaderNodeMapRange'); edge.inputs[1].default_value = .82; edge.inputs[2].default_value = 1
    L.new(ln.outputs['Value'], edge.inputs[0])
    b.inputs['Emission Color'].default_value = hexcol(VIOLET)
    st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 6
    L.new(edge.outputs[0], st.inputs[0]); L.new(st.outputs[0], b.inputs['Emission Strength'])
    o.data.materials.append(m)
    d = o.modifiers.new('wob', 'DISPLACE'); tex = bpy.data.textures.new('wob', 'CLOUDS'); tex.noise_scale = .4
    d.texture = tex; d.strength = .0; d.direction = 'X'
    for f, s in ((F0, .01), (40, .01), (75, 3.2), (100, 4.2), (158, 5.5), (F1, 5.0)):
        o.scale = (s, s, 1); key(o, 'scale', f, o.scale)


# ------------------------------------------------------------------ tentacules d'ombre
def tendril(name, pts, radius, m, grow, fade=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.order_u = 4; sp.use_endpoint_u = True
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1); sp.points[i].radius = 1.0 - .9 * i / (len(pts) - 1)
    cu.bevel_factor_mapping_end = 'SPLINE'; cu.bevel_factor_mapping_start = 'SPLINE'
    o = link(bpy.data.objects.new(name, cu)); cu.materials.append(m)
    a, b = grow
    cu.bevel_factor_end = 0; key(cu, 'bevel_factor_end', a, 0)
    cu.bevel_factor_end = 1; key(cu, 'bevel_factor_end', b, 1)
    if fade:
        cu.bevel_factor_start = 0; key(cu, 'bevel_factor_start', fade[0], 0)
        cu.bevel_factor_start = 1; key(cu, 'bevel_factor_start', fade[1], 1)
    return o


def shadow_tendrils():
    m = bpy.data.materials.new('Tendril'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = hexcol('#030106'); b.inputs['Roughness'].default_value = .2
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .25
    st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 5
    L.new(lw.outputs['Facing'], st.inputs[0]); b.inputs['Emission Color'].default_value = hexcol(VIOLET)
    L.new(st.outputs[0], b.inputs['Emission Strength'])
    # 1) elles agrippent le corps allongé et l'entraînent dans la flaque
    for i in range(12):
        a0 = i / 12 * 2 * math.pi; r0 = rnd.uniform(3, 4.5)
        tx, ty = rnd.uniform(-.8, .8), rnd.uniform(-2.5, 2.5)
        pts = [(math.cos(a0) * r0, math.sin(a0) * r0, 0), (math.cos(a0) * r0 * .6, math.sin(a0) * r0 * .6, rnd.uniform(1.5, 3)),
               ((tx + math.cos(a0)) * .8, ty, rnd.uniform(2, 3.2)), (tx, ty + rnd.uniform(-.5, .5), 1.2), (tx * .5, ty * .8, .3)]
        b0 = rnd.randint(48, 66)
        tendril(f'GrabTendril{i}', pts, rnd.uniform(.12, .22), m, (b0, b0 + 18), (88, 97))
    # 2) spirales qui montent avec le chevalier
    for i in range(16):
        a0 = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(1.6, 3.2); h = rnd.uniform(6, 11); turns = rnd.uniform(.6, 1.3)
        pts = []
        for k in range(9):
            t = k / 8; a = a0 + t * turns * 2 * math.pi; r = r0 * (1 - .45 * t)
            pts.append((math.cos(a) * r, math.sin(a) * r, t * h))
        b0 = rnd.randint(98, 135)
        tendril(f'RiseTendril{i}', pts, rnd.uniform(.1, .2), m, (b0, b0 + 22), (b0 + 30, b0 + 44))
    # 3) couronne de pics d'ombre qui jaillit à l'impact
    spk = knight.mat('SpikeMat', '#050208', metal=.4, rough=.2, emit=VIOLET, strength=.6)
    for i in range(22):
        a = i / 22 * 2 * math.pi + rnd.uniform(-.08, .08); d = rnd.uniform(3.8, 5.2); h = rnd.uniform(2, 4.5)
        if cam_side(a, .45):
            h *= .4
        c = knight.cone(f'Spike{i}', (math.cos(a) * d, math.sin(a) * d, -.2), rnd.uniform(.3, .55), h, spk,
                        direction=(math.cos(a) * .45, math.sin(a) * .45, 1), segs=5)
        for f, s in ((F0, 0), (157, 0), (160, 1.1), (164, 1), (196, 1), (212, 0)):
            c.scale = (s, s, s); key(c, 'scale', f, c.scale)


# ------------------------------------------------------------------ particules (objets keyframés : contrôle total du timing)
def smoke(knight_z):
    me = ico_mesh('puff', 3, lumpy=.45)
    m = fx_mat('Smoke', strength=2.0, rim=VIOLET, rim_pow=.05)
    puffs = []
    def spawn(f, pos, vel, life, s0, s1, col, a=.75):
        o = mesh_obj('Smoke', me, m); o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
        p1 = Vector(pos) + Vector(vel) * life
        o.location = pos; key(o, 'location', f, o.location); o.location = p1; key(o, 'location', f + life, o.location)
        for ff, s in ((f - 1, 0), (f, s0), (f + life, s1)):
            o.scale = (s, s, s * 1.2); key(o, 'scale', ff, o.scale)
        obj_color(o, f, col, 0); obj_color(o, f + 4, col, a); obj_color(o, f + life, col, 0)
        o.rotation_euler = (rnd.random() * 3, rnd.random() * 3, rnd.random() * 3)
        puffs.append(o)
    cols = ('#020005', '#05010c', '#14062a', '#0a0314')
    for f in range(45, 100):        # nappe d'ombre qui avale le corps
        for _ in range(3):
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, min(4.5, (f - 40) / 12))
            spawn(f, (math.cos(a) * r, math.sin(a) * r * 1.2, .2), (rnd.uniform(-.01, .01), rnd.uniform(-.01, .01), rnd.uniform(.02, .06)),
                  rnd.randint(24, 40), rnd.uniform(.3, .5), rnd.uniform(.7, 1.2), rnd.choice(cols))
    for f in range(100, 186):       # colonne qui monte avec le chevalier
        n = 5 if f < 160 else 2
        for _ in range(n):
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1.6, 3.4)
            if cam_side(a):
                continue
            sw = Vector((-math.sin(a), math.cos(a), 0)) * rnd.uniform(.02, .06)
            spawn(f, (math.cos(a) * r, math.sin(a) * r, rnd.uniform(0, max(.2, knight_z(f) + 4))),
                  (sw.x, sw.y, rnd.uniform(.12, .3)), rnd.randint(22, 36), rnd.uniform(.3, .5), rnd.uniform(.8, 1.4), rnd.choice(cols))
    for k in range(40):              # souffle radial à l'impact
        a = k / 40 * 2 * math.pi
        if cam_side(a):
            continue
        spawn(158, (math.cos(a) * 2.5, math.sin(a) * 2.5, .5), (math.cos(a) * .5, math.sin(a) * .5, .03), 26, .8, 1.8,
              rnd.choice(cols), .85)
    return puffs


def embers():
    me = ico_mesh('ember', 1)
    m = fx_mat('Ember', strength=14)
    cols = (VIOLET, LILAC, '#ffffff', '#6a2dff')
    for i in range(520):
        f = rnd.randint(50, F1 - 5)
        burst = 158 <= f <= 162
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.3, 6.5 if f < 200 else 9)
        life = rnd.randint(18, 55)
        o = mesh_obj('Ember', me, m); o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
        p0 = Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(0, 1.5)))
        v = Vector((rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), rnd.uniform(.06, .25)))
        if burst:
            v = Vector((math.cos(a), math.sin(a), rnd.uniform(.3, 1.5))) * rnd.uniform(.3, .7); p0 = Vector((0, 0, 2.5))
        o.location = p0; key(o, 'location', f, o.location)
        o.location = p0 + v * life * .5 + Vector((rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), 0)); key(o, 'location', f + life // 2, o.location)
        o.location = p0 + v * life; key(o, 'location', f + life, o.location)
        s = rnd.uniform(.035, .09) * (1.6 if burst else 1)
        for ff, sc in ((f - 1, 0), (f, s), (f + life, 0)):
            o.scale = (sc, sc, sc * (3 if burst else 1.6)); key(o, 'scale', ff, o.scale)
        o.color = (*hexcol(rnd.choice(cols))[:3], 1)


def lightning():
    m = fx_mat('Bolt', strength=45)
    def bolt(name, a, b, f, dur=2, width=.035, jag=.6, col='#e6d6ff'):
        a, b = Vector(a), Vector(b); n = 12
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = width
        sp = cu.splines.new('POLY'); sp.points.add(n)
        for i in range(n + 1):
            t = i / n; p = a.lerp(b, t)
            if 0 < i < n:
                p += Vector((rnd.uniform(-jag, jag), rnd.uniform(-jag, jag), rnd.uniform(-jag, jag) * .5))
            sp.points[i].co = (*p, 1)
        # branche secondaire
        k = rnd.randint(3, 8); p0 = Vector(sp.points[k].co[:3]); sp2 = cu.splines.new('POLY'); sp2.points.add(4)
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.5, .8))).normalized() * rnd.uniform(1, 2)
        for i in range(5):
            q = p0 + d * i / 4 + Vector((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(-.3, .3))) * (i > 0)
            sp2.points[i].co = (*q, 1); sp2.points[i].radius = 1 - i * .2
        o = link(bpy.data.objects.new(name, cu)); cu.materials.append(m); o.color = (*hexcol(col)[:3], 1)
        for ff, s in ((f - 1, 0), (f, 1), (f + dur, 0)):
            o.scale = (s, s, s); key(o, 'scale', ff, o.scale, 'CONSTANT')
    for i in range(46):
        f = rnd.choice(list(range(62, 96, 3)) + list(range(100, 170, 2)) * 2)
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(3, 6)
        top = Vector((rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), rnd.uniform(.5, 6)))
        bolt(f'Bolt{i}', (math.cos(a) * r, math.sin(a) * r, 0), top, f, col=rnd.choice(('#e6d6ff', '#a875ff')))
    for i in range(8):   # éclairs du ciel au moment de l'impact
        a = rnd.uniform(0, 2 * math.pi)
        bolt(f'SkyBolt{i}', (math.cos(a) * 3, math.sin(a) * 3, 40), (math.cos(a) * 1.2, math.sin(a) * 1.2, 0), 157 + i % 3, dur=3,
             width=.09, jag=2.2, col='#ffffff')


def pillar_and_waves():
    m = fx_mat('Pillar', strength=9, zfade=True, rim='#ffffff', rim_pow=.1)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=1, location=(0, 0, .5), end_fill_type='NOTHING')
    p = bpy.context.object; p.name = 'Pillar'; bpy.ops.object.transform_apply(location=True)
    p.data.materials.append(m)
    for f, rx, h, a in ((F0, 0, 0, 0), (130, .2, 3, 0), (150, .9, 40, .8), (157, .5, 60, .9), (159, 3.2, 60, 1),
                        (168, 2.0, 60, .7), (182, .4, 60, .2), (194, 0, 60, 0)):
        p.scale = (rx, rx, h); key(p, 'scale', f, p.scale); obj_color(p, f, VIOLET, a)
    # ondes de choc + dôme
    wm = fx_mat('Wave', strength=10, rim=LILAC, rim_pow=.5)
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.06, major_segments=64, minor_segments=8)
    for i, (f, s1, z) in enumerate(((158, 22, .3), (160, 16, .8), (163, 12, 2.5))):
        o = bpy.context.object if i == 0 else bpy.context.object.copy()
        if i:
            o.data = o.data.copy(); link(o); o.animation_data_clear()
        o.name = f'Shock{i}'; o.location = (0, 0, z); o.data.materials.clear(); o.data.materials.append(wm)
        o.scale = (0, 0, 0); key(o, 'scale', f - 1, o.scale)
        o.scale = (1, 1, 3); key(o, 'scale', f, o.scale)
        o.scale = (s1, s1, 6); key(o, 'scale', f + 18, o.scale)
        obj_color(o, f, '#ffffff', 1); obj_color(o, f + 18, VIOLET, 0)
    dm = fx_mat('Dome', strength=6, rim=VIOLET, rim_pow=.2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    d = bpy.context.object; d.name = 'Dome'; d.data.materials.append(dm)
    for f, s, a in ((156, 0, 0), (157, .5, 1), (160, 4.5, .8), (165, 5.5, 0)):
        d.scale = (s, s, s); key(d, 'scale', f, d.scale); obj_color(d, f, '#ffffff', a)


# ------------------------------------------------------------------ personnages + jeu d'acteurs
def actors():
    K = knight.build_knight()
    M = knight.build_mage()
    # flamme d'ombre dans la main du mage (avant de le placer)
    fl = mesh_obj('HandFlame', ico_mesh('flame', 3), fx_mat('Flame', strength=20, rim='#ffffff', rim_pow=.3), (-1.5, -.1, 1.6))
    _parent(fl, M['rarm'])
    for f, s, a in ((F0, 0, 0), (20, 0, 0), (34, .25, 1), (158, .42, 1), (225, .25, 1), (245, 0, 0)):
        fl.scale = (s, s, s * 1.3); key(fl, 'scale', f, fl.scale); obj_color(fl, f, '#b48aff', a)
    hl = link(bpy.data.objects.new('HandLight', bpy.data.lights.new('HandLight', 'POINT')))
    hl.data.color = hexcol(VIOLET)[:3]; hl.location = (-1.5, -.6, 1.6); _parent(hl, M['rarm'])
    for f, e in ((F0, 0), (20, 0), (34, 400), (158, 900), (245, 0)):
        hl.data.energy = e; hl.data.keyframe_insert('energy', frame=f)
    M['root'].location = (0, -9.5, 0); M['root'].rotation_euler.z = math.pi

    # --- Mage : lève le bras vers le corps, puis le baisse quand le chevalier s'agenouille
    pose(M['rarm'], F0, (0, 0, 0)); pose(M['larm'], F0, (0, 0, 0)); pose(M['head'], F0, (0, 0, 0))
    pose(M['rarm'], 14, (8, 0, 0)); pose(M['rarm'], 30, (-105, 0, 8)); pose(M['rarm'], 150, (-112, 0, 8))
    pose(M['rarm'], 158, (-135, 0, 12)); pose(M['rarm'], 215, (-125, 0, 10)); pose(M['rarm'], 240, (-20, 0, 0))
    pose(M['larm'], 30, (0, 0, -18)); pose(M['larm'], 158, (10, 0, -30)); pose(M['larm'], 240, (0, 0, -8))
    pose(M['head'], 30, (12, 0, 0)); pose(M['head'], 158, (-8, 0, 0)); pose(M['head'], 230, (0, 0, 0))

    # --- Chevalier : gisant -> englouti -> remonte de l'ombre -> les yeux s'allument -> genou à terre
    R, T = K['root'], K['torso']
    pose(R, F0, (90, 0, 8), (0, 2.6, .55)); pose(R, 60, (90, 0, 8), (0, 2.6, .55))
    pose(R, 96, (90, 0, 8), (0, 2.6, -1.6))
    pose(R, 97, (0, 0, 0), (0, 0, -7.5), 'CONSTANT')
    pose(R, 104, (0, 0, 0), (0, 0, -7.5)); pose(R, 150, (0, 0, 0), (0, 0, 0)); pose(R, F1, (0, 0, 0), (0, 0, 0))
    for j, lie, rise, power, kneel in (
            (K['rarm'], (0, 0, -10), (10, 0, -14), (-5, 0, -32), (-25, 0, -6)),
            (K['larm'], (0, 0, 10), (10, 0, 14), (-5, 0, 32), (-62, 0, 14)),
            (K['head'], (0, 0, 25), (28, 0, 0), (-6, 0, 0), (24, 0, 0)),
            (K['rleg'], (0, 0, 0), (6, 0, 0), (0, 0, -6), (58, 0, 0)),
            (K['lleg'], (0, 0, 0), (-4, 0, 0), (0, 0, 6), (-86, 0, 0)),
            (T, (0, 0, 0), (12, 0, 0), (-8, 0, 0), (10, 0, 0))):
        pose(j, F0, lie); pose(j, 96, lie); pose(j, 97, rise, interp='CONSTANT'); pose(j, 148, rise)
        pose(j, 156, power); pose(j, 206, power if j is not K['head'] else (14, 0, 0))
        pose(j, 222, kneel); pose(j, F1, kneel)
    # la tête se relève en gros plan (171-185)
    pose(K['head'], 171, (16, 0, 0)); pose(K['head'], 186, (-4, 0, 0))
    pose(T, 206, (-8, 0, 0), loc=T.location.copy()); pose(T, 222, (10, 0, 0), loc=(0, -.2, 2.05)); pose(T, F1, (10, 0, 0), loc=(0, -.2, 2.05))
    # panache et cape : vie secondaire (bruit sur les rotations)
    pose(K['plume'], F0, (0, 0, 0)); pose(K['plume'], F1, (0, 0, 0))
    for fc in K['plume'].animation_data.action.fcurves:
        n = fc.modifiers.new('NOISE'); n.scale = 14; n.strength = .18; n.phase = fc.array_index * 7
    # yeux : éteints -> lueur -> embrasement
    eye = bpy.data.materials['K_Eye'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, v in ((F0, 0), (120, 0), (150, 3), (179, 3), (182, 90), (190, 28), (F1, 26)):
        eye.default_value = v; eye.keyframe_insert('default_value', frame=f)
    # flare en étoile devant chaque œil
    fm = fx_mat('Flare', strength=30)
    for side in (-1, 1):
        for k, (sx, sz) in enumerate(((1.6, .035), (.035, .9))):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(.28 * side, -.86, 4.64), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; o.name = f'Flare{side}{k}'; o.data.materials.append(fm); o.color = (*hexcol('#e9dcff')[:3], 1)
            _parent(o, K['head'])
            for f, s in ((F0, 0), (180, 0), (183, 1.4), (192, .5), (200, 0)):
                o.scale = (sx * s, sz * s, 1); key(o, 'scale', f, o.scale)
    el = link(bpy.data.objects.new('EyeLight', bpy.data.lights.new('EyeLight', 'POINT')))
    el.data.color = hexcol(LILAC)[:3]; el.location = (0, -1.2, 4.6); _parent(el, K['head'])
    for f, e in ((F0, 0), (179, 0), (182, 300), (195, 60), (F1, 60)):
        el.data.energy = e; el.data.keyframe_insert('energy', frame=f)
    return K, M, (lambda f: -7.5 + 7.5 * min(1, max(0, (f - 104) / 46)) ** .6)


# ------------------------------------------------------------------ caméras (4 plans) + tremblements
def cameras():
    def cam(name, lens, keys, target_keys, shake=()):
        c = link(bpy.data.objects.new(name, bpy.data.cameras.new(name))); c.data.lens = lens
        c.data.dof.use_dof = False; c.data.clip_end = 400
        t = link(bpy.data.objects.new(name + '_T', None))
        for f, p in keys:
            c.location = p; key(c, 'location', f, c.location)
        for f, p in target_keys:
            t.location = p; key(t, 'location', f, t.location)
        tr = c.constraints.new('TRACK_TO'); tr.target = t; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
        for f0, f1, amp in shake:
            for fc in c.animation_data.action.fcurves:
                n = fc.modifiers.new('NOISE'); n.scale = 1.5; n.strength = amp; n.phase = fc.array_index * 13 + f0
                n.use_restricted_range = True; n.frame_start = f0; n.frame_end = f1; n.blend_in = 1; n.blend_out = (f1 - f0) * .7
        return c
    A = cam('CamA', 35, ((F0, (8.0, -22.0, 7.0)), (96, (6.0, -17.5, 5.2))), ((F0, (0, -2, 1.5)), (96, (0, 0, 1))),
            shake=((60, 96, .04),))
    B = cam('CamB', 24, ((97, (5.2, -8.0, .7)), (170, (4.0, -6.8, 1.2))), ((97, (0, 0, .6)), (150, (0, 0, 3.8)), (170, (0, 0, 4.0))),
            shake=((120, 157, .05), (157, 172, .18)))
    C = cam('CamC', 55, ((171, (.9, -4.4, 5.0)), (205, (.45, -3.3, 4.85))), ((171, (0, 0, 4.7)), (205, (0, 0, 4.7))),
            shake=((181, 192, .08),))
    D = cam('CamD', 28, ((206, (15.5, -1.8, 3.6)), (F1, (14.0, -3.2, 3.1))), ((206, (0, -3.4, 2.6)), (F1, (0, -3.6, 2.4))))
    for f, c in ((F0, A), (97, B), (171, C), (206, D)):
        mk = S.timeline_markers.new(c.name, frame=f); mk.camera = c
    S.camera = A


# ------------------------------------------------------------------ rendu
def render_setup():
    S.render.engine = 'BLENDER_EEVEE'
    w, h = map(int, opt.get('--res', '1280x720').split('x')); S.render.resolution_x, S.render.resolution_y = w, h
    e = S.eevee
    e.taa_render_samples = int(opt.get('--samples', 24)); e.use_bloom = True; e.bloom_threshold = .9
    e.bloom_intensity = .07; e.bloom_radius = 6.5; e.bloom_color = hexcol('#c8a8ff')[:3]
    e.use_gtao = True; e.gtao_distance = 1.2; e.use_soft_shadows = True
    e.use_volumetric_lights = True; e.volumetric_tile_size = '16'; e.volumetric_samples = 32; e.volumetric_end = 80
    e.shadow_cube_size = '1024'; e.shadow_cascade_size = '2048'
    e.use_motion_blur = True; e.motion_blur_shutter = .5
    S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'High Contrast'
    S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(OUT, 'f_')
    if '--frames' in opt:
        a, b = map(int, opt['--frames'].split('-')); S.frame_start, S.frame_end = a, b


build_world(); build_lights(); rune_circle(); shadow_pool()
K, M, kz = actors(); shadow_tendrils(); smoke(kz); embers(); lightning(); pillar_and_waves()
cameras(); render_setup()
if '--blend' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'eveil_de_l_ombre.blend'))
if '--stills' in opt:   # contrôle rapide de quelques frames
    for f in map(int, opt['--stills'].split(',')):
        S.frame_set(f); S.render.filepath = os.path.join(OUT, f'still_{f:03d}.png'); bpy.ops.render.render(write_still=True)
elif '--no-render' not in argv:
    bpy.ops.render.render(animation=True)
