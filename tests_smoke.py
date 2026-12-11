"""Teste de fumaça sem interface: roda todos os cenários e confere invariantes."""
import random
import time

from labredes import SCEN, Lab

random.seed(7)
for key, (_title, _tip, build) in SCEN.items():
    L = Lab()
    L.load(build)
    t0 = time.perf_counter()
    for _ in range(200_000):
        L.step()
    dt = time.perf_counter() - t0
    st = {d.name: L.st(d.id).stat for d in L.devs if d.id in L.S.st}
    att = sum(s['att'] for s in st.values())
    ok = sum(s['ok'] for s in st.values())
    print(f'{key:8s} {200_000/dt/1000:6.0f} kµs/s  tx={att:5d} ok={ok:5d}  diag={len(L.DIAG)}')
    L.heat_rgba('rssi'); L.heat_rgba('sinr'); L.heat_rgba('cell'); L.heat_rgba('rate')
    L.probe(10, 10)

# ping pela rede completa
L = Lab(); L.load(SCEN['rede'][2])
phone = next(d for d in L.devs if d.name == 'Celular'); srv = next(d for d in L.devs if d.name == 'Servidor')
p = L.send_pdu(phone.id, srv.id)
for _ in range(300_000):
    L.step()
print('ping:', p.status, p.rtt)
assert p.status == 'Sucesso'

# rogue: liga AP falso, celular troca
L = Lab(); L.load(SCEN['rogue'][2])
rg = next(d for d in L.devs if d.name == 'AP falso'); rg.on = True; L.rebuild()
print('assoc rogue:', [(L.by_id(c).name, L.by_id(a).name) for c, a in L.ASSOC.items()])

# viagem no tempo
L = Lab(); L.load(SCEN['muitos'][2])
for _ in range(50):
    for _ in range(3000): L.step()
    L.take_snap()
n = len(L.SNAPS); L.step_back(); L.step_back(); t_back = L.S.t
L.step_fwd(); print('snaps', n, 'back t', t_back, 'fwd t', L.S.t)

# movimento
L = Lab(); L.load(SCEN['movel'][2]); L.move_screen = False
for _ in range(2_000_000): L.step()
w = next(d for d in L.devs if d.kind == 'walker'); print('walker', round(w.x,1), round(w.y,1), 'roams', sum(1 for e in L.S.log if e['kind']=='ROAM'))

# persistência
import json

L2 = Lab(); L2.load(data=json.loads(json.dumps(L.to_json()))); print('json ok', len(L2.devs))
