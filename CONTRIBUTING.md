# Como contribuir

Obrigado pelo interesse! Relatos de bug, ideias e pull requests são bem‑vindos.

## Antes de começar

O projeto separa o **motor** (`labredes/`, sem interface) da **tela** (`ui/`, PyQt6), e cada característica mora num
módulo só. O [mapa dos módulos](docs/estrutura-do-codigo.md) mostra onde mexer.

    git clone https://github.com/richasrichasrichas/lab-redes.git
    cd lab-redes
    python -m venv .venv && source .venv/bin/activate     # no Windows: .venv\Scripts\activate
    pip install -r requirements.txt -r requirements-dev.txt

## Fluxo

1. Abra uma *issue* para conversar sobre mudanças grandes (para as pequenas, vá direto ao pull request).
2. Faça a mudança em commits pequenos, cada um com uma única ideia e uma mensagem que diga o porquê.
3. Antes de enviar, rode:

        ruff check .       # lint
        pytest -q          # todos os testes, sem abrir janelas

4. Se mexer no comportamento, acrescente ou ajuste um teste em `tests_*.py`. Se mexer no que o usuário vê, atualize os
   guias em [`docs/`](docs/README.md) e o [CHANGELOG](CHANGELOG.md).

## Convenções

- Código e mensagens para o usuário em **português** (como o app), com acentos.
- O laço da simulação (`Lab.step`) roda milhões de vezes: confira com `python tools/bench.py` antes e depois de mexer nele,
  e mantenha o resultado idêntico para uma mesma semente.
- Mudanças na pintura (`ui/plan_view.py`): compare a imagem antes e depois nos 13 cenários.
- Não adicione dependências sem necessidade; o app precisa continuar fácil de empacotar.

## Conduta

Seja gentil e respeitoso. Críticas vão para o código, não para as pessoas.

## Licença

Ao contribuir, você concorda que o seu trabalho seja distribuído sob a [licença MIT](LICENSE) do projeto.
