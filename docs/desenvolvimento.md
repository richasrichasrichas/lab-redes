[← Voltar ao README](../README.md)

# Desenvolvimento

Como rodar do código, a estrutura do projeto, os testes, o lint e como gerar o executável.

## Rodar do código

    pip install -r requirements.txt
    python main.py

A planta é salva sozinha em `~/.config/lab-redes-sem-fio/planta.json`.
Também dá para abrir e salvar em outro arquivo pelo menu Arquivo.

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

## Teste

    pip install -r requirements-dev.txt
    pytest -q                  # roda todos os tests_*.py abaixo, um por teste

Ou cada um sozinho:

    python tests_smoke.py      # motor da simulação
    python tests_netprobe.py   # analisadores de saída (Linux, Windows en/pt), DNS, diagnóstico
    python tests_themes.py     # temas: perfis, importar/exportar, troca em tempo real
    python tests_blueteam.py   # Blue Team: ataques, falsos positivos, falhas de configuração, pontuação e vazamentos
    python tests_levels.py     # níveis, lajes, obstáculos 3D, mapa de calor, corte lateral e diálogo
    python tests_materials.py  # biblioteca de materiais: camadas, perdas, persistência, editor e paleta
    python tests_floorplan.py  # plantas: DXF, DWG (conversor), PDF, imagem, escala e mapa de calor
    python tests_robustez.py   # plantas incompletas ou corrompidas
    python tests_historico.py  # desfazer/refazer e aviso de falha ao salvar

O `tests_smoke.py` roda todos os cenários sem interface e confere ping, AP falso, viagem no tempo, mobilidade e JSON.

Para medir a velocidade do motor (mediana de várias execuções, em tempo de CPU): `python tools/bench.py`.

## Lint

    pip install ruff
    ruff check .           # a configuração está em pyproject.toml

Regras de legibilidade e manutenção (imports ordenados, armadilhas comuns, simplificações, padrões lentos), sem
nada que deixe o laço da simulação mais lento (por isso `min()`/`max()` no lugar de `if` e `zip(strict=True)` ficam
de fora). A dívida de estilo antiga (várias instruções por linha, nomes de uma letra) está listada em `ignore`
para ser reativada aos poucos.

## Executável (Linux e Windows)

    pip install -r requirements.txt pyinstaller
    python build.py            # gera dist/LabRedesSemFio (ou .exe no Windows)

**AppImage (Linux):** `tools/build_appimage.sh` monta o AppDir (`packaging/`) com o app em modo pasta e gera
`dist/LabRedesSemFio-x86_64.AppImage`. Precisa do `appimagetool` no PATH (ou `APPIMAGETOOL=/caminho`).
O workflow do GitHub também gera o AppImage e o publica na Release, usando o `appimagetool` **1.9.1** com o
SHA‑256 conferido (para trocar de versão, atualize `APPIMAGETOOL_VERSION` e `APPIMAGETOOL_SHA256` no workflow).
Para rodar: `chmod +x` no arquivo e executar.

O PyInstaller não cruza plataformas: o executável do Windows precisa ser gerado no Windows
(`python build.py` lá) ou pelo workflow `.github/workflows/build.yml`, que gera os dois
(Linux e Windows) ao enviar uma tag `v*` ou rodar o workflow manualmente. O ícone sai de
`tools/make_icon.py`.

