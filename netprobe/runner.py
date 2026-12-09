"""Executa os testes em sequência, avisando o progresso, e monta o relatório."""
import datetime
import platform
import threading

from . import dns, latency, route, speed, sysinfo, wifi
from .analyze import analyze

DNS_NAMES = ['example.com', 'wikipedia.org', 'cloudflare.com']
INTERNET_HOSTS = ['1.1.1.1', '8.8.8.8']
TCP_TARGETS = [('1.1.1.1', 443), ('example.com', 443)]
PUBLIC_DNS = ['1.1.1.1', '8.8.8.8']

STEPS = [
    ('iface', 'Placa de rede'), ('wifi', 'Wi‑Fi e vizinhança'), ('gateway', 'Latência até o roteador'), ('internet', 'Latência até a internet'),
    ('tcp', 'Conexões TCP'), ('dns', 'DNS'), ('trace', 'Caminho até a internet'), ('speed', 'Velocidade de download'),
]


def run_all(progress=None, with_speed=True, cancel=None, ping_count=10, quick=False):
    """`progress(chave, estado, dados)`: estado = 'start' | 'sample' | 'done'. Devolve o relatório (dict).

    `quick=True` lê só placa, Wi‑Fi e latência até o roteador (para importar a rede no simulador sem esperar).
    """
    cancel = cancel or threading.Event()
    cb = progress or (lambda *a: None)
    rep = dict(when=datetime.datetime.now().isoformat(timespec='seconds'), os=f'{platform.system()} {platform.release()}',
               iface=None, wifi=None, ping={}, tcp=[], dns=None, trace=None, speed=None, errors={})

    def step(key, fn):
        if cancel.is_set():
            return None
        cb(key, 'start', None)
        try:
            r = fn()
        except Exception as e:  # um teste com defeito não derruba os outros
            rep['errors'][key] = f'{type(e).__name__}: {e}'
            r = None
        cb(key, 'done', r)
        return r

    iface = step('iface', sysinfo.active_interface)
    rep['iface'] = iface
    if not iface:
        rep['findings'] = analyze(rep)
        return rep
    if iface['kind'] == 'wifi':
        def w():
            link, nets = wifi.read(iface['name'])
            if link:
                link['neighbors'] = nets
            return link
        rep['wifi'] = step('wifi', w)
    gw = iface.get('gateway')
    if gw:
        rep['ping']['gateway'] = step('gateway', lambda: latency.ping(gw, 4 if quick else ping_count, lambda i, ms: cb('gateway', 'sample', ms), cancel))
    if quick:
        rep['findings'] = analyze(rep)
        rep['cancelled'] = cancel.is_set()
        return rep
    inet = []
    for host in INTERNET_HOSTS[:1]:
        inet.append(step('internet', lambda h=host: latency.ping(h, ping_count, lambda i, ms: cb('internet', 'sample', ms), cancel)))
    rep['ping']['internet'] = inet
    rep['tcp'] = [r for r in (step('tcp', lambda: [latency.tcp_connect(h, p, 4, cancel=cancel) for h, p in TCP_TARGETS]) or [])]

    def d():
        servers = list(dict.fromkeys(iface.get('dns') or [])) or []
        servers = [s for s in servers if ':' not in s][:3]
        res = dict(servers=[dns.test_server(s, DNS_NAMES) for s in servers],
                   public=[dns.test_server(s, DNS_NAMES) for s in PUBLIC_DNS if s not in servers], system=dns.system_resolve(DNS_NAMES))
        return res
    rep['dns'] = step('dns', d)
    rep['trace'] = step('trace', lambda: route.trace(INTERNET_HOSTS[0]))
    if with_speed:
        rep['speed'] = step('speed', lambda: speed.download(on_progress=lambda m: cb('speed', 'sample', m), cancel=cancel))
    rep['findings'] = analyze(rep)
    rep['cancelled'] = cancel.is_set()
    return rep
