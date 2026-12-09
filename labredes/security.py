"""Segurança Wi-Fi: handshake, rogue AP (evil twin) e deauth forjado."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class SecurityMixin:
    """Regras de recusa e do ataque de deauth."""

    def wanted_sec(self, c):
        for a in self.devs:
            if ap_on(a) and not a.rogue and ssid_of(a) == ssid_of(c):
                return sec_of(a)
        return None

    def refuse(self, c, a):
        """None se o cliente completa o handshake com o AP; senão o motivo."""
        if ssid_of(a) != ssid_of(c):
            return f'nome de rede diferente ({ssid_of(a)})'
        want = self.wanted_sec(c)
        if want and sec_of(a) != want:
            return f'segurança diferente da rede salva ({SECS[sec_of(a)]})'
        if not a.rogue:
            return None
        sec = sec_of(a)
        if sec == 'open':
            return None
        if sec in ('wpa2', 'wpa3'):
            if a.knowsKey:
                return None
            return 'o 4‑way handshake falha: o AP falso não sabe a senha' if sec == 'wpa2' else 'o SAE falha: o AP falso não sabe a senha'
        if sec == 'ent':
            return 'o certificado do servidor RADIUS não é o da empresa' if c.certcheck is not False else None
        return None


    def deauth_tick(self):
        """A cada 102,4 ms o AP falso repete o deauth forjado."""
        t = self.S.t
        if not (self.DEAUTH and t % 102400 == 0):
            return
        for cid, v in self.DEAUTH.items():
            c, a, f = self.by_id(cid), self.by_id(v['atk']), self.by_id(v['frm'])
            if not c or not a or not f or self.ASSOC.get(cid) == v['atk']:
                continue
            now = self.by_id(self.ASSOC.get(cid))
            if self.blind:      # no Blue Team o analista só vê o que um sensor real veria
                if v['blocked']:
                    why = f'{c.name} descartou um quadro de deauth sem assinatura válida (PMF): parecia vir de {f.name}'
                else:
                    why = f"{c.name} recebeu um deauth (parecia vir de {f.name}) e se desconectou; depois reassociou em {now.name if now else 'nenhum AP'}"
            elif v['blocked']:
                why = f'{a.name} forjou um deauth "vindo" de {f.name}, mas {c.name} descartou: com PMF os quadros de gerência são assinados e o falso não tem a chave'
            else:
                why = f"{a.name} forjou um deauth \"vindo\" de {f.name} e {c.name} se desconectou; depois reassociou em {now.name if now else 'nenhum AP'}"
            self.log_ev(t=t, t1=t, kind='DEAUTH', src=v['atk'], dst=cid, ok=v['blocked'], why=why)
            if self.slow_enough:
                self.flash(c.x, c.y, 'deauth ignorado' if v['blocked'] else 'deauth!', 'green' if v['blocked'] else 'red')
