# Swordswoman hair (crimson-knight v10): blonde chin-length bob, built the skill way (fiche 04 + Ominia anime-hair.md, PyroDev method):
#   1. a continuous cap (calotte) fitted on the real R6 head (ray-cast), thin at the hairline, volume on top;
#   2. v2 (user's hair video): few THICK locks with a round / oval cross-section (tubes), smooth shaded, tapered to a
#      point, roots buried in the cap; bangs with gaps between them and tips hooked inward, bob sides and back that
#      turn under at the chin / nape, crown locks fanned from the part on top;
#   3. painted atlas (paint_hair.py): the tube unwrap is shaded round (lit outer face, dark inner face), with dark
#      strand lines along each lock, a soft sheen band, and the cap carries strand lines converging on the crown.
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
    return 0.03 + 0.06 * s ** 0.7 + 0.03 * back * s + 0.02 * side * s      # thin: the thick locks give the volume (v2)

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


def add_tube(bm, uv, head, ctrl, width, thick, n=12, nr=10, belly=0.3, drop=None, var=0, sink=0.35):
    """One thick lock (video method): oval tube along the path, width across the head surface, thickness outward,
    sunk a little into the cap, tapered to a single tip vertex; root ring closed. UV: U = around the tube
    (0.25 = outer face, 0.75 = face against the head), V = root .. tip."""
    P, Nn = [], []
    for i in range(n + 1):
        t = i / n; th, ph, off = bez(ctrl, t); p, nr_ = head.surf(th, ph)
        q = p + nr_ * (cap_t(th, max(ph, ph_min(th))) + off)
        if drop is not None: q = q + drop * (t ** 2)
        P.append(q); Nn.append(nr_)
    rings = []
    for i in range(n + 1):
        t = i / n
        if i == n: rings.append(bm.verts.new(P[i])); continue
        T = (P[i + 1] - P[max(i - 1, 0)]).normalized()
        S = T.cross(Nn[i]).normalized(); No = S.cross(T).normalized()
        k = (0.72 + 0.28 * math.sin(min(t / belly, 1) * math.pi / 2)) * (1 - t) ** 0.65
        w, h = width * k, thick * k
        c = P[i] + No * h * (0.5 - sink)
        rings.append([bm.verts.new(c + S * (math.cos(2 * math.pi * j / nr) * w / 2) + No * (math.sin(2 * math.pi * j / nr) * h / 2))
                      for j in range(nr)])
    def U(x, y): return (var / 6 + 0.005 + 0.157 * x, 0.01 + 0.98 * y)
    for i in range(n):
        a, b = rings[i], rings[i + 1]; v0, v1 = i / n, (i + 1) / n
        for j in range(nr):
            u0, u1 = j / nr, (j + 1) / nr; j1 = (j + 1) % nr
            if i + 1 == n:
                f = bm.faces.new([a[j], a[j1], b]); uvs = [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)]
            else:
                f = bm.faces.new([a[j], a[j1], b[j1], b[j]]); uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for l, c_ in zip(f.loops, uvs): l[uv].uv = U(*c_)
    f = bm.faces.new(rings[0][::-1])
    for l in f.loops: l[uv].uv = U(0.75, 0.0)

def build_locks(head, seed=31, name="HairLocks"):
    """Blonde bob, video method: thick round locks. Bangs to the brows with gaps, tips hooked toward the middle;
    the sides fall past the cheeks and turn under at the chin; rounded back turning under at the nape; crown fanned
    from a part a little to her right (th -16)."""
    rr = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new("SheetUV")
    PART = -16
    def L(ctrl, w, h, var=None, **k): add_tube(bm, uv, head, ctrl, w, h, var=(1 + rr.randrange(2)) if var is None else var, **k)
    # the top is the smooth cap itself (video): no crown locks, only its painted strand lines converging on the crown
    # roots go 0.14 under the cap surface: a thick tube's upper half would otherwise poke out of the cap (spiky top)
    # --- back: 6 wide rounded bob locks to the nape, tips turned in (toward the neck = -y)
    for th in range(135, 226, 18):
        t2 = th + rr.uniform(-3, 3)
        L([(th, 82, -.14), (th, 30, .07), (t2, -12, .08), (t2 + rr.uniform(-6, 6), -30 - rr.uniform(0, 6), .02)], .5, .2, n=12,
          belly=.3, drop=Vector((0, -.12, .05)))                    # bob ends turned under toward the neck
    # --- sides: 3 wide locks each side, past the cheeks, turned under at the chin
    for sg in (1, -1):
        for th0, ph1, w in ((72, -36, .42), (94, -40, .46), (116, -38, .46)):
            L([(sg * (th0 - 10), 82, -.14), (sg * th0, 44, .04), (sg * (th0 + 2), -12, .06), (sg * (th0 - 6), ph1, .03)],
              w, .2, n=13, belly=.3, drop=Vector((-sg * .08, -.02, .03)))
        # temple lock: a hook curving in toward the face (video's side claws)
        L([(sg * 44, 74, -.12), (sg * 54, 44, .05), (sg * 58, 10, .05), (sg * 49, -16, .02)], .3, .17, n=12, belly=.3)
    # --- bangs: 4 thick locks with gaps (the forehead shows between the tips), hooked toward the middle of the face
    for th1, ph1, w in ((-33, 14, .25), (-11, 7, .26), (11, 7, .26), (33, 14, .25)):
        sg = 1 if th1 > 0 else -1                                  # C-curve (video's claws): out, then the tip back in
        L([(PART, 84, -.12), (th1 * 0.7, 64, .05), (th1 + sg * 12, 36, .07), (th1 - sg * 9, ph1, .02)],
          w, .16, n=12, belly=.3)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
