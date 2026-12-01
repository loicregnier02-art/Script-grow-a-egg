import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars import SPEC_LUCIO, SPEC_DORIAN, SPEC_VELVET, SPEC_GLASS
import anim.core as core
from anim.core import *
from anim.rig import P, draw_character, portrait

core.STYLE["hatch"] = True
surf = skia.Surface(W, H); cv = surf.getCanvas(); cv.clear(C("#EEE6D6"))
pose_luc = P(x=260, y=600, s=1.15, torso=168, neck=10, head=12, uaF=160, faF=70, uaB=-60, faB=120, thF=30, shF=-10, thB=-25, shB=-30, fistF=0, _t=3)
pose_va = P(x=600, y=560, s=1.25, torso=172, uaF=80, faF=70, uaB=-40, faB=100, thF=18, shF=-12, thB=-16, shB=-8, _t=3)
pose_dor = P(x=1330, y=600, s=1.15, face=-1, torso=190, neck=-10, head=-14, uaF=120, faF=100, uaB=20, faB=150, thF=-10, shF=-20, thB=35, shB=-60, fistF=0, fistB=0)
pose_gc = P(x=1680, y=560, s=1.2, face=-1, torso=178, uaF=60, faF=40, uaB=-50, faB=60, thF=14, shF=-10, thB=-14, shB=-6, fistF=0)
for spec, p in ((SPEC_VELVET, pose_va), (SPEC_LUCIO, pose_luc), (SPEC_GLASS, pose_gc), (SPEC_DORIAN, pose_dor)):
    draw_character(cv, spec, p, lw=3.4)
portrait(cv, SPEC_LUCIO, 820, 870, 85, 184, lw=3.2, brow=.7, grin=.4, look=(.5, 0))
portrait(cv, SPEC_DORIAN, 1100, 870, 85, 176, lw=3.2, face=-1, brow=.3, eye=.7, grin=.6, look=(.5, 0))
for x, t in ((260, "LUCIO FERRANTE"), (600, "VELVET ALARM"), (1330, "DORIAN VASSE"), (1680, "GLASS CATHEDRAL")):
    draw_text(cv, t, x, 1050, 30, INK)
surf.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
