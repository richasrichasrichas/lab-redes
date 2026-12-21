# Laboratório de redes sem fio

[![Testes](https://github.com/richasrichasrichas/lab-redes/actions/workflows/testes.yml/badge.svg)](https://github.com/richasrichasrichas/lab-redes/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![Plataformas](https://img.shields.io/badge/Linux%20%C2%B7%20Windows-informational)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE)

**Monte uma rede Wi‑Fi como no Packet Tracer e veja o que acontece no ar, microssegundo a microssegundo.**
Um simulador de desktop para estudar camada física e acesso ao meio: aparelhos disputando o canal,
paredes que enfraquecem o sinal, interferência, roaming e até um atacante rondando a sua rede.

![Uma pessoa andando pelo andar: o celular troca do AP 1 para o AP 2 enquanto o mapa de calor mostra o sinal](assets/demo.gif)

<sub>Cenário “Pessoa andando”: o celular atravessa o andar e troca de AP (roaming).</sub>

## O que dá para fazer

- **Montar a planta e ver o sinal.** Arraste APs, roteadores, notebooks e celulares sobre uma planta de 60 × 36 m,
  desenhe paredes de vários materiais e acompanhe o mapa de calor de sinal, SINR, taxa e células.
- **Ver o ar funcionando.** CSMA/CA com passo de 1 µs: backoff, colisões, RTS/CTS, ACK e retransmissão.
  Pause, volte e avance evento por evento na linha do tempo.
- **Provocar problemas de verdade.** Micro‑ondas, Bluetooth, canais sobrepostos, nós ocultos, AP falso (*evil twin*),
  deauth forjado, pessoas andando e trocando de AP.
- **Treinar defesa (Blue Team).** Um chamado de helpdesk chega só com o sintoma; você investiga, diz o que está
  acontecendo e resolve, sem derrubar a rede. Nem todo alerta é ataque.
- **Medir a sua rede de verdade e brincar com ela.** O teste mede Wi‑Fi, latência, DNS e velocidade, e leva o resultado
  (seu roteador e as redes vizinhas) para o simulador.
- **Estudar por andares.** Níveis com lajes, forro, dutos e vigas, corte lateral e paredes em camadas, no estilo BIM.
- **Usar a planta do seu prédio.** Importe PDF, DXF, DWG ou imagem como fundo, na escala certa.

## Laboratórios prontos

Escolha na lista **Cenário**, no topo da janela. Cada um prepara uma situação e diz o que tentar.

| Cenário | O que ensina |
|---|---|
| **Dois pontos** | Distância, perda no caminho, SNR e taxa; o custo de uma parede |
| **Vários clientes num AP** | CSMA/CA, backoff e colisões; como a vazão se divide |
| **Nó oculto** | Nó oculto e RTS/CTS |
| **Dois APs no mesmo canal** | Dois APs no mesmo canal dividem o tempo de ar |
| **Canais parcialmente sobrepostos** | Canais parcialmente sobrepostos: pior que o mesmo canal |
| **Efeito de captura** | Efeito de captura: o sinal mais forte sobrevive à colisão |
| **Micro-ondas** | Interferência pulsada do micro‑ondas (2,4 GHz) |
| **Casa com paredes** | Cobertura numa casa: posição do roteador e 2,4 × 5 GHz |
| **Rede completa (estilo Packet Tracer)** | Rede completa: ping (PDU), cabos, roaming entre APs |
| **AP falso (rogue AP)** | AP falso (evil twin), deauth forjado e defesas (PMF, WPA3, 802.1X) |
| **Bluetooth e Wi‑Fi** | Bluetooth e Wi‑Fi: saltos de frequência e AFH |
| **Pessoa andando (roaming)** | Pessoa andando: roaming, histerese e viagem no tempo |
| **IPAM: planta REV-02 (atual)** | Prédio real em dois pavimentos: 7 rádios de 2,4 GHz para 3 canais |
| **IPAM: planta REV-03 (corrigida)** | O mesmo prédio com APs espalhados, 2,4 GHz enxuto e um canal de 5 GHz por AP |
| **Planta vazia** | Tela em branco para montar a sua própria rede |

O texto completo de cada um está em [docs/cenarios.md](docs/cenarios.md).

## Instalação

**Pelo executável (mais simples).** Baixe o arquivo do seu sistema na
[página de Releases](https://github.com/richasrichasrichas/lab-redes/releases): `.AppImage` no Linux e `.exe` no Windows.
No Linux, dê permissão e rode:

    chmod +x LabRedesSemFio-x86_64.AppImage
    ./LabRedesSemFio-x86_64.AppImage

**Pelo código.**

    git clone https://github.com/richasrichasrichas/lab-redes.git
    cd lab-redes
    pip install -r requirements.txt
    python main.py

A planta é salva sozinha em `~/.config/lab-redes-sem-fio/planta.json`, e você continua de onde parou.

### Requisitos

- **Python 3.11 ou mais novo** (só para rodar pelo código).
- **Linux ou Windows**, testados a cada versão no CI. O macOS não foi testado.
- **DWG** precisa de um conversor externo ([LibreDWG](https://www.gnu.org/software/libredwg/) ou ODA File Converter);
  DXF, PDF e imagens funcionam sem nada extra.

### Problemas comuns

- **No Linux o app não abre e fala do plugin “xcb” do Qt.** Faltam bibliotecas do sistema. No Debian e no Ubuntu, são as mesmas que o CI instala:

      sudo apt install libegl1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-xinerama0

- **O AppImage não executa.** Falta a permissão de execução: `chmod +x` no arquivo.
- **O “Testar minha rede” mostra pouca coisa.** Ele usa `iw`, `nmcli`, `ip`, `ping` e `traceroute` no Linux; instale o que faltar.

## Primeiros passos

1. Abra o app e escolha **Casa com paredes** na lista de cenários.
2. **Arraste o roteador** para o centro da casa e veja o mapa de calor mudar na hora.
3. Troque de **2,4 para 5 GHz** nas propriedades: menos interferência, mas cada parede custa mais sinal.
4. Com a **ferramenta PDU (ping)**, mande um pacote de um aparelho a outro e acompanhe o caminho pelo ar e pelos cabos.
5. Errou? **`Ctrl+Z`** desfaz e **`Ctrl+Shift+Z`** refaz.

O passeio completo, com mais passos, está em [docs/primeiros-passos.md](docs/primeiros-passos.md), e as teclas em
[docs/atalhos.md](docs/atalhos.md). Atalhos que valem decorar: `Espaço` pausa, `←` `→` andam evento por evento, `Ctrl+T` testa a sua rede e
`Ctrl+Shift+B` abre o Blue Team.

## Privacidade

O “Testar minha rede” só envia pings e consultas DNS a servidores públicos (Cloudflare e Google) e baixa um arquivo da
Cloudflare para medir a velocidade. **Nada do seu computador é enviado.** Detalhes em
[docs/testar-minha-rede.md](docs/testar-minha-rede.md).

## Status

O projeto está na série **0.1** e evolui rápido: o [CHANGELOG](CHANGELOG.md) registra o que mudou. É uma ferramenta de **estudo**: o modelo
é didático e não serve para projetar uma rede real (veja os limites em [docs/modelo-fisico.md](docs/modelo-fisico.md)).

## Documentação

| Se você quer… | Leia |
|---|---|
| **Aprender** a usar | [Primeiros passos](docs/primeiros-passos.md) |
| **Fazer** uma tarefa | [Importar planta](docs/importar-planta.md) · [Testar minha rede](docs/testar-minha-rede.md) · [Blue Team](docs/blue-team.md) · [Níveis e materiais](docs/niveis-e-materiais.md) · [Temas](docs/temas.md) |
| **Consultar** | [Atalhos](docs/atalhos.md) · [Cenários](docs/cenarios.md) · [Estrutura do código](docs/estrutura-do-codigo.md) |
| **Entender** como funciona | [O modelo físico](docs/modelo-fisico.md) |
| **Desenvolver** | [Desenvolvimento](docs/desenvolvimento.md) · [CONTRIBUTING](CONTRIBUTING.md) |

O índice completo fica em [docs/README.md](docs/README.md).

## Contribuindo

Relatos de bug, ideias e pull requests são bem‑vindos. O passo a passo para preparar o ambiente, rodar `ruff check .` e
`pytest -q` e seguir as convenções está em [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

[MIT](LICENSE). Os executáveis incluem o PyQt6, distribuído sob GPL v3; quem redistribui os binários deve cumprir esses termos.

## Origem

Esta é a versão desktop do “Laboratório de redes sem fio”, que nasceu como uma página HTML única.
