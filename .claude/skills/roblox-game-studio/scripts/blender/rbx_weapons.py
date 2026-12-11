"""RELL Seas-style WEAPONS (round 8): chunky stylized swords and guns with painted metal, built on rbx_creature.loft.

What makes a RELL weapon read (vs a thin grey stick):
  * CHUNKY proportions - blades ~1.5-2x wider and thicker than real ones, big guards, fat grips: it must read at
    Roblox camera distance in a character's hand.
  * FACETED blade (custom cross-section, flat shading) + a BRIGHT EDGE STRIP + dark FULLER -> it catches light.
  * Warm GOLD / brass fittings against cold steel, a WRAPPED grip (crossing strips = diamond pattern), a pommel,
    often a GEM (emissive) - two or three materials max, strong value contrast.
  * Shapes with character: curled crossguard ends, knuckle bow, flared pommel, clipped/curved tips.
Convention: grip centre at the origin, blade along +Z, edge toward +X, flat faces +-Y. Guns: grip down (-Z), barrel
forward along -Y. In Roblox: one MeshPart = Tool.Handle; Tool.Grip = CFrame.new(0, 0, 0) (Blender Z up = Roblox Y up,
so the blade points up out of the R6 right hand); add an Attachment 'Tip' at the blade tip for trails (VFX.trail).
Functions (return lists of objects for finalize()):
  blade(name, length, width, steel, edge_mat, fuller_mat, kind, curve, thick, tip)  faceted blade + edge + fuller
  grip(name, length, r, mat, wrap_mat, turns)                                         wrapped handle (diamond pattern)
  katana(...), cutlass(...), greatsword(...), flintlock(...), dark_blade(...)        complete weapons
  weapon_mats(palette)                                                                RELL default materials
"""
import math
from mathutils import Vector, Matrix
from rbx_blender import painted, blob, prim
from rbx_creature import loft, horn, bez, _ring_frames, _place

# cross-sections (x = thickness axis, y = width axis; edge(s) at y = +1 / -1)
DOUBLE = [(0, 1), (-.55, .45), (-1, .1), (-1, -.1), (-.55, -.45), (0, -1), (.55, -.45), (1, -.1), (1, .1), (.55, .45)]
SINGLE = [(0, 1), (-.45, .45), (-1, -.55), (-.95, -1), (.95, -1), (1, -.55), (.45, .45)]          # edge +y, spine -y

def weapon_mats(p=None):
    """RELL palette: cold bright steel, warm gold, dark leather, cream wrap, red gem. Override any key with p."""
    p = p or {}; tg = p.get('tag', '')
    m = {'steel': painted(p.get('steel_name', 'w_steel'), p.get('steel', '#f2f6fc'), p.get('steel_dark', '#46526a'), mid=p.get('steel_mid', '#8a98b0'),
                          ao=.4, noise=.04, edge=.65, metal=.85, rough=.22, cavity=.35),
         'edge': painted('w_edge' + tg, '#ffffff', '#e6eefc', ao=0, noise=0, emit=.3, metal=.9, rough=.15),
         'fuller': painted('w_fuller' + tg, '#5a6478', '#323a4a', ao=.2, noise=.02, metal=.8, rough=.3),
         'gold': painted('w_gold' + tg, p.get('gold', '#ffdc78'), '#9a6010', mid='#d8962a', ao=.55, noise=.05, edge=.55, metal=.9, rough=.3, cavity=.45),
         'grip': painted('w_grip' + tg, p.get('grip', '#4a2a1c'), '#24120a', ao=.5, noise=.08, lines=.2),
         'wrap': painted('w_wrap' + tg, p.get('wrap', '#efe2c4'), '#b8a27a', ao=.4, noise=.05),
         'wood': painted('w_wood' + tg, '#a4683a', '#5a3218', ao=.55, noise=.12, lines=.3),
         'gem': painted('w_gem' + tg, p.get('gem', '#ff3048'), '#8a0a1a', ao=0, noise=0, emit=1.2, rough=.1),
         'iron': painted('w_iron' + tg, '#8a92a2', '#3a404c', ao=.5, noise=.06, edge=.4, metal=.85, rough=.35)}
    return m

def blade(name, length, width, steel, edge_mat, fuller_mat=None, kind='double', curve=0.0, thick=.09, tip=.22,
          base=0.0, taper=.85, clip=False):
    """Faceted blade from z=base to base+length. curve > 0 bends the tip toward -X (katana/cutlass sweep).
    taper = width at the tip shoulder / width at the base; tip = length fraction of the point; clip = cutlass clip
    point (spine drops near the tip)."""
    n = 14; pts = []; rad = []
    for k in range(n + 1):
        t = k / n; z = base + length * t; x = -curve * length * t * t
        if t < 1 - tip:
            w = width * (1 + (taper - 1) * t / (1 - tip))
        else:
            u = min(1.0, (t - (1 - tip)) / tip); w = width * taper * (1 - u) ** (.75 if not clip else 1.4)
        pts.append(Vector((x, 0, z))); rad.append((thick / 2 * max(.25, w / width), max(w / 2, .004)))
    sh = SINGLE if kind == 'single' else DOUBLE
    if clip:                                                          # drop the spine near the tip
        pts = [p + Vector((0, 0, 0)) for p in pts]
    out = [loft(name, pts, rad, steel, up=(1, 0, 0), subdiv=0, smooth=False, shape=sh)]
    fr = _ring_frames(pts, (1, 0, 0))
    for side in ((1,) if kind == 'single' else (1, -1)):              # bright edge strip(s)
        e = [p + U * r[1] * side * .985 for p, r, (T, S, U) in zip(pts, rad, fr)]
        out.append(loft(f'{name}_edge{side}', e[:-1], [(.012, .012)] * (len(e) - 1), edge_mat, 4, up=(0, 1, 0), subdiv=0))
    if fuller_mat:                                                     # dark fuller on both faces, first 60%
        m = int(n * .6)
        for s in (1, -1):
            off = -.18 if kind == 'single' else 0
            f = [p + S * r[0] * s * .62 + U * r[1] * off for p, r, (T, S, U) in zip(pts[1:m], rad[1:m], fr[1:m])]
            out.append(loft(f'{name}_ful{s}', f, [(.006, width * .09)] * len(f), fuller_mat, 4, up=(1, 0, 0), subdiv=0))
    return out

def grip(name, length, r, mat, wrap_mat=None, turns=5, top=0.0, flare=1.12):
    """Handle from z=top down to z=top-length, with a crossing wrap (two counter helices -> diamond pattern)."""
    pts = [(0, 0, top - length * t) for t in (0, .5, 1)]
    out = [loft(name, pts, [(r * .82, r), (r * .78, r * .95), (r * .82 * flare, r * flare)], mat, 12, up=(1, 0, 0))]
    if wrap_mat:
        for d in (1, -1):
            hel = [(math.sin(a) * r * .88, math.cos(a) * r * 1.04, top - length * (a / (turns * 2 * math.pi)) * .96 - length * .02)
                   for a in [d * 0 + k * (turns * 2 * math.pi) / 60 for k in range(61)]]
            hel = [(h[0] * d, h[1], h[2]) for h in hel]
            out.append(loft(f'{name}_wrap{d}', hel, [(.02, r * .26)] * len(hel), wrap_mat, 4, up=(0, 0, 1), subdiv=0))
    return out

def katana(name='Katana', m=None, length=4.2, width=.36, dark=False):
    m = m or weapon_mats(); o = []
    o += blade(name + '_blade', length, width, m['steel'], m['edge'], None, 'single', curve=.06, thick=.1, tip=.12, base=.45, taper=.85)
    o.append(loft(name + '_habaki', [(0, 0, .38), (0, 0, .58)], [(.08, .22), (.07, .2)], m['gold'], 8, up=(1, 0, 0), subdiv=0))
    o.append(loft(name + '_tsuba', [(0, 0, .3), (0, 0, .38)], [(.42, .5), (.42, .5)], m['iron'], 18, up=(1, 0, 0)))
    o.append(loft(name + '_tsubarim', [(0, 0, .29), (0, 0, .31), (0, 0, .37), (0, 0, .39)], [(.36, .44), (.46, .54), (.46, .54), (.36, .44)], m['gold'], 18, up=(1, 0, 0), subdiv=0))
    o += grip(name + '_grip', 1.5, .16, m['grip'], m['wrap'], turns=6, top=.3, flare=1.0)
    o.append(loft(name + '_kashira', [(0, 0, -1.2), (0, 0, -1.32), (0, 0, -1.36)], [(.15, .19), (.16, .2), (.1, .12)], m['gold'], 12, up=(1, 0, 0)))
    return o

def cutlass(name='Cutlass', m=None, length=3.4, width=.5):
    m = m or weapon_mats(); o = []
    o += blade(name + '_blade', length, width, m['steel'], m['edge'], m['fuller'], 'single', curve=.1, thick=.1, tip=.2, base=.32, taper=1.15, clip=True)
    o.append(loft(name + '_guard', [(-.32, 0, .28), (0, 0, .32), (.42, 0, .26)], [(.09, .11), (.12, .14), (.08, .1)], m['gold'], 10, up=(0, 0, 1)))
    o.append(loft(name + '_shell', [(0, -.02, .2), (0, -.02, .34)], [(.06, .42), (.04, .36)], m['gold'], 12, up=(1, 0, 0)))
    bow = bez((.42, 0, .26), (.75, 0, -.55), (.12, 0, -1.25), 10)       # knuckle bow to the pommel
    o.append(loft(name + '_bow', bow, [.065] * 10, m['gold'], 8))
    o.append(horn(name + '_quill', (-.3, 0, .28), (-.55, 0, .2), (-.6, 0, -.05), .08, m['gold'], n=6))
    o += grip(name + '_grip', 1.2, .15, m['grip'], m['wrap'], turns=5, top=.22)
    o.append(blob(name + '_pommel', (.05, 0, -1.08), (.2, .18, .17), m['gold'], segs=14))
    return o

def greatsword(name='Greatsword', m=None, length=5.2, width=.95):
    m = m or weapon_mats(); o = []
    o += blade(name + '_blade', length, width, m['steel'], m['edge'], m['fuller'], 'double', thick=.16, tip=.16, base=.45, taper=.8)
    o.append(loft(name + '_ricasso', [(0, 0, .4), (0, 0, .75)], [(.12, width * .42), (.1, width * .44)], m['gold'], 10, up=(1, 0, 0), subdiv=0))
    o.append(loft(name + '_cross', [(-1.05, 0, .36), (0, 0, .42), (1.05, 0, .36)], [(.14, .14), (.18, .2), (.14, .14)], m['gold'], 10, up=(0, 0, 1)))
    for s in (1, -1):                                                  # curled guard ends (toward the blade)
        o.append(horn(f'{name}_curl{s}', (s * 1.0, 0, .36), (s * 1.35, 0, .45), (s * 1.25, 0, .85), .15, m['gold'], n=8, power=.7))
    o.append(blob(name + '_gem', (0, -.17, .42), (.15, .08, .17), m['gem'], segs=12))
    o.append(blob(name + '_gem2', (0, .17, .42), (.15, .08, .17), m['gem'], segs=12))
    o += grip(name + '_grip', 1.9, .2, m['grip'], m['wrap'], turns=7, top=.3)
    o.append(blob(name + '_pommel', (0, 0, -1.78), (.3, .26, .3), m['gold'], segs=16))
    o.append(blob(name + '_pgem', (0, -.24, -1.78), (.1, .06, .1), m['gem'], segs=10))
    return o

def dark_blade(name='ShadowBlade', length=4.4, width=.42):
    """Anime 'shadow' katana: black-violet steel with a glowing violet edge (pairs with VFX shadow moves)."""
    m = weapon_mats({'tag': '_dark', 'steel_name': 'w_darksteel', 'steel': '#5a5470', 'steel_dark': '#120e1c', 'steel_mid': '#2a2438', 'wrap': '#6a3cff', 'gem': '#a070ff'})
    m['edge'] = painted('w_dark_edge', '#d8c4ff', '#9a70ff', ao=0, noise=0, emit=2.0)
    return katana(name, m, length, width)

def flintlock(name='Flintlock', m=None, scale=1.0):
    """Pirate flintlock pistol: brass-banded barrel forward (-Y), curved wooden stock down (-Z), lock, hammer,
    trigger guard, brass butt cap. Grip centre at the origin."""
    m = m or weapon_mats(); o = []; s = scale
    o.append(loft(name + '_barrel', [(0, -.1 * s, .38 * s), (0, -2.4 * s, .42 * s)], [.15 * s, .13 * s], m['iron'], 14, subdiv=0))   # 2 rings: no subsurf (it would pinch into a spindle)
    o.append(loft(name + '_muzzle', [(0, -2.35 * s, .42 * s), (0, -2.5 * s, .42 * s)], [.18 * s, .18 * s], m['gold'], 12, subdiv=0))
    for y in (-.7, -1.5):
        o.append(loft(f'{name}_band{y}', [(0, y * s, .4 * s), (0, (y - .1) * s, .4 * s)], [.17 * s, .17 * s], m['gold'], 12, subdiv=0))
    stock = [(0, -1.9 * s, .3 * s), (0, -.4 * s, .3 * s), (0, .05 * s, .15 * s), (0, .3 * s, -.5 * s), (0, .55 * s, -1.05 * s)]
    o.append(loft(name + '_stock', stock, [(.13 * s, .1 * s), (.16 * s, .16 * s), (.18 * s, .22 * s), (.2 * s, .25 * s), (.24 * s, .3 * s)], m['wood'], 12))
    o.append(blob(name + '_cap', (0, .6 * s, -1.15 * s), (.26 * s, .32 * s, .14 * s), m['gold'], rot=(-25, 0, 0), segs=14))
    o.append(prim('cube', name + '_lock', (.17 * s, -.25 * s, .32 * s), (.03 * s, .32 * s, .12 * s), m['gold'], bevel=.02 * s))
    o.append(horn(name + '_hammer', (.2 * s, -.05 * s, .38 * s), (.22 * s, .1 * s, .7 * s), (.2 * s, -.12 * s, .85 * s), .07 * s, m['iron'], n=6))
    o.append(loft(name + '_tguard', bez((0, -.6 * s, .2 * s), (0, -.35 * s, -.35 * s), (0, .05 * s, .05 * s), 8), [.035 * s] * 8, m['gold'], 6))
    o.append(horn(name + '_trigger', (0, -.3 * s, .18 * s), (0, -.32 * s, -.05 * s), (0, -.22 * s, -.15 * s), .04 * s, m['iron'], n=5))
    return o
