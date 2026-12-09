"""Mobilidade: rotas de pessoas e fones."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class MobilityMixin:
    """Movimento por rota."""

    def route_pos(self, d, m):
        R, n = d.route, len(d.route)
        to = (m['seg'] + 1) % n if d.mmode == 'loop' else m['seg'] + m['dir']
        if to < 0 or to >= n:
            to = m['seg']
        a, b = R[m['seg']], R[to]
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
        f = min(1, m['f'] / L)
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def advance(self, d, dist):
        R, n = d.route, len(d.route)
        m = self.S.mov.get(d.id)
        if m is None:
            m = self.S.mov[d.id] = dict(seg=0, f=0, dir=1, done=False)
        left, guard = dist, 0
        while left > 1e-9 and not m['done'] and guard < 50:
            guard += 1
            to = (m['seg'] + 1) % n if d.mmode == 'loop' else m['seg'] + m['dir']
            if to < 0 or to >= n:
                if d.mmode == 'once':
                    m['done'] = True
                    break
                m['dir'] = -m['dir']
                to = m['seg'] + m['dir']
            a, b = R[m['seg']], R[to]
            L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
            rem = L - m['f']
            if left < rem:
                m['f'] += left
                left = 0
            else:
                left -= rem
                m['f'] = 0
                m['seg'] = to
        d.x, d.y = self.route_pos(d, m)

    def move_all(self, dt):
        moved = []
        for d in self.devs:
            if can_move(d) and d.route and len(d.route) >= 2 and d.mspeed and d.mspeed > 0 and d.id not in self.busy_ids:
                self.advance(d, d.mspeed * dt)
                moved.append(d.id)
        if moved:
            self.rebuild(moved)

