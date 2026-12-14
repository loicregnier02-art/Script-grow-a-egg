# Sheet for the goblin shaman v2 (references/character-photo-2.jpg), Ominia panel layout, painted by code (no
# image-generation credits left; the skill's ChatGPT step needs a signed-in browser this session does not have).
# Panels: bare olive torso front / back (ribs, abs), arm (pinkish wrist wraps), leg front / back / side (grey shin
# wraps between pink cuffs), mantle cloth (shaggy brown), skirt (torn brown-mauve), and the face decal (wide open
# laughing mouth with fangs; the bone mask covers the upper face). Anime cel style: flat fills, a lit tone on the
# upper left, a shadow tone, ink lines. v1 (first picture) is make_sheet.v1.bak.py.
# Each body panel maps a shell's full height: v 0 = bottom of the piece, v 1 = top (see build_goblin.py).
# Usage: python -I make_sheet.py <project dir>  ->  references/clothing-sheet.png + .json, references/face.png
import sys, json, random, math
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

# ---------------------------------------------------------------- lean muscular torso (anime cel: lit planes, shadow shapes, ink)
# torso panel: u 0..1 = x -1..1, v 0 = z -0.1 (under the skirt), v 1 = z 2.05; the mantle hides the shoulders.
def muscle(n, pts, lit=None, sh=None, ink=C["ink"], w=3):
    poly(n, pts, lit or C["skin"], None)
    if ink: stroke(n, pts[:len(pts) // 2 + 2], ink, w)
def mir(pts, s): return [((u if s < 0 else 1 - u), v) for u, v in pts]
n = "torso_front"; base(n, C["skin"], C["skin_sh"], .1)
for s in (-1, 1):
    lt = C["skin_lt"] if s < 0 else C["skin"]                                    # key light from the upper left
    # pectorals: lit plate, deep shadow under the lower edge
    poly(n, mir([(.1, .7), (.16, .66), (.3, .6), (.46, .62), (.49, .68), (.49, .9), (.14, .88)], s), C["skin_dk"], None)
    poly(n, mir([(.12, .74), (.2, .69), (.32, .65), (.47, .67), (.48, .9), (.14, .88)], s), lt, None)
    stroke(n, mir([(.1, .72), (.2, .67), (.32, .62), (.47, .64)], s), C["ink"], 4)
    poly(n, mir([(.3, .84), (.44, .86), (.44, .76), (.34, .72)], s), C["skin_lt"] if s < 0 else C["skin_lt"], None)  # pec highlight
    # serratus notches under the arm, ribs
    for k, v in enumerate((.58, .52, .46)):
        poly(n, mir([(.06, v + .03), (.18, v + .01), (.14, v - .02), (.06, v - .005)], s), C["skin_sh"], None)
        stroke(n, mir([(.06, v + .03), (.18, v + .01)], s), C["skin_dk"], 2)
    # obliques: shadow wedge running to the hip (V-line)
    poly(n, mir([(.04, .44), (.2, .42), (.3, .3), (.38, .12), (.3, .1), (.14, .24), (.04, .3)], s), C["skin_sh"], None)
    stroke(n, mir([(.2, .42), (.28, .3), (.36, .12)], s), C["skin_dk"], 4)
    # abs: three rows of blocks, lit top, shadow bottom
    for r, (v1, v0) in enumerate(((.58, .47), (.46, .35), (.34, .22))):
        x0, x1 = .33 + .015 * r, .485
        poly(n, mir([(x0, v1), (x1, v1), (x1, v0), (x0 + .01, v0)], s), C["skin_sh"], None)
        poly(n, mir([(x0 + .01, v1 - .005), (x1 - .01, v1 - .005), (x1 - .01, v0 + .035), (x0 + .02, v0 + .045)], s), lt, None)
        stroke(n, mir([(x0, v0), (x1, v0)], s), C["skin_dk"], 4)
        stroke(n, mir([(x0, v1), (x0 + .01, v0)], s), C["skin_dk"], 3)
stroke(n, [(.5, .9), (.5, .2)], C["skin_dk"], 4)                                   # sternum / linea alba
poly(n, [(.49, .19), (.51, .19), (.51, .16), (.49, .16)], C["skin_dk"], None)      # navel
stroke(n, [(.06, .92), (.05, .45)], C["skin_lt"], 3)
n = "torso_back"; base(n, C["skin"], C["skin_sh"], .1)
for s in (-1, 1):
    lt = C["skin"] if s < 0 else C["skin_lt"]
    poly(n, mir([(.12, .78), (.3, .66), (.44, .72), (.46, .86), (.2, .88)], s), lt, None)       # shoulder blade
    stroke(n, mir([(.12, .78), (.3, .66), (.44, .72)], s), C["skin_dk"], 3)
    poly(n, mir([(.06, .62), (.3, .58), (.44, .3), (.4, .2), (.2, .3), (.06, .4)], s), C["skin_sh"], None)   # lats
    stroke(n, mir([(.3, .58), (.42, .32)], s), C["skin_dk"], 3)
poly(n, [(.48, .9), (.52, .9), (.52, .18), (.48, .18)], C["skin_dk"], None)          # spine groove

# ---------------------------------------------------------------- arm: deltoid, biceps / triceps, forearm, pinkish wrist wraps
# arm panel: u around the arm, v 0 = hand, v 1 = shoulder (the mantle hides the top)
n = "arm"; base(n, C["skin"], C["skin_sh"], .16)
poly(n, [(.08, .5), (.3, .46), (.6, .48), (.84, .52), (.84, .78), (.5, .82), (.08, .78)], C["skin_dk"], None)   # biceps shadow under
poly(n, [(.1, .56), (.3, .52), (.6, .54), (.8, .58), (.8, .8), (.5, .84), (.1, .8)], C["skin"], None)
poly(n, [(.16, .62), (.36, .6), (.5, .64), (.44, .76), (.2, .76)], C["skin_lt"], None)                             # biceps highlight
stroke(n, [(.08, .54), (.3, .5), (.6, .52), (.84, .56)], C["ink"], 4)
stroke(n, [(.12, .47), (.3, .44)], C["skin_dk"], 3)                                                              # elbow crease
poly(n, [(.1, .2), (.34, .2), (.42, .4), (.14, .42)], C["skin_lt"], None)                                        # forearm
stroke(n, [(.42, .4), (.34, .2)], C["skin_sh"], 4); stroke(n, [(.6, .42), (.66, .2)], C["skin_dk"], 3)
poly(n, [(.1, .9), (.5, .88), (.8, .9), (.8, 1), (.1, 1)], C["skin"], None); stroke(n, [(.1, .89), (.5, .87), (.8, .89)], C["skin_dk"], 3)   # deltoid
wraps(n, .03, .16, 3, "cuff")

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

# ---------------------------------------------------------------- face decal: glowing eyes, tall open laughing mouth
# card on the head front: x -.6..+.6, z 1.9..3.1 (the bone hood frames it from z ~2.0 up, the nose is modelled)
S = 1024; f = Image.new("RGBA", (S, S), (0, 0, 0, 0)); g = ImageDraw.Draw(f)
def F(x, z): return ((x + .6) / 1.2 * S, (1 - (z - 1.9) / 1.2) * S)
def ell(cx, cz, rx, rz, k=28, sq=1.0, top=1.0):
    out = []
    for i in range(k):
        t = 2 * math.pi * i / k; c, sn = math.cos(t), math.sin(t)
        out.append(F(cx + rx * math.copysign(abs(c) ** sq, c), cz + rz * sn * (top if sn > 0 else 1)))
    return out
INK = (34, 40, 16, 255); DK = (62, 72, 28, 255); TOOTH = (246, 244, 232, 255); TL = (120, 118, 104, 255)
# laugh lines and cheek planes (skin shadow) round the mouth
for s in (-1, 1):
    g.polygon([F(s * .1, 2.5), F(s * .4, 2.44), F(s * .46, 2.2), F(s * .36, 2.04), F(s * .34, 2.2), F(s * .3, 2.4)], fill=(108, 120, 46, 255))
    g.line([F(s * .12, 2.5), F(s * .36, 2.44), F(s * .44, 2.22), F(s * .38, 2.04)], fill=DK, width=9, joint="curve")
# mouth: tall oval, gums, teeth, tongue
mouth = ell(0, 2.22, .29, .2, 36, .9, 1.0)
g.polygon(mouth, fill=(88, 22, 30, 255))
g.polygon(ell(0, 2.27, .2, .11, 24), fill=(46, 8, 14, 255))                                  # throat
g.polygon(ell(0, 2.44, .25, .05, 24), fill=(168, 70, 80, 255))                               # upper gum
tongue = ell(0, 2.08, .2, .1, 24, 1.0, .55)
g.polygon(tongue, fill=(214, 108, 126, 255)); g.polygon(ell(-.05, 2.11, .08, .03, 16), fill=(242, 162, 176, 255))
g.line([F(0, 2.13), F(0, 2.05)], fill=(160, 64, 82, 255), width=6)
def tooth(x, z0, w, h, up=False):
    tip = F(x + (.01 if x > 0 else -.01), z0 + (h if up else -h))
    g.polygon([F(x - w, z0), F(x + w, z0), tip], fill=TOOTH, outline=TL)
for x in (-.15, -.09, -.03, .03, .09, .15): tooth(x, 2.41, .028, .05)                  # small upper teeth
for x in (-.12, -.06, 0, .06, .12): tooth(x, 2.035, .026, .04, True)                    # small lower teeth
for s in (-1, 1): tooth(s * .22, 2.4, .045, .15); tooth(s * .2, 2.04, .04, .11, True)  # canines (modelled ones sit on top)
g.line(mouth + [mouth[0]], fill=INK, width=12, joint="curve")
g.line([F(-.18, 1.99), F(0, 1.96), F(.18, 1.99)], fill=DK, width=8, joint="curve")              # lower lip shadow
g.polygon([F(-.12, 1.95), F(.12, 1.95), F(0, 1.9)], fill=DK)                                     # chin
for sg in (-1, 1):                                                                                  # glowing eyes
    g.polygon([F(sg * .08, 2.66), F(sg * .46, 2.8), F(sg * .44, 2.58), F(sg * .14, 2.52)], fill=(30, 24, 14, 255))
    g.polygon([F(sg * .12, 2.64), F(sg * .41, 2.75), F(sg * .39, 2.6), F(sg * .17, 2.56)], fill=(255, 92, 40, 255))
    g.polygon([F(sg * .2, 2.65), F(sg * .32, 2.69), F(sg * .31, 2.62), F(sg * .21, 2.6)], fill=(255, 214, 120, 255))
    g.line([F(sg * .04, 2.72), F(sg * .48, 2.88)], fill=INK, width=16)                               # brow line
    g.line([F(sg * .12, 2.52), F(sg * .4, 2.56)], fill=DK, width=7)                                   # under-eye
f.save(D + "references/face.png"); print("SHEET", W, H, "+ face")
