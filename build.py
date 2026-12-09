#!/usr/bin/env python3
"""Gera o executável do sistema atual (Linux, Windows ou macOS) em dist/.

Com --onedir gera uma pasta em vez de um arquivo único (usado para o AppImage).

    pip install -r requirements.txt pyinstaller
    python build.py
"""
import os
import platform
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = 'LabRedesSemFio'
icon = os.path.join(ROOT, 'assets', 'icon.ico' if platform.system() == 'Windows' else 'icon.png')

cmd = [
    sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir' if '--onedir' in sys.argv else '--onefile', '--windowed',
    '--name', NAME, '--icon', icon,
    '--add-data', f"{os.path.join(ROOT, 'assets')}{os.pathsep}assets",
    '--collect-submodules', 'ezdxf', '--collect-binaries', 'pypdfium2_raw', '--collect-data', 'pypdfium2_raw', '--collect-data', 'pypdfium2',
    '--exclude-module', 'tkinter', '--exclude-module', 'PyQt6.QtNetwork', '--exclude-module', 'PyQt6.QtQml',
    '--exclude-module', 'PyQt6.QtQuick', '--exclude-module', 'PyQt6.QtWebEngineCore', '--exclude-module', 'PyQt6.QtMultimedia',
    '--distpath', os.path.join(ROOT, 'dist'), '--workpath', os.path.join(ROOT, 'build'), '--specpath', os.path.join(ROOT, 'build'),
    os.path.join(ROOT, 'main.py'),
]
print(' '.join(cmd))
sys.exit(subprocess.call(cmd, cwd=ROOT))
