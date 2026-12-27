# OmaFloat

Perfil experimental de janelas flutuantes para o Omarchy com shell Quickshell e Hyprland em Lua. O perfil usa o posicionamento em cascata do Omarchy e ativa encaixe de janelas.

**Super+L alterna o desktop inteiro entre flutuante e mosaico (`dwindle`).** A instalação começa em flutuante. A escolha permanece ao mudar de workspace, conectar outra tela, recarregar o Hyprland e entrar novamente. Ela vale para os workspaces numerados atuais e futuros. Se o menu Appearance > Workspace Layout do Omarchy mudar o padrão, o próximo Super+L parte dele, e de `scrolling` volta para flutuante. Áreas especiais e nomeadas seguem o comportamento do Omarchy.

Enquanto o perfil estiver ativo, as exceções numéricas ficam no backup. O atalho substitui o ciclo local de três layouts. O perfil desativa os atalhos padrão Super+Alt+L e XF86Display para esse ciclo e bloqueia a troca local pelo clique no workspace ativo. Super+T continua controlando uma janela individual. A desinstalação restaura os atalhos e os layouts anteriores.

## Como usar

Na raiz deste repositório, disponibilize o comando no terminal atual e confira o plano.

```bash
export PATH="$PWD:$PATH"
omafloat --dry-run
```

| Comando | Efeito |
| --- | --- |
| `omafloat --install` | Instala e ativa o perfil, sem os opcionais |
| `omafloat --install-all` | Instala e ativa o perfil com os dez opcionais |
| `omafloat --disable` | Volta ao Omarchy de antes, com os três modos de layout, e guarda o que foi compilado |
| `omafloat --enable` | Religa o perfil desativado sem baixar nem recompilar |
| `omafloat --uninstall` | Volta ao Omarchy de antes e encerra o perfil |
| `--dry-run` | Mostra o plano sem alterar nada. Combina com `--install-all` e `--with` |

Instale na sessão gráfica como usuário normal, sem `sudo`, e salve o trabalho antes. Plugins nativos executam dentro do compositor e uma falha pode encerrar a sessão. Revise as origens em [plugins.lock](plugins.lock) antes de ativá-las.

Antes de compilar, o instalador pede os pacotes que faltam, a partir de [packages.lock](profile/packages.lock). A autorização é pedida por `pkexec`, não por `sudo`: os pacotes oficiais passam por `omarchy pkg add` e o `pipeasio`, que vem do AUR sem revisão fixada, por `yay --sudo pkexec`. Os pacotes instalados ficam registrados em `packages-installed.txt` na pasta de estado e **não são removidos** na desinstalação.

`--enable` exige os mesmos `plugins.lock` e `integrations.lock` da instalação. Se mudaram, use `--install`. Ele recupera os ajustes dos painéis do perfil salvos em arquivos próprios, como o Spotlight. Opções gravadas dentro de `shell.json`, como as do dock, voltam ao padrão do perfil.

Em um TTY, também funciona usar `./omafloat --uninstall` na raiz do projeto. Guarde este checkout enquanto o perfil estiver instalado. Para trocar de revisão, desinstale antes de atualizar o checkout e reinstalar. Atualizar os plugins individualmente pode invalidar os adaptadores locais.

## Integrações opcionais

Selecione as ferramentas na instalação. Por exemplo, para adicionar uma prateleira de arquivos, miniaturas e ícones legados na bandeja, execute na raiz do repositório após ajustar o PATH.

```bash
omafloat --dry-run --with ripdrag,dethumb,xembsni
omafloat --install --with ripdrag,dethumb,xembsni
omafloat --tool ripdrag
```

O instalador reutiliza ferramentas locais quando disponíveis. Para as demais, usa as revisões de [integrations.lock](profile/integrations.lock) em uma pasta privada do perfil. Yabridge e PipeASIO vêm dos pacotes do sistema. O comando `--tool` também aceita ferramentas disponíveis no sistema fora do perfil. Para alterar a seleção de uma instalação existente, desinstale e reinstale com a lista desejada.

| Nome em `--with` | Uso e limites |
| --- | --- |
| [wnfp](https://github.com/Camstraps/wine-native-file-picker) | `omafloat --tool wnfp wine programa.exe` usa o seletor de arquivos do portal só nesse processo. O projeto desaconselha o uso em jogos com anti-cheat ou competitivos. |
| [xembsni](https://github.com/jmylchreest/xembsni) | Converte ícones de bandeja XEmbed em StatusNotifierItem. Inicia com a sessão quando selecionado. |
| [xwaylandvideobridge](https://github.com/KDE/xwaylandvideobridge) | `omafloat --tool xwaylandvideobridge` inicia a ponte sob demanda. Aceita a instalação nativa ou Flatpak. A janela a compartilhar é escolhida pelo usuário. |
| [heroic](https://github.com/flatrick/heroic_wine_xdg-open) | `omafloat --tool heroic ID --dry-run 'meuapp://teste'` mostra o comando para o app no Heroic. Para registrar um protocolo, use a opção abaixo. |
| [yabridge](https://github.com/robbert-vdh/yabridge) | Com `yabridge` e `yabridgectl` instalados, `omafloat --tool yabridge` mostra o estado. Argumentos como `add` e `sync` são repassados ao yabridgectl. |
| [ripdrag](https://github.com/nik012003/ripdrag) | File Shelf no menu genérico aceita arquivos e permite arrastá-los de volta. `omafloat --tool ripdrag arquivo.pdf` oferece o arquivo para arrastar. |
| [wl-clip-persist](https://github.com/Linus789/wl-clip-persist) | Mantém a cópia regular após o fechamento do aplicativo, com limite de 16 MiB e filtro para a indicação de senha do KDE. Outros dados sensíveis ainda podem persistir. |
| [gtk-nocsd](https://codeberg.org/MorsMortium/GTK-NoCSD) | `omafloat --tool gtk-nocsd aplicativo` aplica a biblioteca apenas ao programa lançado e seus filhos. Pode interferir em controles embutidos na barra de título. |
| [pipeasio](https://github.com/M0n7y5/pipeasio) | Com o driver instalado, `omafloat --tool pipeasio` abre as configurações ou lista alvos. `omafloat --tool pipeasio register "$HOME/.wine-audio"` registra explicitamente em um prefixo inicializado. |
| [dethumb](https://github.com/sachesi/dethumb) | Registra miniaturas de .desktop e .exe em gerenciadores compatíveis. Uso direto com `omafloat --tool dethumb app.exe icone.png 128`. |

### Protocolos do Heroic

```bash
omafloat --install --with ripdrag --heroic-protocol meuapp=123
```

Substitua `123` pelo nome do arquivo em `~/.config/heroic/GamesConfig/`, sem a extensão .json. A opção inclui `heroic` automaticamente e pode ser repetida. O registro cria uma entrada de aplicativo por protocolo e atualiza o cache do desktop. A preferência de um manipulador já definido é preservada.

### Dependências e reversão

As ferramentas em Rust usam Cargo e os arquivos de dependências de cada projeto. O ripdrag precisa de GTK4. GTK-NoCSD usa Make e os headers de libadwaita. A compilação do WNFP exige MinGW para 32 e 64 bits e winebuild. O uso exige bubblewrap e um portal de arquivos. O XWayland Video Bridge precisa de Qt6, KF6, ECM, KPipeWire e XCB para compilar. Heroic requer jq e, para registros, desktop-file-utils.

Quando selecionados, xembsni e wl-clip-persist usam serviços temporários do usuário vinculados à sessão gráfica. Se o processo já estiver ativo, o perfil evita uma segunda instância. A reversão encerra as unidades próprias e remove os registros que criou, preservando registros editados. Instalações externas e operações explícitas de `--tool`, como registrar um driver no Wine ou sincronizar plugins de áudio, têm ciclo de vida independente.

## Compatibilidade

- Referência local para a prévia: pacote `omarchy 4.6.3-1` (o arquivo `/usr/share/omarchy/version` ainda diz `4.0.0.alpha`), Hyprland `0.57.2`, pacote `omarchy-hyprland-titlebars`. O instalador confere a revisão, os headers e a ABI antes de ativar o perfil. Outra versão precisa de uma nova avaliação do manifesto.
- São necessários Python 3, Git, Make, CMake, compilador C++23, pkg-config, Go 1.25 ou superior, headers do Hyprland e dependências de compilação dos módulos, incluindo Lua, GTK4, libadwaita, gtk4-layer-shell e wayland-scanner. O instalador não usa `sudo`. Para instalar pacotes usa `pkexec`, e a prévia lista os que faltam. A compilação é a verificação final das bibliotecas.
- A instalação exige uma sessão saudável, com o módulo `hyprbars` do Omarchy. Se outros módulos nativos estiverem carregados, o instalador para antes de mudar o perfil. O inventário do Hyprland não fornece caminhos suficientes para recarregá-los com segurança.
- Os arquivos gerenciados precisam ser arquivos regulares. Os diretórios de configuração e backup precisam estar no mesmo sistema de arquivos para mover os plugins sem copiar por cima de outra versão. A shell e o Trackpad usam caminhos em `~/.config`.

## O que muda

1. O instalador baixa as revisões fixadas em área temporária. Valida 18 manifestos da shell, adapta ODock, Oma Top Menu e AltTab e compila HyMission, rolagem cinética, Confined Floats, HyprGlass e HyprDynamicMonitors.
2. Salva o inventário e os arquivos gerenciados. Desativa os plugins de terceiros anteriores e os componentes nativos de dock, notificações e áudio que ganham substitutos. Preserva os demais serviços internos, inclusive bloqueio e autenticação.
3. Move o diretório anterior de plugins inteiro para o backup, incluindo plugins inativos, cópias locais e alterações sem commit. Ativa o novo conjunto. Personaliza o titlebars já instalado com título central e botões à esquerda. Mantém os temas, ações de janela e exclusões de decorações do Omarchy.
4. Confere os registros da shell e os erros de configuração. Uma falha detectada durante a ativação inicia o rollback. Se o processo for interrompido abruptamente, use `--uninstall`. A cada login, o carregador verifica novamente a ABI. Módulos incompatíveis ficam desligados.

O HyprDynamicMonitors fica em `~/.config/omafloat/hyprdynamicmonitors`. O perfil não inicia um segundo gerenciador de monitores sem um layout definido para o hardware. O Clamshell fica disponível no painel, com a política de tampa controlada pelo plugin. Ativar esse modo pode manter o laptop ligado com a tampa fechada.

## Atalhos e aparência

| Atalho | Ação |
| --- | --- |
| Super+crase | Todas as janelas (HyMission) |
| Super+D | Mostrar ou recuperar a mesa |
| Super+Shift+crase | Spotlight |
| Super+Ctrl+Alt+esquerda / direita | Encaixar a janela flutuante em uma metade |
| Super+Ctrl+Alt+cima | Ocupar a área útil |

A barra da janela sem foco assume o fundo do tema e o título fica esmaecido. `omafloat --effects reduced` desliga animações, desfoque e HyprGlass. `omafloat --effects full` volta à configuração normal.

## Gestos e aplicativos

| Ação | Comportamento previsto |
| --- | --- |
| Dois dedos | Rolagem cinética |
| Três dedos para cima / baixo | HyMission / mostrar ou recuperar o desktop |
| Quatro dedos para os lados | Workspace anterior / seguinte |
| Arrasto com três dedos e pinça | Arrasto pelo Trackpad em hardware compatível e zoom a cargo do aplicativo |
| Alt+Tab e Alt+grave | Alternar entre aplicativos e entre janelas do aplicativo |
| Fechar / minimizar | Afetar a janela escolhida e respeitar o comportamento do aplicativo ao fechar a última janela |
| Ocultar / mostrar todas | Guardar as janelas visíveis do aplicativo por workspace ou recuperar o grupo, inclusive minimizadas |
| Ativar | Recuperar o grupo oculto, trazer a janela minimizada ao workspace atual, focar e pôr na frente |
| Sair | Pedir a ação `quit` quando anunciada via GApplication. Caso contrário, orientar o uso do menu nativo |

Os gestos de três e quatro dedos da tabela só são registrados quando os gestos padrão do Omarchy estão ligados. Com `omarchy_default_gestures = false`, os seus gestos ficam como estão.

O dock, o menu genérico e o alternador usam [ações compartilhadas](profile/desktop.py). Menus exportados pelos próprios aplicativos permanecem nativos. A identidade do grupo usa a classe inicial ou a classe atual como aproximação. O modo de foco no menu genérico alterna o não perturbe do Notify Center. Os [demais recursos e testes em hardware](todo.md) seguem em aberto.

## Backup e recuperação

A pasta de estado é `${XDG_STATE_HOME:-$HOME/.local/state}/omafloat`. O arquivo `active.json` indica qual diretório `backup-*` pertence à instalação ativa. Cada diretório contém o inventário, o manifesto usado e os arquivos anteriores em `before/`.

Na reversão, `~/.config/hypr/monitors.lua` não é sobrescrito: se mudou desde a instalação, o comando informa onde está o original. Os plugins originais voltam ao caminho anterior. As configurações e os plugins do perfil removido ficam em `after/` para recuperar edições posteriores manualmente. Esses arquivos podem conter dados pessoais e ocupar espaço. A restauração cobre os caminhos listados por `--dry-run`. Ela não reverte pacotes do sistema, contas, dados de aplicativos, caches nem alterações que plugins façam fora desses caminhos. Sem IPC, os arquivos são restaurados e a sessão precisa ser reiniciada.

## Verificação

```bash
python3 -B -m unittest discover -s tests -v
```

Os testes exercitam o sistema de arquivos em diretórios temporários e simulam os serviços do desktop. A validação de manifestos, a compilação e a análise de sintaxe não comprovam o funcionamento simultâneo dos plugins numa sessão interativa.
