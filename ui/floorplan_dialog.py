"""Importar planta baixa (PDF, DXF, DWG, imagem) para usar de fundo no estudo de mapeamento de APs."""
import os

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout,
                             QInputDialog, QLabel, QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout, QWidget)

from floorplan import geometry
from floorplan.dxf import DxfError, is_wall_layer, load_dxf
from floorplan.dwg import DwgError, load_dwg
from floorplan.walls import extract_walls
from labredes.constants import MATS
from . import floorplan_render as fr
from .theme import C, bind_css, qc

FILTER = 'Plantas (*.pdf *.dxf *.dwg *.png *.jpg *.jpeg *.bmp);;Todos os arquivos (*)'


class Preview(QWidget):
    """A área da planta (60 × 36 m) com o desenho no lugar e na escala escolhidos."""
    clicked = pyqtSignal(float, float)             # ponto em metros da planta (para calibrar)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.img, self.x, self.y, self.w, self.h, self.opacity = None, 0.0, 0.0, 10.0, 6.0, .55
        self.walls, self.points, self.calibrating = [], [], False
        self.setMinimumWidth(520)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def resizeEvent(self, ev):
        self.setFixedHeight(round(self.width() * geometry.PLANT_H / geometry.PLANT_W))

    def _px(self):
        return self.width() / geometry.PLANT_W

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = self._px()
        p.fillRect(self.rect(), qc(C.card))
        p.setPen(QPen(qc(C.line), 1))
        for x in range(5, int(geometry.PLANT_W), 5):
            p.drawLine(int(x * k), 0, int(x * k), self.height())
        for y in range(5, int(geometry.PLANT_H), 5):
            p.drawLine(0, int(y * k), self.width(), int(y * k))
        if self.img is not None:
            p.setOpacity(max(.1, self.opacity))
            p.drawImage(QRectF(self.x * k, self.y * k, self.w * k, self.h * k), self.img)
            p.setOpacity(1)
        p.setPen(QPen(QColor(C.red), 2.2))
        for x1, y1, x2, y2 in self.walls:
            p.drawLine(QPointF(x1 * k, y1 * k), QPointF(x2 * k, y2 * k))
        if self.points:
            p.setPen(QPen(QColor(C.blue), 2))
            p.setBrush(QColor(C.blue))
            for a in self.points:
                p.drawEllipse(QPointF(a[0] * k, a[1] * k), 5, 5)
            if len(self.points) == 2:
                p.drawLine(QPointF(self.points[0][0] * k, self.points[0][1] * k), QPointF(self.points[1][0] * k, self.points[1][1] * k))
        p.setPen(QPen(qc(C.ink), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(1, 1, self.width() - 2, self.height() - 2)
        p.setPen(qc(C.mute))
        p.drawText(8, self.height() - 8, f'Área da planta: {geometry.PLANT_W:.0f} × {geometry.PLANT_H:.0f} m')

    def mousePressEvent(self, ev):
        if self.calibrating and ev.button() == Qt.MouseButton.LeftButton:
            k = self._px()
            self.clicked.emit(ev.position().x() / k, ev.position().y() / k)


class FloorplanDialog(QDialog):
    def __init__(self, parent=None, existing_walls=0):
        super().__init__(parent)
        self.setWindowTitle('Importar planta baixa')
        self.resize(1180, 760)
        self.result_data = None
        self.kind = self.plan = self.raw = None
        self.pages, self.path, self.unit_scale = [], '', 1.0
        self.img = None
        self._walls_timer = QTimer(self, singleShot=True, interval=250, timeout=self._compute_walls)
        outer = QHBoxLayout(self)

        left = QVBoxLayout()
        outer.addLayout(left, 3)
        self.preview = Preview()
        self.preview.clicked.connect(self._calib_click)
        left.addWidget(self.preview)
        self.status = QLabel('Escolha um arquivo de planta para começar.')
        self.status.setWordWrap(True)
        bind_css(self.status, lambda: f'color:{C.mute};')
        left.addWidget(self.status)
        left.addStretch(1)

        side = QWidget()
        form = QVBoxLayout(side)
        title = QLabel('Importar planta baixa')
        title.setStyleSheet('font-size:20px; font-weight:800;')
        form.addWidget(title)
        intro = QLabel('O desenho entra como fundo da planta, na escala certa, para você posicionar os APs sobre as paredes reais. '
                       'PDF e imagem servem de guia; no DXF e no DWG as paredes também podem ser criadas automaticamente.')
        intro.setWordWrap(True)
        bind_css(intro, lambda: f'color:{C.mute}; font-size:12px;')
        form.addWidget(intro)
        row = QHBoxLayout()
        self.pick = QPushButton('Escolher arquivo…')
        self.pick.setObjectName('main')
        self.pick.clicked.connect(self.choose)
        self.name = QLabel('nenhum arquivo')
        self.name.setWordWrap(True)
        row.addWidget(self.pick)
        row.addWidget(self.name, 1)
        form.addLayout(row)

        self.page_row = QWidget()
        pr = QHBoxLayout(self.page_row)
        pr.setContentsMargins(0, 0, 0, 0)
        pr.addWidget(QLabel('Página do PDF'))
        self.page = QSpinBox()
        self.page.setMinimum(1)
        self.page.valueChanged.connect(self._page_changed)
        pr.addWidget(self.page)
        pr.addStretch(1)
        form.addWidget(self.page_row)

        self.layers = QTreeWidget()
        self.layers.setColumnCount(4)
        self.layers.setHeaderLabels(['Camada', 'Mostrar', 'Parede', 'Linhas'])
        self.layers.setRootIsDecorated(False)
        self.layers.setMinimumHeight(150)
        self.layers.itemChanged.connect(self._layers_changed)
        form.addWidget(self.layers)

        f = QFormLayout()
        form.addLayout(f)
        self.width = QDoubleSpinBox()
        self.width.setRange(0.5, 1000)
        self.width.setDecimals(2)
        self.width.setSuffix(' m')
        self.width.setValue(10)
        self.width.valueChanged.connect(self._width_changed)
        self.height_lbl = QLabel('—')
        f.addRow('Largura real do desenho', self.width)
        f.addRow('Altura (pela proporção)', self.height_lbl)
        self.px_ = QDoubleSpinBox(); self.py_ = QDoubleSpinBox()
        for s in (self.px_, self.py_):
            s.setRange(-500, 500); s.setDecimals(2); s.setSuffix(' m'); s.valueChanged.connect(self._pos_changed)
        f.addRow('Posição X (esquerda)', self.px_)
        f.addRow('Posição Y (topo)', self.py_)
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(10, 100)
        self.opacity.setValue(55)
        self.opacity.valueChanged.connect(self._opacity_changed)
        f.addRow('Opacidade', self.opacity)

        scale_row = QHBoxLayout()
        self.calib_btn = QPushButton('Calibrar por uma medida…')
        self.calib_btn.setToolTip('Clique em dois pontos do desenho cuja distância real você conhece (uma porta, um corredor, uma cota)')
        self.calib_btn.clicked.connect(self._calib_start)
        self.fit_btn = QPushButton('Ajustar à planta')
        self.fit_btn.clicked.connect(self._fit)
        scale_row.addWidget(self.calib_btn)
        scale_row.addWidget(self.fit_btn)
        form.addLayout(scale_row)
        self.print_row = QWidget()
        ps = QHBoxLayout(self.print_row)
        ps.setContentsMargins(0, 0, 0, 0)
        ps.addWidget(QLabel('PDF impresso na escala 1:'))
        self.ratio = QSpinBox()
        self.ratio.setRange(1, 10000)
        self.ratio.setValue(100)
        apply_ratio = QPushButton('Aplicar')
        apply_ratio.clicked.connect(self._apply_ratio)
        ps.addWidget(self.ratio)
        ps.addWidget(apply_ratio)
        ps.addStretch(1)
        form.addWidget(self.print_row)

        opts = QHBoxLayout()
        self.lineart = QCheckBox('Branco transparente')
        self.lineart.setChecked(True)
        self.lineart.setToolTip('Deixa só o traço escuro: o mapa de calor aparece por baixo do desenho')
        self.lineart.toggled.connect(self.rebuild)
        self.rot = QComboBox()
        for d in (0, 90, 180, 270):
            self.rot.addItem(f'Girar {d}°' if d else 'Sem giro', d)
        self.rot.currentIndexChanged.connect(self.rebuild)
        self.crop = QCheckBox('Ignorar itens soltos')
        self.crop.setChecked(True)
        self.crop.setToolTip('Alguns DXF têm um traço esquecido muito longe do desenho, o que encolhe tudo. Ligado, esses itens ficam de fora.')
        self.crop.toggled.connect(self._crop_changed)
        opts.addWidget(self.lineart)
        opts.addWidget(self.rot)
        opts.addWidget(self.crop)
        form.addLayout(opts)

        self.warn = QLabel()
        self.warn.setWordWrap(True)
        bind_css(self.warn, lambda: f'color:{C.red}; font-size:12px;')
        form.addWidget(self.warn)

        self.wall_box = QWidget()
        wb = QVBoxLayout(self.wall_box)
        wb.setContentsMargins(0, 4, 0, 0)
        self.make_walls = QCheckBox('Criar paredes a partir das camadas marcadas')
        self.make_walls.toggled.connect(self._walls_dirty)
        wb.addWidget(self.make_walls)
        wr = QHBoxLayout()
        self.mat = QComboBox()
        for k, m in MATS.items():
            self.mat.addItem(m['name'], k)
        self.mat.setCurrentIndex(self.mat.findData('brick'))
        self.merge = QCheckBox('Unir os dois traços de cada parede')
        self.merge.setChecked(True)
        self.merge.setToolTip('Paredes desenhadas com espessura têm duas linhas; ligado, viram uma só no meio')
        self.merge.toggled.connect(self._walls_dirty)
        wr.addWidget(QLabel('Material'))
        wr.addWidget(self.mat)
        wr.addWidget(self.merge)
        wb.addLayout(wr)
        mr = QHBoxLayout()
        mr.addWidget(QLabel('No máximo'))
        self.max_walls = QSpinBox()
        self.max_walls.setRange(20, 800)
        self.max_walls.setValue(400)
        self.max_walls.setSuffix(' paredes')
        self.max_walls.valueChanged.connect(self._walls_dirty)
        mr.addWidget(self.max_walls)
        mr.addStretch(1)
        wb.addLayout(mr)
        self.replace = QCheckBox(f'Substituir as {existing_walls} paredes atuais')
        self.replace.setVisible(existing_walls > 0)
        wb.addWidget(self.replace)
        self.wall_info = QLabel()
        self.wall_info.setWordWrap(True)
        bind_css(self.wall_info, lambda: f'color:{C.mute}; font-size:12px;')
        wb.addWidget(self.wall_info)
        form.addWidget(self.wall_box)
        form.addStretch(1)

        sc = QScrollArea()
        sc.setWidget(side)
        sc.setWidgetResizable(True)
        sc.setFrameShape(QScrollArea.Shape.NoFrame)
        sc.setMinimumWidth(420)
        outer_r = QVBoxLayout()
        outer_r.addWidget(sc, 1)
        row = QHBoxLayout()
        cancel = QPushButton('Cancelar')
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton('Importar')
        self.ok.setObjectName('main')
        self.ok.setEnabled(False)
        self.ok.clicked.connect(self._import)
        row.addStretch(1)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        outer_r.addLayout(row)
        outer.addLayout(outer_r, 2)
        self._calib_pts = []
        self._set_mode(None)

    # ---------- abrir ----------
    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Escolher a planta', '', FILTER)
        if path:
            self.load_path(path)

    def load_path(self, path):
        """Lê o arquivo; devolve True se deu certo (mostra o erro numa caixa se não)."""
        ext = os.path.splitext(path)[1].lower()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            if ext == '.pdf':
                self.pages = fr.pdf_pages(path)
                self.plan, self.kind = None, 'pdf'
                self.page.blockSignals(True)
                self.page.setRange(1, len(self.pages))
                self.page.setValue(1)
                self.page.blockSignals(False)
                self.raw = fr.render_pdf(path, 0)
            elif ext in ('.dxf', '.dwg'):
                self.plan = (load_dwg if ext == '.dwg' else load_dxf)(path)
                self.kind, self.raw = ext[1:], None
            elif ext in ('.png', '.jpg', '.jpeg', '.bmp'):
                self.plan, self.kind, self.raw = None, 'img', fr.load_image(path)
            else:
                raise fr.RenderError('Formato não suportado. Use PDF, DXF, DWG, PNG, JPG ou BMP.')
        except (DwgError, DxfError, fr.RenderError) as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, 'Não consegui importar', str(e))
            return False
        QApplication.restoreOverrideCursor()
        self.path = path
        self.name.setText(os.path.basename(path))
        self._after_load()
        return True

    def _after_load(self):
        cad = self.plan is not None
        self.page_row.setVisible(self.kind == 'pdf' and len(self.pages) > 1)
        self.print_row.setVisible(self.kind == 'pdf')
        self.layers.setVisible(cad)
        self.wall_box.setVisible(cad)
        self.lineart.setVisible(not cad)
        self.rot.setVisible(not cad)
        self.crop.setVisible(cad)
        self.layers.blockSignals(True)
        self.layers.clear()
        if cad:
            for name in sorted(self.plan.layers, key=lambda n: (not is_wall_layer(n), n.lower())):
                it = QTreeWidgetItem([name, '', '', str(self.plan.count(name))])
                it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                it.setCheckState(1, Qt.CheckState.Checked)
                it.setCheckState(2, Qt.CheckState.Checked if is_wall_layer(name) else Qt.CheckState.Unchecked)
                self.layers.addTopLevelItem(it)
            for i in range(4):
                self.layers.resizeColumnToContents(i)
            self.make_walls.setChecked(any(is_wall_layer(n) for n in self.plan.layers))
        self.layers.blockSignals(False)
        self.rebuild()
        if cad:
            self.width.blockSignals(True)
            self.width.setValue(min(1000, self._extent_w() * self.plan.units_m))     # o rebuild() mexe na escala: usa a do arquivo
            self.px_.setValue(0)
            self.py_.setValue(0)
            self.width.blockSignals(False)
            self._sync()
            self.status.setText(f'Unidade do desenho: {self.plan.units_name}. Confira a largura; se estiver errada, use “Calibrar por uma medida”.')
        else:
            self._fit()
            self.status.setText('Use “Calibrar por uma medida” ou a escala impressa do PDF para acertar o tamanho real.')
        self.ok.setEnabled(True)

    def _page_changed(self, n):
        try:
            self.raw = fr.render_pdf(self.path, n - 1)
        except fr.RenderError as e:
            QMessageBox.warning(self, 'Não consegui ler a página', str(e))
            return
        self.rebuild()
        self._fit()

    # ---------- imagem ----------
    def _extent(self):
        return self.plan.core if self.crop.isChecked() else self.plan.extent

    def _hidden(self):
        return {self.layers.topLevelItem(i).text(0) for i in range(self.layers.topLevelItemCount())
                if self.layers.topLevelItem(i).checkState(1) != Qt.CheckState.Checked}

    def _walls_layers(self):
        return [self.layers.topLevelItem(i).text(0) for i in range(self.layers.topLevelItemCount())
                if self.layers.topLevelItem(i).checkState(2) == Qt.CheckState.Checked]

    def rebuild(self, *_):
        if self.kind is None:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            if self.plan is not None:
                self.img = fr.render_dxf(self.plan, self._extent(), self._hidden())
            else:
                img = fr.line_art(self.raw) if self.lineart.isChecked() else self.raw
                self.img = fr.rotated(img, self.rot.currentData() or 0)
        finally:
            QApplication.restoreOverrideCursor()
        self.preview.img = self.img
        self._sync()

    def _layers_changed(self, item, col):
        if col == 1:
            self.rebuild()
        elif col == 2:
            self._walls_dirty()

    def _crop_changed(self):
        s = self.unit_scale                    # a escala (m por unidade do desenho) não muda ao recortar: o tamanho é que muda
        self.rebuild()
        self.width.blockSignals(True)
        self.width.setValue(min(1000, self._extent_w() * s))
        self.width.blockSignals(False)
        self._sync()

    def _extent_w(self):
        ext = self._extent()
        return ext[2] - ext[0]

    # ---------- tamanho e posição ----------
    def _aspect(self):
        return self.img.height() / self.img.width() if self.img is not None else 1.0

    def _sync(self):
        if self.img is None:
            return
        w = self.width.value()
        h = w * self._aspect()
        self.height_lbl.setText(f'{h:.2f} m')
        p = self.preview
        p.x, p.y, p.w, p.h, p.opacity = self.px_.value(), self.py_.value(), w, h, self.opacity.value() / 100
        over = geometry.overflow(p.x, p.y, w, h)
        parts = {'à esquerda': over['left'], 'em cima': over['top'], 'à direita': over['right'], 'embaixo': over['bottom']}
        bad = [f'{v:.1f} m {k}' for k, v in parts.items() if v > .05]
        self.warn.setText('O desenho passa da área da planta (60 × 36 m): ' + ', '.join(bad) + '. Essa parte fica de fora. '
                          'Mude a posição ou confira a escala.' if bad else '')
        if self.plan is not None:
            self.unit_scale = w / self._extent_w()
            self._walls_dirty()
        self.preview.update()

    def _width_changed(self, _):
        self._sync()

    def _pos_changed(self, _):
        self._sync()

    def _opacity_changed(self, _):
        self._sync()

    def _fit(self):
        if self.img is None:
            return
        w, h = geometry.fit(self.img.width(), self.img.height())
        self.width.blockSignals(True)
        self.px_.blockSignals(True)
        self.py_.blockSignals(True)
        self.width.setValue(w)
        self.px_.setValue((geometry.PLANT_W - w) / 2)
        self.py_.setValue((geometry.PLANT_H - h) / 2)
        self.width.blockSignals(False)
        self.px_.blockSignals(False)
        self.py_.blockSignals(False)
        self._sync()

    def _apply_ratio(self):
        if self.kind != 'pdf' or not self.pages:
            return
        pw, ph = self.pages[self.page.value() - 1]
        if (self.rot.currentData() or 0) in (90, 270):
            pw = ph
        self.width.setValue(min(1000, geometry.width_from_scale(pw, self.ratio.value())))

    # ---------- calibrar ----------
    def _set_mode(self, text):
        self.preview.calibrating = text is not None
        self.preview.setCursor(Qt.CursorShape.CrossCursor if text else Qt.CursorShape.ArrowCursor)
        self.preview.points = []
        self._calib_pts = []
        if text:
            self.status.setText(text)
        self.preview.update()

    def _calib_start(self):
        if self.img is not None:
            self._set_mode('Calibrando: clique no 1º ponto e depois no 2º, de uma distância que você conhece (uma porta de 0,9 m, uma cota).')

    def _calib_click(self, x, y):
        self._calib_pts.append((x, y))
        self.preview.points = list(self._calib_pts)
        self.preview.update()
        if len(self._calib_pts) < 2:
            return
        a, b = self._calib_pts
        cur = geometry.dist(a, b)
        real, ok = QInputDialog.getDouble(self, 'Distância real', 'Quantos metros há de verdade entre os dois pontos?', round(cur, 2), 0.05, 1000, 2)
        if ok:
            try:
                self.width.setValue(min(1000, geometry.width_from_known_distance(self.width.value(), cur, real)))
            except ValueError:
                pass
        self._set_mode(None)
        self.status.setText('Escala ajustada. Confira o resultado e, se preciso, calibre de novo com outra medida.')

    # ---------- paredes ----------
    def _walls_dirty(self, *_):
        if self.plan is not None:
            self._walls_timer.start()

    def _compute_walls(self):
        p = self.preview
        if self.plan is None or not self.make_walls.isChecked():
            p.walls = []
            self.wall_info.setText('')
            p.update()
            return
        walls, st = extract_walls(self.plan, self._walls_layers(), self._extent(), self.unit_scale, self.px_.value(), self.py_.value(),
                                  self.merge.isChecked(), self.max_walls.value())
        p.walls, self._walls, self._stats = walls, walls, st
        txt = f'{st["kept"]} paredes (de {st["raw"]} traços).'
        if st['truncated']:
            txt += f' Havia {st["merged"]}: ficaram só as {st["kept"]} mais longas. Escolha menos camadas ou aumente o limite.'
        elif st['kept'] > 250:
            txt += ' Muitas paredes deixam o mapa de calor mais lento.'
        if st['raw'] and not st['kept']:
            txt = 'Nenhuma parede dentro da planta com essas camadas. Confira a escala, a posição e as camadas marcadas.'
        self.wall_info.setText(txt + ' As paredes aparecem em vermelho na prévia.')
        p.update()

    # ---------- importar ----------
    def _import(self):
        if self.img is None:
            return
        self._compute_walls()
        walls = list(self.preview.walls) if self.make_walls.isChecked() and self.plan is not None else []
        w = self.width.value()
        h = w * self._aspect()
        self.result_data = dict(
            under=dict(png=fr.to_b64(self.img), x=round(self.px_.value(), 3), y=round(self.py_.value(), 3), w=round(w, 3), h=round(h, 3),
                       opacity=self.opacity.value() / 100, visible=True, name=os.path.basename(self.path)),
            walls=walls, material=self.mat.currentData(), replace_walls=self.replace.isChecked() and bool(walls))
        self.accept()
