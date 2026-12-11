"""Barra de ferramentas e aparelhos (a paleta do Packet Tracer)."""
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QScrollArea, QToolButton, QVBoxLayout, QWidget

from labredes.constants import MATS
from labredes.levels import OBST

from .icons import make_icon

PAL = [
    ('Ferramentas', [('select', 'Selecionar'), ('cable', 'Cabo'), ('pdu', 'PDU (ping)'), ('erase', 'Apagar')]),
    ('Sem fio', [('laptop', 'Notebook'), ('phone', 'Celular'), ('walker', 'Pessoa com celular'), ('ap', 'AP'), ('wrouter', 'Roteador Wi‑Fi')]),
    ('Com fio', [('router', 'Roteador'), ('switch', 'Switch'), ('pc', 'PC'), ('server', 'Servidor'), ('cloud', 'Internet')]),
    ('Paredes', [(k, m['name']) for k, m in MATS.items()]),
    ('Obstáculos 3D', [(k, o['name']) for k, o in OBST.items()]),
    ('Outros rádios', [('bt', 'Fone Bluetooth'), ('microwave', 'Micro‑ondas')]),
]


class PaletteBar(QScrollArea):
    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.ss = session
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFixedHeight(104)
        host = QWidget()
        row = QHBoxLayout(host)
        row.setContentsMargins(0, 0, 0, 8)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons, self._wall_kinds = {}, []
        for title, items in PAL:
            col = QVBoxLayout()
            col.setSpacing(2)
            lab = QLabel(title.upper())
            lab.setStyleSheet('font-size:10px; font-weight:700; color:gray;')
            col.addWidget(lab)
            line = QHBoxLayout()
            line.setSpacing(4)
            if title == 'Paredes':
                self.wall_line = line
            for kind, text in items:
                self._add_button(line, kind, text, wall=title == 'Paredes')
            col.addLayout(line)
            row.addLayout(col)
        row.addStretch(1)
        self.setWidget(host)
        session.tool_changed.connect(self._sync)
        self._sync(session.tool)

    def rebuild_walls(self):
        """Refaz os botões de parede depois que a biblioteca de materiais mudou."""
        for k in [k for k in self.buttons if k in self._wall_kinds]:
            b = self.buttons.pop(k)
            self.group.removeButton(b)
            self.wall_line.removeWidget(b)
            b.hide()
            b.setParent(None)
            b.deleteLater()
        self._wall_kinds = []
        for k, m in MATS.items():
            self._add_button(self.wall_line, k, m['name'], wall=True)
        if self.ss.tool not in self.buttons:
            self.ss.set_tool('select')
        self._sync(self.ss.tool)

    def _add_button(self, line, kind, text, wall=False):
        if wall:
            self._wall_kinds.append(kind)
        b = QToolButton()
        b.setObjectName('tool')
        b.setCheckable(True)
        b.setIcon(make_icon(kind, 30))
        b.setIconSize(QSize(30, 30))
        b.setText(text)
        b.setToolTip(text)
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        b.setFixedSize(74, 62)
        b.clicked.connect(lambda _=False, k=kind: self.ss.set_tool(k))
        self.group.addButton(b)
        self.buttons[kind] = b
        line.addWidget(b)

    def _sync(self, tool):
        b = self.buttons.get(tool)
        if b:
            b.setChecked(True)
        else:
            self.group.setExclusive(False)
            for x in self.buttons.values():
                x.setChecked(False)
            self.group.setExclusive(True)
