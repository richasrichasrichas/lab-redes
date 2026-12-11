"""Barra de níveis: escolher o nível em exibição, criar níveis e editar cotas, pés-direitos e lajes."""
import copy

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QVBoxLayout, QWidget

from labredes.constants import MATS

from .theme import C, bind_css


class LevelBar(QWidget):
    level_chosen = pyqtSignal(int)
    add_clicked = pyqtSignal()
    edit_clicked = pyqtSignal()
    section_toggled = pyqtSignal(bool)

    def __init__(self, lab, parent=None):
        super().__init__(parent)
        self.lab = lab
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(4)
        self.buttons = []
        self.row.addWidget(QLabel('<b>Nível</b>'))
        self.slot = QHBoxLayout()
        self.slot.setSpacing(4)
        self.row.addLayout(self.slot)
        add = QPushButton('+ Nível')
        add.setToolTip('Acrescenta um pavimento acima do último')
        add.clicked.connect(self.add_clicked)
        edit = QPushButton('Níveis…')
        edit.setToolTip('Editar nomes, cotas, pés-direitos e o tipo de laje de cada nível')
        edit.clicked.connect(self.edit_clicked)
        self.cut = QCheckBox('Corte lateral')
        self.cut.setChecked(True)
        self.cut.toggled.connect(self.section_toggled)
        self.info = QLabel()
        bind_css(self.info, lambda: f'color:{C.mute}; font-size:12px;')
        for w in (add, edit, self.cut):
            self.row.addWidget(w)
        self.row.addStretch(1)
        self.row.addWidget(self.info)
        self.refresh()

    def refresh(self):
        for b in self.buttons:
            self.slot.removeWidget(b)
            b.hide()
            b.setParent(None)           # senão o botão velho fica solto na barra até o próximo ciclo de eventos
            b.deleteLater()
        self.buttons = []
        for niv in sorted(self.lab.M['levels'], key=lambda niv: -niv['z']):          # o mais alto à esquerda, como num prédio
            b = QPushButton(niv['name'])
            b.setCheckable(True)
            b.setObjectName('tab')
            b.setChecked(niv['id'] == self.lab.M['lv'])
            b.setToolTip(f"Cota {niv['z']:g} m · pé-direito {niv['h']:g} m")
            b.clicked.connect(lambda _=False, i=niv['id']: self.level_chosen.emit(i))
            self.slot.addWidget(b)
            self.buttons.append(b)
        n = len(self.lab.M['levels'])
        lv = self.lab.level(self.lab.M['lv'])
        self.info.setText(f"{n} níveis · exibindo “{lv['name']}” (cota {lv['z']:g} m)" if n > 1 else 'um nível')


class LevelDialog(QDialog):
    """Tabela de níveis. `usage` = {id: n_itens} para avisar antes de apagar um nível com coisas dentro."""

    def __init__(self, levels, usage, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Níveis')
        self.resize(720, 420)
        self.levels, self.usage, self.result_levels, self.removed = copy.deepcopy(levels), usage, None, []
        root = QVBoxLayout(self)
        t = QLabel('Níveis (pavimentos)')
        t.setStyleSheet('font-size:22px; font-weight:800;')
        s = QLabel('A <b>cota</b> é a altura do piso do nível (m). O <b>tipo da laje</b> é o do piso, que o sinal atravessa ao mudar de nível '
                   '(use um tipo da biblioteca de materiais). “Empilhar” refaz as cotas somando os pés-direitos de baixo para cima.')
        s.setWordWrap(True)
        bind_css(s, lambda: f'color:{C.mute};')
        root.addWidget(t)
        root.addWidget(s)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(['Nome', 'Cota (m)', 'Pé-direito (m)', 'Tipo da laje', ''])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        root.addWidget(self.table, 1)
        row = QHBoxLayout()
        for text, fn in (('Adicionar nível', self._add), ('Empilhar', self._stack)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        cancel = QPushButton('Cancelar')
        cancel.clicked.connect(self.reject)
        ok = QPushButton('Aplicar')
        ok.setObjectName('main')
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        root.addLayout(row)
        self._load()

    def _load(self):
        self.table.setRowCount(len(self.levels))
        for r, niv in enumerate(self.levels):
            name = QLineEdit(niv['name'])
            z, h = QDoubleSpinBox(), QDoubleSpinBox()
            for sp, v, lo in ((z, niv['z'], -50), (h, niv['h'], 1)):
                sp.setRange(lo, 200)
                sp.setDecimals(2)
                sp.setSingleStep(.1)
                sp.setValue(v)
            slab = QComboBox()
            for k, m in MATS.items():
                slab.addItem(m['name'], k)
            slab.setCurrentIndex(max(0, slab.findData(niv['slab'])))
            rm = QPushButton('Excluir')
            rm.clicked.connect(lambda _=False, i=niv['id']: self._remove(i))
            rm.setEnabled(len(self.levels) > 1)
            for c, w in enumerate((name, z, h, slab, rm)):
                self.table.setCellWidget(r, c, w)

    def _read(self):
        out = []
        for r, niv in enumerate(self.levels):
            w = [self.table.cellWidget(r, c) for c in range(4)]
            out.append(dict(id=niv['id'], name=w[0].text().strip() or 'Nível', z=w[1].value(), h=w[2].value(), slab=w[3].currentData()))
        return out

    def _add(self):
        self.levels = self._read()
        top = max(self.levels, key=lambda niv: niv['z'])
        n = max([niv['id'] for niv in self.levels] + list(self.removed) + [0]) + 1
        self.levels.append(dict(id=n, name=f'Nível {len(self.levels) + 1}', z=round(top['z'] + top['h'], 2), h=3.0, slab='concrete'))
        self._load()

    def _stack(self):
        self.levels = sorted(self._read(), key=lambda niv: niv['z'])
        z = self.levels[0]['z']
        for niv in self.levels:
            niv['z'] = round(z, 2)
            z += niv['h']
        self._load()

    def _remove(self, i):
        n = self.usage.get(i, 0)
        if n and QMessageBox.question(self, 'Apagar nível', f'Este nível tem {n} item(ns) (aparelhos, paredes, obstáculos). Apagar o nível apaga tudo isso. Continuar?') != QMessageBox.StandardButton.Yes:
            return
        self.levels = [niv for niv in self._read() if niv['id'] != i]
        self.removed.append(i)
        self._load()

    def _accept(self):
        levels = sorted(self._read(), key=lambda niv: niv['z'])
        zs = [niv['z'] for niv in levels]
        if len(set(zs)) != len(zs):
            return QMessageBox.warning(self, 'Cotas repetidas', 'Dois níveis estão na mesma cota. Mude uma delas.')
        self.result_levels = levels
        self.accept()
