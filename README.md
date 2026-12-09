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

## Teste

    python tests_smoke.py      # motor da simulação
    python tests_netprobe.py   # analisadores de saída (Linux, Windows en/pt), DNS, diagnóstico
    python tests_themes.py     # temas: perfis, importar/exportar, troca em tempo real

O primeiro roda todos os cenários sem interface e confere ping, AP falso, viagem no tempo, mobilidade e JSON.
