"""HTML da janela do SOC: chamados, inventário e relatório do incidente."""
from html import escape as esc

from .theme import C


def feed_html(feed):
    col = {'ticket': C.accent, 'good': C.green, 'bad': C.red, 'hint': C.amber, 'info': C.mute}
    icon = {'ticket': '🎫', 'good': '✔', 'bad': '✘', 'hint': '💡', 'info': 'ℹ'}
    if not feed:
        return ''
    rows = ''.join(f'<p style="margin:0 0 9px 0;"><span style="color:{col.get(k, C.mute)};">▌{icon.get(k, "")}</span> {esc(t)}</p>' for k, t in reversed(feed))
    return f'<body style="color:{C.ink}; font-size:13px;">{rows}</body>'


def inventory_html(inv):
    out, group = [f'<body style="color:{C.ink}; font-size:13px;">',
                  f'<p style="color:{C.mute};">Tudo o que a empresa instalou. O que está na planta e não consta aqui merece atenção.</p>'], None
    for g, t in inv:
        if g != group:
            group = g
            out.append(f'<p style="margin:10px 0 2px 0;"><b>{esc(g)}</b></p>')
        out.append(f'<div style="margin:0 0 2px 10px;">• {esc(t)}</div>')
    out.append('</body>')
    return ''.join(out)


def result_html(r):
    g = {'A': C.green, 'B': C.green, 'C': C.amber, 'D': C.red}[r['grade']]
    rep = r['report']

    def row(label, pts, note=''):
        sign = f'{pts:+d}' if pts else '0'
        c = C.green if pts > 0 else C.red if pts < 0 else C.mute
        return f'<tr><td>{label}</td><td align="right" style="color:{c};"><b>{sign}</b></td><td style="color:{C.mute};">&nbsp;{note}</td></tr>'
    mm, ss = divmod(r['elapsed'], 60)
    kind = r['kind']
    if kind == 'false_positive':
        cnote = 'nada legítimo foi tocado' if r['contain'] else ('você mexeu em algo legítimo' if r['damaged'] else 'não concluído')
    else:
        cnote = ('ameaça contida' if kind == 'attack' else 'problema corrigido') if r['contain'] else ('ameaça ainda ativa' if kind == 'attack' else 'problema ainda presente')
    rows = [row('Diagnóstico', r['diag'], 'acertou' + (f' após {r["wrong"]} erro(s)' if r['wrong'] else ' de primeira') if r['diag'] else 'não identificado'),
            row('Contenção' if kind == 'attack' else 'Resolução', r['contain'], cnote),
            row('Rapidez', r['speed'], f'{mm}:{ss:02d} desde o início do incidente' if r['contain'] else '')]
    if r['harden_available']:
        rows.append(row('Medida preventiva', r['harden'], (r['harden_text'] + ' ✔') if r['harden'] else f'faltou: {r["harden_text"]}'))
    if r['hints']:
        rows.append(row('Dicas', -5 * r['hints'], f'{r["hints"]} usada(s)'))
    if r['collateral']:
        rows.append(row('Dano colateral', -10 * r['collateral'], 'aparelho legítimo removido ou desligado'))
    if r['gave_up']:
        head = 'Você desistiu desta rodada.'
    elif kind == 'false_positive':
        head = 'Alarme falso reconhecido!' if r['contained'] and r['diag'] else ('Você mexeu no que era legítimo.' if r['damaged'] else 'Rodada encerrada.')
    else:
        head = 'Incidente resolvido!' if r['contained'] and r['diag'] else 'Rodada encerrada.'
    who = (f'O atacante (NPC <b>{esc(r["npc"])}</b>, o “visitante”) fez o seguinte. ' if kind == 'attack'
           else 'Ninguém atacou nesta rodada. ')
    return (f'<body style="color:{C.ink}; font-size:13px;">'
            f'<table width="100%"><tr><td><span style="font-size:20px;"><b>{head}</b></span></td>'
            f'<td align="right"><span style="font-size:34px; color:{g};"><b>{r["grade"]}</b></span></td></tr></table>'
            f'<p style="font-size:16px;margin:0 0 8px 0;"><b>{r["total"]} / 100</b> pontos</p>'
            f'<table cellspacing="3">{"".join(rows)}</table>'
            f'<h3 style="margin-bottom:2px;">O que aconteceu: {esc(r["attack"])}</h3>'
            f'<p>{who}{rep["what"]}</p>'
            f'<p><b>Como reconhecer:</b> {esc(rep["signs"])}</p>'
            f'<p><b>Como corrigir:</b> {esc(rep["fix"])}</p>'
            f'<p><b>Como prevenir:</b> {esc(rep["prevent"])}</p></body>')
