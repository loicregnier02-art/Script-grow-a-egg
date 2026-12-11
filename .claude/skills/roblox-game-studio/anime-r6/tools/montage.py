import sys
from PIL import Image
pre, out = sys.argv[1], sys.argv[2]
ims = [Image.open(f"{pre}_{n}.png") for n in ("front", "back", "q34", "side")]
W = Image.new("RGB", (sum(i.width for i in ims), ims[0].height))
x = 0
for i in ims: W.paste(i, (x, 0)); x += i.width
W.save(out)
