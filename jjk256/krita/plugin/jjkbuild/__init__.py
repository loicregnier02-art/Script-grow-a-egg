import os, sys
from krita import Krita, Extension
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication


class JJKBuild(Extension):
    def setup(self):
        if not os.environ.get("JJK_SRC"):
            return
        Krita.instance().notifier().windowCreated.connect(lambda: QTimer.singleShot(1500, self.run))

    def createActions(self, window):
        pass

    def run(self):
        try:
            sys.path.insert(0, os.environ["JJK_BUILD_DIR"])
            import krita_build
            args = [os.environ["JJK_SRC"], os.environ["JJK_OUT"]] + os.environ.get("JJK_SHOTS", "").split()
            krita_build._build([a for a in args if a])
        except Exception:
            import traceback
            with open("/tmp/kb.log", "a") as fh:
                traceback.print_exc(file=fh)
        QApplication.instance().quit()


Krita.instance().addExtension(JJKBuild(Krita.instance()))
