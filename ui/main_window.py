"""Janela principal: junta planta, paleta, controle de tempo, linha do tempo e painéis."""
import copy
import json
import time
from html import escape as esc

from PyQt6.QtCore import QEvent, QObject, Qt, QTimer
from PyQt6.QtGui import QAction, QIcon, QKeySequence, QPixmap
from PyQt6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from labredes import SCEN, library
from labredes.blueteam import BlueTeam
from labredes.util import dBm, fmt
from netprobe.to_simulation import build as build_net
from netprobe.to_simulation import describe

from . import storage
from .blue_dialog import BlueTeamDialog
from .floorplan_dialog import FloorplanDialog
from .level_bar import LevelBar, LevelDialog
from .material_dialog import MaterialDialog
from .net_worker import NetWorker
from .netprobe_dialog import NetProbeDialog
from .palette_bar import PaletteBar
from .plan_view import PlanView
from .ramp_legend import RampLegend
from .resources import resource_path
from .section_view import SectionView
from .session import Session
from .side_panel import SidePanel
from .theme import C, bind_css, bind_text
from .theme_dialog import ThemeDialog
from .time_bar import TimeBar
from .timeline_view import TimelineView

LAYERS = [('rssi', 'Sinal (RSSI)'), ('sinr', 'Qualidade (SINR)'), ('rate', 'Taxa possível'), ('cell', 'Células dos APs'), ('none', 'Nenhuma')]
PROBE_IDLE = 'Passe o cursor sobre a planta para medir o sinal em cada ponto.'


class MainWindow(QMainWindow):
    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.blue = BlueTeam(lab)
        self._backup, self._blue_dlg = None, None      # planta do usuário guardada durante uma rodada de Blue Team
        self.ss = Session(lab)
        self.setWindowTitle('Laboratório de redes sem fio')
        self.setWindowIcon(QIcon(resource_path('assets', 'icon.png')))
        self.resize(1480, 940)
        self._build()
        self._connect()
        self._last = time.monotonic()
        self._last_rebuild = 0.0
        self._last_panel = 0.0
        self._save_timer = QTimer(self, singleShot=True, interval=400, timeout=self.save)
        self._undo, self._redo, self._cur, self._save_failed = [], [], None, False
        self.timer = QTimer(self, interval=16, timeout=self.tick)
        QApplication.instance().installEventFilter(self)

    # ---------- montagem ----------
    def _build(self):
        ss = self.ss
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.addLayout(self._header())
        bar = QHBoxLayout()
        bar.addWidget(QLabel('<b>Cenário</b>'))
        self.scen = QComboBox()
        for k, v in SCEN.items():
            self.scen.addItem(v[0], k)
        bar.addWidget(self.scen)
        bar.addSpacing(12)
        bar.addWidget(QLabel('<b>Pessoas andam</b>'))
        self.walk = QComboBox()
        self.walk.addItem('na velocidade da tela (para ver)', 'screen')
        self.walk.addItem('no tempo simulado (exato)', 'sim')
        bar.addWidget(self.walk)
        bar.addStretch(1)
        outer.addLayout(bar)
        self.tip = QLabel()
        self.tip.setObjectName('tip')
        self.tip.setWordWrap(True)
        self.tip.setTextFormat(Qt.TextFormat.RichText)
        outer.addWidget(self.tip)
        self.palette_bar = PaletteBar(ss)
        outer.addWidget(self.palette_bar)

        body = QHBoxLayout()
        outer.addLayout(body, 1)
        # coluna da esquerda (rola se a janela for baixa)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 8, 0)
        self.timebar = TimeBar(ss)
        lv.addWidget(self.timebar)
        self.levelbar = LevelBar(self.lab)
        lv.addWidget(self.levelbar)
        self.plan = PlanView(ss)
        lv.addWidget(self.plan)
        self.hint = QLabel(self.plan)
        self.hint.move(10, 10)
        self.hint.setStyleSheet('background:rgba(128,128,128,40); border-radius:8px; padding:3px 10px; font-weight:600;')
        self.hint.hide()
        self.probe = QLabel(PROBE_IDLE)
        self.probe.setTextFormat(Qt.TextFormat.RichText)
        bind_css(self.probe, lambda: f'color:{C.mute};')
        lv.addWidget(self.probe)
        row = QHBoxLayout()
        row.addWidget(QLabel('<b>Mapa</b>'))
        self.layer = QComboBox()
        for k, t in LAYERS:
            self.layer.addItem(t, k)
        row.addWidget(self.layer)
        self.hid = QCheckBox('Marcar nós ocultos')
        self.hid.setChecked(True)
        row.addWidget(self.hid)
        self.under_chk = QCheckBox('Planta de fundo')
        self.under_chk.setChecked(True)
        self.under_chk.toggled.connect(self._under_visible)
        self.under_op = QSlider(Qt.Orientation.Horizontal)
        self.under_op.setRange(10, 100)
        self.under_op.setFixedWidth(90)
        self.under_op.setToolTip('Opacidade da planta de fundo')
        self.under_op.valueChanged.connect(self._under_opacity)
        row.addWidget(self.under_chk)
        row.addWidget(self.under_op)
        self._sync_under()
        row.addStretch(1)
        self.legend = RampLegend()
        row.addWidget(self.legend)
        lv.addLayout(row)
        self.section = SectionView(ss)
        lv.addWidget(self.section)
        self.levelbar.level_chosen.connect(self.choose_level)
        self.section.level_clicked.connect(self.choose_level)
        self.levelbar.add_clicked.connect(self.add_level)
        self.levelbar.edit_clicked.connect(self.edit_levels)
        self.levelbar.section_toggled.connect(self._section_visible)
        ss.level_changed.connect(self._levels_refresh)
        self._section_visible(True)
        head = QHBoxLayout()
        head.addWidget(QLabel('<b>Linha do tempo do ar</b>'))
        head.addStretch(1)
        sub = QLabel('cada linha é um aparelho; blocos riscados falharam')
        bind_css(sub, lambda: f'color:{C.mute}; font-size:12px;')
        head.addWidget(sub)
        lv.addLayout(head)
        self.timeline = TimelineView(ss)
        lv.addWidget(self.timeline)
        keys = QLabel()
        bind_text(keys, lambda: (
            f'<span style="color:{C.data};">■</span> DATA &nbsp; <span style="color:{C.green};">■</span> ACK &nbsp; <span style="color:{C.rts};">■</span> RTS / CTS &nbsp; '
            f'<span style="color:{C.red};">■</span> micro-ondas &nbsp; <span style="color:{C.bt};">■</span> Bluetooth &nbsp; <span style="color:{C.red};">☒</span> falhou'))
        bind_css(keys, lambda: f'color:{C.mute}; font-size:12px;')
        lv.addWidget(keys)
        lv.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(left)
        body.addWidget(scroll, 1)
        self.side = SidePanel(ss)
        self.side.setFixedWidth(460)
        body.addWidget(self.side)

        t = self.menuBar().addMenu('&Ferramentas')
        a = QAction('Testar minha rede…', self)
        a.setShortcut('Ctrl+T')
        a.triggered.connect(self.open_netprobe)
        t.addAction(a)
        for text, fn, key in [('Modo Blue Team (treino de defesa)…', self.open_blue, 'Ctrl+Shift+B'),
                              ('Materiais e tipos de parede…', self.open_materials, 'Ctrl+Shift+M'),
                              ('Aparência e temas de cores…', self.open_themes, 'Ctrl+Shift+T'),
                              ('Importar minha rede para o sandbox', self.quick_import, 'Ctrl+Shift+I'),
                              ('Importar relatório de rede (.json)…', self.import_report, None)]:
            a = QAction(text, self)
            if key:
                a.setShortcut(key)
            a.triggered.connect(fn)
            t.addAction(a)
        m = self.menuBar().addMenu('&Arquivo')
        for text, fn, key in [('Desfazer', self.undo, QKeySequence.StandardKey.Undo),
                              ('Refazer', self.redo, QKeySequence.StandardKey.Redo),
                              ('Abrir planta…', self.open_file, QKeySequence.StandardKey.Open),
                              ('Salvar planta como…', self.save_as, QKeySequence.StandardKey.SaveAs),
                              ('Importar planta baixa (PDF, DXF, DWG, imagem)…', self.import_floorplan, 'Ctrl+Shift+P'),
                              ('Remover planta de fundo', self.remove_underlay, None),
                              ('Sair', self.close, QKeySequence.StandardKey.Quit)]:
            a = QAction(text, self)
            if key:
                a.setShortcut(key)
            a.triggered.connect(fn)
            m.addAction(a)

    def _header(self):
        row = QHBoxLayout()
        row.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(QPixmap(resource_path('assets', 'icon.png')).scaled(
            52, 52, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        row.addWidget(logo)
        col = QVBoxLayout()
        col.setSpacing(0)
        title = QLabel('Laboratório de redes sem fio')
        title.setStyleSheet('font-size:28px; font-weight:800;')
        sub = QLabel('Monte uma rede como no Packet Tracer e veja a camada física e o acesso ao meio acontecendo.')
        bind_css(sub, lambda: f'color:{C.mute};')
        col.addWidget(title)
        col.addWidget(sub)
        row.addLayout(col, 1)
        self.blue_btn = QPushButton('🛡  Blue Team')
        self.blue_btn.setObjectName('main')
        self.blue_btn.setMinimumHeight(38)
        self.blue_btn.setToolTip('Treino de defesa: um atacante age na rede e você precisa resolver (Ctrl+Shift+B)')
        self.blue_btn.clicked.connect(self.open_blue)
        row.addWidget(self.blue_btn)
        self.net_btn = QPushButton('📡  Testar minha rede')
        self.net_btn.setObjectName('main')
        self.net_btn.setMinimumHeight(38)
        self.net_btn.setToolTip('Mede a conexão deste computador (Ctrl+T)')
        self.net_btn.clicked.connect(self.open_netprobe)
        row.addWidget(self.net_btn)
        return row

    def _connect(self):
        ss = self.ss
        self.scen.activated.connect(lambda i: self.load_scenario(self.scen.itemData(i)))
        self.walk.activated.connect(lambda i: setattr(self.lab, 'move_screen', self.walk.itemData(i) == 'screen'))
        self.layer.activated.connect(self.on_layer)
        self.hid.toggled.connect(lambda v: setattr(ss, 'show_hidden', v))
        ss.hint_changed.connect(self.on_hint)
        ss.probe_changed.connect(self.update_probe)
        ss.plan_changed.connect(self.on_plan_changed)
        self.timebar.time_jumped.connect(lambda: self.side.render(True))
        self.timebar.mode_changed.connect(lambda m: self.side.set_tab('log') if m == 'sim' else None)

    # ---------- início ----------
    def start(self):
        saved = storage.read()
        if saved and saved['devs'] and self._load_data(saved, avisar=False):
            self.scen.setCurrentIndex(self.scen.findData('vazio'))
        else:
            self.load_scenario('oculto')
            self.scen.setCurrentIndex(self.scen.findData('oculto'))
        self.timebar.set_mode('sim')
        self.timebar.set_play(True)
        self.legend.set_layer(self.ss.layer)
        self.timer.start()

    def load_scenario(self, key, data=None):
        if not self._leave_blue():
            return
        lab, ss = self.lab, self.ss
        lab.load(None if data else SCEN[key][2], data)
        ss.sel, ss.pending, ss.drag = None, None, None
        ss.set_tool('select')
        if data:
            self.tip.setText('<b>Planta salva.</b> Continuando de onde você parou.')
        else:
            self.tip.setText(f'<b>{esc(SCEN[key][0])}.</b> {esc(SCEN[key][1])}')
        self._refresh_after_load()
        self._undo, self._redo, self._cur = [], [], self._snapshot()    # planta nova, histórico novo
        self.save()

    def _refresh_after_load(self):
        self.timeline.sync_height()
        self._sync_under()
        self.palette_bar.rebuild_walls()
        self._levels_refresh()
        self.side.set_tab('props')
        self.side.props.rebuild()
        self.side.render(True)

    # ---------- teste da rede real ----------
    def open_netprobe(self):
        if getattr(self, '_net', None) is None:
            self._net = NetProbeDialog(self)
            self._net.open_in_simulation.connect(self.load_builder)
        self._net.show()
        self._net.raise_()
        self._net.activateWindow()

    def load_builder(self, builder, tip):
        """Joga uma situação (função construtora) no sandbox e dispara o ping combinado, se houver."""
        if not self._leave_blue():
            return
        lab, ss = self.lab, self.ss
        lab.load(builder)
        ss.sel, ss.pending, ss.drag = None, None, None
        ss.set_tool('select')
        self.tip.setText(tip)
        self.scen.setCurrentIndex(self.scen.findData('vazio'))
        self.timeline.sync_height()
        self.side.set_tab('diag')
        pair = getattr(builder, 'ping', None)
        if pair:
            src = next((d for d in lab.devs if d.name == pair[0]), None)
            dst = next((d for d in lab.devs if d.name == pair[1]), None)
            if src and dst:
                lab.send_pdu(src.id, dst.id)
        self.save()

    # ---------- planta baixa de fundo ----------
    def import_floorplan(self):
        if self.blue.state in ('waiting', 'active'):
            QMessageBox.information(self, 'Rodada em andamento', 'Encerre a rodada de Blue Team antes de importar uma planta.')
            return
        dlg = FloorplanDialog(self)
        if dlg.exec() and dlg.result_data:
            self.apply_floorplan(dlg.result_data)

    # ---------- níveis ----------
    def _section_visible(self, on=None):
        on = self.levelbar.cut.isChecked() if on is None else on
        self.section.setVisible(on and (len(self.lab.M['levels']) > 1 or bool(self.lab.M['obst']) or any(d.z is not None for d in self.lab.devs)))

    def _levels_refresh(self):
        self.levelbar.refresh()
        self._section_visible()
        self._sync_under()
        self.side.props.rebuild()
        self.plan.update()
        self.section.update()

    def choose_level(self, lv):
        self.lab.set_view_level(lv)
        self.ss.sel, self.ss.pending, self.ss.drag = None, None, None
        self._levels_refresh()

    def add_level(self):
        lab = self.lab
        n = lab.add_level()
        lab.set_view_level(n['id'])
        self.tip.setText(f'<b>{esc(n["name"])}</b> criado na cota {n["z"]:g} m. Desenhe paredes e aparelhos nele; o corte lateral mostra todos os níveis. '
                         'Em “Níveis…” dá para mudar nomes, alturas e o tipo da laje.')
        self._levels_refresh()
        self.save()

    def edit_levels(self):
        lab = self.lab
        usage = {niv['id']: sum(1 for d in lab.devs if lab.dev_lv(d) == niv['id']) + sum(1 for w in lab.M['walls'] if w.get('lv', 0) == niv['id'])
                 + sum(1 for o in lab.M['obst'] if o.get('lv', 0) == niv['id']) for niv in lab.M['levels']}
        dlg = LevelDialog(lab.M['levels'], usage, self)
        if not (dlg.exec() and dlg.result_levels):
            return
        for i in dlg.removed:
            lab.remove_level(i)
        lab.set_levels(dlg.result_levels)
        lab.rebuild()
        self.ss.sel = None
        self._levels_refresh()
        self.side.render(True)
        self.save()

    def apply_floorplan(self, res):
        """Põe o desenho importado de fundo da planta (só referência: nunca cria paredes)."""
        lab = self.lab
        lab.M['under'][str(lab.M['lv'])] = res['under']          # cada nível tem o seu fundo
        self.ss.sel = None
        lab.dirty = True
        self._sync_under()
        self.tip.setText(f'<b>Planta importada.</b> “{esc(res["under"]["name"])}” está de fundo na escala certa'
                         + '. Desenhe as paredes por cima com as ferramentas de parede.'
                         + ' Posicione os APs e use a camada “Sinal” do mapa de calor para estudar a cobertura.')
        self.plan.update()
        self.save()

    def remove_underlay(self):
        if self.lab.M['under'].pop(str(self.lab.M['lv']), None):
            self._sync_under()
            self.plan.update()
            self.save()

    def _sync_under(self):
        u = self.lab.M['under'].get(str(self.lab.M['lv']))
        for w in (self.under_chk, self.under_op):
            w.setVisible(bool(u))
        if u:
            self.under_chk.blockSignals(True)
            self.under_op.blockSignals(True)
            self.under_chk.setChecked(u.get('visible', True))
            self.under_op.setValue(round(u.get('opacity', .55) * 100))
            self.under_chk.blockSignals(False)
            self.under_op.blockSignals(False)

    def _cur_under(self):
        return self.lab.M['under'].get(str(self.lab.M['lv']))

    def _under_visible(self, v):
        if self._cur_under():
            self._cur_under()['visible'] = v
            self.plan.update()
            self._save_timer.start()

    def _under_opacity(self, v):
        if self._cur_under():
            self._cur_under()['opacity'] = v / 100
            self.plan.update()
            self._save_timer.start()

    # ---------- modo Blue Team ----------
    def _leave_blue(self):
        """Antes de trocar a planta: encerra a rodada de Blue Team (pede confirmação se estiver valendo)."""
        if self.blue.state in ('waiting', 'active'):
            if QMessageBox.question(self, 'Rodada em andamento', 'Há uma rodada de Blue Team em andamento. Encerrá-la e trocar a planta?') \
                    != QMessageBox.StandardButton.Yes:
                return False
            self.blue.stop()
        if self.blue.state == 'done':
            self.blue.stop()
        self._backup = None
        return True

    def open_blue(self):
        if self._blue_dlg is None:
            self._blue_dlg = BlueTeamDialog(self.blue, self)
            self._blue_dlg.start_requested.connect(self.blue_start)
            self._blue_dlg.stop_requested.connect(self.blue_stop)
        self._blue_dlg.refresh(True)
        self._blue_dlg.show()
        self._blue_dlg.raise_()
        self._blue_dlg.activateWindow()

    def blue_start(self, level, seed):
        if self._backup is None:
            self._backup = copy.deepcopy(self.lab.to_json())
        self.blue.start(level, seed=seed or None)
        ss = self.ss
        ss.sel, ss.pending, ss.drag = None, None, None
        ss.set_tool('select')
        self.tip.setText('<b>Blue Team.</b> A rede está normal por enquanto. Veja o inventário na janela do SOC, observe e espere o primeiro chamado.')
        self.scen.setCurrentIndex(self.scen.findData('vazio'))
        self.timeline.sync_height()
        self.timebar.set_speed(self.lab.speed)
        self.side.set_tab('log')
        self.side.render(True)
        self._blue_dlg.refresh(True)

    def blue_stop(self):
        self.blue.stop()
        data, self._backup = self._backup, None
        if data:
            self.load_scenario(None, data)
        self._blue_dlg.refresh(True)

    def open_materials(self):
        if self.blue.state in ('waiting', 'active'):
            QMessageBox.information(self, 'Rodada em andamento', 'Encerre a rodada de Blue Team antes de mexer nos materiais.')
            return
        walls = self.lab.M['walls']
        usage = dict(types={k: sum(1 for w in walls if w['mat'] == k) for k in library.MATS},
                     fills={k: sum(1 for w in walls if w.get('fill') == k) for k in library.MATERIALS})
        dlg = MaterialDialog(library.current(), usage, self)
        if dlg.exec() and dlg.result_lib:
            self.lab.set_library(dlg.result_lib)
            self.lab.rebuild()                         # as perdas mudaram: refaz mapa de calor, associações e alcance
            self.palette_bar.rebuild_walls()
            self.side.props.rebuild()
            self.side.render(True)
            self.plan.update()
            self.tip.setText('<b>Biblioteca de materiais atualizada.</b> As paredes já usam as novas perdas; o mapa de calor foi refeito.')
            self.save()

    def open_themes(self):
        if getattr(self, '_themes', None) is None:
            self._themes = ThemeDialog(QApplication.instance(), self)
        self._themes.refresh_list()
        self._themes.show()
        self._themes.raise_()
        self._themes.activateWindow()

    def quick_import(self):
        """Lê placa, Wi-Fi e vizinhança em poucos segundos e joga no sandbox, sem o teste completo."""
        if getattr(self, '_quick', None) and self._quick.isRunning():
            return
        self._quick = NetWorker(False, self, quick=True)
        dlg = QProgressDialog('Lendo a sua rede (Wi‑Fi, vizinhança, roteador)…', 'Cancelar', 0, 0, self)
        dlg.setWindowTitle('Importar minha rede')
        dlg.setMinimumDuration(0)
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.canceled.connect(self._quick.stop)

        def done(rep):
            dlg.close()
            if rep.get('cancelled'):
                return
            self._load_report(rep)
        self._quick.finished_report.connect(done)
        self._quick.start()
        dlg.show()

    def import_report(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Importar relatório de rede', '', 'Relatório (*.json)')
        if not path:
            return
        try:
            with open(path, encoding='utf-8') as f:
                rep = json.load(f)
            if not isinstance(rep, dict):
                raise ValueError
        except (OSError, ValueError):
            QMessageBox.warning(self, 'Arquivo inválido', 'Esse arquivo não parece ser um relatório salvo pelo teste de rede.')
            return
        self._load_report(rep)

    def _load_report(self, rep):
        try:
            b = build_net(rep)
        except (KeyError, TypeError, ValueError):
            b = None
        if not b:
            QMessageBox.information(self, 'Nada para importar', 'Não encontrei uma conexão Wi‑Fi ou cabeada ativa neste relatório. Conecte‑se a uma rede e tente de novo.')
            return
        self.load_builder(b, describe(rep))

    # ---------- reações ----------
    def on_layer(self, i):
        self.ss.layer = self.layer.itemData(i)
        self.lab.heat_dirty = True
        self.legend.set_layer(self.ss.layer)

    def on_hint(self, text):
        self.hint.setText(text)
        self.hint.setVisible(bool(text))
        self.hint.adjustSize()
        self.hint.setMaximumWidth(max(100, self.plan.width() - 20))

    def on_plan_changed(self, resize_tl):
        if resize_tl:
            self.timeline.sync_height()
        self._save_timer.start()

    def update_probe(self):
        m = self.ss.mouse
        if not m:
            self.probe.setText(PROBE_IDLE)
            return
        lab = self.lab
        r = lab.probe(*m)
        if not r:
            self.probe.setText(f'{fmt(m[0], 1)} m, {fmt(m[1], 1)} m · nenhum AP')
            return
        w = f" · {r['nwalls']} parede{'s' if r['nwalls'] > 1 else ''} (−{r['wloss']} dB)" if r['nwalls'] else ''
        self.probe.setText(f"<b>{fmt(m[0], 1)} m, {fmt(m[1], 1)} m</b> · melhor AP: {esc(r['ap'].name)} {dBm(r['rssi'])} · SNR {fmt(r['snr'])} dB · "
                           f"SINR {fmt(r['sinr'])} dB · {str(r['rate']) + ' Mbps' if r['rate'] else 'sem conexão'}{w}")

    # ---------- arquivos ----------
    def save(self):
        if self._backup is not None:        # durante o Blue Team a planta do usuário no disco fica intocada
            return
        self._record()
        try:
            storage.save(self.lab)
            self._save_failed = False
        except OSError as e:
            if not self._save_failed:       # avisa uma vez por sequência de falhas, sem encher a tela
                self.ss.say(f'Não consegui salvar a planta automaticamente ({e.strerror or e}). Use Arquivo ▸ Salvar planta como… para não perder o trabalho.')
            self._save_failed = True

    # ---------- desfazer e refazer ----------
    UNDO_MAX = 100

    def _snapshot(self):
        d = self.lab.to_json()
        d.pop('under', None)                     # o fundo (PNG em base64) é grande e não muda ao editar a planta
        return json.dumps(d, separators=(',', ':'))

    def _record(self):
        """Chamado a cada gravação: se a planta mudou desde a última, guarda a anterior para desfazer.
        Edições seguidas dentro do intervalo do autosave (400 ms) viram um só passo."""
        now = self._snapshot()
        if self._cur is not None and now != self._cur:
            self._undo.append(self._cur)
            del self._undo[:-self.UNDO_MAX]
            self._redo.clear()
        self._cur = now

    def _restore(self, snap):
        data = json.loads(snap)
        data['under'] = copy.deepcopy(self.lab.M['under']) or None
        try:
            self.lab.load(None, data)
        except ValueError:
            return False
        ss = self.ss
        ss.sel, ss.pending, ss.drag = None, None, None
        ss.set_tool('select')
        self._cur = self._snapshot()
        self._refresh_after_load()
        return True

    def undo(self):
        self._step_history(self._undo, self._redo, 'Nada para desfazer.')

    def redo(self):
        self._step_history(self._redo, self._undo, 'Nada para refazer.')

    def _step_history(self, origem, destino, vazio):
        if self._backup is not None:
            self.ss.say('Desfazer não vale durante o Blue Team.')
            return
        self._save_timer.stop()
        self._record()                           # fecha o que estiver pendente antes de voltar
        if not origem:
            self.ss.say(vazio)
            return
        atual = self._cur
        if self._restore(origem[-1]):
            origem.pop()
            destino.append(atual)
            self.save()

    def save_as(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Salvar planta', 'planta.json', 'Planta (*.json)')
        if path:
            try:
                storage.save(self.lab, path)
            except OSError as e:
                QMessageBox.warning(self, 'Erro ao salvar', str(e))

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Abrir planta', '', 'Planta (*.json)')
        if not path:
            return
        data = storage.read(path)
        if not data:
            QMessageBox.warning(self, 'Arquivo inválido', 'Esse arquivo não parece ser uma planta deste laboratório.')
            return
        self._load_data(data)

    def _load_data(self, data, avisar=True):
        """Carrega uma planta; se estiver corrompida, avisa e mantém o que estava aberto."""
        try:
            self.load_scenario(None, data)
            return True
        except ValueError as e:
            if avisar:
                QMessageBox.warning(self, 'Arquivo inválido', str(e))
            return False

    # ---------- laço de tempo ----------
    def tick(self):
        lab, ss = self.lab, self.ss
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        allow = not (ss.drag and now - self._last_rebuild < 0.06)
        if lab.dirty and allow:
            self._last_rebuild = now
        lab.advance_real(dt, now, allow)
        if self.blue.state in ('waiting', 'active'):
            self.blue.update()
        self.plan.update()
        self.section.update()
        self.timeline.update()
        if now - self._last_panel > 0.3 or not lab.running:
            if now - self._last_panel > 0.3:
                self._last_panel = now
                self.side.render(False)
                if self._blue_dlg is not None and self._blue_dlg.isVisible():
                    self._blue_dlg.refresh()
            self.timebar.refresh()

    # ---------- teclado ----------
    def eventFilter(self, obj: QObject, ev):
        if ev.type() != QEvent.Type.KeyPress or not self.isActiveWindow():
            return False
        fw = QApplication.focusWidget()
        if isinstance(fw, (QLineEdit, QComboBox)) and not (isinstance(fw, QComboBox) and not fw.isEditable()):
            return False
        k, ss, tb = ev.key(), self.ss, self.timebar
        if k in (Qt.Key.Key_Escape, Qt.Key.Key_Return, Qt.Key.Key_Enter) and ss.tool == 'route':
            ss.end_route(); return True
        if k == Qt.Key.Key_Escape:
            ss.escape(); return True
        if k == Qt.Key.Key_Left:
            tb.step_back(); return True
        if k == Qt.Key.Key_Right:
            tb.step_fwd(); return True
        if k in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and ss.sel:
            ss.del_sel(); return True
        if k == Qt.Key.Key_Space and not isinstance(fw, QAbstractButton):
            tb.toggle_play(); return True
        return False

    def closeEvent(self, ev):
        self.save()
        super().closeEvent(ev)
