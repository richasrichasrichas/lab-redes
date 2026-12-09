"""Transforma as medições em um diagnóstico: lista de (nível, título, explicação), como a aba Diagnóstico."""
import math

from .sysinfo import is_cgnat, is_private

CH5_CANDIDATES = [36, 40, 44, 48, 149, 153, 157, 161]
OVERLAP24 = {0: 1.0, 1: 0.7, 2: 0.4, 3: 0.2, 4: 0.05}


def fmt(v, d=0):
    if v is None:
        return '—'
    return f'{v:.{d}f}'.replace('.', ',')


def mw(dbm):
    return 10 ** (dbm / 10)


def channel_load(neighbors, band, own_bssid=None):
    """Carga de cada canal (mW somados dos vizinhos que o atingem). Menor é melhor."""
    load = {}
    chans = range(1, 14) if band == '2.4' else sorted({n['channel'] for n in neighbors if n['band'] == band} | set(CH5_CANDIDATES))
    for c in chans:
        tot = 0.0
        for n in neighbors:
            if n['band'] != band or n['bssid'] == own_bssid:
                continue
            w = OVERLAP24.get(abs(n['channel'] - c), 0.0) if band == '2.4' else (1.0 if n['channel'] == c else 0.0)
            tot += w * mw(n['signal_dbm'])
        load[c] = tot
    return load


def best_channel(neighbors, band, own_bssid=None):
    load = channel_load(neighbors, band, own_bssid)
    cands = [1, 6, 11] if band == '2.4' else [c for c in CH5_CANDIDATES if c in load]
    return min(cands, key=lambda c: load[c]) if cands else None


def _signal(f, link):
    s = link.get('signal_dbm')
    if s is None:
        return
    if s >= -60:
        f.append(('ok', f'Sinal forte ({fmt(s)} dBm)', 'O notebook está bem perto do AP ou com pouca coisa no caminho. É o suficiente para as taxas mais altas.'))
    elif s >= -70:
        f.append(('ok', f'Sinal bom ({fmt(s)} dBm)', 'Dá para usar com folga. Perto de −70 dBm a taxa começa a cair.'))
    elif s >= -80:
        f.append(('warn', f'Sinal fraco ({fmt(s)} dBm)', 'A SNR fica baixa e o aparelho usa modulações lentas; cada quadro ocupa o ar por mais tempo e atrasa quem divide o canal. Aproxime-se do AP, reduza paredes no caminho ou use 5 GHz com um AP mais perto.'))
    else:
        f.append(('bad', f'Sinal muito fraco ({fmt(s)} dBm)', 'Perto do limite de associação (−88 dBm). Espere quedas, retransmissões e latência alta.'))
    r = min(x for x in (link.get('rx_mbps'), link.get('tx_mbps')) if x) if (link.get('rx_mbps') or link.get('tx_mbps')) else None
    if r is not None and r < 50:
        f.append(('warn', f'Taxa de enlace baixa ({fmt(r)} Mbps)', 'É a taxa negociada com o AP, não a velocidade da internet. Taxa baixa costuma vir de sinal fraco, interferência ou de um aparelho/AP antigo.'))


def _security(f, link):
    sec = (link.get('security') or '').upper()
    if not sec:
        return
    if sec in ('--', 'ABERTA', 'OPEN') or 'NENHUM' in sec or sec == 'NONE':
        f.append(('bad', 'Rede aberta, sem senha', 'Qualquer pessoa por perto lê o que não estiver cifrado e pode se passar pela rede. Em rede aberta use VPN e HTTPS.'))
    elif 'WEP' in sec:
        f.append(('bad', 'WEP é quebrável em minutos', 'Troque para WPA2 ou WPA3 no roteador.'))
    elif 'WPA3' in sec or 'SAE' in sec:
        f.append(('ok', 'Segurança moderna (WPA3)', 'Handshake SAE e PMF obrigatório protegem contra deauth forjado.'))
    elif 'WPA1' in sec and 'WPA2' not in sec:
        f.append(('bad', 'WPA original (TKIP)', 'Tem falhas conhecidas. Use WPA2‑AES ou WPA3.'))
    elif 'WPA2' in sec:
        f.append(('ok', 'Segurança WPA2', 'Adequada para uso doméstico com senha forte. Com WPA3 você ganharia PMF obrigatório.'))


def _channels(f, link, nets):
    band, ch, own = link.get('band'), link.get('channel'), link.get('bssid')
    if not nets or band not in ('2.4', '5') or not ch:
        return
    same = [n for n in nets if n['band'] == band and n['bssid'] != own and n['channel'] == ch and n['signal_dbm'] >= -80]
    if band == '2.4':
        near = [n for n in nets if n['band'] == band and n['bssid'] != own and 0 < abs(n['channel'] - ch) < 5 and n['signal_dbm'] >= -80]
    else:
        near = []
    rec = best_channel(nets, band, own)
    load = channel_load(nets, band, own)
    if len(same) >= 3:
        f.append(('warn', f'Canal {ch} disputado por {len(same)} redes', f'Elas se escutam e dividem o mesmo tempo de ar (CSMA/CA): é como uma única rede com vários donos. Canal menos usado agora: {rec}.'))
    elif same:
        f.append(('warn', f'{len(same)} rede{"s" if len(same) > 1 else ""} no mesmo canal ({ch})', 'Os APs esperam a vez uns dos outros. Pouco grave com poucos aparelhos, mas piora no horário de pico.'))
    if near:
        f.append(('bad' if band == '2.4' else 'warn', f'Sobreposição parcial com {len(near)} rede{"s" if len(near) > 1 else ""}', f'Canais vizinhos no 2,4 GHz se cruzam e o preâmbulo do outro não é reconhecido, então não esperam a vez e se atrapalham. Isso costuma ser pior que dividir o mesmo canal. Use 1, 6 ou 11.'))
    if rec and rec != ch and load.get(rec, 0) * 2 < load.get(ch, 0):
        db = lambda v: 'abaixo de −95 dBm' if v < mw(-95) else f'{fmt(10 * math.log10(v))} dBm'
        f.append(('warn', f'Canal {rec} está bem mais livre', f'Mudar o AP do canal {ch} para o {rec} reduz a interferência somada das vizinhas de {db(load[ch])} para {db(load[rec])}.'))
    elif not same and not near:
        f.append(('ok', f'Canal {ch} sem concorrência forte', 'Nenhuma rede vizinha próxima o bastante para disputar o ar com você neste canal.'))
    if band == '2.4':
        better = [n for n in nets if n['band'] == '5' and n['ssid'] == link.get('ssid') and n['signal_dbm'] >= -72]
        if better:
            f.append(('warn', 'Conectado em 2,4 GHz, mas há 5 GHz da mesma rede', f'O 5 GHz de “{link.get("ssid")}” chega com {fmt(max(n["signal_dbm"] for n in better))} dBm e tem mais canais livres e menos interferência (micro‑ondas, Bluetooth). Prefira ele se a distância permitir.'))
    twins = [n for n in nets if n['ssid'] == link.get('ssid') and n['bssid'] != own and n['band'] == band]
    if twins:
        top = max(twins, key=lambda n: n['signal_dbm'])
        if top['signal_dbm'] - (link.get('signal_dbm') or -100) >= 8:
            f.append(('warn', 'Há um AP da mesma rede bem mais forte', f'{top["bssid"]} chega com {fmt(top["signal_dbm"])} dBm, {fmt(top["signal_dbm"] - link["signal_dbm"])} dB acima do atual. O aparelho só troca (roaming) quando a diferença passa da histerese; desconectar e reconectar força a troca.'))


def _lat(f, label, st, lan):
    if not st:
        return
    if st['received'] == 0:
        f.append(('bad', f'{label}: sem resposta', 'Nenhum pacote voltou. Pode ser queda, bloqueio de ICMP ou o destino fora do ar.'))
        return
    loss, avg, jit = st['loss_pct'], st['avg'], st['jitter'] or 0
    if loss >= 5:
        f.append(('bad', f'{label}: perda de {fmt(loss)}%', 'Pacotes se perdendo já bastam para travar chamadas e jogos. Em Wi‑Fi, vem de sinal fraco, interferência ou colisões.'))
    elif loss > 0:
        f.append(('warn', f'{label}: perda de {fmt(loss)}%', 'Alguns pacotes se perderam. Repita o teste: se persistir, olhe sinal e canal.'))
    lim_w, lim_b = (10, 30) if lan else (60, 150)
    if avg >= lim_b:
        f.append(('bad', f'{label}: latência alta ({fmt(avg)} ms)', 'Muito acima do normal para este trecho.'))
    elif avg >= lim_w:
        f.append(('warn', f'{label}: latência elevada ({fmt(avg)} ms)', 'Acima do esperado para este trecho.'))
    if jit >= (10 if lan else 25):
        f.append(('warn', f'{label}: jitter alto ({fmt(jit, 1)} ms)', 'A variação do atraso prejudica voz e vídeo mais do que a média. No Wi‑Fi, costuma indicar disputa pelo canal ou interferência.'))
    if loss == 0 and avg < lim_w and jit < (10 if lan else 25):
        f.append(('ok', f'{label}: {fmt(avg, 1)} ms, sem perdas', f'Jitter de {fmt(jit, 1)} ms.'))


def _dns(f, d):
    if not d:
        return
    servers = d.get('servers', [])
    working = [s for s in servers if s['avg'] is not None]
    for s in servers:
        if s['avg'] is None:
            f.append(('bad', f'DNS {s["server"]} não responde', f'{s.get("error") or "sem resposta"}. Se for o único configurado, nada resolve nomes e a internet parece “fora”.'))
    if not servers:
        f.append(('warn', 'Nenhum servidor DNS encontrado', 'Sem DNS os endereços por nome não abrem.'))
    if working:
        best = min(working, key=lambda s: s['avg'])
        cfg = working[0]
        if cfg['avg'] >= 100:
            f.append(('warn', f'DNS lento ({fmt(cfg["avg"])} ms em {cfg["server"]})', f'Cada site novo começa com essa espera. {best["server"]} respondeu em {fmt(best["avg"])} ms; trocar de DNS pode ajudar.' if best is not cfg else 'Considere um DNS público mais próximo.'))
        else:
            f.append(('ok', f'DNS responde bem ({fmt(cfg["avg"])} ms)', f'Servidor {cfg["server"]}.'))


def _trace(f, t, iface):
    if not t or not t.get('hops'):
        return
    hops = t['hops']
    # NAT duplo/CGNAT só contam logo no começo da rota; 10.x no meio é o backbone do provedor
    lead = []
    for h in hops:
        if h['ip'] and (is_private(h['ip']) or is_cgnat(h['ip'])):
            lead.append(h)
        else:
            break
    cg = [h for h in hops[:4] if h['ip'] and is_cgnat(h['ip'])]
    if cg:
        f.append(('warn', 'Seu provedor usa CGNAT (100.64.0.0/10)', 'Vários clientes dividem um IP público: não dá para abrir portas de entrada (servidor, jogos P2P) sem pedir IP público ao provedor.'))
    elif len(lead) >= 2:
        f.append(('warn', 'Possível NAT duplo', f'Dois saltos privados seguidos no começo da rota ({lead[0]["ip"]} → {lead[1]["ip"]}): há dois roteadores fazendo NAT, comum com roteador atrás do modem do provedor. Pode atrapalhar jogos e redirecionamento de portas; ponha o modem em modo bridge.'))
    first = hops[0]
    if first['rtt'] is not None and first['rtt'] > 20:
        f.append(('warn', f'Primeiro salto lento ({fmt(first["rtt"])} ms)', 'O gargalo está entre você e o roteador, isto é, no Wi‑Fi ou no cabo, e não na internet.'))
    jumps = [(hops[i]['rtt'] - hops[i - 1]['rtt'], hops[i]) for i in range(1, len(hops)) if hops[i]['rtt'] is not None and hops[i - 1]['rtt'] is not None]
    if jumps:
        d, h = max(jumps, key=lambda x: x[0])
        if d >= 40:
            f.append(('warn', f'Salto de {fmt(d)} ms no hop {h["n"]}', f'A latência sobe de repente em {h["ip"]}: é ali que o caminho muda (ex.: saída do provedor ou enlace longo).'))


def _speed(f, sp, link):
    if not sp:
        return
    if sp.get('error') or not sp.get('mbps'):
        f.append(('warn', 'Teste de velocidade falhou', sp.get('error') or 'sem dados'))
        return
    m = sp['mbps']
    lvl = 'bad' if m < 5 else 'warn' if m < 25 else 'ok'
    text = f'Baixou {sp["bytes"] / 1e6:.1f} MB em {sp["seconds"]:.1f} s.'
    phy = min(x for x in (link or {}).get('rx_mbps') or (0,)) if link and link.get('rx_mbps') else None
    if phy and m < phy * 0.2:
        text += f' O enlace Wi‑Fi negociou {fmt(phy)} Mbps; em Wi‑Fi o aproveitamento real fica em ~50–60% dessa taxa, então o limite parece estar além do Wi‑Fi (plano, provedor ou servidor).'
    f.append((lvl, f'Download de {fmt(m, 1)} Mbps', text))


def analyze(rep):
    """Lista de (nível, título, texto); nível em 'bad' | 'warn' | 'ok'."""
    f = []
    iface = rep.get('iface')
    if not iface:
        return [('bad', 'Nenhuma placa de rede ativa', 'O computador não tem conexão com rota padrão. Conecte‑se a uma rede (Wi‑Fi ou cabo) e repita o teste.')]
    if not iface.get('ipv4'):
        f.append(('bad', f'{iface["name"]} sem endereço IPv4', 'A placa está ligada mas não recebeu IP (DHCP falhou?).'))
    elif any(a.startswith('169.254.') for a in iface['ipv4']):
        f.append(('bad', 'Endereço 169.254.x.x (APIPA)', 'O DHCP não respondeu e o sistema se autoconfigurou. Verifique o roteador.'))
    if not iface.get('gateway'):
        f.append(('bad', 'Sem gateway padrão', 'Sem rota para fora da rede local.'))
    if iface['kind'] == 'ethernet' and iface.get('speed_mbps') and iface['speed_mbps'] < 1000:
        f.append(('warn', f'Cabo negociou {iface["speed_mbps"]} Mbps', 'Em redes atuais o normal é 1 Gbps. Cabo ruim, conector danificado ou porta antiga podem forçar a velocidade para baixo.'))
    link = rep.get('wifi')
    if link:
        _signal(f, link)
        _security(f, link)
        _channels(f, link, link.get('neighbors') or [])
    p = rep.get('ping') or {}
    _lat(f, 'Gateway', p.get('gateway'), True)
    gw, net = p.get('gateway'), [x for x in p.get('internet', []) if x]
    for st in net:
        _lat(f, st.get('host', 'Internet'), st, False)
    if gw and net and gw['received'] and all(x['received'] == 0 for x in net):
        f.append(('bad', 'O roteador responde, a internet não', 'O problema está depois do seu roteador: modem, provedor ou o próprio acesso. Reiniciar o modem costuma ajudar; senão, ligue para o provedor.'))
    elif gw and gw['received'] == 0 and net and any(x['received'] for x in net):
        f.append(('warn', 'Gateway não responde ao ping, mas a internet sim', 'O roteador provavelmente bloqueia ICMP. Não é defeito.'))
    for t in rep.get('tcp') or []:
        if t['received'] == 0:
            f.append(('warn', f'TCP {t["host"]}:{t["port"]} sem conexão', t.get('error') or 'bloqueado ou fora do ar'))
    _dns(f, rep.get('dns'))
    _trace(f, rep.get('trace'), iface)
    _speed(f, rep.get('speed'), link)
    if not any(x[0] != 'ok' for x in f):
        f.append(('ok', 'Nenhum problema encontrado', 'Placa, enlace, latência, DNS e rota estão dentro do esperado.'))
    order = {'bad': 0, 'warn': 1, 'ok': 2}
    return sorted(f, key=lambda x: order[x[0]])
