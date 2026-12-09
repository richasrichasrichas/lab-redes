"""Bluetooth clássico: pareamento, salto em 79 canais e AFH."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class BluetoothMixin:
    """Fones Bluetooth que saltam de canal a cada 625 µs sem escutar o meio."""

    def rebuild_bluetooth(self):
        # Bluetooth: parceiro = cliente sem fio mais próximo ao alcance; mapa AFH
        self.BTPAIR, self.BTAFH = {}, {}
        for b in [d for d in self.devs if is_bt(d)]:
            best, bd = None, INF
            for c in self.CLIENTS:
                dd = math.hypot(c.x - b.x, c.y - b.y)
                if dd < bd and self.P(b.id, c.id) >= BT_SENS:
                    bd, best = dd, c
            if best:
                self.BTPAIR[b.id] = best.id
            wifi = [w for w in self.devs if (ap_on(w) or is_client(w)) and self.spec(w) and self.spec(w)['band'] == '2.4']
            bad = set()
            for k in ALL79:
                for w in wifi:
                    sp = self.spec(w)
                    if abs(2402 + k - sp['fc']) <= 11 and self.rx_at(w, sp, b.x, b.y, b) >= -80:
                        bad.add(k)
                        break
            allowed = [k for k in ALL79 if k not in bad]
            if len(allowed) < 20:
                allowed = ALL79
            self.BTAFH[b.id] = dict(bad=bad, allowed=allowed)

    def bt_step(self, d):
        t = self.S.t
        if d.on and t % BT_SLOT == 0 and not self.st(d.id).txing and random.random() < BTLOADS[d.btload or 'audio'][0]:
            af = self.BTAFH.get(d.id)
            lst = af['allowed'] if d.afh is not False and af else ALL79
            k = random.choice(lst)
            self.start_tx(d.id, 'BT', dst=self.BTPAIR.get(d.id), t1=t + BT_PKT, sp=dict(band='2.4', fc=2402 + k, bw=1, wifi=False), btch=k)
