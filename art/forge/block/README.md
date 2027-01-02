# Forja de blocos: blocos, peças, pontos de coleta e texturas conectadas em código

> Lote 2 da tarefa 2 do [`docs/PIPELINE_ARTE.md`](../../../docs/PIPELINE_ARTE.md). Mesmo trio das outras
> forjas: gerador, QA numérico e prévia offline fiel ao jogo. Especificação, histórico e desvios:
> [`docs/FORJA_ITENS_V3.md`](../../../docs/FORJA_ITENS_V3.md) (seções 5 e 6 e "Feito"). Como abordar cada família de
> peça: [`RECEITAS.md`](RECEITAS.md). Para **criar** um bloco ou peça do começo ao fim (entrevista, ficha, forma,
> pintura, instalação), use a skill `/forja-item` (`.claude/skills/forja-item/`); este README é a referência da API.

Cada bloco é um arquivo Python em `blocks/` com `META` e uma função de autoria que depende do `kind` (tabela abaixo).
O motor é **uma fábrica, não um conjunto de blocos**: peça nova (barril, placa de outra profissão, janela, cadeira) não
mexe no motor. Se faltar algo genérico, a lacuna vai para a biblioteca (`parts.py`, `forge/materials.py`) sem mudar o
comportamento de quem já usa, nunca reescrita dentro do arquivo da peça.

**Piso de qualidade** (escolhido pelo usuário; só ele troca a lista): `stained_glass`, `wooden_railing`,
`wall_lantern`. Testados e bons, mas abaixo do piso: `dark_log_pillar`/`dark_log_beam`, `tavern_table`/`tavern_bench`,
`barrel`, `smith_sign` (placa de rua), `half_timber` v2, `archipelago_plank`, `iron_outcrop`. Aguarda veredito:
`veil_druse` v3.

```
cd art
python -m forge.block build                  # todos
python -m forge.block build imperial_brick   # um só
python -m forge.block install                # build + escreve textura, modelo, blockstate, loot table, lang,
                                             # tags e oldstories_blocks.json
python -m forge.block install barrel         # só esses (o oldstories_blocks.json sai sempre completo)
python -m forge.block install --ensaio barrel   # o mesmo install em out/ensaio/ (o mod e o lang não mudam)
python -m forge.block showcase c2            # vitrine: out/block/showcase_c2.png (fachada, frente, close, noite)
python -m forge.block ctmtest                # teste de orientação da textura conectada
```

Saída em `art/forge/out/block/` (fora do git): `<textura>.png`, `<nome>.txt` (grade), `<nome>_card.png`,
`<nome>_family_card.png`, `overview.png` e `qa.txt` (guarda o último resultado de cada bloco, mesmo em build parcial).

## Tipos (`META["kind"]`)

| kind | o que é | o arquivo define | no jogo |
|---|---|---|---|
| `cube_all` | bloco cheio igual nas 6 faces (tijolo, tábua, reboco, areia) | `build(variant)` → `{"all": Tile}` | bloco simples |
| `cube_column` | bloco cheio com lado e ponta (coluna antiga, tronco) | `{"side", "end"}` | idem |
| `cube_bottom_top` | lado, topo e base (bancada, bloco de profissão) | `{"side", "top", "bottom"}` | idem |
| `vein` | rocha com veio decorativa; acende quando um ponto nasce perto | `{"all", "lit"}` | `VeinRockBlock` (`lit`) |
| `plant` | vegetação em cruz, sem colisão | `{"plant": Sprite 16x16}` | `PlantBlock` |
| `cluster` | cacho de cristal em cruz (**sai** quando o lote B for aprovado; só aviso) | `{"plant": Sprite}` | `PlantBlock` |
| `node` | ponto de coleta (drusa, afloramento, erva) | `arrangements(m, stage, index)` | `HarvestNodeBlock` |
| `shape` | peça solta no chão, parede, teto ou deitada no chão (placa, lanterna, barril) | `model(m, face, variant)`; `META["faces"]` (floor, wall, ceiling, lying; wall2/wall4/wall6 = parede de hospedeiro fino, a face dele 2, 4 ou 6 px além do bloco: poste, muro, cerca; o jogo escolhe pela forma do bloco de trás) | `ShapeBlock` (face, facing; lying = agachado) |
| `pillar` | coluna/tora vertical que emenda | `model(m, part)`: single, base, middle, top | `PillarBlock` |
| `beam` | viga/tora horizontal, eixo X ou Z | `model(m, part)`: single, end_a, middle, end_b (desenhe em X) | `BeamBlock` |
| `connected` | móvel e parapeito que emendam na horizontal | `model(m, part)`: single, left, middle, right | `ConnectedBlock` (+ sentar) |
| `ctm` | textura conectada e padrão multibloco | `build()` → `pattern`, `connect`, `isolated` | carregador `oldstories:ctm` |
| `pad` | folha fina que emenda na horizontal e em que se pisa (nenúfar gigante); o motor é o `pad.py` | `leaf(m, sx, sz, open_x, open_z, variant)`, `VEIN` ou `vein(nome)`, `icon(m)` | `PadBlock` (lados + `vein`) |
| `climber` | trepadeira nas faces | `build()` → `{"plant": Sprite 16x16}` | `ClimberBlock` (vine sem crescer) |
| família | laje, escada, laje vertical, muro, cerca, portão de um material | `META["family"]` num `cube_all` | classes vanilla + `VerticalSlabBlock` |

`META` comum: `name` (pt-br), `name_en`, `sound` (ver `model.SOUNDS`), `light` (0-15), `item: False` para não dar item,
`solid: False` para bloco sem colisão. Os campos de cada tipo estão nas seções abaixo e nos docstrings de `node.py`,
`pieces.py` e `ctm.py`.

## Blocos cheios V3: cor livre e variantes

Exemplos: `imperial_brick`, `archipelago_plank`, `town_plaster`.

```python
META = dict(name="Tijolo imperial", name_en="Imperial brick", kind="cube_all", sound="stone",
            variants=3, family=["slab", "stairs", "vertical_slab", "wall"])

def build(variant=0):
    t = Tile("imperial_brick", color="free", material="brick")
    t.rs.ramp("pedra_imperial", "ferro", chroma=0.8, light=0.05)   # rampa derivada (forge.color.RampSet)
    labels, _ = t.c.bricks(bw=16, bh=4, offset=0.5)
    t.patches(labels, "pedra_imperial", level=0.62, bevel=0.3, tone=0.35, gap_level=0.3,
              joint="deep", chips=0.5, cracks=0.35, seed=11 + 13 * variant)
    t.vary(t.c.clusters(period=4, seed=31 + variant, min_size=3), 0.14, mask=labels > 0)
    return {"all": t}
```

### Por que tudo é periódico

Numa parede a textura se repete. Então:

- **nada de luz do tile inteiro**: claro em cima e escuro embaixo vira um xadrez de tiles na parede.
  A luz do bloco quem faz é o jogo (topo 1.0, norte/sul 0.8, leste/oeste 0.6, baixo 0.5);
- **nada de contorno externo** (é o que separa um item do fundo, não um bloco do vizinho);
- toda forma do `TileCanvas` atravessa a borda e volta do outro lado, e o ruído tem rede que fecha.
  Se uma forma for desenhada com o `Canvas` da forja de pixel, a costura aparece e o QA dá **erro**.

O relevo vem das **peças**: `bricks`, `planks`, `bands` e `cells` devolvem `labels`, e
`Tile.patches(labels, ...)` dá a cada peça seu tom e um bisel de 1 px (claro em cima e à esquerda).
`Tile.blob` é para inclusões com volume (veio, nó, olho de cristal) e `fill` para superfície amorfa
(areia, com `height=` virando luz por normal).

### Cor livre, técnicas e variantes

- **`color="free"`**: a rampa é qualquer cadeia do `RampSet` (nome da casa, lista de chaves, rampa derivada ou lista de
  RGB) e a posição é contínua; o `bake` amostra em OKLab com deslocamento de matiz e quantiza a face inteira no fim
  (`max_colors`, padrão = teto da faixa do `material`). Cor forçada (`gap=`, `mark(m, "k")` ou RGB) fica exata. O modo
  antigo (`"ramp"`, ainda usado por `stained_rock`, `imperial_pillar`, `mold_table`, `white_sand` e pelo veio) sai
  idêntico byte a byte.
- **`material`** declara a faixa de tons que o QA confere: pedra e tijolo 6 a 10, tábua 5 a 8, areia 4 a 6.
- **Técnicas:** `c.clusters` (aglomerados de 2 a 3+ texels em níveis, em vez de grão solto), `patches(chips=,
  cracks=)` (lasca num canto e rachadura curta sorteadas por peça), `joint="deep"` (junta horizontal na sombra,
  vertical mais clara), `c.grain_lines` (veio contínuo, ondulado, fase por tábua), `t.vary(campo, passo, mask)`.
  `bricks(bw=16)` e `planks(cuts=0)` (peça da largura do tile, com o corte marcado à mão).
- **Variantes:** `META["variants"] = 2..4` (+ `variant_weights`); o `build(variant)` recebe o índice. Saem
  `<nome>`, `<nome>_v1`... (textura e modelo) e o blockstate com a lista ponderada. Mude só detalhe entre
  variantes (seed de tom, lascas, um nó numa delas): a família tem que ser a mesma.
- **Família:** `META["family"]` (`slab`, `stairs`, `vertical_slab`, `wall`, `fence`, `fence_gate`) gera as formas
  copiando os blockstates e modelos vanilla do jar com o nome e a textura trocados (`family.py`); a laje vertical é
  própria (meia só); o portão usa `WoodType.OAK`. Prévia em `<nome>_family_card.png`.
  - **Com variantes,** cada forma ganha um modelo por variante e o blockstate sorteia com os mesmos pesos do
    bloco cheio (escada, laje, muro e cerca variam como a parede).
  - **Telhado (`META["roof"] = True`):** para textura com direção (telha, colmo). Desenhe as fileiras na
    horizontal com o **beiral na borda de baixo da imagem**. A escada sai sem `uvlock`, com o topo girado para a
    água (`<textura>_r90` e `_r180`, geradas no build); os cantos de fora e de dentro partem o topo na diagonal em
    degraus de 2 px, então as duas águas ficam certas. Ganha também `<nome>_ridge`, a **cumeeira**: meia laje do
    tipo `beam` (eixo X ou Z) para a linha do alto do telhado, com as fileiras ao longo do eixo. O cartão da
    família pula escada e cumeeira (a cena da forja não gira textura por blockstate): **julgue o telhado na cena
    do olho** (abaixo).
- **Ensaio e cenas do olho:** `install --ensaio` escreve tudo em `art/forge/out/ensaio/` sem tocar no mod. O olho
  da mesa lê essa pasta por cima da do mod e monta o bloco como ele vai ser usado:
  `cd worldgen; python -m mesa olho cena:telhado --blocos kingdom_roof_tile --ensaio` (também `cena:rua` e
  `cena:campo`; ver `docs/MESA_OLHO.md`). É o jeito de julgar telhado, chão e planta antes da parada 2.
- **Planta com variantes:** `kind="plant"` aceita `variants`; o blockstate sorteia variante e rotação (4 giros
  por variante), e o cartão mostra as variantes uma embaixo da outra.
- **Cartão V3** (automático com cor livre ou variantes): variantes com zoom e a versão de antes da V3; parede
  3x3 com as variantes **sorteadas como no jogo** (`preview.variant_at` = `Mth.getSeed` + `LegacyRandomSource`,
  conferido no `WeightedBakedModel`); parede 5x5 ao lado de pedra, ardósia e carvalho vanilla (do jar); a parede
  reduzida a 25% (como se vê de longe) e a cena.

### Referências medidas (5.1)

A busca na web sobre os mods de construção (Create, Chipped, Rechiseled, Macaw's, Supplementaries, Quark) não
trouxe nada mensurável; as regras abaixo saíram das texturas vanilla do jar do jogo (só medidas, nada copiado),
mais os princípios conhecidos desses mods (família de variações com o mesmo material, bisel grosso em metal):

| textura vanilla | cores | faixa de L (OKLab) | aglomerado médio | órfãos | repetição 16 |
|---|---|---|---|---|---|
| stone | 4 | 0,52–0,65 | 3,7 | 13% | 0,025 |
| stone_bricks | 7 | 0,47–0,69 | 3,1 | 19% | 0,037 |
| bricks | 9 | 0,43–0,68 | 2,0 | 26% | 0,002 |
| deepslate_bricks | 7 | 0,26–0,54 | 3,4 | 18% | 0,048 |
| oak_planks | 7 | 0,45–0,72 | 2,1 | 24% | 0,005 |
| spruce_planks | 7 | 0,37–0,53 | 2,1 | 24% | 0,004 |
| sand | 6 | 0,80–0,93 | 1,5 | 52% | 0,053 |

Regras: tijolo e pedra de 6 a 10 tons, tábua 7, areia 6; contraste total pequeno (ΔL 0,13 a 0,28, nada de
preto na junta); a junta é um tom mais escuro da própria pedra, e o relevo vem do bisel de 1 px (claro em
cima/esquerda, escuro embaixo/direita); tábua vanilla = 4 tábuas de 4 px com um corte por tábua; pedra
vanilla quebra a repetição com rotação e espelho no blockstate (aqui: variantes).

**Lição do lote C:** textura boa sozinha dá nota 5–6 ("limpo mas básico"). O caráter do lugar vem das **formas**
(seção seguinte); a textura V3 é a pele delas.

## Formas, móveis e texturas conectadas (`shape`, `pillar`, `beam`, `connected`, `ctm`, `climber`)

**Referencial de autoria das peças 3D** (`pieces.py`): px do bloco, origem no centro do chão (x, z de -8 a 8; y de
0 a 16), frente da peça para o norte (-Z). `shape`: um desenho por face (o suporte muda: lanterna de parede tem braço, de
teto teria corrente); a parede fica ATRÁS (z = 8); o jogo só gira em Y; `lying` é deitado no meio do chão (o jogador
escolhe agachando). `beam`: desenhe em X, end_a na ponta -X. `connected`: left = ponta -X. Elementos vão de -16 a 32 px:
nada passa de 2 blocos do bloco de origem (placa de 2 blocos de largura só como duas peças).

**`connected` que dobra em L** (exemplo `bar_counter`): `corner=True` acrescenta duas partes, `corner_out` (freguês em
volta; braços a leste e sul) e `corner_in` (freguês no vão; braços a leste e norte), desenhadas como o canto "left" de
quem olha o norte. O blockstate gira o mesmo modelo para o "right", o jogo usa o `CounterBlock` (o canto sai da facing
do vizinho de trás ou da frente, como na escada; não senta) e a mesa aplica a mesma regra (`_balcoes` em
`worldgen/mesa/obra/modulos.py`). O cartão mostra os dois L.

**`connected` de parede e com arranjos** (exemplo `bottle_shelf`): `support="wall"` põe o apoio na parede de trás
(sem isso, a peça apoia no chão) e o cartão mostra a fileira de 6 montada; `variants` + `weights` criam um modelo por
parte × arranjo (`<nome>_<parte>_v<i>`), com a função `model(m, part, variant)`, e o jogo sorteia pela posição.

`META` das peças: `k` (1 padrão; 2 só em peça pequena de detalhe), `collision` (padrão True em pillar/beam/connected,
False em shape), `render_type` (`minecraft:cutout`), `ao`, `particle`, `variants`/`weights` (desenhos alternativos do
shape sorteados por posição), `seat`/`seat_height` (connected e shape: sentar com a mão vazia; no shape não emenda), `backdrop` (fundo do cartão:
`"wall"` ou `"floor"`), `outline="bounds"` (colisão e contorno de seleção numa caixa só em volta da peça; o padrão é uma
caixa por parte, que num barril desenha cada aduela), `max_colors` (padrão 40), `quantize="lab"` (redução de cores
em OKLab: guarda cor rara e saturada, como uma torneira de latão ou uma marca pintada, que o corte padrão funde),
`collision_box` ([x0, y0, z0, x1, y1, z1] em px do bloco, de -16 a 32: caixa única para peça maior que um bloco, que
sem isto tem colisão e contorno recortados a 0..16; limites no docstring de `blocks/ale_tun.py`).

**Peça viva** (exemplo `forge_hearth`):
- `animate = dict(frames=4, frametime=15, interpolate=True)`: o `model()` é chamado uma vez por quadro com a fase em
  `m.phase` (0 a 1) e só a **pintura** pode mudar (geometria diferente é erro). Os quadros são reduzidos de cores
  juntos; o install grava a folha e o `.mcmeta` (com largura e altura do quadro, que pode não ser quadrado). O cartão
  e o olho da mesa mostram o primeiro quadro.
- **em `shape`** (fumaça de chaminé, bruma de queda, vaga-lume): `particles` é contada a cada tick, aparece de longe e gira com a peça
  (`EmitterShapeBlock`). `chance` é **por tick** (0.05 = uma por segundo), e cada linha aceita ainda `spread=[x, y, z]` (sorteio somado à velocidade),
  `far=True` (vista de longe, como a fumaça da fogueira) e `looks=[0, 2]` (só nesses desenhos). `sound_loop = dict(id=, volume=, pitch=, every=)` toca um
  som a cada `every` ticks. Não combina com `sway`, `motion` nem `states`;
- **em `connected`** (sem `corner`): `particles = [dict(type=, chance=, from=, to=, speed=)]` vai para o
  `oldstories_blocks.json` e o jogo registra um `ParticleConnectedBlock`. `chance` é por chamada do `animateTick`
  (um bloco perto é chamado cerca de uma vez a cada 2 ou 3 s); `from`/`to` em px do bloco (0..16), simétricos, porque a
  zona não gira com a peça.

**Peça com estados** (`connected` sem `corner`; exemplo `forge_hearth`: calor e carvão):
- `states = dict(heat=[...], coal=[...])`, `state_default` (item, cartão e quem é posto no mundo), `state_fix(estado)`
  (combinação que não existe aponta para outra) e `state_meta(estado)`, que troca `light`, `particles` e `animate`
  naquele estado (cada textura tem o seu ritmo). O `model()` lê `m.state`.
- Modelos: o estado padrão sai com o nome de sempre e os outros com sufixo (`_white_low`). Colisão e contorno são os do
  padrão. O cartão ganha uma linha por estado. O olho da mesa completa o que faltar com o `state_default`.
- No jogo, as propriedades são Java: hoje existem `ForgeHearthBlock` (`connected`: `heat`, `coal`) e
  `QuenchBarrelBlock` (`shape`: `medium`); outra peça com estados pede
  classe nova. O install grava `states`, `state_default`, `state_light` e `state_particles`.

**Desenhos à escolha** (`looks = ["bota", "gaiola", ...]`, até 8, só `shape`): um bloco só com vários desenhos, escolhidos
pela propriedade `look` (0 a 7) em vez de sorteados. O `model(m, face, variant)` recebe o índice. Para trocar no
jogo, o Bastão de Depuração (`/give @s debug_stick`): o clique de mão vazia saiu, porque desmontava barco de quem só passeava. `LookShapeBlock`.

**Pendurada que balança com o vento** (`sway`, só `shape` de face `ceiling`; ver `sway.py`): a peça inteira gira em volta do
ponto de onde pende; amplitude, período e um som opcional na rajada. Nada passa de y = 16. O cartão mostra a peça parada e
nos extremos. No jogo: `SwayShapeBlock` + `SwayPieceRenderer`, com um vento só para o mundo.

**Coluna com arranjos e luz na ponta:** `pillar` aceita `variants`/`weights` (`model(m, part, variant)`, sorteados por
posição: a emenda entre partes tem que servir a qualquer par) e `light_parts = {"base": 10}` (luz só naquelas partes).

**Coisa do fundo:** `waterlog=True` num `shape` com `looks` (`WaterShapeBlock`): mexilhão, esponja, o que afundou.

**Planta de água:** `waterlog=True` (em `pillar`; `WaterPillarBlock`) deixa a coluna viver dentro da água, com o pé submerso e
o topo no ar (o blockstate não muda: a propriedade `waterlogged` só mexe na água). `on_water=True` (só `shape` de face
`floor`) faz o item se pôr na superfície da água, como o nenúfar do jogo; y = 0 da peça é o bloco acima da água, cuja
lâmina fica uns 2 px abaixo (y = -2).

**Vocabulário:**
- `parts.py` (cada parte com desenho ASCII no docstring): `board`, `plank_panel`, `deck`, `post`, `turned`, `log`,
  `ring` (octógono em qualquer eixo), `staves` (`axis=`, `segments=3|5`), `stave_segments`/`radius_at`, `hoop(axis=)`,
  `lid` (tampa com anéis), `rings_field`/`rings_paint` (anéis em qualquer tampa, período pelo raio), `banded` (aro
  pintado, sem geometria), `bracket`, `chain`, `hanging_sign` (placa de rua: tábua perpendicular à parede, emblema nas
  duas faces, braço de ferro com mão-francesa, tirante, voluta e correntes), `cage`, `roof_cap`, `pane`, `legs` (reta,
  A, X), `fluted`, `molding`, `rivets`, `nails`; paletas da casa `WOOD_DARK`, `WOOD_LIGHT`, `BARK`, `RINGS`, `IRON`,
  `BRASS`, `GLOW_WARM`, `GLASS_COOL`, `PAINT_DARK`, `PAINT_RED`, `SIGN_FIELD`, `PLASTER`, `STONE_IMP`.
- `pieces.skin(bloco)`: pinta com a textura 16x16 de um bloco da forja, contínua com o bloco cheio (k=1).
- `pieces.decal(pintura, sprite)`: emblema/rótulo/brasão por cima de uma face, com desgaste e borda descascada.
  `at=(x, y, z)` ancora o desenho num ponto, para atravessar várias caixas (marca na tampa: `lid(..., deco=)`).
- `pieces.caps(lado, ponta, eixo)`: pintura diferente nas faces de ponta (anéis da tora, topo do poste).
- Materiais de bloco em `forge.materials`: `bark`, `end_grain`, `painted`, `plaster`, `glass_block`, `metal_forged`.
- Brilho: tag `"glow"` no cubo (luz 15) ou `"light:<n>"` (parcial), mais `META["light"]` para iluminar em volta.
- `ctm`: `pattern` (folha 16N × 16M, desenho multibloco por posição), `connect` (os 5 desenhos da borda conectada,
  `ctm.connect_set(..., corner=)` com enfeite nos cantos de fora), `isolated` (o desenho do bloco sozinho no plano da
  face: a janela 1x1 do vitral mostra a roseta inteira) e `ctm.material_tile(...)` (um tile pintado com um material,
  inclusive `wood`). Com `pattern` e `connect` juntos, o install compõe uma folha só (`ctm.composed`) e o jogo desenha
  **um quad por quadrante**: duas camadas coplanares tremiam. Vidro translúcido de verdade é `ctm` com `render_type`
  translucent; `pane` em modelo de elementos é opaco (o jogo recorta alfa < 0,5).

**Autocrítica (no build).** Erro: limites do formato, elemento solto no ar (cadeia de contatos até o hospedeiro; no
`connected` o lado do vizinho conta), faces coplanares sobrepostas (z-fighting, também entre elementos com a mesma
rotação), estado sem modelo. Aviso: k=2 em peça grande, silhueta a 6 blocos (área < 120 px ou menos de 3 tons),
contraste baixo contra pedra, tábua e reboco, cores demais, mais de 60 elementos; no ctm, faixa de alfa e cores.
**Limite conhecido:** z-fighting entre elementos de rotações diferentes não é visto (por isso `ring` recua as tábuas
diagonais `RING_INSET` = 1/32 px). Depois do QA, escreva a crítica da peça no relatório: o que lê, o que está genérico,
o que daria mais uma passada.

**Prévias:** `<nome>_card.png`: cada parte no hospedeiro; para CADA face do shape, sobre pedra, tábua V3 e reboco, a 6
blocos de dia e com luz baixa, e a 16 na primeira; peças de parede ganham a fileira "da rua" (de lado e de três
quartos); a conexão montada (sozinha, ponta, meio); no ctm, embutido numa parede com um cômodo atrás, a 6 e 16 blocos e
com luz baixa. Vitrine: `python -m forge.block showcase c2`. Textura conectada: `python -m forge.block ctmtest` (setas
para cima e pedaços avançando para a direita e para baixo nas 4 paredes e no piso; borda só no perímetro).

## Partes móveis (`META["motion"]`, `motion.py`)

Um `shape` de face `floor`, sem variantes, com partes que giram numa charneira (eixo X). Caso: `forge_bellows`, o fole
que o jogador bombeia. `model()` desenha o corpo parado; `part(m, nome)` desenha cada parte **fechada** (plana, ângulo 0);
`META["motion"]` dá pivô, ângulos (`min`, `max`, `rest` = `max`), tempos (`blow_ticks`, `open_ticks`), o `sound`
opcional e as partes com a
fração do ângulo que cada uma gira. Várias fatias finas com frações crescentes abrem em leque (a sanfona). Fatias que
se sobrepõem precisam de larguras diferentes (`inflate` negativo crescente), senão os lados tremem.

- O build grava um modelo por parte; o QA olha o conjunto fechado (elemento solto, faces laterais coplanares) e avisa
  se a peça aberta passa do teto. O cartão mostra a pose de repouso e três poses.
- O item é um modelo `neoforge:composite`: o campo `transform` de cada filho aceita qualquer ângulo.
- O install grava `motion` em `oldstories_blocks.json`. No jogo: `AnimatedShapeBlock` + `AnimatedPieceRenderer`
  (o JSON é lido na abertura do jogo). Colisão e contorno são os da pose de repouso.
- Parada, a peça fica toda aberta. Clique direito: fecha em `blow_ticks` e reabre em `open_ticks`; clicada antes de
  reabrir, dá um sopro curto (força = quanto estava aberta). Durante o sopro o clique não faz nada.
- O olho da mesa desenha as partes na pose de repouso (`Recursos.movimento`).

**Giro a pedal** (`motion.type = "spin"`; caso: `grindstone_wheel`): roda no eixo X com manivela, biela e pedal
(mecanismo de quatro barras). Cada clique soma velocidade; a roda perde força (`drag`, `friction`) e para. As partes
são `follow="wheel" | "rod" | "pedal"`, e cada uma tem uma pose de desenho própria (docstring de `motion.py`). O
build recusa mecanismo que não fecha em algum ângulo; a biela fica fora do QA de apoio. No jogo: `SpinShapeBlock` +
`SpinPieceRenderer`. O olho da mesa desenha o ângulo `rest`. Disco redondo sem Java: 8 barras no mesmo eixo, giradas
de 22,5 em 22,5 graus, cada uma com `inflate` 1/64 menor.

## Pontos de coleta (`node`)

Minério, cristal e erva não se quebram: são pontos de coleta (FORJA_ITENS_V3, seção 6). Só o que aponta para fora da
pedra (ou do chão) é interativo. Colhido, o ponto **some** e renasce depois de um tempo num lugar sorteado num raio fixo
em volta da **âncora** original (nunca do último lugar), em hospedeiro da mesma categoria, alcançável a pé e fora da
vista dos jogadores; ao nascer, acende a rocha com veio mais próxima (`kind="vein"`, pista que muda de lugar). Minério e
cristal nascem maduros (`stages=1`); erva nasce broto, cresce e só se colhe madura.

O arquivo desenha cada estágio e arranjo com o `Model` da forja de mobs (k=2, cor livre, `forge.elements.surface`,
`crystal`, `rock_base`, `nugget`), no chão e com a frente para o norte; a forja gira para parede e teto pelo blockstate.
O arranjo `a<i>` tem o mesmo índice e peso em todos os estágios (o jogo sorteia pela posição, não pelo estado).

`META`: `stages` (1..4, o último é o maduro), `arrangements` (1..4), `weights`, `light` (int ou lista por estágio),
`collision` (padrão False), `sparkle`, `loot`, `harvest = dict(tool, tier, channel_ticks, xp, sound, fx, grow=[...],
respawn=dict(radius, delay=(mín, máx), faces, hosts, vein, vein_radius, hidden, seen_range))`. O install escreve
`harvest_node/<id>.json`, `loot_table/harvest/<id>.json` e a tag `harvest_nodes`; o arquivo do bloco é a fonte única
(para testar rápido, baixe `delay`/`grow` no JSON instalado e `/reload`). Cartão: estágios × arranjos sobre o
hospedeiro de `preview_host`, o maduro nas faces permitidas e um close de dois lados.

**Peça grande** (`big=True`): o desenho pode ir de -24 a 24 px em x e z e até 32 em y (3×2×3 blocos). A forja escreve
as formas por cubinhos de 4 px sobre a geometria real (`node.voxel_boxes`) e marca `multiblock`; o Java dá a cada casa
vizinha ocupada uma parte invisível (`node_part`): clique, colisão, coleta e remoção valem pela drusa inteira, e só
renasce onde cabe, com a camada de apoio inteira. Use `texture=128` ou `256`. O cartão põe um chão de 3×3. Posto pelo
worldgen (sem `onPlace`), o centro cria as partes no primeiro tick aleatório ou no primeiro clique.

**Textura animada:** `animate=dict(frames=, frametime=, interpolate=)`. A forja pinta a mesma geometria `frames` vezes
com `model.phase` de 0 a 1; a pintura lê `c["model"].phase`. Sai tira vertical + `.mcmeta`; o cartão mostra o quadro 0.

Exemplos: a família `veil_druse*` (motor comum em `block/druse.py`: lapidação pintada, ponta em bisel, colar de pedras,
pulso), `iron_outcrop`, `field_herb`; veio decorativo: `veil_vein_rock`.

## QA

Para todos: paleta (modo rampa), tamanho, transparência (proibida em face de bloco, obrigatória em planta) e:

- **costura**: compara o par de colunas da volta com os outros 15 pares da própria textura. Assim um
  padrão que tem quebra forte (a junta do tijolo) não é acusado. Acima de 2,2x é erro;
- **chapada** (desvio de brilho < 4) e **ruidosa** (vizinhos diferem mais de 30); "ruidosa" em pedra rachada e minério
  é esperado (a junta escura de 1 px conta como diferença);
- **órfãos**: pixels diferentes dos 4 vizinhos; até 10% no modo rampa, até 25% na cor livre (o vanilla tem 13% a 26%);
- **V3:** cores fora da faixa do material (aviso) e **repetição 16**: fração da variância de uma parede 3x3 no
  harmônico fundamental do tile (a mancha que só existe uma vez por tile e desenha a grade de longe). Aviso acima de
  0,08 (vanilla de 0,002 a 0,065);
- plantas: raiz nas duas linhas de baixo, altura mínima, pedaços soltos e contorno.

## Do lado do jogo

O install escreve tudo o que o jogo lê e mais `src/main/resources/oldstories_blocks.json`. `registry/ModBlocks.java` lê
esse arquivo no início e registra os blocos (e o item de cada um): **não existe bloco fixo no Java**, e bloco novo de um
tipo que já existe não mexe no Java. Campos por tipo no JSON: `shapes` (por chave: estágio × arranjo no node, face ×
variante no shape, parte nas peças que emendam), `weights`, `faces`, `collision`, `seat`, `seat_height`, `glass`, `base`
(família: as propriedades vêm do bloco base, que vem antes no arquivo).

**Saída do install:** `textures/block/` (e `piece/`, `node/`, `ctm/`), `models/block/` (um modelo por chave em
`piece/` e `node/`), blockstates, modelos e blockstates da família copiados dos moldes vanilla, loot tables em
`data/oldstories/loot_table/`, as tags `data/minecraft/tags/block/{walls, fences, wooden_fences, fence_gates}.json` e
`oldstories:harvest_nodes`, e o lang. O install guarda a textura de antes da V3 em `out/block/_installed_before_v3/`
(uma vez) e apaga variantes que saíram. **Repintura de id instalado:** copie o que está instalado para lá antes; nunca
apague bloco antigo sem perguntar.

**Java por tipo:** `PlantBlock`, `VeinRockBlock`, `HarvestNodeBlock` (+ `harvest/`), `ShapeBlock`, `PillarBlock`,
`BeamBlock`, `ConnectedBlock` (+ `entity/SeatEntity`), `VerticalSlabBlock`, `ClimberBlock`, `PieceShapes`/`PieceParts`
(formas por chave giradas em Y; variante pela mesma conta do `WeightedBakedModel`) e `client/render/CtmModel`
(carregador `oldstories:ctm`, camadas `pattern`, `connect`, `composed` e `isolated`).

**Worldgen:** o mundo é imutável e o worldgen põe blocos sem atualizar vizinhos; depois de pôr uma coluna, viga ou
móvel ele chama `Connecting.refresh(level, pos)` (`block/Connecting.java`). Pontos de coleta postos pelo worldgen (ou à
mão) são a própria âncora.
