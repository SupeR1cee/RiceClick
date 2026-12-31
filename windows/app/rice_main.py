"""RiceClick Windows entry. An update check only runs when the main window is opened."""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "catalog.json").exists():
    os.environ["RICE_TEST_WINDOWS_BACKEND"] = "yes"
    sys.path.insert(0, str(HERE.parents[1] / "src"))
else:
    os.environ.pop("QT_PLUGIN_PATH", None)
    os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
    os.environ["QT_PLUGIN_PATH"] = str(HERE.parent / "runtime/packages/PySide6/plugins")
if sys.platform == "win32":
    import ctypes

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("cn.ricelab.riceclick.1")
from client import Client
from design import MASCOT, style
from platform_integration import Settings, launch_files
from PySide6.QtCore import QLocale, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from tasks import safe
from updates import VERSION


def start():
    app = QApplication([sys.argv[0]])
    app.setApplicationName("RiceClick")
    app.setWindowIcon(QIcon(str(MASCOT)))
    style(app)
    lang = "zh" if QLocale.system().name().startswith("zh") else "en"
    if sys.argv[1:] == ["--self-test"]:
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            win = Client(Settings(Path(d), "zh"))
            win.show()
            app.processEvents()
            if (
                sys.platform == "win32"
                and os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("RICE_UI_CAPTURE") == "1"
            ):
                # Only our own isolated test widgets. No screen, desktop, account or user data.
                import json
                import platform

                from quick import QuickMenu

                output = Path(d) / "proof"
                output.mkdir()
                for page in [0, 4, 6, 7]:
                    win.go(page)
                    app.processEvents()
                    assert win.grab().save(str(output / f"window-{page}.png"))
                win.go(0)
                for kind, files in [("picture", [str(MASCOT)]), ("folder", [d])]:
                    popup = QuickMenu(files, win.state, win)
                    popup.show()
                    app.processEvents()
                    assert popup.isVisible()
                    assert popup.grab().save(str(output / f"menu-{kind}.png"))
                    popup.close()
                    app.processEvents()
                info = dict(
                    OS=platform.platform(),
                    qt=app.platformName(),
                    version=VERSION,
                    exec=Path(sys.executable).name,
                )
                (output / "environment.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
                import shutil

                shutil.copytree(output, HERE.parents[3] / ".work/ui-proof", dirs_exist_ok=True)
            win.language.tabs[1].click()
            app.processEvents()
            assert win.en and not win.grab().isNull()
            win.close()
        return 0
    state = Settings(lang=lang)
    files = launch_files(sys.argv[1:])
    w = Client(state)
    w.check_on_show = True
    if not files:
        w.show()
    else:
        app.setQuitOnLastWindowClosed(False)

        def deliver():
            if len(files) == 1 and Path(files[0]).suffix.lower() in (".riceclick", ".ricebox"):
                w.show()
                safe(w, lambda: w.import_recipe(Path(files[0])))
            else:
                w.handle(files)
            if not w.isVisible():
                app.quit()
            else:
                app.setQuitOnLastWindowClosed(True)

        QTimer.singleShot(0, deliver)
    return app.exec()


if __name__ == "__main__":
    sys.exit(start())
