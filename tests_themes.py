"""Testes dos temas de cores: perfis prontos, do usuário, importação/exportação e troca em tempo real."""
import json
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui import themes  # noqa: E402

tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, 'tema.json')

# ---- todos os temas prontos são completos, com cores válidas e texto legível sobre o fundo ----
for name, c in themes.PRESETS.items():
    assert set(c) == set(themes.KEY_NAMES), name
    assert all(themes.norm_hex(v) == v for v in c.values()), name
    assert abs(themes.luminance(c['bg']) - themes.luminance(c['ink'])) > .55, f'{name}: pouco contraste texto/fundo'
assert themes.is_dark(themes.PRESETS['Escuro']) and not themes.is_dark(themes.PRESETS['Claro'])
assert themes.norm_hex('#ABC') == '#aabbcc'
for ruim in ('azul', '#12', '#12345g', None, 7):
    try:
        themes.norm_hex(ruim); raise SystemExit(f'aceitou {ruim!r}')
    except ValueError:
        pass

# ---- loja: criar, editar, renomear, persistir, excluir ----
s = themes.Store(cfg)
assert s.current == themes.SYSTEM
assert s.colors(system_dark=True)['bg'] == themes.PRESETS['Escuro']['bg']
s.select('Nord')
n = s.create(s.colors(), 'Meu tema')
assert n == 'Meu tema' and s.current == n and s.create(s.colors(), 'Meu tema') == 'Meu tema (2)'
s.delete('Meu tema (2)')
s.select(n)
s.set_color(n, 'accent', '#F0A')
assert s.mine[n]['accent'] == '#ff00aa'
try:
    s.set_color('Nord', 'accent', '#ffffff'); raise SystemExit('editou tema pronto')
except KeyError:
    pass
assert s.rename(n, 'Rosa') == 'Rosa' and s.current == 'Rosa'
try:
    s.rename('Rosa', 'Nord'); raise SystemExit('renomeou para nome de tema pronto')
except ValueError:
    pass
s2 = themes.Store(cfg)                       # reabrir o app
assert s2.current == 'Rosa' and s2.mine['Rosa']['accent'] == '#ff00aa'
s2.delete('Rosa')
assert s2.current == themes.SYSTEM and 'Rosa' not in s2.mine
open(cfg, 'w').write('lixo')                 # arquivo de configuração corrompido não derruba o app
assert themes.Store(cfg).current == themes.SYSTEM

# ---- exportar e importar ----
s = themes.Store(os.path.join(tmp, 'outro.json'))
s.select('Noturno')
f = os.path.join(tmp, 'noturno.tema.json')
s.export_to('Noturno', f)
data = json.load(open(f, encoding='utf-8'))
assert data['formato'] == themes.FORMAT and data['nome'] == 'Noturno' and data['cores'] == themes.PRESETS['Noturno']
nome = s.import_from(f)                      # nome igual ao de um tema pronto ganha sufixo
assert nome == 'Noturno (2)' and s.mine[nome] == themes.PRESETS['Noturno'] and s.current == nome
s.select(themes.SYSTEM)
s.export_to(themes.SYSTEM, f, system_dark=True)
assert json.load(open(f))['nome'] == 'Escuro'

def escreve(obj):
    with open(f, 'w', encoding='utf-8') as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj))

for ruim in ('nao é json', '[]', {'formato': 'outro'},
             {'formato': themes.FORMAT, 'versao': 99, 'cores': {'bg': '#fff', 'ink': '#000'}},
             {'formato': themes.FORMAT, 'versao': 1, 'cores': {'bg': 'azul', 'ink': '#000'}},
             {'formato': themes.FORMAT, 'versao': 1, 'cores': {'bg': '#fff'}},
             {'formato': themes.FORMAT, 'versao': 1}):
    escreve(ruim)
    try:
        s.import_from(f); raise SystemExit(f'importou perfil inválido: {ruim!r}')
    except ValueError:
        pass
try:
    s.import_from(os.path.join(tmp, 'nao-existe.json')); raise SystemExit('importou arquivo inexistente')
except ValueError:
    pass
escreve({'formato': themes.FORMAT, 'versao': 1, 'nome': 'Parcial', 'cores': {'bg': '#fff', 'ink': '#000', 'accent': '#0f0', 'lixo': 'x'}})
n = s.import_from(f)                         # perfil parcial: completa o que falta e ignora chaves desconhecidas
assert s.mine[n]['bg'] == '#ffffff' and s.mine[n]['green'] == themes.PRESETS['Claro']['green'] and 'lixo' not in s.mine[n]
assert themes.contrast_text('#ffeb3b') == '#000000' and themes.contrast_text('#102030') == '#ffffff'

# ---- troca em tempo real na interface ----
from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

from labredes import Lab  # noqa: E402
from ui import theme  # noqa: E402

theme.store = themes.Store(os.path.join(tmp, 'ui.json'))
app = QApplication([])
theme.setup(app)
from ui.main_window import MainWindow  # noqa: E402
from ui.theme_dialog import ThemeDialog  # noqa: E402

w = MainWindow(Lab()); w.show()
lbl = QLabel('x'); theme.bind_css(lbl, lambda: f'color:{theme.C.ink}')
d = ThemeDialog(app, w)
d.select('Oceano'); app.processEvents()
assert theme.C.accent == '#0a74da' and not theme.C.dark and 'color:#0b2540' in lbl.styleSheet()
assert 'color:#4a6580' in w.probe.styleSheet()          # estilos com cor fixa no código também acompanham
assert not d.btns['bg'].isEnabled()                      # tema pronto não é editável
d.create_custom()
assert d.btns['bg'].isEnabled() and d.store.is_custom(d.store.current)
d.set_color('bg', '#102030'); d.set_color('ink', '#f0f0f0')
assert theme.C.dark and theme.C.bg == '#102030'
f2 = os.path.join(tmp, 'meu.json')
d.store.export_to(d.store.current, f2)
d.select('Nord'); d.select(d.store.names()[-1]); d.delete_custom()
assert d.import_path(f2) and theme.C.bg == '#102030'     # importar aplica e seleciona
escreve('lixo')
import PyQt6.QtWidgets as qw  # noqa: E402
qw.QMessageBox.warning = staticmethod(lambda *a, **k: None)  # sem janela de aviso no teste
assert d.import_path(f) is False
w.tick()
print('temas: tudo certo')
