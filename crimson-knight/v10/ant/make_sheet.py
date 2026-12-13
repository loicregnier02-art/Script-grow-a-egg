# Clothing sheet for the Fourmi d'ombre, Ominia layout, painted by code (no image-generation credits left, and the
# skill's ChatGPT step needs a signed-in browser this session does not have). Same panel boxes as the v10 knight sheet
# (knight/build_knight.py PNL), so the skill's panel-by-panel projection maps it unchanged:
#   arm_A / arm_B (sleeves), cuir_front / cuir_back (jacket), leg_front/back/side x2 (trousers), belt (waist band).
# Style: black chitin in anime cel tones (flat fills, hard purple-grey light on the upper-left edges, ink outlines),
# as in the reference (references/character-photo.jpg).
# Usage: python -I make_sheet.py <out.png>
import sys, math, random
from PIL import Image, ImageDraw

W, H = 1264, 848
PNL = {
    "arm_A": (6, 10, 123, 393), "cuir_front": (129, 12, 419, 393), "cuir_back": (438, 12, 755, 391), "arm_B": (763, 11, 894, 393),
    "belt": (955, 18, 1225, 60),
    "leg_side_A": (2, 405, 118, 838), "leg_front_R": (137, 404, 257, 836), "leg_front_L": (290, 404, 410, 836),
    "leg_back_L": (445, 405, 575, 838), "leg_back_R": (623, 405, 757, 837), "leg_side_B": (775, 405, 891, 838),
}
C = dict(ink=(6, 5, 11), shadow=(14, 13, 24), base=(24, 23, 39), mid=(40, 39, 64), light=(70, 68, 104), hi=(132, 128, 178),
         seam=(9, 8, 16), red=(150, 22, 40), red_hi=(255, 96, 110))
img = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(img)
rnd = random.Random(4)

def P(name, u, v):
    """panel coordinate: u 0..1 left->right, v 0..1 bottom->top (as the build maps it)."""
    x0, y0, x1, y1 = PNL[name]; return (x0 + u * (x1 - x0), y1 - v * (y1 - y0))

def poly(name, pts, fill, outline=C["ink"], w=3):
    q = [P(name, u, v) for u, v in pts]; d.polygon(q, fill=fill)
    if outline: d.line(q + [q[0]], fill=outline, width=w, joint="curve")

def stroke(name, pts, col, w):
    d.line([P(name, u, v) for u, v in pts], fill=col, width=w, joint="curve")

def plate(name, u0, u1, v0, v1, fill=None, bulge=0.04, light_side="L", hi=True):
    """a chitin plate: rounded-ish hexagon, lit top edge + one lit side, dark lower edge."""
    fill = fill or C["mid"]; um = (u0 + u1) / 2
    pts = [(u0, v0 + .25 * (v1 - v0)), (u0 + .08 * (u1 - u0), v1 - .1 * (v1 - v0)), (um, v1 + bulge * (v1 - v0)),
           (u1 - .08 * (u1 - u0), v1 - .1 * (v1 - v0)), (u1, v0 + .25 * (v1 - v0)), (um, v0 - bulge * (v1 - v0))]
    poly(name, pts, fill)
    # dark under-edge (thickness of the plate) and the hard highlight on the top edge
    stroke(name, [pts[0], pts[5], pts[4]], C["shadow"], 5)
    if hi:
        a, b = (pts[1], pts[2]) if light_side == "L" else (pts[2], pts[3])
        stroke(name, [(a[0] + .02 * (b[0] - a[0]), a[1] - .012), (b[0], b[1] - .012)], C["hi"], 3)
        side = (pts[0], pts[1]) if light_side == "L" else (pts[4], pts[3])
        stroke(name, [(side[0][0] + (.03 if light_side == "L" else -.03), side[0][1] + .01), (side[1][0] + (.03 if light_side == "L" else -.03), side[1][1] - .01)], C["light"], 3)

def fill_panel(name, col):
    x0, y0, x1, y1 = PNL[name]; d.rectangle((x0, y0, x1, y1), fill=col)

def side_shade(name, k=0.14, right=True, left=True):
    """flat cel shadow bands on the panel's sides: reads as a rounder, thinner body."""
    if left: poly(name, [(0, 0), (k, 0), (k * .7, 1), (0, 1)], C["shadow"], None)
    if right: poly(name, [(1 - k, 0), (1, 0), (1, 1), (1 - k * .7, 1)], C["shadow"], None)

def cracks(name, n, v0=0.0, v1=1.0):
    return                                                      # v2: hairline cracks read as noise on the model
    for _ in range(n):
        u = rnd.uniform(.15, .85); v = rnd.uniform(v0, v1); pts = [(u, v)]
        for _ in range(3): u += rnd.uniform(-.06, .06); v += rnd.uniform(-.05, .02); pts.append((u, v))
        stroke(name, pts, C["seam"], 2)

# ---------------------------------------------------------------- jacket front: pecs, sternum keel, abs, thin waist
n = "cuir_front"; fill_panel(n, C["base"])
poly(n, [(0, 0), (1, 0), (1, .14), (0, .14)], C["shadow"], None)                       # under-layer at the hem (under the waist band)
side_shade(n, .18)
poly(n, [(.18, .14), (.3, .5), (.18, .62), (.04, .62), (.04, .14)], C["shadow"], None)  # waist pinch shadows
poly(n, [(.82, .14), (.7, .5), (.82, .62), (.96, .62), (.96, .14)], C["shadow"], None)
poly(n, [(.3, 1), (.5, .86), (.7, 1)], C["ink"], None)                                 # collar V
for sg in (-1, 1):                                                                      # pecs: big plates, lit from the upper left
    u0, u1 = (.1, .49) if sg < 0 else (.51, .9)
    pts = [(.1, .74), (.14, .9), (.45, .92), (.49, .8), (.43, .64), (.18, .62)]
    if sg > 0: pts = [(1 - u, v) for u, v in pts]                                       # mirror of the left pec
    poly(n, pts, C["mid"])
    if sg < 0:
        stroke(n, [(u0 + .05, .885), (u1 - .06, .905)], C["hi"], 4); stroke(n, [(u0 + .025, .76), (u0 + .05, .88)], C["light"], 3)
    else:
        stroke(n, [(u0 + .07, .9), (u1 - .08, .885)], C["light"], 3)
    stroke(n, [(u0 + .1, .64), (u1 - .08, .65)] if sg < 0 else [(u0 + .08, .65), (u1 - .1, .64)], C["shadow"], 5)
stroke(n, [(.5, .86), (.5, .2)], C["ink"], 4)                                           # sternum / ab line
stroke(n, [(.485, .84), (.485, .62)], C["light"], 2)
for i, v in enumerate((.47, .35, .23)):                                                 # 3 rows of ab plates
    for sg in (-1, 1):
        u0, u1 = (.31, .48) if sg < 0 else (.52, .69)
        plate(n, u0, u1, v - .08, v + .045, C["mid"] if i else C["light"], .06, "L" if sg < 0 else "R", hi=(sg < 0 or i == 0))
for sg in (-1, 1):                                                                      # rib ridges under the pecs, curving round the side
    for k, v in enumerate((.56, .5)):
        a = (.2, v + .02) if sg < 0 else (.8, v + .02); b = (.3, v - .03) if sg < 0 else (.7, v - .03)
        stroke(n, [a, b], C["light"] if sg < 0 else C["mid"], 3)
cracks(n, 10, .2, .85)

# ---------------------------------------------------------------- jacket back: shoulder blades, segmented spine
n = "cuir_back"; fill_panel(n, C["base"]); side_shade(n, .16)
poly(n, [(0, 0), (1, 0), (1, .14), (0, .14)], C["shadow"], None)
for sg in (-1, 1):
    u0, u1 = (.1, .46) if sg < 0 else (.54, .9)
    plate(n, u0, u1, .6, .9, C["mid"], .05, "L" if sg < 0 else "R", hi=sg < 0)
for i in range(7):                                                                      # spine segments
    v = .18 + i * .1
    plate(n, .42, .58, v, v + .08, C["mid"] if i % 2 else C["base"], .1, "L")
for v in (.5, .4, .3):
    for sg in (-1, 1):
        stroke(n, [(.4 if sg < 0 else .6, v), (.2 if sg < 0 else .8, v - .05)], C["seam"], 3)
cracks(n, 8, .2, .85)

# ---------------------------------------------------------------- sleeves: segmented arm plates; the panel wraps the arm
def sleeve(n, outer_left):
    fill_panel(n, C["base"])
    side_shade(n, .16, right=outer_left, left=not outer_left)
    poly(n, [(0, .46), (1, .46), (1, .53), (0, .53)], C["shadow"])                     # elbow joint
    for i, (v0, v1) in enumerate(((.02, .17), (.15, .31), (.29, .46))):                 # forearm bands, overlapping downward
        plate(n, .08, .92, v0, v1, C["mid"] if i % 2 == 0 else C["base"], .05, "L" if outer_left else "R")
    for i, (v0, v1) in enumerate(((.55, .72), (.7, .86), (.84, .99))):                  # upper-arm bands
        plate(n, .1, .9, v0, v1, C["mid"] if i % 2 == 0 else C["base"], .04, "L" if outer_left else "R")
    uo = .12 if outer_left else .88
    stroke(n, [(uo, .05), (uo + (.04 if outer_left else -.04), .44)], C["hi"], 3)        # long rim streak down the outer forearm
    cracks(n, 5, .05, .95)
sleeve("arm_A", outer_left=True)        # right arm (-X): its outer side is the panel's left
sleeve("arm_B", outer_left=False)

# ---------------------------------------------------------------- legs: thigh plate, knee cap, keeled shin, calf segments
def leg_front(n):
    fill_panel(n, C["base"]); side_shade(n, .2)
    plate(n, .12, .88, .62, .97, C["mid"], .03, "L")                                    # thigh plate
    poly(n, [(.5, .6), (.82, .5), (.5, .38), (.18, .5)], C["mid"])                      # knee diamond
    stroke(n, [(.2, .5), (.5, .595)], C["hi"], 3)
    poly(n, [(.5, .36), (.64, .2), (.58, .03), (.42, .03), (.36, .2)], C["mid"])         # shin keel
    stroke(n, [(.48, .34), (.38, .2), (.44, .05)], C["hi"], 3)
    for v in (.27, .15): stroke(n, [(.22, v), (.36, v + .02)], C["seam"], 3); stroke(n, [(.64, v + .02), (.78, v)], C["seam"], 3)
    cracks(n, 4, .05, .95)
def leg_back(n):
    fill_panel(n, C["base"]); side_shade(n, .2)
    for i, (v0, v1) in enumerate(((.66, .97), (.4, .6), (.22, .4), (.04, .22))):
        plate(n, .14, .86, v0, v1, C["base"] if i % 2 else C["mid"], .05, "L", hi=i == 0)
    cracks(n, 4, .05, .95)
def leg_side(n, light):
    fill_panel(n, C["base"]); side_shade(n, .15)
    plate(n, .1, .9, .62, .97, C["mid"], .04, "L" if light else "R", hi=light)
    poly(n, [(.2, .55), (.8, .55), (.75, .42), (.25, .42)], C["shadow"])
    plate(n, .15, .85, .05, .38, C["mid"], .04, "L" if light else "R", hi=light)
    cracks(n, 4, .05, .95)
leg_front("leg_front_R"); leg_front("leg_front_L"); leg_back("leg_back_L"); leg_back("leg_back_R")
leg_side("leg_side_A", True); leg_side("leg_side_B", False)

# ---------------------------------------------------------------- waist band: segmented ring
n = "belt"; fill_panel(n, C["shadow"])
for i in range(12):
    u = i / 12; plate(n, u + .005, u + 1 / 12 - .005, .12, .88, C["mid"] if i % 2 else C["base"], .0, "L", hi=False)
    stroke(n, [(u + .01, .78), (u + .07, .8)], C["light"], 2)

img.save(sys.argv[1]); print("SHEET", sys.argv[1], img.size)
