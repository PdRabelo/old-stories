# Respiro de Fumaça (`smoke_vent`)

**Ideia:** um buraco tisnado por onde a fumaça do peixe escapa, com uma brasa contida lá no fundo.
**Uso:** parede ou telhado do defumadouro. `wall` (a abertura olha para a `facing`) e `floor` (respiro de cumeeira).
**Tipo:** `shape`, com colisão, k=2, luz 4, textura animada (6 quadros, só a brasa). Na parede sai no máximo 4,7 px.

| look | na parede | na cumeeira |
|---|---|---|
| 0 | ripas queimadas inclinadas, um vão grande, uma ripa caída | telhadinho de ripas com vãos |
| 1 | boca de barro em meia-lua | forno de barro com suspiro no alto |
| 2 | tábuas pregadas numa travessa, erguidas por um calço | a mesma tampa levantada sobre uma gola |
| 3 | grade de varas amarradas com casca de salgueiro | a grade deitada em quatro pés |

**Decisões:** o buraco é uma chapa de contorno irregular a 0,25 px da parede, com a fuligem em dois tons subindo, sem
moldura fechada. O jogo só filtra partículas por `look`, então parede e cumeeira usam o mesmo ponto de saída.
`campfire_cosy_smoke` 0,06 a 0,08 por tick e uma `smoke` rara (0,008).

**Limites conhecidos:** o buraco e a fuligem passam 3 px acima do bloco (bloco saliente ali os esconde). A cumeeira
precisa de bloco cheio embaixo: sobre meia laje flutua 8 px. Na tampa levantada da cumeeira a fumaça nasce acima da
tábua, não debaixo dela. A brasa é miúda: a 8 blocos depende do brilho no jogo.
