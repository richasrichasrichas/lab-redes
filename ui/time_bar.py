"""Controle do tempo: pausa, câmera lenta, velocidade, voltar e avançar eventos, histórico."""
import math

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from labredes.util import clamp, fmt

from .theme import C, bind_css, qc

SP_MIN, SP_MAX = 50, 1e6  # 0,05 ms a 1 s de tempo simulado por segundo real


def slider_to_speed(v):
    return round(SP_MIN * (SP_MAX / SP_MIN) ** (v / 100))


def speed_to_slider(sp):
    return round(math.log(sp / SP_MIN) / math.log(SP_MAX / SP_MIN) * 100)


def speed_text(sp):
    if sp >= 1e6:
        return 'tempo real (1 s por segundo)'
    sim = fmt(sp / 1000, 1 if sp < 10000 else 0) + ' ms' if sp >= 1000 else fmt(sp / 1000, 2) + ' ms'
    return f'{sim} por segundo · {fmt(1e6 / sp)}× mais devagar'


class Marks(QWidget):
    """Tiquinhos vermelhos (falhas) e azuis (Bluetooth) sobre a barra de histórico."""

    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.setFixedHeight(12)

    def paintEvent(self, ev):
        lab = self.lab
        p = QPainter(self)
        w = self.width()
        n = len(lab.SNAPS) + (1 if lab.snap_idx is None else 0)
        if n < 2 or not lab.S:
            p.end()
            return
        times = [x['t'] for x in lab.SNAPS] + ([lab.S.t] if lab.snap_idx is None else [])
        hist = lab.HEAD['hist'] if lab.HEAD else lab.S.hist
        import bisect
        pad = 9
        X = lambda i: pad + i / (n - 1) * (w - 2 * pad)
        for b in hist:
            if b['ok'] is not False or b['t1'] < times[0] or b['kind'] == 'NOISE':
                continue
            i = min(bisect.bisect_left(times, b['t1']), n - 1)
            bt = b['kind'] == 'BT'
            p.fillRect(int(X(i)) - 1, 7 if bt else 0, 2, 5 if bt else 7, qc(C.bt if bt else C.red))
        p.end()


class TimeBar(QFrame):
    time_jumped = pyqtSignal()       # voltou/avançou/restaurou: os painéis precisam redesenhar
    mode_changed = pyqtSignal(str)

    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.setObjectName('timebar')
        self.ss, self.lab = session, session.lab
        v = QVBoxLayout(self)
        v.setContentsMargins(10, 8, 10, 8)
        r1 = QHBoxLayout()
        v.addLayout(r1)
        self.back = QPushButton('⏮'); self.back.setToolTip('Voltar ao momento anterior (←)')
        self.play = QPushButton('❚❚'); self.play.setObjectName('main'); self.play.setToolTip('Pausar (espaço)')
        self.nxt = QPushButton('⏭'); self.nxt.setToolTip('Avançar até o próximo evento (→)')
        for b in (self.back, self.play, self.nxt):
            b.setFixedWidth(54)
            b.setStyleSheet('font-size:18px;')
            r1.addWidget(b)
        clk = QVBoxLayout()
        self.clock = QLabel('0 ms'); self.clock.setStyleSheet('font-size:22px; font-weight:800;')
        self.clock_sub = QLabel('ao vivo'); self.clock_sub.setStyleSheet('font-size:11px;')
        clk.addWidget(self.clock); clk.addWidget(self.clock_sub)
        r1.addLayout(clk)
        sp = QVBoxLayout()
        sp.addWidget(QLabel('Velocidade'))
        self.speed = QSlider(Qt.Orientation.Horizontal); self.speed.setRange(0, 100)
        self.speed_lbl = QLabel()
        sp.addWidget(self.speed); sp.addWidget(self.speed_lbl)
        r1.addLayout(sp, 1)
        self.m_sim = QPushButton('Câmera lenta'); self.m_sim.setCheckable(True)
        self.m_real = QPushButton('Tempo real'); self.m_real.setCheckable(True)
        self.reset = QPushButton('Reiniciar'); self.reset.setToolTip('Zera o tempo e apaga o histórico')
        for b in (self.m_sim, self.m_real, self.reset):
            r1.addWidget(b)
        r2 = QHBoxLayout()
        self.hist0 = QLabel(); self.hist0.setMinimumWidth(60)
        r2.addWidget(self.hist0)
        mid = QVBoxLayout(); mid.setSpacing(0)
        self.marks = Marks(self.lab)
        self.scrub = QSlider(Qt.Orientation.Horizontal)
        mid.addWidget(self.marks); mid.addWidget(self.scrub)
        r2.addLayout(mid, 1)
        r2.addWidget(QLabel('agora'))
        v.addLayout(r2)
        self.note = QLabel(); self.note.setWordWrap(True)
        bind_css(self.note, lambda: f'color:{C.red}; font-weight:600; font-size:12px;')
        v.addWidget(self.note)

        self.back.clicked.connect(self.step_back)
        self.nxt.clicked.connect(self.step_fwd)
        self.play.clicked.connect(self.toggle_play)
        self.speed.valueChanged.connect(lambda x: self.set_speed(slider_to_speed(x)))
        self.m_sim.clicked.connect(lambda: self.set_mode('sim'))
        self.m_real.clicked.connect(lambda: self.set_mode('real'))
        self.reset.clicked.connect(self.do_reset)
        self.scrub.valueChanged.connect(self.on_scrub)

    # ---------- ações ----------
    def set_speed(self, sp):
        lab = self.lab
        lab.speed = clamp(sp, SP_MIN, SP_MAX)
        self.speed.blockSignals(True)
        self.speed.setValue(speed_to_slider(lab.speed))
        self.speed.blockSignals(False)
        self.speed_lbl.setText(speed_text(lab.speed))
        self.m_real.setChecked(lab.speed >= 1e6)
        self.m_sim.setChecked(lab.speed < 1e6)

    def set_mode(self, m):
        self.set_speed(1e6 if m == 'real' else 500)
        self.mode_changed.emit(m)

    def set_play(self, on):
        self.lab.set_running(on)
        self._sync_play()

    def _sync_play(self):
        on = self.lab.running
        self.play.setText('❚❚' if on else '▶')
        self.play.setToolTip('Pausar (espaço)' if on else 'Continuar (espaço)')

    def toggle_play(self):
        self.set_play(not self.lab.running)

    def step_back(self):
        self.lab.step_back()
        self._after_jump()

    def step_fwd(self):
        self.lab.step_fwd()
        self._after_jump()

    def on_scrub(self, v):
        lab = self.lab
        if self._updating:
            return
        if lab.snap_idx is None and v >= len(lab.SNAPS):
            return
        lab.restore_at(v)
        self._after_jump()

    def do_reset(self):
        lab = self.lab
        lab.clear_snaps(); lab.reset_sim(); lab.rebuild()
        self.set_play(True)
        self.time_jumped.emit()

    def _after_jump(self):
        self._sync_play()
        self.time_jumped.emit()
        self.refresh()

    # ---------- atualização por quadro ----------
    _updating = False

    def refresh(self):
        lab = self.lab
        if not lab.S:
            return
        live = lab.snap_idx is None
        n = len(lab.SNAPS) + (1 if live else 0)
        self._updating = True
        self.scrub.setMaximum(max(0, n - 1))
        self.scrub.setValue(n - 1 if live else lab.snap_idx)
        self.scrub.setEnabled(n >= 2)
        self._updating = False
        self.back.setEnabled(n >= 2 and lab.snap_idx != 0)
        self.hist0.setText(f"{fmt(lab.SNAPS[0]['t'] / 1000, 2)} ms" if lab.SNAPS else '')
        self.clock.setText(f'{fmt(lab.S.t / 1000, 3)} ms')
        if live:
            self.clock_sub.setText('ao vivo · o computador não acompanha essa velocidade' if lab.slow_flag else 'ao vivo' if lab.running else 'pausado')
        else:
            self.clock_sub.setText(f'no passado · {len(lab.SNAPS) - 1 - lab.snap_idx} momentos à frente gravados')
        self.clock_sub.setStyleSheet(f"font-size:11px; color:{'' if live else C.red};")
        self.note.setText('' if live else 'Você voltou no tempo. Use ⏭ para rever o que já aconteceu, ou ▶ para continuar daqui: o futuro será simulado de novo e pode sair diferente, porque o backoff é sorteado.')
        self._sync_play()
        self.marks.update()
