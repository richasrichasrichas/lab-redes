"""Motor: passo de 1 µs, carga de cenários e laço em tempo real."""

from . import library
from .constants import *
from .model import *
from .util import *


ROLE_OF = {k: v.get('role') for k, v in KINDS.items()}      # papel de cada tipo de aparelho, resolvido uma vez só (step roda milhões de vezes)


class EngineMixin:
    """Orquestra os módulos a cada microssegundo."""

    def reset_sim(self):
        S = Sim()
        S.t, S.air, S.st, S.hist, S.log = 0, [], {}, [], []
        S.txid, S.uid, S.pdus, S.wmoves, S.ev, S.t0stat = 1, 1, [], [], 0, 0
        S.ch, S.pduSeq, S.mov = {}, 1, {}
        self.S = S
        self.refresh_busy()

    def st(self, id):
        s = self.S.st.get(id)
        if s is None:
            s = self.S.st[id] = St(id)
        return s

    def step(self):
        S = self.S
        S.t += 1
        t = S.t
        if S.air:
            for tx in [x for x in S.air if x.t1 <= t]:
                self.end_tx(tx)
        self.gen_traffic()
        sts, roles, tick = S.st, ROLE_OF, self.tick
        for d in self.M['devs']:
            role = roles[d.kind]
            if not role:
                continue
            if role == 'bt':
                self.bt_step(d)
                continue
            if role == 'noise':
                self.noise_step(d)
                continue
            tick(sts.get(d.id) or self.st(d.id), d)
        if not self.move_screen and t % 20000 == 0:
            self.move_all(0.02)
        self.deauth_tick()
        if S.wmoves:
            for m in [m for m in S.wmoves if t >= m['t1']]:
                S.wmoves.remove(m)
                m['p'].at = m['to']
                self.pdu_forward(m['p'])

    def load(self, builder=None, data=None):
        antiga = getattr(self, 'M', None), library.current(), getattr(self, '_dm', {})
        self.M = blank_plan()
        self._dm = {}
        self._levels_changed()
        library.apply(None)                            # cada planta começa com os materiais padrão (a salva traz os seus)
        if data:
            try:
                self.from_json(data)
            except ValueError:                         # planta corrompida: fica tudo como estava
                if antiga[0] is not None:
                    self.M, self._dm = antiga[0], antiga[2]
                    library.apply(antiga[1])
                    self._levels_changed()
                raise
        elif builder:
            builder(self)
        self.ASSOC = {}
        self.flashes = []
        self.clear_snaps()
        self.S = None
        self.reset_sim()
        self.rebuild()
        self.reset_sim()
        self.rebuild()
        self.take_snap()

    def advance_real(self, dt, now, allow_rebuild=True):
        """Avança a simulação `dt` segundos de relógio. `now` em segundos (monotônico)."""
        if self.dirty and allow_rebuild:
            self.rebuild()
        if not (self.running and self.S):
            return
        self.acc += self.speed * dt
        n = int(self.acc)
        self.acc -= n
        MAX = 25000
        self.slow_flag = n > MAX
        if n > MAX:
            n, self.acc = MAX, 0
        for _ in range(n):
            self.step()
        if self.move_screen:
            self.move_all(dt)
        S = self.S
        if (S.ev != self.last_snap_ev and now - self.last_snap_real >= (0 if self.speed <= 5000 else 0.150)) or now - self.last_snap_real > 0.7:
            self.take_snap()
            self.last_snap_real = now
