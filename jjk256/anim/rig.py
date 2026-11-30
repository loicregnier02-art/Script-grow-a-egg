"""2D cut-out-free character rig: forward kinematics + cel-shaded drawing.

Each character = a SPEC (model sheet: proportions, palette, hair, costume)
and is drawn from a POSE (dict of joint angles).  The drawing is rebuilt every
frame (no sprite reuse), so silhouettes stay clean on any pose.

Angle convention: see core.py (0 = down, 90 = forward/right, 180 = up).
The local frame always faces RIGHT; pose['face'] = -1 mirrors the character.
"""
import math
import skia
from .core import (C, INK, cel, limb_path, catmull, poly, paint, dirv, add, perp, lerp, shifted,
                   mix, with_alpha)

BASE_POSE = dict(x=0, y=0, s=1.0, face=1, torso=180, neck=0, head=0,
                 uaB=-15, faB=20, uaF=15, faF=20,
                 ua2B=-25, fa2B=30, ua2F=25, fa2F=30,
                 thB=-8, shB=-4, thF=10, shF=-6,
                 footB=0, footF=0, fistB=1, fistF=1, fist2B=1, fist2F=1,
                 sqx=1.0, sqy=1.0, wind=(0.0, 0.0),
                 eye=1.0, brow=0.0, mouth=0.0, grin=0.0, look=(0.0, 0.0))


def P(**kw):
    p = dict(BASE_POSE)
    p.update(kw)
    return p


# ---------------------------------------------------------------- FK
def solve(spec, pose):
    L = spec["len"]
    t = pose["torso"]
    tv = dirv(t)
    fwd = perp(tv)  # forward (facing direction) in local frame
    pel = (0.0, 0.0)
    chest = add(pel, tv, L["spine"])
    J = dict(pel=pel, chest=chest, tv=tv, fwd=fwd)
    # shoulders / hips placed with 3/4 depth offsets
    J["shB"] = add(add(chest, fwd, -L["sh_w"] * .35), tv, -6)
    J["shF"] = add(add(chest, fwd, L["sh_w"] * .25), tv, -10)
    J["hipB"] = add(pel, fwd, -L["hip_w"] * .3)
    J["hipF"] = add(pel, fwd, L["hip_w"] * .3)
    base = t - 180
    nk = base + 180 + pose["neck"]
    J["neck"] = add(chest, tv, 2)
    J["headc"] = add(J["neck"], dirv(nk), L["neck"] + L["headR"] * .85)
    J["head_ang"] = nk + pose["head"]
    arms = [("B", "uaB", "faB", J["shB"]), ("F", "uaF", "faF", J["shF"])]
    if spec.get("arms", 2) == 4:
        J["sh2B"] = add(add(chest, tv, -L["spine"] * .28), fwd, -L["sh_w"] * .30)
        J["sh2F"] = add(add(chest, tv, -L["spine"] * .30), fwd, L["sh_w"] * .18)
        arms += [("2B", "ua2B", "fa2B", J["sh2B"]), ("2F", "ua2F", "fa2F", J["sh2F"])]
    for nm, ua, fa, sh in arms:
        a1 = base + pose[ua]
        el = add(sh, dirv(a1), L["ua"])
        a2 = a1 + pose[fa]
        wr = add(el, dirv(a2), L["fa"])
        J["el" + nm], J["wr" + nm], J["a_fa" + nm] = el, wr, a2
        J["hand" + nm] = add(wr, dirv(a2), L["hand"] * .55)
    for nm in ("B", "F"):
        a1 = base + pose["th" + nm]
        kn = add(J["hip" + nm], dirv(a1), L["th"])
        a2 = a1 + pose["sh" + nm]
        an = add(kn, dirv(a2), L["shin"])
        J["kn" + nm], J["an" + nm], J["a_sh" + nm] = kn, an, a2
    return J


def to_world(pose, p):
    s = pose["s"]
    return (pose["x"] + p[0] * s * pose["face"] * pose["sqx"], pose["y"] + p[1] * s * pose["sqy"])


# ---------------------------------------------------------------- parts
def draw_hand(cv, spec, wr, ang, fist, col, shade, light, lw, R):
    if spec.get("hand_fn"):
        return spec["hand_fn"](cv, spec, wr, ang, fist, col, shade, light, lw, R)
    d = dirv(ang)
    n = perp(d)
    if fist >= .5:
        c = add(wr, d, R * 1.0)
        pts = [add(add(c, d, -R * .9), n, R * .85), add(add(c, d, R * .7), n, R * 1.0),
               add(add(c, d, R * 1.15), n, R * .1), add(add(c, d, R * .8), n, -R * .95),
               add(add(c, d, -R * .9), n, -R * .8)]
        path = catmull(pts, True, .6)
        cel(cv, path, col, shade, light, R * .45, lw)
        for k in (-.45, .05, .5):  # knuckle lines
            a = add(add(c, d, R * .55), n, R * k)
            b = add(add(c, d, R * .95), n, R * (k + .02))
            cv.drawLine(*a, *b, paint(INK, stroke=lw * .55))
    else:
        c = add(wr, d, R * 1.2)
        pts = [add(wr, n, R * .7), add(add(c, d, R * .2), n, R * .95), add(add(c, d, R * 1.5), n, R * .55),
               add(add(c, d, R * 1.7), n, -R * .1), add(add(c, d, R * 1.2), n, -R * .75),
               add(add(c, d, R * .3), n, -R * 1.25), add(wr, n, -R * .7)]
        path = catmull(pts, True, .5)
        cel(cv, path, col, shade, light, R * .4, lw)
        for k in (-.2, .2):
            a = add(add(c, d, R * .4), n, R * k)
            b = add(add(c, d, R * 1.4), n, R * (k * .8))
            cv.drawLine(*a, *b, paint(INK, stroke=lw * .45))


def draw_arm(cv, spec, pose, J, nm, light, lw, back=False):
    L, col = spec["len"], spec["col"]
    sh, el, wr = J["sh" + nm], J["el" + nm], J["wr" + nm]
    sleeve = spec.get("sleeve")  # None | (colour, shade, 'long'|'short')
    dark = back and spec.get("dim_back", True)
    skin, skin_s = col["skin"], col["skin_s"]
    if dark:
        skin = mix(skin, skin_s, .45)
    w = L["arm_w"]
    up = limb_path(sh, el, w * 1.05, w * .78, bulge=w * .30, bulge_side=1)
    fa = limb_path(el, wr, w * .80, w * .58, bulge=w * .22, bulge_side=-1, bulge_at=.3)
    if sleeve:
        sc, ss = sleeve[0], sleeve[1]
        if dark:
            sc = mix(sc, ss, .4)
        cel(cv, up, sc, ss, light, w * .55, lw)
        if sleeve[2] == "long":
            cel(cv, fa, sc, ss, light, w * .5, lw)
            cuff = limb_path(add(wr, dirv(J["a_fa" + nm]), -w * .4), wr, w * .66, w * .64)
            cel(cv, cuff, sc, ss, light, 0, lw)
        else:
            cel(cv, fa, skin, skin_s, light, w * .5, lw)
    else:
        cel(cv, up, skin, skin_s, light, w * .55, lw)
        cel(cv, fa, skin, skin_s, light, w * .5, lw)
    # costume details on forearm (bands, bandages)
    for band in spec.get("fa_bands", []):
        t0, t1, bc = band
        a = (lerp(el[0], wr[0], t0), lerp(el[1], wr[1], t0))
        b = (lerp(el[0], wr[0], t1), lerp(el[1], wr[1], t1))
        cv.drawPath(limb_path(a, b, w * .75, w * .66), paint(bc))
    fist = pose.get("fist" + nm, 1)
    draw_hand(cv, spec, wr, J["a_fa" + nm], fist, skin, skin_s, light, lw, L["hand"] * .62)
    # elbow crease
    cv.drawLine(*add(el, perp(dirv(J["a_fa" + nm])), -w * .5), *add(el, dirv(J["a_fa" + nm]), w * .2),
                paint(INK, stroke=lw * .4))


def draw_leg(cv, spec, pose, J, nm, light, lw, back=False):
    L, col = spec["len"], spec["col"]
    hip, kn, an = J["hip" + nm], J["kn" + nm], J["an" + nm]
    pc, ps = col["pants"], col["pants_s"]
    if back:
        pc = mix(pc, ps, .35)
    w = L["leg_w"]
    wind = pose["wind"]
    if spec.get("pants") == "hakama":
        # wide flowing trouser leg: one smooth shape hip -> ankle, flaring
        sa = J["a_sh" + nm]
        d = dirv(sa)
        n = perp(d)
        flare = w * 1.55
        fl = (wind[0] * -10, wind[1] * -6)
        pts = [add(hip, perp(dirv(sa)), w * 1.25), add(kn, n, w * 1.25),
               add(add(an, n, flare), fl), add(add(an, d, w * .35), fl),
               add(add(an, n, -flare * .9), fl), add(kn, n, -w * 1.15), add(hip, perp(dirv(sa)), -w * 1.15)]
        path = catmull(pts, True, .45)
        cel(cv, path, pc, ps, light, w * .9, lw)
        # cloth folds
        for k in (-.4, .1, .5):
            a = add(kn, n, w * k)
            b = add(add(an, n, flare * k * 1.2), d, -w * .3)
            cv.drawPath(catmull([a, ((a[0] + b[0]) / 2 + n[0] * 6, (a[1] + b[1]) / 2 + n[1] * 6), b], False),
                        paint(INK, stroke=lw * .45))
        # ankle wrap (Sukuna)
        if spec.get("ankle_wrap"):
            cv.drawPath(limb_path(add(an, d, w * .15), add(an, d, w * .55), w * .55, w * .5), paint(INK))
    else:
        th = limb_path(hip, kn, w * 1.15, w * .9, bulge=w * .2, bulge_side=1)
        sh = limb_path(kn, an, w * .9, w * .7, bulge=w * .15, bulge_side=-1, bulge_at=.3)
        cel(cv, th, pc, ps, light, w * .6, lw)
        cel(cv, sh, pc, ps, light, w * .55, lw)
    # foot / shoe
    fa = J["a_sh" + nm] + 90 + pose.get("foot" + nm, 0)
    fd = dirv(fa)
    toe = add(an, fd, L["foot"])
    heel = add(an, fd, -L["foot"] * .25)
    d2 = dirv(J["a_sh" + nm])
    pts = [add(heel, d2, -4), add(toe, d2, -2), add(toe, d2, w * .55), add(heel, d2, w * .6)]
    shoe = spec["col"].get("shoe", INK)
    cel(cv, catmull(pts, True, .35), shoe, mix(shoe, INK, .5), light, 3, lw)


def draw_torso(cv, spec, pose, J, light, lw):
    L, col = spec["len"], spec["col"]
    tv, fw = J["tv"], J["fwd"]
    S, w = L["spine"], L["torso_w"]

    def P_(v, u):
        return add(add(J["pel"], fw, v * w), tv, u * S)

    pts = [P_(.30, -.02), P_(.24, .32), P_(.33, .62), P_(.45, .80), P_(.32, .99), P_(.05, 1.06),
           P_(-.30, .99), P_(-.40, .80), P_(-.28, .45), P_(-.34, .12), P_(-.20, -.06)]
    path = catmull(pts, True, .5)
    top = spec.get("top", "bare")
    if top == "bare":
        cel(cv, path, col["skin"], col["skin_s"], light, w * .16, lw)
        # anatomy lines: pec, abs
        cv.drawPath(catmull([P_(.40, .74), P_(.15, .70), P_(.02, .78)], False), paint(INK, stroke=lw * .6))
        for u in (.55, .42, .30):
            cv.drawLine(*P_(.10, u), *P_(.26, u + .01), paint(INK, stroke=lw * .4))
        cv.drawLine(*P_(.10, .68), *P_(.10, .25), paint(INK, stroke=lw * .4))
    else:
        cel(cv, path, col["top"], col["top_s"], light, w * .18, lw)
        if top == "vest":   # Choso: white shirt seen at chest V + dark vest
            v = catmull([P_(.20, 1.0), P_(.30, .62), P_(.36, .95)], True, .3)
            cv.drawPath(v, paint(col["shirt"]))
        if top == "jacket":  # zip / collar line
            cv.drawLine(*P_(.27, .97), *P_(.24, .05), paint(INK, stroke=lw * .5))
    # waist sash / belt
    if spec.get("pants") == "hakama":
        sash = poly([P_(.34, .06), P_(.29, .20), P_(-.34, .22), P_(-.38, .06)])
        cel(cv, sash, col.get("sash", INK), INK, light, 2, lw)
    for fn in spec.get("torso_fx", []):
        fn(cv, spec, pose, J, P_, lw)


def draw_head(cv, spec, pose, J, light, lw, R=None, detail=1.0):
    """Head in 3/4 view facing right.  Unit = head radius R.
    spec['head_fn'](cv, spec, pose, lw_, light) replaces the human head."""
    L, col = spec["len"], spec["col"]
    if spec.get("head_fn"):
        R = R or L["headR"]
        cv.save()
        cv.translate(*J["headc"])
        cv.rotate(180 - J["head_ang"])
        cv.scale(R, R)
        spec["head_fn"](cv, spec, pose, lw / R, light)
        cv.restore()
        return
    R = R or L["headR"]
    c = J["headc"]
    rot = 180 - J["head_ang"]
    wind = pose["wind"]
    cv.save()
    cv.translate(*c)
    cv.rotate(rot)
    cv.scale(R, R)
    lw_ = lw / R

    def pp(x, y):
        return (x, y)

    # neck (two-tone, tucked under the jaw)
    neck = catmull([(-0.40, 0.40), (0.34, 0.76), (0.42, 1.65), (-0.46, 1.65)], True, .2)
    cel(cv, neck, col["skin"], col["skin_s"], light, .10, lw_)
    cv.drawPath(catmull([(-0.30, 0.55), (0.32, 0.86), (0.34, 1.12), (-0.32, 0.92)], True, .3), paint(col["skin_s"]))
    hair_fn = spec.get("hair_back")
    if hair_fn:
        hair_fn(cv, spec, pose, lw_, wind)
    # skull + face silhouette (3/4, facing right, sharp anime chin)
    face = catmull([(-0.92, -0.20), (-0.70, -0.85), (0.00, -1.10), (0.62, -0.88), (0.86, -0.42),
                    (0.90, -0.20), (0.86, -0.06), (0.94, 0.14), (0.86, 0.46), (0.70, 0.76),
                    (0.50, 0.98), (0.34, 0.96), (0.02, 0.66), (-0.40, 0.42), (-0.80, 0.25)], True, .5)
    cel(cv, face, col["skin"], col["skin_s"], light, .10, lw_)
    # scalp hair mass above the hairline (drawn OVER the skull)
    hl = spec.get("hairline")
    if hl:
        below = poly(list(hl) + [(2.0, 3.0), (-2.0, 3.0)])
        cap = skia.Op(shifted(face, 0, 0), below, skia.PathOp.kDifference_PathOp)
        grow = catmull([(-1.0, -0.2), (-0.78, -0.95), (0.0, -1.18), (0.66, -0.96), (0.92, -0.45), (0.2, -0.3)], True)
        cap = skia.Op(cap, skia.Op(grow, below, skia.PathOp.kDifference_PathOp), skia.PathOp.kUnion_PathOp)
        cel(cv, cap, spec.get("cap_col", col.get("hair")), spec.get("cap_col_s", col.get("hair_s")), light, .12, lw_)
    # cheek / jaw form shadow
    cv.drawPath(catmull([(0.05, 0.66), (0.34, 0.92), (0.30, 0.80), (0.14, 0.62)], True, .5), paint(col["skin_s"]))
    # ear
    ear = catmull([(-0.34, -0.08), (-0.20, -0.14), (-0.13, 0.04), (-0.22, 0.24), (-0.33, 0.17)], True)
    cel(cv, ear, col["skin"], col["skin_s"], light, .05, lw_ * .8)
    cv.drawPath(catmull([(-0.27, -0.04), (-0.19, 0.04), (-0.25, 0.14)], False), paint(INK, stroke=lw_ * .5))
    # eyes: sharp JJK-style almond eyes, near + far (foreshortened)
    ex = pose.get("eye", 1.0)
    look = pose.get("look", (0, 0))
    brow = pose.get("brow", 0.0)
    for (cx, cy, sc) in ((0.40, -0.10, 1.0), (0.80, -0.11, .55)):
        h = 0.13 * max(0.04, ex)
        wdt = 0.21 * sc
        eye = catmull([(cx - wdt, cy + .03), (cx - wdt * .2, cy - h), (cx + wdt, cy - h * .35), (cx + wdt * .2, cy + h * .55)], True, .5)
        cv.drawPath(eye, paint(C("#F7F2EA")))
        if ex > .15:
            cv.save()
            cv.clipPath(eye, doAntiAlias=True)
            ir = 0.095 * (sc ** .5)
            ic = (cx + look[0] * .07 + .03 * sc, cy - .01 + look[1] * .05)
            cv.drawCircle(*ic, ir, paint(col["eye"]))
            cv.drawCircle(ic[0], ic[1] - ir * .45, ir * 1.0, paint(with_alpha(INK, .35)))
            cv.drawCircle(*ic, ir * .45, paint(INK))
            cv.drawCircle(ic[0] - ir * .32, ic[1] - ir * .38, ir * .26, paint(C("#FFFFFF")))
            cv.restore()
        # thick upper lash line flicking past the outer corner
        cv.drawPath(catmull([(cx - wdt * 1.1, cy + .04), (cx - wdt * .2, cy - h * 1.08), (cx + wdt * 1.15, cy - h * .45),
                             (cx + wdt * 1.35, cy - h * .2)], False), paint(INK, stroke=lw_ * 2.0))
        cv.drawLine(cx - wdt * .2, cy + h * .62, cx + wdt * .6, cy + h * .5, paint(INK, stroke=lw_ * .55))
        # brow: brow>0 angry (inner end pulled down toward the nose)
        cv.drawPath(catmull([(cx - wdt * 1.0, cy - .25 - brow * .03), (cx, cy - .29 + brow * .02),
                             (cx + wdt * 1.1, cy - .24 + brow * .11)], False), paint(INK, stroke=lw_ * 1.7))
    # nose (tip breaks the contour in 3/4) + mouth
    cv.drawPath(catmull([(0.90, 0.02), (1.00, 0.22), (0.88, 0.26)], False), paint(INK, stroke=lw_ * .8))
    cv.drawPath(catmull([(0.84, 0.27), (0.74, 0.30), (0.80, 0.24)], True), paint(col["skin_s"]))
    m = pose.get("mouth", 0.0)
    g = pose.get("grin", 0.0)
    if m > 0.05:
        mo = catmull([(0.52, 0.53 - g * .05), (0.68, 0.49 - g * .07), (0.84, 0.47 - g * .1), (0.70, 0.55 + m * .22)], True, .5)
        cv.drawPath(mo, paint(C("#3A1418")))
        if g > .3:
            cv.drawPath(poly([(0.54, 0.53 - g * .05), (0.68, 0.50 - g * .07), (0.82, 0.48 - g * .1), (0.70, 0.535 - g * .02)]),
                        paint(C("#F4F0EA")))
        cv.drawPath(mo, paint(INK, stroke=lw_ * .8))
    else:
        cv.drawPath(catmull([(0.55, 0.56 - g * .04), (0.70, 0.54), (0.83, 0.52 - g * .1)], False),
                    paint(INK, stroke=lw_ * .9))
    for fn in spec.get("face_fx", []):
        fn(cv, spec, pose, lw_, detail)
    # front hair
    hair_fn = spec.get("hair_front")
    if hair_fn:
        hair_fn(cv, spec, pose, lw_, wind)
    cv.restore()


def tufts(cv, col, shade, defs, lw_, wind, light=(-1.0, -.8), depth=.12, scalp=(-0.05, -0.18), sr=.95):
    """Hair as clumps: (root_angle_deg, tip_dx, tip_dy, half_width_deg, bend).
    Root sits on a scalp circle; tips sweep with wind (secondary motion)."""
    path = skia.Path()
    out = None
    for ang, dx, dy, hw, bend in defs:
        a0, a1 = math.radians(ang - hw), math.radians(ang + hw)
        r0 = (scalp[0] + math.sin(a0) * sr, scalp[1] - math.cos(a0) * sr)
        r1 = (scalp[0] + math.sin(a1) * sr, scalp[1] - math.cos(a1) * sr)
        rc = ((r0[0] + r1[0]) / 2, (r0[1] + r1[1]) / 2)
        tip = (rc[0] + dx - wind[0] * .35 * abs(dy + .3), rc[1] + dy - wind[1] * .25)
        nx, ny = -(tip[1] - rc[1]), tip[0] - rc[0]
        m0 = ((r0[0] + tip[0]) / 2 + nx * bend, (r0[1] + tip[1]) / 2 + ny * bend)
        m1 = ((r1[0] + tip[0]) / 2 + nx * bend, (r1[1] + tip[1]) / 2 + ny * bend)
        t = skia.Path()
        t.moveTo(*r0); t.quadTo(*m0, *tip); t.quadTo(*m1, *r1); t.close()
        out = t if out is None else skia.Op(out, t, skia.PathOp.kUnion_PathOp)
    cap = catmull([(scalp[0] + math.sin(math.radians(a)) * sr * 1.02, scalp[1] - math.cos(math.radians(a)) * sr * 1.02)
                   for a in range(-160, 100, 20)], True)
    out = skia.Op(out, cap, skia.PathOp.kUnion_PathOp) if out is not None else cap
    cel(cv, out, col, shade, light, depth, lw_)
    return out


def bangs(cv, col, shade, defs, lw_, wind, light=(-1.0, -.8), depth=.1):
    """Front locks: (root_x, root_y, tip_dx, tip_dy, width, bend)."""
    out = None
    for x, y, dx, dy, w, bend in defs:
        tip = (x + dx - wind[0] * .2, y + dy - wind[1] * .15)
        t = skia.Path()
        t.moveTo(x - w, y); t.quadTo((x - w + tip[0]) / 2 + bend, (y + tip[1]) / 2, *tip)
        t.quadTo((x + w + tip[0]) / 2 + bend, (y + tip[1]) / 2, x + w, y); t.close()
        out = t if out is None else skia.Op(out, t, skia.PathOp.kUnion_PathOp)
    cel(cv, out, col, shade, light, depth, lw_)
    for x, y, dx, dy, w, bend in defs:
        cv.drawLine(x, y + .02, x + dx * .55, y + dy * .55, paint(INK, stroke=lw_ * .45))


def spikes(cv, col, shade, spikes_def, lw_, wind, light=(-1.0, -.8), base_r=1.0, center=(0, -0.1), depth=.14):
    """Spiky hair: list of (angle_deg, length, half_width_deg)."""
    pts = []
    for ang, ln, hw in spikes_def:
        tip_a = ang + wind[0] * -9
        a0 = math.radians(ang - hw)
        a1 = math.radians(ang + hw)
        ta = math.radians(tip_a)
        pts.append((center[0] + math.sin(a0) * base_r, center[1] - math.cos(a0) * base_r))
        pts.append((center[0] + math.sin(ta) * (base_r + ln) + wind[0] * -.15 * ln,
                    center[1] - math.cos(ta) * (base_r + ln) + wind[1] * -.1 * ln))
        pts.append((center[0] + math.sin(a1) * base_r, center[1] - math.cos(a1) * base_r))
    path = poly(pts)
    cel(cv, path, col, shade, light, depth, lw_)
    return path


def draw_character(cv, spec, pose, light=(-1.0, -0.8), lw=3.2, ghosts=None):
    """Full body.  Draw order handles depth for a 3/4 view facing right."""
    J = solve(spec, pose)
    cv.save()
    cv.translate(pose["x"], pose["y"])
    cv.scale(pose["s"] * pose["face"] * pose["sqx"], pose["s"] * pose["sqy"])
    li = (light[0] * pose["face"], light[1])
    lw_ = lw / pose["s"]
    four = spec.get("arms", 2) == 4
    for fn in spec.get("behind_all", []):
        fn(cv, spec, pose, J, lw_)
    if four:
        draw_arm(cv, spec, pose, J, "2B", li, lw_, back=True)
    draw_arm(cv, spec, pose, J, "B", li, lw_, back=True)
    draw_leg(cv, spec, pose, J, "B", li, lw_, back=True)
    draw_leg(cv, spec, pose, J, "F", li, lw_)
    for fn in spec.get("behind_torso", []):
        fn(cv, spec, pose, J, lw_)
    draw_torso(cv, spec, pose, J, li, lw_)
    draw_head(cv, spec, pose, J, li, lw_)
    if four:
        draw_arm(cv, spec, pose, J, "2F", li, lw_)
    draw_arm(cv, spec, pose, J, "F", li, lw_)
    for fn in spec.get("front_fx", []):
        fn(cv, spec, pose, J, lw_)
    cv.restore()
    return {k: to_world(pose, v) for k, v in J.items() if isinstance(v, tuple) and len(v) == 2}


def draw_multiples(cv, spec, poses, light, alpha=.28):
    """Anime 'multiples' / smear ghosts for very fast motion."""
    for i, p in enumerate(poses):
        cv.saveLayerAlpha(None, int(255 * alpha * (i + 1) / (len(poses) + 1)))
        draw_character(cv, spec, p, light, lw=0.0)
        cv.restore()


def portrait(cv, spec, x, y, R, ang=180, light=(-1.0, -0.8), lw=4.0, face=1, **expr):
    """Close-up head (same model as the full body -> on-model close-ups)."""
    pose = P(**expr)
    cv.save()
    cv.translate(x, y)
    cv.scale(face, 1)
    J = dict(headc=(0.0, 0.0), head_ang=ang)
    col = spec["col"]
    top = col.get("top", col["skin"]); top_s = col.get("top_s", col["skin_s"])
    if spec.get("top") == "bare":
        top, top_s = col["skin"], col["skin_s"]
    if spec.get("bust_col"):
        top, top_s = spec["bust_col"]
    bust = catmull([(-0.45 * R, 1.1 * R), (0.45 * R, 1.25 * R), (1.6 * R, 1.9 * R), (2.2 * R, 3.6 * R),
                    (-2.6 * R, 3.6 * R), (-2.0 * R, 1.7 * R)], True, .4)
    cel(cv, bust, top, top_s, (light[0] * face, light[1]), R * .12, lw)
    for fn in spec.get("bust_fx", []):
        fn(cv, spec, R, lw)
    draw_head(cv, spec, pose, J, (light[0] * face, light[1]), lw, R=R)
    cv.restore()
