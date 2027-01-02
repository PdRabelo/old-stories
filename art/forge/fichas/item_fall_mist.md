# Bruma da Queda (`fall_mist`)

**Ideia:** a coroa de respingo: filetes que saltam do mesmo ponto para cima e para fora, com as gotas andando neles.
**Uso:** no rio, um bloco à frente da franja do véu. `shape` de chão com `on_water`, sem colisão.
**Estados:** `face=floor`, `facing`, `look=0..2`: 0 respingo baixo; 1 respingo alto (9 px); 2 só gotas no ar.

**Decisões:** k=2 para o traço ficar fino. 8 quadros de 2 ticks. `minecraft:cloud` (bruma lenta, vista de longe) e
`minecraft:splash` (respingo curto, lançado de lado); a 2 solta pouco. Som `block.water.ambient`, volume 0,5, tom 0,7,
a cada 60 ticks. Nada acende.

**Limites:** partículas e som só se vêem no jogo e não foram testados. Cada bloco toca o próprio som: numa queda larga,
usar a bruma em um bloco sim, outro não.
