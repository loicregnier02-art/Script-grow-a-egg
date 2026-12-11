"""Example v8: RELL Seas-style YELLOW CROC mount (matched against references/images/ref_mount_croc.jpg).
Run: blender -b --factory-startup -P example_croc_mount.py -- out/croc          (QUICK=1 env: shapes only, no bake)
Read: long low ribbed yellow body, ANGRY head (heavy brows, zigzag white teeth on both jaws, crescent horn on the
nose), crescent-forked tail curling up, stubby clawed legs, brown plate ridge along the back, brown leather saddle
with WHITE cloth straps. Pipeline identical to example_crab_mount.py (rbx_creature parts -> bake -> rigid rig)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import *
from rbx_creature import *

reset(); OUT = out_dir(); QUICK = os.environ.get('QUICK')
skin  = painted('croc', '#ffe874', '#f6e2a6', mid='#e6b81e', split=.36, ao=.75, noise=.06, edge=.3, cavity=.55,
                spots=('#c99a12', 5, .16, .35), blotch=('#d09a10', .35))
rib   = painted('croc_rib', '#f0cc3a', '#c89a18', ao=.6, noise=.05)
claw  = painted('croc_claw', '#fff4d8', '#d8c8a0', ao=.3)
plate = painted('plate', '#b2723e', '#5a3218', ao=.6, noise=.1, edge=.35, cavity=.4)
leath = painted('leather', '#8a5530', '#4a2a14', ao=.6, noise=.1, lines=.15)
cloth = painted('strap_white', '#ffffff', '#d8d4cc', ao=.35, noise=.03)

P = []
spine = [(0, -2.6, 1.55), (0, -1.2, 1.7), (0, .4, 1.72), (0, 1.9, 1.6), (0, 3.1, 1.45), (0, 4.2, 1.5), (0, 5.0, 2.0), (0, 5.4, 2.9)]
rad = [(1.0, .8), (1.55, 1.05), (1.65, 1.1), (1.4, .98), (.9, .7), (.6, .5), (.42, .4), (.32, .32)]
P.append(loft('body', spine, rad, skin, 18))
P.append(bumps(P[-1], 60, .075, skin, seed=3, where=lambda c, n: n.z > .1))     # warty back
# head: upper + lower jaw, mouth inside, zigzag teeth, crescent nose horn
P.append(loft('jawU', [(0, -2.4, 1.75), (0, -3.4, 1.62), (0, -4.6, 1.32), (0, -5.3, 1.18)], [(.95, .55), (.8, .45), (.55, .3), (.3, .2)], skin, 14))
P.append(loft('jawL', [(0, -2.4, 1.15), (0, -3.4, .95), (0, -4.5, .82), (0, -5.15, .8)], [(.9, .4), (.75, .3), (.5, .2), (.28, .14)], skin, 14))
P.append(loft('mouth_in', [(0, -2.6, 1.25), (0, -4.9, 1.0)], [(.6, .25), (.25, .15)], painted('mouth_in_3a0d14', '#5a1a1e', '#2a0a0c', ao=.3), 12))
teeth = painted('teeth', '#fffbea', '#e2d6b0', ao=.25, noise=.02)
for s in (1, -1):
    for k in range(9):
        y = -2.9 - k * .27; w = .78 - k * .055
        zu = 1.62 - (k / 8) * .5 - .38 + (.02 if k % 2 else 0); zl = .95 - (k / 8) * .18 + .16
        P.append(horn(f'tU{s}{k}', (s * w, y, zu + .12), (s * w * 1.02, y - .02, zu - .05), (s * w * 1.0, y - .04, zu - .2), .075, teeth, n=4, sides=6, subdiv=0))
        if k % 2 == 0:
            P.append(horn(f'tL{s}{k}', (s * (w - .04), y - .1, zl - .12), (s * (w - .03), y - .1, zl + .02), (s * (w - .04), y - .12, zl + .16), .065, teeth, n=4, sides=6, subdiv=0))
    P.append(horn(f'nose{s}', (s * .05, -4.85, 1.42), (s * .32, -4.9, 1.85), (s * .45, -4.7, 2.25), .16, skin, n=7, power=.8))
    P += creature_eye(f'eye{s}', (s * .62, -3.1, 2.12), .27, '#f7d23a', skin, side=s, fwd=(s * .55, -1, .15), angry=32, lid=.1)
    P.append(loft(f'browridge{s}', [(s * .25, -3.45, 2.2), (s * .62, -3.3, 2.46), (s * .95, -2.95, 2.35)], [(.14, .1), (.2, .14), (.1, .07)], skin, 10))
    for k in range(4):                                   # knobby ridge along the snout top
        P.append(blob(f'snoutk{s}{k}', (s * .32, -3.7 - k * .38, 1.88 - k * .13), (.12, .14, .09), skin, segs=10))
# crescent tail tip
P.append(horn('tailA', (0, 5.35, 2.8), (0, 5.0, 3.6), (0, 4.4, 3.9), .3, skin, n=8, power=.9))
P.append(horn('tailB', (0, 5.45, 2.8), (0, 6.0, 3.3), (0, 6.25, 4.0), .3, skin, n=8, power=.9))
# back plates (behind the saddle + tail) and a plate ring around the saddle
P.append(scutes('plates', spine[1:7], [r[1] for r in rad[1:7]], plate, count=9, height=1.0, rows=(-.8, .8), lean=.45))
P.append(scutes('plates_f', spine[0:2], [r[1] for r in rad[0:2]], plate, count=3, height=.45, rows=(0,)))
# stubby clawed legs
legs = []
for s in (1, -1):
    for i, y in enumerate((-1.4, 1.9)):
        J = [(s * 1.3, y, 1.2), (s * 2.3, y - .1, 1.05), (s * 2.6, y - .4, .3)]
        P.append(limb(f'leg{s}{i}', J, [.62, .5, .4], skin))           # one smooth sculpted leg (no sausage segments)
        P.append(bumps(P[-1], 8, .07, skin, seed=i + 7 * (s > 0)))
        P.append(blob(f'foot{s}{i}', (s * 2.65, y - .55, .2), (.5, .55, .22), skin))
        for c in (-1, 0, 1):
            b = Vector((s * 2.65 + c * .25, y - 1.0, .18))
            P.append(horn(f'claw{s}{i}{c}', b, b + Vector((0, -.18, -.02)), b + Vector((c * .05, -.3, -.15)), .1, claw, n=4, sides=6, subdiv=0))
        legs.append((f'L{s}{i}', J[0], J[-1], (i + (s > 0)) % 2))
seg = [(0, -1.55, 1.7), (0, -.2, 1.72), (0, 1.25, 1.66)]; sr = [(1.62, 1.1), (1.72, 1.15), (1.6, 1.08)]
P.append(drape('cloth', seg, [(a * 1.06, b * 1.06) for a, b in sr], cloth, arc=(12, 168), thick=.05))   # white saddle blanket over the back (top + upper flanks only)
for j, y in enumerate((-1.62, 1.32)):                                                                      # leather edging
    P.append(drape(f'trim{j}', [(0, y - .07, 1.7), (0, y + .07, 1.7)], [(1.73 * 1.08, 1.12 * 1.08)] * 2, leath, arc=(10, 170), thick=.06))
P += saddle('saddle', (0, -.1, 2.9), 2.1, 2.0, leath, cloth, roll_mat=plate, girth=(1.68, 1.12, 1.72 - 2.9))

if QUICK:
    preview(os.path.join(OUT, 'CrocMount_quick'), views=((35, 14), (-60, 18)))
    raise SystemExit
croc = finalize(P, 'CrocMount', max_tris=19500)
bake_painted(croc, os.path.join(OUT, 'CrocMount_color.png'), size=2048)
bones = [('Root', (0, 0, 0), (0, 0, 1), None), ('Body', (0, 0, 1.0), (0, 0, 2.5), 'Root'),
         ('Head', (0, -2.4, 1.5), (0, -5.2, 1.0), 'Body'), ('Tail', (0, 3.1, 1.45), (0, 5.4, 2.9), 'Body')]
bones += [(n, h, t, 'Body') for n, h, t, _ in legs]
arm = rig_parts(croc, bones, 'CrocRig', reach={'Body': 1.4})
walk_cycle(arm, [(n, h, g) for n, h, t, g in legs], frames=24, swing=16, lift=12)
for f, d in ((1, -6), (13, 6), (25, -6)):
    key_rot(arm, 'Tail', f, (0, 0, 1), d); key_rot(arm, 'Head', f, (0, 0, 1), -d * .5)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 24
export_fbx([croc, arm], os.path.join(OUT, 'CrocMount.fbx'), anim=True)
bpy.context.scene.frame_set(7)
preview(os.path.join(OUT, 'CrocMount_preview'), target=croc, views=((35, 14), (-60, 18)))
