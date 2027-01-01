# Alga Acesa (`glowing_waterweed`)

**Ideia:** talo ondulado com fitas compridas e escuras e poucas bolhas acesas em verde-água.
**Uso:** leito do rio, no lugar do pepino-do-mar. `pillar` com `waterlog`, três variantes, emenda do fundo até quase a
superfície; um bloco só vale como pé de alga (uma fita alta, uma média, uma baixa).
**Estados:** `part=single|base|middle|top`, `waterlogged=true`. Não tem `facing`.

**Decisões:** só as vesículas, o botão do topo e os dois brotos novos acendem (`light:10` a `light:13`); a folha não.
Luz do bloco: 8 sozinha e no topo, 7 no pé, 0 no meio, para a coluna não virar uma lâmpada. O topo abre as fitas quase
deitadas abaixo da lâmina d'água. Cada fita dos eixos é uma fita deitada mais uma chapa em pé, senão de lado vira arame.

**Limites:** de cima da água, de dia, fica discreta (bolhas e sombra das fitas). De perto a borda das fitas faz escada.
Sem giro por posição, colunas vizinhas só diferem pelas três variantes. É `k=2` numa peça grande.
