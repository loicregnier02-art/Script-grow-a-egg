# Alpha copy of the clothing sheet for ragged pieces (cape, tasset skirt): RGB = the padded sheet, alpha = 0 where
# the unpadded sheet is background (black connected to the image border, as in the skill's pad_sheet.py), else 1.
# Usage: python -I make_alpha_sheet.py <project>/references/clothing-sheet.png  -> clothing-sheet-alpha.png
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
src = sys.argv[1]
a = np.asarray(Image.open(src).convert("RGB"))
lab, n = ndimage.label(a.max(2) < 28)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bg = ndimage.binary_dilation(np.isin(lab, list(border)), iterations=1)
rgb = np.asarray(Image.open(src.replace(".png", "-padded.png")).convert("RGB"))
out = np.dstack([rgb, np.where(bg, 0, 255).astype(np.uint8)])
Image.fromarray(out, "RGBA").save(src.replace(".png", "-alpha.png")); print("ALPHA", round(1 - bg.mean(), 3), "opaque")
