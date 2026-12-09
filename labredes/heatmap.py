"""Mapas de calor (RSSI, SINR, taxa, células), máscaras de cobertura e sonda."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name
from .levels import RX_H, seg_prism


def ramp_color(stops, v):
    if v <= stops[0][0]:
        return stops[0][1]
    for k in range(1, len(stops)):
        if v <= stops[k][0]:
            a, ca = stops[k - 1]
            b, cb = stops[k]
            f = (v - a) / (b - a)
            return [x + (cb[i] - x) * f for i, x in enumerate(ca)]
    return stops[-1][1]


RAMPS = {
    'rssi': dict(stops=[(-90, (230, 38, 31, 0)), (-85, (230, 38, 31, 150)), (-75, (255, 140, 0, 150)), (-67, (255, 200, 0, 150)), (-55, (120, 200, 40, 150)), (-40, (0, 150, 80, 170))], lo='−90', hi='−40 dBm', title='Sinal do melhor AP'),
    'sinr': dict(stops=[(-5, (120, 0, 0, 170)), (5, (230, 38, 31, 150)), (12, (255, 160, 0, 150)), (20, (200, 210, 40, 150)), (30, (0, 150, 80, 170))], lo='−5', hi='30 dB', title='SINR com todos os APs transmitindo'),
    'rate': dict(stops=[(0, (230, 38, 31, 0)), (6, (230, 38, 31, 150)), (18, (255, 140, 0, 150)), (36, (200, 210, 40, 150)), (54, (0, 150, 80, 170))], lo='6', hi='54 Mbps', title='Taxa possível sem interferência'),
}


ANG_BINS = 720      # faixas de 0,5° em volta do AP


def wall_buckets(tx, ty, walls):
    """Agrupa as paredes pelas direções (vistas de (tx, ty)) em que um raio pode atravessá-las.

    Um raio só cruza uma parede se a direção dele cai entre as direções dos dois extremos da parede, então cada
    célula precisa testar só as paredes da sua faixa, e não todas. As faixas ganham uma folga de uma posição para
    cada lado, de modo que o resultado é idêntico ao teste contra todas as paredes.
    """
    nb, twopi, pi = ANG_BINS, 2 * math.pi, math.pi
    out = [[] for _ in range(nb)]
    everyone = None
    for w in walls:
        x1, y1, x2, y2 = w[0], w[1], w[2], w[3]
        a1, a2 = math.atan2(y1 - ty, x1 - tx), math.atan2(y2 - ty, x2 - tx)
        d = (a2 - a1 + pi) % twopi - pi                       # arco curto de a1 até a2, em [-pi, pi)
        n = int(abs(d) / twopi * nb) + 3
        if abs(abs(d) - pi) < .02 or n >= nb:                 # parede alinhada com o AP: não dá para filtrar por direção
            if everyone is None:
                everyone = []
            everyone.append(w)
            continue
        b0 = int(((a1 if d >= 0 else a2) + pi) / twopi * nb) - 1
        for k in range(n):
            out[(b0 + k) % nb].append(w)
    if everyone:
        for lst in out:
            lst.extend(everyone)
    return out


class HeatmapMixin:
    """Grades de potência e imagens RGBA."""

    def grid_for(self, d):
        g = self.GRIDS.get(d.id)
        if g is not None:
            return g
        sp = dict(band='2.4', fc=2450) if d.kind == 'microwave' else self.spec(d)
        g = [-INF] * (GX * GY)
        if sp:
            key = 'l5' if sp['band'] == '5' else 'l24'
            la, lv = self.dev_lv(d), self.M['lv']                 # o mapa é o plano do nível em exibição, a 1 m do piso
            lvs = {la, lv}
            walls = [(w['x1'], w['y1'], w['x2'], w['y2'], wall_db(w, key)) for w in self.M['walls'] if w.get('lv', 0) in lvs]
            base = 20 * math.log10(sp['fc']) - 27.55
            k10 = 10 * self.M['env']['n']
            tx_, ty_, txp = d.x, d.y, d.txp
            az, bz = self.dev_z(d), self.lz(lv) + RX_H
            dz2 = (az - bz) ** 2
            flat = txp - (self.slab_db(la, lv, key) if la != lv else 0)
            obs = [e for e in self.obst_list() if e[0] in lvs] if self.M['obst'] else []
            oi = 9 if sp['band'] == '5' else 8
            log10, sqrt, atan2 = math.log10, math.sqrt, math.atan2
            buckets = wall_buckets(tx_, ty_, walls)       # só testa as paredes que estão na direção da célula
            k_ang = ANG_BINS / (2 * math.pi)
            for j in range(GY):
                y = (j + .5) * CELL
                for i in range(GX):
                    x = (i + .5) * CELL
                    loss = 0
                    for (x1, y1, x2, y2, l) in buckets[int((atan2(y - ty_, x - tx_) + math.pi) * k_ang) % ANG_BINS]:
                        if seg_x(tx_, ty_, x, y, x1, y1, x2, y2):
                            loss += l
                    dd = sqrt((tx_ - x) ** 2 + (ty_ - y) ** 2 + dz2)
                    for e in obs:                                  # forros, dutos, tubulações, vigas
                        if min(tx_, x) <= e[3] and max(tx_, x) >= e[1] and min(ty_, y) <= e[4] and max(ty_, y) >= e[2] \
                                and seg_prism(tx_, ty_, az, x, y, bz, e[5], e[6], e[7]):
                            loss += e[oi]
                    g[j * GX + i] = flat - (base + k10 * log10(dd if dd > 1 else 1)) - loss
        self.GRIDS[d.id] = g
        return g

    def heat_rgba(self, layer):
        """RGBA (não pré-multiplicado) GX×GY para a camada escolhida."""
        px = bytearray(GX * GY * 4)
        if layer == 'none' or not self.APS:
            return px
        APS = self.APS
        g = [self.grid_for(a) for a in APS]
        sp = [self.spec(a) for a in APS]
        mws = [d for d in self.devs if is_noise(d) and d.on]
        mg = [self.grid_for(m) for m in mws]
        mspec = dict(band='2.4', fc=2450, bw=30)
        na = len(g)
        ovm = [[ov(sp[a], sp[b]) for b in range(na)] for a in range(na)]
        ovn = [ov(mspec, sp[b]) for b in range(na)]
        rssi, rate, sinr = RAMPS['rssi']['stops'], RAMPS['rate']['stops'], RAMPS['sinr']['stops']
        rgbs = [[int(PALETTE[a % len(PALETTE)][i:i + 2], 16) for i in (1, 3, 5)] for a in range(na)]
        for k in range(GX * GY):
            b, bp = -1, -INF
            for a in range(na):
                v = g[a][k]
                if v > bp:
                    bp, b = v, a
            if layer == 'rssi':
                col = ramp_color(rssi, bp)
            elif layer == 'rate':
                r = self.best_rate_for_snr(bp - NOISE)
                col = (0, 0, 0, 0) if bp - NOISE < 7 else ramp_color(rate, r or 6)
            elif layer == 'sinr':
                I = NOISE_MW
                for a in range(na):
                    if a != b:
                        I += mw(g[a][k]) * ovm[a][b]
                for m in range(len(mg)):
                    I += mw(mg[m][k]) * ovn[b]
                col = (0, 0, 0, 0) if bp < -92 else ramp_color(sinr, bp - todB(I))
            else:  # cell
                rgb = rgbs[b]
                al = 0 if bp < ASSOC_MIN else clamp(60 + (bp + 85) * 3, 50, 150)
                share = any(a2 != b and same_ch(sp[a2], sp[b]) and g[a2][k] >= PD for a2 in range(na))
                i, j = k % GX, k // GX
                col = (rgb[0] * .7, rgb[1] * .7, rgb[2] * .7, al + 20) if share and (i + j) % 6 < 2 else (rgb[0], rgb[1], rgb[2], al)
            o = k * 4
            px[o], px[o + 1], px[o + 2], px[o + 3] = int(col[0]), int(col[1]), int(col[2]), int(col[3])
        return px

    def mask_rgba(self, d, rgb):
        g = self.grid_for(d)
        px = bytearray(GX * GY * 4)
        r, gg, b = rgb
        for k in range(GX * GY):
            v = g[k]
            a = 120 if v >= ED else 60 if v >= PD else 0
            o = k * 4
            px[o], px[o + 1], px[o + 2], px[o + 3] = r, gg, b, a
        return px

    def probe(self, x, y):
        """Medição do sinal no ponto (x, y) da planta. None se não houver AP."""
        if not self.APS:
            return None
        best, bp = None, -INF
        for a in self.APS:
            v = self.rx_at(a, self.spec(a), x, y)
            if v > bp:
                bp, best = v, a
        I = NOISE_MW
        sb = self.spec(best)
        for a in self.APS:
            if a is not best:
                I += mw(self.rx_at(a, self.spec(a), x, y)) * ov(self.spec(a), sb)
        for m in self.devs:
            if is_noise(m) and m.on:
                I += mw(self.rx_at(m, self.spec(m), x, y)) * ov(self.spec(m), sb)
        walls, obs = [], []
        lva, lvb = self.dev_lv(best), self.M['lv']
        self.wall_loss(best.x, best.y, x, y, sb['band'], walls, {lva, lvb})
        key = 'l5' if sb['band'] == '5' else 'l24'
        extra = (self.slab_db(lva, lvb, key) if lva != lvb else 0) + self.obst_loss(best.x, best.y, self.dev_z(best), x, y, self.lz(lvb) + RX_H, {lva, lvb}, sb['band'], obs)
        return dict(ap=best, rssi=bp, snr=bp - NOISE, sinr=bp - todB(I), rate=self.best_rate_for_snr(bp - NOISE), nwalls=len(walls), wloss=sum(wall_db(w, key) for w in walls) + extra, nobst=len(obs), lv=lva)

