"""Chevalier Ecarlate (original) + Mage d'ombre : avatars blocky R6 construits dans Blender.
Chaque membre est un objet séparé dont l'origine = articulation R6 (Motor6D), pour animer en rigide.
1 BU = 1 stud, Z haut, avant = -Y. Importé par summon_scene.py et export_knight.py."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix


def hexcol(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c], a)


def mat(name, col, metal=0.0, rough=0.5, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexcol(col)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit); b.inputs['Emission Strength'].default_value = strength
    m.diffuse_color = hexcol(col)
    return m


def palette():
    return dict(
        red=mat('K_Crimson', '#a8102a', metal=.55, rough=.32, coat=.4),
        red2=mat('K_CrimsonLight', '#e3203f', metal=.5, rough=.28, coat=.4),
        dark=mat('K_Under', '#1a0a10', metal=.2, rough=.6),
        black=mat('K_Black', '#0b0508', metal=.3, rough=.5),
        plume=mat('K_Plume', '#d1121f', rough=.55, emit='#ff1a2a', strength=.15),
        cape=mat('K_Cape', '#4a0612', rough=.8),
        eye=mat('K_Eye', '#ffffff', emit='#b58cff', strength=0.0),  # anime dans la scène
        gem=mat('K_Gem', '#8b3dff', emit='#8b3dff', strength=4.0),
        cloak=mat('M_Cloak', '#141827', rough=.85),
        cloak2=mat('M_Trim', '#3b2a6b', metal=.4, rough=.4),
        skin=mat('M_Skin', '#f0c7a0', rough=.7),
        aura=mat('M_Eye', '#ffffff', emit='#9d6bff', strength=12.0),
    )


# ------------------------------------------------------------------ primitives
def _obj(name, me):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def box(name, loc, size, m, rot=(0, 0, 0), bevel=0.04, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(name, me); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    o.data.materials.append(m)
    if parent:
        _parent(o, parent)
    return o


def wedge(name, pts2d, depth, loc, m, rot=(0, 0, 0), bevel=0.02, parent=None):
    """Plaque d'armure découpée (polygone 2D XZ extrudé en Y) : chevrons, pointes, lames."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(name, me); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 1
    o.data.materials.append(m)
    if parent:
        _parent(o, parent)
    return o


def tube(name, pts, radii, m, parent=None, subdiv=1):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(p) for p in pts], [(i, i + 1) for i in range(len(pts) - 1)], [])
    o = _obj(name, me)
    sk = o.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True
    for v, r in zip(me.skin_vertices[0].data, radii):
        v.radius = r if isinstance(r, (tuple, list)) else (r, r)
    me.skin_vertices[0].data[0].use_root = True
    if subdiv:
        o.modifiers.new('sub', 'SUBSURF').levels = subdiv
    o.data.materials.append(m)
    if parent:
        _parent(o, parent)
    return o


def cone(name, loc, r, h, m, direction=(0, 0, 1), parent=None, segs=6):
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=0, depth=h)
    d = Vector(direction).normalized()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(d * h / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), verts=res['verts'])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(name, me); o.location = loc; o.data.materials.append(m)
    if parent:
        _parent(o, parent)
    return o


def joint(name, loc, parent=None):
    """Empty = articulation (C0 d'un Motor6D). Les meshes du membre y sont attachés."""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.location = loc; e.empty_display_size = .3
    if parent:
        _parent(e, parent)
    return e


def _parent(child, parent):
    mw = child.matrix_world.copy() if child.parent is None else None
    child.parent = parent
    # loc/rot ont été donnés en coordonnées monde : on les rend relatives au parent (pose de repos)
    bpy.context.view_layer.update()
    child.matrix_parent_inverse = parent.matrix_world.inverted()


# ------------------------------------------------------------------ chevalier
def build_knight(root_loc=(0, 0, 0), seed=7):
    P = palette(); rnd = random.Random(seed)
    root = joint('Knight', (0, 0, 0))
    torso = joint('K_Torso', (0, 0, 3), root)
    neck = joint('K_Head', (0, 0, 4), torso)
    sh_r = joint('K_RightArm', (-1.5, 0, 3.5), torso)
    sh_l = joint('K_LeftArm', (1.5, 0, 3.5), torso)
    hip_r = joint('K_RightLeg', (-.5, 0, 2), torso)
    hip_l = joint('K_LeftLeg', (.5, 0, 2), torso)
    R, D, R2, B = P['red'], P['dark'], P['red2'], P['black']

    # --- torse : sous-couche noire + plastron rouge à chevrons
    box('K_torso_base', (0, 0, 3), (2, 1, 2), D, parent=torso)
    box('K_chest', (0, -.02, 3.5), (2.08, 1.1, 1.0), R, bevel=.08, parent=torso)
    wedge('K_chev1', [(-1, .35), (0, -.05), (1, .35), (1, .05), (0, -.35), (-1, .05)], .12, (0, -.6, 3.45), R2, parent=torso)
    wedge('K_chev2', [(-.7, -.15), (0, -.5), (.7, -.15), (.7, -.35), (0, -.7), (-.7, -.35)], .1, (0, -.58, 3.3), R, parent=torso)
    wedge('K_collar', [(-.8, 0), (-.55, .35), (0, .15), (.55, .35), (.8, 0)], 1.15, (0, 0, 3.98), R, parent=torso)
    for i, z in enumerate((2.75, 2.48)):
        box(f'K_ab{i}', (0, -.02, z), (1.7 - i * .15, 1.06, .2), R, bevel=.05, parent=torso)
    box('K_belt', (0, -.01, 2.15), (2.06, 1.1, .3), R, bevel=.06, parent=torso)
    wedge('K_buckle', [(0, .22), (.22, 0), (0, -.22), (-.22, 0)], .14, (0, -.6, 2.15), P['gem'], parent=torso)
    wedge('K_tasset', [(-.9, 0), (.9, 0), (.6, -.45), (0, -.25), (-.6, -.45)], .1, (0, -.58, 2.0), R, parent=torso)
    box('K_backplate', (0, .52, 3.2), (1.8, .12, 1.4), R, bevel=.05, parent=torso)

    # --- bras : pauldrons massifs à bandes + pointes (élément propre au perso)
    for side, j in ((-1, sh_r), (1, sh_l)):
        x = 1.5 * side
        box(f'K_arm_base{side}', (x, 0, 3), (1, 1, 2), D, parent=j)
        box(f'K_pauldron{side}', (x + .05 * side, 0, 3.72), (1.3, 1.25, .75), R, bevel=.1, parent=j)
        box(f'K_pauldron2{side}', (x + .08 * side, 0, 3.3), (1.22, 1.18, .22), R2, bevel=.05, parent=j)
        for k in range(3):
            cone(f'K_spike{side}{k}', (x + .55 * side, (k - 1) * .38, 3.95), .13, .55 - abs(k - 1) * .15, B,
                 direction=(side * .9, (k - 1) * .25, .8), parent=j)
        wedge(f'K_armchev{side}', [(-.5, .15), (0, -.15), (.5, .15), (.5, -.05), (0, -.35), (-.5, -.05)], 1.08,
              (x, 0, 2.75), R, rot=(0, 0, 0), parent=j)
        box(f'K_bracer{side}', (x, 0, 2.38), (1.08, 1.08, .3), R, bevel=.05, parent=j)
        box(f'K_gauntlet{side}', (x, 0, 2.1), (1.1, 1.1, .22), R2, bevel=.05, parent=j)

    # --- jambes : cuissard, genouillère pointue, grève, soleret
    for side, j in ((-1, hip_r), (1, hip_l)):
        x = .5 * side
        box(f'K_leg_base{side}', (x, 0, 1), (1, 1, 2), D, parent=j)
        box(f'K_thigh{side}', (x, -.02, 1.6), (1.05, 1.06, .5), R, bevel=.05, parent=j)
        wedge(f'K_knee{side}', [(-.42, .2), (0, .45), (.42, .2), (.3, -.25), (0, -.1), (-.3, -.25)], .16, (x, -.56, 1.05), R2, parent=j)
        box(f'K_greave{side}', (x, -.02, .6), (1.04, 1.06, .38), R, bevel=.05, parent=j)
        box(f'K_boot{side}', (x, -.08, .14), (1.1, 1.22, .3), R, bevel=.07, parent=j)

    # --- tête : casque à cornes, crête frontale, visière en V, yeux lumineux
    box('K_head_base', (0, 0, 4.6), (1.15, 1.15, 1.15), B, parent=neck)
    box('K_helm', (0, 0, 4.65), (1.32, 1.32, 1.3), R, bevel=.12, parent=neck)
    wedge('K_crest', [(-.12, -.1), (0, 1.05), (.12, -.1)], .5, (0, -.45, 5.1), R2, rot=(-12, 0, 0), parent=neck)
    wedge('K_visor', [(-.66, .25), (0, -.05), (.66, .25), (.66, -.2), (0, -.62), (-.66, -.2)], .14, (0, -.66, 4.55), R, parent=neck)
    for side in (-1, 1):
        wedge(f'K_eye{side}', [(0, 0), (.42 * side, .14), (.4 * side, .04), (.05 * side, -.07)], .06,
              (.06 * side, -.75, 4.62), P['eye'], bevel=0, parent=neck)
        tube(f'K_horn{side}', [(.62 * side, -.1, 4.95), (.95 * side, .05, 5.35), (1.0 * side, .35, 5.85), (.8 * side, .7, 6.15)],
             [.17, .13, .08, .02], B, parent=neck)
        box(f'K_cheek{side}', (.62 * side, -.2, 4.35), (.12, .9, .55), R2, bevel=.04, parent=neck)

    # --- panache : mèches en tubes qui partent du cimier et retombent dans le dos (balancé par la scène)
    plume = joint('K_Plume', (0, .15, 5.4), neck)
    for i in range(34):
        sx = rnd.uniform(-.3, .3); y0 = rnd.uniform(-.45, .3); L = rnd.uniform(3.0, 4.6)
        side = rnd.uniform(.1, .9)                      # le panache part en arrière et un peu sur le côté
        lift = rnd.uniform(.15, .55)
        pts, rad = [], []
        for k in range(8):
            t = k / 7
            pts.append((sx * (1 - t) + side * L * .35 * t + math.sin(t * 4 + i) * .15 * t,
                        y0 + L * .62 * t,
                        5.55 + lift * math.sin(t * math.pi * .8) - L * .55 * t ** 2.2))
            rad.append(max(.035, .2 * (1 - t ** .6) + .06 * (1 - t) + .03))
        tube(f'K_plume{i}', pts, rad, P['plume'], parent=plume)
    for i in range(11):  # brosse du cimier, de l'avant vers l'arrière
        y = -.5 + i * .09
        cone(f'K_brush{i}', (0, y, 5.25 + .03 * i), .17, .55 + .05 * i, P['plume'],
             direction=(rnd.uniform(-.15, .15), .5 + i * .05, .8 - i * .03), parent=plume, segs=5)

    # --- cape en lambeaux (plan subdivisé, bas déchiqueté) ; ondule via modificateur Wave
    cape = build_cape(P['cape'], rnd)
    _parent(cape, torso)
    root.location = root_loc
    return dict(root=root, torso=torso, head=neck, rarm=sh_r, larm=sh_l, rleg=hip_r, lleg=hip_l, plume=plume, cape=cape)


def build_cape(m, rnd, nx=18, nz=26):
    bm = bmesh.new(); grid = []
    tat = [rnd.uniform(0, .9) * (1 if i % 2 else .35) for i in range(nx + 1)]
    for j in range(nz + 1):
        row = []
        t = j / nz
        for i in range(nx + 1):
            u = i / nx - .5
            w = 2.1 + 1.0 * t
            z = 4.05 - 4.0 * t
            if j == nz:
                z += tat[i]
            y = .62 + .25 * t + .18 * math.cos(u * math.pi) * (1 - t * .5)
            row.append(bm.verts.new((u * w, y, z)))
        grid.append(row)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new('K_Cape'); bm.to_mesh(me); bm.free()
    o = _obj('K_Cape', me); o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    vg = o.vertex_groups.new(name='flow')
    for v in o.data.vertices:
        vg.add([v.index], max(0.0, min(1.0, (4.05 - v.co.z) / 4.0)) ** 1.4, 'REPLACE')
    sol = o.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = .05
    w = o.modifiers.new('wave', 'WAVE'); w.use_normal = True; w.use_normal_y = True
    w.use_normal_x = w.use_normal_z = False; w.height = .18; w.width = 1.4; w.narrowness = 1.2
    w.speed = .06; w.vertex_group = 'flow'; w.use_x = False; w.use_y = False
    o.modifiers.move(1, 0)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1
    return o


# ------------------------------------------------------------------ mage d'ombre (invocateur original)
def build_mage(root_loc=(0, 0, 0)):
    P = palette()
    root = joint('Mage', (0, 0, 0))
    torso = joint('M_Torso', (0, 0, 3), root)
    neck = joint('M_Head', (0, 0, 4), torso)
    sh_r = joint('M_RightArm', (-1.5, 0, 3.5), torso)
    sh_l = joint('M_LeftArm', (1.5, 0, 3.5), torso)
    hip_r = joint('M_RightLeg', (-.5, 0, 2), torso)
    hip_l = joint('M_LeftLeg', (.5, 0, 2), torso)
    C, T = P['cloak'], P['cloak2']
    box('M_torso', (0, 0, 3), (2.02, 1.05, 2), C, parent=torso)
    box('M_sash', (0, 0, 2.2), (2.08, 1.1, .25), T, parent=torso)
    wedge('M_clasp', [(0, .18), (.18, 0), (0, -.18), (-.18, 0)], .1, (0, -.56, 3.75), P['gem'], parent=torso)
    for side, j in ((-1, sh_r), (1, sh_l)):
        box(f'M_arm{side}', (1.5 * side, 0, 3), (1, 1, 2), C, parent=j)
        box(f'M_cuff{side}', (1.5 * side, 0, 2.2), (1.12, 1.12, .3), T, parent=j)
        box(f'M_hand{side}', (1.5 * side, 0, 1.95), (.9, .9, .2), P['skin'], parent=j)
    for side, j in ((-1, hip_r), (1, hip_l)):
        box(f'M_leg{side}', (.5 * side, 0, 1), (1, 1, 2), C, parent=j)
        box(f'M_boot{side}', (.5 * side, -.05, .2), (1.06, 1.12, .4), P['dark'], parent=j)
    box('M_head', (0, 0, 4.6), (1.15, 1.15, 1.15), P['skin'], parent=neck)
    box('M_hood', (0, .08, 4.7), (1.5, 1.45, 1.45), C, bevel=.18, parent=neck)
    wedge('M_hoodtip', [(-.5, 0), (0, .9), (.5, 0)], 1.0, (0, .35, 5.25), C, rot=(-35, 0, 0), parent=neck)
    box('M_shadow', (0, -.62, 4.55), (1.1, .05, .95), P['black'], bevel=0, parent=neck)
    for side in (-1, 1):
        box(f'M_eye{side}', (.25 * side, -.66, 4.6), (.22, .03, .08), P['aura'], bevel=0, parent=neck)
    # longue robe arrière
    wedge('M_robe', [(-1.05, 0), (1.05, 0), (1.3, -3.6), (-1.3, -3.6)], .08, (0, .55, 4.0), C, parent=torso)
    root.location = root_loc
    return dict(root=root, torso=torso, head=neck, rarm=sh_r, larm=sh_l, rleg=hip_r, lleg=hip_l)
