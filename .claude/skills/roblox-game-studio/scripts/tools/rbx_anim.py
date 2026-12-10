#!/usr/bin/env python3
"""Author Roblox character animations as JSON -> KeyframeSequence .rbxmx, and SEE them before shipping.

  python3 rbx_anim.py spec.json OUT_DIR [--sheet] [--video]      one animation
  python3 rbx_anim.py --scene scene.json OUT_DIR                  several actors (attacker + victim...) -> mp4

--sheet : keyframe poses (3/4 front + side) PNG.  --video : interpolated 30 fps mp4 (easing + slerp,
          like Roblox), ground grid + shadows, and a ground-contact report (feet sinking / floating).
Always look at the sheet/video (Read on the PNG, or extract frames from the mp4) and fix before export.

Spec (degrees, PARENT-part space, CFrame.Angles order X,Y,Z; studs for pos):
{
  "name": "Jab", "rig": "R6" | "R15" | {"Child": "Parent"...}, "loop": false, "priority": "Action",
  "keyframes": [
    {"t": 0.00, "use": "Guard", "ease": "Cubic/Out"},
    {"t": 0.08, "use": "JabExtend", "mirror": true, "pose": {"Torso": {"rot": [-15, -30, 0], "pos": [0, -0.7, -0.4]}}},
    {"t": 0.30, "use": "Guard", "air": false}
  ],
  "markers": [{"t": 0.08, "name": "Hit"}]
}
"use": pose(s) from poses_r6.json (string or list, applied in order) ; "mirror": swap Left/Right of the
used poses ; "pose": overrides ; joints are sticky (keep their last value) ; joints never mentioned are not
animated ; "air": true = airborne key (no auto-plant, no ground check). By default every grounded R6 key is
AUTO-PLANTED: Torso height is corrected so the lowest foot touches the floor ("autoplant": false to disable). "ease" = Style/Direction for the
segment TO the next key: Linear Constant Cubic CubicV2 Elastic Bounce / In Out InOut.

R6 axes (parent space; +X right, +Y up, -Z forward). rx+ swings a limb forward/up (90 = arm straight
forward, 180 = overhead); Right limb rz+ / Left limb rz- = out to the side; Torso rx- leans forward,
ry+ turns left, pos moves the whole upper body (crouch = pos y -0.5..-1.2); Head rx- looks down.
IK: instead of rot, a limb can take {"reach": [x, y, z], "twist": deg} = where its HAND/FOOT goes, in Torso space
(torso centre 0, +X right, +Y up, -Z forward; e.g. punch [0.3, 0.6, -3.2], cross-block [-0.9, 1.1, -1.2] twist 90,
high kick [0.4, 1.0, -2.8]). The tool aims the limb and detaches it as needed. "twist" also works with rot.
pos on limbs DETACHES them from the socket (e.g. Right Arm pos [0.3, 0, -0.6] = arm pushed out and
forward): use it, R6 has no elbows/knees, offsets are how pros fake extension and bent knees.
"""
import sys, os, json, math, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
def M(rows): return np.array(rows, float)
I3 = np.eye(3)
R6_ROT = {  # C0 rotation (rows) of each R6 Motor6D, keyed by Part1 name (C1 rotation is identical)
    'Torso': M([[-1, 0, 0], [0, 0, 1], [0, 1, 0]]), 'Head': M([[-1, 0, 0], [0, 0, 1], [0, 1, 0]]),
    'Right Arm': M([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]), 'Right Leg': M([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]),
    'Left Arm': M([[0, 0, -1], [0, 1, 0], [1, 0, 0]]), 'Left Leg': M([[0, 0, -1], [0, 1, 0], [1, 0, 0]])}
R6_PARENT = {'Torso': 'HumanoidRootPart', 'Head': 'Torso', 'Right Arm': 'Torso', 'Left Arm': 'Torso',
             'Right Leg': 'Torso', 'Left Leg': 'Torso'}
R6_C = {  # name: (C0 pos, C1 pos, size)  — standard R6 joint offsets
    'Torso': ((0, 0, 0), (0, 0, 0), (2, 2, 1)), 'Head': ((0, 1, 0), (0, -.5, 0), (2, 1, 1)),
    'Right Arm': ((1, .5, 0), (-.5, .5, 0), (1, 2, 1)), 'Left Arm': ((-1, .5, 0), (.5, .5, 0), (1, 2, 1)),
    'Right Leg': ((1, -1, 0), (.5, 1, 0), (1, 2, 1)), 'Left Leg': ((-1, -1, 0), (-.5, 1, 0), (1, 2, 1))}
R15_PARENT = {'LowerTorso': 'HumanoidRootPart', 'UpperTorso': 'LowerTorso', 'Head': 'UpperTorso'}
for s in ('Left', 'Right'):
    R15_PARENT.update({f'{s}UpperArm': 'UpperTorso', f'{s}LowerArm': f'{s}UpperArm', f'{s}Hand': f'{s}LowerArm',
                       f'{s}UpperLeg': 'LowerTorso', f'{s}LowerLeg': f'{s}UpperLeg', f'{s}Foot': f'{s}LowerLeg'})
PRIORITY = dict(Idle=0, Movement=1, Action=2, Action2=3, Action3=4, Action4=5, Core=1000)
STYLE = dict(Linear=0, Constant=1, Elastic=2, Cubic=3, Bounce=4, CubicV2=5)
DIRECTION = dict(In=0, Out=1, InOut=2)
HIP = 3.0  # R6 HumanoidRootPart height above ground when standing

# ------------------------------------------------------------------ math
def euler(rx, ry, rz):
    x, y, z = map(math.radians, (rx, ry, rz))
    Rx = M([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = M([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = M([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz

def to_quat(R):
    w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = math.copysign(math.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2, R[2, 1] - R[1, 2])
    y = math.copysign(math.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2, R[0, 2] - R[2, 0])
    z = math.copysign(math.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2, R[1, 0] - R[0, 1])
    return np.array([w, x, y, z])

def from_quat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return M([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def slerp(Ra, Rb, a):
    qa, qb = to_quat(Ra), to_quat(Rb)
    if np.dot(qa, qb) < 0:
        qb = -qb
    d = min(1.0, float(np.dot(qa, qb)))
    if d > 0.9995:
        return from_quat(qa + a * (qb - qa))
    th = math.acos(d)
    return from_quat((math.sin((1 - a) * th) * qa + math.sin(a * th) * qb) / math.sin(th))

def ease(style, direction, u):
    def e_in(u):
        if style == 'Linear':
            return u
        if style in ('Cubic', 'CubicV2'):
            return u ** 3
        if style == 'Elastic':
            return 0 if u == 0 else -(2 ** (10 * u - 10)) * math.sin((u * 10 - 10.75) * 2 * math.pi / 3)
        if style == 'Bounce':
            return 1 - bounce_out(1 - u)
        return u
    def bounce_out(u):
        n, d = 7.5625, 2.75
        if u < 1 / d: return n * u * u
        if u < 2 / d: u -= 1.5 / d; return n * u * u + .75
        if u < 2.5 / d: u -= 2.25 / d; return n * u * u + .9375
        u -= 2.625 / d; return n * u * u + .984375
    if style == 'Constant':
        return 0.0 if u < 1 else 1.0
    if direction == 'In':
        return e_in(u)
    if direction == 'Out':
        return 1 - e_in(1 - u)
    return e_in(2 * u) / 2 if u < .5 else 1 - e_in(2 - 2 * u) / 2

# ------------------------------------------------------------------ spec -> poses
def load_library():
    p = os.path.join(HERE, 'poses_r6.json')
    return {k: v for k, v in json.load(open(p)).items() if not k.startswith('_')} if os.path.exists(p) else {}

def mirror(pose):
    out = {}
    for j, v in pose.items():
        j2 = j.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right')
        if isinstance(v, dict) and 'reach' in v:
            r = v['reach']; out[j2] = dict(v, reach=[-r[0], r[1], r[2]], twist=-v.get('twist', 0)); continue
        rot, pos = (v, [0, 0, 0]) if isinstance(v, list) else (v.get('rot', [0, 0, 0]), v.get('pos', [0, 0, 0]))
        out[j2] = {'rot': [rot[0], -rot[1], -rot[2]], 'pos': [-pos[0], pos[1], pos[2]]}
        if isinstance(v, dict) and v.get('twist'):
            out[j2]['twist'] = -v['twist']
    return out

# ------------------------------------------------------------------ IK: hand / foot targets ("reach")
LIMB_IK = {  # joint point J (Torso space), hand/foot offset v from J at rest, visual pivot S (top of limb)
    'Right Arm': ((1, .5, 0), (.5, -1.5, 0), (1.5, 1.0, 0)), 'Left Arm': ((-1, .5, 0), (-.5, -1.5, 0), (-1.5, 1.0, 0)),
    'Right Leg': ((1, -1, 0), (-.5, -2, 0), (.5, -1.0, 0)), 'Left Leg': ((-1, -1, 0), (.5, -2, 0), (-.5, -1.0, 0))}

def to_euler(R):
    """Inverse of euler(): R = Rx Ry Rz (CFrame.Angles order) -> degrees."""
    ry = math.asin(max(-1.0, min(1.0, R[0, 2])))
    return [round(math.degrees(math.atan2(-R[1, 2], R[2, 2])), 2), round(math.degrees(ry), 2), round(math.degrees(math.atan2(-R[0, 1], R[0, 0])), 2)]

def align(a, b):
    """Smallest rotation matrix taking unit vector a to unit vector b."""
    a, b = np.array(a, float) / np.linalg.norm(a), np.array(b, float) / np.linalg.norm(b)
    v = np.cross(a, b); c = float(np.dot(a, b))
    if c < -0.9999:
        ax = np.cross(a, [1, 0, 0]) if abs(a[0]) < .9 else np.cross(a, [0, 0, 1]); ax /= np.linalg.norm(ax)
        return 2 * np.outer(ax, ax) - I3
    K = M([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return I3 + K + K @ K / (1 + c)

def solve_limb(joint, val):
    """{"reach": [x,y,z], "twist": deg, "max": studs} -> {"rot", "pos"}. reach = where the HAND / FOOT
    (bottom centre of the limb) must be, in Torso space (+X character's right, +Y up, -Z forward; torso centre = 0).
    The limb points from its shoulder/hip toward the target and is DETACHED (pos) by whatever is needed to land
    exactly on it — that is the pro R6 trick. twist rolls the limb around its own length (shows its flat side)."""
    J, v, S = (np.array(x, float) for x in LIMB_IK[joint]); H = np.array(val['reach'], float)
    d = H - S
    if np.linalg.norm(d) < 1e-3:
        d = np.array([0, -1.0, 0])
    R = align([0, -1, 0], d)
    tw = math.radians(val.get('twist', 0))
    if tw:
        u = d / np.linalg.norm(d); K = M([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
        R = (I3 + math.sin(tw) * K + (1 - math.cos(tw)) * K @ K) @ R
    pos = H - (J + R @ v)
    mx = val.get('max', 1.0)  # max detach in studs: farther targets are only approached (keeps limbs believable)
    if np.linalg.norm(pos) > mx:
        pos = pos / np.linalg.norm(pos) * mx
    extra = np.array(val.get('pos', [0, 0, 0]), float)
    return {'rot': to_euler(R), 'pos': [round(float(x), 3) for x in pos + extra]}

def normalize(joint, val):
    """Expand reach / twist into plain rot+pos."""
    if isinstance(val, dict) and 'reach' in val:
        return solve_limb(joint, val)
    if isinstance(val, dict) and val.get('twist'):
        R = euler(*val.get('rot', [0, 0, 0])) @ euler(0, val['twist'], 0)
        return {'rot': to_euler(R), 'pos': val.get('pos', [0, 0, 0])}
    return val

def resolve(spec, lib):
    kfs = sorted(spec['keyframes'], key=lambda k: k['t'])
    for k in kfs:
        pose = {}
        uses = k.get('use', [])
        for u in ([uses] if isinstance(uses, str) else uses):
            if u not in lib:
                sys.exit(f'unknown pose "{u}" (library: {", ".join(sorted(lib))})')
            pose.update(mirror(lib[u]) if k.get('mirror') else lib[u])
        pose.update(k.get('pose', {}))
        k['_pose'] = {j: normalize(j, v) for j, v in pose.items()}
    return kfs

def joint_transform(rig_rot, name, val):
    """Parent-space rotation/offset -> Motor6D.Transform (C0 frame): T = C0^T Rp C0, p = C0^T p."""
    rot, pos = (val, [0, 0, 0]) if isinstance(val, list) else (val.get('rot', [0, 0, 0]), val.get('pos', [0, 0, 0]))
    C = rig_rot.get(name, I3)
    return C.T @ euler(*rot) @ C, C.T @ np.array(pos, float)

def plant(state):
    """Move Torso pos.y so the lowest foot corner touches the ground (R6, standing on y=0)."""
    tr = {j: joint_transform(R6_ROT, j, v) for j, v in state.items()}
    low = lowest_leg(r6_world(tr, I3, np.array([0, HIP, 0.0])))
    if abs(low) > 0.03:
        t = state['Torso']; t = {'rot': t, 'pos': [0, 0, 0]} if isinstance(t, list) else {'rot': t.get('rot', [0, 0, 0]), 'pos': list(t.get('pos', [0, 0, 0]))}
        t['pos'][1] = round(t['pos'][1] - low, 3); state['Torso'] = t

def cf_xml(R, p):
    v = list(p) + list(R.flatten())
    tags = ['X', 'Y', 'Z', 'R00', 'R01', 'R02', 'R10', 'R11', 'R12', 'R20', 'R21', 'R22']
    return '<CoordinateFrame name="CFrame">' + ''.join(f'<{t}>{x:.6g}</{t}>' for t, x in zip(tags, v)) + '</CoordinateFrame>'

def build(spec, lib):
    rig = spec.get('rig', 'R6')
    parent = R6_PARENT if rig == 'R6' else R15_PARENT if rig == 'R15' else rig
    rig_rot = R6_ROT if rig == 'R6' else {}
    kfs = resolve(spec, lib)
    used = {j for k in kfs for j in k['_pose']}
    if used - set(parent):
        sys.exit(f'unknown joints {used - set(parent)}; valid: {sorted(parent)}')
    need = set()
    for j in used:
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
        state.update(k['_pose'])
        if rig == 'R6' and spec.get('autoplant', True) and not k.get('air') and 'Torso' in state \
                and ('Right Leg' in state or 'Left Leg' in state):
            plant(state)  # feet on the floor unless "air": true
        frames.append(dict(state))
        style, _, direction = k.get('ease', 'Linear').partition('/')
        def pose(name):
            body = ''.join(pose(c) for c in sorted(children.get(name, [])))
            if name != root and name in state:
                (R, p), w = joint_transform(rig_rot, name, state[name]), 1
            else:
                R, p, w = I3, np.zeros(3), 0  # root / pure container: no influence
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
    return '\n'.join(xml), kfs, frames

# ------------------------------------------------------------------ sampling (what Roblox will play)
class Track:
    def __init__(self, spec, lib):
        _, self.kfs, self.frames = build(spec, lib)
        self.T = [{j: joint_transform(R6_ROT, j, v) for j, v in f.items()} for f in self.frames]
        self.length = self.kfs[-1]['t']
    def sample(self, t):
        ks = self.kfs
        if t <= ks[0]['t']:
            return self.T[0], ks[0].get('air', False)
        for i in range(len(ks) - 1):
            a, b = ks[i], ks[i + 1]
            if t <= b['t']:
                style, _, d = a.get('ease', 'Linear').partition('/')
                u = ease(style, d or 'In', (t - a['t']) / max(1e-6, b['t'] - a['t']))
                out = {}
                for j in set(self.T[i]) | set(self.T[i + 1]):
                    Ra, pa = self.T[i].get(j, (I3, np.zeros(3))); Rb, pb = self.T[i + 1].get(j, (Ra, pa))
                    out[j] = (slerp(Ra, Rb, u), pa + (pb - pa) * u)
                return out, a.get('air', False)
        return self.T[-1], ks[-1].get('air', False)

def r6_world(transforms, root_R=I3, root_p=np.zeros(3)):
    world = {'HumanoidRootPart': (root_R, root_p)}
    for name in ('Torso', 'Head', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg'):
        PR, Pp = world[R6_PARENT[name]]; C = R6_ROT[name]; c0p, c1p, _ = R6_C[name]
        TR, Tp = transforms.get(name, (I3, np.zeros(3)))
        R0, p0 = PR @ C, Pp + PR @ np.array(c0p, float)
        R1, p1 = R0 @ TR, p0 + R0 @ Tp
        world[name] = (R1 @ C.T, p1 - R1 @ C.T @ np.array(c1p, float))
    return world

def corners(R, p, size):
    sx, sy, sz = np.array(size) / 2
    return [p + R @ np.array([x, y, z]) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]

# ------------------------------------------------------------------ drawing
PALETTES = [  # torso, head, R arm, L arm, R leg, L leg
    [(70, 120, 220), (250, 215, 140), (225, 85, 70), (95, 200, 115), (170, 60, 50), (60, 140, 80)],
    [(40, 40, 46), (250, 215, 140), (150, 40, 40), (60, 60, 70), (110, 30, 30), (45, 45, 55)],
    [(235, 235, 235), (250, 215, 140), (240, 150, 150), (180, 230, 180), (200, 120, 120), (140, 190, 140)]]
ORDER = ['Torso', 'Head', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg']
FACES = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
VIEWS = {'front34': euler(0, 210, 0) @ euler(10, 0, 0), 'side': euler(0, 90, 0) @ euler(8, 0, 0),
         'back34': euler(0, 35, 0) @ euler(14, 0, 0), 'side34': euler(0, 125, 0) @ euler(12, 0, 0)}

def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]

def draw_view(d, worlds, V, ox, oy, scale, center):
    proj = lambda q: (ox + (q[0]) * scale, oy - (q[1]) * scale)
    cam = lambda w: V.T @ (w - center)
    for gx in range(-12, 13, 2):  # ground grid
        for a, b in (((gx, 0, -12), (gx, 0, 12)), ((-12, 0, gx), (12, 0, gx))):
            d.line([proj(cam(np.array(a, float) + [center[0], 0, center[2]])), proj(cam(np.array(b, float) + [center[0], 0, center[2]]))],
                   fill=(62, 62, 66))
    for world, _ in worlds:  # shadows
        for n in ORDER:
            R, p = world[n]
            if p[1] < -0.6:  # underground (rising from the floor): no shadow
                continue
            pts = [proj(cam(np.array([c[0], 0.0, c[2]]))) for c in corners(R, p, R6_C[n][2])]
            d.polygon(hull([(round(x, 1), round(y, 1)) for x, y in pts]), fill=(30, 30, 33))
    polys = []
    for world, pal in worlds:
        for ni, n in enumerate(ORDER):
            R, p = world[n]
            if p[1] < -0.6:  # part centre below the floor = hidden (summons rising from the ground)
                continue
            cs = [cam(c) for c in corners(R, p, R6_C[n][2])]
            for f in FACES:
                q = [cs[i] for i in f]; nrm = np.cross(q[1] - q[0], q[2] - q[0])
                shade = .5 + .5 * abs(nrm[2]) / (np.linalg.norm(nrm) + 1e-9)
                polys.append((np.mean([v[2] for v in q]), [proj(v) for v in q], tuple(int(c * shade) for c in pal[ni])))
        R, p = world['Head']
        if p[1] < -0.6:
            continue
        # eyes on the face (-Z side) so facing direction is always readable
        for ex in (-0.45, 0.45):
            q = [cam(p + R @ np.array([ex + dx, 0.1 + dy, -0.52])) for dx, dy in ((-.15, -.18), (.15, -.18), (.15, .18), (-.15, .18))]
            if (V.T @ (R @ np.array([0, 0, -1.0])))[2] > 0:  # face visible
                polys.append((np.mean([v[2] for v in q]) + 0.01, [proj(v) for v in q], (20, 20, 20)))
    for _, pts, col in sorted(polys, key=lambda x: x[0]):
        d.polygon(pts, fill=col, outline=(18, 18, 18))

def ground_report(samples):
    """samples: list of (t, lowest_leg_y, air). Returns human-readable warnings."""
    bad = []
    for t, y, air in samples:
        if air:
            continue
        if y < -0.3:
            bad.append((t, f'pieds dans le sol ({y:+.2f} stud)'))
        elif y > 0.45:
            bad.append((t, f'pieds en l\'air ({y:+.2f} stud) — marque "air": true si voulu, sinon écarte/plie moins'))
    out, last = [], None
    for t, msg in bad:  # collapse consecutive frames
        if last and last[1] == msg.split(' (')[0] and t - last[2] < 0.05:
            last[2] = t; continue
        last = [t, msg.split(' (')[0], t, msg]; out.append(last)
    return [f'  t={a:.2f}-{c:.2f}s : {m}' for a, _, c, m in out]

def lowest_leg(world):
    return min(c[1] for n in ('Right Leg', 'Left Leg') for c in corners(*world[n], R6_C[n][2]))

def render_video(actors, out_path, duration, fps=30, size=(1080, 480), views=('front34', 'side')):
    from PIL import Image, ImageDraw
    W, H = size; n = int(duration * fps) + 1
    proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps),
                             '-i', '-', '-pix_fmt', 'yuv420p', '-vcodec', 'libx264', '-crf', '20', out_path], stdin=subprocess.PIPE)
    reports = {a['name']: [] for a in actors}
    centers = [np.array(a.get('pos', [0, 0, 0]), float) for a in actors]
    center = np.mean(centers, axis=0) + [0, 2.5, 0]
    spread = max(6.0, max(np.linalg.norm(c - centers[0]) for c in centers) + 6)
    scale = H / spread * 0.75
    for i in range(n):
        t = i / fps; worlds = []
        for ai, a in enumerate(actors):
            tr, air = a['track'].sample(t)
            yaw = math.radians(a.get('yaw', 0)); rp = np.array(a.get('pos', [0, 0, 0]), float) + [0, HIP, 0]
            w = r6_world(tr, euler(0, a.get('yaw', 0), 0), rp)
            worlds.append((w, PALETTES[a.get('palette', ai) % len(PALETTES)]))
            reports[a['name']].append((t, lowest_leg(w), air or a.get('air', False)))
        img = Image.new('RGB', (W, H), (46, 46, 50)); d = ImageDraw.Draw(img)
        draw_view(d, worlds, VIEWS[views[0]], W * 0.3, H * 0.6, scale, center)
        draw_view(d, worlds, VIEWS[views[1]], W * 0.8, H * 0.6, scale * 0.8, center)
        d.line([(W * 0.6, 0), (W * 0.6, H)], fill=(80, 80, 85))
        d.text((8, 6), f't = {t:.2f}s', fill=(235, 235, 235)); d.text((W * 0.6 + 8, 6), views[1], fill=(160, 160, 160))
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    return reports

def render_sheet(track, out_path, cols=5, W=340):
    """Keyframe poses, 2 views each (3/4 front over side), wrapped in rows of `cols` so they stay readable."""
    from PIL import Image, ImageDraw
    ks = track.kfs; cols = min(cols, len(ks)); rows = (len(ks) + cols - 1) // cols
    img = Image.new('RGB', (W * cols, W * 2 * rows), (46, 46, 50)); d = ImageDraw.Draw(img)
    for fi, k in enumerate(ks):
        tr, _ = track.sample(k['t']); gx, gy = fi % cols, fi // cols
        w = r6_world(tr, I3, np.array([0, HIP, 0.0]))
        for vi, view in enumerate(('front34', 'side')):
            draw_view(d, [(w, PALETTES[0])], VIEWS[view], gx * W + W / 2, (gy * 2 + vi) * W + W * 0.55, W / 8, np.array([0, 2.5, 0]))
        d.text((gx * W + 6, gy * 2 * W + 4), f"t={k['t']:.2f} {k.get('use', '') if isinstance(k.get('use', ''), str) else '+'.join(k['use'])}", fill=(235, 235, 235))
        d.line([(gx * W, gy * 2 * W), (gx * W, (gy + 1) * 2 * W)], fill=(70, 70, 76))
    img.save(out_path); return out_path

def lint(spec, kfs, frames):
    """Animation-quality warnings (the user's #1 complaint: stiff, robotic R6 animation)."""
    out = []; ang = lambda A, B: math.degrees(math.acos(max(-1, min(1, (np.trace(A.T @ B) - 1) / 2))))
    T = [{j: joint_transform(R6_ROT, j, v) for j, v in f.items()} for f in frames]
    for i in range(len(kfs) - 1):
        dt = kfs[i + 1]['t'] - kfs[i]['t']; js = set(T[i]) & set(T[i + 1])
        d = {j: ang(T[i][j][0], T[i + 1][j][0]) + 20 * float(np.linalg.norm(T[i][j][1] - T[i + 1][j][1])) for j in js}
        if dt >= .4 and d and max(d.values()) < 2:
            out.append(f't={kfs[i]["t"]:.2f}-{kfs[i + 1]["t"]:.2f} pose figee {dt:.2f}s : fais un MOVING HOLD (derive 3-8 deg tete/torse/bras)')
        arm = max(d.get('Right Arm', 0), d.get('Left Arm', 0)); tor = d.get('Torso', 0)
        if arm > 70 and tor < 4:
            out.append(f't={kfs[i]["t"]:.2f}-{kfs[i + 1]["t"]:.2f} geste raide : bras {arm:.0f} deg mais torse {tor:.0f} deg -> le torse accompagne (8-25 deg, rotation + inclinaison)')
        if max(d.values(), default=0) > 60 and dt < .25 and i > 0:
            prev = kfs[i]['t'] - kfs[i - 1]['t']; jp = set(T[i - 1]) & set(T[i])
            moved = max([ang(T[i - 1][j][0], T[i][j][0]) for j in jp], default=0)
            if prev >= .3 and moved < 10:   # long still pose, then a sudden big fast move = no wind-up
                out.append(f't={kfs[i]["t"]:.2f} action sans anticipation : ajoute une cle de preparation 0.1-0.3 s avant (sens oppose)')
    if all(k.get('ease', 'Linear').startswith('Linear') for k in kfs[:-1]) and len(kfs) > 2:
        out.append('toutes les cles en Linear : robotique. Cubic/Out sur les frappes, Cubic/InOut sur les poses, Cubic/In avant un impact')
    tw = 0
    for f in T:
        if 'Right Arm' in f and 'Left Arm' in f:
            a = to_euler(f['Right Arm'][0]); b = to_euler(f['Left Arm'][0])
            tw += abs(a[0] - b[0]) < 4 and abs(a[1] + b[1]) < 4 and abs(a[2] + b[2]) < 4
    if tw >= 3 and tw >= len(T) * .6:
        out.append('twinning : bras gauche/droit en miroir parfait sur la plupart des cles -> decale-les (angle, timing 0.03-0.08 s)')
    return out

# ------------------------------------------------------------------ cli
def main():
    a = sys.argv[1:]; lib = load_library()
    if a and a[0] == '--scene':
        scene = json.load(open(a[1])); out = a[2] if len(a) > 2 else '.'; os.makedirs(out, exist_ok=True)
        base = os.path.dirname(os.path.abspath(a[1])); actors = []
        for i, ac in enumerate(scene['actors']):
            spec = json.load(open(os.path.join(base, ac['anim'])))
            actors.append(dict(ac, name=ac.get('name', spec['name']), track=Track(spec, lib), palette=ac.get('palette', i)))
        dur = scene.get('duration', max(x['track'].length for x in actors) + 0.4)
        p = os.path.join(out, scene['name'] + '.mp4')
        rep = render_video(actors, p, dur, views=tuple(scene.get('views', ('side34', 'front34'))))
        print('video', p)
        for name, s in rep.items():
            w = ground_report(s); print(f'[{name}] contact sol :', 'OK' if not w else '\n' + '\n'.join(w))
        return
    spec = json.load(open(a[0])); out = a[1] if len(a) > 1 and not a[1].startswith('--') else '.'
    os.makedirs(out, exist_ok=True)
    xml, kfs, frames = build(spec, lib); p = os.path.join(out, spec['name'] + '.rbxmx'); open(p, 'w').write(xml)
    print('wrote', p, f'({len(kfs)} keyframes, {kfs[-1]["t"]}s)')
    if spec.get('rig', 'R6') == 'R6':
        w = lint(spec, kfs, frames); print('qualite anim :', 'OK' if not w else '\n  ' + '\n  '.join(w))
    if spec.get('rig', 'R6') != 'R6' and ('--sheet' in a or '--video' in a):
        print('preview: R6 only'); return
    tr = Track(spec, lib)
    if '--sheet' in a or '--preview' in a:
        print('sheet', render_sheet(tr, os.path.join(out, spec['name'] + '_sheet.png')))
    if '--video' in a:
        v = os.path.join(out, spec['name'] + '.mp4')
        rep = render_video([dict(name=spec['name'], track=tr)], v, tr.length + 0.3)
        w = ground_report(rep[spec['name']]); print('video', v); print('contact sol :', 'OK' if not w else '\n' + '\n'.join(w))

if __name__ == '__main__':
    main()
