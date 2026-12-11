"""Funções compartilhadas entre os painéis e a planta (cores por AP, texto de estado)."""
from labredes.constants import PALETTE
from labredes.model import is_ap, is_bt, is_client, is_noise
from labredes.util import fmt

from .theme import C


def ap_color(lab, id):
    for i, a in enumerate(lab.APS):
        if a.id == id:
            return PALETTE[i % len(PALETTE)]
    return C.mute


def dev_color(lab, d):
    if is_ap(d):
        return ap_color(lab, d.id)
    if is_client(d):
        return ap_color(lab, lab.ASSOC.get(d.id))
    if is_noise(d):
        return C.red
    if is_bt(d):
        return C.bt
    return C.mute


def state_text(lab, s):
    if s.txing:
        return 'TX ' + s.txing.kind
    if s.lock:
        return 'recebendo'
    if s.resp:
        return 'SIFS → ' + s.resp['kind']
    if s.state == 'waitACK':
        return 'espera ACK'
    if s.state == 'waitCTS':
        return 'espera CTS'
    if lab.S.t < s.nav and s.q:
        return f'NAV {fmt(s.nav - lab.S.t)} µs'
    if s.state == 'difs':
        return 'meio ocupado' if lab.is_busy(s) else 'DIFS'
    if s.state == 'bo':
        return f'backoff {s.bo}'
    return ''
