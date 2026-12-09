"""Controlador da rodada de Blue Team: NPC atacante, chamado, dicas, contenção e pontuação."""
import random
import time

from ..model import ap_on
from .attacks import ATTACKS, BY_ID, DIAGNOSES
from .topology import LEVELS, build_office

PAR = {1: 240, 2: 200, 3: 160}          # segundos de relógio para a nota máxima de rapidez
LEVEL_NAMES = {1: 'Fácil', 2: 'Médio', 3: 'Difícil'}
SPEED = 80_000                           # µs de simulação por segundo real


class BlueTeam:
    """Uma rodada: `start` monta a rede, `update` (a cada quadro) faz o NPC agir e confere a contenção."""

    def __init__(self, lab):
        self.lab = lab
        self.state = 'off'               # off | waiting | active | done
        self.feed = []                   # mensagens para o painel: (tipo, texto)
        self.result = None

    # ---------- ciclo de vida ----------
    def start(self, level=2, attack_id=None, seed=None, speed=SPEED):
        self.seed = seed or ''.join(random.choice('0123456789ABCDEF') for _ in range(4))
        self.rng = random.Random(self.seed)
        self.level = level
        pool = [a for a in ATTACKS if a.level <= level]
        self.attack = BY_ID[attack_id] if attack_id else self.rng.choice(pool)
        ctx = {}

        def builder(L):
            ctx.update(build_office(L, self.rng, level))
        self.lab.load(builder)
        self.ctx = ctx
        self.lab.blind = True
        self.lab.speed, self.lab.running = speed, True
        self.t_attack = self.rng.randint(250_000, 600_000)
        self.hints_used = self.wrong = 0
        self.diagnosed = False
        self.attack_wall = self.done_wall = None
        self.feed, self.result = [], None
        self.state = 'waiting'
        self.say('info', 'Rodada iniciada. A rede está normal: observe, confira o inventário e aguarde. Você é o time azul.')

    def stop(self):
        self.lab.blind = False
        self.state = 'off'

    def say(self, kind, text):
        self.feed.append((kind, text))

    # ---------- a cada quadro ----------
    def update(self):
        lab = self.lab
        if self.state in ('off', 'done') or not lab.S:
            return
        if self.state == 'waiting' and lab.S.t >= self.t_attack:
            self._activate()
        elif self.state == 'active' and not lab.dirty:
            if self.diagnosed and (self.contained() or self.damaged()):
                self.finish()

    def _activate(self):
        lab = self.lab
        self.attack.setup(lab, self.rng, self.ctx)
        lab.dirty = True
        lab.rebuild()
        self.state = 'active'
        self.attack_wall = time.monotonic()
        self.say('ticket', 'Chamado aberto: ' + self.attack.symptom)

    # ---------- conferências ----------
    def legit_aps(self):
        return self.ctx['aps'] + [self.ctx['guest_ap']]

    def service_ok(self):
        """Derrubar um AP oficial não é contenção: a rede precisa continuar de pé."""
        return all((a := self.lab.by_id(i)) is not None and ap_on(a) for i in self.legit_aps())

    def contained(self):
        return self.state in ('active', 'done') and self.service_ok() and bool(self.attack.mitigated(self.lab, self.ctx))

    def damaged(self):
        """Falso positivo em que o jogador mexeu no inocente: não há mais o que esperar da rodada."""
        return self.attack.benign and self.service_ok() and not self.attack.mitigated(self.lab, self.ctx)

    def collateral(self):
        lab, n = self.lab, 0
        for i in self.ctx['infra'] + self.ctx['clients'] + self.ctx['guest_clients'] + self.legit_aps() + self.ctx['benign']:
            d = lab.by_id(i)
            n += d is None or (d.kind == 'ap' and not ap_on(d))
        return n

    # ---------- ações do jogador ----------
    def options(self):
        """Alternativas do diagnóstico, sempre na mesma ordem para a rodada."""
        opts = list(DIAGNOSES)
        random.Random(self.seed).shuffle(opts)
        return opts

    def answer(self, attack_id):
        if self.state != 'active':
            return None
        if attack_id == self.attack.diag:
            self.diagnosed = True
            self.say('good', 'Diagnóstico correto: ' + dict(DIAGNOSES)[attack_id] + '.' + ('' if self.contained() else ' Agora resolva o problema na planta.'))
            if self.contained() and not self.lab.dirty:
                self.finish()
            return True
        self.wrong += 1
        self.say('bad', 'Esse não parece ser o ataque. Revise as evidências (−10 pontos).')
        return False

    def hint(self):
        if self.state != 'active' or self.hints_used >= len(self.attack.hints):
            return None
        h = self.attack.hints[self.hints_used]
        self.hints_used += 1
        self.say('hint', f'Dica {self.hints_used}/{len(self.attack.hints)} (−5 pontos): {h}')
        return h

    def give_up(self):
        if self.state in ('waiting', 'active'):
            self.finish(gave_up=True)

    # ---------- fim da rodada ----------
    def finish(self, gave_up=False):
        now = time.monotonic()
        contained = self.state != 'waiting' and self.contained()
        elapsed = (now - self.attack_wall) if self.attack_wall else 0
        diag = 0 if (gave_up or not self.diagnosed) else max(0, 35 - 10 * self.wrong)
        cont = 35 if contained and not gave_up else 0
        speed = round(20 * max(0.0, 1 - elapsed / PAR[self.level])) if cont else 0
        hard = bool(self.attack.harden and cont and self.attack.harden(self.lab, self.ctx))
        coll = self.collateral()
        pen = 5 * self.hints_used + 10 * coll
        total = 0 if gave_up else max(0, min(100, diag + cont + speed + (10 if hard else 0) - pen))
        grade = 'A' if total >= 90 else 'B' if total >= 75 else 'C' if total >= 55 else 'D'
        self.result = dict(total=total, grade=grade, diag=diag, contain=cont, speed=speed, harden=10 if hard else 0,
                           harden_text=self.attack.harden_text, harden_available=bool(self.attack.harden), hints=self.hints_used,
                           wrong=self.wrong, collateral=coll, penalty=pen, elapsed=round(elapsed), gave_up=gave_up,
                           contained=contained, attack=self.attack.name, npc=self.ctx.get('npc_name', 'Mallory'), kind=self.attack.kind,
                           damaged=self.damaged(),
                           report=self.attack.report)
        self.done_wall = now
        self.state = 'done'
        self.lab.blind = False          # fim da rodada: os painéis voltam a mostrar a análise completa
        self.say('good' if not gave_up else 'info', 'Rodada encerrada.')
