# Vara (`thin_pole`)

**Ideia:** vara de salgueiro meio descascada, torta de meio pixel.
**Uso:** estaca de rede, apoio de varal, cerca de peixe. `pillar`, aceita água, 2,5 px.
**Estados:** `part=single|base|middle|top`, `waterlogged`. Três variantes sorteadas pela posição: o topo é forquilha,
corte de facão ou ponta lascada com uma volta de cordão.

**Decisões:** as bordas y = 0 e y = 16 são iguais em tudo (centro, grossura, casca), então a pilha não tem degrau. Casca
escura com uma janela só de lenho claro por variante. O pé é a mesma madeira escurecida até uns 5 px, com três pontos de verde apagado.
Tortura de um quarto de pixel por emenda.

**Limites:** a variante do topo vem da posição, não se escolhe. A base e a peça sozinha têm sempre o pé escuro.
Fina demais para ler a 16 blocos sozinha: usar em fileira. Não emenda na horizontal (não é cerca). Substitui a cerca solta.
