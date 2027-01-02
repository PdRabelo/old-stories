# Véu da Queda (`waterfall_veil`)

**Ideia:** a água que cai vira fios de larguras desiguais que descem; o que há entre eles é a água do jogo.
**Uso:** no bloco de ar na frente da coluna de água, empilhado da beira até o rio. Crista no alto, corpos no meio,
franja no bloco logo acima da água do rio. `shape` de parede (a "parede" é a água), sem colisão, nada acende.
**Estados:** `face=wall`, `facing` (aponta da água para o véu: água ao sul = `facing=north`), `look=0..7`:
0 e 1 crista; 2, 3 e 4 corpo; 5 corpo ralo; 6 franja alta; 7 franja baixa.

**Decisões:** k=1, o mesmo texel da água. 8 quadros, 1 tick cada (2 px por quadro, ciclo em 16 px). Plano de trás a
0,5 px da água, na sombra; plano da frente a 1,75 px; dois fios soltos a 45 graus. Tronco de três fios igual em toda
peça e sem enfeite perto da borda (conferido: nenhum texel diferente nas fileiras de borda, nos 8 quadros); os riscos
a mais só no miolo. A crista dobra a 45 graus e deita por cima da beira (entra 4,5 px no bloco da água, y 15,2). A
franja tem uma saia de espuma deitada que cobre o bloco até a frente, para encostar na bruma e na espuma.

**Limites:** só visto na prévia da forja, não no jogo. Queda larga: os três fios do tronco se repetem a cada bloco na
horizontal; alternar os looks disfarça, não elimina. A beira foi pensada para água fonte (lâmina a 14 px); sobre um
bloco de água que cai cheio, o deitado da crista fica escondido. A saia da franja fica em y -1,7: sem água parada
embaixo, some dentro do bloco de baixo. Montagem: `art/forge/out/rascunho_waterfall_veil/`.
