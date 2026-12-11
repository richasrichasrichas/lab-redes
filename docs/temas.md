[← Voltar ao README](../README.md)

# Temas de cores

Abra em **Ferramentas ▸ Aparência e temas de cores…** (`Ctrl+Shift+T`).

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
