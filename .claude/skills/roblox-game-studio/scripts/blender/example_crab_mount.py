"""Example v8: RELL Seas-style PIRATE ISLAND CRAB mount (matched against references/images/ref_mount_crab.jpg).
Run: blender -b --factory-startup -P example_crab_mount.py -- out/crab          (QUICK=1 env: shapes only, no bake)
What makes it RELL (the v6 crab had none of it -> "thin spaghetti legs, no face"):
  chunky SEGMENTED legs with joint bands + spike rows + cream tips, HUGE two-tone pincers, a FACE (angry stalk eyes,
  brow ridges, toothy grin with a cigar), an ISLAND on the back (dripping grass, sand, rocks, red horn spikes poking
  through, golden boulder, shipwreck with a skull flag), anchor emblem at the back, sharp cream underside paint.
Pipeline: rbx_creature parts -> finalize -> bake_painted -> rig_parts (rigid, 1 bone per leg/claw) -> walk -> FBX."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import *
from rbx_creature import *

reset(); OUT = out_dir(); QUICK = os.environ.get('QUICK')
shell = painted('shell', '#ff6a3a', '#f6caa0', mid='#e8432a', split=.36, ao=.7, noise=.08, edge=.15)
tip   = painted('tip', '#fbe0c0', '#e9b48c', ao=.45, noise=.05)
band  = painted('band', '#ffd6a8', '#f0b080', ao=.3, noise=.03)
dark  = painted('shell_dark', '#a8241a', '#6e1410', ao=.5)
grass = painted('grass', '#9be04a', '#3f8a2a', ao=.55, noise=.12)
sand  = painted('sand', '#f6e3a4', '#d8b870', ao=.4, noise=.1)
rock  = painted('rock', '#b4b4be', '#686876', ao=.6, noise=.1)
gold  = painted('gold', '#ffd84a', '#d08a10', ao=.6, metal=.5, rough=.4)
wood  = painted('wood', '#a8703e', '#5a3418', ao=.65, noise=.14, lines=.3)

P = []
# ---- body: carapace + cream belly + face plate
P.append(blob('carapace', (0, 0, 2.75), (2.35, 2.0, .82), shell))
P.append(blob('belly', (0, 0, 2.3), (2.15, 1.8, .72), shell))
P.append(blob('brow_plate', (0, -1.55, 2.95), (1.35, .6, .65), shell))
# ---- island on the back (its body IS the carapace top) + red horn spikes poking through
P += island('isle', (0, .2, 3.7), 2.0, 1.65, .55, shell, grass, sand, rock, seed=4, rocks=4)
for i, (x, y, hgt) in enumerate([(-1.55, -.55, 1.4), (1.6, -.4, 1.2), (-1.3, .95, 1.0), (1.35, 1.1, 1.25), (.2, 1.55, .9)]):
    P.append(horn(f'hspike{i}', (x, y, 3.4), (x * 1.05, y * 1.05, 3.4 + hgt * .6), (x * 1.12 + .05, y * 1.1, 3.4 + hgt), .34, shell, n=6))
P += treasure('boulder', (-.6, .4, 4.45), .55, gold)
P += shipwreck('wreck', (.6, .5, 4.2), 1.8, wood, yaw=35, pitch=-12, roll=16)
P += anchor('anchor', (0, 1.98, 2.7), .9, dark, fwd=(0, 1, 0))
# ---- face: angry stalk eyes with brows, toothy grin with a cigar
for s in (1, -1):
    P += creature_eye(f'eye{s}', (.5 * s, -1.85, 3.95), .34, '#8ae03a', shell, side=s, fwd=(.15 * s, -1, .1), angry=26,
                      stalk_from=(.42 * s, -1.55, 3.3), stalk_mat=shell)
P += toothy_mouth('mouth', (0, -2.05, 2.55), 1.7, .46, dark, grin=.3, cigar=True)
# ---- 4 chunky spiky legs per side
legs = []
for s in (1, -1):
    for i, ang in enumerate((-30, -5, 20, 45)):
        a = math.radians(ang); dx, dy = math.cos(a) * s, math.sin(a)
        J = [(1.85 * dx, 1.45 * dy, 2.45), (2.9 * dx, 2.3 * dy, 3.45), (3.9 * dx, 3.0 * dy, 2.7), (4.35 * dx, 3.35 * dy, 0.05)]
        P += seg_leg(f'leg{s}{i}', J, [.48, .5, .42, .36], shell, tip, band, spikes_per=3, seed=i + (5 if s > 0 else 0))
        legs.append((f'L{s}{i}', J[0], J[-1], (i + (s > 0)) % 2))
# ---- two huge pincers
for s in (1, -1):
    P += pincer(f'claw{s}', [(1.35 * s, -1.4, 2.3), (2.35 * s, -2.3, 2.45), (2.05 * s, -3.2, 2.0)], [.45, .52, .58],
                shell, tip, band, claw_len=1.7, claw_r=.9, open_deg=30, seed=3 + s)

if QUICK:
    preview(os.path.join(OUT, 'CrabMount_quick'), views=((28, 14), (-150, 22)))
    raise SystemExit
crab = finalize(P, 'CrabMount', max_tris=19500)
bake_painted(crab, os.path.join(OUT, 'CrabMount_color.png'), size=2048)
bones = [('Root', (0, 0, 0), (0, 0, 1), None), ('Body', (0, 0, 1.5), (0, 0, 3.5), 'Root')]
bones += [(n, h, t, 'Body') for n, h, t, _ in legs]
bones += [(f'Claw{s}', (1.35 * s, -1.4, 2.3), (2.05 * s, -3.2, 2.0), 'Body') for s in (1, -1)]
arm = rig_parts(crab, bones, 'CrabRig', reach={'Body': 1.6})
walk_cycle(arm, [(n, h, g) for n, h, t, g in legs], frames=24, swing=12, lift=14)
for f, z in ((1, 0), (7, -.12), (13, 0), (19, -.12), (25, 0)):
    key_pose(arm, f, {'loc': {'Body': (0, z, 0)}})
for f, d in ((1, 0), (13, 6), (25, 0)):
    for s in (1, -1):
        key_rot(arm, f'Claw{s}', f, (0, 0, 1), d * s)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 24
export_fbx([crab, arm], os.path.join(OUT, 'CrabMount.fbx'), anim=True)
bpy.context.scene.frame_set(7)
preview(os.path.join(OUT, 'CrabMount_preview'), target=crab, views=((28, 14), (-150, 22)))
