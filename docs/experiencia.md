# Experiência de uso do OmaFloat

O objetivo é que quem já usa Omarchy reconheça a própria mesa ao ativar o modo flutuante. Do macOS, aproveitamos ideias de interação como encontrar uma janela pela prévia e voltar à tarefa com o foco preservado. O tema e a tipografia vêm do Omarchy. A posição dos controles segue as escolhas do perfil.

## Critérios para novas interações

- **Abrir um aplicativo.** A grade se chama Apps no dock e nos atalhos, como no menu do Omarchy. A busca tem uma ação própria, Search.
- **Localizar uma janela.** Abrir a visão geral, selecionar uma janela pelo mouse ou teclado e conferir o foco. Cancelar deve devolver o foco à janela anterior.
- **Organizar a mesa.** Encaixar duas janelas e alternar entre flutuante e mosaico sem perder o workspace. Conferir se as ações continuam acessíveis nos temas claro e escuro.

## Interações entre plugins

- **ODock, Alt+Tab e menu global.** Selecionar a mesma janela minimizada pela prévia ou pelo teclado deve restaurá-la uma vez, trazê-la à frente e fazer o menu acompanhar o foco.
- **Dynamic Island e barra.** Expandir os controles de mídia e voltar ao menu do aplicativo. Conferir se os cliques chegam ao menu e se a janela continua com foco.
- **Dynamic Island, Glass Player e OmaWidgets.** Com dois players abertos, conferir se o título exibido corresponde ao destino de pausa e avanço em cada controle. Repetir após trocar a fonte e fechar o player ativo.

Esses fluxos aguardam validação em sessão real.

A tabela abaixo usa versões antigas do macOS como referência para avaliar essas tarefas.

**Estado: rascunho.** A coluna do Omarchy vem da leitura do código ([omarchy.md](omarchy.md)). Nenhuma tarefa foi reproduzida em sessão. A entrega só fecha depois disso.

## Referências

- [Tiger Quick Reference (BU)](https://www.bumc.bu.edu/it/files/2012/03/macos-quick-reference-tiger.pdf): Exposé em F9 (todas as janelas), F10 (aplicativo) e F11 (mesa), Cmd-M para minimizar.
- [Desktop no Leopard (InformIT)](https://informit.com/articles/article.aspx?p=1157196) e [dicas do Leopard (Computerworld)](https://www.computerworld.com/article/1319575/make-leopard-leap-time-saving-tips-for-os-x-10-5.html): o Leopard acrescenta Spaces (visão geral em F8, com transferência de janelas), Stacks e Quick Look.
- Ocultar (Cmd-H), sair (Cmd-Q) e alternar (Cmd-Tab, Cmd-crase) vêm de conhecimento geral, sem fonte conferida.

São fontes secundárias. Não encontrei a Human Interface Guidelines da época.

## Comparação por tarefa

| Tarefa | Tiger / Leopard | Omarchy 4.6.3 | OmaFloat pretende | Critério de aceite |
| --- | --- | --- | --- | --- |
| Abrir várias janelas | Cascata | Cascata de 4 posições | Manter a nativa | Barras de todas as janelas alcançáveis |
| Identificar o foco | Barra inativa esmaecida | Só a borda muda | Cor de barra e título por foco | Distinguível em tema claro e escuro sem efeitos |
| Fechar uma janela | Fecha a janela, o app pode seguir aberto | Botão e Super+W | Igual ao nativo | Outras janelas do app permanecem |
| Minimizar e restaurar | Para o Dock | Botão, Super+M, dock nativo | Restaurar a janela exata | Geometria e foco recuperados |
| Maximizar | Botão de zoom alterna tamanhos | Maximiza, desfeito se outra janela abrir | Manter o nativo | Restaurar volta à geometria anterior |
| Ocultar aplicativo | Cmd-H | Não há | Menu do dock e menu global | Só o app escolhido some e volta inteiro |
| Ver todas as janelas | Exposé | Não há | HyMission, Super+E | Todas alcançáveis, inclusive em outra tela |
| Ver workspaces | Spaces | Indicador na barra | Spaces com ícones e prévias por monitor | Focar uma janela de outro workspace pela prévia na barra |
| Mostrar a mesa | F11 | Não há | Super+D ou três dedos para baixo | Janelas já minimizadas não reaparecem |
| Alternar apps | Cmd-Tab, Cmd-crase | Alternador nativo por janela | Alt+Tab por aplicativo | Recupera app oculto |

## Fora do escopo

Barra de menus global obrigatória, aparência Aqua, Stacks e animações como requisito.

## Divergências conhecidas

- O perfil centraliza os títulos e mantém os controles à esquerda.
- Quatro dedos para os lados troca de workspace no OmaFloat. No Omarchy padrão leva a janela junto.
- Com gestos padrão desligados, o OmaFloat não registra gestos.
