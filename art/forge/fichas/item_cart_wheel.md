# Roda de Carroça (`cart_wheel`)

**Ideia:** roda velha fora da carroça, encostada na parede ou largada no chão. Um foco: o cubo torneado, com o pino.

**Uso:** peça de beira de casa. Substitui os alçapões que hoje fingem roda.

**Estados:** `face=wall|lying`, `facing`, `look` (0 inteira, 1 raio partido com trepadeira, 2 meia roda com o aro de ferro
solto; 3 a 7 repetem). Sem água.

## Decisões

- Diâmetro de 26 px: passa do bloco de propósito.
- Aro em 16 segmentos de madeira com o ferro por fora; 8 raios (um de madeira mais nova, um conserto).
- A inclinação na parede é feita deslocando cada parte pela altura: o elemento só gira em um eixo.
- Sem colisão; o contorno é uma caixa em volta da peça.

## Limites conhecidos

- Passa de 60 elementos (70 a 93).
- O cartão recorta o que sai do bloco.
- No chão sem agachar, o jogo põe deitada; em pé só na parede.
