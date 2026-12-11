[← Voltar ao README](../README.md)

# Testar minha rede

Botão no topo ou `Ctrl+T`. Mede a conexão do seu computador e leva o resultado para a simulação.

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
