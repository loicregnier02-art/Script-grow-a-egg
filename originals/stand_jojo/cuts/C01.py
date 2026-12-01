"""C-01 « Le reveil du Stand » : contre-plongee, Enzo prend la pose, Verde Lama s'eleve derriere lui."""
N = dict(brow=-0.3, eye_open=0.55, mouth_open=0, mouth_curve=0, gaze=[0, 0])
E0 = dict(root={"pos": [0, 0, 0], "rot": [0, 12, 0]}, spine=[0, -8, 5], chest=[0, 14, -6], neck=[0, 0, 0], head=[14, -8, 6],
          shoulder_L=[8, 0, 14], elbow_L=[-22, 0, 0], shoulder_R=[4, 0, -12], elbow_R=[-28, 0, 0],
          hip_L=[-12, 0, 6], knee_L=[16, 0, 0], hip_R=[4, 0, -4], knee_R=[4, 0, 0], ankle_L=[0, 0, 0], expr=N)
E_ANT = dict(E0, root={"pos": [0, -0.12, 0], "rot": [0, 6, 0]}, spine=[6, 10, -4], chest=[8, -12, 6], head=[18, 10, -4],
             shoulder_R=[-30, 0, -26], elbow_R=[-95, 0, 0], shoulder_L=[-20, 0, 30], elbow_L=[-60, 0, 0],
             hip_L=[-16, 0, 8], knee_L=[24, 0, 0], hip_R=[2, 0, -4], knee_R=[12, 0, 0],
             expr=dict(N, eye_open=0.35, brow=-0.5))
E_POSE = dict(E0, root={"pos": [0, 0.04, 0], "rot": [0, 18, 0]}, spine=[-4, -16, 9], chest=[2, 30, -11], neck=[-4, -6, 4],
              head=[-8, -20, 13], shoulder_R=[-118, 40, -22], elbow_R=[-122, 0, 0], shoulder_L=[-58, 0, 42], elbow_L=[-6, 0, 0],
              hip_L=[-26, 10, 10], knee_L=[32, 0, 0], hip_R=[6, 0, -6], knee_R=[6, 0, 0], ankle_L=[10, 0, 0],
              expr=dict(brow=-0.85, eye_open=1.0, mouth_open=0.05, mouth_curve=0.15, gaze=[-5, 1]))
E_OVER = dict(E_POSE, chest=[3, 33, -12], head=[-10, -23, 15], shoulder_R=[-124, 42, -24], elbow_R=[-128, 0, 0], shoulder_L=[-62, 0, 44])
E_END = dict(E_POSE, root={"pos": [0, 0.02, 0], "rot": [0, 18, 0]}, chest=[2, 29, -10], head=[-7, -19, 12],
             expr=dict(brow=-0.9, eye_open=0.85, mouth_open=0, mouth_curve=0.2, gaze=[-6, 1]))

S_HID = dict(hide=True, root={"pos": [-1.5, -3.4, -2.6], "rot": [0, 22, 0]})
S_LOW = dict(root={"pos": [-1.5, -3.4, -2.6], "rot": [0, 22, 0]}, spine=[10, 0, 0], chest=[10, 0, 0], head=[30, 0, 0],
             shoulder_L=[0, 0, 10], shoulder_R=[0, 0, -10], elbow_L=[-20, 0, 0], elbow_R=[-20, 0, 0],
             hip_L=[-10, 0, 4], hip_R=[-6, 0, -4], knee_L=[30, 0, 0], knee_R=[24, 0, 0], ankle_L=[30, 0, 0], ankle_R=[30, 0, 0],
             expr=dict(brow=-1, eye_open=0.3))
S_UP = dict(S_LOW, root={"pos": [-1.75, 1.7, -2.8], "rot": [0, 22, 0]}, spine=[-2, 0, 0], chest=[4, 0, 0], head=[12, 0, 0],
            shoulder_L=[-55, -95, 10], elbow_L=[-95, 0, 0], shoulder_R=[-58, 95, -10], elbow_R=[-92, 0, 0],
            hip_L=[-14, 0, 6], hip_R=[-4, 0, -6], knee_L=[34, 0, 0], knee_R=[18, 0, 0], expr=dict(brow=-1, eye_open=0.75))
S_BOB = dict(S_UP, root={"pos": [-1.75, 1.5, -2.8], "rot": [0, 22, 0]}, head=[14, 2, 0])

CUT = {
    "cut": "C-01", "frames": 48, "size": [1280, 720], "ss": 2, "hair_lag": 1.0, "cel_prefix": "A", "ones": [(8, 26)],
    "sky": ["#1E1430", "#8E3B62", "#F09A5A"],
    "wind": [0.17, 0.03, -0.12],
    "actors": {
        "E": [(0, E0, "io"), (14, E_ANT, "out3"), (24, E_POSE, "io"), (28, E_OVER, "io"), (36, E_POSE, "io"), (47, E_END, "io")],
        "S": [(0, S_HID, "io"), (9, S_HID, "io"), (10, S_LOW, "out"), (26, S_UP, "io"), (36, S_BOB, "io"), (47, S_UP, "io")],
    },
    "camera": [(0, dict(yaw=24, pitch=-9, scale=60, cx=640, cy=372), "io"), (24, dict(yaw=10, pitch=-11, scale=68, cx=640, cy=392), "io"),
               (47, dict(yaw=2, pitch=-12, scale=74, cx=700, cy=420), "io")],
    "fx": [
        {"type": "aura", "actor": "S", "from": 10, "to": 47, "color": "#5CFFB5", "strength": 0.9},
        {"type": "menacing", "from": 22, "to": 47, "pos": [[1080, 170], [1135, 290], [1100, 410], [1150, 530]], "size": 78},
        {"type": "focus", "from": 24, "to": 27, "center": [600, 300]},
    ],
}
