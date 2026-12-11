# Labelled contact sheet of the join-sweep renders. Usage: python -I join_sweep_sheet.py <out_dir>
import sys, os
from PIL import Image, ImageDraw
d = sys.argv[1]; fs = sorted(f for f in os.listdir(d) if f.endswith(".png") and f[:2].isdigit())
C = 6; T = 300; rows = (len(fs) + C - 1) // C
S = Image.new("RGB", (C * T, rows * (T + 22)), (20, 20, 26)); g = ImageDraw.Draw(S)
for i, f in enumerate(fs):
    x, y = (i % C) * T, (i // C) * (T + 22)
    S.paste(Image.open(os.path.join(d, f)).convert("RGB").resize((T, T)), (x, y + 22)); g.text((x + 4, y + 5), f[:-4], fill=(240, 240, 240))
S.save(os.path.join(d, "sweep_sheet.png")); print("SHEET", len(fs))
