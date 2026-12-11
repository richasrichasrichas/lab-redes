"""Placa de rede ativa: nome, tipo, endereços, gateway e servidores DNS."""
import json
import os
import re

from .proc import IS_WIN, run, which

PRIVATE = re.compile(r'^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.)')


def is_private(ip):
    return bool(PRIVATE.match(ip or ''))


def is_cgnat(ip):
    m = re.match(r'^100\.(\d+)\.', ip or '')
    return bool(m and 64 <= int(m.group(1)) <= 127)


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def _linux_dns(iface):
    servers = []
    try:
        with open('/etc/resolv.conf') as f:
            servers = re.findall(r'^nameserver\s+(\S+)', f.read(), re.M)
    except OSError:
        pass
    if (not servers or all(s.startswith('127.') for s in servers)) and which('resolvectl'):
        _, out = run(['resolvectl', 'dns', iface])
        real = re.findall(r'\b(\d+\.\d+\.\d+\.\d+)\b', out)
        if real:
            servers = real
    return servers


def _linux():
    _, out = run(['ip', '-j', 'addr', 'show'])
    _, rout = run(['ip', '-j', 'route', 'show', 'default'])
    try:
        links, routes = json.loads(out), json.loads(rout)
    except ValueError:
        return []
    default = {r.get('dev'): r for r in routes}
    res = []
    for niv in links:
        n = niv['ifname']
        if n == 'lo' or not os.path.exists(f'/sys/class/net/{n}/device'):
            continue  # só placas físicas
        wifi = os.path.isdir(f'/sys/class/net/{n}/wireless')
        speed = _read(f'/sys/class/net/{n}/speed')
        r = default.get(n)
        res.append(dict(
            name=n, kind='wifi' if wifi else 'ethernet', up=niv.get('operstate') == 'UP', mac=niv.get('address'), mtu=niv.get('mtu'),
            ipv4=[f"{a['local']}/{a['prefixlen']}" for a in niv.get('addr_info', []) if a.get('family') == 'inet'],
            speed_mbps=int(speed) if speed and speed.lstrip('-').isdigit() and int(speed) > 0 else None,
            gateway=r.get('gateway') if r else None, is_default=bool(r), dns=_linux_dns(n) if r else []))
    return res


def _windows():
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
              "$a=Get-NetAdapter -Physical | ForEach-Object { $c=Get-NetIPConfiguration -InterfaceIndex $_.ifIndex;"
              "[pscustomobject]@{name=$_.Name;desc=$_.InterfaceDescription;status=[string]$_.Status;speed=$_.LinkSpeed;mac=$_.MacAddress;"
              "media=[string]$_.PhysicalMediaType;ipv4=@($c.IPv4Address.IPAddress);prefix=@($c.IPv4Address.PrefixLength);"
              "gateway=@($c.IPv4DefaultGateway.NextHop);dns=@($c.DNSServer.ServerAddresses)} };"
              "ConvertTo-Json -InputObject @($a) -Compress")
    _, out = run(['powershell', '-NoProfile', '-NonInteractive', '-Command', script], timeout=25, encoding='utf-8')
    try:
        items = json.loads(out)
    except ValueError:
        return []
    res = []
    for a in items:
        text = f"{a.get('name', '')} {a.get('desc', '')} {a.get('media', '')}".lower()
        wifi = any(k in text for k in ('wi-fi', 'wifi', 'wireless', '802.11', 'wlan'))
        gw = [g for g in (a.get('gateway') or []) if g and g != '0.0.0.0']
        speed = None
        m = re.match(r'([\d.]+)\s*([GM])bps', a.get('speed') or '', re.I)
        if m:
            speed = int(float(m.group(1)) * (1000 if m.group(2).upper() == 'G' else 1))
        ips = a.get('ipv4') or []
        ips = ips if isinstance(ips, list) else [ips]
        pre = a.get('prefix') or []
        pre = pre if isinstance(pre, list) else [pre]
        res.append(dict(name=a.get('name'), kind='wifi' if wifi else 'ethernet', up=a.get('status') == 'Up',
                        mac=(a.get('mac') or '').replace('-', ':').lower(), mtu=None,
                        ipv4=[f'{ip}/{pre[i] if i < len(pre) else 24}' for i, ip in enumerate(ips)], speed_mbps=speed,
                        gateway=gw[0] if gw else None, is_default=bool(gw), dns=list(a.get('dns') or [])))
    return res


def interfaces():
    """Placas físicas do computador."""
    return _windows() if IS_WIN else _linux()


def active_interface():
    """A placa que carrega a rota padrão (por onde sai a internet), ou None."""
    ifs = interfaces()
    for i in ifs:
        if i['is_default'] and i['up']:
            return i
    return next((i for i in ifs if i['up'] and i['ipv4']), None)
