"""Diagnóstico automático da planta."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class DiagnosticsMixin:
    """Constrói a lista de avisos."""

    def build_diag(self):
        out = []
        lp = lambda a, b: self.P(a.id, b.id)
        CLIENTS, APS = self.CLIENTS, self.APS
        for c in CLIENTS:
            ap = self.by_id(self.ASSOC.get(c.id))
            if not ap:
                out.append(('bad', f'{c.name} está sem sinal', f'Nenhum AP chega a {c.name} com pelo menos {dBm(ASSOC_MIN)}. Aproxime um AP ou remova paredes no caminho.'))
                continue
            down, up = lp(ap, c), lp(c, ap)
            rd, ru = self.rate_for(ap.id, c.id), self.rate_for(c.id, ap.id)
            if down - NOISE < 15:
                out.append(('warn', f'{c.name} com sinal fraco', f'Do {ap.name} chegam {dBm(down)} (SNR {fmt(down - NOISE)} dB), então a taxa cai para {rd} Mbps. Quadros mais lentos ocupam o ar por mais tempo e atrasam todos os outros aparelhos do canal.'))
            if rd - ru >= 12:
                out.append(('warn', f'Enlace assimétrico em {c.name}', f'O AP transmite com {ap.txp} dBm e o aparelho com {c.txp} dBm. Por isso a descida sai a {rd} Mbps e a subida só a {ru} Mbps.'))
        for i in range(len(CLIENTS)):
            for j in range(i + 1, len(CLIENTS)):
                a, b = CLIENTS[i], CLIENTS[j]
                if not self.ASSOC.get(a.id) or self.ASSOC.get(a.id) != self.ASSOC.get(b.id):
                    continue
                ab, ba = lp(a, b), lp(b, a)
                if ab < PD and ba < PD:
                    walls = []
                    self.wall_loss(a.x, a.y, b.x, b.y, self.spec(a)['band'], walls, {self.dev_lv(a), self.dev_lv(b)})
                    wtxt = f" ({', '.join(MATS[w['mat']]['name'].lower() for w in walls)} no caminho)" if walls else ''
                    rts = 'o RTS/CTS está ligado nos dois, o que reduz o prejuízo.' if a.rts and b.rts else 'ligue o RTS/CTS nos dois para reduzir colisões.'
                    out.append(('bad', f'Nó oculto: {a.name} e {b.name}', f'Os dois falam com {self.by_id(self.ASSOC[a.id]).name}, mas um recebe o outro com só {dBm(max(ab, ba))}, abaixo dos {dBm(PD)} da detecção de portadora{wtxt}. O CSMA/CA não funciona entre eles: {rts}'))
        for i in range(len(APS)):
            for j in range(i + 1, len(APS)):
                a, b = APS[i], APS[j]
                sa, sb = self.spec(a), self.spec(b)
                if sa['band'] != sb['band']:
                    continue
                p = max(lp(a, b), lp(b, a))
                if same_ch(sa, sb) and p >= PD:
                    out.append(('warn', f'{a.name} e {b.name} dividem o {ch_name(a)}', f'Eles se ouvem com {dBm(p)}, então esperam a vez um do outro: as duas células somam o tempo de ar de um único canal. Se possível, use canais que não se sobreponham (1, 6 e 11 em 2,4 GHz).'))
                elif not same_ch(sa, sb) and ov(sa, sb) > 0.01 and p >= -92:
                    out.append(('bad', f'Sobreposição parcial: {a.name} (canal {a.ch}) e {b.name} (canal {b.ch})', f'Os canais se cruzam em {fmt(ov(sa, sb) * 100)}% da banda. Um não reconhece o preâmbulo do outro (só perceberia acima de {dBm(ED)} de energia; chega {dBm(p + todB(ov(sa, sb)))}), então não esperam a vez e se atrapalham. Isto costuma ser pior que usar o mesmo canal.'))
                elif same_ch(sa, sb) and p < PD and p > -95:
                    out.append(('ok', f'{a.name} e {b.name} reaproveitam o {ch_name(a)}', f'Estão longe o bastante ({dBm(p)}): não precisam esperar um pelo outro. É o reuso de frequência.'))
        for m in [d for d in self.devs if is_noise(d)]:
            if not m.on:
                continue
            sm = self.spec(m)
            hit = [d for d in self.devs if (is_ap(d) or is_client(d)) and self.spec(d) and ov(sm, self.spec(d)) > 0.01 and self.rx_at(m, sm, d.x, d.y, d) + todB(ov(sm, self.spec(d))) > -85]
            if hit:
                out.append(('bad', f'{m.name} interferindo', f"Ele não segue o CSMA/CA: liga e desliga 60 vezes por segundo em torno de 2,45 GHz. Atinge {', '.join(d.name for d in hit)}. Nos canais 1 a 3 o efeito cai muito, e em 5 GHz some."))
        for r in [a for a in APS if is_rogue(a)]:
            official = [a for a in APS if not a.rogue]
            twins = [a for a in official if ssid_of(a) == ssid_of(r)]
            victims = [c for c in CLIENTS if self.ASSOC.get(c.id) == r.id]
            inside = any(self.bfs(r.id, a.id) for a in official)
            sec = sec_of(r)
            if twins:
                t = f'Imita a rede “{ssid_of(r)}” (evil twin): para os aparelhos, é só mais um AP da mesma rede. '
            else:
                t = f'Anuncia um nome próprio (“{ssid_of(r)}”): só entra quem escolher essa rede ou já tiver esse nome salvo. '
            if inside:
                t += f"Está ligado por cabo na rede interna: quem se conecta nele chega aos servidores sem passar pelos controles dos APs oficiais{', e ele nem pede senha' if sec == 'open' else ''}. "
            elif any(k['a'] == r.id or k['b'] == r.id for k in self.M['cables']):
                t += 'Tem uma saída própria por cabo: dá acesso para não levantar suspeita e fica no meio do caminho de tudo. '
            else:
                t += 'Não tem cabo: quem se conectar fica sem acesso a nada, mas o atacante ainda vê o que o aparelho tenta enviar. '
            t += f"Aparelhos conectados nele: {', '.join(c.name for c in victims)}." if victims else 'Nenhum aparelho conectado nele por enquanto.'
            out.append(('bad', f'{r.name}: AP não autorizado (rogue AP)', t))
            refusing = [c for c in CLIENTS if ssid_of(c) == ssid_of(r) and self.refuse(c, r)]
            if refusing:
                out.append(('ok', f'Aparelhos que recusam {r.name}', '; '.join(f'{c.name} ({self.refuse(c, r)})' for c in refusing) + '.'))
            if twins and sec in ('wpa2', 'wpa3') and r.knowsKey:
                out.append(('warn', 'Senha compartilhada não prova quem é a rede', 'Em WPA2/WPA3‑Personal, quem sabe a senha consegue se passar pela rede: o handshake só confere que os dois lados conhecem a mesma senha. O 802.1X (Enterprise) com validação do certificado do servidor é o que prova que o AP é da empresa.'))
            if r.deauth:
                for a in twins:
                    if has_pmf(a):
                        out.append(('ok', f'{a.name} está protegido contra deauth', f"Com PMF{' (obrigatório no WPA3)' if sec_of(a) == 'wpa3' else ''}, os quadros de desassociação são autenticados e os aparelhos descartam os forjados."))
                    else:
                        out.append(('bad', f'{a.name} aceita deauth forjado', f'Sem PMF, qualquer um pode mandar um quadro de "desconecte" fingindo ser o AP. {r.name} usa isso para derrubar os aparelhos e pegá-los na reconexão. Ative o PMF ou use WPA3.'))
            heard = [(a, self.rx_at(r, self.spec(r), a.x, a.y, a)) for a in official]
            heard = [(a, v) for a, v in heard if v >= PD]
            if heard:
                out.append(('ok', 'Detecção pelo rádio (WIDS)', '; '.join(f'{a.name} ouve {r.name} com {dBm(v)}' for a, v in heard) + f".{' '}Varrendo os canais, um sistema de detecção compara o endereço MAC (BSSID) com a lista de APs autorizados e acusa o intruso{', mesmo com o mesmo nome de rede' if twins else ''}."))
            else:
                out.append(('warn', 'Nenhum AP oficial escuta o AP falso', 'Ele está fora do alcance de rádio dos APs oficiais, então a detecção por rádio não o vê.' + (' Ainda dá para achá-lo pelo switch: uma porta com MAC desconhecido, ou 802.1X nas portas com fio, bloqueia aparelhos não autorizados.' if inside else '')))
        if not APS:
            out.append(('warn', 'Nenhum AP na planta', 'Coloque um AP ou um roteador Wi‑Fi para os aparelhos sem fio se conectarem.'))
        if not any(x[0] != 'ok' for x in out) and APS:
            out.append(('ok', 'Nenhum problema de rádio encontrado', 'Todos os aparelhos têm sinal, nenhum par está oculto e os canais não se atrapalham.'))
        self.DIAG = out
        self.diag_dirty = True

