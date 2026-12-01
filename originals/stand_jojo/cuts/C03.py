"""C-03 « La chute » : camera au ras du sol qui suit Vito ; il retombe, rebondit, glisse et s'immobilise."""
VX = dict(brow=0.6, eye_open=1.2, mouth_open=1.0, mouth_wide=1.2, gaze=[0, 4])
FLY = dict(root={"pos": [5.6, 0.5, 0], "rot": [0, -90, -24]}, spine=[-24, 0, 0], chest=[-14, 0, 0], neck=[-14, 0, 0], head=[-40, 14, 0],
           shoulder_L=[-170, 0, 60], elbow_L=[-30, 0, 0], shoulder_R=[-165, 0, -62], elbow_R=[-40, 0, 0],
           hip_L=[-60, 0, 6], knee_L=[70, 0, 0], hip_R=[-20, 0, -6], knee_R=[50, 0, 0], expr=VX)
AIR = dict(FLY, root={"pos": [8.4, 0.2, 0], "rot": [0, -90, -55]}, spine=[-10, 0, 0], head=[-20, 10, 0], hip_L=[-40, 0, 10], knee_L=[60, 0, 0],
           hip_R=[-10, 0, -8], knee_R=[30, 0, 0], shoulder_L=[-150, 0, 70], shoulder_R=[-150, 0, -72])
HIT = dict(AIR, root={"pos": [10.6, -4.05, 0], "rot": [0, -90, -86]}, spine=[6, 0, 0], chest=[4, 0, 0], head=[16, 0, 0], neck=[6, 0, 0],
           hip_L=[-30, 0, 10], knee_L=[40, 0, 0], hip_R=[-6, 0, -8], knee_R=[18, 0, 0], shoulder_L=[-120, 0, 80], shoulder_R=[-110, 0, -84],
           elbow_L=[-10, 0, 0], elbow_R=[-14, 0, 0], expr=dict(brow=0.2, eye_open=0.2, mouth_open=0.8, mouth_wide=1.1))
BOUNCE = dict(HIT, root={"pos": [11.5, -3.55, 0], "rot": [0, -90, -78]}, head=[-10, 0, 0], hip_L=[-50, 0, 10], knee_L=[60, 0, 0],
              shoulder_L=[-140, 0, 70], shoulder_R=[-135, 0, -74])
SLIDE = dict(HIT, root={"pos": [12.4, -4.12, 0], "rot": [0, -90, -88]}, head=[10, 6, 0], expr=dict(brow=0.3, eye_open=0.3, mouth_open=0.5))
STOP = dict(SLIDE, root={"pos": [12.9, -4.14, 0], "rot": [0, -90, -89]}, shoulder_L=[-60, 0, 70], elbow_L=[-30, 0, 0], shoulder_R=[-70, 0, -60],
            hip_L=[-20, 0, 10], knee_L=[30, 0, 0], head=[18, 8, 0], expr=dict(brow=0.4, eye_open=0.15, mouth_open=0.2))
GROAN = dict(STOP, head=[-14, 10, 0], neck=[-10, 0, 0], shoulder_R=[-40, 0, -50], elbow_R=[-60, 0, 0],
             expr=dict(brow=-0.8, eye_open=0.55, mouth_open=0.35, mouth_curve=-0.5, gaze=[-4, 2]))
CUT = {
    "cut": "C-03", "frames": 48, "size": [1280, 720], "ss": 2, "hair_lag": 0.32, "cel_prefix": "C",
    "sky": ["#1E1430", "#8E3B62", "#F09A5A"], "wind": [0.0, 0.0, 0.0],
    "ones": [(0, 24)],
    "actors": {"V": [(0, FLY, "lin"), (10, AIR, "in"), (18, HIT, "out"), (22, BOUNCE, "in"), (26, SLIDE, "out3"), (34, STOP, "io"),
                     (40, STOP, "io"), (46, GROAN, "io")]},
    "camera": [(0, dict(yaw=22, pitch=-3, scale=76, cx=640, cy=360), "io"), (18, dict(yaw=26, pitch=-2, scale=80, cx=640, cy=360), "io"),
               (47, dict(yaw=30, pitch=3, scale=90, cx=640, cy=360), "io")],
    "track": ["V", "pelvis", 620, 430, 0.9],
    "fx": [
        {"type": "speed", "frames": list(range(1, 17)), "actor": "V", "joint": "head", "trail": 4},
        {"type": "shake", "frame": 18, "n": 10, "amp": 16},
        {"type": "dust", "frame": 18, "at": ["V", "pelvis"], "frames": 20, "count": 26, "seed": 3},
        {"type": "dust", "frame": 26, "at": ["V", "chest"], "frames": 16, "count": 18, "seed": 5},
        {"type": "sfx", "text": "ズザザッ", "from": 26, "to": 38, "pos": [930, 200], "size": 96, "color": (255, 255, 255, 255), "outline": (60, 30, 50, 255), "angle": -6},
    ],
}
