# Ficha: Lingote de ferro (`iron_ingot`, do mod) — "Ferro de molde"

> Status: ficha e forma aprovadas e instalado em 2026-12-07; aguarda o teste no jogo. Pedido do usuário depois do lingote de aço: o lingote de ferro do jogo base destoa ao
> lado do aço; o mod ganha o seu e deixa de usar o `minecraft:iron_ingot`.

## Conceito
- **Uma frase:** o lingote que sai da lingoteira com o ferro do afloramento: o mesmo molde do aço, mas fosco, cinza
  quente e com a carepa do fogo, sem o polido nem as cores do óleo.
- **O que é e para que serve:** o metal do tier 1 da ferraria. Sai do cadinho com 2 minérios (ou sucata), vai ao ninho,
  à bigorna (espada curta) e entra na liga do aço (3 de ferro + 1 de carvão). Moeda de troca comum (preço base 8).
- **De quem é e de onde vem:** de qualquer ferreiro de vila; do minério de ferro dos afloramentos.
- **Investimento (em palavras):** simples, de trabalho. Um passo abaixo do aço: mesmo desenho, acabamento bruto.
- **Família:** irmão do `steel_ingot` (mesmo molde, mesma perspectiva e tamanho no slot); o que separa os dois é o
  acabamento: aço = fio polido + revenido, frio e azulado; ferro = fosco + carepa, cinza mais quente e mais claro.
- **Referências:** `pixel/items/steel_ingot.py` (forma e 3D, reaproveitados), `_smithy.FERRO` / `FERRO_FORJA`,
  `iron_ingot` vanilla (o que sai de uso).

## Como é visto no jogo
- No slot (ao lado do aço e de minério cru), na mão e no chão (ícone, como o aço); 3D deitado no ninho, na bigorna e
  na tenaz. Hoje o ferro do jogo nos apoios é desenhado como a barra da peça em obra (`smith_bar_stand_in`): o novo
  tem 3D próprio e sai dessa tag.

## Forma
- **Tipo:** `held3d`, `stack=64`, `icon_in` = todas as perspectivas menos `none` (o mesmo do aço).
- **Silhueta:** o lingote de molde do aço, exatamente (os dois lado a lado no inventário leem como família).
- **Ponto focal:** a mancha de carepa escura no topo contra o cinza claro, perto do centro.
- **Onde vai o detalhe:** (1) carepa preta-azulada em manchas de borda irregular no topo e na frente; (2) a superfície
  granulada do molde (poucos pontos, não confete); (3) as quinas um tom mais claras de gasto, sem fio polido.
- **3D:** o mesmo trapézio do aço (base 4,5 x 9 x 1, topo 3,5 x 8 x 1), com as manchas de carepa.

## Cor e material
- **Rampas:** ferro cinza neutro puxado ao quente (mais claro que o aço, sem o azul), do escuro ao claro, chapado por
  face; carepa = `_smithy.CAREPA`.
- **Brilho e animação:** nenhum.
- **Evitar:** branco do vanilla; azul do aço; ferrugem laranja (é ferro novo, não velho); confete de pontos.

## Regras de jogo e troca do vanilla
- Item novo `oldstories:iron_ingot`, pilha 64, sem classe Java.
- Passa a ser o lingote do material ferro (`smith_material/iron.json`: `ingot` e `items`), entra nas tags
  `anvil_workable`, `hearth_nestable` e `smith_lying_3d`, sai de `smith_bar_stand_in`; preço base 8; o drop do capitão
  saqueador. O minério continua o `minecraft:raw_iron` (fora deste pedido).

## Lang
- pt-br: Lingote de ferro — "Ferro do afloramento, fundido na lingoteira. O metal de todo ferreiro."
- en: Iron Ingot — "Outcrop iron, cast in the ingot mould. Every smith's metal."

## Teste no jogo
`/give @s oldstories:iron_ingot` ao lado do `steel_ingot`: inventário, mão, chão. Fundir 2 minérios e despejar na
lingoteira: sai o lingote novo. Ele no ninho, na bigorna e na tenaz (3D próprio). Liga do aço com 3 lingotes novos.
