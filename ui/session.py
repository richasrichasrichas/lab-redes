"""Estado da interface (ferramenta, seleção, arrasto) e a lógica das ferramentas do mouse."""
import math

from PyQt6.QtCore import QObject, pyqtSignal

from labredes.constants import KINDS, MATS, WM, HM
from labredes.levels import OBST
from labredes.model import is_client, is_noise, is_wired
from labredes.propagation import dist_seg
from labredes.util import clamp

snap = lambda v: round(v * 2) / 2


class Session(QObject):
    sel_changed = pyqtSignal()        # o painel Propriedades precisa ser refeito
    tool_changed = pyqtSignal(str)
    tab_requested = pyqtSignal(str)
    plan_changed = pyqtSignal(bool)   # planta mudou (True = número de linhas da linha do tempo mudou)
    hint_changed = pyqtSignal(str)
    probe_changed = pyqtSignal()
    level_changed = pyqtSignal()      # nível em exibição ou lista de níveis mudou

    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.tool = 'select'
        self.sel = None        # {'t': 'dev'|'wall'|'cable', 'id': n}
        self.pending = None    # {'kind': 'cable'|'pdu'|'route', 'id': n}
        self.drag = None
        self.mouse = None
        self.layer = 'rssi'
        self.show_hidden = True
        self.hint_override = None

    # ---------- ferramenta e dica ----------
    def set_tool(self, t):
        self.tool = t
        self.pending = None
        self.lab.busy_ids = set()
        self.tool_changed.emit(t)
        self.update_hint()

    def update_hint(self):
        lab, t, pend = self.lab, self.tool, self.pending
        name = lambda i: (lab.by_id(i).name if lab.by_id(i) else '?')
        h = ''
        if t in MATS:
            h = f"Parede de {MATS[t]['name'].lower()}: arraste na planta para desenhar. Esc para sair."
        elif t in OBST:
            o = OBST[t]
            h = f"{o['name']}: arraste na planta para desenhar" + (' a área.' if o['shape'] == 'rect' else ' o traçado.') + ' Esc para sair.'
        elif t in KINDS:
            h = f"Clique na planta para colocar: {KINDS[t]['label']}."
        elif t == 'cable':
            h = 'Agora clique no segundo aparelho com porta Ethernet.' if pend else 'Cabo: clique em um aparelho com fio (AP, roteador, switch, PC, servidor, internet).'
        elif t == 'pdu':
            h = f"Origem: {name(pend['id'])}. Agora clique no destino." if pend else 'PDU: clique no aparelho de origem do ping.'
        elif t == 'erase':
            h = 'Clique em um aparelho, parede ou cabo para apagar.'
        elif t == 'route' and pend:
            d = lab.by_id(pend['id'])
            h = f"Rota de {name(pend['id'])}: clique para marcar pontos ({len(d.route) if d else 0}). Enter ou Esc para concluir."
        self.hint_changed.emit(h)

    def say(self, text):
        self.hint_changed.emit(text)

    # ---------- seleção / mudanças ----------
    def set_sel(self, sel):
        self.sel = sel
        self.sel_changed.emit()

    def changed(self, resize_tl=False):
        self.lab.dirty = True
        self.lab.branch()
        self.plan_changed.emit(resize_tl)

    def del_sel(self):
        if not self.sel:
            return
        self.lab.delete(self.sel['t'], self.sel['id'])
        self.sel = None
        self.changed(True)
        self.sel_changed.emit()

    # ---------- rotas ----------
    def start_route(self):
        d = self.lab.by_id(self.sel['id']) if self.sel else None
        if not d:
            return
        d.route = [[d.x, d.y]]
        self.lab.S.mov.pop(d.id, None)
        self.set_tool('route')
        self.pending = {'kind': 'route', 'id': d.id}
        self.lab.busy_ids = {d.id}
        self.update_hint()
        self.sel_changed.emit()

    def end_route(self):
        if not self.pending or self.pending['kind'] != 'route':
            self.set_tool('select')
            return
        d = self.lab.by_id(self.pending['id'])
        if d and len(d.route) < 2:
            d.route = []
        if d:
            self.lab.S.mov.pop(d.id, None)
            if d.route:
                d.x, d.y = d.route[0]
        self.set_tool('select')
        self.changed(False)
        self.sel_changed.emit()

    def clear_route(self):
        d = self.lab.by_id(self.sel['id']) if self.sel else None
        if d:
            d.route = []
            self.lab.S.mov.pop(d.id, None)
            self.changed(False)
            self.sel_changed.emit()

    def start_ping_from_sel(self):
        if self.sel:
            self.set_tool('pdu')
            self.pending = {'kind': 'pdu', 'id': self.sel['id']}
            self.update_hint()

    # ---------- acertos de clique ----------
    def hit(self, p, px):
        lab = self.lab
        r = 1.6 * 13 / px
        best, bd = None, math.inf
        lv = lab.M['lv']
        for d in lab.devs:
            if lab.dev_lv(d) != lv:
                continue                                  # só se mexe no que está no nível em exibição
            dd = math.hypot(d.x - p[0], d.y - p[1])
            if dd < max(r, 1.3) and dd < bd:
                bd, best = dd, {'t': 'dev', 'id': d.id}
        if best:
            return best
        tol = 8 / px
        for w in lab.M['walls']:
            if w.get('lv', 0) == lv and dist_seg(p[0], p[1], w['x1'], w['y1'], w['x2'], w['y2']) < tol:
                return {'t': 'wall', 'id': w['id']}
        for o in lab.M['obst']:
            if o.get('lv', 0) == lv and self.obst_hit(o, p, tol):
                return {'t': 'obst', 'id': o['id']}
        for k in lab.M['cables']:
            a, b = lab.by_id(k['a']), lab.by_id(k['b'])
            if a and b and dist_seg(p[0], p[1], a.x, a.y, b.x, b.y) < tol:
                return {'t': 'cable', 'id': k['id']}
        return None

    @staticmethod
    def obst_hit(o, p, tol):
        if o['shape'] == 'rect':
            return min(o['x1'], o['x2']) - tol <= p[0] <= max(o['x1'], o['x2']) + tol and min(o['y1'], o['y2']) - tol <= p[1] <= max(o['y1'], o['y2']) + tol
        return dist_seg(p[0], p[1], o['x1'], o['y1'], o['x2'], o['y2']) < max(tol, (o.get('w') or .1) / 2)

    # ---------- ponteiro ----------
    def pointer_down(self, p, px):
        lab, tool = self.lab, self.tool
        h = self.hit(p, px)
        if tool in MATS:
            x, y = snap(p[0]), snap(p[1])
            self.drag = dict(kind='newwall', mat=tool, x1=x, y1=y, x2=x, y2=y)
            return
        if tool in OBST:
            x, y = snap(p[0]), snap(p[1])
            self.drag = dict(kind='newobst', obst=tool, x1=x, y1=y, x2=x, y2=y)
            return
        if tool in KINDS:
            d = lab.add_dev(tool, snap(p[0]), snap(p[1]))
            self.sel = {'t': 'dev', 'id': d.id}
            self.changed(True)
            self.set_tool('select')
            self.tab_requested.emit('props')
            self.sel_changed.emit()
            return
        if tool == 'erase':
            if h:
                self.sel = h
                self.del_sel()
            return
        if tool == 'cable':
            if not h or h['t'] != 'dev' or not is_wired(lab.by_id(h['id'])):
                self.say('Esse ponto não tem porta Ethernet. Escolha um AP, roteador, switch, PC, servidor ou a internet.')
                return
            if not self.pending:
                self.pending = {'kind': 'cable', 'id': h['id']}
                self.update_hint()
                return
            lab.add_cable(self.pending['id'], h['id'])
            self.pending = None
            self.changed(True)
            self.update_hint()
            return
        if tool == 'route' and self.pending:
            d = lab.by_id(self.pending['id'])
            if d:
                d.route.append([snap(p[0]), snap(p[1])])
                self.update_hint()
                self.sel_changed.emit()
            return
        if tool == 'pdu':
            if not h or h['t'] != 'dev' or is_noise(lab.by_id(h['id'])):
                return
            if not self.pending:
                self.pending = {'kind': 'pdu', 'id': h['id']}
                self.update_hint()
                return
            if h['id'] != self.pending['id']:
                lab.send_pdu(self.pending['id'], h['id'])
                self.tab_requested.emit('pdu')
            self.pending = None
            self.update_hint()
            return
        # ferramenta Selecionar
        if self.sel and self.sel['t'] == 'obst':
            o = next((x for x in lab.M['obst'] if x['id'] == self.sel['id']), None)
            tol = 10 / px
            for end in (1, 2):
                if o and math.hypot(p[0] - o[f'x{end}'], p[1] - o[f'y{end}']) < tol:
                    self.drag = dict(kind='obstend', o=o, end=end)
                    return
        if self.sel and self.sel['t'] == 'wall':
            w = next((x for x in lab.M['walls'] if x['id'] == self.sel['id']), None)
            tol = 10 / px
            if w and math.hypot(p[0] - w['x1'], p[1] - w['y1']) < tol:
                self.drag = dict(kind='wallend', w=w, end=1)
                return
            if w and math.hypot(p[0] - w['x2'], p[1] - w['y2']) < tol:
                self.drag = dict(kind='wallend', w=w, end=2)
                return
        self.sel = h
        if h and h['t'] == 'dev':
            d = lab.by_id(h['id'])
            self.drag = dict(kind='dev', d=d, ox=d.x - p[0], oy=d.y - p[1], moved=False)
            lab.busy_ids = {d.id}
        elif h and h['t'] == 'wall':
            w = next(x for x in lab.M['walls'] if x['id'] == h['id'])
            self.drag = dict(kind='wall', w=w, p0=p, c=dict(w))
        elif h and h['t'] == 'obst':
            o = next(x for x in lab.M['obst'] if x['id'] == h['id'])
            self.drag = dict(kind='obst', o=o, p0=p, c=dict(o))
        self.tab_requested.emit('props')
        self.sel_changed.emit()

    def pointer_move(self, p):
        self.mouse = p
        self.probe_changed.emit()
        drag, lab = self.drag, self.lab
        if not drag:
            return
        k = drag['kind']
        if k == 'newwall':
            x, y = snap(p[0]), snap(p[1])
            dx, dy = x - drag['x1'], y - drag['y1']
            if abs(dx) < abs(dy) * 0.15:
                x = drag['x1']
            elif abs(dy) < abs(dx) * 0.15:
                y = drag['y1']
            drag['x2'], drag['y2'] = x, y
        elif k == 'newobst':
            x, y = snap(p[0]), snap(p[1])
            if OBST[drag['obst']]['shape'] == 'line':
                dx, dy = x - drag['x1'], y - drag['y1']
                if abs(dx) < abs(dy) * 0.15:
                    x = drag['x1']
                elif abs(dy) < abs(dx) * 0.15:
                    y = drag['y1']
            drag['x2'], drag['y2'] = x, y
        elif k == 'obst':
            dx, dy = snap(p[0] - drag['p0'][0]), snap(p[1] - drag['p0'][1])
            c, o = drag['c'], drag['o']
            o.update(x1=c['x1'] + dx, y1=c['y1'] + dy, x2=c['x2'] + dx, y2=c['y2'] + dy)
            lab.dirty = True
        elif k == 'obstend':
            drag['o'][f"x{drag['end']}"], drag['o'][f"y{drag['end']}"] = snap(p[0]), snap(p[1])
            lab.dirty = True
        elif k == 'dev':
            d = drag['d']
            d.x = clamp(snap(p[0] + drag['ox']), 0.5, WM - .5)
            d.y = clamp(snap(p[1] + drag['oy']), 0.5, HM - .5)
            drag['moved'] = True
            lab.dirty = True
        elif k == 'wall':
            dx, dy = snap(p[0] - drag['p0'][0]), snap(p[1] - drag['p0'][1])
            c, w = drag['c'], drag['w']
            w.update(x1=c['x1'] + dx, y1=c['y1'] + dy, x2=c['x2'] + dx, y2=c['y2'] + dy)
            lab.dirty = True
        elif k == 'wallend':
            drag['w'][f"x{drag['end']}"], drag['w'][f"y{drag['end']}"] = snap(p[0]), snap(p[1])
            lab.dirty = True

    def pointer_up(self):
        drag, lab = self.drag, self.lab
        self.drag = None
        if self.pending and self.pending['kind'] == 'route':
            lab.busy_ids = {self.pending['id']}
        else:
            lab.busy_ids = set()
        if not drag:
            return
        if drag['kind'] == 'newwall':
            if math.hypot(drag['x2'] - drag['x1'], drag['y2'] - drag['y1']) >= 0.5:
                lab.add_wall(drag['x1'], drag['y1'], drag['x2'], drag['y2'], drag['mat'])
                self.changed(True)
            return
        if drag['kind'] == 'newobst':
            big = math.hypot(drag['x2'] - drag['x1'], drag['y2'] - drag['y1']) >= 0.5
            if big and (OBST[drag['obst']]['shape'] == 'line' or (abs(drag['x2'] - drag['x1']) >= .5 and abs(drag['y2'] - drag['y1']) >= .5)):
                o = lab.add_obst(drag['obst'], drag['x1'], drag['y1'], drag['x2'], drag['y2'])
                self.sel = {'t': 'obst', 'id': o['id']}
                self.set_tool('select')
                self.changed(True)
                self.tab_requested.emit('props')
                self.sel_changed.emit()
            return
        if drag['kind'] == 'dev' and drag['moved'] and drag['d'].route and len(drag['d'].route) >= 2:
            d = drag['d']
            cur = lab.route_pos(d, lab.S.mov.get(d.id) or dict(seg=0, f=0, dir=1))
            dx, dy = d.x - cur[0], d.y - cur[1]
            d.route = [[x + dx, y + dy] for x, y in d.route]
        self.changed(False)
        self.sel_changed.emit()

    def pointer_leave(self):
        self.mouse = None
        self.probe_changed.emit()

    def escape(self):
        if self.tool == 'route':
            self.end_route()
            return
        self.set_tool('select')
        self.drag = None
