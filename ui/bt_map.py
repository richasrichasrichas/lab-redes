"""Mapa dos 79 canais Bluetooth, com os canais evitados pelo AFH e os canais Wi-Fi."""
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QWidget

from labredes.constants import ALL79
from labredes.model import ap_on
from labredes.propagation import fc_of
from .canvas2d import Canvas2D
from .helpers import ap_color
from .theme import C, qc


class BtMap(QWidget):
    def __init__(self, lab, dev_id):
        super().__init__()
        self.lab, self.dev_id = lab, dev_id
        self.setFixedHeight(64)

    def paintEvent(self, ev):
        lab = self.lab
        d = lab.by_id(self.dev_id)
        p = QPainter(self)
        if not d:
            p.end()
            return
        c = Canvas2D(p)
        sx = self.width() / 320
        af = lab.BTAFH.get(d.id)
        use = af['allowed'] if d.afh is not False and af else ALL79
        cur = lab.st(d.id).txing.btch if lab.S and lab.st(d.id).txing else None
        for k in ALL79:
            on = cur == k
            c.fillStyle = qc('#e6261f') if on else qc(C.bt if k in use else '#9aa3ad', 1 if k in use else .45)
            c.fillRect(k * 4 * sx, 0 if on else 14, 3 * sx, 30 if on else 16)
        for a in [a for a in lab.APS if a.band == '2.4']:
            c.fillStyle = ap_color(lab, a.id)
            c.fillRect((fc_of('2.4', a.ch) - 10 - 2402) * 4 * sx, 34, 80 * sx, 8)
            c.text(f'Wi‑Fi {a.ch}', (fc_of('2.4', a.ch) - 2402) * 4 * sx, 54, size=10, halo=False)
        p.end()
