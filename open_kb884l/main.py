"""Application entry point for open-kb884l."""

from __future__ import annotations

import argparse
import sys

from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from .ui.main_window import MainWindow, resolve_app_icon
from .ui.theme import DARK_QSS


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
    args = parser.parse_args(argv)

    app = QApplication(sys.argv)
    app.setApplicationName("open-kb884l")
    app.setWindowIcon(resolve_app_icon())
    app.setStyleSheet(DARK_QSS)
    if QSystemTrayIcon.isSystemTrayAvailable():
        app.setQuitOnLastWindowClosed(False)

    win = MainWindow(demo=args.demo)
    if args.tray and win.tray_icon is not None:
        win.hide()
    else:
        win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
