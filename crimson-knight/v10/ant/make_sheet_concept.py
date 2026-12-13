# Clothing sheet cut out of the user's character sheet (references/character-sheet.png): the front, side and back
# views are cut into body-part panels (Ominia panel projection, one panel per face direction), cleaned and packed into
# one image, references/clothing-sheet-v5.png, with the panel boxes written to references/clothing-sheet-v5.json.
# Cleaning: the light background and the lilac wings drawn over the body are not chitin. Those pixels are filled from
# the nearest chitin pixel (the real wings are modelled in 3D on top). The red glints on the arms are kept.
# Usage: python -I make_sheet_concept.py <project dir>
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage

D = sys.argv[1].rstrip("/") + "/"
src = Image.open(D + "references/character-sheet.png").convert("RGB")
# (x0, y0, x1, y1) in the character sheet. "R"/"L" = the character's right/left (R = -X, L = +X).
CROP = {
    "torso_front": (182, 160, 372, 375), "torso_back": (757, 165, 920, 375),
    "arm_front_R": (82, 168, 182, 375), "arm_front_L": (372, 168, 468, 375),
    "arm_back_L": (682, 170, 757, 372), "arm_back_R": (920, 170, 996, 372),
    "arm_side": (505, 170, 622, 375),
    "leg_front_R": (155, 375, 275, 650), "leg_front_L": (275, 375, 392, 650),
    "leg_back_L": (738, 375, 840, 650), "leg_back_R": (840, 375, 944, 650),
    "leg_side": (510, 375, 622, 650),
}
SIZE = {"torso": (380, 420), "arm": (200, 420), "leg": (220, 540)}
PAD = 16

def clean(a):
    a = a.astype(np.int16); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hi = a.max(2)
    red = (r > g + 50) & (r > b + 30)
    bad = (hi > 150) & ~red                                     # background, white rim of the drawing (chitin lights stay < 140)
    bad |= (b > r + 26) & (hi > 90)                             # lilac wing over the body (chitin lights: b - r ~ 17)
    bad = ndimage.binary_dilation(bad, iterations=2)
    if bad.all(): return a.astype(np.uint8)
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    return a[idx[0], idx[1]].astype(np.uint8)

tiles = {k: Image.fromarray(clean(np.asarray(src.crop(b)))).resize(SIZE[k.split("_")[0]], Image.LANCZOS) for k, b in CROP.items()}
rows = [["torso_front", "torso_back", "arm_front_R", "arm_front_L", "arm_back_L", "arm_back_R", "arm_side"],
        ["leg_front_R", "leg_front_L", "leg_back_L", "leg_back_R", "leg_side"]]
W = max(sum(tiles[k].width + PAD for k in r) for r in rows) + PAD
H = sum(max(tiles[k].height for k in r) + PAD for r in rows) + PAD
sheet = Image.new("RGB", (W, H), (0, 0, 0)); PNL = {}; y = PAD
for r in rows:
    x = PAD
    for k in r:
        t = tiles[k]; sheet.paste(t, (x, y)); PNL[k] = (x, y, x + t.width, y + t.height); x += t.width + PAD
    y += max(tiles[k].height for k in r) + PAD
# pad: bleed each tile's edge into the black gutters so mip/linear sampling never pulls black in
a = np.asarray(sheet).astype(np.int16); bg = a.max(2) == 0
idx = ndimage.distance_transform_edt(bg, return_distances=False, return_indices=True)
Image.fromarray(a[idx[0], idx[1]].astype(np.uint8)).save(D + "references/clothing-sheet-v5.png")
json.dump({"size": [W, H], "panels": PNL}, open(D + "references/clothing-sheet-v5.json", "w"), indent=1)
print("SHEET", W, H, len(PNL), "panels")
