"""Example v8: RELL Seas-style HUMPBACK WHALE mount (matched against references/images/ref_mount_whale.jpg).
Run: blender -b --factory-startup -P example_whale_mount.py -- out/whale         (QUICK=1 env: shapes only, no bake)
Read: navy top / white belly with a SPLASHY painted border (painted(split, split_noise)), bumpy rostrum (tubercles),
mouth line, long knobbly pectoral fins, flukes, small cute eye, leather saddle on a red blanket with
a girth strap + buckle and a green bedroll. Tail is a separate piece on its own bone -> real swim beat."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import *
from rbx_creature import *

reset(); OUT = out_dir(); QUICK = os.environ.get('QUICK'); rnd = random.Random(4)
hide  = painted('whale', '#3a5088', '#f2f5fa', mid='#1c2850', split=.56, split_noise=.45, ao=.7, noise=.05, cavity=.45,
                spots=('#e8eef8', 3.5, .1, .55), blotch=('#2a3a6e', .4))
fin = painted('whale_fin', '#33467a', '#f2f5fa', mid='#1e2a52', split=.68, split_noise=.5, ao=.6, noise=.07)
leath = painted('leather', '#b07a48', '#6a4222', ao=.6, noise=.1, lines=.15)
strap = painted('strap', '#6a4224', '#3a2210', ao=.5)
blank = painted('blanket', '#9a2a2a', '#5a1414', ao=.5, noise=.06)

P = []
front = [(0, -6.2, 1.9), (0, -5.3, 2.25), (0, -3.4, 2.55), (0, -.8, 2.65), (0, 1.8, 2.45), (0, 3.4, 2.35)]
frad  = [(.6, .3), (1.5, .82), (1.95, 1.3), (2.05, 1.38), (1.7, 1.18), (1.15, .85)]
P.append(loft('body', front, frad, hide, 20))
P.append(bumps(P[-1], 26, .13, hide, seed=5, where=lambda c, n: c.y < -3.8 and n.z > .3))   # knobbly rostrum
tail = [(0, 3.0, 2.38), (0, 4.4, 2.35), (0, 5.8, 2.5), (0, 6.7, 2.75)]
P.append(loft('tail', tail, [(1.3, .95), (.85, .65), (.42, .38), (.26, .22)], hide, 16))
for s in (1, -1):                                        # flukes (flat, chord along Y)
    P.append(loft(f'fluke{s}', [(0, 6.6, 2.75), (s * 1.3, 7.1, 2.8), (s * 2.6, 7.8, 3.0)], [(.14, .7), (.12, .62), (.04, .22)], hide, 10, up=(0, 1, 0)))
    P.append(loft(f'pec{s}', [(s * 1.7, -2.0, 1.75), (s * 3.0, -1.2, 1.2), (s * 4.3, -.2, .75), (s * 5.0, .4, .6)],
                  [(.18, .62), (.16, .6), (.12, .45), (.05, .2)], fin, 10, up=(0, 1, 0)))
    for k in range(4):                                   # knobbly leading edge (white)
        p = Vector((s * (2.2 + k * .75), -1.95 + k * .62, 1.55 - k * .25))
        P.append(blob(f'knob{s}{k}', p, (.2, .16, .12), fin, segs=10))
    P += creature_eye(f'eye{s}', (s * 1.6, -3.0, 2.05), .21, '#4e8cff', None, side=s, fwd=(s, -.35, 0))
    mouth = [(s * .5, -6.15, 1.75), (s * 1.3, -5.0, 1.62), (s * 1.75, -3.6, 1.7), (s * 1.8, -3.15, 1.95)]
    P.append(loft(f'mouthline{s}', mouth, [.05, .06, .06, .03], painted('mline', '#1a2240', '#0e1428', ao=.2), 6, subdiv=0))
for k in range(16):                                      # tubercles on the rostrum
    y = rnd.uniform(-6.0, -4.2); x = rnd.uniform(-.6, .6) * (1 + (y + 6) * .4)
    P.append(blob(f'tub{k}', (x, y, 2.05 + (y + 6.2) * .25 + .12), (.16, .16, .11), hide, segs=10, subdiv=1))
P.append(horn('dorsal', (0, 2.6, 3.4), (0, 3.0, 3.8), (0, 3.4, 3.65), .3, hide, n=6, flat=.45))
# saddle on a red blanket
P.append(loft('blanket', [(0, -1.9, 3.96), (0, -.6, 4.05), (0, .7, 3.98)], [(1.5, .06), (1.6, .07), (1.45, .06)], blank, 14))
P += saddle('saddle', (0, -.6, 4.08), 1.5, 1.6, leath, strap, girth=(2.06, 1.4, 2.62 - 4.08))

if QUICK:
    preview(os.path.join(OUT, 'WhaleMount_quick'), views=((-50, 14), (40, 25)))
    raise SystemExit
wh = finalize(P, 'WhaleMount', max_tris=19500)
bake_painted(wh, os.path.join(OUT, 'WhaleMount_color.png'), size=2048)
bones = [('Root', (0, 0, 0), (0, 0, 1), None), ('Body', (0, -1, 1.5), (0, -1, 3.5), 'Root'),
         ('Tail', (0, 3.0, 2.38), (0, 7.4, 2.9), 'Body')]
bones += [(f'Fin{s}', (s * 1.7, -2.0, 1.75), (s * 5.0, .4, .6), 'Body') for s in (1, -1)]
arm = rig_parts(wh, bones, 'WhaleRig', reach={'Body': 2.0})
for f, d in ((1, -10), (21, 12), (41, -10)):                 # slow swim: tail beat, fin sweep, body bob
    key_rot(arm, 'Tail', f, (1, 0, 0), d)
    for s in (1, -1):
        key_rot(arm, f'Fin{s}', f, (0, 1, 0), -s * d * .8)
for f, z in ((1, 0), (21, .25), (41, 0)):
    key_pose(arm, f, {'loc': {'Body': (0, z, 0)}})
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 40
export_fbx([wh, arm], os.path.join(OUT, 'WhaleMount.fbx'), anim=True)
bpy.context.scene.frame_set(1)
preview(os.path.join(OUT, 'WhaleMount_preview'), target=wh, views=((-50, 14), (40, 25)))
