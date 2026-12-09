"""Viagem no tempo por instantâneos da simulação."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class TimeTravelMixin:
    """Instantâneos, voltar e avançar eventos."""

    def clear_snaps(self):
        self.SNAPS, self.snap_idx, self.HEAD, self.last_snap_ev = [], None, None, -1

    def take_snap(self):
        S = self.S
        rest = {k: v for k, v in vars(S).items() if k not in ('hist', 'log')}
        self.SNAPS.append(dict(t=S.t, S=copy.deepcopy(rest), pos=[(d.id, d.x, d.y) for d in self.devs], assoc=dict(self.ASSOC)))
        self.last_snap_ev = S.ev
        if len(self.SNAPS) > 900:
            self.SNAPS = [x for i, x in enumerate(self.SNAPS) if i >= 450 or i % 2 == 0]

    def go_live_head(self):
        if self.snap_idx is None:
            self.take_snap()
            self.HEAD = dict(hist=self.S.hist, log=self.S.log)
            self.snap_idx = len(self.SNAPS) - 1

    def restore_at(self, i):
        self.go_live_head()
        i = int(clamp(i, 0, len(self.SNAPS) - 1))
        sn = self.SNAPS[i]
        self.snap_idx = i
        c = copy.deepcopy(sn['S'])
        S = Sim()
        S.__dict__.update(c)
        S.hist = [h for h in self.HEAD['hist'] if h['t1'] <= sn['t']]
        S.log = [e for e in self.HEAD['log'] if (e.get('t1') if e.get('t1') is not None else e['t']) <= sn['t']]
        self.S = S
        for id, x, y in sn['pos']:
            d = self.by_id(id)
            if d:
                d.x, d.y = x, y
        self.ASSOC = dict(sn['assoc'])
        self.running = False
        self.rebuild()
        self.log_dirty = self.pdu_dirty = True
        self.flashes = []

    def branch(self):
        """Sair do passado: descarta o futuro gravado (será sorteado de novo)."""
        if self.snap_idx is None:
            return
        del self.SNAPS[self.snap_idx + 1:]
        self.snap_idx, self.HEAD = None, None

    def step_back(self):
        if self.snap_idx is None:
            if len(self.SNAPS) < 1:
                return
            self.go_live_head()
        if self.snap_idx > 0:
            self.restore_at(self.snap_idx - 1)

    def step_fwd(self):
        if self.snap_idx is not None and self.snap_idx < len(self.SNAPS) - 1:
            self.restore_at(self.snap_idx + 1)
            return
        if self.snap_idx is not None:
            self.branch()
        self.running = False
        S = self.S
        ev, lim = S.ev, S.t + 300000
        while S.ev == ev and S.t < lim:
            self.step()
        self.take_snap()

    def fast_forward(self, us=1_000_000):
        self.branch()
        t = self.S.t + us
        while self.S.t < t:
            self.step()

    def set_running(self, on):
        self.running = on
        if on:
            self.branch()

