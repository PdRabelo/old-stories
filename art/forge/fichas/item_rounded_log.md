# Ficha: Tora cheia (`rounded_log_beam` + `rounded_log_pillar`)

> Status: aprovada e instalada em 2026-11-27 (perfil final: círculo em degraus de 16 px, não o octógono); aguarda teste no jogo

## Conceito
- **Uma frase:** a tora escura de hoje, mas ocupando os 16 px do bloco, para empilhar e emendar sem frestas.
- **O que é e para que serve:** viga horizontal e coluna vertical de tora para construção: esquinas, vigas de
  teto, pilares, paredes de toras. Resolve o defeito da `dark_log_*`: diâmetro 12 px deixa 4 px de vão entre
  toras empilhadas e dá para ver o interior da casa.
- **De quem é e de onde vem:** construção comum do Reino (vila, estalagem, ferraria); carvalho escuro local.
- **Investimento:** simples a cuidado: uma madeira só, casca com sulcos, anéis na ponta.
- **Referências:** `dark_log_beam`/`dark_log_pillar` (mantidas intactas; mesma casca, mesmos anéis).

## Como é visto no jogo
- **Onde e de que distância:** parede e teto a 4–16 blocos; esquina de casa; fileira de 1 a 4 blocos.
- **Perspectivas que importam:** de lado empilhada (sulco entre toras), de frente na ponta (anéis), de dia e
  de noite, sem enxergar através de uma parede de toras de 1 bloco.

## Forma
- **Tipo da forja:** `beam` (single, end_a, middle, end_b) e `pillar` (single, base, middle, top).
- **Silhueta escolhida:** perfil A, octógono cheio: 16 px de lado a lado, quinas chanfradas (~2,5 px). Sulco em
  V entre toras empilhadas dá profundidade; nenhuma linha de visão atravessa (a face de cima e a de baixo
  ficam com ~11 px de largura plana).
- **Ponto focal:** a ponta com anéis claros contra a casca escura; o meio é só casca contínua.
- **Onde vai o detalhe:** pontas (anéis, chanfro de 1 px), sulcos da casca ao longo do eixo.
- **Tamanho e orçamento:** r = 8 px, k=1, ~5 caixas por parte (`parts.log`).
- **Bloco/peça:** a coluna não tem pé alargado (o pé de 8+1 passaria do bloco e criaria vão ao empilhar);
  base e topo só diferem pelos anéis do topo. `collision` padrão.

## Cor e material
- **Materiais:** `bark` nos lados, `end_grain` nas pontas (`parts.BARK`, `parts.RINGS`, os mesmos da tora atual).
- **Evitar:** diâmetro menor que 16 (vão), elemento passando do bloco, pé alargado.

## Lang
- pt-br: Viga de tora cheia / Coluna de tora cheia · en: Full log beam / Full log post

## Teste no jogo
Fileira de 1, 2 e 4; parede de 3 toras empilhadas vista de lado (sem ver o interior); esquina com viga e
coluna; contorno de seleção, colisão; lado a lado com `dark_log_beam`.
