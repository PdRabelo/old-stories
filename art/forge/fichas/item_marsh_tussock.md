# Capim de Brejo (`marsh_tussock`)

**Ideia:** touceira que nasce de um pé só e se abre em fonte, com palha nas pontas.
**Uso:** a planta da margem, no lugar do capim alto e da samambaia do jogo. `shape` de chão, sem colisão, seis variantes
de forma sorteadas pela posição (pesos 4, 4, 2, 2, 2, 1): 0 e 1 baixas e largas, 2 alta (quase 2 blocos), 3 e 4 tombadas
(leste e sul), 5 com espigas castanhas.
**Estados:** `face=floor`, `facing` (os quatro giros dão 24 desenhos).

**Decisões:** `shape` com `variants` em vez de `plant` (cruz). Comparadas lado a lado: a cruz para em 1 bloco, some vista
de cima e lê como mato picado; o `shape` custa cerca de 40 elementos por touceira, contra 4 faces, e em troca faz a fonte,
a alta e o tufo visto de cima. Lâminas dos eixos em trechos inclinados; nas diagonais, arco desenhado numa chapa em pé com
uma fita deitada no alto. Variantes e não `looks`: planta de massa se varia sozinha.

**Limites:** de perto as lâminas dos eixos mostram os cotovelos de 22,5 graus. Olhada exatamente no fio de uma chapa
diagonal, a fita do alto parece solta. Com centenas na margem, medir o custo no jogo.
