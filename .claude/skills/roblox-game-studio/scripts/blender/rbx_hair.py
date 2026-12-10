"""rbx_hair — REAL sculpted hair for R6 heads (RELL Seas / anime-realistic look), not spikes or threads.

Why hair used to look bad: thin cones or flat ribbons scattered at random, one flat colour, no strands.
What pro Roblox hair (RELL Seas captain, elder, brawler refs) actually is:
  1. LOCKS: broad, thick ribbons with a lens/crescent section, 2-4 sculpted GROOVES running along them (strand
     clumps), a swell near the root and a FORKED tip (2-4 sub-points, not one needle). lock() builds that.
  2. COMBED FLOW: every lock starts on the scalp, is combed along the skull (it hugs it, no floating) away from
     the parting / crown, then leaves the head and falls with gravity, slides over the shoulders and stays out of
     the face. comb() integrates that path with skull / face / torso collisions. 2-3 LAYERS (under = darker).
  3. PAINT: hair_mat() = root->tip gradient, fine STRAND lines following each lock, darker lock edges (separation),
     a broken anisotropic highlight band ("angel ring"), per-lock hue jitter. Character(light=True) then bakes the
     grooves and the cast shadows (hair on face, fringe on forehead) into the Head texture.
Styles (hairdo): 'long' (shoulder-length wavy, parted: captain ref), 'slick' (combed back + ponytail: elder ref),
'messy' (tousled medium, fringe: brawler / Jin-woo), 'swept' (shonen volume back/up, broad locks), 'short' (crop).
beard_locks(): full beard / goatee + moustache with the same locks.

    from rbx_hair import hair_mat, hairdo, beard_locks
    hm = hair_mat('hair', '#c8732a', root='#4a200a', tip='#f0a860')
    ch.add('Head', 'hair', hairdo('hair', hm, style='long', seed=3))
    ch.add('Head', 'beard', beard_locks('beard', hm, length=.55))
Coordinates: same as rbx_r6kit (faces -Y, left +X, head centre (0,0,4.5), head = 1.45 wide x 1.2 tall).
Budget: ~200 tris per lock after the automatic LOD (o['lod']); a full long hairdo + beard ~ 12k tris, grooves are baked.
"""
import bpy, bmesh, math, random
from mathutils import Vector
from rbx_blender import _link, assign, hexcol, blob

HC = Vector((0, 0.02, 4.55))            # skull centre used for the hair (head mesh: z 3.91..5.12, |x|,|y| < .73)
SK = Vector((0.75, 0.76, 0.64))          # skull radii (cylinder-ish Roblox head: round in xy, flatter on top)
TORSO = ((-1.0, 1.0), (-0.5, 0.5), (2.0, 4.0))
ARMS = (((1.0, 2.0), (-0.5, 0.5), (2.0, 4.0)), ((-2.0, -1.0), (-0.5, 0.5), (2.0, 4.0)))


# ------------------------------------------------------------------ colliders
def _skull_F(p, grow=0.0):
    """Superellipsoid value (<1 inside). Round in plan (Roblox head is a cylinder), squarer top (exp 3)."""
    q = p - HC; a, b, c = SK.x + grow, SK.y + grow, SK.z + grow
    r = math.sqrt((q.x / a) ** 2 + (q.y / b) ** 2)
    return (r ** 3 + abs(q.z / c) ** 3) if q.z > 0 else (r ** 2 + (q.z / c) ** 2) ** 1.5

def _to_skull(p, grow=0.0):
    """Project p radially (from HC) onto the skull surface grown by `grow`."""
    F = _skull_F(p, grow)
    if F < 1e-9:
        return HC + Vector((0, 0, SK.z + grow))
    return HC + (p - HC) * F ** (-1 / 3)

def _push_box(p, box, pad):
    (x0, x1), (y0, y1), (z0, z1) = box
    x0, y0, z0, x1, y1, z1 = x0 - pad, y0 - pad, z0 - pad, x1 + pad, y1 + pad, z1 + pad
    if not (x0 < p.x < x1 and y0 < p.y < y1 and z0 < p.z < z1):
        return p
    d = [(p.x - x0, Vector((-1, 0, 0))), (x1 - p.x, Vector((1, 0, 0))), (p.y - y0, Vector((0, -1, 0))),
         (y1 - p.y, Vector((0, 1, 0))), (z1 - p.z, Vector((0, 0, 1)))]   # never pushed down (bottom face)
    m, n = min(d, key=lambda e: e[0])
    return p + n * m

def _face_clear(p, pad, allow_fringe):
    """Keep the face (front of the head, eyes to chin) clear: push sideways. A fringe may hang to the brows."""
    q = p - HC
    zt = 0.18 if allow_fringe else 0.42           # top of the protected zone (relative to HC); brows ~ +0.1
    hw = 0.74 + pad                                # face half width (head is 1.45 wide) + layer
    if q.y < -0.3 and -0.85 < q.z < zt and abs(q.x) < hw:
        q.x = math.copysign(hw, q.x if abs(q.x) > 1e-3 else 1)
        return HC + q
    return p


# ------------------------------------------------------------------ path
def comb(root, direction, length, layer=0.06, gravity=1.0, cling=0.5, steps=16, wave=0.0, wave_len=1.2,
         curl=0.0, fringe=False, rnd=None, jitter=0.08, target=None):
    """Comb a lock: start ON the scalp (root projected to the skull grown by `layer`), follow `direction`
    (tangent to the head, away from the parting), hug the skull while it goes over it (cling: 0 = falls off at
    once, 1 = stays glued down to ear level), then fall with `gravity`, slide over the shoulders, avoid the face.
    wave: S-waves amplitude (studs) of loose hair; curl: tip curls (+ out / - in). Returns list of points."""
    rnd = rnd or random.Random(0)
    p = _to_skull(Vector(root), layer); d = Vector(direction).normalized(); step = length / (steps - 1)
    pts = [p.copy()]; release = HC.z + 0.35 - cling * 0.75          # below this height the lock leaves the skull
    pts[0] = _to_skull(Vector(root), 0.0)       # root buried in the scalp shell (no visible stub / spike)
    lay0 = layer
    for i in range(1, steps):
        t = i / (steps - 1)
        layer = lay0 * min(1.0, 0.25 + t * 4)  # rises to its layer over the first quarter
        g = Vector((0, 0, -1)) * gravity * (0.25 + 0.75 * t)
        d = (d * 1.0 + g * 0.6 + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * jitter * 0.3).normalized()
        if target is not None:
            to = Vector(target) - p
            if to.length < step:
                break
            d = d.lerp(to.normalized(), min(1.0, 0.15 + t * 1.2)).normalized()
        p = p + d * step
        if p.z > release:                                         # combed: glued to the skull
            p = _to_skull(p, layer)
        elif _skull_F(p, layer) < 1:                              # loose: only collide
            p = _to_skull(p, layer)
        pf = _face_clear(p, layer, fringe)
        if fringe and (pf - p).length > 1e-6:   # a fringe stops at the brows (never hides the eyes)
            break
        if (pf - p).length > 1e-6:      # skirted the face: fall down the cheek, don't fly sideways
            p = pf; d = Vector((math.copysign(0.08, p.x), d.y * 0.3, -1)).normalized()
            pts.append(p.copy()); continue
        p0 = p.copy(); p = _push_box(p, TORSO, layer + 0.04)
        for b in ARMS:
            p = _push_box(p, b, layer + 0.04)
        d = (p - pts[-1]).normalized() if (p - pts[-1]).length > 1e-5 else d
        if p.z > p0.z + 1e-6:          # landed on a shoulder: hair drapes off the front/back edge, never slides out
            sy = 1.0 if p.y > -0.05 else -1.0
            d = Vector((d.x * 0.25, d.y + sy * 0.9, d.z)).normalized()
        pts.append(p.copy())
    if wave or curl:                                             # waves across the flow, after the collisions
        out = [pts[0]]
        ph = rnd.uniform(0, math.tau)
        for i in range(1, len(pts)):
            t = i / (len(pts) - 1); tg = (pts[min(i + 1, len(pts) - 1)] - pts[i - 1]).normalized()
            radial = Vector((pts[i].x - HC.x, pts[i].y - HC.y, 0)); radial = radial.normalized() if radial.length > 1e-4 else Vector((0, 1, 0))
            side = tg.cross(radial).normalized() if tg.cross(radial).length > 1e-4 else Vector((1, 0, 0))
            amp = wave * min(1, max(0, (t - 0.2) / 0.3))
            s = math.sin(ph + t * length / wave_len * math.tau)
            q = pts[i] + side * amp * s + radial * (abs(amp) * 0.35 * math.cos(ph + t * length / wave_len * math.tau))
            q += radial * curl * max(0, t - 0.75) ** 2 * 4
            out.append(q)
        pts = out
    return pts


def _resample(pts, n):
    """Arc-length resample + Catmull-Rom smoothing (smooth locks, even rings)."""
    P = [Vector(p) for p in pts]
    seg = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]; tot = sum(seg) or 1e-6
    out = []
    for k in range(n):
        s = tot * k / (n - 1); i = 0
        while i < len(seg) - 1 and s > seg[i]:
            s -= seg[i]; i += 1
        u = s / (seg[i] or 1e-6)
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        u2, u3 = u * u, u * u * u
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    return out


# ------------------------------------------------------------------ lock mesh
def lock(name, pts, width, mat, thick=0.32, grooves=3, groove=0.35, fork=0.22, swell=0.25, tip_w=0.35, cup=0.25,
         rings=14, cols=9, lid=None, lod=200, flat_root=True):
    """One sculpted hair lock along `pts` (from comb()).
    width: root width (studs, 0.25-0.6); thick: thickness / width; grooves: strand clumps sculpted along the lock;
    groove: groove depth 0..0.6; fork: tip split depth (fraction of length, 0 = single point); swell: bulge after
    the root; tip_w: width kept at the tip (forks need some); cup: section curls toward the head (hugs + overlaps).
    The section normal points AWAY from the head, so locks lie flat on the skull and fan around the body.
    Attributes: grad (0 root -> 1 tip), hu (0..1 across), lid (lock id) -> hair_mat(). o['lod'] = export tris."""
    rnd = random.Random(hash(name) & 0xffff); lid = rnd.random() if lid is None else lid
    P = _resample(pts, 40); n = len(P)
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + (P[i] - P[i - 1]).length)
    Ltot = cum[-1] or 1e-6

    def at_u(u):                                  # position + frame at arc fraction u
        s = u * Ltot; i = 0
        while i < n - 2 and cum[i + 1] < s:
            i += 1
        f = (s - cum[i]) / ((cum[i + 1] - cum[i]) or 1e-6)
        p = P[i].lerp(P[i + 1], min(1, max(0, f)))
        t = (P[i + 1] - P[i]).normalized()
        out = Vector((p.x - HC.x, p.y - HC.y, max(0.0, p.z - HC.z) * 1.2))   # away from head / body axis
        if out.length < 1e-4:
            out = Vector((0, 1, 0))
        nrm = (out - out.dot(t) * t).normalized()
        b = t.cross(nrm).normalized()
        return p, nrm, b

    def ridge(s):                                 # 0 at ridges, 1 in grooves (s in -1..1)
        return 0.5 - 0.5 * math.cos(math.pi * grooves * (s + 1)) if grooves else 0.0

    S = [-1 + 2 * k / (cols - 1) for k in range(cols)]
    bm = bmesh.new()
    lg = bm.verts.layers.float.new('grad'); lh = bm.verts.layers.float.new('hu'); ll = bm.verts.layers.float.new('lid')
    ring_vs = []
    for j in range(rings):
        v = 1 - (1 - j / (rings - 1)) ** 1.35; ring = []      # rings denser toward the tip
        top, bot = [], []
        for s in S:
            # forked tip: ridge columns reach the end, grooves / edges stop short
            end = 1 - fork * max(ridge(s), abs(s) ** 3)
            u = v * end
            p, nrm, b = at_u(u)
            wprof = (1 + swell * math.sin(math.pi * min(1, u * 2.2))) * (1 - (1 - tip_w) * u ** 1.4)
            w = width * wprof
            th = (width * thick * (1 - u) ** 0.65 + 0.03) * (min(1, 0.12 + u * 7) if flat_root else 1)
            if j == rings - 1:
                th = 0.0                              # tip closes flat: no end cap (a cap shades the tip black)
            env = min(1, u * 5) * (1 - 0.3 * u)            # grooves fade in after the root
            h_top = th * (1 - s * s) ** 0.5 * (1 - groove * env * ridge(s)) - cup * w * s * s * 0.5
            h_bot = -th * 0.35 * (1 - s * s) ** 0.5 - cup * w * s * s * 0.5
            x = s * w / 2
            top.append((p + b * x + nrm * h_top, u, s))
            bot.append((p + b * x + nrm * h_bot, u, s))
        loop = top + bot[::-1][1:-1]
        for co, u, s in loop:
            vv = bm.verts.new(co); vv[lg] = u; vv[lh] = (s + 1) / 2; vv[ll] = lid; ring.append(vv)
        ring_vs.append(ring)
    m = len(ring_vs[0])
    uvl = bm.loops.layers.uv.new('UVMap')
    per = [0.0]                                   # perimeter coordinate of each ring column (studs)
    for k in range(1, m + 1):
        per.append(per[-1] + (ring_vs[rings // 3][k % m].co - ring_vs[rings // 3][k - 1].co).length)
    for j in range(rings - 1):
        a, c = ring_vs[j], ring_vs[j + 1]
        va, vc = Ltot * (1 - (1 - j / (rings - 1)) ** 1.35), Ltot * (1 - (1 - (j + 1) / (rings - 1)) ** 1.35)
        for k in range(m):
            f = bm.faces.new((a[k], a[(k + 1) % m], c[(k + 1) % m], c[k]))
            for lp, uv in zip(f.loops, ((per[k], va), (per[k + 1], va), (per[k + 1], vc), (per[k], vc))):
                lp[uvl].uv = uv            # one clean strip per lock: strands run straight along V
    bm.faces.new(list(reversed(ring_vs[0])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    for pl in me.polygons:
        pl.use_smooth = True
    if lod: o['lod'] = lod
    o['rbx_uv'] = True              # Character.build keeps these UVs (only packs them)
    return assign(o, mat)


def scalp(name, mat, part_x=None, crown=(0.0, 0.45), grow=0.035, nape=True):
    """Scalp shell under the locks (never a bald gap): skull surface grown by `grow`, front edge on the hairline.
    Its strands radiate from the parting / crown (attributes like a lock) so it reads as hair, not as a beret."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=26, ring_count=14, radius=1, location=HC)
    o = bpy.context.object; o.name = name; me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        v.co = _to_skull(HC + v.co, grow) - HC
    kill = []
    for f in bm.faces:
        c = f.calc_center_median() + HC; q = c - HC
        front = q.y < -0.3 and q.z < 0.34 - 0.25 * abs(q.x)        # forehead / face
        low = q.z < (-0.55 if nape else -0.2) or (q.z < 0.0 and q.y < 0.15)   # under the ears, around the face
        if front or low:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    lg = bm.verts.layers.float.new('grad'); lh = bm.verts.layers.float.new('hu'); ll = bm.verts.layers.float.new('lid')
    cx, cy = (part_x if part_x is not None else crown[0]), crown[1]
    for v in bm.verts:
        q = v.co
        az = math.atan2(q.y - (cy if part_x is None else q.y), q.x - cx)
        dist = math.sqrt((q.x - cx) ** 2 + ((q.y - cy) ** 2 if part_x is None else 0) + (SK.z - q.z) ** 2)
        v[lg] = min(0.55, 0.1 + dist * 0.35); v[lh] = (az / math.tau * 9) % 1; v[ll] = 0.5
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.04; sol.offset = -1
    return assign(o, mat)


def _ring_roots(n, el0, el1, az0, az1, rnd, jit=0.06):
    """Roots spread on the scalp: azimuth in degrees (0 = left +X, 90 = back, 180 = right, 270/-90 = face)."""
    out = []
    for k in range(n):
        t = (k + rnd.uniform(-.35, .35)) / max(1, n - 1) if n > 1 else .5
        az = math.radians(az0 + (az1 - az0) * t); el = math.radians(rnd.uniform(el0, el1))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        out.append((HC + Vector((d.x * SK.x, d.y * SK.y, d.z * SK.z)), d))
    return out


# ------------------------------------------------------------------ hairdos
def hairdo(name, mat, style='long', seed=3, length=1.0, volume=1.0, part=0.12, fringe=True, under=None,
           ponytail=None, tie_mat=None, detail=1.0):
    """Complete hairstyle (scalp + 2-3 layers of combed, grooved, forked locks).
    style : 'long'  shoulder-length, parted at x=part, waves, locks over the shoulders, fringe framing the face
            'slick' combed straight back flat on the skull, gathered at the nape (+ponytail if ponytail=length)
            'messy' tousled medium (to the nape), fringe over the forehead, tips flicking out
            'swept' shonen volume: broad locks swept back and up, short fringe
            'short' crop
    length: multiplier; volume: layer spacing / thickness; under: darker material for the under layer;
    detail: lock count multiplier (0.6 = cheaper). Returns a list of objects for ch.add('Head', ...)."""
    rnd = random.Random(seed); out = []; L = length; V = volume
    um = under or mat; N = lambda k: max(1, int(round(k * detail)))
    out.append(scalp(name + '_scalp', um, part_x=part if style == 'long' else None,
                     crown=(0.0, 0.1) if style in ('slick',) else (0.0, 0.45), nape=style != 'short'))
    add = lambda nm, pts, w, mt=mat, **kw: out.append(lock(f'{name}_{nm}', pts, w, mt, **kw))

    if style == 'long':
        # under layer: back + sides, long, darker
        for k, (r, d) in enumerate(_ring_roots(N(9), 20, 45, -30, 210, rnd)):
            dirv = Vector((d.x, d.y, 0)).normalized() * .4 + Vector((0, 0, -1))
            add(f'u{k}', comb(r, dirv, 2.0 * L * rnd.uniform(.9, 1.1), layer=.05 * V, gravity=1.1, cling=.6,
                                wave=.07, rnd=rnd), .55 * rnd.uniform(.9, 1.1), um, grooves=2, fork=.15)
        # main layer: from the parting, combed sideways over the skull then falling (both sides + back)
        for k in range(N(16)):
            side = 1 if k % 2 == 0 else -1; i = k // 2
            y = -0.45 + 1.05 * i / max(1, N(16) // 2 - 1) + rnd.uniform(-.05, .05)
            r = Vector((part + side * .04, y, HC.z + SK.z))
            dirv = Vector((side * 1.0, 0.25 + 0.5 * max(0, y), -0.2))
            ln = (1.8 if y > -.2 else 1.45) * L * rnd.uniform(.88, 1.12)
            add(f'm{k}', comb(r, dirv, ln, layer=.1 * V, gravity=1.0, cling=.55, wave=.09, wave_len=1.1,
                              curl=.04 * rnd.choice((-1, 1)), rnd=rnd), .5 * rnd.uniform(.9, 1.15), grooves=3, fork=.22)
        # back cover (crown down the back)
        for k in range(N(6)):
            x = -.5 + k / max(1, N(6) - 1) + rnd.uniform(-.05, .05)
            add(f'b{k}', comb(Vector((x * .7, .3, HC.z + SK.z)), (x * .4, 1, -.3), 1.8 * L * rnd.uniform(.9, 1.1),
                              layer=.13 * V, gravity=1, cling=.6, wave=.08, rnd=rnd), .52, grooves=3, fork=.2)
        if fringe:  # framing locks: from the parting over the forehead to the temples / cheeks
            for k, side in enumerate((1, -1, 1, -1)):
                x0 = part + side * (.05 + .12 * (k // 2))
                r = Vector((x0, -.5, HC.z + SK.z * .9))
                add(f'f{k}', comb(r, (side * .55, -.45, -.8), (0.9 + .25 * (k // 2)) * L, layer=.14 * V, gravity=.9,
                                  cling=.3, fringe=True, wave=.05, rnd=rnd), .42, grooves=3, fork=.25, thick=.28)
    elif style == 'slick':
        tie = HC + Vector((0, SK.y + .02, -.2))
        for k in range(N(22)):                       # hairline -> over the top -> gathered at the nape tie
            lay = 0 if k < N(22) // 2 else 1; i = k % max(1, N(22) // 2); n2 = max(2, N(22) // 2)
            az = math.radians(-90 + (-70 + 140 * i / (n2 - 1)) + rnd.uniform(-4, 4))   # around the front hairline
            el = math.radians(28 if lay == 0 else 45)
            dd = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
            r = HC + Vector((dd.x * SK.x, dd.y * SK.y, dd.z * SK.z))
            ln = (r - tie).length * 1.45
            add(f's{k}', comb(r, (dd.x * .15, 1, .25), ln, layer=(.05 + .05 * lay) * V, gravity=.2, cling=1.0,
                              jitter=.01, rnd=rnd, target=tie), .5, um if lay == 0 else mat, grooves=4, groove=.45,
                fork=.0, swell=.05, tip_w=.5, thick=.2, cup=.35)
        for k, (r, d) in enumerate(_ring_roots(N(10), 0, 30, -10, 190, rnd)):          # sides and back to the tie
            add(f'side{k}', comb(r, (d.x * .3, 1, .4), (r - tie).length * 1.4, layer=.05 * V, gravity=.2, cling=1.0,
                                 jitter=.01, rnd=rnd, target=tie), .5, um, grooves=3, fork=0, tip_w=.5, thick=.2, cup=.35)
        if tie_mat:
            out.append(blob(name + '_tie', tie + Vector((0, .1, 0)), (.17, .13, .17), tie_mat, subdiv=2, segs=14))
        if ponytail:
            for k in range(N(6)):
                a = math.tau * k / N(6); off = Vector((math.cos(a) * .08, 0, math.sin(a) * .08))
                pts = comb(tie + Vector((0, .12, 0)) + off, (math.cos(a) * .12, .5, -1), ponytail * rnd.uniform(.85, 1.05),
                           layer=.0, gravity=1.2, cling=0, wave=.05, rnd=rnd)
                add(f'p{k}', pts, .3, grooves=2, fork=.3, swell=.35, thick=.45, flat_root=False)
    elif style in ('messy', 'swept', 'short'):
        cfg = {'messy': dict(n=30, ln=(1.0, 1.35), w=.44, grav=.85, cling=.45, up=0.0, back=.2, fork=.3, wave=.06),
               'swept': dict(n=26, ln=(.9, 1.2), w=.5, grav=.45, cling=.7, up=.3, back=1.0, fork=.3, wave=.03),
               'short': dict(n=24, ln=(.6, .8), w=.42, grav=.8, cling=1.0, up=0, back=.3, fork=.12, wave=0)}[style]
        cr = HC + Vector((0, .3, SK.z))                       # crown whorl
        for k in range(N(cfg['n'])):
            lay = 0 if k < N(cfg['n']) * .4 else 1
            az = rnd.uniform(-35, 215) if lay == 0 else rnd.uniform(-60, 240)
            el = rnd.uniform(5, 40) if lay == 0 else rnd.uniform(35, 75 if style != 'short' else 60)
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            r = HC + Vector((d.x * SK.x, d.y * SK.y, d.z * SK.z))
            away = (r - cr); away.z = 0; away = away.normalized() if away.length > 1e-3 else Vector((0, 1, 0))
            sidew = .35 if style == 'swept' else 1.0      # swept: everything goes BACK (no side wings)
            dirv = away * sidew + Vector((0, cfg['back'], cfg['up'])) + Vector((0, 0, -.6 * (1 - lay)))
            ln = rnd.uniform(*cfg['ln']) * L * (1.15 if lay == 0 else 1)
            add(f'l{k}', comb(r, dirv, ln, layer=(.06 + (.07 if style != 'short' else .03) * lay) * V, gravity=cfg['grav'],
                              cling=cfg['cling'], wave=cfg['wave'], curl=.08 if style != 'short' else 0, rnd=rnd, jitter=.15),
                cfg['w'] * rnd.uniform(.85, 1.15), um if lay == 0 else mat, grooves=3, fork=cfg['fork'], thick=.26)
        if fringe:
            nf = N(5 if style == 'messy' else 3)
            for k in range(nf):
                x = -.42 + .84 * k / max(1, nf - 1) + rnd.uniform(-.05, .05)
                r = Vector((x * .8, -.25, HC.z + SK.z * .95))
                dirv = (x * .9 + rnd.uniform(-.2, .2), -1, -.35 if style != 'swept' else .1)
                add(f'f{k}', comb(r, dirv, (0.95 if style == 'messy' else .7) * L * rnd.uniform(.9, 1.1),
                                  layer=.15 * V, gravity=.9 if style != 'swept' else .3, cling=.25, fringe=True,
                                  curl=.05, rnd=rnd, jitter=.1), .46, grooves=3, fork=.3, thick=.3)
    else:
        raise ValueError(style)
    return out


def beard_locks(name, mat, length=0.5, full=True, moustache=True, seed=9, detail=1.0):
    """Beard made of the same grooved locks: jaw / chin locks hugging the lower face and falling to a forked point,
    sideburns joining the hair, moustache. length = below the chin (studs). Keeps the mouth line visible."""
    rnd = random.Random(seed); out = []; N = lambda k: max(1, int(round(k * detail)))
    chin_z = HC.z - 0.62
    xs = [(-.62 + 1.24 * k / (N(9) - 1)) for k in range(N(9))] if full else [-.25, 0, .25]
    for k, x in enumerate(xs):
        edge = abs(x) / .62
        root = Vector((x, -.74 + .25 * edge ** 2, chin_z + .3 + .25 * edge))
        tip = Vector((x * .55, -.8 - .05 * (1 - edge), chin_z - length * (1 - .45 * edge) * rnd.uniform(.9, 1.1)))
        mid = root.lerp(tip, .45) + Vector((0, -.08, 0))
        out.append(lock(f'{name}_j{k}', [root, mid, tip], .32 + .1 * (1 - edge), mat, thick=.35, grooves=2,
                        groove=.35, fork=.25, swell=.2, cup=.1))
    if full:
        for side in (1, -1):        # sideburns
            r = Vector((side * .74, -.25, HC.z + .1)); t = Vector((side * .76, -.5, chin_z + .35))
            out.append(lock(f'{name}_sb{side}', [r, r.lerp(t, .5) + Vector((side * .04, 0, 0)), t], .3, mat, thick=.3,
                            grooves=2, fork=.1))
    if moustache:
        for side in (1, -1):
            r = Vector((side * .04, -.76, chin_z + .44)); m = Vector((side * .2, -.79, chin_z + .4))
            t = Vector((side * .36, -.74, chin_z + .24))
            out.append(lock(f'{name}_mo{side}', [r, m, t], .17, mat, thick=.45, grooves=2, groove=.3, fork=.2,
                            flat_root=False))
    return out


# ------------------------------------------------------------------ paint
def hair_mat(name, base, root=None, tip=None, shine=None, strands=0.45, ring=0.45, ring_at=0.3, edge=0.45,
             jitter=0.06, glow=0.0):
    """Hand-painted hair material (bakes into the Head texture through the Emission path, like toon()).
    base: mid colour; root: near the scalp (darker); tip: ends (lighter / sun-bleached); shine: highlight colour;
    strands: fine strand line contrast; ring: anisotropic highlight band strength at grad=ring_at; edge: darker
    lock borders (separation between locks); jitter: per-lock value variation."""
    def sh(h, k):
        c = hexcol(h); return '#%02x%02x%02x' % tuple(int(255 * min(1, max(0, c[i] * k))) for i in range(3))
    def li(h, k):
        c = hexcol(h); return '#%02x%02x%02x' % tuple(int(255 * (c[i] + (1 - c[i]) * k)) for i in range(3))
    root = root or sh(base, .45); tip = tip or li(base, .18); shine = shine or li(base, .55)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes; Lk = nt.links

    def attr(a):
        n = N.new('ShaderNodeAttribute'); n.attribute_name = a; return n.outputs['Fac']
    def math_(op, a, b=None, c=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: Lk.new(v, n.inputs[i])
        return n.outputs[0]
    def mix(a, b, f, blend='MIX'):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = blend
        if isinstance(f, (int, float)): mx.inputs['Factor'].default_value = f
        else: Lk.new(f, mx.inputs['Factor'])
        for sock, v in ((6, a), (7, b)):
            if isinstance(v, str): mx.inputs[sock].default_value = hexcol(v)
            elif isinstance(v, tuple): mx.inputs[sock].default_value = v
            else: Lk.new(v, mx.inputs[sock])
        return mx.outputs[2]
    def ramp(x, a, b):
        n = N.new('ShaderNodeMapRange'); n.inputs[1].default_value = a; n.inputs[2].default_value = b
        n.interpolation_type = 'SMOOTHSTEP'; Lk.new(x, n.inputs[0]); return n.outputs[0]

    g, h, lid = attr('grad'), attr('hu'), attr('lid')
    col = mix(root, base, ramp(g, 0.0, 0.38))
    col = mix(col, tip, ramp(g, 0.62, 1.0))
    # strand lines: noise stretched along the lock (across = hu * 14, along = grad * 1.2), offset per lock
    cmb = N.new('ShaderNodeCombineXYZ')
    Lk.new(math_('ADD', math_('MULTIPLY', h, 6.0), math_('MULTIPLY', lid, 37.0)), cmb.inputs['X'])
    Lk.new(math_('MULTIPLY', g, 1.2), cmb.inputs['Y']); Lk.new(math_('MULTIPLY', lid, 11.0), cmb.inputs['Z'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.4; nz.inputs['Detail'].default_value = 2
    nz.inputs['Roughness'].default_value = 0.62; Lk.new(cmb.outputs[0], nz.inputs['Vector'])
    fine = N.new('ShaderNodeTexWave'); fine.wave_type = 'BANDS'; fine.bands_direction = 'X'
    fine.inputs['Scale'].default_value = 2.2; fine.inputs['Distortion'].default_value = 1.2
    fine.inputs['Detail'].default_value = 2; Lk.new(cmb.outputs[0], fine.inputs['Vector'])
    dark = math_('MULTIPLY', ramp(nz.outputs['Fac'], 0.42, 0.62), 1.0)
    lines = ramp(fine.outputs['Fac'], 0.82, 0.97)
    col = mix(col, sh(base, .6), math_('MULTIPLY', math_('MAXIMUM', math_('MULTIPLY', dark, .7), lines), strands))
    col = mix(col, li(base, .25), math_('MULTIPLY', ramp(nz.outputs['Fac'], 0.62, 0.8), strands * .6))
    # per-lock value jitter
    col = mix(col, root, math_('MULTIPLY', lid, jitter * 2))
    # lock edges darker (locks read as separate volumes)
    e = math_('POWER', math_('ABSOLUTE', math_('SUBTRACT', math_('MULTIPLY', h, 2.0), 1.0)), 3.0)
    e = math_('MULTIPLY', e, math_('SUBTRACT', 1.0, math_('MULTIPLY', g, 0.8)))   # not at the tips (they'd go black)
    col = mix(col, sh(base, .62), math_('MULTIPLY', e, edge))
    # broken anisotropic highlight band
    if ring:
        off = math_('MULTIPLY', math_('SUBTRACT', lid, .5), .12)
        band = math_('SUBTRACT', 1.0, math_('MINIMUM', math_('MULTIPLY', math_('ABSOLUTE', math_('SUBTRACT', g, math_('ADD', off, ring_at))), 7.0), 1.0))
        streak = ramp(nz.outputs['Fac'], 0.45, 0.6)
        col = mix(col, shine, math_('MULTIPLY', math_('MULTIPLY', band, streak), ring * (1 - 0.6 * 0)))
    em = N.new('ShaderNodeEmission'); Lk.new(col, em.inputs['Color'])
    out = N.new('ShaderNodeOutputMaterial'); Lk.new(em.outputs[0], out.inputs['Surface'])
    m['rbx_rough'] = 0.5; m['rbx_metal'] = 0.0; m['rbx_emit'] = glow
    m['rbx_bevel'] = 0.012   # light-bake edge rounding: thin locks need a small radius (else black tips)
    return m
