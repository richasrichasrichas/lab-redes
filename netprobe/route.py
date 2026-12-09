"""Caminho até um destino (traceroute/tracert/tracepath): quantos saltos e onde a latência sobe."""
import re

from .proc import IS_WIN, run, which

_IP = re.compile(r'\b(\d{1,3}(?:\.\d{1,3}){3})\b')
_MS = re.compile(r'([<]?)\s*([\d]+(?:[.,]\d+)?)\s*ms')


def parse(text):
    hops = []
    for line in text.splitlines():
        m = re.match(r'^\s*(\d+)\??:?\s+(.*)$', line)
        if not m:
            continue
        n, rest = int(m.group(1)), m.group(2)
        rest_noheader = re.sub(r'^\[LOCALHOST\].*', '', rest)
        ips = _IP.findall(rest_noheader)
        rtts = [0.5 if lt else float(v.replace(',', '.')) for lt, v in _MS.findall(rest_noheader)]
        if n < 1 or (not ips and not rtts and '*' not in rest and 'timed out' not in rest.lower() and 'pmtu' not in rest):
            continue
        if 'pmtu' in rest and not ips:
            continue
        hops.append(dict(n=n, ip=ips[0] if ips else None, rtt=min(rtts) if rtts else None, timeout=not ips))
    # tracepath repete saltos; fica o primeiro de cada número
    seen, out = set(), []
    for h in hops:
        if h['n'] not in seen:
            seen.add(h['n'])
            out.append(h)
    return out


def trace(host, max_hops=12):
    if IS_WIN:
        cmd = ['tracert', '-d', '-h', str(max_hops), '-w', '1000', host]
    elif which('traceroute'):
        cmd = ['traceroute', '-n', '-w', '1', '-q', '1', '-m', str(max_hops), host]
    elif which('tracepath'):
        cmd = ['tracepath', '-n', '-m', str(max_hops), host]
    else:
        return dict(host=host, hops=[], error='traceroute não instalado')
    _, out = run(cmd, timeout=max_hops * 2 + 15)
    hops = parse(out)
    return dict(host=host, hops=hops, error=None if hops else 'sem resposta dos roteadores')
