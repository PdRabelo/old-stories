# Pétalas na Água (`floating_petals`)

**Ideia:** o que o salgueiro e o lírio soltaram, que a água juntou em arcos e montes, com água aberta no meio.
**Uso:** sobre água parada (fonte), nos remansos e junto da margem. `shape` de chão com `on_water`, sem colisão, seis
`look`: 0 duas folhas e uma pétala, 1 punhado, 2 quase só pétalas, 3 rastro da correnteza, 4 redemoinho, 5 remanso cheio.
**Estados:** `face=floor`, `facing`, `look=0..5`.

**Decisões:** `look` em vez de `variants`, para quem monta o lugar escolher a densidade. Pétala desenhada texel a texel
(3 x 3 px, ponta chanfrada, um lado levantado meio pixel); folha em fuso num arco só. Cada item numa altura própria, entre
1,74 e 1,42 px abaixo do pé do bloco, para não piscar. Os desenhos passam da borda do quadrado. Nada acende.

**Limites:** a ficha-imagem padrão sai vazia (a peça fica abaixo do piso de teste): julgar sobre água. De longe lê como
pontos rosados e riscos verdes. Em água corrente, mais baixa que a fonte, ficaria no ar. Não foi vista no jogo.
