# Sheet for the goblin shaman v2 (references/character-photo-2.jpg), Ominia panel layout, painted by code (no
# image-generation credits left; the skill's ChatGPT step needs a signed-in browser this session does not have).
# Panels: bare olive torso front / back (ribs, abs), arm (pinkish wrist wraps), leg front / back / side (grey shin
# wraps between pink cuffs), mantle cloth (shaggy brown), skirt (torn brown-mauve), and the face decal (wide open
# laughing mouth with fangs; the bone mask covers the upper face). Anime cel style: flat fills, a lit tone on the
# upper left, a shadow tone, ink lines. v1 (first picture) is make_sheet.v1.bak.py.
# Each body panel maps a shell's full height: v 0 = bottom of the piece, v 1 = top (see build_goblin.py).
# Usage: python -I make_sheet.py <project dir>  ->  references/clothing-sheet.png + .json, references/face.png
import sys, json, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

D = sys.argv[1].rstrip("/") + "/"
C = dict(skin=(140, 150, 58), skin_lt=(172, 182, 82), skin_sh=(102, 112, 44), skin_dk=(66, 76, 32), ink=(40, 46, 20),
         wrap=(110, 104, 112), wrap_sh=(78, 72, 82), wrap_lt=(146, 140, 148), cuff=(184, 128, 118), cuff_sh=(140, 92, 86),
         cloth=(102, 72, 46), cloth_sh=(74, 52, 36), cloth_lt=(130, 96, 60), skirt=(90, 68, 68), skirt_sh=(62, 46, 48),
         skirt_lt=(116, 92, 88))
SIZE = {"torso_front": (420, 440), "torso_back": (420, 440), "arm": (220, 440), "leg_front": (200, 440),
        "leg_back": (200, 440), "leg_side": (200, 440), "mantle": (640, 200), "skirt": (640, 300)}
PAD = 16; rnd = random.Random(4)
rows = [["torso_front", "torso_back", "arm", "leg_front", "leg_back", "leg_side"], ["mantle", "skirt"]]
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
def wraps(n, v0, v1, k=4, col="wrap"):
    for i in range(k):
        a = v0 + (v1 - v0) * i / k; b = a + (v1 - v0) / k * 1.15
        poly(n, [(0, a), (1, a + .03), (1, b + .03), (0, b)], C[col])
        stroke(n, [(0, b - .006), (1, b + .024)], C[col + "_lt"] if col + "_lt" in C else C["wrap_lt"], 3)
def band(n, v0, v1):
    poly(n, [(0, v0), (1, v0), (1, v1), (0, v1)], C["cuff"]); stroke(n, [(0, v0 + .01), (1, v0 + .01)], C["cuff_sh"], 4)

# ---------------------------------------------------------------- bare wiry torso (mantle covers the top, skirt the bottom)
n = "torso_front"; base(n, C["skin"], C["skin_sh"])
for s in (-1, 1):
    m = (lambda u: u) if s < 0 else (lambda u: 1 - u)
    poly(n, [(m(.14), .74), (m(.2), .84), (m(.48), .84), (m(.49), .68), (m(.3), .62)], C["skin_lt"] if s < 0 else C["skin"])
    stroke(n, [(m(.3), .62), (m(.49), .68)], C["skin_dk"], 4)
    for k, v in enumerate((.56, .5, .44, .38)): stroke(n, [(m(.08), v + .04), (m(.24), v)], C["skin_sh"], 3)   # ribs
for v in (.5, .41, .32): stroke(n, [(.38, v), (.62, v)], C["skin_sh"], 3)
stroke(n, [(.5, .68), (.5, .2)], C["skin_dk"], 3); stroke(n, [(.06, .9), (.05, .4)], C["skin_lt"], 3)
n = "torso_back"; base(n, C["skin"], C["skin_sh"])
for s in (-1, 1):
    m = (lambda u: u) if s < 0 else (lambda u: 1 - u)
    stroke(n, [(m(.14), .8), (m(.32), .64), (m(.44), .7)], C["skin_dk"], 3)
stroke(n, [(.5, .9), (.5, .2)], C["skin_sh"], 4)

# ---------------------------------------------------------------- arm: pinkish wrist wraps
n = "arm"; base(n, C["skin"], C["skin_sh"], .2)
wraps(n, .03, .16, 3, "cuff"); stroke(n, [(.1, .96), (.08, .4)], C["skin_lt"], 3); stroke(n, [(.25, .55), (.55, .57)], C["skin_sh"], 3)

# ---------------------------------------------------------------- legs: grey shin wraps between pink cuffs
for n in ("leg_front", "leg_back", "leg_side"):                # dark grey leggings, pink-brown leg warmers at the shins
    base(n, C["wrap_sh"], (58, 54, 62), .18); wraps(n, .3, .62, 4); band(n, .0, .3); stroke(n, [(0, .29), (1, .3)], C["cuff_sh"], 5)
    for v in (.08, .17, .24): stroke(n, [(0, v), (1, v + .02)], C["cuff_sh"], 3)
stroke("leg_front", [(.3, .74), (.5, .7), (.7, .74)], (58, 54, 62), 3); stroke("leg_front", [(.1, .95), (.08, .65)], C["wrap"], 3)

# ---------------------------------------------------------------- mantle: shaggy brown, hanging tufts (u around, v 0 = hem)
n = "mantle"; base(n, C["cloth"], C["cloth_sh"], 0)
for i in range(70):
    u = rnd.random(); v0 = rnd.uniform(0, .5); v1 = v0 + rnd.uniform(.25, .6)
    stroke(n, [(u, v1), (u + rnd.uniform(-.01, .01), v0)], rnd.choice((C["cloth_sh"], C["cloth_lt"], C["cloth_sh"])), rnd.choice((3, 4, 5)))
# ---------------------------------------------------------------- skirt: torn brown-mauve cloth (u around, v 0 = hem)
n = "skirt"; base(n, C["skirt"], C["skirt_sh"], 0)
for i in range(40):
    u = rnd.random(); stroke(n, [(u, 1), (u + rnd.uniform(-.03, .03), rnd.uniform(0, .5))], rnd.choice((C["skirt_sh"], C["skirt_lt"])), 4)
poly(n, [(0, .86), (1, .86), (1, 1), (0, 1)], C["skirt_sh"], None)                    # rolled top at the waist

a = np.asarray(img).astype(np.int16); bg = np.ones(a.shape[:2], bool)
for x0, y0, x1, y1 in PNL.values(): bg[y0:y1, x0:x1] = False
idx = ndimage.distance_transform_edt(bg, return_distances=False, return_indices=True)
Image.fromarray(a[idx[0], idx[1]].astype(np.uint8)).save(D + "references/clothing-sheet.png")
json.dump({"size": [W, H], "panels": PNL}, open(D + "references/clothing-sheet.json", "w"), indent=1)

# ---------------------------------------------------------------- face decal: wide open laughing mouth with fangs
S = 1024; f = Image.new("RGBA", (S, S), (0, 0, 0, 0)); g = ImageDraw.Draw(f)
def F(x, z): return ((x + .6) / 1.2 * S, (1 - (z - 1.9) / 1.2) * S)
mouth = [F(-.34, 2.36), F(-.12, 2.4), F(.12, 2.4), F(.34, 2.36), F(.3, 2.18), F(.14, 2.04), F(-.14, 2.04), F(-.3, 2.18)]
g.polygon(mouth, fill=(74, 20, 24, 255))
g.polygon([F(-.2, 2.12), F(0, 2.18), F(.2, 2.12), F(.12, 2.05), F(-.12, 2.05)], fill=(200, 106, 120, 255))   # tongue
for x, w, h in ((-.27, .06, .12), (.27, .06, .12), (-.14, .035, .05), (-.05, .035, .05), (.05, .035, .05), (.14, .035, .05)):
    g.polygon([F(x - w, 2.39), F(x + w, 2.39), F(x, 2.39 - h)], fill=(244, 242, 228, 255), outline=(70, 70, 60, 255))   # upper fangs
for x in (-.24, .24):
    g.polygon([F(x - .045, 2.08), F(x + .045, 2.08), F(x, 2.17)], fill=(236, 234, 220, 255), outline=(70, 70, 60, 255))  # lower fangs
g.line(mouth + [mouth[0]], fill=(40, 46, 20, 255), width=10, joint="curve")
for s in (-1, 1): g.line([F(s * .42, 2.4), F(s * .47, 2.22), F(s * .4, 2.06)], fill=(66, 76, 32, 255), width=9, joint="curve")
for sg in (-1, 1):                                                                                  # glowing eyes
    g.polygon([F(sg * .08, 2.66), F(sg * .44, 2.78), F(sg * .42, 2.6), F(sg * .14, 2.54)], fill=(30, 24, 14, 255))
    g.polygon([F(sg * .13, 2.64), F(sg * .38, 2.73), F(sg * .36, 2.62), F(sg * .17, 2.58)], fill=(255, 92, 40, 255))
    g.polygon([F(sg * .2, 2.65), F(sg * .3, 2.68), F(sg * .29, 2.63), F(sg * .21, 2.61)], fill=(255, 214, 120, 255))
    g.line([F(sg * .04, 2.72), F(sg * .46, 2.86)], fill=(40, 46, 20, 255), width=14)                    # brow line
g.polygon([F(-.06, 1.94), F(.06, 1.94), F(0, 1.9)], fill=(66, 76, 32, 255))                                        # chin tip shade
f.save(D + "references/face.png"); print("SHEET", W, H, "+ face")
