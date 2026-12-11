"""Objetos do modelo (aparelho, estado MAC, quadro, transmissão, PDU) e gestão da planta."""
import copy
import math
import random
import time

from . import library
from .constants import *
from .levels import blank_level, clean_levels
from .model import *
from .util import *


class Dev:
    """Aparelho da planta. Atributos ausentes valem None (como `undefined` no JS)."""

    def __init__(self, id, kind, x, y, name, **props):
        self.id, self.kind, self.x, self.y, self.name = id, kind, x, y, name
        self.__dict__.update(props)

    def __getattr__(self, k):
        if k.startswith('__'):
            raise AttributeError(k)
        return

    def to_json(self):
        return dict(self.__dict__)


def _sanear(o):
    """Põe nos limites da interface o que veio de um arquivo editado à mão (posição fora da planta, potência ou canal absurdos)."""
    o['x'], o['y'] = clamp(float(o['x']), 0.5, WM - .5), clamp(float(o['y']), 0.5, HM - .5)
    if 'txp' in o:
        role = KINDS.get(o['kind'], {}).get('role')
        o['txp'] = int(clamp(float(o['txp']), 0, 20 if role == 'client' else 23))
    if 'band' in o:
        if o['band'] not in ('2.4', '5'):
            o['band'] = '2.4'
        if 'ch' in o:
            canais = CH5 if o['band'] == '5' else CH24
            if o['ch'] not in canais:
                o['ch'] = 36 if o['band'] == '5' else 6


class Sim:
    pass


class St:
    def __init__(self, id):
        self.id = id
        self.q, self.state, self.bo, self.cw, self.retry = [], 'idle', -1, CWMIN, 0
        self.idle = self.slot = self.nav = 0
        self.lock = self.txing = self.resp = None
        self.busyAt = INF
        self.nextUp = self.nextDown = 0
        self.curRate = 6
        self.deadline = 0
        self.stat = zero_stat()


def zero_stat():
    return dict(att=0, ok=0, retry=0, coll=0, drop=0, bytes=0, qdrop=0, rx=0)


class Frame:
    def __init__(self, uid, dst, payload, born, pdu=None):
        self.uid, self.dst, self.payload, self.bytes, self.born, self.pdu = uid, dst, payload, payload + 36, born, pdu
        self.delivered = False
        self.to = None


class Tx:
    pass


class Pdu:
    pass


def is_role(d, r):
    return d is not None and KINDS[d.kind].get('role') == r


is_client = lambda d: is_role(d, 'client')
is_ap = lambda d: is_role(d, 'ap')
is_noise = lambda d: is_role(d, 'noise')
is_bt = lambda d: is_role(d, 'bt')
can_move = lambda d: is_client(d) or is_bt(d)
is_wired = lambda d: d is not None and bool(KINDS[d.kind].get('wired'))
ssid_of = lambda d: ((d.ssid if d.ssid is not None else 'Rede').strip() or 'Rede')
sec_of = lambda a: a.sec if a.sec is not None else 'wpa2'
is_rogue = lambda a: is_ap(a) and bool(a.rogue)
ap_on = lambda a: is_ap(a) and a.on is not False
has_pmf = lambda a: sec_of(a) == 'wpa3' or bool(a.pmf)


def blank_plan():
    """Planta vazia: um nível (térreo), sem nada dentro."""
    return dict(devs=[], walls=[], cables=[], obst=[], env={'n': 3}, seq=1, under={}, levels=[blank_level()], lv=0)


def defaults(kind):
    k = KINDS[kind]
    r = k.get('role')
    if r == 'client':
        return dict(txp=k['txp'], load='mid', dir='up', rts=False, ssid='Rede', certcheck=True, route=[], mspeed=1.4, mmode='pingpong')
    if r == 'ap':
        return dict(txp=k['txp'], band='2.4', ch=6, ssid='Rede', sec='wpa2', pmf=False, on=True, rogue=False, knowsKey=True, deauth=False)
    if r == 'noise':
        return dict(txp=k['txp'], on=True)
    if r == 'bt':
        return dict(txp=k['txp'], on=True, afh=True, btload='audio', route=[], mspeed=1.4, mmode='pingpong')
    return {}


class PlantMixin:
    """Aparelhos, paredes, cabos, (de)serialização."""

    @property
    def devs(self):
        return self.M['devs']

    def by_id(self, i):
        return self._dm.get(i)

    def _reindex(self):
        self._dm = {d.id: d for d in self.M['devs']}

    def auto_name(self, kind):
        base, n = KINDS[kind]['label'], 1
        while any(d.name == f'{base} {n}' for d in self.devs):
            n += 1
        return f'{base} {n}'

    def add_dev(self, kind, x, y, **o):
        props = defaults(kind)
        props['lv'] = self.M['lv']                      # nasce no nível em exibição
        props.update(o)
        name = props.pop('name', None) or self.auto_name(kind)
        d = Dev(self.M['seq'], kind, x, y, name, **props)
        self.M['seq'] += 1
        self.devs.append(d)
        self._dm[d.id] = d
        return d

    def add_wall(self, x1, y1, x2, y2, mat, fill=None, lv=None):
        w = dict(id=self.M['seq'], x1=x1, y1=y1, x2=x2, y2=y2, mat=mat, lv=self.M['lv'] if lv is None else lv)
        if fill and fill != 'none':
            w['fill'] = fill
        self.M['seq'] += 1
        self.M['walls'].append(w)
        return w

    def add_cable(self, a, b):
        if a == b or any((c['a'] == a and c['b'] == b) or (c['a'] == b and c['b'] == a) for c in self.M['cables']):
            return None
        c = dict(id=self.M['seq'], a=a, b=b)
        self.M['seq'] += 1
        self.M['cables'].append(c)
        return c

    def delete(self, kind, id):
        M = self.M
        if kind == 'dev':
            M['devs'] = [d for d in M['devs'] if d.id != id]
            M['cables'] = [c for c in M['cables'] if c['a'] != id and c['b'] != id]
            self._reindex()
            S = self.S
            if S:
                s = S.st.get(id)
                if s and s.txing:
                    self.end_tx(s.txing)
                S.st.pop(id, None)
                for t in S.air:
                    t.rx.pop(id, None)
        elif kind == 'wall':
            M['walls'] = [w for w in M['walls'] if w['id'] != id]
        elif kind == 'obst':
            M['obst'] = [o for o in M['obst'] if o['id'] != id]
            self._ob = None
        elif kind == 'cable':
            M['cables'] = [c for c in M['cables'] if c['id'] != id]
        self.dirty = True

    def to_json(self):
        M = self.M
        return dict(devs=[d.to_json() for d in M['devs']], walls=M['walls'], cables=M['cables'], env=M['env'], seq=M['seq'], under=M.get('under') or None, obst=M['obst'], levels=M['levels'], lv=M['lv'],
                    lib=None if library.is_default(library.current()) else library.current())

    def set_library(self, lib):
        """Troca a biblioteca de materiais; paredes de tipos que sumiram passam para o primeiro tipo."""
        library.apply(lib)
        for w in self.M['walls']:
            if w['mat'] not in library.MATS:
                w['mat'] = library.default_type()
        self.dirty = True

    def from_json(self, data):
        try:
            library.apply(data.get('lib'))             # a planta leva a sua biblioteca; sem ela, os padrões
        except ValueError:
            library.apply(None)
        devs = []
        try:
            for o in data['devs']:
                o = dict(o)
                o['load'] = o['load'] if o.get('load') in LOADS else 'off' if 'load' in o else None
                if o['load'] is None:
                    del o['load']
                _sanear(o)
                devs.append(Dev(o.pop('id'), o.pop('kind'), o.pop('x'), o.pop('y'), o.pop('name'), **o))
            if not all(isinstance(w, dict) and all(k in w for k in ('id', 'x1', 'y1', 'x2', 'y2')) for w in data.get('walls', [])):
                raise KeyError('walls')
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f'planta inválida (campo ausente ou errado: {e})') from e
        under = data.get('under')
        if isinstance(under, dict) and under.get('png'):          # formato antigo: um só fundo, no térreo
            under = {'0': under}
        levels = clean_levels(data.get('levels'))
        ids = {niv['id'] for niv in levels}
        self.M = dict(devs=devs, walls=list(data.get('walls', [])), cables=list(data.get('cables', [])), obst=[o for o in data.get('obst', []) if isinstance(o, dict)],
                      env=dict(data.get('env', {'n': 3})), seq=data.get('seq', 1), levels=levels,
                      lv=data.get('lv') if data.get('lv') in ids else levels[0]['id'],
                      under={str(k): dict(v) for k, v in under.items() if isinstance(v, dict) and v.get('png')} if isinstance(under, dict) else {})     # plantas de fundo, uma por nível
        for w in self.M['walls']:
            if w.get('mat') not in library.MATS:
                w['mat'] = library.default_type()
        self._reindex()
        self._levels_changed()
