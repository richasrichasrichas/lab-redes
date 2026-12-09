"""Latência, jitter e perda: ping do sistema (ICMP) e tempo de conexão TCP."""
import re
import socket
import time

from .proc import IS_WIN, stream

_TIME = re.compile(r'(?:time|tempo|zeit|temps|tiempo)\s*([=<])\s*([\d.,]+)\s*ms', re.I)
_ANY = re.compile(r'([=<])\s*([\d.,]+)\s*ms')


def parse_reply(line):
    """Tempo em ms de uma linha de resposta de ping (inglês, português...), ou None."""
    if 'ttl' not in line.lower():
        return None
    m = _TIME.search(line) or _ANY.search(line)
    if not m:
        return None
    v = float(m.group(2).replace(',', '.'))
    return 0.5 if m.group(1) == '<' else v  # "tempo<1ms" no Windows


def summarize(samples, sent):
    """Estatísticas de uma lista de tempos (ms) com `sent` pacotes enviados."""
    got = len(samples)
    st = dict(sent=sent, received=got, loss_pct=100.0 * (sent - got) / sent if sent else 100.0,
              min=None, avg=None, max=None, jitter=None, samples=list(samples))
    if got:
        st.update(min=min(samples), avg=sum(samples) / got, max=max(samples))
        st['jitter'] = sum(abs(a - b) for a, b in zip(samples, samples[1:])) / (got - 1) if got > 1 else 0.0
    return st


def ping(host, count=10, on_sample=None, cancel=None):
    """Ping de `count` pacotes. `on_sample(i, ms_ou_None)` é chamado a cada resposta."""
    if IS_WIN:
        cmd = ['ping', '-n', str(count), '-w', '2000', host]
    else:
        cmd = ['ping', '-n', '-c', str(count), '-i', '0.25', '-W', '2', host]
    samples = []
    for line in stream(cmd, timeout=count * 2.6 + 6, cancel=cancel):
        ms = parse_reply(line)
        if ms is not None:
            samples.append(ms)
            if on_sample:
                on_sample(len(samples), ms)
    st = summarize(samples, count)
    st['host'] = host
    return st


def tcp_connect(host, port=443, count=5, timeout=3.0, cancel=None):
    """Tempo de abertura de conexão TCP (funciona mesmo quando o ICMP é bloqueado)."""
    samples, err = [], None
    for _ in range(count):
        if cancel is not None and cancel.is_set():
            break
        t0 = time.perf_counter()
        try:
            with socket.create_connection((host, port), timeout=timeout):
                samples.append((time.perf_counter() - t0) * 1000)
        except OSError as e:
            err = e.strerror or str(e)
        time.sleep(0.1)
    st = summarize(samples, count)
    st.update(host=host, port=port, error=None if samples else err)
    return st
