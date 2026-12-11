# Laboratório de redes sem fio

[![Testes](https://github.com/richasrichasrichas/lab-redes/actions/workflows/testes.yml/badge.svg)](https://github.com/richasrichasrichas/lab-redes/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![Plataformas](https://img.shields.io/badge/Linux%20%C2%B7%20Windows-informational)

**Monte uma rede Wi‑Fi como no Packet Tracer e veja o que acontece no ar, microssegundo a microssegundo.**
Um simulador de desktop para estudar camada física e acesso ao meio: aparelhos disputando o canal,
paredes que enfraquecem o sinal, interferência, roaming e até um atacante rondando a sua rede.

![O laboratório com a planta de uma casa, o mapa de calor de sinal e o painel de propriedades](assets/screenshot.png)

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

## Começando

**Pelo executável (mais simples).** Baixe o arquivo do seu sistema na
[página de Releases](https://github.com/richasrichasrichas/lab-redes/releases): `.AppImage` no Linux e `.exe` no Windows.
No Linux, dê permissão e rode:

    chmod +x LabRedesSemFio-x86_64.AppImage
    ./LabRedesSemFio-x86_64.AppImage

**Pelo código.** Precisa de Python 3.11 ou mais novo.

    git clone https://github.com/richasrichasrichas/lab-redes.git
    cd lab-redes
    pip install -r requirements.txt
    python main.py

A planta é salva sozinha em `~/.config/lab-redes-sem-fio/planta.json`, e você continua de onde parou.

## Um tour de três minutos

1. Abra o app e escolha um **cenário** na lista no topo (há 13 prontos; “Casa com paredes” é um bom começo).
2. **Arraste o roteador** para o centro da casa e veja o mapa de calor mudar na hora.
3. Troque de **2,4 para 5 GHz** nas propriedades: menos interferência, mas cada parede custa mais sinal.
4. Use a **ferramenta PDU (ping)** para mandar um pacote de um aparelho a outro e acompanhar o caminho pelo ar e pelos cabos.
5. Errou? **`Ctrl+Z`** desfaz (até 100 passos) e **`Ctrl+Shift+Z`** refaz.
6. Quando se sentir à vontade, experimente o **🛡 Blue Team** ou o **Testar minha rede**.

## Atalhos

| Tecla | Faz |
|---|---|
| `Espaço` | pausa e continua a simulação |
| `←` `→` | volta e avança um evento |
| `Ctrl+Z` · `Ctrl+Shift+Z` | desfaz e refaz |
| `Del` | apaga o item selecionado |
| `Esc` · `Enter` | sai da ferramenta · conclui a rota |
| `Ctrl+T` | testar minha rede |
| `Ctrl+Shift+B` | modo Blue Team |
| `Ctrl+Shift+I` | importar minha rede para o sandbox |
| `Ctrl+Shift+M` | materiais e tipos de parede |
| `Ctrl+Shift+P` | importar planta baixa |
| `Ctrl+Shift+T` | temas de cores |

## Guias

| Guia | Sobre |
|---|---|
| [Modo Blue Team](docs/blue-team.md) | ataques, falsos positivos e falhas de configuração, pontuação e relatório |
| [Testar minha rede](docs/testar-minha-rede.md) | o que o teste mede, como ele vira uma planta e o que é enviado |
| [Níveis, obstáculos 3D e materiais](docs/niveis-e-materiais.md) | andares, lajes, forro, camadas de parede e enchimentos |
| [Importar planta baixa](docs/importar-planta.md) | PDF, DXF, DWG e imagem como fundo, calibração de escala |
| [Temas de cores](docs/temas.md) | temas prontos, os seus próprios e como compartilhar |
| [Desenvolvimento](docs/desenvolvimento.md) | estrutura do código, testes, lint, build e AppImage |

## Contribuindo

Ideias, relatos de bug e pull requests são bem‑vindos. O projeto separa o motor (`labredes/`, sem interface) da
tela (`ui/`, PyQt6), e cada característica mora em um módulo só. Para mexer:

    pip install -r requirements.txt -r requirements-dev.txt
    ruff check .       # lint
    pytest -q          # todos os testes, sem abrir janelas

O mapa completo dos módulos, como criar um cenário ou um caso novo de Blue Team e como gerar o executável
estão em [docs/desenvolvimento.md](docs/desenvolvimento.md).

## Origem

Esta é a versão desktop do “Laboratório de redes sem fio”, que nasceu como uma página HTML única.
