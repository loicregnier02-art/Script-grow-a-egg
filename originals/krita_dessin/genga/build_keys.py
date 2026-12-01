"""Assemble each genga key (A1..A6, B1, B2) as a Krita batch from MY hand-authored stroke
lists (lib/*.json). Transforms only move/rotate/scale existing drawings (like Krita's transform
tool when re-using a drawing for the next key). Writes one batch file per key."""
import json, math, sys
sys.path.insert(0, '.')
from scale_ops import scale

P = json.load(open('lib/genga_poses.json'))
EH = json.load(open('lib/enzo_head.json'))['strokes']
EHS = json.load(open('lib/enzo_head_shadow.json'))['strokes']
VH = json.load(open('lib/vito_head.json'))['strokes']
A1 = [op for op in json.load(open('genga/A1_enzo.json'))['ops'] if op['tool'] == 'ink_stroke' and op['args']['layer'] == 'ENZO' and 'include' not in op][0]['args']['strokes']
A1_BLUE = [op for op in json.load(open('genga/A1_enzo.json'))['ops'] if op['tool'] == 'ink_stroke' and op['args']['layer'] == 'BLEU' and 'include' not in op][0]['args']['strokes']
PEN, BLUE, RED = "#2e2b36", "#4a7fe0", "#d8352f"

def xf(strokes, sx=0, sy=0, ox=0, oy=0, k=1, wk=1, rot=0):
    return scale(json.loads(json.dumps(strokes)), sx, sy, ox, oy, k, wk, rot)

def ehead(x, y, rot=0, k=.62):
    return xf(EH, 603, 250, x, y, k, .85, rot)

def vhead(x, y, rot=0):
    return xf(VH, 520, 470, x, y, .24, .9, rot)

def radial(cx, cy, r0, r1, n, w=1.6, a0=0):
    out = []
    for i in range(n):
        a = a0 + i / n * math.tau
        out.append({"points": [[cx + math.cos(a) * r0, cy + math.sin(a) * r0], [cx + math.cos(a) * (r0 + r1) / 2, cy + math.sin(a) * (r0 + r1) / 2],
                               [cx + math.cos(a) * r1, cy + math.sin(a) * r1]], "width": w, "taper_start": 0.1, "taper_end": 0.7})
    return out

GROUND = [{"points": [[300, 1002], [960, 1006], [1700, 1002]], "width": 1.4}]
B2_LIDS = [{"points": [[574, 252], [588, 249], [602, 253]], "width": 3.2}, {"points": [[622, 251], [636, 249], [650, 253]], "width": 3.0},
           {"points": [[568, 240], [586, 236], [604, 240]], "width": 3.0}, {"points": [[620, 239], [636, 237], [650, 244]], "width": 2.8}]

KEYS = {
 "A1": {"ENZO": ehead(605, 285) + A1, "VITO": vhead(1318, 288) + P["vito_guard"],
        "BLEU": xf(EHS, 603, 250, 605, 285, .62, .85) + A1_BLUE},
 "A2": {"ENZO": ehead(585, 300, -8) + P["enzo_A2"], "VITO": vhead(1318, 288) + P["vito_guard"], "BLEU": GROUND},
 "A3": {"ENZO": ehead(760, 305, 6) + xf(P["enzo_lunge_body"], 0, 0, -40, 0) + xf(P["enzo_smear_arm"], 0, 0, -40, 0),
        "VITO": vhead(1168, 288) + xf(P["vito_guard"], 0, 0, -150, 0), "BLEU": GROUND},
 "A4": {"ENZO": ehead(800, 305, 6) + P["enzo_lunge_body"] + xf(P["enzo_punch_arm"], 840, 388, 840, 388, 1, 1, -8),
        "VITO": vhead(1095, 292, 22) + xf(P["vito_hit"], 0, 0, -250, 0), "BLEU": GROUND,
        "ROUGE": radial(1058, 349, 55, 150, 14, 2.0) + radial(1058, 349, 160, 230, 10, 1.4, .2)
                 + [{"points": [[1046, 336], [1050, 330], [1056, 336], [1050, 340], [1046, 336]], "width": 2.4},
                    {"points": [[1020, 320], [1024, 314], [1030, 320], [1024, 324], [1020, 320]], "width": 2.0}]},
 "A5": {"ENZO": ehead(828, 312, 9) + xf(P["enzo_lunge_body"], 800, 600, 820, 600, 1, 1, 3) + xf(P["enzo_punch_arm"], 836, 388, 866, 400, 1, 1, -2),
        "VITO": xf(P["vito_hit"], 1380, 600, 1310, 520, 1, 1, 28) + vhead(1424, 232, 50), "BLEU": GROUND,
        "ROUGE": [{"points": [[1080, 520], [1180, 470], [1270, 420]], "width": 1.6, "taper_start": .6, "taper_end": .1},
                  {"points": [[1080, 600], [1190, 560], [1290, 520]], "width": 1.6, "taper_start": .6, "taper_end": .1},
                  {"points": [[1100, 680], [1200, 640], [1310, 600]], "width": 1.6, "taper_start": .6, "taper_end": .1}]},
 "A6": {"ENZO": ehead(825, 285) + xf(A1, 0, 0, 220, 0), "VITO": xf(P["vito_hit"], 1380, 600, 1500, 880, 1, 1, 80) + vhead(1797, 792, 102),
        "BLEU": GROUND, "ROUGE": radial(1700, 900, 90, 160, 12, 1.4)},
 "B1": {"ENZO": xf(EH, 603, 250, 960, 600, 2.7, 1.9), "BLEU": xf(EHS, 603, 250, 960, 600, 2.7, 1.9)},
 "B2": {"ENZO": xf(EH + B2_LIDS, 603, 250, 960, 600, 2.7, 1.9), "BLEU": xf(EHS, 603, 250, 960, 600, 2.7, 1.9),
        "ROUGE": radial(960, 560, 520, 900, 28, 2.2)},
}
COL = {"ENZO": PEN, "VITO": PEN, "BLEU": BLUE, "ROUGE": RED}

for name, layers in KEYS.items():
    ops = [{"tool": "document_new", "args": {"width": 1920, "height": 1080, "name": "genga_" + name, "background": "#fbfaf6"}}]
    for lay in ("BLEU", "ROUGE", "VITO", "ENZO"):
        if lay in layers:
            ops.append({"tool": "create_layer", "args": {"name": lay}})
            ops.append({"tool": "ink_stroke", "args": {"layer": lay, "color": COL[lay], "smoothing": 3, "taper_start": .08, "taper_end": .12,
                                                        "strokes": layers[lay]}})
    ops.append({"tool": "export_image", "args": {"path": f"/root/KritaMCP/genga_{name}.png", "full_canvas": True}})
    ops.append({"tool": "canvas_snapshot", "args": {"max_size": 720}})
    json.dump({"operations": ops}, open(f"/root/KritaMCP/ops_genga_{name}.json", "w"))
    print(name, {k: len(v) for k, v in layers.items()})
