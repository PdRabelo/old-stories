# Peixe de Vara (`hanging_fish`)

**Ideia:** o peixe aberto pelo dorso, escalado em duas varetas: laranja de um lado, prata do outro. Quem passa pelos dois lados vê duas coisas.
**Uso:** defumadouro, jirau, banca do mercado. `face="ceiling"`, balança de leve, sem colisão.
**Estados:** `look` 0 aberto, 1 o par amarrado pelo rabo, 2 a fieira de miúdos no junco. `facing` diz para onde vai a carne.

**Decisões:** a silhueta larga é a do peixe aberto; par e fieira servem para quebrar a fila. A beira da carne já tem cor de fumaça.
**Limites:** pende de um bloco cheio, viga ou vara acima. Doze iguais lado a lado leem como cortina: alterne o `look` e a altura.
