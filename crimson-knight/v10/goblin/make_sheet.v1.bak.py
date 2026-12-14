# Sheet for the goblin shaman (references/character-photo.jpg), Ominia panel layout, painted by code (no
# image-generation credits left; the skill's ChatGPT step needs a signed-in browser this session does not have).
# Panels: bare green torso front / back, arm (wrist wraps + a fang strap), leg front / back / side (shin wraps),
# mantle cloth (zigzag band at the hem), loincloth, and the face decal (grin full of sharp teeth; the skull mask
# covers the rest of the face). Anime cel style: flat fills, a lit tone on the upper left, a shadow tone, ink lines.
# Each body panel maps a shell's full height: v 0 = bottom of the piece, v 1 = top (see build_goblin.py).
# Usage: python -I make_sheet.py <project dir>  ->  references/clothing-sheet.png + .json, references/face.png
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

D = sys.argv[1].rstrip("/") + "/"
C = dict(skin=(90, 168, 78), skin_lt=(130, 196, 110), skin_sh=(60, 122, 58), skin_dk=(36, 80, 42), ink=(20, 42, 22),
         wrap=(122, 104, 78), wrap_sh=(80, 66, 48), wrap_lt=(160, 142, 112),
         cloth=(74, 68, 48), cloth_sh=(51, 46, 32), cloth_lt=(102, 96, 74), band=(138, 126, 102), band_dk=(58, 52, 38),
         band_lt=(176, 164, 138), strap=(40, 36, 30), fang=(236, 238, 222))
SIZE = {"torso_front": (420, 440), "torso_back": (420, 440), "arm": (220, 440), "leg_front": (200, 440),
        "leg_back": (200, 440), "leg_side": (200, 440), "mantle": (640, 200), "loin": (220, 400)}
PAD = 16
rows = [["torso_front", "torso_back", "arm", "leg_front", "leg_back", "leg_side"], ["mantle", "loin"]]
W = max(sum(SIZE[k][0] + PAD for k in r) for r in rows) + PAD
H = sum(max(SIZE[k][1] for k in r) + PAD for r in rows) + PAD
img = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(img); PNL = {}; y = PAD
for r in rows:
    x = PAD
    for k in r: PNL[k] = (x, y, x + SIZE[k][0], y + SIZE[k][1]); x += SIZE[k][0] + PAD
    y += max(SIZE[k][1] for k in r) + PAD

def P(n, u, v):
    x0, y0, x1, y1 = PNL[n]; return (x0 + u * (x1 - x0), y1 - v * (y1 - y0))
def poly(n, pts, fill, line=C["ink"], w=3):
    q = [P(n, u, v) for u, v in pts]; d.polygon(q, fill=fill)
    if line: d.line(q + [q[0]], fill=line, width=w, joint="curve")
def stroke(n, pts, col=C["ink"], w=3): d.line([P(n, u, v) for u, v in pts], fill=col, width=w, joint="curve")
def base(n, col, sh, shade=.14):
    x0, y0, x1, y1 = PNL[n]; d.rectangle((x0, y0, x1, y1), fill=col)
    if shade: poly(n, [(1 - shade, 0), (1, 0), (1, 1), (1 - shade * .8, 1)], sh, None)
def wraps(n, v0, v1, k=4):
    """bandage turns between v0 and v1, slanted, overlapping"""
    for i in range(k):
        a = v0 + (v1 - v0) * i / k; b = a + (v1 - v0) / k * 1.15
        poly(n, [(0, a), (1, a + .03), (1, b + .03), (0, b)], C["wrap"])
        stroke(n, [(0, b - .006), (1, b + .024)], C["wrap_lt"], 3); stroke(n, [(.75, a + .02), (1, a + .03)], C["wrap_sh"], 4)

# ---------------------------------------------------------------- bare torso (the mantle covers the top, the belt the bottom)
n = "torso_front"; base(n, C["skin"], C["skin_sh"])
for s in (-1, 1):                                                  # pecs, ribs, abs (wiry goblin)
    m = (lambda u: u) if s < 0 else (lambda u: 1 - u)
    poly(n, [(m(.14), .74), (m(.2), .84), (m(.48), .84), (m(.49), .66), (m(.3), .6)], C["skin_lt"] if s < 0 else C["skin"])
    stroke(n, [(m(.3), .6), (m(.49), .66)], C["skin_dk"], 4)
    for k, v in enumerate((.52, .45, .38)): stroke(n, [(m(.1), v + .04), (m(.22), v)], C["skin_sh"], 3)
for v in (.53, .43, .33): stroke(n, [(.38, v), (.62, v)], C["skin_sh"], 3)
stroke(n, [(.5, .66), (.5, .22)], C["skin_dk"], 3)
stroke(n, [(.06, .9), (.05, .4)], C["skin_lt"], 3)
n = "torso_back"; base(n, C["skin"], C["skin_sh"])
for s in (-1, 1):
    m = (lambda u: u) if s < 0 else (lambda u: 1 - u)
    stroke(n, [(m(.14), .8), (m(.32), .64), (m(.44), .7)], C["skin_dk"], 3)
stroke(n, [(.5, .9), (.5, .2)], C["skin_sh"], 4)

# ---------------------------------------------------------------- arm: wrist wraps, a strap with fangs on the upper arm
n = "arm"; base(n, C["skin"], C["skin_sh"], .2)
wraps(n, .0, .36, 5)
poly(n, [(0, .74), (1, .76), (1, .84), (0, .82)], C["strap"])
for u in (.15, .45, .75):
    poly(n, [(u, .83), (u + .12, .83), (u + .06, .66)], C["fang"], C["ink"], 2)
stroke(n, [(.1, .96), (.08, .5)], C["skin_lt"], 3); stroke(n, [(.25, .52), (.55, .54)], C["skin_sh"], 3)

# ---------------------------------------------------------------- legs: shin wraps, knees
for n in ("leg_front", "leg_back", "leg_side"):
    base(n, C["skin"], C["skin_sh"], .18); wraps(n, .04, .4, 5)
stroke("leg_front", [(.3, .56), (.5, .52), (.7, .56)], C["skin_dk"], 3); stroke("leg_front", [(.1, .95), (.08, .6)], C["skin_lt"], 3)
stroke("leg_back", [(.25, .6), (.75, .6)], C["skin_sh"], 3)

# ---------------------------------------------------------------- mantle cloth: u around, v 0 = hem; zigzag band at the hem
n = "mantle"; base(n, C["cloth"], C["cloth_sh"], 0)
for u in np.linspace(.03, .97, 14): stroke(n, [(u, 1), (u + .02, .45)], C["cloth_sh"], 4)     # hanging folds
poly(n, [(0, 0), (1, 0), (1, .36), (0, .36)], C["band"], None)
stroke(n, [(0, .36), (1, .36)], C["band_dk"], 4); stroke(n, [(0, .03), (1, .03)], C["band_dk"], 4)
for row, (va, vb) in enumerate(((.1, .2), (.2, .3))):                                        # two zigzag rows
    pts = [(i / 40, va if i % 2 == 0 else vb) for i in range(41)]
    stroke(n, pts, C["band_dk"], 4)
for i in range(20): poly(n, [(i / 20 + .01, .32), (i / 20 + .035, .34), (i / 20 + .06, .32)], C["band_lt"], None)

# ---------------------------------------------------------------- loincloth panel
n = "loin"; base(n, C["cloth"], C["cloth_sh"], .2)
stroke(n, [(.5, 1), (.5, .05)], C["cloth_sh"], 3); stroke(n, [(.2, .95), (.24, .1)], C["cloth_lt"], 3)
poly(n, [(0, .78), (1, .78), (1, .86), (0, .86)], C["band"], None)
for i in range(10): stroke(n, [(i / 10, .79), (i / 10 + .05, .85), (i / 10 + .1, .79)], C["band_dk"], 3)

a = np.asarray(img).astype(np.int16); bg = np.ones(a.shape[:2], bool)
for x0, y0, x1, y1 in PNL.values(): bg[y0:y1, x0:x1] = False
idx = ndimage.distance_transform_edt(bg, return_distances=False, return_indices=True)
Image.fromarray(a[idx[0], idx[1]].astype(np.uint8)).save(D + "references/clothing-sheet.png")
json.dump({"size": [W, H], "panels": PNL}, open(D + "references/clothing-sheet.json", "w"), indent=1)

# ---------------------------------------------------------------- face decal (R6 head front, x -0.6..0.6, z 1.9..3.1)
S = 1024; f = Image.new("RGBA", (S, S), (0, 0, 0, 0)); g = ImageDraw.Draw(f)
def F(x, z): return ((x + .6) / 1.2 * S, (1 - (z - 1.9) / 1.2) * S)
lip = [F(-.46, 2.3), F(-.2, 2.2), F(0, 2.18), F(.24, 2.2), F(.5, 2.32), F(.4, 2.1), F(.15, 1.99), F(-.12, 1.99), F(-.36, 2.1)]
g.polygon(lip, fill=(30, 12, 14, 255)); g.line(lip + [lip[0]], fill=(20, 42, 22, 255), width=10, joint="curve")
for i in range(9):                                                 # upper row of sharp teeth
    x = -.4 + .1 * i; z = 2.26 - .035 * abs(i - 4) / 4
    g.polygon([F(x - .045, z), F(x + .045, z + .005), F(x + .005, z - .1)], fill=(238, 240, 224, 255), outline=(60, 70, 60, 255))
for i in range(7):                                                 # lower row
    x = -.3 + .1 * i; z = 2.02 + .03 * abs(i - 3) / 3
    g.polygon([F(x - .045, z), F(x + .045, z), F(x, z + .09)], fill=(222, 226, 208, 255), outline=(60, 70, 60, 255))
for s in (-1, 1):                                                  # grin creases on the cheeks
    g.line([F(s * .5, 2.36), F(s * .56, 2.2), F(s * .5, 2.08)], fill=(36, 80, 42, 255), width=9, joint="curve")
f.save(D + "references/face.png"); print("SHEET", W, H, "+ face")
