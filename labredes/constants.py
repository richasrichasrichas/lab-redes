"""Constantes físicas, tabelas de materiais, tipos de aparelho e cargas."""
import math


WM, HM, CELL = 60, 36, 0.5
GX, GY = int(WM / CELL), int(HM / CELL)
NOISE, PD, ED, ASSOC_MIN, ROAM_HYST, CAPTURE = -95, -82, -62, -88, 6, 10
SIFS, SLOT, DIFS, PRE, CCA_DELAY = 16, 9, 34, 20, 4
ACK_WAIT = SIFS + SLOT + 25
CWMIN, CWMAX, RETRY_LIMIT, QMAX, WIRED_US = 15, 1023, 7, 64, 200
MW_HALF = 8333  # magnétron: ligado metade de cada ciclo de 60 Hz
INF = float('inf')

# Mbps, modulação, SINR necessário para ~50 % de quadros bons
RATES = [(6, 'BPSK 1/2', 4), (9, 'BPSK 3/4', 6), (12, 'QPSK 1/2', 7), (18, 'QPSK 3/4', 10),
         (24, '16-QAM 1/2', 12), (36, '16-QAM 3/4', 16), (48, '64-QAM 2/3', 20), (54, '64-QAM 3/4', 22)]

MATS = {
    'drywall': dict(name='Drywall', l24=3, l5=4, col='#9aa3ad', w=4),
    'wood': dict(name='Madeira', l24=4, l5=6, col='#a06a32', w=5),
    'glass': dict(name='Vidro', l24=3, l5=5, col='#4fb3d9', w=4),
    'brick': dict(name='Tijolo', l24=8, l5=12, col='#c0532d', w=6),
    'concrete': dict(name='Concreto', l24=15, l5=23, col='#6d6d6d', w=8),
    'metal': dict(name='Metal', l24=30, l5=35, col='#2d3a4a', w=6),
}
# Enchimento do miolo da parede (acréscimo de perda em dB sobre o material). Valores aproximados: lã e placas quase não
# atenuam o Wi‑Fi (o ganho é acústico/térmico); só o enchimento com folha de alumínio reflete de verdade.
FILLS = {
    'none': dict(name='Sem enchimento (oca)', l24=0, l5=0, col=None),
    'fiberglass': dict(name='Fibra de vidro', l24=0.5, l5=1, col='#f2d96b'),
    'rockwool': dict(name='Lã de rocha', l24=1, l5=1.5, col='#b9a58a'),
    'acoustic': dict(name='Placa acústica', l24=1, l5=2, col='#8fb996'),
    'foam': dict(name='Espuma / EPS', l24=0.5, l5=0.5, col='#e8edf2'),
    'foil': dict(name='Manta com alumínio', l24=8, l5=10, col='#c9d1d9'),
}


def wall_db(w, key):
    """Perda (dB) de uma parede: material mais enchimento. `key` é 'l24' ou 'l5'."""
    return MATS[w['mat']][key] + FILLS.get(w.get('fill') or 'none', FILLS['none'])[key]


KINDS = {
    'laptop': dict(label='Notebook', role='client', txp=15),
    'phone': dict(label='Celular', role='client', txp=12),
    'ap': dict(label='AP', role='ap', wired=True, txp=20),
    'wrouter': dict(label='Roteador Wi‑Fi', role='ap', wired=True, txp=20),
    'router': dict(label='Roteador', wired=True),
    'switch': dict(label='Switch', wired=True),
    'pc': dict(label='PC', wired=True),
    'server': dict(label='Servidor', wired=True),
    'cloud': dict(label='Internet', wired=True),
    'microwave': dict(label='Micro‑ondas', role='noise', txp=16),
    'bt': dict(label='Fone Bluetooth', role='bt', txp=4),
    'walker': dict(label='Pessoa', role='client', txp=12),
}
LOADS = {'off': (0, 'Nenhum'), 'light': (20, 'Leve (20 quadros/s)'), 'mid': (200, 'Médio (200 quadros/s)'),
         'heavy': (1000, 'Pesado (1000 quadros/s)'), 'sat': (-1, 'Saturado (sempre tem fila)')}
CH24 = list(range(1, 14))
CH5 = [36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108, 112, 116, 120, 124, 128, 132, 136, 140, 149, 153, 157, 161, 165]
PALETTE = ['#0a5cff', '#e6261f', '#00a05a', '#b77d00', '#8a3ffc', '#e05a00', '#0095b0', '#c2185b']
BT_SLOT, BT_PKT, BT_EFF, BT_THR, BT_SENS = 625, 366, 0.3, 11, -90
BTLOADS = {'audio': (0.45, 'Áudio (fone ouvindo música)'), 'file': (0.85, 'Transferência de arquivo'),
           'hid': (0.06, 'Teclado ou mouse')}
ALL79 = list(range(79))
MSPEEDS = [(0, 'Parado'), (0.5, 'Devagar (0,5 m/s)'), (1.4, 'Caminhando (1,4 m/s)'), (3, 'Correndo (3 m/s)'),
           (6, 'Bicicleta (6 m/s)'), (15, 'Carro (15 m/s ≈ 54 km/h)')]
MMODES = {'pingpong': 'Ir e voltar', 'loop': 'Em circuito (volta ao início)', 'once': 'Uma vez e para'}
SECS = {'open': 'Aberta (sem senha)', 'wpa2': 'WPA2‑Personal (senha)',
        'wpa3': 'WPA3‑Personal (SAE, PMF obrigatório)', 'ent': 'WPA2/3‑Enterprise (802.1X)'}
KEEP = {'ROAM', 'ROGUE', 'DEAUTH', 'DROP', 'PDU'}

mw = lambda d: 10 ** (d / 10)
todB = lambda m: 10 * math.log10(m)
NOISE_MW, ED_MW = mw(NOISE), mw(ED)
BT_NOISE_MW = mw(NOISE - 13)
