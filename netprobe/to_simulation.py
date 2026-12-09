"""Leva a situação da rede medida para o sandbox do simulador (Wi-Fi com vizinhos, ou cabo)."""
import math
from html import escape as esc

from .analyze import fmt

# mesmos parâmetros do modelo do simulador (labredes): AP de 20 dBm, expoente n = 3
AP_TXP, N_EXP = 20, 3.0
COMPUTER, INTERNET = 'Este computador', 'Internet'


def distance_for(rssi, freq):
    """Distância (m) em que o modelo do simulador daria `rssi`, sem paredes."""
    pl = AP_TXP - rssi
    d = 10 ** ((pl - (20 * math.log10(freq) - 27.55)) / (10 * N_EXP))
    return max(2.0, min(26.0, d))


def _sec(link):
    s = (link.get('security') or '').upper()
    if s in ('', '--', 'ABERTA', 'OPEN', 'NONE'):
        return 'open'
    return 'wpa3' if 'WPA3' in s else 'wpa2'


def _wifi_builder(link, max_neighbors):
    nets = [n for n in link.get('neighbors', []) if n['bssid'] != link.get('bssid') and n['band'] in ('2.4', '5') and n.get('freq')]
    nets.sort(key=lambda n: -n['signal_dbm'])
    nets = nets[:max_neighbors]

    def builder(L):
        cx, cy = 30, 18
        ssid = link.get('ssid') or 'Rede'
        L.add_dev('laptop', cx, cy, name=COMPUTER, ssid=ssid, load='light', dir='both')
        d = distance_for(link['signal_dbm'], link['freq'])
        ax = round(max(4, cx - d) * 2) / 2
        ap = L.add_dev('wrouter', ax, cy, name='Roteador (AP atual)', ssid=ssid, band=link['band'], ch=int(link['channel']), sec=_sec(link))
        net = L.add_dev('cloud', ax, 5, name=INTERNET)
        L.add_cable(ap.id, net.id)
        for k, n in enumerate(nets):
            ang = math.radians(35 + k * 60)
            dn = distance_for(n['signal_dbm'], n['freq'])
            x, y = cx + math.cos(ang) * dn, cy + math.sin(ang) * dn
            x, y = min(58, max(2, round(x * 2) / 2)), min(34, max(2, round(y * 2) / 2))
            name = n['ssid'] or f'Oculta {k + 1}'
            L.add_dev('ap', x, y, name=f'Vizinha {k + 1}', ssid=name, band=n['band'], ch=int(n['channel']))
            L.add_dev('phone', min(58, x + 2), y, name=f'Cliente de {name[:12]}', ssid=name, load='mid', dir='both')
    return builder


def _wired_builder():
    def builder(L):
        pc = L.add_dev('pc', 14, 18, name=COMPUTER)
        r = L.add_dev('router', 30, 18, name='Roteador')
        net = L.add_dev('cloud', 46, 18, name=INTERNET)
        L.add_cable(pc.id, r.id)
        L.add_cable(r.id, net.id)
    return builder


def build(rep, max_neighbors=5):
    """Função `builder(lab)` para `Lab.load`, ou None se o relatório não tem rede para levar.

    O atributo `builder.ping` = (origem, destino) diz qual ping disparar depois de carregar.
    """
    link, iface = rep.get('wifi'), rep.get('iface')
    if link and link.get('freq') and link.get('channel') and link.get('signal_dbm') is not None:
        b = _wifi_builder(link, max_neighbors)
    elif iface and iface.get('kind') == 'ethernet':
        b = _wired_builder()
    else:
        return None
    b.ping = (COMPUTER, INTERNET)
    return b


def describe(rep):
    """Texto (HTML) da dica do sandbox com a situação medida."""
    link, iface = rep.get('wifi'), rep.get('iface') or {}
    p = rep.get('ping') or {}
    gw = p.get('gateway')
    net = next((x for x in p.get('internet', []) if x), None)
    parts = []
    if link and link.get('freq'):
        n = len(link.get('neighbors', []))
        parts.append(f'<b>Sua rede medida.</b> “{esc(link.get("ssid") or "?")}” no canal {link["channel"]} ({"5" if link["band"] == "5" else "2,4"} GHz), '
                     f'sinal {fmt(link["signal_dbm"])} dBm, com {n} rede{"s" if n != 1 else ""} vizinha{"s" if n != 1 else ""} (as 5 mais fortes estão na planta).')
    else:
        parts.append(f'<b>Sua rede medida.</b> Cabo Ethernet em {esc(iface.get("name") or "?")}' + (f' a {iface["speed_mbps"]} Mbps' if iface.get('speed_mbps') else '') + '.')
    lat = []
    if gw and gw.get('avg') is not None:
        lat.append(f'roteador {fmt(gw["avg"], 1)} ms (perda {fmt(gw["loss_pct"])}%)')
    if net and net.get('avg') is not None:
        lat.append(f'internet {fmt(net["avg"], 1)} ms (perda {fmt(net["loss_pct"])}%)')
    if lat:
        parts.append('Latência: ' + ', '.join(lat) + '.')
    issues = [f[1] for f in rep.get('findings', []) if f[0] != 'ok'][:3]
    if issues:
        parts.append('Para investigar: ' + '; '.join(esc(i) for i in issues) + '.')
    parts.append('Distâncias estimadas pelo sinal medido. O ping já saiu deste computador para a internet: mude canais, potências e paredes e veja o efeito.')
    return ' '.join(parts)
