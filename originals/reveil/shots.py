"""« Le réveil » — original 1-minute scene. 14 cuts, 24 fps.

Story: 23h47, an abandoned underground station. Ren Kagura, a young exorcist
who fights with cursed calligraphy ink, comes for the curse born from the
station's stopped clock. First exchange, he gets knocked back, stops holding
back, draws a seal and ends it with "Éclipse". The clock starts again.
"""
import math
import os
import sys
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "jjk256"))
from anim.core import (W, H, C, INK, paint, poly, catmull, keys, on, lerp, clamp, EASE, Rng, with_alpha,  # noqa: E402
                       draw_text, FONT_SFX, FONT_SUB, FONT_JP, add, dirv)
from anim.rig import P, draw_character, portrait, draw_multiples, solve, to_world  # noqa: E402
from anim import fx  # noqa: E402
from anim.shots import camera, posed, Shot, bg_gradient, reach  # noqa: E402
import fx2  # noqa: E402
from chars import SPEC_REN as REN, SPEC_CURSE as CUR  # noqa: E402

PLATES = os.path.join(HERE, "plates")
GLOW, CORE = "#7FE8FF", "#E9FFFF"


def bg(cv, name, grade="station"):
    cv.drawImage(fx.plate(name, grade, root=PLATES), 0, 0)


def ren_pose(**k):
    base = dict(s=1.0, face=1, brow=.4, eye=1.0, look=(.4, 0))
    base.update(k)
    return P(**base)


def walk(f, x0, speed, y, s, face=1, period=16):
    """Walk cycle on 2s (contact / down / passing / up)."""
    g = on(f, 2)
    ph = (g % period) / period * math.tau
    sw = math.sin(ph)
    bob = -abs(math.cos(ph)) * 10 * s
    return dict(x=x0 + speed * g * face, y=y + bob, s=s, face=face, torso=176,
                thF=8 + 26 * sw, shF=-8 - 30 * max(0, -sw), thB=8 - 26 * sw, shB=-8 - 30 * max(0, sw),
                uaF=-14 * sw, faF=18, uaB=14 * sw, faB=18, footF=0, footB=0, _t=g)


# ============================================================ S01 establishing
class S01(Shot):
    dur = 144
    cues = [(0, "drone", 144), (20, "drip", 1), (70, "drip", 1), (118, "drip", 1)]

    def draw(self, cv, f):
        z = lerp(1.0, 1.09, EASE["io"](f / self.dur))
        cv.save()
        camera(cv, 1200, 680, z)
        bg(cv, "st_wide")
        cv.restore()
        fx2.motes(cv, f, 70, 2, .45)
        fx2.flicker(cv, f, 9, .12, .35)
        fx.vignette(cv, .6, "#06040A")
        a = clamp((f - 24) / 12) * clamp((128 - f) / 12)
        if a > 0:
            draw_text(cv, "Gare de Kōmyō — ligne fermée", W / 2, H - 150, 44, with_alpha(C("#EDE6D8"), a), fpath=FONT_SUB)
            draw_text(cv, "23 h 47", W / 2, H - 92, 34, with_alpha(C("#8FEFFF"), a), fpath=FONT_SUB)


# ============================================================ S02 arrival (feet)
class S02(Shot):
    dur = 72
    cues = [(4, "step", 1), (20, "step", 1), (36, "step", 1), (52, "step", 1)]

    def ren(self, f):
        if f < 56:
            return ren_pose(**walk(f, 220, 11.5, 560, 3.1))
        k = walk(55, 220, 11.5, 560, 3.1)
        k.update(thF=6, shF=-4, thB=-6, shB=-4, uaF=-4, uaB=4)
        return ren_pose(**k)

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 700, 1.0)
        bg(cv, "st_low")
        p = posed(self.ren, f, 2)
        draw_character(cv, REN, p, light=(1, -.6), lw=4)
        cv.restore()
        fx2.motes(cv, f, 40, 5, .35)
        fx2.flicker(cv, f, 12, .10, .3)
        fx.vignette(cv, .55, "#06040A")


# ============================================================ S03 the clock
class S03(Shot):
    """The station clock: second hand ticks, stops, then spins backwards."""
    dur = 72
    cues = [(0, "tick", 1), (24, "tick", 1), (48, "silence", 1), (56, "rewind", 16)]

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 675, lerp(1.0, 1.06, f / self.dur))
        bg(cv, "st_clock")
        cv.restore()
        cx, cy, R = 990, 545, 640
        face = skia.Path()
        face.addCircle(cx, cy, R)
        cv.drawPath(face, paint(C("#EAE4D3")))
        cv.drawPath(face, paint(C("#2E272C"), stroke=60))
        for k in range(60):
            a = math.radians(k * 6)
            r0 = R * (.80 if k % 5 == 0 else .88)
            cv.drawLine(cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * R * .94, cy - math.cos(a) * R * .94,
                        paint(INK, stroke=16 if k % 5 == 0 else 5))
        sec = (f // 24) * 6 if f < 48 else (12 if f < 56 else 12 - (f - 56) ** 2 * 2.2)
        mins = 47 * 6 - (0 if f < 56 else (f - 56) ** 2 * .3)
        hrs = 23.78 * 30
        for ang, ln, w in ((hrs, .5, 30), (mins, .75, 20), (sec, .86, 7)):
            a = math.radians(ang)
            cv.drawLine(cx, cy, cx + math.sin(a) * R * ln, cy - math.cos(a) * R * ln, paint(INK if w > 7 else C("#B3262E"), stroke=w))
        cv.drawCircle(cx, cy, 24, paint(INK))
        if f >= 50:   # a crack runs across the glass
            pr = clamp((f - 50) / 6)
            pts = [(cx - R * .7, cy - R * .5), (cx - R * .3, cy - R * .25), (cx - R * .1, cy + R * .05), (cx + R * .35, cy + R * .2),
                   (cx + R * .8, cy + R * .45)]
            cv.drawPath(poly(pts[:max(2, int(len(pts) * pr))], closed=False), paint(INK, stroke=8))
        fx2.flicker(cv, f, 14, .08, .3)
        fx.vignette(cv, .7, "#06040A")


# ============================================================ S04 the curse descends
class S04(Shot):
    dur = 96
    cues = [(0, "creak", 40), (40, "growl", 50), (70, "eye", 1)]

    def cur(self, f):
        e = EASE["io"](clamp((f - 6) / 60))
        return P(x=1180, y=lerp(-620, 230, e), s=1.85, face=1, torso=lerp(8, 30, e), neck=0, head=0,
                 uaF=lerp(160, 110, e), faF=30, uaB=lerp(-160, -120, e), faB=-30, thF=lerp(170, 150, e), shF=-20,
                 thB=lerp(-170, -150, e), shB=20, eye=keys(f, [(0, 0.0), (70, 0.0), (76, 1.1, "snap"), (96, 1.0)]),
                 tick=f * 9, crack=.3, fistF=0, fistB=0, look=(0, .6))

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 640, lerp(1.0, 1.08, f / self.dur), 0, fx.shake(f, 76, 6, 10, 2))
        bg(cv, "st_ceiling", "station_dark")
        draw_character(cv, CUR, posed(self.cur, f, 2), light=(0, 1), lw=4)
        cv.restore()
        fx2.flicker(cv, f, 15, .15, .4)
        fx.vignette(cv, .7, "#06040A")
        if 72 <= f <= 90:
            fx.speed_lines(cv, f, (W / 2, H / 2 + 40), 260, 1500, 70, C("#1A2E33"), (2, 6), 7, .7)


# ============================================================ S05 Ren close-up
class S05(Shot):
    dur = 60
    cues = [(10, "ink", 1)]
    sub = "Encore un retardataire."

    def draw(self, cv, f):
        bg_gradient(cv, "#1E2228", "#07070A")
        fx2.motes(cv, f, 30, 8, .3)
        talk = [0, .25, .1, .3, 0, .2][(f // 3) % 6] if 18 < f < 40 else 0
        portrait(cv, REN, 1150, 520, 220, 184, light=(1, -.6), lw=5, face=-1, brow=.35, eye=keys(f, [(0, .7), (8, 1.0, "out")]),
                 look=(.8, -.2), mouth=talk, grin=.35)
        fx2.ink_drops(cv, f, (720, 980), 9, 3)
        fx2.flicker(cv, f, 18, .05, .25)
        fx.subtitle(cv, self.sub, f / 24 - .4, 2.0)


# ============================================================ S06 lunge & dodge
class S06(Shot):
    """Side view. The curse coils, dashes, claws -> Ren sidesteps, the pillar
    behind takes the hit."""
    dur = 96
    cues = [(10, "whoosh", 1), (20, "impact", 1), (21, "crumble", 30)]

    def cur(self, f):
        k = keys(f, [
            (0, dict(x=1950, torso=190, uaF=40, faF=60, uaB=-40, faB=50, thF=20, shF=-30, thB=-15, shB=10, sqy=1.0), "io"),
            (10, dict(x=1990, torso=205, uaF=-60, faF=40, uaB=-80, faB=30, thF=50, shF=-90, thB=-40, shB=-40, sqy=.86), "snap"),
            (18, dict(x=1300, torso=130, uaF=110, faF=-10, uaB=-90, faB=20, thF=70, shF=-40, thB=-70, shB=-10, sqy=1.05), "out3"),
            (30, dict(x=1220, torso=145, uaF=95, faF=10, uaB=-70, faB=30, thF=50, shF=-50, thB=-50, shB=-20, sqy=1.0), "io"),
            (96, dict(x=1260, torso=165, uaF=40, faF=60, uaB=-30, faB=50, thF=25, shF=-30, thB=-20, shB=0, sqy=1.0)),
        ])
        return P(y=820, s=1.0, face=-1, eye=1, tick=f * 6, crack=.3, fistF=0, look=(1, 0), **k)

    def ren(self, f):
        k = keys(f, [
            (0, dict(x=900, y=905, torso=178, uaF=20, faF=50, uaB=-20, faB=30, thF=12, shF=-10, thB=-10, shB=-6), "hold"),
            (12, dict(x=900, y=905, torso=178, uaF=20, faF=50, uaB=-20, faB=30, thF=12, shF=-10, thB=-10, shB=-6), "out"),
            (16, dict(x=860, y=930, torso=200, uaF=60, faF=80, uaB=-60, faB=40, thF=40, shF=-60, thB=-30, shB=-50), "out3"),
            (26, dict(x=520, y=860, torso=195, uaF=80, faF=60, uaB=-90, faB=30, thF=70, shF=-110, thB=20, shB=-120), "in"),
            (34, dict(x=440, y=930, torso=160, uaF=70, faF=70, uaB=-40, faB=60, thF=60, shF=-90, thB=-40, shB=-60), "out"),
            (96, dict(x=450, y=915, torso=170, uaF=55, faF=80, uaB=-30, faB=60, thF=40, shF=-50, thB=-30, shB=-40)),
        ])
        return ren_pose(s=1.0, face=1, brow=.8, look=(1, 0), fistF=0, **k)

    def draw(self, cv, f):
        cx = keys(f, [(0, 1300), (20, 1150, "out"), (96, 1100)])
        cv.save()
        camera(cv, cx, 740, 1.12, 0, fx.shake(f, 20, 14, 12, 3))
        bg(cv, "st_side")
        if f >= 20:
            fx.cracks(cv, (1050, 620), 240, 21, 9, 6, clamp((f - 20) / 4))
        if 12 <= f <= 20:
            draw_multiples(cv, CUR, [self.cur(f - k) for k in (3, 2, 1)], (-1, -.8), .25)
        draw_character(cv, CUR, posed(self.cur, f, 1 if f < 32 else 2), light=(-1, -.8))
        if 14 <= f <= 26:
            draw_multiples(cv, REN, [self.ren(f - k) for k in (2, 1)], (-1, -.8), .25)
        draw_character(cv, REN, posed(self.ren, f, 1 if f < 36 else 2), light=(-1, -.8))
        if f >= 20:
            fx.Debris(61, 18, (1050, 620), (-200, -500), (600, 300), (8, 22), col="#A7A39C").draw(cv, (f - 20) / 24, floor=1150)
            fx.dust_burst(cv, f, 20, (1050, 700), .8, 6)
        cv.restore()
        if 12 <= f <= 18:
            fx.parallel_lines(cv, f, 180, 60, C("#DDE6E8"), (2, 5), 61, .5)
        if 20 <= f <= 44:
            fx.sfx(cv, "KRAK", 1000, 300, 110, (f - 20) / 24, angle=-8)
        fx2.flicker(cv, f, 21, .05, .25)
        fx.vignette(cv, .5, "#06040A")

    def post(self, arr, f):
        return fx.impact_frame(arr, 0) if f == 20 else arr


# ============================================================ S07 exchange
class S07(Shot):
    """Three ink slashes, three blocks, then the claw counter."""
    dur = 144
    cues = [(10, "ink", 1), (14, "clash", 1), (40, "ink", 1), (44, "clash", 1), (70, "ink", 1), (74, "clash", 1),
            (100, "whoosh", 1), (106, "impact", 1)]
    SL = (10, 40, 70)

    def ren(self, f):
        ks = [(0, dict(x=950, torso=168, uaF=40, faF=90, uaB=-30, faB=50, thF=40, shF=-50, thB=-30, shB=-30), "io")]
        for i, t in enumerate(self.SL):
            hi = i % 2 == 0
            ks += [(t - 6, dict(x=980 + i * 40, torso=200, uaF=-120 if hi else -40, faF=60, uaB=-60, faB=40,
                                thF=50, shF=-60, thB=-40, shB=-40), "snap"),
                   (t + 2, dict(x=1110 + i * 40, torso=148, uaF=110 if hi else 60, faF=0, uaB=-80, faB=30,
                                thF=70, shF=-40, thB=-60, shB=-20), "out3"),
                   (t + 14, dict(x=1080 + i * 40, torso=165, uaF=60, faF=60, uaB=-40, faB=50, thF=50, shF=-50, thB=-40, shB=-30),
                    "io")]
        ks += [(100, dict(x=1150, torso=170, uaF=100, faF=110, uaB=60, faB=110, thF=40, shF=-40, thB=-40, shB=-30), "snap"),
               (106, dict(x=1120, torso=190, uaF=110, faF=110, uaB=70, faB=110, thF=30, shF=-30, thB=-50, shB=-30), "out3"),
               (144, dict(x=1020, torso=180, uaF=100, faF=110, uaB=60, faB=110, thF=35, shF=-40, thB=-45, shB=-30))]
        return ren_pose(y=915, face=1, brow=1, eye=.9, look=(1, 0), fistF=0, **keys(f, ks))

    def cur(self, f):
        ks = [(0, dict(x=1450, torso=170, uaF=60, faF=80, uaB=-30, faB=60, thF=25, shF=-25, thB=-20, shB=0), "io")]
        for i, t in enumerate(self.SL):
            ks += [(t + 2, dict(x=1460 + i * 30, torso=190, uaF=120, faF=60, uaB=-10, faB=90, thF=20, shF=-20, thB=-25, shB=0), "snap"),
                   (t + 10, dict(x=1480 + i * 30, torso=180, uaF=100, faF=70, uaB=-20, faB=80, thF=25, shF=-25, thB=-20, shB=0), "io")]
        ks += [(92, dict(x=1520, torso=200, uaF=-80, faF=40, uaB=-40, faB=60, thF=30, shF=-30, thB=-30, shB=0), "snap"),
               (104, dict(x=1300, torso=140, uaF=110, faF=10, uaB=-70, faB=40, thF=60, shF=-50, thB=-50, shB=-10), "out3"),
               (144, dict(x=1320, torso=160, uaF=70, faF=50, uaB=-40, faB=50, thF=40, shF=-40, thB=-30, shB=0))]
        return P(y=820, s=1.0, face=-1, eye=1, tick=f * 6, crack=.35, fistF=0, look=(1, 0), **keys(f, ks))

    def draw(self, cv, f):
        cx = keys(f, [(0, 1250), (144, 1280)])
        z = keys(f, [(0, 1.18), (100, 1.22), (106, 1.32, "snap"), (144, 1.25)])
        cv.save()
        sh = fx.shake(f, 106, 18, 12, 7)
        for t in self.SL:
            s2 = fx.shake(f, t + 4, 6, 6, t)
            sh = (sh[0] + s2[0], sh[1] + s2[1])
        camera(cv, cx, 700, z, 0, sh)
        bg(cv, "st_side")
        pc = posed(self.cur, f, 1 if f > 90 else 2)
        Jc = draw_character(cv, CUR, pc, light=(-1, -.8))
        pr = posed(self.ren, f, 1)
        Jr = draw_character(cv, REN, pr, light=(-1, -.8))
        for i, t in enumerate(self.SL):
            rv = clamp((f - t + 1) / 4)
            fade = clamp((t + 22 - f) / 10)
            if rv > 0 and fade > 0:
                hp = self.ren(t + 2)
                hand = to_world(hp, solve(REN, hp)["handF"])
                hi = i % 2 == 0
                p0 = (hand[0] - 140, hand[1] - (300 if hi else 60))
                p2 = (hand[0] + 300, hand[1] + (200 if hi else -140))
                ctrl = (hand[0] + 160, hand[1] - (140 if hi else 180))
                fx2.brush_stroke(cv, p0, ctrl, p2, 34, rv, fade, seed=70 + i, glow=.4)
            if t + 4 <= f <= t + 14:
                fx.sparks(cv, f, (1400 + i * 30, 560), 260, 20, seed=t, col="#8FEFFF", t=(f - t - 4) / 12)
                fx.shockwave(cv, f, t + 4, (1400 + i * 30, 560), 260, 7, "#DDF7FF", 12, .9)
        if 104 <= f <= 118:
            fx.shockwave(cv, f, 106, (1280, 600), 420, 10, "#FFFFFF", 18, .8)
        cv.restore()
        if 96 <= f <= 104:
            fx.parallel_lines(cv, f, 180, 50, C("#E6EEF0"), (2, 5), 77, .5)
        fx2.flicker(cv, f, 22, .05, .25)
        fx.vignette(cv, .5, "#06040A")

    def post(self, arr, f):
        if f in (14, 44, 74):
            return fx.chroma_shift(arr, 8)
        return fx.impact_frame(arr, 0) if f == 106 else arr


# ============================================================ S08 knock-back
class S08(Shot):
    dur = 72
    cues = [(4, "impact_big", 1), (8, "skid", 30)]

    def ren(self, f):
        if f < 4:
            return ren_pose(x=1500, y=900, torso=170, uaF=100, faF=110, uaB=60, faB=110, thF=35, shF=-40, thB=-45, shB=-30, face=-1,
                            brow=1)
        if f < 14:
            t = (f - 4) / 10
            return ren_pose(x=lerp(1500, 900, t), y=lerp(880, 940, t) - 80 * math.sin(math.pi * t), torso=225, head=-25,
                            uaF=-120, faF=30, uaB=-150, faB=20, thF=60, shF=-40, thB=10, shB=-60, face=-1, eye=.3, brow=1)
        k = keys(f, [(14, dict(x=900, torso=150, uaF=-60, faF=40, uaB=40, faB=60, thF=95, shF=-130, thB=-50, shB=-100, sqy=.88), "out3"),
                     (36, dict(x=540, torso=150, uaF=-20, faF=50, uaB=60, faB=40, thF=95, shF=-130, thB=-55, shB=-100, sqy=.96), "io"),
                     (72, dict(x=530, torso=160, uaF=10, faF=60, uaB=50, faB=40, thF=95, shF=-125, thB=-55, shB=-100, sqy=1.0))])
        return ren_pose(y=1005, face=-1, brow=1, eye=.8, look=(1, 0), **k)

    def draw(self, cv, f):
        cx = keys(f, [(0, 1300), (14, 1000, "out"), (40, 900, "io"), (72, 900)])
        cv.save()
        camera(cv, cx, 720, 1.0, -3, fx.shake(f, 4, 22, 14, 8))
        bg(cv, "st_side_far")
        if f >= 14:
            for k in range(0, min(f - 14, 22), 3):
                fx.dust_burst(cv, f, 14 + k, (lerp(900, 560, EASE["out3"](k / 22)), 1110), .45, 300 + k, dirx=1, n=6)
        if 4 <= f < 14:
            draw_multiples(cv, REN, [self.ren(f - k) for k in (3, 2, 1)], (-1, -.8), .25)
        draw_character(cv, REN, posed(self.ren, f, 1 if f < 20 else 2), light=(-1, -.8))
        cv.restore()
        if 4 <= f <= 12:
            fx.parallel_lines(cv, f, 0, 60, C("#E6EEF0"), (2, 6), 81, .55)
        if 14 <= f <= 48:
            fx.sfx(cv, "SKRRT", 760, 330, 100, (f - 14) / 24, angle=-5)
        fx2.flicker(cv, f, 23, .05, .25)
        fx.vignette(cv, .5, "#06040A")

    def post(self, arr, f):
        if f == 4:
            return fx.impact_frame(arr, 0)
        if f == 5:
            return fx.impact_frame(arr, 1)
        return arr


# ============================================================ S09 "I'll stop holding back"
class S09(Shot):
    dur = 72
    cues = [(0, "drone", 72), (30, "ink_rise", 40)]
    sub = "Bon… j'arrête de me retenir."

    def draw(self, cv, f):
        bg_gradient(cv, "#16191F", "#050508")
        fx2.ink_smoke(cv, f, (900, 900), 260, clamp(f / 30), seed=9)
        talk = [0, .25, .05, .3, .1, 0][(f // 3) % 6] if 14 < f < 44 else 0
        portrait(cv, REN, 900, 470, 230, 176, light=(-1, -.6), lw=5, brow=1.0, eye=keys(f, [(0, .55), (44, .55), (50, 1.0, "snap")]),
                 look=(.9, 0), mouth=talk, grin=keys(f, [(0, .2), (50, .8, "out")]))
        cv.drawPath(catmull([(1068, 588), (1082, 640), (1076, 690)], False), paint(C("#7A1222"), stroke=7))   # blood at the lip
        if f >= 46:   # eyes ignite gold
            a = clamp((f - 46) / 6)
            for (ex, ey, r) in ((996, 445, 22), (1088, 442, 14)):
                cv.drawCircle(ex, ey, r * 2, paint(with_alpha(C("#FFC857"), .45 * a), blur=r))
        fx.subtitle(cv, self.sub, f / 24 - .4, 2.2)
        fx.vignette(cv, .6, "#050308")


# ============================================================ S10 the seal
class S10(Shot):
    """Ren traces a giant ensō seal with his arm; glyphs fill in; the curse
    screams and charges."""
    dur = 96
    cues = [(0, "ink", 1), (14, "ink", 1), (30, "ink", 1), (44, "hum", 50), (56, "growl", 30), (70, "whoosh", 1)]

    def ren(self, f):
        a = keys(f, [(0, -60), (40, 300, "io"), (52, 300)])   # arm sweeps a full circle
        return ren_pose(x=640, y=915, s=1.0, face=1, torso=172, uaF=a, faF=10, uaB=-40, faB=60, thF=40, shF=-40, thB=-35,
                        shB=-25, fistF=0, brow=1, eye=1, look=(1, -.1))

    def cur(self, f):
        k = keys(f, [(0, dict(x=1650, torso=175, uaF=40, faF=60, uaB=-30, faB=50, thF=20, shF=-25, thB=-20, shB=0), "io"),
                     (56, dict(x=1680, torso=210, uaF=-100, faF=40, uaB=-140, faB=40, thF=40, shF=-60, thB=-30, shB=-20), "snap"),
                     (70, dict(x=1640, torso=140, uaF=90, faF=10, uaB=-90, faB=20, thF=70, shF=-60, thB=-60, shB=-20), "out"),
                     (96, dict(x=1420, torso=135, uaF=95, faF=5, uaB=-90, faB=20, thF=75, shF=-60, thB=-60, shB=-20))])
        return P(y=820, s=1.0, face=-1, eye=1.2, tick=f * 30, crack=.5, fistF=0, look=(1, 0), **k)

    def draw(self, cv, f):
        z = keys(f, [(0, 1.08), (96, 1.16)])
        cv.save()
        camera(cv, 1150, 720, z, 0, fx.shake(f, 56, 8, 30, 9))
        bg(cv, "st_side", "station_dark")
        Jc = draw_character(cv, CUR, posed(self.cur, f, 2), light=(-1, -.8))
        pr = posed(self.ren, f, 1)
        Jr = draw_character(cv, REN, pr, light=(-1, -.8))
        sc = (Jr["shF"][0] + 300, Jr["shF"][1] + 10)
        fx2.seal(cv, sc, 230, clamp(f / 52), f, glow=clamp((f - 30) / 20), rot=f * .4)
        if 30 <= f:
            fx2.ink_smoke(cv, f, (Jr["pel"][0], Jr["pel"][1] + 200), 200, .8, seed=13)
        cv.restore()
        if 56 <= f <= 80:
            fx.sfx(cv, "GHHAAAA", 1450, 260, 100, (f - 56) / 24, angle=8, fill="#BFF6FF")
        fx.vignette(cv, .55, "#06040A")


# ============================================================ S11 slow approach
class S11(Shot):
    """Slow motion, silence: both dash toward each other (on 3s)."""
    dur = 72
    cues = [(0, "silence", 72), (0, "heartbeat", 72)]

    def ren(self, f):
        g = on(f, 3)
        t = g / self.dur
        cyc = math.sin(g * .22)
        return ren_pose(x=lerp(500, 820, t), y=920, face=1, torso=142, uaF=95, faF=10, uaB=-70, faB=40, thF=60 + 25 * cyc,
                        shF=-50 - 30 * max(0, -cyc), thB=-50 - 25 * cyc, shB=-40 - 40 * max(0, cyc), fistF=0, brow=1.1, eye=.9)

    def cur(self, f):
        g = on(f, 3)
        t = g / self.dur
        cyc = math.sin(g * .2 + 1)
        return P(x=lerp(1700, 1380, t), y=820, s=1.0, face=-1, torso=135, uaF=100, faF=0, uaB=-80, faB=30, thF=65 + 25 * cyc,
                 shF=-50 - 30 * max(0, -cyc), thB=-55 - 25 * cyc, shB=-30, eye=1.2, tick=g * 2, crack=.55, fistF=0, look=(1, 0))

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1120, 700, lerp(1.0, 1.12, f / self.dur))
        bg(cv, "st_side", "station_dark")
        Jr = draw_character(cv, REN, posed(self.ren, f, 3), light=(-1, -.8))
        draw_character(cv, CUR, posed(self.cur, f, 3), light=(-1, -.8))
        fx2.seal(cv, (Jr["handF"][0] + 40, Jr["handF"][1]), 90, 1.0, f, glow=1.0, rot=f * 2)
        cv.restore()
        # desaturate + letterbox: time slows
        cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=with_alpha(C("#1A2630"), .35), BlendMode=skia.BlendMode.kColor))
        fx.letterbox(cv, int(90 * clamp(f / 12)))
        fx.vignette(cv, .6, "#06040A")


# ============================================================ S12 ÉCLIPSE
class S12(Shot):
    """Palm-seal on the clock face. Black core, pale-cyan corona."""
    dur = 48
    cues = [(6, "impact_big", 1), (6, "eclipse", 40)]

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 680, keys(f, [(0, 1.2), (6, 1.32, "snap"), (48, 1.24)]), 0, fx.shake(f, 6, 40, 26, 12))
        bg(cv, "st_side", "station_dark")
        ren = ren_pose(x=980, y=915, face=1, torso=140, uaF=95, faF=0, uaB=-80, faB=40, thF=70, shF=-40, thB=-65, shB=-10, fistF=0,
                       brow=1.2, eye=1)
        Jr = draw_character(cv, REN, ren, light=(1, -.6))
        hand = Jr["handF"]
        cur = P(x=0, y=0, s=1.0, face=-1, torso=keys(f, [(0, 150), (8, 215, "snap"), (48, 225)]), head=keys(f, [(0, 0), (8, -35, "snap")]),
                uaF=60, faF=40, uaB=-120, faB=40, thF=40, shF=-40, thB=-40, shB=-20, eye=1.2, tick=f * 50,
                crack=keys(f, [(0, .6), (8, 1.0, "snap")]), fistF=0)
        cx, cy = reach(CUR, cur, "headc", (hand[0] + 70, hand[1] - 10))
        cur["x"], cur["y"] = cx + (f >= 8) * 40, cy
        draw_character(cv, CUR, cur, light=(1, -.6))
        st = keys(f, [(0, 0), (6, 1.0, "snap"), (30, .3), (48, 0)])
        fx.black_flash(cv, f, (hand[0] + 50, hand[1]), 520, st, seed=12, glow=GLOW, mid=CORE)
        if f >= 6:
            r = 160 * keys(f, [(6, .2), (10, 1.0, "out"), (48, .8)])
            cv.drawCircle(hand[0] + 50, hand[1], r * 1.5, paint(with_alpha(C(GLOW), .5), blur=40))
            cv.drawCircle(hand[0] + 50, hand[1], r, paint(C("#030305")))
            cv.drawCircle(hand[0] + 50, hand[1], r, paint(C(CORE), stroke=6))
        fx.shockwave(cv, f, 6, (hand[0] + 50, hand[1]), 1400, 16, CORE, 34, .6)
        fx2.lamp_burst(cv, f, 8, [(400, 120), (1100, 90), (1800, 110)])
        cv.restore()
        if 6 <= f <= 12:
            fx.speed_lines(cv, f, (W / 2, H / 2), 240, 1500, 140, INK, (3, 10), 120, 1, on=1)
        if 8 <= f <= 40:
            fx.sfx(cv, "ÉCLIPSE", W / 2 + 300, 210, 130, (f - 8) / 24, angle=-6, fill="#E9FFFF", out="#05040A")

    def post(self, arr, f):
        if f == 6:
            return fx.impact_frame(arr, 0)
        if f == 7:
            return fx.impact_frame(arr, 1)
        if f == 8:
            a = fx.impact_frame(arr, 0)
            a[..., 0] = a[..., 0] // 3
            return a
        if f in (9, 10):
            return fx.chroma_shift(arr, 16 - (f - 9) * 8)
        return arr


# ============================================================ S13 dissolve
class S13(Shot):
    dur = 96
    cues = [(0, "crumble", 40), (10, "shatter", 1), (30, "ash", 60)]

    def __init__(self):
        self.ash = fx2.Ash(131, 160, (1150, 250, 1650, 1100))
        self.shards = fx.Debris(132, 26, (1380, 420), (150, -500), (500, 300), (10, 26), col="#ECE6D6", shade="#B9B1A0", shard=True)

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 700, lerp(1.08, 1.0, EASE["out"](f / self.dur)))
        bg(cv, "st_side", "station_dark")
        ren = ren_pose(x=900, y=915, face=1, torso=keys(f, [(0, 145), (60, 172, "io")]), uaF=keys(f, [(0, 95), (60, 20, "io")]),
                       faF=keys(f, [(0, 0), (60, 40, "io")]), uaB=-60, faB=40, thF=keys(f, [(0, 70), (60, 25, "io")]),
                       shF=keys(f, [(0, -40), (60, -20, "io")]), thB=-50, shB=-15, fistF=0, brow=.6, eye=.8, look=(1, 0),
                       _t=f, wind=(-.3, 0))
        draw_character(cv, REN, ren, light=(-1, -.8))
        a = clamp(1 - (f - 26) / 40)
        if a > 0:
            cur = P(x=1500, y=830, s=1.0, face=-1, torso=keys(f, [(0, 225), (40, 200, "io")]), head=-30, uaF=keys(f, [(0, 60), (40, 10)]),
                    faF=20, uaB=-100, faB=20, thF=30, shF=-50, thB=-40, shB=-40, eye=keys(f, [(0, 1.0), (14, 0.0)]), tick=0,
                    crack=1.0, shatter=clamp((f - 10) / 4), fistF=0, sqy=lerp(1, .92, clamp(f / 40)))
            cv.saveLayerAlpha(None, int(255 * a))
            draw_character(cv, CUR, cur, light=(-1, -.8))
            cv.restore()
        if f >= 10:
            self.shards.draw(cv, (f - 10) / 24, floor=1160)
        self.ash.draw(cv, max(0, f - 24) / 24)
        cv.restore()
        fx.vignette(cv, .55, "#06040A")


# ============================================================ S14 the clock starts again
class S14(Shot):
    dur = 144
    cues = [(0, "drone", 144), (30, "tick", 1), (54, "tick", 1), (78, "tick", 1), (102, "tick", 1), (126, "tick", 1)]

    def ren(self, f):
        return ren_pose(**walk(f, 1500, -2.2, 980, .62, face=-1, period=20))

    def draw(self, cv, f):
        cv.save()
        camera(cv, 1200, 680, lerp(1.06, 1.0, EASE["io"](f / self.dur)))
        bg(cv, "st_wide")
        draw_character(cv, REN, posed(self.ren, f, 2), light=(-1, -.8), lw=3)
        cv.restore()
        fx2.motes(cv, f, 50, 4, .35)
        fx2.flicker(cv, f, 25, .06, .3, steady_after=24)
        fx.vignette(cv, .55, "#06040A")
        if f >= 100:
            a = clamp((f - 100) / 10)
            cv.drawRect(skia.Rect.MakeWH(W, H), paint(with_alpha(C("#040306"), a * .88)))
            draw_text(cv, "LE RÉVEIL", W / 2, H / 2 - 4, 110, with_alpha(C("#EDE6D8"), a), fpath=FONT_SFX)
            draw_text(cv, "scène originale", W / 2, H / 2 + 70, 38, with_alpha(C(GLOW), a), fpath=FONT_SUB)


SHOTS = [S01(), S02(), S03(), S04(), S05(), S06(), S07(), S08(), S09(), S10(), S11(), S12(), S13(), S14()]


def timeline():
    t, out = 0, []
    for s in SHOTS:
        out.append((t, s))
        t += s.dur
    return out, t
