[← Voltar ao README](../README.md)

# Níveis, obstáculos 3D e materiais

Como o eixo vertical e a composição das paredes entram no cálculo do sinal.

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

## Materiais e tipos de parede (`Ctrl+Shift+M`)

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
