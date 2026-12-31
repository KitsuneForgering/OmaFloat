# OmaFloat

Perfil opcional para usar o Omarchy com janelas flutuantes por padrão. O fluxo deve ser confortável com o mouse, preservar os atalhos de teclado e permitir voltar ao mosaico (*tiling*) a qualquer momento.

Tiger e Leopard são referências de interação. A hierarquia visual e os controles seguem o Omarchy. O OmaFloat deve preservar a identidade visual, os temas, os aplicativos nativos e o mecanismo de atualização do Omarchy. O escopo se limita a configurações, dotfiles, componentes Quickshell e plugins integrados ao desktop existente. Ficam fora do escopo criar outro compositor, criar outro ambiente gráfico ou reproduzir a aparência do macOS.

## Próximas melhorias a partir da 0.1.3

Para cada correção, registrar a versão testada, os passos e o resultado. Separar simulação de teste em sessão real.

### P0 — Tela cheia, monitores e recuperação

- [x] **Super+F em janela flutuante** — excluir a tela cheia da regra do Confined Floats. Em sessão real, a ação do atalho no Foot passou de 1584×826 em (8, 65) para 1600×900 em (0, 0). Também funcionou a partir do estado maximizado. Ao sair, a janela voltou à posição e ao tamanho originais.
- [ ] **Super+F em outras configurações** — repetir pelo teclado físico em mosaico, com escala fracionária e no segundo monitor. Conferir as quatro bordas, a ausência de sobreposições e a geometria após sair.
- [ ] **Clamshell** — abrir uma janela no workspace 3 do monitor externo com a tampa fechada. Ao reabrir, manter a janela e o foco no monitor externo. O teste em `tests/test_profile.py` deve conferir o destino da janela além dos blocos 1–10 e 11–20. Na simulação da 0.1.3 a janela foi para a tela interna.
- [ ] **Troca de telas** — repetir em hardware real com espelhamento, extensão, suspensão e desconexão. Conferir se as janelas continuam acessíveis e se o Spaces mostra o bloco correto em cada tela.
- [ ] **Reversão** — em sessão de teste, executar `--install`, `--disable`, `--enable` e `--uninstall`. Comparar arquivos, atalhos, barra e plugins antes e depois. Interromper uma ativação e verificar a recuperação pelo TTY.

### P1 — Personalizações, compatibilidade e janelas

- [ ] **Edições posteriores** — adicionar um atalho a `bindings.lua` com o perfil ativo. Hoje ele fica apenas em `after/` após desativar e reativar. Preservar a edição em uso e sinalizar conflitos com a cópia original, sem sobrescrever nenhuma versão.
- [ ] **Atualizações do Omarchy** — simular uma mudança no trecho que `profile/workspaces.lua` procura. Avisar quando a adaptação não puder ser aplicada e confirmar que a numeração nativa segue funcionando.
- [ ] **Janelas do mesmo aplicativo** — minimizar uma de três janelas, ocultar as outras e alternar pelo dock e pelo teclado. Conferir quais reaparecem, o foco e a ordem das janelas.
- [ ] **Área útil** — validar Super+Ctrl+Alt+↑ com o dock nas três bordas e duas escalas. Manter os controles da janela acessíveis. Testar separadamente de Super+F e de Super+Alt+F.

### P2 — Acabamento e uso diário

- [ ] Corrigir as barras de título que ficam paradas na visão geral. Verificar também Super+E, Super+Shift+E e Super+D no teclado físico.
- [ ] Repetir o mesmo fluxo de janelas com efeitos `standard` e `reduced`. Registrar quando a cintilação acontece e conferir os gestos no touchpad.
- [ ] Usar o perfil por 30 dias, registrando falhas após login, suspensão, troca de telas e atualizações. Transformar cada falha reproduzível em teste de regressão.

## Frente de trabalho — Hyprbars e decorações de janela

A base do perfil é o `omacom/omarchy-hyprland-titlebars` fornecido pelo Omarchy. Ele expõe a interface `hyprbars` no Lua. Personalizar essa instância, preservar as barras funcionais dos aplicativos (*client-side decorations*, CSD) e evitar uma segunda cópia do Hyprbars. Registrar as decisões desta frente nos oito entregáveis existentes.

- **P0** — decorações funcionais, identificação da janela ativa e operações de janela consistentes entre barra de título, dock, mouse e teclado. O MVP deve funcionar com os efeitos desligados.
- **P2** — efeitos avançados de composição, transparência e animações opcionais. Podem ser entregues depois do MVP.

## Perfil experimental e prioridades

O [instalador](omafloat) e o [manifesto](plugins.lock) formam o primeiro experimento reversível. Os [limites conhecidos](README.md) precisam ser verificados em sessão real. Priorizar o comportamento compartilhado antes de ampliar a seleção de plugins.

### Layout persistente

- [x] Guardar os layouts numéricos antigos, iniciar em flutuante e restaurar as exceções ao desinstalar ou reverter uma falha.
- [x] Trocar o ciclo local do Super+L por uma alternância global entre flutuante e mosaico. Verificar a persistência com o leitor de layouts nativo em workspaces diferentes.
- [ ] Confirmar em sessão real que a troca por mouse, teclado, gestos ou monitor respeita a escolha global. Verificar também o login seguinte, a tela cheia, as janelas minimizadas e o clique no indicador do workspace ativo.

### Integrações opcionais

As dez integrações ficam em [integrations.lock](profile/integrations.lock). O teste final de cada grupo precisa incluir o desligamento e a restauração do perfil.

- [ ] **Wine e Heroic** — abrir e cancelar diálogos com WNFP e testar um protocolo personalizado do Heroic em um prefixo de teste.
- [ ] **XWayland** — verificar ícones legados com xembsni e compartilhamento consentido de uma janela via XWayland Video Bridge.
- [ ] **Áudio** — confirmar descoberta de instrumentos via yabridge e testar PipeASIO com uma DAW em prefixo dedicado.
- [ ] **Arquivos** — arrastar arquivos pelo ripdrag, conferir miniaturas de .desktop e .exe com dethumb e testar o filtro e limite da área de transferência com wl-clip-persist.
- [ ] **Decorações** — comparar GTK3, GTK4 e Libadwaita com GTK-NoCSD por aplicativo. Conferir se a barra de título e os controles continuam acessíveis.

### Alta

- [ ] **Ciclo de vida por aplicativo** — fechar e minimizar devem afetar uma janela. Sair solicita encerramento normal. Respeitar o comportamento ao fechar a última janela.
- [ ] **Identidade e alternância** — conciliar App ID, classe inicial, StartupWMClass e arquivo desktop entre dock, barra de título, menu global e Alt+Tab. Testar aplicativos com perfis, diálogos e XWayland.
- [ ] **Posicionamento e encaixe inteligentes** — medir a cascata nativa, o encaixe e os limites da área útil. Verificar que mover uma janela entre telas continua possível.
- [ ] **Continuidade de sessão** — recuperar aplicativos, geometrias e áreas de trabalho sem relançar processos em duplicidade. Distinguir a recuperação da sessão do rollback de configuração.
- [ ] **Central de controle** — reunir áudio, rede, dispositivos, energia e notificações com um único responsável por ajuste.
- [ ] **Layout adaptativo** — testar escala mista e mudança de monitor. Definir como alternar entre o painel de monitores do Omarchy e o HyprDynamicMonitors sem concorrência.
- [ ] **Compartilhamento** — oferecer arquivos, texto e links aos destinos disponíveis. Integrar uma prateleira temporária de arquivos (*File Shelf*) para arrastar e soltar.

### Média

- [ ] **Reduzir movimento** — aplicar a preferência ao compositor, dock, visões gerais e widgets.
- [ ] **Perfis de foco** — ampliar o modo não perturbe com regras de notificação por atividade e restauração do estado anterior.
- [ ] **Tela cheia** — avaliar workspaces dedicados e voltar ao workspace anterior ao sair.
- [ ] **Apresentação** — ocultar notificações e distrações temporariamente.
- [ ] **Privacidade** — indicar uso de câmera, microfone e captura de tela.
- [ ] **Mídia unificada** — compartilhar seleção da sessão MPRIS e comandos entre o player, a ilha e os controles rápidos.

### Gestos em hardware real

- [ ] Confirmar rolagem cinética com dois dedos sem duplicar a inércia do aplicativo.
- [ ] Três dedos para cima abrem o HyMission. Para baixo, mostrar ou restaurar o desktop sem expor janelas previamente ocultas ou minimizadas.
- [ ] Quatro dedos na horizontal alternam workspaces sem levar a janela ativa.
- [ ] Preservar zoom por pinça quando disponível. Testar arrasto com três dedos sem interceptar os gestos verticais.

## Estado em 2026-12-26

Implementado e coberto por testes simulados. Em 2026-12-26 nada disto tinha sido visto em sessão gráfica.

- [x] Barra ativa e inativa distintas, com cores do tema.
- [x] Atalhos para visão geral, mostrar a mesa e Spotlight, que antes dependiam de gesto ou não tinham entrada.
- [x] Encaixe da janela flutuante em metades e na área útil pelo teclado.
- [x] `omafloat --effects reduced` para desligar animações, desfoque e vidro.
- [x] `monitors.lua` guardado na instalação, sem sobrescrever escolhas posteriores.
- [x] Instalação com gestos padrão desligados e Super+L depois do menu de layout.

- [x] `--install` sem opcionais e `--install-all` com todos.
- [x] Dependências instaladas com `omarchy pkg add` a partir de `profile/packages.lock`, autorizadas por `pkexec`.
- [x] `--disable` e `--enable` sem recompilar.
- [x] Reutilização automática dos componentes prontos após falha de compilação ou de ativação.
- [x] Confirmação para reiniciar a máquina depois de instalar ou restaurar o perfil.
- [x] Saída do `--dry-run` em seções.

A confirmar em sessão:

- [ ] `--install-all` de ponta a ponta. Confirmar a ativação na sessão após recuperar os componentes compilados.
- [ ] `--disable` seguido de `--enable` com os módulos nativos carregados.

- [ ] Regra `hyprbars:title_color` por foco e legibilidade em temas claros e escuros.
- [ ] Atalhos novos, encaixe em duas escalas e com dock visível.
- [ ] Restauração pelo dock: traz a janela ao workspace atual, como o dock nativo (decidido e implementado). Confirmar em sessão.
- [ ] Player ativo entre Dynamic Island, Glass Player, OmaWidgets, Devices e Audio Control.
- [ ] Quem escreve telas entre Lacquer, OmaSettings, painel do Omarchy e HyprDynamicMonitors.
- [ ] Licença do hypr-kinetic-scroll, que não publica arquivo de licença.

## Temas, notificações e telas — 2026-12-31

Testado: `unittest` (76) e painel renderizado fora da tela, com serviço falso, no tema atual e no Catppuccin Latte. Nada foi instalado na sessão.

- [ ] Reinstalar e conferir em sessão o centro de notificações, os popups empilhados, o teclado do painel, o Alt+Tab e o dock em um tema claro e um escuro.
- [ ] Validar em sessão a troca de tema claro/escuro na ilha e no Launchpad. Conferir a seleção por mouse e teclado, a preferência explícita da ilha e o comportamento com animações desligadas.
- [ ] Samsung 1600×900 espelhando o notebook 1920×1080: a imagem é reduzida e perde nitidez. A tela é responsabilidade do Omarchy. Comparar espelhar em 1600×900 nas duas telas com estender.

## Sessão real em 2026-12-27

Um monitor 1600×900, pelas capturas em `docs/media`. Atalhos enviados por teclado virtual (uinput).

Visto funcionando: barras de título, dock, menu global, encaixe em metades e área útil, Launchpad, notificação do Super+L.

Falhas e pendências:

- [ ] Super+crase e Super+Shift+crase colidiam com o console Quake do Omarchy (keycode 49). Trocados por Super+E e Super+Shift+E. Falta confirmar os novos atalhos em sessão.
- [ ] Na visão geral (HyMission), as barras de título ficam no lugar enquanto as janelas encolhem.
- [ ] Ocupar a área útil deixa a base da janela sob o dock.
- [ ] Super+D não disparou pelo teclado virtual, embora `desktop.py desktop` funcione. Confirmar no teclado físico.
- [ ] O menu global mostrou "Discord" para um terminal com app-id desconhecido (`demo-term`).

## Antes de ampliar a implementação

**Primeiro passo** — identificar a versão estável do Omarchy e reproduzir o fluxo de janelas flutuantes sem o OmaFloat. Usar essa sessão como referência para comparar comportamento e consumo de recursos.

Concluir os oito entregáveis das fases 1 a 4 antes de expandir o protótipo. Os caminhos abaixo são sugestões para organizar os resultados da pesquisa.

- [x] `docs/omarchy.md` — análise da arquitetura da versão estável, com fontes e versões.
- [ ] `docs/experiencia.md` — comparação por tarefa entre o modo flutuante atual e as interações de Tiger e Leopard. Há um [rascunho](docs/experiencia.md), falta reproduzir em sessão.
- [x] `docs/plugins.md` — matriz de avaliação dos candidatos, com evidências e limitações.
- [x] `docs/dependencias.md` — grafo de dependências e conflitos entre componentes.
- [x] `docs/arquitetura.md` — proposta de integração em três camadas e responsabilidades de cada componente.
- [x] `docs/estrutura.md` — árvore mínima proposta para o repositório e finalidade de cada diretório.
- [x] `docs/roadmap.md` — sequência de entregas pequenas, com pré-requisitos, critérios de aceite e forma de reversão.
- [x] `docs/desenvolvimento-proprio.md` — lacunas que exigem código próprio e justificativa para cada uma.

## Fase 1 — Pesquisa e descoberta

### Estabelecer a referência

- [ ] Registrar data, versão estável e revisão do Omarchy, versões de Hyprland e Quickshell, hardware, monitores e escalas. Distinguir a instalação local dos padrões da versão estável.
- [x] Mapear a inicialização da sessão, a ordem de leitura das configurações e como o Omarchy aplica atualizações e migrações.
- [x] Inspecionar a ativação do modo flutuante, as regras de janela, os atalhos, o foco e a transição para o mosaico.
- [ ] Examinar dock, barra, shell, temas, plugins e hooks. Identificar pontos de extensão e separar arquivos do pacote de configurações do usuário.
- [ ] Reproduzir tarefas com várias janelas do mesmo aplicativo, diálogos, áreas de trabalho e monitores. Registrar passos, resultado observado, comportamento desejado e impacto de cada diferença.
- [ ] Capturar telas do Omarchy padrão em modo flutuante com janelas sobrepostas e foco alternado. Registrar aplicativos, temas claro e escuro, posições e dimensões para repetir a comparação na fase 6.
- [ ] Consultar fontes sobre Tiger e Leopard e distinguir as interações de cada versão. Indicar quais fazem sentido no Omarchy.
- [ ] Medir CPU, memória, uso da GPU e tempo por quadro em repouso e durante os mesmos fluxos. Registrar o método para repetir as medições.

### Avaliar opções existentes

- [ ] Examinar o [catálogo de plugins](https://plugins.omarchy.org/) e o [repositório do marketplace](https://github.com/omacom/omarchy-plugin-marketplace). Verificar como os plugins são distribuídos, atualizados e removidos.
- [ ] Pesquisar também plugins do Hyprland e componentes Quickshell fora do catálogo. Confirmar o repositório de origem de cada projeto antes de avaliá-lo.

Cada marca abaixo indica uma avaliação concluída. A presença no catálogo não garante compatibilidade. Distinguir os candidatos históricos abaixo da seleção experimental em `plugins.lock`.

- [ ] [jwm3000/omarchy-windows](https://github.com/jwm3000/omarchy-windows)
- [ ] [hisnameismarco/odock](https://github.com/hisnameismarco/odock)
- [ ] [kristofferR/omarchy-expose](https://github.com/kristofferR/omarchy-expose)
- [ ] [iamcheyan/omarchy-overview-workspaces](https://github.com/iamcheyan/omarchy-overview-workspaces)
- [ ] [JesperFiltenborg/omarchy-glass-dock](https://github.com/JesperFiltenborg/omarchy-glass-dock)
- [ ] [hyprnux/hyprglass](https://github.com/hyprnux/hyprglass)
- [ ] Tabanarchy
- [ ] Vetro
- [ ] Hyprbars — preencher a matriz com os resultados da análise de viabilidade abaixo.

Preencher a matriz para cada candidato. Distinguir resultados medidos, informações do mantenedor, itens não verificados e critérios que não se aplicam.

| Critério | O que registrar |
| --- | --- |
| Origem e manutenção | URL, revisão, licença, atividade recente e suporte às versões atuais |
| Cobertura | Funções atendidas, limitações e comportamento em modo mosaico |
| Compatibilidade | Dependências, versões de Omarchy e Quickshell e ABI do Hyprland para plugins nativos |
| Desempenho | Variação de CPU, memória, GPU e tempo por quadro em relação à sessão de referência |
| Segurança | Procedência, permissões, scripts de instalação e acesso a dados da sessão |
| Configuração e conflitos | Arquivos e chaves alterados, componente responsável, atalhos e funções sobrepostas |
| Ciclo de vida | Como instalar, atualizar, desativar, remover e recuperar a sessão após falha |
| Decisão | Adotar, descartar ou investigar, com evidências e pendências |

### Hyprbars — pesquisa e viabilidade

- [x] Inspecionar as configurações de decoração do Omarchy, incluindo bordas, cantos, sombras e regras por janela. Identificar o que muda ao ativar o modo flutuante ou trocar de tema.
- [x] Analisar a implementação atual do Hyprbars no repositório de origem. Registrar a revisão e catalogar todos os parâmetros, valores padrão e pontos de extensão para desenho, entrada e ações dos botões.
- [ ] Reproduzir os limites da personalização por configuração e identificar quais melhorias exigiriam alterações no Hyprbars original.
- [ ] Listar os aplicativos com CSD funcionais. Investigar como detectá-las e impedir que o Hyprbars acrescente uma segunda barra ou repita botões. Registrar os casos em que a detecção falha.
- [ ] **P2** — investigar a integração com os efeitos nativos do Hyprland e com o HyprGlass. Verificar recorte dos cantos, sombras e transparência na junção entre barra e janela.

## Fase 2 — Especificar a experiência

Para cada item, descrever uma tarefa reproduzível, o resultado esperado e o que o Omarchy já oferece. Marcar o item quando o requisito e seu critério de aceite estiverem documentados.

### Janelas e controles da barra de título (P0)

- [ ] Definir posicionamento automático e cascata que mantenham as janelas acessíveis na área útil de cada monitor.
- [ ] Especificar qual janela recebe foco e fica à frente ao abrir, clicar, alternar, minimizar, restaurar e fechar.
- [ ] Definir onde arrastar a barra para mover a janela e como redimensioná-la pelas bordas e pelos cantos. Compatibilizar essas ações com o encaixe, o posicionamento automático e os atalhos existentes.
- [ ] Especificar o resultado de minimizar, maximizar, restaurar e fechar em cada estado da janela. Definir uma ação previsível para o clique duplo na área livre da barra, sem acionar os botões.
- [ ] Investigar um menu de contexto na barra de título e quais ações oferecer em cada estado.
- [ ] Identificar quando salvar e recuperar posição e tamanho, inclusive após desconectar um monitor ou mudar a escala.
- [ ] Definir foco, posição e controles de diálogos e janelas transitórias em relação à janela principal. Especificar quando ocultar e recuperar a barra ao entrar e sair da tela cheia.

### Hyprbars — desenho e compatibilidade (P0)

- [ ] Definir altura da barra, margens, espaçamento e áreas de clique por escala. Alinhar a tipografia do título à interface do Quickshell.
- [ ] Projetar botões compactos e reconhecíveis, com posição configurável à esquerda ou à direita. Distinguir os estados normal, sob o ponteiro e pressionado.
- [ ] Unificar o arredondamento dos cantos e o traçado da borda entre a barra e o conteúdo, sem frestas nem linhas duplas.
- [ ] Usar as cores do tema ativo do Omarchy para distinguir a janela em foco das demais pelo título e pela barra, reduzindo a dependência de bordas coloridas.
- [ ] Definir uma política de decoração para GTK, Qt e Electron em Wayland nativo e XWayland. Indicar quando preservar CSD, aplicar SSD ou abrir uma exceção por aplicativo, inclusive para interfaces com desenho próprio.

### Dock

- [ ] Distinguir aplicativos fixados, em execução e com várias janelas. Definir agrupamento e indicadores de atividade.
- [ ] **P0** — especificar como minimizar pela barra de título e restaurar pelo dock escolhido uma janela específica de um grupo sem perder as demais.
- [ ] Definir prévias de janelas e ações dos menus de contexto.
- [ ] Descrever quando ocultar e revelar o dock e como arrastar para fixar, reordenar ou remover itens.
- [ ] Avaliar ampliação opcional dos ícones ao passar o ponteiro.

### Navegação

- [ ] Especificar a visão geral de todas as janelas e a do aplicativo ativo, inspiradas no Exposé.
- [x] Integrar o [Spaces](https://github.com/tornikegomareli/omarchy-spaces) à barra no lugar de `omarchy.workspaces` e o Launchpad para a grade de aplicativos.
- [ ] Testar a troca por rolagem e o foco pela prévia do Spaces nos modos flutuante e mosaico. Conferir a numeração em dois monitores. Conferir busca, paginação e abertura no Launchpad pelo ODock e pelo teclado.
- [ ] Definir cantos ativos (*Hot Corners*), alternância entre aplicativos e a ação de mostrar a área de trabalho e voltar.

### Shell

- [ ] Definir o conteúdo contextual da barra superior e o comportamento dos menus quando o aplicativo oferece suporte.
- [ ] Verificar os fluxos de busca de aplicativos e arquivos, notificações, indicadores do sistema e ajustes rápidos.
- [ ] Avaliar ícones opcionais na área de trabalho.

### Aparência e desempenho

- [ ] **P2** — avaliar sombras do compositor para evidenciar a profundidade entre janelas sobrepostas e superfícies translúcidas que preservem a legibilidade dos títulos.
- [ ] **P2** — avaliar animações opcionais consistentes, incluindo minimização no estilo Genie.
- [ ] Definir como desligar os efeitos e estabelecer limites de consumo e fluidez a partir das medições em GPU integrada. Garantir que todas as ações continuem disponíveis sem efeitos.

## Fase 3 — Projetar a arquitetura

- [ ] **Compositor** — mapear quais configurações e plugins nativos do Hyprland controlam janelas, posicionamento, entrada, decorações, animações e composição.
- [ ] **Shell** — mapear como Quickshell e plugins do Omarchy apresentam aplicativos, dock, painéis, sobreposições e navegação.
- [ ] **Integração** — definir os dotfiles e scripts mínimos para ativar o perfil, coordenar as camadas, validar versões e restaurar configurações.
- [ ] Identificar uma única fonte de verdade para cada estado de janela, foco, minimização, agrupamento por aplicativo e área de trabalho. Indicar quem pode alterar cada estado e como os demais componentes recebem mudanças.
- [ ] Mapear como os botões do Hyprbars, os atalhos e o dock escolhido consultam e alteram o mesmo estado da janela. Desenhar o fluxo de minimização e restauração, inclusive após reiniciar a shell com janelas minimizadas.
- [ ] Delimitar as regras de decoração do perfil flutuante e como desativá-las ao voltar ao mosaico, preservando o comportamento nativo do Hyprland.
- [ ] Montar o grafo com relações de dependência, conflito e substituição. Identificar componentes opcionais e combinações que precisam de isolamento.
- [ ] Propor a estrutura mínima do repositório a partir das responsabilidades confirmadas, sem criar diretórios especulativos.

## Fase 4 — Escolher a estratégia de integração

Registrar a primeira opção suficiente para cada requisito. Aplicar a ordem geral abaixo, exceto para decorações de janela, que seguem a sequência específica desta fase.

1. Usar o recurso nativo do Omarchy.
2. Configurar o recurso existente.
3. Adotar um plugin compatível.
4. Propor a melhoria ao projeto de origem (*upstream*).
5. Manter um pequeno adaptador de integração.
6. Criar um componente apenas se as opções anteriores forem insuficientes.

### Ordem de decisão para decorações

1. Aproveitar a configuração existente do Omarchy.
2. Usar os parâmetros e pontos de extensão nativos do Hyprbars.
3. Aplicar regras de janela do Hyprland.
4. Usar pequenos adaptadores de integração.
5. Propor alterações ao Hyprbars original (*upstream*).
6. Investigar o **OmaBars** como derivado do Hyprbars somente se as opções anteriores não atenderem aos requisitos.

- [ ] Se o Hyprbars original for insuficiente, documentar em `docs/desenvolvimento-proprio.md` a lacuna reproduzível, a justificativa arquitetural do OmaBars, os custos de manutenção, as obrigações de licença e a compatibilidade com a ABI do Hyprland a cada atualização. Só considerar a criação de um fork após essa análise.

### Consolidar as decisões

- [ ] Vincular cada requisito a uma decisão, ao componente responsável e ao teste correspondente. Justificar as opções descartadas antes de propor código próprio.
- [ ] Eliminar sobreposições de controle ou documentar como isolar os componentes. Priorizar extensões existentes e evitar forks, serviços em segundo plano redundantes e alterações no núcleo do Omarchy.
- [ ] Ordenar as entregas por dependência e risco. Avaliar como primeiro incremento um perfil reversível que permita abrir, mover e restaurar janelas e voltar ao mosaico.
- [ ] Revisar os oito entregáveis iniciais e resolver pendências que impeçam avaliar a compatibilidade ou a recuperação do primeiro incremento.

## Fase 5 — Distribuição e reversão

### Integrar as decorações ao perfil flutuante

- [ ] **P0** — aplicar o desenho da fase 2 pelo mecanismo escolhido na fase 4. Atualizar as cores com o tema e aplicar as exceções de CSD sem duplicar barras ou botões.
- [ ] **P0** — integrar os gestos e controles da barra às operações de janela e ao dock escolhido. Restringir as mudanças ao perfil flutuante.
- [ ] **P2** — ajustar as sombras do compositor para separar janelas sobrepostas. Permitir desligar sombras, transparência e animações sem alterar o comportamento dos controles.

### Instalar, atualizar e reverter o perfil

- [ ] Registrar dependências, origem, revisões testadas e versões compatíveis em manifesto ou arquivo de travamento (*lockfile*).
- [ ] Oferecer diagnóstico antes de alterar arquivos. Detectar conflitos, mostrar as alterações previstas e preservar as configurações anteriores. Nunca sobrescrever personalizações silenciosamente.
- [ ] Separar instalação, ativação e desativação. Repetir cada operação sem duplicar regras, atalhos, plugins ou entradas de configuração.
- [ ] Validar a ABI antes de carregar plugins nativos do Hyprland. Em caso de incompatibilidade, impedir o carregamento e oferecer recuperação mesmo sem acesso à sessão gráfica.
- [ ] Implementar atualização compatível com o mecanismo nativo do Omarchy e reversão para a última combinação funcional de configurações e dependências.
- [ ] Restaurar integralmente a configuração original de decorações ao desativar o perfil, inclusive regras, plugins e valores personalizados.
- [ ] Desinstalar apenas o que pertence ao OmaFloat. Restaurar o estado anterior e detectar edições do usuário feitas desde a instalação.

## Fase 6 — Validar em uso real

Registrar versões, passos, resultado esperado, resultado observado e regressões.

- [ ] Instalar, ativar e desativar repetidamente em uma instalação limpa e em outra personalizada. Comparar os arquivos antes e depois.
- [ ] Testar GTK, Qt, Electron e interfaces com desenho próprio em Wayland nativo e XWayland. Conferir CSD, SSD e exceções em janelas normais, diálogos e tela cheia, sem barras ou botões duplicados.
- [ ] Mover, redimensionar, encaixar, maximizar, restaurar e fechar janelas com mouse e teclado. Conferir o clique duplo, os estados dos botões nas duas posições e o comportamento nativo ao voltar ao mosaico.
- [ ] Abrir duas janelas do mesmo aplicativo, minimizar uma, mudar de área de trabalho e restaurá-la pelo dock. Conferir identidade, foco, geometria e agrupamento.
- [ ] Mover janelas pela visão geral, mostrar a área de trabalho e retornar. Verificar se todas as janelas continuam acessíveis.
- [ ] Repetir com um e vários monitores, resoluções e escalas distintas e desconexão de uma tela. Conferir o alinhamento das bordas e das áreas de clique após mover a janela entre telas.
- [ ] Alternar entre temas claros e escuros com a sessão ativa e verificar barra, dock, decorações e menus. Comparar capturas com as da fase 1 usando os mesmos aplicativos, temas e posições. Avaliar profundidade, continuidade dos cantos e reconhecimento da janela ativa entre janelas sobrepostas.
- [ ] Repetir os fluxos da fase 1 em máquina com GPU integrada. Medir a variação de CPU, memória, GPU e tempo por quadro com o perfil desligado, ligado sem efeitos e, para P2, ligado com efeitos.
- [ ] Testar separadamente atualizações do Omarchy, do Hyprland e dos plugins, incluindo o Hyprbars se adotado. Simular falha de plugin e ABI incompatível em ambiente de teste e recuperar uma sessão utilizável.
- [ ] Reverter uma atualização e testar a desinstalação completa. Comparar com o estado inicial, conferir edições posteriores e verificar se ficaram processos ou referências órfãs.

## Critérios de aceite do MVP (P0)

- [ ] O perfil abre janelas flutuantes por padrão. Cada janela tem uma única barra de título quando aplicável, preserva os controles próprios do aplicativo e indica o foco nos temas claro e escuro, mesmo sem efeitos.
- [ ] O usuário consegue mover, redimensionar, encaixar, minimizar, maximizar, restaurar e fechar janelas com o mouse. Os atalhos continuam funcionando e o clique duplo segue a ação definida na fase 2.
- [ ] Com duas janelas do mesmo aplicativo, minimizar uma pela barra e restaurá-la pelo dock recupera a janela correta, com foco e geometria esperados, sem alterar a outra.
- [ ] Diálogos permanecem acessíveis e a barra não cobre o conteúdo em tela cheia. Os controles continuam alinhados e utilizáveis nas resoluções e escalas testadas.
- [ ] Sem efeitos opcionais, o perfil respeita os limites de consumo e fluidez definidos na fase 2 para GPU integrada.
- [ ] Desativar o perfil recupera o mosaico nativo e a configuração anterior de decorações, sem regras residuais nem perda de personalizações.
