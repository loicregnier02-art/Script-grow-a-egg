"""Model sheets — "Le réveil" (original characters).

REN KAGURA — young exorcist, 19. Messy dark-teal hair with one white streak
    in the fringe, gold eyes, long charcoal coat worn open over a white
    high-neck shirt, dark trousers, boots, red prayer-bead cord on the left
    wrist, ink-stained fingertips. Technique: cursed calligraphy ink
    (brush-stroke blades, seals). Calm, a little insolent.
LE FLÉAU DU QUAI — a curse born from a stopped station clock. Very tall and
    lanky, bone-grey skin with visible ribs, tattered conductor's cape,
    head = cracked clock face with a single teal eye in the centre,
    long three-clawed hands, slightly digitigrade legs.
"""
import math
import os
import sys
import skia

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jjk256"))
from anim.core import C, INK, cel, catmull, poly, paint, lerp, mix, with_alpha, dirv, perp, add  # noqa: E402
from anim.rig import tufts, bangs  # noqa: E402

# ---------------------------------------------------------------- REN
REN_COL = dict(skin=C("#EDCBB2"), skin_s=C("#BF968A"), hair=C("#233A40"), hair_s=C("#0F1B1F"),
               top=C("#2F3138"), top_s=C("#18191E"), shirt=C("#EEEBE4"), shirt_s=C("#B6B4C0"),
               pants=C("#23252C"), pants_s=C("#111216"), eye=C("#D9A23A"), shoe=C("#1B1A1E"),
               streak=C("#ECF1F2"), bead=C("#B3262E"), ink=C("#0B0A10"))


def ren_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    tufts(cv, c["hair"], c["hair_s"], [
        (-150, -0.50, 0.55, 16, -.06), (-125, -0.70, 0.30, 15, -.05), (-100, -0.72, 0.02, 14, -.03),
        (-72, -0.55, -0.28, 14, .02), (-45, -0.25, -0.45, 13, .04), (-18, 0.05, -0.50, 12, .04)], lw, wind)


def ren_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    bangs(cv, c["hair"], c["hair_s"], [(0.05, -0.95, 0.40, 0.70, .17, .06), (0.35, -0.90, 0.38, 0.62, .15, .05),
                                       (0.62, -0.74, 0.30, 0.55, .12, .04)], lw, wind)
    # white streak lock
    bangs(cv, c["streak"], C("#AEB8BC"), [(0.50, -0.86, 0.30, 0.66, .07, .04)], lw, wind)


def ren_torso_fx(cv, spec, pose, J, P_, lw):
    c = spec["col"]
    # open coat: white shirt panel down the front + lapels
    shirt = catmull([P_(.10, 1.02), P_(.30, .98), P_(.34, .55), P_(.30, .05), P_(.12, .05), P_(.08, .55)], True, .3)
    cel(cv, shirt, c["shirt"], c["shirt_s"], (-1, -.8), 3, lw)
    cv.drawPath(poly([P_(.10, 1.02), P_(.22, .70), P_(.14, .66), P_(.04, .98)]), paint(c["top_s"]))
    cv.drawPath(poly([P_(.30, .98), P_(.40, .74), P_(.33, .70)]), paint(c["top_s"]))
    cv.drawLine(*P_(.10, .30), *P_(.32, .30), paint(INK, stroke=lw * .5))


def ren_coat_tails(cv, spec, pose, J, lw):
    c = spec["col"]
    tv, fw = J["tv"], J["fwd"]
    pel = J["pel"]
    wx, wy = pose["wind"]
    flap = math.sin(pose.get("_t", 0) * .35) * 8
    back = add(pel, fw, -40)
    front = add(pel, fw, 30)
    hem_b = (back[0] - 50 - wx * 130 + flap, back[1] + 185 - wy * 40)
    hem_f = (front[0] - 25 - wx * 80, front[1] + 175 - wy * 30)
    pts = [add(back, tv, 30), add(pel, fw, 5), (front[0] - 20 - wx * 20, front[1] + 90), hem_f,
           ((hem_f[0] + hem_b[0]) / 2 - wx * 50, (hem_f[1] + hem_b[1]) / 2 + 12), hem_b,
           (back[0] - 24 - wx * 60, back[1] + 100)]
    path = catmull(pts, True, .45)
    cel(cv, path, mix(c["top"], c["top_s"], .3), c["top_s"], (-1, -.8), 10, lw)
    cv.drawPath(catmull([(back[0] - 6, back[1] + 40), (back[0] - 20 - wx * 50, back[1] + 150)], False), paint(INK, stroke=lw * .6))


def ren_hand(cv, spec, wr, ang, fist, col, shade, light, lw, R):
    """Human hand with ink-stained fingertips."""
    from anim.rig import draw_hand
    s2 = dict(spec)
    s2.pop("hand_fn")
    draw_hand(cv, s2, wr, ang, fist, col, shade, light, lw, R)
    d = dirv(ang)
    tip = add(wr, d, R * (2.0 if fist < .5 else 1.9))
    cv.drawCircle(*tip, R * .38, paint(with_alpha(spec["col"]["ink"], .85)))


SPEC_REN = dict(
    name="Ren Kagura", arms=2, pants="slim", top="jacket",
    len=dict(spine=124, neck=17, headR=29, ua=82, fa=78, hand=26, th=106, shin=104, foot=36,
             sh_w=70, hip_w=48, torso_w=84, arm_w=15, leg_w=16.5),
    col=REN_COL, sleeve=(REN_COL["top"], REN_COL["top_s"], "long"),
    fa_bands=[(.86, .93, REN_COL["bead"])],
    hairline=[(-0.95, 0.30), (-0.55, -0.20), (-0.10, -0.50), (0.35, -0.62), (0.80, -0.55), (1.10, -0.52)],
    hair_back=ren_hair_back, hair_front=ren_hair_front, torso_fx=[ren_torso_fx], behind_all=[ren_coat_tails],
    hand_fn=ren_hand,
)

# ---------------------------------------------------------------- LE FLÉAU DU QUAI
CUR_COL = dict(skin=C("#CBC6BA"), skin_s=C("#8C8782"), pants=C("#2C2F38"), pants_s=C("#15171D"),
               cape=C("#2F4448"), cape_s=C("#172326"), face=C("#ECE6D6"), face_s=C("#B9B1A0"),
               rim=C("#3A3236"), eye=C("#3FE0C8"), shoe=C("#8C8782"))


def clock_head(cv, spec, pose, lw, light):
    """Cracked station-clock head with one central eye. pose: eye (0..1),
    tick (clock-hand angle, deg), crack (0..1), shatter (0..1)."""
    c = spec["col"]
    sh = pose.get("shatter", 0.0)
    if sh >= 1:
        return
    cv.save()
    if sh > 0:
        cv.scale(1 + sh * .2, 1 + sh * .2)
    # neck stalk
    cel(cv, catmull([(-0.20, 0.70), (0.22, 0.70), (0.18, 1.7), (-0.18, 1.7)], True, .2), c["skin"], c["skin_s"], light, .08, lw)
    face = skia.Path()
    face.addCircle(0, 0, 1.15)
    cel(cv, face, c["rim"], INK, light, .1, lw * 1.2)
    inner = skia.Path()
    inner.addCircle(0, 0, 0.98)
    cel(cv, inner, c["face"], c["face_s"], light, .12, lw)
    for k in range(12):
        a = math.radians(k * 30)
        r0, r1 = (.78, .94) if k % 3 else (.70, .94)
        cv.drawLine(math.sin(a) * r0, -math.cos(a) * r0, math.sin(a) * r1, -math.cos(a) * r1,
                    paint(INK, stroke=lw * (1.4 if k % 3 == 0 else .7)))
    # hands of the clock (behind the eye)
    tick = pose.get("tick", 0.0)
    for ang, ln, w in ((tick, .80, .7), (tick * 1 / 12 + 300, .55, 1.2)):
        a = math.radians(ang)
        cv.drawLine(0, 0, math.sin(a) * ln, -math.cos(a) * ln, paint(INK, stroke=lw * w * 1.6))
    # eye
    eo = max(0.02, pose.get("eye", 1.0))
    e = catmull([(-0.46, 0.0), (0.0, -0.30 * eo), (0.46, 0.0), (0.0, 0.30 * eo)], True, .55)
    cv.drawPath(e, paint(C("#F6F4EE")))
    if eo > .1:
        cv.save()
        cv.clipPath(e, doAntiAlias=True)
        lk = pose.get("look", (0, 0))
        cv.drawCircle(lk[0] * .12, lk[1] * .08, .22, paint(c["eye"]))
        cv.drawCircle(lk[0] * .12, lk[1] * .08, .22, paint(with_alpha(c["eye"], .6), blur=.08))
        cv.drawOval(skia.Rect.MakeXYWH(lk[0] * .12 - .04, lk[1] * .08 - .16, .08, .32), paint(INK))
        cv.drawCircle(lk[0] * .12 - .07, lk[1] * .08 - .08, .05, paint(C("#FFFFFF")))
        cv.restore()
    cv.drawPath(e, paint(INK, stroke=lw * 1.3))
    # cracks (grow with pose['crack'])
    cr = pose.get("crack", 0.15)
    for (pts) in ([(0.62, -0.75), (0.45, -0.40), (0.52, -0.20), (0.30, 0.05)],
                  [(-0.80, 0.50), (-0.45, 0.35), (-0.40, 0.10), (-0.10, 0.02)],
                  [(0.10, 0.95), (0.18, 0.60), (0.02, 0.35)],
                  [(-0.30, -0.92), (-0.25, -0.55), (-0.05, -0.30)]):
        n = max(2, int(round(len(pts) * min(1, cr * 1.2 + .3))))
        cv.drawPath(poly(pts[:n], closed=False), paint(INK, stroke=lw * .9))
    cv.restore()


def cur_torso_fx(cv, spec, pose, J, P_, lw):
    for u in (.85, .74, .63, .52):   # ribs
        cv.drawPath(catmull([P_(-.25, u), P_(.05, u - .04), P_(.32, u + .02)], False), paint(INK, stroke=lw * .6))
    cv.drawLine(*P_(.06, .95), *P_(.06, .30), paint(INK, stroke=lw * .5))


def cur_cape(cv, spec, pose, J, lw):
    c = spec["col"]
    tv, fw, ch = J["tv"], J["fwd"], J["chest"]
    wx, wy = pose["wind"]
    top_b = add(ch, fw, -45)
    top_f = add(ch, fw, 25)
    L = 300
    pts = [top_f, top_b]
    n = 9
    for i in range(n + 1):        # jagged tattered hem
        t = i / n
        x = lerp(top_b[0] - 70 - wx * 160, top_f[0] - 10 - wx * 90, t)
        y = lerp(top_b[1] + L - wy * 60, top_f[1] + L * .8 - wy * 40, t) + (34 if i % 2 else 0)
        pts.append((x, y))
    cel(cv, poly(pts), c["cape"], c["cape_s"], (-1, -.8), 12, lw)
    # collar
    cv.drawPath(poly([add(top_b, tv, 14), add(top_f, tv, 16), add(top_f, tv, -8), add(top_b, tv, -10)]), paint(c["cape_s"]))


def claw(cv, spec, wr, ang, fist, col, shade, light, lw, R):
    d = dirv(ang)
    n = perp(d)
    palm = [add(wr, n, R * .8), add(add(wr, d, R * 1.4), n, R * .9), add(add(wr, d, R * 1.5), n, -R * .9), add(wr, n, -R * .8)]
    cel(cv, catmull(palm, True, .4), col, shade, light, R * .3, lw)
    spread = 0.25 if fist >= .5 else 1.0
    for k in (-1, 0, 1):
        base = add(add(wr, d, R * 1.4), n, R * .6 * k)
        a = math.atan2(d[1], d[0]) + k * .35 * spread
        dd = (math.cos(a), math.sin(a))
        mid = add(base, dd, R * 1.6)
        tip = add(add(mid, dd, R * 1.4), perp(dd), R * .5 * (1 if fist >= .5 else .2))
        f = poly([add(base, perp(dd), R * .28), mid, tip, add(mid, perp(dd), -R * .15), add(base, perp(dd), -R * .28)])
        cel(cv, f, col, shade, light, R * .15, lw)
        cv.drawPath(poly([tip, add(tip, dd, -R * .5), add(tip, perp(dd), -R * .2)]), paint(INK))


SPEC_CURSE = dict(
    name="Le Fléau du Quai", arms=2, pants="slim", top="bare",
    len=dict(spine=150, neck=26, headR=40, ua=128, fa=132, hand=34, th=130, shin=140, foot=40,
             sh_w=70, hip_w=40, torso_w=74, arm_w=11, leg_w=12.5),
    col=CUR_COL, head_fn=clock_head, hand_fn=claw, torso_fx=[cur_torso_fx], behind_all=[cur_cape],
    bust_col=(CUR_COL["cape"], CUR_COL["cape_s"]),
    fa_bands=[(.0, .12, C("#2C2F38"))],
)
