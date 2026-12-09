"""Janela "Aparência": escolher um tema pronto, criar o seu próprio e exportar/importar perfis."""
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (QColorDialog, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import theme, themes
from .theme import C, bind_css


def swatch_icon(colors, w=64, h=26):
    """Miniatura do tema: fundo com quatro pontos (texto, destaque, sucesso, alerta)."""
    pm = QPixmap(w, h)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QColor(colors['line']))
    p.setBrush(QColor(colors['bg']))
    p.drawRoundedRect(1, 1, w - 2, h - 2, 7, 7)
    p.setPen(Qt.PenStyle.NoPen)
    for i, k in enumerate(('ink', 'accent', 'green', 'red')):
        p.setBrush(QColor(colors[k]))
        p.drawEllipse(9 + i * 14, h // 2 - 5, 10, 10)
    p.end()
    return QIcon(pm)


class ThemeDialog(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app, self.store = app, theme.store
        self.setWindowTitle('Aparência')
        self.resize(820, 600)
        root = QVBoxLayout(self)
        title = QLabel('Aparência')
        title.setStyleSheet('font-size:22px; font-weight:800;')
        sub = QLabel('Escolha um tema pronto ou monte o seu. A mudança vale na hora e fica guardada para a próxima vez.')
        sub.setWordWrap(True)
        bind_css(sub, lambda: f'color:{C.mute};')
        root.addWidget(title)
        root.addWidget(sub)

        body = QHBoxLayout()
        root.addLayout(body, 1)
        self.list = QListWidget()
        self.list.setIconSize(QSize(64, 26))
        self.list.setFixedWidth(250)
        self.list.currentItemChanged.connect(self._on_item)
        body.addWidget(self.list)

        right = QVBoxLayout()
        body.addLayout(right, 1)
        self.name = QLineEdit()
        self.name.setPlaceholderText('Nome do tema')
        self.name.editingFinished.connect(self._rename)
        right.addWidget(self.name)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        bind_css(self.hint, lambda: f'color:{C.mute}; font-size:12px;')
        right.addWidget(self.hint)

        holder = QWidget()
        grid = QGridLayout(holder)
        grid.setColumnStretch(1, 1)
        self.btns = {}
        for i, (key, label) in enumerate(themes.KEYS):
            grid.addWidget(QLabel(label), i, 0)
            b = QPushButton()
            b.setFixedHeight(30)
            b.clicked.connect(lambda _=False, k=key: self.pick(k))
            grid.addWidget(b, i, 1)
            self.btns[key] = b
        grid.setRowStretch(len(themes.KEYS), 1)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QScrollArea.Shape.NoFrame)
        sc.setWidget(holder)
        right.addWidget(sc, 1)

        row = QHBoxLayout()
        self.new_btn = QPushButton('Criar meu tema a partir deste')
        self.new_btn.clicked.connect(self.create_custom)
        self.del_btn = QPushButton('Excluir')
        self.del_btn.clicked.connect(self.delete_custom)
        row.addWidget(self.new_btn)
        row.addWidget(self.del_btn)
        right.addLayout(row)
        row = QHBoxLayout()
        self.exp_btn = QPushButton('Exportar perfil…')
        self.exp_btn.clicked.connect(self.export_theme)
        self.imp_btn = QPushButton('Importar perfil…')
        self.imp_btn.clicked.connect(self.import_theme)
        row.addWidget(self.exp_btn)
        row.addWidget(self.imp_btn)
        right.addLayout(row)

        close = QPushButton('Fechar')
        close.setObjectName('main')
        close.clicked.connect(self.accept)
        root.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        self._building = False
        self.refresh_list()

    # ---------- lista e editor ----------
    def _colors(self, name):
        return self.store.colors(name, theme.system_dark(self.app))

    def refresh_list(self):
        self._building = True
        self.list.clear()
        for n in self.store.names():
            label = ('Seguir o sistema' if n == themes.SYSTEM else n) + ('  ★' if self.store.is_custom(n) else '')
            it = QListWidgetItem(swatch_icon(self._colors(n)), label)
            it.setData(Qt.ItemDataRole.UserRole, n)
            self.list.addItem(it)
            if n == self.store.current:
                self.list.setCurrentItem(it)
        self._building = False
        self.refresh_editor()

    def refresh_editor(self):
        cur = self.store.current
        mine, cols = self.store.is_custom(cur), self._colors(cur)
        self.name.setText('Seguir o sistema' if cur == themes.SYSTEM else cur)
        self.name.setEnabled(mine)
        self.del_btn.setEnabled(mine)
        self.hint.setText('Clique numa cor para trocá-la; as mudanças aparecem na hora.' if mine else
                          'Os temas prontos não podem ser editados. Use “Criar meu tema a partir deste” para copiar e ajustar as cores.')
        for k, b in self.btns.items():
            b.setEnabled(mine)
            b.setText(cols[k])
            b.setStyleSheet(f'background:{cols[k]}; color:{themes.contrast_text(cols[k])}; border:2px solid {C.line}; border-radius:8px;')

    def _on_item(self, item, _prev=None):
        if self._building or item is None:
            return
        self.select(item.data(Qt.ItemDataRole.UserRole))

    # ---------- ações (também usadas pelos testes) ----------
    def _apply(self):
        theme.apply(self.app, self._colors(self.store.current))

    def select(self, name):
        self.store.select(name)
        self._apply()
        self.refresh_list()

    def create_custom(self):
        base = self.store.current
        base_name = 'Meu tema' if base in (themes.SYSTEM, *themes.PRESETS) else base
        self.store.create(self._colors(base), base_name)
        self._apply()
        self.refresh_list()

    def set_color(self, key, value):
        self.store.set_color(self.store.current, key, value)
        self._apply()
        self.refresh_list()

    def pick(self, key):
        cur = QColor(self._colors(self.store.current)[key])
        c = QColorDialog.getColor(cur, self, dict(themes.KEYS)[key], QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if c.isValid():
            self.set_color(key, c.name())

    def _rename(self):
        cur = self.store.current
        if not self.store.is_custom(cur):
            return
        try:
            self.store.rename(cur, self.name.text())
        except ValueError as e:
            QMessageBox.warning(self, 'Nome em uso', str(e))
        self.refresh_list()

    def delete_custom(self):
        cur = self.store.current
        if self.store.is_custom(cur):
            self.store.delete(cur)
            self._apply()
            self.refresh_list()

    def export_theme(self):
        cur = self.store.current
        label = 'sistema' if cur == themes.SYSTEM else cur
        path, _ = QFileDialog.getSaveFileName(self, 'Exportar perfil de cores', f'{label}.tema.json', 'Perfil de cores (*.json)')
        if not path:
            return
        try:
            self.store.export_to(cur, path, theme.system_dark(self.app))
        except OSError as e:
            QMessageBox.warning(self, 'Erro ao exportar', str(e))

    def import_theme(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Importar perfil de cores', '', 'Perfil de cores (*.json)')
        if path:
            self.import_path(path)

    def import_path(self, path):
        try:
            self.store.import_from(path)
        except ValueError as e:
            QMessageBox.warning(self, 'Perfil inválido', f'Esse arquivo não é um perfil de cores válido: {e}.')
            return False
        self._apply()
        self.refresh_list()
        return True
