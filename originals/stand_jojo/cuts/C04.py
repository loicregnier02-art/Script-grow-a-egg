"""C-04 « Final » : plan rapproche, Enzo tourne la tete vers la camera, les cheveux suivent avec retard ; le Stand se retire."""
EX = dict(brow=-0.9, eye_open=0.9, mouth_open=0, mouth_curve=0.1, gaze=[5, 0])
E0 = dict(root={"pos": [0, 0, 0], "rot": [0, 70, 0]}, spine=[0, -6, 4], chest=[2, 10, -4], neck=[0, 20, 0], head=[-4, 30, 6],
          shoulder_L=[-10, 0, 14], elbow_L=[-20, 0, 0], shoulder_R=[4, 0, -12], elbow_R=[-30, 0, 0],
          hip_L=[-12, 0, 6], knee_L=[14, 0, 0], hip_R=[4, 0, -4], knee_R=[4, 0, 0], expr=EX)
E_TURN = dict(E0, root={"pos": [0, 0, 0], "rot": [0, 30, 0]}, chest=[0, -6, -4], neck=[-4, -14, 0], head=[-8, -26, 10],
              shoulder_R=[-20, 0, -14], elbow_R=[-40, 0, 0], shoulder_L=[-24, 0, 18], elbow_L=[-30, 0, 0], expr=dict(brow=-1, eye_open=1.0, mouth_open=0.05, mouth_curve=0.25, gaze=[-2, 0]))
E_END = dict(E_TURN, head=[-10, -28, 12], expr=dict(brow=-1, eye_open=0.85, mouth_open=0, mouth_curve=0.3, gaze=[-1, 0]))
S_UP = dict(root={"pos": [-2.6, 1.3, -4.0], "rot": [0, 40, 0]}, spine=[-2, 0, 0], chest=[4, 0, 0], head=[12, 0, 0],
            shoulder_L=[-55, -95, 10], elbow_L=[-95, 0, 0], shoulder_R=[-58, 95, -10], elbow_R=[-92, 0, 0],
            hip_L=[-14, 0, 6], hip_R=[-4, 0, -6], knee_L=[34, 0, 0], knee_R=[18, 0, 0], expr=dict(brow=-1, eye_open=0.75))
S_DOWN = dict(S_UP, root={"pos": [-2.4, -6.5, -3.8], "rot": [0, 40, 0]})
S_GONE = dict(S_DOWN, hide=True)
CUT = {
    "cut": "C-04", "frames": 40, "size": [1280, 720], "ss": 2, "hair_lag": 1.6, "cel_prefix": "D",
    "sky": ["#140C22", "#6E2F58", "#E0884E"], "wind": [0.1, 0.02, -0.08],
    "ones": [(10, 20)],
    "actors": {"E": [(0, E0, "io"), (8, E0, "in"), (16, E_TURN, "out3"), (22, E_TURN, "io"), (39, E_END, "io")],
               "S": [(0, S_UP, "io"), (14, S_UP, "in3"), (24, S_DOWN, "io"), (25, S_GONE, "io"), (39, S_GONE, "io")]},
    "camera": [(0, dict(yaw=0, pitch=-6, scale=118, cx=700, cy=600), "io"), (39, dict(yaw=-6, pitch=-8, scale=132, cx=700, cy=660), "io")],
    "fx": [
        {"type": "aura", "actor": "S", "from": 0, "to": 24, "color": "#5CFFB5", "strength": 0.8},
        {"type": "menacing", "from": 18, "to": 39, "pos": [[1090, 140], [1150, 250], [1110, 360], [1160, 470]], "size": 74},
    ],
}
