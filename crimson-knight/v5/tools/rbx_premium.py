"""rbx_premium (v2): premium cloth / hood / hair generators for R6, built ON the real R6 base (assets/r6_base.glb).

Rewrite of the premium generators of the "rell-seas-tools-final" package (premium_coat / hood / hair_premium /
_premium_panel_mesh), after running them in Blender and inspecting the renders. Problems that were fixed:
  * _premium_panel_mesh added the y offset twice (origin.y + y_front) -> coat tails / lapels floated 1.3 stud away
  * hood rim was a Curve object -> Character.build crashed ('Curve' has no attribute 'attributes'); the rim also
    ignored the real opening and floated above the head
  * hood = plain sphere, no peak, no drape on the shoulders, separate lining shell that z-fights
  * hair locks spread over 360 deg and pointed up/back (cat ears), cloth material on the hair
  * the example used ch.body() boxes instead of the R6 base mesh
What this module does instead:
  * every garment is generated in WORLD space around the measured R6 parts with a clearance margin, with
    sculpted folds that only push OUTWARD (cloth never enters the body), varying amplitude (tighter at the
    top, deep at the hem), fewer folds on the side seams
  * lining = the inner side of the same shell (solidify material offset) -> no z-fighting
  * long coat skirt split into two halves rigged to each Leg (front opening + back vent): no leg/skirt
    clipping in walk cycles (R6 legs rotate around the hip axis)
  * hood: shell around the head with an oval face opening, a soft peak, a cowl resting on the shoulders,
    and a rolled rim swept exactly along the opening edge (mesh, not a Curve)
  * hair: locks "walk" over a scalp surface fitted to the R6 head (rounded cylinder), so they hug the head
    and only leave it at the tips; lens cross-section, tapered, 'grad' attribute for toon(grad='attr')
  * check_fit(): measures penetration of every garment into the R6 body, at rest and in walk/kneel poses

Coordinates (kit convention): character faces -Y, its LEFT is +X, up +Z, ground z=0, 1 unit = 1 stud.
"""
import bpy, bmesh, math, random, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from rbx_blender import assign, _link

# measured on assets/r6_base.glb (after base_body() turns it to face -Y)
HEAD_C = Vector((0.0, 0.0, 4.517)); HEAD_R = 0.60; HEAD_H = 0.60
LEG_B = 0.516; LEG_CY = -0.009


def _s01(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


class Loop:
    """Superellipse cross-section x = a|sin t|^(2/n), y = -b|cos t|^(2/n) (front = -Y), arc-length parametrised.
    s runs counter-clockwise seen from above: 0 = front centre, total/4 ~ left side (+X), total/2 = back centre."""

    def __init__(self, a, b, n=6.0, cx=0.0, cy=0.0, m=720):
        self.cx, self.cy = cx, cy; pts = []
        for i in range(m + 1):
            th = 2 * math.pi * i / m; s, c = math.sin(th), math.cos(th)
            pts.append((a * math.copysign(abs(s) ** (2 / n), s), -b * math.copysign(abs(c) ** (2 / n), c)))
        L = [0.0]
        for i in range(1, len(pts)):
            L.append(L[-1] + math.dist(pts[i], pts[i - 1]))
        self.p, self.L, self.total = pts, L, L[-1]

    def at(self, s):
        """(point, outward unit normal) at arc length s."""
        s %= self.total; L = self.L; lo, hi = 0, len(L) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if L[mid] <= s:
                lo = mid
            else:
                hi = mid
        t = (s - L[lo]) / max(1e-9, L[hi] - L[lo]); (x0, y0), (x1, y1) = self.p[lo], self.p[hi]
        dx, dy = x1 - x0, y1 - y0; d = math.hypot(dx, dy) or 1.0
        return Vector((x0 + dx * t + self.cx, y0 + dy * t + self.cy, 0)), Vector((dy / d, -dx / d, 0))

    def s_of_x(self, x):
        """Arc length from the front centre to where the profile reaches |x| (front-left quadrant)."""
        if x <= 0:
            return 0.0
        for i in range(len(self.p) // 4 + 1):
            if self.p[i][0] >= x:
                return self.L[i]
        return self.total / 4


def _surface(name, rows, mats, closed=False, thickness=0.05, outward=None, smooth=True, pole=None):
    """Quad surface from rows (list along v of lists along u of Vectors). Thickness is added OUTWARD (away from the
    body) with a Solidify; with 2 materials [cloth, lining] the inner side (seen through openings) is the lining and the
    outer side mats[1] (Solidify offset=+1 moves the original faces outward: they keep slot 0 = cloth, the new
    inner faces get slot 1 = lining). outward(centre) -> vector used to orient the normals away from the body."""
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in row] for row in rows]; nu = len(rows[0])
    for j in range(len(rows) - 1):
        for i in range(nu if closed else nu - 1):
            i2 = (i + 1) % nu
            bm.faces.new((vs[j][i], vs[j][i2], vs[j + 1][i2], vs[j + 1][i]))
    if pole is not None:  # close the first row (e.g. shoulder cap) with a fan around a pole vertex
        pv = bm.verts.new(pole)
        for i in range(nu if closed else nu - 1):
            bm.faces.new((pv, vs[0][(i + 1) % nu], vs[0][i]))
    bm.normal_update()
    if outward:
        score = sum(f.normal.dot(outward(f.calc_center_median())) for f in bm.faces)
        if score < 0:
            for f in bm.faces:
                f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    assign(o, mats[0])
    for m in mats[1:]:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    if thickness:
        sol = o.modifiers.new('cloth_thickness', 'SOLIDIFY'); sol.thickness = thickness; sol.offset = 1.0
        sol.use_even_offset = False  # even offset spikes on tight folds (neck hole)
        if len(mats) > 1:
            sol.material_offset = 1; sol.material_offset_rim = 0  # inner side -> lining, outer + edges -> cloth
    return o


def _mats(mat, lining):
    return [mat, lining] if lining else [mat]


class _Folds:
    """Hanging-cloth fold field: a few broad waves of varied frequency/phase that drift down the garment.
    value(phi, v) in 0..1 (0 = valley, 1 = ridge); ridges rounder than valleys."""

    def __init__(self, folds, seed):
        r = random.Random(seed)
        self.w = [(folds * r.uniform(.8, 1.25), r.uniform(0, 6.283), r.uniform(.55, 1.0), r.uniform(-1.6, 1.6))
                  for _ in range(3)] + [(folds * 2.1, r.uniform(0, 6.283), .22, r.uniform(-3, 3))]
        self.sw = sum(w for _, _, w, _ in self.w)

    def value(self, phi, v):
        f = sum(w * math.sin(k * phi + ph + dr * v) for k, ph, w, dr in self.w) / self.sw
        f = math.copysign(abs(f) ** 0.75, f)
        return 0.5 + 0.5 * f


# ------------------------------------------------------------------ coat
def coat_torso(name, mat, lining=None, bottom=1.92, margin=0.07, hem_margin=0.12, opening=(0.34, 0.40),
               neck=(0.70, 0.62), folds=7, amp=0.018, seed=3, nu=56, nv=14, thickness=0.05):
    """Upper coat around the R6 Torso (x +-1, y +-0.5, z 2..4): open front (opening = half-gap x at bottom/top),
    shoulder yoke closing over the top of the torso down to a neck hole (neck = half sizes), slight flare at the
    hem, soft vertical drape folds. Register on 'Torso'."""
    F = _Folds(folds, seed); rows = []
    zt = 4.0 + margin
    nside = nv; nyoke = 5
    for j in range(nside + nyoke + 1):
        if j <= nside:
            v = j / nside  # 0 = hem, 1 = shoulder line
            z = bottom + (zt - bottom) * v
            m = hem_margin + (margin - hem_margin) * _s01(v * 1.6)
            a, b, n = 1.0 + m, 0.5 + m, 14.0
            yk = 0.0
        else:
            yk = (j - nside) / nyoke  # 0 = shoulder line, 1 = neck hole
            e = math.sin(yk * math.pi / 2)
            a = (1.0 + margin) + (neck[0] - 1.0 - margin) * e
            b = (0.5 + margin) + (neck[1] - 0.5 - margin) * e
            n = 14.0 - 10.0 * e
            z = zt + 0.03 * math.sin(yk * math.pi) + 0.015 * yk
            v = 1.0
        loop = Loop(a, b, n)
        ex = opening[0] + (opening[1] - opening[0]) * min(1.0, v)
        ex = min(ex, a * 0.98)
        s0 = loop.s_of_x(ex); s1 = loop.total - s0
        row = []
        for i in range(nu + 1):
            s = s0 + (s1 - s0) * i / nu; p, nrm = loop.at(s)
            if j <= nside:
                phi = 2 * math.pi * s / loop.total
                env = (1 - v) ** 1.3 * (0.45 + 0.55 * abs(nrm.y))  # folds fade toward the chest/shoulders
                p += nrm * amp * env * F.value(phi, v) * 2
            row.append(Vector((p.x, p.y, z)))
        rows.append(row)
    return _surface(name, rows, _mats(mat, lining), thickness=thickness,
                    outward=lambda c: Vector((c.x, c.y * 2, 0)))


def lapels(name, mat, opening=(0.34, 0.40), bottom=2.05, top=4.07, margin=0.07, coat_thick=0.05,
           width=(0.07, 0.24), roll=0.07, nu=4, nv=14, thickness=0.035):
    """Rolled lapels along the open front edges of coat_torso: wider at the chest, rolled at the top inner edge,
    lying on the coat front. Returns [left, right]. Register on 'Torso'."""
    out = []
    y0 = -(0.5 + margin + coat_thick)
    for side in (1, -1):
        rows = []
        for j in range(nv + 1):
            v = j / nv  # 0 bottom -> 1 top
            z = bottom + (top - bottom) * v
            ex = opening[0] + (opening[1] - opening[0]) * v
            w = width[0] + (width[1] - width[0]) * _s01((v - 0.15) / 0.65) - 0.08 * _s01((v - 0.9) / 0.1)
            row = []
            for i in range(nu + 1):
                u = i / nu  # 0 = inner (opening) edge, 1 = outer edge
                x = side * (ex - 0.012 + w * u)
                lift = 0.012 + roll * (1 - u) ** 1.5 * _s01((v - 0.2) / 0.7)
                y = y0 - lift
                zz = z
                if v > 0.92:  # wrap over the shoulder line toward the neck
                    t = (v - 0.92) / 0.08; y = y + (0.18 * t); zz = z + 0.03 * t
                row.append(Vector((x, y, zz)))
            rows.append(row)
        o = _surface(f'{name}_{"L" if side > 0 else "R"}', rows, [mat], thickness=thickness,
                     outward=lambda c: Vector((0, -1, 0)))
        out.append(o)
    return out


def coat_skirt(name, mat, lining=None, top=2.12, hem=0.30, margin=0.06, flare=0.36, opening=(0.10, 0.46),
               vent=0.16, vent_from=0.45, folds=12, amp=(0.004, 0.085), back_drop=0.10, seed=7, nu=34, nv=20,
               thickness=0.05, split=True, tatter=0.0, tatter_n=9):
    """tatter > 0: torn hem, pointed strips of up to `tatter` studs (tatter_n strips per turn).
    Long coat skirt around the R6 legs (each leg x 0..1, y +-0.516, z 0..2) from `top` down to `hem`.
    Superellipse section that is boxy at the waist and rounds/flares toward the hem, front opening that widens
    downward, back vent, sculpted folds deepening toward the hem, back slightly longer.
    split=True -> {'Left Leg': half, 'Right Leg': half}: each half is welded to its leg so the coat follows the leg
    swing instead of being pierced by it. split=False -> {'Torso': one piece}."""
    F = _Folds(folds, seed); out = {}
    sides = (1, -1) if split else (0,)
    for side in sides:
        rows = []
        for j in range(nv + 1):
            v = j / nv; g = v ** 1.35
            a = 1.0 + margin + flare * g; b = LEG_B + margin + flare * 0.7 * g
            loop = Loop(a, b, 13.0 - 9.0 * g, cy=LEG_CY)
            so = loop.s_of_x(opening[0] + (opening[1] - opening[0]) * g)
            sv = loop.s_of_x(vent * _s01((v - vent_from) / (1 - vent_from))) if split else 0.0
            if side > 0:
                s0, s1 = so, loop.total / 2 - sv
            elif side < 0:
                s0, s1 = loop.total / 2 + sv, loop.total - so
            else:
                s0, s1 = so, loop.total - so
            z = top - (top - hem) * v
            row = []
            for i in range(nu + 1):
                s = s0 + (s1 - s0) * i / nu; p, nrm = loop.at(s)
                phi = 2 * math.pi * s / loop.total
                env = 0.5 + 0.5 * abs(nrm.y)          # fewer folds on the side seams
                A = amp[0] + (amp[1] - amp[0]) * v ** 1.25
                p += nrm * A * env * F.value(phi, v) * 2
                zz = z - back_drop * max(0.0, nrm.y) * v
                if tatter:
                    jag = (0.5 + 0.5 * math.sin(tatter_n * phi + 2.0 * math.sin(3 * phi + seed))) ** 3
                    zz -= tatter * v ** 2.5 * jag
                if j == nv:
                    zz += 0.035 * math.sin(5 * phi + 1.3) + 0.02 * math.sin(11 * phi)
                row.append(Vector((p.x, p.y, zz)))
            rows.append(row)
        key = {1: 'Left Leg', -1: 'Right Leg', 0: 'Torso'}[side]
        out[key] = _surface(f'{name}_{key.split()[0]}', rows, _mats(mat, lining), thickness=thickness,
                            outward=lambda c: Vector((c.x, (c.y - LEG_CY) * 2, 0)))
    return out


def sleeve(name, part, mat, lining=None, wrist=2.30, margin=0.06, folds=5, seed=11, nu=24, nv=16,
           thickness=0.04, cuff=None, cuff_h=0.17):
    """Sleeve around an R6 arm (block 1x1x2 centred at x=+-1.5, z=3) from a closed shoulder cap down to `wrist`,
    with compression folds at the elbow and above the cuff and a slightly wider opening. Returns [sleeve(, cuff)].
    Register on the arm."""
    cx = 1.5 if part.startswith('Left') else -1.5; F = _Folds(folds, seed); rows = []
    zt = 4.0 + margin
    ncap = 4
    for j in range(nv + ncap + 1):
        if j < ncap:  # shoulder cap: closes over the top of the arm
            t = j / ncap; e = math.sin(t * math.pi / 2)
            a = 0.08 + (0.5 + margin - 0.08) * e; z = zt + 0.035 * (1 - e)
            v = 0.0
        else:
            v = (j - ncap) / nv; z = zt - (zt - wrist) * v
            a = 0.5 + margin + 0.05 * v ** 2
        loop = Loop(a, a, 12.0, cx=cx)
        row = []
        for i in range(nu):
            s = loop.total * i / nu; p, nrm = loop.at(s)
            if j >= ncap:
                phi = 2 * math.pi * i / nu
                bump = (0.032 * math.exp(-((z - 3.0) / 0.2) ** 2) + 0.04 * math.exp(-((z - wrist - 0.3) / 0.16) ** 2)
                        + 0.012 * v)
                wave = 0.5 + 0.5 * math.sin(z * 15 + 1.6 * math.sin(phi) + F.value(phi, v) * 2.5)
                drape = 0.006 * (1 - v) * F.value(phi * 1.3, v)  # soft vertical drape on the upper arm
                inner = max(0.0, -nrm.x * (1 if cx > 0 else -1))  # side facing the torso: no folds (contact zone)
                p += nrm * (bump * wave * (0.5 + 0.8 * F.value(phi, v)) + drape) * (1 - inner) ** 2
            row.append(Vector((p.x, p.y, z)))
        rows.append(row)
    out = [_surface(name, rows, _mats(mat, lining), closed=True, thickness=thickness,
                    outward=lambda c: Vector((c.x - cx, c.y, 0)) if c.z < zt - 0.02 else Vector((0, 0, 1)),
                    pole=Vector((cx, 0, zt + 0.04)))]
    if cuff:
        crow = []
        for k in range(3):
            z = wrist + cuff_h * k / 2; a = 0.5 + margin + 0.05 + 0.03
            loop = Loop(a, a, 12.0, cx=cx)
            crow.append([Vector((*loop.at(loop.total * i / nu)[0].xy, z)) for i in range(nu)])
        out.append(_surface(name + '_cuff', crow, [cuff], closed=True, thickness=0.04,
                            outward=lambda c: Vector((c.x - cx, c.y, 0))))
    return out


def sneaker(name, part, upper, sole, lace=None, top=0.62, margin=0.05, nu=24, nv=5):
    """Sneaker around the bottom of an R6 leg without entering it: upper shell from the ground to `top` with a
    rounded toe box pushed forward, a sole band AROUND the foot (not under it: the R6 foot stands on z=0), laces.
    Returns a list of objects. Register on the leg."""
    cx = 0.5 if part.startswith('Left') else -0.5; out = []; rows = []
    for j in range(nv + 1):
        v = j / nv; z = 0.10 + (top - 0.10) * v
        a = 0.5 + margin + 0.02 * (1 - v); b = LEG_B + margin + 0.02 * (1 - v)
        loop = Loop(a, b, 9.0, cx=cx, cy=LEG_CY); row = []
        for i in range(nu):
            p, nrm = loop.at(loop.total * i / nu)
            toe = max(0.0, -nrm.y) ** 2 * 0.09 * (1 - v) ** 1.5   # toe box
            row.append(Vector((p.x, p.y - toe, z)))
        rows.append(row)
    lip = Loop(0.5 + 0.02, LEG_B + 0.02, 9.0, cx=cx, cy=LEG_CY)  # collar closes onto the leg, never inside it
    rows.append([Vector((*lip.at(lip.total * i / nu)[0].xy, top + 0.03)) for i in range(nu)])
    out.append(_surface(name, rows, [upper], closed=True, thickness=0.035,
                        outward=lambda c: Vector((c.x - cx, c.y - LEG_CY, 0))))
    srows = []
    for z, m in ((0.0, 0.10), (0.06, 0.11), (0.13, 0.095)):
        loop = Loop(0.5 + m, LEG_B + m + 0.04, 9.0, cx=cx, cy=LEG_CY - 0.04)
        srows.append([Vector((*loop.at(loop.total * i / nu)[0].xy, z)) for i in range(nu)])
    out.append(_surface(name + '_sole', srows, [sole], closed=True, thickness=0.03,
                        outward=lambda c: Vector((c.x - cx, c.y - LEG_CY, 0))))
    if lace:
        y = LEG_CY - LEG_B - margin - 0.035
        for k, z in enumerate((0.30, 0.40, 0.50)):
            out.append(_tube_along(f'{name}_lace{k}', [Vector((cx - 0.26, y - 0.012 * (1 - k * .3), z)),
                                                       Vector((cx, y - 0.03, z + 0.01)),
                                                       Vector((cx + 0.26, y - 0.012 * (1 - k * .3), z))],
                                   0.03, lace, closed=False, segs=6, squash=0.6,
                                   outward=lambda p: Vector((0, -1, 0))))
    return out


# ------------------------------------------------------------------ hood
def _boundary_loops(obj):
    """Ordered boundary vertex loops (world coords) of an unmodified mesh object."""
    me = obj.data; edges = {}
    from collections import defaultdict
    cnt = defaultdict(int)
    for p in me.polygons:
        for k in p.edge_keys:
            cnt[k] += 1
    adj = defaultdict(list)
    for (a, b), c in cnt.items():
        if c == 1:
            adj[a].append(b); adj[b].append(a)
    loops, seen = [], set()
    for start in adj:
        if start in seen:
            continue
        loop = [start]; seen.add(start); prev, cur = None, start
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]; loop.append(cur); seen.add(cur)
        loops.append([obj.matrix_world @ me.vertices[i].co for i in loop])
    return loops


def _tube_along(name, pts, radius, mat, closed=True, segs=8, squash=0.75, outward=None):
    """Rolled hem: a tube swept along points; squash flattens it against the surface (outward(p) = surface normal)."""
    n = len(pts); bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        a, b = pts[(i - 1) % n if closed else max(i - 1, 0)], pts[(i + 1) % n if closed else min(i + 1, n - 1)]
        t = (b - a).normalized(); up = outward(p) if outward else Vector((0, 0, 1))
        nrm = (up - up.dot(t) * t).normalized(); bi = t.cross(nrm)
        rings.append([bm.verts.new(p + nrm * math.sin(2 * math.pi * k / segs) * radius * squash
                                   + bi * math.cos(2 * math.pi * k / segs) * radius) for k in range(segs)])
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    for p in o.data.polygons:
        p.use_smooth = True
    return assign(o, mat)


def hood_up(name, mat, lining=None, trim=None, center=None, radii=(0.80, 0.84, 0.76), shift=(0, 0.07, 0.05),
            opening=(0.47, 0.47, -0.06), peak=0.18, cowl=(1.04, 0.70, 4.12), thickness=0.05, rim=0.05,
            nu=44, nv=26, alpha_max=150.0, seed=5):
    """Hood worn UP on the R6 head: rounded shell with clearance around the head, soft peak at the top-back,
    lower part flaring into a cowl that rests on the shoulders (cowl = half sizes x, y and height z of its bottom
    ring), oval face opening (opening = half width, half height, centre z offset from the head centre), lining
    on the inside, rolled rim swept exactly along the opening edge. Returns [shell, rim]. Register on 'Head'."""
    c = Vector(center or HEAD_C) + Vector(shift); rx, ry, rz = radii
    pk = Vector((0, 0.55, 0.85)).normalized(); r = random.Random(seed)
    a_flare = 95.0
    rows = []
    for j in range(nv + 1):
        al = math.radians(alpha_max * j / nv); row = []
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            d = Vector((math.sin(al) * math.sin(ph), -math.sin(al) * math.cos(ph), math.cos(al)))
            p = c + Vector((d.x * rx, d.y * ry, d.z * rz))
            p += pk * peak * max(0.0, d.dot(pk)) ** 5
            deg = math.degrees(al)
            if deg > a_flare:  # cowl: flare out and drop onto the shoulders
                t = _s01((deg - a_flare) / (alpha_max - a_flare))
                q = Vector((math.sin(ph) * cowl[0], -math.cos(ph) * cowl[1], cowl[2]))
                base = c + Vector((d.x * rx, d.y * ry, d.z * rz))
                bulge = 0.06 * math.sin(t * math.pi)
                p = base.lerp(q, t) + Vector((math.sin(ph), -math.cos(ph), 0)) * bulge
                p.z = base.z + (cowl[2] - base.z) * t
            # soft drape folds on the back/sides of the cowl and crown
            p += (p - c).normalized() * 0.018 * math.sin(7 * ph + r.uniform(0, .3)) * max(0, math.sin(al))
            row.append(p)
        rows.append(row)
    # build, then cut the face opening
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in row] for row in rows]
    top = bm.verts.new(c + Vector((0, 0, rz)) + pk * peak * max(0.0, Vector((0, 0, 1)).dot(pk)) ** 5)
    for j in range(nv):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm.faces.new((vs[j][i], vs[j][i2], vs[j + 1][i2], vs[j + 1][i]))
    for i in range(nu):  # close the crown
        bm.faces.new((top, vs[0][i], vs[0][(i + 1) % nu]))
    ow, oh, oz = opening; oc = Vector(center or HEAD_C) + Vector((0, 0, oz))
    dead = []
    for f in bm.faces:
        q = f.calc_center_median()
        if q.y < oc.y - 0.1 and (q.x / ow) ** 2 + ((q.z - oc.z) / oh) ** 2 < 1.0:
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # deleting whole faces leaves a staircase edge: snap every boundary vertex of the opening onto the ellipse
    for v in bm.verts:
        if v.is_boundary and v.co.y < oc.y - 0.05 and v.co.z > cowl[2] + 0.04:
            dx, dz = v.co.x / ow, (v.co.z - oc.z) / oh; k = math.hypot(dx, dz)
            if 0.7 < k < 1.4:  # only vertices of the staircase edge, never interior/bottom ones
                v.co.x, v.co.z = v.co.x / k, oc.z + (v.co.z - oc.z) / k
    bm.normal_update()
    if sum(f.normal.dot(f.calc_center_median() - c) for f in bm.faces) < 0:
        for f in bm.faces:
            f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    shell = _link(bpy.data.objects.new(name, me))
    assign(shell, mat)
    if lining:
        shell.data.materials.append(lining)
    for p in shell.data.polygons:
        p.use_smooth = True
    # rim: follow the face-opening boundary (the loop in front), pushed to the middle of the cloth thickness
    loops = _boundary_loops(shell)
    front = min(loops, key=lambda L: sum(p.y for p in L) / len(L))
    for _ in range(4):  # relax the rim path
        front = [(front[i - 1] + front[i] * 2 + front[(i + 1) % len(front)]) / 4 for i in range(len(front))]
    front = [p + (p - c).normalized() * thickness * 0.5 for p in front]
    out = [shell]
    sol = shell.modifiers.new('hood_thickness', 'SOLIDIFY'); sol.thickness = thickness; sol.offset = 1.0
    sol.use_even_offset = False  # even offset spikes on tight folds (neck hole)
    if lining:
        sol.material_offset = 1; sol.material_offset_rim = 0
    if rim:
        out.append(_tube_along(name + '_rim', front, rim, trim or mat, closed=True, segs=8, squash=0.8,
                               outward=lambda p: (p - c).normalized()))
    return out


def hood_down(name, mat, lining=None, nu=40, nv=10, thickness=0.05, seed=2):
    """Hood worn DOWN: a soft folded bag of cloth lying on the upper back with a rolled edge around the neck.
    Returns [roll, bag]. Register on 'Torso'."""
    out = []
    # rolled edge around the back/sides of the neck
    pts = []
    for i in range(25):
        t = math.pi * (0.12 + 0.76 * i / 24)  # from front-left round the back to front-right
        x = math.cos(t) * 0.80; y = 0.10 + math.sin(t) * 0.66  # clears the R6 head (radius 0.6) + tube
        pts.append(Vector((x, y, 4.14 + 0.05 * math.sin(t))))
    out.append(_tube_along(name + '_roll', pts, 0.13, mat, closed=False, segs=10, squash=0.75,
                           outward=lambda p: Vector((p.x, p.y - 0.10, 0.4)).normalized()))
    # bag: half-ellipsoid lying on the back with a few folds, lining showing on top
    rows = []; r = random.Random(seed)
    for j in range(nv + 1):
        v = j / nv; row = []
        for i in range(nu + 1):
            u = i / nu; ph = math.pi * (u - 0.5)
            w = 0.62 * math.sin(math.pi * (0.15 + 0.85 * (1 - v * 0.55))) * (1 - 0.35 * v)
            x = math.sin(ph) * w * 1.1
            z = 4.08 - 1.0 * v ** 1.1
            y = 0.50 + 0.14 + (0.20 * math.cos(ph) * (1 - v) ** 0.7 + 0.02) * (1 - 0.6 * v)  # over the coat back
            y += 0.02 * math.sin(6 * ph + 2 * v + r.uniform(0, .2)) * (1 - v)
            row.append(Vector((x, y, z)))
        rows.append(row)
    out.append(_surface(name + '_bag', rows, _mats(mat, lining), thickness=thickness,
                        outward=lambda c: Vector((0, 1, 0))))
    return out


# ------------------------------------------------------------------ hair
def scalp_point(az, el, lift=0.0, center=None, R=0.68, n=4.0):
    """Point on a scalp fitted to the R6 head (rounded vertical cylinder): superellipsoid (r/R)^n + (z/R)^n = 1.
    az: 0 = face (-Y), 90 = character's left (+X), 180 = back. el: 0 = ear level, 90 = top. Returns (point, normal)."""
    c = Vector(center or HEAD_C); a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    rd, zd = math.hypot(d.x, d.y), abs(d.z)
    k = R / max(1e-6, (rd ** n + zd ** n)) ** (1 / n)
    p = d * k
    # gradient of the implicit surface = normal
    r = math.hypot(p.x, p.y) or 1e-6
    gr = (r / R) ** (n - 1) / R; gz = math.copysign((abs(p.z) / R) ** (n - 1) / R, p.z)
    nrm = Vector((gr * p.x / r, gr * p.y / r, gz)).normalized()
    return c + p + nrm * lift, nrm


def lock(name, mat, az, el, flow, length, width, lift=(0.03, 0.16), curl=0.25, twist=0.0, steps=9, thick=0.42,
         center=None, segs=6, leave=0.6):
    """One premium hair lock: starts ON the scalp at (az, el), flows over it in direction flow=(d_az, d_el) degrees
    per unit length (it hugs the head), leaves the surface after `leave` of its length and ends in a sharp tip
    that curls by `curl` (outward if > 0). Lens section, root wide, tapered; 'grad' attribute 0 root -> 1 tip."""
    pts, ups = [], []
    fl = Vector(flow).normalized() if Vector(flow).length > 1 else Vector(flow)
    def on(t):
        return scalp_point(az + fl[0] * length * t * 57.3 / 0.68, el + fl[1] * length * t * 57.3 / 0.68,
                           lift[0] + (lift[1] - lift[0]) * t ** 1.5, center)
    p_l, n_l = on(leave); tan = (on(leave + 0.02)[0] - on(leave - 0.02)[0]).normalized()
    for k in range(steps):
        t = k / (steps - 1)
        if t <= leave:
            p, nrm = on(t)
        else:  # leave the scalp: keep falling along the tangent, opening slightly outward (no hook)
            q = (t - leave) / (1 - leave); d = (t - leave) * length
            p = p_l + tan * d + n_l * curl * q * q * length; nrm = n_l
        pts.append(p); ups.append(nrm)
    bm = bmesh.new(); lay = bm.verts.layers.float.new('grad'); rings = []
    for i, p in enumerate(pts):
        t = i / (steps - 1)
        tg = (pts[min(i + 1, steps - 1)] - pts[max(i - 1, 0)]).normalized()
        up = ups[i]; nrm = (up - up.dot(tg) * tg).normalized(); bi = tg.cross(nrm)
        if twist:
            rot = Matrix.Rotation(math.radians(twist) * t, 3, tg); nrm = rot @ nrm; bi = rot @ bi
        w = width * (1.0 + 0.18 * math.sin(math.pi * min(1, t * 2.2))) * (1 - t) ** 0.6 + 0.006  # clump, not needle
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            ring.append(bm.verts.new(p + bi * math.cos(a) * w / 2 + nrm * math.sin(a) * w * thick / 2))
        rings.append(ring)
    for i in range(steps - 1):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    for i, ring in enumerate(rings):
        for v in ring:
            v[lay] = i / (steps - 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    for p in o.data.polygons:
        p.use_smooth = True
    return assign(o, mat)


def scalp_cap(name, mat, hairline=12.0, nape=-38.0, lift=0.012, nu=40, nv=16, center=None, R=0.68):
    """Scalp volume under the locks, cut at a hairline that leaves the face free (front stops at el=hairline...)."""
    rows = []
    for j in range(nv + 1):
        el = 90 - (90 - nape) * j / nv; row = []
        for i in range(nu):
            az = 360 * i / nu
            fr = math.cos(math.radians(az))  # 1 at the face
            el_min = nape + (hairline + 22 - nape) * _s01((fr - 0.15) / 0.85)
            e = max(el, el_min)
            row.append(scalp_point(az, e, lift, center, R=R)[0])
        rows.append(row)
    rows_top = scalp_point(0, 90, lift, center, R=R)[0]
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in row] for row in rows]; nu_ = len(rows[0])
    top = bm.verts.new(rows_top)
    for i in range(nu_):
        bm.faces.new((top, vs[0][(i + 1) % nu_], vs[0][i]))
    for j in range(nv):
        for i in range(nu_):
            i2 = (i + 1) % nu_
            try:
                bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i2], vs[j][i2]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update(); c = Vector(center or HEAD_C)
    if sum(f.normal.dot(f.calc_center_median() - c) for f in bm.faces) < 0:
        for f in bm.faces:
            f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    for p in o.data.polygons:
        p.use_smooth = True
    return assign(o, mat)


def fringe(name, mat, count=9, span=(-46, 46), root_el=44, length=(0.40, 0.52), width=(0.18, 0.24), seed=4,
           center=None, part_at=None):
    """Bangs: locks rooted along the front hairline falling over the forehead toward the brows, alternating
    lengths, outer locks sweeping to the sides, optional parting (part_at = az where locks split)."""
    rnd = random.Random(seed); out = []
    for k in range(count):
        t = k / max(1, count - 1); az = span[0] + (span[1] - span[0]) * t + rnd.uniform(-3, 3)
        side = math.copysign(1, az - (part_at or 0)) if abs(az - (part_at or 0)) > 4 else rnd.choice((-1, 1))
        L = rnd.uniform(*length) * (1.0 if k % 2 else 0.86) * (1 - 0.25 * abs(t - 0.5))
        sweep = side * (0.25 + 0.9 * abs(t - 0.5))
        out.append(lock(f'{name}{k}', mat, az, root_el + rnd.uniform(-4, 4), (sweep * 0.6, -1.0), L,
                        rnd.uniform(*width), lift=(0.025, 0.05), curl=0.06, twist=rnd.uniform(-10, 10),
                        center=center, leave=0.55))
    return out


def side_locks(name, mat, length=0.72, width=0.24, center=None):
    """Two locks in front of the ears framing the cheeks."""
    return [lock(f'{name}{s}', mat, 60 * s, 30, (0.08 * s, -1.0), length, width, lift=(0.025, 0.045), curl=0.04,
                 center=center, leave=0.6) for s in (1, -1)]


def hair_layered(name, mat, count=26, length=(0.62, 0.95), width=(0.26, 0.36), seed=21, center=None,
                 fringe_count=9):
    """Full messy anime hair that hugs the R6 head: scalp cap + crown/back/side locks flowing down and back with
    out-curling tips (volume without needles) + fringe + side locks. Returns a list of objects (register on Head)."""
    rnd = random.Random(seed); out = [scalp_cap(name + '_cap', mat, center=center)]
    for k in range(count):
        # spread roots over the crown/back/sides, never on the face
        az = rnd.uniform(40, 320); el = rnd.uniform(28, 82)
        if k < 6:
            az, el = 180 + rnd.uniform(-60, 60), rnd.uniform(8, 30)  # nape layer
        back = math.cos(math.radians(az - 180))  # 1 at the back
        side = math.copysign(1, math.sin(math.radians(az)))
        d_az = side * rnd.uniform(0.05, 0.35) * (1 - 0.5 * back)
        L = rnd.uniform(*length) * (0.75 if el > 70 else 1.0)
        out.append(lock(f'{name}_l{k:02d}', mat, az, el, (d_az, -1.0), L, rnd.uniform(*width),
                        lift=(0.03, 0.10 + 0.05 * rnd.random()), curl=rnd.uniform(0.06, 0.18),
                        twist=rnd.uniform(-25, 25), center=center, leave=rnd.uniform(0.55, 0.72)))
    out += fringe(name + '_f', mat, count=fringe_count, center=center, seed=seed + 1)
    out += side_locks(name + '_s', mat, center=center)
    return out


# ------------------------------------------------------------------ fit check
def _bvh(obj):
    dg = bpy.context.evaluated_depsgraph_get(); ev = obj.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(obj.matrix_world); ev.to_mesh_clear()
    return BVHTree.FromBMesh(bm), bm


def _eval_verts(obj):
    dg = bpy.context.evaluated_depsgraph_get(); ev = obj.evaluated_get(dg); me = ev.to_mesh()
    vs = [obj.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear(); return vs


# R6 joints in kit space: legs swing about the X axis through (y=0, z=2), arms about (y=0, z=3.5)
JOINT_Z = {'Left Leg': 2.0, 'Right Leg': 2.0, 'Left Arm': 3.5, 'Right Arm': 3.5}
POSES = {
    'repos': {},
    'marche_A': {'Left Leg': 35, 'Right Leg': -35, 'Left Arm': -30, 'Right Arm': 30},
    'marche_B': {'Left Leg': -35, 'Right Leg': 35, 'Left Arm': 30, 'Right Arm': -30},
    'genou': {'Left Leg': 80, 'Right Leg': -25},
}


def _pose_mat(part, pose):
    ang = pose.get(part, 0)
    if not ang:
        return Matrix.Identity(4)
    z = JOINT_Z[part]
    return Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(-ang), 4, 'X') @ Matrix.Translation((0, 0, -z))


# R6 parts touch each other (arm against the torso side, hand beside the hip): cloth between them is hidden and
# unavoidable. (garment part, body part) -> allowed depth; reported separately as 'contact zone'.
CONTACT = {('Left Arm', 'Torso'): 0.2, ('Right Arm', 'Torso'): 0.2, ('Torso', 'Left Arm'): 0.2,
           ('Torso', 'Right Arm'): 0.2, ('Left Leg', 'Left Arm'): 0.16, ('Right Leg', 'Right Arm'): 0.16,
           ('Left Leg', 'Right Leg'): 0.16, ('Right Leg', 'Left Leg'): 0.16}


def check_fit(ch, skip=(), tol=0.012, poses=None, report=None):
    """Penetration of every garment piece into the R6 body parts, in each pose (positive angle = limb forward).
    A vertex counts as inside when it is behind the nearest body surface by more than tol. Also reports the mean
    gap to the nearest body part (floating garments). Returns {pose: {piece: (inside, max_depth, gap)}}."""
    poses = poses or POSES; res = {}
    body = {part: o for part, piece, objs in ch.pieces if piece is None for o in objs}
    base_v = {}
    for part, piece, objs in ch.pieces:
        if piece is None or piece in skip:
            continue
        vs = []
        for o in objs:
            vs += _eval_verts(o)
        base_v[(part, piece)] = vs
    body_bm = {p: _bvh(o)[1] for p, o in body.items()}
    for pname, pose in poses.items():
        trees = {}
        for p, bm in body_bm.items():
            b2 = bm.copy(); b2.transform(_pose_mat(p, pose)); trees[p] = BVHTree.FromBMesh(b2); b2.free()
        r = {}
        for (part, piece), vs in base_v.items():
            M = _pose_mat(part, pose); inside = 0; depth = 0.0; gaps = []; contact = 0
            for v in vs:
                q = M @ v; best = 9.0; hit = False
                for p, tr in trees.items():
                    loc, nrm, idx, dist = tr.find_nearest(q)
                    if loc is None:
                        continue
                    sd = (q - loc).dot(nrm)
                    best = min(best, dist)
                    if sd < -tol:
                        if -sd < CONTACT.get((part, p), 0):
                            contact += 1; continue
                        hit = True; depth = max(depth, -sd)
                inside += hit; gaps.append(best)
            gaps.sort()
            r[f'{part}__{piece}'] = (inside, round(depth, 3), round(gaps[len(gaps) // 2], 3), len(vs), contact,
                                     round(gaps[-1], 3))
        res[pname] = r
    lines = []
    for pname, r in res.items():
        bad = {k: v for k, v in r.items() if v[0]}
        lines.append(f'[fit] {pname}: {len(r) - len(bad)}/{len(r)} pieces clean' +
                     ''.join(f'\n   {k}: {v[0]}/{v[3]} verts inside body, max {v[1]} stud' for k, v in bad.items())
                     + ''.join(f'\n   ({k}: {v[4]} verts in R6 contact zone arm/torso/hip/legs, hidden)' for k, v in r.items() if v[4]))
    if 'repos' in res:
        lines.append('[fit] median gap to body (rest): ' + ', '.join(f'{k.split("__")[1]} {v[2]}' for k, v in res['repos'].items()))
    for k, v in res.get('repos', {}).items():
        if v[5] > 1.2:
            lines.append(f'[fit] WARNING {k}: a vertex is {v[5]} stud away from the body (spike / floating piece)')
    print('\n'.join(lines))
    if report:
        with open(report, 'w') as f:
            json.dump(res, f, indent=1)
    return res


def check_contained(objs, shell, center=None, label='hair'):
    """Hair (or anything) that must stay UNDER a shell (hood): casts a ray from the head centre to every vertex;
    if the ray crosses the shell before reaching the vertex, that vertex shows through the shell.
    Returns {object name: count} of offending objects and prints them."""
    c = Vector(center or HEAD_C); tree, bm = _bvh(shell); bad = {}
    for o in objs:
        n = 0
        for v in _eval_verts(o):
            d = v - c; L = d.length
            if L < 1e-4:
                continue
            hit = tree.ray_cast(c, d / L, L)
            if hit[0] is not None:
                n += 1
        if n:
            bad[o.name] = n
    bm.free()
    print(f'[fit] {label} through {shell.name}: ' + (', '.join(f'{k} {v}' for k, v in bad.items()) or 'none'))
    return bad


def tuck_under(objs, shell, center=None, margin=0.035):
    """Inside-shrinkwrap: every vertex of objs (raw meshes, e.g. hair locks) that pokes through `shell` (hood,
    helmet) is pulled back along the ray from the head centre to `margin` under the shell. Square R6 skull vs
    round hood -> the corners of the opening are tight; this keeps the fringe under the brim. Returns moved count."""
    c = Vector(center or HEAD_C); tree, bm = _bvh(shell); moved = 0
    for o in objs:
        mw, mi = o.matrix_world, o.matrix_world.inverted()
        for v in o.data.vertices:
            w = mw @ v.co; d = w - c; L = d.length
            if L < 1e-4:
                continue
            loc, nrm, idx, dist = tree.ray_cast(c, d / L, L + margin)
            if loc is not None:
                v.co = mi @ (c + d / L * max(0.0, dist - margin)); moved += 1
    bm.free(); print(f'[fit] tuck_under {shell.name}: {moved} vertices pulled under')
    return moved



# ------------------------------------------------------------------ armour + knight cloth
def pauldron(name, part, mat, trim=None, lames=3, top=4.0, drop=0.30, margin=0.10, flare=0.07, tilt=0.30, dome=0.30,
             nu=28, thickness=0.07):
    """Rounded shoulder guard over an R6 arm: a dome cap closing over the top of the arm + `lames` overlapping
    curved plates that flare outward going down, each one a bit larger than the one above; they cover the front,
    outer side and back but leave the side against the torso free (R6 contact). Optional trim = raised rim on the
    lowest lame. Register on the arm."""
    cx = 1.5 if part.startswith('Left') else -1.5; sx = 1 if cx > 0 else -1; out = []
    start = -0.125 if sx > 0 else 0.375  # arc covering front + outer side + back, leaving the inner quarter

    def ring(a, z, full=False, tl=tilt):
        # lames slope down toward the outside of the shoulder (classic pauldron), rounder section than the arm
        lp = Loop(a, a * 1.02, 3.6, cx=cx)
        ss = [lp.total * i / nu for i in range(nu)] if full else \
             [lp.total * (start + 0.75 * i / nu) for i in range(nu + 1)]
        out_ = []
        for s_ in ss:
            p = lp.at(s_)[0]; o = (p.x - cx) * sx / max(a, 1e-3)  # -1 inner .. +1 outer
            out_.append(Vector((p.x, p.y, z - tl * 0.5 * (o + 1))))
        return out_
    rows = []
    for k in range(1, 5):  # dome cap closed by a pole
        t = k / 4; e = math.sin(t * math.pi / 2)
        rows.append(ring(0.12 + (0.5 + margin + 0.04 - 0.12) * e, top + margin + dome * (1 - e) ** 1.4, full=True,
                         tl=tilt * 0.8 * e))
    out.append(_surface(name + '_cap', rows, [mat], closed=True, thickness=thickness,
                        pole=Vector((cx, 0, top + margin + dome + 0.02)),
                        outward=lambda c: Vector((c.x - cx, c.y, 0.8 * (c.z - top)))))
    for k in range(lames):
        z0 = top + margin * 0.2 - k * drop * 0.75 - 0.08
        a0 = 0.5 + margin + 0.06 + k * 0.04
        rows = [ring(a0 + flare * t, z0 - drop * t) for t in (0.0, 0.5, 1.0)]
        mats = [trim if (trim and k == lames - 1) else mat]
        out.append(_surface(f'{name}_lame{k}', rows, mats, thickness=thickness,
                            outward=lambda c: Vector((c.x - cx, c.y, 0))))
    return out


def capelet(name, mat, lining=None, neck=(0.74, 0.68), front=3.30, back=3.05, margin=0.13, tatter=0.18,
            tatter_n=14, folds=9, seed=5, nu=60, nv=8, thickness=0.045):
    """Short torn cloth mantle draped over the shoulders of the torso (inside the arm line, so it never meets the
    arm swing): yoke from the neck hole over the shoulders, hanging to `front` / `back` heights with a torn hem.
    Register on 'Torso'."""
    F = _Folds(folds, seed); rows = []; zt = 4.0 + margin
    ny = 4
    for j in range(ny + nv + 1):
        if j <= ny:  # yoke: neck hole -> shoulder line
            t = j / ny; e = math.sin(t * math.pi / 2)
            a = neck[0] + (1.0 + margin - neck[0]) * e; b = neck[1] + (0.5 + margin - neck[1]) * e
            n = 8.0 + 6.0 * e; z = zt + 0.02 * (1 - t); v = 0.0
        else:
            v = (j - ny) / nv; a, b, n = 1.0 + margin + 0.03 * v, 0.5 + margin + 0.06 * v, 14.0; z = None
        loop = Loop(a, b, n); row = []
        for i in range(nu):
            s_ = loop.total * i / nu; p, nrm = loop.at(s_); phi = 2 * math.pi * i / nu
            if z is None:
                hz = front + (back - front) * max(0.0, nrm.y)
                hz = hz + (zt - 0.1 - hz) * abs(nrm.x) ** 1.5  # sides stay on the shoulder top (arms swing there)
                zz = zt - (zt - hz) * v
                jag = (0.5 + 0.5 * math.sin(tatter_n * phi + 2.0 * math.sin(3 * phi + seed))) ** 3
                zz -= tatter * v ** 2 * jag * (1 - abs(nrm.x) ** 1.5)
                p += nrm * 0.03 * v * F.value(phi, v) * 2
            else:
                zz = z
            row.append(Vector((p.x, p.y, zz)))
        rows.append(row)
    return _surface(name, rows, _mats(mat, lining), closed=True, thickness=thickness,
                    outward=lambda c: Vector((c.x, c.y * 2, max(0.0, c.z - 4.0) * 3)))


def cape(name, mat, lining=None, top=4.06, hem=0.22, width=(2.10, 3.0), back=(0.66, 1.15), folds=7, amp=(0.01, 0.16),
         tatter=0.45, tatter_n=7, seed=11, nu=36, nv=30, thickness=0.05):
    """Long cape hanging from the back of the shoulders: starts on top of the shoulders, falls behind the body and
    flares backward/outward toward the hem (legs swinging back stay in front of it), sculpted folds that deepen
    toward the bottom, torn hem, lining on the inside. Register on 'Torso'."""
    F = _Folds(folds, seed); rows = []
    for j in range(nv + 2):
        if j == 0:  # lies on top of the shoulders
            v = 0.0; z = top + 0.03; yb = 0.18
        else:
            v = (j - 1) / nv; z = top - 0.12 - (top - 0.12 - hem) * v; yb = back[0] + (back[1] - back[0]) * v ** 1.6
        w = width[0] + (width[1] - width[0]) * v ** 1.2; row = []
        for i in range(nu + 1):
            u = i / nu - 0.5; x = u * w
            wrap = 0.18 * (abs(u) * 2) ** 3 * (1 - v)    # edges wrap slightly round the shoulders
            if j == 0:  # behind the R6 head (radius 0.6), not through it
                yb = max(0.18, math.sqrt(max(0.0, 0.70 ** 2 - x * x)))
            phi = 2 * math.pi * (u + 0.5)
            A = amp[0] + (amp[1] - amp[0]) * v ** 1.3
            y = yb - wrap + A * F.value(phi, v) * 2
            zz = z
            if tatter and j > 0:
                jag = (0.5 + 0.5 * math.sin(tatter_n * phi + 2.0 * math.sin(3 * phi + seed))) ** 3
                zz -= tatter * v ** 3 * jag
            row.append(Vector((x, y, zz)))
        rows.append(row)
    return _surface(name, rows, _mats(mat, lining), thickness=thickness, outward=lambda c: Vector((0, 1, 0.2)))
