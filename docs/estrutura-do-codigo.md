[← Documentação](README.md)

# Estrutura do código

Um módulo por característica: para mudar uma coisa, mexa só no módulo dela.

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
| `theme.py`, `themes.py`, `theme_dialog.py` | aplica o tema em tempo real; perfis prontos, do usuário e importação/exportação (sem Qt); janela de escolha |
| `canvas2d.py`, `icons.py` | camada tipo canvas 2D; ícones |
| `session.py` | ferramenta, seleção, arrasto e a lógica do mouse |
| `plan_view.py`, `timeline_view.py` | planta e linha do tempo do ar |
| `palette_bar.py`, `time_bar.py`, `ramp_legend.py` | paleta, controle de tempo, legenda do mapa |
| `side_panel.py`, `props_pane.py`, `html_panes.py`, `bt_map.py` | abas da direita |
| `storage.py`, `main_window.py` | salvar/abrir; janela principal |

Para mudar uma característica, mexa só no módulo dela. Para criar um cenário, adicione uma função em
`scenarios.py` e uma entrada em `SCEN`.

O Blue Team fica em `labredes/blueteam/` (`topology.py` a rede aleatória, `attacks.py` o catálogo de ataques com sintoma,
dicas, contenção e relatório, `game.py` o NPC, as dicas e a pontuação) e em `ui/blue_dialog.py` e `ui/blue_html.py`.
Para criar um caso novo (ataque, falso positivo ou falha), acrescente um `Attack` em `attacks.py` com `kind`, sintoma,
dicas, `mitigated` e relatório.

A importação de plantas fica em `floorplan/` (sem Qt: `dxf.py` leitura e recorte, `dwg.py` conversor externo, `geometry.py` escala) e em
`ui/floorplan_dialog.py` e `ui/floorplan_render.py` (PDF, imagem e desenho). Tudo entra só como imagem de fundo, que mora em `lab.M['under']`.
