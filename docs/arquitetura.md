# Arquitetura em três camadas

| Camada | Responsável | Controla |
| --- | --- | --- |
| Compositor | Hyprland, `workspace-modes.lua`, titlebars, `profile.lua` | Janelas, posição, foco, entrada, decorações |
| Shell | omarchy-shell e plugins | Dock, barra, menus, notificações, alternador |
| Integração | `omafloat`, `desktop.py`, `layout.py`, `native.py` | Instalar, reverter, validar ABI, ações compartilhadas |

## Fonte de verdade

O estado fica no Hyprland. Nenhum componente mantém cópia, o que permite reiniciar a shell sem perder janelas.

| Estado | Onde | Quem altera |
| --- | --- | --- |
| Foco e geometria | Hyprland | Usuário, `desktop.py`, dock |
| Minimizada | `special:minimized` e tag de origem | Comando nativo, dock, `desktop.py` |
| Oculta, mesa exposta | `special:omafloat-{hide,desktop}-N` | `desktop.py` |
| Flutuada pelo modo | Tag `omarchy-mode-floated` | `workspace-modes.lua` |
| Agrupamento por app | `initialClass`, depois `class` | Somente leitura |
| Layout global | `workspace-layouts/default.lua` | `layout.py`, menu do Omarchy |

## Minimizar e restaurar

```mermaid
sequenceDiagram
  participant U as Botão, Super+M ou menu
  participant M as window-minimize
  participant H as Hyprland
  participant D as ODock
  participant X as desktop.py
  U->>M: endereço
  M->>H: tag de origem e move para special:minimized
  D->>H: lê janelas
  D->>X: activate endereço
  X->>H: move para o workspace atual, remove a tag, foca
```

Como o dock nativo, restaurar uma janela a traz para o workspace atual. "Mostrar todas" devolve cada janela ao workspace de origem.

## Voltar ao mosaico

`layout.py` grava o novo padrão e recarrega o Hyprland. O Omarchy devolve ao mosaico só as janelas que o modo flutuou. As barras saem junto, porque só janelas flutuantes têm barra.

## Decisões

| Requisito | Primeira opção suficiente | Componente | Teste |
| --- | --- | --- | --- |
| Flutuar por padrão | Nativo | `workspace-modes.lua` | `test_global_layout_and_rollback` |
| Alternância global | Adaptador | `layout.py` | `test_layout_chosen_in_omarchy_menu` e afins |
| Uma barra por janela, CSD | Nativo | titlebars | Manual, pendente |
| Foco visível na barra | Configuração | `profile.lua` | `test_lua_decorations_and_reduced_effects` (simulado) |
| Encaixe por teclado | Dispatchers nativos | `profile.lua` | `test_lua_snap_stays_inside_usable_area` (simulado) |
| Visão geral e Spotlight alcançáveis | Atalho | `profile.lua` | Manual, pendente |
| Efeitos reduzidos | Configuração | `profile.lua`, `omafloat` | `test_effects_switch_needs_profile` |
| Botões à esquerda | Configuração | `profile.lua` | Manual, pendente |
| Minimizar uma janela | Nativo | comando nativo | `test_window_vs_app` (simulado) |
| Ocultar e mostrar app | Adaptador | `desktop.py` | `test_window_vs_app` |
| Numeração pelas telas ativas | Patch pontual no carregamento | `workspaces.lua` | `test_lua_numbering_follows_active_screens` (simulado) |
| Reversão | Código próprio | `omafloat` | Testes de instalação e rollback |
