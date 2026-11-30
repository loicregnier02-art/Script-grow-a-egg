"""Runs inside Krita: builds one .kra per cut for the hand-drawn work.

importAnimation() needs a real main window, so this runs from the jjkbuild
plugin (krita/plugin/) inside Krita's GUI on a virtual display:

  cp -r krita/plugin/* ~/.local/share/krita/pykrita/
  printf "[python]\nenable_jjkbuild=true\n" >> ~/.config/kritarc
  JJK_SRC=<passes> JJK_OUT=krita/kra JJK_SHOTS=S07_Pin JJK_BUILD_DIR=$PWD/krita \
      xvfb-run -a -s "-screen 0 1920x1080x24" krita --nosplash

Layer stack (bottom -> top), all 1920x1080 @ 24 fps, clip = shot length:
  BG - decor (Blender)        animated on 2s, locked
  REF - layout v1             animated on 2s, 35% opacity, locked (guide only)
  [PERSONNAGES]  ROUGH (bleu) / LINE - clean-up / COULEUR / OMBRES (multiply)
  [FX]           FX - line / FX - couleur
"""
import os
import sys
from krita import Krita

DUR = dict(S01_King=72, S02_Miguel=42, S03_Maki=48, S04_Yuji=42, S05_Choso=40, S06_Stairs=84,
           S07_Pin=72, S08_MakiFist=26, S09_Plaza=60, S10_Rubble=108)


def L(m):
    with open("/tmp/kb.log", "a") as fh:
        fh.write(m + "\n")


def _import_seq(doc, folder, prefix, step, name, opacity, locked):
    files = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.startswith(prefix))
    before = set(n.uniqueId().toString() for n in doc.topLevelNodes())
    L("import %d files" % len(files))
    ok = doc.importAnimation(files, 0, step)
    L("imported %r" % ok)
    doc.waitForDone()
    L("waited")
    new = [n for n in doc.topLevelNodes() if n.uniqueId().toString() not in before]
    node = new[0] if new else doc.activeNode()
    node.setName(name)
    node.setOpacity(int(255 * opacity))
    node.setLocked(locked)
    return ok, node


def _paint(doc, parent, name, blend="normal", color_label=0):
    n = doc.createNode(name, "paintlayer")
    n.setBlendingMode(blend)
    n.setColorLabel(color_label)
    parent.addChildNode(n, None)
    return n


def build_one(src, out, shot):
    k = Krita.instance()
    doc = k.createDocument(1920, 1080, shot, "RGBA", "U8", "", 72.0)
    doc.setFramesPerSecond(24)
    doc.setFullClipRangeStartTime(0)
    doc.setFullClipRangeEndTime(DUR[shot] - 1)
    doc.setPlayBackRange(0, DUR[shot] - 1)
    L("doc created")
    win = k.activeWindow()
    if win is not None:
        win.addView(doc)
    L("window %r" % (win,))
    root = doc.rootNode()
    bg0 = root.childNodes()[0]          # default empty "Background"/"Paint Layer 1"
    ok1, bg = _import_seq(doc, os.path.join(src, shot, "bg"), "bg_", 2, "BG - decor (Blender)", 1.0, True)
    ok2, ref = _import_seq(doc, os.path.join(src, shot, "ref"), "ref_", 2, "REF - layout v1 (guide, ne pas exporter)", .35, True)
    root.removeChildNode(bg0) if bg0.name() not in ("BG - decor (Blender)",) else None
    L("seqs ok")
    chars = doc.createGroupLayer("PERSONNAGES")
    root.addChildNode(chars, None)
    _paint(doc, chars, "ROUGH (bleu)", color_label=1)
    _paint(doc, chars, "COULEUR", color_label=4)
    _paint(doc, chars, "OMBRES", blend="multiply", color_label=4)
    _paint(doc, chars, "LINE - clean-up", color_label=0)
    fxg = doc.createGroupLayer("FX")
    root.addChildNode(fxg, None)
    _paint(doc, fxg, "FX - couleur", color_label=6)
    _paint(doc, fxg, "FX - line", color_label=6)
    doc.refreshProjection()
    path = os.path.join(out, f"{shot}.kra")
    L("saving")
    doc.saveAs(path)
    doc.waitForDone()
    print("KRA", shot, ok1, ok2, [n.name() for n in root.childNodes()], os.path.getsize(path), flush=True)
    L("saved %s %d" % (shot, os.path.getsize(path)))


def build(*args):
    open("/tmp/kb.log", "a").write("CALLED %r\n" % (args,))
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        args = tuple(args[0])
    try:
        _build(args)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stdout.flush()


def _build(args):
    src, out = args[0], args[1]
    os.makedirs(out, exist_ok=True)
    shots = args[2:] or list(DUR)
    for s in shots:
        build_one(src, out, s)


def __main__(*args):
    build(*args)
