"""Plantas incompletas ou corrompidas: avisam, não derrubam o app e não apagam o que estava aberto."""
import copy
import json
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['XDG_CONFIG_HOME'] = os.path.join(tempfile.mkdtemp(), 'cfg')

from labredes import SCEN, Lab

ok = Lab(); ok.load(SCEN['rede'][2]); base = ok.to_json()

# sem paredes e cabos: vale o padrão
d = copy.deepcopy(base); d.pop('walls'); d.pop('cables')
L = Lab(); L.load(data=d); assert L.M['walls'] == [] and L.M['cables'] == []

# carga desconhecida vira "nenhum" e a simulação roda
d = copy.deepcopy(base); next(o for o in d['devs'] if o['kind'] not in ('ap', 'switch') and 'load' in o)['load'] = 'xyz'
L = Lab(); L.load(data=d)
for _ in range(5000): L.step()

# parede sem material usa o tipo padrão
d = copy.deepcopy(base)
if d['walls']: del d['walls'][0]['mat']; L = Lab(); L.load(data=d); assert L.M['walls'][0]['mat']

# dispositivo sem campo obrigatório ou parede incompleta: ValueError, e a planta aberta continua intacta
for ruim in ({'devs': [{'id': 1, 'kind': 'ap', 'x': 1}], 'walls': []},
             {'devs': [{'id': 1, 'kind': 'ap', 'x': 1, 'y': 1, 'name': 'A'}], 'walls': [{'id': 2}]},
             {'devs': [5]}):
    L = Lab(); L.load(SCEN['rede'][2]); antes = json.dumps(L.to_json(), sort_keys=True)
    try:
        L.load(data=ruim); raise SystemExit('aceitou planta inválida')
    except ValueError:
        pass
    assert json.dumps(L.to_json(), sort_keys=True) == antes, 'planta aberta foi alterada'
    for _ in range(100): L.step()

# interface: arranque com planta corrompida cai no cenário padrão; Abrir avisa
from PyQt6.QtWidgets import QApplication, QMessageBox

app = QApplication([])
from ui import storage, theme

theme.setup(app)
from ui.main_window import MainWindow

os.makedirs(os.path.dirname(storage.PATH), exist_ok=True)
json.dump({'devs': [{'id': 1, 'kind': 'ap', 'x': 1}], 'walls': []}, open(storage.PATH, 'w'))
w = MainWindow(Lab()); w.show(); w.start()
assert w.lab.M['devs'], 'arranque ficou sem cenário'
avisos = []
QMessageBox.warning = staticmethod(lambda *a, **k: avisos.append(a[2]))
assert w._load_data({'devs': [{'id': 1}]}) is False and avisos
print('robustez: tudo certo')

# valores absurdos vêm para dentro dos limites; planta válida não muda
d = copy.deepcopy(base)
ap = next(o for o in d['devs'] if o['kind'] == 'ap'); cl = next(o for o in d['devs'] if o.get('load'))
ap.update(txp=-999, x=1e9, band='7', ch=999); cl.update(txp=99, y=-50)
L = Lab(); L.load(data=d)
a2 = next(x for x in L.devs if x.id == ap['id']); c2 = next(x for x in L.devs if x.id == cl['id'])
assert a2.txp == 0 and a2.x == 59.5 and a2.band == '2.4' and a2.ch == 6, a2.to_json()
assert c2.txp == 20 and c2.y == 0.5, c2.to_json()
for _ in range(2000): L.step()
L2 = Lab(); L2.load(data=copy.deepcopy(base))
assert L2.to_json()['devs'] == base['devs'], 'planta válida foi alterada'
for k in SCEN:                                  # nenhum cenário embutido é alterado pela sanitização
    L = Lab(); L.load(SCEN[k][2]); j = L.to_json(); L3 = Lab(); L3.load(data=copy.deepcopy(j))
    assert L3.to_json()['devs'] == j['devs'], k
print('robustez (limites): tudo certo')
