# Estrutura do repositório

```text
omafloat            instalador e reversão
plugins.lock        origens e revisões do perfil
profile/            arquivos copiados para ~/.config/omafloat
  profile.lua       ajustes do compositor
  plugin-settings.json  preferências portáteis da barra, plugins e touchpad
  layout.py         alternância global (Super+L)
  desktop.py        ações de janela compartilhadas
  native.py         carga de módulos com verificação de ABI
  integrations.py   ferramentas opcionais
  integrations.lock origens das opcionais
  packages.lock     pacotes de sistema por componente
tests/              testes sem sessão gráfica
docs/               pesquisa e decisões
```

É a árvore atual mais `docs/`. Não há motivo para criar outros diretórios agora.
