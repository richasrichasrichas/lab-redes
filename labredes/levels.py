"""Níveis (pavimentos) e obstáculos em 3D: lajes entre níveis, forros, dutos, tubulações e vigas.

- Cada nível tem uma cota `z` (m, do chão do térreo até o seu piso), um pé-direito `h` e o tipo de parede/laje (`slab`) do seu piso.
- Aparelhos, paredes, obstáculos e a planta de fundo pertencem a um nível (`lv`). Aparelho tem altura `z` (m acima do piso do nível;
  padrão 1,0 m, a altura em que o mapa de calor é calculado).
- Um enlace perde: distância em 3D, paredes dos dois níveis (projeção em planta), as lajes entre os níveis e os obstáculos que o
  segmento 3D atravessa. Obstáculo é um prisma: contorno em planta (retângulo ou linha com largura) e faixa de altura.
"""
import math

RX_H = 1.0                  # altura padrão de aparelhos e do plano do mapa de calor (m acima do piso)

# presets de obstáculo: forma ('rect' = área arrastada; 'line' = traço com largura), largura, faixa de altura e perda por travessia
OBST = {
    'ceiling': dict(name='Forro', shape='rect', w=0, z0=2.6, z1=2.65, db24=3, db5=4, col='#c9b79c'),
    'duct': dict(name='Duto de ar', shape='line', w=.5, z0=2.2, z1=2.7, db24=12, db5=14, col='#7d8da1'),
    'pipe': dict(name='Tubulação', shape='line', w=.1, z0=2.4, z1=2.5, db24=6, db5=8, col='#3f8fc4'),
    'beam': dict(name='Viga', shape='line', w=.3, z0=2.5, z1=3.0, db24=12, db5=18, col='#8d8d8d'),
}


def blank_level(id=0, name='Térreo', z=0.0, h=3.0, slab='concrete'):
    return dict(id=id, name=name, z=z, h=h, slab=slab)


def clean_levels(raw):
    """Níveis vindos de arquivo, ordenados por cota; ao menos um (o térreo)."""
    out = []
    for o in raw if isinstance(raw, list) else []:
        try:
            out.append(dict(id=int(o['id']), name=str(o.get('name') or 'Nível')[:30], z=float(o['z']), h=max(1.0, float(o.get('h', 3))),
                            slab=str(o.get('slab') or 'concrete')))
        except (KeyError, TypeError, ValueError):
            continue
    if not out or len({niv['id'] for niv in out}) != len(out):
        return [blank_level()]
    return sorted(out, key=lambda niv: niv['z'])


def quad_of(o):
    """Contorno em planta (anti-horário) de um obstáculo."""
    x1, y1, x2, y2 = o['x1'], o['y1'], o['x2'], o['y2']
    if o.get('shape', 'rect') == 'rect':
        a, b, c, d = min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)
        q = [(a, b), (c, b), (c, d), (a, d)]
    else:
        L = math.hypot(x2 - x1, y2 - y1)
        h = max(o.get('w') or .1, .05) / 2
        ux, uy = ((x2 - x1) / L, (y2 - y1) / L) if L > 1e-6 else (1, 0)
        nx, ny = -uy * h, ux * h
        q = [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]
    area = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
    return q if area >= 0 else q[::-1]


def seg_prism(ax, ay, az, bx, by, bz, quad, z0, z1):
    """O segmento 3D a→b atravessa o prisma (contorno convexo `quad` em planta, alturas z0..z1)?"""
    t0, t1 = 0.0, 1.0
    for i in range(len(quad)):
        px, py = quad[i]
        qx, qy = quad[(i + 1) % len(quad)]
        ex, ey = qx - px, qy - py
        c0 = ex * (ay - py) - ey * (ax - px)
        c1 = ex * (by - ay) - ey * (bx - ax)
        if abs(c1) < 1e-12:
            if c0 < 0:
                return False
            continue
        t = -c0 / c1
        if c1 > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    za, zb = az + (bz - az) * t0, az + (bz - az) * t1
    return max(za, zb) >= z0 and min(za, zb) <= z1


class LevelsMixin:
    """Níveis, alturas, lajes e obstáculos."""

    # ---------- níveis ----------
    def _levels_changed(self):
        self._lvm = {niv['id']: niv for niv in self.M['levels']}
        self._ob = None
        self.GRIDS.clear()
        self.MASKS.clear()
        self.heat_dirty = True

    def level(self, lv):
        return self._lvm.get(lv) or self.M['levels'][0]

    def lz(self, lv):
        return self.level(lv)['z']

    def dev_lv(self, d):
        return d.lv if d is not None and d.lv in self._lvm else self.M['levels'][0]['id']

    def dev_z(self, d):
        """Altura absoluta do aparelho (m do chão do térreo)."""
        return self.lz(self.dev_lv(d)) + (RX_H if d.z is None else d.z)

    def level_order(self, lv):
        return next((i for i, niv in enumerate(self.M['levels']) if niv['id'] == lv), 0)

    def add_level(self, name=None, h=3.0, slab='concrete'):
        L = self.M['levels']
        top = max(L, key=lambda niv: niv['z'])
        n = max(niv['id'] for niv in L) + 1
        L.append(blank_level(n, name or f'Nível {len(L) + 1}', round(top['z'] + top['h'], 3), h, slab))
        L.sort(key=lambda niv: niv['z'])
        self._levels_changed()
        return L[-1] if L[-1]['id'] == n else next(niv for niv in L if niv['id'] == n)

    def remove_level(self, lv):
        """Apaga o nível e tudo o que está nele (aparelhos, paredes, obstáculos e a planta de fundo)."""
        M = self.M
        if len(M['levels']) < 2 or lv not in self._lvm:
            return False
        for d in [d for d in self.devs if self.dev_lv(d) == lv]:
            self.delete('dev', d.id)
        M['walls'] = [w for w in M['walls'] if w.get('lv', 0) != lv]
        M['obst'] = [o for o in M['obst'] if o.get('lv', 0) != lv]
        M['under'].pop(str(lv), None)
        M['levels'] = [niv for niv in M['levels'] if niv['id'] != lv]
        if M['lv'] == lv:
            M['lv'] = M['levels'][0]['id']
        self._levels_changed()
        self.dirty = True
        return True

    def set_levels(self, levels):
        """Aplica a lista editada de níveis (ids existentes mantêm seu conteúdo)."""
        self.M['levels'] = clean_levels(levels)
        if self.M['lv'] not in {niv['id'] for niv in self.M['levels']}:
            self.M['lv'] = self.M['levels'][0]['id']
        self._levels_changed()
        self.dirty = True

    def set_view_level(self, lv):
        if lv in self._lvm and lv != self.M['lv']:
            self.M['lv'] = lv
            self._levels_changed()
            self.dirty = True

    def slab_db(self, la, lb, key):
        """Perda das lajes entre dois níveis (soma o piso de cada nível acima do mais baixo, até o mais alto)."""
        from .library import MATS, default_type
        L = self.M['levels']
        ia, ib = sorted((self.level_order(la), self.level_order(lb)))
        tot = 0.0
        for niv in L[ia + 1:ib + 1]:
            t = MATS.get(niv['slab']) or MATS[default_type()]
            tot += t[key]
        return tot

    # ---------- obstáculos ----------
    def add_obst(self, kind, x1, y1, x2, y2, lv=None, **o):
        p = dict(OBST[kind])
        p.update(o)
        ob = dict(id=self.M['seq'], lv=self.M['lv'] if lv is None else lv, kind=kind, shape=p['shape'], x1=x1, y1=y1, x2=x2, y2=y2,
                  w=p['w'], z0=p['z0'], z1=p['z1'], db24=p['db24'], db5=p['db5'])
        if p.get('name'):
            ob['name'] = p['name']
        self.M['seq'] += 1
        self.M['obst'].append(ob)
        self._ob = None
        return ob

    def obst_list(self):
        """Prismas dos obstáculos com altura absoluta, em cache até a próxima reconstrução."""
        if self._ob is None:
            out = []
            for o in self.M['obst']:
                q = quad_of(o)
                z0 = self.lz(o.get('lv', 0)) + o['z0']
                z1 = self.lz(o.get('lv', 0)) + max(o['z1'], o['z0'])
                xs, ys = [p[0] for p in q], [p[1] for p in q]
                out.append((o.get('lv', 0), min(xs), min(ys), max(xs), max(ys), q, z0, z1, o['db24'], o['db5']))
            self._ob = out
        return self._ob

    def obst_loss(self, ax, ay, az, bx, by, bz, lvs, band, lst=None):
        """Perda dos obstáculos dos níveis `lvs` atravessados pelo segmento (ax,ay,az)→(bx,by,bz)."""
        if not self.M['obst']:
            return 0.0
        i = 9 if band == '5' else 8
        loX, hiX, loY, hiY = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
        L = 0.0
        for e in self.obst_list():
            if e[0] in lvs and hiX >= e[1] and loX <= e[3] and hiY >= e[2] and loY <= e[4] and seg_prism(ax, ay, az, bx, by, bz, e[5], e[6], e[7]):
                L += e[i]
                if lst is not None:
                    lst.append(e)
        return L
