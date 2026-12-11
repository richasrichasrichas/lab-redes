"""Painéis só de leitura (Diagnóstico, Estatísticas, Eventos, PDUs), gerados como HTML."""
from html import escape as esc

from labredes.constants import ED, FILLS, MATS, NOISE, PD, WIRED_US
from labredes.model import is_ap, is_bt, is_client
from labredes.util import clamp, dBm, fmt

from .helpers import dev_color
from .theme import C

TAG = {'DATA': '#b77d00', 'ACK': None, 'RTS': '#7b4dff', 'CTS': '#7b4dff', 'DROP': None, 'ROAM': None, 'PDU': '#e05a00',
       'FIO': None, 'ROGUE': '#8b0000', 'DEAUTH': '#8b0000', 'BT': '#1593c4'}


def _tagcol(kind):
    if kind == 'NOISE':
        return C.red
    return {'ACK': C.green, 'DROP': C.red, 'ROAM': C.blue, 'FIO': C.blue}.get(kind) or TAG.get(kind, C.mute)


def link(act, text):
    return f'<a href="{act}" style="color:{C.blue}; font-weight:600;">{esc(text)}</a>'


def diag_html(lab):
    if lab.blind:
        return ('<h3>Diagnóstico automático desligado</h3>'
                f'<p style="color:{C.mute};">No modo Blue Team a análise pronta fica escondida: é você quem investiga. '
                'Use o <b>Inventário</b> da janela do SOC, a aba <b>Eventos</b> (trocas de AP, desconexões), as <b>Estatísticas</b> '
                'por aparelho, o mapa de calor e as propriedades de cada aparelho. Dicas custam pontos.</p>')
    col = {'bad': C.red, 'warn': C.amber, 'ok': C.green}
    items = ''.join(f'<p style="margin:0 0 10px 0;"><span style="color:{col[k]};">▌</span><b>{esc(t)}</b><br>{esc(x)}</p>' for k, t, x in lab.DIAG)
    return f'<h3>Diagnóstico da rede</h3><p style="color:{C.mute};">Atualiza sozinho quando você muda a planta.</p>{items}'


def stats_html(lab):
    S = lab.S
    el = max(1, S.t - S.t0stat)
    radios = [d for d in lab.devs if is_client(d) or is_ap(d)]
    rows, tot = '', 0.0
    for d in radios:
        s = lab.st(d.id).stat
        mbps = s['bytes'] * 8 / el
        tot += mbps
        rows += (f'<tr><td><span style="color:{dev_color(lab, d)};">●</span> {esc(d.name)}</td><td align=right>{fmt(mbps, 2)}</td><td align=right>{s["att"]}</td>'
                 f'<td align=right>{fmt(s["ok"] / s["att"] * 100) + "%" if s["att"] else "—"}</td><td align=right>{s["coll"]}</td><td align=right>{s["drop"]}</td><td align=right>{len(lab.st(d.id).q)}</td></tr>')
    bt = ''
    for d in [d for d in lab.devs if is_bt(d)]:
        s = lab.st(d.id).stat
        bt += (f'<tr><td><span style="color:{dev_color(lab, d)};">●</span> {esc(d.name)}</td><td align=right>—</td><td align=right>{s["att"]}</td>'
               f'<td align=right>{fmt(s["ok"] / s["att"] * 100) + "%" if s["att"] else "—"}</td><td align=right>{s["coll"]}</td><td align=right>—</td><td align=right>—</td></tr>')
    ch = ''
    for k, c in S.ch.items():
        band, fc = k.split(':')
        chn = (int(fc) - 5000) / 5 if band == '5' else (int(fc) - 2407) / 5
        busy = c['busy'] + (S.t - c['s'] if c['n'] > 0 else 0)
        coll = c['coll'] + (S.t - c['cs'] if c['n'] > 1 else 0)
        pct = clamp(busy / el * 100, 0, 100)
        ch += (f'<p style="margin:6px 0 0 0;"><b>Canal {fmt(chn)} · {"5" if band == "5" else "2,4"} GHz</b> — {fmt(busy / el * 100)}% ocupado · {fmt(coll / el * 100)}% sobreposto</p>'
               f'<table width=100% cellspacing=0 cellpadding=0><tr><td width="{max(1, int(pct))}%" bgcolor="{C.amber}" height=9></td><td bgcolor="{C.line}" height=9></td></tr></table>')
    return (f'<h3>Estatísticas</h3><p style="color:{C.mute};">Desde {fmt(S.t0stat / 1000, 1)} ms · janela de {fmt(el / 1000, 1)} ms de simulação. Vazão conta só dados entregues com ACK.</p>'
            f'<table width=100% cellspacing=0 cellpadding=3><tr><th align=left>Aparelho</th><th>Mbps</th><th>Envios</th><th>Sucesso</th><th>Colisões</th><th>Descartes</th><th>Fila</th></tr>'
            f'{rows}<tr><td><b>Total Wi‑Fi</b></td><td align=right><b>{fmt(tot, 2)}</b></td><td colspan=5></td></tr>{bt}</table>'
            + (f'<p style="color:{C.mute};">Nas linhas do Bluetooth, "Envios" são pacotes e "Colisões" são pacotes perdidos (reenviados no salto seguinte).</p>' if bt else '')
            + f'<h4>Tempo de ar por canal</h4>{ch or "<p>Nenhuma transmissão ainda.</p>"}'
            + f'<p style="color:{C.mute};">"Sobreposto" é o tempo com dois ou mais quadros no mesmo canal ao mesmo tempo.</p>'
            + f'<p>{link("act:zero", "Zerar estatísticas")} · {link("act:ff", "Avançar 1 s de simulação")}</p>')


LOG_FILTERS = [('all', 'Tudo'), ('bad', 'Falhas'), ('DATA', 'DATA'), ('ACK', 'ACK'), ('RTS', 'RTS'), ('CTS', 'CTS'),
               ('pdu', 'Pings'), ('ROAM', 'Roaming'), ('sec', 'Segurança'), ('BT', 'Bluetooth')]


def _match(e, f):
    if f == 'all':
        return True
    if f == 'bad':
        return not e['ok']
    if f == 'pdu':
        return e['kind'] == 'PDU' or e.get('pdu')
    if f == 'sec':
        return e['kind'] in ('ROGUE', 'DEAUTH')
    return e['kind'] == f


def log_html(lab, f):
    rows = ''
    n = 0
    for e in lab.S.log:
        if not _match(e, f):
            continue
        s = lab.by_id(e['src']).name if lab.by_id(e['src']) else '?'
        d = ''
        if e.get('dst') is not None:
            d = lab.by_id(e['dst']).name if lab.by_id(e['dst']) else '?'
        rate = f'<br><small>{e["rate"]} Mbps</small>' if e.get('rate') and e['kind'] != 'PDU' else ''
        res = f'<b style="color:{C.green if e["ok"] else C.red};">{"OK" if e["ok"] else "falhou"}</b>' + (f'<br>{esc(e["why"])}' if e.get('why') else '')
        rows += (f'<tr><td>{fmt(e["t"] / 1000, 3)}</td><td><span style="background-color:{_tagcol(e["kind"])}; color:#fff;">&nbsp;{e["kind"]}&nbsp;</span></td>'
                 f'<td>{esc(s)}{" → " + esc(d) if d else ""}{rate}</td><td>{res}</td></tr>')
        n += 1
        if n >= 150:
            break
    flt = ' · '.join(f'<b>{t}</b>' if v == f else link('lf:' + v, t) for v, t in LOG_FILTERS)
    return (f'<h3>Lista de eventos</h3><p style="color:{C.mute};">Como a lista do modo Simulação do Packet Tracer: cada quadro que terminou, do mais novo para o mais antigo. Tempo em ms de simulação.</p>'
            f'<p>{flt}</p><table width=100% cellspacing=0 cellpadding=3><tr><th align=left>ms</th><th align=left>Tipo</th><th align=left>De → para</th><th align=left>Resultado</th></tr>'
            f'{rows or "<tr><td colspan=4>Nada ainda.</td></tr>"}</table>')


def pdu_html(lab):
    rows = ''
    for p in lab.S.pdus:
        bad = p.status.startswith('Falhou') or p.caught
        colr = C.green if p.status == 'Sucesso' else C.red if bad else C.ink
        s, d = lab.by_id(p.src), lab.by_id(p.dst)
        rows += (f'<tr><td style="color:{colr};">{esc(p.status)}</td><td>{esc(s.name if s else "?")}</td><td>{esc(d.name if d else "?")}</td>'
                 f'<td>{fmt(p.rtt / 1000, 2) + " ms" if p.rtt else "—"}</td></tr>')
    return (f'<h3>PDUs (pings)</h3><p>Escolha a ferramenta <b>PDU</b> na barra, clique na origem e depois no destino. O ping atravessa o ar disputando o canal com o CSMA/CA e segue pelos cabos até o destino, que responde.</p>'
            f'<table width=100% cellspacing=0 cellpadding=3><tr><th align=left>Status</th><th align=left>Origem</th><th align=left>Destino</th><th align=left>Ida e volta</th></tr>'
            f'{rows or "<tr><td colspan=4>Nenhum ping ainda.</td></tr>"}</table>'
            f'<p style="color:{C.mute};">No cabo, o atraso real seria de poucos microssegundos; aqui cada trecho de cabo leva {WIRED_US} µs para o envelope ficar visível.</p>'
            f'<p>{link("act:clrpdu", "Limpar lista")}</p>')


def env_html():
    rows = ''.join(f'<tr><td><span style="color:{m["col"]};">■</span> {m["name"]}</td><td>{m["l24"]} dB</td><td>{m["l5"]} dB</td></tr>' for m in MATS.values())
    frows = ''.join(f'<tr><td>{f["name"]}</td><td>+{f["l24"]:g} dB</td><td>+{f["l5"]:g} dB</td></tr>' for k, f in FILLS.items() if k != 'none')
    return (f'<p style="color:{C.mute};">Perda = 20·log(f) − 27,55 + 10·n·log(d) + paredes. Ruído de fundo {dBm(NOISE)} em 20 MHz. Detecção de preâmbulo a {dBm(PD)}; detecção de energia a {dBm(ED)}.</p>'
            f'<h4>Paredes (perda por travessia)</h4><table cellspacing=0 cellpadding=3><tr><th align=left>Material</th><th>2,4 GHz</th><th>5 GHz</th></tr>{rows}</table>'
            f'<h4>Enchimento do miolo (soma à perda do material)</h4><table cellspacing=0 cellpadding=3><tr><th align=left>Enchimento</th><th>2,4 GHz</th><th>5 GHz</th></tr>{frows}</table>'
            f'<p style="color:{C.mute};">Valores típicos de medições; paredes reais variam bastante. Lãs e placas quase não atenuam o Wi‑Fi; só folha de alumínio reflete.</p>')
