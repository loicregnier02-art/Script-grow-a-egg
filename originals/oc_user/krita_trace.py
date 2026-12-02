"""Decalque a la plume DANS KRITA : planche en calque de reference (opacite 30 %), calque CALQUE au-dessus,
chaque trait repasse avec l'outil Pinceau (preset G-pen) par de vrais evenements souris, zone par zone a l'echelle 1:1.
  python3 krita_trace.py [max_traits]"""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "krita_hand"))
from hand import Hand, kpy

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "/root/KritaMCP/oc_reference_x2.png"
KRA = "/root/KritaMCP/decalque_plume.kra"

SETUP = f"""
from PyQt5.QtGui import QImage
from PyQt5.QtWidgets import QApplication
ki = Krita.instance()
for d_ in list(ki.documents()):
    d_.setModified(False); d_.close()
d = ki.createDocument(2624, 2398, "decalque_plume", "RGBA", "U8", "", 72.0)
w = ki.activeWindow(); v = w.addView(d); ki.setActiveDocument(d)
w.qwindow().setGeometry(0, 0, 1920, 1080)
root = d.rootNode()
img = QImage("{REF}").convertToFormat(QImage.Format_ARGB32)
ref = d.createNode("REFERENCE", "paintlayer"); ptr = img.constBits(); ptr.setsize(img.byteCount())
ref.setPixelData(bytes(ptr), 0, 0, img.width(), img.height()); ref.setOpacity(77); root.addChildNode(ref, None)
cal = d.createNode("CALQUE", "paintlayer"); root.addChildNode(cal, None)
ref.setLocked(True)
d.refreshProjection(); QApplication.processEvents()
d.setActiveNode(cal)
v.canvas().setZoomLevel(1.0)
result = 1
"""

SCROLL = """
from PyQt5.QtWidgets import QAbstractScrollArea
qw = Krita.instance().activeWindow().qwindow()
sa = [s for s in qw.findChildren(QAbstractScrollArea) if s.metaObject().className() == 'KisCanvasController' and s.isVisible()][0]
hb, vb = sa.horizontalScrollBar(), sa.verticalScrollBar()
if {set}:
    hb.setValue({hx}); vb.setValue({vy})
result = [hb.minimum(), hb.maximum(), vb.minimum(), vb.maximum(), hb.value(), vb.value(), sa.viewport().width(), sa.viewport().height()]
"""


def scroll(hx=None, vy=None):
    return kpy(SCROLL.format(set=hx is not None, hx=hx or 0, vy=vy or 0))


NOSMOOTH = """
from PyQt5.QtWidgets import QComboBox, QApplication
qw = Krita.instance().activeWindow().qwindow()
for cb in qw.findChildren(QComboBox):
    items = [cb.itemText(i) for i in range(cb.count())]
    if "Stabilizer" in items and "None" in items:
        cb.setCurrentIndex(items.index("None"))
QApplication.processEvents()
result = 1
"""


def main(path, reuse=False):
    data = json.load(open(path))
    strokes = data["strokes"]
    todo = list(range(len(strokes)))
    if reuse:
        kpy("""
d = Krita.instance().activeDocument(); n = d.nodeByName('CALQUE'); b = n.bounds()
n.setPixelData(bytes(b.width() * b.height() * 4), b.x(), b.y(), b.width(), b.height()) if b.width() else None
d.setActiveNode(n); d.refreshProjection(); result = 1""")
    else:
        kpy(SETUP)
    time.sleep(1.0)
    kpy("Krita.instance().action('KritaShape/KisToolBrush').trigger(); result = 1")
    kpy(NOSMOOTH)
    h = Hand()
    h0, h1, v0, v1, _, _, vw, vh = scroll()
    xs = list(range(h0, h1 + 1, max(1, int(vw * 0.8)))) + [h1]
    ys = list(range(v0, v1 + 1, max(1, int(vh * 0.8)))) + [v1]
    done = 0
    t0 = time.time()
    for vy in ys:
        for hx in xs:
            if not todo:
                break
            scroll(hx, vy); time.sleep(0.4)
            m = h.calibrate(); h._cur = {}
            kpy("d = Krita.instance().activeDocument(); d.setActiveNode(d.nodeByName('CALQUE')); result = 1")
            # zone visible du document (marge pour ne jamais sortir du canevas)
            cx, cy, cw, ch = kpy("""
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import QPoint
qw = Krita.instance().activeWindow().qwindow()
c = [c for c in qw.findChildren(QWidget) if c.metaObject().className()=='KisOpenGLCanvas2' and c.isVisible()][0]
g = c.mapToGlobal(QPoint(0, 0)); result = [g.x(), g.y(), c.width(), c.height()]""")
            def doc(sx, sy):
                return (m["dx0"] + (sx - m["sx0"]) * m["k"], m["dy0"] + (sy - m["sy0"]) * m["k"])
            x0, y0 = doc(cx + 25, cy + 25); x1, y1 = doc(cx + cw - 25, cy + ch - 25)
            here = [i for i in todo if all(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in strokes[i]["pts"])]
            here.sort(key=lambda i: strokes[i]["size"])
            if not here:
                continue
            for i in here:
                s = strokes[i]
                h.stroke(s["pts"], preset="d) Ink-3 Gpen", size=s["size"], color="#1A1016", opacity=1.0, layer="CALQUE",
                         step=3.0, dwell=0.0015)
            todo = [i for i in todo if i not in set(here)]
            done += len(here)
            print(f"zone ({hx},{vy}) : {len(here)} traits ; total {done}/{len(strokes)} ; {time.time() - t0:.0f}s", flush=True)
    h.wait()
    kpy(f"d = Krita.instance().activeDocument(); d.setBatchmode(True); d.saveAs('{KRA}'); result = 1")
    print("restants (hors zones) :", len(todo))


if __name__ == "__main__":
    main(sys.argv[1], reuse="--reuse" in sys.argv)
