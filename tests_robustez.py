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
