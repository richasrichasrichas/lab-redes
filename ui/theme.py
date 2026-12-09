"""Tema claro/escuro, igual às cores da versão web."""
from PyQt6.QtGui import QColor, QPalette

LIGHT = dict(bg='#ffffff', ink='#111418', mute='#4f5661', soft='#f2f4f7', card='#ffffff', line='#dde1e6', blue='#0a5cff', green='#00a05a')
DARK = dict(bg='#0e1116', ink='#eef1f5', mute='#a6afbb', soft='#171c24', card='#1d232c', line='#2b323d', blue='#4d8dff', green='#22c27c')


class Theme:
    red = '#e6261f'
    amber = '#ffb400'
    bt = '#1593c4'
    data = '#d99400'
    rts = '#7b4dff'
    dark = False

    def __init__(self):
        self.apply_colors(LIGHT)

    def apply_colors(self, d):
        for k, v in d.items():
            setattr(self, k, v)


C = Theme()


def qc(color, alpha=1.0):
    q = QColor(color)
    q.setAlphaF(alpha)
    return q


def setup(app):
    """Escolhe claro/escuro pelo sistema e ajusta a paleta do Qt."""
    app.setStyle('Fusion')
    C.dark = app.styleHints().colorScheme().name == 'Dark' or app.palette().color(QPalette.ColorRole.Window).lightness() < 110
    C.apply_colors(DARK if C.dark else LIGHT)
    p = QPalette()
    for role, key in [(QPalette.ColorRole.Window, 'bg'), (QPalette.ColorRole.Base, 'card'), (QPalette.ColorRole.AlternateBase, 'soft'),
                      (QPalette.ColorRole.Button, 'soft'), (QPalette.ColorRole.WindowText, 'ink'), (QPalette.ColorRole.Text, 'ink'),
                      (QPalette.ColorRole.ButtonText, 'ink'), (QPalette.ColorRole.ToolTipBase, 'card'), (QPalette.ColorRole.ToolTipText, 'ink'),
                      (QPalette.ColorRole.PlaceholderText, 'mute')]:
        p.setColor(role, QColor(getattr(C, key)))
    p.setColor(QPalette.ColorRole.Highlight, QColor(C.red))
    p.setColor(QPalette.ColorRole.HighlightedText, QColor('#ffffff'))
    p.setColor(QPalette.ColorRole.Link, QColor(C.blue))
    app.setPalette(p)
    app.setStyleSheet(f'''
        QToolTip {{ color:{C.ink}; background:{C.card}; border:1px solid {C.line}; }}
        QPushButton, QToolButton {{ border:2px solid {C.ink}; border-radius:14px; padding:4px 12px; background:{C.bg}; font-weight:600; }}
        QPushButton:checked, QToolButton:checked {{ background:{C.ink}; color:{C.bg}; }}
        QPushButton:disabled {{ color:{C.mute}; border-color:{C.line}; }}
        QPushButton:focus {{ border-color:{C.blue}; }}
        QPushButton#tab {{ padding:4px 3px; font-size:12px; border-radius:12px; }}
        QPushButton#main {{ background:{C.ink}; color:{C.bg}; }}
        QToolButton.tool, QToolButton#tool {{ border:2px solid transparent; border-radius:10px; background:{C.soft}; padding:2px; font-size:11px; }}
        QToolButton#tool:checked {{ border-color:{C.red}; background:{C.bg}; color:{C.ink}; }}
        QFrame#timebar, QFrame#pane {{ border:2px solid {C.line}; border-radius:12px; }}
        QLabel#tip {{ background:{C.soft}; border-left:5px solid {C.red}; border-radius:6px; padding:8px 12px; }}
        QLabel#live {{ background:{C.soft}; border-radius:8px; padding:10px; }}
        QComboBox {{ border:2px solid {C.line}; border-radius:12px; padding:4px 10px; background:{C.bg}; }}
        QComboBox:hover, QComboBox:focus {{ border-color:{C.ink}; }}
        QComboBox QAbstractItemView {{ background:{C.card}; selection-background-color:{C.red}; }}
        QLineEdit {{ border:2px solid {C.line}; border-radius:8px; padding:4px 8px; background:{C.bg}; }}
        QLineEdit:focus {{ border-color:{C.blue}; }}
        QPushButton:hover, QToolButton:hover {{ border-color:{C.red}; }}
        QScrollBar:vertical {{ width:10px; background:transparent; }}
        QScrollBar::handle:vertical {{ background:{C.line}; border-radius:5px; min-height:30px; }}
        QScrollBar:horizontal {{ height:10px; background:transparent; }}
        QScrollBar::handle:horizontal {{ background:{C.line}; border-radius:5px; min-width:30px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
        QTextBrowser {{ border:none; background:transparent; }}
        QSlider::groove:horizontal {{ height:6px; background:{C.line}; border-radius:3px; }}
        QSlider::handle:horizontal {{ background:{C.red}; width:16px; margin:-6px 0; border-radius:8px; }}
    ''')
