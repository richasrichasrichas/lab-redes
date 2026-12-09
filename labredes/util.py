"""Funções puras: formatação pt-BR, taxas, tempo de ar e sorteios."""
import math
import random

from .constants import *


def clamp(v, a, b):
    return max(a, min(b, v))


def fmt(v, d=0):
    """Formata como toLocaleString('pt-BR'): vírgula decimal, ponto de milhar, menos tipográfico."""
    if v is None or v != v:
        return '—'
    if v in (INF, -INF):
        return '∞' if v > 0 else '−∞'
    r = math.floor(v * 10 ** d + 0.5) / 10 ** d
    if r == 0:
        r = 0.0
    s = f'{abs(r):,.{d}f}'.replace(',', '\0').replace('.', ',').replace('\0', '.')
    return ('−' if r < 0 else '') + s


def dBm(v):
    return (fmt(v) if math.isfinite(v) else '—') + ' dBm'


def thr_of(r):
    return next(x[2] for x in RATES if x[0] == r)


def fc_of(band, ch):
    return 5000 + 5 * ch if band == '5' else 2407 + 5 * ch


def pok(sinr, thr):
    x = clamp(-(sinr - thr) * 1.6, -700, 700)
    return 1 / (1 + math.exp(x))


def airtime(nbytes, rate):
    return PRE + 4 * math.ceil((22 + 8 * nbytes) / (4 * rate))


def ctrl_rate(r):
    return 24 if r >= 24 else 12 if r >= 12 else 6


def expo(rate):
    return max(1, round(-math.log(1 - random.random()) / rate * 1e6))


def rnd(cw):
    return random.randint(0, cw)
