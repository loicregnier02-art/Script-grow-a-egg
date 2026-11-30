"""Renders the model sheets (fiches personnages) to docs/."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from anim.core import *
from anim.rig import P, draw_character, portrait
from anim.characters import CAST

def sheet(out):
    surf = skia.Surface(W, H); cv = surf.getCanvas()
    cv.clear(C("#E9E4DC"))
    xs = [230, 600, 960, 1310, 1660]
    for x, (k, spec) in zip(xs, CAST.items()):
        if k == "miguel":
            portrait(cv, spec, x, 330, 95, 180, eye=1)
        else:
            draw_character(cv, spec, P(x=x, y=700, s=1.25, uaB=-20, faB=30, uaF=20, faF=35, ua2B=-35, fa2B=40, ua2F=40, fa2F=35,
                                       thB=-10, shB=-4, thF=14, shF=-10))
            portrait(cv, spec, x, 900, 70, 180)
        draw_text(cv, spec["name"].upper(), x, 1060, 34, INK)
    img = surf.makeImageSnapshot(); img.save(out, skia.kPNG)

if __name__ == "__main__":
    sheet(sys.argv[1])
