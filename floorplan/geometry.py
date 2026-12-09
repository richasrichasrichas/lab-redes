"""Escala e posição do desenho dentro da planta (60 × 36 m)."""
import math

PLANT_W, PLANT_H = 60.0, 36.0
PAPER_M = 0.0254 / 72      # metros de papel por ponto de PDF


def fit(w, h, margin=0.0):
    """Maior tamanho (m) com a proporção de w×h que cabe na planta."""
    s = min((PLANT_W - 2 * margin) / w, (PLANT_H - 2 * margin) / h)
    return w * s, h * s


def width_from_scale(page_w_pt, ratio):
    """PDF impresso em escala 1:ratio: largura real do desenho em metros."""
    return page_w_pt * PAPER_M * ratio


def width_from_known_distance(cur_w, cur_dist, real_dist):
    """Calibração: dois pontos que hoje distam `cur_dist` m e na verdade distam `real_dist` m."""
    if cur_dist <= 0 or real_dist <= 0:
        raise ValueError('as duas medidas precisam ser maiores que zero')
    return cur_w * real_dist / cur_dist


def overflow(x, y, w, h):
    """Quanto do desenho (em m) passa do limite da planta em cada lado."""
    return dict(left=max(0.0, -x), top=max(0.0, -y), right=max(0.0, x + w - PLANT_W), bottom=max(0.0, y + h - PLANT_H))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])
