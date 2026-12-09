"""Gera assets/icon.png e assets/icon.ico (arcos de Wi-Fi sobre um quadrado vermelho de metrô)."""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen

app = QGuiApplication(sys.argv)
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets')


def draw(n):
    img = QImage(n, n, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#e6261f'))
    p.drawRoundedRect(QRectF(0, 0, n, n), n * .22, n * .22)
    cx, cy = n / 2, n * .70
    pen = QPen(QColor('#ffffff'), n * .075)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for r in (.17, .30, .43):
        R = n * r * 1.35
        p.drawArc(QRectF(cx - R, cy - R, 2 * R, 2 * R), 45 * 16, 90 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#ffffff'))
    p.drawEllipse(QPointF(cx, cy), n * .055, n * .055)
    p.end()
    return img


draw(512).save(os.path.join(OUT, 'icon.png'))
draw(256).save(os.path.join(OUT, 'icon.ico'))
print('ok', os.path.getsize(os.path.join(OUT, 'icon.ico')))
