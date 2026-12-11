"""Gráficos da janela de teste de rede: latência ao vivo e ocupação dos canais Wi-Fi."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from netprobe.analyze import best_channel, channel_load

from .theme import C, qc


def _font(p, px, bold=False):
    f = QFont()
    f.setPixelSize(px)
    f.setBold(bold)
    p.setFont(f)


class LatencyChart(QWidget):
    """Linhas de tempo de resposta (ms) por destino, desenhadas à medida que chegam."""
    COLORS = {'gateway': 'green', 'internet': 'blue'}
    NAMES = {'gateway': 'roteador', 'internet': 'internet'}

    def __init__(self):
        super().__init__()
        self.series = {}
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(170)

    def clear(self):
        self.series = {}
        self.update()

    def add(self, key, ms):
        self.series.setdefault(key, []).append(ms)
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), qc(C.soft))
        _font(p, 11, True)
        p.setPen(qc(C.ink))
        p.drawText(10, 18, 'Latência (ms)')
        pad_l, pad_r, top, bot = 34, 12, 28, 22
        vals = [v for s in self.series.values() for v in s]
        if not vals:
            _font(p, 12)
            p.setPen(qc(C.mute))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, 'aguardando o teste…')
            p.end()
            return
        ymax = max(10, math.ceil(max(vals) * 1.15 / 10) * 10)
        X = lambda i, n: pad_l + (i / max(1, n - 1)) * (w - pad_l - pad_r)
        Y = lambda v: top + (1 - v / ymax) * (h - top - bot)
        _font(p, 10)
        for k in range(3):
            v = ymax * k / 2
            p.setPen(QPen(qc(C.line), 1))
            p.drawLine(int(pad_l), int(Y(v)), int(w - pad_r), int(Y(v)))
            p.setPen(qc(C.mute))
            p.drawText(2, int(Y(v)) + 4, f'{v:.0f}')
        lx = pad_l
        for key, s in self.series.items():
            col = QColor(getattr(C, self.COLORS.get(key, 'blue')))
            p.setPen(QPen(col, 2.2))
            n = max(len(s), 10)
            pts = [(X(i, n), Y(v)) for i, v in enumerate(s)]
            for a, b in zip(pts, pts[1:]):
                p.drawLine(int(a[0]), int(a[1]), int(b[0]), int(b[1]))
            p.setBrush(col)
            for x, y in pts:
                p.drawEllipse(int(x) - 2, int(y) - 2, 4, 4)
            avg = sum(s) / len(s)
            p.setPen(qc(C.ink))
            _font(p, 11, True)
            p.drawText(int(lx), h - 6, f'■ {self.NAMES.get(key, key)}: {avg:.1f} ms')
            p.setPen(col)
            lx += 150
        p.end()


class ChannelChart(QWidget):
    """Barras com a carga de cada canal (somando as redes vizinhas), marcando o seu canal e o mais livre."""

    def __init__(self):
        super().__init__()
        self.link = None
        self.setFixedHeight(190)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_link(self, link):
        self.link = link
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), qc(C.soft))
        link = self.link
        _font(p, 11, True)
        p.setPen(qc(C.ink))
        if not link or link.get('band') not in ('2.4', '5'):
            p.drawText(10, 18, 'Ocupação dos canais')
            _font(p, 12)
            p.setPen(qc(C.mute))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, 'sem Wi‑Fi para analisar')
            p.end()
            return
        band, nets, own = link['band'], link.get('neighbors') or [], link.get('bssid')
        load = channel_load(nets, band, own)
        rec = best_channel(nets, band, own)
        chans = list(load)
        p.drawText(10, 18, f'Ocupação dos canais · {"2,4" if band == "2.4" else "5"} GHz')
        top, bot, pad = 30, 30, 10
        bw = (w - 2 * pad) / max(1, len(chans))
        to_db = lambda v: 10 * math.log10(v) if v > 0 else -100
        norm = lambda db: max(0.0, min(1.0, (db + 95) / 45))
        _font(p, 10)
        for i, c in enumerate(chans):
            x = pad + i * bw
            frac = norm(to_db(load[c]))
            bh = max(2, frac * (h - top - bot))
            col = QColor(C.red if frac > .66 else C.amber if frac > .33 else C.green)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            r = QRectF(x + 2, h - bot - bh, bw - 4, bh)
            p.drawRoundedRect(r, 3, 3)
            if c == link.get('channel'):
                p.setPen(QPen(qc(C.ink), 2.5))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(r.adjusted(-1, -1, 1, 1), 3, 3)
            p.setPen(qc(C.ink if c in (link.get('channel'), rec) else C.mute))
            p.drawText(QRectF(x, h - bot + 2, bw, 14), Qt.AlignmentFlag.AlignCenter, str(c))
            if c == rec:
                p.setPen(qc(C.green))
                p.drawText(QRectF(x - 6, top - 14, bw + 12, 12), Qt.AlignmentFlag.AlignCenter, '★')
        p.setPen(qc(C.mute))
        p.drawText(10, h - 2, f'contorno = seu canal ({link.get("channel")}) · ★ = canal mais livre ({rec})')
        p.end()
