"""Catálogo de ataques do NPC. Cada ataque age sobre a rede usando os mecanismos reais da simulação."""
import math
from dataclasses import dataclass, field
from typing import Callable

from ..model import ap_on, has_pmf, is_ap, is_client, sec_of, ssid_of
from ..constants import PD
from ..propagation import ov, same_ch
from .topology import CORP, GUEST, clamp_xy, near

VISITORS = ['Visitante', 'Prestador de serviço', 'Entregador', 'Terceirizado']


@dataclass
class Attack:
    id: str
    name: str
    level: int                      # a partir de qual dificuldade pode sair
    symptom: str                    # o chamado do helpdesk: só o sintoma, nunca a causa
    hints: list
    setup: Callable                 # (lab, rng, ctx) -> None; cria os aparelhos do atacante (marcados npc)
    mitigated: Callable             # (lab, ctx) -> bool
    report: dict = field(default_factory=dict)
    harden: Callable = None         # (lab, ctx) -> bool: medida preventiva extra (vale pontos)
    harden_text: str = ''
    diag: str = None                # qual alternativa do diagnóstico acerta (padrão: o próprio id)
    benign: bool = False            # falso positivo: nada a conter, e mexer no inocente é erro
    kind: str = 'attack'            # attack | false_positive | misconfig

    def __post_init__(self):
        self.diag = self.diag or self.id


def _npc(lab, kind, x, y, **o):
    return lab.add_dev(kind, x, y, npc=True, **o)


def _visitor(lab, rng, ctx, x, y, npc_name='Mallory', **o):
    ctx['npc_name'] = npc_name
    props = dict(name=rng.choice(VISITORS), ssid='Visitantes', load='off', route=[], mspeed=0)
    props.update(o)
    x, y = clamp_xy(x, y)
    d = _npc(lab, 'walker', x, y, **props)
    lab.flash(d.x, d.y, 'chegou alguém', 'blue')
    return d


def _legit(lab, ids):
    return [d for d in (lab.by_id(i) for i in ids) if d]


def _victims(lab, ctx, ids, n=2):
    """Os clientes mais longe do próprio AP: são os mais fáceis de roubar."""
    cs = []
    for c in _legit(lab, ids):
        ap = lab.by_id(lab.ASSOC.get(c.id))
        cs.append((math.hypot(c.x - ap.x, c.y - ap.y) if ap else 0, c))
    return [c for _, c in sorted(cs, key=lambda t: -t[0])[:n]]


def _rogue_name(rng):
    return 'AP-' + ''.join(rng.choice('0123456789ABCDEF') for _ in range(4))


def _place_ap(lab, rng, victim, name, npc=True, wire=None, **o):
    """Coloca um AP o mais longe possível da vítima, mas perto o bastante para ela trocar de AP."""
    ang = rng.uniform(0, 2 * math.pi)
    make = _npc if npc else lab.add_dev
    for dist in (4, 3, 2, 1.5, 1, .5, 0.):
        x, y = near(victim.x, victim.y, dist, ang)
        r = make(lab, 'ap', x, y, name=name, **o) if npc else make('ap', x, y, name=name, **o)
        if wire:
            lab.add_cable(wire, r.id)
        lab.rebuild()
        if dist == 0 or lab.ASSOC.get(victim.id) == r.id or o.get('deauth'):
            return r
        lab.delete('dev', r.id)


def _place_rogue(lab, rng, victims, **o):
    return _place_ap(lab, rng, victims[0], _rogue_name(rng), rogue=True, txp=23, **o)


# ---------------------------------------------------------------- gêmeo malvado em rede aberta
def _twin_open_setup(lab, rng, ctx):
    vs = _victims(lab, ctx, ctx['guest_clients'], 1)
    r = _place_rogue(lab, rng, vs, ssid=GUEST, sec='open', band='5', ch=44)
    _visitor(lab, rng, ctx, r.x + 1, r.y + 1)
    ctx['rogue'] = r.id


# ---------------------------------------------------------------- gêmeo malvado com a senha vazada
def _twin_psk_setup(lab, rng, ctx):
    vs = _victims(lab, ctx, ctx['clients'], 1)
    r = _place_rogue(lab, rng, vs, ssid=CORP, sec='wpa2', knowsKey=True, band='2.4', ch=6)
    _visitor(lab, rng, ctx, r.x + 1, r.y + 1)
    ctx['rogue'] = r.id


# ---------------------------------------------------------------- deauth em massa
def _deauth_setup(lab, rng, ctx):
    vs = _victims(lab, ctx, ctx['clients'], 2)
    r = _place_rogue(lab, rng, vs, ssid=CORP, sec='wpa2', knowsKey=False, deauth=True, band='2.4', ch=1)
    _visitor(lab, rng, ctx, r.x + 1, r.y + 1)
    ctx['rogue'] = r.id


def _deauth_done(lab, ctx):
    r = lab.by_id(ctx.get('rogue'))
    if not r or r.on is False:
        return True
    return all(v['blocked'] for v in lab.DEAUTH.values())


# ---------------------------------------------------------------- combinado: gêmeo + deauth
def _combo_setup(lab, rng, ctx):
    vs = _victims(lab, ctx, ctx['clients'], 2)
    r = _place_rogue(lab, rng, vs, ssid=CORP, sec='wpa2', knowsKey=True, deauth=True, band='2.4', ch=6)
    _visitor(lab, rng, ctx, r.x + 1, r.y + 1)
    ctx['rogue'] = r.id


def _rogue_off(lab, ctx):
    r = lab.by_id(ctx.get('rogue'))
    return not r or r.on is False


# ---------------------------------------------------------------- interferência deliberada (jammer)
def _jam_hits(lab, m):
    sm = lab.spec(m)
    return [d for d in lab.devs if not d.npc and (is_ap(d) or is_client(d)) and lab.spec(d) and ov(sm, lab.spec(d)) > .01
            and lab.rx_at(m, sm, d.x, d.y, d) > -78]


def _jam_setup(lab, rng, ctx):
    ap = lab.by_id(rng.choice(ctx['aps']))
    x, y = near(ap.x, ap.y, 4, rng.uniform(0, 2 * math.pi))
    m = _npc(lab, 'microwave', x, y, name=f'Fonte-RF-{rng.randint(10, 99)}', txp=20)
    _visitor(lab, rng, ctx, x + 1, y + 1)
    ctx['jammer'] = m.id


def _jam_done(lab, ctx):
    m = lab.by_id(ctx.get('jammer'))
    return not m or m.on is False or not _jam_hits(lab, m)


# ---------------------------------------------------------------- consumo de tempo de ar
def _hog_setup(lab, rng, ctx):
    g = lab.by_id(ctx['guest_ap'])
    x, y = near(g.x, g.y, 3, rng.uniform(0, 2 * math.pi))
    d = _visitor(lab, rng, ctx, x, y, ssid=GUEST, load='sat', dir='both')
    d.name = f'{d.name} (celular)'
    ctx['hog'] = d.id


def _hog_done(lab, ctx):
    d = lab.by_id(ctx.get('hog'))
    return not d or d.load not in ('heavy', 'sat')


# ---------------------------------------------------------------- AP ligado na rede interna
def _wired_setup(lab, rng, ctx):
    sw = lab.by_id(ctx['switch'])
    x, y = clamp_xy(sw.x - rng.uniform(3, 8), 11)
    ssid = f'Setup-{rng.randint(100, 999)}'
    r = _npc(lab, 'ap', x, y, name=_rogue_name(rng), rogue=True, ssid=ssid, sec='open', band='2.4', ch=3, txp=20)
    lab.add_cable(sw.id, r.id)
    v = _visitor(lab, rng, ctx, x, y + 2.5, ssid=ssid, load='light', dir='both')
    ctx['rogue'], ctx['visitor'] = r.id, v.id


def _wired_done(lab, ctx):
    r = lab.by_id(ctx.get('rogue'))
    if not r or r.on is False:
        return True
    return not any(k['a'] == r.id or k['b'] == r.id for k in lab.M['cables'])


ATTACKS = [
    Attack('twin_open', 'Gêmeo malvado em rede aberta', 1,
           'Os convidados da recepção reclamam: o Wi‑Fi “Convidados” conecta, mas as páginas abrem lentas e algumas pedem login de novo.',
           ['Abra a aba Eventos e procure trocas de AP (ROAM) dos aparelhos de visita. Para onde eles foram?',
            'Compare os pontos de acesso do mapa com o inventário autorizado. Algum AP anuncia a rede “Convidados” e não está na lista?',
            'Há um AP que não consta no inventário, com o mesmo nome de rede “Convidados”, mais perto dos celulares das visitas. Selecione-o: quem o instalou?'],
           _twin_open_setup, _rogue_off,
           dict(what='O atacante ligou um AP com o mesmo nome (SSID) da rede de convidados, mais forte e mais perto das vítimas. Como a rede é aberta, o aparelho não tem como saber qual é o verdadeiro e troca para o sinal mais forte: é o chamado <b>evil twin</b>. Tudo o que a vítima envia passa por ele.',
                signs='Aparelhos de convidados trocando de AP (ROAM) para um BSSID que não está no inventário; mesmo SSID anunciado por dois APs de segurança ou canal diferentes.',
                fix='Localizar e remover (ou desligar) o AP não autorizado.',
                prevent='Rede de convidados com isolamento de clientes e portal cativo, sem confiar em dados sensíveis nela; VPN nos aparelhos; varredura periódica de rádio (WIDS) comparando com o inventário.')),
    Attack('hog', 'Consumo abusivo do tempo de ar', 1,
           'A rede de convidados ficou quase inutilizável. Ninguém consegue navegar direito, mas o sinal está bom.',
           ['Abra a aba Estatísticas e compare quanto cada aparelho transmitiu. Um deles se destaca?',
            'Há um aparelho que não consta no inventário transmitindo sem parar na rede “Convidados”. Qual?',
            'O “celular” do visitante está com carga saturada. Selecione-o e veja a propriedade de carga de tráfego.'],
           _hog_setup, _hog_done,
           dict(what='Um aparelho dentro da rede de convidados gera tráfego sem parar. No Wi‑Fi todos dividem o mesmo tempo de ar (CSMA/CA): quanto mais ele transmite, menos sobra para os outros. É uma negação de serviço sem nenhuma técnica sofisticada.',
                signs='Um aparelho com vazão e tentativas muito acima dos demais; a taxa dos outros cai mesmo com bom sinal.',
                fix='Remover o aparelho da rede (banir o MAC, trocar a senha, desassociar) ou limitar a taxa dele.',
                prevent='Limite de banda por cliente, isolamento de convidados e alerta de consumo anormal por aparelho.')),
    Attack('jammer', 'Interferência deliberada (jammer)', 1,
           'O Wi‑Fi cai e volta em pulsos, principalmente numa das salas. Em outra parte do prédio funciona normal.',
           ['Olhe a linha do tempo do ar e a camada de ruído do mapa. Há alguma fonte de energia que não segue o CSMA/CA?',
            'Existe um aparelho de rádio na planta que não está no inventário, perto de um dos APs de 2,4 GHz.',
            'A fonte emite em 2,4 GHz e não escuta o canal. Desligue-a/remova-a, ou mude os APs e clientes afetados para 5 GHz.'],
           _jam_setup, _jam_done,
           dict(what='Um transmissor de ruído foi posto perto de um AP. Ele não escuta o canal antes de transmitir, então os quadros do Wi‑Fi se corrompem enquanto ele está no ar. É o mesmo mecanismo de um micro-ondas, só que de propósito.',
                signs='Perdas e retransmissões que vêm em pulsos e se concentram perto de um ponto; o mapa de ruído mostra uma fonte não inventariada.',
                fix='Localizar e remover a fonte; como medida de contorno, mudar a rede afetada para 5 GHz.',
                prevent='Sensor de espectro, inventário de emissores de RF e rede em 5 GHz para serviços críticos.')),
    Attack('deauth', 'Ataque de deauth (desconexão forçada)', 2,
           'Vários notebooks se desconectam do Wi‑Fi da empresa a cada poucos segundos e reconectam sozinhos. A reunião por vídeo está impossível.',
           ['Abra a aba Eventos e filtre DEAUTH: quem está recebendo? Os quadros vêm sempre dos mesmos aparelhos?',
            'Há um aparelho de rádio que não consta no inventário perto das vítimas. Ele fala com a rede “Empresa” sem ter a senha.',
            'Os quadros de desassociação não são assinados. Procure no AP oficial a opção 802.11w (PMF), ou remova o atacante.'],
           _deauth_setup, _deauth_done,
           dict(what='O atacante manda quadros de <b>deauth</b> falsificados, fingindo ser o AP oficial, e os aparelhos se desconectam. Sem PMF (802.11w) os quadros de gerência não são assinados, então qualquer um consegue forjá-los.',
                signs='Rajadas de DEAUTH para vários aparelhos, reconexões repetidas e um rádio desconhecido ao alcance das vítimas.',
                fix='Ativar PMF nos APs (obrigatório no WPA3) para os clientes descartarem os quadros falsos, e localizar o emissor.',
                prevent='WPA3 ou WPA2 com PMF obrigatório e detecção de deauth em massa (WIDS).'),
           harden=lambda lab, ctx: all(has_pmf(a) for a in _legit(lab, ctx['aps'])),
           harden_text='PMF ativo em todos os APs da empresa'),
    Attack('wired', 'AP não autorizado ligado ao switch', 2,
           'O monitor de rede viu um aparelho novo numa porta do switch e um visitante conseguindo alcançar o Servidor pelo Wi‑Fi sem passar pela empresa.',
           ['Olhe os cabos do Switch. Todos os aparelhos ligados nele constam no inventário?',
            'Há um AP extra ligado ao Switch com uma rede aberta de nome estranho. Mande um ping do aparelho do visitante até o Servidor (ferramenta PDU).',
            'O AP não autorizado está dentro da rede interna. Remova o AP ou desconecte o cabo dele.'],
           _wired_setup, _wired_done,
           dict(what='Alguém ligou um AP aberto numa porta de rede da empresa. Quem se conecta nele chega direto à rede interna, passando por cima de qualquer controle dos APs oficiais. É a porta dos fundos mais comum.',
                signs='Um BSSID desconhecido plugado no switch; um cliente de fora alcançando servidores internos.',
                fix='Desconectar o AP do switch e removê-lo.',
                prevent='Segurança de porta (802.1X/NAC), desligar portas sem uso, VLANs e varredura periódica de APs desconhecidos.')),
    Attack('twin_psk', 'Gêmeo malvado com a senha vazada', 3,
           'Dois notebooks da equipe conectam no Wi‑Fi da empresa mas perdem o acesso ao Servidor. Os outros funcionam normal.',
           ['Abra a aba Eventos e veja os aparelhos que trocaram de AP (ROAM). Para qual AP?',
            'Compare a lista de APs do mapa com o inventário. Há um AP que usa o mesmo nome “Empresa” e não está na lista?',
            'O AP extra tem a senha WPA2 da empresa (vazada). Pergunte-se: um ping de um notebook preso nele chega ao Servidor?'],
           _twin_psk_setup, _rogue_off,
           dict(what='O atacante conhece a senha WPA2 da empresa e criou um AP com o mesmo nome e a mesma segurança. Em WPA2/WPA3‑Personal quem sabe a senha consegue se passar pela rede, e o aparelho prefere o sinal mais forte. O tráfego das vítimas passa por ele.',
                signs='Aparelhos da equipe em um BSSID fora do inventário, sem acesso aos recursos internos; mesmo SSID e segurança em APs diferentes.',
                fix='Remover o AP falso e trocar a senha da rede.',
                prevent='WPA2/3‑Enterprise (802.1X) com validação do certificado do servidor: com ele a senha vazada não basta para se passar pela rede.'),
           harden=lambda lab, ctx: all(a.sec in ('wpa3', 'ent') for a in _legit(lab, ctx['aps'])),
           harden_text='APs da empresa em WPA3 ou 802.1X'),
    Attack('combo', 'Ataque combinado: gêmeo malvado + deauth', 3,
           'A rede da empresa derruba os notebooks e, quando eles voltam, alguns ficam sem acesso aos sistemas internos.',
           ['O padrão tem duas partes: quadros de DEAUTH derrubam os aparelhos, e depois alguns reassociam em outro AP. Qual?',
            'Há um AP que não consta no inventário, com a rede “Empresa”, que faz as duas coisas: derruba os clientes e os recebe.',
            'Remova o AP falso. Depois ative PMF nos APs oficiais (ou use WPA3) para evitar que se repita.'],
           _combo_setup, _rogue_off,
           dict(what='O atacante derruba os aparelhos com deauth forjado e, quando eles procuram a rede de novo, o AP gêmeo dele (com a senha vazada) é o sinal mais forte. É a forma clássica de levar vítimas para um AP falso.',
                signs='DEAUTH em rajadas seguido de ROAM para um BSSID desconhecido.',
                fix='Remover o AP falso; ativar PMF/WPA3 e trocar a senha.',
                prevent='PMF obrigatório, 802.1X com verificação de certificado e WIDS.'),
           harden=lambda lab, ctx: all(has_pmf(a) for a in _legit(lab, ctx['aps'])),
           harden_text='PMF ativo em todos os APs da empresa'),
]


# ================================================================ falsos positivos e falhas de configuração
def _intact(key):
    """Falso positivo: está tudo certo enquanto o inocente continua de pé e ligado."""
    return lambda lab, ctx: (d := lab.by_id(ctx.get(key))) is not None and d.on is not False


def _fp_ap_setup(lab, rng, ctx):
    v = _victims(lab, ctx, ctx['clients'], 1)[0]
    ap = _place_ap(lab, rng, v, 'AP-Copa', npc=False, wire=ctx['switch'], ssid=CORP, sec='wpa2', band='5', ch=149, txp=20)
    ctx['approved'] = ap.id
    ctx['benign'].append(ap.id)
    _visitor(lab, rng, ctx, ap.x + 1, ap.y + 1, npc_name='o técnico contratado')


def _fp_roam_setup(lab, rng, ctx):
    mv = lab.by_id(ctx['mover'])
    aps = [lab.by_id(i) for i in ctx['aps']]
    mv.route, mv.mspeed, mv.mmode = [[aps[0].x, 22.5], [aps[-1].x, 22.5]], 6, 'pingpong'    # passa pela porta (y 20–25)
    mv.x, mv.y = mv.route[0]
    lab.S.mov.pop(mv.id, None)
    ctx['npc_name'] = 'o vendedor'


def _fp_micro_setup(lab, rng, ctx):
    lab.by_id(ctx['micro']).on = True
    ctx['npc_name'] = 'o micro-ondas da copa'


def _cfg_power_setup(lab, rng, ctx):
    ap = lab.by_id(rng.choice(ctx['aps']))
    ap.txp = 2
    ctx['cfg_ap'], ctx['npc_name'] = ap.id, 'alguém da equipe'


def _cfg_power_done(lab, ctx):
    return lab.by_id(ctx['cfg_ap']).txp >= 14


def _cfg_channel_setup(lab, rng, ctx):
    a, b = (lab.by_id(i) for i in ctx['aps'][:2])
    b.ch = a.ch
    ctx['cfg_ap'], ctx['npc_name'] = b.id, 'alguém da equipe'


def _cfg_channel_done(lab, ctx):
    aps = [lab.by_id(i) for i in ctx['aps']]
    for i, a in enumerate(aps):
        for b in aps[i + 1:]:
            sa, sb = lab.spec(a), lab.spec(b)
            if sa['band'] != sb['band']:
                continue
            p = max(lab.P(a.id, b.id), lab.P(b.id, a.id))
            if same_ch(sa, sb) and p >= PD or (not same_ch(sa, sb) and ov(sa, sb) > .01 and p >= -92):
                return False
    return True


def _cfg_sec_setup(lab, rng, ctx):
    ap = lab.by_id(rng.choice(ctx['aps'][1:]))     # nunca o primeiro: é ele que define a segurança "salva" nos aparelhos
    ap.sec = 'open'
    ctx['cfg_ap'], ctx['npc_name'] = ap.id, 'alguém da equipe'


def _cfg_sec_done(lab, ctx):
    secs = {sec_of(lab.by_id(i)) for i in ctx['aps']}
    return len(secs) == 1 and 'open' not in secs


ATTACKS += [
    Attack('fp_roam', 'Falso positivo: celular circulando pelo andar', 1,
           'O sensor alertou: um aparelho da rede “Empresa” trocou de AP várias vezes em poucos segundos. Pode ser ataque de desassociação ou de gêmeo malvado.',
           ['Abra Eventos: as trocas de AP (ROAM) vão de um AP do inventário para outro AP do inventário?',
            'Há desconexões forçadas (DEAUTH) ou algum AP fora do inventário? Veja também se o aparelho está andando pelo mapa.',
            'É o Cel-Marcos atravessando as salas: trocar de AP ao andar é o roaming normal. Sem AP novo e sem deauth, não há ataque.'],
           _fp_roam_setup, _intact('mover'),
           dict(what='O Cel-Marcos é o celular de um vendedor que atravessou o andar. Ao andar, ele se afasta de um AP e se aproxima de outro, e troca quando o novo fica 6 dB mais forte: é o <b>roaming</b>. Várias trocas seguidas parecem ataque num painel de alertas, mas são o funcionamento normal da rede.',
                signs='As trocas seguem o caminho do aparelho, vão sempre de um AP do inventário para outro, e não há deauth nem AP desconhecido.',
                fix='Nenhuma ação: registrar o alerta como falso positivo. Mexer em algo só derrubaria o Wi‑Fi de um funcionário.',
                prevent='Ajustar o sensor para tratar roaming entre APs do inventário como normal e alertar só em troca para um AP desconhecido ou em rajada de deauth.'),
           diag='falso_positivo', benign=True, kind='false_positive'),
    Attack('fp_micro', 'Falso positivo: micro-ondas da copa no almoço', 2,
           'O sensor de espectro detectou uma fonte de interferência pulsada em 2,4 GHz perto da Sala B, e o Wi‑Fi dos notebooks de lá oscila.',
           ['Localize a fonte no mapa e procure-a no inventário. Ela consta lá?',
            'Veja o item “Micro-ondas da Copa” no inventário: para que serve e em que horário é usado?',
            'É um equipamento da empresa em uso normal, no horário do almoço, e nenhum aparelho estranho apareceu. A assinatura é a de um jammer, mas a causa é inocente.'],
           _fp_micro_setup, _intact('micro'),
           dict(what='O micro-ondas da copa, um equipamento da empresa, foi ligado na hora do almoço. Ele emite ruído em 2,4 GHz em pulsos de 60 Hz e não escuta o canal, exatamente como um jammer, mas aqui não há intenção: é só o uso do dia a dia.',
                signs='Mesma assinatura de uma interferência deliberada, porém a fonte está no inventário, no lugar esperado e no horário de uso, e some quando ele desliga.',
                fix='Nenhuma remoção. Se incomodar, migrar os aparelhos da Sala B para 5 GHz ou afastar o AP da copa.',
                prevent='Serviços críticos em 5 GHz e APs longe de fontes de ruído como a copa.'),
           diag='falso_positivo', benign=True, kind='false_positive'),
    Attack('fp_ap', 'Falso positivo: AP novo aprovado pela TI', 2,
           'O sensor de rádio alertou: apareceu um AP novo anunciando a rede “Empresa” e um notebook já trocou para ele. Parece um gêmeo malvado.',
           ['Veja a aba Eventos e selecione o AP novo: ele usa a mesma segurança da rede e está ligado ao Switch?',
            'Leia o inventário até o fim, inclusive a seção “Mudanças aprovadas hoje”.',
            'O AP coincide com a instalação aprovada (nome, rede, canal, segurança e cabo no Switch). Não é ataque: não remova nada.'],
           _fp_ap_setup, _intact('approved'),
           dict(what='A TI instalou o AP-Copa numa mudança aprovada: mesma rede, mesma segurança, ligado ao switch da empresa. O sensor viu um AP novo e alertou, e o notebook trocou para ele só porque está mais perto. Quem apareceu na planta foi o técnico contratado para a instalação.',
                signs='Nome, canal, segurança e cabo batem com uma mudança aprovada no inventário; o AP tem saída pela rede da empresa e nenhum deauth acompanha o alerta.',
                fix='Nenhuma ação: documentar como falso positivo. Remover o AP derrubaria o Wi‑Fi de quem está legitimamente nele.',
                prevent='Ligar o calendário de mudanças ao sensor de rádio (lista de APs autorizados) para que instalações aprovadas não gerem alerta.'),
           diag='falso_positivo', benign=True, kind='false_positive'),
    Attack('cfg_power', 'Falha de configuração: potência do AP muito baixa', 1,
           'Os aparelhos de uma das salas estão com sinal fraco: poucas barras, Wi‑Fi lento e só funciona perto do AP. Ninguém lembra de ter mexido em nada.',
           ['Descubra qual AP atende os aparelhos com sinal fraco (propriedades do aparelho: associado a, sinal recebido).',
            'Compare as propriedades desse AP com o inventário. A potência de transmissão confere?',
            'A potência está muito abaixo da prevista. Ninguém atacou: foi um ajuste errado. Devolva o valor do inventário.'],
           _cfg_power_setup, _cfg_power_done,
           dict(what='Alguém da equipe baixou a potência de transmissão do AP para 2 dBm, talvez ao testar outra coisa, e esqueceu de voltar. O sinal cai muito com a distância e a taxa dos aparelhos despenca. Não há atacante: a causa é uma mudança de configuração.',
                signs='Nenhum aparelho novo, nenhum deauth, nenhum AP fora do inventário: a única diferença é uma propriedade do AP em relação ao inventário.',
                fix='Voltar a potência do AP ao valor do inventário (20 dBm).',
                prevent='Controle de mudanças, comparação automática da configuração com o padrão e alerta quando um AP foge dele.'),
           diag='misconfig', kind='misconfig'),
    Attack('cfg_channel', 'Falha de configuração: dois APs no mesmo canal', 2,
           'O Wi‑Fi de duas salas ficou lento nos horários de pico, embora o sinal esteja ótimo. Os testes de velocidade pioram quando as duas salas estão cheias.',
           ['Compare o canal de cada AP no mapa e nas propriedades com os do inventário.',
            'Dois APs vizinhos usam o mesmo canal: eles se escutam e dividem o mesmo tempo de ar.',
            'Ninguém atacou: um canal foi repetido por engano. Devolva o AP ao canal do inventário, sem sobreposição (1, 6 ou 11).'],
           _cfg_channel_setup, _cfg_channel_done,
           dict(what='O canal de um AP foi trocado por engano e ficou igual ao do vizinho. Os dois se escutam, então esperam a vez um do outro e as duas células passam a dividir o mesmo tempo de ar. O sinal continua ótimo, mas a vazão cai.',
                signs='Sinal bom e Wi‑Fi lento; dois APs com o mesmo canal que não é o do inventário; nenhum aparelho estranho.',
                fix='Devolver o AP ao canal do inventário, ou outro sem sobreposição com os vizinhos.',
                prevent='Gerenciamento central de rádio (canais automáticos) e alerta de canais repetidos entre APs que se escutam.'),
           diag='misconfig', kind='misconfig'),
    Attack('cfg_sec', 'Falha de configuração: AP com segurança diferente', 3,
           'Os notebooks de uma sala não conseguem usar o AP dela: conectam só num AP distante e o Wi‑Fi cai quando eles andam por ali.',
           ['Abra as propriedades de um desses notebooks: ele recusou algum AP? Qual foi o motivo?',
            'O motivo é diferença de segurança em relação à rede salva. Compare a segurança de cada AP com o inventário.',
            'Um AP da empresa está com segurança diferente dos outros (aberta em vez de WPA2). Ninguém atacou: restaure a configuração.'],
           _cfg_sec_setup, _cfg_sec_done,
           dict(what='Um AP da empresa ficou com a rede aberta, talvez após um teste. Como a rede salva nos aparelhos é WPA2, eles recusam esse AP por diferença de segurança e perdem o AP da própria sala. Se o aceitassem, estariam numa rede sem senha.',
                signs='Aparelhos que recusam um AP por “segurança diferente da rede salva”; um AP com segurança diferente dos demais e do inventário; nenhum aparelho estranho.',
                fix='Restaurar a segurança do AP para a do inventário (WPA2).',
                prevent='Modelo de configuração padrão para todos os APs e alerta quando a segurança de um AP diverge do conjunto.'),
           diag='misconfig', kind='misconfig'),
]
BY_ID = {a.id: a for a in ATTACKS}
DIAGNOSES = [(a.id, a.name) for a in ATTACKS if a.kind == 'attack'] + [
    ('falso_positivo', 'Falso positivo: atividade legítima que parece ataque'),
    ('misconfig', 'Falha de configuração: ninguém atacou, algo foi mal ajustado')]
