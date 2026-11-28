# Worldgen: como funciona e como testar

O plano completo (W0 a W7) está em [worldbuilding-brainstorm.md](worldbuilding-brainstorm.md); o diário de
decisões e armadilhas de cada milestone está em [WORLDGEN_NOTAS.md](WORLDGEN_NOTAS.md). Este documento
descreve o que já existe: o contrato entre a ferramenta Python (`worldgen/`) e o mod, e o roteiro de teste
do milestone atual.

## Peças

| Onde | O quê |
|---|---|
| `worldgen/design/` | Fonte da verdade (YAML): mundo, terras e culturas (`regions.yaml`), terreno, água, biomas, estradas, estilos, arquétipos, lugares, cavernas, minérios, flora (árvores gigantes), dungeons, céu (ilhas voadoras), kit de blocos |
| `worldgen/examples/w0/` | O design antigo do W0 (ilha de teste), guardado para os testes |
| `worldgen/osw/` | Ferramenta: monta o mundo, valida, gera prévias, exporta |
| `worldgen/out/` | Prévias: `preview/*.png` e o visualizador `viewer/index.html` |
| `src/worldgen/resources/` | JSONs gerados para o mod: preset `minecraft:normal`, ruído, biomas, features. Mudou, recompila |
| `<save>/oldstories/worldgen/` | Pacote de mundo: o que muda a cada iteração. Não precisa recompilar |
| `com.oldstories.worldgen` | Mod: lê o pacote e aplica. Não decide nada de design |

O preset `minecraft:normal` é sobrescrito: **todo mundo novo criado com o mod é Old Stories**. Sem pacote de
mundo na pasta do save, o terreno vira mar raso e o log avisa. Mundos já existentes não mudam.

## Comandos (rodar de dentro de `worldgen/`)

```
python -m osw validate                      # checa o design (e avisa o que não é erro)
python -m osw preview world [--px 2048]     # out/preview/world.png e out/viewer/index.html
python -m osw preview place <id>            # planta do lugar em PNG (em câmara: o fundo é a altura do teto)
python -m osw preview building costa/house  # folha de 20 variantes da construção (costa, areia, bosque)
python -m osw preview tree carvalho_ancestral # folha das variantes de uma árvore gigante (rápido, não monta o mundo)
python -m osw preview dungeon covil_da_mesa # planta da dungeon (salas, corredores, escada, chefe)
python -m osw datapack                      # JSONs do mod em src/worldgen/resources (pede recompilar)
python -m osw diff   --world <save>         # o que mudaria se exportasse agora (não escreve nada)
python -m osw export --world <save>         # escreve o pacote no save (servidor desligado)
python -m osw regen  --world <save> [--all] # apaga as regiões que mudaram (servidor desligado)
python -m osw --design examples/w0 validate # rodar com outro design
```

## Pacote de mundo (format_version 4)

```
world.json                  min_x, min_z, size_x, size_z, sea_level, ocean_floor, min_y, raster_scale (16),
                            supertile_px (512), region (512), height_scale (16), ruído (detail, biome_warp),
                            caves (ruído do vão: roof, min_y, fade, lava_below, cheese, spaghetti,
                            chamber_rough; null = sem cavernas), sky (ruído das ilhas voadoras: top,
                            under; null = sem ilhas)
biomes.json                 lista de ids; índice = posição (nunca reordenar)
surface.json                troca de superfície por inclinação, uma entrada por bioma (ou null)
ores.json                   {"provinces": [{id, rules: [{block, deepslate, size, count, y, shape, rarity,
                            air_discard}]}]}; índice = valor do raster de minério
raster/height/<sx>_<sz>.u16 512x512 uint16 little-endian; valor = (h - min_y) * 16
raster/biome/<sx>_<sz>.u8   512x512 índice de bioma
raster/detail/<sx>_<sz>.u8  512x512 amplitude do ruído fino * 8
raster/cave/<sx>_<sz>.u8    512x512 intensidade das cavernas naturais 0..255 (pixel no canto, bilinear)
raster/ore/<sx>_<sz>.u8     512x512 província de minério (o pixel de 16 blocos é um chunk); 255 = nenhuma
patch/<id>.json|.u16|.a8    altura em resolução de bloco + alfa 0..255 (penhascos, cidades)
vector/r.<rx>.<rz>.json     itens que tocam a região de 512x512 (com margem): patches, lakes, rivers,
                            pads, roads, pieces, npcs, reserved, chambers, tunnels, abysses, islands. Rios e
                            estradas vêm recortados; câmaras, túneis, abismos e ilhas vêm inteiros
templates/<estilo>/<arquétipo>/<hash>.nbt   estruturas no formato do jogo, já giradas
golden.json                 alturas e biomas esperados (o mod confere com /oldstories wg check)
golden_caves.json           blocos de teste do vão: [{x, y, z, a}], a = 1 se o vão abriu o bloco
golden_sky.json             blocos de teste das ilhas voadoras: [{x, y, z, s}], s = 1 se o bloco é de ilha
manifest.json               hash por região
```

Câmara: `{id, center: [x, y, z], radius: [rx, ry, rz], floor, rough}`. Túnel: `{id, width, height, side,
points: [[x, y, z], ...]}`. Estrada ganhou `tunnel_light` e `tunnel_light_every` em `blocks` (luz no chão dos
trechos de túnel).

Fora do pacote, no mesmo save: `oldstories/regions/wg_*.json` e `oldstories/spawn_zones/wg_*.json` (os
arquivos `wg_` são reescritos a cada export; os feitos à mão nunca são tocados). As dungeons escrevem uma
região `wg_<dungeon>` e uma zona por sala (`wg_<dungeon>_<n>`, `wg_<dungeon>_chefe`).

W7 (formato 4): abismo `{id, edge, polygon}` (polígono denso, a borda irregular já vem nele), ilha voadora
`{id, center: [x, z], radius: [rx, rz], top, depth, dome, rough, under}` e lago com `fluid`
(`minecraft:lava`; sem o campo, água). O mod recusa pacote 3: exportar de novo.

O W6 não mudou o formato: árvores gigantes e dungeons são peças comuns (`templates/flora/...`,
`templates/dungeon/...`) com `"reserve": false`, e o vão da dungeon é ar explícito no template.

Pixel `j` do raster de altura fica em `x = min_x + 16*j` (canto). Pixel `j` do raster de bioma cobre
`[min_x + 16*j, min_x + 16*j + 16)`. Supertiles contam a partir de `(min_x, min_z)`; regiões usam a mesma
numeração dos arquivos `.mca`.

Convenções de altura: `y` = bloco do chão; `level` = bloco de água mais alto; `h` = primeiro ar acima do
chão (`h = chão + 1`).

## Altura do terreno (a especificação)

Escrita em `worldgen/osw/core/heightmodel.py` e repetida em `TerrainModel.java`. Amostra no centro da
coluna `(x + 0.5, z + 0.5)`:

1. **Base:** Catmull-Rom 2D no raster (fora da grade vale `ocean_floor + 1`).
2. **Ruído fino:** `h += amp * fbm(cx, cz)`, com `amp` bilinear do raster de detalhe (amplitude por bioma,
   zerada perto de rios e lagos) e o fbm de `world.yaml` (`detail`). Só soma, produto e `floor`, para o
   Java bater bit a bit.
3. **Patches:** `h += (patch - h) * alfa/255`.
3b. **Abismos (W7):** dentro do polígono, `e` = distância à borda, `h += (min_y - 16 - h) * smoothstep(e / edge)`:
   em `edge` blocos o chão some (coluna sem nenhum bloco, nem bedrock).
4. **Lagos:** dentro do polígono, `h = min(h, level - prof + 1)`, com `prof = min(depth, 1 + distância_da_borda/2)`.
5. **Rios:** segmento mais próximo (empate: o primeiro); `L` = nível do ponto inicial do segmento. Leito
   parabólico até `w/2`; margem subindo 1 bloco por bloco até `w/2 + 6`.
6. **Pads (lotes):** dentro, `h = y + 1`; até `blend` blocos fora, mistura por smoothstep.
7. **Estradas:** só trechos `ground` (ponte e túnel não mexem no terreno). Até `w/2`, `h = round(y) + 1`;
   acostamento de 4 blocos com smoothstep.

O bioma da coluna é o raster amostrado em `(x + dx, z + dz)`, com `dx`/`dz` vindos de dois fbm (campo
`biome_warp` do `world.yaml`): é isso que tira o degrau de 16 blocos da borda dos biomas.

O jogo considera sólido o bloco `y` com `y < h - 0.5` (avaliado bloco a bloco, sem a interpolação do vanilla),
menos o vão.

## O vão: câmaras, túneis e cavernas (a especificação)

Escrito em `worldgen/osw/core/cavemodel.py` e repetido em `CaveModel.java`; `golden_caves.json` confere os
dois. O bloco `(x, y, z)` que a superfície deixa sólido vira ar se cair em qualquer um destes:

1. **Câmara** (elipsoide com piso plano): `q = ((x+.5-cx)/rx)² + ((z+.5-cz)/rz)²`, `q < 1`, `s = sqrt(1-q)`;
   fundo `cy - ry·s`, teto `cy + ry·s + rough·fbm(x+.5, z+.5)`; ar se `y > floor` e `fundo < y+.5 < teto`.
2. **Túnel**: segmento mais próximo do eixo (empate: o primeiro), `d < w/2`; piso `floor(y_eixo + .5)` (a
   mesma conta do `RoadFeature`); arco `side + (height - side)·sqrt(1 - (d/(w/2))²)`; ar se `y > piso` e
   `(y - piso) - .5 < arco`.
3. **Caverna natural**: intensidade `I` (bilinear do raster de caverna / 255) > 0, só entre `min_y` e
   `h - roof`, com a força caindo nos `fade` blocos das pontas (`e = I·f`). Queijo: `fbm3(x+.5, (y+.5)·y_scale,
   z+.5) > 1 - (1 - threshold)·e`. Espaguete: dois fbm3, `a² + b² < (width·e)²`.

O ruído 3D (`fbm3`) segue as mesmas regras do 2D: só soma, produto e `floor`, para o Java bater bit a bit.
Com os aquíferos desligados o gerador enche de água todo ar abaixo do nível do mar; o `CaveFluidsFeature`
troca o fluido que caiu no vão por ar (ou lava abaixo de `lava_below`). A densidade inicial do datapack fica
sem o vão: é dela que o jogo tira a superfície preliminar, e a regra de superfície só põe grama, areia e
neve perto da superfície de verdade (`above_preliminary_surface`), nunca no chão das cavernas. Abaixo de
y 8 a pedra vira ardósia (`deepslate` em `world.yaml`).

## Ilhas voadoras (a especificação)

Escrita em `worldgen/osw/core/skymodel.py` e repetida em `SkyModel.java`; `golden_sky.json` confere os dois.
Para a coluna `(x, z)`, centro `(cx, cz) = (x + .5, z + .5)`, e cada ilha:

`q = ((cx - X)/rx)² + ((cz - Z)/rz)²`, só se `q < 1`; `t = 1 - sqrt(q)` (cone), `s = 1 - q` (domo);
topo `top + dome·s + rough·fbm_top·t`; fundo `top - depth·t·(1 + under·fbm_under)`; sólido se
`fundo < y + .5 < topo`. Os dois fbm são 2D (`sky` em `world.json`).

A ilha só existe na densidade final; a inicial (de onde o jogo tira a superfície preliminar) fica sem ela,
então o chão embaixo continua com grama e o topo da ilha ganha o topo do bioma da coluna.

## Etapas da geração no jogo

| Etapa | Quem | O quê |
|---|---|---|
| Ruído | `MapTerrainDensity` | Terreno sólido até `h`, menos o vão (`CaveModel`), mais as ilhas voadoras (`SkyModel`); abaixo do nível do mar o jogo já põe água |
| Superfície | regras do `noise_settings` (geradas) | Topo, subsolo e fundo submerso por bioma (só perto da superfície); ardósia embaixo |
| Vão seco | `CaveFluidsFeature` (passo 0, primeiro) | Água e lava que o gerador pôs no vão viram ar (lava abaixo de `lava_below`); dentro de um abismo, todo fluido abaixo do mar vira ar |
| Encosta | `SlopeSurfaceFeature` (passo 0) | Onde a inclinação passa do limite do bioma, o topo vira pedra/cascalho |
| Lagos (feature) | `MapWaterFeature` | Enche lagos e rios até o nível (lago de lava com `fluid`); leito no bloco do pacote; tick na borda dos patamares |
| Estruturas de superfície | `RoadFeature`, depois `PlannedPiecesFeature` | Estradas, pontes e túneis; construções, árvores gigantes, salas de dungeon (o ar do template escava) e NPCs, recortados por chunk |
| Minério | `MapOreFeature` (passo 6) | Província do chunk (`raster/ore`) e regras de `ores.json`: veios pelo OreFeature do jogo |
| Vegetação | features do bioma (geradas) | Árvores com o filtro `oldstories:not_reserved` (túnel não reserva a superfície) |

Aquíferos e veios de minério do vanilla estão desligados. Mobs não nascem na geração; os biomas não têm
spawners (os mobs vêm das zonas do mod, inclusive as zonas `wg_` que a ferramenta escreve em volta dos
lugares).

## O que existe hoje

**W0 (aprovado em 2026-11-23).** Prova técnica numa ilha de 2048×2048: raster, biomas, lago, cachoeira,
estrada, ponte e 4 casas. O design virou `worldgen/examples/w0/`.

**W1 — terreno e mapa.** Continente de teste de 16 384 × 16 384 em `design/`: formas (colinas, cordilheira,
vale, planalto com borda irregular, contorno de continente), erosão (stream power + térmica numa grade de
32), rios por drenagem, ruído fino, bordas de bioma deslocadas por ruído, troca de superfície por
inclinação, `golden.json` com altura e bioma, atualização da lista de biomas no `level.dat` e o
visualizador HTML com camadas.

**W2 — construções.** Gerador de 9 passos com telhado, anexo, varanda, chaminé, interior, desgaste e
solver de formas (escadas, cercas, vidraças), kit de blocos em `design/kit/blocks.json`, estilo `costa` com
casa, ferraria, taverna e guilda, folha de 20 variantes por arquétipo.

**W3 — assentamentos.** Layouts `lots`, `street` e `grid` (contorno orgânico, muralha, portões, praça com
poço, porto com píeres), NPCs por arquétipo, regiões `wg_` e zonas de spawn, planta do lugar em PNG.

**W4 — estradas e região.** Traçado automático por A* numa grade de 8 blocos com 16 direções: custo por
classe (`real`, `caminho`, `trilha`), por bioma e por inclinação; mar, lagos e o interior dos lugares são
proibidos; cruzar rio custa como ponte; andar por cima de estrada que já existe custa menos. Depois o
perfil de altura (média móvel, limite de inclinação da classe, rampas de ponte) e, no jogo, piso sorteado,
acostamento, aterro, laje no meio do degrau, poste de luz na estrada de pedra, ponte com guarda-corpo e
pilares, túnel (só traçado à mão por enquanto).

**Junções.** O trecho do traçado que anda em cima de uma estrada que já existe é aparado fora: sobra um ou
mais ramos, que encostam na rede com o y da estrada antiga (sem degrau na junção). Ligação inteiramente
aparada vira uma nota do `validate` ("a rede já ligava os dois"). É o que evita uma trilha repavimentar 4 km
de estrada real.

Os seis lugares do continente e as sete ligações estão em `design/places/` e `design/roads.yaml`.

**W5 — montanha e caverna.**
- *Vão:* câmaras (elipsoide com piso plano e teto com relevo), túneis (vão em arco ao longo de uma
  polilinha) e cavernas naturais (ruído 3D queijo + espaguete onde o raster de intensidade manda), tudo em
  `design/caves/`. O raster zera em volta de câmaras e túneis (o piso da cidade não fura). Vão seco abaixo
  do mar, lava abaixo de y -48, sem grama no chão de caverna, ardósia abaixo de y 8.
- *Cidade em câmara:* `chamber: <id>` no lugar. Sem patch nem pad (a montanha em cima não muda), ruas como
  trecho `tunnel` (pavimento sem mexer no terreno), lote só onde o teto deixa (`min_headroom`), construção
  que não cabe sorteia outra variante (`ceiling_gap`), lanternas penduradas no teto por corrente, região
  `wg_` só do piso ao teto. **Forja Funda** (32 construções, 88 lanternas) no Salão da Forja, piso em y 100,
  debaixo do maciço a leste do Passo do Corvo (chão lá em cima entre 190 e 210).
- *Estrada que entra na montanha:* ligação com lugar em câmara sai reta do portão da cidade e acha a boca
  (chão abaixo da linha do túnel, rocha suficiente em cima, menor custo até a rede). A boca da Forja Funda
  caiu na própria estrada do passo: a ligação virou um túnel de 524 blocos, quase plano (101 → 100), com
  lanterna no chão a cada 14 blocos. Atalho automático por baixo de corcova (`tunnel: auto` na ligação)
  existe e tem teste, mas nenhuma ligação do continente pede.
- *Cachoeira saindo da montanha:* os rios da drenagem nascem na planície; a nascente sobe pelo caminho da
  drenagem até o primeiro trecho íngreme e ali ganha um poço no alto, a queda e uma garganta até o pé
  (`falls` em `terrain`). Três no continente, de 19 a 20 blocos.
- *Minérios por província e faixa de altura:* `design/ores.yaml` (conjuntos reaproveitáveis, províncias
  por forma de terreno). Vão no pacote: mudou, exporta de novo, sem recompilar.
- *Conferência:* `golden_caves.json` (1605 blocos) e `/oldstories wg check` agora confere o vão também;
  `/oldstories wg onde` mostra câmara, túnel, província de minério e se você está no vão. Visualizador com
  camadas de cavernas naturais, províncias de minério e cachoeiras.

**W6 — variedade.**
- *Estilos:* `areia` (arenito liso, terraço com platibanda, cúpula de terracota na guilda e às vezes na
  taverna, janela de grade, toldo listrado, anexo de terraço) e `bosque` (carvalho-escuro e abeto,
  palafitas em 70% das construções com escada até a porta, telhado íngreme de musgo com inclinação 2,
  trepadeira). O gerador ganhou `flat`, `dome`, `roof.pitch`, `roof.annex`, `roof.archetypes` (o estilo
  manda na forma do telhado; a preferência do arquétipo só vale se o estilo aceitar), `stilts`, `awning`,
  `vines` e os papéis `parapet`, `dome`, `dome_top`, `rim`, `stilt`. O `costa` sai idêntico (teste de
  regressão com hash). Muralha nova `adobe`.
- *Árvores gigantes* (`design/flora`, `osw/flora`): `carvalho_ancestral` (carvalho-escuro, tronco 3x3,
  raízes em aleta, galhos com tufo, copa larga) e `jequitiba` (selva, tronco 2x2, 32 a 44 de altura, copa
  alta, trepadeira), 12 variantes x 4 rotações cada. O bosque `mata_velha` cobre o bioma novo
  `floresta_gigante` (o antigo polígono de floresta do noroeste) numa grade de 30 blocos: ~10 500 árvores,
  longe de estrada, rio, lago e lugar, só onde o chão em volta do tronco varia até 6 blocos.
- *Dungeons* (`design/dungeons`, `osw/dungeon`): grafo de salas numa grade (crescimento aleatório para
  dentro do terreno, ciclos opcionais), corredores retos, sala do chefe na ponta mais longe da entrada,
  escadaria da superfície até o piso com pórtico na boca. Pilares nas salas grandes, lanterna no teto,
  estrado do chefe, barris e teias nos cantos. Zona de spawn por sala (menos a primeira) e uma só com o
  chefe; cavernas naturais zeradas em volta. **Covil da Mesa**: 8 salas em y 52 debaixo da Mesa
  Vermelha, chefe `bandit_captain`.
- *Lugares:* **Areia Rubra** (cidade `areia`, muralha de adobe, 59 construções) no pé leste da Mesa
  Vermelha e **Raiz Funda** (vila `bosque`, paliçada, 34 construções) no meio da mata velha. Estradas:
  Areia Rubra → Rua de Teste (`caminho` com piso de arenito: a ligação aceita `style`) e Raiz Funda →
  Areia Rubra.
- *Estradas:* trecho curto de chão entre duas pontes vira ponte (`BRIDGE_GAP`), e a ponte termina na
  última amostra de ponte (antes afundava 0,18 na rampa). Apareceu numa estrada que costeia um rio.

**W7 — escala.** Mapa de teste de **32 768 × 32 768** (4 × 4 supertiles; o pedido foi ~30 mil). Não é o mundo
final: é o teste do motor em escala. O continente do W1 ficou no meio, nas mesmas coordenadas, como
núcleo de lançamento; em volta, seis terras com cultura marcada para o futuro (`design/regions.yaml`, só
terreno e biomas por enquanto):
- *Norte Gelado* (nortenho): a Espinha Branca de leste a oeste (picos acima de 240), geleira, taiga
  nevada e tundra, quatro fiordes.
- *Planícies do Vazio* (vazio): planalto pálido e chato em y 100 no nordeste, com o **abismo** no meio
  (~4 × 6 km, borda recortada, até o fundo do mundo, sem bedrock).
- *Ilhas Voadoras* (celeste): ~700 ilhas sobre o abismo e a borda dele (a ilha-mãe tem 520 × 400 blocos,
  topo em y 217), topo com grama e cerejeira (bioma `abismo`), fundo em cone recortado.
- *Terras Mortas* (cinza): ermo de cristas, cinzas, três vulcões com lago de lava na cratera.
- *Império das Areias* (imperial): mar de dunas e o planalto imperial (cânion de terracota cortado pela
  Garganta do Sol).
- *Selva e Arquipélago* (ilhéu): selva com mangue na costa e 26 ilhas.
Istmos ligam o núcleo ao norte, ao império, à selva e às terras mortas (dá para ir a pé). Doze biomas
novos (índices 8 a 19). O núcleo saiu igual ao do W6 fora da costa dos istmos (ver WORLDGEN_NOTAS).

## W7: roteiro de teste

### Preparar

O datapack mudou (12 biomas novos) e o pacote foi para o **formato 4**: o mod do W6 recusa o pacote novo.
Já exportado no save `w4` do `run-server` (2026-11-25), com todas as regiões apagadas. Todos os pontos com o
`/tp` pronto estão em [W7_TELEPORTES.md](W7_TELEPORTES.md).

1. Recompile o mod (Java: `SkyModel` novo; `TerrainModel`, `MapTerrainDensity`, `CaveFluidsFeature`,
   `MapWaterFeature`, `RegionVectors`, `WorldData`, `WorldgenCommands` mudaram; `src/worldgen/resources/`
   já está escrito).
2. Ligue o servidor e rode `/oldstories wg check`.
3. Para ver as terras novas, voe ou use `/tp`; espectador ajuda no abismo (`/gamemode spectator`). Cair
   no abismo mata (é o vazio).

### Onde olhar

| O quê | Onde |
|---|---|
| Istmo do norte (núcleo → Norte Gelado pela mata velha) | (-2600, 74, -7400) |
| Espinha Branca (geleira e picos) | (-5500, 221, -11800) |
| Fiorde do Lobo (mar entrando entre paredes) | (-8700, 63, -14600) |
| Borda do abismo vista das Planícies do Vazio | (10200, 101, -11200), olhando para leste |
| Ilha-mãe (a maior ilha voadora) | (12600, 218, -10900) |
| Vulcão Rei e o lago de lava da cratera | (11600, 205, -1000) |
| Istmo de Cinza (núcleo → Terras Mortas) | (7800, 70, 1400) |
| Istmo do império e o mar de dunas | (-8000, 74, -1900) → (-11000, 92, -3000) |
| Garganta do Sol (fundo do cânion; o planalto em volta está em y 112) | (-12000, 73, 2700) |
| Istmo da selva e a selva | (-5400, 69, 7500) → (-3000, 86, 10500) |
| Arquipélago | sul do mapa, z de 12 500 a 15 800 |

`python -m osw preview world` abre o mapa todo; o visualizador ganhou as camadas "Ilhas voadoras" e
"Terras e culturas" (nome, cultura e fronteira de cada terra).

### Checklist

- [ ] `/oldstories wg check` responde **0 diferentes** (altura, bioma, vão e ilhas).
- [ ] O núcleo continua como no W6 (lugares, estradas, Forja Funda, Covil da Mesa, mata velha).
- [ ] Os quatro istmos dão passagem a pé, sem buraco nem degrau estranho na emenda com o núcleo.
- [ ] Cada terra tem cara própria: neve e gelo no norte (neve caindo e camada de neve no chão), areia e
      terracota no império, selva densa com mangue na costa, cinza e basalto nas terras mortas, grama
      pálida e céu lilás nas planícies do vazio.
- [ ] Abismo: parede vertical até o fundo, sem água dentro, sem bedrock, sem cachoeira caindo nele; a borda
      não vaza mar.
- [ ] Ilhas voadoras: inteiras (sem fatias faltando na borda de chunk), grama e cerejeiras em cima, fundo
      em ponta, nenhuma encostando no chão; o chão embaixo das ilhas da borda continua com grama.
- [ ] Lagos de lava nas três crateras (não escorrem pela encosta).
- [ ] Tempo de geração aceitável nas Terras Mortas, no abismo e no meio das ilhas (o abismo seca 128
      blocos de água por coluna).
- [ ] Pré-geração do núcleo (opcional, ver "Escala" abaixo): anote o tempo e o tamanho do save.

## W6: roteiro de teste

### Preparar

O datapack mudou (bioma `floresta_gigante` e as árvores dele). O pacote continua no formato 3, mas o
`biomes.json` mudou, e por isso **todas** as regiões precisam regenerar.

1. Recompile o mod (`src/worldgen/resources/` já está escrito).
2. Com o servidor **desligado**: `cd worldgen; python -m osw export --world ../run-server/<mundo>` e depois
   `python -m osw regen --world ../run-server/<mundo> --all` (o `export` acrescenta o bioma novo ao
   `level.dat`).
3. Espectador ajuda a ver a dungeon por fora (`/gamemode spectator`).

### Onde olhar

| O quê | Onde |
|---|---|
| Areia Rubra (cidade do deserto, guilda com cúpula, muralha de adobe), com o penhasco da mesa a oeste | (-3150, 77, -400) |
| Boca do Covil da Mesa (pórtico de arenito; a escada desce 25 degraus para oeste) | (-3470, 77, -400) |
| Sala do chefe do Covil (piso y 52) | (-3563, 52, -452) |
| Raiz Funda (vila em palafitas na mata velha) | (-4450, 73, -4950) |
| Mata velha (floresta gigante): qualquer ponto no noroeste | ex.: (-5500, -5000), (-3000, -5800) |
| Estrada de arenito Areia Rubra → Rua de Teste (3,2 km) | sai do portão leste (-3072, -400) |
| Estrada Raiz Funda → Areia Rubra (4,7 km, atravessa a mata e passa pelo pé da mesa) | sai do portão sul (-4450, -4888) |
| Trecho que costeia o rio (a ponte que piscava) | (-910, 77, 305) |

`python -m osw preview dungeon covil_da_mesa`, `preview place areia_rubra` e `preview place raiz_funda`
mostram as plantas; o visualizador tem as camadas "Árvores gigantes" e "Dungeons".

### Checklist

- [ ] `/oldstories wg check` responde **0 diferentes** (altura, bioma e vão).
- [ ] As três culturas parecem de povos diferentes: Porto do Sul/Vila do Vale (costa), Areia Rubra
      (areia), Raiz Funda (bosque).
- [ ] Areia Rubra: terraços com platibanda, cúpula na guilda, toldos sobre as portas, janelas de grade,
      muralha de adobe com torres, ruas de arenito; NPCs nos lugares.
- [ ] Raiz Funda: casas em palafitas com escada até a porta (dá para subir andando), estacas até o chão,
      telhado íngreme de musgo, trepadeira, paliçada; nenhuma casa flutuando ou enterrada.
- [ ] Mata velha: árvores gigantes sem folha sumindo (folhas persistentes), raízes encostando no chão
      (sem vão embaixo nas encostas), nenhuma árvore em cima de estrada, rio ou dentro da vila.
- [ ] Covil da Mesa: escada da boca até o piso sem bloqueio, salas e corredores escavados (sem água, sem
      rocha atravessando, sem caverna natural furando a parede), luz nas salas e nos corredores, mobs nas
      salas, o capitão sozinho na sala do chefe; o deserto e a mesa em cima intactos.
- [ ] As duas estradas novas sem trecho quebrado; a ponte perto de (-910, 305) inteira, sem degrau.
- [ ] Tempo de geração na mata velha aceitável (cada árvore tem alguns milhares de blocos).

## W5: roteiro de teste

O roteiro do W4 (logo abaixo) continua valendo e pode ser feito no mesmo mundo.

### Preparar

O datapack mudou (densidade com o vão, regra de superfície, ardósia, minérios saíram dos biomas, duas
features novas) e o pacote foi para o formato 3 (o mod recusa o pacote antigo).

1. Recompile o mod (`src/worldgen/resources/` já está escrito).
2. Com o servidor **desligado**: `cd worldgen; python -m osw export --world ../run-server/<mundo>` e depois
   `python -m osw regen --world ../run-server/<mundo> --all`. Mundo novo não é obrigatório (os biomas são
   os mesmos), mas um save do W4 precisa do `regen --all`.
3. Para ver por dentro da rocha: `/gamemode spectator` (o mapa é indestrutível, não dá para cavar).

### Onde olhar

| O quê | Onde |
|---|---|
| Boca do túnel, na encosta leste da estrada do passo (subindo de Pouso da Serra para o norte) | (4154, 101, -3160) |
| Túnel até a cidade: 524 blocos para leste, plano, lanterna no chão a cada 14 | de (4154, -3160) a (4678, -3160) |
| Portão oeste da Forja Funda | (4678, 100, -3160) |
| Forja Funda (centro, praça com poço) e o Salão da Forja (raios 96 × 38 × 82, piso y 100) | (4740, 100, -3160) |
| A montanha em cima da cidade (superfície intacta, com árvores) | (4740, ~200, -3160) |
| Cachoeira da garganta norte (poço em 124, cai até 105) | (4355, -4659) |
| Cachoeira do sul dos Dentes de Ferro (130 → 110) | (5274, -1002) |
| Cachoeira do noroeste dos Dentes de Ferro (140 → 121) | (1435, -5387) |
| Cavernas naturais fortes (Dentes de Ferro), médias (Serra Velha, Mesa Vermelha) | camada "Cavernas naturais" do visualizador |

`python -m osw preview place forja_funda` desenha a planta da cidade com a altura do teto de fundo.

### Checklist

- [ ] `/oldstories wg check` responde **0 diferentes** em altura, bioma e vão.
- [ ] Da estrada do passo dá para ver e entrar na boca do túnel sem degrau (a junção fica no y da estrada).
- [ ] O túnel inteiro: piso pavimentado, 6 blocos de altura no meio, parede de 3 nos lados, lanternas, sem
      água, sem lava, sem buraco para caverna natural.
- [ ] Na Forja Funda: ruas pavimentadas com lanterna, construções inteiras (nenhuma atravessa o teto),
      lanternas penduradas no teto, ferreiros e taverneiro nos lugares, `/oldstories wg onde` mostra a
      câmara e a região da cidade vale só dentro do salão.
- [ ] Em cima da montanha (sobre a cidade e sobre o túnel): superfície normal, com árvores, sem faixa careca.
- [ ] As três cachoeiras: a água cai do poço de cima na garganta e segue pelo rio; nada transborda pela
      encosta.
- [ ] Em espectador dentro dos Dentes de Ferro: cavernas secas (inclusive abaixo do nível do mar), lava só
      abaixo de y -48, chão de caverna de pedra (sem grama), ardósia abaixo de y 8.
- [ ] Minérios: muito ferro nos Dentes de Ferro (até lá em cima), ouro na Mesa Vermelha, cobre em veio
      grande na Serra Velha; `/oldstories wg onde` mostra a província.
- [ ] Tempo de geração ao andar pela montanha aceitável (o vão é avaliado bloco a bloco onde há caverna).

## W4: roteiro de teste

### Preparar

O datapack mudou desde o W0 (os biomas `w0_*` saíram, entraram os 7 do continente), então **precisa de
mundo novo**; o save `w0` não serve mais.

1. Em `run-server/server.properties`, troque `level-name` por um nome novo (ex.: `w4`).
2. Recompile o mod (`src/worldgen/resources/` já está escrito; se mudar o design de biomas, rode
   `python -m osw datapack` antes).
3. Com o servidor **desligado**, exporte o pacote antes de ligar pela primeira vez:
   ```powershell
   cd worldgen; python -m osw export --world ../run-server/w4
   ```
4. Suba o servidor e entre. Para iterar depois: `export` de novo, `regen --world ../run-server/w4`, sobe.

Singleplayer também serve: crie o mundo, saia, rode `export` para `run/saves/<nome>`, depois
`python -m osw regen --world run/saves/<nome> --all` e entre de novo.

### Onde olhar

| O quê | Onde |
|---|---|
| Porto do Sul (cidade murada com porto, 119 construções) | (800, 6400) |
| Estrada real Porto do Sul → Vila do Vale (5,6 mil blocos, classe `real`, piso de pedra com lanternas) | de (800, 6253) a (2400, 1291) |
| Pousada da Meia-Légua (4 construções) e os dois ramos curtos que a ligam à estrada real | (1397, 3748); junções em (1332, 3823) e (1382, 3619) |
| Vila do Vale (sem muralha, 76 construções) | (2400, 1200) |
| Rua de Teste do W2 e a trilha que sai dela | (0, 0) |
| Duas pontes no caminho para a serra (níveis 72 e 75) | (3080, -39) e (3078, -78) |
| Pouso da Serra, na boca sul do Passo do Corvo | (3100, -2300) |
| Passo do Corvo: a estrada atravessa a cordilheira pelo vale (ponto mais alto y 111, picos ao lado passam de 180) | (4281, -3460) |
| Forte do Corvo, boca norte, com muralha baixa e 9 construções | (5560, -4480) |
| Deserto no planalto (Mesa Vermelha) | x < -3500, z entre -2800 e 1300 |

Para se situar antes de entrar: abra `worldgen/out/viewer/index.html` no navegador (camadas de bioma,
relevo, água, estradas, peças, regiões e zonas; clicar mostra os ids).

### Checklist

- [ ] `/oldstories wg check` responde **0 diferentes** (Python e Java calculam a mesma altura e o mesmo bioma).
- [ ] Viagem Porto do Sul → Vila do Vale pela estrada real inteira, sem trecho quebrado: sem degrau de 2
      blocos, sem buraco, sem árvore em cima, sem a estrada entrando na água.
- [ ] As duas junções da Pousada da Meia-Légua emendam na estrada real sem degrau e sem piso duplicado.
- [ ] As duas pontes têm guarda-corpo, pilares até o fundo e o rio passa por baixo.
- [ ] Vila do Vale → Pouso da Serra → Forte do Corvo: a estrada atravessa o Passo do Corvo e não tenta
      subir os Dentes de Ferro; a subida é constante e dá para andar sem pular.
- [ ] Onde o perfil cai na metade de um degrau, a estrada de pedra usa laje (sem escadinha de bloco inteiro).
- [ ] Postes com lanterna na estrada real a cada 48 blocos; nada de poste dentro da cidade.
- [ ] Cada lugar: o portão encosta na estrada (sem faixa de grama entre o portão e o piso).
- [ ] Forte do Corvo tem muralha fechada, torres e vão nos portões.
- [ ] `/oldstories wg onde` em cima da estrada mostra a estrada e o trecho; em cima de uma casa, o lote e a peça.
- [ ] Nada vanilla: sem vila, sem estrutura, sem mob nascendo na geração, só os 7 biomas do continente.
- [ ] Luz correta, nenhum chunk escuro, inclusive embaixo das pontes e dentro das casas.
- [ ] Regenerar: pare o servidor, mude algo no design, rode `python -m osw diff --world <save>` (confere o
      que vai mudar), depois `export` e `regen`. Só as regiões listadas mudam e encaixam nas vizinhas.
- [ ] O `export` diz "DataVersion do save confere".

## Escala (medido no W7)

| | 16 384 (W6) | 32 768 (W7) |
|---|---|---|
| Montar o mundo (`validate`) | 2 min 18 s | 3 min 10 s a 3 min 25 s |
| Escrever o pacote | - | 8,5 s |
| Pacote no save | 13 MB | 34 MB (raster 24, vetores 6, templates 1,8) |
| Regiões (.mca) | 1 024 | 4 096 |
| Peças / templates | ~11 100 / ~580 | 11 461 / 583 (as terras novas não têm peças) |

Disco do jogo: o save de teste tem 4,2 KB por chunk (região + entidades + POI, medido no `w4`). Projeção:
núcleo de 16 384 pré-gerado ~1 milhão de chunks, **~4 a 8 GB**; o mapa inteiro de 32 768, ~4,2 milhões de
chunks, **~18 a 35 GB** (as cidades e a mata velha pesam mais que o campo). Disco só cresce onde alguém
foi; pré-gerar é opcional.

Pré-geração do núcleo (quando quiser medir): instale o Chunky para NeoForge 1.21.1 no `run-server/mods` e,
no console do servidor: `chunky world minecraft:overworld`, `chunky center 0 0`, `chunky radius 8192`,
`chunky start`. Anote o tempo total e o tamanho de `region/` no fim.

Em Python, quase todo o tempo é de lugares e estradas (A* ~80 s, só no núcleo) e da mata velha (~50 s); o
terreno do mapa inteiro (raster, erosão, biomas) leva ~70 s. Um mapa de 100 mil (12 × 12 supertiles) deve
ficar em ~10 a 15 min só de terreno, com memória de alguns GB nos rasters em float: dá, mas ali vale
montar o raster por supertile em vez de inteiro.

## Limitações conhecidas

- O túnel é reto (do portão da cidade até a boca, ou por baixo de uma corcova); não faz curva dentro da
  montanha. Boca sem pórtico decorado.
- O A* em si não cava: o túnel vem depois do traçado (atalho por baixo de corcova, opcional por ligação).
- Cavernas naturais só pelo ruído; não há salões nem rios subterrâneos desenhados, e a câmara não tem
  estalactite (só o relevo do teto).
- Dungeon num nível só, salas retangulares, corredores retos entre salas vizinhas (sem porta, armadilha,
  baú com loot nem segredo). A boca não tem trilha até a estrada (o validador chamaria de ponta solta).
- Árvore gigante não nasce em encosta (desnível acima de 6 em volta do tronco) e as raízes não seguem o
  terreno (descem até 4 abaixo do chão do pé mais baixo).
- Cachoeira só na nascente dos rios da drenagem, e a borda da queda é a do terreno (não há penhasco
  esculpido de propósito).
- Ponte só sobre rio: sobre lago e sobre o mar o A* desvia.
- Serpentina de verdade (zigue-zague na encosta) não é feita de propósito: o A* evita a subida e o perfil
  limita a inclinação, o que no continente de teste bastou (corte e aterro ficam abaixo de 2 blocos).
- Cidade inteira num nível só: em terreno acidentado vira plataforma com talude (terraços não foram feitos).
- Interior das construções é simples e não há espelhamento de variantes.
- Qualquer terreno abaixo do nível do mar no interior vira água.
- Terras novas do W7 só com terreno e biomas: nenhum lugar, estrada ou dungeon fora do núcleo, e as
  culturas novas (nortenho, vazio, celeste, cinza, ilhéu) ainda não têm estilo de construção.
- Ilha voadora sem lugar, estrada, cachoeira ou caverna; a vegetação é a do bioma da coluna, e a troca de
  topo por pedra em encosta olha o chão lá embaixo, não a ilha.
- Rio que chegaria ao abismo termina antes da borda (não há cachoeira caindo no vazio).
- Fronteira de terra é polígono reto; onde passa por terra (istmos), a troca de bioma é uma linha com o
  deslocamento do `warp`.

## Próximo

O W7 era o último milestone do plano. Depois do gate dele (você atravessa o núcleo de ponta a ponta e ele
parece um mundo; as terras novas têm cara própria), o caminho segue por conteúdo, não por motor:

1. Decidir o mundo final (tamanho, quais terras ficam, onde fica o núcleo). Este de 32 768 é teste.
2. Estilos de construção das culturas novas (nortenho, cinza, ilhéu, celeste, vazio) e um lugar de cada
   para testar, como o W6 fez com areia e bosque.
3. Estradas e pontos de interesse fora do núcleo (o A* serve; ponte sobre o mar não existe).
4. Se o mapa final passar de ~50 mil: montar o raster por supertile (ver "Escala").

Regras que não mudam: o Python decide e o Java só aplica; toda mudança em `heightmodel.py`, `cavemodel.py`
ou `skymodel.py` é repetida em `TerrainModel.java`, `CaveModel.java` ou `SkyModel.java`, e os golden
conferem; regra de bioma nova leva `salt`; terra nova leva cota de rios própria; o agente roda os testes
Python, o usuário compila e testa no jogo.
