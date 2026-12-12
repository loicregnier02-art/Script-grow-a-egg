# Swordswoman hair (crimson-knight v10): blonde chin-length bob, built the skill way (fiche 04 + Ominia anime-hair.md, PyroDev method):
#   1. a continuous cap (calotte) fitted on the real R6 head (ray-cast), thin at the hairline, volume on top;
#   2. big low-poly locks with a flat TRIANGLE cross-section (left edge, ridge, right edge), roots buried in the cap;
#      bangs first, then the long straight sides to the chin, crown locks fanned from the part, rounded back to the nape;
#   3. painted atlas (paint_hair.py): dark edges, lit plane + ridge light, one sheen streak, fibres.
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


def build_locks(head, seed=31, name="HairLocks"):
    """v10 swordswoman cut (photo): straight blonde bob to the chin, side-swept bangs to the brows (parted a little to
    her right), the sides fall straight past the cheeks and turn in under the jaw line, smooth rounded back to the nape."""
    rr = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new("SheetUV")
    def L(ctrl, w, var=None, **k): add_lock(bm, uv, head, ctrl, w, var=(1 + rr.randrange(2)) if var is None else var, **k)
    # --- bangs: 6 flat locks, swept from the part (th -18) toward her left, tips at brow height (ph ~ 10..16)
    for th0, th1, ph1, w in ((-40, -50, 14, .32), (-26, -30, 8, .34), (-12, -6, 6, .34), (2, 12, 8, .34),
                             (16, 28, 10, .33), (30, 44, 14, .32)):
        L([(-18, 80, -.05), (th0, 60, .08), (th1 - 3, 32, .06), (th1, ph1, .02)], w, ridge=.26, n=12)
    for th0, th1, ph1, w in ((-22, -24, 22, .26), (6, 14, 20, .26), (24, 34, 24, .25)):   # thin second fringe layer
        L([(-18, 82, -.04), (th0, 62, .1), (th1, 34, .08)], w, ridge=.24, n=8)
    # --- sides: long straight locks down to the chin (ph -36..-42), fuller low, tips turned in
    for sg in (1, -1):
        for th0, th1, ph1, w in ((54, 60, -34, .30), (66, 72, -40, .34), (80, 86, -42, .36), (94, 100, -42, .36),
                                 (108, 114, -40, .36), (122, 126, -38, .36)):
            L([(sg * (th0 - 10), 72, -.05), (sg * th0, 40, .05), (sg * th1, -14, .1), (sg * (th1 - 3), ph1, .02)], w,
              ridge=.24, n=13, belly=.25)
    # --- crown: locks from the part / top, fanned all round, so no cap shows from above
    def wrap(x): return ((x + 180) % 360) - 180
    for k in range(16):
        th1 = wrap(-170 + 340 * k / 15 + rr.uniform(-4, 4)); fr = abs(th1)
        if fr < 45: continue                                    # the bangs cover the front
        ph1 = rr.uniform(10, 18) if fr < 120 else rr.uniform(0, 8)
        L([(-18, 84, -.08), (th1, 76, .08), (th1, (70 + ph1) / 2, .07), (th1, ph1, .03)], rr.uniform(.5, .56),
          ridge=.24, n=13, belly=.22, var=0)
    # --- back: rounded bob, layered, ends at the nape (ph -30..-36), tips turned in
    for th in range(130, 231, 13):
        t2 = th + rr.uniform(-3, 3)
        L([(th, 50, -.05), (th, 20, .08), (t2, -14, .1), (t2, -30 - rr.uniform(0, 5), .02)], .46, ridge=.24, n=12, belly=.25)
    for th in range(136, 226, 15):
        L([(th, 30, -.05), (th, 0, .06), (th + rr.uniform(-3, 3), -26, .04)], .4, ridge=.24, n=9)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
