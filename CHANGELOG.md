# Changelog

Segue, em linhas gerais, o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Os números vêm das tags do repositório.

## [Não lançado]

## [0.1.4] — 21 de dezembro de 2026

### Adicionado
- Cenários “IPAM: planta REV-02 (atual)” e “IPAM: planta REV-03 (corrigida)”: dois pavimentos com os 7 APs do estudo de caso, antes e depois das correções.
- Desfazer e refazer (`Ctrl+Z`, `Ctrl+Shift+Z`), com até 100 passos.
- Aviso na tela quando o salvamento automático falha.
- Aviso na importação de planta quando o desenho declarado é pequeno ou grande demais para uma planta.
- Licença MIT, `CONTRIBUTING.md`, `CHANGELOG.md` e guias organizados em `docs/` (tutorial, tarefas, consulta e explicação).
- Testes com `pytest -q`, lint com `ruff` e workflow de testes a cada push e pull request.

### Mudado
- DXF, DWG, PDF e imagem entram todos só como imagem de fundo: o simulador não cria mais paredes sozinho.
- Posição, potência, banda e canal absurdos em plantas editadas à mão voltam para os limites da interface.
- Simulação mais rápida: até 48% no cenário com muitos clientes, com resultado idêntico para a mesma semente.

### Corrigido
- Uma planta incompleta ou corrompida derrubava o app ao abrir; agora o app avisa e mantém o que estava aberto.
- Aparelho com tipo de tráfego desconhecido quebrava a simulação; agora vale “nenhum”.

## [0.1.3] e anteriores — 9 de dezembro de 2026

### Adicionado
- Níveis (andares) com lajes, altura dos aparelhos, obstáculos 3D (forro, duto, tubulação e viga), corte lateral e fundo por nível.
- Biblioteca de materiais e tipos de parede em camadas (dB/cm), com editor estilo BIM e enchimento do miolo das paredes.
- Importação de planta baixa (PDF, DXF, DWG e imagem) com calibração de escala e exemplos em `examples/`.
- Modo Blue Team: ataques, falsos positivos, falhas de configuração, janela do SOC, dicas e pontuação.
- Temas de cores, com perfis próprios e importação e exportação.
- “Testar minha rede”: mede Wi‑Fi, latência, DNS e velocidade, e leva o resultado para o sandbox.
- Mapa de calor 20 vezes mais rápido com centenas de paredes.

### Base
- Motor com passo de 1 µs (CSMA/CA, RTS/CTS, ACK, retransmissão), propagação, associação e roaming, segurança (evil twin, deauth, PMF),
  Bluetooth, micro‑ondas, mobilidade, PDUs, diagnóstico, viagem no tempo e 13 cenários prontos.
- Executáveis para Linux (AppImage) e Windows, gerados pelo GitHub Actions ao enviar uma tag `v*`.

[Não lançado]: https://github.com/richasrichasrichas/lab-redes/compare/v0.1.3...HEAD
[0.1.3]: https://github.com/richasrichasrichas/lab-redes/releases/tag/v0.1.3
