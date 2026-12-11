[← Documentação](README.md)

# Desenvolvimento

Como rodar do código, os testes, o lint e como gerar o executável. O mapa dos módulos está em [Estrutura do código](estrutura-do-codigo.md). Para contribuir, veja o [CONTRIBUTING](../CONTRIBUTING.md).

## Rodar do código

    pip install -r requirements.txt
    python main.py

A planta é salva sozinha em `~/.config/lab-redes-sem-fio/planta.json`.
Também dá para abrir e salvar em outro arquivo pelo menu Arquivo.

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

