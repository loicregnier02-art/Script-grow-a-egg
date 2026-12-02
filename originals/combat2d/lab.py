import sys
from pen import Pen, C
from char2d import draw_character
POSES = {
 "garde":  dict(lean=6, chest=-6, neck=-4, turn=0.6, armN=(-30, -110), armF=(-60, -100), legN=(-22, 18), legF=(14, 6), expr={"brow": -0.8}),
 "coup":   dict(lean=16, chest=8, neck=-10, turn=0.5, armN=(-92, -6), armF=(30, -120), legN=(-38, 30), legF=(26, 4), expr={"brow": -1, "mouth": 0.8}),
 "pose":   dict(lean=-8, chest=14, neck=12, turn=0.7, armN=(-160, -110), armF=(18, -30), legN=(-6, 4), legF=(10, 18), expr={"brow": -0.6}, fistN=False, fistF=False),
 "touche": dict(lean=-22, chest=-10, neck=-28, turn=0.5, armN=(-50, -20), armF=(-120, -30), legN=(-10, 30), legF=(30, 40), expr={"brow": 0.6, "eye": 1.2, "mouth": 0.9}, fistN=False, fistF=False),
}
def lab(out):
    p = Pen(2400, 1500)
    p.cv.clear(C("#F4EFE6"))
    h = 62
    x = 130
    for who, face in (("noir", 1), ("lavande", -1), ("stand_n", 1), ("stand_l", -1)):
        for name, P in POSES.items():
            row = {"noir": 0, "lavande": 0, "stand_n": 1, "stand_l": 1}[who]
            P = dict(P, x=x, y=330 + row * 680, face=face)
            draw_character(p, P, h, who)
            x += 290
        if who == "lavande":
            x = 130
    p.save(out)
lab(sys.argv[1])
