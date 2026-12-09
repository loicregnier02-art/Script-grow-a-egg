#!/usr/bin/env python3
"""Author Roblox animations as compact JSON -> KeyframeSequence .rbxmx (+ R6 pose preview sheet).

usage: python3 rbx_anim.py spec.json OUT_DIR [--preview]

Spec (angles in degrees, in the PARENT part's space, CFrame.Angles order X,Y,Z):
{
  "name": "HeavyPunch", "rig": "R6" | "R15" | {"Child": "Parent", ...}(custom),
  "loop": false, "priority": "Action",            # Core Idle Movement Action Action2 Action3 Action4
  "keyframes": [
    {"t": 0.00, "ease": "Cubic/Out", "pose": {"Torso": {"rot": [0, 25, 0]}, "Right Arm": [40, 0, 20]}},
    {"t": 0.12, "pose": {"Right Arm": {"rot": [95, 0, 0], "pos": [0, 0, -0.3]}}}
  ],
  "markers": [{"t": 0.12, "name": "Hit"}]       # -> AnimationTrack:GetMarkerReachedSignal("Hit")
}
A joint value is [rx,ry,rz] or {"rot": [...], "pos": [x,y,z] studs}. Poses are sticky: a joint keeps
its last value until changed, so write only what moves. Joints never mentioned are not animated
(lets a punch play over the walk cycle). "ease" = Style/Direction for the segment TO the next key;
styles Linear Constant Elastic Cubic Bounce CubicV2, directions In Out InOut.

R6 cheat-sheet (parent space, +X right, +Y up, -Z forward):
  arm/leg rx+  : swing forward/up (rx 90 = arm pointing forward, 180 = straight up)
  Right Arm rz+ / Left Arm rz- : raise sideways (outward)
  Torso (RootJoint) rx- : lean forward ; ry+ : turn left ; rz+ : tilt left ; pos = body offset
  Head rx- : nod down ; ry+ : look left
"""
import sys, os, json, math
import numpy as np

def M(rows): return np.array(rows, float)
I3 = np.eye(3)
R6_ROT = {  # C0 rotation (rows) of each Motor6D, keyed by Part1 name
    'Torso': M([[-1, 0, 0], [0, 0, 1], [0, 1, 0]]), 'Head': M([[-1, 0, 0], [0, 0, 1], [0, 1, 0]]),
    'Right Arm': M([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]), 'Right Leg': M([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]),
    'Left Arm': M([[0, 0, -1], [0, 1, 0], [1, 0, 0]]), 'Left Leg': M([[0, 0, -1], [0, 1, 0], [1, 0, 0]])}
R6_PARENT = {'Torso': 'HumanoidRootPart', 'Head': 'Torso', 'Right Arm': 'Torso', 'Left Arm': 'Torso',
             'Right Leg': 'Torso', 'Left Leg': 'Torso'}
R15_PARENT = {'LowerTorso': 'HumanoidRootPart', 'UpperTorso': 'LowerTorso', 'Head': 'UpperTorso'}
for s in ('Left', 'Right'):
    R15_PARENT.update({f'{s}UpperArm': 'UpperTorso', f'{s}LowerArm': f'{s}UpperArm', f'{s}Hand': f'{s}LowerArm',
                       f'{s}UpperLeg': 'LowerTorso', f'{s}LowerLeg': f'{s}UpperLeg', f'{s}Foot': f'{s}LowerLeg'})
PRIORITY = dict(Idle=0, Movement=1, Action=2, Action2=3, Action3=4, Action4=5, Core=1000)
STYLE = dict(Linear=0, Constant=1, Elastic=2, Cubic=3, Bounce=4, CubicV2=5)
DIRECTION = dict(In=0, Out=1, InOut=2)

def euler(rx, ry, rz):
    x, y, z = map(math.radians, (rx, ry, rz))
    Rx = M([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = M([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = M([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz

def joint_transform(rig_rot, name, val):
    """Parent-space rotation/offset -> Motor6D.Transform (C0 frame): T = C0^T Rp C0, p = C0^T p."""
    rot, pos = (val, [0, 0, 0]) if isinstance(val, list) else (val.get('rot', [0, 0, 0]), val.get('pos', [0, 0, 0]))
    C = rig_rot.get(name, I3)
    return C.T @ euler(*rot) @ C, C.T @ np.array(pos, float)

def cf_xml(R, p):
    v = list(p) + list(R.flatten())
    tags = ['X', 'Y', 'Z', 'R00', 'R01', 'R02', 'R10', 'R11', 'R12', 'R20', 'R21', 'R22']
    return '<CoordinateFrame name="CFrame">' + ''.join(f'<{t}>{x:.6g}</{t}>' for t, x in zip(tags, v)) + '</CoordinateFrame>'

def build(spec):
    rig = spec.get('rig', 'R6')
    parent = R6_PARENT if rig == 'R6' else R15_PARENT if rig == 'R15' else rig
    rig_rot = R6_ROT if rig == 'R6' else {}
    kfs = sorted(spec['keyframes'], key=lambda k: k['t'])
    used = {j for k in kfs for j in k['pose']}
    bad = used - set(parent)
    if bad:
        sys.exit(f'unknown joints {bad}; valid: {sorted(parent)}')
    need = set()
    for j in used:  # containers up to the root
        while j in parent:
            need.add(j); j = parent[j]
    children = {}
    for c in need:
        children.setdefault(parent[c], []).append(c)
    root = next(p for p in set(parent.values()) if p not in parent)
    ref = [0]
    def rid():
        ref[0] += 1; return f'RBX{ref[0]}'
    xml = ['<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">',
           f'<Item class="KeyframeSequence" referent="{rid()}"><Properties><string name="Name">{spec["name"]}</string>'
           f'<bool name="Loop">{str(spec.get("loop", False)).lower()}</bool>'
           f'<token name="Priority">{PRIORITY[spec.get("priority", "Action")]}</token></Properties>']
    state, frames = {}, []
    for k in kfs:
        state.update(k['pose']); frames.append(dict(state))
        style, _, direction = k.get('ease', 'Linear').partition('/')
        def pose(name):
            body = ''.join(pose(c) for c in sorted(children.get(name, [])))
            if name == root:
                R, p, w = I3, np.zeros(3), 0
            elif name in state:
                (R, p), w = joint_transform(rig_rot, name, state[name]), 1
            else:
                R, p, w = I3, np.zeros(3), 0  # pure container: no influence
            return (f'<Item class="Pose" referent="{rid()}"><Properties><string name="Name">{name}</string>{cf_xml(R, p)}'
                    f'<token name="EasingStyle">{STYLE[style]}</token><token name="EasingDirection">{DIRECTION[direction or "In"]}</token>'
                    f'<float name="Weight">{w}</float></Properties>{body}</Item>')
        marks = ''.join(f'<Item class="KeyframeMarker" referent="{rid()}"><Properties><string name="Name">{m["name"]}</string>'
                        f'<string name="Value">{m.get("value", "")}</string></Properties></Item>'
                        for m in spec.get('markers', []) if abs(m['t'] - k['t']) < 1e-6)
        xml.append(f'<Item class="Keyframe" referent="{rid()}"><Properties><string name="Name">Keyframe</string>'
                   f'<float name="Time">{k["t"]}</float></Properties>{pose(root)}{marks}</Item>')
    orphan = [m for m in spec.get('markers', []) if all(abs(m['t'] - k['t']) > 1e-6 for k in kfs)]
    if orphan:
        sys.exit(f'markers must sit on a keyframe time: {orphan}')
    xml.append('</Item></roblox>')
    return '\n'.join(xml), frames

# ---------------- R6 preview (orthographic boxes, front-3/4 + side) to sanity-check poses
R6_C = {  # name: (C0 pos, C1 pos, size)
    'Torso': ((0, 0, 0), (0, 0, 0), (2, 2, 1)), 'Head': ((0, 1, 0), (0, -.5, 0), (2, 1, 1)),
    'Right Arm': ((1, .5, 0), (-.5, .5, 0), (1, 2, 1)), 'Left Arm': ((-1, .5, 0), (.5, .5, 0), (1, 2, 1)),
    'Right Leg': ((1, -1, 0), (.5, 1, 0), (1, 2, 1)), 'Left Leg': ((-1, -1, 0), (-.5, 1, 0), (1, 2, 1))}
COLORS = {'Torso': (60, 120, 220), 'Head': (250, 210, 120), 'Right Arm': (230, 80, 70), 'Left Arm': (90, 200, 110),
          'Right Leg': (180, 60, 50), 'Left Leg': (60, 150, 80)}

def r6_world(state):
    world = {'HumanoidRootPart': (I3, np.zeros(3))}
    for name in ('Torso', 'Head', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg'):
        PR, Pp = world[R6_PARENT[name]]; C = R6_ROT[name]; c0p, c1p, _ = R6_C[name]
        TR, Tp = joint_transform(R6_ROT, name, state.get(name, [0, 0, 0]))
        R0, p0 = PR @ C, Pp + PR @ np.array(c0p, float)          # Part0 * C0
        R1, p1 = R0 @ TR, p0 + R0 @ Tp                              # * Transform
        world[name] = (R1 @ C.T, p1 - R1 @ C.T @ np.array(c1p, float))  # * C1^-1 (C1 rot == C0 rot for R6)
    return world

def preview(frames, times, path):
    from PIL import Image, ImageDraw
    W = 220; img = Image.new('RGB', (W * len(frames), W * 2), (43, 43, 43)); d = ImageDraw.Draw(img)
    views = [euler(0, 215, 0) @ euler(12, 0, 0), euler(0, 90, 0)]  # 3/4 front, side
    faces = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    for fi, st in enumerate(frames):
        world = r6_world(st)
        for vi, V in enumerate(views):
            polys = []
            for name, (R, p) in world.items():
                if name == 'HumanoidRootPart':
                    continue
                sx, sy, sz = (np.array(R6_C[name][2]) / 2)
                corners = [p + R @ np.array([x, y, z]) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
                cam = [V.T @ c for c in corners]
                for f in faces:
                    pts = [cam[i] for i in f]; depth = np.mean([q[2] for q in pts])
                    shade = .55 + .45 * abs(np.cross(pts[1] - pts[0], pts[2] - pts[0])[2]) / (np.linalg.norm(np.cross(pts[1] - pts[0], pts[2] - pts[0])) + 1e-9)
                    polys.append((depth, [(fi * W + W / 2 + q[0] * 28, vi * W + W / 2 - q[1] * 28) for q in pts],
                                  tuple(int(c * shade) for c in COLORS[name])))
            for _, pts, col in sorted(polys, key=lambda x: x[0]):
                d.polygon(pts, fill=col, outline=(20, 20, 20))
        d.text((fi * W + 6, 4), f't={times[fi]:.2f}', fill=(230, 230, 230))
    d.text((4, W + 4), 'side (facing right)', fill=(160, 160, 160))
    img.save(path); return path

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])); out = sys.argv[2] if len(sys.argv) > 2 else '.'
    os.makedirs(out, exist_ok=True)
    xml, frames = build(spec); p = os.path.join(out, spec['name'] + '.rbxmx'); open(p, 'w').write(xml)
    print('wrote', p, f'({len(frames)} keyframes, {spec["keyframes"][-1]["t"]}s)')
    if '--preview' in sys.argv:
        if spec.get('rig', 'R6') != 'R6':
            print('preview only supports R6')
        else:
            print('preview', preview(frames, [k['t'] for k in sorted(spec['keyframes'], key=lambda k: k['t'])],
                                     os.path.join(out, spec['name'] + '_preview.png')))
