# Mage hair v10, built the skill's way (fiche 04 "Mastermind" + Ominia note anime-hair.md, PyroDev method):
#   1. a continuous cap (calotte) fitted on the real R6 head (ray-cast), thin at the hairline, volume on top;
#   2. big low-poly locks with a TRIANGLE cross-section (left edge, ridge, right edge), roots buried in the cap,
#      middles lifted, tips sharp and varied; bangs first with gaps between them, side bangs slope down then back,
#      crown locks all grow from one point near the top-back, back spikes graded (up -> straight -> down to the nape);
#   3. painted atlas (make_hair_atlas.py): dark edges, lit plane + ridge light, one sheen streak, fibres.
# Coordinates: rig space (studs), head centre (0, 0, 2.5), front -Y, +X = screen-right in the front view.
# Azimuth th: 0 = front, +90 = +X side, 180 = back. Elevation ph: 0 = head centre height, 90 = top.
import bpy, bmesh, math, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

C = Vector((0, 0, 2.5))

def head_bvh(HEAD, ARM):
    # rest (bind) coordinates = the frame every attached part is modelled in; the evaluated mesh is posed (rotated)
    me = HEAD.data; M = ARM.matrix_world.inverted() @ HEAD.matrix_world
    vs = [M @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    return BVHTree.FromPolygons(vs, ps)

def d3(th, ph):
    t, p = math.radians(th), math.radians(ph)
    return Vector((math.sin(t) * math.cos(p), -math.cos(t) * math.cos(p), math.sin(p)))

class Head:
    def __init__(self, bvh): self.bvh = bvh; self.cache = {}
    def surf(self, th, ph):
        d = d3(th, ph); hit = self.bvh.ray_cast(C + d * 3.0, -d)
        if hit[0] is None: return C + d * 0.6, d
        n = (hit[1] * 0.45 + d * 0.55).normalized()          # blend with the radial direction: smooth flow over flat faces
        return hit[0], n

def lerp_keys(keys, x):
    x = ((x + 180) % 360) - 180
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= x <= b:
            t = (x - a) / (b - a); t = t * t * (3 - 2 * t); return va + (vb - va) * t
    return keys[-1][1]

# hairline: lowest elevation the cap reaches at each azimuth (front stays high: the bangs cover the forehead)
HAIRLINE = [(-180, -38), (-150, -34), (-110, -6), (-80, 18), (-55, 40), (-30, 48), (0, 50), (30, 48), (55, 40), (80, 18), (110, -6), (150, -34), (180, -38)]
def ph_min(th): return lerp_keys(HAIRLINE, th)
def cap_t(th, ph):                                          # cap thickness over the head: thin at the hairline, volume on top/back
    s = max(0.0, min(1.0, (ph - ph_min(th)) / (90 - ph_min(th))))
    back = max(0.0, -math.cos(math.radians(th)))
    side = abs(math.sin(math.radians(th)))
    return 0.04 + 0.13 * s ** 0.7 + 0.05 * back * s + 0.035 * side * s

def build_cap(head, name="HairCap"):
    NT, NP = 48, 14
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("SheetUV"); rows = []
    for j in range(NP + 2):                                 # row 0 = tuck ring on the skin, rows 1.. = outer surface
        row = []
        for i in range(NT + 1):
            th = 180 + 360 * i / NT                         # seam at the back, under the crown locks
            if j == 0:
                ph = ph_min(th) - 1.5; p, n = head.surf(th, ph); co = p + n * 0.004
            else:
                f = (j - 1) / NP; ph = ph_min(th) + (88 - ph_min(th)) * f ** 0.9
                p, n = head.surf(th, ph); co = p + n * cap_t(th, ph)
            row.append((bm.verts.new(co), (i / NT, max(0, j - 1) / NP)))
        rows.append(row)
    top = bm.verts.new(head.surf(0, 90)[0] + Vector((0, 0, cap_t(180, 90))))
    def U(x, y): return (0.51 + 0.48 * x, 0.01 + 0.98 * y)
    for j in range(NP + 1):
        for i in range(NT):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            f = bm.faces.new([a[0] for a in q])
            for l, a in zip(f.loops, q): l[uv].uv = U(*a[1])
    for i in range(NT):
        a, b = rows[-1][i], rows[-1][i + 1]; f = bm.faces.new([a[0], b[0], top])
        for l, (x, y) in zip(f.loops, (a[1], b[1], (a[1][0], 1.0))): l[uv].uv = U(x, y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

def bez(ctrl, t):
    """Bezier through (th, ph, off) controls, interpolated as 3D directions (no azimuth wrap-around, paths may
    cross the top of the head). Returns (th, ph, off)."""
    ds = [d3(c[0], c[1]) for c in ctrl]; os_ = [c[2] for c in ctrl]
    if len(ctrl) == 3: wts = [(1 - t) ** 2, 2 * (1 - t) * t, t * t]
    else: wts = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
    d = sum((dv * w for dv, w in zip(ds, wts)), Vector()).normalized(); off = sum(o * w for o, w in zip(os_, wts))
    ph = math.degrees(math.asin(max(-1, min(1, d.z)))); th = math.degrees(math.atan2(d.x, -d.y))
    return th, ph, off

def add_lock(bm, uv, head, ctrl, width, ridge=0.38, n=12, belly=0.3, curl=0.0, drop=None, var=0):
    """One lock. ctrl = (th, ph, off) controls; off is ABOVE the cap surface (root < 0 = buried).
    drop: optional Vector added to the tip part (free tips leave the head surface: gravity / spikes)."""
    P, Nn = [], []
    for i in range(n + 1):
        t = i / n; th, ph, off = bez(ctrl, t); p, nr = head.surf(th, ph)
        q = p + nr * (cap_t(th, max(ph, ph_min(th))) + off)
        if drop is not None: q = q + drop * (t ** 2)
        P.append(q); Nn.append(nr)
    rings = []
    for i in range(n + 1):
        T = (P[min(i + 1, n)] - P[max(i - 1, 0)]).normalized()
        S = T.cross(Nn[i]).normalized(); No = S.cross(T).normalized()
        t = i / n
        w = width * (0.62 + 0.38 * math.sin(min(t / belly, 1) * math.pi / 2)) * (1 - t) ** 0.75
        S = (S * math.cos(curl * t) + No * math.sin(curl * t)).normalized()   # optional twist toward the tip
        if i == n: rings.append([bm.verts.new(P[i])] * 3); continue
        h = ridge * w
        rings.append([bm.verts.new(P[i] - S * w / 2), bm.verts.new(P[i] + No * h), bm.verts.new(P[i] + S * w / 2)])
    def U(x, y): return (var / 6 + 0.005 + 0.157 * x, 0.01 + 0.98 * y)
    for i in range(n):
        a, b = rings[i], rings[i + 1]; v0, v1 = i / n, (i + 1) / n
        for (k0, k1, u0, u1) in ((0, 1, 0.0, 0.5), (1, 2, 0.5, 1.0), (2, 0, 1.0, 1.0)):
            if i + 1 == n:
                f = bm.faces.new([a[k0], a[k1], b[0]]); uvs = [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)]
            else:
                f = bm.faces.new([a[k0], a[k1], b[k1], b[k0]]); uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for l, c in zip(f.loops, uvs): l[uv].uv = U(*c)
    cap0 = bm.faces.new(rings[0][::-1])                      # close the buried root
    for l in cap0.loops: l[uv].uv = U(0.0, 0.0)

def build_locks(head, seed=11, name="HairLocks"):
    rr = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new("SheetUV")
    def L(ctrl, w, var=None, **k): add_lock(bm, uv, head, ctrl, w, var=(1 + rr.randrange(2)) if var is None else var, **k)
    # --- bangs first (front view carries the look): few broad locks swept toward +X, gaps between them,
    #     one lock between the eyes, tips at brow / upper-lid height (eyes at ph ~ 0, brows ~ 11)
    for th0, th1, ph1, w in ((-40, -45, 14, .36), (-19, -15, 1, .38), (0, 7, -8, .33), (17, 27, -1, .38), (36, 49, 11, .35)):
        L([(th0 - 6, 70, -.05), (th0, 52, .08), (th1 - 2, 26, .06), (th1, ph1, .03)], w, ridge=.34, n=12)
    for th0, th1, ph1, w in ((-28, -31, 26, .27), (9, 17, 22, .27)):            # second, shorter fringe layer on top
        L([(th0, 74, -.04), (th0, 56, .12), (th1, 36, .1)], w, ridge=.32, n=8)
    # --- side bangs: slope down past the temple, then turn toward the back
    for sg in (1, -1):
        for th0, th1, ph1, w in ((56, 70, -12, .36), (70, 88, -22, .37), (86, 106, -26, .37), (102, 124, -26, .36)):
            L([(sg * (th0 - 8), 64, -.05), (sg * th0, 38, .07), (sg * (th1 - 6), 6, .05), (sg * th1, ph1, .02)], w, ridge=.32, n=11)
    # --- crown: every lock grows from one point near the top-back and flows down over the cap
    def wrap(x): return ((x + 180) % 360) - 180
    for k in range(17):
        th1 = wrap(-170 + 340 * k / 16 + rr.uniform(-5, 5))
        fr = abs(th1)
        ph1 = rr.uniform(46, 52) if fr < 50 else (rr.uniform(22, 30) if fr < 120 else rr.uniform(8, 16))
        mph = 86 if fr < 60 else (78 if fr < 120 else 64)          # back locks don't loop over the top
        L([(180, 60, -.08), (th1, mph, .09), (th1, (72 + ph1) / 2, .07), (th1, ph1, .015)], rr.uniform(.5, .58),
          ridge=.28, n=13, belly=.22, var=0)                                      # crown: sheen strip -> "angel ring"
    for sg in (1, -1):                                         # temples: fill between the outer bang and the side bang
        L([(sg * 44, 70, -.05), (sg * 48, 46, .08), (sg * 52, 16, .04)], .34, ridge=.32, n=9)
        L([(sg * 112, 46, -.05), (sg * 114, 14, .07), (sg * 118, -20, .03)], .38, ridge=.3, n=9)
        for th0, ph1 in ((64, -4), (80, -10), (96, -14)):    # second side layer, offset into the gaps of the first
            L([(sg * (th0 - 4), 60, -.05), (sg * th0, 34, .1), (sg * (th0 + 8), ph1, .06)], .46, ridge=.3, n=9)
    for sg in (1, -1):                                         # under the crown root (magenta check)
        L([(180, 62, -.06), (180 + sg * 16, 58, .08), (180 + sg * 34, 34, .05)], .5, ridge=.28, n=9, var=0)
    # --- back, two layers that obey gravity (no crown of triangles): a middle layer, then the nape points
    for th in range(122, 239, 19):
        t2 = th + rr.uniform(-6, 6)
        L([(th, 46, -.05), (th, 24, .08), (t2, 2, .07), (t2, -14 - rr.uniform(0, 6), .05)], .47, ridge=.3, n=11, drop=Vector((0, .03, 0)))
    for k, th in enumerate(range(126, 235, 13)):
        t2 = th + rr.uniform(-4, 4)
        L([(th, 12, -.05), (th, -6, .06), (t2, -24, .04), (t2, -36 - 8 * (k % 2) - rr.uniform(0, 4), .025)], rr.uniform(.38, .44), ridge=.3, n=11)
    for sg in (1, -1):                                         # one flicked-out tip on each back corner (messy cut)
        L([(sg * 128, 20, -.05), (sg * 132, 0, .07), (sg * 136, -16, .08)], .3, ridge=.32, n=8, drop=Vector((sg * .08, .04, .03)))
    # --- one small cowlick at the crown, curling back
    L([(176, 84, -.05), (182, 80, .12), (196, 66, .17)], .36, ridge=.32, n=8, drop=Vector((0, .05, 0)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False                  # low-poly flat planes read as painted clumps
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
