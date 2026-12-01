"""C-02 « La rafale » : par-dessus l'epaule d'Enzo, Verde Lama enchaine les coups, Vito garde, recule ; coup final, impact."""
import copy
EX = dict(brow=-0.9, eye_open=1.0, mouth_open=0.2, mouth_curve=-0.1, gaze=[3, 0])
E = dict(root={"pos": [-3.6, 0, 0.3], "rot": [0, 90, 0]}, spine=[0, -10, 6], chest=[2, 24, -8], neck=[0, -4, 0], head=[-4, -10, 8],
         shoulder_L=[-62, 0, 36], elbow_L=[-6, 0, 0], shoulder_R=[10, 0, -14], elbow_R=[-30, 0, 0],
         hip_L=[-24, 8, 10], knee_L=[28, 0, 0], hip_R=[8, 0, -6], knee_R=[6, 0, 0], expr=EX)
E_SHOUT = dict(E, chest=[6, 30, -10], head=[-12, -12, 10], shoulder_L=[-80, 0, 30], expr=dict(EX, mouth_open=1.0, mouth_wide=1.2, brow=-1))

# --- Stand : rafale (bras qui alternent, en 1)
SB = dict(root={"pos": [-1.05, 0.35, 0.1], "rot": [0, 90, 0]}, spine=[12, 0, 0], chest=[8, 0, 0], head=[-4, 0, 0],
          hip_L=[-30, 0, 4], knee_L=[40, 0, 0], hip_R=[10, 0, -4], knee_R=[30, 0, 0], ankle_L=[20, 0, 0], ankle_R=[30, 0, 0],
          expr=dict(brow=-1, eye_open=1.0, mouth_open=0.6))
def rush(side, twist):
    p = copy.deepcopy(SB)
    ext, ret = ("L", "R") if side == "L" else ("R", "L")
    sgn = 1 if ext == "L" else -1
    p[f"shoulder_{ext}"] = [-92, 0, -6 * sgn]; p[f"elbow_{ext}"] = [-4, 0, 0]
    p[f"shoulder_{ret}"] = [-30, 0, 14 * -sgn]; p[f"elbow_{ret}"] = [-125, 0, 0]
    p["chest"] = [8, twist, 0]; p["spine"] = [12, twist * 0.4, 0]
    return p
S_IN = dict(SB, root={"pos": [-2.2, 0.2, 0.2], "rot": [0, 90, 0]}, shoulder_L=[-30, 0, 20], elbow_L=[-120, 0, 0], shoulder_R=[-30, 0, -20],
            elbow_R=[-120, 0, 0], chest=[-6, 0, 0], spine=[-4, 0, 0], expr=dict(brow=-1, eye_open=0.8))
S_WIND = dict(rush("L", -28), shoulder_R=[34, 0, -22], elbow_R=[-112, 0, 0], shoulder_L=[-70, 0, 20], elbow_L=[-90, 0, 0],
              chest=[2, -38, 0], spine=[4, -16, 0], root={"pos": [-1.35, 0.3, 0.1], "rot": [0, 90, 0]})
S_SMEAR = dict(rush("R", 30), stretch={"elbow_R": 1.35, "wrist_R": 1.4, "fist_R": 1.2}, root={"pos": [-0.95, 0.35, 0.1], "rot": [0, 90, 0]})
S_HIT = dict(rush("R", 34), root={"pos": [-0.85, 0.38, 0.1], "rot": [0, 90, 0]}, expr=dict(brow=-1, eye_open=1.1, mouth_open=1.0))
S_FOLL = dict(rush("R", 40), root={"pos": [-0.7, 0.36, 0.1], "rot": [0, 90, 0]})

# --- Vito : garde bras croises, recul par a-coups, garde brisee
VX = dict(brow=-1, eye_open=0.75, mouth_open=0.35, mouth_curve=-0.4, gaze=[0, 0])
V = dict(root={"pos": [2.35, -0.12, 0], "rot": [0, -90, 0]}, spine=[14, 0, 0], chest=[8, 0, 0], neck=[6, 0, 0], head=[10, 0, 0],
         shoulder_L=[-80, -95, 10], elbow_L=[-100, 0, 0], shoulder_R=[-82, 95, -10], elbow_R=[-98, 0, 0],
         hip_L=[-30, 0, 6], knee_L=[40, 0, 0], hip_R=[14, 0, -6], knee_R=[30, 0, 0], ankle_L=[-6, 0, 0], ankle_R=[10, 0, 0], expr=VX)
def vpush(dx, k):
    p = copy.deepcopy(V); p["root"] = {"pos": [2.35 + dx, -0.12 - 0.04 * k, 0], "rot": [0, -90, 0]}
    p["spine"] = [14 - 6 * k, 0, 0]; p["head"] = [10 - 10 * k, 0, 0]; p["expr"] = dict(VX, eye_open=0.6 - 0.2 * k, mouth_open=0.3 + 0.3 * k)
    return p
V_BREAK = dict(V, root={"pos": [3.05, 0.0, 0], "rot": [0, -90, -8]}, spine=[-18, 0, 0], chest=[-14, 0, 0], neck=[-14, 0, 0], head=[-34, 10, 0],
               shoulder_L=[-150, 0, 50], elbow_L=[-30, 0, 0], shoulder_R=[-140, 0, -55], elbow_R=[-40, 0, 0],
               hip_L=[-40, 0, 6], knee_L=[50, 0, 0], hip_R=[10, 0, -6], knee_R=[20, 0, 0],
               expr=dict(brow=0.6, eye_open=1.2, mouth_open=1.0, mouth_wide=1.2, gaze=[0, 4]))
V_FLY = dict(V_BREAK, root={"pos": [5.6, 0.5, 0], "rot": [0, -90, -24]}, spine=[-24, 0, 0], head=[-40, 14, 0],
             hip_L=[-60, 0, 6], knee_L=[70, 0, 0], hip_R=[-20, 0, -6], knee_R=[50, 0, 0], shoulder_L=[-170, 0, 60], shoulder_R=[-165, 0, -62])

skeys = [(0, S_IN, "out"), (8, rush("L", -16), "lin")]
f, side, tw = 14, "R", 18
while f <= 34:
    skeys.append((f, rush(side, tw), "lin")); side = "L" if side == "R" else "R"; tw = -tw; f += 2
skeys += [(38, S_WIND, "in3"), (43, S_SMEAR, "lin"), (44, S_HIT, "out"), (52, S_FOLL, "io"), (59, S_FOLL, "io")]

vkeys = [(0, V, "io"), (14, V, "io")]
for i, f in enumerate(range(16, 36, 4)):
    vkeys.append((f, vpush(0.06 * (i + 1), 0.6 if i % 2 == 0 else 0.25), "out"))
vkeys += [(38, vpush(0.32, 0.2), "io"), (43, vpush(0.32, 0.0), "io"), (44, vpush(0.36, 1.0), "snap"), (47, V_BREAK, "in"), (59, V_FLY, "in")]

CUT = {
    "cut": "C-02", "frames": 60, "size": [1280, 720], "ss": 2, "hair_lag": 1.1, "cel_prefix": "B",
    "sky": ["#1E1430", "#8E3B62", "#F09A5A"],
    "wind": [0.12, 0.02, -0.05],
    "ones": [(14, 52)],
    "actors": {
        "E": [(0, E, "io"), (36, E, "io"), (42, E_SHOUT, "io"), (59, E_SHOUT, "io")],
        "S": skeys,
        "V": vkeys,
    },
    "camera": [(0, dict(yaw=40, pitch=6, scale=58, cx=600, cy=330), "io"), (13, dict(yaw=34, pitch=4, scale=66, cx=560, cy=330), "hold"),
               # coupe franche : face au Stand, les poings arrivent vers la camera
               (14, dict(yaw=-72, pitch=-4, scale=86, cx=760, cy=470), "lin"), (35, dict(yaw=-64, pitch=-7, scale=98, cx=780, cy=500), "hold"),
               # retour de profil pour le coup final
               (36, dict(yaw=20, pitch=2, scale=74, cx=470, cy=320), "in"), (44, dict(yaw=14, pitch=0, scale=82, cx=430, cy=320), "out"),
               (59, dict(yaw=10, pitch=-2, scale=66, cx=420, cy=330), "io")],
    "fx": [
        {"type": "aura", "actor": "S", "from": 0, "to": 59, "color": "#5CFFB5", "strength": 0.8},
        {"type": "afterimage", "actor": "S", "from": 15, "to": 35, "count": 2},
        {"type": "speed", "frames": list(range(15, 36)) + [43], "actor": "S", "joint": "fist_R", "trail": 3},
        {"type": "speed", "frames": list(range(15, 36)), "actor": "S", "joint": "fist_L", "trail": 3},
        {"type": "focus", "from": 14, "to": 35, "center": [640, 330], "color": (1, 1, 1)},
        {"type": "sfx", "text": "ドドドド", "from": 16, "to": 35, "pos": [250, 640], "size": 80, "color": (255, 236, 120, 255), "angle": 6},
        {"type": "impact", "frames": [44, 45], "at": ["S", "fist_R"], "accent": "#2FD69A"},
        {"type": "shake", "frame": 44, "n": 14, "amp": 22},
        {"type": "sfx", "text": "ドン", "from": 46, "to": 56, "pos": [960, 180], "size": 170, "color": (255, 255, 255, 255), "outline": (176, 34, 47, 255), "angle": -10},
    ],
}
