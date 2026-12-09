"""Painel Propriedades: formulário do aparelho, parede, cabo ou ambiente selecionado."""
import math
from html import escape as esc

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QScrollArea, QSlider, QVBoxLayout, QWidget)

from labredes.levels import OBST, RX_H
from labredes.constants import (FILLS, wall_db, ASSOC_MIN, BTLOADS, CH24, CH5, KINDS, LOADS, MATS, MMODES, MSPEEDS, NOISE,
                                RATES, SECS, ALL79)
from labredes.model import (can_move, has_pmf, is_ap, is_bt, is_client, is_noise, is_wired, sec_of, ssid_of)
from labredes.propagation import ch_name
from labredes.util import dBm, fc_of, fmt, mw
from .bt_map import BtMap
from .helpers import state_text
from .html_panes import env_html
from .theme import C, bind_css


def kv(a, b):
    return f'<tr><td>{a}</td><td align=right><b>{b}</b></td></tr>'


class PropsPane(QScrollArea):
    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.ss, self.lab = session, session.lab
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.key = object()
        self.live = None
        self.live_dev = None
        self.rebuild()

    # ---------- construção ----------
    def rebuild(self):
        sel = self.ss.sel
        self.key = (sel['t'], sel['id']) if sel else None
        host = QWidget()
        self.v = QVBoxLayout(host)
        self.v.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.live = self.live_dev = None
        self._build()
        self.v.addStretch(1)
        self.setWidget(host)

    def _title(self, t):
        l = QLabel(f'<h3>{esc(t)}</h3>')
        self.v.addWidget(l)

    def _note(self, t, color=None):
        l = QLabel(t)
        l.setWordWrap(True)
        l.setTextFormat(Qt.TextFormat.RichText)
        bind_css(l, lambda: f'color:{color or C.mute}; font-size:12px;')
        self.v.addWidget(l)
        return l

    def _label(self, t):
        l = QLabel(t)
        l.setWordWrap(True)
        l.setStyleSheet('font-weight:700; margin-top:6px;')
        self.v.addWidget(l)
        return l

    def _combo(self, label, options, cur, cb):
        self._label(label)
        b = QComboBox()
        for val, text in options:
            b.addItem(text, val)
        i = next((k for k, (val, _) in enumerate(options) if str(val) == str(cur)), 0)
        b.setCurrentIndex(i)
        b.activated.connect(lambda k: cb(b.itemData(k)))
        self.v.addWidget(b)

    def _check(self, text, cur, cb):
        row = QHBoxLayout()
        c = QCheckBox()
        c.setChecked(bool(cur))
        c.toggled.connect(cb)
        t = QLabel(text)
        t.setWordWrap(True)
        t.mousePressEvent = lambda ev, c=c: c.toggle()
        row.addWidget(c, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(t, 1)
        self.v.addLayout(row)

    def _line(self, label, cur, cb, maxlen=24):
        self._label(label)
        e = QLineEdit(str(cur))
        e.setMaxLength(maxlen)
        e.textEdited.connect(cb)
        self.v.addWidget(e)

    def _slider(self, label_fn, lo, hi, cur, cb, scale=1):
        lab = self._label(label_fn(cur))
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(lo, hi)
        s.setValue(int(round(cur * scale)))

        def moved(v):
            val = v / scale if scale != 1 else v
            lab.setText(label_fn(val))
            cb(val)
        s.valueChanged.connect(moved)
        self.v.addWidget(s)

    def _buttons(self, *items):
        row = QHBoxLayout()
        for text, cb in items:
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, f=cb: f())
            row.addWidget(b)
        self.v.addLayout(row)

    # ---------- edição ----------
    def _touch(self, rebuild_after=False):
        self.lab.dirty = True
        self.ss.plan_changed.emit(False)
        if rebuild_after:
            self.rebuild()

    def _set_dev(self, d, p, v):
        lab = self.lab
        setattr(d, p, v)
        if p == 'band':
            d.ch = 36 if v == '5' else 6
        if p == 'lv':
            lab.set_view_level(v)                    # o aparelho vai para o nível novo e a tela acompanha
            self.ss.level_changed.emit()
        if p != 'name':
            lab.dirty = True
        if p in ('mmode', 'mspeed'):
            lab.S.mov.pop(d.id, None)
            if d.route and len(d.route) >= 2:
                d.x, d.y = d.route[0]
        self.ss.plan_changed.emit(False)
        if p in ('band', 'sec', 'rogue'):
            self.rebuild()

    def _build(self):
        lab, ss = self.lab, self.ss
        sel = ss.sel
        if not sel:
            return self._build_env()
        if sel['t'] == 'wall':
            w = next((x for x in lab.M['walls'] if x['id'] == sel['id']), None)
            if not w:
                return
            self._title('Parede')
            self._combo('Material', [(k, f"{m['name']} ({m['l24']} dB em 2,4 · {m['l5']} dB em 5 GHz)") for k, m in MATS.items()], w['mat'],
                        lambda v: (w.__setitem__('mat', v), self._touch(True)))
            self._combo('Enchimento', [(k, f"{f['name']} (+{f['l24']:g} dB em 2,4 · +{f['l5']:g} dB em 5 GHz)") for k, f in FILLS.items()],
                        w.get('fill') or 'none', lambda v: (w.pop('fill', None) if v == 'none' else w.__setitem__('fill', v), self._touch(True)))
            self._note(f"Perda total: <b>{fmt(wall_db(w, 'l24'), 1)} dB</b> em 2,4 GHz · <b>{fmt(wall_db(w, 'l5'), 1)} dB</b> em 5 GHz. "
                       f"Comprimento: <b>{fmt(math.hypot(w['x2'] - w['x1'], w['y2'] - w['y1']), 1)} m</b>. Arraste a parede para mover, ou as pontas para esticar.")
            self._buttons(('Apagar parede', ss.del_sel))
            return
        if sel['t'] == 'obst':
            o = next((x for x in lab.M['obst'] if x['id'] == sel['id']), None)
            if not o:
                return
            lvl = lab.level(o.get('lv', 0))
            self._title(OBST.get(o['kind'], {}).get('name', 'Obstáculo'))

            def seto(k, v):
                o[k] = v
                if k in ('z0', 'z1'):
                    o['z1'] = max(o['z1'], o['z0'])
                lab.dirty = True
                self.ss.plan_changed.emit(False)
            self._slider(lambda v: f'Base: {fmt(v, 2)} m acima do piso de “{lvl["name"]}”', 0, int(lvl['h'] * 100), o['z0'], lambda v: seto('z0', round(v, 2)), scale=100)
            self._slider(lambda v: f'Topo: {fmt(v, 2)} m', 0, int(lvl['h'] * 100), o['z1'], lambda v: seto('z1', round(v, 2)), scale=100)
            if o['shape'] == 'line':
                self._slider(lambda v: f'Largura: {fmt(v, 2)} m', 5, 200, o['w'], lambda v: seto('w', round(v, 2)), scale=100)
            self._slider(lambda v: f'Perda ao atravessar em 2,4 GHz: {fmt(v, 1)} dB', 0, 400, o['db24'], lambda v: seto('db24', round(v, 1)), scale=10)
            self._slider(lambda v: f'Perda ao atravessar em 5 GHz: {fmt(v, 1)} dB', 0, 400, o['db5'], lambda v: seto('db5', round(v, 1)), scale=10)
            self._note('O obstáculo só atrapalha o sinal que passa por ele na altura certa: um AP acima do forro (altura maior que a base) '
                       'atravessa o forro para chegar aos aparelhos abaixo; um duto alto não bloqueia o que passa por baixo. '
                       'Altura dos aparelhos: painel de cada aparelho. Arraste para mover, ou as pontas para esticar.')
            self._buttons(('Apagar', ss.del_sel))
            return
        if sel['t'] == 'cable':
            k = next((x for x in lab.M['cables'] if x['id'] == sel['id']), None)
            if not k:
                return
            a, b = lab.by_id(k['a']), lab.by_id(k['b'])
            self._title('Cabo Ethernet')
            self._note(f"{esc(a.name) if a else '?'} ↔ {esc(b.name) if b else '?'}")
            self._note('No cabo de par trançado com switch, cada porta tem o seu próprio fio nos dois sentidos (full-duplex): não há disputa pelo meio nem colisão. Por isso os pings andam pelo cabo sem CSMA/CA.')
            self._buttons(('Apagar cabo', ss.del_sel))
            return
        d = lab.by_id(sel['id'])
        if not d:
            return
        k = KINDS[d.kind]
        role = k.get('role')
        self._title(k['label'])
        self._line('Nome', d.name, lambda t: self._set_dev(d, 'name', t), 20)
        if len(lab.M['levels']) > 1:
            self._combo('Nível', [(l['id'], f"{l['name']} (cota {l['z']:g} m)") for l in lab.M['levels']], lab.dev_lv(d), lambda v: self._set_dev(d, 'lv', int(v)))
        self._slider(lambda v: f'Altura: {fmt(v, 1)} m acima do piso (o mapa de calor é a {fmt(RX_H, 1)} m)', 0, 60, RX_H if d.z is None else d.z,
                     lambda v: self._set_dev(d, 'z', round(v, 1)), scale=10)
        if role == 'ap':
            sec = sec_of(d)
            self._check('Ligado', d.on is not False, lambda v: self._set_dev(d, 'on', v))
            self._line('Nome da rede (SSID)', ssid_of(d), lambda t: self._set_dev(d, 'ssid', t))
            self._combo('Segurança', list(SECS.items()), sec, lambda v: self._set_dev(d, 'sec', v))
            if sec in ('wpa2', 'ent'):
                self._check('PMF (802.11w): assinar os quadros de gerência', d.pmf, lambda v: self._set_dev(d, 'pmf', v))
            if not lab.blind:
                self._combo('Quem instalou', [(False, 'AP oficial da rede'), (True, 'AP falso / não autorizado (rogue AP)')], bool(d.rogue), lambda v: self._set_dev(d, 'rogue', v))
            if d.rogue and not lab.blind:
                self._label('Atacante')
                if sec in ('wpa2', 'wpa3'):
                    self._check('Conhece a senha da rede (vazada ou fácil)', d.knowsKey, lambda v: self._set_dev(d, 'knowsKey', v))
                self._check('Enviar deauth forjado para derrubar clientes do AP oficial', d.deauth, lambda v: self._set_dev(d, 'deauth', v))
                self._note('Para virar um <i>evil twin</i>, use o mesmo nome e a mesma segurança da rede oficial. Ligue-o por cabo no switch da empresa para ele abrir uma porta para a rede interna, ou numa "Internet" própria para ele dar acesso e ficar no meio do caminho.', C.red)
            self._combo('Banda', [('2.4', '2,4 GHz'), ('5', '5 GHz')], d.band, lambda v: self._set_dev(d, 'band', v))
            chans = CH5 if d.band == '5' else CH24
            self._combo(f"Canal ({'canais de 5 GHz não se sobrepõem' if d.band == '5' else 'só 1, 6 e 11 não se sobrepõem'})",
                        [(c, f'{c} — {fc_of(d.band, c)} MHz') for c in chans], d.ch, lambda v: self._set_dev(d, 'ch', int(v)))
        if role:
            self._slider(lambda v: f'Potência de transmissão: {int(v)} dBm ({fmt(mw(v), 1 if v < 10 else 0)} mW)', 0, 20 if role == 'client' else 23, d.txp,
                         lambda v: self._set_dev(d, 'txp', int(v)))
        if role == 'client':
            self._combo('Tráfego (quadros de 1500 bytes)', [(v, x[1]) for v, x in LOADS.items()], d.load, lambda v: self._set_dev(d, 'load', v))
            self._combo('Sentido', [('up', 'Subida (aparelho → AP)'), ('down', 'Descida (AP → aparelho)'), ('both', 'Os dois')], d.dir, lambda v: self._set_dev(d, 'dir', v))
            self._check('Usar RTS/CTS antes de cada quadro', d.rts, lambda v: self._set_dev(d, 'rts', v))
            self._line('Rede salva no aparelho (SSID)', ssid_of(d), lambda t: self._set_dev(d, 'ssid', t))
            self._check('Validar o certificado do servidor (só vale para 802.1X)', d.certcheck is not False, lambda v: self._set_dev(d, 'certcheck', v))
        if role == 'bt':
            self._check('Ligado', d.on, lambda v: self._set_dev(d, 'on', v))
            self._combo('Uso', [(v, f'{x[1]} · {fmt(x[0] * 100)}% dos slots') for v, x in BTLOADS.items()], d.btload, lambda v: self._set_dev(d, 'btload', v))
            self._check('Salto adaptativo (AFH): evitar canais ocupados pelo Wi‑Fi', d.afh is not False, lambda v: self._set_dev(d, 'afh', v))
            self._note('Bluetooth clássico: 79 canais de 1 MHz entre 2402 e 2480 MHz, trocando de canal a cada 625 µs (1600 saltos por segundo). Não escuta o canal antes de transmitir. Ele se liga sozinho ao aparelho sem fio mais próximo ao alcance (linha pontilhada azul).')
        if role == 'noise':
            self._check('Ligado', d.on, lambda v: self._set_dev(d, 'on', v))
            self._note('Emite entre ~2,435 e 2,465 GHz, metade de cada ciclo de 60 Hz (8,3 ms ligado, 8,3 ms desligado). Não escuta antes de transmitir.')
        if not role:
            what = {'switch': 'Encaminha quadros pela porta certa usando os endereços MAC.', 'router': 'Liga redes diferentes e decide o caminho pelos endereços IP.',
                    'cloud': 'Representa a rede do provedor e o resto da internet.'}.get(d.kind, 'Aparelho ligado por cabo.')
            self._note(f'{what} Use a ferramenta Cabo para ligá-lo a outros.')
        if can_move(d):
            R = d.route or []
            editing = ss.tool == 'route' and ss.pending and ss.pending['id'] == d.id
            self._label('Movimento')
            self._combo('Velocidade', MSPEEDS, d.mspeed if d.mspeed is not None else 1.4, lambda v: self._set_dev(d, 'mspeed', float(v)))
            self._combo('Percurso', list(MMODES.items()), d.mmode or 'pingpong', lambda v: self._set_dev(d, 'mmode', v))
            if editing:
                self._note(f'<b>Desenhando a rota:</b> clique na planta para marcar os pontos ({len(R)} até agora). Termine com o botão abaixo ou a tecla Enter.')
                self._buttons(('Concluir rota', ss.end_route))
            else:
                self._note(f'Rota com {len(R)} pontos.' if len(R) >= 2 else 'Sem rota: o aparelho fica parado onde está.')
                items = [('Redesenhar rota' if len(R) >= 2 else 'Desenhar rota', ss.start_route)]
                if R:
                    items.append(('Apagar rota', ss.clear_route))
                self._buttons(*items)
        self.live = QLabel()
        self.live.setObjectName('live')
        self.live.setTextFormat(Qt.TextFormat.RichText)
        self.live.setWordWrap(True)
        self.v.addWidget(self.live)
        self.live_dev = d.id
        if is_bt(d):
            self._label('Canais que o fone pode usar')
            self.v.addWidget(BtMap(lab, d.id))
        items = [('Apagar', ss.del_sel)]
        if role and role != 'noise' or is_wired(d):
            items.append(('Mandar ping a partir daqui', ss.start_ping_from_sel))
        self._buttons(*items)
        self.update_live()

    def _build_env(self):
        lab = self.lab
        self._title('Ambiente')
        self._note('Clique em um aparelho, parede ou cabo para ver e mudar as propriedades dele.')

        def setn(v):
            lab.M['env']['n'] = v
            self._touch()
        self._slider(lambda v: f'Expoente de perda no caminho: {fmt(v, 1)} (2 = espaço livre, 3 = escritório com móveis e pessoas)', 20, 40, lab.M['env']['n'], setn, scale=10)
        self._note(env_html())

    # ---------- atualização periódica ----------
    def sync(self):
        """Chamado pelo laço: reconstrói se a seleção mudou, senão só atualiza os números."""
        sel = self.ss.sel
        key = (sel['t'], sel['id']) if sel else None
        if key != self.key:
            self.rebuild()
        else:
            self.update_live()

    def update_live(self):
        lab = self.lab
        if not self.live or self.live_dev is None:
            return
        d = lab.by_id(self.live_dev)
        if not d or not lab.S:
            return
        rows, extra = '', ''
        if is_client(d):
            ap = lab.by_id(lab.ASSOC.get(d.id))
            # às cegas, o motivo da recusa de um AP legítimo é evidência (segurança diferente); o de um AP falso entregaria o ataque
            refusals = ''.join(f'<br><small>Recusou {esc(a.name)}: {esc(lab.refuse(d, a))}.</small>' for a in lab.APS
                               if ssid_of(a) == ssid_of(d) and lab.refuse(d, a) and not (lab.blind and a.rogue))
            dz = lab.DEAUTH.get(d.id)
            dzt = (f'<br><span style="color:{C.red};">{"Recebendo deauth, mas o PMF faz o aparelho descartá-lo." if dz["blocked"] else "Recebendo deauth: foi derrubado do AP."}</span>' if dz else '')
            if not ap:
                rows += kv('AP', 'nenhum')
                extra += refusals + dzt
            else:
                if ap.rogue and not lab.blind:
                    extra += f'<span style="color:{C.red};"><b>Conectado ao AP falso. O atacante vê todo o tráfego depois que ele sai do Wi‑Fi.</b></span>'
                extra += refusals + dzt
                dn, up = lab.P(ap.id, d.id), lab.P(d.id, ap.id)
                rd, ru = lab.rate_for(ap.id, d.id), lab.rate_for(d.id, ap.id)
                mod = lambda r: next(x[1] for x in RATES if x[0] == r)
                rows += (kv('Associado a', f'{esc(ap.name)} · {ch_name(ap)}') + kv('Sinal recebido do AP', dBm(dn)) + kv('SNR na descida', f'{fmt(dn - NOISE)} dB')
                         + kv('Taxa na descida', f'{rd} Mbps · {mod(rd)}') + kv('O AP recebe este aparelho com', dBm(up)) + kv('Taxa na subida', f'{ru} Mbps · {mod(ru)}'))
        if is_ap(d):
            cl = [c for c in lab.CLIENTS if lab.ASSOC.get(c.id) == d.id]
            rows += (kv('Rede', f"“{esc(ssid_of(d))}” · {SECS[sec_of(d)].split(' (')[0]}{' · PMF' if has_pmf(d) else ''}") + kv('Frequência central', f'{fc_of(d.band, d.ch)} MHz')
                     + kv('Clientes associados', len(cl)))
            for c in cl:
                rows += kv('· ' + esc(c.name), dBm(lab.P(d.id, c.id)))
        if is_client(d) or is_ap(d):
            s = lab.st(d.id)
            rows += ('<tr><td colspan=2><b>Agora (camada MAC)</b></td></tr>' + kv('Estado', state_text(lab, s) or 'ocioso') + kv('Quadros na fila', len(s.q))
                     + kv('Janela de contenção (CW)', s.cw) + kv('Tentativa atual', s.retry + 1 if s.q else '—'))
        if is_bt(d):
            pr = lab.by_id(lab.BTPAIR.get(d.id))
            s = lab.st(d.id).stat
            rows += kv('Pareado com', f'{esc(pr.name)} · {dBm(lab.P(d.id, pr.id))}' if pr else 'ninguém ao alcance')
            rows += kv('Pacotes perdidos', f"{fmt(s['coll'] / s['att'] * 100)}% de {s['att']}" if s['att'] else '—')
            af = lab.BTAFH.get(d.id)
            use = af['allowed'] if d.afh is not False and af else ALL79
            extra += (f'AFH ligado: {len(use)} de 79 canais (cinza = evitados porque o fone ouve Wi‑Fi neles).' if d.afh is not False
                      else 'AFH desligado: pula pelos 79 canais, inclusive os que caem em cima do Wi‑Fi.') + ' Vermelho = canal do salto atual.'
        if is_noise(d):
            rows += kv('Estado', ('emitindo' if lab.st(d.id).txing else 'meio ciclo desligado') if d.on else 'desligado')
        html = f'<table width=100% cellspacing=0 cellpadding=2>{rows}</table>{("<p>" + extra + "</p>") if extra else ""}'
        if self.live.text() != html:
            self.live.setText(html)
        self.live.setVisible(bool(rows or extra))
