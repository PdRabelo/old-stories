# Ficha: Calçamento de rua (`kingdom_cobble_street`)

> Status: rascunho (Projeto Mesa, lote 1, onda 1, 2026-11-26). Aguarda a parada 1.
> Fonte: ficha de `docs/VITRINE_1_BLOCOS.md` (seção 1, "Calçamento de rua" e "Calçamento gasto") no lugar da
> entrevista.
>
> **Fase 3 feita (2026-11-26), aguarda a parada 2** (ver o fim).
>
> **Aprovada na parada 1 (2026-11-26).** Conceito A (`ctm` em leque com meio-fio) aprovado com os desvios: tipo `ctm` em vez de `cube_all`, sem variantes nem família. Se o leque não ler a 6 blocos (arco serrilhado), voltar com o conceito B.

## Conceito
- **Uma frase:** calçada em leque de calcário creme, com arcos de 2 blocos que desenham a rua de cima, e um
  meio-fio de lajes que nasce sozinho onde a rua acaba.
- **O que é e para que serve:** o chão das ruas e praças da capital. Segundo bloco mais visto do mapa
  isométrico, depois da telha. Faz par com `kingdom_dirt_path` (a estrada fora da capital) e, depois, com
  `kingdom_cobble_worn` (P2, a borda onde o calçamento vira terra).
- **De quem é e de onde vem:** do Reino, da capital. Obra pública de pedreiros da Coroa: rua de cidade rica,
  mas com séculos de carroça, chuva e pé. Calcário da mesma pedra da cantaria (`kingdom_ashlar`), só que
  rolado e arredondado.
- **Investimento (em palavras):** um material só (calcário claro e quente) mais terra na junta. O caráter vem
  do **desenho do assentamento** (os arcos e o meio-fio), não de enfeite nem de cor. Nada de brilho.
- **A ideia própria (por que não é "limpo, mas básico"):** o calçamento em leque (segmentos de arco,
  como a calçada portuguesa e o *Segmentbogenpflaster* alemão) é um padrão de **escala maior que o bloco**.
  De perto se veem pedras de 3 a 5 px; a 8-16 blocos e no mapa, as pedras somem e fica o ritmo dos arcos,
  calmo e regular, que diz "rua calçada da capital" sem virar chuvisco. E o meio-fio sai de graça da borda
  conectada: a rua se contorna sozinha contra a terra, a grama e o caminho.
- **Referências:** `blocks/stained_glass.py` (padrão multibloco 4x4 com `isolated` e enfeite de canto: é o
  mesmo esqueleto), `blocks/half_timber.py` (`ctm` opaco com `Tile(size=n)` cor livre para pintar a folha),
  `blocks/imperial_brick.py` (`patches` com bisel, junta funda, lascas). Piso de qualidade:
  `stained_glass`, `wooden_railing`, `wall_lantern`.

## Como é visto no jogo
- **Onde e de que distância:**
  1. **De cima, no mapa isométrico da mesa** (o caso que manda): blocos pequenos na tela; só sobrevive o que tem
     escala de bloco ou maior (os arcos de 2 blocos e a linha do meio-fio). As pedras viram média de cor.
  2. **No chão, andando, a 2-16 blocos,** em ângulo raso: o leque vira faixas suaves que fogem para o
     horizonte; de perto, as pedras com bisel e a terra nas juntas.
  3. Lado do bloco quase nunca (está enterrado); aparece em rua elevada, degrau de terreno e beira de cais.
- **Perspectivas que importam:** piso 3x3, 5x12 (rua reta nos dois eixos), L (esquina), praça 9x9; ao lado de
  `kingdom_dirt_path`, grama e reboco; a 6 e 16 blocos; de dia e luz baixa (rua à noite com lampião).

## Forma
- **Tipo da forja:** `ctm`, opaco (`render_type="minecraft:cutout"`, `glass` não), com as duas camadas:
  - `pattern` = folha **64x64 (4x4 blocos)** com o leque;
  - `connect` = o **meio-fio** (`connect_set` sem miolo);
  - `isolated` = um leque inteiro centrado com meio-fio em volta (o bloco sozinho vira uma "roseta" de rua,
    útil como soleira ou marco).
  Sem família e sem variantes sorteadas (o `ctm` não tem; ver lacunas).
- **Silhueta escolhida (o desenho do piso):**
  - arcos de **32 px de largura (2 blocos)** e **16 px de avanço (1 bloco)** por fileira, a fileira seguinte
    deslocada meio arco (período básico 32x32 = 2x2 blocos);
  - arco **segmental** (raso, não semicírculo: centro abaixo da base, raio ~24 px), senão vira escama de
    telhado e briga com a ardósia (`kingdom_slate_roof`, escamas de 1 bloco, azul);
  - dentro de cada arco, 3 a 4 anéis de **pedras de 3 a 5 px** (o tamanho pedido na ficha da vitrine), com
    largura sorteada por pedra para não virar tijolo curvo; o anel de fora (as **pedras-guia**) um tom mais
    claro e um pouco maiores: é ele que desenha o arco de longe;
  - onde dois arcos se encontram, a junta é dupla (2 px de terra) e o miolo do encontro leva umas pedras
    menores: é a "costura" do leque, o traço que lê no mapa;
  - a folha é 4x4 e não 2x2 só para espalhar a irregularidade sem repetir a cada 2 blocos: 2 pedras afundadas
    mais escuras (úmidas), 1 pedra trocada mais clara (remendo), 1 tufo de capim de 2-3 texels numa junta
    larga e 1 lasca grande; nada disso em posição que forme diagonal ou grade.
- **Meio-fio (`connect`):** faixa de **3 px** de lajes de calcário aparelhado (mesma pedra, um tom e meio mais
  clara e mais amarela, juntas retas a cada 5-8 px), com 1 px de sombra/terra do lado de dentro (a calçada
  "afunda" um pouco em relação à guia). `corner=` = uma pedra de canto quadrada (cunhal) nos 4 cantos de fora.
  O meio-fio aparece em toda borda da área calçada: contra terra, grama, `kingdom_dirt_path`, pé de parede.
- **Ponto focal:** o **meio-fio** (a linha mais clara e mais reta do bloco), porque é ele que separa rua de
  não-rua no mapa e no chão. O leque fica um a dois tons mais calmo; dentro do leque, as pedras-guia dos arcos
  são o segundo nível.
- **Onde vai o detalhe:** (1) o meio-fio e o cunhal de canto; (2) as pedras-guia e a costura entre arcos;
  (3) a irregularidade da folha 4x4 (afundadas, remendo, tufo).
- **Tamanho e orçamento:** bloco cheio; folha 64x64 + 5 desenhos de borda 16x16 + `isolated`; até ~40 cores
  na folha composta (o QA do ctm avisa acima de 64).
- **Bloco:** as 6 faces usam o mesmo padrão (o `ctm` não separa topo e lado). Nas faces de lado, o meio-fio
  aparece em cima e embaixo (vizinho de cima = ar), o que lê como a quina da guia numa rua elevada; o leque de
  pé é aceitável porque quase não se vê.

## Cor e material
- **Materiais:** pedra em `patches` (bisel claro em cima/esquerda, `inner` leve para a pedra abaulada,
  `chips` poucos), pintada numa `Tile(size=64, color="free", material="stone")`, como o `half_timber` pinta a
  folha dele; junta de terra com `gap_level` baixo e `joint="deep"`.
- **Rampas (RGB, ponto de partida, do escuro ao claro):**
  - calcário da rua: `(98, 86, 70)`, `(134, 120, 98)`, `(168, 154, 128)`, `(198, 184, 156)`, `(222, 210, 182)`
    (creme acinzentado quente; matiz amarelo-oliva, croma baixo, **nunca** o cinza neutro/frio do cobblestone);
  - guia do meio-fio: a mesma rampa deslocada +1 a +1,5 tom e um pouco mais amarela (`(232, 222, 194)` no topo);
  - junta: terra do Reino, `(70, 56, 42)` a `(92, 74, 56)` (2 a 3 tons abaixo da pedra, nunca preto; ΔL total
    dentro de 0,13-0,28, como a pedra vanilla medida);
  - pedra afundada: dois tons abaixo, levemente mais saturada (úmida);
  - tufo: verde Campo da casa (`q` Folha, `r` Campo), 2 tons.
- **Brilho:** nenhum. **Animação:** nenhuma.
- **Evitar:** cinza frio; juntas escuras demais (de cima vira rede preta, o "ruído" que a ficha proíbe); pedra
  pontilhada por pixel (grão solto); arco semicircular ou de 1 bloco (vira escama de telhado); tufo e pedra
  afundada em fileira ou na diagonal (a folha 4x4 desenharia uma grade de 4 em 4 blocos); meio-fio mais escuro
  que a rua (precisa ser o mais claro, para a rua se contornar de longe e contrastar com a terra do
  `kingdom_dirt_path`).

## Alternativa (o outro conceito)
**B. "Fiadas de seixo"**: `cube_all` + 3 variantes + família (`slab`, `stairs`). Pedras arredondadas de 3-5 px
assentadas em fiadas irregulares e desencontradas que correm num eixo (como paralelepípedo rústico), juntas de
terra, uma pedra afundada mais escura por variante, e a terceira variante com tufos de capim na junta,
exatamente como pede a ficha da vitrine. O caráter viria da **família**: a laje e a escada fazem as ladeiras
em degraus da capital (rampa de rua até o castelo, escadaria de beco). Mais barato, sem risco de motor, e cobre
tudo o que a ficha pede (variantes sorteadas, capim, transição sem costura para o `kingdom_cobble_worn`, que
seria o mesmo bloco com pedras faltando).

**Por que escolhi A e não B:** B é exatamente o tipo de bloco que levou 5-6 no lote C: uma pele de pedra bem
pintada, sem ideia de escala maior que o bloco, e no mapa de cima vira a mesma média bege com grão (o
"ruído" que a ficha proíbe). A tem uma ideia legível de longe (o leque) e outra de perto (o meio-fio que se
desenha sozinho), que nenhum bloco vanilla tem. O preço de A está nas lacunas abaixo; se o usuário quiser
ladeira com laje e escada, B pode existir depois como `kingdom_cobble` (a família da rua), sem conflito.

## Desvios da ficha da vitrine (para o usuário decidir na parada 1)
1. **Variantes (3) e "tufos de grama na junta numa delas":** o `ctm` não sorteia variante. A irregularidade e
   um tufo vão embutidos na folha 4x4 (repetem a cada 4 blocos, espalhados); o capim de verdade fica com o
   `kingdom_cobble_worn` (P2), que é `cube_all` com variantes.
2. **`cube_all` → `ctm`:** muda o tipo pedido (mesma colisão e som; só a textura conecta).

## Lacunas do motor (relatar ao agente principal; nada implementado)
- **`ctm` não sorteia variantes** (o padrão só depende da posição módulo N). Faltaria: folhas ou pedaços
  alternativos sorteados por posição, com a conta do `WeightedBakedModel` (Java `CtmModel` + `ctm.py`).
  Alternativa sem motor: a folha 4x4 com a irregularidade espalhada (o que proponho).
- **`ctm` não conecta com outro bloco:** "igual" = o mesmo bloco. O meio-fio vai aparecer também entre a rua e
  o `kingdom_cobble_worn`, onde a ficha quer transição sem linha. Faltaria `connect_with` (lista ou tag de
  blocos que contam como iguais). Alternativa: o gasto fica do lado de fora do meio-fio (a rua acaba na guia e
  a borda gasta é o largo de terra além dela), ou o `cube_all` gasto encosta sem esperar emenda perfeita.
- **`ctm` sem família:** laje e escada de rua não saem de um bloco `ctm`. Alternativa: degraus de cantaria
  (`kingdom_ashlar` laje/escada, que já tem família pedida) ou o conceito B como `kingdom_cobble`.
- **`ctm` sem eixo:** o leque abre sempre para o mesmo sentido do mundo (arcos "para o norte"); numa rua
  leste-oeste ele corre atravessado. Em rua real isso também acontece e de cima lê como padrão, mas o ideal
  seria um `ctm` com `axis` (como a tora) escolhido ao pôr. Fica como dúvida para o jogo.
- **`ctm` sem face própria de topo:** o leque também vai para os lados. Faltaria `pattern` por face (topo ×
  lado, como o `cube_bottom_top`). Aceitável porque o lado da rua quase não aparece.
- **Cartão:** o cartão do `ctm` julga parede (com cômodo atrás) e "piso 3x3" pequeno; para piso visto de
  cima faltaria uma prévia "rua de cima" (5x12 com esquina, ao lado de terra e grama, a 25% como no mapa).
  Alternativa na fase 3: `ctmtest` (tem piso) e a vitrine.
- A pintura da folha não precisa de nada novo: `Tile(size=64)` com `labels` montados no arquivo do bloco
  (anéis de arco cortados em pedras, em numpy) e `patches` resolvem; se os anéis precisarem de algo
  reutilizável (um `TileCanvas.arcs(...)` / "leque"), isso é lacuna da biblioteca para o principal decidir,
  não código a reescrever no arquivo da peça.

## Riscos para a fase 3 (o que pode derrubar o conceito)
- Anéis de arco com pedras de 4 px em 16 px por bloco podem sair serrilhados ("escada" na curva). Teste
  primeiro só os rótulos (labels em dois tons) e olhe o piso 3x3 e o `ctmtest` de cima. Se não ler como leque
  a 6 blocos, volto com o conceito B em vez de insistir.
- Contraste: se as juntas da costura forem fortes, o leque vira rede de escamas; manter junta 2-3 tons abaixo
  e as pedras-guia só +1 tom.

## Lang
- pt-br: Calçamento de rua · en: Cobbled street
- `desc`: "Calçada de calcário em leque, com meio-fio onde a rua acaba. Ruas e praças da capital."

## Teste no jogo
- `/fill` uma rua 3x12 em cada eixo (norte-sul e leste-oeste), uma esquina em L, uma praça 9x9 e um bloco
  sozinho (deve mostrar o leque inteiro com cunhais).
- Meio-fio: só no perímetro da área calçada (nada entre dois blocos de rua), cunhal só nos cantos de fora;
  contra `kingdom_dirt_path`, grama, reboco/pé de parede; e contra o `kingdom_cobble_worn` quando existir.
- `python -m forge.block ctmtest` antes de instalar (orientação no piso).
- Ritmo do leque de perto, a 8 e a 16 blocos, andando em ângulo raso: não pode tremer, virar faixa nem grade de
  4 em 4 blocos (pedra afundada e tufo).
- Mapa de cima (quando a mesa existir): rua lê como rua, clara e quente, contornada; não vira ruído nem
  cinza vanilla; contraste com telha de barro e terra batida.
- Rua elevada um bloco: lado do bloco aceitável (leque de pé, guia na quina).
- Noite com lampião: o calcário claro não pode estourar nem apagar.

## Fase 3 (onda 2, 2026-11-26): forma feita, aguarda a parada 2
- **Ficou o conceito A.** O teste só dos rótulos (dois tons) já lia como leque a 6 blocos; com a pintura
  básica, os arcos leem também a 8 px por bloco e viram fileiras de ondas a 4 px por bloco.
- **Mudança de forma em relação à ficha:** anéis **paralelos** (o arco de cima transladado para baixo, como no
  *Segmentbogenpflaster*), não concêntricos. Concêntricos fechavam no pé do leque e liam como escama/concha;
  paralelos fazem a fileira virar uma onda calma, e os anéis de dois leques vizinhos se encontram em V na
  costura (junta simples de 1 px; a dupla desenhava "caules" escuros).
- Arco: 32 px de largura, 16 de avanço, R = 26 (flecha ~5,5 px); guia de 5 px, anéis de 4 px, pedras de 3-5 px
  ao longo do anel (guia 4-6). O que lê de longe é um degradê por leque (claro na guia, `FAN_SHADE` = 1,8
  passos para dentro) com as juntas de dentro mais rasas (`JOINT_LIFT`) que a linha do arco.
- Meio-fio: guia de 3 px + 1 px de sombra (`connect_set` com largura 4), cunhal 4x4 no `single`, canto de
  dentro refeito no arquivo (quadrado de 3 px de guia no canto e o L de sombra do lado da rua).
- Bloco sozinho: miolo 8x8 desenhado à mão (arco claro e dois anéis); a conta dos anéis em 8 px virava grade
  ou letra ("T").
- **Para a fase 4:** as 2 pedras afundadas caem na mesma fileira e, com a folha 4x4, formam uma linha a cada 4
  blocos (espalhar); pedras menores na costura (o parâmetro existe, não está ligado); cunhal com tom próprio
  (hoje some na guia); juntas ainda um pouco fortes de perto; tufo e lasca grande não feitos.
- Na cena do olho: rua estreita em S com degraus ganha meio-fio em cada degrau (a borda do ctm é por bloco);
  a 7-10 px por bloco o leque vira ritmo de manchas, não arco nítido. A rua lê clara, quente e contornada.
