"""The 10 shots (cuts) of the sequence — layout, key poses, timing, FX.

Every shot exposes:  dur (frames), draw(cv, f), post(arr, f) and cues (sound).
Plate space for 3D BG plates is 2400x1350; `camera()` maps it to 1920x1080.
"""
import math
import numpy as np
import skia
from .core import (W, H, C, INK, paint, poly, catmull, keys, on, lerp, clamp, EASE, Rng, with_alpha, mix,
                   draw_text, font, FONT_JP, FONT_SFX, FONT_SUB, dirv, add)
from .rig import P, draw_character, portrait, draw_multiples, solve, to_world
from .characters import SUKUNA, SPEC_CHOSO as CHOSO, SPEC_YUJI as YUJI, SPEC_MAKI as MAKI, SPEC_MIGUEL as MIGUEL
from . import fx

PW, PH = 2400, 1350


def camera(cv, cx, cy, zoom, rot=0.0, sh=(0, 0)):
    """Plate-space camera, clamped so the plate always covers the frame."""
    m = 1.0 + abs(rot) * .022
    zoom = max(zoom, m * W / PW, m * H / PH)
    hw, hh = W / 2 / zoom * m, H / 2 / zoom * m
    cx = min(max(cx, hw), PW - hw)
    cy = min(max(cy, hh), PH - hh)
    cv.translate(W / 2 + sh[0], H / 2 + sh[1])
    cv.rotate(rot)
    cv.scale(zoom, zoom)
    cv.translate(-cx, -cy)


def draw_plate(cv, name, grade):
    cv.drawImage(fx.plate(name, grade), 0, 0)


def wind_of(posefn, f, k=22.0):
    a, b = posefn(f - 1), posefn(f)
    vx = (b["x"] - a["x"]) * b["face"] / k
    vy = (b["y"] - a["y"]) / k
    return (max(-1.6, min(1.6, vx)), max(-1.6, min(1.6, vy)))


def posed(posefn, f, step=2):
    """Pose at frame f exposed on `step`s, with secondary-motion wind."""
    g = on(f, step)
    p = posefn(g)
    p["wind"] = wind_of(posefn, g)
    return p


def reach(spec, pose, joint, target):
    """Translate a pose so that `joint` lands exactly on `target` (contact)."""
    J = solve(spec, pose)
    w = to_world(pose, J[joint])
    return (pose["x"] + target[0] - w[0], pose["y"] + target[1] - w[1])


def rope(cv, pts, w=20, f=0):
    """Miguel's Black Rope (curse-cancelling cursed tool)."""
    path = poly(pts, closed=False)
    cv.drawPath(path, paint(INK, stroke=w + 7, cap=skia.Paint.kRound_Cap))
    cv.drawPath(path, paint(C("#17141C"), stroke=w))
    # braid ticks
    for (a, b) in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = int(L / (w * .9))
        d = ((b[0] - a[0]) / (L or 1), (b[1] - a[1]) / (L or 1))
        nn = (-d[1], d[0])
        for i in range(n):
            t = (i + .5 + (f % 4) * .0) / max(n, 1)
            c = (lerp(a[0], b[0], t), lerp(a[1], b[1], t))
            p0 = add(add(c, nn, -w * .42), d, -w * .25)
            p1 = add(add(c, nn, w * .42), d, w * .25)
            cv.drawLine(*p0, *p1, paint(C("#3C3744"), stroke=w * .18))
    hl = [add(p, (-.0, -1.0), w * .22) for p in pts]
    cv.drawPath(poly(hl, closed=False), paint(with_alpha(C("#6D6878"), .7), stroke=w * .12))


def bg_gradient(cv, top, bottom):
    sh = skia.GradientShader.MakeLinear([(0, 0), (0, H)], [C(top), C(bottom)])
    cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=sh))


def sweat(cv, x, y, s, t):
    if t < 0:
        return
    yy = y + 260 * EASE["in"](min(1, t)) * s / 100
    p = catmull([(x, yy - 30 * s / 100), (x + 13 * s / 100, yy + 6 * s / 100), (x, yy + 16 * s / 100),
                 (x - 13 * s / 100, yy + 6 * s / 100)], True, .6)
    cv.drawPath(p, paint(C("#DDEBF2")))
    cv.drawPath(p, paint(INK, stroke=3))


def blood_streak(cv, pts, w=10):
    cv.drawPath(catmull(pts, False, .5), paint(C("#7A1222"), stroke=w))


class Shot:
    dur = 24
    cues = []

    def draw(self, cv, f):
        pass

    def post(self, arr, f):
        return arr


# =============================================================== S01
class S01_King(Shot):
    """Low angle, slow push-in: Sukuna right after his 2nd Black Flash.
    Story beat: the threat is back. Hold-heavy timing (on 2s/3s), only the
    FX crackle on 1s."""
    dur = 72
    cues = [(0, "bf_crackle", 30), (0, "drone", 72), (2, "boom_low", 1)]

    def __init__(self):
        self.smoke_b = fx.Smoke(11, 26, (300, 200, 2200, 900), (110, 240), (0.9, -0.35), "#2A1E2C", "#130C16", "#4B3446", swirl=.6)
        self.smoke_f = fx.Smoke(12, 14, (200, 1150, 2300, 1400), (90, 200), (-0.8, -0.2), "#1D1420", "#0B070D", "#33242F")

    def pose(self, f):
        k = keys(f, [
            (0, dict(torso=160, uaF=98, faF=4, uaB=-55, faB=40, ua2F=55, fa2F=50, ua2B=-40, fa2B=60, thF=30, shF=-25, thB=-25, shB=-10,
                     head=8, neck=6, eye=1.0, brow=.8, look=(.3, 0), x=1190, y=930), "hold"),
            (18, dict(torso=160, uaF=98, faF=4, uaB=-55, faB=40, ua2F=55, fa2F=50, ua2B=-40, fa2B=60, thF=30, shF=-25, thB=-25, shB=-10,
                      head=8, neck=6, eye=1.0, brow=.8, look=(.3, 0), x=1190, y=930), "io3"),
            (44, dict(torso=176, uaF=25, faF=70, uaB=-20, faB=35, ua2F=30, fa2F=55, ua2B=-25, fa2B=45, thF=16, shF=-12, thB=-14, shB=-6,
                      head=-6, neck=-4, eye=1.0, brow=.5, look=(1, 0), x=1200, y=920), "out"),
            (58, dict(torso=178, uaF=22, faF=74, uaB=-18, faB=38, ua2F=28, fa2F=58, ua2B=-22, fa2B=48, thF=16, shF=-12, thB=-14, shB=-6,
                      head=-10, neck=-4, eye=.85, brow=.9, look=(1, -.2), grin=.6, x=1200, y=918)),
        ])
        k["x"] = k["x"] - 120
        k["y"] = k["y"] + 215
        return P(s=2.55, face=1, fist2F=1, fist2B=0, **k)

    def draw(self, cv, f):
        z = lerp(1.0, 1.13, EASE["io"](f / self.dur))
        sh = fx.shake(f, 0, 16, 12)
        cv.save()
        camera(cv, 1200, 700, z, 0, sh)
        draw_plate(cv, "ruins_low", "cursed")
        self.smoke_b.draw(cv, f, alpha=.62, grow=.1)
        p = posed(self.pose, f, 2)
        J = draw_character(cv, SUKUNA, p, light=(1.0, -0.7), lw=3.2)
        fist = J["handF"]
        st = keys(f, [(0, 1.0), (14, .85, "in"), (34, 0.0)])
        fx.black_flash(cv, f, fist, 420, st, seed=3)
        fx.sparks(cv, f, fist, 520, 40, seed=4, t=f / 30)
        fx.shockwave(cv, f, 0, fist, 700, 14, "#FF2A3A", 26)
        self.smoke_f.draw(cv, f, alpha=.85)
        cv.restore()
        fx.vignette(cv, .65, "#12060C")

    def post(self, arr, f):
        if f in (0, 1):
            return fx.impact_frame(arr, 0, red=(f == 1))
        return arr


# =============================================================== S02
class S02_Miguel(Shot):
    dur = 42
    cues = [(0, "tension", 42)]
    sub = "Ça craint. Il va commencer à les enchaîner…\nOn doit se tirer d'ici."

    def draw(self, cv, f):
        bg_gradient(cv, "#3A2C3A", "#140E16")
        fx.parallel_lines(cv, f, 200, 50, C("#4A3A48"), (2, 6), 21, .8, on=3)
        z = lerp(1.0, 1.05, f / self.dur)
        cv.save()
        cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-W / 2, -H / 2)
        talk = [0, .25, .1, .3, 0, .2, .05, .28, .1, 0][(f // 3) % 10] if 6 < f < 34 else 0
        portrait(cv, MIGUEL, 1120, 470, 200, 186, light=(1.0, -.6), lw=5, face=-1, mouth=talk, brow=.5)
        # lens glint
        t = (f - 6) / 8
        if 0 <= t <= 1:
            cv.save()
            cv.clipRect(skia.Rect.MakeXYWH(800, 380, 260, 100))
            x = lerp(820, 1060, t)
            cv.drawPath(poly([(x, 380), (x + 22, 380), (x - 18, 480), (x - 40, 480)]), paint(with_alpha(C("#FFFFFF"), .8)))
            cv.restore()
        sweat(cv, 1240, 300, 120, (f - 10) / 30)
        cv.restore()
        fx.subtitle(cv, self.sub, f / 24, self.dur / 24)


# =============================================================== S03
class S03_Maki(Shot):
    dur = 48
    cues = [(0, "sting", 1)]
    sub = "En comptant celui qu'il m'a mis… c'est son deuxième\nRayon Noir !!"

    def draw(self, cv, f):
        bg_gradient(cv, "#2A0E14", "#0C0508")
        fx.speed_lines(cv, f, (800, 520), 330, 1400, 110, C("#5A1420"), (3, 10), 31, 1, on=2)
        eye = keys(f, [(0, .75), (6, 1.15, "snap"), (40, 1.05)])
        tr = Rng(f // 2)
        jx, jy = (tr.uniform(-3, 3), tr.uniform(-3, 3)) if f < 14 else (0, 0)
        talk = [0, .3, .1, .35, .05, .25, 0, .3][(f // 3) % 8] if 10 < f < 40 else 0
        portrait(cv, MAKI, 820 + jx, 520 + jy, 210, 176, light=(-1.0, -.7), lw=5, eye=eye, brow=.4, look=(.6, 0), mouth=talk)
        blood_streak(cv, [(850 + jx, 350 + jy), (862 + jx, 410 + jy), (856 + jx, 470 + jy)], 8)
        fx.subtitle(cv, self.sub, f / 24 - .1, self.dur / 24)


# =============================================================== S04
class S04_Yuji(Shot):
    dur = 42
    cues = [(0, "tension", 42)]
    sub = "Il va peut-être récupérer son sort d'inversion…\ncomme maître Gojo."

    def draw(self, cv, f):
        bg_gradient(cv, "#252B3C", "#0E1018")
        fx.parallel_lines(cv, f, 90, 70, C("#323A52"), (2, 5), 41, .9, on=3, length=(300, 1200))
        x = lerp(1130, 1100, EASE["io"](f / self.dur))
        talk = [0, .25, .1, .3, 0, .2, .3, .05][(f // 3) % 8] if 4 < f < 34 else 0
        portrait(cv, YUJI, x, 520, 210, 188, light=(1.0, -.6), lw=5, face=-1, brow=.75, look=(.8, .1), mouth=talk)
        sweat(cv, x - 210, 330, 110, (f - 4) / 32)
        fx.subtitle(cv, self.sub, f / 24, self.dur / 24)


# =============================================================== S05
class S05_Choso(Shot):
    dur = 40
    cues = [(0, "dododo", 40)]
    sub = "Si Yuji et les autres ne disent rien, ce sont des alliés…\nJe dois les aider à mettre Sukuna au tapis !!"

    def draw(self, cv, f):
        bg_gradient(cv, "#1C1820", "#08060A")
        tr = Rng(f)
        jx, jy = tr.uniform(-4, 4), tr.uniform(-4, 4)
        brow = keys(f, [(0, .3), (16, 1.2, "out")])
        eye = keys(f, [(0, 1.0), (16, .7, "out")])
        cv.save()
        portrait(cv, CHOSO, 760 + jx, 640 + jy, 360, 180, light=(-1.0, -.7), lw=7, brow=brow, eye=eye, look=(.7, 0))
        cv.restore()
        # ドドド — onomatopoeia stacked on the right
        for i in range(3):
            t = f / 24 - i * .12
            fx.sfx(cv, "ド", 1520 + i * 120, 230 + i * 230, 190, t, angle=-6, fill="#8A8590", out="#120C14",
                   fpath=FONT_JP, jitter=5, seed=i, f=f, skew=0)
        fx.subtitle(cv, self.sub, f / 24, self.dur / 24)


# =============================================================== S06
class S06_Stairs(Shot):
    """Wide, dutch angle on the stone stairway.  Choso's flying kick from
    the top, Sukuna smashes the steps (PRSH), Yuji charges in foreground with
    the Black Rope."""
    dur = 84
    cues = [(8, "whoosh", 1), (26, "shatter", 1), (34, "impact", 1), (40, "whoosh", 1), (60, "run", 20)]

    def __init__(self):
        self.deb = fx.Debris(61, 26, (1640, 880), (300, -1100), (700, 500), (12, 34), shard=True, col="#D9D3CB", shade="#8D8696")
        self.deb2 = fx.Debris(62, 12, (1500, 520), (500, -400), (600, 300), (8, 18), col="#C8C0B8")

    def choso(self, f):
        t = clamp((f - 10) / 24)
        e = EASE["io"](t)
        x = lerp(520, 1330, e)
        y = lerp(430, 470, e) - 300 * math.sin(math.pi * e)
        k = keys(f, [
            (0, dict(torso=150, thF=95, shF=-120, thB=40, shB=-130, uaF=40, faF=80, uaB=-60, faB=40, sqy=.88), "hold"),
            (6, dict(torso=150, thF=95, shF=-120, thB=40, shB=-130, uaF=40, faF=80, uaB=-60, faB=40, sqy=.88), "out"),
            (10, dict(torso=165, thF=20, shF=-10, thB=-30, shB=-20, uaF=-40, faF=20, uaB=-80, faB=10, sqy=1.08), "io"),
            (26, dict(torso=215, thF=100, shF=-5, thB=30, shB=-120, uaF=150, faF=20, uaB=-150, faB=20, sqy=1.0), "hold"),
            (34, dict(torso=215, thF=100, shF=-5, thB=30, shB=-120, uaF=150, faF=20, uaB=-150, faB=20, sqy=1.0), "out"),
            (48, dict(torso=200, thF=60, shF=-60, thB=0, shB=-90, uaF=100, faF=40, uaB=-110, faB=40, sqy=1.0)),
        ])
        if f >= 34:  # recoil after contact
            r = EASE["out"](clamp((f - 34) / 20))
            x, y = lerp(1330, 1150, r), lerp(470, 560, r) - 60 * math.sin(math.pi * r)
        return P(x=x, y=y, s=1.05, face=1, brow=1, **k)

    def sukuna(self, f):
        k = keys(f, [
            (0, dict(torso=185, uaF=60, faF=100, uaB=-30, faB=60, ua2F=40, fa2F=40, ua2B=-30, fa2B=50, thF=20, shF=-20, thB=-20, shB=-10,
                     x=1720, y=700, head=10), "io"),
            (16, dict(torso=200, uaF=150, faF=40, uaB=-40, faB=60, ua2F=100, fa2F=-10, ua2B=-60, fa2B=40, thF=35, shF=-40, thB=-25, shB=-20,
                      x=1720, y=700, head=0), "snap"),
            (26, dict(torso=150, uaF=30, faF=10, uaB=-40, faB=60, ua2F=10, fa2F=10, ua2B=-60, fa2B=40, thF=50, shF=-70, thB=-35, shB=-40,
                      x=1690, y=730, head=-10), "hold"),
            (30, dict(torso=150, uaF=30, faF=10, uaB=-40, faB=60, ua2F=10, fa2F=10, ua2B=-60, fa2B=40, thF=50, shF=-70, thB=-35, shB=-40,
                      x=1690, y=730, head=-10), "out"),
            (34, dict(torso=170, uaF=150, faF=60, uaB=-20, faB=110, ua2F=60, fa2F=70, ua2B=-40, fa2B=60, thF=30, shF=-30, thB=-25, shB=-20,
                      x=1700, y=720, head=15), "snap"),
            (44, dict(torso=200, uaF=140, faF=70, uaB=-20, faB=110, ua2F=50, fa2F=70, ua2B=-40, fa2B=60, thF=40, shF=-30, thB=-30, shB=-20,
                      x=1800, y=700, head=20), "io"),
            (84, dict(torso=185, uaF=60, faF=110, uaB=-10, faB=100, ua2F=40, fa2F=70, ua2B=-30, fa2B=60, thF=30, shF=-30, thB=-25, shB=-20,
                      x=1830, y=690, head=0)),
        ])
        return P(s=1.15, face=-1, fist2F=1, brow=.9, eye=1, grin=.4, **k)

    def yuji(self, f):
        t = clamp((f - 30) / 54)
        x = lerp(80, 900, EASE["out"](t))
        y = lerp(1180, 1080, EASE["out"](t))
        cyc = (f // 2) % 6 / 6.0 * math.tau  # running cycle on 2s
        sw = math.sin(cyc)
        return P(x=x, y=y + abs(math.cos(cyc)) * -18, s=1.9, face=1, torso=158, neck=8, head=6,
                 uaF=75, faF=45, uaB=55, faB=75, thF=50 + 30 * sw, shF=-40 - 40 * max(0, -sw), thB=-20 - 30 * sw, shB=-60 - 40 * max(0, sw),
                 brow=1.1, eye=.9, look=(1, -.2))

    def draw(self, cv, f):
        cx = keys(f, [(0, 1150), (40, 1300, "io"), (84, 1380)])
        cy = keys(f, [(0, 640), (84, 660)])
        z = keys(f, [(0, .86), (84, .95)])
        sh = fx.shake(f, 26, 10, 8, 3)
        sh2 = fx.shake(f, 34, 18, 10, 4)
        cv.save()
        camera(cv, cx, cy, z, -3, (sh[0] + sh2[0], sh[1] + sh2[1]))
        draw_plate(cv, "stairs_wide", "stone")
        if 24 <= f <= 36:
            fx.cracks(cv, (1640, 905), 160, 3, 8, 5, clamp((f - 26) / 3))
        ps = posed(self.sukuna, f, 2)
        draw_character(cv, SUKUNA, ps, light=(-1, -.8))
        if 26 <= f < 70:
            fx.dust_burst(cv, f, 26, (1640, 900), 1.1, 6)
            self.deb.draw(cv, (f - 26) / 24, floor=1350)
        pc = posed(self.choso, f, 1 if 10 <= f <= 36 else 2)
        if 12 <= f <= 30:
            draw_multiples(cv, CHOSO, [self.choso(f - k) for k in (6, 4, 2)], (-1, -.8), .22)
        draw_character(cv, CHOSO, pc, light=(-1, -.8))
        if 34 <= f <= 40:
            fx.black_flash(cv, f, (1520, 470), 120, .0)  # placeholder (no BF on Choso)
            fx.shockwave(cv, f, 34, (1520, 470), 420, 8, "#FFFFFF", 20, .9)
        if 34 <= f < 70:
            self.deb2.draw(cv, (f - 34) / 24)
        if f >= 30:
            py = posed(self.yuji, f, 2)
            Jy = draw_character(cv, YUJI, py, light=(-1, -.8))
            a, b = Jy["handB"], Jy["handF"]
            d = (b[0] - a[0], b[1] - a[1])
            L = math.hypot(*d) or 1
            u = (d[0] / L, d[1] / L)
            u = (math.cos(math.radians(-38)), math.sin(math.radians(-38)))
            tip = add(b, u, 360)
            bend = add(tip, (math.cos(math.radians(-100)), math.sin(math.radians(-100))), 300)
            rope(cv, [add(b, u, -260), b, tip, bend], 24, f)
        cv.restore()
        if 26 <= f <= 40:
            fx.sfx(cv, "PRSH", 1500, 760, 120, (f - 26) / 24, angle=-12)
        if f < 6:
            fx.parallel_lines(cv, f, 160, 30, C("#FFFFFF"), (2, 4), 8, .5)
        fx.vignette(cv, .45)

    def post(self, arr, f):
        if f == 34:
            return fx.impact_frame(arr, 0)
        return arr


# =============================================================== S07
class S07_Pin(Shot):
    """Yuji rams Sukuna into the wall with the Black Rope (CRMBL), Choso drops
    a heel on his head.  Two impact beats, 14 frames apart."""
    dur = 72
    cues = [(0, "whoosh", 1), (8, "impact_big", 1), (9, "crumble", 30), (26, "whoosh", 1), (36, "impact", 1)]

    def __init__(self):
        self.deb = fx.Debris(71, 30, (1640, 720), (250, -500), (500, 400), (10, 30), col="#B9B1A8", shade="#6B6470")
        self.deb2 = fx.Debris(72, 14, (1450, 470), (150, -600), (500, 300), (8, 20), col="#C8C0B8")

    def sukuna(self, f):
        k = keys(f, [
            (0, dict(x=1260, y=1000, torso=195, uaF=60, faF=90, uaB=-20, faB=80, ua2F=40, fa2F=60, ua2B=-30, fa2B=50,
                     thF=30, shF=-30, thB=-20, shB=-20, head=10, eye=1.0), "in"),
            (8, dict(x=1560, y=980, torso=212, uaF=120, faF=30, uaB=-80, faB=40, ua2F=70, fa2F=30, ua2B=-80, fa2B=30,
                     thF=45, shF=-15, thB=10, shB=-20, head=25, eye=.6), "snap"),
            (12, dict(x=1585, y=975, torso=206, uaF=40, faF=110, uaB=-40, faB=60, ua2F=60, fa2F=80, ua2B=-50, fa2B=70,
                      thF=35, shF=-20, thB=0, shB=-20, head=8, eye=1.0), "io"),
            (34, dict(x=1585, y=975, torso=200, uaF=55, faF=105, uaB=-30, faB=70, ua2F=70, fa2F=75, ua2B=-40, fa2B=70,
                      thF=38, shF=-25, thB=5, shB=-20, head=0, eye=1.0, grin=.5), "snap"),
            (38, dict(x=1590, y=990, torso=210, uaF=95, faF=40, uaB=-70, faB=30, ua2F=90, fa2F=40, ua2B=-70, fa2B=40,
                      thF=40, shF=-25, thB=0, shB=-25, head=-35, neck=-15, eye=.3), "out3"),
            (72, dict(x=1590, y=995, torso=208, uaF=85, faF=50, uaB=-60, faB=40, ua2F=80, fa2F=50, ua2B=-60, fa2B=50,
                      thF=40, shF=-25, thB=0, shB=-25, head=-28, neck=-12, eye=.5)),
        ])
        return P(s=1.95, face=-1, brow=1, **k)

    def yuji(self, f):
        k = keys(f, [
            (0, dict(x=300, y=1120, torso=140, uaF=85, faF=10, uaB=60, faB=50, thF=80, shF=-60, thB=-40, shB=-60, head=20), "in"),
            (8, dict(x=820, y=1090, torso=128, uaF=92, faF=4, uaB=75, faB=30, thF=70, shF=-30, thB=-60, shB=-20, head=25), "snap"),
            (12, dict(x=850, y=1100, torso=132, uaF=88, faF=10, uaB=70, faB=40, thF=75, shF=-45, thB=-55, shB=-30, head=20), "io"),
            (72, dict(x=870, y=1100, torso=134, uaF=86, faF=12, uaB=70, faB=42, thF=74, shF=-45, thB=-55, shB=-30, head=18)),
        ])
        return P(s=2.05, face=1, brow=1.2, eye=.8, mouth=.25, grin=.6, look=(1, -.1), **k)

    def choso(self, f):
        base = dict(s=1.85, face=-1, torso=228, thF=140, shF=-6, thB=40, shB=-110, uaF=165, faF=30, uaB=-150, faB=20,
                    brow=1.2, eye=.8)
        ps = self.sukuna(36)
        Js = solve(SUKUNA, ps)
        head = to_world(ps, Js["headc"])
        cx, cy = reach(CHOSO, P(x=0, y=0, **base), "anF", (head[0] + 30, head[1] - 20))
        t = clamp((f - 22) / 14)
        e = EASE["in"](t)
        x, y = lerp(cx + 520, cx, e), lerp(cy - 640, cy, e)
        if f >= 36:
            r = EASE["out"](clamp((f - 36) / 36))
            x, y = lerp(cx, cx + 60, r), lerp(cy, cy - 40, r)
        return P(x=x, y=y, **base)

    def draw(self, cv, f):
        sh = fx.shake(f, 8, 30, 16, 5)
        sh2 = fx.shake(f, 36, 26, 14, 6)
        z = keys(f, [(0, 1.0), (8, 1.1, "snap"), (36, 1.12), (38, 1.22, "snap"), (72, 1.16)])
        cy = keys(f, [(0, 700), (30, 690), (38, 620, "snap"), (72, 640)])
        cv.save()
        camera(cv, 1320, cy, z, 2, (sh[0] + sh2[0], sh[1] + sh2[1]))
        draw_plate(cv, "wall_close", "stone")
        if f >= 8:
            fx.cracks(cv, (1660, 720), 330, 7, 11, 7, clamp((f - 8) / 4))
        ps = posed(self.sukuna, f, 1 if f < 14 else 2)
        Js = draw_character(cv, SUKUNA, ps, light=(-1, -.8))
        if f < 8:
            draw_multiples(cv, YUJI, [self.yuji(f - k) for k in (3, 2, 1)], (-1, -.8), .25)
        py = posed(self.yuji, f, 1 if f < 14 else 2)
        Jy = draw_character(cv, YUJI, py, light=(-1, -.8))
        a, b = Jy["handB"], Jy["handF"]
        chest = Js["chest"]
        d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d) or 1; u = (d[0] / L, d[1] / L)
        pin = (chest[0] - 10, chest[1] + 70)
        corner = (pin[0] + 150, pin[1] - 40)
        top = (corner[0] + 70, corner[1] - 460)
        rope(cv, [add(b, u, -300), b, pin, corner, top], 30, f)
        if 8 <= f < 60:
            fx.dust_burst(cv, f, 8, (1660, 780), 1.4, 8, dirx=0)
            self.deb.draw(cv, (f - 8) / 24, floor=1350)
        if f >= 18:
            if 24 <= f <= 35:
                draw_multiples(cv, CHOSO, [self.choso(f - k) for k in (3, 2, 1)], (-1, -.8), .25)
            draw_character(cv, CHOSO, posed(self.choso, f, 1), light=(-1, -.8))
        if 36 <= f < 70:
            fx.shockwave(cv, f, 36, (1500, 470), 520, 9, "#FFFFFF", 22, .8)
            self.deb2.draw(cv, (f - 36) / 24)
        cv.restore()
        if 36 <= f <= 41:
            fx.speed_lines(cv, f, (1180, 380), 260, 1500, 120, INK, (3, 9), 77, 1, on=1)
        if 9 <= f <= 40:
            fx.sfx(cv, "CRMBL", 1500, 900, 110, (f - 9) / 24, angle=-10)
        if 36 <= f <= 66:
            fx.sfx(cv, "ゴォ", 520, 300, 210, (f - 36) / 24, angle=-14, fill="#8C8894", fpath=FONT_JP, skew=0, jitter=4, f=f)
        fx.vignette(cv, .5)

    def post(self, arr, f):
        if f in (8, 9):
            return fx.impact_frame(arr, 0 if f == 8 else 1)
        if f in (36, 37):
            return fx.impact_frame(arr, 0, red=f == 37)
        if f in (10, 38):
            return fx.chroma_shift(arr, 10)
        return arr


# =============================================================== S08
class S08_MakiFist(Shot):
    dur = 26
    cues = [(0, "knuckle", 1)]

    def draw(self, cv, f):
        bg_gradient(cv, "#2A3230", "#0B0D0C")
        fx.speed_lines(cv, f, (1150, 470), 300, 1500, 100, C("#3F4A46"), (3, 8), 81, 1, on=2)
        portrait(cv, MAKI, 1180, 470, 200, 186, light=(1.0, -.6), lw=5, face=-1, grin=keys(f, [(0, .2), (8, 1.0, "out")]),
                 mouth=.25, brow=.9, eye=.85, look=(.8, 0))
        # foreground fist rising into frame (hand model scaled up — on-model with the rig)
        y = keys(f, [(0, 1300), (8, 900, "back"), (26, 880)])
        from .rig import draw_hand
        cv.save()
        cv.translate(520, y)
        cv.scale(6.5, 6.5)
        lim = poly([(-14, 60), (14, 60), (12, 0), (-12, 0)])
        cv.drawPath(lim, paint(MAKI["col"]["skin"]))
        cv.drawPath(poly([(-14, 40), (14, 40), (13, 18), (-13, 18)]), paint(C("#E9E3D6")))
        cv.drawPath(lim, paint(INK, stroke=.7))
        draw_hand(cv, MAKI, (0, 0), 180, 1, MAKI["col"]["skin"], MAKI["col"]["skin_s"], (-1, -.8), .7, 16)
        cv.restore()


# =============================================================== S09
class S09_Plaza(Shot):
    """Sukuna is blasted out onto the plaza and skids to a crouch (DSSH)."""
    dur = 60
    cues = [(0, "whoosh", 1), (16, "land", 1), (16, "skid", 22)]

    def __init__(self):
        self.deb = fx.Debris(91, 18, (1300, 1030), (900, -500), (300, 250), (6, 16), col="#C9C0B4")

    def sukuna(self, f):
        if f < 16:
            t = f / 16
            x = lerp(350, 1280, t)
            y = lerp(760, 1010, EASE["in"](t)) - 60 * math.sin(math.pi * t)
            return P(x=x, y=y, s=1.5, face=-1, torso=235, head=-20, uaF=-130, faF=30, uaB=-160, faB=20, ua2F=-100, fa2F=30,
                     ua2B=-120, fa2B=30, thF=60, shF=-40, thB=20, shB=-60, eye=.6, brow=1)
        k = keys(f, [
            (16, dict(x=1280, torso=150, head=10, uaF=-40, faF=60, uaB=-90, faB=40, ua2F=20, fa2F=40, ua2B=-60, fa2B=40,
                      thF=90, shF=-120, thB=-50, shB=-90, sqy=.85), "out3"),
            (38, dict(x=1640, torso=140, head=15, uaF=20, faF=40, uaB=-60, faB=60, ua2F=60, fa2F=-20, ua2B=-40, fa2B=50,
                      thF=95, shF=-130, thB=-55, shB=-100, sqy=.95), "io"),
            (60, dict(x=1650, torso=150, head=25, uaF=40, faF=70, uaB=-40, faB=70, ua2F=65, fa2F=-30, ua2B=-35, fa2B=50,
                      thF=95, shF=-130, thB=-55, shB=-100, sqy=1.0)),
        ])
        return P(y=1095, s=1.5, face=-1, eye=keys(f, [(44, .5), (50, 1.1, "snap")]), brow=1.1, grin=.5, look=(1, -.3), **k)

    def draw(self, cv, f):
        cx = keys(f, [(0, 900), (20, 1300, "out"), (60, 1420)])
        z = keys(f, [(0, 1.05), (60, 1.15)])
        sh = fx.shake(f, 16, 14, 10, 9)
        cv.save()
        camera(cv, cx, 820, z, 0, sh)
        draw_plate(cv, "plaza_wide", "dusk")
        p = posed(self.sukuna, f, 1 if f < 18 else 2)
        if f >= 16:
            for k in range(0, min(f - 16, 22), 3):
                fx.dust_burst(cv, f, 16 + k, (lerp(1300, 1640, EASE["out3"](k / 22)), 1110), .5, 200 + k, dirx=-1, n=6)
            self.deb.draw(cv, (f - 16) / 24, floor=1120)
        if f < 16:
            draw_multiples(cv, SUKUNA, [self.sukuna(f - k) for k in (4, 3, 2, 1) if f - k >= 0], (-1, -.8), .22)
        draw_character(cv, SUKUNA, p, light=(-1, -.8))
        cv.restore()
        if f < 16:
            fx.parallel_lines(cv, f, 14, 60, C("#FFFFFF"), (2, 6), 93, .55)
        if 16 <= f <= 50:
            fx.sfx(cv, "DSSH", 1180, 300, 120, (f - 16) / 24, angle=-6)
        fx.vignette(cv, .45)


# =============================================================== S10
class S10_Rubble(Shot):
    """Maki's punch drives Sukuna into the low wall.  Triple impact frame,
    debris storm, dust; then the red eyes in the dust.  Title card."""
    dur = 108
    cues = [(4, "whoosh", 1), (14, "impact_big", 1), (15, "crumble", 40), (74, "bf_crackle", 10), (84, "drone_end", 24)]

    def __init__(self):
        self.deb = fx.Debris(101, 40, (960, 780), (-400, -900), (900, 500), (14, 46), col="#B8B0A6", shade="#6A6270")
        self.deb2 = fx.Debris(102, 30, (1000, 700), (-200, -700), (900, 500), (6, 16), col="#D5CEC4")
        self.smoke = fx.Smoke(103, 14, (500, 500, 1300, 1000), (60, 140), (.6, -.6), "#B5ABA2", "#7B7380", "#D7CEC3")

    def sukuna(self, f):
        if f < 14:
            k = dict(x=1380, y=1180, torso=172, head=0, uaF=30, faF=90, uaB=-20, faB=80, ua2F=40, fa2F=60, ua2B=-30, fa2B=50,
                     thF=20, shF=-30, thB=-20, shB=-20, eye=1.0)
        else:
            k = keys(f, [
                (14, dict(x=1380, y=1150, torso=222, head=-30, uaF=120, faF=20, uaB=-120, faB=20, ua2F=100, fa2F=20, ua2B=-100, fa2B=20,
                          thF=60, shF=-10, thB=30, shB=-30, eye=.2), "out3"),
                (22, dict(x=1000, y=1080, torso=208, head=-22, uaF=125, faF=40, uaB=-125, faB=30, ua2F=95, fa2F=50, ua2B=-95, fa2B=40,
                          thF=50, shF=-40, thB=20, shB=-50, eye=.1), "out"),
                (60, dict(x=990, y=1090, torso=204, head=-16, uaF=118, faF=50, uaB=-118, faB=40, ua2F=88, fa2F=55, ua2B=-88, fa2B=45,
                          thF=48, shF=-45, thB=18, shB=-55, eye=.1)),
            ])
        return P(s=1.6, face=1, brow=1, **k)

    def maki(self, f):
        k = keys(f, [
            (0, dict(x=2600, y=1200, torso=140, uaF=-40, faF=60, uaB=40, faB=90, thF=70, shF=-70, thB=-40, shB=-60, head=20), "in"),
            (8, dict(x=1900, y=1190, torso=140, uaF=-70, faF=100, uaB=70, faB=60, thF=70, shF=-80, thB=-40, shB=-30, head=20), "lin"),
            (14, dict(x=1700, y=1180, torso=132, uaF=95, faF=0, uaB=-60, faB=60, thF=62, shF=-55, thB=-42, shB=-8, head=15), "out"),
            (40, dict(x=1680, y=1185, torso=138, uaF=88, faF=10, uaB=-50, faB=70, thF=60, shF=-55, thB=-40, shB=-10, head=10), "io"),
            (80, dict(x=1700, y=1190, torso=165, uaF=20, faF=70, uaB=-30, faB=60, thF=30, shF=-20, thB=-30, shB=-20, head=-5)),
        ])
        return P(s=1.7, face=-1, brow=1.2, eye=.85, mouth=.2, grin=.8, look=(1, 0), **k)

    def draw(self, cv, f):
        sh = fx.shake(f, 14, 44, 22, 13)
        z = keys(f, [(0, .92), (14, .98, "snap"), (70, 1.12, "io"), (90, 1.16)])
        cx = keys(f, [(0, 1450), (14, 1350, "out"), (70, 1150, "io")])
        cv.save()
        camera(cv, cx, 800, z, -2, sh)
        draw_plate(cv, "rubble_low", "dusk")
        if f >= 14:
            fx.cracks(cv, (960, 760), 380, 17, 12, 8, clamp((f - 16) / 4))
        ps = posed(self.sukuna, f, 1 if f < 26 else 3)
        Js = draw_character(cv, SUKUNA, ps, light=(1, -.8))
        if f >= 14:
            self.deb.draw(cv, (f - 14) / 24, floor=1300)
            self.deb2.draw(cv, (f - 14) / 24)
            fx.dust_burst(cv, f, 16, (980, 980), 1.3, 14)
            self.smoke.draw(cv, max(0, f - 18), ink=False, alpha=.5 * clamp((f - 18) / 10) * clamp((100 - f) / 30), grow=.12)
        if f < 14 and f >= 2:
            draw_multiples(cv, MAKI, [self.maki(f - k) for k in (3, 2, 1)], (-1, -.8), .25)
        pm = posed(self.maki, f, 1 if f < 18 else 2)
        draw_character(cv, MAKI, pm, light=(-1, -.8))
        if 14 <= f < 26:
            fx.shockwave(cv, f, 14, (1250, 760), 900, 12, "#FFFFFF", 30, .7)
        # red eyes glinting through the dust
        if 70 <= f < 92:
            a = clamp((f - 70) / 4) * clamp((92 - f) / 6)
            hc = Js["headc"]
            for dx in (-14, 12):
                cv.drawCircle(hc[0] + dx, hc[1] - 4, 9, paint(with_alpha(C("#FF2A3A"), a), blur=8))
                cv.drawCircle(hc[0] + dx, hc[1] - 4, 4, paint(with_alpha(C("#FFD0D0"), a)))
        cv.restore()
        if f < 14:
            fx.parallel_lines(cv, f, 180, 70, C("#FFFFFF"), (2, 6), 101, .6, rect=(0, 300, W, 1000))
        if 14 <= f <= 19:
            fx.speed_lines(cv, f, (900, 520), 200, 1600, 140, INK, (3, 10), 103, 1, on=1)
        if 15 <= f <= 60:
            fx.sfx(cv, "ゴゴゴ", 1300, 250, 170, (f - 15) / 24, angle=-10, fill="#8C8894", fpath=FONT_JP, skew=0, jitter=6, f=f)
            fx.sfx(cv, "KRAKK", 560, 380, 130, (f - 15) / 24, angle=-16)
        fx.vignette(cv, .5)
        # fade + title card
        if f >= 88:
            a = clamp((f - 88) / 8)
            cv.drawRect(skia.Rect.MakeWH(W, H), paint(with_alpha(C("#050306"), a)))
            if f >= 94:
                b = clamp((f - 94) / 6)
                draw_text(cv, "JUJUTSU KAISEN", W / 2, H / 2 - 10, 92, with_alpha(C("#F2EEE6"), b), fpath=FONT_SFX)
                draw_text(cv, "Chapitre 256 — fan animation", W / 2, H / 2 + 70, 40, with_alpha(C("#C8202E"), b))

    def post(self, arr, f):
        if f == 14:
            return fx.impact_frame(arr, 0)
        if f == 15:
            return fx.impact_frame(arr, 1, red=True)
        if f == 16:
            return fx.impact_frame(arr, 0)
        if f in (17, 18):
            return fx.chroma_shift(arr, 14 - (f - 17) * 6)
        return arr


SHOTS = [S01_King(), S02_Miguel(), S03_Maki(), S04_Yuji(), S05_Choso(), S06_Stairs(), S07_Pin(), S08_MakiFist(),
         S09_Plaza(), S10_Rubble()]


def timeline():
    t, out = 0, []
    for s in SHOTS:
        out.append((t, s))
        t += s.dur
    return out, t
