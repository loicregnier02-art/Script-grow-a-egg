"""Example: stylized spiky pirate-island crab mount (reference-style creature).
Run: blender -b --factory-startup -P example_crab_mount.py -- out/crab
Shows the full pipeline: shapes -> painted materials -> finalize -> bake -> rig -> idle anim -> FBX -> preview.
Copy and adapt for new creatures; do not rewrite rbx_blender helpers."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import *

reset(); OUT = out_dir()
shell = painted('shell', '#ff5a3c', '#f2b58c', ao=.65)
belly = painted('belly', '#f6c79e', '#d98a6a', ao=.5)
tipm  = painted('tip', '#f8d6b8', '#e0a882', ao=.4)
grass = painted('grass', '#7fbf3f', '#4f8a2a', ao=.5)
wood  = painted('wood', '#9a6235', '#5a3418', ao=.7, noise=.15)
rock  = painted('rock', '#a8a8b0', '#6c6c78', ao=.6)
gold  = painted('gold', '#ffc93a', '#c98a12', ao=.6, metal=.6, rough=.35)
eye   = painted('eye', '#ffe94d', '#ffb02e', ao=.2)
black = painted('pupil', '#151515', '#000000', ao=.0)
flag  = painted('flag', '#2a3346', '#1a2030', ao=.3)

parts = []
body = blob('body', (0, 0, 2.6), (2.4, 2.0, 1.0), shell); parts.append(body)
parts.append(blob('under', (0, 0, 2.2), (2.2, 1.8, .75), belly))
parts.append(blob('rim', (0, 0, 3.0), (2.5, 2.1, .35), shell))
parts.append(spikes(body, 22, 1.1, .3, shell, seed=3, tilt=.25, where=lambda c, n: n.z > .15 and abs(n.x) + abs(n.y) > .55))

# island on the back
parts.append(prim('cylinder', 'island', (0, .1, 3.35), (2.0, 1.7, .18), grass, vertices=20, bevel=.08))
for i, (x, y) in enumerate([(1.1, .6), (-1.2, .9), (.4, 1.2)]):
    parts.append(blob(f'rock{i}', (x, y, 3.55), (.35, .3, .25), rock, subdiv=1, segs=8))
parts.append(blob('treasure', (-.7, .2, 3.9), (.55, .55, .65), gold, subdiv=1, segs=10))
hull = prim('cylinder', 'hull', (.6, .6, 4.0), (.6, .6, 1.5), wood, rot=(70, 0, 25), vertices=12, bevel=.05)
parts.append(hull)
parts.append(prim('cylinder', 'mast', (.4, .5, 5.2), (.08, .08, 1.9), wood, rot=(0, -15, 0), vertices=8))
parts.append(prim('cube', 'flag', (-.1, .5, 6.4), (.6, .03, .45), flag, rot=(0, -15, 0), bevel=.02))

# eye stalks + angry eyes
for sx in (1, -1):
    parts.append(limb(f'stalk{sx}', [(.45 * sx, -1.6, 3.0), (.5 * sx, -1.75, 3.7)], [.14, .11], shell))
    parts.append(blob(f'eye{sx}', (.5 * sx, -1.8, 3.85), (.24, .2, .24), eye, subdiv=1))
    parts.append(blob(f'pupil{sx}', (.5 * sx, -1.98, 3.88), (.09, .05, .12), black, subdiv=0, segs=10))

# 4 legs per side: spiky skin-modifier limbs, pale tips
for sx in (1, -1):
    for i, ang in enumerate((-35, -10, 15, 40)):
        a = math.radians(ang); dx, dy = math.cos(a) * sx, math.sin(a)
        pts = [(1.8 * dx, 1.5 * dy, 2.5), (3.0 * dx, 2.4 * dy, 3.6), (3.9 * dx, 3.0 * dy, 2.2), (4.4 * dx, 3.3 * dy, 0.0)]
        leg = limb(f'leg{sx}{i}', pts, [.45, .5, .4, .1], shell)  # fat knee = chunky stylized read
        parts.append(leg)
        parts.append(spikes(leg, 6, .35, .12, shell, seed=10 + i, where=lambda c, n: n.z > .35))
        parts.append(limb(f'tip{sx}{i}', [pts[2], pts[3]], [.25, .05], tipm))

# claws
for sx in (1, -1):
    arm = limb(f'arm{sx}', [(1.3 * sx, -1.6, 2.4), (2.1 * sx, -2.6, 2.2), (1.6 * sx, -3.5, 1.9)], [.5, .55, .6], shell)
    parts.append(arm)
    claw = blob(f'claw{sx}', (1.5 * sx, -4.1, 1.95), (.8, 1.0, .7), shell); parts.append(claw)
    parts.append(limb(f'finger{sx}', [(1.6 * sx, -4.8, 2.2), (1.4 * sx, -5.6, 2.5), (1.1 * sx, -6.0, 2.3)], [.4, .3, .06], shell))
    parts.append(limb(f'thumb{sx}', [(1.1 * sx, -4.8, 1.7), (1.0 * sx, -5.4, 1.6), (.9 * sx, -5.7, 1.85)], [.3, .22, .05], tipm))
    parts.append(spikes(claw, 6, .45, .15, shell, seed=30, where=lambda c, n: n.z > .2))
    parts.append(spikes(arm, 5, .4, .14, shell, seed=20, where=lambda c, n: n.z > .3))

crab = finalize(parts, 'CrabMount', max_tris=14000)
bake_painted(crab, os.path.join(OUT, 'CrabMount_color.png'), size=1024)

# simple rig: root + body bob (enough for idle/walk bob; add leg bones for full walk cycles)
arm = rig(crab, [('Root', (0, 0, 0), (0, 0, 1), None), ('Body', (0, 0, 1.5), (0, 0, 3.5), 'Root')], 'CrabRig')
for f, z in ((1, 0), (15, -.15), (30, 0)):
    key_pose(arm, f, {'loc': {'Body': (0, z, 0)}, 'Body': (0, 0, 0)})
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 30
export_fbx([crab, arm], os.path.join(OUT, 'CrabMount.fbx'), anim=True)
bpy.context.scene.frame_set(1)
preview(os.path.join(OUT, 'CrabMount_preview'), target=crab)
