"""Model sheets (fiches de cohérence) — Shinjuku showdown, chapter 256.

Every visual trait lives HERE so a character never drifts between shots.

SUKUNA  (Heian form in Megumi's body) — 4 arms, bare muscular torso covered in
        black curse markings (chest discs, waist band, forearm/wrist bands),
        abdominal mouth, second face/eyes on the side of the head, 4 red eyes,
        swept-back spiky pale-pink hair, white hakama + black sash, ankle wraps.
CHOSO   — dark spiky hair tied up on top, blood-mark band across the nose,
        tired eyes, white long-sleeved shirt + dark vest/scarf, white baggy trousers.
YUJI    — pink spiky hair with dark undercut, amber eyes, dark jujutsu jacket,
        dark trousers, bandaged hands (holds Miguel's BLACK ROPE in this scene).
MAKI    — short dark-green hair, burn scars on the face, no glasses (post-awakening),
        dark close-fitting outfit, bare bandaged forearms.
MIGUEL  — dark skin, black sunglasses, white cap  (reaction close-up only).
"""
import math
import skia
from .core import C, INK, cel, catmull, poly, paint, lerp, mix
from .rig import spikes, tufts, bangs

# ---------------------------------------------------------------- SUKUNA
SUK_COL = dict(skin=C("#EDCDB6"), skin_s=C("#C4968A"), hair=C("#F1B3AE"), hair_s=C("#C77E86"),
               pants=C("#F2EFE8"), pants_s=C("#B7B3C6"), sash=C("#231D26"), eye=C("#D2232E"),
               shoe=C("#2A2228"))


def suk_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    tufts(cv, c["hair"], c["hair_s"], [
        (-150, -0.55, 0.35, 16, .10), (-125, -0.80, -0.15, 15, .12), (-100, -0.75, -0.55, 14, .12),
        (-72, -0.55, -0.85, 13, .10), (-45, -0.25, -0.95, 13, .08), (-18, 0.05, -0.95, 12, .06),
        (8, 0.30, -0.85, 12, -.05), (32, 0.45, -0.60, 11, -.08)], lw, wind)


def suk_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    bangs(cv, c["hair"], c["hair_s"], [(0.45, -0.80, 0.35, -0.30, .14, .05), (0.62, -0.68, 0.40, -0.12, .11, .04),
                                       (0.25, -0.90, 0.10, -0.40, .13, .0)], lw, wind)


def suk_face(cv, spec, pose, lw, detail):
    # cheek stripes (2 under the near eye, 1 under far eye) + forehead marks
    for dy in (.10, .20):
        cv.drawPath(poly([(.18, dy), (.56, dy - .03), (.58, dy + .02), (.20, dy + .05)]), paint(INK))
    cv.drawPath(poly([(.74, .08), (.92, .06), (.92, .10), (.75, .12)]), paint(INK))
    cv.drawPath(poly([(.30, -.52), (.55, -.60), (.56, -.55), (.32, -.47)]), paint(INK))
    # second pair of eyes under the main ones
    for (cx, cy, sc) in ((.40, .02, .8), (.85, .01, .5)):
        e = catmull([(cx - .14 * sc, cy), (cx, cy - .05 * sc), (cx + .14 * sc, cy - .01), (cx, cy + .04 * sc)], True)
        cv.drawPath(e, paint(C("#F3EDE6")))
        cv.drawCircle(cx + .02, cy, .045 * sc, paint(spec["col"]["eye"]))
        cv.drawPath(e, paint(INK, stroke=lw * .9))
    # side face (bone plate with concentric eye) on the temple
    plate = catmull([(-.30, -.38), (.06, -.46), (.16, -.20), (.10, .28), (-.12, .42), (-.34, .10)], True, .5)
    cel(cv, plate, C("#E9DED3"), C("#B4A59E"), (-1, -.8), .07, lw * .9)
    cv.drawCircle(-.08, -.05, .13, paint(C("#F7F3EE")))
    cv.drawCircle(-.08, -.05, .13, paint(INK, stroke=lw * .8))
    cv.drawCircle(-.08, -.05, .075, paint(INK, stroke=lw * .7))
    cv.drawCircle(-.08, -.05, .03, paint(spec["col"]["eye"]))
    cv.drawCircle(-.06, .26, .035, paint(INK))


def suk_torso_fx(cv, spec, pose, J, P_, lw):
    w = spec["len"]["torso_w"]
    # chest disc + shoulder disc
    cv.drawOval(skia.Rect.MakeXYWH(*P_(.08, .86), w * .26, w * .18), paint(INK))
    cv.drawCircle(*P_(-.18, .93), w * .09, paint(INK))
    # V markings (centre chest) and flank bands
    cv.drawPath(poly([P_(.14, .66), P_(.20, .52), P_(.26, .66), P_(.22, .66), P_(.20, .58), P_(.18, .66)]), paint(INK))
    cv.drawPath(poly([P_(.33, .48), P_(.27, .40), P_(.26, .44), P_(.32, .52)]), paint(INK))
    cv.drawPath(poly([P_(-.35, .60), P_(-.20, .55), P_(-.20, .60), P_(-.33, .66)]), paint(INK))
    # abdominal mouth
    m = catmull([P_(.06, .30), P_(.18, .27), P_(.30, .31), P_(.18, .34)], True)
    cv.drawPath(m, paint(C("#3A1216")))
    for k in range(4):
        a = P_(.09 + k * .055, .305)
        cv.drawLine(*a, *P_(.10 + k * .055, .325), paint(C("#F3EEE6"), stroke=lw * .6))
    cv.drawPath(m, paint(INK, stroke=lw * .8))


SUKUNA = dict(
    name="Sukuna", arms=4, pants="hakama", top="bare", ankle_wrap=True,
    len=dict(spine=132, neck=16, headR=30, ua=86, fa=80, hand=28, th=108, shin=104, foot=36,
             sh_w=78, hip_w=52, torso_w=100, arm_w=18.5, leg_w=21),
    col=SUK_COL, fa_bands=[(.10, .16, INK), (.74, .80, INK), (.86, .93, INK)],
    hairline=[(-0.95, 0.10), (-0.55, -0.40), (-0.20, -0.62), (0.30, -0.72), (0.70, -0.62), (1.10, -0.60)],
    bust_fx=[lambda cv, spec, R, lw: (cv.drawCircle(-0.9 * R, 2.3 * R, .35 * R, paint(INK)),
                                     cv.drawPath(poly([(0.3 * R, 2.2 * R), (0.6 * R, 2.9 * R), (0.9 * R, 2.2 * R), (0.75 * R, 2.2 * R),
                                                       (0.6 * R, 2.55 * R), (0.45 * R, 2.2 * R)]), paint(INK)))],
    hair_back=suk_hair_back, hair_front=suk_hair_front, face_fx=[suk_face], torso_fx=[suk_torso_fx],
)

# ---------------------------------------------------------------- CHOSO
CHO_COL = dict(skin=C("#E8C6AC"), skin_s=C("#BE9585"), hair=C("#2B2228"), hair_s=C("#120D12"),
               top=C("#2D2A35"), top_s=C("#17151D"), shirt=C("#EEEAE3"),
               pants=C("#ECE7DE"), pants_s=C("#B3AFBE"), sash=C("#2D2A35"), eye=C("#5C2830"),
               shoe=C("#26222A"), blood=C("#7E1424"))


def cho_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    tufts(cv, c["hair"], c["hair_s"], [
        (-140, -0.35, 0.25, 18, .05), (-110, -0.40, 0.05, 16, .05), (-80, -0.30, -0.15, 15, .05),
        (40, 0.25, -0.05, 14, .0), (62, 0.25, 0.10, 12, .0)], lw, wind)
    # tied-up spiky top-knot
    tufts(cv, c["hair"], c["hair_s"], [
        (-60, -0.45, -0.70, 18, .10), (-30, -0.15, -0.95, 16, .06), (0, 0.18, -0.85, 16, -.06),
        (25, 0.42, -0.55, 15, -.1), (-85, -0.60, -0.40, 16, .1)], lw, wind, scalp=(-0.25, -1.05), sr=.22)


def cho_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    bangs(cv, c["hair"], c["hair_s"], [(0.55, -0.82, 0.30, 0.30, .14, .05), (0.75, -0.62, 0.18, 0.40, .10, .04),
                                       (0.30, -0.92, 0.25, 0.25, .15, .0)], lw, wind)


def cho_face(cv, spec, pose, lw, detail):
    # blood-mark band across the nose bridge
    cv.drawPath(poly([(.48, .02), (1.0, -.04), (1.0, .05), (.50, .09)]), paint(spec["col"]["blood"]))
    # under-eye fatigue lines
    cv.drawLine(.26, .00, .48, .00, paint(INK, stroke=lw * .5))


def cho_scarf(cv, spec, pose, J, lw):
    tv, fw = J["tv"], J["fwd"]
    ch = J["chest"]
    wind = pose["wind"]
    a = (ch[0] + fw[0] * -20 + tv[0] * 4, ch[1] + fw[1] * -20 + tv[1] * 4)
    wx, wy = wind
    tail = [a, (a[0] - 18 - wx * 40, a[1] + 30 - wy * 20), (a[0] - 30 - wx * 85, a[1] + 75 - wy * 45),
            (a[0] - 12 - wx * 85, a[1] + 82 - wy * 45), (a[0] - 4 - wx * 40, a[1] + 40), (a[0] + 14, a[1] + 18)]
    cel(cv, catmull(tail, True, .5), spec["col"]["top"], spec["col"]["top_s"], (-1, -.8), 5, lw)


SPEC_CHOSO = dict(
    name="Choso", arms=2, pants="hakama", top="vest",
    len=dict(spine=124, neck=17, headR=29, ua=82, fa=78, hand=25, th=106, shin=102, foot=34,
             sh_w=70, hip_w=48, torso_w=86, arm_w=14.5, leg_w=18),
    hairline=[(-0.95, 0.15), (-0.50, -0.30), (-0.05, -0.55), (0.40, -0.66), (0.80, -0.58), (1.10, -0.55)],
    bust_fx=[lambda cv, spec, R, lw: cv.drawPath(catmull([(-0.2 * R, 1.3 * R), (0.5 * R, 1.6 * R), (0.2 * R, 2.4 * R), (-0.6 * R, 2.2 * R)], True),
                                                 paint(spec["col"]["shirt"]))],
    col=CHO_COL, sleeve=(CHO_COL["shirt"], C("#B9B6C4"), "long"),
    hair_back=cho_hair_back, hair_front=cho_hair_front, face_fx=[cho_face], behind_torso=[cho_scarf],
)

# ---------------------------------------------------------------- YUJI
YUJ_COL = dict(skin=C("#EFC9AD"), skin_s=C("#C3988A"), hair=C("#EFA0A6"), hair_s=C("#C46F80"),
               top=C("#22263A"), top_s=C("#11131F"), pants=C("#1E2131"), pants_s=C("#0E1019"),
               eye=C("#B07A3C"), shoe=C("#E9E4DA"), undercut=C("#3A2A30"))


def yuj_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    cv.drawPath(catmull([(-0.80, -0.35), (-0.30, -0.70), (-0.02, 0.05), (-0.45, 0.30), (-0.78, 0.15)], True), paint(c["undercut"]))
    tufts(cv, c["hair"], c["hair_s"], [
        (-105, -0.50, -0.30, 15, .08), (-80, -0.40, -0.55, 14, .08), (-52, -0.20, -0.70, 13, .06),
        (-25, 0.05, -0.72, 13, .04), (2, 0.30, -0.65, 12, -.04), (28, 0.50, -0.45, 12, -.06)], lw, wind,
        scalp=(-0.02, -0.25), sr=.85)


def yuj_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    bangs(cv, c["hair"], c["hair_s"], [(0.40, -0.88, 0.45, -0.20, .14, .04), (0.62, -0.76, 0.42, -0.02, .11, .03),
                                       (0.20, -0.98, 0.25, -0.35, .13, .0)], lw, wind)


SPEC_YUJI = dict(
    name="Yuji", arms=2, pants="slim", top="jacket",
    len=dict(spine=122, neck=16, headR=29, ua=82, fa=78, hand=26, th=104, shin=100, foot=34,
             sh_w=70, hip_w=48, torso_w=88, arm_w=15.5, leg_w=17),
    hairline=[(-0.30, -0.30), (0.00, -0.55), (0.40, -0.66), (0.80, -0.58), (1.10, -0.55)],
    col=YUJ_COL, sleeve=(YUJ_COL["top"], YUJ_COL["top_s"], "long"),
    fa_bands=[(.80, 1.0, C("#ECE5D6"))],
    hair_back=yuj_hair_back, hair_front=yuj_hair_front,
)

# ---------------------------------------------------------------- MAKI
MAK_COL = dict(skin=C("#EBC6A8"), skin_s=C("#BF9283"), hair=C("#2E4A3C"), hair_s=C("#16261E"),
               top=C("#202428"), top_s=C("#0F1214"), pants=C("#22262B"), pants_s=C("#101316"),
               eye=C("#9C7A3E"), shoe=C("#1A1A1E"), scar=C("#7A3E36"), scar2=C("#C08A76"))


def mak_hair_back(cv, spec, pose, lw, wind):
    c = spec["col"]
    tufts(cv, c["hair"], c["hair_s"], [
        (-160, -0.30, 0.65, 16, -.08), (-135, -0.45, 0.45, 16, -.08), (-105, -0.50, 0.15, 15, -.06),
        (-75, -0.40, -0.10, 15, -.04), (-40, -0.10, -0.25, 14, .0)], lw, wind)


def mak_hair_front(cv, spec, pose, lw, wind):
    c = spec["col"]
    bangs(cv, c["hair"], c["hair_s"], [(0.10, -0.98, 0.45, 0.55, .18, .06), (0.40, -0.92, 0.35, 0.55, .15, .05),
                                       (0.65, -0.75, 0.25, 0.55, .12, .04), (-0.15, -0.95, 0.30, 0.60, .16, .04)], lw, wind)


def mak_face(cv, spec, pose, lw, detail):
    # burn scars: irregular patches + crack lines (left side of face and forehead)
    sc, sc2 = spec["col"]["scar"], spec["col"]["scar2"]
    cv.drawPath(catmull([(.10, .12), (.35, .16), (.46, .36), (.30, .62), (.08, .50)], True), paint(sc2))
    cv.drawPath(catmull([(.40, -.66), (.70, -.60), (.66, -.44), (.44, -.46)], True), paint(sc2))
    for a, b in (((.12, .2), (.40, .30)), ((.18, .45), (.36, .40)), ((.46, -.58), (.64, -.52)), ((.22, .14), (.16, .48)),
                 ((.30, .30), (.40, .55)), ((.50, -.62), (.47, -.47))):
        cv.drawLine(*a, *b, paint(sc, stroke=lw * .9))


SPEC_MAKI = dict(
    name="Maki", arms=2, pants="slim", top="jacket",
    len=dict(spine=118, neck=17, headR=28, ua=78, fa=74, hand=24, th=104, shin=100, foot=32,
             sh_w=64, hip_w=46, torso_w=78, arm_w=13.5, leg_w=15.5),
    hairline=[(-0.95, 0.30), (-0.55, -0.15), (-0.10, -0.45), (0.35, -0.60), (0.80, -0.52), (1.10, -0.50)],
    col=MAK_COL, fa_bands=[(.10, .55, C("#E9E3D6")), (.82, 1.0, C("#E9E3D6"))],
    hair_back=mak_hair_back, hair_front=mak_hair_front, face_fx=[mak_face],
)

# ---------------------------------------------------------------- MIGUEL (bust)
MIG_COL = dict(skin=C("#6E4A3B"), skin_s=C("#4A2F27"), hair=C("#1E1716"), hair_s=C("#0C0909"),
               eye=C("#2A1A14"), top=C("#E9E5DD"), top_s=C("#ADA9B5"), cap=C("#ECE9E2"), cap_s=C("#B8B4BF"))


def mig_front(cv, spec, pose, lw, wind):
    # sunglasses
    g = catmull([(.10, -.26), (.62, -.26), (.66, -.02), (.40, .04), (.14, -.04)], True, .4)
    g2 = catmull([(.72, -.27), (1.02, -.25), (1.0, -.04), (.78, -.02)], True, .4)
    for q in (g, g2):
        cv.drawPath(q, paint(C("#0C0D10")))
        cv.drawPath(q, paint(INK, stroke=lw * 1.2))
    cv.drawLine(.62, -.22, .74, -.22, paint(INK, stroke=lw * 1.4))
    cv.drawLine(.10, -.22, -.30, -.20, paint(INK, stroke=lw * 1.4))
    cv.drawPath(poly([(.20, -.22), (.32, -.22), (.18, -.02), (.12, -.04)]), paint(C("#5D6470")))
    # cap
    cap = catmull([(-.95, -.25), (-.80, -.95), (-.05, -1.18), (.62, -.92), (.80, -.48), (-.10, -.42)], True, .5)
    cel(cv, cap, spec["col"]["cap"], spec["col"]["cap_s"], (-1, -.8), .12, lw)
    brim = catmull([(.30, -.52), (1.20, -.52), (1.25, -.40), (.30, -.36)], True, .4)
    cel(cv, brim, spec["col"]["cap"], spec["col"]["cap_s"], (-1, -.8), .05, lw)
    # beard shadow
    cv.drawPath(catmull([(.30, .60), (.60, .78), (.80, .62), (.62, .90), (.35, .88)], True), paint(C("#3A2620")))


SPEC_MIGUEL = dict(name="Miguel", arms=2, pants="slim", top="jacket",
                   len=dict(spine=126, neck=20, headR=27, ua=84, fa=80, hand=26, th=108, shin=104, foot=34,
                            sh_w=70, hip_w=48, torso_w=86, arm_w=14, leg_w=16),
                   col=MIG_COL, hair_front=mig_front)

CAST = dict(sukuna=SUKUNA, choso=SPEC_CHOSO, yuji=SPEC_YUJI, maki=SPEC_MAKI, miguel=SPEC_MIGUEL)
