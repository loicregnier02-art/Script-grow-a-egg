"""Combat de Stands - poses cles posees a la main, chaque image redessinee."""
import math, os, sys, subprocess, wave
import numpy as np
from scene import render_cut, FW, FH

GROUND = 900
H = 62
PEL = GROUND - 4.05 * H


def P(**k):
    return k


# ---------------------------------------------------------------- personnages : poses de base
N_REL = P(x=520, y=PEL, face=1, lean=2, chest=-4, neck=0, turn=0.6, armN=(8, -20), armF=(-4, -30), legN=(-8, 6), legF=(10, 6),
          expr={"brow": -0.5}, fistN=False, fistF=False, sway=0)
N_POSE = P(x=520, y=PEL + 4, face=1, lean=6, chest=-14, neck=-6, tilt=-6, turn=0.7, armN=(-152, -102), armF=(24, -60),
           legN=(-14, 10), legF=(20, 12), expr={"brow": -0.9}, fistN=False, fistF=False, sway=0)
L_REL = P(x=1400, y=PEL, face=-1, lean=0, chest=4, neck=0, turn=0.6, armN=(6, -16), armF=(-6, -24), legN=(-6, 6), legF=(12, 8),
          expr={"brow": -0.4}, fistN=False, fistF=False, sway=0)
L_POSE = P(x=1400, y=PEL + 6, face=-1, lean=-8, chest=14, neck=12, tilt=8, turn=0.75, armN=(-168, -95), armF=(-12, -18),
           legN=(-24, 8), legF=(18, 16), expr={"brow": -0.7}, fistN=False, fistF=False, sway=0)
S_ARMS = dict(armN=(-58, -112), armF=(-70, -102), legN=(-12, 26), legF=(10, 20), expr={"brow": -1, "eye": 0.8})
SN_UP = P(x=380, y=PEL - 70, face=1, lean=4, chest=0, neck=-6, turn=0.7, **S_ARMS)
SL_UP = P(x=1540, y=PEL - 70, face=-1, lean=4, chest=0, neck=-6, turn=0.7, **S_ARMS)


def sway_keys(base, n, amp=3.0, period=12, start=0, extra=None):
    ks = []
    for f in range(start, n + 1, period // 2):
        q = dict(base); q["sway"] = amp * (1 if (f // (period // 2)) % 2 else -1)
        if extra:
            q.update(extra(f))
        ks.append((f, q, "io"))
    return ks


# ---------------------------------------------------------------- PLAN 1 : face a face, les Stands apparaissent
def cut1():
    n = 40
    nk = [(0, dict(N_REL, sway=-2), "in"), (8, dict(N_REL, lean=-2, chest=6, sway=2, armN=(20, -30)), "out"),
          (16, dict(N_POSE, sway=-4), "io"), (22, dict(N_POSE, chest=-16, armN=(-156, -104), sway=4), "io"),
          (30, dict(N_POSE, sway=-3), "io"), (40, dict(N_POSE, sway=3), "io")]
    lk = [(0, dict(L_REL, sway=2), "in"), (10, dict(L_REL, lean=4, chest=-4, sway=-2, armN=(24, -30)), "out"),
          (18, dict(L_POSE, sway=4), "io"), (24, dict(L_POSE, chest=16, neck=14, sway=-4), "io"), (32, dict(L_POSE, sway=3), "io"),
          (40, dict(L_POSE, sway=-3), "io")]
    sn = [(0, dict(SN_UP, hide=True), "hold"), (7, dict(SN_UP, hide=True), "hold"), (8, dict(SN_UP, y=GROUND + 60), "out"),
          (22, dict(SN_UP), "io"), (31, dict(SN_UP, y=PEL - 80), "io"), (40, dict(SN_UP), "io")]
    sl = [(0, dict(SL_UP, hide=True), "hold"), (11, dict(SL_UP, hide=True), "hold"), (12, dict(SL_UP, y=GROUND + 60), "out"),
          (26, dict(SL_UP), "io"), (34, dict(SL_UP, y=PEL - 80), "io"), (40, dict(SL_UP), "io")]
    return dict(name="C1", frames=n, h=H, ones=[(8, 26)],
                camera=[(0, dict(z=1.3, cx=960, cy=600), "io"), (40, dict(z=1.42, cx=960, cy=590), "io")],
                actors={"SN": ("stand_n", sn, 0), "SL": ("stand_l", sl, 0), "N": ("noir", nk, 1), "L": ("lavande", lk, 1)},
                fx=[dict(type="text", s="ゴ", x=x, y=y, size=sz, rot=r, **{"from": 16, "to": 40}) for x, y, sz, r in
                    ((900, 200, 120, -8), (980, 340, 104, 6), (910, 470, 96, -5), (990, 590, 88, 4))])


# ---------------------------------------------------------------- PLAN 2 : la rafale
def rush_pose(base, f, x, face):
    k = f % 2
    jit = ((f * 37) % 11 - 5)
    q = dict(base, x=x, lean=18 + (f % 3) * 2, chest=(8 if k else -8), neck=-8, turn=0.65,
             legN=(-36, 30), legF=(30, 8), expr={"brow": -1, "eye": 1.1, "mouth": 0.7 + 0.3 * k})
    if k:
        q.update(armN=(-90 + jit, -4), armF=(-24, -128), reachN=1.08, reachF=1.0)
    else:
        q.update(armF=(-86 + jit, -6), armN=(-26, -124), reachF=1.08, reachN=1.0)
    return q


def cut2():
    n = 60
    sn = [(0, dict(SN_UP, y=PEL - 70), "in")]
    sl = [(0, dict(SL_UP, y=PEL - 70), "in")]
    sn.append((9, dict(SN_UP, x=840, y=PEL - 40, lean=26, armN=(-40, -110), armF=(-30, -120), legN=(-50, 40), legF=(40, 10)), "out"))
    sl.append((9, dict(SL_UP, x=1080, y=PEL - 40, lean=26, armN=(-40, -110), armF=(-30, -120), legN=(-50, 40), legF=(40, 10)), "out"))
    for f in range(10, 49):
        sn.append((f, rush_pose(SN_UP, f, 862 + (f % 3) * 3, 1) | {"y": PEL - 40}, "lin"))
        sl.append((f, rush_pose(SL_UP, f + 1, 1058 - (f % 3) * 3, -1) | {"y": PEL - 40}, "lin"))
    sn.append((54, dict(SN_UP, x=830, y=PEL - 40, lean=10, armN=(-60, -110), armF=(-70, -100)), "io"))
    sl.append((54, dict(SL_UP, x=1090, y=PEL - 40, lean=10, armN=(-60, -110), armF=(-70, -100)), "io"))
    sn.append((60, sn[-1][1], "io")); sl.append((60, sl[-1][1], "io"))
    shout_n = dict(N_POSE, armN=(-100, -20), armF=(20, -70), expr={"brow": -1, "mouth": 1.0}, lean=12, chest=-6)
    shout_l = dict(L_POSE, armN=(-100, -20), armF=(-14, -40), expr={"brow": -1, "mouth": 1.0}, lean=10, chest=-4)
    nk = [(0, N_POSE, "io"), (10, shout_n, "io")] + [(f, dict(shout_n, sway=3 if f % 4 else -3), "io") for f in range(14, 60, 4)]
    lk = [(0, L_POSE, "io"), (10, shout_l, "io")] + [(f, dict(shout_l, sway=-3 if f % 4 else 3), "io") for f in range(14, 60, 4)]
    fx = [dict(type="spark", at=("SN", "wN"), r=70, seed=1, **{"from": 11, "to": 47}),
          dict(type="spark", at=("SL", "wF"), r=60, seed=2, **{"from": 12, "to": 48}),
          dict(type="text", s="ドドドドド", x=520, y=200, size=110, fill="#FFE070", outline="#2A1238", rot=-4, **{"from": 12, "to": 48}),
          dict(type="lines", c=(960, 470), alpha=0.55, **{"from": 10, "to": 48}),
          dict(type="shake", amp=10, **{"from": 10, "to": 48})]
    return dict(name="C2", frames=n, h=H, ones=[(0, 52)], ghost=(10, 48),
                camera=[(0, dict(z=1.42, cx=960, cy=590), "out"), (10, dict(z=1.65, cx=960, cy=470), "io"),
                        (48, dict(z=1.8, cx=960, cy=460), "io"), (60, dict(z=1.7, cx=960, cy=470), "io")],
                actors={"N": ("noir", nk, 0), "L": ("lavande", lk, 0), "SN": ("stand_n", sn, 1), "SL": ("stand_l", sl, 2)}, fx=fx)


# ---------------------------------------------------------------- PLAN 3 : le coup final
def cut3():
    n = 48
    guard = dict(SN_UP, x=840, y=PEL - 40, lean=4, armN=(-60, -120), armF=(-74, -104), expr={"brow": 0.2, "eye": 0.9, "mouth": 0.4})
    sl_wind = dict(SL_UP, x=1100, y=PEL - 46, lean=-12, chest=-22, armN=(44, -118), armF=(-70, -60), legN=(-30, 30), legF=(30, 12),
                   expr={"brow": -1, "mouth": 0.9})
    sl_smear = dict(sl_wind, x=1050, lean=28, chest=18, armN=(-92, -2), reachN=1.45, armF=(10, -120), legN=(-48, 40), legF=(40, 6))
    sl_hit = dict(sl_smear, x=1040, reachN=1.12, lean=30)
    sl_fol = dict(sl_hit, x=1030, lean=24, chest=10, armN=(-84, -10), reachN=1.05)
    sl_end = dict(SL_UP, x=1180, y=PEL - 70, lean=4, armN=(-58, -112), armF=(-70, -102))
    sn = [(0, guard, "io"), (9, guard, "hold"), (10, dict(guard, x=820, lean=-34, neck=-40, chest=-10, armN=(-150, -30), armF=(-130, -20),
                                                           expr={"brow": 0.8, "eye": 1.3, "mouth": 1.0}), "out"),
          (22, dict(guard, x=600, y=PEL - 10, lean=-48, neck=-30, chest=-14, armN=(-160, -20), armF=(-150, -10),
                    legN=(30, 20), legF=(50, 30), expr={"brow": 0.8, "eye": 1.2, "mouth": 0.9}), "in"),
          (30, dict(guard, hide=True, x=560), "hold"), (48, dict(guard, hide=True), "hold")]
    sl = [(0, dict(SL_UP, x=1090, y=PEL - 40), "in"), (8, sl_wind, "in3"), (9, sl_smear, "lin"), (10, sl_hit, "out"),
          (18, sl_fol, "io"), (34, sl_end, "io"), (48, sl_end, "io")]
    n_hit = dict(N_POSE, lean=-26, neck=-36, chest=-10, armN=(-120, -30), armF=(-60, -30), legN=(10, 20), legF=(40, 30),
                 expr={"brow": 0.8, "eye": 1.3, "mouth": 1.0}, fistN=False, fistF=False)
    n_fall = dict(n_hit, x=440, y=PEL + 40, lean=-40, neck=-20, legN=(40, 60), legF=(60, 70))
    nk = [(0, dict(N_POSE, expr={"brow": -1, "mouth": 0.6}), "io"), (11, dict(N_POSE, expr={"brow": -1, "mouth": 0.6}), "hold"),
          (12, n_hit, "out"), (26, n_fall, "io"), (48, dict(n_fall, neck=-10, expr={"brow": 0.4, "eye": 0.6, "mouth": 0.4}), "io")]
    lk = [(0, L_POSE, "io"), (30, dict(L_POSE, neck=8, tilt=10), "io"), (36, dict(L_POSE, armN=(-172, -100), chest=18, neck=14, tilt=12), "out"),
          (48, dict(L_POSE, armN=(-170, -98), chest=17, neck=13, tilt=11, sway=3), "io")]
    fx = [dict(type="impact", frames=[10, 11], at=("SL", "wN"), accent="#FF5FA0"),
          dict(type="shake", amp=26, **{"from": 10, "to": 26}),
          dict(type="spark", at=("SL", "wN"), r=170, seed=5, **{"from": 12, "to": 15}),
          dict(type="text", s="ドンッ", x=1120, y=230, size=200, fill="#FFFFFF", outline="#B0222F", rot=-10, **{"from": 12, "to": 24}),
          dict(type="lines", c=(900, 430), alpha=0.7, color="#FFFFFF", **{"from": 0, "to": 9})]
    fx += [dict(type="text", s="ゴ", x=x, y=y, size=sz, rot=r, **{"from": 32, "to": 48}) for x, y, sz, r in
           ((1580, 260, 130, 8), (1650, 430, 112, -6), (1600, 590, 100, 6))]
    return dict(name="C3", frames=n, h=H, ones=[(0, 26)],
                camera=[(0, dict(z=2.0, cx=960, cy=460), "in"), (12, dict(z=2.05, cx=940, cy=460), "out"), (30, dict(z=1.15, cx=900, cy=560), "io"),
                        (48, dict(z=1.2, cx=920, cy=560), "io")],
                actors={"N": ("noir", nk, 0), "L": ("lavande", lk, 0), "SN": ("stand_n", sn, 1), "SL": ("stand_l", sl, 2)}, fx=fx)


def audio(path, total, cues):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reveil")); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "jjk256"))
    import run as R
    G, sr = R.GEN, R.SR
    mix = np.zeros(int(sr * total / 24) + sr)
    for f, kind, dur in cues:
        snd = G[kind](dur); p = int(sr * f / 24); e = min(len(mix), p + len(snd)); mix[p:e] += snd[:e - p]
    mix = np.tanh(mix[:int(sr * total / 24)] * 1.2); mix /= (np.abs(mix).max() + 1e-6) / 0.88
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    frames = os.path.join(out, "frames")
    only = sys.argv[1:] or ["C1", "C2", "C3"]
    cuts = {"C1": cut1(), "C2": cut2(), "C3": cut3()}
    idx = 0
    starts = {}
    for name in ("C1", "C2", "C3"):
        starts[name] = idx
        if name in only:
            render_cut(cuts[name], frames, idx)
        idx += cuts[name]["frames"]
    if only == ["C1", "C2", "C3"]:
        s1, s2, s3 = starts["C1"], starts["C2"], starts["C3"]
        cues = [(0, "drone", 40), (8, "sting", 1), (14, "dododo", 26), (s2, "whoosh", 8), (s2 + 10, "drone", 50)]
        cues += [(s2 + f, "knuckle", 3) for f in range(11, 49, 2)] + [(s2 + f, "whoosh", 3) for f in range(12, 49, 6)]
        cues += [(s3 + 4, "whoosh", 8), (s3 + 10, "impact_big", 14), (s3 + 10, "boom_low", 24), (s3 + 12, "crumble", 16),
                 (s3 + 30, "dododo", 18)]
        wav = os.path.join(out, "son.wav"); audio(wav, idx, cues)
        mp4 = os.path.join(out, "combat_stands_2d.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", os.path.join(frames, "%05d.png"), "-i", wav,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], check=True)
        print(mp4, idx)
