# Arquitetura do Omarchy 4.6.3

Análise feita em 2026-12-26 por leitura do código instalado. Nada aqui foi medido em sessão com o OmaFloat ativo.

## Referência

| Item | Valor |
| --- | --- |
| Omarchy | `omarchy 4.6.3-1`, igual à [última versão publicada](https://github.com/omacom/omarchy/releases/tag/v4.6.3) (2026-12-24). `/usr/share/omarchy/version` ainda diz `4.0.0.alpha` |
| Hyprland | 0.57.2, commit `11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947` |
| Quickshell | `0.3.2.r7.g2b4501a-15` |
| Barras de título | `omarchy-hyprland-titlebars 0.7.4-1.1` |
| Máquina | i5-1135G7, Iris Xe, 16 GB, um monitor 1600x900 em escala 1 |

Os caminhos abaixo são relativos a `/usr/share/omarchy`.

## Inicialização e ordem de leitura

1. `~/.config/hypr/hyprland.lua` carrega `default/hypr/bootstrap.lua`, que define o `package.path` e descarta módulos para permitir recarga.
2. `default/hypr/omarchy.lua` lê autostart, monitores, atalhos, gestos, aparência, entrada, regras de janela e o tema atual.
3. Vêm os arquivos pessoais de `~/.config/hypr/`.
4. `default/hypr/toggles.lua` lê `~/.local/state/omarchy/toggles/hypr/` e chama `workspace-layouts.lua`.
5. `workspace-layouts.lua` lê `~/.local/state/omarchy/workspace-layouts/*.lua` e chama `workspace_modes.apply()`, que também carrega as barras de título.
6. O OmaFloat acrescenta um `dofile` no fim de `hyprland.lua`. Por isso `profile.lua` sobrepõe os valores anteriores.

No login, `default/hypr/autostart.lua` inicia a shell, o monitor de telas e o hook `post-boot`.

## Atualizações

`omarchy update` atualiza pacotes e roda `omarchy-migrate`, que executa os scripts pendentes de `migrations/` e registra o estado em `~/.local/state/omarchy/migrations`. Há hooks do usuário em `~/.config/omarchy/hooks/`, entre eles `post-update.d` e `theme-set.d`.

## Modo flutuante nativo

O Omarchy já implementa o modo flutuante em `default/hypr/workspace-modes.lua`.

- `o.workspace_mode` aceita um padrão global (`default`) ou um modo por workspace.
- Workspaces especiais e nomeados não mudam.
- Janelas flutuadas pelo modo recebem a tag `omarchy-mode-floated`, e só elas voltam ao mosaico. Diálogos e janelas soltas com Super+T continuam flutuando.
- Janelas novas abrem com até 1100x760 (64% x 68% do monitor), em cascata de 36 px com quatro posições.
- Uma janela maximizada é restaurada quando outra abre no mesmo workspace.
- O modo liga sombra e opacidade total nas janelas do workspace flutuante.

### Controles de layout

| Entrada | Efeito | Arquivo gravado |
| --- | --- | --- |
| Super+L, Super+Alt+L, XF86Display, clique no workspace ativo | Ciclo dwindle, floating, scrolling no workspace atual | `workspace-layouts/N.lua` |
| Menu Appearance > Workspace Layout | Muda o padrão e fixa o layout atual dos workspaces ocupados | `default.lua` e `N.lua` |
| Super+T | Alterna uma janela | nenhum |

O menu é um caminho que o OmaFloat não intercepta. Ele pode criar exceções por workspace, que o próximo Super+L arquiva.

## Barras de título

`omarchy-hyprland-titlebars` é um fork do Hyprbars mantido pelo Omarchy. Toda janela flutuante recebe barra, em qualquer workspace.

- Altura 30, fonte monospace 12, título à esquerda, ícone do aplicativo quando o plugin suporta.
- Botões à direita: fechar, voltar ao mosaico, maximizar, minimizar. Clique duplo alterna maximizado.
- Cores lidas de `~/.local/state/omarchy/current/theme/colors.toml`.
- CSD: navegadores Chromium ficam sem barra enquanto desenham a própria moldura (`no_bar = "csd"`). PiP, webcam e HUD do Hermes ficam sem barra. Aplicativos GTK recebem barra porque o Omarchy deixa o layout de botões do GTK vazio.

**Lacuna de foco (P0):** o Omarchy define `bar_color`, mas não `bar_color_inactive`. Barras ativa e inativa têm a mesma cor, e o foco depende da borda. O `profile.lua` passa a definir a cor inativa e a esmaecer o título.

## Decorações e regras de janela

`default/hypr/looknfeel.lua` define borda 2, cantos retos, sombra e desfoque desligados. `windows.lua` suprime pedidos de maximizar e marca terminais e alguns aplicativos como transparentes. Temas podem sobrepor esses valores. Nesta máquina, `~/.config/hypr/looknfeel.lua` usa cantos 8, sombra, desfoque e margem inferior 75, portanto ela difere do padrão.

## Minimização e dock

`omarchy-hyprland-window-minimize` move a janela para `special:minimized` e guarda a origem na tag `omarchy-minimized-from-N`. Com o dock em `visibility = off`, o comando não faz nada.

O dock nativo (`shell/plugins/dock/Dock.qml`) lista janelas minimizadas e, ao restaurar uma, traz só ela para o workspace atual.

## Shell e plugins

Um processo Quickshell hospeda barra, painéis, menus e serviços como plugins (`shell/README.md`). Plugins de terceiros ficam em `~/.config/omarchy/plugins/`, são clonados por `omarchy plugin add`, e rodam sem sandbox. A configuração está em `~/.config/omarchy/shell.json`.

## Pendências

- Reproduzir o fluxo flutuante em sessão limpa, sem o OmaFloat.
- Medir CPU, memória, GPU e tempo por quadro.
- Registrar capturas de tela em temas claro e escuro.
