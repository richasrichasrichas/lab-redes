#!/usr/bin/env python3
"""Laboratório de redes sem fio — aplicação standalone (PyQt6)."""
import sys

from PyQt6.QtWidgets import QApplication

from labredes import Lab
from ui import theme
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('Laboratório de redes sem fio')
    theme.setup(app)
    win = MainWindow(Lab())
    win.show()
    win.start()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
