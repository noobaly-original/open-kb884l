"""Application entry point for open-kb884l."""

from __future__ import annotations

import argparse
import sys

from PyQt6.QtWidgets import QApplication

from .ui.main_window import MainWindow
from .ui.theme import DARK_QSS


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="open-kb884l: Havit KB884L Open-Source Driver")
    parser.add_argument("--demo", action="store_true", help="Run in offline demo mode without hardware")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv)
    app.setApplicationName("open-kb884l")
    app.setStyleSheet(DARK_QSS)

    win = MainWindow(demo=args.demo)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
