"""Wi-Fi: enlace atual (sinal, canal, taxa) e redes vizinhas, no Linux (iw/nmcli) e no Windows (netsh)."""
import re
import unicodedata

from .proc import IS_WIN, run, which


def channel_of(freq):
    """(banda, canal) a partir da frequência em MHz."""
    f = float(freq)
    if 2400 <= f < 2500:
        return '2.4', 14 if f >= 2484 else round((f - 2407) / 5)
    if 5925 <= f < 7125:
        return '6', round((f - 5950) / 5)
    if 5000 <= f < 5925:
        return '5', round((f - 5000) / 5)
    return '?', 0


def freq_of(band, ch):
    return {'2.4': 2407 + 5 * ch if ch < 14 else 2484, '5': 5000 + 5 * ch, '6': 5950 + 5 * ch}.get(band, 0)


def pct_to_dbm(pct):
    """O NetworkManager e o Windows mostram qualidade 0–100; 2×(dBm+100) é a relação usada por eles."""
    return pct / 2 - 100


def split_terse(line):
    """Divide uma linha `nmcli -t` respeitando `\\:` (dois-pontos dentro do valor)."""
    out, cur, esc = [], '', False
    for ch in line:
        if esc:
            cur += ch
            esc = False
        elif ch == '\\':
            esc = True
        elif ch == ':':
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return out


def _norm(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower().strip()


# ---------- Linux ----------
def parse_iw_link(text):
    """Saída de `iw dev X link`. Devolve None se não estiver conectado."""
    if 'Not connected' in text or 'Connected to' not in text:
        return None
    d = {}
    m = re.search(r'Connected to ([0-9a-f:]{17})', text, re.I)
    d['bssid'] = m.group(1).lower() if m else None
    for key, rx in [('ssid', r'SSID:\s*(.*)'), ('freq', r'freq:\s*([\d.]+)'), ('signal_dbm', r'signal:\s*(-?\d+)')]:
        m = re.search(rx, text)
        if m:
            d[key] = m.group(1).strip()
    for key, rx in [('rx_mbps', r'rx bitrate:\s*([\d.]+)'), ('tx_mbps', r'tx bitrate:\s*([\d.]+)')]:
        m = re.search(rx, text)
        d[key] = float(m.group(1)) if m else None
    m = re.search(r'rx bitrate:.*?(\d+)MHz', text) or re.search(r'tx bitrate:.*?(\d+)MHz', text)
    d['width_mhz'] = int(m.group(1)) if m else 20
    m = re.search(r'(HE|VHT|EHT)-MCS', text)
    d['standard'] = {'HE': 'Wi‑Fi 6 (802.11ax)', 'VHT': 'Wi‑Fi 5 (802.11ac)', 'EHT': 'Wi‑Fi 7 (802.11be)'}.get(m.group(1)) if m else ('Wi‑Fi 4 (802.11n)' if 'MCS' in text else None)
    if 'freq' in d:
        d['band'], d['channel'] = channel_of(d['freq'])
        d['freq'] = float(d['freq'])
    if 'signal_dbm' in d:
        d['signal_dbm'] = int(d['signal_dbm'])
    return d


def parse_nmcli_list(text):
    """Saída de `nmcli -t -f ACTIVE,SSID,BSSID,CHAN,FREQ,SIGNAL,SECURITY dev wifi list`."""
    nets = []
    for line in text.splitlines():
        f = split_terse(line)
        if len(f) < 7:
            continue
        active, ssid, bssid, chan, freq, sig, sec = f[:7]
        try:
            fr = float(freq.split()[0])
            pct = int(sig)
        except (ValueError, IndexError):
            continue
        band, ch = channel_of(fr)
        nets.append(dict(active=active.lower() in ('yes', 'sim', 'oui', 'si', 'ja'), ssid=ssid, bssid=bssid.lower(), channel=int(chan) if chan.isdigit() else ch, freq=fr,
                         band=band, signal_pct=pct, signal_dbm=pct_to_dbm(pct), security=sec or 'Aberta'))
    return nets


def _linux_link(iface):
    link = None
    if which('iw'):
        _, out = run(['iw', 'dev', iface, 'link'])
        link = parse_iw_link(out)
    nets = []
    if which('nmcli'):
        _, out = run(['nmcli', '-t', '-f', 'ACTIVE,SSID,BSSID,CHAN,FREQ,SIGNAL,SECURITY', 'dev', 'wifi', 'list', 'ifname', iface, '--rescan', 'auto'], timeout=20)
        nets = parse_nmcli_list(out)
    act = next((n for n in nets if n['active']), None)
    if link is None and act:
        link = dict(bssid=act['bssid'], ssid=act['ssid'], freq=act['freq'], band=act['band'], channel=act['channel'], signal_dbm=act['signal_dbm'],
                    rx_mbps=None, tx_mbps=None, width_mhz=20, standard=None)
    if link is not None:
        link['security'] = act['security'] if act else None
    return link, nets


# ---------- Windows ----------
def _kv(line):
    k, sep, v = line.partition(':')
    return (_norm(k), v.strip()) if sep else (None, None)


def parse_netsh_interfaces(text):
    """`netsh wlan show interfaces` em inglês ou português."""
    d = {}
    for line in text.splitlines():
        k, v = _kv(line)
        if not k:
            continue
        if k == 'ssid':
            d['ssid'] = v
        elif k == 'bssid':
            d['bssid'] = v.lower()
        elif k in ('channel', 'canal'):
            d['channel'] = int(v) if v.isdigit() else None
        elif k in ('signal', 'sinal'):
            d['signal_pct'] = int(v.rstrip('%') or 0)
        elif k.startswith('receive rate') or k.startswith('taxa de recep'):
            d['rx_mbps'] = float(v.replace(',', '.')) if v else None
        elif k.startswith('transmit rate') or k.startswith('taxa de transm'):
            d['tx_mbps'] = float(v.replace(',', '.')) if v else None
        elif k.startswith('authentication') or k.startswith('autentic'):
            d['security'] = v
        elif k.startswith('radio type') or k.startswith('tipo de radio'):
            d['radio'] = v
        elif k in ('state', 'estado'):
            d['state'] = v.lower()
    if not d.get('ssid') or d.get('state', 'connected') not in ('connected', 'conectado', ''):
        if not d.get('ssid'):
            return None
    ch = d.get('channel') or 0
    d['band'] = '2.4' if 0 < ch <= 14 else '5'
    d['freq'] = float(freq_of(d['band'], ch)) if ch else None
    d['signal_dbm'] = pct_to_dbm(d['signal_pct']) if 'signal_pct' in d else None
    d['width_mhz'] = 20
    d['standard'] = {'802.11ax': 'Wi‑Fi 6 (802.11ax)', '802.11ac': 'Wi‑Fi 5 (802.11ac)', '802.11n': 'Wi‑Fi 4 (802.11n)'}.get((d.get('radio') or '').split()[0] if d.get('radio') else '', d.get('radio'))
    return d


def parse_netsh_networks(text):
    """`netsh wlan show networks mode=bssid`: um item por BSSID."""
    nets, ssid, sec, cur = [], '', '', None
    for line in text.splitlines():
        k, v = _kv(line)
        if not k:
            continue
        if re.match(r'^ssid \d+$', k):
            ssid, sec, cur = v, '', None
        elif k.startswith('authentication') or k.startswith('autentic'):
            sec = v
        elif re.match(r'^bssid \d+$', k):
            cur = dict(active=False, ssid=ssid, bssid=v.lower(), channel=None, band='?', freq=None, signal_pct=0, signal_dbm=-100, security=sec)
            nets.append(cur)
        elif cur is not None and k in ('signal', 'sinal'):
            cur['signal_pct'] = int(v.rstrip('%') or 0)
            cur['signal_dbm'] = pct_to_dbm(cur['signal_pct'])
        elif cur is not None and k in ('channel', 'canal') and v.isdigit():
            cur['channel'] = int(v)
            cur['band'] = '2.4' if int(v) <= 14 else '5'
            cur['freq'] = float(freq_of(cur['band'], int(v)))
    return [n for n in nets if n['channel']]


def _windows_link(iface):
    _, out = run(['netsh', 'wlan', 'show', 'interfaces'])
    link = parse_netsh_interfaces(out)
    _, out = run(['netsh', 'wlan', 'show', 'networks', 'mode=bssid'], timeout=20)
    nets = parse_netsh_networks(out)
    if link:
        for n in nets:
            if n['bssid'] == link.get('bssid'):
                n['active'] = True
    return link, nets


def read(iface):
    """(enlace atual ou None, lista de redes vizinhas) para a placa Wi-Fi `iface`."""
    return _windows_link(iface) if IS_WIN else _linux_link(iface)
