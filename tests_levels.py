"""Níveis (pavimentos), lajes e obstáculos 3D (forro, duto, tubulação, viga): propagação, mapa de calor, persistência."""
import json
import math
import os
import random
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from labredes import Lab, library
from labredes.constants import CELL, GX, GY, MATS
from labredes.levels import OBST, RX_H, clean_levels, quad_of, seg_prism


def fresh():
    lab = Lab(); lab.load(lambda L: None)
    return lab

# ---------------------------------------------------------------- geometria do prisma
sq = [(0, 0), (2, 0), (2, 2), (0, 2)]
assert seg_prism(-1, 1, 1, 3, 1, 1, sq, 0, 2)                     # atravessa na horizontal
assert not seg_prism(-1, 1, 3, 3, 1, 3, sq, 0, 2)                 # passa por cima
assert seg_prism(1, 1, 0, 1, 1.01, 3, sq, 1, 2)                   # sobe através de uma faixa de altura
assert not seg_prism(-1, 5, 1, 3, 5, 1, sq, 0, 2)                 # fora do contorno
assert not seg_prism(3, 1, 1, 5, 1, 1, sq, 0, 2)                  # termina antes de chegar
assert seg_prism(1, 1, 1, 1.5, 1, 1, sq, 0, 2)                    # começa dentro
q = quad_of(dict(shape='line', x1=0, y1=0, x2=10, y2=0, w=.5)); assert len(q) == 4 and abs(sum(a[1] for a in q)) < 1e-9 and max(p[0] for p in q) == 10
area = lambda q: sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
assert area(quad_of(dict(shape='line', x1=10, y1=0, x2=0, y2=0, w=.5))) > 0 and area(quad_of(dict(shape='rect', x1=5, y1=5, x2=1, y2=1))) > 0

# ---------------------------------------------------------------- uma planta de um nível não mudou
lab = fresh()
assert [l['name'] for l in lab.M['levels']] == ['Térreo'] and lab.M['lv'] == 0 and lab.M['obst'] == [] and lab.M['under'] == {}
ap = lab.add_dev('ap', 10, 10); c = lab.add_dev('laptop', 30, 10); lab.rebuild()
d = 20.0; flat = ap.txp - (20 * math.log10(2437) - 27.55 + 30 * math.log10(d))
assert abs(lab.rx_at(ap, lab.spec(ap), c.x, c.y, c) - flat) < .01

# ---------------------------------------------------------------- dois níveis: laje + distância 3D; paredes de outro nível não contam
lab = fresh()
ap = lab.add_dev('ap', 10, 10)
n1 = lab.add_level('1º pavimento'); assert n1['z'] == 3.0 and [l['name'] for l in lab.M['levels']] == ['Térreo', '1º pavimento']
lab.set_view_level(n1['id'])
up = lab.add_dev('laptop', 10, 10); assert up.lv == n1['id'] and ap.lv == 0
lab.add_wall(5, 0, 5, 30, 'concrete'); lab.set_view_level(0)
lab.add_wall(10, 5, 10, 8, 'brick')                                # no térreo, fora do caminho vertical
lab.rebuild(); sp = lab.spec(ap)
d3 = math.hypot(3.0, 0)                                              # mesmo x,y: só a altura (z=1 em cada nível → 3 m)
exp = ap.txp - (20 * math.log10(sp['fc']) - 27.55 + 30 * math.log10(max(d3, 1))) - MATS['concrete']['l24']
assert abs(lab.rx_at(ap, sp, up.x, up.y, up) - exp) < .01, (lab.rx_at(ap, sp, up.x, up.y, up), exp)
lab.M['levels'][1]['slab'] = 'drywall'; lab._levels_changed()
assert abs(lab.rx_at(ap, sp, up.x, up.y, up) - (exp + MATS['concrete']['l24'] - MATS['drywall']['l24'])) < .01       # a laje vem do tipo escolhido
n2 = lab.add_level('2º pavimento'); lab.M['levels'][2]['slab'] = 'concrete'; lab._levels_changed()
top = lab.add_dev('laptop', 10, 10, lv=n2['id'])
l5 = lab.slab_db(0, n2['id'], 'l24'); assert abs(l5 - (MATS['drywall']['l24'] + MATS['concrete']['l24'])) < 1e-9 and lab.slab_db(n2['id'], 0, 'l24') == l5
# parede do nível onde está o receptor também bloqueia (projeção em planta)
lab.add_wall(5, 0, 5, 30, 'concrete', lv=n2['id']); ap.x = 0; lab.rebuild(); w5 = lab.rx_at(ap, sp, 10, 10, top)
lab.M['walls'] = [w for w in lab.M['walls'] if w['lv'] != n2['id']]; lab.rebuild()
assert abs((lab.rx_at(ap, sp, 10, 10, top) - w5) - MATS['concrete']['l24']) < .01

# ---------------------------------------------------------------- obstáculos: forro e duto
lab = fresh()
ap = lab.add_dev('ap', 10, 10, z=2.8)                              # AP acima do forro (plenum)
lab.add_dev('laptop', 20, 10); lab.rebuild(); sp = lab.spec(ap); cl = lab.devs[1]
free = lab.rx_at(ap, sp, cl.x, cl.y, cl)
f = lab.add_obst('ceiling', 0, 0, 30, 20); assert f['shape'] == 'rect' and (f['z0'], f['z1']) == (2.6, 2.65) and f['lv'] == 0
assert abs((lab.rx_at(ap, sp, cl.x, cl.y, cl) - free) + OBST['ceiling']['db24']) < 1e-9          # AP em cima do forro: o sinal atravessa
assert abs((lab.rx_at(ap, sp, cl.x, cl.y, cl) - free) + 3) < 1e-9
ap.z = 2.0; lab.rebuild()                                           # AP abaixo do forro: sem perda
assert lab.obst_loss(ap.x, ap.y, 2.0, cl.x, cl.y, 1.0, {0}, '2.4') == 0
fi = [o for o in lab.M['obst'] if o is f][0]; fi['db5'] = 9
ap.z = 2.8; ap.band = '5'; lab.rebuild(); sp5 = lab.spec(ap); assert lab.obst_loss(ap.x, ap.y, 2.8, cl.x, cl.y, 1.0, {0}, '5') == 9    # 5 GHz usa db5
lab.M['obst'].clear(); lab._ob = None
ap.band = '2.4'; ap.z = 1.0; lab.rebuild(); free = lab.rx_at(ap, lab.spec(ap), cl.x, cl.y, cl)
duct = lab.add_obst('duct', 15, 0, 15, 20, z0=0.5, z1=2.0)         # duto baixo cruzando o caminho
ap.band = '2.4'; ap.z = 1.0; lab.rebuild()
assert abs((free - lab.rx_at(ap, lab.spec(ap), cl.x, cl.y, cl)) - 12) < 1e-9                       # AP e cliente a 1 m: o duto no meio bloqueia
duct['z0'], duct['z1'] = 2.2, 2.7; lab._ob = None; assert lab.obst_loss(ap.x, ap.y, 1.0, cl.x, cl.y, 1.0, {0}, '2.4') == 0   # duto alto: passa por baixo
other = lab.add_level('Outro'); duct['lv'] = other['id']; duct['z0'] = .5; lab._ob = None
assert lab.obst_loss(ap.x, ap.y, 1.0, cl.x, cl.y, 1.0, {0}, '2.4') == 0                             # obstáculo de outro nível não conta no enlace local

# ---------------------------------------------------------------- mapa de calor == enlace ponto a ponto, em vários cenários
rng = random.Random(5)
lab = fresh(); n1 = lab.add_level('Cima')
for _ in range(25):
    x, y = rng.uniform(0, 55), rng.uniform(0, 30)
    lab.add_wall(x, y, x + rng.uniform(-5, 5), y + rng.choice([0, 4]), rng.choice(list(MATS)), lv=rng.choice([0, n1['id']]))
for k in ('ceiling', 'duct', 'pipe', 'beam'):
    x, y = rng.uniform(0, 40), rng.uniform(0, 25)
    lab.add_obst(k, x, y, x + rng.uniform(3, 15), y + (rng.uniform(3, 12) if k == 'ceiling' else 0), lv=rng.choice([0, n1['id']]), z0=.4, z1=3.2)
a0 = lab.add_dev('ap', 20, 12, z=2.4); a1 = lab.add_dev('ap', 35, 20, lv=n1['id'], band='5', ch=36, z=2.4)
for view in (0, n1['id']):
    lab.set_view_level(view); lab.rebuild()
    for a in (a0, a1):
        g = lab.grid_for(a)
        for _ in range(60):
            i, j = rng.randrange(GX), rng.randrange(GY)
            want = lab.rx_at(a, lab.spec(a), (i + .5) * CELL, (j + .5) * CELL)
            assert abs(g[j * GX + i] - want) < 1e-6, (view, a.id, i, j, g[j * GX + i], want)
lab.set_view_level(0); lab.rebuild(); g0 = lab.grid_for(a1)[500]; lab.set_view_level(n1['id']); assert lab.grid_for(a1)[500] != g0       # trocar o nível refaz o mapa
pr = lab.probe(30, 18); assert pr and pr['ap'] is a1 and 'nobst' in pr

# ---------------------------------------------------------------- persistência, planta antiga, remoção de nível
data = json.loads(json.dumps(lab.to_json()))
lab2 = Lab(); lab2.load(None, data)
assert [l['name'] for l in lab2.M['levels']] == ['Térreo', 'Cima'] and len(lab2.M['obst']) == 4 and lab2.M['lv'] == n1['id']
assert all(w['lv'] in (0, n1['id']) for w in lab2.M['walls']) and lab2.by_id(a1.id).lv == n1['id']
old = lab.to_json()
for k in ('levels', 'obst', 'lv'): old.pop(k)
for w in old['walls']: w.pop('lv')
for d in old['devs']: d.pop('lv', None)
lab3 = Lab(); lab3.load(None, old); assert len(lab3.M['levels']) == 1 and lab3.M['obst'] == [] and lab3.dev_lv(lab3.devs[0]) == 0
assert len([w for w in lab3.M['walls'] if w.get('lv', 0) == 0]) == len(old['walls'])                  # paredes sem nível ficam no térreo
old['under'] = dict(png='abc', x=0, y=0, w=10, h=5, opacity=.5, visible=True, name='x')
lab4 = Lab(); lab4.load(None, old); assert list(lab4.M['under']) == ['0'] and lab4.M['under']['0']['png'] == 'abc'   # fundo antigo vai para o térreo
assert clean_levels(None)[0]['name'] == 'Térreo' and clean_levels([dict(id=1, z=3), dict(id=1, z=6)])[0]['id'] == 0
assert [l['id'] for l in clean_levels([dict(id=2, z=6), dict(id=1, z=3)])] == [1, 2]
lab = fresh(); n1 = lab.add_level(); lab.set_view_level(n1['id']); lab.add_dev('laptop', 5, 5); lab.add_wall(1, 1, 5, 1, 'brick'); lab.add_obst('duct', 1, 1, 9, 1)
lab.M['under'][str(n1['id'])] = dict(png='x'); lab.set_view_level(0); lab.add_dev('ap', 1, 1)
assert lab.remove_level(n1['id']) and len(lab.M['levels']) == 1 and len(lab.devs) == 1 and not lab.M['walls'] and not lab.M['obst'] and lab.M['under'] == {}
assert not lab.remove_level(0)                                                                         # o último nível não sai
lab.load(lambda L: None); assert len(lab.M['levels']) == 1                                            # nova planta volta a um nível

# ---------------------------------------------------------------- interface: barra de níveis, obstáculos com o mouse, corte, diálogo
import tempfile
from PyQt6.QtWidgets import QApplication, QMessageBox
tmp = tempfile.mkdtemp(); os.environ['XDG_CONFIG_HOME'] = os.path.join(tmp, 'cfg')
app = QApplication([])
from ui import theme, themes
theme.store = themes.Store(os.path.join(tmp, 'tema.json')); theme.setup(app)
from ui.main_window import MainWindow
from ui.level_bar import LevelDialog
from ui.palette_bar import PAL
msgs = []
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
QMessageBox.warning = staticmethod(lambda *a, **k: msgs.append(a[2]))
lab = Lab(); w = MainWindow(lab); w.show(); ss = w.ss
assert len(w.levelbar.buttons) == 1 and not w.section.isVisible()                    # um nível e nada em altura: sem corte
assert any(t == 'Obstáculos 3D' for t, _ in PAL) and {'ceiling', 'duct', 'pipe', 'beam'} <= set(w.palette_bar.buttons)
ss.set_tool('duct'); ss.pointer_down((10, 10), 13); ss.pointer_move((30, 10.1)); ss.pointer_up()
o = lab.M['obst'][0]
assert o['kind'] == 'duct' and (o['x1'], o['y1'], o['x2'], o['y2']) == (10, 10, 30, 10) and ss.sel == {'t': 'obst', 'id': o['id']} and ss.tool == 'select'   # traço alinhado
ss.set_tool('ceiling'); ss.pointer_down((1, 1), 13); ss.pointer_move((1.2, 9)); ss.pointer_up(); assert len(lab.M['obst']) == 1       # área sem largura: descartada
ss.pointer_down((1, 1), 13); ss.pointer_move((8, 8)); ss.pointer_up(); assert len(lab.M['obst']) == 2 and lab.M['obst'][1]['shape'] == 'rect'
w._section_visible(); assert w.section.isVisible()                                   # com obstáculo, o corte aparece
assert ss.hit((20, 10), 13) == {'t': 'obst', 'id': o['id']} and ss.hit((5, 5), 13)['t'] == 'obst' and ss.hit((50, 30), 13) is None
ss.set_tool('select'); ss.pointer_down((20, 10), 13); ss.pointer_move((20, 12)); ss.pointer_up(); assert (o['y1'], o['y2']) == (12, 12)    # arrastar move
ss.pointer_down((10, 12), 13); ss.pointer_move((10, 15)); ss.pointer_up(); assert (o['y1'], o['y2']) == (15, 12)                     # a ponta estica
ss.del_sel(); assert len(lab.M['obst']) == 1
# níveis pela interface
w.add_level(); n1 = lab.M['lv']; assert len(w.levelbar.buttons) == 2 and n1 != 0 and w.section.isVisible()
ap = lab.add_dev('ap', 20, 20); assert ap.lv == n1
w.choose_level(0); assert ss.hit((20, 20), 13) is None and ss.hit((5, 5), 13)['t'] == 'obst'                # aparelho do outro nível não é clicável
w.choose_level(n1); assert ss.hit((20, 20), 13) == {'t': 'dev', 'id': ap.id} and ss.hit((5, 5), 13) is None       # nem o obstáculo de baixo
w.plan.grab(); w.section.grab()                                                       # desenha sem erro, com fantasmas e corte
ss.sel = {'t': 'dev', 'id': ap.id}; w.side.props.rebuild()
from PyQt6.QtWidgets import QComboBox, QLabel
assert any(c.itemText(0).startswith('Térreo') for c in w.side.props.findChildren(QComboBox))             # o painel do aparelho tem o seletor de nível
w.side.props._set_dev(ap, 'lv', 0); assert ap.lv == 0 and lab.M['lv'] == 0                                       # mudar o nível do aparelho leva a tela junto
w.side.props._set_dev(ap, 'z', 2.6); assert ap.z == 2.6 and abs(lab.dev_z(ap) - 2.6) < 1e-9
w.section.level_clicked.emit(n1); assert lab.M['lv'] == n1
# fundo por nível
w.apply_floorplan(dict(under=dict(png='eA==', x=0, y=0, w=10, h=5, opacity=.5, visible=True, name='cima.pdf'), walls=[(1, 1, 9, 1)], material='brick'))
assert list(lab.M['under']) == [str(n1)] and lab.M['walls'][-1]['lv'] == n1
w.choose_level(0); assert not w.under_chk.isVisibleTo(w); w.choose_level(n1); assert w.under_chk.isVisibleTo(w)
# diálogo de níveis
usage = {l['id']: 1 for l in lab.M['levels']}
d = LevelDialog(lab.M['levels'], usage); d._add(); d._add(); assert len(d.levels) == 4 and d.levels[-1]['z'] == 9.0
d.table.cellWidget(0, 1).setValue(5); d.table.cellWidget(1, 1).setValue(5); d._accept(); assert d.result_levels is None and msgs             # cotas repetidas
d.table.cellWidget(0, 1).setValue(0); d.table.cellWidget(1, 1).setValue(3); d._stack(); assert [l['z'] for l in d.levels] == [0, 3, 6, 9]
d._remove(d.levels[3]['id']); assert len(d.levels) == 3 and d.removed; d._accept(); assert [l['z'] for l in d.result_levels] == [0, 3, 6]
lab.set_levels(d.result_levels); w._levels_refresh(); assert len(w.levelbar.buttons) == 3
# carregar planta com níveis / sem níveis refaz a barra
data = json.loads(json.dumps(lab.to_json())); w.load_scenario(None, data); assert len(w.levelbar.buttons) == 3 and lab.M['lv'] == n1
w.load_scenario(next(iter(__import__('labredes').SCEN))); assert len(w.levelbar.buttons) == 1 and not w.section.isVisible()
print('níveis: tudo certo')
