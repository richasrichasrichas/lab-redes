"""Biblioteca de materiais e tipos de parede (estilo BIM): camadas, perdas, persistência, editor e paleta."""
import copy
import json
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
tmp = tempfile.mkdtemp()
os.environ['XDG_CONFIG_HOME'] = os.path.join(tmp, 'cfg')

from labredes import Lab, library
from labredes.constants import FILLS, GX, MATS, wall_db

# ---------------------------------------------------------------- padrões = valores antigos
old = dict(drywall=(3, 4), wood=(4, 6), glass=(3, 5), brick=(8, 12), concrete=(15, 23), metal=(30, 35))
assert {k: (m['l24'], m['l5']) for k, m in MATS.items()} == old
oldf = dict(fiberglass=(.5, 1), rockwool=(1, 1.5), acoustic=(1, 2), foam=(.5, .5), foil=(8, 10))
assert {k: (f['l24'], f['l5']) for k, f in FILLS.items() if k != 'none'} == oldf

# ---------------------------------------------------------------- tipo com camadas: soma dB/cm × cm
lib = library.defaults()
lib['materials']['painel'] = dict(name='Painel OSB', col='#c8a165', a24=.5, a5=.8)
lib['types']['stud'] = dict(name='Parede leve', col='#aa8855', w=5, layers=[['drywall', 1.25], ['painel', 1.5], ['drywall', 1.25]])
lab = Lab(); lab.load(lambda L: None)
lab.set_library(lib)
t = MATS['stud']
assert abs(t['l24'] - (.3 * 1.25 * 2 + .5 * 1.5)) < .01 and abs(t['l5'] - (.4 * 1.25 * 2 + .8 * 1.5)) < .01 and t['cm'] == 4.0
ap = lab.add_dev('ap', 10, 10); w = lab.add_wall(15, 0, 15, 30, 'stud'); lab.rebuild()
assert abs(lab.wall_loss(10, 10, 20, 10, '2.4') - t['l24']) < 1e-9
g0 = lab.grid_for(ap)[10 * GX + 50]
lib2 = copy.deepcopy(lib); lib2['materials']['painel']['a24'] = 2.5
lab.set_library(lib2); lab.rebuild()                                           # mudar o material muda o mapa de calor
assert abs((g0 - lab.grid_for(ap)[10 * GX + 50]) - 2.0 * 1.5) < 1e-9
w['fill'] = 'rockwool'; assert abs(wall_db(w, 'l24') - (MATS['stud']['l24'] + 1)) < 1e-9
lib2['materials']['rockwool']['a24'] = .3                                       # enchimento editado: 10 cm de miolo
lab.set_library(lib2); assert abs(FILLS['rockwool']['l24'] - 3.0) < 1e-9

# ---------------------------------------------------------------- vai e volta no JSON; planta padrão não grava biblioteca
data = json.loads(json.dumps(lab.to_json()))
assert data['lib']['types']['stud']['layers'][1][0] == 'painel'
lab.load(None, data)
assert 'stud' in MATS and lab.M['walls'][0]['mat'] == 'stud' and abs(MATS['stud']['l24'] - 4.5) < .01
lab.load(lambda L: None)                                                       # nova planta: padrões, sem restos da anterior
assert 'stud' not in MATS and library.is_default(library.current()) and lab.to_json()['lib'] is None
old_plant = lab.to_json(); old_plant.pop('lib'); lab.load(None, old_plant); assert library.is_default(library.current())

# ---------------------------------------------------------------- tipo que sumiu: a parede cai no primeiro tipo
lab.load(lambda L: None); lab.set_library(lib); lab.add_wall(1, 1, 5, 1, 'stud')
lab.set_library(library.defaults())
assert all(w['mat'] in MATS for w in lab.M['walls']) and lab.M['walls'][-1]['mat'] == 'drywall'
bad = lab.to_json(); bad['walls'][0]['mat'] = 'fantasma'; lab.load(None, bad); assert lab.M['walls'][0]['mat'] == 'drywall'

# ---------------------------------------------------------------- validação de arquivo
for broken in (None, {}, {'materials': {}, 'types': {}}, dict(materials={'a': dict(name='x', col='#fff', a24='z', a5=1)}, types={'t': dict(name='t', layers=[['a', 1]])}),
               dict(materials={'a': dict(name='x', col='#111111', a24=1, a5=1)}, types={'t': dict(name='t', layers=[['nao', 1]])}),
               dict(materials={'a': dict(name='x', col='#111111', a24=1, a5=1)}, types={'t': dict(name='t', layers=[])})):
    try:
        library.clean(broken); raise SystemExit(f'aceitou biblioteca inválida: {broken}')
    except ValueError:
        pass
ok = library.clean(dict(materials={'a': dict(name='x', col='vermelho', a24=-3, a5=1)}, types={'t': dict(name='t', w=99, layers=[['a', 0]])}))
assert ok['materials']['a']['col'] == '#888888' and ok['materials']['a']['a24'] == 0 and ok['types']['t']['w'] == 14 and ok['types']['t']['layers'][0][1] == .1
library.apply(None)
bad = lab.to_json(); bad['lib'] = {'lixo': 1}; lab.load(None, bad); assert library.is_default(library.current())   # lib corrompida: ignora

# ---------------------------------------------------------------- editor e janela principal
from PyQt6.QtWidgets import QApplication, QMessageBox

app = QApplication([])
from ui import theme, themes

theme.store = themes.Store(os.path.join(tmp, 'tema.json')); theme.setup(app)
from ui.main_window import MainWindow
from ui.material_dialog import MaterialDialog

msgs = []
QMessageBox.information = staticmethod(lambda *a, **k: msgs.append(a[2]))
QMessageBox.warning = staticmethod(lambda *a, **k: msgs.append(a[2]))
lab = Lab(); w = MainWindow(lab); w.show()
assert 'brick' in w.palette_bar.buttons
lab.add_wall(3, 3, 9, 3, 'brick')
usage = dict(types={k: sum(1 for x in lab.M['walls'] if x['mat'] == k) for k in MATS}, fills={})
d = MaterialDialog(library.current(), usage, w)
assert d.mlist.count() == 11 and d.tlist.count() == 6
d.tabs.setCurrentIndex(1); d._mat_new(); assert d.mlist.count() == 12
d.m_name.setText('Compensado'); d.m_name.textEdited.emit('Compensado'); d.m_a24.setValue(.9); d.m_fill.setChecked(True)
assert d.lib['materials']['mat1'] == dict(name='Compensado', col='#8a8f98', a24=.9, a5=.8, fill=True)
d._type_new(); d.t_name.setText('Divisória'); d.t_name.textEdited.emit('Divisória'); d._layer_add()
assert len(d.lib['types']['tipo1']['layers']) == 2 and 'Divisória' in d.tlist.currentItem().text()
d.layers.cellWidget(1, 0).setCurrentIndex(d.layers.cellWidget(1, 0).findData('mat1')); d.layers.cellWidget(1, 0).activated.emit(0)
d.layers.cellWidget(1, 1).setValue(2.0)
assert d.lib['types']['tipo1']['layers'][1] == ['mat1', 2.0]
d.tabs.setCurrentIndex(1); d.mlist.setCurrentRow(d.mlist.count() - 1); n = len(msgs); d._mat_del(); assert len(msgs) == n + 1 and 'mat1' in d.lib['materials']   # camada de “Divisória”
d.tabs.setCurrentIndex(0); d.tlist.setCurrentRow(list(d.lib['types']).index('brick')); n = len(msgs); d._type_del(); assert len(msgs) == n + 1 and 'brick' in d.lib['types']   # em uso por 1 parede
d._layer_move(1); d._type_dup(); assert len(d.lib['types']) == 8
d.tlist.setCurrentRow(list(d.lib['types']).index('tipo2')); d._type_del(); assert 'tipo2' not in d.lib['types']
d._accept(); res = d.result_lib
assert res['types']['tipo1']['name'] == 'Divisória'
w.lab.set_library(res); w.lab.rebuild(); w.palette_bar.rebuild_walls()
assert 'tipo1' in w.palette_bar.buttons and w.palette_bar.buttons['tipo1'].text() == 'Divisória'
w.ss.set_tool('tipo1'); w.palette_bar.buttons['tipo1'].click(); assert w.ss.tool == 'tipo1'
lib3 = library.current(); del lib3['types']['tipo1']
lab.set_library(lib3); w.palette_bar.rebuild_walls(); assert 'tipo1' not in w.palette_bar.buttons and w.ss.tool == 'select'   # apagou o tipo ativo
# carregar planta com biblioteca própria refaz a paleta
data = copy.deepcopy(lab.to_json()); data['lib'] = res
w.load_scenario(None, data); assert 'tipo1' in w.palette_bar.buttons
w.load_scenario('hidden' if 'hidden' in __import__('labredes').SCEN else next(iter(__import__('labredes').SCEN))); assert 'tipo1' not in w.palette_bar.buttons
# exportar e importar
d2 = MaterialDialog(res, dict(types={}, fills={}), w)
p = os.path.join(tmp, 'lib.json')
from PyQt6.QtWidgets import QFileDialog

QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (p, '')); d2._export()
d3 = MaterialDialog(library.defaults(), dict(types={}, fills={}), w)
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (p, '')); d3._import()
assert d3.lib == res and d3.tlist.count() == len(res['types'])
open(p, 'w').write('{"x": 1}'); n = len(msgs); d3._import(); assert len(msgs) == n + 1
d3._reset(); assert library.is_default(d3.lib)
print('materiais: tudo certo')
