"""Do desenho para paredes: pega as linhas das camadas escolhidas e as transforma em paredes da planta."""
import math

from .geometry import PLANT_H, PLANT_W

MIN_LEN = 0.3           # m: traços menores (batentes, cotas) não viram parede
SNAP = 0.05             # m: grade para onde as pontas são arredondadas
ANGLE_TOL = math.radians(1.5)
LINE_TOL = 0.03         # m: duas linhas até essa distância são a mesma reta
WALL_GAP = (0.04, 0.45)  # m: afastamento entre os dois traços de uma parede desenhada com espessura


def to_plant(extent, scale, ox, oy):
    """Converte coordenadas do desenho (Y para cima) em metros da planta (Y para baixo)."""
    minx, _, _, maxy = extent
    return lambda X, Y: ((X - minx) * scale + ox, (maxy - Y) * scale + oy)


def segments(plan, layers, extent, scale, ox, oy):
    f = to_plant(extent, scale, ox, oy)
    out = []
    for name in layers:
        for pts, curved in plan.layers.get(name, []):
            if curved:                   # arcos são portas e mobiliário, não paredes
                continue
            for a, b in zip(pts, pts[1:]):
                (x1, y1), (x2, y2) = f(*a), f(*b)
                out.append((x1, y1, x2, y2))
    return out


def clip(seg, w=PLANT_W, h=PLANT_H):
    """Recorta o segmento na área da planta (Liang–Barsky); None se ficar totalmente fora."""
    x1, y1, x2, y2 = seg
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1), (dx, w - x1), (-dy, y1), (dy, h - y1)):
        if p == 0:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            if r > t1:
                return None
            t0 = max(t0, r)
        else:
            if r < t0:
                return None
            t1 = min(t1, r)
    return (x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy)


def _round(seg):
    return tuple(round(v / SNAP) * SNAP for v in seg)


def _straight(s):
    """Paredes quase horizontais ou verticais (menos de 1°) ficam exatamente alinhadas ao eixo."""
    x1, y1, x2, y2 = s
    L = math.hypot(x2 - x1, y2 - y1) or 1
    if abs(y2 - y1) / L < .0175:
        y1 = y2 = (y1 + y2) / 2
    elif abs(x2 - x1) / L < .0175:
        x1 = x2 = (x1 + x2) / 2
    return x1, y1, x2, y2


def clean(segs, min_len=MIN_LEN):
    seen, out = set(), []
    for s in segs:
        s = _round(_straight(s))
        if math.hypot(s[2] - s[0], s[3] - s[1]) < min_len:
            continue
        key = s if (s[0], s[1]) <= (s[2], s[3]) else (s[2], s[3], s[0], s[1])
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


def _clusters(segs):
    """Agrupa os segmentos por orientação (módulo 180°). Devolve [(ângulo de referência, [índices])]."""
    ang = sorted((math.atan2(s[3] - s[1], s[2] - s[0]) % math.pi, i) for i, s in enumerate(segs))
    groups, cur = [], [ang[0]] if ang else []
    for a in ang[1:]:
        if a[0] - cur[-1][0] > ANGLE_TOL:
            groups.append(cur)
            cur = []
        cur.append(a)
    if cur:
        groups.append(cur)
    if len(groups) > 1 and groups[0][0][0] + math.pi - groups[-1][-1][0] <= ANGLE_TOL:     # 0° e 180° são a mesma direção
        groups[0] = [(a - math.pi, i) for a, i in groups.pop()] + groups[0]
    return [(sum(a for a, _ in g) / len(g), [i for _, i in g]) for g in groups]


def _frame(theta, segs, idx):
    """Cada segmento como (deslocamento perpendicular, início, fim) ao longo da direção theta."""
    ux, uy = math.cos(theta), math.sin(theta)
    rows = []
    for i in idx:
        x1, y1, x2, y2 = segs[i]
        t1, t2 = x1 * ux + y1 * uy, x2 * ux + y2 * uy
        o = ((-x1 * uy + y1 * ux) + (-x2 * uy + y2 * ux)) / 2
        rows.append([o, min(t1, t2), max(t1, t2)])
    return rows, ux, uy


def _back(theta_u, o, t0, t1):
    ux, uy = theta_u
    return (t0 * ux - o * uy, t0 * uy + o * ux, t1 * ux - o * uy, t1 * uy + o * ux)


def merge(segs, parallel=True):
    """Une retas sobrepostas e, opcionalmente, os dois traços de uma parede desenhada com espessura numa linha só."""
    out = []
    for theta, idx in _clusters(segs):
        rows, ux, uy = _frame(theta, segs, idx)
        rows.sort()
        lines, grp = [], []
        for r in rows:                                  # mesma reta: pelo deslocamento
            if grp and r[0] - grp[-1][0] > LINE_TOL:
                lines.append(grp)
                grp = []
            grp.append(r)
        if grp:
            lines.append(grp)
        flat = []
        for grp in lines:                               # une os trechos que se tocam ao longo da reta
            o = sum(r[0] for r in grp) / len(grp)
            grp.sort(key=lambda r: r[1])
            a, b = grp[0][1], grp[0][2]
            for r in grp[1:]:
                if r[1] <= b + SNAP:
                    b = max(b, r[2])
                else:
                    flat.append([o, a, b])
                    a, b = r[1], r[2]
            flat.append([o, a, b])
        if parallel:
            flat = _pair(flat)
        out += [_back((ux, uy), o, a, b) for o, a, b in flat]
    return out


def _pair(lines):
    """Casa retas paralelas próximas (as duas faces de uma parede) e as troca pela linha do meio."""
    lines.sort()
    used = [False] * len(lines)
    out = []
    for i, (o1, a1, b1) in enumerate(lines):
        if used[i]:
            continue
        best, bov = None, 0.0
        for j in range(i + 1, len(lines)):
            o2, a2, b2 = lines[j]
            if o2 - o1 > WALL_GAP[1]:
                break
            if used[j] or o2 - o1 < WALL_GAP[0]:
                continue
            ov = min(b1, b2) - max(a1, a2)
            if ov >= max(MIN_LEN, .5 * min(b1 - a1, b2 - a2)) and ov > bov:
                best, bov = j, ov
        if best is None:
            continue
        o2, a2, b2 = lines[best]
        used[i] = used[best] = True
        lo, hi = max(a1, a2), min(b1, b2)
        out.append([(o1 + o2) / 2, lo, hi])
        for o, a, b in ((o1, a1, b1), (o2, a2, b2)):    # o que sobrou de cada face, se for longo o bastante
            for s, e in ((a, lo), (hi, b)):
                if e - s >= .4:
                    out.append([o, s, e])
    out += [list(l) for i, l in enumerate(lines) if not used[i]]
    return out


def extract_walls(plan, layers, extent, scale, ox, oy, merge_double=True, max_walls=400):
    """Paredes (x1, y1, x2, y2) em metros da planta e as contagens de cada etapa."""
    raw = segments(plan, layers, extent, scale, ox, oy)
    inside = [c for c in (clip(s) for s in raw) if c]
    cleaned = clean(inside)
    merged = clean(merge(cleaned, merge_double)) if cleaned else []
    merged.sort(key=lambda s: -math.hypot(s[2] - s[0], s[3] - s[1]))
    kept = merged[:max_walls]
    return kept, dict(raw=len(raw), inside=len(inside), cleaned=len(cleaned), merged=len(merged), kept=len(kept), truncated=len(merged) > max_walls)
