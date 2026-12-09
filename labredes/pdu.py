"""PDUs (pings): roteamento por cabo e pelo ar."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class PduMixin:
    """Envelopes de ping."""

    def bfs(self, a, b):
        prev, q = {a: None}, [a]
        while q:
            u = q.pop(0)
            if u == b:
                break
            for c in self.M['cables']:
                v = c['b'] if c['a'] == u else c['a'] if c['b'] == u else None
                if v is not None and v not in prev and self.by_id(v):
                    prev[v] = u
                    q.append(v)
        if b not in prev:
            return None
        path, u = [], b
        while u is not None:
            path.insert(0, u)
            u = prev[u]
        return path

    def next_hop(self, cur, dst):
        c, d = self.by_id(cur), self.by_id(dst)
        if not d:
            return dict(err='o destino foi apagado')
        if is_noise(d) or is_noise(c):
            return dict(err='micro-ondas não tem rede')
        if is_client(c):
            ap = self.ASSOC.get(cur)
            return dict(id=ap, air=True) if ap else dict(err=f'{c.name} não está associado a nenhum AP')
        target = self.ASSOC.get(dst) if is_client(d) else dst
        if not target:
            return dict(err=f'{d.name} não está associado a nenhum AP')
        if is_ap(c) and is_client(d) and target == cur:
            return dict(id=dst, air=True)
        path = self.bfs(cur, target)
        if not path:
            return dict(err=f'não há cabo ligando {c.name} até {self.by_id(target).name}')
        return dict(id=path[1], air=False)

    def send_pdu(self, src, dst, reply=None):
        S = self.S
        p = Pdu()
        p.id, S.pduSeq = S.pduSeq, S.pduSeq + 1
        p.src, p.dst, p.at, p.reply, p.parent = src, dst, src, bool(reply), reply
        p.status, p.t0, p.hops, p.color = 'Em andamento', S.t, 0, '#00a05a' if reply else '#e05a00'
        p.caught, p.rtt = None, None
        if not reply:
            S.pdus.insert(0, p)
        self.pdu_forward(p)
        self.pdu_dirty = True
        return p

    def pdu_forward(self, p):
        S = self.S
        root = p.parent or p
        if root.status.startswith('Falhou'):
            return
        if p.at == p.dst:
            return self.pdu_done(p)
        here = self.by_id(p.at)
        if is_rogue(here) and not root.caught and not self.blind:
            root.caught = here.name
            self.log_ev(t=S.t, t1=S.t, kind='ROGUE', src=p.at, dst=p.dst, ok=False, why=f"{here.name} (AP falso) recebeu o {'resposta' if p.reply else 'ping'} nº {root.id}. A criptografia do Wi‑Fi termina no AP, então o atacante lê e pode alterar o conteúdo antes de repassar.")
            self.flash(here.x, here.y, 'interceptado', 'red')
        h = self.next_hop(p.at, p.dst)
        if 'err' in h:
            return self.pdu_fail(p, h['err'])
        p.hops += 1
        self.log_ev(t=S.t, t1=S.t, kind='PDU', src=p.at, dst=h['id'], ok=True, why=f"{'resposta' if p.reply else 'ping'} nº {root.id} sai de {self.by_id(p.at).name} para {self.by_id(h['id']).name} {'pelo ar' if h['air'] else 'pelo cabo'}")
        if h['air']:
            self.enqueue(self.st(p.at), self.mk_frame(h['id'], 64, p), True)
        else:
            S.wmoves.append(dict(p=p, frm=p.at, to=h['id'], t0=S.t, t1=S.t + WIRED_US))

    def pdu_arrive(self, p, at):
        p.at = at
        self.pdu_forward(p)

    def pdu_done(self, p):
        S = self.S
        root = p.parent or p
        if not p.reply:
            root.status = 'Chegou, voltando'
            self.send_pdu(p.dst, p.src, root)
        else:
            root.status = f'Chegou, mas passou por {root.caught} (AP falso)' if root.caught else 'Sucesso'
            root.rtt = S.t - root.t0
            if self.slow_enough:
                d = self.by_id(p.dst)
                if d:
                    self.flash(d.x, d.y, 'ping ok', 'green')
        self.pdu_dirty = True

    def pdu_fail(self, p, why):
        root = p.parent or p
        if root.status.startswith('Falhou'):
            return
        root.status = 'Falhou: ' + why
        self.pdu_dirty = True
        d = self.by_id(p.at)
        if d:
            self.flash(d.x, d.y, 'ping falhou', 'red')

