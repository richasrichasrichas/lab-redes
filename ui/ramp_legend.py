"""Legenda de cores do mapa de calor escolhido."""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QWidget

from labredes.heatmap import RAMPS

from .theme import C, bind_css


class Bar(QWidget):
    def __init__(self):
        super().__init__()
        self.stops = None
        self.setFixedSize(180, 10)

    def paintEvent(self, ev):
        if not self.stops:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = QLinearGradient(QPointF(0, 0), QPointF(self.width(), 0))
        n = len(self.stops)
        for i, (_, c) in enumerate(self.stops):
            g.setColorAt(i / (n - 1), QColor(c[0], c[1], c[2], max(c[3], 120)))
        p.setBrush(g)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.rect(), 5, 5)
        p.end()


class RampLegend(QWidget):
    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.title, self.lo, self.hi, self.bar = QLabel(), QLabel(), QLabel(), Bar()
        for w in (self.title, self.lo, self.bar, self.hi):
            row.addWidget(w)
        bind_css(self, lambda: f'QLabel {{ color:{C.mute}; font-size:12px; }}')

    def set_layer(self, layer):
        r = RAMPS.get(layer)
        if not r:
            self.title.setText('Cor = AP mais forte. Hachurado = ouve outro AP no mesmo canal.' if layer == 'cell' else '')
            for w in (self.lo, self.hi, self.bar):
                w.hide()
            return
        self.title.setText(r['title'] + ':')
        self.lo.setText(r['lo']); self.hi.setText(r['hi'])
        self.bar.stops = r['stops']; self.bar.update()
        for w in (self.lo, self.hi, self.bar):
            w.show()
