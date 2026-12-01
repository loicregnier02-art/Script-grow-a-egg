"""Technical helper only: scales hand-authored stroke coordinates (like Krita's
transform tool) and wraps them into a KritaPilot batch file. It draws nothing."""
import json, sys

def scale(strokes, sx, sy, ox, oy, k, wk, rot=0.0, flip=False):
    import math
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for s in strokes:
        s = dict(s)
        pts = []
        for p in s["points"]:
            dx, dy = (p[0] - sx) * k, (p[1] - sy) * k
            if flip:
                dx = -dx
            pts.append([round(ox + dx * c - dy * sn, 1), round(oy + dx * sn + dy * c, 1)] + list(p[2:]))
        s["points"] = pts
        if "width" in s:
            s["width"] = round(s["width"] * wk, 1)
        out.append(s)
    return out

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    ops = []
    for op in spec["ops"]:
        if op.get("scale") or op.get("xf"):
            a = op["args"]
            xf = op.get("xf") or spec["scale"]
            if op.get("include"):
                a["strokes"] = json.load(open(op["include"]))["strokes"] + a.get("strokes", [])
            a["strokes"] = scale(a["strokes"], *xf)
            op = {"tool": op["tool"], "args": a}
        ops.append(op)
    json.dump({"operations": ops}, open(sys.argv[2], "w"))
    print(len(ops), "operations")
