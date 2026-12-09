"""Pequena camada que imita o `CanvasRenderingContext2D` do navegador sobre QPainter.

Existe para que o desenho da planta fique quase linha a linha igual ao da versão web,
o que facilita comparar e alterar os dois.
"""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QBrush

from .theme import C, qc


def _col(v):
    return v if isinstance(v, QColor) else QColor(v)


class Canvas2D:
    def __init__(self, painter):
        self.p = painter
        self.fillStyle = QColor('#000')
        self.strokeStyle = QColor('#000')
        self.lineWidth = 1.0
        self.lineCap = 'butt'
        self.lineJoin = 'miter'
        self.globalAlpha = 1.0
        self._dash, self._dash_off = [], 0.0
        self.path = QPainterPath()
        self._stack = []

    # estado
    def save(self):
        self.p.save()
        self._stack.append((self.fillStyle, self.strokeStyle, self.lineWidth, self.lineCap, self.lineJoin, self.globalAlpha, list(self._dash), self._dash_off))

    def restore(self):
        self.p.restore()
        if self._stack:
            (self.fillStyle, self.strokeStyle, self.lineWidth, self.lineCap, self.lineJoin,
             self.globalAlpha, self._dash, self._dash_off) = self._stack.pop()

    def translate(self, x, y):
        self.p.translate(x, y)

    def setLineDash(self, d):
        self._dash = list(d)

    @property
    def lineDashOffset(self):
        return self._dash_off

    @lineDashOffset.setter
    def lineDashOffset(self, v):
        self._dash_off = v

    def smoothing(self, on):
        self.p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, on)

    # caminhos
    def beginPath(self):
        self.path = QPainterPath()

    def closePath(self):
        self.path.closeSubpath()

    def moveTo(self, x, y):
        self.path.moveTo(x, y)

    def lineTo(self, x, y):
        if self.path.elementCount() == 0:
            self.path.moveTo(x, y)
        else:
            self.path.lineTo(x, y)

    def bezierCurveTo(self, a, b, c, d, x, y):
        self.path.cubicTo(a, b, c, d, x, y)

    def arc(self, x, y, r, a0, a1):
        sx, sy = x + math.cos(a0) * r, y + math.sin(a0) * r
        if self.path.elementCount() == 0:
            self.path.moveTo(sx, sy)
        else:
            self.path.lineTo(sx, sy)
        sweep = max(-2 * math.pi, min(2 * math.pi, a1 - a0))
        self.path.arcTo(QRectF(x - r, y - r, 2 * r, 2 * r), -math.degrees(a0), -math.degrees(sweep))

    def ellipse(self, x, y, rx, ry, rot, a0, a1):
        self.path.addEllipse(QPointF(x, y), rx, ry)

    def rect(self, x, y, w, h):
        self.path.addRect(QRectF(x, y, w, h))

    def roundRect(self, x, y, w, h, r):
        self.path.addRoundedRect(QRectF(x, y, w, h), r, r)

    # pintura
    def _pen(self):
        pen = QPen(_col(self.strokeStyle), self.lineWidth)
        pen.setCapStyle({'round': Qt.PenCapStyle.RoundCap, 'square': Qt.PenCapStyle.SquareCap}.get(self.lineCap, Qt.PenCapStyle.FlatCap))
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin if self.lineJoin == 'round' else Qt.PenJoinStyle.MiterJoin)
        if self._dash:
            w = max(self.lineWidth, 0.01)
            d = self._dash if len(self._dash) % 2 == 0 else self._dash * 2
            pen.setDashPattern([x / w for x in d])
            pen.setDashOffset(self._dash_off / w)
        return pen

    def fill(self):
        self.p.setOpacity(self.globalAlpha)
        self.p.fillPath(self.path, QBrush(_col(self.fillStyle)))

    def stroke(self):
        self.p.setOpacity(self.globalAlpha)
        self.p.strokePath(self.path, self._pen())

    def fillRect(self, x, y, w, h):
        self.p.setOpacity(self.globalAlpha)
        self.p.fillRect(QRectF(x, y, w, h), QBrush(_col(self.fillStyle)))

    def strokeRect(self, x, y, w, h):
        self.beginPath()
        self.rect(x, y, w, h)
        self.stroke()

    def drawImage(self, img, x, y, w, h):
        self.p.setOpacity(self.globalAlpha)
        self.p.drawImage(QRectF(x, y, w, h), img)

    # texto
    def text(self, t, x, y, size=12, weight=600, col=None, halo=None, align='center'):
        """Texto com contorno (como o `label` da versão web)."""
        f = QFont()
        f.setPixelSize(int(size))
        f.setWeight(QFont.Weight.ExtraBold if weight >= 800 else QFont.Weight.Bold if weight >= 700 else QFont.Weight.DemiBold)
        fm = QFontMetricsF(f)
        w = fm.horizontalAdvance(t)
        x0 = x - w / 2 if align == 'center' else x - w if align == 'right' else x
        path = QPainterPath()
        path.addText(x0, y + fm.ascent() / 2 - fm.descent() / 2 + 1, f, t)
        self.p.setOpacity(self.globalAlpha)
        if halo is not False:
            pen = QPen(_col(halo or C.soft), 4)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            self.p.strokePath(path, pen)
        self.p.fillPath(path, QBrush(_col(col or C.ink)))
