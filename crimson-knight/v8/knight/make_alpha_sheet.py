# Alpha copy of the padded sheet for ragged pieces (torn cowl, cape hem, pauldron tops): alpha = filled panel mask
# of the unpadded sheet (black background -> 0, enclosed dark interiors kept), grown 1 px. Needs numpy, scipy, PIL.
# Usage: python make_alpha_sheet.py <clothing-sheet.png> <clothing-sheet-padded.png> <out.png>
import sys, numpy as np
from PIL import Image
from scipy import ndimage
raw = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
pad = Image.open(sys.argv[2]).convert("RGB")
mask = raw.max(2) > 28
mask = ndimage.binary_fill_holes(ndimage.binary_closing(mask, iterations=1))
mask = ndimage.binary_dilation(mask, iterations=1)
out = pad.copy(); out.putalpha(Image.fromarray((mask * 255).astype(np.uint8)).resize(pad.size))
out.save(sys.argv[3]); print("alpha sheet", sys.argv[3], round(mask.mean(), 3))
