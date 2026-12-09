"""Topologia derivada: associação, roaming, matriz de enlaces."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class AssociationMixin:
    """Recalcula tudo o que depende de posições, canais e potências."""

    def rebuild(self, moved=None):
        self.dirty = False
        self._ob = None                              # obstáculos podem ter sido editados
        S = self.S
        if moved:
            for i in moved:
                self.GRIDS.pop(i, None)
                self.MASKS.pop(i, None)
            if any(is_ap(self.by_id(i)) or is_noise(self.by_id(i)) for i in moved):
                self.heat_dirty = True
        else:
            self.heat_dirty = True
            self.GRIDS.clear()
            self.MASKS.clear()
        self.APS = [d for d in self.devs if ap_on(d)]
        self.CLIENTS = [d for d in self.devs if is_client(d)]
        APS, CLIENTS = self.APS, self.CLIENTS
        prev = self.ASSOC
        self.ASSOC, self.DEAUTH = {}, {}
        for c in CLIENTS:
            best, bp, cur, cp = None, -INF, None, -INF
            for a in APS:
                if self.refuse(c, a):
                    continue
                p = self.rx_at(a, self.spec(a), c.x, c.y, c)
                if p > bp:
                    bp, best = p, a
                if a.id == prev.get(c.id):
                    cur, cp = a, p
            pick = None
            atk = None
            if cur and not cur.rogue:
                for r in APS:
                    if r.rogue and r.deauth and ssid_of(r) == ssid_of(c) and self.rx_at(r, dict(band=cur.band, fc=fc_of(cur.band, cur.ch)), c.x, c.y, c) >= PD:
                        atk = r
                        break
            if atk:
                self.DEAUTH[c.id] = dict(atk=atk.id, frm=cur.id, blocked=has_pmf(cur))
            kicked = atk and not has_pmf(cur)
            if cur and not kicked and cp >= ASSOC_MIN and cp >= bp - ROAM_HYST:
                pick = cur
            elif best and bp >= ASSOC_MIN:
                pick = best
            if pick:
                self.ASSOC[c.id] = pick.id
            if prev.get(c.id) != self.ASSOC.get(c.id):
                self.GRIDS.pop(c.id, None)
                self.MASKS.pop(c.id, None)
            if S and c.id in prev and prev.get(c.id) != self.ASSOC.get(c.id):
                to = pick.name if pick else 'nenhum AP'
                if pick and pick.rogue and not self.blind:
                    self.log_ev(t=S.t, t1=S.t, kind='ROGUE', src=c.id, dst=pick.id, ok=False, why=f'{c.name} entrou no AP falso {pick.name}: todo o tráfego dele agora passa pelo atacante')
                    self.flash(c.x, c.y, 'AP falso!', 'red')
                self.log_ev(t=S.t, t1=S.t, kind='ROAM', src=c.id, dst=pick.id if pick else None, ok=bool(pick), why=f'{c.name} trocou de AP: agora está em {to}' if pick else f'{c.name} perdeu o sinal de todos os APs')
                if pick:
                    self.flash(c.x, c.y, 'roaming', 'blue')
        self.RIDS = [d.id for d in self.devs if is_client(d) or is_ap(d) or is_noise(d) or is_bt(d)]
        self.IDX = {id: i for i, id in enumerate(self.RIDS)}
        self.SPEC = [self.spec(self.by_id(i)) for i in self.RIDS]
        n = len(self.RIDS)
        LP, LI, SAME = [], [], []
        for i in range(n):
            lp, li, sm = [-INF] * n, [0.0] * n, [0] * n
            LP.append(lp), LI.append(li), SAME.append(sm)
            a, sa = self.by_id(self.RIDS[i]), self.SPEC[i]
            if not sa:
                continue
            for j in range(n):
                if i == j:
                    continue
                b = self.by_id(self.RIDS[j])
                lp[j] = self.rx_at(a, sa, b.x, b.y, b)
                li[j] = mw(lp[j]) * ov(sa, self.SPEC[j])
                sm[j] = 1 if same_ch(sa, self.SPEC[j]) else 0
        self.LP, self.LI, self.SAME = LP, LI, SAME
        self.rebuild_bluetooth()
        if S:
            self.refresh_busy()
            self.update_sinr()
        self.build_diag()
