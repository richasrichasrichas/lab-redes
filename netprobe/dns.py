"""DNS: consulta direta a cada servidor (UDP/53) e pelo resolvedor do sistema."""
import random
import socket
import struct
import time


def build_query(name, qid):
    qname = b''.join(bytes([len(p)]) + p.encode('idna') for p in name.rstrip('.').split('.')) + b'\0'
    return struct.pack('!HHHHHH', qid, 0x0100, 1, 0, 0, 0) + qname + struct.pack('!HH', 1, 1)


def parse_response(data, qid):
    """(rcode, nº de respostas) ou None se a resposta não é a esperada."""
    if len(data) < 12:
        return None
    rid, flags, _, an = struct.unpack('!HHHH', data[:8])
    if rid != qid or not flags & 0x8000:
        return None
    return flags & 0xF, an


def query(server, name, timeout=2.0):
    qid = random.randrange(1, 65535)
    res = dict(server=server, name=name, ms=None, rcode=None, answers=0, error=None)
    try:
        fam = socket.AF_INET6 if ':' in server else socket.AF_INET
        with socket.socket(fam, socket.SOCK_DGRAM) as s:
            s.settimeout(timeout)
            t0 = time.perf_counter()
            s.sendto(build_query(name, qid), (server, 53))
            data, _ = s.recvfrom(2048)
            res['ms'] = (time.perf_counter() - t0) * 1000
        r = parse_response(data, qid)
        if r is None:
            res['error'] = 'resposta inválida'
        else:
            res['rcode'], res['answers'] = r
            if r[0] != 0:
                res['error'] = {2: 'falha no servidor', 3: 'nome não existe', 5: 'recusado'}.get(r[0], f'código {r[0]}')
    except socket.timeout:
        res['error'] = 'sem resposta'
    except OSError as e:
        res['error'] = e.strerror or str(e)
    return res


def test_server(server, names, timeout=2.0):
    rs = [query(server, n, timeout) for n in names]
    ok = [r['ms'] for r in rs if r['ms'] is not None and not r['error']]
    return dict(server=server, results=rs, ok=len(ok), total=len(rs), avg=sum(ok) / len(ok) if ok else None,
                max=max(ok) if ok else None, error=next((r['error'] for r in rs if r['error']), None) if not ok else None)


def system_resolve(names):
    """Tempo do resolvedor do sistema (inclui cache; serve de referência)."""
    out = []
    for n in names:
        t0 = time.perf_counter()
        try:
            socket.getaddrinfo(n, 443, socket.AF_INET)
            out.append(dict(name=n, ms=(time.perf_counter() - t0) * 1000, error=None))
        except OSError as e:
            out.append(dict(name=n, ms=None, error=str(e)))
    ok = [r['ms'] for r in out if r['ms'] is not None]
    return dict(results=out, avg=sum(ok) / len(ok) if ok else None, ok=len(ok), total=len(out))
