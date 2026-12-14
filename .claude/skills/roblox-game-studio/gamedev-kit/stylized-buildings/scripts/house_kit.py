"""house_kit.py - tested building blocks for stylised houses by headless Blender script (stylized-buildings skill).
Import from a build script:  sys.path.insert(0, r"path/to/stylized-buildings/scripts"); import house_kit as hk
Self-test:  blender -b --factory-startup -P house_kit.py -- --selftest   (prints the gate numbers; nothing is saved)

What is in here and why (each came from a failed critic round on a real house build and from research on stylised
house craft):
- inset_hip_roof(): rings INSET by equal distance (never scaled) -> a real ridge along the long axis, plump hips, no dome.
- arch_prism() + boolean_union(): a raised arched gable is its own solid, unioned in. Never lift roof vertices (fin / V / fold).
- euler_curl() + sweep(): an eave curl whose curvature starts at 0, so it leaves the straight eave with no kink (stuck-on look).
- ring_slab(): a frame with a real hole, so the layer behind it (glass, planks) is visible, not buried.
- buried_fraction(): gate for layered parts (a part >10 % inside its neighbour counts as missing).
- smoothness(): p95 / max angle between adjacent face normals on a big smooth surface (gate p95 <= 10, max <= 18 deg).
All units are studs (Blender units), +Z up, front -Y.
"""
import bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


# ---------- profiles ----------
def catmull(pts, per=12):
    """dense Catmull-Rom through 2D points (open ends)."""
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = [Vector(x) for x in P[i - 1:i + 3]]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(Vector(pts[-1])); return out
def resample(poly, n):
    L = [0.0]
    for a, b in zip(poly, poly[1:]): L.append(L[-1] + (b - a).length)
    out, j = [], 0
    for i in range(n):
        s = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s: j += 1
        f = (s - L[j]) / max(1e-9, L[j + 1] - L[j]); out.append(poly[j].lerp(poly[j + 1], f))
    return [(p.x, p.y) for p in out]


# ---------- shapes ----------
def rrect(hx, hy, r, z, nc=12, cx=0.0, cy=0.0):
    """rounded rectangle ring, CCW, 4*(nc+1) points (same count for any r, so rings loft)."""
    r = max(min(r, hx - 1e-4, hy - 1e-4), 1e-4); pts = []
    for qx, qy, a0 in ((hx - r, -hy + r, -90), (hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180)):
        for k in range(nc + 1):
            a = math.radians(a0 + 90 * k / nc); pts.append(Vector((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a), z)))
    return pts
def loft(bm, rings, cap_first=True, cap_last=True):
    vs = [[bm.verts.new(p) for p in r] for r in rings]; n = len(vs[0]); fs = []
    for i in range(len(vs) - 1):
        for k in range(n): fs.append(bm.faces.new((vs[i][k], vs[i][(k + 1) % n], vs[i + 1][(k + 1) % n], vs[i + 1][k])))
    if cap_first: fs.append(bm.faces.new(vs[0][::-1]))
    if cap_last: fs.append(bm.faces.new(vs[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=fs); return fs


def inset_hip_roof(bm, hx, hy, z_eave, profile, rings=24, nc=12, r0=0.8, r_grow=0.55, cx=0.0, cy=0.0, under=None):
    """Hip roof as a closed solid. profile = [(inset d, height h), ...] from the eave tip (0,0) to the top (last d <= min(hx,hy) - ridge r).
    The ridge runs along the LONG axis automatically (length 2*(long-short) + 2*ridge radius). Corner radius grows with inset ->
    plump hips and a stadium-shaped top. Make the profile's slope ~0 at the top (smooth ridge). under = [(inset, dz)] rings that
    close the solid underneath (eave thickness), e.g. [(0.0, -0.6), (1.6, -0.6)]. Measured (researcher, Blender 5.2.2): 24 rings,
    nc 12 -> max adjacent normal angle 14.5 deg, p95 8.4 deg."""
    prof = resample(catmull(profile), rings)
    rs = [rrect(hx - d, hy - d, r0 + r_grow * d, z_eave + h, nc, cx, cy) for d, h in prof]
    if under:   # underside rings go first (from inside the wall line out to the eave tip)
        rs = [rrect(hx - d, hy - d, r0 + r_grow * d, z_eave + h, nc, cx, cy) for d, h in under[::-1]] + rs
    fs = loft(bm, rs)
    bmesh.ops.remove_doubles(bm, verts=list({v for f in fs for v in f.verts}), dist=1e-3)   # weld the stadium top (unwelded: min face 0.00012)
    return [f for f in fs if f.is_valid]


def arch_profile(w, z0, z_top, n=16):
    r = w / 2; spring = z_top - r
    return [(-r, z0), (r, z0), (r, spring)] + [(r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n)) for k in range(1, n)] + [(-r, spring)]
def arch_prism(bm, w, z0, z_top, y0, y1, x=0.0, n=16):
    """arched gable solid running along y from y0 (front) to y1 (back). Union it into the roof (boolean_union)."""
    prof = arch_profile(w, z0, z_top, n)
    a = [bm.verts.new((x + px, y0, pz)) for px, pz in prof]; c = [bm.verts.new((x + px, y1, pz)) for px, pz in prof]; m = len(prof); fs = []
    for i in range(m): fs.append(bm.faces.new((a[i], a[(i + 1) % m], c[(i + 1) % m], c[i])))
    fs.append(bm.faces.new(a[::-1])); fs.append(bm.faces.new(c))
    bmesh.ops.recalc_face_normals(bm, faces=fs); return fs


def boolean_union(obj_a, obj_b, solver="EXACT"):
    """apply a UNION of obj_b into obj_a (both bpy objects); returns non-manifold edge count of the result. Measured 0 for roof+arch."""
    import bpy
    md = obj_a.modifiers.new("union", "BOOLEAN"); md.operation = "UNION"; md.object = obj_b; md.solver = solver
    bpy.context.view_layer.objects.active = obj_a
    for o in bpy.context.view_layer.objects: o.select_set(o is obj_a)
    bpy.ops.object.modifier_apply(modifier=md.name)
    b = bmesh.new(); b.from_mesh(obj_a.data); nm = sum(1 for e in b.edges if len(e.link_faces) != 2); b.free(); return nm


# ---------- curls ----------
def euler_curl(turns, L, n=120):
    """2D centre-line (u along the eave, v rolling) with heading theta(s) = k s^2 / 2: curvature 0 at the start -> no kink where it
    leaves the straight eave. Tested: 1.1 turns over L 8 -> end radius 0.58, min coil gap 0.63; 0.75 turn over L 6 -> gap 0.49.
    Keep the swept thickness <= 0.6 x the coil gap so turns never touch."""
    Th = 2 * math.pi * turns; k1 = 2 * Th / (L * L); pts = [(0.0, 0.0)]; ds = L / n
    for i in range(1, n + 1):
        s = L * i / n; th = k1 * s * s / 2; pts.append((pts[-1][0] + math.cos(th) * ds, pts[-1][1] + math.sin(th) * ds))
    return pts
def sweep(bm, path, section, scale_end=0.4, cap=True):
    """sweep a closed 2D section [(x, y)] along a 3D path with parallel-transport frames (no flips = no crack), scaling to scale_end."""
    rs, u = [], None
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if u is None:
            u = t.cross(Vector((0, 0, 1))); u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0))
        else:
            u = (u - t * u.dot(t)).normalized()
        w = t.cross(u).normalized(); sc = 1 + (scale_end - 1) * i / (len(path) - 1)
        rs.append([p + (u * x + w * y) * sc for x, y in section])
    return loft(bm, rs, cap, cap)


# ---------- layered parts ----------
def ring_slab(bm, outer, inner, c, ux, uy, n, d0, d1):
    """a frame with a REAL hole (outer/inner outlines with the same point count), from d0 to d1 along n."""
    rs = [[c + ux * x + uy * y + n * d for x, y in poly] for poly, d in ((outer, d0), (outer, d1), (inner, d1), (inner, d0))]
    vs = [[bm.verts.new(p) for p in r] for r in rs]; m = len(outer); fs = []
    for i in range(4):
        a, b = vs[i], vs[(i + 1) % 4]
        for k in range(m): fs.append(bm.faces.new((a[k], a[(k + 1) % m], b[(k + 1) % m], b[k])))
    bmesh.ops.recalc_face_normals(bm, faces=fs); return fs


def buried_fraction(part_faces, neighbour_bm, samples=400):
    """share of the part's face centres that lie INSIDE the neighbour solid (ray parity along +X). Gate: < 0.10 for visible parts."""
    bvh = BVHTree.FromBMesh(neighbour_bm); pts = [f.calc_center_median() for f in part_faces][:samples]
    inside = 0
    for p in pts:
        o, hits = p.copy(), 0
        for _ in range(64):
            h = bvh.ray_cast(o + Vector((1e-4, 0, 0)), Vector((1, 0, 0)))
            if h[0] is None: break
            hits += 1; o = h[0]
        inside += hits % 2
    return inside / max(1, len(pts))


def smoothness(faces):
    """(p95, max) angle in degrees between adjacent face normals on a surface. Gate: p95 <= 10, max <= 18."""
    fs = set(faces); ang = []
    for f in fs:
        f.normal_update()
    for e in {e for f in fs for e in f.edges}:
        lf = [f for f in e.link_faces if f in fs]
        if len(lf) == 2: ang.append(math.degrees(lf[0].normal.angle(lf[1].normal)))
    ang.sort()
    return (ang[int(0.95 * (len(ang) - 1))], ang[-1]) if ang else (0.0, 0.0)


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        prof = [(0.0, 0.0), (0.6, 0.55), (1.5, 1.7), (3.0, 3.4), (5.0, 5.3), (7.0, 6.7), (8.0, 7.35), (8.5, 7.55), (8.75, 7.6)]
        bm = bmesh.new(); fs = inset_hip_roof(bm, 9.0, 11.0, 0.0, prof, under=[(0.0, -0.6), (1.6, -0.6)])
        top = [v.co for v in bm.verts if v.co.z > 7.59]
        print("roof tris", sum(len(f.verts) - 2 for f in bm.faces), "ridge length %.2f (expect ~%.2f)" % (max(p.y for p in top) - min(p.y for p in top), 2 * (11 - 9) + 0.5))
        print("smoothness p95/max deg %.1f / %.1f" % smoothness([f for f in bm.faces if f.normal.z > 0.2]))
        me = bpy.data.meshes.new("roof"); bm.to_mesh(me); roof = bpy.data.objects.new("roof", me); bpy.context.scene.collection.objects.link(roof)
        gb = bmesh.new(); arch_prism(gb, 7.0, 2.0, 9.6, -11.6, -2.0); mg = bpy.data.meshes.new("g"); gb.to_mesh(mg)
        gable = bpy.data.objects.new("gable", mg); bpy.context.scene.collection.objects.link(gable)
        print("union non-manifold edges", boolean_union(roof, gable))
        c = euler_curl(1.1, 8.0); cb = bmesh.new()
        sweep(cb, [Vector((x, 0, y)) for x, y in c[::3]], [(0.15 * math.cos(a), 0.15 * math.sin(a)) for a in [2 * math.pi * k / 10 for k in range(10)]])
        print("curl ok, verts", len(cb.verts))
        wall = bmesh.new(); loft(wall, [rrect(3, 0.5, 0.1, 0), rrect(3, 0.5, 0.1, 4)])
        pl = bmesh.new(); pf = loft(pl, [rrect(0.5, 0.05, 0.02, 1), rrect(0.5, 0.05, 0.02, 3)])
        print("buried plank inside wall: %.2f (expect ~1.0)" % buried_fraction(pf, wall))
        print("SELFTEST done")
