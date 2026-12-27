# OmaFloat

Camada opcional sobre o Omarchy 4.6.3 que melhora o modo de janelas flutuantes. Não é distribuição, ambiente gráfico nem framework. Progresso e pendências ficam em `todo.md`, decisões em `docs/`.

## Regras

- O projeto já está em andamento. Preserve o que existe e as alterações não commitadas.
- Não faça commit, reset ou force-push sem autorização explícita.
- Prefira o recurso nativo, depois configuração, depois patch pontual. Não crie daemon, event bus ou framework.
- Preserve o tiling, os temas, os atalhos e os aplicativos do Omarchy, inclusive o Folio.
- Não amplie a lista de componentes sem aprovação. Fixe revisões em `plugins.lock` e `profile/integrations.lock`.
- Dependências de sistema vão em `profile/packages.lock` e são instaladas com `omarchy pkg add` via `pkexec`. Não use `sudo`.
- Nada de `LD_PRELOAD` global nem downgrade de pacotes do sistema.
- Não fixe nomes de monitor nem coordenadas.
- A instalação precisa ser idempotente e reversível, sem desfazer escolhas posteriores do usuário.
- Não instale o perfil nem altere a sessão do usuário sem pedido.
- Só chame de verificado o que foi executado. Separe teste automatizado, teste manual e não testado.

## Responsabilidades

Estado de janelas: Hyprland. Decorações: titlebars do Omarchy. Visão geral: HyMission. Shell: omarchy-shell. Telas: Omarchy (HyprDynamicMonitors instalado e parado). Tampa: Omarchy e Clamshell. Mídia: MPRIS. Áudio: PipeWire. Temas: Omarchy. Ciclo de instalação: `omafloat`.

## Verificação

    python3 -B -m unittest discover -s tests -v
    Hyprland --verify-config -c <arquivo.lua>

Os testes simulam o Hyprland. `--verify-config` confere chamadas nativas sem tocar na sessão, mas não carrega plugins.
