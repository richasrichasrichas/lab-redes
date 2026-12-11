"""Desfazer/refazer e o aviso de falha ao salvar."""
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['XDG_CONFIG_HOME'] = os.path.join(tempfile.mkdtemp(), 'cfg')

from PyQt6.QtWidgets import QApplication

from labredes import Lab
from ui import storage, theme
from ui.main_window import MainWindow

app = QApplication([])
theme.setup(app)
w = MainWindow(Lab()); w.show(); w.start()
lab, ss = w.lab, w.ss
base = len(lab.M['walls'])

w.undo(); assert len(lab.M['walls']) == base, 'sem histórico não muda nada'

lab.add_wall(5, 5, 20, 5, 'brick'); ss.changed(True); w.save()
lab.add_wall(5, 8, 20, 8, 'brick'); ss.changed(True); w.save()
assert len(lab.M['walls']) == base + 2 and len(w._undo) == 2

w.undo(); assert len(lab.M['walls']) == base + 1
w.undo(); assert len(lab.M['walls']) == base
w.undo(); assert len(lab.M['walls']) == base and not w._undo
w.redo(); assert len(lab.M['walls']) == base + 1
w.redo(); assert len(lab.M['walls']) == base + 2
w.redo(); assert len(lab.M['walls']) == base + 2

# uma edição nova descarta o "refazer"
w.undo(); lab.add_wall(1, 1, 2, 2, 'brick'); ss.changed(True); w.save()
assert not w._redo and len(lab.M['walls']) == base + 2

# mover um aparelho também desfaz; o fundo importado não se perde
ap = next(d for d in lab.devs if d.kind == 'ap'); x0 = ap.x
lab.M['under']['0'] = dict(png='AAAA', x=0, y=0, w=10, h=10, opacity=.5, visible=True, name='f.png')
ap.x += 3; ss.changed(False); w.save()
w.undo(); ap = next(d for d in lab.devs if d.kind == 'ap')
assert abs(ap.x - x0) < 1e-9 and lab.M['under'].get('0', {}).get('png') == 'AAAA'

# trocar de cenário zera o histórico
w.load_scenario('oculto'); assert not w._undo and not w._redo

# falha ao salvar avisa uma vez só
avisos = []
ss.hint_changed.connect(avisos.append)
def falha(*a, **k): raise OSError(28, 'Sem espaço no dispositivo')
storage.save = falha
lab.add_wall(3, 3, 9, 3, 'brick'); ss.changed(True); w.save(); w.save()
assert sum('Não consegui salvar' in a for a in avisos) == 1, avisos
print('histórico: tudo certo')
