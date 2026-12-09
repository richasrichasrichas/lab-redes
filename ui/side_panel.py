"""Painel da direita: abas Propriedades, Diagnóstico, Estatísticas, Eventos e PDUs."""
from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QPushButton, QStackedWidget,
                             QTextBrowser, QVBoxLayout, QWidget)

from labredes.constants import MATS
from .html_panes import diag_html, log_html, pdu_html, stats_html
from .props_pane import PropsPane
from .theme import C

TABS = [('props', 'Propriedades'), ('diag', 'Diagnóstico'), ('stats', 'Estatísticas'), ('log', 'Eventos'), ('pdu', 'PDUs')]


class SidePanel(QWidget):
    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.ss, self.lab = session, session.lab
        self.tab = 'props'
        self.log_filter = 'all'
        self._last_html = None
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.setSpacing(4)
        self.group = QButtonGroup(self)
        self.btns = {}
        for key, text in TABS:
            b = QPushButton(text)
            b.setCheckable(True)
            b.setStyleSheet('padding:3px 3px; font-size:12px;')
            b.clicked.connect(lambda _=False, k=key: self.set_tab(k))
            self.group.addButton(b)
            self.btns[key] = b
            row.addWidget(b)
        v.addLayout(row)
        frame = QFrame()
        frame.setObjectName('pane')
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(6, 6, 6, 6)
        self.stack = QStackedWidget()
        self.props = PropsPane(session)
        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(self._link)
        self.stack.addWidget(self.props)
        self.stack.addWidget(self.browser)
        fl.addWidget(self.stack)
        v.addWidget(frame, 1)
        self.btns['props'].setChecked(True)
        session.sel_changed.connect(self.on_sel_changed)
        session.tab_requested.connect(self.set_tab)

    def on_sel_changed(self):
        if self.tab == 'props':
            self.props.rebuild()

    def set_tab(self, t):
        if t == self.tab and self.stack.currentIndex() == (0 if t == 'props' else 1):
            self.btns[t].setChecked(True)
            return
        self.tab = t
        self.btns[t].setChecked(True)
        self._last_html = None
        self.stack.setCurrentIndex(0 if t == 'props' else 1)
        if t == 'props':
            self.props.rebuild()
        else:
            self.render(True)

    def _html(self):
        lab = self.lab
        return {'diag': diag_html, 'stats': stats_html, 'log': lambda l: log_html(l, self.log_filter), 'pdu': pdu_html}[self.tab](lab)

    def render(self, force=False):
        if self.tab == 'props':
            self.props.sync()
            return
        lab = self.lab
        if not force:
            if self.tab == 'diag' and not lab.diag_dirty:
                return
            if self.tab == 'log' and not lab.log_dirty:
                return
            if self.tab == 'pdu' and not lab.pdu_dirty:
                return
        lab.diag_dirty = lab.log_dirty = lab.pdu_dirty = False if self.tab in ('diag', 'log', 'pdu') else lab.diag_dirty
        html = f'<body style="color:{C.ink}; font-size:13px;">{self._html()}</body>'
        if html == self._last_html:
            return
        self._last_html = html
        sb = self.browser.verticalScrollBar()
        keep = sb.value()
        self.browser.setHtml(html)
        sb.setValue(keep)

    def _link(self, url: QUrl):
        s = url.toString()
        lab = self.lab
        if s.startswith('lf:'):
            self.log_filter = s[3:]
            self.render(True)
        elif s == 'act:zero':
            from labredes.model import St  # noqa: F401
            from labredes.model import zero_stat
            for st in lab.S.st.values():
                st.stat = zero_stat()
            for c in lab.S.ch.values():
                c['busy'] = c['coll'] = 0
                c['s'] = c['cs'] = lab.S.t
            lab.S.t0stat = lab.S.t
            self.render(True)
        elif s == 'act:ff':
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                lab.fast_forward(1_000_000)
            finally:
                QApplication.restoreOverrideCursor()
            self.render(True)
        elif s == 'act:clrpdu':
            lab.S.pdus = []
            self.render(True)
