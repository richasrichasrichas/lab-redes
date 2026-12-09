#!/usr/bin/env python3
"""Laboratório de redes sem fio — aplicação standalone (PyQt6)."""
import sys

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from labredes import Lab
from ui import theme
from ui.main_window import MainWindow
from ui.resources import resource_path


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('Laboratório de redes sem fio')
    app.setWindowIcon(QIcon(resource_path('assets', 'icon.png')))
    theme.setup(app)
    win = MainWindow(Lab())
    win.show()
    win.start()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
