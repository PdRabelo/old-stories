# Chapéu de Chaminé (`chimney_pot`)

**Ideia:** o remate que cada casa fez com o que tinha, preto de fuligem, de onde sai a fumaça sem fogo à vista.
**Uso:** em cima da chaminé de pedra ou barro (coluna de 8 a 16 px). Substitui a fogueira escondida atrás de alçapões.
**Tipo:** `shape`, face `floor`, com colisão (`outline="bounds"`), k=2, sem luz. `facing` gira a peça e a fumaça.

| look | desenho | fumaça |
|---|---|---|
| 0 | pote de barro alto, saindo do prumo, boca lascada | uma coluna pela boca |
| 1 | dois potes baixos, um menor | duas, a menor mais rala |
| 2 | telhas encostadas em casinha | pela frente e por trás |
| 3 | laje sobre quatro seixos | pelos quatro lados |
| 4 | chapéu de ferro amassado de um lado, remendo de zinco | por baixo da aba |

**Decisões:** `campfire_cosy_smoke`, `far`, 0,10 a 0,115 por tick somados em cada look, subida 0,06. Sapata de argamassa em
todos. A fuligem é preta na boca e clareia em três degraus para baixo.

**Limites conhecidos:** a fumaça só se vê no jogo. Os looks 0, 2 e 4 passam um pouco do bloco (telhas: 1,5 px para cada
lado; altura até 18 px): não ponha bloco cheio encostado nem em cima. De frente (norte), o pote 0 mostra a parede de
dentro da boca como um retângulo preto.
