[← Voltar ao README](../README.md)

# Modo Blue Team

Treino de defesa dentro do simulador: abra pelo botão 🛡 no topo ou com `Ctrl+Shift+B`.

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
