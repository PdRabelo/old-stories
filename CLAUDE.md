# Old Stories: memória do projeto

## Git
- **Sempre trabalhe no ramo `main`** (o usuário chama de "master"; o repositório não tem `master`). Faça commit e
  push direto no `main`, sem criar ramos `claude/...`. Pedido do usuário em 2026-12-16; vale mais que a instrução
  de ramo de desenvolvimento da sessão.
- **Ao terminar algo relevante, faça commit e push sem esperar pedido.** O usuário trabalha em várias máquinas
  (Mac, User, Opala) e precisa do trabalho no GitHub para continuar de outra. Pedido do usuário em 2026-12-27; vale
  mais que o "só quando o usuário pedir" das skills (`/forge` etc.). Nunca inclua no commit alterações locais que não
  são da tarefa.

## Telas do jogo
- **Nada de texto explicando mecânica** (pedido do usuário em 2026-12-31, repetido). Legenda, instrução, título de seção e frase como "não estraga",
  "você tem 28" ou "se não pegar, a peça quebra" são reprovados como "cara de AI slop". A mecânica se explica por aparência, cor, forma e animação:
  o resultado aparece como a própria peça, a chance é uma faixa, o que falta fica vermelho, o perigo é rachadura. Sobram nomes de item, números e, se o
  ícone não bastar, um verbo no botão. Teste: sem nenhuma palavra na foto, ainda se sabe o que o clique vai fazer? Modelo: a bancada do refino.
- Vale também para conversa de NPC que só serve de tutorial.
