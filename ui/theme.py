"""Aplicação do tema de cores (claro, escuro, pré-definidos ou do usuário) em tempo real."""
import weakref

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

from . import themes


class Theme:
    """Cores em uso. Os widgets leem daqui na hora de desenhar; `apply` troca tudo de uma vez."""
    dark = False

    def __init__(self):
        self.apply_colors(themes.PRESETS['Claro'])

    def apply_colors(self, d):
        for k, v in d.items():
            setattr(self, k, v)
        self.dark = themes.is_dark(d)


C = Theme()
store = themes.Store()
_bindings = []          # (weakref do widget, função) que reestilizam o widget quando o tema muda


def bind(widget, fn):
    """Chama fn(widget) agora e de novo a cada troca de tema (para estilos com cor fixa no código)."""
    fn(widget)
    _bindings.append((weakref.ref(widget), fn))


def bind_css(widget, css):
    """setStyleSheet(css()) agora e a cada troca de tema; `css` é uma função sem argumentos."""
    bind(widget, lambda w: w.setStyleSheet(css()))


def bind_text(label, text):
    """setText(text()) agora e a cada troca de tema (textos HTML com cores)."""
    bind(label, lambda w: w.setText(text()))


def _refresh_bindings():
    alive = []
    for ref, fn in _bindings:
        w = ref()
        if w is None:
            continue
        try:
            fn(w)
            alive.append((ref, fn))
        except RuntimeError:        # o objeto C++ já foi destruído
            pass
    _bindings[:] = alive


def qc(color, alpha=1.0):
    q = QColor(color)
    q.setAlphaF(alpha)
    return q


def _system_dark(app):
    return app.styleHints().colorScheme().name == 'Dark' or app.palette().color(QPalette.ColorRole.Window).lightness() < 110


def setup(app):
    """Estilo Fusion e o tema guardado (ou o do sistema)."""
    app.setStyle('Fusion')
    app._system_dark = _system_dark(app)       # medido antes de a paleta própria entrar
    apply(app, store.colors(system_dark=app._system_dark))


def system_dark(app=None):
    app = app or QApplication.instance()
    return getattr(app, '_system_dark', False)


def apply(app, colors):
    """Troca o tema da aplicação inteira, sem reiniciar."""
    C.apply_colors(colors)
    p = QPalette()
    for role, key in [(QPalette.ColorRole.Window, 'bg'), (QPalette.ColorRole.Base, 'card'), (QPalette.ColorRole.AlternateBase, 'soft'),
                      (QPalette.ColorRole.Button, 'soft'), (QPalette.ColorRole.WindowText, 'ink'), (QPalette.ColorRole.Text, 'ink'),
                      (QPalette.ColorRole.ButtonText, 'ink'), (QPalette.ColorRole.ToolTipBase, 'card'), (QPalette.ColorRole.ToolTipText, 'ink'),
                      (QPalette.ColorRole.PlaceholderText, 'mute')]:
        p.setColor(role, QColor(getattr(C, key)))
    p.setColor(QPalette.ColorRole.Highlight, QColor(C.accent))
    p.setColor(QPalette.ColorRole.HighlightedText, QColor(themes.contrast_text(C.accent)))
    p.setColor(QPalette.ColorRole.Link, QColor(C.blue))
    app.setPalette(p)
    app.setStyleSheet(stylesheet())
    _refresh_bindings()
    for w in app.allWidgets():
        w.update()


def stylesheet():
    return f'''
        QToolTip {{ color:{C.ink}; background:{C.card}; border:1px solid {C.line}; }}
        QPushButton, QToolButton {{ border:2px solid {C.ink}; border-radius:14px; padding:4px 12px; background:{C.bg}; font-weight:600; }}
        QPushButton:checked, QToolButton:checked {{ background:{C.ink}; color:{C.bg}; }}
        QPushButton:disabled {{ color:{C.mute}; border-color:{C.line}; }}
        QPushButton:focus {{ border-color:{C.blue}; }}
        QPushButton#tab {{ padding:4px 3px; font-size:12px; border-radius:12px; }}
        QPushButton#main {{ background:{C.ink}; color:{C.bg}; }}
        QToolButton.tool, QToolButton#tool {{ border:2px solid transparent; border-radius:10px; background:{C.soft}; padding:2px; font-size:11px; }}
        QToolButton#tool:checked {{ border-color:{C.accent}; background:{C.bg}; color:{C.ink}; }}
        QFrame#timebar, QFrame#pane {{ border:2px solid {C.line}; border-radius:12px; }}
        QLabel#tip {{ background:{C.soft}; border-left:5px solid {C.accent}; border-radius:6px; padding:8px 12px; }}
        QLabel#live {{ background:{C.soft}; border-radius:8px; padding:10px; }}
        QComboBox {{ border:2px solid {C.line}; border-radius:12px; padding:4px 10px; background:{C.bg}; }}
        QComboBox:hover, QComboBox:focus {{ border-color:{C.ink}; }}
        QComboBox QAbstractItemView {{ background:{C.card}; selection-background-color:{C.accent}; selection-color:{themes.contrast_text(C.accent)}; }}
        QLineEdit {{ border:2px solid {C.line}; border-radius:8px; padding:4px 8px; background:{C.bg}; }}
        QLineEdit:focus {{ border-color:{C.blue}; }}
        QListWidget {{ border:2px solid {C.line}; border-radius:10px; background:{C.card}; padding:4px; }}
        QListWidget::item {{ padding:4px 6px; border-radius:8px; }}
        QListWidget::item:selected {{ background:{C.accent}; color:{themes.contrast_text(C.accent)}; }}
        QPushButton:hover, QToolButton:hover {{ border-color:{C.accent}; }}
        QScrollBar:vertical {{ width:10px; background:transparent; }}
        QScrollBar::handle:vertical {{ background:{C.line}; border-radius:5px; min-height:30px; }}
        QScrollBar:horizontal {{ height:10px; background:transparent; }}
        QScrollBar::handle:horizontal {{ background:{C.line}; border-radius:5px; min-width:30px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
        QTextBrowser {{ border:none; background:transparent; }}
        QSlider::groove:horizontal {{ height:6px; background:{C.line}; border-radius:3px; }}
        QSlider::handle:horizontal {{ background:{C.accent}; width:16px; margin:-6px 0; border-radius:8px; }}
    '''
