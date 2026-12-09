"""Leva a rede medida para o simulador: o AP real, o notebook e os vizinhos ao redor."""
import math

# mesmos parâmetros do modelo do simulador (labredes): AP de 20 dBm, expoente n = 3
AP_TXP, N_EXP = 20, 3.0


def distance_for(rssi, freq):
    """Distância (m) em que o modelo do simulador daria `rssi`, sem paredes."""
    pl = AP_TXP - rssi
    d = 10 ** ((pl - (20 * math.log10(freq) - 27.55)) / (10 * N_EXP))
    return max(2.0, min(26.0, d))


def build(rep, max_neighbors=5):
    """Devolve uma função `builder(lab)` para `Lab.load`, ou None se não houver Wi‑Fi medido."""
    link = rep.get('wifi')
    if not link or not link.get('freq'):
        return None
    nets = [n for n in link.get('neighbors', []) if n['bssid'] != link.get('bssid') and n['band'] in ('2.4', '5') and n.get('freq')]
    nets.sort(key=lambda n: -n['signal_dbm'])
    nets = nets[:max_neighbors]
    sec = 'open' if (link.get('security') or '').upper() in ('', '--', 'ABERTA', 'OPEN', 'NONE') else 'wpa3' if 'WPA3' in (link['security'] or '').upper() else 'wpa2'

    def builder(L):
        cx, cy = 30, 18
        L.add_dev('laptop', cx, cy, name='Este computador', ssid=link['ssid'] or 'Rede', load='heavy', dir='both')
        d = distance_for(link['signal_dbm'], link['freq'])
        L.add_dev('ap', round(cx - d, 1), cy, name='AP atual', ssid=link['ssid'] or 'Rede', band=link['band'], ch=int(link['channel']), sec=sec)
        for k, n in enumerate(nets):
            ang = math.radians(35 + k * 60)
            dn = distance_for(n['signal_dbm'], n['freq'])
            ax, ay = cx + math.cos(ang) * dn, cy + math.sin(ang) * dn
            ax, ay = min(58, max(2, round(ax * 2) / 2)), min(34, max(2, round(ay * 2) / 2))
            name = n['ssid'] or f'Oculta {k + 1}'
            L.add_dev('ap', ax, ay, name=f'Vizinha {k + 1}', ssid=name, band=n['band'], ch=int(n['channel']))
            L.add_dev('phone', min(58, ax + 2), ay, name=f'Cliente de {name[:12]}', ssid=name, load='mid', dir='both')
    return builder
