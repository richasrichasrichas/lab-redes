#!/bin/sh
# Gera dist/LabRedesSemFio-x86_64.AppImage.
# Precisa de: Python com PyInstaller + PyQt6 e do `appimagetool` (no PATH ou em $APPIMAGETOOL).
#   Arch: yay -S appimagetool-bin   ·   ou baixe de https://github.com/AppImage/appimagetool/releases
set -eu
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
TOOL="${APPIMAGETOOL:-$(command -v appimagetool || true)}"
[ -n "$TOOL" ] || { echo "appimagetool não encontrado (defina APPIMAGETOOL=/caminho)"; exit 1; }

"$PY" build.py --onedir
rm -rf build/AppDir
mkdir -p build/AppDir/usr/lib build/AppDir/usr/bin
cp -r dist/LabRedesSemFio build/AppDir/usr/lib/labredes
cp packaging/AppRun build/AppDir/AppRun
cp packaging/labredes.desktop build/AppDir/labredes.desktop
cp assets/icon.png build/AppDir/labredes.png
cp assets/icon.png build/AppDir/.DirIcon
mkdir -p dist
# --appimage-extract-and-run permite rodar o appimagetool onde não há FUSE (CI, containers)
ARCH=x86_64 "$TOOL" --appimage-extract-and-run build/AppDir dist/LabRedesSemFio-x86_64.AppImage 2>&1 || \
ARCH=x86_64 "$TOOL" build/AppDir dist/LabRedesSemFio-x86_64.AppImage
chmod +x dist/LabRedesSemFio-x86_64.AppImage
echo "pronto: dist/LabRedesSemFio-x86_64.AppImage"
