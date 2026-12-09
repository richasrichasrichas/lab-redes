"""Rede de escritório aleatória usada nas rodadas de Blue Team."""
import math

W, H = 60, 36
NAMES = ['Ana', 'Bruno', 'Carla', 'Diego', 'Elisa', 'Fábio', 'Gabi', 'Hugo', 'Iara', 'João', 'Kátia', 'Léo']
ROOMS = [('Recepção', 0, 20), ('Sala A', 20, 40), ('Sala B', 40, 60)]
LEVELS = {  # nível -> (APs corporativos, clientes, clientes convidados)
    1: (2, 4, 2),
    2: (3, 7, 3),
    3: (3, 11, 4),
}
CORP, GUEST = 'Empresa', 'Convidados'


def clamp_xy(x, y):
    return round(min(W - 2, max(2, x)) * 2) / 2, round(min(H - 2, max(2, y)) * 2) / 2


def near(x, y, dist, ang):
    return clamp_xy(x + math.cos(ang) * dist, y + math.sin(ang) * dist)


def build_office(lab, rng, level):
    """Monta a rede legítima em `lab` e devolve o contexto: ids legítimos e o inventário autorizado."""
    n_ap, n_cl, n_guest = LEVELS[level]
    ctx = dict(aps=[], clients=[], guest_ap=None, guest_clients=[], infra=[], level=level, inventory=[])
    inv = ctx['inventory']

    net = lab.add_dev('cloud', 54, 5, name='Internet')
    rt = lab.add_dev('router', 46, 5, name='Roteador')
    sw = lab.add_dev('switch', 36, 5, name='Switch')
    sv = lab.add_dev('server', 26, 5, name='Servidor')
    for a, b in [(net, rt), (rt, sw), (sw, sv)]:
        lab.add_cable(a.id, b.id)
    ctx['infra'] = [net.id, rt.id, sw.id, sv.id]
    ctx['switch'], ctx['server'] = sw.id, sv.id
    inv += [('Infraestrutura', n) for n in ('Internet', 'Roteador', 'Switch', 'Servidor')]

    for x in (20, 40):
        lab.add_wall(x, 10, x, 20, 'brick')
        lab.add_wall(x, 25, x, 36, 'brick')

    rooms = ROOMS if n_ap == 3 else [ROOMS[0], ROOMS[2]]
    chans = [1, 6, 11] if n_ap == 3 else [1, 11]
    ap_names = ['AP-Recepção', 'AP-Sala-A', 'AP-Sala-B'] if n_ap == 3 else ['AP-Recepção', 'AP-Sala-B']
    for (room, x0, x1), ch, nm in zip(rooms, chans, ap_names):
        ap = lab.add_dev('ap', (x0 + x1) / 2, 19, name=nm, ch=ch, ssid=CORP, sec='wpa2', pmf=False)
        lab.add_cable(sw.id, ap.id)
        ctx['aps'].append(ap.id)
        inv.append(('Pontos de acesso', f'{nm} — rede “{CORP}”, 2,4 GHz canal {ch}, WPA2, ligado ao Switch'))
    g = lab.add_dev('ap', 8, 31, name='AP-Convidados', band='5', ch=36, ssid=GUEST, sec='open')
    lab.add_cable(sw.id, g.id)
    ctx['guest_ap'] = g.id
    inv.append(('Pontos de acesso', f'AP-Convidados — rede “{GUEST}”, 5 GHz canal 36, aberta, ligado ao Switch'))

    pool = list(NAMES)
    rng.shuffle(pool)
    for i in range(n_cl):
        room, x0, x1 = rooms[i % len(rooms)]
        x, y = clamp_xy(rng.uniform(x0 + 3, x1 - 3), rng.uniform(13, 33))
        kind = 'laptop' if i % 3 != 2 else 'phone'
        who = pool[i % len(pool)]
        c = lab.add_dev(kind, x, y, name=('NB-' if kind == 'laptop' else 'Cel-') + who, ssid=CORP, load=rng.choice(['light', 'mid']), dir='both')
        ctx['clients'].append(c.id)
        inv.append(('Aparelhos da equipe', f'{c.name} — {room}, rede “{CORP}”'))
    for i in range(n_guest):
        x, y = clamp_xy(rng.uniform(3, 17), rng.uniform(26, 34))
        c = lab.add_dev('phone', x, y, name=f'Cel-Visita-{i + 1}', ssid=GUEST, load='light', dir='both')
        ctx['guest_clients'].append(c.id)
        inv.append(('Aparelhos de convidados', f'{c.name} — Recepção, rede “{GUEST}”'))
    return ctx
