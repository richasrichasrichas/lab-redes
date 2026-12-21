[← Documentação](README.md)

# Os 15 cenários prontos

Escolha na lista **Cenário**, no topo da janela. Cada um prepara uma situação e diz, na faixa de dica, o que tentar.

| Cenário | O que ensina |
|---|---|
| [Dois pontos](#dois) | Distância, perda no caminho, SNR e taxa; o custo de uma parede |
| [Vários clientes num AP](#muitos) | CSMA/CA, backoff e colisões; como a vazão se divide |
| [Nó oculto](#oculto) | Nó oculto e RTS/CTS |
| [Dois APs no mesmo canal](#cocanal) | Dois APs no mesmo canal dividem o tempo de ar |
| [Canais parcialmente sobrepostos](#parcial) | Canais parcialmente sobrepostos: pior que o mesmo canal |
| [Efeito de captura](#captura) | Efeito de captura: o sinal mais forte sobrevive à colisão |
| [Micro-ondas](#micro) | Interferência pulsada do micro‑ondas (2,4 GHz) |
| [Casa com paredes](#casa) | Cobertura numa casa: posição do roteador e 2,4 × 5 GHz |
| [Rede completa (estilo Packet Tracer)](#rede) | Rede completa: ping (PDU), cabos, roaming entre APs |
| [AP falso (rogue AP)](#rogue) | AP falso (evil twin), deauth forjado e defesas (PMF, WPA3, 802.1X) |
| [Bluetooth e Wi‑Fi](#bt) | Bluetooth e Wi‑Fi: saltos de frequência e AFH |
| [Pessoa andando (roaming)](#movel) | Pessoa andando: roaming, histerese e viagem no tempo |
| [IPAM: planta REV-02 (atual)](#ipam-rev02) | Dois pavimentos reais: 7 rádios de 2,4 GHz para 3 canais, todo o 5 GHz no mesmo bloco |
| [IPAM: planta REV-03 (corrigida)](#ipam-rev03) | O mesmo prédio corrigido: APs espalhados, 2,4 GHz enxuto, um canal de 5 GHz por AP |
| [Planta vazia](#vazio) | Tela em branco para montar a sua própria rede |

## Dois pontos
<a id="dois"></a>

Um notebook e um AP. Arraste o notebook para longe e veja o sinal, a SNR e a taxa caírem no painel. Desenhe uma parede entre os dois e veja quanto ela tira.

## Vários clientes num AP
<a id="muitos"></a>

Oito aparelhos enviando sem parar para o mesmo AP. Eles se revezam pelo CSMA/CA; quando dois sorteiam o mesmo slot de backoff, colidem. Veja na aba Estatísticas como a vazão se divide e quantas colisões aparecem. Apague alguns e compare.

## Nó oculto
<a id="oculto"></a>

Os dois notebooks alcançam o AP, mas a parede de metal impede que um escute o outro (linha vermelha). Nenhum percebe quando o outro transmite e os quadros se sobrepõem no AP. Selecione cada notebook, ligue o RTS/CTS e compare as colisões na aba Estatísticas.

## Dois APs no mesmo canal
<a id="cocanal"></a>

Os dois APs estão no canal 6 e se escutam: as duas células dividem o mesmo tempo de ar como se fossem uma só. Mude o AP 2 para o canal 1 ou 11 e veja a vazão total subir. Use a camada "Células" para ver a área compartilhada (hachurada).

## Canais parcialmente sobrepostos
<a id="parcial"></a>

AP 1 no canal 6 e AP 2 no canal 8: os canais se cruzam pela metade. Um não reconhece o preâmbulo do outro e por isso não espera a vez, mas a energia vaza e estraga quadros. Compare com o canal 6 (mesmo canal) e com o 11 (sem sobreposição) olhando a camada SINR e as colisões.

## Efeito de captura
<a id="captura"></a>

O Notebook A está pertinho do AP; o B está longe e escondido de A por uma parede de metal. Quando os dois transmitem ao mesmo tempo, o AP fica com o sinal mais forte: os quadros de A sobrevivem e os de B se perdem. Veja "captura" na aba Eventos e compare o sucesso dos dois em Estatísticas.

## Micro-ondas
<a id="micro"></a>

O micro-ondas emite em torno de 2,45 GHz e liga e desliga 60 vezes por segundo, sem escutar o canal. Com o AP no canal 9, os quadros perto dele sofrem (veja a linha do micro-ondas na linha do tempo). Mude o AP para o canal 1, para 5 GHz, ou desligue o micro-ondas.

## Casa com paredes
<a id="casa"></a>

O roteador está num canto da casa. Veja os pontos fracos atrás do banheiro e da geladeira. Arraste o roteador para o centro e troque entre 2,4 e 5 GHz: 5 GHz tem mais canais livres, mas perde mais em cada parede.

## Rede completa (estilo Packet Tracer)
<a id="rede"></a>

Internet, roteador, switch, dois APs (canais 1 e 11), um PC e um servidor. Use a ferramenta PDU: clique no Celular e depois no Servidor para mandar um ping e acompanhe o envelope. Arraste o Notebook de um AP até o outro para ver o roaming.

## AP falso (rogue AP)
<a id="rogue"></a>

A empresa tem o AP 1 oficial (rede “Empresa”, WPA2 com senha). O AP falso está desligado. Selecione-o e ligue: o Celular, mais perto dele, troca de AP sozinho. Depois ligue o deauth forjado e veja os outros caírem também. Teste as defesas no AP 1 (PMF, WPA3, 802.1X) e acompanhe as abas Diagnóstico e Eventos. Mande um ping de um aparelho preso no AP falso até o Servidor: o atacante lê o pacote, mas ele não chega, porque o AP falso só tem a internet dele. Ligue o AP falso no switch com a ferramenta Cabo para ver o outro tipo de rogue: a porta aberta para a rede interna.

## Bluetooth e Wi‑Fi
<a id="bt"></a>

Um fone Bluetooth tocando música perto do Celular, ao lado de um AP no canal 6 cheio de tráfego. O AFH está desligado: o fone pula pelos 79 canais e às vezes cai em cima do canal 6 (blocos azuis riscados na linha do tempo, linhas "BT" na aba Eventos). Selecione o fone, ligue o AFH e veja os canais do Wi‑Fi saírem da lista. Mude o AP para 5 GHz e os dois deixam de se encontrar.

## Pessoa andando (roaming)
<a id="movel"></a>

Uma pessoa com celular atravessa o andar indo e voltando entre o AP 1 (canal 1) e o AP 2 (canal 11), passando atrás de uma parede de tijolo. Acompanhe a taxa caindo, o roaming quando o outro AP fica 6 dB mais forte, e use ⏮ ou a barra de histórico para voltar no tempo e rever um momento. Selecione a pessoa para mudar a velocidade ou desenhar outra rota.

## IPAM: planta REV-02 (atual)
<a id="ipam-rev02"></a>

Os 7 APs do estudo de caso IPAM como estão hoje, nos dois pavimentos. São 7 rádios de 2,4 GHz para 3 canais, e os 5 GHz ficam todos no bloco 36–48. Ligue a camada Células e troque de pavimento: as células de 2,4 GHz se sobrepõem por toda parte, inclusive através da laje. Compare com o cenário REV-03. O simulador usa canais de 20 MHz. APs: SUP-01 INVESTIMENTO, SUP-02 COBEP/SUPRE, SUP-03 PRESIDENTE, SUP-04 CORREDOR_COADI, INF-01 ATEND, INF-02 VISITANTES-1 e INF-03 VISITANTES-2; cada AP aparece como dois rádios, (2,4) e (5).

## IPAM: planta REV-03 (corrigida)
<a id="ipam-rev03"></a>

A mesma rede com as correções da simulação: SUP-01 e SUP-03 espalhados pela secretaria de cima, INF-02 e INF-03 pelas secretarias de baixo, 2,4 GHz desligado em SUP-02 e SUP-03, potência de 2,4 GHz em 9 dBm e cada rádio de 5 GHz num canal próprio. Os dois APs de visitantes já aparecem trocados por modelos de duas bandas. Compare as camadas Células e SINR com a REV-02.

## Planta vazia
<a id="vazio"></a>

Monte sua rede: escolha um aparelho na barra e clique na planta. Paredes: escolha um material e arraste. Cabos: ferramenta Cabo, depois dois aparelhos com fio.
