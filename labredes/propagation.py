"""Propagação: perda no caminho, paredes, espectro e sobreposição de canais."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .levels import RX_H


def seg_x(ax, ay, bx, by, cx, cy, dx, dy):
    r1, r2, s1, s2 = bx - ax, by - ay, dx - cx, dy - cy
    den = r1 * s2 - r2 * s1
    if abs(den) < 1e-9:
        return False
    t = ((cx - ax) * s2 - (cy - ay) * s1) / den
    u = ((cx - ax) * r2 - (cy - ay) * r1) / den
    return 0 < t < 1 and 0 <= u < 1


def dist_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy or 1
    t = clamp(((px - x1) * dx + (py - y1) * dy) / L, 0, 1)
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def ov(a, b):
    """Parcela da potência de `a` que cai na banda de recepção de `b`."""
    if not a or not b or a['band'] != b['band']:
        return 0
    lo = max(a['fc'] - a['bw'] / 2, b['fc'] - b['bw'] / 2)
    hi = min(a['fc'] + a['bw'] / 2, b['fc'] + b['bw'] / 2)
    f = max(0, hi - lo) / a['bw']
    df = abs(a['fc'] - b['fc'])
    return max(f, 0.001 if df <= (a['bw'] + b['bw']) / 2 + 20 else 0)


def same_ch(a, b):
    return bool(a and b and a['wifi'] and b['wifi'] and a['band'] == b['band'] and abs(a['fc'] - b['fc']) < 1)


def ch_name(d):
    return f'canal {d.ch} · 5 GHz' if d.band == '5' else f'canal {d.ch} · 2,4 GHz'


class PropagationMixin:
    """Potência recebida, espectro de cada rádio e taxa possível."""

    def wall_loss(self, ax, ay, bx, by, band, lst=None, lvs=None):
        """Perda das paredes (em planta) dos níveis `lvs` (padrão: o nível em exibição)."""
        L = 0
        key = 'l5' if band == '5' else 'l24'
        lvs = lvs or {self.M['lv']}
        for w in self.M['walls']:
            if w.get('lv', 0) in lvs and seg_x(ax, ay, bx, by, w['x1'], w['y1'], w['x2'], w['y2']):
                L += wall_db(w, key)
                if lst is not None:
                    lst.append(w)
        return L

    def path_loss(self, d, f):
        return 20 * math.log10(f) - 27.55 + 10 * self.M['env']['n'] * math.log10(max(d, 1))

    def link_loss(self, tx, sp, x, y, blv, bz):
        """Perda (dB) de `tx` até o ponto (x, y) do nível `blv` na altura absoluta `bz`: 3D, paredes, lajes e obstáculos."""
        la, az = self.dev_lv(tx), self.dev_z(tx)
        lvs = {la, blv}
        d = math.sqrt((tx.x - x) ** 2 + (tx.y - y) ** 2 + (az - bz) ** 2)
        L = self.path_loss(d, sp['fc']) + self.wall_loss(tx.x, tx.y, x, y, sp['band'], None, lvs)
        if la != blv:
            L += self.slab_db(la, blv, 'l5' if sp['band'] == '5' else 'l24')
        return L + self.obst_loss(tx.x, tx.y, az, x, y, bz, lvs, sp['band'])

    def rx_at(self, tx, sp, x, y, rd=None):
        """Potência de `tx` no ponto (x, y). `rd` é o aparelho que recebe; sem ele, o ponto está no nível em exibição, a 1 m do piso."""
        if rd is not None:
            blv, bz = self.dev_lv(rd), self.dev_z(rd)
        else:
            blv = self.M['lv']
            bz = self.lz(blv) + RX_H
        return tx.txp - self.link_loss(tx, sp, x, y, blv, bz)

    def spec(self, d):
        if not d:
            return None
        if is_noise(d):
            return dict(band='2.4', fc=2450, bw=30, wifi=False) if d.on else None
        if is_bt(d):
            return dict(band='2.4', fc=2441, bw=1, wifi=False) if d.on else None
        if is_ap(d):
            return None if d.on is False else dict(band=d.band, fc=fc_of(d.band, d.ch), bw=20, wifi=True)
        if is_client(d):
            return self.spec(self.by_id(self.ASSOC.get(d.id)))
        return None

    def P(self, a, b):
        i, j = self.IDX.get(a), self.IDX.get(b)
        return -INF if i is None or j is None else self.LP[i][j]

    def rate_for(self, a, b):
        snr = self.P(a, b) - NOISE
        r = 6
        for x in RATES:
            if snr >= x[2] + 3:
                r = x[0]
        return r

    def best_rate_for_snr(self, snr):
        r = 0
        for x in RATES:
            if snr >= x[2] + 3:
                r = x[0]
        return r
