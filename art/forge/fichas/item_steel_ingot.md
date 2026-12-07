# Ficha: Lingote de aço (`steel_ingot`) — "Barra de revenido"

> Status: ficha aprovada em 2026-12-07; 1ª forma ("trapézio" comprido, 3D placa fina) recusada ("feio demais,
> principalmente no chão"); 2ª forma aprovada e instalada em 2026-12-07; aguarda o teste no jogo. A arte provisória da
> O8-2 ficou em `out/pixel/_installed_before_v3/steel_ingot_o8-2/`.

## Como ficou (2ª forma)
- **Ícone:** lingote de molde gordo e curto (topo plano, quatro rampas até a base mais larga), tons chapados por face,
  fio polido branco na quina da frente até onde começa o revenido (palha -> azul) na ponta direita; talho no topo.
- **Na mão e no chão: o ícone** (`icon_in` com todas as perspectivas menos `none`), como o lingote de ferro do jogo.
  O 3D só aparece no braseiro, na bigorna e na tenaz (contexto `none`, deitado pelo `SmithPieceRender`).
- **3D:** trapézio em dois degraus, base 4,5 x 9 x 1 e topo 3,5 x 8 x 1 (2 px de espessura, centrados em z = 0, a
  meia espessura do `LYING_HALF`), fio polido no topo e revenido nas rampas da ponta +Y.

## Conceito
- **Uma frase:** a barra de aço que sai do cadinho de ferro e carvão, mais comprida e baixa que o lingote de ferro,
  com as cores de revenido (palha, bronze, azul) correndo pelas quinas.
- **O que é e para que serve:** material do tier 2 da ferraria. Vai ao ninho do braseiro, à bigorna (vira peça em
  obra da espada curta de aço) e à tenaz; sai da lingoteira com `metal=steel`.
- **De quem é e de onde vem:** do ferreiro de vila que conhece a liga (esboço de aço). Ferro + carvão, sem Véu.
- **Investimento (em palavras):** de ofício, um passo acima do ferro: o mesmo metal de trabalho, mas com o
  acabamento de quem tempera em óleo. Sem latão, sem gema, sem brilho.
- **Afinidade e lore:** nenhuma mágica. As cores de revenido são o sinal do óleo (a "uma coisa nova" do tier 2).
- **Referências:** `pixel/items/veiled_iron_ingot.py` (trapézio e 3D deitado), `iron_ingot` vanilla (o que se
  compara no slot), `short_sword.py` (k=2, tons chapados).

## Como é visto no jogo
- **Onde:** no slot (ao lado do lingote de ferro vanilla, num inventário cheio), na mão, no chão; em 3D deitado no
  ninho do braseiro, na bigorna e preso na tenaz, de 2 a 6 blocos.
- **Perspectivas que importam:** GUI 2x a 4x com o ferro ao lado; o 3D deitado visto de cima e de 3/4 (ninho e
  bigorna); a tenaz em 1ª pessoa.

## Forma
- **Tipo da forja:** `held3d` (ícone 32 + modelo 3D), `stack=64`.
- **Silhueta:** trapézio de lingote (o mesmo tipo do velado, para caber no imaginário da lingoteira), porém **mais
  comprido e mais baixo**: barra, não tijolo. A diagonal do slot fica mais cheia (o aviso de "silhueta curta" some).
- **Ponto focal:** a quina de cima polida, quase branca, onde o revenido muda de palha para azul (o maior contraste
  perto do centro do ícone, não na ponta).
- **Onde vai o detalhe:** (1) as quinas com a faixa de revenido de 1 px; (2) a quina polida do topo; (3) o talho
  da lingoteira no topo (marca de ofício, um traço só, atravessado).
- **Tamanho e orçamento:** ícone 32x32. 3D k=2: base 4 x 9 x 1 px e topo 3 x 8 x 0,5 px (contra 4 x 7 x 1,5 do
  velado), duas caixas; autorado em pé (+Y), face larga em +Z, como o velado.

## Cor e material
- **Materiais:** `metal` nas faces, faixa baixa (sem placa branca em degraus); revenido e polimento por `touch`.
- **Rampas:** `S.ACO` puxado um pouco mais para o cinza-azulado escuro no corpo (mais escuro e frio que o ferro
  vanilla, que é quase branco); **rampa nova `REVENIDO`**: palha (200, 170, 96) → bronze (168, 112, 70) → púrpura
  (110, 72, 112) → azul (64, 96, 160). Ícone e 3D com as mesmas rampas.
- **Revenido:** só nas quinas e numa ponta do topo, como mancha de calor que correu; nunca a peça inteira (vira
  arco-íris). Palha perto da quina polida, azul indo para a ponta.
- **Brilho:** nenhum (metal frio). **Animação:** nenhuma.
- **Evitar:** arco-íris chapado; placa branca em degraus; ficar parecido com o netherite (escuro demais, sem cor);
  confundir com o lingote velado (ciano).

## Regras de jogo
- Pilha 64, sem classe Java. Nada muda no comportamento (O8-2/O8-3 já o tratam).

## Lang
- pt-br: Lingote de aço — "Ferro e carvão fundidos juntos. Mais duro que o ferro, pede têmpera em óleo."
- en: Steel Ingot — "Iron and charcoal melted together. Harder than iron; it wants an oil quench."

## Teste no jogo
`/give @s oldstories:steel_ingot` e `/give @s minecraft:iron_ingot`: lado a lado no inventário (2 escalas de GUI),
na mão, no chão. No braseiro: lingote no ninho (3D deitado), na bigorna e na tenaz, de dia e à noite.
`/setblock ~ ~ ~ oldstories:ingot_mold[metal=steel,cast=cold]` para ver se a lingoteira conversa com o item.
