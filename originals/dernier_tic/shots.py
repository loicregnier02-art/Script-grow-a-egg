"""« Le dernier tic » — original 35 s duel between two spirit users. 24 fps.

Lucio Ferrante (VELVET ALARM: what it hits ticks, and bursts on the 3rd tick)
vs Dorian Vasse (GLASS CATHEDRAL: turns the ground into stained glass and
fires the shards). Palette changes from cut to cut on purpose.
"""
import math
import os
import sys
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
import anim.core as core  # noqa: E402
from anim.core import (W, H, C, INK, paint, poly, catmull, keys, on, lerp, clamp, EASE, Rng, with_alpha,  # noqa: E402
                       draw_text, FONT_SFX, FONT_SUB, FONT_JP, add, dirv)
from anim.rig import P, draw_character, portrait, draw_multiples, solve, to_world, draw_hand  # noqa: E402
from anim import fx  # noqa: E402
from anim.shots import camera, posed, Shot, reach  # noqa: E402
from chars import SPEC_LUCIO, SPEC_DORIAN, SPEC_VELVET, SPEC_GLASS, recolor, ROSE  # noqa: E402

core.STYLE["hatch"] = True
PLATES = os.path.join(HERE, "..", "..", "jjk256", "plates")


def bg(cv, name, grade):
    cv.drawImage(fx.plate(name, grade, root=PLATES), 0, 0)


def field(cv, f, a, b, angle=-18, dots=True):
    """Dramatic colour-field background: diagonal split + halftone + hatch band."""
    cv.drawRect(skia.Rect.MakeWH(W, H), paint(C(a)))
    cv.save()
    cv.translate(W / 2, H / 2)
    cv.rotate(angle)
    cv.drawRect(skia.Rect.MakeXYWH(-W, 60, W * 2, H), paint(C(b)))
    cv.restore()
    if dots:
        for y in range(0, H + 40, 34):
            for x in range(0, W + 40, 34):
                r = 3 + 6 * (y / H)
                cv.drawCircle(x + (17 if (y // 34) % 2 else 0), y, r, paint(with_alpha(INK, .12)))
    band = poly([(0, H * .78), (W, H * .55), (W, H * .62), (0, H * .85)])
    core.hatch(cv, band, 4, density=40, angle=60)


def menace(cv, f, x, y, n=3, size=150, col="#7B4FA8", seed=0, glyph="ゴ"):
    for i in range(n):
        t = f / 24 - i * .15
        fx.sfx(cv, glyph, x + i * size * .75, y + i * size * .55, size, t, angle=-8, fill=col, out="#120C14",
               fpath=FONT_JP, jitter=4, seed=seed + i, f=f, skew=0)


def spirit(cv, spec, pose, f, alpha=1.0, aura="#B98AFF"):
    """Draw a spirit: flickering aura along its bones, then the body, translucent."""
    if alpha <= 0:
        return {}
    J = solve(spec, pose)
    pts = {k: to_world(pose, v) for k, v in J.items() if isinstance(v, tuple) and len(v) == 2}
    rng = Rng(f // 2)
    bones = [("pel", "chest"), ("chest", "headc"), ("shF", "elF"), ("elF", "wrF"), ("shB", "elB"), ("elB", "wrB"),
             ("hipF", "knF"), ("knF", "anF"), ("hipB", "knB"), ("knB", "anB")]
    for a, b in bones:
        if a in pts and b in pts:
            w = 70 * pose["s"] * (1 + .15 * rng.uniform(-1, 1))
            cv.drawLine(*pts[a], *pts[b], paint(with_alpha(C(aura), .35 * alpha), stroke=w, blur=w * .45))
    for k in range(10):   # rising wisps
        a, b = bones[rng.randint(0, len(bones) - 1)]
        if a in pts:
            p = pts[a]
            ln = rng.uniform(60, 160) * pose["s"]
            q = (p[0] + rng.uniform(-30, 30), p[1] - ln)
            cv.drawPath(catmull([p, ((p[0] + q[0]) / 2 + rng.uniform(-30, 30), (p[1] + q[1]) / 2), q], False),
                        paint(with_alpha(C(aura), .55 * alpha), stroke=10 * pose["s"], blur=4))
    cv.saveLayerAlpha(None, int(255 * alpha * .92))
    out = draw_character(cv, spec, pose, light=(-1, -.8), lw=3.4)
    cv.restore()
    return out


def barrage(cv, f, origin, ang, spread, n, spec, scale, seed=1):
    """Rapid-fire fists: many fists along the punch direction, with streaks."""
    rng = Rng(seed * 1000 + f)
    d = dirv(ang)
    nrm = (-d[1], d[0])
    for i in range(n):
        reach_ = rng.uniform(.2, 1.0)
        off = rng.uniform(-spread, spread)
        p = (origin[0] + d[0] * reach_ * 360 * scale + nrm[0] * off, origin[1] + d[1] * reach_ * 360 * scale + nrm[1] * off)
        tail = (p[0] - d[0] * 170 * scale, p[1] - d[1] * 170 * scale)
        cv.drawLine(*tail, *p, paint(with_alpha(C("#F3E6FF"), .55), stroke=26 * scale))
        cv.save()
        cv.translate(*p)
        cv.scale(scale * 1.4, scale * 1.4)
        draw_hand(cv, spec, (0, 0), ang, 1, spec["col"]["skin"], spec["col"]["skin_s"], (-1, -.8), 2.2, 22)
        cv.restore()


def stained_floor(cv, origin, reach_px, progress, seed=4, squash=.35):
    """Ground turning into stained glass: jittered cells revealed outward."""
    rng = Rng(seed)
    cell = 70
    R = reach_px * progress
    for gy in range(-12, 13):
        for gx in range(-26, 27):
            cx = origin[0] + gx * cell + rng.uniform(-14, 14)
            cy = origin[1] + gy * cell * squash + rng.uniform(-6, 6)
            dist = math.hypot((cx - origin[0]), (cy - origin[1]) / squash)
            if dist > R:
                continue
            pts = []
            for k in range(5):
                a = k / 5 * math.tau + rng.uniform(-.3, .3)
                pts.append((cx + math.cos(a) * cell * .62, cy + math.sin(a) * cell * .62 * squash))
            col = C(ROSE[rng.randint(0, len(ROSE) - 1)])
            edge = clamp((R - dist) / 120)
            cv.drawPath(poly(pts), paint(with_alpha(col, .78 * edge)))
            cv.drawPath(poly(pts), paint(with_alpha(INK, edge), stroke=4))


def tick_mark(cv, p, r, t, label=None):
    """A ticking clock-mark stuck on a target (VELVET ALARM's effect)."""
    if t < 0:
        return
    pulse = 1 + .15 * math.sin(t * 20)
    cv.drawCircle(*p, r * 1.6 * pulse, paint(with_alpha(C("#F0C24E"), .45), blur=r * .6))
    cv.drawCircle(*p, r, paint(C("#F6EFD8")))
    cv.drawCircle(*p, r, paint(C("#F0C24E"), stroke=r * .22))
    a = math.radians(t * 360)
    cv.drawLine(*p, p[0] + math.sin(a) * r * .7, p[1] - math.cos(a) * r * .7, paint(INK, stroke=r * .14))


# ---------------------------------------------------------------- palettes per cut
LUC_A = SPEC_LUCIO
LUC_B = recolor(SPEC_LUCIO, top="#FFE7A8", top_s="#C98A5A", pants="#3F8FA0", pants_s="#1F4E66", hair="#24304F", hair_s="#0E1428")
LUC_C = recolor(SPEC_LUCIO, top="#E8F6F0", top_s="#7FB3B8", pants="#C2477C", pants_s="#6E1F4C", hair="#5A1E3A", hair_s="#2A0C1C")
DOR_A = SPEC_DORIAN
DOR_B = recolor(SPEC_DORIAN, top="#2F8A6E", top_s="#164A3A", hair="#F4C6D8", hair_s="#B07890", skin="#E8E0F2", skin_s="#A898BE")
DOR_C = recolor(SPEC_DORIAN, top="#E8A030", top_s="#9A5418", hair="#D8F0FF", hair_s="#8AA8C0")
VA, GC = SPEC_VELVET, SPEC_GLASS


# ================================================================ S01
class S01(Shot):
    dur = 96
    cues = [(0, "drone", 96), (10, "wind", 80)]

    def draw(self, cv, f):
        cv.save()
        camera(cv, keys(f, [(0, 1050), (96, 1350)]), 760, 1.02)
        bg(cv, "plaza_wide", "araki_dusk")
        cv.restore()
        menace(cv, f, 140, 160, 3, 170, "#C85A8C", 1)
        fx.vignette(cv, .5, "#1A0A20")
        a = clamp((f - 16) / 10) * clamp((90 - f) / 10)
        if a > 0:
            draw_text(cv, "Porto Vesta — 18 h 04", W - 420, H - 110, 46, with_alpha(C("#FFF1D6"), a), outline=with_alpha(INK, a), ow=8)


# ================================================================ S02 Dorian's pose
class S02(Shot):
    dur = 72
    cues = [(0, "menace", 72)]
    sub = "Ton petit tic-tac… je l'entends d'ici, Lucio."

    def pose(self, f):
        k = keys(f, [(0, dict(torso=200, neck=-8, head=-18, uaF=150, faF=95, uaB=20, faB=150, thF=-14, shF=-24, thB=40, shB=-70)),
                     (20, dict(torso=192, neck=-12, head=-24, uaF=165, faF=110, uaB=30, faB=160, thF=-10, shF=-30, thB=46, shB=-76),
                      "io")])
        return P(x=1100, y=980, s=2.3, face=-1, fistF=0, fistB=0, eye=.7, brow=.2, grin=.7, look=(.6, 0), _t=f, **k)

    def draw(self, cv, f):
        field(cv, f, "#B8326E", "#2E1A44", -16)
        menace(cv, f, 160, 120, 4, 160, "#F6B28A", 2)
        cv.save()
        cv.translate(W / 2, H / 2)
        cv.scale(lerp(1.0, 1.06, f / self.dur), lerp(1.0, 1.06, f / self.dur))
        cv.translate(-W / 2, -H / 2)
        draw_character(cv, DOR_A, posed(self.pose, f, 2), light=(1, -.6), lw=4.2)
        cv.restore()
        fx.subtitle(cv, self.sub, f / 24 - .2, 2.8)


# ================================================================ S03 Lucio + VELVET ALARM appears
class S03(Shot):
    dur = 72
    cues = [(0, "dododo", 72), (14, "spirit", 1)]
    sub = "Alors écoute bien. C'est le dernier."

    def luc(self, f):
        k = keys(f, [(0, dict(torso=165, neck=10, head=16, uaF=170, faF=60, uaB=-70, faB=125, thF=34, shF=-12, thB=-28, shB=-36)),
                     (24, dict(torso=160, neck=12, head=20, uaF=175, faF=70, uaB=-80, faB=135, thF=38, shF=-10, thB=-32, shB=-40),
                      "io")])
        return P(x=820, y=990, s=2.2, face=1, fistF=0, brow=.8, eye=.9, grin=.3, look=(.7, 0), _t=f, **k)

    def va(self, f):
        return P(x=1230, y=880 - 20 * math.sin(f * .1), s=2.0, face=1, torso=176, uaF=70, faF=80, uaB=-40, faB=100, thF=16,
                 shF=-10, thB=-14, shB=-6, _t=f)

    def draw(self, cv, f):
        field(cv, f, "#F7DE7A", "#3E9AA8", 14)
        menace(cv, f, 1250, 110, 3, 150, "#4B2A6E", 5, glyph="ド")
        spirit(cv, VA, posed(self.va, f, 2), f, alpha=clamp((f - 14) / 14), aura="#C9A2FF")
        draw_character(cv, LUC_B, posed(self.luc, f, 2), light=(-1, -.7), lw=4.2)
        fx.subtitle(cv, self.sub, f / 24 - .3, 2.6)


# ================================================================ S04 GLASS CATHEDRAL, stained floor
class S04(Shot):
    dur = 72
    cues = [(0, "menace", 72), (10, "glass", 50)]

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1300, 820, 1.05)
        bg(cv, "plaza_wide", "araki_teal")
        stained_floor(cv, (1550, 1180), 1500, EASE["out"](clamp((f - 6) / 50)))
        dor = P(x=1550, y=890, s=1.5, face=-1, torso=188, neck=-6, head=-14, uaF=130, faF=60, uaB=-30, faB=60, thF=-8, shF=-16,
                thB=30, shB=-50, fistF=0, fistB=0, eye=.8, grin=.6, _t=f)
        gc = P(x=1830, y=760 - 15 * math.sin(f * .1), s=1.45, face=-1, torso=178, uaF=100, faF=30, uaB=-60, faB=50, thF=10,
               shF=-8, thB=-12, shB=-4, fistF=0, _t=f)
        spirit(cv, GC, gc, f, alpha=clamp(f / 12), aura="#9FE6F0")
        draw_character(cv, DOR_A, dor, light=(-1, -.8), lw=3.6)
        cv.restore()
        menace(cv, f, 120, 150, 3, 150, "#F28DB2", 9)
        fx.vignette(cv, .45, "#0A1020")


# ================================================================ S05 shards vs fists
class S05(Shot):
    dur = 96
    cues = [(6, "glass", 30), (16, "rush", 40), (24, "shatter", 1), (40, "shatter", 1), (58, "shatter", 1)]

    def __init__(self):
        self.shards = [fx.Debris(500 + i, 6, (1800, 520 + i * 70), (-2200, -60), (200, 120), (14, 34), col=ROSE[i % 6],
                                 shade="#2A3A5A", shard=True, grav=200) for i in range(5)]
        self.burst = [fx.Debris(600 + i, 14, (1000, 450 + i * 90), (-300, -300), (700, 500), (6, 16), col=ROSE[(i + 2) % 6],
                                shade="#2A3A5A", shard=True) for i in range(3)]

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1150, 760, 1.08, 0, fx.shake(f, 24, 10, 30, 3))
        bg(cv, "plaza_wide", "araki_dusk")
        luc = P(x=560, y=1020, s=1.6, face=1, torso=170, neck=8, head=10, uaF=40, faF=120, uaB=-60, faB=110, thF=26, shF=-14,
                thB=-24, shB=-30, fistF=0, brow=.9, _t=f)
        draw_character(cv, LUC_C, luc, light=(-1, -.8), lw=3.6)
        va = P(x=880, y=880, s=1.6, face=1, torso=160, uaF=90 + 30 * math.sin(f * 1.7), faF=10, uaB=80 + 30 * math.cos(f * 1.9),
               faB=20, thF=30, shF=-20, thB=-20, shB=-10, _t=f)
        spirit(cv, VA, va, f, aura="#C9A2FF")
        for i, d in enumerate(self.shards):
            t = (f - 6 - i * 4) / 24
            if 0 <= t < .32:
                d.draw(cv, t)
        if f >= 16:
            barrage(cv, f, (1000, 560), 90, 260, 7, VA, 1.0, seed=5)
        for i, b in enumerate(self.burst):
            b.draw(cv, (f - 24 - i * 16) / 24)
        cv.restore()
        if 16 <= f <= 80:
            fx.sfx(cv, "VOLTA!", 1350, 230, 140, (f - 16) / 24, angle=-10, fill="#F0C24E")
        fx.vignette(cv, .45, "#1A0A20")


# ================================================================ S06 the barrage
class S06(Shot):
    """VELVET ALARM rushes GLASS CATHEDRAL: barrage, cracks, final blow at 100."""
    dur = 120
    cues = [(0, "rush", 100), (10, "volta", 90), (100, "impact_big", 1), (101, "shatter", 1)]

    def __init__(self):
        self.glass = fx.Debris(66, 40, (1260, 560), (1400, -500), (700, 500), (10, 30), col="#9EE4F0", shade="#4C93B8", shard=True)

    def draw(self, cv, f):
        z = keys(f, [(0, 1.0), (96, 1.12), (100, 1.25, "snap"), (120, 1.18)])
        cv.save()
        camera(cv, 1150, 700, z, -4 if f < 100 else 4, fx.shake(f, 100, 40, 18, 7))
        field(cv, f, "#2E1A44" if (f // 6) % 2 else "#4B2A6E", "#C85A8C", -24, dots=False)
        fx.speed_lines(cv, f, (1200, 560), 300, 1600, 90, C("#F6B28A"), (3, 9), 66, .8, on=2)
        gc = P(x=1420 + (f >= 100) * 140, y=860, s=1.7, face=-1, torso=keys(f, [(0, 172), (98, 196), (100, 230, "snap")]),
               head=keys(f, [(0, 0), (100, -30, "snap")]), uaF=keys(f, [(0, 140), (60, 160)]), faF=70, uaB=150, faB=60, thF=10,
               shF=-12, thB=-14, shB=-6, crack=clamp((f - 30) / 70), fistF=0, _t=f)
        spirit(cv, GC, gc, f, aura="#9FE6F0")
        va = P(x=820, y=860, s=1.75, face=1, torso=150, uaF=90 if f < 100 else 92, faF=0 if f >= 100 else 20 * math.sin(f),
               uaB=-60, faB=110, thF=60, shF=-40, thB=-50, shB=-20, _t=f)
        spirit(cv, VA, va, f, aura="#C9A2FF")
        if f < 98:
            barrage(cv, f, (1060, 520), 90, 280, 16, VA, 1.05, seed=9)
        if f >= 100:
            self.glass.draw(cv, (f - 100) / 24)
            fx.shockwave(cv, f, 100, (1330, 560), 900, 12, "#FFFFFF", 30, .8)
        cv.restore()
        if f < 98:
            for i in range(4):
                t = f / 24 - i * .5
                if t >= 0:
                    fx.sfx(cv, "VOLTA", 360 + (i % 2) * 220 + i * 60, 180 + i * 190, 120 - i * 6, t % 2.0, angle=-12 + i * 6,
                           fill="#F0C24E", jitter=6, seed=i, f=f)
        else:
            fx.sfx(cv, "VOLTAAA!!", W / 2, 200, 170, (f - 100) / 24, angle=-8, fill="#FFE7A8")
        fx.vignette(cv, .45, "#12061A")

    def post(self, arr, f):
        if f in (100, 101):
            return fx.impact_frame(arr, 0 if f == 100 else 1, red=f == 101)
        if f in (40, 70):
            return fx.chroma_shift(arr, 10)
        return arr


# ================================================================ S07 Dorian shocked
class S07(Shot):
    dur = 72
    cues = [(0, "sting", 1)]
    sub = "Impossible… mes vitraux… !"

    def draw(self, cv, f):
        field(cv, f, "#2F8A6E", "#0A2A24", 20)
        fx.speed_lines(cv, f, (900, 470), 300, 1500, 100, C("#9FE6D6"), (3, 9), 71, .9, on=2)
        tr = Rng(f // 2)
        j = (tr.uniform(-4, 4), tr.uniform(-4, 4)) if f < 30 else (0, 0)
        portrait(cv, DOR_B, 900 + j[0], 470 + j[1], 220, 172, light=(-1, -.6), lw=5.2, eye=keys(f, [(0, .7), (6, 1.2, "snap")]),
                 brow=-.4, mouth=keys(f, [(0, .1), (6, .45, "snap")]), look=(-.2, .3))
        for k, (x, y) in enumerate(((760, 300), (700, 420))):
            t = (f - 8 - k * 10) / 40
            if 0 <= t <= 1:
                yy = y + 160 * t * t
                cv.drawPath(catmull([(x, yy - 30), (x + 14, yy + 6), (x, yy + 18), (x - 14, yy + 6)], True, .6), paint(C("#DDF4FF")))
        fx.subtitle(cv, self.sub, f / 24 - .2, 2.6)


# ================================================================ S08 the ticks
class S08(Shot):
    dur = 72
    cues = [(10, "tick", 1), (34, "tick", 1), (56, "silence", 1)]
    sub = "Un…   deux…"

    def draw(self, cv, f):
        field(cv, f, "#F7DE7A", "#6B2E5A", -10)
        dor = P(x=960, y=1080, s=2.4, face=-1, torso=205, neck=-10, head=-20, uaF=60, faF=90, uaB=-50, faB=60, thF=10, shF=-20,
                thB=-10, shB=-20, fistF=0, fistB=0, eye=1.1, brow=-.3, mouth=.3, _t=f)
        J = draw_character(cv, DOR_C, dor, light=(1, -.6), lw=4.4)
        marks = [(J["chest"][0] - 30, J["chest"][1] + 90), (J["elF"][0], J["elF"][1]), (J["headc"][0] + 40, J["headc"][1] - 50)]
        for k, p in enumerate(marks):
            tick_mark(cv, p, 44, (f - k * 22) / 24)
        if f >= 10:
            fx.sfx(cv, "TIC", 1500, 330, 150, (f - 10) / 24, angle=-6, fill="#F0C24E")
        if f >= 34:
            fx.sfx(cv, "TIC", 1560, 560, 150, (f - 34) / 24, angle=6, fill="#F0C24E")
        fx.subtitle(cv, self.sub, f / 24 - .3, 2.4)


# ================================================================ S09 ... TAC
class S09(Shot):
    dur = 72
    cues = [(2, "tac", 1), (4, "impact_big", 1), (14, "impact_big", 1), (15, "crumble", 40)]

    def __init__(self):
        self.deb = fx.Debris(91, 36, (960, 760), (-400, -900), (900, 500), (14, 40), col="#D2864A", shade="#6B2E5A")

    def dor(self, f):
        if f < 4:
            return P(x=1400, y=1150, s=1.6, face=-1, torso=205, head=-20, uaF=60, faF=90, uaB=-50, faB=60, thF=10, shF=-20,
                     thB=-10, shB=-20, fistF=0, eye=1.1)
        k = keys(f, [(4, dict(x=1400, y=1120, torso=235, head=-35, uaF=-120, faF=20, uaB=-150, faB=20, thF=60, shF=-20, thB=30, shB=-40),
                      "out3"),
                     (14, dict(x=1000, y=1060, torso=215, head=-25, uaF=-140, faF=30, uaB=-160, faB=30, thF=50, shF=-40, thB=20, shB=-50),
                      "out"),
                     (72, dict(x=980, y=1070, torso=210, head=-20, uaF=-130, faF=40, uaB=-150, faB=40, thF=48, shF=-45, thB=18, shB=-55))])
        return P(s=1.6, face=-1, fistF=0, eye=.1, brow=1, **k)

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 820, keys(f, [(0, 1.0), (14, 1.12, "snap"), (72, 1.06)]), -3, fx.shake(f, 14, 40, 22, 9))
        bg(cv, "rubble_low", "araki_gold")
        if f >= 14:
            fx.cracks(cv, (960, 760), 360, 92, 12, 8, clamp((f - 14) / 4))
        for k in range(4):
            fx.shockwave(cv, f, 4 + k * 3, (1400, 900), 1300, 14, ["#F0C24E", "#FFFFFF", "#C9A2FF", "#F0C24E"][k], 28, .55)
        draw_character(cv, DOR_C, posed(self.dor, f, 1 if f < 20 else 2), light=(1, -.6), lw=3.6)
        if f >= 14:
            self.deb.draw(cv, (f - 14) / 24, floor=1350)
            fx.dust_burst(cv, f, 14, (980, 900), 1.3, 92)
        cv.restore()
        if 2 <= f <= 50:
            fx.sfx(cv, "…TAC.", W / 2, 240, 220, (f - 2) / 24, angle=-6, fill="#FFE7A8")

    def post(self, arr, f):
        if f in (4, 5):
            return fx.impact_frame(arr, 0 if f == 4 else 1)
        if f == 14:
            return fx.impact_frame(arr, 0, red=True)
        if f in (15, 16):
            return fx.chroma_shift(arr, 12)
        return arr


# ================================================================ S10 final pose
class S10(Shot):
    dur = 96
    cues = [(0, "drone_end", 96), (20, "spirit", 1)]

    def draw(self, cv, f):
        field(cv, f, "#F6B28A", "#4B2A6E", -20)
        menace(cv, f, 160, 140, 3, 150, "#C85A8C", 11, glyph="ド")
        va = P(x=1280, y=860 - 18 * math.sin(f * .08), s=2.0, face=-1, torso=184, uaF=150, faF=60, uaB=-30, faB=120, thF=12, shF=-10,
               thB=-14, shB=-6, _t=f)
        spirit(cv, VA, va, f, aura="#C9A2FF")
        luc = P(x=820, y=1000, s=2.25, face=1, torso=162, neck=14, head=24, uaF=175, faF=95, uaB=40, faB=140, thF=-18, shF=-30,
                thB=40, shB=-80, fistF=0, fistB=0, brow=.6, eye=.75, grin=.5, look=(.6, 0), _t=f)
        draw_character(cv, LUC_A, luc, light=(-1, -.6), lw=4.4)
        if f >= 56:
            a = clamp((f - 56) / 10)
            cv.drawRect(skia.Rect.MakeWH(W, H), paint(with_alpha(C("#12061A"), a * .8)))
            draw_text(cv, "LE DERNIER TIC", W / 2, H / 2, 110, with_alpha(C("#FFE7A8"), a), outline=with_alpha(INK, a), ow=10,
                      fpath=FONT_SFX)
            draw_text(cv, "scène originale", W / 2, H / 2 + 70, 38, with_alpha(C("#C9A2FF"), a))


SHOTS = [S01(), S02(), S03(), S04(), S05(), S06(), S07(), S08(), S09(), S10()]


def timeline():
    t, out = 0, []
    for s in SHOTS:
        out.append((t, s))
        t += s.dur
    return out, t
