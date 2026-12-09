"""Application entry point for open-kb884l."""

from __future__ import annotations

import argparse
import sys

from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from open_kb884l.ui.main_window import MainWindow, resolve_app_icon
from open_kb884l.ui.theme import DARK_QSS


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="open-kb884l: Havit KB884L Open-Source Driver")
    parser.add_argument("--demo", action="store_true", help="Run in offline demo mode without hardware")
    parser.add_argument(
        "--tray",
        "--minimized",
        dest="tray",
        action="store_true",
        help="Start minimized in the system tray",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Initialize GUI, process events once, and exit cleanly (for build verification)",
    )
    args = parser.parse_args(argv)

    app = QApplication(sys.argv)
    app.setApplicationName("open-kb884l")
    app.setWindowIcon(resolve_app_icon())
    app.setStyleSheet(DARK_QSS)
    if QSystemTrayIcon.isSystemTrayAvailable() and not args.check_only:
        app.setQuitOnLastWindowClosed(False)

    win = MainWindow(demo=args.demo)
    if args.check_only:
        win.show()
        app.processEvents()
        win.quit_application()
        return 0

    if args.tray and win.tray_icon is not None:
        win.hide()
    else:
        win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
