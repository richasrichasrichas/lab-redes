"""Corte lateral: o eixo vertical da planta (níveis, lajes, paredes, obstáculos e aparelhos por altura)."""
from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from labredes.constants import MATS, WM
from labredes.levels import OBST, quad_of
from labredes.model import is_ap, is_client

from .helpers import dev_color
from .theme import C, qc

LEFT, RIGHT, TOP, BOTTOM = 96, 10, 18, 16


class SectionView(QWidget):
    level_clicked = pyqtSignal(int)

    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.ss, self.lab = session, session.lab
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(360)
        self.setFixedHeight(170)
        self.setToolTip('Corte lateral da planta: todos os aparelhos e obstáculos vistos de lado, por altura. Clique num nível para exibi-lo.')

    def _geo(self):
        L = self.lab.M['levels']
        ztop = max(niv['z'] + niv['h'] for niv in L) + .3
        kx = (self.width() - LEFT - RIGHT) / WM
        kz = (self.height() - TOP - BOTTOM) / ztop
        return kx, kz, ztop

    def _xy(self, x, z):
        kx, kz, _ = self._geo()
        return LEFT + x * kx, self.height() - BOTTOM - z * kz

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        lab = self.lab
        _kx, _kz, ztop = self._geo()
        p.fillRect(self.rect(), qc(C.card))
        small = QFont(self.font()); small.setPointSizeF(8)
        bold = QFont(small); bold.setBold(True)
        p.setFont(bold)
        p.setPen(qc(C.mute))
        p.drawText(8, 12, 'CORTE LATERAL')
        active = lab.M['lv']
        for niv in lab.M['levels']:
            x0, y1 = self._xy(0, niv['z'])
            x1, y0 = self._xy(WM, niv['z'] + niv['h'])
            on = niv['id'] == active
            p.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), qc(C.accent if on else C.line, .13 if on else .35))
            p.setFont(bold if on else small)
            p.setPen(qc(C.ink if on else C.mute))
            p.drawText(QRectF(6, y0, LEFT - 12, y1 - y0), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), f"{niv['name']}\n{niv['z']:g} m")
            slab = MATS.get(niv['slab']) or next(iter(MATS.values()))
            p.setPen(QPen(qc(C.ink if niv['z'] == 0 else slab['col']), 3 if niv['z'] else 2))
            p.drawLine(int(x0), int(y1), int(x1), int(y1))
        # paredes (projetadas: ocupam o intervalo em x da parede, na altura do pé-direito)
        for w in lab.M['walls']:
            niv = lab.level(w.get('lv', 0))
            m = MATS.get(w['mat'])
            if not m:
                continue
            xa, xb = sorted((w['x1'], w['x2']))
            ax, ay = self._xy(xa, niv['z'])
            bx, by = self._xy(xb, niv['z'] + niv['h'])
            r = QRectF(ax, by, max(2.0, bx - ax), ay - by)
            p.fillRect(r, qc(m['col'], .45 if w.get('lv', 0) == active else .22))
        # obstáculos
        for o in lab.M['obst']:
            niv = lab.level(o.get('lv', 0))
            xs = [q[0] for q in quad_of(o)]
            ax, ay = self._xy(min(xs), niv['z'] + o['z0'])
            bx, by = self._xy(max(xs), niv['z'] + max(o['z1'], o['z0']))
            col = OBST.get(o['kind'], OBST['duct'])['col']
            r = QRectF(ax, by, max(2.0, bx - ax), max(3.0, ay - by))
            p.fillRect(r, qc(col, .9 if o.get('lv', 0) == active else .4))
        # aparelhos
        p.setFont(small)
        for d in lab.devs:
            x, y = self._xy(d.x, lab.dev_z(d))
            on = lab.dev_lv(d) == active
            col = QColor(dev_color(lab, d))
            col.setAlphaF(1 if on else .4)
            p.setPen(QPen(qc(C.ink, 1 if on else .4), 1))
            p.setBrush(col)
            if is_ap(d):
                p.drawRect(QRectF(x - 4, y - 4, 8, 8))
            else:
                p.drawEllipse(QRectF(x - 3.5, y - 3.5, 7, 7))
            if is_ap(d) or (is_client(d) and on and len(lab.devs) < 14):
                p.setPen(qc(C.ink, 1 if on else .4))
                p.drawText(QRectF(x - 40, y - 17, 80, 12), int(Qt.AlignmentFlag.AlignCenter), d.name)
        # régua da altura
        p.setPen(qc(C.mute))
        p.setFont(small)
        step = 1 if ztop <= 6 else 3
        z = 0
        while z <= ztop:
            _, y = self._xy(0, z)
            p.drawLine(LEFT - 4, int(y), LEFT, int(y))
            z += step
        p.setPen(QPen(qc(C.line), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(self.rect().adjusted(0, 0, -1, -1))

    def mousePressEvent(self, ev):
        if ev.button() != Qt.MouseButton.LeftButton:
            return
        _kx, kz, _ = self._geo()
        z = (self.height() - BOTTOM - ev.position().y()) / kz
        for niv in self.lab.M['levels']:
            if niv['z'] <= z < niv['z'] + niv['h']:
                self.level_clicked.emit(niv['id'])
                return
