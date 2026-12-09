"""Leitura de DXF: polilinhas por camada, extensão do desenho e unidades."""
import math
import re
from dataclasses import dataclass, field

DRAWABLE = {'LINE', 'LWPOLYLINE', 'POLYLINE', 'ARC', 'CIRCLE', 'ELLIPSE', 'SPLINE', 'INSERT'}
GEOMETRY = {'LINE', 'LWPOLYLINE', 'POLYLINE', 'ARC', 'CIRCLE', 'ELLIPSE', 'SPLINE'}
CURVED = {'ARC', 'CIRCLE', 'ELLIPSE', 'SPLINE'}
WALL_LAYER = re.compile(r'wall|parede|muro|alven|a-?wal|arq.*par|^par', re.I)
MAX_DEPTH = 6


class DxfError(Exception):
    """Arquivo ilegível ou biblioteca ausente (a mensagem já é para o usuário)."""


@dataclass
class DxfPlan:
    layers: dict = field(default_factory=dict)      # camada -> [(pontos, curva?)]; pontos em unidades do desenho
    extent: tuple = (0, 0, 1, 1)                    # minx, miny, maxx, maxy de tudo
    core: tuple = (0, 0, 1, 1)                      # o mesmo sem os elementos soltos muito longe do resto
    units_m: float = 0.0                            # metros por unidade do desenho (0 = o arquivo não diz)
    units_name: str = ''
    skipped: int = 0                                # entidades que não deu para ler

    def count(self, layer):
        return len(self.layers.get(layer, []))

    def total(self):
        return sum(len(v) for v in self.layers.values())


def is_wall_layer(name):
    return bool(WALL_LAYER.search(name or ''))


def guess_units(extent):
    """Quando o arquivo não informa a unidade, chuta pelo tamanho do desenho (um prédio tem de 5 a 300 m)."""
    w = max(extent[2] - extent[0], extent[3] - extent[1])
    return (0.001, 'milímetros (suposto)') if w > 2000 else (0.01, 'centímetros (suposto)') if w > 400 else (1.0, 'metros (suposto)')


def _ezdxf():
    try:
        import ezdxf
        from ezdxf import units
        return ezdxf, units
    except ImportError as e:
        raise DxfError('Falta a biblioteca “ezdxf” (pip install ezdxf) para ler DXF.') from e


def _explode(entities, depth=0):
    """Desfaz os blocos (INSERT) como o CAD faz: entidades na camada 0 assumem a camada do bloco."""
    for e in entities:
        t = e.dxftype()
        if t == 'INSERT':
            if depth >= MAX_DEPTH:
                continue
            try:
                parts = list(e.virtual_entities())
            except Exception:
                continue
            for v in parts:
                if v.dxf.layer == '0':
                    v.dxf.layer = e.dxf.layer
            yield from _explode(parts, depth + 1)
        elif t in GEOMETRY:
            yield e


def _points(p):
    """Vértices de uma primitiva; curvas são achatadas com tolerância proporcional ao tamanho delas."""
    path = getattr(p, 'path', None)
    if path is not None and p.entity.dxftype() in CURVED:
        cv = list(path.control_vertices())
        if not cv:
            return []
        xs, ys = [v.x for v in cv], [v.y for v in cv]
        size = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
        return [(v.x, v.y) for v in path.flattening(max(size * 0.004, 1e-9))]
    return [(v.x, v.y) for v in p.vertices()]


def _core(boxes):
    """Extensão do desenho sem os traços soltos muito longe do resto.

    Usa o centro de cada traço (e não cada ponto: um arco tem centenas de pontos e um traço perdido, só dois): fica quem
    está dentro da faixa central dos traços aumentada em 1× a largura dela. Aguenta até uns 10% de traços fora do lugar.
    """
    def band(vals):
        v = sorted(vals)
        n = len(v)
        lo, hi = v[int(.1 * (n - 1))], v[int(.9 * (n - 1))]
        return lo - (hi - lo), hi + (hi - lo)
    (xl, xh), (yl, yh) = band([(b[0] + b[2]) / 2 for b in boxes]), band([(b[1] + b[3]) / 2 for b in boxes])
    keep = [b for b in boxes if xl <= (b[0] + b[2]) / 2 <= xh and yl <= (b[1] + b[3]) / 2 <= yh] or boxes
    return min(b[0] for b in keep), min(b[1] for b in keep), max(b[2] for b in keep), max(b[3] for b in keep)


def load_dxf(path, max_entities=400_000):
    ezdxf, units = _ezdxf()
    from ezdxf import disassemble
    try:
        try:
            doc = ezdxf.readfile(path)
        except ezdxf.DXFStructureError:
            from ezdxf import recover
            doc, _ = recover.readfile(path)
    except OSError as e:
        raise DxfError(f'Não consegui abrir o arquivo: {e.strerror or e}.') from e
    except ezdxf.DXFError as e:
        raise DxfError(f'O arquivo não é um DXF válido ({e}).') from e
    plan = DxfPlan()
    n = 0
    for e in _explode(doc.modelspace()):
        n += 1
        if n > max_entities:
            plan.skipped += 1
            continue
        try:
            for p in disassemble.to_primitives([e]):
                pts = _points(p)
                if len(pts) >= 2:
                    plan.layers.setdefault(e.dxf.layer, []).append((pts, e.dxftype() in CURVED))
        except Exception:
            plan.skipped += 1
    boxes = [(min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts))
             for polys in plan.layers.values() for pts, _ in polys]
    if not boxes:
        raise DxfError('Não encontrei linhas nem polilinhas no desenho (só textos, hachuras ou blocos vazios).')
    plan.extent = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    x0, y0, x1, y1 = _core(boxes)
    mx, my = (x1 - x0) * .02, (y1 - y0) * .02
    plan.core = (max(plan.extent[0], x0 - mx), max(plan.extent[1], y0 - my), min(plan.extent[2], x1 + mx), min(plan.extent[3], y1 + my))
    code = int(doc.units or 0)
    if code:
        plan.units_m = units.conversion_factor(code, units.M)
        plan.units_name = units.decode(code).lower()
    else:
        plan.units_m, plan.units_name = guess_units(plan.core)
    return plan
