import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars import SPEC_REN, SPEC_CURSE
from anim.core import *
from anim.rig import P, draw_character, portrait

surf = skia.Surface(W, H); cv = surf.getCanvas(); cv.clear(C("#E6E1D8"))
draw_character(cv, SPEC_REN, P(x=330, y=640, s=1.25, uaB=-25, faB=30, uaF=25, faF=40, thB=-10, shB=-4, thF=14, shF=-10, fistF=0, wind=(0.3, 0)))
portrait(cv, SPEC_REN, 760, 420, 150, 180, lw=4, look=(.3, 0), brow=.3)
draw_character(cv, SPEC_CURSE, P(x=1350, y=560, s=1.0, uaB=-30, faB=40, uaF=40, faF=50, thB=-12, shB=10, thF=18, shF=-20, fistF=0, eye=1, tick=60, crack=.4))
portrait(cv, SPEC_CURSE, 1730, 330, 120, 180, lw=4, eye=1, tick=120, crack=.6, look=(-.5, 0))
draw_text(cv, "REN KAGURA", 520, 1040, 40, INK); draw_text(cv, "LE FLÉAU DU QUAI", 1450, 1040, 40, INK)
surf.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
