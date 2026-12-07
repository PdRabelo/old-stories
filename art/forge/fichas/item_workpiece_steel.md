# Ficha: Peça em obra de aço (`workpiece`, variantes `steel_*`)

> Status: ficha e forma aprovadas e instaladas em 2026-12-07; Java sem compilar, aguarda o teste no jogo. Etapa O8-6 de `docs/OFICIOS_FERRARIA.md`.
> As trincas da peça em obra já tinham saído na O8-1 (forja e mod conferidos); esta ficha é o que faltava: o aço frio
> na bigorna lia igual ao ferro.

## Conceito
- **Uma frase:** os mesmos 4 estágios da peça de ferro (barra, alongada, lâmina bruta, lâmina), em aço: cinza-azulado
  frio, carepa rala e, na lâmina, o fio polido do Gládio revenido.
- **O que é e para que serve:** a peça que o jogador martela quando forja aço. Quente, o jogo pinta o calor por cima
  (igual ao ferro); fria (no inventário, na moldura, esfriando no ninho ou na bigorna) tem de dizer "aço" de relance.
- **De quem é:** do ferreiro que leu o esboço de aço. Mesmo investimento da peça de ferro: de ofício.
- **Referências:** `workpiece.py` (forma e 3D, iguais), `steel_ingot` (rampa e fio polido), `steel_short_sword`
  (a lâmina final; o aço da peça pronta tem de casar com ela).

## Forma
- **Igual à peça de ferro** em tudo (silhueta, diagonal, espiga, 3D, tamanho). Só muda a pintura.
- **Como o jogo escolhe:** a propriedade `oldstories:stage` passa a valer `estágio + 4` quando o metal é aço (0-3
  ferro, 4-7 aço). A forja de pixel já entende uma propriedade com 8 variantes (`bar`, `drawn`, `rough`, `blade`,
  `steel_bar`, `steel_drawn`, `steel_rough`, `steel_blade`), sem mexer no motor. É o mesmo truque que as trincas usavam.

## Cor e material
- **Corpo:** `S.ACO` (o cinza-azulado do lingote e da espada) no lugar de `FERRO_FORJA`/`FERRO`; mais claro e frio
  que o ferro, lado a lado no inventário.
- **Carepa (estágios crus):** rala: 2 manchas pequenas em vez de 4, cinza-azulado escuro (não o preto do ferro). O aço
  sai mais limpo do fogo, como no `red` da lingoteira.
- **Lâmina (último estágio):** o fio polido quase branco do Gládio revenido nas bordas, o sulco no meio.
- **Revenido: nenhum.** O revenido nasce na têmpera em óleo, depois da bigorna; a peça em obra ainda não passou por
  ela. (E a lição de hoje: revenido em faixas lê como arco-íris.)
- **Espiga:** a mesma do ferro, em aço cru (`S.ACO` mais escuro).
- **Brilho e animação:** nenhum.
- **Evitar:** azul de brinquedo; ficar igual ao ferro só um tom acima; carepa preta igual à do ferro.

## Motor
- Forja: `workpiece.py` com 8 variantes (o ferro não muda, as 4 de aço são novas), ícone e 3D.
- Java: `OldStoriesClient`, a propriedade `oldstories:stage` soma 4 quando `Workpiece.material` é `oldstories:steel`.
  **Fica sem compilar.**

## Lang
- Sem mudança (o nome da peça já sai do material e da receita).

## Teste no jogo
Forjar aço (ferraria 15, esboço lido): a barra de aço no ninho e na bigorna, cada passada até a lâmina, deixar
esfriar e comparar no inventário com uma peça de ferro no mesmo estágio; moldura; peça de ferro sem mudança.
