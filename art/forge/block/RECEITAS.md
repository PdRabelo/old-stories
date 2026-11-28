# Receitas de peças de bloco

> Como abordar cada família de peça com o motor da forja de blocos (docs/FORJA_ITENS_V3.md 5.7). Uma página por
> família, com o caso de teste que a provou. O motor (tipos, partes, materiais, autocrítica) está em
> [`README.md`](README.md); a API das partes, com desenho em ASCII, nos docstrings de [`parts.py`](parts.py).

## Antes de qualquer peça (vale para todas)

1. **Como ela vai ser vista no jogo?** Quase sempre de 4 a 10 blocos de distância, de frente ou de 3/4, de dia e
   à noite. O cartão (`<nome>_card.png`) mostra exatamente isso: olhe as linhas "6 blocos" e "16 blocos" antes
   das de perto.
2. **Silhueta primeiro.** Desenhe as caixas grandes com uma pintura qualquer, rode o build e olhe a peça a 6
   blocos. Se não lê ali, detalhe nenhum salva. Só depois troque materiais e acrescente rebite, corrente, voluta.
3. **Ponto focal.** Uma coisa só tem o maior contraste da peça: o emblema da placa, o vidro aceso da lanterna, os
   anéis da ponta da tora. O resto fica um ou dois tons mais calmo.
4. **Onde ela encosta.** Toda peça é segura por alguma coisa: chão, parede (atrás, z = 8), teto, o vizinho. O
   suporte é metade da graça (gancho, chapa com rebites, mão-francesa) e o QA acusa elemento solto no ar.
5. **Contraste de material.** Ferro escuro contra madeira clara, casca escura contra anéis claros, reboco claro
   contra viga escura. Dois materiais do mesmo tom viram uma mancha.
6. **Desgaste** nas bordas e onde a mão pega (`wear=`, `chip=`, `peel=`), nunca no meio de tudo.
7. **Densidade:** `k=1` (padrão, casa com os blocos). `k=2` só em peça pequena de detalhe (placa, lanterna).
8. **Crítica escrita** depois de olhar o cartão, em 3 linhas: "lê como o quê de longe?", "o que está mais
   genérico?", "o que eu mudaria com mais uma passada?". Faça essa passada antes de mostrar.

O que o QA pega sozinho e você não precisa conferir no olho: faces coplanares sobrepostas (z-fighting), elemento
solto, rotação fora do formato, textura fora do atlas, estado de conexão sem modelo. **Toda sobreposição de caixas
com faces no mesmo plano vira erro** — encoste as caixas em vez de cruzá-las (ex.: a travessa logo ABAIXO da barra,
não passando por dentro dela).

---

## Placa (caso: família `*_sign`, motor `signs.py`)

- **Placa de loja = placa de RUA:** perpendicular à fachada, grande, pendendo para fora da casa, para quem passa
  ver de longe e dos dois lados. (A primeira versão, uma plaquinha de 12 x 7 px colada na parede, foi recusada.)
- **Visual da casa:** cal ocre sobre tábuas, **uma tinta quase preta** como xilogravura, aro e cantoneiras de
  ferro. A versão colorida (sangue de boi, filete dourado, faíscas; `parts.hanging_sign`) foi recusada como
  "coloridinha, bobinha".
- `kind="shape"`, `faces=["wall"]`, `k=2`, sem colisão. `signs.trade_sign(m, emblem())`: braço de 2 blocos com
  tirante por cima e voluta, duas correntes, tábua de 29 x 24 px, emblema nas DUAS faces.
- **Outra profissão:** um arquivo com `META = dict(G.META, ...)`, `emblem()` com `G.Art()` e a chamada acima.
- **Emblema:** campo de 54 x 44 texels. Cada `art.ink()` é uma figura com filete de cal próprio; `art.carve()`
  entalha. Formas largas; entalhe fino e linha de 1 texel somem a 8 blocos.
- **Limite do formato:** nada passa de 2 blocos da parede. A tábua desce 11 px abaixo do bloco dono e a chapa
  sobe 11 px acima dele (precisa de parede ali). Tábua grande não deixa lugar para mão-francesa embaixo.
- **Cartão:** julgue de lado ("da rua"); as vistas de frente a mostram de perfil.
- **Lições dos emblemas:** martelo DEITADO acima da bigorna (em pé funde; cabeça em losango lê como machado ou
  clava). Machado só lê com o cabo inclinado atravessando o olho e o gume abrindo para um lado (simétrico lê
  como sino). Pele solta lê como tartaruga ou folha: amarrada num quadro de curtir, lê como couro. Cruz grande
  numa moeda lê como Igreja.

## Luz (caso: `wall_lantern`)

- `kind="shape"`, `faces=["wall"]`, `k=2`, `light=14`, sem colisão.
- **Partes:** `bracket`, `chain` (um elo), `cage` (base, tampa, montantes, vidro aceso, barras), `roof_cap`
  (telhado em degraus com remate).
- **Ponto focal:** o vidro aceso (tag `glow`, `neoforge_data` 15) é o único texel claro de verdade; o ferro todo
  escuro. Assim o brilho lê também de dia.
- **Luz real e brilho andam juntos:** `META["light"]` no bloco e vidro aceso no modelo. Um sem o outro parece bug.
- **Não copie a lanterna vanilla:** corpo mais alto que largo, telhado que sobra 1 px, braço com mão-francesa.
- **Lição:** o elo da corrente tem que terminar exatamente no remate do telhado (encostar, não entrar): conte as
  alturas (braço em 13,5, elo de 1,5, remate em 12).

## Coluna e viga (casos: `imperial_column`, `dark_log_pillar`, `dark_log_beam`)

- `kind="pillar"` (single, base, middle, top) ou `kind="beam"` (single, end_a, middle, end_b; desenhe em X).
- **O caráter está nas pontas.** O meio é liso e contínuo (uma coluna de 4 blocos não pode virar uma escada de
  molduras); base e capitel (`molding`), o pé alargado da tora (`log(..., rings=None)`) e a ponta com anéis
  (`log(..., end_a=True)`) só onde a peça acaba.
- **Pele do bloco:** `skin("imperial_brick")` pinta a peça com a textura do bloco cheio, amostrada pela posição
  (emenda com o bloco do lado). `fluted()` faz caneluras sem geometria. `skin(..., tone=1.08)` clareia a moldura.
- **Anéis em qualquer tampa:** `rings_paint(m, RINGS, axis, center, r)` (o período se ajusta ao raio; tampa
  pequena ganha anéis finos).
- **Tora:** `log` faz a seção octogonal sem sobreposição (z-fighting zero), casca (`bark`) nos lados e anéis
  (`end_grain`) na ponta cortada; a ponta visível perde 1 px nos lados (arredondada).
- **Lição:** o material `wood` não lê como casca em k=1 (fica chapado); `bark` (sulcos ao longo do eixo) lê.

## Recipiente (barril, balde, tina, caixote; caso: `barrel` da prova da fábrica)

- `kind="shape"`. Em pé: face `floor`; **deitado no meio do chão: face `lying`** (o jogador escolhe agachando ao
  pôr; desenhe já deitado, eixo em Z, tampa para o norte). Na parede: `wall`. Cada face é um desenho.
- **Partes:** `staves` (aduelas em 3 ou 5 alturas, `axis="y"` em pé ou `"z"` deitado; oco), `hoop` (aro: use
  `radius_at()` para o raio da aduela naquela altura, senão o aro flutua), `lid` (tampa/fundo com anéis,
  rebaixada 1 px da ponta das aduelas), `banded` (aro só pintado, sem geometria: cada `hoop` custa 8 elementos),
  `ring` (o octógono em qualquer eixo, para tina, poço, torre). Caixote: `plank_panel` nas 4 faces + `nails`.
- **Silhueta:** o octógono com barriga (aduelas em 3 alturas; 5 se o orçamento deixar) e os aros escuros, que
  desenham o barril de longe. Alterne o tom das aduelas (`staves` já faz: retas e diagonais em dois tons).
- **Ponto focal:** a tampa clara com anéis, dentro do aro escuro das pontas das aduelas. Deitado, uma torneira de
  latão (`BRASS`) na tampa e dois calços embaixo (onde ele encosta).
- **Orçamento:** 4 aros de geometria + 3 alturas de aduela + 2 tampas passam de 60 elementos; troque os aros do
  meio por `banded` e deixe só os das pontas em geometria.
- **Deitado no chão:** o raio da barriga tem que caber acima do chão (centro em y ≥ raio + 1 do aro).
- **Aros finos:** k=2, aro de 1 px de largura e 0,5 px para fora da aduela, ferro médio (não quase preto). Em k=1
  o aro tinha 1 px para fora e dominava o barril de lado (recusado no jogo).
- **Contorno:** `outline="bounds"` no META (uma caixa só; o padrão desenhava cada aduela no contorno de seleção).
- **Rótulo:** `decal` na tampa (marca do mestre cervejeiro).

## Família (casos: `imperial_brick`, `archipelago_plank`)

- `META["family"]` no arquivo do bloco cheio: `["slab", "stairs", "vertical_slab", "wall"]` para pedra,
  `["slab", "stairs", "fence", "fence_gate"]` para madeira. Nenhuma arte nova.
- Os modelos copiam os moldes vanilla do jar (a estrutura exata do jogo); só o nome e a textura mudam.
- Muro, cerca e portão conectam pelas tags `walls`, `fences`, `wooden_fences`, `fence_gates` (escritas pelo
  install).
- A família usa a variante 0 da textura (as variantes sorteadas são só do bloco cheio).

## Móvel (casos: `tavern_table`, `tavern_bench`)

- `kind="connected"` (single, left, middle, right; left = a ponta -X, com o vizinho em +X).
- **Partes:** `deck` (tampo de tábuas com junta funda), `legs` ("straight", "A", "X", só nas pontas com
  `ends=`), `post`, `board`.
- **Emendado:** a peça do meio não tem perna nem tampa de ponta; saia e tampo vão até a borda do bloco (x = ±8) dos
  lados que têm vizinho, então a mesa comprida não tem costura. O QA aceita a peça do meio "apoiada" no lado do
  vizinho.
- **Sentar:** `seat=True` e `seat_height` (o topo do assento em blocos, ex. 0,62 para assento em 10 px).
- **Pernas recuadas** 1 px da borda do tampo: a sombra embaixo do tampo é o que separa móvel de caixote.
- **Lição:** perna que sobe até dentro da saia dá z-fighting; a perna termina onde a saia começa.

## Estante de parede com objetos (caso: `bottle_shelf`)

- `kind="connected"`, `support="wall"` (a parede atrás segura a peça; o cartão ganha a fileira de 6 montada),
  `variants` + `weights`: `model(m, part, variant)`, arranjos sorteados por posição. Fileira sem variante repete o
  objeto chamativo (a garrafa tombada) em todo bloco do meio.
- **O objeto pede altura.** Duas prateleiras num bloco deixam 3 a 4 px por garrafa e ela lê como frasco; uma só,
  com 7 px, lê como bebida: corpo, ombro em degrau, gargalo comprido, rolha e rótulo com selo. Poucos e grandes.
- **Lateral recortada** some de frente: faça pontas que saem para fora dela e deixe a cornija sobrar.
- **Peça inclinada** (caneca pela asa): todas as caixas com o mesmo `pivot` e `rot`; pintura que depende da
  normal ou da posição perde o volume no giro, então desfaça o giro dentro da pintura.

## Cerca e parapeito (caso: `wooden_railing`)

- `kind="connected"`. Corrimão em cima, travessa embaixo, balaústres torneados (`turned`) e poste (`post`) mais
  grosso e mais alto só nas pontas.
- **O ritmo lê de longe:** 2 balaústres por bloco, espaçamento igual também entre blocos (x = -4 e +4).
- Para cerca simples de material, prefira a família (`fence`): é a vanilla, conecta com tudo.

## Trepadeira (caso: `ivy`)

- `kind="climber"`; `build()` devolve `{"plant": Sprite 16x16}` (forja de pixel V3, `outline=False`).
- **O caule desenha o caminho** e é o que lê de longe; folhas em dois verdes (luz em cima de cada folha);
  ~40% da parede aparecendo (o build avisa fora de 25% a 80%).
- **Emendar:** caules que entram e saem pelas 4 bordas (o build avisa se o desenho não toca as bordas).
- No jogo é o VineBlock vanilla sem crescer (uma placa por face, multipart do vine).

## Vidro e parede (casos: `half_timber`, `clear_glass`)

- `kind="ctm"`. Duas camadas, desenhadas em ordem:
  - `pattern = (folha 16N x 16M, (N, M))`: um desenho grande cortado em N x M blocos (o X do enxaimel, um painel
    entalhado 2x2, um mosaico);
  - `connect = connect_set(moldura_h, moldura_v, miolo, width)`: a borda que some entre blocos iguais. Com
    `pattern` embaixo, `miolo=None` (a borda é uma sobreposição); sozinha (vidro), o miolo vai junto.
  - Com as duas camadas, o install compõe uma folha só (`ctm.composed`) e o jogo desenha um quad por quadrante.
    Nunca desenhe camadas como quads coplanares: o enxaimel e o vitral tremiam com a câmera e na mão.
- **Parede:** o desenho grande no padrão, a moldura só onde a parede acaba. A viga ganha sombra de 1 px no reboco
  embaixo/à direita (não parece pintada).
- **Vidro:** `render_type="minecraft:translucent"` e `glass=True` (o jogo não desenha a face entre dois vidros e a
  luz passa). Miolo com alfa ~0,2 (`material_tile("glass_block", ..., rim=False)`), aro com alfa alto; reflexo que
  fecha em 16 texels (o `glass_block` já faz), senão aparece a grade entre blocos.
- **Vidro tingido / vitral:** desenho que atravessa várias janelas vai no `pattern` (vidro colorido
  translúcido, alfa 0,4 a 0,6, com o chumbo opaco desenhado na folha); a borda (`connect`) é o caixilho/chumbo
  grosso em volta da área inteira. O padrão só depende da posição: desenhe a folha para ficar boa em QUALQUER
  corte (campo contínuo com motivos espalhados; não dá para centrar uma roseta na janela). A janela 1x1 ganha o
  desenho próprio com `isolated` (a roseta inteira). Enfeite nos 4 cantos de fora (botão, cantoneira):
  `connect_set(..., corner=img)`. Folha 2x2 com cores numa tabela pequena vira faixas diagonais de arlequim:
  use folha 4x4 (64x64) com um campo de uma cor dominante.
- **Julgue o vidro no cartão "na parede"** (a peça embutida numa parede de reboco e de pedra, com um cômodo
  atrás): contra o céu não dá para ver a translucidez.
- **Teste de orientação:** `python -m forge.block ctmtest` (setas e números por pedaço nas 4 paredes e no piso).
- **Lição:** o vidro mostra a face de trás através da frente (é físico); reflexo forte demais vira treliça.

## Balcão que dobra (caso: `bar_counter`)

- `kind="connected"`, `corner=True`, `k=2`, `outline="bounds"`.
- **Monte cada lado em (u, w):** u ao longo do lado, w para dentro a partir da borda do bloco, com uma função que
  leva a caixa para north, south, west ou east. A frente da fileira, as duas frentes do canto por fora e o fundo
  do canto por dentro saem das mesmas funções.
- **Ponto focal que atravessa a fileira:** a borda polida do tampo, que no canto dá a volta (no canto por dentro
  ela é só o quadradinho do vão).
- **Relevo da almofada:** fundo um tom abaixo do corpo, moldura um acima, almofada saliente com luz no topo. Com
  fundo e moldura no mesmo tom ela some.
- **Latão ao lado de madeira clara** precisa de rampa bem amarela; um latão "envelhecido" lia como mais um filete
  de madeira. E nada de filete claro de madeira logo acima da barra.
- **Barra vertical estreita e contrastada numa pilastra lê como puxador ou fenda;** um florão quadrado não.
- A frente não varia; os **arranjos** (`variants=3`) mudam só os objetos da prateleira de trás.

