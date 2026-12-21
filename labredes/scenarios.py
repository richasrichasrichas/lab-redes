"""Cenários prontos."""
import math


def _snap(v):
    return round(v * 2) / 2


def _dois(L):
    L.add_dev('ap', 26, 18, ch=6)
    L.add_dev('laptop', 38, 21, load='mid')


def _muitos(L):
    L.add_dev('ap', 30, 18, ch=6)
    for k in range(8):
        a = k / 8 * math.pi * 2
        L.add_dev('phone' if k % 2 else 'laptop', _snap(30 + math.cos(a) * 11), _snap(18 + math.sin(a) * 10), load='sat')


def _oculto(L):
    L.add_dev('ap', 30, 5, ch=6)
    L.add_wall(30, 10, 30, 35, 'metal')
    L.add_dev('laptop', 6, 33, name='Notebook A', load='sat')
    L.add_dev('laptop', 54, 33, name='Notebook B', load='sat')


def _cocanal(L):
    L.add_dev('ap', 17, 18, ch=6)
    L.add_dev('ap', 43, 18, ch=6)
    for x, y in [(9, 10), (11, 27), (22, 25)]:
        L.add_dev('laptop', x, y, load='sat')
    for x, y in [(51, 10), (49, 27), (38, 25)]:
        L.add_dev('phone', x, y, load='sat')


def _parcial(L):
    L.add_dev('ap', 17, 18, ch=6)
    L.add_dev('ap', 43, 18, ch=8)
    for x, y in [(8, 10), (28, 26), (26, 8)]:
        L.add_dev('laptop', x, y, load='sat')
    for x, y in [(52, 10), (33, 10), (34, 28)]:
        L.add_dev('phone', x, y, load='sat')


def _captura(L):
    L.add_dev('ap', 8, 18, ch=1)
    L.add_wall(16, 20.5, 16, 34, 'metal')
    L.add_dev('laptop', 10, 26, name='Notebook A', load='sat')
    L.add_dev('laptop', 52, 14, name='Notebook B', load='sat')


def _micro(L):
    L.add_dev('ap', 18, 16, ch=9)
    L.add_dev('microwave', 34, 22)
    L.add_dev('laptop', 30, 26, load='heavy')
    L.add_dev('phone', 38, 14, load='heavy')
    L.add_dev('laptop', 10, 24, load='heavy')


def _casa(L):
    L.M['env']['n'] = 2.6
    B = 'brick'
    for w in [(16, 8, 44, 8, B), (44, 8, 44, 28, B), (44, 28, 16, 28, B), (16, 28, 16, 8, B), (30, 8, 30, 15, B),
              (30, 15, 30, 18, 'wood'), (30, 18, 30, 28, B), (30, 18, 37, 18, 'drywall'), (39, 18, 44, 18, 'drywall'),
              (37, 8, 37, 13, 'concrete'), (37, 13, 44, 13, 'concrete'), (18, 24, 21, 24, 'metal'), (23, 8, 27, 8, 'glass')]:
        L.add_wall(*w)
    L.add_dev('wrouter', 18, 10, name='Roteador', ch=6)
    L.add_dev('laptop', 40, 24, name='Notebook quarto', load='mid')
    L.add_dev('phone', 41, 15, name='Celular', load='light')
    L.add_dev('laptop', 20, 26, name='TV', load='heavy', dir='down')


def _rede(L):
    net, r, sw = L.add_dev('cloud', 6, 5), L.add_dev('router', 16, 5), L.add_dev('switch', 30, 5)
    pc, sv = L.add_dev('pc', 40, 5), L.add_dev('server', 52, 5, name='Servidor')
    a1, a2 = L.add_dev('ap', 16, 22, ch=1), L.add_dev('ap', 44, 22, ch=11)
    for a, b in [(net, r), (r, sw), (sw, pc), (sw, sv), (sw, a1), (sw, a2)]:
        L.add_cable(a.id, b.id)
    L.add_dev('laptop', 22, 28, load='light')
    L.add_dev('phone', 50, 29, load='light', name='Celular')
    L.add_dev('laptop', 9, 30, load='off', name='Notebook 2')
    L.add_wall(30, 14, 30, 36, 'drywall')


def _rogue(L):
    sw, sv = L.add_dev('switch', 14, 5), L.add_dev('server', 26, 5, name='Servidor')
    a1 = L.add_dev('ap', 10, 18, ch=1, ssid='Empresa')
    L.add_cable(sw.id, sv.id)
    L.add_cable(sw.id, a1.id)
    net = L.add_dev('cloud', 54, 6, name='Internet atacante')
    rg = L.add_dev('ap', 44, 22, name='AP falso', ch=11, ssid='Empresa', rogue=True, on=False, txp=23)
    L.add_cable(net.id, rg.id)
    L.add_dev('laptop', 20, 24, name='Notebook 1', ssid='Empresa', load='light')
    L.add_dev('laptop', 26, 18, name='Notebook 2', ssid='Empresa', load='light')
    L.add_dev('phone', 40, 30, name='Celular', ssid='Empresa', load='light')
    L.add_wall(32, 0, 32, 14, 'brick')


def _bt(L):
    L.add_dev('ap', 30, 12, ch=6)
    L.add_dev('laptop', 26, 28, load='heavy', dir='both')
    L.add_dev('laptop', 40, 20, load='heavy', dir='both')
    L.add_dev('phone', 30, 25, name='Celular', load='mid', dir='down')
    L.add_dev('bt', 33, 27, afh=False)


def _movel(L):
    L.add_dev('ap', 10, 18, ch=1)
    L.add_dev('ap', 50, 18, ch=11)
    L.add_wall(24, 8, 36, 8, 'brick')
    L.add_wall(30, 8, 30, 20, 'brick')
    L.add_dev('laptop', 8, 28, load='light')
    L.add_dev('laptop', 52, 28, load='light')
    L.add_dev('walker', 6, 12, name='Pessoa', load='mid', dir='down', route=[[6, 12], [26, 4], [34, 14], [54, 12]], mspeed=3)


# ---------------------------------------------------------------- IPAM case study (two floors, 7 dual-band APs)
_IPAM_X, _IPAM_Y = 17, 14        # building origin on the 60 x 36 m plan
_IPAM_WALLS = {
    'sup': [(0, 1.5, 14.1, 1.5), (0, 1.5, 0, 6.5), (0, 6.5, 21.1, 6.5), (3.0, 1.5, 3.0, 3.8), (0, 3.8, 14.1, 3.8),
            (14.1, 0, 14.1, 3.8), (14.1, 0, 21.1, 0), (14.1, 3.7, 21.1, 3.7), (17.4, 3.7, 17.4, 6.5), (21.1, 0, 21.1, 6.5),
            (22.1, 0, 22.1, 6.5), (21.1, 0, 25.5, 0), (25.5, 0, 25.5, 6.5), (21.1, 6.5, 25.5, 6.5), (22.1, 2.2, 25.5, 2.2),
            (22.1, 4.4, 25.5, 4.4)],
    'inf': [(0, 0, 22.1, 0), (0, 0, 0, 6.5), (0, 6.5, 25.4, 6.5), (25.4, 3.7, 25.4, 6.5), (22.1, 0, 22.1, 3.7),
            (22.1, 3.7, 25.4, 3.7), (2.8, 0, 2.8, 3.1), (5.3, 0, 5.3, 3.1), (8.1, 0, 8.1, 3.7), (11.1, 0, 11.1, 3.7),
            (0, 3.1, 8.1, 3.1), (0, 3.7, 22.1, 3.7), (7.8, 3.7, 7.8, 6.5), (9.9, 3.7, 9.9, 6.5), (17.5, 3.7, 17.5, 6.5)],
}
_IPAM_RACK = {'sup': (9.6, 3.0), 'inf': (8.8, 2.2)}
# clients from the 21/12 reading (13 active), spread over the rooms
_IPAM_CLIENTS = {
    'sup': [('laptop', 23.8, 1.1), ('phone', 24.6, 3.3), ('laptop', 23.0, 5.4), ('phone', 18.0, 2.0), ('laptop', 19.2, 5.2),
            ('phone', 6.0, 5.4), ('laptop', 12.0, 5.0)],
    'inf': [('laptop', 1.4, 1.2), ('laptop', 4.0, 1.2), ('phone', 3.0, 5.6), ('laptop', 14.0, 5.6), ('phone', 21.0, 5.6),
            ('laptop', 16.0, 1.6)],
}
# AP: (floor, name, x, y, 2.4 GHz (ch, dBm) or None, 5 GHz (ch, dBm) or None)
_IPAM_REV02 = [
    ('sup', 'SUP-01 INVESTIMENTO', 2.2, 2.7, (6, 15), (36, 10)),
    ('sup', 'SUP-02 COBEP/SUPRE', 17.5, 1.4, (1, 15), (36, 13)),
    ('sup', 'SUP-03 PRESIDENTE', 16.4, 5.0, (6, 22), (48, 17)),
    ('sup', 'SUP-04 CORREDOR_COADI', 22.8, 3.3, (6, 14), (40, 16)),
    ('inf', 'INF-01 ATEND-FOLHA/ASJUR', 2.8, 1.6, (1, 15), (36, 10)),
    ('inf', 'INF-02 VISITANTES-1', 5.3, 5.0, (6, 12), None),
    ('inf', 'INF-03 VISITANTES-2', 19.6, 5.0, (1, 12), None),
]
_IPAM_REV03 = [
    ('sup', 'SUP-01 INVESTIMENTO', 5.5, 5.0, (6, 9), (44, 10)),
    ('sup', 'SUP-02 COBEP/SUPRE', 17.5, 1.4, None, (52, 13)),
    ('sup', 'SUP-03 PRESIDENTE', 11.5, 5.0, None, (149, 17)),
    ('sup', 'SUP-04 CORREDOR_COADI', 22.8, 3.3, (6, 9), (100, 16)),
    ('inf', 'INF-01 ATEND-FOLHA/ASJUR', 2.8, 1.6, (1, 9), (36, 13)),
    ('inf', 'INF-02 VISITANTES-1', 13.5, 5.0, (1, 9), (116, 13)),
    ('inf', 'INF-03 VISITANTES-2', 20.5, 2.0, (11, 9), (132, 13)),
]


def _ipam(L, layout):
    L.M['env']['n'] = 2.6
    inf = L.M['levels'][0]
    inf['name'] = 'Pavimento inferior'
    lv = {'inf': inf['id'], 'sup': L.add_level('Pavimento superior')['id']}
    X, Y = _IPAM_X, _IPAM_Y
    sw = {}
    for f in ('inf', 'sup'):
        for x1, y1, x2, y2 in _IPAM_WALLS[f]:
            L.add_wall(X + x1, Y + y1, X + x2, Y + y2, 'brick', lv=lv[f])
        rx, ry = _IPAM_RACK[f]
        sw[f] = L.add_dev('switch', X + rx, Y + ry, name=f'Switch {f.upper()}', lv=lv[f])
        for kind, x, y in _IPAM_CLIENTS[f]:
            L.add_dev(kind, X + x, Y + y, load='light', lv=lv[f])
    for f, name, x, y, r24, r5 in layout:
        tag = name.split(' ')[0]
        for band, r, dx in (('2.4', r24, 0), ('5', r5, .9)):   # the 5 GHz radio is drawn beside the 2.4 GHz one
            if r:
                ap = L.add_dev('ap', X + x + dx, Y + y, name=f"{tag} ({band.replace('.', ',')})", band=band, ch=r[0], txp=r[1],
                               lv=lv[f], z=2.8)
                L.add_cable(sw[f].id, ap.id)
    L.M['lv'] = lv['inf']


SCEN = {
    'dois': ('Dois pontos', 'Um notebook e um AP. Arraste o notebook para longe e veja o sinal, a SNR e a taxa caírem no painel. Desenhe uma parede entre os dois e veja quanto ela tira.', _dois),
    'muitos': ('Vários clientes num AP', 'Oito aparelhos enviando sem parar para o mesmo AP. Eles se revezam pelo CSMA/CA; quando dois sorteiam o mesmo slot de backoff, colidem. Veja na aba Estatísticas como a vazão se divide e quantas colisões aparecem. Apague alguns e compare.', _muitos),
    'oculto': ('Nó oculto', 'Os dois notebooks alcançam o AP, mas a parede de metal impede que um escute o outro (linha vermelha). Nenhum percebe quando o outro transmite e os quadros se sobrepõem no AP. Selecione cada notebook, ligue o RTS/CTS e compare as colisões na aba Estatísticas.', _oculto),
    'cocanal': ('Dois APs no mesmo canal', 'Os dois APs estão no canal 6 e se escutam: as duas células dividem o mesmo tempo de ar como se fossem uma só. Mude o AP 2 para o canal 1 ou 11 e veja a vazão total subir. Use a camada "Células" para ver a área compartilhada (hachurada).', _cocanal),
    'parcial': ('Canais parcialmente sobrepostos', 'AP 1 no canal 6 e AP 2 no canal 8: os canais se cruzam pela metade. Um não reconhece o preâmbulo do outro e por isso não espera a vez, mas a energia vaza e estraga quadros. Compare com o canal 6 (mesmo canal) e com o 11 (sem sobreposição) olhando a camada SINR e as colisões.', _parcial),
    'captura': ('Efeito de captura', 'O Notebook A está pertinho do AP; o B está longe e escondido de A por uma parede de metal. Quando os dois transmitem ao mesmo tempo, o AP fica com o sinal mais forte: os quadros de A sobrevivem e os de B se perdem. Veja "captura" na aba Eventos e compare o sucesso dos dois em Estatísticas.', _captura),
    'micro': ('Micro-ondas', 'O micro-ondas emite em torno de 2,45 GHz e liga e desliga 60 vezes por segundo, sem escutar o canal. Com o AP no canal 9, os quadros perto dele sofrem (veja a linha do micro-ondas na linha do tempo). Mude o AP para o canal 1, para 5 GHz, ou desligue o micro-ondas.', _micro),
    'casa': ('Casa com paredes', 'O roteador está num canto da casa. Veja os pontos fracos atrás do banheiro e da geladeira. Arraste o roteador para o centro e troque entre 2,4 e 5 GHz: 5 GHz tem mais canais livres, mas perde mais em cada parede.', _casa),
    'rede': ('Rede completa (estilo Packet Tracer)', 'Internet, roteador, switch, dois APs (canais 1 e 11), um PC e um servidor. Use a ferramenta PDU: clique no Celular e depois no Servidor para mandar um ping e acompanhe o envelope. Arraste o Notebook de um AP até o outro para ver o roaming.', _rede),
    'rogue': ('AP falso (rogue AP)', 'A empresa tem o AP 1 oficial (rede “Empresa”, WPA2 com senha). O AP falso está desligado. Selecione-o e ligue: o Celular, mais perto dele, troca de AP sozinho. Depois ligue o deauth forjado e veja os outros caírem também. Teste as defesas no AP 1 (PMF, WPA3, 802.1X) e acompanhe as abas Diagnóstico e Eventos. Mande um ping de um aparelho preso no AP falso até o Servidor: o atacante lê o pacote, mas ele não chega, porque o AP falso só tem a internet dele. Ligue o AP falso no switch com a ferramenta Cabo para ver o outro tipo de rogue: a porta aberta para a rede interna.', _rogue),
    'bt': ('Bluetooth e Wi‑Fi', 'Um fone Bluetooth tocando música perto do Celular, ao lado de um AP no canal 6 cheio de tráfego. O AFH está desligado: o fone pula pelos 79 canais e às vezes cai em cima do canal 6 (blocos azuis riscados na linha do tempo, linhas "BT" na aba Eventos). Selecione o fone, ligue o AFH e veja os canais do Wi‑Fi saírem da lista. Mude o AP para 5 GHz e os dois deixam de se encontrar.', _bt),
    'movel': ('Pessoa andando (roaming)', 'Uma pessoa com celular atravessa o andar indo e voltando entre o AP 1 (canal 1) e o AP 2 (canal 11), passando atrás de uma parede de tijolo. Acompanhe a taxa caindo, o roaming quando o outro AP fica 6 dB mais forte, e use ⏮ ou a barra de histórico para voltar no tempo e rever um momento. Selecione a pessoa para mudar a velocidade ou desenhar outra rota.', _movel),
    'ipam-rev02': ('IPAM: planta REV-02 (atual)', 'Os 7 APs do estudo de caso IPAM como estão hoje, nos dois pavimentos. São 7 rádios de 2,4 GHz para 3 canais, e os 5 GHz ficam todos no bloco 36–48. Ligue a camada Células e troque de pavimento: as células de 2,4 GHz se sobrepõem por toda parte, inclusive através da laje. Compare com o cenário REV-03. O simulador usa canais de 20 MHz. APs: SUP-01 INVESTIMENTO, SUP-02 COBEP/SUPRE, SUP-03 PRESIDENTE, SUP-04 CORREDOR_COADI, INF-01 ATEND, INF-02 VISITANTES-1 e INF-03 VISITANTES-2; cada AP aparece como dois rádios, (2,4) e (5).', lambda L: _ipam(L, _IPAM_REV02)),
    'ipam-rev03': ('IPAM: planta REV-03 (corrigida)', 'A mesma rede com as correções da simulação: SUP-01 e SUP-03 espalhados pela secretaria de cima, INF-02 e INF-03 pelas secretarias de baixo, 2,4 GHz desligado em SUP-02 e SUP-03, potência de 2,4 GHz em 9 dBm e cada rádio de 5 GHz num canal próprio. Os dois APs de visitantes já aparecem trocados por modelos de duas bandas. Compare as camadas Células e SINR com a REV-02.', lambda L: _ipam(L, _IPAM_REV03)),
    'vazio': ('Planta vazia', 'Monte sua rede: escolha um aparelho na barra e clique na planta. Paredes: escolha um material e arraste. Cabos: ferramenta Cabo, depois dois aparelhos com fio.', lambda L: None),
}
