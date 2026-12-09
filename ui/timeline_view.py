"""Linha do tempo do ar: uma linha por aparelho, blocos por transmissão (riscados se falharam)."""
from PyQt6.QtCore import QSize
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QSizePolicy, QWidget

from labredes.constants import KINDS
from labredes.util import clamp, fmt
from .canvas2d import Canvas2D
from .helpers import dev_color
from .theme import C, qc
from PyQt6.QtGui import QFont, QFontMetricsF


class TimelineView(QWidget):
    ROW = 18

    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.ss, self.lab = session, session.lab
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.sync_height()

    def rows(self):
        return [d for d in self.lab.devs if KINDS[d.kind].get('role')]

    def sync_height(self):
        self.setFixedHeight(26 + max(1, len(self.rows())) * self.ROW)

    def sizeHint(self):
        return QSize(600, self.height())

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = Canvas2D(p)
        w, h = self.width(), self.height()
        c.fillStyle = C.soft
        c.fillRect(0, 0, w, h)
        lab, S = self.lab, self.lab.S
        if S:
            self._draw(c, p, w, h, lab, S)
        p.end()

    def _draw(self, c, p, w, h, lab, S):
        rows = self.rows()
        win = clamp(lab.speed * 4, 1500, 400000)
        t1 = S.t
        t0 = t1 - win
        L = 112
        X = lambda t: L + (t - t0) / win * (w - L - 8)
        f = QFont(); f.setPixelSize(12); f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        fm = QFontMetricsF(f)
        for i, d in enumerate(rows):
            y = 20 + i * self.ROW
            if i % 2 == 0:
                c.fillStyle = qc(C.line, .45)
                c.fillRect(L, y - 8, w - L - 8, 16)
            c.fillStyle = dev_color(lab, d)
            c.fillRect(4, y - 5, 4, 10)
            name = d.name if len(d.name) <= 14 else d.name[:13] + '…'
            p.setPen(qc(C.ink))
            p.drawText(12, int(y + fm.ascent() / 2 - 2), name)
        ri = {d.id: i for i, d in enumerate(rows)}
        blocks = [b for b in S.hist if b['t1'] > t0] + [dict(src=t.src, kind=t.kind, t0=t.t0, t1=S.t, ok=None) for t in S.air]
        for b in blocks:
            i = ri.get(b['src'])
            if i is None:
                continue
            y = 20 + i * self.ROW
            x0 = max(L, X(b['t0']))
            x1 = max(x0 + 1.5, X(b['t1']))
            k = b['kind']
            c.fillStyle = (C.bt if k == 'BT' else qc(C.red, .35) if k == 'NOISE' else C.data if k == 'DATA' else C.green if k == 'ACK' else C.rts)
            c.fillRect(x0, y - 6, x1 - x0, 12)
            if b['ok'] is False and k != 'NOISE' and not (k == 'BT' and not lab.slow_enough):
                c.strokeStyle, c.lineWidth = C.red, 2
                c.strokeRect(x0, y - 6, x1 - x0, 12)
                c.beginPath(); c.moveTo(x0, y - 6); c.lineTo(x1, y + 6); c.stroke()
        p.setPen(qc(C.mute))
        txt = f'{fmt(t1 / 1000, 1)} ms'
        p.drawText(int(w - 8 - fm.horizontalAdvance(txt)), h - 6, txt)
        p.drawText(L, h - 6, f'{fmt(t0 / 1000, 1)} ms')
