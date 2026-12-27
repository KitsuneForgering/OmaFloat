# Avaliação de plugins

Revisões consultadas em 2026-12-26. "M" é informação do mantenedor, "C" é leitura do código. Nenhum plugin teve desempenho medido, e nenhum foi executado nesta avaliação.

## Candidatos históricos

| Candidato (revisão, licença) | Cobertura | Compatibilidade e conflitos | Segurança e ciclo de vida | Decisão |
| --- | --- | --- | --- | --- |
| [omarchy-windows](https://github.com/jwm3000/omarchy-windows) `2281a6a`, MIT | Modo flutuante, barra, snap (M) | Duplica o modo nativo. Substitui `hyprbars.so` (M) | `sudo`, hyprpm, hook post-update (M) | Descartar |
| [ODock](https://github.com/hisnameismarco/odock) `9298f7c`, MIT | Dock com ampliação e App Expose (M) | Substitui o dock nativo. Precisa de adaptador para minimizar (C) | Plugin QML, há remoção documentada | Investigar contra o dock nativo |
| [omarchy-expose](https://github.com/kristofferR/omarchy-expose) `198202e`, MIT | Exposé, cantos ativos, mostrar mesa (M) | Conhece `special:minimized` (C). Sobrepõe HyMission e Quattro Corners | QML, `omarchy plugin add` | Investigar, evitaria um módulo nativo |
| [overview-workspaces](https://github.com/iamcheyan/omarchy-overview-workspaces) `7333559`, MIT | Visão de workspaces com arrastar (M) | Define atalhos próprios de Super+número (M) | QML | Investigar |
| [glass-dock](https://github.com/JesperFiltenborg/omarchy-glass-dock) `c10af91`, MIT | Dock, prévias, Alt+Tab (M) | Edita `hyprland.lua`. Desativar sem editar deixa Alt+Tab sem efeito (M) | QML, instalação própria | Descartar para o MVP |
| [HyprGlass](https://github.com/hyprnux/hyprglass), BSD-3 | Efeito de vidro (P2) | ABI do Hyprland. Fixado em `11c0dd6` no `plugins.lock` | Módulo dentro do compositor | P2, desligável |
| [Tabanarchy](https://github.com/acmccubbin/tabanarchy) `e1bf661`, MIT | Alternador por app com prévias (M) | Omarchy 4.6 e Hyprland 0.57 (M). Edita `bindings.lua` | Beta, há `setup --remove` | Investigar contra `zc.app-switcher` |
| [Vetro](https://github.com/ParkerrDev/vetro) `ab7463c`, licenças mistas com GPL-3.0 | Vidro na shell e janelas | Altera barra, menus, notificações e bloqueio (M) | `sudo`, módulo nativo (C) | Descartar |
| [Titlebars do Omarchy](https://github.com/omacom/omarchy-hyprland-titlebars) `a8a19d7`, BSD-3 | Barras de título | Já instalado e usado pelo modo nativo | Pacote do sistema | Adotar |

Há dois projetos chamados Vetro. Avaliei o voltado ao Omarchy, a confirmar. A distribuição do catálogo está no [repositório do marketplace](https://github.com/omacom/omarchy-plugin-marketplace): cada publicação é revisada por commit, mas isso não garante compatibilidade.

A seleção experimental de [plugins.lock](../plugins.lock) tem 26 entradas. A validação dos manifestos não cobre o comportamento dos plugins em sessão.

## Hyprbars: viabilidade

A revisão `a8a19d7` citada no `plugins.lock` é **mais nova que o pacote instalado** (0.7.4). O binário local não tem `col.text_inactive`, `bar_image` nem `bar_text_plate`. O perfil só pode usar o que o pacote instalado oferece.

### Parâmetros em `a8a19d7` (`plugin:hyprbars:*`)

| Parâmetro | Padrão | Parâmetro | Padrão |
| --- | --- | --- | --- |
| `enabled` | false | `workspace_tag` | "" |
| `bar_height` | 15 | `bar_padding` | 7 |
| `bar_color` | 0x88333333 | `bar_color_inactive` | transparente (usa `bar_color`) |
| `col.text` | 0xffffffff | `col.text_inactive` ¹ | transparente |
| `bar_text_font` | Sans | `bar_text_size` | 10 |
| `bar_text_weight` | 400 | `bar_text_align` | center |
| `bar_title_enabled` | true | `bar_app_icon` | false |
| `bar_blur` | false | `bar_part_of_window` | true |
| `bar_precedence_over_border` | false | `bar_buttons_alignment` | right |
| `bar_button_padding` | 5 | `button_rounding` | -1 |
| `button_border_size` | 0 | `button_border_color` | transparente |
| `inactive_button_color` | não definido | `icon_on_hover` | false |
| `on_double_click` | "" | `bar_image` ¹ | "" |
| `bar_image_inactive` ¹ | "" | `bar_text_plate` ¹ | transparente |
| `bar_text_plate_padding` ¹ | 0 | | |

¹ Ausente ou não confirmado no pacote instalado.

Pontos de extensão: `hl.plugin.hyprbars.add_button` (`bg_color`, `fg_color`, `size`, `icon`, `shape`, `action`, `image*`, `align`) e as regras `hyprbars:no_bar`, `hyprbars:bar_color` e `hyprbars:title_color`.

Limites por configuração: não há menu de contexto, nem reordenação de botões já registrados. Esses dois casos iriam para uma proposta ao projeto de origem.

## Componentes selecionados

Lidos no código das revisões de [plugins.lock](../plugins.lock) em 2026-12-26 e 2026-12-27. As dependências de compilação estão no [README](../README.md#compatibilidade).

| Componente | Licença | O que usa e o que disputa |
| --- | --- | --- |
| titlebars | BSD-3 | Pacote do sistema. Decorações |
| HyMission | GPL | Módulo nativo. Visão geral, sem atalho próprio |
| hypr-kinetic-scroll | **sem arquivo de licença** | Módulo nativo. Entrada |
| Confined Floats | BSD-3 | Módulo nativo. Regra de janela |
| HyprGlass | BSD-3 | Módulo nativo. Vidro em janelas transparentes |
| HyprDynamicMonitors | MIT | Binário Go. Escreveria telas, fica parado |
| Clamshell | MIT | Widget e script. Inibidor de tampa do logind |
| ODock | MIT | Layer `omarchy-odock`, sem zona exclusiva, desvia das janelas |
| Oma Top Menu | MIT | IPC próprio, ponte de menu global |
| Spotlight | MIT | Overlay `spotlight-overlay`, sem atalho próprio |
| [Spaces](https://github.com/tornikegomareli/omarchy-spaces) | MIT | Widget da barra com ícones e prévias de janelas. Substitui `omarchy.workspaces` à direita da barra. Preserva as opções existentes ou ativa `perMonitor` na primeira instalação |
| [Launchpad](https://github.com/AndyWeiBoan/omarchy-launchpad) | MIT | Grade de aplicativos com busca. Usa ImageMagick para o fundo temporário, AppLibrary para abrir aplicativos e, quando disponível, para removê-los após confirmação |
| Desktop Icons | MIT | Layer `desktop-icons` |
| Notify Center | MIT | Servidor `org.freedesktop.Notifications`, por isso o nativo é desativado |
| OmaWidgets | MIT | Layers sem zona exclusiva, MPRIS |
| Dynamic Island | MIT | MPRIS. Liga o vidro do HyprGlass só quando ele já está carregado |
| Glass Player | MIT | MPRIS |
| Devices | MIT | MPRIS, KDE Connect |
| Workspace Restorer | MIT | Perfis de janelas salvos |
| Quattro Corners | MIT | Cantos ativos, aceita comando próprio |
| OmaSettings | MIT | Escreve `monitors.lua` e `hyprland.lua` |
| Lacquer | MIT | Escreve um bloco em `monitors.lua` |
| Audio Control | MIT | Substitui `omarchy.audio` |
| AltTab | MIT | Alt+Tab e Alt+crase |
| Trackpad | MIT | Entrada do libinput |
| Calendar | MIT | Widget |

Três interfaces leem MPRIS (Dynamic Island, Glass Player e OmaWidgets), além de Devices e Audio Control. A escolha do player ativo é independente em cada uma e não foi testada.

## Candidatos adicionais

| Candidato | Achado | Decisão |
| --- | --- | --- |
| [HyprFloat](https://github.com/yz778/hyprfloat) `111d8e4`, MIT | Visão geral e Alt+Tab próprios, `hyprland.conf`, instalação por `curl \| sh` | Não adotar. O encaixe foi feito com dispatchers nativos |
| [Hypr-Float-Tab](https://github.com/AEON-mod/Scripts/tree/main/Hypr-Float-Tab) `8dca132`, MIT | Flutua, redimensiona e fixa uma janela | Não adotar, Super+O já faz |
| [mpris-hyprland](https://github.com/MainstreamOS/mpris-hyprland) `ece17be`, MIT | Um player por janela do Firefox, com extensão e host em Rust | Não habilitado. Só cobre Firefox |
