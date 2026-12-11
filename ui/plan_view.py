"""A planta: desenho (mapa de sinal, paredes, cabos, quadros no ar, aparelhos) e eventos do mouse."""
import math
import time

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtWidgets import QSizePolicy, QWidget

from labredes.constants import BT_THR, FILLS, GX, GY, HM, KINDS, MATS, PD, WM
from labredes.levels import OBST
from labredes.model import can_move, is_ap, is_client, is_noise, is_rogue, ssid_of
from labredes.util import clamp, fmt, thr_of

from .canvas2d import Canvas2D
from .helpers import ap_color, dev_color, state_text
from .icons import icon
from .theme import C, qc


def _rgb(hexc):
    return [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]


def _envelope(c, x, y, col):
    c.save()
    c.fillStyle, c.strokeStyle, c.lineWidth = col, C.ink, 1.5
    c.beginPath(); c.roundRect(x - 9, y - 6, 18, 12, 2); c.fill(); c.stroke()
    c.beginPath(); c.moveTo(x - 9, y - 5); c.lineTo(x, y + 1); c.lineTo(x + 9, y - 5); c.stroke()
    c.restore()


class PlanView(QWidget):
    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.ss, self.lab = session, session.lab
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(360)
        self._heat = None
        self._under_img, self._under_src = None, None
        self._masks = {}
        self._layer_seen = None
        self.px = 13.0
        session.tool_changed.connect(self._cursor)

    def resizeEvent(self, ev):
        self.setFixedHeight(round(self.width() * HM / WM))

    def sizeHint(self):
        from PyQt6.QtCore import QSize
        return QSize(780, round(780 * HM / WM))

    def _cursor(self, tool):
        self.setCursor(Qt.CursorShape.ArrowCursor if tool == 'select' else Qt.CursorShape.CrossCursor)

    # ---------- imagens ----------
    def _under_image(self, u):
        """Decodifica o PNG da planta de fundo uma vez só (guarda enquanto o texto for o mesmo)."""
        if self._under_src is not u['png'] or self._under_img is None:        # `is`: guarda a referência, então o id não se repete
            from .floorplan_render import from_b64
            self._under_img, self._under_src = from_b64(u['png']), u['png']
        return self._under_img

    def _heat_image(self):
        lab, ss = self.lab, self.ss
        if lab.heat_dirty or self._layer_seen != ss.layer or self._heat is None:
            px = lab.heat_rgba(ss.layer)
            self._heat = QImage(bytes(px), GX, GY, GX * 4, QImage.Format.Format_RGBA8888).copy()
            lab.heat_dirty = False
            self._layer_seen = ss.layer
        return self._heat

    def _mask_image(self, d):
        g = self.lab.grid_for(d)
        col = dev_color(self.lab, d)
        hit = self._masks.get(d.id)
        if hit and hit[0] is g and hit[1] == col:
            return hit[2]
        img = QImage(bytes(self.lab.mask_rgba(d, _rgb(col))), GX, GY, GX * 4, QImage.Format.Format_RGBA8888).copy()
        self._masks[d.id] = (g, col, img)
        if len(self._masks) > 60:
            self._masks.pop(next(iter(self._masks)))
        return img

    # ---------- pintura ----------
    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = Canvas2D(p)
        try:
            self.draw(c, time.monotonic() * 1000)
        finally:
            p.end()

    def draw(self, c, now):
        self.px = self.width() / WM
        self._draw_grid_and_heat(c)
        self._draw_underlay(c)
        self._draw_masks(c)
        self._draw_walls(c)
        self._draw_obstacles(c)
        self._draw_cables(c)
        self._draw_associations(c)
        self._draw_routes(c)
        self._draw_hidden_nodes(c)
        self._draw_air(c, now)
        s = self._draw_devices(c)
        self._draw_flashes(c, s)
        self._draw_previews(c)
        self._draw_scale_bar(c)
        # a dica fica num QLabel sobreposto (ver MainWindow)

    def _draw_grid_and_heat(self, c):
        """Grade e mapa de calor."""
        ss = self.ss
        CW = self.width()
        CH = self.height()
        PX = self.px
        c.fillStyle = C.soft
        c.fillRect(0, 0, CW, CH)
        c.strokeStyle, c.lineWidth = C.line, 1
        c.beginPath()
        for x in range(5, WM, 5):
            c.moveTo(x * PX, 0); c.lineTo(x * PX, CH)
        for y in range(5, HM, 5):
            c.moveTo(0, y * PX); c.lineTo(CW, y * PX)
        c.stroke()
        if ss.layer != 'none':
            c.smoothing(ss.layer != 'cell')
            c.drawImage(self._heat_image(), 0, 0, CW, CH)
        c.smoothing(True)

    def _draw_underlay(self, c):
        """Planta baixa importada: o traço fica por cima do mapa de calor."""
        lab = self.lab
        PX = self.px
        lvn = self.lab.M['lv']
        lvn = lab.M['lv']
        u = lab.M['under'].get(str(lvn))
        if u and u.get('visible', True):               # planta baixa importada: o traço fica por cima do mapa de calor
            c.globalAlpha = u.get('opacity', .55)
            c.drawImage(self._under_image(u), u['x'] * PX, u['y'] * PX, u['w'] * PX, u['h'] * PX)
            c.globalAlpha = 1

    def _draw_masks(self, c):
        """Alcance do aparelho selecionado e das transmissões no ar."""
        lab = self.lab
        S = self.lab.S
        CW = self.width()
        CH = self.height()
        sel = self.ss.sel
        sd = lab.by_id(sel['id']) if sel and sel['t'] == 'dev' else None
        if sd and KINDS[sd.kind].get('role') and lab.spec(sd):
            c.globalAlpha = .9
            c.drawImage(self._mask_image(sd), 0, 0, CW, CH)
            c.globalAlpha = 1
        if S:
            for t in S.air:
                d = lab.by_id(t.src)
                if not d or t.kind == 'BT':
                    continue
                c.globalAlpha = .55
                c.drawImage(self._mask_image(d), 0, 0, CW, CH)
                c.globalAlpha = 1

    def _draw_walls(self, c):
        """Paredes."""
        lab = self.lab
        PX = self.px
        sel = self.ss.sel
        lvn = self.lab.M['lv']
        for w in lab.M['walls']:
            if w.get('lv', 0) != lvn:                      # paredes de outros níveis: só um traço fraco, para alinhar
                c.strokeStyle, c.lineWidth, c.globalAlpha = C.mute, 1.5, .28
                c.beginPath(); c.moveTo(w['x1'] * PX, w['y1'] * PX); c.lineTo(w['x2'] * PX, w['y2'] * PX); c.stroke()
                c.globalAlpha = 1
                continue
            m = MATS[w['mat']]
            on = sel and sel['t'] == 'wall' and sel['id'] == w['id']
            c.strokeStyle, c.lineWidth, c.lineCap = m['col'], m['w'] + (3 if on else 0), 'butt'
            c.beginPath(); c.moveTo(w['x1'] * PX, w['y1'] * PX); c.lineTo(w['x2'] * PX, w['y2'] * PX); c.stroke()
            fc = FILLS.get(w.get('fill') or 'none')['col']
            if fc:                                           # miolo preenchido: faixa clara por dentro da parede
                c.strokeStyle, c.lineWidth = fc, max(1.5, m['w'] - 3)
                c.beginPath(); c.moveTo(w['x1'] * PX, w['y1'] * PX); c.lineTo(w['x2'] * PX, w['y2'] * PX); c.stroke()
            if on:
                c.fillStyle, c.strokeStyle, c.lineWidth = C.bg, C.ink, 2
                for x, y in ((w['x1'], w['y1']), (w['x2'], w['y2'])):
                    c.beginPath(); c.arc(x * PX, y * PX, 7, 0, 7); c.fill(); c.stroke()

    def _draw_obstacles(self, c):
        """Obstáculos 3D do nível: forro (área), duto, tubulação, viga (traçados)."""
        lab = self.lab
        PX = self.px
        sel = self.ss.sel
        lvn = self.lab.M['lv']
        for o in lab.M['obst']:
            if o.get('lv', 0) != lvn:
                continue
            kc = OBST.get(o['kind'], OBST['duct'])['col']
            on = sel and sel['t'] == 'obst' and sel['id'] == o['id']
            if o['shape'] == 'rect':
                x0, y0, x1, y1 = min(o['x1'], o['x2']) * PX, min(o['y1'], o['y2']) * PX, max(o['x1'], o['x2']) * PX, max(o['y1'], o['y2']) * PX
                c.globalAlpha = .22
                c.fillStyle = kc
                c.fillRect(x0, y0, x1 - x0, y1 - y0)
                c.globalAlpha = 1
                c.strokeStyle, c.lineWidth = kc, 3 if on else 1.8
                c.setLineDash([8, 5]); c.beginPath(); c.rect(x0, y0, x1 - x0, y1 - y0); c.stroke(); c.setLineDash([])
                c.text(OBST.get(o['kind'], {}).get('name', 'Obstáculo') + f" · {fmt(o['z0'], 1)} m", (x0 + x1) / 2, (y0 + y1) / 2, size=11, weight=700, col=kc)
            else:
                c.strokeStyle, c.lineWidth, c.lineCap = kc, max(3, (o.get('w') or .1) * PX) + (3 if on else 0), 'butt'
                c.globalAlpha = .75
                c.beginPath(); c.moveTo(o['x1'] * PX, o['y1'] * PX); c.lineTo(o['x2'] * PX, o['y2'] * PX); c.stroke()
                c.globalAlpha = 1
                c.text(OBST.get(o['kind'], {}).get('name', 'Obstáculo'), (o['x1'] + o['x2']) / 2 * PX, (o['y1'] + o['y2']) / 2 * PX - 10, size=10, weight=700, col=kc)
            if on:
                c.fillStyle, c.strokeStyle, c.lineWidth = C.bg, C.ink, 2
                for x, y in ((o['x1'], o['y1']), (o['x2'], o['y2'])):
                    c.beginPath(); c.arc(x * PX, y * PX, 7, 0, 7); c.fill(); c.stroke()

    def _draw_cables(self, c):
        """Cabos."""
        lab = self.lab
        PX = self.px
        sel = self.ss.sel
        for k in lab.M['cables']:
            a, b = lab.by_id(k['a']), lab.by_id(k['b'])
            if not a or not b:
                continue
            on = sel and sel['t'] == 'cable' and sel['id'] == k['id']
            c.strokeStyle, c.lineWidth, c.lineCap = C.blue, 6 if on else 3.5, 'round'
            c.beginPath(); c.moveTo(a.x * PX, a.y * PX); c.lineTo(b.x * PX, b.y * PX); c.stroke()
            for p_, q_ in ((a, b), (b, a)):
                L = math.hypot(q_.x - p_.x, q_.y - p_.y) or 1
                c.fillStyle = C.green
                c.beginPath(); c.arc((p_.x + (q_.x - p_.x) / L * 1.6) * PX, (p_.y + (q_.y - p_.y) / L * 1.6) * PX, 3.5, 0, 7); c.fill()
        c.lineCap = 'butt'

    def _draw_associations(self, c):
        """Associações cliente → AP."""
        lab = self.lab
        CW = self.width()
        PX = self.px
        c.setLineDash([5, 6]); c.lineWidth = 2
        for cl in lab.CLIENTS:
            ap = lab.by_id(lab.ASSOC.get(cl.id))
            if not ap:
                continue
            shown = ap.rogue and not lab.blind        # no Blue Team o AP falso não se denuncia
            c.strokeStyle = C.red if shown else ap_color(lab, ap.id)
            c.globalAlpha, c.lineWidth = .7, 3 if shown else 2
            c.beginPath(); c.moveTo(cl.x * PX, cl.y * PX); c.lineTo(ap.x * PX, ap.y * PX); c.stroke()
            c.globalAlpha, c.lineWidth = 1, 2
            if shown and CW >= 640:
                c.text('tráfego pelo atacante', (cl.x * .6 + ap.x * .4) * PX, (cl.y * .6 + ap.y * .4) * PX - 8, size=11, weight=700, col=C.red)
        c.setLineDash([])

    def _draw_routes(self, c):
        """Rotas dos aparelhos móveis e pares Bluetooth."""
        lab = self.lab
        PX = self.px
        sel = self.ss.sel
        for d in lab.devs:
            if not can_move(d) or not d.route or len(d.route) < 2:
                continue
            R = d.route
            on = sel and sel['t'] == 'dev' and sel['id'] == d.id
            c.strokeStyle, c.lineWidth, c.globalAlpha = (C.ink if on else C.mute), 2.5 if on else 1.5, .9 if on else .6
            c.setLineDash([2, 6])
            c.beginPath()
            for k, (x, y) in enumerate(R):
                (c.lineTo if k else c.moveTo)(x * PX, y * PX)
            if d.mmode == 'loop':
                c.closePath()
            c.stroke(); c.setLineDash([]); c.globalAlpha = 1
            if on:
                for k, (x, y) in enumerate(R):
                    c.fillStyle, c.strokeStyle, c.lineWidth = C.bg, C.ink, 1.5
                    c.beginPath(); c.arc(x * PX, y * PX, 8, 0, 7); c.fill(); c.stroke()
                    c.text(str(k + 1), x * PX, y * PX, size=10, weight=800)
        for b, cid in lab.BTPAIR.items():
            a, q = lab.by_id(b), lab.by_id(cid)
            if not a or not q or not a.on:
                continue
            c.strokeStyle, c.lineWidth = C.bt, 2
            c.setLineDash([2, 4])
            c.beginPath(); c.moveTo(a.x * PX, a.y * PX); c.lineTo(q.x * PX, q.y * PX); c.stroke(); c.setLineDash([])

    def _draw_hidden_nodes(self, c):
        """Nós ocultos."""
        lab = self.lab
        ss = self.ss
        PX = self.px
        if ss.show_hidden:
            c.setLineDash([3, 5]); c.strokeStyle, c.lineWidth = C.red, 2.5
            CL = lab.CLIENTS
            for i in range(len(CL)):
                for j in range(i + 1, len(CL)):
                    a, b = CL[i], CL[j]
                    if not lab.ASSOC.get(a.id) or lab.ASSOC.get(a.id) != lab.ASSOC.get(b.id):
                        continue
                    if lab.P(a.id, b.id) < PD and lab.P(b.id, a.id) < PD:
                        c.beginPath(); c.moveTo(a.x * PX, a.y * PX); c.lineTo(b.x * PX, b.y * PX); c.stroke()
                        c.text('oculto', (a.x + b.x) / 2 * PX, (a.y + b.y) / 2 * PX - 9, col=C.red, weight=700)
            c.setLineDash([])

    def _draw_air(self, c, now):
        """Quadros no ar."""
        lab = self.lab
        S = self.lab.S
        CW = self.width()
        PX = self.px
        if S:
            for t in S.air:
                a = lab.by_id(t.src)
                if not a:
                    continue
                ax, ay = a.x * PX, a.y * PX
                col = C.bt if t.kind == 'BT' else C.red if t.kind == 'NOISE' else C.data if t.kind == 'DATA' else C.green if t.kind == 'ACK' else C.rts
                ph = (now / 900) % 1
                c.strokeStyle, c.lineWidth = col, 2.5
                for k in range(3):
                    f = (ph + k / 3) % 1
                    r = f * (3 if t.kind == 'BT' else 9) * PX
                    c.globalAlpha = 1 - f
                    c.beginPath(); c.arc(ax, ay, r + 10, 0, 7); c.stroke()
                c.globalAlpha = 1
                b = lab.by_id(t.dst)
                if b:
                    e = t.rx.get(b.id)
                    if t.bt:
                        bad = t.bt['self'] or t.bt['min'] < BT_THR
                    else:
                        bad = (not e) or e['lost'] or e['cur'] < thr_of(t.rate) - 1
                    c.strokeStyle, c.lineWidth = (C.red if bad else col), 4
                    c.setLineDash([10, 8]); c.lineDashOffset = -now / 25
                    c.beginPath(); c.moveTo(ax, ay); c.lineTo(b.x * PX, b.y * PX); c.stroke(); c.setLineDash([])
                    f = clamp((S.t - t.t0) / (t.t1 - t.t0), 0, 1)
                    mx, my = ax + (b.x * PX - ax) * f, ay + (b.y * PX - ay) * f
                    if t.frame and t.frame.pdu and t.kind == 'DATA':
                        _envelope(c, mx, my, t.frame.pdu.color)
                    if CW >= 640:
                        txt = f'BT canal {t.btch}' if t.kind == 'BT' else t.kind + (f' {t.rate} Mb/s' if t.kind == 'DATA' else '')
                        c.text(txt, (ax + b.x * PX) / 2, (ay + b.y * PX) / 2 + 12, size=12, weight=700, col=C.red if bad else C.ink)
            for m in S.wmoves:
                a, b = lab.by_id(m['frm']), lab.by_id(m['to'])
                if not a or not b:
                    continue
                f = clamp((S.t - m['t0']) / (m['t1'] - m['t0']), 0, 1)
                _envelope(c, (a.x + (b.x - a.x) * f) * PX, (a.y + (b.y - a.y) * f) * PX, m['p'].color)

    def _draw_devices(self, c):
        """Aparelhos."""
        lab = self.lab
        S = self.lab.S
        CW = self.width()
        PX = self.px
        sel = self.ss.sel
        pending = self.ss.pending
        lvn = self.lab.M['lv']
        s = clamp(PX * 0.95, 9, 15)
        small = CW < 640
        for d in lab.devs:
            x, y = d.x * PX, d.y * PX
            if lab.dev_lv(d) != lvn:                       # aparelho de outro nível: marca fraca com o nome do nível
                c.globalAlpha = .35
                c.strokeStyle, c.lineWidth = dev_color(lab, d), 2
                c.beginPath(); c.arc(x, y, s * .8, 0, 7); c.stroke()
                c.text(f"{d.name} · {lab.level(lab.dev_lv(d))['name']}", x, y + s * 1.6, size=10, weight=600)
                c.globalAlpha = 1
                continue
            on = sel and sel['t'] == 'dev' and sel['id'] == d.id
            if on or (pending and pending['id'] == d.id):
                c.fillStyle = qc(C.amber, .35)
                c.beginPath(); c.arc(x, y, s * 1.9, 0, 7); c.fill()
                c.strokeStyle, c.lineWidth = C.amber, 2.5
                c.stroke()
            col = dev_color(lab, d)
            if is_ap(d) or is_client(d):
                c.fillStyle = C.bg
                c.beginPath(); c.arc(x, y, s * 1.45, 0, 7); c.fill()
                c.strokeStyle, c.lineWidth = col, 3
                c.stroke()
            icon(c, d.kind, x, y, s, col, C.ink, C.card)
            if (is_noise(d) or is_ap(d)) and d.on is False:
                c.text('desligado', x, y - s * 1.8, size=11, col=C.mute)
            if is_rogue(d) and not lab.blind:
                c.save(); c.strokeStyle, c.lineWidth = C.red, 2.5; c.setLineDash([4, 4])
                c.beginPath(); c.arc(x, y, s * 2, 0, 7); c.stroke(); c.restore()
                c.text('⚠ AP falso', x, y - s * 2.3, size=12, weight=800, col=C.red)
            nm = d.name
            if small and (nm.startswith(('Notebook ', 'Celular '))):
                nm = nm.split(' ', 1)[1]
            c.text(nm, x, y + s * 1.45 + 9, size=10 if small else 12, weight=700)
            if is_ap(d) and not small:
                c.text(f"“{ssid_of(d)}” · canal {d.ch}{' · 5 GHz' if d.band == '5' else ''}", x, y + s * 1.45 + 23, size=11, weight=700, col=ap_color(lab, d.id))
            if S and (is_ap(d) or is_client(d)) and lab.slow_enough:
                st = lab.st(d.id)
                t = '' if small else state_text(lab, st)
                if t:
                    c.text(t, x, y - s * 1.45 - 9, size=11, weight=700, col='#b77d00' if t.startswith('TX') else C.mute)
                for k, f in enumerate([f for f in st.q if f.pdu]):
                    _envelope(c, x + s * 1.5 + 6 + k * 6, y - s * 1.1 - k * 3, f.pdu.color)
        return s

    def _draw_flashes(self, c, s):
        """Avisos flutuantes."""
        lab = self.lab
        PX = self.px
        tn = time.monotonic()
        lab.flashes = [f for f in lab.flashes if tn - f['born'] < 1.4]
        for f in lab.flashes:
            a = 1 - (tn - f['born']) / 1.4
            x, y = f['x'] * PX, f['y'] * PX - s * 2.6 - (1 - a) * 14
            col = {'red': C.red, 'green': C.green}.get(f['col'], C.blue)
            c.globalAlpha = a
            if f['col'] == 'red':
                c.strokeStyle, c.lineWidth = C.red, 3
                c.beginPath()
                for k in range(8):
                    an = k * math.pi / 4
                    c.moveTo(f['x'] * PX + math.cos(an) * s * 1.6, f['y'] * PX + math.sin(an) * s * 1.6)
                    c.lineTo(f['x'] * PX + math.cos(an) * s * 2.3, f['y'] * PX + math.sin(an) * s * 2.3)
                c.stroke()
            c.text(f['text'], x, y, size=13, weight=800, col=col)
            c.globalAlpha = 1

    def _draw_previews(self, c):
        """Pré-visualizações do que está sendo desenhado."""
        lab = self.lab
        ss = self.ss
        PX = self.px
        pending = self.ss.pending
        drag = self.ss.drag
        if drag and drag['kind'] == 'newwall':
            m = MATS[drag['mat']]
            c.strokeStyle, c.lineWidth, c.globalAlpha = m['col'], m['w'], .7
            c.beginPath(); c.moveTo(drag['x1'] * PX, drag['y1'] * PX); c.lineTo(drag['x2'] * PX, drag['y2'] * PX); c.stroke()
            c.globalAlpha = 1
            c.text(f"{fmt(math.hypot(drag['x2'] - drag['x1'], drag['y2'] - drag['y1']), 1)} m", drag['x2'] * PX + 20, drag['y2'] * PX - 10, weight=700)
        if drag and drag['kind'] == 'newobst':
            o = OBST[drag['obst']]
            c.strokeStyle, c.fillStyle, c.globalAlpha = o['col'], o['col'], .6
            if o['shape'] == 'rect':
                c.lineWidth = 2
                c.fillRect(min(drag['x1'], drag['x2']) * PX, min(drag['y1'], drag['y2']) * PX, abs(drag['x2'] - drag['x1']) * PX, abs(drag['y2'] - drag['y1']) * PX)
            else:
                c.lineWidth = max(3, o['w'] * PX)
                c.beginPath(); c.moveTo(drag['x1'] * PX, drag['y1'] * PX); c.lineTo(drag['x2'] * PX, drag['y2'] * PX); c.stroke()
            c.globalAlpha = 1
        if pending and ss.mouse and pending['kind'] != 'route':
            a = lab.by_id(pending['id'])
            if a:
                c.strokeStyle, c.lineWidth = (C.blue if pending['kind'] == 'cable' else '#e05a00'), 2.5
                c.setLineDash([6, 6])
                c.beginPath(); c.moveTo(a.x * PX, a.y * PX); c.lineTo(ss.mouse[0] * PX, ss.mouse[1] * PX); c.stroke(); c.setLineDash([])

    def _draw_scale_bar(self, c):
        """Escala de 10 m."""
        CH = self.height()
        PX = self.px
        c.fillStyle = C.ink
        c.fillRect(12, CH - 16, 10 * PX, 4)
        c.text('10 m', 12 + 5 * PX, CH - 26, size=12, weight=700)

    # ---------- mouse ----------
    def _pos(self, ev):
        pt = ev.position()
        return (clamp(pt.x() / self.px, 0, WM), clamp(pt.y() / self.px, 0, HM))

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.setFocus()
            self.ss.pointer_down(self._pos(ev), self.px)

    def mouseMoveEvent(self, ev):
        self.ss.pointer_move(self._pos(ev))

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.ss.pointer_up()

    def leaveEvent(self, ev):
        self.ss.pointer_leave()
