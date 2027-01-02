# Marco do Rio (`river_cairn`)

**Ideia:** quem mora no rio empilha pedras roladas e deixa uma vela de resina num nicho, para quem chega sem memória.
**Luz:** âmbar presa dentro da pedra (10). **Uso:** beira de estrada, encruzilhada, chegada de trilha.
**Tipo:** `shape`, face `floor`, `look` 0 cinco pedras, 1 sete (torta, passa de 1 bloco), 2 duas em pé e uma laje, 3 desmoronado.

**Decisões**
- O brilho das pedras é pintura em forros de meio pixel só nas faces que olham a vela (o jogo não acende face por face).
- Colisão baixa, igual nos quatro desenhos (`collision_box` 10 x 8 x 10): dá para pular por cima.
- Nicho voltado para a frente (`facing`): vire para a estrada.

**Limites:** de costas não se vê a chama, só o clarão no chão.
