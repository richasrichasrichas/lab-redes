"""Modo Blue Team: cada ataque aparece de verdade, só some com a correção certa, e a pontuação confere."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from labredes import Lab
from labredes.blueteam import ATTACKS, BY_ID, BlueTeam
from labredes.blueteam.attacks import _jam_hits
from labredes.model import is_client


def run_to_attack(bt):
    """Salta o relógio até o instante do ataque (no jogo a simulação corre normalmente até lá)."""
    assert bt.state == 'waiting'
    for _ in range(300):                 # antes do ataque: a rede legítima roda sem erro
        bt.lab.step()
    bt.update()
    assert bt.state == 'waiting'
    bt.lab.S.t = bt.t_attack
    bt.update()
    assert bt.state == 'active'


def symptom(bt):
    """O ataque produz o efeito prometido na simulação?"""
    lab, ctx, a = bt.lab, bt.ctx, bt.attack.id
    lab.rebuild()
    if a == 'twin_open':
        return any(lab.ASSOC.get(c) == ctx['rogue'] for c in ctx['guest_clients'])
    if a in ('twin_psk', 'combo'):
        return any(lab.ASSOC.get(c) == ctx['rogue'] for c in ctx['clients'])
    if a == 'deauth':
        return bool(lab.DEAUTH) and not all(v['blocked'] for v in lab.DEAUTH.values())
    if a == 'jammer':
        return bool(_jam_hits(lab, lab.by_id(ctx['jammer'])))
    if a == 'hog':
        return lab.ASSOC.get(ctx['hog']) == ctx['guest_ap']
    if a == 'wired':
        return lab.ASSOC.get(ctx['visitor']) == ctx['rogue'] and bool(lab.bfs(ctx['rogue'], ctx['server']))


def fix(bt):
    """A correção que um analista faria para cada ataque."""
    lab, ctx, a = bt.lab, bt.ctx, bt.attack.id
    if a in ('twin_open', 'twin_psk', 'combo'):
        lab.delete('dev', ctx['rogue'])
    elif a == 'hog':
        lab.by_id(ctx['hog']).load = 'off'
    elif a == 'jammer':
        lab.delete('dev', ctx['jammer'])
    elif a == 'deauth':
        for i in ctx['aps']:
            lab.by_id(i).pmf = True
    elif a == 'wired':
        r = ctx['rogue']
        lab.M['cables'] = [k for k in lab.M['cables'] if r not in (k['a'], k['b'])]
    lab.dirty = True
    lab.rebuild()


seen = set()
for level in (1, 2, 3):
    for seed in ('A1', 'B2', 'C3'):
        for att in [a for a in ATTACKS if a.level <= level]:
            lab = Lab()
            bt = BlueTeam(lab)
            bt.start(level, att.id, seed)
            assert lab.blind and bt.state == 'waiting' and not any(d.npc for d in lab.devs)
            run_to_attack(bt)
            assert any(d.npc for d in lab.devs), 'o NPC não apareceu'
            assert symptom(bt), f'{att.id} nível {level} semente {seed}: o sintoma não apareceu'
            assert not bt.contained(), f'{att.id}: já nasceu contido'
            for _ in range(3000):
                lab.step()                                # a simulação segue sem erro com o NPC ativo
            # derrubar um AP oficial não é contenção
            ap = lab.by_id(bt.ctx['aps'][0])
            ap.on = False; lab.dirty = True; lab.rebuild()
            assert not bt.service_ok() and not bt.contained()
            ap.on = True; lab.dirty = True; lab.rebuild()
            # diagnóstico errado custa pontos, certo vale; a contenção fecha a rodada
            wrong = next(o for o, _ in bt.options() if o != att.id)
            assert bt.answer(wrong) is False and bt.wrong == 1
            assert bt.answer(att.id) is True and bt.state == 'active'
            fix(bt)
            assert bt.contained(), f'{att.id}: a correção certa não conteve'
            bt.update()
            assert bt.state == 'done', f'{att.id}: a rodada não fechou'
            r = bt.result
            assert r['diag'] == 25 and r['contain'] == 35 and r['collateral'] == 0 and 0 <= r['total'] <= 100, r
            seen.add(att.id)
assert seen == {a.id for a in ATTACKS}, seen

# ---- o visitante realmente chega ao Servidor pelo AP ligado no switch, e deixa de chegar depois da correção ----
def ping(bt, a, b):
    p = bt.lab.send_pdu(a, b)
    for _ in range(300_000):
        bt.lab.step()
        if p.status not in ('Em andamento', 'Chegou, voltando'):
            break
    return p.status

lab = Lab(); bt = BlueTeam(lab); bt.start(2, 'wired', 'P1'); run_to_attack(bt)
assert ping(bt, bt.ctx['visitor'], bt.ctx['server']) == 'Sucesso'
fix(bt)
assert ping(bt, bt.ctx['visitor'], bt.ctx['server']) != 'Sucesso'

# ---- sem diagnóstico a rodada não fecha sozinha; dicas custam; desistir zera ----
lab = Lab(); bt = BlueTeam(lab); bt.start(2, 'deauth', 'Z9'); run_to_attack(bt)
fix(bt); bt.update()
assert bt.state == 'active' and bt.contained()
assert [bt.hint() is not None for _ in range(3)] == [True] * 3 and bt.hint() is None
bt.answer('deauth'); assert bt.state == 'done'
r = bt.result
assert r['hints'] == 3 and r['penalty'] == 15 and r['harden'] == 10 and r['total'] == min(100, 35 + 35 + r['speed'] + 10 - 15), r
lab = Lab(); bt = BlueTeam(lab); bt.start(1, 'hog', 'Z8'); run_to_attack(bt)
bt.give_up(); assert bt.state == 'done' and bt.result['total'] == 0 and bt.result['gave_up']

# ---- dano colateral: apagar aparelho legítimo desconta ----
lab = Lab(); bt = BlueTeam(lab); bt.start(1, 'twin_open', 'Z7'); run_to_attack(bt)
lab.delete('dev', bt.ctx['clients'][0]); fix(bt); bt.answer('twin_open'); bt.update()
assert bt.state == 'done' and bt.result['collateral'] == 1 and bt.result['penalty'] == 10

# ---- a rede não entrega a resposta: nada se chama "falso" e o inventário não lista o atacante ----
lab = Lab(); bt = BlueTeam(lab); bt.start(3, 'combo', 'Z6'); run_to_attack(bt)
inv = ' '.join(t for _, t in bt.ctx['inventory'])
for d in lab.devs:
    if d.npc:
        assert d.name not in inv and 'falso' not in d.name.lower() and 'atac' not in d.name.lower(), d.name
for _ in range(110_000):                      # passa de 102,4 ms: o deauth se repete
    lab.step()
txt = ' '.join(e.get('why', '') for e in lab.S.log)
assert 'falso' not in txt.lower() and 'forjou' not in txt.lower() and 'atacante' not in txt.lower(), txt[:300]
assert any(e['kind'] == 'DEAUTH' for e in lab.S.log) and any(e['kind'] == 'ROAM' for e in lab.S.log)
bt.stop(); assert not lab.blind
print('blue team: tudo certo')
