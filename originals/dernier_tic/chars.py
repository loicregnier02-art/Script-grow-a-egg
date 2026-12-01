"""Model sheets — « Le dernier tic » (all original characters & spirits).

Style notes (inspired by the general look of flamboyant 80s-90s shōnen art,
no existing character reused): theatrical twisted poses, hatched shadows,
fashion outfits with graphic motifs, made-up lips, heavy brows, palette that
changes from shot to shot (see recolor()).

LUCIO FERRANTE — 18, slim and tall. Violet-black hair swept back into a tall
    braided crest with a long braid behind. White high-collar jacket with three
    diamond cut-outs down the chest and gold studs, lavender trousers, gold
    pointed shoes, lilac lips.
    Spirit: VELVET ALARM — violet & gold humanoid, metronome crest on the head,
    slit visor, clock-dial chest plate. Whatever it hits starts ticking and
    bursts into a sonic shockwave on the third tick.
DORIAN VASSE — tall, languid. Asymmetric long bob with ribbons, monocle,
    black lips, long magenta coat covered with open-eye motifs, striped trousers.
    Spirit: GLASS CATHEDRAL — angular crystal body with lead lines, gothic-arch
    head with a rose-window face. Turns surfaces into stained glass and fires
    the shards.
"""
import math
import os
import sys
import skia

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jjk256"))
from anim.core import C, INK, cel, catmull, poly, paint, lerp, mix, with_alpha, dirv, perp, add  # noqa: E402
from anim.rig import tufts, bangs  # noqa: E402


def recolor(spec, **cols):
    """Shot-specific palette swap (same model, new colours)."""
    s2 = dict(spec)
    c = dict(spec["col"])
    for k, v in cols.items():
        c[k] = C(v) if isinstance(v, str) else v
    s2["col"] = c
    if "sleeve" in spec and spec["sleeve"]:
        s2["sleeve"] = (c["top"], c["top_s"], spec["sleeve"][2])
    return s2


def lips(color):
    def fx(cv, spec, pose, lw, detail):
        g = pose.get("grin", 0.0)
        m = pose.get("mouth", 0.0)
        up = catmull([(0.52, 0.55 - g * .04), (0.66, 0.50), (0.74, 0.52), (0.84, 0.50 - g * .08), (0.70, 0.56)], True, .5)
        lo = catmull([(0.54, 0.57), (0.70, 0.57 + m * .2), (0.83, 0.53 - g * .06), (0.70, 0.64 + m * .2)], True, .5)
        for p in (up, lo):
            cv.drawPath(p, paint(color))
            cv.drawPath(p, paint(INK, stroke=lw * .7))
        # Araki-ish facial lines: cheek line + strong lower lash + nose bridge
        cv.drawLine(0.34, 0.20, 0.50, 0.30, paint(INK, stroke=lw * .7))
        cv.drawLine(0.25, 0.02, 0.52, 0.04, paint(INK, stroke=lw * .9))
        cv.drawPath(catmull([(0.80, -0.30), (0.88, -0.05), (0.95, 0.14)], False), paint(INK, stroke=lw * .8))
    return fx


# ---------------------------------------------------------------- LUCIO
LUC_COL = dict(skin=C("#F2CBAE"), skin_s=C("#C08A84"), hair=C("#3B2452"), hair_s=C("#1A0F26"),
               top=C("#F3F0E6"), top_s=C("#A9A2C4"), pants=C("#8A72B8"), pants_s=C("#4E3A7A"),
               eye=C("#47C2B0"), shoe=C("#E2B444"), gold=C("#E8B84A"), lip=C("#B98AD6"))


def luc_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    # tall swept-back braided crest
    tufts(cv, c["hair"], c["hair_s"], [
        (-150, -0.55, 0.30, 16, -.05), (-120, -0.95, -0.20, 15, .04), (-90, -1.05, -0.75, 14, .08),
        (-60, -0.70, -1.25, 13, .10), (-30, -0.30, -1.40, 12, .10), (-5, 0.15, -1.25, 12, .06)], lw, wind)
    # braid down the back
    bx, by = -0.95, 0.10
    for k in range(5):
        y = by + k * 0.34 - wind[1] * .1
        x = bx - k * 0.10 - wind[0] * .25 * k
        seg = catmull([(x - .16, y), (x, y - .12), (x + .16, y), (x, y + .22)], True, .6)
        cel(cv, seg, c["hair"], c["hair_s"], (-1, -.8), .06, lw)
    cv.drawCircle(bx - .55 - wind[0] * 1.2, by + 1.75, .1, paint(c["gold"]))


def luc_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    bangs(cv, c["hair"], c["hair_s"], [(0.55, -0.80, 0.45, -0.30, .12, .05)], lw, wind)


def luc_torso_fx(cv, spec, pose, J, P_, lw):
    c = spec["col"]
    for u in (.86, .66, .46):     # diamond cut-outs
        d = poly([P_(.20, u + .08), P_(.30, u), P_(.20, u - .08), P_(.10, u)])
        cv.drawPath(d, paint(c["skin"]))
        cv.drawPath(d, paint(c["gold"], stroke=lw * 1.2))
    for u in (.95, .76, .56, .36):  # gold studs on the collar line
        cv.drawCircle(*P_(.31, u), lw * 2.2, paint(c["gold"]))
    # high collar
    cv.drawPath(poly([P_(-.10, 1.02), P_(.30, 1.02), P_(.34, 1.16), P_(-.12, 1.14)]), paint(c["top"]))
    cv.drawPath(poly([P_(-.10, 1.02), P_(.30, 1.02), P_(.34, 1.16), P_(-.12, 1.14)]), paint(INK, stroke=lw))


SPEC_LUCIO = dict(
    name="Lucio Ferrante", arms=2, pants="slim", top="jacket",
    len=dict(spine=128, neck=18, headR=27, ua=86, fa=82, hand=26, th=114, shin=112, foot=38,
             sh_w=72, hip_w=44, torso_w=80, arm_w=14, leg_w=15),
    col=LUC_COL, sleeve=(LUC_COL["top"], LUC_COL["top_s"], "long"), fa_bands=[(.80, .90, LUC_COL["gold"])],
    hairline=[(-0.95, 0.20), (-0.55, -0.35), (-0.10, -0.62), (0.35, -0.72), (0.80, -0.62), (1.10, -0.60)],
    hair_back=luc_hair_back, hair_front=luc_hair_front, torso_fx=[luc_torso_fx], face_fx=[lips(LUC_COL["lip"])],
)

# ---------------------------------------------------------------- DORIAN
DOR_COL = dict(skin=C("#EFD2BE"), skin_s=C("#B48C8E"), hair=C("#E9E1C8"), hair_s=C("#A89E8A"),
               top=C("#B8326E"), top_s=C("#6E1A44"), pants=C("#1E1A26"), pants_s=C("#0C0A10"),
               eye=C("#C23A5A"), shoe=C("#1E1A26"), ribbon=C("#3FB8C8"), lip=C("#141016"), eyes_motif=C("#F6E8C8"))


def dor_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    tufts(cv, c["hair"], c["hair_s"], [
        (-165, -0.25, 0.95, 18, -.05), (-140, -0.45, 0.85, 17, -.05), (-110, -0.55, 0.55, 16, -.04),
        (-80, -0.45, 0.25, 15, -.02)], lw, wind)
    for (x, y) in ((-0.70, 0.75), (-0.35, 0.95)):   # ribbons
        cv.drawPath(poly([(x, y), (x - .25, y + .15), (x - .2, y - .1)]), paint(c["ribbon"]))
        cv.drawPath(poly([(x, y), (x + .22, y + .18), (x + .25, y - .05)]), paint(c["ribbon"]))
        cv.drawCircle(x, y, .06, paint(INK))


def dor_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    # asymmetric bob sweeping over one eye side
    bangs(cv, c["hair"], c["hair_s"], [(0.10, -0.98, 0.55, 0.75, .20, .08), (0.40, -0.92, 0.42, 0.80, .17, .07),
                                       (0.66, -0.76, 0.32, 0.70, .13, .05)], lw, wind)


def dor_monocle(cv, spec, pose, lw, detail):
    cv.drawCircle(0.80, -0.11, 0.17, paint(with_alpha(C("#CFF3FF"), .25)))
    cv.drawCircle(0.80, -0.11, 0.17, paint(C("#D9B04A"), stroke=lw * 1.6))
    cv.drawPath(catmull([(0.80, 0.06), (0.72, 0.45), (0.55, 0.85)], False), paint(C("#D9B04A"), stroke=lw * .6))


def dor_torso_fx(cv, spec, pose, J, P_, lw):
    c = spec["col"]
    for (v, u) in ((.10, .80), (-.18, .58), (.18, .40), (-.10, .22)):   # open-eye motifs
        e = catmull([P_(v - .10, u), P_(v, u + .05), P_(v + .10, u), P_(v, u - .05)], True, .5)
        cv.drawPath(e, paint(c["eyes_motif"]))
        cv.drawCircle(*P_(v, u), spec["len"]["torso_w"] * .035, paint(INK))
        cv.drawPath(e, paint(INK, stroke=lw * .7))


def dor_coat(cv, spec, pose, J, lw):
    c = spec["col"]
    tv, fw, pel = J["tv"], J["fwd"], J["pel"]
    wx, wy = pose["wind"]
    back = add(pel, fw, -36)
    front = add(pel, fw, 26)
    hem_b = (back[0] - 40 - wx * 140, back[1] + 240 - wy * 40)
    hem_f = (front[0] - 5 - wx * 90, front[1] + 235 - wy * 30)
    path = catmull([add(back, tv, 40), add(front, tv, 20), hem_f, ((hem_f[0] + hem_b[0]) / 2 - wx * 60, hem_b[1] + 18), hem_b,
                    (back[0] - 30 - wx * 60, back[1] + 110)], True, .45)
    cel(cv, path, c["top"], c["top_s"], (-1, -.8), 10, lw)
    for k in range(3):
        y = back[1] + 60 + k * 60
        e = catmull([(back[0] - 30, y), (back[0] - 14, y - 9), (back[0] + 2, y), (back[0] - 14, y + 9)], True, .5)
        cv.drawPath(e, paint(c["eyes_motif"]))
        cv.drawCircle(back[0] - 14, y, 4, paint(INK))


SPEC_DORIAN = dict(
    name="Dorian Vasse", arms=2, pants="slim", top="jacket",
    len=dict(spine=134, neck=22, headR=27, ua=92, fa=88, hand=28, th=120, shin=118, foot=40,
             sh_w=70, hip_w=42, torso_w=76, arm_w=13, leg_w=14),
    col=DOR_COL, sleeve=(DOR_COL["top"], DOR_COL["top_s"], "long"),
    hairline=[(-0.95, 0.40), (-0.60, -0.20), (-0.15, -0.55), (0.30, -0.70), (0.80, -0.62), (1.10, -0.60)],
    hair_back=dor_hair_back, hair_front=dor_hair_front, torso_fx=[dor_torso_fx], behind_all=[dor_coat],
    face_fx=[lips(DOR_COL["lip"]), dor_monocle],
)

# ---------------------------------------------------------------- VELVET ALARM (spirit)
VA_COL = dict(skin=C("#5A3394"), skin_s=C("#2E1858"), pants=C("#5A3394"), pants_s=C("#2E1858"),
              gold=C("#F0C24E"), visor=C("#9FFFF0"), shoe=C("#F0C24E"), eye=C("#9FFFF0"))


def va_head(cv, spec, pose, lw, light):
    c = spec["col"]
    cel(cv, catmull([(-0.30, 0.55), (0.30, 0.55), (0.28, 1.6), (-0.28, 1.6)], True, .2), c["skin"], c["skin_s"], light, .1, lw)
    helm = catmull([(-0.90, 0.10), (-0.80, -0.70), (0.00, -1.00), (0.75, -0.75), (0.95, -0.10), (0.75, 0.60), (0.25, 0.92),
                    (-0.35, 0.75)], True, .5)
    cel(cv, helm, c["skin"], c["skin_s"], light, .14, lw)
    # metronome crest + swinging pendulum
    crest = poly([(-0.25, -0.95), (0.25, -0.95), (0.05, -1.85)])
    cel(cv, crest, c["gold"], mix(c["gold"], INK, .45), light, .06, lw)
    sw = math.sin(pose.get("_t", 0) * .5) * 22
    a = math.radians(sw)
    cv.drawLine(0.0, -1.0, math.sin(a) * .8, -1.0 - math.cos(a) * .8, paint(INK, stroke=lw * 2))
    cv.drawCircle(math.sin(a) * .62, -1.0 - math.cos(a) * .62, .09, paint(c["gold"]))
    # slit visor
    vis = poly([(0.10, -0.22), (0.95, -0.25), (0.92, -0.05), (0.15, -0.02)])
    cv.drawPath(vis, paint(INK))
    cv.drawPath(poly([(0.35, -0.17), (0.62, -0.18), (0.60, -0.10), (0.36, -0.09)]), paint(c["visor"]))
    cv.drawPath(poly([(0.35, -0.17), (0.62, -0.18), (0.60, -0.10), (0.36, -0.09)]), paint(with_alpha(c["visor"], .7), blur=.08))
    # mouth grille + gold lines
    for k in range(4):
        cv.drawLine(0.45 + k * .1, 0.38, 0.47 + k * .1, 0.60, paint(c["gold"], stroke=lw * .9))
    cv.drawPath(catmull([(-0.75, -0.35), (-0.30, -0.80), (0.40, -0.85)], False), paint(c["gold"], stroke=lw * 1.4))


def va_torso_fx(cv, spec, pose, J, P_, lw):
    c = spec["col"]
    w = spec["len"]["torso_w"]
    ctr = P_(.08, .72)
    d = skia.Path()
    d.addCircle(*ctr, w * .26)
    cel(cv, d, C("#F6EFD8"), C("#C9B79A"), (-1, -.8), w * .03, lw)
    cv.drawCircle(*ctr, w * .26, paint(c["gold"], stroke=lw * 1.6))
    t = pose.get("_t", 0)
    for ang, ln in ((t * 30, .22), (t * 2.5, .15)):
        a = math.radians(ang)
        cv.drawLine(*ctr, ctr[0] + math.sin(a) * w * ln, ctr[1] - math.cos(a) * w * ln, paint(INK, stroke=lw * 1.2))
    for u in (.40, .25, .10):
        cv.drawLine(*P_(-.30, u), *P_(.30, u + .02), paint(c["gold"], stroke=lw * 1.1))


SPEC_VELVET = dict(
    name="VELVET ALARM", arms=2, pants="slim", top="bare",
    len=dict(spine=140, neck=20, headR=30, ua=94, fa=90, hand=32, th=118, shin=116, foot=36,
             sh_w=84, hip_w=46, torso_w=96, arm_w=17, leg_w=16),
    col=VA_COL, head_fn=va_head, torso_fx=[va_torso_fx],
    fa_bands=[(.0, .12, VA_COL["gold"]), (.84, .96, VA_COL["gold"])],
)

# ---------------------------------------------------------------- GLASS CATHEDRAL (spirit)
GC_COL = dict(skin=C("#9EE4F0"), skin_s=C("#4C93B8"), pants=C("#9EE4F0"), pants_s=C("#4C93B8"),
              pink=C("#F28DB2"), gold=C("#F6D77A"), shoe=C("#4C93B8"), eye=C("#F28DB2"))
ROSE = ["#F28DB2", "#7FD6E8", "#F6D77A", "#9B7FE8", "#7FE8A8", "#E8907F"]


def gc_head(cv, spec, pose, lw, light):
    c = spec["col"]
    cel(cv, catmull([(-0.25, 0.60), (0.25, 0.60), (0.22, 1.6), (-0.22, 1.6)], True, .2), c["skin"], c["skin_s"], light, .1, lw)
    arch = poly([(-0.85, 0.80), (-0.85, -0.30), (0.0, -1.55), (0.85, -0.30), (0.85, 0.80)])
    cel(cv, arch, c["skin"], c["skin_s"], light, .14, lw)
    # rose-window face
    R = .62
    cr = pose.get("crack", 0.0)
    for k in range(12):
        a0, a1 = k / 12 * math.tau, (k + 1) / 12 * math.tau
        seg = poly([(0, -0.05), (math.sin(a0) * R, -0.05 - math.cos(a0) * R), (math.sin(a1) * R, -0.05 - math.cos(a1) * R)])
        cv.drawPath(seg, paint(C(ROSE[k % len(ROSE)])))
        cv.drawPath(seg, paint(INK, stroke=lw * .8))
    cv.drawCircle(0, -0.05, R, paint(INK, stroke=lw * 1.6))
    cv.drawCircle(0, -0.05, .16, paint(C("#FFFFFF")))
    cv.drawOval(skia.Rect.MakeXYWH(-.04, -.05 - .14, .08, .28), paint(INK))
    if cr > 0:
        for pts in ([(-0.7, -0.6), (-0.2, -0.2), (0.1, 0.1), (0.6, 0.5)], [(0.5, -0.9), (0.2, -0.3), (-0.3, 0.4)]):
            n = max(2, int(len(pts) * min(1, cr * 1.3)))
            cv.drawPath(poly(pts[:n], closed=False), paint(INK, stroke=lw * 1.6))


def gc_torso_fx(cv, spec, pose, J, P_, lw):
    # lead lines + coloured panes
    panes = [((-.30, .95), (.05, .98), (.0, .70), (-.30, .70)), ((.05, .98), (.40, .82), (.30, .62), (.0, .70)),
             ((-.28, .70), (.0, .70), (.08, .40), (-.24, .42)), ((.0, .70), (.30, .62), (.25, .38), (.08, .40))]
    for i, q in enumerate(panes):
        p = poly([P_(*v) for v in q])
        cv.drawPath(p, paint(with_alpha(C(ROSE[(i * 2) % len(ROSE)]), .55)))
        cv.drawPath(p, paint(INK, stroke=lw * 1.1))


SPEC_GLASS = dict(
    name="GLASS CATHEDRAL", arms=2, pants="slim", top="bare",
    len=dict(spine=148, neck=22, headR=32, ua=96, fa=94, hand=30, th=120, shin=120, foot=36,
             sh_w=82, hip_w=44, torso_w=92, arm_w=15, leg_w=15),
    col=GC_COL, head_fn=gc_head, torso_fx=[gc_torso_fx],
    fa_bands=[(.0, .10, GC_COL["gold"]), (.88, 1.0, GC_COL["gold"])],
)
