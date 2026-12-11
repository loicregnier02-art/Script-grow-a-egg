"""Example v9: RELL Seas-style PIRATE ISLAND CRAB mount (matched against references/images/ref_mount_crab.jpg).
Run: blender -b --factory-startup -P example_crab_mount.py -- out/crab          (QUICK=1 env: shapes only, no bake)
v8 was judged "mid". v9 follows the reference closely:
  * legs = CREST sections (tall, ridge on top) that end in a FLARED SOCKET with a cream band, the next segment comes out
    of it; spikes on the ridge, bump domes on the sides, flat cream BLADE points;
  * HUGE claws (CREST palm, spikes + bumps, BLADE fingers, cream tips, biting teeth);
  * a little FACE POD at the front (crab_head): eyes close together on stalks with angry lids, long curling antennae,
    toothy grin + cigar, mouth arms; cream chest PLATES under it;
  * the island sits in a red DISH (bumpy rim) with big curved red horns, a big wreck (2 masts, cabin, torn flag),
    a golden boulder and barrels;
  * paint: saturated red -> orange top light, sharp cream underside, cavity darkening, blotches, pores.
Two MeshParts (creature / island) so each stays < 20k tris; one rigid rig drives both."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import *
from rbx_creature import *

reset(); OUT = out_dir(); QUICK = os.environ.get('QUICK')
shell = painted('shell', '#ff6236', '#f6c69a', mid='#d42c1c', split=.38, ao=.7, noise=.05, edge=.3, cavity=.5,
                spots=('#ff8a5a', 4, .12, .3), blotch=('#a81c14', .35))
spk   = painted('spike', '#ff6a3a', '#c4281a', ao=.5, noise=.04, cavity=.3)
tip   = painted('tip', '#fde8cc', '#e6b088', ao=.45, noise=.04, cavity=.3)
band  = painted('band', '#ffe0b8', '#f2b47e', ao=.3, noise=.03)
chest = painted('chest', '#f8d4ac', '#d89a70', ao=.6, noise=.05, cavity=.5)
lip   = painted('lip', '#a8241a', '#6a1210', ao=.5)
grass = painted('grass', '#a6e04e', '#4a8c2c', ao=.6, noise=.12, blotch=('#6cb03a', .4))
sand  = painted('sand', '#f6e3a4', '#d8b870', ao=.45, noise=.1)
rock  = painted('rock', '#c0c0ca', '#6a6a78', ao=.6, noise=.1, cavity=.4)
gold  = painted('gold', '#ffe066', '#c8800e', ao=.6, metal=.5, rough=.4, cavity=.5)
wood  = painted('wood', '#b07842', '#5a3418', ao=.65, noise=.14, lines=.32, cavity=.4)
iron  = painted('iron_band', '#6a6e78', '#2e3038', ao=.4, metal=.6)

B, I = [], []          # B = creature MeshPart, I = island MeshPart
# ---- body: shell under the dish, cream chest plates at the front
B.append(blob('carapace', (0, 0, 2.7), (2.25, 1.95, .82), shell, segs=28))
B.append(bumps(B[-1], 40, .08, shell, seed=11, where=lambda c, n: n.z < .5))
B += plate_grid('chest', (0, 0, 2.7), (2.25, 1.95, .82), chest, az=(-38, 38), el=(-62, -18), cols=3, rows=2, depth=.06)
# ---- face pod
B += crab_head('face', (0, -2.05, 3.15), .68, shell, tip, lip, iris='#9ae03a', cigar=True, antennae=2.3)
# ---- legs: 4 per side
legs = []
for s in (1, -1):
    for i, ang in enumerate((-32, -6, 20, 46)):
        a = math.radians(ang); dx, dy = math.cos(a) * s, math.sin(a)
        J = [(1.85 * dx, 1.45 * dy, 2.45), (2.95 * dx, 2.3 * dy, 3.45), (4.0 * dx, 3.05 * dy, 2.75), (4.5 * dx, 3.4 * dy, 0.05)]
        B += seg_leg(f'leg{s}{i}', J, [.6, .64, .54, .46], shell, tip, band, spikes_per=3, seed=i + (5 if s > 0 else 0), spike_mat=spk)
        legs.append((f'L{s}{i}', J[0], J[-1], (i + (s > 0)) % 2))
# ---- claws
for s in (1, -1):
    B += pincer(f'claw{s}', [(1.4 * s, -1.35, 2.25), (2.45 * s, -2.25, 2.4), (2.12 * s, -3.15, 2.0)], [.48, .56, .62],
                shell, tip, band, claw_len=1.75, claw_r=1.0, open_deg=30, seed=3 + s, spike_mat=spk)
# ---- island in a red dish, big horns, wreck, boulder, barrels
I += island('isle', (0, .2, 3.55), 2.05, 1.7, .55, shell, grass, sand, rock, seed=4, rocks=5, rim_mat=shell, rim=.24)
for i, (x, y, hgt, lean) in enumerate([(-1.75, -.55, 1.5, -.3), (1.8, -.35, 1.25, .3), (-1.5, 1.05, 1.1, -.2), (1.45, 1.25, 1.35, .25),
                                       (.25, 1.75, .9, 0), (-.9, -1.25, .8, -.2)]):
    I.append(horn(f'hspike{i}', (x, y, 3.35), (x * 1.04, y * 1.04, 3.35 + hgt * .55), (x * 1.04 + lean, y * 1.08, 3.35 + hgt), .36, shell, n=7, power=.9))
I += treasure('boulder', (-.75, .45, 4.45), .62, gold)
I += shipwreck('wreck', (.65, .6, 4.25), 2.6, wood, yaw=28, pitch=-10, roll=14)
I += barrel('barrel1', (-1.15, -.35, 4.05), .42, .2, wood, iron, rot=(0, 0, 20))
I += barrel('barrel2', (1.45, .15, 3.95), .38, .18, wood, iron, rot=(80, 0, 40))
I += anchor('anchor', (0, 1.97, 2.75), .9, lip, fwd=(0, 1, 0))

if QUICK:
    preview(os.path.join(OUT, 'CrabMount_quick'), views=((24, 12), (-150, 22)))
    raise SystemExit
crab = finalize(B, 'CrabMount', max_tris=19800)
isle = finalize(I, 'CrabIsland', max_tris=12000)
bake_painted(crab, os.path.join(OUT, 'CrabMount_color.png'), size=2048)
bake_painted(isle, os.path.join(OUT, 'CrabIsland_color.png'), size=1024)
bones = [('Root', (0, 0, 0), (0, 0, 1), None), ('Body', (0, 0, 1.5), (0, 0, 3.5), 'Root')]
bones += [(n, h, t, 'Body') for n, h, t, _ in legs]
bones += [(f'Claw{s}', (1.4 * s, -1.35, 2.25), (2.12 * s, -3.15, 2.0), 'Body') for s in (1, -1)]
arm = rig_parts([crab, isle], bones, 'CrabRig', reach={'Body': 1.7})
walk_cycle(arm, [(n, h, g) for n, h, t, g in legs], frames=24, swing=12, lift=14)
for f, z in ((1, 0), (7, -.12), (13, 0), (19, -.12), (25, 0)):
    key_pose(arm, f, {'loc': {'Body': (0, z, 0)}})
for f, d in ((1, 0), (13, 6), (25, 0)):
    for s in (1, -1):
        key_rot(arm, f'Claw{s}', f, (0, 0, 1), d * s)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 24
export_fbx([crab, isle, arm], os.path.join(OUT, 'CrabMount.fbx'), anim=True)
bpy.context.scene.frame_set(1)
preview(os.path.join(OUT, 'CrabMount_preview'), views=((24, 12), (-150, 22)))
