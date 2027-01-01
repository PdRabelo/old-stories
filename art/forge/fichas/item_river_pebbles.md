# Seixos do Rio (`river_pebbles`)

**Ideia:** pedras que o rio rolou, encostadas em grupo, com uma maior que manda.
**Uso:** chão da margem, beira de casa, pé de estaca. `shape` de chão, sem colisão, cinco `look`: 0 três soltas, 1 punhado,
2 faixa cheia na diagonal, 3 pilha de três (alguém parou ali), 4 laje com uma pedra encostada.
**Estados:** `face=floor`, `facing`, `look=0..4`.

**Decisões:** cada pedra é um pé recuado e escuro (molhado), o corpo em duas caixas cruzadas e uma ou duas tampas fora do
centro. Cinza quente na maioria, uma parda, uma esverdeada, uma de ferrugem. Detalhe num ponto só: o veio claro da maior.
Quatro giros da `facing` dão 20 desenhos.

**Limites:** a 16 blocos vira uma mancha clara pequena; as pedras de 2 px são quase quadradas. Substitui o botão de pedra.
