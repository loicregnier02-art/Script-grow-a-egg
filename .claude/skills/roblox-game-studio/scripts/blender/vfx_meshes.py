"""Anime VFX meshes (battlegrounds style) -> one FBX per mesh, UVs laid out so a gradient /
streak texture scrolls along U (around) and fades along V (outward/up).
Run: blender -b --factory-startup -P vfx_meshes.py -- OUT_DIR [crown ring dome swirl slash pillar spikes tendrils ink_pillar]
In Roblox: MeshPart, Material Neon (glow) or SmoothPlastic + TextureID, CanCollide/CanQuery/CanTouch off,
CastShadow off, animate Size/Transparency/CFrame with TweenService (see references/vfx.md)."""
import sys, os, math, random, bmesh, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import reset, out_dir, export_fbx, preview, _link

def _obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _link(bpy.data.objects.new(name, me))

def _ring_strip(bm, uv, rings, segs):
    """rings: list of (radius_fn(i), z_fn(i), v). Builds quads between consecutive rings with UVs."""
    vs = [[bm.verts.new((r(i) * math.cos(2 * math.pi * i / segs), r(i) * math.sin(2 * math.pi * i / segs), z(i)))
           for i in range(segs + 1)] for r, z, _ in rings]
    for k in range(len(rings) - 1):
        for i in range(segs):
            f = bm.faces.new((vs[k][i], vs[k][i + 1], vs[k + 1][i + 1], vs[k + 1][i]))
            for l, (u, v) in zip(f.loops, ((i / segs, rings[k][2]), ((i + 1) / segs, rings[k][2]),
                                           ((i + 1) / segs, rings[k + 1][2]), (i / segs, rings[k + 1][2]))):
                l[uv].uv = (u, v)

def crown(n=18, seed=4):
    """Jagged spike crown that bursts out of the ground on impact (video ref: black/red spikes)."""
    rnd = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    segs = n * 2; h = [rnd.uniform(1.2, 2.6) if i % 2 else 0.25 for i in range(segs)]; h.append(h[0])
    _ring_strip(bm, uv, [(lambda i: 1.0, lambda i: 0.0, 0.0), (lambda i: 0.82 + .1 * (i % 2), lambda i: h[i], 1.0)], segs)
    return _obj('vfx_crown', bm)

def ring():
    """Flat shockwave ring (expand Size on XZ, fade Transparency)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    _ring_strip(bm, uv, [(lambda i: .7, lambda i: 0, 0.0), (lambda i: 1.0, lambda i: 0, 1.0)], 48)
    return _obj('vfx_ring', bm)

def dome():
    """Hemisphere blast dome (the white/cyan sphere flash)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); k = 10
    _ring_strip(bm, uv, [(lambda i, a=j: math.cos(a * math.pi / 2 / k), lambda i, a=j: math.sin(a * math.pi / 2 / k), j / k)
                         for j in range(k + 1)], 32)
    return _obj('vfx_dome', bm)

def swirl(turns=1.5):
    """Twisted wind ribbon / tornado (aura, dash, grab wind). Spin it with CFrame each frame."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); segs, k = 64, 6
    _ring_strip(bm, uv, [(lambda i, a=j: .6 + .5 * a / k, lambda i, a=j: a / k * 3 + math.sin(i / 64 * 2 * math.pi * turns) * .4, j / k)
                         for j in range(k + 1)], segs)
    return _obj('vfx_swirl', bm)

def slash():
    """Crescent blade arc (half ring, thick middle). Rotate per swing; scroll texture along U."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); segs = 40
    def w(i): return .05 + .35 * math.sin(math.pi * i / segs)
    vs = []
    for i in range(segs + 1):
        a = math.pi * i / segs
        vs.append((bm.verts.new((math.cos(a) * 1.0, math.sin(a) * 1.0, 0)), bm.verts.new((math.cos(a) * (1 - w(i)), math.sin(a) * (1 - w(i)), 0))))
    for i in range(segs):
        f = bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
        for l, uvv in zip(f.loops, ((i / segs, 1), ((i + 1) / segs, 1), ((i + 1) / segs, 0), (i / segs, 0))):
            l[uv].uv = uvv
    return _obj('vfx_slash', bm)

def pillar():
    """Open cylinder: energy column / beam shell (grow Y, scroll texture V)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    _ring_strip(bm, uv, [(lambda i: 1, lambda i: 0, 0.0), (lambda i: 1, lambda i: 1, 1.0)], 32)
    return _obj('vfx_pillar', bm)

def spikes(n=9, seed=2):
    """Cluster of crystal/rock spikes erupting (ground skill). Each spike is part of one mesh."""
    rnd = random.Random(seed); bm = bmesh.new()
    for _ in range(n):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(.3, 1.2); L = rnd.uniform(1, 2.4)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=rnd.uniform(.15, .35), radius2=0, depth=L)
        from mathutils import Matrix, Vector
        tilt = Matrix.Rotation(rnd.uniform(.1, .5), 4, Vector((-math.sin(a), math.cos(a), 0)))
        bmesh.ops.transform(bm, matrix=Matrix.Translation((math.cos(a) * r, math.sin(a) * r, L / 2 * .8)) @ tilt, verts=res['verts'])
    return _obj('vfx_spikes', bm)

def _tube(bm, uv, path, radius, segs=8):
    """Tapered tube along a list of points; radius(t) 0..1; UV u around, v along (0 root -> 1 tip)."""
    from mathutils import Vector
    pts = [Vector(p) for p in path]; rings = []; a = None
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if a is None else (a - d * a.dot(d)).normalized()  # parallel transport: no twist
        b = d.cross(a); r = radius(k / (len(pts) - 1))
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * i / segs) + b * math.sin(2 * math.pi * i / segs)) * r)
                      for i in range(segs + 1)])
    for k in range(len(rings) - 1):
        for i in range(segs):
            f = bm.faces.new((rings[k][i], rings[k][i + 1], rings[k + 1][i + 1], rings[k + 1][i]))
            v0, v1 = k / (len(rings) - 1), (k + 1) / (len(rings) - 1)
            for l, q in zip(f.loops, ((i / segs, v0), ((i + 1) / segs, v0), ((i + 1) / segs, v1), (i / segs, v1))):
                l[uv].uv = q

def tendrils(n=7, seed=5):
    """Shadow tendrils bursting out of an ink pool: curved tapering horns that curl outward and up
    (Solo-Leveling 'Arise'). Black SmoothPlastic + thin Neon duplicate scaled 1.03 for the rim, grow Size.Y 0 -> 1."""
    rnd = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-.3, .3); r0 = rnd.uniform(.15, .55); L = rnd.uniform(1.6, 3.2)
        out = rnd.uniform(1.0, 2.0); hook = rnd.uniform(.3, .8); path = []
        for j in range(13):   # rises, leans outward, then the tip hooks back in like a claw
            t = j / 12; rr = r0 + out * math.sin(t * math.pi * .62) - hook * t ** 4
            path.append((math.cos(a + .35 * t) * rr, math.sin(a + .35 * t) * rr, L * math.sin(t * math.pi / 2) ** .9))
        w = rnd.uniform(.16, .3)
        _tube(bm, uv, path, lambda t, w=w: w * (1 - t) ** .9 + .005, 7)
    return _obj('vfx_tendrils', bm)

def ink_pillar(turns=1.2, seed=3):
    """Twisting column of shadow ink (soldier emerging / dark aura). Wobbly radius, narrow top; scroll texture V."""
    rnd = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new(); segs, k = 28, 14
    ph = [rnd.uniform(0, 6) for _ in range(3)]
    def rad(i, j):
        a = 2 * math.pi * i / segs; t = j / k
        return (1 - .55 * t) * (1 + .18 * math.sin(3 * a + ph[0] + t * 6 * turns) + .1 * math.sin(5 * a + ph[1] - t * 9))
    _ring_strip(bm, uv, [(lambda i, j=j: rad(i, j), lambda i, j=j: j / k * 4 + .15 * math.sin(2 * math.pi * i / segs * 2 + j), j / k)
                         for j in range(k + 1)], segs)
    return _obj('vfx_ink_pillar', bm)

ALL = dict(crown=crown, ring=ring, dome=dome, swirl=swirl, slash=slash, pillar=pillar, spikes=spikes,
           tendrils=tendrils, ink_pillar=ink_pillar)

if __name__ == '__main__':
    reset(); OUT = out_dir()
    names = [a for a in sys.argv[sys.argv.index('--') + 2:]] if '--' in sys.argv else []
    objs = []
    for i, n in enumerate(names or ALL):
        o = ALL[n](); export_fbx(o, os.path.join(OUT, f'{o.name}.fbx'))
        o.location.x = i * 3.5; objs.append(o)  # spread out only for the preview
    if os.environ.get('RBX_PREVIEW'):
        preview(os.path.join(OUT, 'vfx_meshes_preview'), views=((20, 25),), res=(1400, 400))
