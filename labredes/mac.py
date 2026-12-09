"""Camada MAC: CSMA/CA, backoff, RTS/CTS, ACK, retransmissão e geração de tráfego."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class MacMixin:
    """Máquina de estados de cada estação."""

    def mk_frame(self, dst, payload, pdu=None):
        S = self.S
        f = Frame(S.uid, dst, payload, S.t, pdu)
        S.uid += 1
        return f

    def enqueue(self, s, f, front=False):
        if len(s.q) >= QMAX and not f.pdu:
            s.stat['qdrop'] += 1
            return
        if front:
            s.q.insert(0 if s.state == 'idle' else min(1, len(s.q)), f)
        else:
            s.q.append(f)

    def handle_rx(self, rs, tx):
        S = self.S
        if tx.kind == 'DATA':
            rs.stat['rx'] += 1
            f = tx.frame
            if f and not f.delivered:
                f.delivered = True
                if f.pdu:
                    self.pdu_arrive(f.pdu, rs.id)
            rs.resp = dict(kind='ACK', dst=tx.src, nbytes=14, rate=ctrl_rate(tx.rate), at=S.t + SIFS, nav=0)
        elif tx.kind == 'RTS':
            if S.t >= rs.nav:
                cr = ctrl_rate(tx.rate)
                rs.resp = dict(kind='CTS', dst=tx.src, nbytes=14, rate=cr, at=S.t + SIFS, nav=max(0, tx.nav - SIFS - airtime(14, cr)))
        elif tx.kind == 'CTS':
            if rs.state == 'waitCTS' and rs.q:
                f = rs.q[0]
                rs.resp = dict(kind='DATA', dst=tx.src, nbytes=f.bytes, rate=rs.curRate, at=S.t + SIFS, frame=f, nav=SIFS + airtime(14, ctrl_rate(rs.curRate)))
                rs.state = 'sendData'
        elif tx.kind == 'ACK':
            if rs.state == 'waitACK':
                self.success(rs)

    def success(self, s):
        f = s.q.pop(0) if s.q else None
        if f:
            s.stat['ok'] += 1
            s.stat['bytes'] += f.payload
        s.cw, s.retry, s.bo, s.state = CWMIN, 0, rnd(CWMIN), 'idle'

    def fail(self, s):
        S = self.S
        s.stat['retry'] += 1
        s.retry += 1
        if s.retry > RETRY_LIMIT:
            f = s.q.pop(0) if s.q else None
            s.stat['drop'] += 1
            self.log_ev(t=S.t, t1=S.t, kind='DROP', src=s.id, dst=f.to if f else None, ok=False, why=f'quadro descartado depois de {RETRY_LIMIT} retransmissões')
            if f and f.pdu:
                d = self.by_id(s.id)
                self.pdu_fail(f.pdu, f"descartado em {d.name if d else None} após {RETRY_LIMIT} retransmissões")
            s.retry, s.cw = 0, CWMIN
        else:
            s.cw = min(2 * s.cw + 1, CWMAX)
        s.bo = rnd(s.cw)
        s.state = 'difs' if s.q else 'idle'
        s.idle = 0

    def transmit(self, s):
        S = self.S
        f, me = s.q[0], self.by_id(s.id)
        dst = self.ASSOC.get(s.id) if f.dst == 'AP' else f.dst
        dd = self.by_id(dst)
        bad = None
        if not dd or dst not in self.IDX:
            bad = 'o destino não existe mais'
        elif is_client(me) and not self.ASSOC.get(s.id):
            bad = 'sem AP'
        elif is_ap(me) and is_client(dd) and self.ASSOC.get(dst) != s.id:
            bad = f'{dd.name} não está mais associado a este AP'
        if bad:
            s.q.pop(0)
            s.stat['drop'] += 1
            self.log_ev(t=S.t, t1=S.t, kind='DROP', src=s.id, dst=dst or None, ok=False, why=bad)
            if f.pdu:
                self.pdu_fail(f.pdu, bad)
            s.state = 'idle'
            return
        f.to = dst
        rate = self.rate_for(s.id, dst)
        cr = ctrl_rate(rate)
        ack_t = airtime(14, cr)
        s.curRate = rate
        s.stat['att'] += 1
        s.state = 'tx'
        if me.rts:
            self.start_tx(s.id, 'RTS', dst=dst, nbytes=20, rate=cr, nav=3 * SIFS + ack_t + airtime(f.bytes, rate) + ack_t, frame=f)
        else:
            self.start_tx(s.id, 'DATA', dst=dst, nbytes=f.bytes, rate=rate, nav=SIFS + ack_t, frame=f)

    def tick(self, s, d):
        if s.txing:
            return
        S = self.S
        if s.resp and S.t >= s.resp['at']:
            r, s.resp = s.resp, None
            if r['kind'] == 'DATA':
                s.state = 'tx'
            self.start_tx(s.id, r['kind'], dst=r['dst'], nbytes=r['nbytes'], rate=r['rate'], nav=r['nav'], frame=r.get('frame'))
            return
        state = s.state
        if state == 'idle':
            if s.q and (is_ap(d) or self.ASSOC.get(s.id)):
                s.state, s.idle = 'difs', 0
                if s.bo < 0:
                    s.bo = rnd(s.cw)
        elif state == 'difs':
            if self.is_busy(s):
                s.idle = 0
            else:
                s.idle += 1
                if s.idle >= DIFS:
                    s.state, s.slot = 'bo', 0
                    if s.bo <= 0:
                        s.bo = 0
                        self.transmit(s)
        elif state == 'bo':
            if self.is_busy(s):
                s.state, s.idle = 'difs', 0
            else:
                s.slot += 1
                if s.slot >= SLOT:
                    s.slot = 0
                    s.bo -= 1
                    if s.bo <= 0:
                        s.bo = 0
                        self.transmit(s)
        elif state in ('waitACK', 'waitCTS'):
            if S.t > s.deadline and not s.lock:
                self.fail(s)
