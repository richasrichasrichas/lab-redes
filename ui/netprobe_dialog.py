"""Janela "Testar minha rede": mede a conexão do próprio computador e explica o resultado."""
import json

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QProgressBar,
                             QPushButton, QTextBrowser, QVBoxLayout, QWidget)

from netprobe import STEPS
from netprobe.to_simulation import build as build_simulation
from .net_charts import ChannelChart, LatencyChart
from .net_report_html import progress_html, report_html, report_text
from .net_worker import NetWorker
from .theme import C


class NetProbeDialog(QDialog):
    open_in_simulation = pyqtSignal(object, str)   # função construtora, texto da dica

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Testar minha rede')
        self.resize(1080, 760)
        self.worker = None
        self.rep = None
        self.done_steps = set()
        v = QVBoxLayout(self)
        title = QLabel('Testar minha rede')
        title.setStyleSheet('font-size:24px; font-weight:800;')
        sub = QLabel('Usa a placa de rede deste computador para medir a conexão onde você está: sinal e canais do Wi‑Fi, '
                     'latência, perda, DNS, caminho até a internet e velocidade.')
        sub.setWordWrap(True)
        sub.setStyleSheet(f'color:{C.mute};')
        v.addWidget(title)
        v.addWidget(sub)

        top = QHBoxLayout()
        self.start_btn = QPushButton('▶  Iniciar teste')
        self.start_btn.setObjectName('main')
        self.start_btn.setMinimumHeight(38)
        self.stop_btn = QPushButton('Parar')
        self.stop_btn.setEnabled(False)
        self.speed_chk = QCheckBox('Incluir velocidade (baixa até 25 MB)')
        self.speed_chk.setChecked(True)
        top.addWidget(self.start_btn)
        top.addWidget(self.stop_btn)
        top.addWidget(self.speed_chk)
        top.addStretch(1)
        v.addLayout(top)
        self.bar = QProgressBar()
        self.bar.setRange(0, len(STEPS))
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.bar.setStyleSheet(f'QProgressBar {{ background:{C.line}; border-radius:4px; }} QProgressBar::chunk {{ background:{C.red}; border-radius:4px; }}')
        v.addWidget(self.bar)

        body = QHBoxLayout()
        v.addLayout(body, 1)
        self.browser = QTextBrowser()
        self.browser.setHtml(f'<body style="color:{C.mute}; font-size:13px;"><p>Clique em <b>Iniciar teste</b>. O teste leva cerca de 30 segundos.</p></body>')
        body.addWidget(self.browser, 1)
        side = QVBoxLayout()
        self.lat = LatencyChart()
        self.chan = ChannelChart()
        side.addWidget(self.lat)
        side.addWidget(self.chan)
        self.speed_lbl = QLabel('')
        self.speed_lbl.setStyleSheet('font-size:22px; font-weight:800;')
        side.addWidget(self.speed_lbl)
        side.addStretch(1)
        w = QWidget()
        w.setLayout(side)
        w.setFixedWidth(380)
        body.addWidget(w)

        bottom = QHBoxLayout()
        self.copy_btn = QPushButton('Copiar relatório')
        self.save_btn = QPushButton('Salvar relatório…')
        self.sim_btn = QPushButton('Levar para a simulação')
        self.sim_btn.setToolTip('Monta no simulador o seu AP, este computador e as redes vizinhas, com os canais e sinais medidos')
        for b in (self.copy_btn, self.save_btn, self.sim_btn):
            b.setEnabled(False)
            bottom.addWidget(b)
        bottom.addStretch(1)
        note = QLabel('Envia pings e consultas DNS a servidores públicos (Cloudflare, Google); o teste de velocidade baixa um arquivo da Cloudflare. Nada do seu computador é enviado.')
        note.setWordWrap(True)
        note.setStyleSheet(f'color:{C.mute}; font-size:11px;')
        v.addLayout(bottom)
        v.addWidget(note)

        self.start_btn.clicked.connect(self.start)
        self.stop_btn.clicked.connect(self.stop)
        self.copy_btn.clicked.connect(self.copy)
        self.save_btn.clicked.connect(self.save)
        self.sim_btn.clicked.connect(self.to_sim)

    # ---------- execução ----------
    def start(self):
        if self.worker and self.worker.isRunning():
            return
        self.rep, self.done_steps = None, set()
        self.lat.clear()
        self.chan.set_link(None)
        self.speed_lbl.setText('')
        self.bar.setValue(0)
        for b in (self.copy_btn, self.save_btn, self.sim_btn):
            b.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.browser.setHtml(f'<body style="color:{C.ink}; font-size:13px;">{progress_html(set(), "iface")}</body>')
        self.worker = NetWorker(self.speed_chk.isChecked(), self)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished_report.connect(self.on_done)
        self.worker.start()

    def stop(self):
        if self.worker:
            self.worker.stop()
        self.stop_btn.setEnabled(False)

    def on_progress(self, key, state, data):
        if state == 'sample':
            if key == 'speed':
                self.speed_lbl.setText(f'⬇ {data:.1f} Mbps')
            else:
                self.lat.add(key, data)
            return
        if state == 'done':
            self.done_steps.add(key)
            self.bar.setValue(len(self.done_steps))
            if key == 'wifi' and data:
                self.chan.set_link(data)
        running = next((k for k, _ in STEPS if k not in self.done_steps), None)
        self.browser.setHtml(f'<body style="color:{C.ink}; font-size:13px;">{progress_html(self.done_steps, running)}</body>')

    def on_done(self, rep):
        self.rep = rep
        self.bar.setValue(len(STEPS))
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.browser.setHtml(report_html(rep))
        self.chan.set_link(rep.get('wifi'))
        for b in (self.copy_btn, self.save_btn):
            b.setEnabled(True)
        self.sim_btn.setEnabled(build_simulation(rep) is not None)
        sp = rep.get('speed')
        if sp and sp.get('mbps'):
            self.speed_lbl.setText(f'⬇ {sp["mbps"]:.1f} Mbps')

    # ---------- relatório ----------
    def copy(self):
        if self.rep:
            QGuiApplication.clipboard().setText(report_text(self.rep))

    def save(self):
        if not self.rep:
            return
        path, flt = QFileDialog.getSaveFileName(self, 'Salvar relatório', 'relatorio-rede.txt', 'Texto (*.txt);;JSON (*.json)')
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as f:
                if path.lower().endswith('.json'):
                    json.dump(self.rep, f, ensure_ascii=False, indent=2, default=list)
                else:
                    f.write(report_text(self.rep))
        except OSError as e:
            QMessageBox.warning(self, 'Erro ao salvar', str(e))

    def to_sim(self):
        b = build_simulation(self.rep) if self.rep else None
        if b:
            w = self.rep['wifi']
            self.open_in_simulation.emit(b, f'<b>Sua rede medida.</b> “{w["ssid"]}” no canal {w["channel"]} ({"5" if w["band"] == "5" else "2,4"} GHz), '
                                          f'com {len(w.get("neighbors", []))} redes vizinhas ao redor (as 5 mais fortes). Distâncias estimadas pelo sinal medido; '
                                          'mude canais e potências para ver o efeito.')
            self.accept()

    def closeEvent(self, ev):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(3000)
        super().closeEvent(ev)
