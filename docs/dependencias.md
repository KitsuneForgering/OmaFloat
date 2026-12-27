# Dependências e conflitos

```mermaid
graph TD
  H[Hyprland 0.57.2 e ABI] --> T[titlebars do Omarchy]
  H --> N[módulos compilados pelo perfil]
  S[omarchy-shell / Quickshell] --> D[ODock]
  S --> M[Oma Top Menu]
  S --> A[AltTab]
  S --> P[Spaces na barra]
  S --> G[Launchpad]
  D --> G
  D --> X[desktop.py]
  M --> X
  A --> X
  X --> C[hyprctl]
  T --> Min[omarchy-hyprland-window-minimize]
  Min --> D
  W[workspace-modes.lua] --> T
  L[layout.py] --> W
```

Módulos compilados: HyMission, rolagem cinética, Confined Floats e HyprGlass.

## Conflitos

| Entre | Problema | Situação |
| --- | --- | --- |
| ODock e dock nativo | Dois donos da restauração | O perfil desativa `omarchy.dock` |
| Launchpad e dock nativo | O atalho Apps chama o dock desativado | Super+Alt+Espaço abre o Launchpad quando os atalhos padrão estão ligados |
| Spaces e `omarchy.workspaces` | Indicadores duplicados | O perfil desativa o indicador nativo e coloca `tornikegomareli.spaces` à direita, antes da bandeja, para deixar a esquerda livre para o menu global. Super+E mantém o HyMission |
| Notify Center e `omarchy.notifications`, Audio Control e `omarchy.audio` | Função duplicada | Nativos desativados pelo perfil |
| `dock.visibility = off` e minimizar | O comando nativo não minimiza | O perfil respeita `off` e mantém o ODock desativado |
| Outros módulos nativos carregados | Não há como recarregá-los com segurança | A instalação para |
| Menu Workspace Layout e Super+L | O menu cria exceções por workspace | Super+L as arquiva |
| `omarchy_default_gestures = false` | `unset` de gesto inexistente era erro e revertia a instalação | Corrigido: o perfil não registra gestos |
| Trackpad `drag3fg` e gestos de três dedos | O libinput pode consumir o deslize | Não verificado |
| Tampa | `profile.lua` troca o bind nativo de fechar pelo `lid-close` do Clamshell. O de abrir continua nativo | Sem conflito com o `clamshell.lua` local, que só desativa a tela interna. Não testado |
| Lacquer, OmaSettings e Omarchy escrevem `monitors.lua` | Vários donos | O instalador guarda uma cópia e mantém a versão atual ao desinstalar |
| HyprGlass e desfoque de camadas | A Dynamic Island pode religar o desfoque após um reload | Vidro da ilha e HyprGlass somente em `--effects full`. A cintilação ainda exige teste em hardware |
| Dynamic Island, relógio e calendário | A ilha cobre o centro da barra | Centro livre, calendário na bandeja e relógio da ilha |
| HyMission, Exposé e Quattro Corners | Visões gerais sobrepostas | Escolher um dono |
| Widgets pessoais na barra | O perfil remove widgets de terceiros | Restaurados na desinstalação |

## Componentes opcionais

As dez integrações de [integrations.lock](../profile/integrations.lock), o HyprGlass e o HyprDynamicMonitors. Nenhum é necessário para o MVP.
