"""Biblioteca de materiais e tipos de parede, no estilo do navegador de materiais do Revit."""
import copy
import json

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from labredes import library

from .theme import C, bind_css


def chip(color, w=22, h=14):
    pm = QPixmap(w, h)
    pm.fill(QColor(color))
    return QIcon(pm)


def new_id(d, prefix):
    n = 1
    while f'{prefix}{n}' in d:
        n += 1
    return f'{prefix}{n}'


class ColorButton(QPushButton):
    def __init__(self, on_change):
        super().__init__()
        self.setFixedWidth(90)
        self.color, self._cb = '#888888', on_change
        self.clicked.connect(self._pick)

    def set(self, color):
        self.color = color
        self.setIcon(chip(color))
        self.setText(color)

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color), self, 'Cor', QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if c.isValid():
            self.set(c.name())
            self._cb()


class MaterialDialog(QDialog):
    """`usage` = {'types': {id_do_tipo: n_paredes}, 'fills': {id_do_material: n_paredes}} para impedir apagar o que está em uso."""

    def __init__(self, lib, usage, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Materiais e tipos de parede')
        self.resize(940, 640)
        self.lib, self.usage, self.result_lib = copy.deepcopy(lib), usage, None
        root = QVBoxLayout(self)
        t = QLabel('Materiais e tipos de parede')
        t.setStyleSheet('font-size:22px; font-weight:800;')
        s = QLabel('Como no Revit: o <b>material</b> tem a atenuação por centímetro; o <b>tipo de parede</b> é uma pilha de camadas '
                   '(material + espessura) e sua perda é a soma das camadas. A planta guarda a própria biblioteca.')
        s.setWordWrap(True)
        bind_css(s, lambda: f'color:{C.mute};')
        root.addWidget(t)
        root.addWidget(s)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self.tabs.addTab(self._types_tab(), 'Tipos de parede')
        self.tabs.addTab(self._materials_tab(), 'Materiais')
        row = QHBoxLayout()
        for text, fn in (('Importar…', self._import), ('Exportar…', self._export), ('Restaurar padrões', self._reset)):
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
        self._fill_materials()
        self._fill_types()

    # ------------------------------------------------------------ materiais
    def _materials_tab(self):
        w = QWidget()
        h = QHBoxLayout(w)
        left = QVBoxLayout()
        self.mlist = QListWidget()
        self.mlist.setMinimumWidth(260)
        self.mlist.currentItemChanged.connect(self._mat_selected)
        left.addWidget(self.mlist, 1)
        left.addLayout(self._buttons(self._mat_new, self._mat_dup, self._mat_del))
        h.addLayout(left, 1)
        f = QFormLayout()
        self.m_name = QLineEdit()
        self.m_name.textEdited.connect(self._mat_edited)
        self.m_col = ColorButton(self._mat_edited)
        self.m_a24, self.m_a5 = QDoubleSpinBox(), QDoubleSpinBox()
        for sp in (self.m_a24, self.m_a5):
            sp.setRange(0, 100)
            sp.setDecimals(3)
            sp.setSingleStep(.05)
            sp.setSuffix(' dB/cm')
            sp.valueChanged.connect(self._mat_edited)
        self.m_fill = QCheckBox('Pode ser enchimento do miolo da parede')
        self.m_fill.toggled.connect(self._mat_edited)
        self.m_info = QLabel()
        self.m_info.setWordWrap(True)
        bind_css(self.m_info, lambda: f'color:{C.mute}; font-size:12px;')
        f.addRow('Nome', self.m_name)
        f.addRow('Cor', self.m_col)
        f.addRow('Atenuação em 2,4 GHz', self.m_a24)
        f.addRow('Atenuação em 5 GHz', self.m_a5)
        f.addRow('', self.m_fill)
        f.addRow('', self.m_info)
        box = QWidget()
        box.setLayout(f)
        h.addWidget(box, 2, Qt.AlignmentFlag.AlignTop)
        return w

    def _buttons(self, new, dup, delete):
        row = QHBoxLayout()
        for text, fn in (('Novo', new), ('Duplicar', dup), ('Excluir', delete)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        return row

    def _fill_materials(self, keep=None):
        self.mlist.blockSignals(True)
        self.mlist.clear()
        for k, m in self.lib['materials'].items():
            it = QListWidgetItem(chip(m['col']), m['name'] + ('  (enchimento)' if m.get('fill') else ''))
            it.setData(Qt.ItemDataRole.UserRole, k)
            self.mlist.addItem(it)
            if k == keep:
                self.mlist.setCurrentItem(it)
        self.mlist.blockSignals(False)
        if self.mlist.currentItem() is None and self.mlist.count():
            self.mlist.setCurrentRow(0)
        else:
            self._mat_selected(self.mlist.currentItem(), None)

    def _mid(self):
        it = self.mlist.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def _mat_selected(self, it, _):
        k = it.data(Qt.ItemDataRole.UserRole) if it else None
        for w in (self.m_name, self.m_col, self.m_a24, self.m_a5, self.m_fill):
            w.setEnabled(k is not None)
        if k is None:
            return
        m = self.lib['materials'][k]
        for w in (self.m_name, self.m_a24, self.m_a5, self.m_fill):
            w.blockSignals(True)
        self.m_name.setText(m['name'])
        self.m_col.set(m['col'])
        self.m_a24.setValue(m['a24'])
        self.m_a5.setValue(m['a5'])
        self.m_fill.setChecked(bool(m.get('fill')))
        for w in (self.m_name, self.m_a24, self.m_a5, self.m_fill):
            w.blockSignals(False)
        users = [t['name'] for t in self.lib['types'].values() if any(a == k for a, _ in t['layers'])]
        self.m_info.setText('Usado em: ' + (', '.join(users) if users else 'nenhum tipo de parede') + '.')

    def _mat_edited(self, *_):
        k = self._mid()
        if k is None:
            return
        m = self.lib['materials'][k]
        m.update(name=self.m_name.text().strip() or k, col=self.m_col.color, a24=self.m_a24.value(), a5=self.m_a5.value())
        if self.m_fill.isChecked():
            m['fill'] = True
        else:
            if self.usage['fills'].get(k):
                self.m_fill.blockSignals(True)
                self.m_fill.setChecked(True)
                self.m_fill.blockSignals(False)
                QMessageBox.information(self, 'Em uso', f'{self.usage["fills"][k]} parede(s) usam este material como enchimento.')
            else:
                m.pop('fill', None)
        it = self.mlist.currentItem()
        it.setText(m['name'] + ('  (enchimento)' if m.get('fill') else ''))
        it.setIcon(chip(m['col']))
        self._refresh_types()

    def _mat_new(self):
        k = new_id(self.lib['materials'], 'mat')
        self.lib['materials'][k] = dict(name='Novo material', col='#8a8f98', a24=.5, a5=.8)
        self._fill_materials(k)

    def _mat_dup(self):
        k = self._mid()
        if k:
            n = new_id(self.lib['materials'], 'mat')
            m = copy.deepcopy(self.lib['materials'][k])
            m['name'] += ' (cópia)'
            self.lib['materials'][n] = m
            self._fill_materials(n)

    def _mat_del(self):
        k = self._mid()
        if not k:
            return
        users = [t['name'] for t in self.lib['types'].values() if any(a == k for a, _ in t['layers'])]
        if users:
            return QMessageBox.information(self, 'Em uso', 'Este material é camada de: ' + ', '.join(users) + '. Tire-o de lá antes de excluir.')
        if self.usage['fills'].get(k):
            return QMessageBox.information(self, 'Em uso', f'{self.usage["fills"][k]} parede(s) usam este material como enchimento.')
        del self.lib['materials'][k]
        self._fill_materials()

    # ------------------------------------------------------------ tipos de parede
    def _types_tab(self):
        w = QWidget()
        h = QHBoxLayout(w)
        left = QVBoxLayout()
        self.tlist = QListWidget()
        self.tlist.setMinimumWidth(260)
        self.tlist.currentItemChanged.connect(self._type_selected)
        left.addWidget(self.tlist, 1)
        left.addLayout(self._buttons(self._type_new, self._type_dup, self._type_del))
        h.addLayout(left, 1)
        right = QVBoxLayout()
        f = QFormLayout()
        self.t_name = QLineEdit()
        self.t_name.textEdited.connect(self._type_edited)
        self.t_col = ColorButton(self._type_edited)
        self.t_w = QSpinBox()
        self.t_w.setRange(2, 14)
        self.t_w.setSuffix(' px')
        self.t_w.valueChanged.connect(self._type_edited)
        f.addRow('Nome', self.t_name)
        f.addRow('Cor no desenho', self.t_col)
        f.addRow('Espessura no desenho', self.t_w)
        right.addLayout(f)
        right.addWidget(QLabel('<b>Camadas</b> (de uma face à outra)'))
        self.layers = QTableWidget(0, 2)
        self.layers.setHorizontalHeaderLabels(['Material', 'Espessura'])
        self.layers.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.layers.verticalHeader().setVisible(False)
        self.layers.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        right.addWidget(self.layers, 1)
        row = QHBoxLayout()
        for text, fn in (('Adicionar camada', self._layer_add), ('Remover', self._layer_del), ('▲', lambda: self._layer_move(-1)), ('▼', lambda: self._layer_move(1))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        right.addLayout(row)
        self.t_total = QLabel()
        self.t_total.setWordWrap(True)
        right.addWidget(self.t_total)
        box = QWidget()
        box.setLayout(right)
        h.addWidget(box, 2)
        return w

    def _tid(self):
        it = self.tlist.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def _type_label(self, k, t):
        l24, l5, cm = library.type_loss(t, self.lib['materials'])
        n = self.usage['types'].get(k, 0)
        return f'{t["name"]}  ·  {l24:.1f} / {l5:.1f} dB  ·  {cm:g} cm' + (f'  ·  {n} parede(s)' if n else '')

    def _fill_types(self, keep=None):
        self.tlist.blockSignals(True)
        self.tlist.clear()
        for k, t in self.lib['types'].items():
            it = QListWidgetItem(chip(t['col']), self._type_label(k, t))
            it.setData(Qt.ItemDataRole.UserRole, k)
            self.tlist.addItem(it)
            if k == keep:
                self.tlist.setCurrentItem(it)
        self.tlist.blockSignals(False)
        if self.tlist.currentItem() is None and self.tlist.count():
            self.tlist.setCurrentRow(0)
        else:
            self._type_selected(self.tlist.currentItem(), None)

    def _refresh_types(self):
        for i in range(self.tlist.count()):
            it = self.tlist.item(i)
            k = it.data(Qt.ItemDataRole.UserRole)
            it.setText(self._type_label(k, self.lib['types'][k]))
        k = self._tid()
        if k:
            self._load_layers(k, rows_only=True)

    def _type_selected(self, it, _):
        k = it.data(Qt.ItemDataRole.UserRole) if it else None
        for w in (self.t_name, self.t_col, self.t_w, self.layers):
            w.setEnabled(k is not None)
        if k is None:
            return
        t = self.lib['types'][k]
        for w in (self.t_name, self.t_w):
            w.blockSignals(True)
        self.t_name.setText(t['name'])
        self.t_col.set(t['col'])
        self.t_w.setValue(t['w'])
        for w in (self.t_name, self.t_w):
            w.blockSignals(False)
        self._load_layers(k)

    def _load_layers(self, k, rows_only=False):
        t = self.lib['types'][k]
        if not rows_only:
            self.layers.blockSignals(True)
            self.layers.setRowCount(len(t['layers']))
            for r, (mat, cm) in enumerate(t['layers']):
                combo = QComboBox()
                for mk, m in self.lib['materials'].items():
                    combo.addItem(chip(m['col']), m['name'], mk)
                combo.setCurrentIndex(max(0, combo.findData(mat)))
                combo.activated.connect(lambda _=0, r=r: self._layer_edited(r))
                sp = QDoubleSpinBox()
                sp.setRange(.1, 200)
                sp.setDecimals(1)
                sp.setSuffix(' cm')
                sp.setValue(cm)
                sp.valueChanged.connect(lambda _=0, r=r: self._layer_edited(r))
                self.layers.setCellWidget(r, 0, combo)
                self.layers.setCellWidget(r, 1, sp)
            self.layers.blockSignals(False)
        l24, l5, cm = library.type_loss(t, self.lib['materials'])
        self.t_total.setText(f'Total: <b>{cm:g} cm</b> · perda <b>{l24:.1f} dB</b> em 2,4 GHz · <b>{l5:.1f} dB</b> em 5 GHz '
                             f'(sem contar o enchimento do miolo, que soma por parede).')

    def _layer_edited(self, r):
        k = self._tid()
        if k is None or r >= len(self.lib['types'][k]['layers']):
            return
        self.lib['types'][k]['layers'][r] = [self.layers.cellWidget(r, 0).currentData(), self.layers.cellWidget(r, 1).value()]
        self._refresh_types()

    def _type_edited(self, *_):
        k = self._tid()
        if k is None:
            return
        t = self.lib['types'][k]
        t.update(name=self.t_name.text().strip() or k, col=self.t_col.color, w=self.t_w.value())
        self.tlist.currentItem().setIcon(chip(t['col']))
        self._refresh_types()

    def _layer_add(self):
        k = self._tid()
        if k:
            self.lib['types'][k]['layers'].append([next(iter(self.lib['materials'])), 5.0])
            self._load_layers(k)
            self._refresh_types()

    def _layer_del(self):
        k, r = self._tid(), self.layers.currentRow()
        if k and r >= 0:
            if len(self.lib['types'][k]['layers']) == 1:
                return QMessageBox.information(self, 'Camadas', 'Um tipo de parede precisa de pelo menos uma camada.')
            del self.lib['types'][k]['layers'][r]
            self._load_layers(k)
            self._refresh_types()

    def _layer_move(self, d):
        k, r = self._tid(), self.layers.currentRow()
        if k and r >= 0 and 0 <= r + d < len(self.lib['types'][k]['layers']):
            L = self.lib['types'][k]['layers']
            L[r], L[r + d] = L[r + d], L[r]
            self._load_layers(k)
            self.layers.selectRow(r + d)
            self._refresh_types()

    def _type_new(self):
        k = new_id(self.lib['types'], 'tipo')
        self.lib['types'][k] = dict(name='Novo tipo', col='#8a8f98', w=5, layers=[[next(iter(self.lib['materials'])), 10.0]])
        self._fill_types(k)

    def _type_dup(self):
        k = self._tid()
        if k:
            n = new_id(self.lib['types'], 'tipo')
            t = copy.deepcopy(self.lib['types'][k])
            t['name'] += ' (cópia)'
            self.lib['types'][n] = t
            self._fill_types(n)

    def _type_del(self):
        k = self._tid()
        if not k:
            return
        if len(self.lib['types']) == 1:
            return QMessageBox.information(self, 'Tipos', 'É preciso manter pelo menos um tipo de parede.')
        if self.usage['types'].get(k):
            return QMessageBox.information(self, 'Em uso', f'{self.usage["types"][k]} parede(s) da planta usam este tipo. Troque-as antes de excluir.')
        del self.lib['types'][k]
        self._fill_types()

    # ------------------------------------------------------------ arquivo e fim
    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Exportar biblioteca', 'materiais.json', 'Biblioteca (*.json)')
        if path:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.lib, f, ensure_ascii=False, indent=1)

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Importar biblioteca', '', 'Biblioteca (*.json)')
        if not path:
            return
        try:
            with open(path, encoding='utf-8') as f:
                lib = library.clean(json.load(f))
        except (OSError, ValueError) as e:
            return QMessageBox.warning(self, 'Não consegui importar', str(e))
        self._replace(lib)

    def _reset(self):
        self._replace(library.defaults())

    def _replace(self, lib):
        lost = {k: n for k, n in self.usage['types'].items() if k not in lib['types']}
        if lost and QMessageBox.question(self, 'Tipos em uso', f'{sum(lost.values())} parede(s) usam tipos que não existem nesta biblioteca e '
                                         f'passarão para “{next(iter(lib["types"].values()))["name"]}”. Continuar?') != QMessageBox.StandardButton.Yes:
            return
        self.lib = lib
        self._fill_materials()
        self._fill_types()

    def _accept(self):
        try:
            self.result_lib = library.clean(self.lib)
        except ValueError as e:
            return QMessageBox.warning(self, 'Biblioteca inválida', str(e))
        self.accept()
