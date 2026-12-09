"""Testes dos analisadores de saída (sem rede): Linux, Windows em inglês e em português."""
import socket
import threading

from netprobe import analyze, channel_load
from netprobe import dns, latency, route, wifi
from netprobe.analyze import best_channel
from netprobe.sysinfo import is_cgnat, is_private
from netprobe.to_simulation import build, distance_for

IW = """Connected to 30:e1:f1:69:f6:27 (on wlp0s20f3)
\tSSID: Back to the Future
\tfreq: 5785.0
\tsignal: -52 dBm
\trx bitrate: 866.7 MBit/s VHT-MCS 9 80MHz short GI VHT-NSS 2
\ttx bitrate: 433.3 MBit/s VHT-MCS 4 80MHz short GI VHT-NSS 2
"""
l = wifi.parse_iw_link(IW)
assert (l['ssid'], l['channel'], l['band'], l['signal_dbm'], l['width_mhz']) == ('Back to the Future', 157, '5', -52, 80), l
assert 'Wi‑Fi 5' in l['standard'] and l['rx_mbps'] == 866.7
assert wifi.parse_iw_link('Not connected.') is None

NM = r"""yes:Back to the Future:30\:E1\:F1\:69\:F6\:27:157:5785 MHz:80:WPA2
no:Café\: Wi-Fi:66\:88\:C7\:C9\:11\:AE:6:2437 MHz:67:WPA1 WPA2
no::6C\:D8\:19\:FF\:BD\:EC:1:2412 MHz:40:"""
# ordem do comando: ACTIVE,SSID,BSSID,CHAN,FREQ,SIGNAL,SECURITY
n = wifi.parse_nmcli_list(NM)
assert len(n) == 3 and n[0]['active'] and n[0]['bssid'] == '30:e1:f1:69:f6:27' and n[1]['ssid'] == 'Café: Wi-Fi'
assert n[2]['security'] == 'Aberta' and n[0]['signal_dbm'] == -60

NETSH_EN = """    Name                   : Wi-Fi
    State                  : connected
    SSID                   : Casa
    BSSID                  : aa:bb:cc:dd:ee:ff
    Radio type             : 802.11ac
    Authentication         : WPA2-Personal
    Channel                : 36
    Receive rate (Mbps)    : 866.7
    Transmit rate (Mbps)   : 650
    Signal                 : 90%"""
NETSH_PT = NETSH_EN.replace('Name ', 'Nome ').replace('State ', 'Estado ').replace('connected', 'conectado').replace('Radio type', 'Tipo de rádio').replace(
    'Authentication', 'Autenticação').replace('Channel', 'Canal').replace('Receive rate (Mbps)', 'Taxa de recepção (Mbps)').replace(
    'Transmit rate (Mbps)', 'Taxa de transmissão (Mbps)').replace('Signal', 'Sinal')
for txt in (NETSH_EN, NETSH_PT):
    w = wifi.parse_netsh_interfaces(txt)
    assert (w['ssid'], w['channel'], w['band'], w['signal_dbm'], w['rx_mbps']) == ('Casa', 36, '5', -55.0, 866.7), w
assert wifi.parse_netsh_interfaces('There is 1 interface on the system:\n    Name : Wi-Fi\n    State : disconnected') is None

NETSH_NETS = """SSID 1 : Casa
    Network type            : Infrastructure
    Authentication          : WPA2-Personal
    BSSID 1                 : aa:bb:cc:dd:ee:ff
         Signal             : 90%
         Channel            : 36
    BSSID 2                 : aa:bb:cc:dd:ee:01
         Signal             : 50%
         Channel            : 6
SSID 2 : Vizinho
    Authentication          : Open
    BSSID 1                 : 11:22:33:44:55:66
         Signal             : 70%
         Channel            : 1"""
nn = wifi.parse_netsh_networks(NETSH_NETS)
assert [(x['ssid'], x['channel'], x['band']) for x in nn] == [('Casa', 36, '5'), ('Casa', 6, '2.4'), ('Vizinho', 1, '2.4')]

# ping
assert latency.parse_reply('64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=23.4 ms') == 23.4
assert latency.parse_reply('Resposta de 8.8.8.8: bytes=32 tempo=14ms TTL=117') == 14.0
assert latency.parse_reply('Reply from 8.8.8.8: bytes=32 time<1ms TTL=64') == 0.5
assert latency.parse_reply('rtt min/avg/max/mdev = 1.0/2.0/3.0/0.5 ms') is None
st = latency.summarize([10, 12, 11, 30], 5)
assert st['received'] == 4 and st['loss_pct'] == 20.0 and st['min'] == 10 and abs(st['jitter'] - (2 + 1 + 19) / 3) < 1e-9

# traceroute (Linux, Windows en/pt, tracepath)
assert [(h['n'], h['ip']) for h in route.parse(" 1  192.168.0.1  1.2 ms\n 2  * \n 3  10.0.0.1  9.8 ms\n")] == [(1, '192.168.0.1'), (2, None), (3, '10.0.0.1')]
WT = """Rastreando a rota para one.one.one.one [1.1.1.1]
com no máximo 12 saltos:

  1    <1 ms    <1 ms    <1 ms  192.168.0.1
  2     *        *        *     Esgotado o tempo limite do pedido.
  3    12 ms    11 ms    13 ms  1.1.1.1"""
h = route.parse(WT)
assert [(x['n'], x['ip'], x['rtt']) for x in h] == [(1, '192.168.0.1', 0.5), (2, None, None), (3, '1.1.1.1', 11.0)], h
TP = " 1?: [LOCALHOST]                      pmtu 1500\n 1:  172.16.65.1                         3.4ms\n 2:  10.1.1.1                           12.1ms\n"
assert [x['ip'] for x in route.parse(TP)] == ['172.16.65.1', '10.1.1.1']

# DNS contra um servidor falso local
def fake(sock):
    data, addr = sock.recvfrom(512)
    q = data[:12]
    resp = data[:2] + b'\x81\x80' + data[4:6] + b'\x00\x01\x00\x00\x00\x00' + data[12:] + b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04\x01\x02\x03\x04'
    sock.sendto(resp, addr)
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('127.0.0.1', 0))
port = s.getsockname()[1]
threading.Thread(target=fake, args=(s,), daemon=True).start()
orig = dns.socket.socket
# o módulo usa a porta 53: trocamos por um wrapper que redireciona para a porta do servidor falso
class Redirect:
    def __init__(self, *a): self.s = orig(*a)
    def __enter__(self): return self
    def __exit__(self, *a): self.s.close()
    def settimeout(self, t): self.s.settimeout(t)
    def sendto(self, d, addr): return self.s.sendto(d, (addr[0], port))
    def recvfrom(self, n): return self.s.recvfrom(n)
dns.socket.socket = Redirect
r = dns.query('127.0.0.1', 'example.com')
dns.socket.socket = orig
assert r['error'] is None and r['answers'] == 1 and r['rcode'] == 0 and r['ms'] is not None, r
assert dns.parse_response(b'\x00' * 5, 1) is None

# rede
assert is_private('192.168.1.1') and is_private('172.20.0.1') and not is_private('172.15.0.1') and not is_private('8.8.8.8')
assert is_cgnat('100.64.0.1') and not is_cgnat('100.128.0.1')

# análise
nets = [dict(active=True, ssid='Casa', bssid='a', channel=6, band='2.4', signal_dbm=-50, freq=2437.0, security='WPA2')]
nets += [dict(active=False, ssid=f'V{i}', bssid=f'b{i}', channel=6, band='2.4', signal_dbm=-60, freq=2437.0, security='WPA2') for i in range(3)]
nets += [dict(active=False, ssid='V9', bssid='c', channel=11, band='2.4', signal_dbm=-80, freq=2462.0, security='WPA2')]
assert best_channel(nets, '2.4', 'a') == 1, best_channel(nets, '2.4', 'a')
assert channel_load(nets, '2.4', 'a')[6] > channel_load(nets, '2.4', 'a')[1]
link = dict(ssid='Casa', bssid='a', band='2.4', channel=6, freq=2437.0, signal_dbm=-76, rx_mbps=20, tx_mbps=20, security='--', neighbors=nets)
iface = dict(name='wlan0', kind='wifi', ipv4=['192.168.0.9/24'], gateway='192.168.0.1', dns=['8.8.8.8'])
good = dict(latency.summarize([2, 2, 3], 3), host='1.1.1.1')
bad = latency.summarize([80, 200, 20], 10)
rep = dict(iface=iface, wifi=link, ping=dict(gateway=bad, internet=[good]), tcp=[], dns=dict(servers=[dict(server='8.8.8.8', avg=None, error='sem resposta', ok=0, total=3, results=[])], public=[], system={}), trace=None, speed=None)
titles = ' | '.join(f[1] for f in analyze(rep))
for needle in ('Sinal fraco', 'Rede aberta', 'Canal 6 disputado por 3 redes', 'Gateway: perda de 70%', 'DNS 8.8.8.8 não responde', 'Taxa de enlace baixa'):
    assert needle in titles, (needle, titles)
assert analyze(dict(iface=None))[0][0] == 'bad'

# ponte para a simulação
b = build(dict(wifi=link))
from labredes import Lab
L = Lab(); L.load(b)
assert any(d.name == 'Este computador' for d in L.devs) and sum(1 for d in L.devs if d.kind in ('ap', 'wrouter')) == 5, [d.name for d in L.devs]
assert build(dict(wifi=None)) is None
assert 2 <= distance_for(-50, 2437) < distance_for(-80, 2437) <= 26
print('netprobe: tudo certo')

# ---- importação para o sandbox: Wi-Fi com topologia completa, cabo, JSON e ping combinado ----
import json
from netprobe.to_simulation import describe
rep_w = dict(iface=iface, wifi=link, ping=dict(gateway=good, internet=[good]), findings=analyze(dict(iface=iface, wifi=link, ping=dict(gateway=good, internet=[good]))))
rep_w = json.loads(json.dumps(rep_w))          # relatório salvo e relido de outro computador
b = build(rep_w)
assert b.ping == ('Este computador', 'Internet')
L = Lab(); L.load(b)
kinds = sorted(d.kind for d in L.devs)
assert 'cloud' in kinds and 'wrouter' in kinds and len(L.M['cables']) == 1, kinds
src = next(d for d in L.devs if d.name == 'Este computador'); dst = next(d for d in L.devs if d.name == 'Internet')
p = L.send_pdu(src.id, dst.id)
for _ in range(400_000):
    L.step()
assert p.status == 'Sucesso', p.status   # cliente -> ar -> roteador -> cabo -> internet
assert 'Sua rede medida' in describe(rep_w) and 'Back' not in describe(rep_w) and 'Casa' in describe(rep_w)

rep_c = dict(iface=dict(name='enp7s0', kind='ethernet', ipv4=['10.0.0.2/24'], gateway='10.0.0.1', speed_mbps=1000), wifi=None, ping={}, findings=[])
bc = build(rep_c)
L = Lab(); L.load(bc)
assert sorted(d.kind for d in L.devs) == ['cloud', 'pc', 'router'] and len(L.M['cables']) == 2
p = L.send_pdu(next(d.id for d in L.devs if d.kind == 'pc'), next(d.id for d in L.devs if d.kind == 'cloud'))
for _ in range(5000):
    L.step()
assert p.status == 'Sucesso', p.status
assert 'Cabo Ethernet' in describe(rep_c) and '1000 Mbps' in describe(rep_c)
assert build(dict(iface=None, wifi=None)) is None and build({}) is None
print('importação para o sandbox: tudo certo')
