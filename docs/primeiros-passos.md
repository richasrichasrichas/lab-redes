[← Documentação](README.md)

# Primeiros passos

Um passeio de uns dez minutos para conhecer o simulador. Você vai ver o sinal mudar, a banda se dividir e um ping
atravessar a rede. Não precisa de nada além do app aberto.

## 1. Conheça a tela

![A janela com a planta de uma casa, o mapa de calor e o painel de propriedades](../assets/screenshot.png)

Em cima ficam o **cenário**, as **ferramentas** (aparelhos, cabo, paredes) e o controle de **tempo**. No centro, a
**planta** de 60 × 36 m com o mapa de calor. À direita, abas com **Propriedades**, **Diagnóstico**, **Estatísticas**,
**Eventos** e **PDUs**. A faixa acima da planta diz o que tentar em cada cenário.

## 2. Mexa numa casa

1. Na lista de cenários escolha **Casa com paredes**.
2. Arraste o **roteador** de um canto para o centro. O mapa de calor refaz o sinal na hora: verde é forte, laranja e vermelho são fracos.
3. Clique no roteador e, em **Propriedades**, troque a banda de **2,4 para 5 GHz**. Há mais canais livres, mas cada parede custa mais sinal.
4. Clique numa parede para ver o material e o **enchimento do miolo**, e mude o tipo para ver o efeito.

## 3. Veja o ar funcionando

1. Escolha **Vários clientes num AP**. Oito aparelhos enviam sem parar: eles se revezam pelo CSMA/CA e às vezes colidem.
2. Abra **Estatísticas** e veja como a vazão se divide e quantas colisões aparecem. Apague alguns aparelhos e compare.
3. Use **`Espaço`** para pausar e **`←` `→`** para andar evento por evento. A barra de histórico deixa voltar no tempo.

## 4. Mande um ping

1. Escolha **Rede completa (estilo Packet Tracer)**.
2. Selecione a ferramenta **PDU (ping)**, clique no **Celular** e depois no **Servidor**. Acompanhe o envelope pelo ar, pelo AP e pelos cabos.
3. Arraste o **Notebook** de um AP até o outro para ver o **roaming**.

## 5. Errou? Desfaça

**`Ctrl+Z`** desfaz até 100 passos e **`Ctrl+Shift+Z`** refaz. A planta é salva sozinha.

## 6. Próximos passos

- Monte a sua rede do zero em **Planta vazia**.
- Experimente o **🛡 Blue Team** ([guia](blue-team.md)) ou o **Testar minha rede** ([guia](testar-minha-rede.md)).
- Importe a planta do seu prédio ([guia](importar-planta.md)).
- Veja os outros [cenários](cenarios.md) e o [modelo físico](modelo-fisico.md) por trás deles.
