# Texture padding: the sheet's black background (connected to the image border) is replaced by the nearest drawn
# pixel, so UV lookups near a panel edge never pick up black. Inner dark details (straps, outlines) are kept.
import sys; sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
from scipy import ndimage
src = sys.argv[1]   # usage: python pad_sheet.py <project>/references/clothing-sheet.png  -> writes clothing-sheet-padded.png next to it
a = np.asarray(Image.open(src).convert("RGB"))
dark = a.max(2) < 28
lab, n = ndimage.label(dark)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bg = np.isin(lab, list(border))
bg = ndimage.binary_dilation(bg, iterations=2)          # also eat the anti-aliased rim
_, (iy, ix) = ndimage.distance_transform_edt(bg, return_indices=True)
out = a[iy, ix]
assert out.shape == a.shape and bg.mean() > 0.2, bg.mean()
Image.fromarray(out).save(src.replace(".png", "-padded.png"))
print("PADDED", round(bg.mean(), 3), "of pixels were background")
