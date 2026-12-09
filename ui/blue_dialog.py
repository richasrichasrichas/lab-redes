"""Janela do SOC: início da rodada de Blue Team, chamados, diagnóstico e resultado."""
import time

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QStackedWidget, QTabWidget,
                             QTextBrowser, QVBoxLayout, QWidget)

from labredes.blueteam import LEVEL_NAMES, LEVELS
from .blue_html import feed_html, inventory_html, result_html
from .theme import C, bind_css

LEVEL_INFO = {
    1: 'Poucos aparelhos e casos diretos: gêmeo malvado em rede aberta, consumo abusivo, interferência, mais um falso positivo e uma falha de configuração simples.',
    2: 'Rede maior; entram o deauth em massa, o AP ligado ao switch, falsos positivos mais enganosos e canais repetidos.',
    3: 'Rede cheia e todos os casos, inclusive a senha vazada, a combinação de técnicas e a segurança trocada num AP.',
}


class BlueTeamDialog(QDialog):
    start_requested = pyqtSignal(int, str)     # dificuldade, semente ('' = aleatória)
    stop_requested = pyqtSignal()

    def __init__(self, bt, parent=None):
        super().__init__(parent)
        self.bt = bt
        self.setWindowTitle('Blue Team — Central de segurança (SOC)')
        self.resize(520, 700)
        self._page, self._feed_len, self._pick_new = None, -1, False
        v = QVBoxLayout(self)
        title = QLabel('🛡 Central de segurança (SOC)')
        title.setStyleSheet('font-size:22px; font-weight:800;')
        v.addWidget(title)
        self.stack = QStackedWidget()
        v.addWidget(self.stack, 1)
        self.stack.addWidget(self._start_page())
        self.stack.addWidget(self._round_page())
        self.stack.addWidget(self._result_page())

    # ---------- páginas ----------
    def _start_page(self):
        w = QWidget()
        v = QVBoxLayout(w)
        intro = QLabel(
            'Você é o <b>time azul</b>. Uma rede de escritório será gerada ao acaso e, depois de alguns instantes, um <b>NPC atacante</b> '
            'vai acontecer algo: um ataque sorteado, <b>mas nem todo alerta é ataque</b>. Pode ser um falso positivo (atividade legítima que parece ameaça) '
            'ou uma falha de configuração, sem atacante nenhum. Você recebe só o sintoma, como um chamado do helpdesk.<br><br>'
            '<b>Seu trabalho:</b> investigar com o mapa, os Eventos, as Estatísticas e as propriedades dos aparelhos (o diagnóstico automático '
            'fica desligado); <b>dizer o que está acontecendo</b>; e <b>resolver</b> na planta sem derrubar a rede e sem mexer no que é legítimo.')
        intro.setWordWrap(True)
        intro.setTextFormat(Qt.TextFormat.RichText)
        v.addWidget(intro)
        v.addWidget(QLabel('<b>Dificuldade</b>'))
        self.level = QComboBox()
        for k in LEVELS:
            self.level.addItem(LEVEL_NAMES[k], k)
        self.level.setCurrentIndex(1)
        self.level.currentIndexChanged.connect(self._level_text)
        v.addWidget(self.level)
        self.level_info = QLabel()
        self.level_info.setWordWrap(True)
        bind_css(self.level_info, lambda: f'color:{C.mute}; font-size:12px;')
        v.addWidget(self.level_info)
        v.addWidget(QLabel('<b>Semente</b> (opcional, repete uma rodada)'))
        self.seed = QLineEdit()
        self.seed.setPlaceholderText('aleatória')
        self.seed.setMaxLength(12)
        v.addWidget(self.seed)
        note = QLabel('A sua planta atual é guardada e volta quando você encerrar o modo.')
        note.setWordWrap(True)
        bind_css(note, lambda: f'color:{C.mute}; font-size:12px;')
        v.addWidget(note)
        v.addStretch(1)
        go = QPushButton('Iniciar rodada')
        go.setObjectName('main')
        go.clicked.connect(self._go)
        v.addWidget(go)
        self._level_text()
        return w

    def _go(self):
        self._pick_new = False
        self.start_requested.emit(self.level.currentData(), self.seed.text().strip())

    def _level_text(self):
        self.level_info.setText(LEVEL_INFO[self.level.currentData()])

    def _round_page(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.status = QLabel()
        self.status.setObjectName('live')
        self.status.setWordWrap(True)
        v.addWidget(self.status)
        self.tabs = QTabWidget()
        self.feed = QTextBrowser()
        self.inv = QTextBrowser()
        self.tabs.addTab(self.feed, 'Chamados e anotações')
        self.tabs.addTab(self.inv, 'Inventário autorizado')
        v.addWidget(self.tabs, 1)
        v.addWidget(QLabel('<b>O que está acontecendo?</b>'))
        row = QHBoxLayout()
        self.options = QComboBox()
        row.addWidget(self.options, 1)
        self.diag_btn = QPushButton('Declarar diagnóstico')
        self.diag_btn.clicked.connect(self.declare)
        row.addWidget(self.diag_btn)
        v.addLayout(row)
        row = QHBoxLayout()
        self.hint_btn = QPushButton('Pedir dica (−5)')
        self.hint_btn.clicked.connect(self.bt.hint)
        self.check_btn = QPushButton('Conferir resolução')
        self.check_btn.clicked.connect(self.check)
        self.giveup_btn = QPushButton('Desistir')
        self.giveup_btn.clicked.connect(self.bt.give_up)
        for b in (self.hint_btn, self.check_btn, self.giveup_btn):
            row.addWidget(b)
        v.addLayout(row)
        return w

    def _result_page(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.result = QTextBrowser()
        v.addWidget(self.result, 1)
        row = QHBoxLayout()
        again = QPushButton('Nova rodada')
        again.setObjectName('main')
        again.clicked.connect(self._again)
        end = QPushButton('Encerrar o modo e voltar à minha planta')
        end.clicked.connect(self.stop_requested.emit)
        row.addWidget(again)
        row.addWidget(end)
        v.addLayout(row)
        return w

    # ---------- ações ----------
    def declare(self):
        if self.options.currentData():
            self.bt.answer(self.options.currentData())
            self.refresh(True)

    def check(self):
        bt = self.bt
        if bt.state != 'active':
            return
        if bt.contained():
            bt.say('good', 'Resolvido: a rede está de pé e nada mais precisa ser feito.')
        elif not bt.service_ok():
            bt.say('bad', 'Um ponto de acesso oficial está desligado ou foi removido: isso derruba a rede, não resolve.')
        else:
            bt.say('bad', 'Ainda não está resolvido. Continue investigando.')
        self.refresh(True)

    def _again(self):
        self._pick_new = True
        self._page = 'start'
        self.stack.setCurrentIndex(0)

    # ---------- atualização (chamada a cada quadro, com limitação) ----------
    def refresh(self, force=False):
        bt = self.bt
        if self._pick_new and bt.state == 'done':
            return
        if bt.state == 'off':
            if self._page != 'start':
                self._page = 'start'
                self.stack.setCurrentIndex(0)
            return
        page = 'result' if bt.state == 'done' else 'round'
        if page != self._page or force:
            changed = page != self._page
            self._page = page
            self.stack.setCurrentIndex(2 if page == 'result' else 1)
            if changed and page == 'round':
                self.options.clear()
                self.options.addItem('— escolha —', None)
                for k, n in bt.options():
                    self.options.addItem(n, k)
                self.inv.setHtml(inventory_html(bt.ctx['inventory']))
                self._feed_len = -1
            if page == 'result' and bt.result:
                self.result.setHtml(result_html(bt.result))
        if page == 'round':
            if len(bt.feed) != self._feed_len or force:
                self._feed_len = len(bt.feed)
                self.feed.setHtml(feed_html(bt.feed))
            active = bt.state == 'active'
            for b in (self.diag_btn, self.hint_btn):
                b.setEnabled(active)
            self.check_btn.setEnabled(active and bt.diagnosed)
            self.options.setEnabled(active and not bt.diagnosed)
            self.diag_btn.setEnabled(active and not bt.diagnosed)
            self.status.setText(self._status_text())

    def _status_text(self):
        bt = self.bt
        lab = f'Rodada <b>#{bt.seed}</b> · {LEVEL_NAMES[bt.level]}'
        if bt.state == 'waiting':
            return f'🟢 <b>Monitorando.</b> Nenhum alerta por enquanto. {lab}'
        mm, ss = divmod(int(time.monotonic() - bt.attack_wall), 60)
        # antes do diagnóstico, nada sobre a resolução: "já está resolvido" entregaria que não há nada a fazer
        part = ('diagnóstico ✔ · resolução pendente' if bt.diagnosed else 'diagnóstico pendente')
        return f'🔴 <b>Alerta em análise</b> há {mm}:{ss:02d} · {part}. {lab}'
