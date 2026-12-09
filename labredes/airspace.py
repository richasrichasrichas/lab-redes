"""Meio compartilhado: transmissões no ar, detecção de portadora, SINR, captura e tempo de ar."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class AirspaceMixin:
    """Início e fim de cada transmissão."""

    def li_of(self, tx, k, j):
        return mw(self.LP[k][j]) * ov(tx.sp, self.SPEC[j]) * BT_EFF if tx.sp else self.LI[k][j]

    def refresh_busy(self):
        S = self.S
        for s in S.st.values():
            j = self.IDX.get(s.id)
            if j is None:
                s.busyAt = INF
                continue
            at, e, late = INF, 0.0, -1
            for tx in S.air:
                if tx.src == s.id:
                    continue
                i = self.IDX.get(tx.src)
                if i is None:
                    continue
                if tx.wifi and self.SAME[i][j] and self.LP[i][j] >= PD:
                    at = min(at, tx.t0 + CCA_DELAY)
                e += self.li_of(tx, i, j)
                late = max(late, tx.t0)
            if e >= ED_MW:
                at = min(at, late + CCA_DELAY)
            s.busyAt = at

    def is_busy(self, s):
        t = self.S.t
        return bool(s.txing or (s.lock and t - s.lock.t0 >= CCA_DELAY) or t < s.nav or t >= s.busyAt)

    def update_sinr(self):
        S = self.S
        for s in S.st.values():
            L = s.lock
            if not L:
                continue
            j, i = self.IDX.get(s.id), self.IDX.get(L.src)
            e = L.rx.get(s.id)
            if not e:
                continue
            if i is None or j is None:
                e['lost'] = 'um dos aparelhos foi removido'
                continue
            I = NOISE_MW
            for tx in S.air:
                if tx is L or tx.src == s.id:
                    continue
                k = self.IDX.get(tx.src)
                if k is None:
                    continue
                v = self.li_of(tx, k, j)
                I += v
                if v > NOISE_MW * 0.25:
                    e['by'].add(tx.src)
            sinr = self.LP[i][j] - todB(I)
            if sinr < e['min']:
                e['min'] = sinr
            e['cur'] = sinr
            if I > NOISE_MW * 2:
                e['intf'] = True
        for tx in S.air:
            if not tx.bt:
                continue
            i, j = self.IDX.get(tx.src), self.IDX.get(tx.dst)
            if i is None or j is None:
                continue
            I = BT_NOISE_MW
            for o in S.air:
                if o is tx or o.src == tx.dst:
                    continue
                k = self.IDX.get(o.src)
                if k is None:
                    continue
                v = mw(self.LP[k][j]) * ov(o.sp or self.SPEC[k], tx.sp)
                I += v
                if v > BT_NOISE_MW:
                    tx.bt['by'].add(o.src)
            sinr = self.LP[i][j] - todB(I)
            if sinr < tx.bt['min']:
                tx.bt['min'] = sinr

    @staticmethod
    def ch_key(sp):
        return f"{sp['band']}:{sp['fc']}" if sp else None

    def ch_start(self, tx):
        k = tx.chk
        if not k:
            return
        S = self.S
        c = S.ch.get(k)
        if c is None:
            c = S.ch[k] = dict(n=0, busy=0, coll=0, s=0, cs=0)
        if c['n'] == 0:
            c['s'] = S.t
        if c['n'] == 1:
            c['cs'] = S.t
        c['n'] += 1

    def ch_end(self, tx):
        c = self.S.ch.get(tx.chk)
        if not c:
            return
        t = self.S.t
        c['n'] -= 1
        if c['n'] == 1:
            c['coll'] += t - c['cs']
        if c['n'] == 0:
            c['busy'] += t - c['s']

    def start_tx(self, sid, kind, dst=None, nbytes=0, rate=6, t1=None, nav=0, frame=None, sp=None, btch=None):
        S = self.S
        i = self.IDX.get(sid)
        if i is None:
            return
        spc = self.SPEC[i]
        tx = Tx()
        tx.id, S.txid = S.txid, S.txid + 1
        tx.src, tx.dst, tx.kind, tx.bytes, tx.rate, tx.t0 = sid, dst, kind, nbytes, rate, S.t
        tx.t1 = t1 or S.t + airtime(nbytes, rate)
        tx.nav, tx.frame, tx.rx, tx.why = nav, frame, {}, None
        tx.wifi = kind not in ('NOISE', 'BT')
        tx.chk = None if kind == 'BT' else self.ch_key(spc)
        tx.ok, tx.sp, tx.btch, tx.bt, tx.capFrom = None, sp, btch, None, None
        if kind == 'BT' and dst is not None:
            tx.bt = dict(min=INF, by=set(), self=False)
        S.air.append(tx)
        S.ev += 1
        me = self.st(sid)
        me.txing = tx
        if me.lock:
            e = me.lock.rx.get(sid)
            if e:
                e['lost'] = 'o receptor começou a transmitir no meio do quadro'
            me.lock = None
        if tx.wifi:
            for rid in self.RIDS:
                if rid == sid:
                    continue
                j = self.IDX[rid]
                if not self.SPEC[j] or not self.SPEC[j]['wifi']:
                    continue
                rs, p, is_dst = self.st(rid), self.LP[i][j], rid == tx.dst
                if not self.SAME[i][j] or p < PD:
                    if is_dst:
                        tx.why = f'sinal fraco demais no destino ({dBm(p)})' if self.SAME[i][j] else 'o destino está em outro canal'
                    continue
                if rs.txing:
                    if is_dst:
                        tx.why = 'o destino estava transmitindo e não podia ouvir'
                    continue
                if rs.lock:
                    li_ = self.IDX.get(rs.lock.src)
                    pc = self.LP[li_][j] if li_ is not None else -INF
                    if p >= pc + CAPTURE:
                        old = rs.lock.rx.get(rid)
                        d_ = self.by_id(sid)
                        if old:
                            old['lost'] = f"captura: {d_.name if d_ else None} chegou {fmt(p - pc)} dB mais forte e tomou o receptor"
                        tx.capFrom = (tx.capFrom or []) + [rid]
                    else:
                        if is_dst:
                            o = self.by_id(rs.lock.src)
                            tx.why = f"o destino já estava recebendo um quadro de {o.name if o else '?'}"
                        continue
                rs.lock = tx
                tx.rx[rid] = dict(min=INF, cur=INF, intf=False, by=set(), lost=None)
        self.ch_start(tx)
        self.refresh_busy()
        self.update_sinr()

    def names(self, ids):
        return ', '.join((self.by_id(i).name if self.by_id(i) else '?') for i in ids) or 'outro sinal'

    @property
    def slow_enough(self):
        return self.speed <= 20000

    def end_tx(self, tx):
        S = self.S
        S.air.remove(tx)
        S.ev += 1
        self.ch_end(tx)
        src = self.st(tx.src)
        src.txing = None
        if tx.wifi:
            dst_res = None
            for rid, e in list(tx.rx.items()):
                rs = S.st.get(rid)
                if not rs:
                    continue
                if rs.lock is tx:
                    rs.lock = None
                ok = (not e['lost']) and random.random() < pok(e['min'], thr_of(tx.rate))
                if rid == tx.dst:
                    dst_res = dict(ok=ok, e=e)
                if ok and rid != tx.dst:
                    rs.nav = max(rs.nav, S.t + tx.nav)
                if ok and rid == tx.dst:
                    self.handle_rx(rs, tx)
            ok, why = False, ''
            if tx.dst is None:
                ok = True
            elif not dst_res:
                why = tx.why or 'o destino não detectou o preâmbulo'
            elif dst_res['ok']:
                ok = True
                if dst_res['e']['intf']:
                    why = f"decodificado apesar da interferência de {self.names(dst_res['e']['by'])} (captura, SINR {fmt(dst_res['e']['min'])} dB)"
            elif dst_res['e']['lost']:
                why = dst_res['e']['lost']
            elif dst_res['e']['intf']:
                why = f"colisão com {self.names(dst_res['e']['by'])}: SINR caiu para {fmt(dst_res['e']['min'])} dB (precisa ~{thr_of(tx.rate)} dB)"
            else:
                why = f"ruído: SNR {fmt(dst_res['e']['min'])} dB baixa para {tx.rate} Mbps"
            tx.ok = ok
            if not ok and tx.kind in ('DATA', 'RTS') and dst_res and (dst_res['e']['intf'] or dst_res['e']['lost']):
                src.stat['coll'] += 1
            d = self.by_id(tx.dst)
            if d and self.slow_enough:
                if not ok and dst_res and (dst_res['e']['intf'] or dst_res['e']['lost']):
                    self.flash(d.x, d.y, 'colisão', 'red')
                elif not ok and tx.kind in ('DATA', 'RTS'):
                    self.flash(d.x, d.y, 'perdido', 'red')
                elif ok and dst_res and dst_res['e']['intf']:
                    self.flash(d.x, d.y, 'captura', 'green')
            self.log_ev(t=tx.t0, t1=tx.t1, kind=tx.kind, src=tx.src, dst=tx.dst, rate=tx.rate, ok=ok, why=why,
                        sinr=dst_res['e']['min'] if dst_res else None, pdu=tx.frame.pdu.id if tx.frame and tx.frame.pdu else None)
            if tx.kind == 'DATA':
                src.state, src.deadline = 'waitACK', S.t + ACK_WAIT
            elif tx.kind == 'RTS':
                src.state, src.deadline = 'waitCTS', S.t + ACK_WAIT
        if tx.bt:
            ok = (not tx.bt['self']) and random.random() < pok(tx.bt['min'], BT_THR)
            tx.ok = ok
            src.stat['att'] += 1
            src.stat['ok' if ok else 'coll'] += 1
            if not ok and (tx.bt['self'] or tx.bt['by']):
                d = self.by_id(tx.dst)
                why = (f"pacote perdido: {d.name if d else '?'} estava transmitindo Wi‑Fi pela mesma antena" if tx.bt['self'] else
                       f"salto para o canal BT {tx.btch} ({2402 + tx.btch} MHz) caiu em cima de {self.names(tx.bt['by'])}: SINR {fmt(tx.bt['min'])} dB. O pacote será reenviado no próximo salto.")
                self.log_ev(t=tx.t0, t1=tx.t1, kind='BT', src=tx.src, dst=tx.dst, ok=False, why=why)
        S.hist.append(dict(src=tx.src, kind=tx.kind, t0=tx.t0, t1=tx.t1, ok=tx.ok))
        if len(S.hist) > 4000:
            del S.hist[:1000]
        self.refresh_busy()
        self.update_sinr()
