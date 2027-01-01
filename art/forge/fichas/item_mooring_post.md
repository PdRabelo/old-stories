# Estaca de Amarração (`mooring_post`)

**Ideia:** tronco de cais batido em cima, com três voltas de corda de casca.
**Uso:** beira do rio, cais, balsa. `pillar`, aceita água, 8 px, com colisão.
**Estados:** `part=single|base|middle|top`, `waterlogged`. Três variantes sorteadas pela posição (rachas, altura das
voltas, topo e ponta solta).

**Decisões:** seção de cinco fatias sem sobreposição; veio amostrado pela posição, então emenda. Corda só no topo, lodo só
embaixo (base até 11 px; sozinha até 3 px). k=2 pela corda e pelas rachas: o aviso de densidade fica.

**Limites:** as voltas são oito trechos retos, e de muito perto se vê o degrau entre eles. Em água funda, os blocos do
meio submersos não têm lodo. Substitui o para-raios.
