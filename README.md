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

Atalhos: `Ctrl+Z` desfaz e `Ctrl+Shift+Z` refaz (até 100 passos) · `Espaço` pausa/continua · `←` `→` voltam/avançam um evento · `Del` apaga · `Esc` sai da ferramenta · `Enter` conclui a rota.

## Modo Blue Team (botão 🛡 no topo, Ctrl+Shift+B)
Treino de defesa: uma rede de escritório é gerada ao acaso e, depois de alguns instantes, acontece algo. Pode ser um
**NPC atacante** (um “visitante” que aparece na planta), mas também um **falso positivo** ou uma **falha de
configuração**: nem todo alerta é ataque. Você recebe só o sintoma, como um chamado do helpdesk, e precisa
**investigar, dizer o que está acontecendo e resolver** sem derrubar a rede e sem mexer no que é legítimo.

- **Às cegas de propósito:** o Diagnóstico automático fica desligado e nada na planta se chama “falso” ou “atacante”.
  As pistas são as reais: trocas de AP e desconexões na aba *Eventos*, a aba *Estatísticas*, o mapa de calor, as
  propriedades dos aparelhos e o **inventário autorizado** da janela do SOC (o que está na planta e não consta lá merece atenção).
- **Ataques** (cada um usa os mecanismos reais da simulação): gêmeo malvado em rede aberta, consumo abusivo do tempo de
  ar, interferência deliberada (jammer), deauth em massa, AP não autorizado ligado ao switch, gêmeo malvado com a senha
  vazada e o ataque combinado.
- **Falsos positivos** (parecem ataque, mas é atividade legítima; a resposta certa é não mexer em nada): um celular
  circulando pelo andar (várias trocas de AP), o micro-ondas da copa no almoço (mesma assinatura de um jammer) e um AP
  novo aprovado pela TI (parece gêmeo malvado; está na lista de mudanças aprovadas do inventário). Remover o inocente
  zera a resolução e custa pontos.
- **Falhas de configuração** (sem atacante; a resposta certa é corrigir): potência de um AP muito baixa, dois APs no
  mesmo canal e um AP com segurança diferente dos outros. O inventário traz os valores previstos para comparar.
- A dificuldade (Fácil, Médio, Difícil) muda o tamanho da rede e quais casos podem sair.
- **Resolução:** nos ataques vale remover o aparelho do atacante ou a defesa certa (PMF contra deauth, 5 GHz contra
  interferência, cortar o cabo do AP intruso); nas falhas, desfazer o ajuste errado. Derrubar um AP oficial não conta.
  *Conferir resolução* (liberado depois do diagnóstico, para não entregar se há algo a fazer) diz se funcionou.
- **Pontuação (0 a 100):** diagnóstico (35, −10 por erro), contenção ou resolução (35), rapidez (20), medida preventiva extra (10,
  como ativar PMF ou usar WPA3/802.1X), menos 5 por dica e 10 por aparelho legítimo removido ou desligado. No fim vem o
  relatório: o que o atacante fez, como reconhecer, corrigir e prevenir.
- A sua planta é guardada ao entrar e volta quando você encerra o modo; o arquivo salvo não é tocado durante a rodada.
  A *semente* (#A1B2) repete a mesma rodada.

## Temas de cores (Ferramentas ▸ Aparência e temas de cores…, Ctrl+Shift+T)
A troca vale na hora, sem reiniciar, e fica guardada em `~/.config/lab-redes-sem-fio/tema.json`.

- **Temas prontos:** Claro, Escuro, Oceano, Floresta, Pôr do sol, Noturno, Nord, Solarizado e Alto contraste.
  *Seguir o sistema* escolhe Claro ou Escuro conforme o sistema operacional.
- **Seu próprio perfil:** *Criar meu tema a partir deste* copia o tema escolhido; clique em cada cor (fundo, texto,
  destaque, sucesso, alerta, quadros DATA, RTS/CTS, Bluetooth…) para trocá-la. Dá para renomear e excluir. Os seus
  aparecem na lista com ★.
- **Exportar e importar:** *Exportar perfil…* grava um `.json` com o nome e as cores do tema selecionado;
  *Importar perfil…* lê um arquivo desses (de outra pessoa ou de outro computador) e o adiciona aos seus temas. Perfis
  com cores inválidas são recusados; se faltarem cores além de fundo e texto, o resto é completado.

Formato do perfil (todas as cores em `#rrggbb`):

    {"formato": "lab-redes-tema", "versao": 1, "nome": "Meu tema",
     "cores": {"bg": "#102030", "ink": "#f0f0f0", "accent": "#ff00aa", ...}}

## Testar minha rede (botão no topo, Ctrl+T)

Mede a conexão do próprio computador, pela placa de rede que carrega a rota padrão (Wi‑Fi ou cabo):
placa e endereços, enlace Wi‑Fi (SSID, BSSID, canal, largura, padrão, sinal em dBm, taxas), redes vizinhas e
ocupação dos canais, latência/jitter/perda até o roteador e a internet, conexões TCP, DNS (servidores configurados,
públicos e resolvedor do sistema), caminho até a internet e velocidade de download. O diagnóstico explica o que
achou (sinal fraco, canal disputado, NAT duplo/CGNAT, DNS lento, perda no Wi‑Fi etc.). Dá para copiar ou salvar o
relatório (.txt/.json) e **levar a rede medida para a simulação**: o AP real, este computador e as 5 vizinhas mais
fortes, com os canais e sinais medidos.

**Jogar a situação da sua rede no sandbox** (3 caminhos, todos montam a mesma planta editável):

- **Ferramentas ▸ Importar minha rede para o sandbox** (Ctrl+Shift+I): lê placa, Wi‑Fi, vizinhança e roteador em poucos
  segundos, sem o teste completo, e carrega na hora.
- **Levar para a simulação**, na janela *Testar minha rede*: usa o resultado do teste completo e mostra na dica a
  latência, a perda e os principais achados.
- **Ferramentas ▸ Importar relatório de rede (.json)…**: abre um relatório salvo (até de outro computador) e monta a
  situação dele.

A planta traz o roteador (AP atual) ligado por cabo à Internet, este computador a uma distância estimada pelo sinal
medido, e as 5 redes vizinhas mais fortes nos canais e sinais reais, cada uma com um cliente gerando tráfego. Para
quem está no cabo, monta computador → roteador → Internet. Um ping sai de "Este computador" até a Internet logo ao
carregar. Dali dá para mudar canais, potências e paredes e ver o efeito.

Envia apenas pings e consultas DNS a servidores públicos (Cloudflare, Google); o teste de velocidade baixa um
arquivo da Cloudflare. Nada do computador é enviado. No Linux usa `iw`, `nmcli`, `ip`, `ping` e `traceroute`;
no Windows usa `netsh`, PowerShell e `ping`/`tracert` (saídas em inglês e português).

| Módulo (`netprobe/`) | Faz |
|---|---|
| `proc.py` | executa comandos sem abrir console, saída previsível |
| `sysinfo.py` | placa ativa, IPs, gateway, DNS |
| `wifi.py` | enlace atual e redes vizinhas (iw/nmcli/netsh) |
| `latency.py` | ping, jitter, perda, TCP |
| `dns.py` | consulta direta a cada servidor DNS |
| `route.py` | traceroute/tracert/tracepath |
| `speed.py` | download de teste |
| `analyze.py` | diagnóstico e escolha do canal mais livre |
| `runner.py` | roda tudo em sequência com progresso |
| `to_simulation.py` | monta a situação medida no sandbox (Wi‑Fi com vizinhos, ou cabo) e descreve o resultado |

A interface está em `ui/netprobe_dialog.py`, `ui/net_charts.py`, `ui/net_report_html.py` e `ui/net_worker.py`.

## Níveis e obstáculos 3D (barra “Nível” acima da planta)

O eixo vertical entra na simulação:

- **Níveis (pavimentos):** `+ Nível` acrescenta um andar; os botões trocam o nível em exibição, e “Níveis…” edita nome, cota (altura do piso),
  pé-direito e o **tipo da laje** (um tipo da biblioteca de materiais). Aparelhos, paredes, obstáculos e a planta importada de fundo
  pertencem a um nível; só se mexe no que está no nível em exibição, e o resto aparece esmaecido para alinhar.
- **Altura dos aparelhos:** cada aparelho tem a sua (painel Propriedades, padrão 1,0 m). O mapa de calor é o plano do nível em
  exibição a 1 m do piso, e já inclui APs de outros níveis atravessando as lajes.
- **Obstáculos 3D** (barra de ferramentas, “Obstáculos 3D”): **forro** (arraste uma área), **duto de ar**, **tubulação** e **viga**
  (arraste um traçado). Cada um tem base, topo, largura e perda por travessia em 2,4 e 5 GHz, editáveis. Só atrapalha o sinal que
  passa por ele na altura certa: um AP acima do forro atravessa o forro para atingir quem está embaixo; um duto alto não bloqueia
  o que passa por baixo.
- **Corte lateral:** vista de lado de toda a planta (níveis, lajes, paredes, obstáculos e aparelhos por altura). Clique num nível para exibi-lo.
- **Como o sinal é calculado:** distância em 3D + paredes dos dois níveis (em projeção) + lajes entre os níveis + obstáculos que o
  segmento 3D atravessa. As paredes de níveis intermediários não entram quando o enlace pula mais de um andar.
- Código em `labredes/levels.py` (sem Qt), `ui/level_bar.py` e `ui/section_view.py`.

## Materiais e tipos de parede (Ferramentas ▸ Materiais e tipos de parede…, Ctrl+Shift+M)

Editor no estilo do Revit e de outros programas BIM:

- **Material:** nome, cor e atenuação em **dB por centímetro** (2,4 e 5 GHz). Pode ser marcado como enchimento de miolo.
- **Tipo de parede:** pilha de camadas (material + espessura em cm, com ▲▼ para ordenar). A perda do tipo é a soma de dB/cm × cm
  de cada camada, e o total aparece na hora. Cada tipo ganha seu botão na barra de ferramentas.
- Não dá para excluir material usado em algum tipo, nem tipo usado por paredes da planta. Importar/exportar `.json` e
  “Restaurar padrões” ficam na própria janela.
- A biblioteca é salva **dentro da planta** (plantas sem ela usam os padrões, que reproduzem os valores de antes). Ao aplicar,
  o mapa de calor e as associações são refeitos com as novas perdas.
- Código em `labredes/library.py` (sem Qt) e `ui/material_dialog.py`.

## Enchimento das paredes

Ao selecionar uma parede, o painel Propriedades tem, além do material, o **enchimento do miolo**: fibra de vidro, lã de rocha,
placa acústica, espuma/EPS ou manta com alumínio. A perda da parede é a do material mais a do enchimento (o painel mostra o total),
e o mapa de calor e os diagnósticos já usam o valor somado. Lãs e placas quase não atenuam o Wi‑Fi (+0,5 a +2 dB); só a manta com
alumínio reflete de verdade (+8 dB em 2,4 e +10 dB em 5 GHz). Os enchimentos são materiais da biblioteca (marcados como “enchimento”, 10 cm de miolo), editáveis no editor acima; os valores padrão são aproximados.

## Importar planta baixa (Arquivo ▸ Importar planta baixa…, Ctrl+Shift+P)

Põe o desenho de um prédio de fundo da planta, na escala real, para posicionar os APs sobre as paredes de verdade.

- **PDF e imagem (PNG, JPG, BMP):** entram como fundo. O tamanho se acerta só por calibração manual: clique em dois pontos de distância conhecida e informe os metros.
- **DXF:** também entra só como fundo, desenhado como imagem; dá para escolher as camadas visíveis e ignorar itens soltos. Nenhuma parede é criada: desenhe-as por cima com as ferramentas de parede.
- **DWG:** precisa de um conversor externo, o LibreDWG (`dwg2dxf`) ou o ODA File Converter, instalado no sistema. Sem ele, o programa explica como instalar ou pede para exportar como DXF/PDF. A variável `LAB_DWG_CONVERTER` aponta para um conversor em outro lugar.
- A área da planta é de 60 × 36 m; o que passar disso fica de fora (dá para mudar a posição). O fundo é salvo junto com a planta; Arquivo ▸ Remover planta de fundo o tira.
- Exemplos para testar: `examples/escritorio.dxf` e `examples/escritorio.pdf` (gerados por `tools/make_examples.py`).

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

A importação de plantas fica em `floorplan/` (sem Qt: `dxf.py` leitura e recorte, `dwg.py` conversor externo, `walls.py`
extração e limpeza das paredes, `geometry.py` escala) e em `ui/floorplan_dialog.py` e `ui/floorplan_render.py` (PDF, imagem e
desenho). O fundo mora em `lab.M['under']`.

## Lint

    pip install ruff
    ruff check .           # a configuração está em pyproject.toml

Regras de legibilidade e manutenção (imports ordenados, armadilhas comuns, simplificações, padrões lentos), sem
nada que deixe o laço da simulação mais lento (por isso `min()`/`max()` no lugar de `if` e `zip(strict=True)` ficam
de fora). A dívida de estilo antiga (várias instruções por linha, nomes de uma letra) está listada em `ignore`
para ser reativada aos poucos.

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

O primeiro roda todos os cenários sem interface e confere ping, AP falso, viagem no tempo, mobilidade e JSON.
