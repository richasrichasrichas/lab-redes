"""Relatório da rede real, em HTML (para a janela) e em texto (para copiar/salvar)."""
from html import escape as esc

from netprobe import STEPS
from netprobe.analyze import fmt
from .theme import C

COL = lambda: {'bad': C.red, 'warn': C.amber, 'ok': C.green}


def _row(a, b):
    return f'<tr><td style="color:{C.mute};">{a}</td><td><b>{b}</b></td></tr>'


def _section(title, body):
    return f'<h3 style="margin-bottom:2px;">{title}</h3>{body}'


def progress_html(done, running):
    out = ''
    for key, name in STEPS:
        mark, col = ('✔', C.green) if key in done else ('▶', C.blue) if key == running else ('○', C.mute)
        out += f'<p style="margin:3px 0;"><span style="color:{col};">{mark}</span> {name}</p>'
    return f'<h3>Testando…</h3>{out}'


def _lat_row(label, s):
    if not s:
        return ''
    return (f'<tr><td>{esc(label)}</td><td align=right>{s["received"]}/{s["sent"]}</td><td align=right>{fmt(s["loss_pct"])}%</td>'
            f'<td align=right>{fmt(s["min"], 1)}</td><td align=right>{fmt(s["avg"], 1)}</td><td align=right>{fmt(s["max"], 1)}</td><td align=right>{fmt(s["jitter"], 1)}</td></tr>')


def report_html(rep):
    col = COL()
    f = ''.join(f'<p style="margin:0 0 9px 0;"><span style="color:{col[k]};">▌</span><b>{esc(t)}</b><br>{esc(x)}</p>' for k, t, x in rep.get('findings', []))
    h = _section('Diagnóstico', f)
    i = rep.get('iface')
    if i:
        h += _section('Placa de rede', '<table cellspacing=0 cellpadding=2>' + _row('Nome', f'{esc(i["name"])} ({"Wi‑Fi" if i["kind"] == "wifi" else "cabo Ethernet"})')
                      + _row('Endereço MAC', esc(i.get('mac') or '—')) + _row('IPv4', esc(', '.join(i['ipv4']) or '—')) + _row('Gateway', esc(i.get('gateway') or '—'))
                      + _row('DNS', esc(', '.join(i.get('dns') or []) or '—')) + (_row('Velocidade do cabo', f'{i["speed_mbps"]} Mbps') if i.get('speed_mbps') else '') + '</table>')
    w = rep.get('wifi')
    if w:
        nets = sorted(w.get('neighbors', []), key=lambda n: -n['signal_dbm'])[:10]
        rows = ''.join(f'<tr><td>{"<b>" if n["active"] else ""}{esc(n["ssid"] or "(oculta)")}{"</b> ◀" if n["active"] else ""}</td><td align=right>{n["channel"]}</td>'
                       f'<td align=right>{"5" if n["band"] == "5" else "2,4"}</td><td align=right>{fmt(n["signal_dbm"])}</td><td>{esc(n["security"])}</td></tr>' for n in nets)
        h += _section('Wi‑Fi', '<table cellspacing=0 cellpadding=2>' + _row('Rede', esc(w.get('ssid') or '—')) + _row('BSSID (AP)', esc(w.get('bssid') or '—'))
                      + _row('Banda · canal', f'{"5" if w.get("band") == "5" else "2,4"} GHz · {w.get("channel")} ({fmt(w.get("freq"))} MHz, {w.get("width_mhz")} MHz de largura)')
                      + _row('Padrão', esc(w.get('standard') or '—')) + _row('Sinal', f'{fmt(w.get("signal_dbm"))} dBm')
                      + _row('Taxa recebendo / enviando', f'{fmt(w.get("rx_mbps"))} / {fmt(w.get("tx_mbps"))} Mbps') + _row('Segurança', esc(w.get('security') or '—')) + '</table>'
                      + f'<p style="color:{C.mute};">Redes vizinhas ({len(w.get("neighbors", []))} encontradas, 10 mais fortes):</p>'
                      + f'<table width=100% cellspacing=0 cellpadding=2><tr><th align=left>Rede</th><th>Canal</th><th>GHz</th><th>dBm</th><th align=left>Segurança</th></tr>{rows}</table>')
    p = rep.get('ping') or {}
    rows = _lat_row('Roteador', p.get('gateway')) + ''.join(_lat_row(s['host'], s) for s in p.get('internet', []) if s)
    tcp = ''.join(f'<tr><td>TCP {esc(t["host"])}:{t["port"]}</td><td align=right>{t["received"]}/{t["sent"]}</td><td align=right>{fmt(t["loss_pct"])}%</td><td></td><td align=right>{fmt(t["avg"], 1)}</td><td></td><td></td></tr>' for t in rep.get('tcp') or [])
    if rows or tcp:
        h += _section('Latência', f'<table width=100% cellspacing=0 cellpadding=2><tr><th align=left>Destino</th><th>Resp.</th><th>Perda</th><th>mín</th><th>média</th><th>máx</th><th>jitter</th></tr>{rows}{tcp}</table><p style="color:{C.mute};">Tempos em ms.</p>')
    d = rep.get('dns')
    if d:
        def drow(s, tag):
            return (f'<tr><td>{esc(s["server"])} <span style="color:{C.mute};">{tag}</span></td><td align=right>{s["ok"]}/{s["total"]}</td><td align=right>{fmt(s["avg"], 1)}</td><td>{esc(s["error"] or "")}</td></tr>')
        sysd = d['system']
        h += _section('DNS', f'<table width=100% cellspacing=0 cellpadding=2><tr><th align=left>Servidor</th><th>OK</th><th>média ms</th><th align=left>Erro</th></tr>'
                      + ''.join(drow(s, '(configurado)') for s in d['servers']) + ''.join(drow(s, '(público, referência)') for s in d['public'])
                      + f'<tr><td>Resolvedor do sistema</td><td align=right>{sysd["ok"]}/{sysd["total"]}</td><td align=right>{fmt(sysd["avg"], 1)}</td><td></td></tr></table>')
    t = rep.get('trace')
    if t and t.get('hops'):
        rows = ''.join(f'<tr><td align=right>{x["n"]}</td><td>{esc(x["ip"] or "* * *")}</td><td align=right>{fmt(x["rtt"], 1)}</td></tr>' for x in t['hops'])
        h += _section(f'Caminho até {esc(t["host"])}', f'<table cellspacing=0 cellpadding=2><tr><th>Salto</th><th align=left>Endereço</th><th>ms</th></tr>{rows}</table>')
    s = rep.get('speed')
    if s and s.get('mbps'):
        h += _section('Velocidade', '<table cellspacing=0 cellpadding=2>' + _row('Download', f'{fmt(s["mbps"], 1)} Mbps') + _row('Dados', f'{s["bytes"] / 1e6:.1f} MB em {s["seconds"]:.1f} s') + _row('Primeiro byte', f'{fmt(s["ttfb_ms"])} ms') + '</table>')
    if rep.get('errors'):
        h += _section('Testes com erro', ''.join(f'<p>{esc(k)}: {esc(v)}</p>' for k, v in rep['errors'].items()))
    return f'<body style="color:{C.ink}; font-size:13px;">{h}<p style="color:{C.mute};">{esc(rep["os"])} · {esc(rep["when"])}</p></body>'


def report_text(rep):
    from PyQt6.QtGui import QTextDocument
    d = QTextDocument()
    d.setHtml(report_html(rep))
    return d.toPlainText()
