# Ficha: Prateleira de garrafas (`bottle_shelf`)

> Status: aprovada em 2026-11-28 | forma revista em 2026-11-28 (pedido do usuário: uma prateleira só, garrafas que
> leiam como bebida, canecas maiores e penduradas de lado) | forma aprovada e instalada em 2026-11-28 | aguarda teste no jogo

## Conceito
- **Uma frase:** estante de parede de madeira escura, atrás do balcão, com uma prateleira de garrafas de bebida
  verdes e âmbar e canecas grandes penduradas embaixo; em fileira vira um móvel só.
- **O que é e para que serve:** é o fundo do bar da taverna da Campina. Só decora: diz de longe "aqui se bebe".
- **De quem é e de onde vem:** do taverneiro, marcenaria de vila do Reino. Garrafa de vidro soprado, rolha ou
  lacre de cera, canecas de estanho e de barro.
- **Investimento (em palavras):** cuidado. Móvel feito sob medida (coroa saliente e lateral recortada), gasto no
  fio das prateleiras, vidro sem luxo.
- **Referências:** `docs/VITRINE_1_BLOCOS.md` 3.2; `tavern_table` e `tavern_bench` (mesma família de madeira e
  emenda); `barrel` e `bar_stool` (vizinhos na cena).

## Como é visto no jogo
- **Onde e de que distância:** na parede, no segundo bloco de altura, atrás do balcão; de 3 a 8 blocos, de frente e
  de três quartos. Na taverna são 6 em fileira.
- **Perspectivas que importam:** de frente no salão (dia e luz de lanterna), de três quartos (profundidade das
  garrafas), de lado na ponta da fileira (a lateral recortada), um pouco de baixo (as canecas).

## Forma
- **Tipo da forja:** `connected` apoiado na parede (`single`, `left`, `middle`, `right`), `k=2`, **3 arranjos
  sorteados por posição**.
- **Silhueta escolhida:** faixa horizontal fechada: coroa saliente em cima, lateral recortada só nas pontas, as
  canecas recortando a borda de baixo.
- **Ponto focal:** o vidro. Verde-garrafa e âmbar com um risco de reflexo, contra o fundo de tábuas escuro e calmo.
- **Onde vai o detalhe:** (1) garrafas: três ou quatro formatos (alta de gargalo longo, bojuda, quadrada, garrafão
  baixo), rolha, lacre, um rótulo claro em poucas; (2) laterais e coroa das pontas; (3) canecas com alça.
- **Tamanho e orçamento:** 16 px de largura (o móvel encosta na borda onde há vizinho), 16 de altura, 6 de
  profundidade. Coroa em y 14,5–16; uma prateleira só em y 6–7; canecas de 3,5 x 4 px
  penduradas pela asa, inclinadas 22,5°. Garrafas de 5,5 a 7 px de altura e 3 a 5 de largura, com ombro, gargalo
  comprido, rolha ou lacre e rótulo com selo vermelho (vinho, cerveja, aguardente, garrafão). Meta: até 60 elementos por modelo.
- **Peça:** a parede fica atrás; a frente olha para quem a colocou. Colisão (a estante é rasa e fica atrás do
  balcão) com contorno de seleção em uma caixa (`outline="bounds"`). Sem luz, sem sentar.
- **Conexão:** lateral recortada só onde a fileira acaba; fundo, prateleiras e coroa contínuos, sem montante entre
  blocos iguais.

### Os três arranjos
| arranjo | conteúdo | peso |
|---|---|---|
| 0 | cheio: dois vinhos e uma aguardente, duas canecas | 2 |
| 1 | garrafão, cerveja e vinho, duas canecas (uma virada para o outro lado) | 2 |
| 2 | **a tombada**: um vinho deitado ao longo da prateleira, rolha solta, uma cerveja em pé e uma caneca | 1 |

## Cor e material
- **Materiais:** madeira escura da casa (`WOOD_DARK`) na coroa, laterais e prateleiras, com o fio da frente mais
  claro pelo uso; fundo de tábuas verticais um tom abaixo; ganchos de ferro (`IRON`); vidro pintado opaco.
- **Rampas:** verde-garrafa (verde fundo até reflexo verde-claro), âmbar (caramelo escuro até mel claro), rolha,
  lacre vermelho garança, papel do rótulo em creme sujo, estanho cinza quente, barro ocre.
- **Brilho:** nenhum (o reflexo é pintado).
- **Animação:** nenhuma.
- **Evitar:** garrafas iguais enfileiradas como soldados; cores de poção (roxo, azul vivo: são do
  `apothecary_shelf`); verde e âmbar que somem no fundo escuro; canecas virando blocos soltos sem gancho.

## Motor (só Python, sem Java novo)
- Apoio na parede para `connected` (`META["support"] = "wall"`): o QA de elemento solto aceita a parede atrás, e o
  cartão mostra a peça na parede.
- Variantes para `connected`: modelo por parte × arranjo e blockstate com lista ponderada (o `PieceShapes` do jogo
  já escolhe a variante pela posição). Quem não usa as duas opções sai igual.

## Regras de jogo
Decorativa (mundo imutável).

## Lang
- pt-br: Prateleira de garrafas · en: Bottle shelf

## Teste no jogo
`/give @s oldstories:bottle_shelf`; na parede, fileira de 1, 2, 4 e 6, nos 4 sentidos (a lateral só nas pontas);
conferir que o contorno de seleção acompanha o desenho; de dia e à luz de lanterna; a 3, 8 e 16 blocos; atrás do
balcão da taverna.
