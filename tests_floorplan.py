"""Importação de plantas: DXF, DWG (com conversor), PDF, imagem, escala, paredes e a otimização do mapa de calor."""
import json
import math
import os
import random
import stat
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
tmp = tempfile.mkdtemp()
os.environ['XDG_CONFIG_HOME'] = os.path.join(tmp, 'cfg')

from labredes import Lab
from labredes.constants import CELL, GX, GY, INF, MATS
from labredes.propagation import seg_x
from floorplan import dwg, geometry, walls as W
from floorplan.dxf import DxfError, DxfPlan, is_wall_layer, load_dxf
import make_examples as ex

# ---------------------------------------------------------------- mapa de calor: a versão por faixas angulares é idêntica à ingênua
def naive_grid(lab, d):
    sp = lab.spec(d)
    walls = [(w['x1'], w['y1'], w['x2'], w['y2'], MATS[w['mat']]['l5' if sp['band'] == '5' else 'l24']) for w in lab.M['walls']]
    base, k10, g = 20 * math.log10(sp['fc']) - 27.55, 10 * lab.M['env']['n'], []
    for j in range(GY):
        for i in range(GX):
            x, y = (i + .5) * CELL, (j + .5) * CELL
            loss = sum(l for (x1, y1, x2, y2, l) in walls if seg_x(d.x, d.y, x, y, x1, y1, x2, y2))
            dd = math.hypot(d.x - x, d.y - y)
            g.append(d.txp - (base + k10 * math.log10(dd if dd > 1 else 1)) - loss)
    return g

for seed in range(14):
    rng = random.Random(seed)
    lab = Lab(); lab.load(lambda L: None)
    for _ in range(rng.choice([0, 1, 6, 60, 220])):
        x, y, k = rng.uniform(0, 60), rng.uniform(0, 36), rng.random()
        mat = rng.choice(list(MATS))
        if k < .4: lab.add_wall(x, y, x + rng.uniform(-8, 8), y, mat)
        elif k < .8: lab.add_wall(x, y, x, y + rng.uniform(-8, 8), mat)
        else: lab.add_wall(x, y, rng.uniform(0, 60), rng.uniform(0, 36), mat)
    if lab.M['walls'] and seed % 2:                                  # AP exatamente na ponta de uma parede
        w = lab.M['walls'][0]; ap = lab.add_dev('ap', w['x1'], w['y1'], band=rng.choice(['2.4', '5']), ch=rng.choice([1, 36]))
    else:
        ap = lab.add_dev('ap', rng.uniform(1, 59), rng.uniform(1, 35))
    lab.rebuild(); lab.GRIDS.clear()
    new, old = lab.grid_for(ap), naive_grid(lab, ap)
    assert all(abs(a - b) < 1e-9 for a, b in zip(new, old)), f'semente {seed}: o mapa de calor mudou'
lab = Lab(); lab.load(lambda L: None)
rng = random.Random(1)
for _ in range(300):
    x, y = rng.uniform(2, 56), rng.uniform(2, 32)
    lab.add_wall(x, y, x + rng.uniform(1, 6), y, 'drywall') if rng.random() < .5 else lab.add_wall(x, y, x, y + rng.uniform(1, 6), 'drywall')
ap = lab.add_dev('ap', 30, 18); lab.rebuild(); lab.GRIDS.clear()
t = time.time(); lab.grid_for(ap); assert time.time() - t < .25, 'o mapa de calor com 300 paredes ficou lento'

# ---------------------------------------------------------------- enchimento das paredes
from labredes.constants import FILLS, wall_db
lab = Lab(); lab.load(lambda L: None)
ap = lab.add_dev('ap', 10, 10); lab.rebuild()
w = lab.add_wall(15, 0, 15, 30, 'drywall'); assert 'fill' not in w and wall_db(w, 'l24') == MATS['drywall']['l24']
base = lab.wall_loss(10, 10, 20, 10, '2.4'); g0 = lab.grid_for(ap)[10 * GX + 50]
for k, f in FILLS.items():
    if k == 'none': continue
    w['fill'] = k; lab.GRIDS.clear()
    assert abs(lab.wall_loss(10, 10, 20, 10, '2.4') - (base + f['l24'])) < 1e-9, k
    assert abs(lab.wall_loss(10, 10, 20, 10, '5') - (MATS['drywall']['l5'] + f['l5'])) < 1e-9, k
    assert abs((g0 - lab.grid_for(ap)[10 * GX + 50]) - f['l24']) < 1e-9, k       # o mapa de calor também enxerga o enchimento
assert FILLS['foil']['l24'] > 5 > FILLS['rockwool']['l24']                          # só a folha de alumínio pesa de verdade
w['fill'] = 'rockwool'; lab2 = Lab(); lab2.load(None, json.loads(json.dumps(lab.to_json())))
assert lab2.M['walls'][0]['fill'] == 'rockwool'                                     # persiste no JSON
assert 'fill' not in lab.add_wall(1, 1, 2, 2, 'wood', 'none') and lab.add_wall(1, 1, 2, 2, 'wood', 'foam')['fill'] == 'foam'

# ---------------------------------------------------------------- geometria
assert geometry.fit(100, 100) == (36.0, 36.0) and geometry.fit(120, 36) == (60.0, 18.0)
assert geometry.width_from_known_distance(10, 4, 8) == 20
for a, b in ((0, 5), (5, 0), (-1, 2)):
    try:
        geometry.width_from_known_distance(10, a, b); raise SystemExit('aceitou medida inválida')
    except ValueError:
        pass
assert geometry.overflow(-2, 0, 70, 36) == dict(left=2, top=0, right=8, bottom=0)

# ---------------------------------------------------------------- DXF
dxf_path, pdf_path = os.path.join(tmp, 'e.dxf'), os.path.join(tmp, 'e.pdf')
ex.office_dxf(dxf_path); ex.office_pdf(pdf_path)
import ezdxf
doc = ezdxf.readfile(dxf_path)                                                          # variante com um traço esquecido muito longe
doc.modelspace().add_line((900000, 900000), (900001, 900001), dxfattribs={'layer': 'A-FURN'})
stray_path = os.path.join(tmp, 'e-stray.dxf'); doc.saveas(stray_path)
clean = load_dxf(dxf_path)
assert abs((clean.core[2] - clean.core[0]) - 40000) < 5                                  # sem traço solto, o recorte não muda nada
plan = load_dxf(stray_path)
assert set(plan.layers) == {'A-WALL', 'A-DOOR', 'A-FURN'}, plan.layers.keys()          # o bloco MESA herdou a camada do INSERT
assert plan.units_m == .001 and plan.units_name == 'mm'
assert abs((plan.core[2] - plan.core[0]) - 40800) < 50 and plan.extent[2] > 800000       # o traço perdido em 900 000 não conta no recorte
assert is_wall_layer('A-WALL') and is_wall_layer('PAREDES') and is_wall_layer('Muro') and not is_wall_layer('A-DOOR')
ws, st = W.extract_walls(plan, ['A-WALL'], plan.core, .001, 0, 0)
assert st['raw'] == 18 and st['kept'] == 9, st                                            # 18 traços (duas faces) viram 9 paredes
assert all(s[0] == s[2] or s[1] == s[3] for s in ws), 'paredes ortogonais precisam ficar alinhadas ao eixo'
assert abs(sum(math.hypot(s[2] - s[0], s[3] - s[1]) for s in ws) - (2 * (40 + 24) + 2 * (9 + 12) + 40)) < 6      # 128 m de perímetro + 42 m de divisórias + 40 m de corredor
_, st2 = W.extract_walls(plan, ['A-WALL'], plan.core, .001, 0, 0, merge_double=False)
assert st2['kept'] == 18
assert W.extract_walls(plan, ['A-DOOR'], plan.core, .001, 0, 0)[1]['raw'] == 0           # arcos (portas) nunca viram parede
assert W.extract_walls(plan, ['A-WALL'], plan.core, .001, 0, 0, max_walls=5)[1]['truncated']
assert W.extract_walls(plan, ['A-WALL'], plan.core, .001, 100, 100)[1]['kept'] == 0     # tudo fora da planta
assert W.extract_walls(plan, ['A-WALL'], plan.core, .001, 40, 20)[1]['kept'] > 0       # parte dentro: recorta
for w in W.extract_walls(plan, ['A-WALL'], plan.core, .001, 40, 20)[0]:
    assert 0 <= min(w[0], w[2]) and max(w[0], w[2]) <= 60 and 0 <= min(w[1], w[3]) and max(w[1], w[3]) <= 36
open(os.path.join(tmp, 'ruim.dxf'), 'w').write('isto não é um DXF')
try:
    load_dxf(os.path.join(tmp, 'ruim.dxf')); raise SystemExit('leu DXF inválido')
except DxfError:
    pass
try:
    load_dxf(os.path.join(tmp, 'não-existe.dxf')); raise SystemExit('leu arquivo inexistente')
except DxfError:
    pass

# ---------------------------------------------------------------- DWG: conversor externo (aqui, falsos, pois não há DWG real)
dwg_file = os.path.join(tmp, 'p.dwg')
open(dwg_file, 'wb').write(b'AC1027' + b'\0' * 100)
assert dwg.sniff(dwg_file) == ('AC1027', 'AutoCAD 2013') and dwg.sniff(dxf_path) is None
open(os.path.join(tmp, 'falso.dwg'), 'wb').write(b'nada a ver')
old_path, old_env = os.environ['PATH'], os.environ.pop('LAB_DWG_CONVERTER', None)
os.environ['PATH'] = tmp                                                             # sem conversor nenhum
assert dwg.find_converter() is None
try:
    dwg.load_dwg(dwg_file); raise SystemExit('abriu DWG sem conversor')
except dwg.DwgError as e:
    assert 'dwg2dxf' in str(e) and 'ODA' in str(e) and 'DXF ou PDF' in str(e) and 'AutoCAD 2013' in str(e), e
try:
    dwg.load_dwg(os.path.join(tmp, 'falso.dwg')); raise SystemExit('aceitou arquivo que não é DWG')
except dwg.DwgError as e:
    assert 'cabeçalho' in str(e)

def fake(name, body):
    p = os.path.join(tmp, name)
    open(p, 'w').write(f'#!{sys.executable}\nimport sys, shutil, os\n{body}\n')
    os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
    if sys.platform != 'win32':
        return p
    open(p + '.cmd', 'w').write(f'@"{sys.executable}" "%~dp0{name}" %*\n')        # o Windows ignora o "#!": precisa de um .cmd
    return p + '.cmd'
os.environ['LAB_DWG_CONVERTER'] = fake('fake_dwg2dxf', f"a = sys.argv\nassert a[1] == '-y' and a[2] == '-o' and a[4].endswith('.dwg'), a\nshutil.copy({dxf_path!r}, a[3])")
assert dwg.find_converter()[0] == 'libredwg'
assert dwg.load_dwg(dwg_file).total() == clean.total()                                # conversor no estilo LibreDWG
os.environ['LAB_DWG_CONVERTER'] = fake('fake_oda', f"a = sys.argv\nassert a[3:7] == ['ACAD2018', 'DXF', '0', '1'] and os.path.isfile(os.path.join(a[1], 'desenho.dwg')), a\nshutil.copy({dxf_path!r}, os.path.join(a[2], 'desenho.dxf'))")
assert dwg.find_converter()[0] == 'oda'
assert dwg.load_dwg(dwg_file).total() == clean.total()                                # conversor no estilo ODA
os.environ['LAB_DWG_CONVERTER'] = fake('fake_quebrado_dwg2dxf', "sys.stderr.buffer.write(b'erro interno do conversor \\x81\\xff\\n'); sys.exit(1)")
try:
    dwg.load_dwg(dwg_file); raise SystemExit('aceitou conversão que não gerou DXF')
except dwg.DwgError as e:
    assert 'não gerou o DXF' in str(e) and 'erro interno' in str(e), e
os.environ['PATH'] = old_path
os.environ.pop('LAB_DWG_CONVERTER')
if old_env:
    os.environ['LAB_DWG_CONVERTER'] = old_env

# ---------------------------------------------------------------- PDF e imagem
from PyQt6.QtWidgets import QApplication, QInputDialog, QMessageBox
app = QApplication([])
from ui import floorplan_render as fr
pages = fr.pdf_pages(pdf_path)
assert len(pages) == 1 and abs(pages[0][0] - 1190.55) < 1 and pages[0][0] > pages[0][1]       # A3 paisagem
img = fr.render_pdf(pdf_path)
assert max(img.width(), img.height()) == 2400
la = fr.line_art(img)
mid = img.height() // 2
assert la.pixelColor(img.width() - 3, 3).alpha() == 0                                        # papel branco: transparente
assert max(la.pixelColor(x, mid).alpha() for x in range(img.width())) == 255                 # traço: opaco
back = fr.from_b64(fr.to_b64(la))
assert back.size() == la.size()
assert fr.rotated(la, 90).size().width() == la.height()
open(os.path.join(tmp, 'lixo.pdf'), 'wb').write(b'isso nao e um pdf')
for bad in ('lixo.pdf', 'sumiu.pdf'):
    try:
        fr.pdf_pages(os.path.join(tmp, bad)); raise SystemExit('leu PDF inválido')
    except fr.RenderError:
        pass
png = os.path.join(tmp, 'p.png'); la.save(png)
assert fr.load_image(png).width() == la.width()
try:
    fr.load_image(os.path.join(tmp, 'lixo.pdf')); raise SystemExit('leu imagem inválida')
except fr.RenderError:
    pass

# ---------------------------------------------------------------- a planta de fundo vai e volta no JSON
lab = Lab(); lab.load(lambda L: None)
under = dict(png=fr.to_b64(la), x=1.5, y=2.0, w=42.0, h=25.0, opacity=.4, visible=True, name='p.pdf')
lab.M['under']['0'] = under
lab2 = Lab(); lab2.load(None, json.loads(json.dumps(lab.to_json())))
assert lab2.M['under'] == {'0': under}
old = lab.to_json(); old.pop('under'); lab3 = Lab(); lab3.load(None, old)                    # planta antiga, sem fundo
assert lab3.M['under'] == {}
lab.load(lambda L: None); assert lab.M['under'] == {}                                   # trocar de planta limpa o fundo

# ---------------------------------------------------------------- interface: diálogo e janela principal
from ui import theme, themes
theme.store = themes.Store(os.path.join(tmp, 'tema.json'))
theme.setup(app)
from ui.floorplan_dialog import FloorplanDialog
from ui.main_window import MainWindow
QMessageBox.warning = staticmethod(lambda *a, **k: None)
lab = Lab(); w = MainWindow(lab); w.show()
d = FloorplanDialog(w, existing_walls=1)
assert not d.load_path(os.path.join(tmp, 'p.dwg')) or True                                     # sem conversor no PATH real: só não pode quebrar
assert d.load_path(stray_path) and abs(d.width.value() - 40.8) < .1 and d.make_walls.isChecked()
d._compute_walls(); assert len(d.preview.walls) == 9
d.crop.setChecked(False); assert d.width.value() > 800                                         # sem o recorte o traço perdido encolhe tudo
d.crop.setChecked(True); assert abs(d.width.value() - 40.8) < .1                              # a escala (mm) se mantém ao religar
d._import(); res = d.result_data
assert len(res['walls']) == 9 and res['under']['name'] == 'e-stray.dxf' and not res['replace_walls']
n = len(lab.M['walls']); before = w.plan.grab().toImage()
w.apply_floorplan(res); app.processEvents()
assert len(lab.M['walls']) == n + 9 and lab.M['under']['0'] and w.under_chk.isVisibleTo(w)
assert w.plan.grab().toImage() != before                                                        # o fundo realmente foi desenhado
w.under_chk.setChecked(False); assert lab.M['under']['0']['visible'] is False
w.under_chk.setChecked(True); w.under_op.setValue(100); assert lab.M['under']['0']['opacity'] == 1.0
w.remove_underlay(); assert lab.M['under'] == {} and not w.under_chk.isVisibleTo(w)

d = FloorplanDialog(w, existing_walls=0)
assert d.load_path(pdf_path) and d.kind == 'pdf' and d.plan is None and not d.layers.isVisibleTo(d)
assert abs(d.px_.value() - (60 - d.width.value()) / 2) < .01                                  # PDF entra ajustado e centralizado
d.width.setValue(20); d._set_mode('x')                                                          # calibrar: 2 pontos a 10 m, na verdade 5 m
QInputDialog.getDouble = staticmethod(lambda *a, **k: (5.0, True))
d._calib_click(10, 10); d._calib_click(20, 10)
assert abs(d.width.value() - 10.0) < .01 and not d.preview.calibrating
d.width.setValue(70); assert 'passa da área' in d.warn.text()                                  # avisa quando passa da planta
d._import(); r = d.result_data
assert r['walls'] == [] and r['under']['w'] == 70 and not r['replace_walls']
d2 = FloorplanDialog(w, existing_walls=3); d2.load_path(png); d2.rot.setCurrentIndex(1)
assert d2.kind == 'img' and abs(d2._aspect() - la.width() / la.height()) < .01                  # girar 90° troca a proporção
print('plantas: tudo certo')
