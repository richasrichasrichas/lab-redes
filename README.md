# Laboratório de redes sem fio

Aplicação desktop (Python + PyQt6) que simula uma rede sem fio como no Packet Tracer:
vários aparelhos disputando o canal (CSMA/CA com passo de 1 µs), vários APs, paredes que
atenuam o sinal, interferência (micro-ondas, Bluetooth), roaming, AP falso e pings
atravessando o ar e os cabos. Versão standalone do "Laboratório de redes sem fio" em HTML.

## Rodar

    pip install -r requirements.txt
    python main.py

A planta é salva sozinha em `~/.config/lab-redes-sem-fio/planta.json`.
Também dá para abrir e salvar em outro arquivo pelo menu Arquivo.

Atalhos: `Espaço` pausa/continua · `←` `→` voltam/avançam um evento · `Del` apaga · `Esc` sai da ferramenta · `Enter` conclui a rota.

## Executável (Linux e Windows)

    pip install -r requirements.txt pyinstaller
    python build.py            # gera dist/LabRedesSemFio (ou .exe no Windows)

O PyInstaller não cruza plataformas: o executável do Windows precisa ser gerado no Windows
(`python build.py` lá) ou pelo workflow `.github/workflows/build.yml`, que gera os dois
(Linux e Windows) ao enviar uma tag `v*` ou rodar o workflow manualmente. O ícone sai de
`tools/make_icon.py`.

## Estrutura (um módulo por característica)

`labredes/` é o motor, sem interface; cada arquivo é um *mixin* que `lab.py` junta na classe `Lab`.

| Módulo | Característica |
|---|---|
| `constants.py`, `util.py` | constantes físicas, materiais, tipos de aparelho; formatação pt-BR, tempo de ar |
| `model.py` | aparelho, quadro, transmissão, PDU; adicionar/apagar/serializar a planta |
| `propagation.py` | perda no caminho, paredes, espectro, sobreposição de canais, taxa possível |
| `security.py` | handshake, evil twin, PMF, deauth forjado |
| `association.py` | associação e roaming com histerese, matriz de enlaces |
| `airspace.py` | meio compartilhado: detecção de portadora, SINR, captura, tempo de ar |
| `mac.py`, `traffic.py` | CSMA/CA, backoff, RTS/CTS, ACK, retransmissão; geração de tráfego |
| `bluetooth.py`, `microwave.py` | Bluetooth com AFH; interferência pulsada de 60 Hz |
| `mobility.py` | rotas de pessoas e fones |
| `pdu.py` | pings pelo ar e pelos cabos |
| `diagnostics.py` | avisos automáticos da planta |
| `heatmap.py` | mapas RSSI/SINR/taxa/células, máscaras de cobertura, sonda |
| `timetravel.py` | instantâneos; voltar e avançar eventos |
| `events.py` | lista de eventos e avisos flutuantes |
| `engine.py` | passo de 1 µs, carga de cenários, laço em tempo real |
| `scenarios.py` | os 13 cenários prontos |

`ui/` é a interface PyQt6:

| Módulo | Parte da tela |
|---|---|
| `theme.py`, `canvas2d.py`, `icons.py` | cores claro/escuro; camada tipo canvas 2D; ícones |
| `session.py` | ferramenta, seleção, arrasto e a lógica do mouse |
| `plan_view.py`, `timeline_view.py` | planta e linha do tempo do ar |
| `palette_bar.py`, `time_bar.py`, `ramp_legend.py` | paleta, controle de tempo, legenda do mapa |
| `side_panel.py`, `props_pane.py`, `html_panes.py`, `bt_map.py` | abas da direita |
| `storage.py`, `main_window.py` | salvar/abrir; janela principal |

Para mudar uma característica, mexa só no módulo dela. Para criar um cenário, adicione uma função em
`scenarios.py` e uma entrada em `SCEN`.

## Teste

    python tests_smoke.py

Roda todos os cenários sem interface e confere ping, AP falso, viagem no tempo, mobilidade e JSON.
