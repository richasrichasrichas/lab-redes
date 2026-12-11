"""Geração de tráfego dos clientes (Poisson ou saturado)."""

from .constants import *
from .model import *
from .util import *


class TrafficMixin:
    """Enfileira quadros de 1500 bytes conforme a carga escolhida."""

    def gen_traffic(self):
        S = self.S
        t = S.t
        loads, assoc, sts = LOADS, self.ASSOC, S.st
        for c in self.CLIENTS:
            L = loads[c.load][0]
            if not L:
                continue
            if L < 0 and t % 50:                # saturado só enche a fila a cada 50 µs: o resto do laço não precisa rodar
                continue
            ap = assoc.get(c.id)
            if not ap:
                continue
            s = sts.get(c.id) or self.st(c.id)
            if L < 0:
                if c.dir != 'down' and sum(1 for f in s.q if not f.pdu) < 3:
                    self.enqueue(s, self.mk_frame('AP', 1500))
                if c.dir != 'up':
                    a = self.st(ap)
                    if sum(1 for f in a.q if f.dst == c.id and not f.pdu) < 3:
                        self.enqueue(a, self.mk_frame(c.id, 1500))
                continue
            if c.dir != 'down' and S.t >= s.nextUp:
                if s.nextUp:
                    self.enqueue(s, self.mk_frame('AP', 1500))
                s.nextUp = S.t + expo(L)
            if c.dir != 'up' and S.t >= s.nextDown:
                if s.nextDown:
                    self.enqueue(self.st(ap), self.mk_frame(c.id, 1500))
                s.nextDown = S.t + expo(L)
