# Ficha: Placas de ofício (`*_sign`, 11 peças)

> Status: direção decidida em 2026-11-28 (estudo de 3 direções) | forma aprovada em 2026-11-28 | instalado em 2026-11-28 | aguardando teste no jogo

## Conceito
- **Uma frase:** placa de rua de madeira caiada, com o ofício pintado em pigmento negro como xilogravura.
- **O que é e para que serve:** diz a função de cada casa de longe (VITRINE_1_BLOCOS, "Letreiros de ofício").
- **De quem é e de onde vem:** cidade do Reino central; pintada à mão por quem toca a loja, gasta de sol e chuva.
- **Investimento (em palavras):** cuidado: madeira caiada, aro de ferro cravado, uma tinta só.
- **Referências:** opção B do estudo (cor e jeito do ícone, **sem** o formato de escudo); `smith_sign` antiga
  (ferragem). A antiga (vermelho, filete dourado, faíscas) foi recusada: "coloridinha, bobinha".

| id | nome | emblema |
|---|---|---|
| `smith_sign` (repintura) | Placa de ferreiro | martelo deitado sobre a bigorna |
| `tavern_sign` | Placa de taverna | caneca de aduelas com espuma |
| `inn_sign` | Placa de estalagem | chave grande sob a lua e estrelas |
| `apothecary_sign` | Placa de boticário | frasco redondo e ramo de erva |
| `merchant_sign` | Placa de mercador | balança de dois pratos |
| `adventurers_guild_sign` | Placa da Guilda dos Aventureiros | escudo sobre duas espadas cruzadas |
| `tanner_sign` | Placa de coureiro | pele amarrada no quadro de curtir |
| `carpenter_sign` | Placa de carpinteiro | serrote de arco e machado |
| `cartographer_sign` | Placa de cartógrafo | compasso aberto sobre o mapa com rota |
| `runesmith_sign` | Placa de joalheiro e encantador rúnico | gema lapidada com uma runa |
| `banker_sign` | Placa de banqueiro | pilhas de moedas e uma moeda grande com coroa (cruz leria como Igreja) |

## Como é visto no jogo
- Na rua, de lado, dos dois sentidos, a 4–16 blocos; de dia e de noite.

## Forma
- **Tipo da forja:** `shape`, face `wall`, k=2, sem colisão.
- **Silhueta:** tábua retangular de 29 x 24 px (antes 24 x 20), perpendicular à parede, cantoneiras de ferro
  salientes; braço de ferro com tirante por cima (a mão-francesa sai: a tábua maior passa onde ela ficava).
- **Ponto focal:** o emblema preto sobre a cal ocre.
- **Limite:** o formato do jogo não deixa passar de 2 blocos da parede; 29 px é perto do máximo de largura.

## Cor e material
- Cal ocre desbotada sobre tábuas (frestas fracas, manchas embaixo), pigmento quase preto, ferro batido.
- Sem brilho, sem animação, sem segunda cor.

## Lang
- pt-br e en no `META` de cada peça.

## Teste no jogo
- Pôr cada uma numa parede (criativo), olhar dos dois lados, a 8 e 16 blocos, de noite; porta e rua livres
  embaixo (a tábua desce ~0,7 bloco abaixo do bloco dono; a antiga descia ~0,4).
