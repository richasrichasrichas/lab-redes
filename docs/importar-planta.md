[← Voltar ao README](../README.md)

# Importar planta baixa

**Arquivo ▸ Importar planta baixa…** (`Ctrl+Shift+P`).

Põe o desenho de um prédio de fundo da planta, na escala real, para posicionar os APs sobre as paredes de verdade.

- **PDF e imagem (PNG, JPG, BMP):** entram como fundo. O tamanho se acerta só por calibração manual: clique em dois pontos de distância conhecida e informe os metros.
- **DXF:** também entra só como fundo, desenhado como imagem; dá para escolher as camadas visíveis e ignorar itens soltos. Nenhuma parede é criada: desenhe-as por cima com as ferramentas de parede.
- **DWG:** precisa de um conversor externo, o LibreDWG (`dwg2dxf`) ou o ODA File Converter, instalado no sistema. Sem ele, o programa explica como instalar ou pede para exportar como DXF/PDF. A variável `LAB_DWG_CONVERTER` aponta para um conversor em outro lugar.
- A área da planta é de 60 × 36 m; o que passar disso fica de fora (dá para mudar a posição). O fundo é salvo junto com a planta; Arquivo ▸ Remover planta de fundo o tira.
- Exemplos para testar: `examples/escritorio.dxf` e `examples/escritorio.pdf` (gerados por `tools/make_examples.py`).
