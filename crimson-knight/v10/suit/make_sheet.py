# Clothing sheet for the suited agent (references/character-photo.jpg), Ominia panel layout, painted by code (no
# image-generation credits left, and the skill's ChatGPT step needs a signed-in browser this session does not have).
# Panels: jacket front / back, sleeve, trousers front / back / side. Anime cel style: flat fills, one shadow tone,
# a light tone on the upper-left edges, dark ink lines. Colours sampled from the photo.
# Each panel maps a shell's full height: v 0 = bottom of the piece, v 1 = top (see build_suit.py).
# Usage: python -I make_sheet.py <project dir>  ->  references/clothing-sheet.png (+ .json panel boxes)
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

D = sys.argv[1].rstrip("/") + "/"
C = dict(suit=(44, 47, 54), shadow=(30, 32, 38), light=(66, 70, 80), ink=(14, 14, 18), shirt=(236, 238, 242),
         shirt_sh=(196, 200, 212), tie=(24, 23, 32), tie_hi=(52, 50, 66), button=(18, 18, 22))
SIZE = {"jacket_front": (420, 520), "jacket_back": (420, 520), "sleeve": (220, 520),
        "pants_front": (200, 520), "pants_back": (200, 520), "pants_side": (200, 520)}
PAD = 16
order = ["jacket_front", "jacket_back", "sleeve", "pants_front", "pants_back", "pants_side"]
W = sum(SIZE[k][0] + PAD for k in order) + PAD; H = max(s[1] for s in SIZE.values()) + 2 * PAD
img = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(img); PNL = {}; x = PAD
for k in order:
    PNL[k] = (x, PAD, x + SIZE[k][0], PAD + SIZE[k][1]); x += SIZE[k][0] + PAD

def P(n, u, v):
    x0, y0, x1, y1 = PNL[n]; return (x0 + u * (x1 - x0), y1 - v * (y1 - y0))
def poly(n, pts, fill, line=C["ink"], w=3):
    q = [P(n, u, v) for u, v in pts]; d.polygon(q, fill=fill)
    if line: d.line(q + [q[0]], fill=line, width=w, joint="curve")
def stroke(n, pts, col=C["ink"], w=3): d.line([P(n, u, v) for u, v in pts], fill=col, width=w, joint="curve")
def dot(n, u, v, r, col):
    cx, cy = P(n, u, v); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
def base(n, col=C["suit"], shade=.12):
    x0, y0, x1, y1 = PNL[n]; d.rectangle((x0, y0, x1, y1), fill=col)
    if shade:                                                 # cel shadow on the right side (key light from the upper left)
        poly(n, [(1 - shade, 0), (1, 0), (1, 1), (1 - shade * .8, 1)], C["shadow"], None)

# ---------------------------------------------------------------- jacket front (shell z -0.48 .. 2.09)
# heights as v: chest V point 1.15 -> .63, top button .75 -> .48, low button .2 -> .27, flap pockets .1 -> .22
n = "jacket_front"; base(n)
poly(n, [(.35, 1), (.65, 1), (.5, .62)], C["shirt"], None)                         # shirt between the lapels
poly(n, [(.5, .62), (.65, 1), (.6, 1), (.5, .7)], C["shirt_sh"], None)            # its shadow side
poly(n, [(.47, .985), (.53, .985), (.535, .93), (.465, .93)], C["tie"])            # tie knot
poly(n, [(.465, .93), (.535, .93), (.552, .7), (.5, .655), (.448, .7)], C["tie"])  # tie blade (into the V)
stroke(n, [(.48, .9), (.47, .72)], C["tie_hi"], 3)
stroke(n, [(.35, .985), (.45, .945), (.47, .985)], C["ink"], 2); stroke(n, [(.65, .985), (.55, .945), (.53, .985)], C["ink"], 2)   # collar points
for s in (-1, 1):                                                                   # notched lapels, a tone lighter
    m = (lambda u: u) if s < 0 else (lambda u: 1 - u)
    poly(n, [(m(.35), 1), (m(.27), .99), (m(.22), .86), (m(.29), .845), (m(.31), .8), (m(.5), .6), (m(.45), .66)],
         C["light"] if s < 0 else C["suit"])
    stroke(n, [(m(.29), .845), (m(.33), .88)], C["ink"], 3)                         # notch
stroke(n, [(.5, .6), (.515, .3), (.53, .12), (.6, .0)], C["ink"], 3)                 # front edge, rounded cutaway at the hem
stroke(n, [(.5, .6), (.49, .3), (.47, .12), (.4, .0)], C["shadow"], 4)
dot(n, .5, .48, 7, C["button"]); dot(n, .508, .3, 7, C["button"])
for u0, u1 in ((.13, .37), (.63, .87)):                                             # flap pockets
    poly(n, [(u0, .25), (u1, .25), (u1 - .01, .205), (u0 + .01, .205)], C["suit"])
    stroke(n, [(u0 + .01, .2), (u1 - .01, .2)], C["shadow"], 4)
stroke(n, [(.66, .76), (.82, .77)], C["ink"], 3); stroke(n, [(.66, .752), (.82, .762)], C["light"], 2)   # breast pocket welt
for u in (.3, .7): stroke(n, [(u, .56), (u + (.01 if u < .5 else -.01), .3)], C["shadow"], 3)            # darts
stroke(n, [(.08, .97), (.05, .6)], C["light"], 3)                                   # lit edge on the left side
stroke(n, [(.24, .55), (.36, .5), (.42, .4)], C["shadow"], 3); stroke(n, [(.76, .55), (.62, .48)], C["shadow"], 3)   # fold drag from the button
poly(n, [(0, 0), (1, 0), (1, .02), (0, .02)], C["shadow"], None)

# ---------------------------------------------------------------- jacket back
n = "jacket_back"; base(n)
poly(n, [(0, .965), (1, .965), (1, 1), (0, 1)], C["shadow"], None)                 # collar band
stroke(n, [(.5, .965), (.5, .2)], C["ink"], 3); stroke(n, [(.5, .2), (.5, 0)], C["ink"], 4)    # centre seam + vent
poly(n, [(.5, .2), (.53, .2), (.53, 0), (.5, 0)], C["shadow"], None)
for s in (-1, 1):
    m = (lambda u: u) if s < 0 else (lambda u: 1 - u)
    stroke(n, [(m(.12), .9), (m(.3), .78), (m(.42), .74)], C["shadow"], 3)          # shoulder-blade folds
    stroke(n, [(m(.2), .5), (m(.24), .3)], C["shadow"], 3)
stroke(n, [(.06, .95), (.05, .6)], C["light"], 3)

# ---------------------------------------------------------------- sleeve (wraps the arm; shirt cuff at the bottom)
n = "sleeve"; base(n, shade=.2)
poly(n, [(0, 0), (1, 0), (1, .07), (0, .07)], C["shirt"], None); stroke(n, [(0, .07), (1, .07)], C["ink"], 3)
stroke(n, [(0, .02), (1, .02)], C["shirt_sh"], 3)
for v in (.48, .53, .58):                                                           # elbow creases
    stroke(n, [(.2, v), (.45, v + .02), (.7, v - .01)], C["shadow"], 3)
stroke(n, [(.1, .95), (.08, .6)], C["light"], 3); stroke(n, [(.1, .45), (.12, .12)], C["light"], 3)
stroke(n, [(.3, .14), (.6, .15)], C["shadow"], 3)

# ---------------------------------------------------------------- trousers (one leg: front / back / side)
for n in ("pants_front", "pants_back", "pants_side"):
    base(n, shade=.18)
    poly(n, [(0, .96), (1, .96), (1, 1), (0, 1)], C["shadow"], None)                # under the jacket hem
    for v in (.05, .1): stroke(n, [(.15, v), (.5, v + .025), (.85, v)], C["shadow"], 3)   # break over the shoe
stroke("pants_front", [(.5, .95), (.5, .14)], C["light"], 3); stroke("pants_front", [(.52, .95), (.52, .14)], C["shadow"], 2)   # crease
stroke("pants_back", [(.5, .95), (.5, .14)], C["shadow"], 2)
stroke("pants_side", [(.5, .97), (.5, .03)], C["ink"], 2)                           # side seam
for v in (.62, .66): stroke("pants_front", [(.3, v), (.5, v - .03), (.7, v)], C["shadow"], 2)   # knee folds

# bleed panel edges into the gutters (no black at seams with linear sampling)
a = np.asarray(img).astype(np.int16); bg = np.zeros(a.shape[:2], bool); bg[:] = True
for x0, y0, x1, y1 in PNL.values(): bg[y0:y1, x0:x1] = False
idx = ndimage.distance_transform_edt(bg, return_distances=False, return_indices=True)
Image.fromarray(a[idx[0], idx[1]].astype(np.uint8)).save(D + "references/clothing-sheet.png")
json.dump({"size": [W, H], "panels": PNL}, open(D + "references/clothing-sheet.json", "w"), indent=1)
print("SHEET", W, H)
