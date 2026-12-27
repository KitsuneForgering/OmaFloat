# Desenvolvimento próprio

| Código | Lacuna | Por que o existente não basta | Custo |
| --- | --- | --- | --- |
| `omafloat` | Ativar e reverter o perfil inteiro | O Omarchy gerencia plugins um a um e não restaura o estado anterior | Acompanhar caminhos do Omarchy |
| `layout.py` | Alternância global persistente | O Super+L nativo cicla um workspace | Baixo |
| `desktop.py` | Ocultar, mostrar todas, mostrar a mesa | O Omarchy não tem essas ações | Depende dos nomes `special:*` |
| `native.py` | Não carregar módulo com ABI diferente | Carga direta não confere a ABI do perfil | Baixo |
| Adaptadores de QML e menu | Encaminhar ações a `desktop.py`, evitar encerramento forçado | Os plugins não oferecem esse ponto de extensão | Alto: quebram a cada revisão. Propor upstream |

## OmaBars

Não criar. O `omarchy-hyprland-titlebars` já é um fork do Hyprbars, mantido pelo Omarchy, com cores por foco, ícone do aplicativo, formas de botão e detecção de CSD. As lacunas restantes (menu de contexto e ordem dos botões) são candidatas a proposta nesse projeto.
