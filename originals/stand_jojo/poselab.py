"""banc d'essai : rend un personnage seul (face) pour plusieurs variantes de pose -> une planche."""
import json, sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, 'afs')
import rig, ink, compose
def lab(charfile, variants, out, yaw=0, pitch=0, scale=46, size=(300, 520), cy=210):
    ch = rig.load_character(charfile)
    tiles = []
    for name, pose in variants:
        cam = rig.Camera(yaw=yaw, pitch=pitch, scale=scale, center=(size[0] / 2, cy))
        dr = rig.render_character(ch, pose, cam, [-0.6, -0.8], size[0], size[1], ss=1, expr=pose.get("expr"))
        im = ink.to_image(compose.final_layer(dr), bg=(235, 235, 240))
        ink.hand_text(im, (8, 8), name, 16)
        tiles.append(im.convert("RGB"))
    W = Image.new("RGB", (size[0] * len(tiles), size[1]), "white")
    for i, t in enumerate(tiles): W.paste(t, (i * size[0], 0))
    W.save(out)
if __name__ == "__main__":
    V = json.loads(sys.argv[2]); lab(sys.argv[1], V, sys.argv[3], yaw=float(sys.argv[4]) if len(sys.argv) > 4 else 0)
