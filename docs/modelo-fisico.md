[← Documentação](README.md)

# O modelo físico, em poucas linhas

Para quem quer entender *por que* o simulador mostra o que mostra. É um modelo didático: simples o bastante para
ser lido, realista o bastante para reproduzir os fenômenos clássicos do Wi‑Fi. Os números abaixo estão em
`labredes/constants.py` e `labredes/propagation.py`.

## O sinal que chega

A perda no caminho segue o modelo log‑distância mais as paredes:

    perda (dB) = 20·log10(f) − 27,55 + 10·n·log10(d) + paredes + lajes + obstáculos

- `f` é a frequência em MHz e `d` a distância em metros.
- `n` é o **expoente de perda** (aba Propriedades ▸ Ambiente): 2 é espaço livre, 3 é um escritório com móveis e pessoas.
- Cada parede atravessada soma a perda do seu material, em dB, em 2,4 e em 5 GHz (veja os [materiais](niveis-e-materiais.md)).
- Com [níveis](niveis-e-materiais.md), a distância é em 3D e entram as lajes e os obstáculos que o segmento cruza.

Com o sinal em dBm, a **taxa** sai da relação sinal‑ruído‑mais‑interferência (SINR). O ruído de fundo é −95 dBm em 20 MHz.
Cada taxa de 6 a 54 Mbps exige um SINR mínimo, de 4 dB (BPSK 1/2) a 22 dB (64‑QAM 3/4).

## Quem escuta quem

- **Detecção de preâmbulo:** um aparelho reconhece o quadro de outro Wi‑Fi se chegar com pelo menos −82 dBm e no mesmo canal.
- **Detecção de energia:** qualquer coisa acima de −62 dBm deixa o meio ocupado, mesmo sem ser Wi‑Fi (micro‑ondas, Bluetooth, outro canal).
- Por isso **canais parcialmente sobrepostos** pioram a situação: o aparelho não reconhece o preâmbulo, não espera a vez, e a
  energia vaza e estraga quadros.

## Acessar o meio (CSMA/CA, passo de 1 µs)

A simulação avança de 1 em 1 µs. Cada aparelho segue o 802.11 clássico:

- espera o meio livre por um **DIFS** (34 µs) e sorteia um **backoff** entre 0 e a janela de contenção (de 15 a 1023, dobrando a cada falha);
- conta os *slots* de 9 µs só enquanto o meio está livre;
- transmite; o receptor responde com **ACK** após um **SIFS** (16 µs). Sem ACK, retransmite até 7 vezes;
- com **RTS/CTS** ligado, reserva o meio antes (o vetor NAV avisa os outros), o que resolve o *nó oculto*.

Dois aparelhos que sorteiam o mesmo slot **colidem**. Se um dos sinais chega pelo menos 10 dB mais forte no receptor,
ele **captura** o quadro e sobrevive (efeito de captura).

## Associação e roaming

O cliente se associa ao AP mais forte (mínimo −88 dBm) e só troca quando outro AP é **6 dB mais forte** que o atual
(histerese), para não ficar pulando. Segurança (WPA2/WPA3, PMF) decide se um deauth forjado derruba o cliente.

## Outras fontes de interferência

- **Micro‑ondas:** emite perto de 2,45 GHz, ligado metade de cada ciclo de 60 Hz, e não escuta o canal.
- **Bluetooth:** salta entre 79 canais a cada 625 µs; com **AFH** evita os canais ocupados pelo Wi‑Fi.

## Limites

Os valores são aproximados e servem para estudo, não para projetar uma rede real: não há multipercurso, antenas
direcionais nem modelagem de MIMO. O mapa de calor é o plano a 1 m do piso.
