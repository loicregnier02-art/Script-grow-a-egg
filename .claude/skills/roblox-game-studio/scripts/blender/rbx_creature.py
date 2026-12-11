"""RELL Seas-style CREATURE / MOUNT parts (round 8) - built on rbx_blender (painted(), finalize(), bake_painted()).

The RELL mounts (crab with an island + shipwreck on its back, yellow croc, humpback whale with a saddle) are NOT
blobs with thin tentacle legs. What makes them read:
  * CHUNKY SEGMENTED limbs: each segment swells in the middle and pinches at the joint, a thin LIGHT BAND at
    every joint, a ROW OF CONICAL SPIKES along the top edge, cream underside (painted(split=...)).
  * HUGE two-tone PINCERS (palm + 2 curved fingers, cream tips, spikes on top).
  * A FACE: big eyes with a painted iris + pupil + glint and an ANGRY LID, a brow ridge, a WIDE TOOTHY MOUTH
    (cigar optional) -> character, not a prop.
  * A STORY on the back: island (grass with drips over the edge, sand, rocks), shipwreck with mast + pirate flag,
    treasure boulder; or a saddle with straps, buckles and a bedroll.
  * Painted two-tone colour (top colour -> lighter top light, sharp cream/white belly), AO in creases.

Functions (all return Blender objects or lists of them, to be passed to finalize()):
  loft(name, pts, radii, mat, sides, flat, up, subdiv)      tube through points, per-point radius or (w, h); r=0 -> point
  horn(name, p0, p1, p2, r0, mat, ...)                       curved tapered cone (fingers, teeth, spikes, tusks, horns)
  spike_row(name, pts, radii, mat, count, length, ...)       conical spikes along the TOP of a tube
  seg_leg(name, joints, radii, mat, tip_mat, band_mat, ...)  chunky segmented spiky leg ending in a point
  pincer(name, joints, radii, mat, tip_mat, band_mat, ...)   arm segments + big claw (palm + fixed finger + dactyl)
  creature_eye(name, center, r, iris, lid_mat, side, ...)    eyeball + iris + pupil + glint + angry lid + brow
  toothy_mouth(name, center, width, height, lip_mat, ...)    grin with lips, upper/lower teeth, optional cigar
  island(name, center, rx, ry, h, side_mat, grass_mat, ...)  rock chunk with grass cap (dripping edge), sand, rocks
  shipwreck(name, loc, length, wood, sail, emblem, ...)      tilted hull with planks, mast, yard, bowsprit, flag + skull
  treasure(name, loc, r, mat)                                knobbly golden boulder / egg
  anchor(name, loc, size, mat, fwd)                          anchor emblem (pirate theme) flush on a surface
  saddle(name, loc, width, length, leather, strap, ...)      seat + pommel + cantle + body straps + buckles + bedroll
  scutes(name, pts, radii, mat, ...)                         flat ridge plates along a back (croc, dragon)
  rig_parts(obj, bones, name)                                RIGID rig: every loose part -> its nearest bone (robust)
  key_rot(arm, bone, frame, axis, deg)                       world-axis rotation key about the bone head
  walk_cycle(arm, legs, frames, swing, lift)                 alternating tripod walk for N legs
Coordinates: 1 unit = 1 stud, the creature faces -Y, its left is +X, up is +Z.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Quaternion
from rbx_blender import painted, blob, prim, assign, _link, _select_only, spikes

V = lambda p: Vector(p) if not isinstance(p, Vector) else p.copy()

# ------------------------------------------------------------------ core geometry
def _ring_frames(pts, up):
    """Parallel-transported (T, S, U) frames along a polyline (no flips on vertical tubes)."""
    n = len(pts); U = V(up); out = []
    for i in range(n):
        T = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        U = U - T * U.dot(T)
        if U.length < 1e-5:
            U = T.orthogonal()
        U.normalize(); S = T.cross(U).normalized(); out.append((T, S, U))
    return out

def _loft_bm(bm, pts, radii, sides=12, flat=1.0, up=(0, 0, 1), shape=None):
    """shape = optional closed cross-section [(x, y)...] in unit coords (x along S/width, y along U/height)."""
    pts = [V(p) for p in pts]; rings = []
    if shape:
        sides = len(shape)
    for p, r, (T, S, U) in zip(pts, radii, _ring_frames(pts, up)):
        rw, rh = (r * flat, r) if not isinstance(r, (tuple, list)) else r
        if max(rw, rh) < 1e-4:
            rings.append([bm.verts.new(p)]); continue
        sec = shape or [(math.cos(a), math.sin(a)) for a in (2 * math.pi * k / sides for k in range(sides))]
        rings.append([bm.verts.new(p + S * x * rw + U * y * rh) for x, y in sec])
    new = []
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for k in range(sides):
            k1 = (k + 1) % sides
            if len(a) == 1:
                new.append(bm.faces.new((a[0], b[k1], b[k])))
            elif len(b) == 1:
                new.append(bm.faces.new((a[k], a[k1], b[0])))
            else:
                new.append(bm.faces.new((a[k], a[k1], b[k1], b[k])))
    for r in (rings[0], rings[-1]):
        if len(r) > 2:
            new.append(bm.faces.new(r))
    bmesh.ops.recalc_face_normals(bm, faces=new)
    return new

def _obj(name, bm, mat, subdiv=1, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    for p in me.polygons:
        p.use_smooth = smooth
    if subdiv:
        o.modifiers.new('sub', 'SUBSURF').levels = subdiv
    return assign(o, mat)

def loft(name, pts, radii, mat, sides=12, flat=1.0, up=(0, 0, 1), subdiv=1, smooth=True, shape=None):
    """Tube through pts. radii[i] = r (width = r*flat, height = r) or (w, h). r = 0 -> pointed end.
    A tube with only 2-3 rings + subdiv pinches into a spindle: give it subdiv=0 (barrels, straps, rods)."""
    bm = bmesh.new(); _loft_bm(bm, pts, radii, sides, flat, up, shape); return _obj(name, bm, mat, subdiv, smooth)

def bez(p0, p1, p2, n=8):
    p0, p1, p2 = V(p0), V(p1), V(p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (k / (n - 1) for k in range(n))]

def horn(name, p0, p1, p2, r0, mat, n=8, sides=10, flat=1.0, power=1.0, subdiv=1, up=(0, 0, 1), t0=0.0, t1=1.0, shape=None):
    """Curved tapered cone along a quadratic bezier (t0..t1 = the part of it to build, for two-colour fingers)."""
    pts = bez(p0, p1, p2, 40); i0, i1 = int(t0 * 39), int(t1 * 39)
    idx = [round(i0 + (i1 - i0) * k / (n - 1)) for k in range(n)]
    radii = [r0 * max(0.0, 1 - i / 39) ** power for i in idx]
    return loft(name, [pts[i] for i in idx], radii, mat, sides, flat, up, subdiv, shape=shape)

def spike_row(name, pts, radii, mat, count, length, base=None, lean=0.55, hook=0.18, spread=0.0, up=(0, 0, 1),
              seed=1, jitter=0.25, t0=0.15, t1=0.85, sides=10):
    """`count` cones along the TOP (local up) of the tube pts/radii, leaning toward the tube end, slightly hooked."""
    rnd = random.Random(seed); pts = [V(p) for p in pts]; fr = _ring_frames(pts, up); bm = bmesh.new()
    for k in range(count):
        t = t0 + (t1 - t0) * (k + .5) / count; f = t * (len(pts) - 1); i = min(int(f), len(pts) - 2); u = f - i
        p = pts[i].lerp(pts[i + 1], u); r = radii[i] + (radii[i + 1] - radii[i]) * u
        r = r if not isinstance(r, (tuple, list)) else r[1]
        T, S, U = fr[i]; side = spread * (1 if k % 2 else -1)
        n_ = (U + S * side).normalized(); d = (n_ + T * lean).normalized()
        L = length * rnd.uniform(1 - jitter, 1 + jitter); b = (base or length * .38) * rnd.uniform(.85, 1.15)
        root = p + n_ * r * .78
        _loft_bm(bm, bez(root - d * b * .4, root + d * L * .5, root + d * L + T * L * hook, 5),
                 [b, b * .8, b * .5, b * .22, 0], sides, 1.0, T)
    return _obj(name, bm, mat, subdiv=0, smooth=True)

# ------------------------------------------------------------------ limbs
# cross-sections (x = sideways/S, y = up/U), unit size
CREST = [(0, 1), (.42, .64), (.62, .14), (.56, -.42), (.28, -.8), (-.28, -.8), (-.56, -.42), (-.62, .14), (-.42, .64)]  # ridge on top
BLADE = [(0, 1), (.36, .45), (.32, -.45), (0, -1), (-.32, -.45), (-.36, .45)]                                          # flat claw finger

def bumps(target, count, r, mat, seed=1, where=None, flat=.5, name=None):
    """Little domes scattered on target's surface (shell pores / warts / barnacles): the RELL crab shell is covered
    with them. where(co, normal) filters placement (e.g. lambda c, n: n.z > -.2)."""
    rnd = random.Random(seed); dg = bpy.context.evaluated_depsgraph_get(); ev = target.evaluated_get(dg); me = ev.to_mesh()
    mw = target.matrix_world; nm = mw.to_3x3().inverted().transposed()
    faces = [(mw @ p.center, (nm @ p.normal).normalized(), p.area) for p in me.polygons]; ev.to_mesh_clear()
    if where:
        faces = [f for f in faces if where(f[0], f[1])]
    if not faces:
        return None
    bm = bmesh.new()
    for _ in range(count):
        co, n, _a = rnd.choices(faces, [f[2] for f in faces])[0]; R = r * rnd.uniform(.7, 1.25)
        res = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=1)
        M = Matrix.Translation(co) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((R, R, R * flat, 1))
        bmesh.ops.transform(bm, matrix=M, verts=res['verts'])
    return _obj(name or target.name + '_bumps', bm, mat, subdiv=0, smooth=True)

def seg_leg(name, joints, radii, mat, tip_mat=None, band_mat=None, spikes_per=3, spike_len=None, flat=1.0,
            up=(0, 0, 1), seed=1, sides=12, point=True, shape=CREST, n_bumps=5, bump_mat=None, spike_mat=None):
    """RELL crab leg v2: every segment = CREST section (tall, ridge on top, flat-ish underside), swells, then ends in a
    FLARED LIP (socket) with a light band; the next segment starts INSIDE that socket. Spikes along the ridge, little
    bump domes on the sides, last segment = shell base + flat cream BLADE point. joints: points, radii: one per joint."""
    J = [V(p) for p in joints]; out = []; sh = shape
    for i in range(len(J) - 1):
        A, B, ra, rb = J[i], J[i + 1], radii[i], radii[i + 1]; last = point and i == len(J) - 2
        lerp = lambda t: ra + (rb - ra) * t
        if last:
            ts = (0, .08, .35, .6); prof = [ra * .78, ra * .96, ra * .86, ra * .6]
            tb = (.55, .72, .88, 1); out.append(loft(f'{name}_t{i}', [A.lerp(B, t) for t in tb], [ra * .64, ra * .44, ra * .22, 0],
                                                     tip_mat or mat, 8, flat, up, shape=BLADE))
        else:
            ts = (0, .07, .3, .62, .84, .92, 1.0)
            prof = [lerp(t) * k for t, k in zip(ts, (.78, .95, 1.07, 1.04, 1.1, 1.15, 1.02))]
        pts = [A.lerp(B, t) for t in ts]; rr = [(p * flat, p) for p in prof]
        seg = loft(f'{name}_s{i}', pts, rr, mat, sides, 1.0, up, shape=sh); out.append(seg)
        if band_mat and not last:
            bt = (.88, .93, .985); bp = [A.lerp(B, t) for t in bt]; br = [lerp(t) * k for t, k in zip(bt, (1.12, 1.19, 1.08))]
            out.append(loft(f'{name}_b{i}', bp, [(p * flat, p) for p in br], band_mat, sides, 1.0, up, shape=sh))
        if spikes_per:
            sl = spike_len or (ra + rb) * .62
            out.append(spike_row(f'{name}_k{i}', pts, prof, spike_mat or mat, max(1, spikes_per - (1 if last else 0)), sl,
                                 base=(ra + rb) * .2, up=up, seed=seed * 31 + i, t0=.2, t1=.78 if not last else .45, spread=.3))
        if n_bumps:
            out.append(bumps(seg, n_bumps, (ra + rb) * .045, bump_mat or mat, seed=seed * 7 + i, name=f'{name}_d{i}', where=lambda c, n: n.z > -.3))
    return out

def pincer(name, joints, radii, mat, tip_mat, band_mat=None, claw_len=1.6, claw_r=.7, open_deg=28, inward=.35,
           up=(0, 0, 1), seed=5, spikes_on=True, n_bumps=16, spike_mat=None):
    """Arm (seg_leg without point) + HUGE claw: CREST palm that swells, spike ridge + bumps on top, lower fixed finger
    and upper dactyl (BLADE section, open_deg apart) curving inward, red base -> CREAM tip, small biting teeth."""
    out = seg_leg(name + '_arm', joints, radii, mat, None, band_mat, 2 if spikes_on else 0, up=up, seed=seed, point=False, spike_mat=spike_mat)
    P = V(joints[-1]); D = (P - V(joints[-2])).normalized(); _, S, U = _ring_frames([P - D, P], up)[1]
    inn = -S if S.dot(-P) > 0 else S
    inn = Vector((inn.x, inn.y, 0)).normalized() if abs(inn.z) < .9 else inn
    palm = [P + D * claw_len * t for t in (0, .12, .4, .72, .92, 1.0)]
    prof = [claw_r * a for a in (.62, .92, 1.16, 1.14, .98, .8)]
    po = loft(name + '_palm', palm, [(p * .78, p) for p in prof], mat, 14, 1.0, U, shape=CREST); out.append(po)
    if band_mat:
        out.append(loft(name + '_pband', [P + D * claw_len * .02, P + D * claw_len * .06], [(claw_r * .52, claw_r * .68), (claw_r * .55, claw_r * .7)],
                        band_mat, 14, 1.0, U, shape=CREST))
    if spikes_on:
        out.append(spike_row(name + '_pk', palm, prof, spike_mat or mat, 5, claw_r * .6, base=claw_r * .2, up=U, seed=seed + 7, t0=.12, t1=.85, spread=.4))
    if n_bumps:
        out.append(bumps(po, n_bumps, claw_r * .055, mat, seed=seed + 3, name=name + '_pd', where=lambda c, n: n.z > -.3))
    L = claw_len * 1.1; E = palm[-1]; rot = Quaternion(S, math.radians(open_deg))
    for nm, root, dirv, bend, r0 in (('fix', E - U * claw_r * .3, D, U * .22, claw_r * .62),
                                      ('dac', E + U * claw_r * .32 - D * claw_len * .1, rot @ D, -U * .38, claw_r * .56)):
        p1 = root + dirv * L * .55 + inn * L * inward * .4
        p2 = root + dirv * L + inn * L * inward + bend * L
        out.append(horn(f'{name}_{nm}a', root, p1, p2, r0, mat, n=6, up=U, t0=0, t1=.5, shape=BLADE, flat=1.0))
        out.append(horn(f'{name}_{nm}b', root, p1, p2, r0 * 1.04, tip_mat, n=7, up=U, t0=.45, t1=1, shape=BLADE, flat=1.0))
        for k in range(4):
            t = .25 + .15 * k; q = bez(root, p1, p2, 20)[int(t * 19)]; bite = (-U if nm == 'dac' else U)
            rr = r0 * (1 - t) * .8
            out.append(horn(f'{name}_{nm}t{k}', q + bite * rr * .5, q + bite * rr * 1.0, q + bite * rr * 1.45 + dirv * rr * .3,
                            rr * .38, tip_mat, n=4, sides=6, subdiv=0))
    return out

def plate_grid(name, ell_center, ell_radii, mat, az=(-35, 35), el=(-55, -5), cols=3, rows=2, depth=.07, gap=.12, fwd=(0, -1, 0)):
    """Rounded flat plates laid ON an ellipsoid body (crab sternum / croc belly scutes / armoured belly): az/el = angle
    range (degrees) around the fwd axis; each plate follows the surface normal, small gaps show the darker body."""
    C, R = V(ell_center), V(ell_radii); out = []; q = V(fwd).normalized().to_track_quat('-Y', 'Z').to_matrix()
    da, de = (az[1] - az[0]) / cols, (el[1] - el[0]) / rows
    for i in range(cols):
        for j in range(rows):
            A = math.radians(az[0] + da * (i + .5)); E = math.radians(el[0] + de * (j + .5))
            d = q @ Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E)))
            p = C + Vector((d.x * R.x, d.y * R.y, d.z * R.z)); n = Vector((d.x / R.x, d.y / R.y, d.z / R.z)).normalized()
            w = math.radians(da) * (R.x + R.y) / 2 * (1 - gap) / 2 * math.cos(E) ** .3; h = math.radians(de) * R.z * (1 - gap) / 2 * 1.1
            o = blob(f'{name}{i}{j}', (0, 0, 0), (w, depth, h), mat, segs=14, subdiv=1)
            o.matrix_world = Matrix.Translation(p) @ n.to_track_quat('-Y', 'Z').to_matrix().to_4x4() @ o.matrix_world
            out.append(o)
    return out

def crab_head(name, center, r, shell, cream, lip_mat, iris='#9ae03a', cigar=True, antennae=2.4, seed=2):
    """The RELL crab's little FACE pod at the front of the shell: round head, eyes close together on stalks with angry
    lids, long thin curling antennae, a wide toothy grin (+ cigar), two small mouth arms with tiny pincers."""
    C = V(center); out = [blob(name + '_head', C, (r * 1.15, r * .95, r * .82), shell, segs=20)]
    out.append(bumps(out[0], 10, r * .07, shell, seed=seed, where=lambda c, n: n.z > 0, name=name + '_hd'))
    out += toothy_mouth(name + '_mouth', C + Vector((0, -r * .9, -r * .22)), r * 1.55, r * .5, lip_mat, grin=.22, cigar=cigar,
                        n_up=6, n_low=3, bulge=.25)
    for s in (1, -1):
        base = C + Vector((s * r * .22, -r * .35, r * .62)); eye = C + Vector((s * r * .48, -r * .7, r * 1.75))
        out += creature_eye(f'{name}_eye{s}', eye, r * .38, iris, shell, side=s, fwd=(s * .2, -1, .05), angry=28, lid=.3,
                            stalk_from=base, stalk_mat=shell, stalk_r=r * .14)
        a0 = C + Vector((s * r * .55, -r * .45, r * .55))           # long antenna + short one, from beside the stalks
        for k, (Lk, sp) in enumerate(((antennae, 1.0), (antennae * .6, .7))):
            pts = bez(a0, a0 + Vector((s * Lk * .35 * sp, -.25, Lk * .75)), a0 + Vector((s * Lk * .85 * sp, Lk * .35, Lk * .7)), 14)
            out.append(loft(f'{name}_ant{s}{k}', pts, [r * .05 * (1 - i / 13) + .008 for i in range(14)], shell, 6, subdiv=0))
        arm0 = C + Vector((s * r * .75, -r * .45, -r * .55)); arm1 = C + Vector((s * r * .62, -r * 1.05, -r * .35))
        out.append(loft(f'{name}_marm{s}', [arm0, arm0.lerp(arm1, .5) + Vector((0, 0, -r * .1)), arm1], [r * .16, r * .15, r * .13], shell, 8))
        for d in (1, -1):
            out.append(horn(f'{name}_mcl{s}{d}', arm1, arm1 + Vector((s * -.05, -r * .2, d * r * .12)), arm1 + Vector((-s * r * .15, -r * .32, d * r * .04)),
                            r * .09, cream, n=5, sides=6, subdiv=0))
    return out

def drape(name, pts, radii, mat, arc=(-25, 205), thick=.07, up=(0, 0, 1), subdiv=1):
    """Cloth/blanket/shell lying OVER a body tube: same path + radii as the body (radii x1.05-1.1), cross-section =
    an arc (degrees, 90 = top) with a thickness -> saddle blanket hanging down both sides, croc saddle-shell, cape."""
    a0, a1 = [math.radians(x) for x in arc]; n = 14
    outer = [(math.cos(a0 + (a1 - a0) * k / n), math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    k = 1 - thick; shape = outer + [(x * k, y * k) for x, y in outer[::-1]]
    return loft(name, pts, radii, mat, up=up, subdiv=subdiv, shape=shape)

def barrel(name, loc, h, r, wood, band, rot=(0, 0, 0)):
    """Small barrel prop (bulged staves + 2 iron bands)."""
    out = [loft(name, [(0, 0, -h / 2), (0, 0, -h * .25), (0, 0, h * .25), (0, 0, h / 2)], [r * .85, r, r, r * .85], wood, 14, up=(1, 0, 0), subdiv=0)]
    for z in (-h * .3, h * .3):
        out.append(loft(f'{name}_b{z:.2f}', [(0, 0, z - .03), (0, 0, z + .03)], [r * 1.02, r * 1.02], band, 14, up=(1, 0, 0), subdiv=0))
    M = Matrix.Translation(V(loc)) @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
    return _place(out, M)

# ------------------------------------------------------------------ face
def _place(objs, M):
    for o in objs:
        o.matrix_world = M @ o.matrix_world
    return objs

def creature_eye(name, center, r, iris='#7ad040', lid_mat=None, side=1, fwd=(0, -1, 0), angry=22, lid=.12,
                 brow_mat=None, stalk_from=None, stalk_mat=None, stalk_r=None):
    """3D cartoon eye: white ball, painted iris disc (dark top -> light bottom), pupil, glint, ANGRY lid (a cut
    sphere cap sloping down toward the nose) and an optional brow ridge. stalk_from = point on the body -> stalk."""
    white = painted('eye_white', '#fbfaf4', '#dcd8cc', ao=.25, noise=.02)
    irm = painted('iris_' + iris.strip('#'), _shade(iris, .55), _shade(iris, -.35), ao=.1, noise=.03)
    pup = painted('eye_pupil', '#120c10', '#000000', ao=0, noise=0)
    glint = painted('eye_glint', '#ffffff', '#ffffff', ao=0, noise=0, emit=.6)
    loc = []
    loc.append(blob(name + '_ball', (0, 0, 0), (r, r, r), white, segs=20))
    loc.append(blob(name + '_iris', (side * r * .06, -r * .8, -r * .02), (r * .62, r * .28, r * .64), irm, segs=18))
    loc.append(blob(name + '_pupil', (side * r * .06, -r * .99, -r * .02), (r * .3, r * .1, r * .34), pup, segs=12))
    loc.append(blob(name + '_glint', (side * r * .06 - r * .24, -r * 1.06, r * .06), (r * .12, r * .05, r * .12), glint, subdiv=1, segs=10))
    if lid_mat:
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=12, radius=r * 1.1)
        a = math.radians(angry); n_ = Vector((-side * math.sin(a), -.18, math.cos(a))).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, r * lid), plane_no=n_, clear_inner=True)
        lo = _obj(name + '_lid', bm, lid_mat, subdiv=1)
        so = lo.modifiers.new('sol', 'SOLIDIFY'); so.thickness = r * .14; so.offset = 1
        lo.modifiers.move(1, 0); loc.append(lo)
        if brow_mat or lid_mat:
            b0 = Vector((-side * r * .95, -r * .55, r * (lid + .95) - side * 0)); b2 = Vector((side * r * 1.0, -r * .35, r * 1.25))
            b0.z -= math.sin(a) * r * .55; b2.z += math.sin(a) * r * .25
            loc.append(loft(name + '_brow', [b0, b0.lerp(b2, .5) + Vector((0, -r * .15, r * .12)), b2],
                            [(r * .16, r * .09), (r * .2, r * .1), (r * .06, r * .04)], brow_mat or lid_mat, 10, 1.0))
    q = V(fwd).normalized().to_track_quat('-Y', 'Z'); M = Matrix.Translation(V(center)) @ q.to_matrix().to_4x4()
    _place(loc, M)
    if stalk_from is not None:
        c = V(center); s0 = V(stalk_from); sr = stalk_r or r * .45
        loc.append(loft(name + '_stalk', [s0, s0.lerp(c, .5) + Vector((0, 0, r * .2)), c - (c - s0).normalized() * r * .6],
                        [sr * 1.3, sr, sr * .9], stalk_mat or lid_mat, 10))
    return loc

def _shade(h, k):
    """lighter (k>0) / darker (k<0) hex."""
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    c = [int(x + (255 - x) * k) if k > 0 else int(x * (1 + k)) for x in c]
    return '#%02x%02x%02x' % tuple(max(0, min(255, x)) for x in c)

def toothy_mouth(name, center, width, height, lip_mat, teeth_mat=None, n_up=7, n_low=4, grin=.25, depth=.25,
                 fwd=(0, -1, 0), cigar=False, snaggle=True, inner='#3a0d14', bulge=.18):
    """Wide cartoon grin on a -Y facing surface: dark mouth inside, upper + lower lip tubes, triangular teeth (one
    snaggle tooth), optional cigar with an ember. grin > 0 corners up (smug), < 0 corners down (angry)."""
    tm = teeth_mat or painted('teeth', '#fffbea', '#e2d6b0', ao=.25, noise=.02)
    im = painted('mouth_in_' + inner.strip('#'), inner, _shade(inner, -.5), ao=.3, noise=0)
    w, h = width / 2, height; g = grin * h; loc = []
    loc.append(blob(name + '_in', (0, depth * .75, g * .4 - h * .05), (w * .9, depth * .7, h * .5), im, segs=18))
    up = bez((-w, 0, g), (0, -h * bulge * 2, h * .55), (w, 0, g), 14)
    lo = bez((-w, 0, g), (0, -h * bulge * 1.5, -h * .62), (w, 0, g), 14)
    lr = h * .12
    loc.append(loft(name + '_lipU', up, [lr * .5] + [lr] * 12 + [lr * .5], lip_mat, 10))
    loc.append(loft(name + '_lipL', lo, [lr * .5] + [lr * 1.1] * 12 + [lr * .5], lip_mat, 10))
    for k in range(n_up):
        t = .14 + .72 * k / max(1, n_up - 1); p = bez((-w, 0, g), (0, -h * bulge * 2, h * .55), (w, 0, g), 30)[int(t * 29)]
        L = h * (.5 if not (snaggle and k == n_up // 2 + 1) else .8); b = h * .16
        p = p + Vector((0, -lr * .3, -lr * .4))
        loc.append(loft(f'{name}_tu{k}', [p, p + Vector((0, -b * .1, -L * .55)), p + Vector((0, 0, -L))], [(b, b * .55), (b * .6, b * .4), 0],
                        tm, 6, 1, (0, -1, 0), subdiv=0))
    for k in range(n_low):
        t = .2 + .6 * k / max(1, n_low - 1); p = lo[int(t * 13)] + Vector((0, -lr * .3, lr * .4))
        L = h * (.42 if k != 1 else .62); b = h * .15
        loc.append(loft(f'{name}_tl{k}', [p, p + Vector((0, 0, L * .55)), p + Vector((0, 0, L))], [(b, b * .55), (b * .6, b * .4), 0],
                        tm, 6, 1, (0, -1, 0), subdiv=0))
    if cigar:
        cm = painted('cigar', '#7a4422', '#4a2410', ao=.3, noise=.1, lines=.15)
        em = painted('ember', '#ffb040', '#ff5a10', ao=0, noise=0, emit=1.5)
        ash = painted('ash', '#b8b4ac', '#6c6864', ao=.2)
        c0 = Vector((w * .7, -lr * .4, g * .7)); d = Vector((.75, -.45, -.12)).normalized(); L = width * .55
        loc.append(loft(name + '_cig', [c0 - d * .05, c0 + d * L * .5, c0 + d * L], [h * .13, h * .15, h * .15], cm, 10))
        loc.append(loft(name + '_ash', [c0 + d * L, c0 + d * (L + h * .12)], [h * .15, h * .14], ash, 10, subdiv=0))
        loc.append(loft(name + '_emb', [c0 + d * (L + h * .1), c0 + d * (L + h * .18)], [h * .14, h * .1], em, 10, subdiv=0))
    q = V(fwd).normalized().to_track_quat('-Y', 'Z'); M = Matrix.Translation(V(center)) @ q.to_matrix().to_4x4()
    return _place(loc, M)

# ------------------------------------------------------------------ props on the back
def island(name, center, rx, ry, h, side_mat, grass_mat, sand_mat=None, rock_mat=None, seed=3, rocks=4, n=56, rim_mat=None, rim=.2):
    """Floating-chunk island: side_mat body (use the creature's shell when it IS the carapace), grass cap with a
    scalloped edge DRIPPING over the side, a sand patch and low-poly rocks."""
    rnd = random.Random(seed); C = V(center); ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    rad = lambda a: 1 + .06 * math.sin(3 * a + ph[0]) + .04 * math.sin(5 * a + ph[1]) + .03 * math.sin(8 * a + ph[2])
    bm = bmesh.new(); rings = []
    for z, k in ((-h, .82), (-h * .45, 1.0), (0, 1.03)):
        rings.append([bm.verts.new(C + Vector((math.cos(a) * rx * k * rad(a), math.sin(a) * ry * k * rad(a), z)))
                      for a in (2 * math.pi * i / n for i in range(n))])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    out = [_obj(name + '_base', bm, side_mat, subdiv=1)]
    if rim_mat:                                          # raised DISH LIP around the island (RELL crab: island in a red bowl)
        ring = [C + Vector((math.cos(a) * rx * 1.04 * rad(a), math.sin(a) * ry * 1.04 * rad(a), -h * .02)) for a in
                (2 * math.pi * i / 48 for i in range(49))]
        lip = loft(name + '_rim', ring, [(rim * .8, rim)] * 49, rim_mat, 10, up=(0, 0, 1)); out.append(lip)
        out.append(bumps(lip, 26, rim * .3, rim_mat, seed=seed + 5, where=lambda c, n: n.z > .2, name=name + '_rimd'))
    bm = bmesh.new(); top = bm.verts.new(C + Vector((0, 0, h * .22)))
    mid = [bm.verts.new(C + Vector((math.cos(a) * rx * .97 * rad(a), math.sin(a) * ry * .97 * rad(a), h * .1)))
           for a in (2 * math.pi * i / n for i in range(n))]
    edge = [bm.verts.new(C + Vector((math.cos(a) * rx * 1.07 * rad(a), math.sin(a) * ry * 1.07 * rad(a),
                                     -h * (.12 if i % 2 else rnd.uniform(.22, .38)))))
            for i, a in enumerate(2 * math.pi * i / n for i in range(n))]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top, mid[i], mid[j])); bm.faces.new((mid[i], edge[i], edge[j], mid[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    g = _obj(name + '_grass', bm, grass_mat, subdiv=1)
    so = g.modifiers.new('sol', 'SOLIDIFY'); so.thickness = h * .12; g.modifiers.move(1, 0); out.append(g)
    if sand_mat:
        a = rnd.uniform(0, 6.28)
        out.append(blob(name + '_sand', C + Vector((math.cos(a) * rx * .4, math.sin(a) * ry * .4, h * .2)),
                        (rx * .38, ry * .3, h * .12), sand_mat, segs=16))
    if rock_mat:
        for k in range(rocks):
            a = rnd.uniform(0, 6.28); d = rnd.uniform(.45, .85); s = rnd.uniform(.16, .3) * min(rx, ry)
            out.append(blob(f'{name}_rock{k}', C + Vector((math.cos(a) * rx * d, math.sin(a) * ry * d, h * .18 + s * .3)),
                            (s, s * rnd.uniform(.7, 1), s * .7), rock_mat, rot=(rnd.uniform(-20, 20), 0, rnd.uniform(0, 90)), subdiv=0, segs=7))
    return out

def shipwreck(name, loc, length, wood, dark=None, sail=None, emblem=None, metal=None, yaw=0, pitch=10, roll=18,
              mast=True, flag=True):
    """Small wrecked ship (planked hull, broken rail, mast + yard, long bowsprit with a metal tip, pirate flag with a
    white skull + crossed bones). Built along +X then rotated (yaw/pitch/roll degrees) and moved to loc."""
    L = length; dk = dark or painted('wood_dark', '#5a3418', '#2e1a0c', ao=.6, noise=.12, lines=.25)
    out = []; xs = [-.5, -.42, -.15, .15, .38, .5]
    prof = [(.2, .22), (.26, .27), (.28, .3), (.26, .28), (.16, .22), (.01, .14)]
    bm = bmesh.new(); _loft_bm(bm, [(x * L, 0, (.08 if x > .3 else 0) * L * (x - .3) * 4) for x in xs],
                               [(a * L, b * L) for a, b in prof], 16, 1.0, (0, 0, 1))
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, .06 * L), plane_no=(0, 0, 1), clear_outer=True)
    hull = _obj(name + '_hull', bm, wood, subdiv=1); so = hull.modifiers.new('sol', 'SOLIDIFY'); so.thickness = .035 * L
    hull.modifiers.move(1, 0); out.append(hull)
    out.append(prim('cube', name + '_deck', (-.05 * L, 0, -.02 * L), (.36 * L, .2 * L, .015 * L), dk, bevel=.01))
    if mast:
        mt = Vector((-.05 * L, 0, 1.15 * L))
        out.append(loft(name + '_mast', [(-.05 * L, 0, -.1 * L), mt], [.035 * L, .028 * L], dk, 8, subdiv=0))
        out.append(loft(name + '_yard', [(-.05 * L, -.32 * L, .8 * L), (-.05 * L, .32 * L, .82 * L)], [.022 * L, .022 * L], dk, 8, subdiv=0))
        out.append(horn(name + '_sprit', (.48 * L, 0, .08 * L), (.75 * L, 0, .25 * L), (1.05 * L, 0, .45 * L), .03 * L, dk, n=5, sides=8, subdiv=0, power=.4))
        out.append(horn(name + '_tip', (1.0 * L, 0, .42 * L), (1.1 * L, 0, .48 * L), (1.2 * L, 0, .54 * L), .03 * L,
                        metal or painted('iron', '#c8ccd4', '#6a6e78', ao=.3, metal=.7, rough=.35), n=4, sides=8, subdiv=0))
        out.append(loft(name + '_mast2', [(-.36 * L, 0, -.05 * L), (-.38 * L, 0, .72 * L)], [.026 * L, .02 * L], dk, 8, subdiv=0))
        out.append(loft(name + '_yard2', [(-.37 * L, -.2 * L, .55 * L), (-.37 * L, .2 * L, .56 * L)], [.016 * L, .016 * L], dk, 8, subdiv=0))
        out.append(prim('cube', name + '_cabin', (-.36 * L, 0, .06 * L), (.1 * L, .17 * L, .08 * L), wood, bevel=.012 * L))
        for e in ((.48 * L, 0, .08 * L), (-.45 * L, 0, .05 * L)):
            out.append(loft(name + '_rope', [e, mt * .97], [.008 * L, .008 * L], dk, 5, subdiv=0))
        if flag:
            sm = sail or painted('flag', '#273049', '#141a2a', ao=.25, noise=.08)
            em = emblem or painted('flag_skull', '#f4f0e4', '#cfc8b8', ao=.1, noise=.02)
            fw, fh = .55 * L, .4 * L; nx, nz = 10, 6
            bm = bmesh.new(); vs = [[bm.verts.new((-.05 * L - fw * i / nx, .02 * L * math.sin(i * .9 + j * .3) * (i / nx) * 3,
                                                   mt.z - .05 * L - fh * j / nz)) for i in range(nx + 1)] for j in range(nz + 1)]
            rnd = random.Random(int(L * 100))
            for j in range(nz):
                for i in range(nx):
                    if i >= nx - 2 and rnd.random() < (.45 if i == nx - 1 else .2):
                        continue                         # tattered trailing edge (torn pirate flag)
                    bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            fo = _obj(name + '_flag', bm, sm, subdiv=1); so = fo.modifiers.new('sol', 'SOLIDIFY'); so.thickness = .012 * L
            fo.modifiers.move(1, 0); out.append(fo)
            cx, cz = -.05 * L - fw * .5, mt.z - .05 * L - fh * .45
            for s in (-1, 1):                                    # skull + crossed bones on both faces
                y = s * .03 * L
                out.append(blob(f'{name}_skull{s}', (cx, y, cz + .03 * L), (.08 * L, .012 * L, .075 * L), em, segs=12))
                out.append(blob(f'{name}_jaw{s}', (cx, y, cz - .045 * L), (.05 * L, .012 * L, .03 * L), em, segs=10))
                for d in (-1, 1):
                    out.append(loft(f'{name}_bone{s}{d}', [(cx - .13 * L, y, cz - .1 * L * d), (cx + .13 * L, y, cz + .1 * L * d)],
                                    [.022 * L, .016 * L], em, 6, subdiv=0))
    M = Matrix.Translation(V(loc)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'Y') \
        @ Matrix.Rotation(math.radians(roll), 4, 'X')
    return _place(out, M)

def treasure(name, loc, r, mat):
    """Knobbly golden boulder / egg (the yellow ball on the RELL crab's island)."""
    b = blob(name, loc, (r, r, r * 1.08), mat, segs=16)
    return [b, spikes(b, 60, r * .1, r * .16, mat, seed=9, name=name + '_knobs')]

def anchor(name, loc, size, mat, fwd=(0, 1, 0)):
    """Anchor emblem (shank, stock, curved arms with flukes, ring), flush on a surface facing fwd."""
    s = size; out = []
    out.append(loft(name + '_shank', [(0, 0, -.45 * s), (0, 0, .4 * s)], [.06 * s, .06 * s], mat, 8, subdiv=0))
    out.append(loft(name + '_stock', [(-.22 * s, 0, .3 * s), (.22 * s, 0, .3 * s)], [.05 * s, .05 * s], mat, 8, subdiv=0))
    arc = [(math.sin(a) * .34 * s, 0, -.3 * s - math.cos(a) * .2 * s) for a in [math.radians(x) for x in range(-80, 81, 20)]]
    out.append(loft(name + '_arms', arc, [.05 * s] * len(arc), mat, 8, subdiv=0))
    for d in (-1, 1):
        e = Vector(arc[0 if d < 0 else -1])
        out.append(loft(f'{name}_fl{d}', [e, e + Vector((d * .04 * s, 0, .14 * s))], [(.09 * s, .04 * s), 0], mat, 6, subdiv=0))
    bpy.ops.mesh.primitive_torus_add(major_radius=.08 * s, minor_radius=.025 * s, location=(0, 0, .5 * s), rotation=(math.pi / 2, 0, 0))
    out.append(assign(bpy.context.object, mat))
    q = V(fwd).normalized().to_track_quat('-Y', 'Z'); M = Matrix.Translation(V(loc)) @ q.to_matrix().to_4x4()
    return _place(out, M)

def saddle(name, loc, width, length, leather, strap, metal=None, roll_mat=None, girth=None, seat_h=.25, yaw=0):
    """Riding saddle: dished seat, raised pommel (front, -Y) + cantle (back), side flaps, girth straps around the body
    (girth = (rx, rz, cz): ellipse radii + centre height of the body section under the saddle, None = no straps),
    buckles, and a rolled bedroll strapped behind the cantle."""
    w, l = width / 2, length / 2; out = []; m = metal or painted('buckle', '#e8c060', '#8a6420', ao=.3, metal=.7, rough=.3)
    out.append(loft(name + '_seat', [(0, -l, seat_h * .9), (0, -l * .5, seat_h * .35), (0, l * .4, seat_h * .4), (0, l, seat_h * 1.1)],
                    [(w * .6, .08), (w, .1), (w, .1), (w * .7, .09)], leather, 14, 1, (0, 0, 1)))
    out.append(horn(name + '_pommel', (0, -l * .85, seat_h * .7), (0, -l * 1.05, seat_h * 1.6), (0, -l * .95, seat_h * 2.1), w * .28, leather, n=6))
    out.append(loft(name + '_cantle', [(-w * .8, l * .9, seat_h * 1.2), (0, l * 1.05, seat_h * 1.9), (w * .8, l * .9, seat_h * 1.2)],
                    [(.1, .12), (.12, .14), (.1, .12)], leather, 10, 1, (0, -1, 0)))
    for s in (-1, 1):
        out.append(loft(f'{name}_flap{s}', [(s * w * .95, -l * .6, seat_h * .2), (s * w * 1.15, 0, -seat_h * 1.2), (s * w * .95, l * .6, seat_h * .2)],
                        [(.05, l * .35), (.06, l * .45), (.05, l * .35)], leather, 10, 1, (s, 0, 0)))
    if girth:
        rx, rz, cz = girth
        for y in (-l * .35, l * .35):
            ring = [(math.cos(a) * rx * 1.02, y, cz + math.sin(a) * rz * 1.02) for a in [math.radians(t) for t in range(0, 361, 15)]]
            out.append(loft(f'{name}_girth{y:.1f}', ring, [(.04, .16)] * len(ring), strap, 6, 1, (0, 1, 0), subdiv=0))
            out.append(prim('cube', f'{name}_buckle{y:.1f}', (rx * 1.04, y, cz - rz * .25), (.05, .2, .16), m, bevel=.02))
    rm = roll_mat or painted('bedroll', '#5e8a3a', '#2f5020', ao=.5, noise=.06, lines=.2)
    out.append(loft(name + '_roll', [(-w * 1.05, l * 1.3, seat_h * 1.3), (w * 1.05, l * 1.3, seat_h * 1.3)], [w * .3, w * .3], rm, 14))
    for s in (-.5, .5):
        out.append(loft(f'{name}_rs{s}', [(s * w, l * 1.3, seat_h * 1.3 - w * .33), (s * w, l * 1.3, seat_h * 1.3 + w * .33)],
                        [(.05, w * .34), (.05, w * .34)], strap, 10, 1, (0, 1, 0), subdiv=0))
    M = Matrix.Translation(V(loc)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
    return _place(out, M)

def scutes(name, pts, radii, mat, count=10, height=.5, length=None, lean=.3, up=(0, 0, 1), rows=(0,)):
    """Flat ridge plates (croc / dragon back): wide rounded-triangle plates standing on the top of a body tube."""
    pts = [V(p) for p in pts]; fr = _ring_frames(pts, up); bm = bmesh.new()
    for k in range(count):
        t = (k + .5) / count; f = t * (len(pts) - 1); i = min(int(f), len(pts) - 2); u = f - i
        p = pts[i].lerp(pts[i + 1], u); r = radii[i] + (radii[i + 1] - radii[i]) * u; T, S, U = fr[i]
        H = height * (1 - abs(t - .4) * .9); ln = length or (pts[-1] - pts[0]).length / count * .9
        for row in rows:
            root = p + U * r * .85 + S * row
            _loft_bm(bm, [root - T * ln * .5, root + U * H * .6 - T * ln * .1, root + U * H + T * ln * lean],
                     [(ln * .1, ln * .4), (ln * .12, ln * .32), 0], 6, 1.0, S)
    return _obj(name, bm, mat, subdiv=1)

# ------------------------------------------------------------------ rig + anim
def rig_parts(obj, bones, name='Rig', reach=None):
    """RIGID rig for mounts (obj = one mesh or a list of MeshParts): every loose part of the finalized mesh is weighted 100% to the bone nearest to its
    centre (distance to the bone segment minus reach[bone]). Robust where automatic weights fail on many
    disconnected pieces (spikes, teeth, props). bones: [(name, head, tail, parent)]. Returns the armature."""
    reach = reach or {}
    arm = bpy.data.armatures.new(name); ao = _link(bpy.data.objects.new(name, arm))
    _select_only([ao]); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for bn, h, t, p in bones:
        b = arm.edit_bones.new(bn); b.head = h; b.tail = t
        if p:
            b.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    segs = [(bn, Vector(h), Vector(t)) for bn, h, t, _ in bones]
    def dist(p, a, b):
        ab = b - a; u = max(0, min(1, (p - a).dot(ab) / max(ab.length_squared, 1e-9))); return (a + ab * u - p).length
    for ob in (obj if isinstance(obj, (list, tuple)) else [obj]):      # several MeshParts share one rig
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        seen = set(); groups = {bn: ob.vertex_groups.new(name=bn) for bn, *_ in bones}
        for v in bm.verts:
            if v.index in seen:
                continue
            stack = [v]; isl = []; seen.add(v.index)
            while stack:
                x = stack.pop(); isl.append(x.index)
                for e in x.link_edges:
                    o = e.other_vert(x)
                    if o.index not in seen:
                        seen.add(o.index); stack.append(o)
            c = ob.matrix_world @ (sum((bm.verts[i].co for i in isl), Vector()) / len(isl))
            best = min(segs, key=lambda s: dist(c, s[1], s[2]) - reach.get(s[0], 0))[0]
            groups[best].add(isl, 1.0, 'REPLACE')
        bm.free()
        ob.parent = ao; md = ob.modifiers.new('arm', 'ARMATURE'); md.object = ao
    return ao

def key_rot(arm, bone, frame, axis, deg, extra=None):
    """Key a rotation about a WORLD axis through the bone head (extra = (axis, deg) composed after)."""
    pb = arm.pose.bones[bone]; M3 = pb.bone.matrix_local.to_3x3()
    R = Matrix.Rotation(math.radians(deg), 3, V(axis))
    if extra:
        R = Matrix.Rotation(math.radians(extra[1]), 3, V(extra[0])) @ R
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (M3.inverted() @ R @ M3).to_quaternion()
    pb.keyframe_insert('rotation_quaternion', frame=frame)

def walk_cycle(arm, legs, frames=24, swing=14, lift=16, start=1):
    """Alternating walk: legs = [(bone, head(x,y,z), group 0|1)]. Group 0 swings forward lifted while group 1 pushes
    back on the ground, then swap. Loop frames start..start+frames."""
    for bone, head, grp in legs:
        D = Vector((head[0], head[1], 0)).normalized(); A = Vector((0, 0, 1)).cross(D).normalized()
        for k, f in enumerate((0, .25, .5, .75, 1)):
            ph = (f + .5 * grp) % 1.0                      # 0..0.5 = swing (in the air), 0.5..1 = stance
            yaw = swing * math.cos(ph * 2 * math.pi)        # +: back, -: forward (for +X legs)
            up = -lift * math.sin(ph * 2 * math.pi) if ph < .5 else 0
            key_rot(arm, bone, start + round(f * frames), (0, 0, 1), yaw * (1 if head[0] > 0 else -1), extra=(A, up))
