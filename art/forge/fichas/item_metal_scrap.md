# Ficha: Sucata de metal (`metal_scrap`)

> Status: aprovada em 2026-11-29 | forma aprovada em 2026-11-29 (silhueta "pilha") | instalado em 2026-11-29
>
> **2026-12-05 (O8-1):** a sucata não sai mais de peça rachada (tensão fora, OFICIOS_FERRARIA seção 23) nem tem pureza
> (O5b-2). O item continua: entra no cadinho como minério de ferro.

## Conceito
- **Uma frase:** um punhado de aparas torcidas e lascas de ferro, o que sobra de uma peça que rachou.
- **O que é e para que serve:** sai quando a tensão da peça chega a 100 na bigorna ou quando a salmoura acha a
  tensão (docs/OFICIOS_FERRARIA.md 7 e 8.4). Volta ao cadinho como minério, com 15 pontos a menos de pureza (20 no
  ferro velado). Escolhida para servir a qualquer peça forjada no futuro (machado, lança, armadura), não só à
  espada: por isso é retalho genérico, não "lâmina partida".
- **De quem é e de onde vem:** do chão da ferraria, Reino central. Todo ferreiro tem um balde disto.
- **Investimento (em palavras):** de ofício, o mais simples do lote: ferro forjado com carepa, sem enfeite.
- **Referências:** `iron_nugget` e `raw_iron` vanilla (não pode ler como nenhum dos dois), `workpiece` (mesma
  carepa e mesmo ferro, `_smithy.FERRO_FORJA` e `CAREPA`), `veil_druse_fragment` (montinho de lascas no lote).

## Como é visto no jogo
- **Onde e de que distância:** no slot e na tenaz/no ninho do braseiro (a sucata entra no cadinho; não fica na
  bigorna depois de rachar, ela pousa ali até alguém tirar).
- **Perspectivas que importam:** inventário (GUI 2× a 4×), deitada na bigorna (o `AnvilRenderer` desenha o ícone
  chapado, de cima, a 1 a 3 blocos), no chão.

## Forma
- **Tipo da forja:** `item` (32×32, 2D).
- **Silhueta escolhida:** "pilha": três lascas serrilhadas empilhadas e duas aparas, uma espetada para cima com a
  ponta curvada. Recusadas: "montinho" (a apara em anel lia como alça), "leque" (lia como o símbolo i),
  "espiral" (caracol).
- **Ponto focal:** a quebra clara de uma das aparas (metal vivo no corte), o único ponto claro contra a carepa.
- **Onde vai o detalhe:** (1) a apara maior, torcida (a curva diz "metal dobrado", não pedra); (2) as bordas
  serrilhadas de corte; (3) 2 ou 3 lascas miúdas soltas em volta.
- **Tamanho e orçamento:** ícone 32×32, ocupando uns 24×18 px; 12 a 24 cores.

## Cor e material
- **Materiais:** `metal_worn` nas aparas, carepa preta-azulada nas manchas, o corte claro em `metal`.
- **Rampas:** `_smithy.FERRO_FORJA` (o ferro da peça em obra) e `CAREPA`; nada de cor nova.
- **Brilho:** nenhum. **Animação:** nenhuma.
- **Evitar:** ler como pepita (bolinhas), como minério cru (torrão marrom), como pilha de moedas ou como ferradura.

## Regras de jogo
- **Item:** pilha 64 (sucatas de pureza diferente não empilham, como o minério). Sem classe Java. Pureza na dica
  (componente `oldstories:purity`). Está nos `ores` do ferro em `smith_material/iron.json` e é o `scrap` do ferro e
  do ferro velado.

## Lang
- pt-br: Sucata de metal · en: Metal scrap

## Teste no jogo
`/give @s oldstories:metal_scrap`; slot ao lado de `iron_nugget` e `raw_iron`; deitada na bigorna; no chão. Rachar uma
peça de propósito (errar golpes até a tensão encher) e ver a sucata na bigorna com a pureza menor; pôr no cadinho com
outro minério e fundir.
