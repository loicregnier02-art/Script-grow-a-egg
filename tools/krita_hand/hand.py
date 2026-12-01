"""Paint with Krita's REAL brush engine (presets, textures, smoothing) by driving
the Freehand Brush tool with real X pointer events (xdotool) on the Krita GUI
running under Xvfb.  Krita 5.2's Python API has no paint call, so this is the
only route to native brush strokes.

    from hand import Hand
    h = Hand()                       # finds Krita, its display and the canvas
    h.calibrate()                    # maps document px <-> screen px
    h.stroke([[x, y], ...], preset="d) Ink-3 Gpen", size=6, color="#2e2b36")
"""
import glob, json, http.client, math, os, subprocess, time

BRIDGE = "/root/.local/share/krita/krita_mcp_bridge.json"


def kpy(code, timeout=60):
    info = json.load(open(BRIDGE))
    body = json.dumps({"op": "run_python", "params": {"code": code}}).encode()
    c = http.client.HTTPConnection("127.0.0.1", info["port"], timeout=timeout)
    c.request("POST", "/rpc", body, {"Content-Type": "application/json", "Content-Length": str(len(body)),
                                     "X-Krita-MCP-Token": info["token"], "Connection": "close"})
    r = json.loads(c.getresponse().read())
    if not r.get("ok"):
        raise RuntimeError(r.get("error"))
    res = r["result"]
    if isinstance(res, dict) and res.get("ok") is False:
        raise RuntimeError(res)
    return res.get("result") if isinstance(res, dict) else res


def x_env():
    pid = subprocess.check_output(["pgrep", "-x", "krita"]).split()[0].decode()
    env = dict(e.split("=", 1) for e in open(f"/proc/{pid}/environ").read().split("\0") if "=" in e)
    return {**os.environ, "DISPLAY": env["DISPLAY"], "XAUTHORITY": env.get("XAUTHORITY", "")}


CANVAS = """
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import QPoint
qw = Krita.instance().activeWindow().qwindow()
c = [c for c in qw.findChildren(QWidget) if c.metaObject().className()=='KisOpenGLCanvas2' and c.isVisible()][0]
g = c.mapToGlobal(QPoint(0, 0))
result = [g.x(), g.y(), c.width(), c.height()]
"""


class Hand:
    def __init__(self):
        self.env = x_env()
        self.map = None
        self._cur = {}

    def xdo(self, *args):
        subprocess.run(["xdotool", *map(str, args)], env=self.env, check=True)

    # ---------------------------------------------------------------- setup
    def calibrate(self):
        """Click two dots on a scratch layer, read where Krita put them -> doc->screen affine."""
        cx, cy, cw, ch = kpy(CANVAS)
        kpy("""
d = Krita.instance().activeDocument()
n = d.createNode('_CALIB', 'paintlayer'); d.rootNode().addChildNode(n, None); d.setActiveNode(n)
Krita.instance().action('KritaShape/KisToolBrush').trigger()
v = Krita.instance().activeWindow().activeView()
v.setCurrentBrushPreset(Krita.instance().resources('preset')['b) Basic-1']); v.setBrushSize(3.0)
result = 1""")
        time.sleep(0.4)
        pts = [(cx + cw * .3, cy + ch * .3), (cx + cw * .7, cy + ch * .7)]
        found = []
        for sx, sy in pts:
            kpy("""
d = Krita.instance().activeDocument(); n = d.nodeByName('_CALIB')
b = n.bounds(); n.setPixelData(bytes(b.width()*b.height()*4), b.x(), b.y(), b.width(), b.height()) if b.width() else None
d.setActiveNode(n); result = 1""")
            time.sleep(0.2)
            self.xdo("mousemove", int(sx), int(sy), "sleep", 0.15, "mousedown", 1, "mousemove", int(sx) + 1, int(sy), "sleep", .05, "mouseup", 1)
            time.sleep(0.4)
            b = kpy("""
d = Krita.instance().activeDocument(); d.waitForDone(); n = d.nodeByName('_CALIB'); b = n.bounds()
result = [b.x(), b.y(), b.width(), b.height()]""")
            if not b[2]:
                raise RuntimeError("calibration dot not painted (modal dialog? wrong layer?)")
            found.append((b[0] + b[2] / 2 - 0.5, b[1] + b[3] / 2))
        (sx0, sy0), (sx1, sy1) = pts
        (dx0, dy0), (dx1, dy1) = found
        k = (dx1 - dx0) / (sx1 - sx0)   # doc px per screen px (no rotation/mirror)
        self.map = dict(k=k, sx0=sx0, sy0=sy0, dx0=dx0, dy0=dy0)
        kpy("d = Krita.instance().activeDocument(); n = d.nodeByName('_CALIB'); n.remove(); result = 1")
        return self.map

    def to_screen(self, x, y):
        m = self.map
        return (m["sx0"] + (x - m["dx0"]) / m["k"], m["sy0"] + (y - m["dy0"]) / m["k"])

    # ---------------------------------------------------------------- painting
    def setup(self, preset=None, size=None, color=None, opacity=None, layer=None):
        want = dict(preset=preset, size=size, color=color, opacity=opacity, layer=layer)
        change = {k: v for k, v in want.items() if v is not None and self._cur.get(k) != v}
        if not change:
            return
        code = ["from krita import ManagedColor", "ki = Krita.instance(); v = ki.activeWindow().activeView(); d = ki.activeDocument()"]
        if "layer" in change:
            code.append(f"d.setActiveNode(d.nodeByName({change['layer']!r}))")
        if "preset" in change:
            code.append(f"v.setCurrentBrushPreset(ki.resources('preset')[{change['preset']!r}])")
            change.setdefault("size", size); change.setdefault("opacity", opacity)
        if change.get("size") is not None:
            code.append(f"v.setBrushSize({float(change['size'])})")
        if change.get("opacity") is not None:
            code.append(f"v.setPaintingOpacity({float(change['opacity'])})")
        if "color" in change:
            h = change["color"].lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
            code.append("mc = ManagedColor('RGBA', 'U8', ''); comp = mc.components(); "
                        f"comp[0], comp[1], comp[2], comp[3] = {b}, {g}, {r}, 1.0; mc.setComponents(comp); v.setForeGroundColor(mc)")
        code.append("result = 1")
        kpy("\n".join(code))
        self._cur.update({k: v for k, v in want.items() if v is not None})
        time.sleep(0.05)

    def stroke(self, pts, preset=None, size=None, color=None, opacity=None, layer=None, step=4.0, dwell=0.004):
        """One real brush stroke through document-space points (resampled every `step` screen px)."""
        self.setup(preset, size, color, opacity, layer)
        sp = [self.to_screen(*p[:2]) for p in pts]
        dense = [sp[0]]
        for a, b in zip(sp, sp[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
            dense += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(1, n + 1)]
        args = ["mousemove", round(dense[0][0]), round(dense[0][1]), "sleep", 0.03, "mousedown", 1]
        for x, y in dense[1:]:
            args += ["mousemove", round(x), round(y), "sleep", dwell]
        args += ["sleep", 0.02, "mouseup", 1]
        self.xdo(*args)

    def wait(self):
        kpy("Krita.instance().activeDocument().waitForDone(); result = 1")
