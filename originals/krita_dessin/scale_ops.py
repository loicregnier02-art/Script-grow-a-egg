"""Technical helper only: scales hand-authored stroke coordinates (like Krita's
transform tool) and wraps them into a KritaPilot batch file. It draws nothing."""
import json, sys

def scale(strokes, sx, sy, ox, oy, k, wk):
    out = []
    for s in strokes:
        s = dict(s)
        s["points"] = [[round(ox + k * (x - sx), 1), round(oy + k * (y - sy), 1)] + list(p[2:]) for p in s["points"] for x, y in [p[:2]]]
        if "width" in s:
            s["width"] = round(s["width"] * wk, 1)
        out.append(s)
    return out

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    ops = []
    for op in spec["ops"]:
        if op.get("scale"):
            a = op["args"]
            a["strokes"] = scale(a["strokes"], *spec["scale"])
            op = {"tool": op["tool"], "args": a}
        ops.append(op)
    json.dump({"operations": ops}, open(sys.argv[2], "w"))
    print(len(ops), "operations")
