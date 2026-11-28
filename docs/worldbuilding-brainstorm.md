# Worldbuilding: plano de implementação

Status: v3. **W0 implementado, aguardando teste no jogo** (roteiro e formato em [WORLDGEN.md](WORLDGEN.md)).

Os milestones desta ferramenta usam o prefixo **W** (W0, W1…) para não confundir com os milestones do mod (M0…M9).

---

## 0. Respostas curtas

**O tamanho muda a arquitetura?** Só se o mundo for escrito bloco a bloco pela ferramenta. Com a arquitetura abaixo, o mesmo motor serve para 10 mil ou 100 mil de lado. O tamanho passa a ser uma questão de conteúdo e de disco, não de código.

**100 mil de lado é impraticável?** Não, desde que o mundo não seja "assado" inteiro em Python. A ferramenta gera **dados** pequenos (mapas, listas de construções). O jogo transforma esses dados em blocos, sempre do mesmo jeito. Exportar o mundo inteiro leva minutos, não dias.

**Amulet:** não é usado. Ninguém escreve chunks fora do jogo.

**WorldPainter:** não é usado. O macro é descrito em texto (formas em YAML) e vira imagem pela ferramenta. Se um dia você quiser pintar à mão, qualquer editor de imagem serve para as camadas.

**Repositório:** pasta `worldgen/` neste repositório, fora do jar do mod.

---

## 1. Escala: a conta

| | 20 mil de lado | 100 mil de lado |
|---|---|---|
| Área | 400 km² | 10.000 km² |
| Atravessar andando (~4,3 blocos/s) | ~1h20 | ~6h30 |
| Atravessar a cavalo (~10 blocos/s) | ~35 min | ~2h45 |
| Chunks | ~1,6 milhão | ~39 milhões |
| Disco se gerar tudo (estimativa) | ~8 a 15 GB | ~200 a 400 GB |
| Pré-geração completa (estimativa) | ~1 a 3 h | ~1 a 3 dias |

Os números de disco e tempo são estimativas. O W0 mede de verdade.

**O que isso significa:**
- O servidor só carrega os chunks perto dos jogadores. Tamanho do mundo não pesa em desempenho durante o jogo.
- Disco só cresce onde alguém já foi. Pré-gerar tudo é opcional: o mundo sai igual gerado agora ou daqui a um ano, porque é determinístico.
- Como o mapa é indestrutível (M9), **qualquer região pode ser regenerada a qualquer momento** sem perder nada de jogador. Isso é o que torna a iteração barata.

**Densidade: minha opinião.** Mundo maior não é mundo mais denso. Densidade é conteúdo por área. Para ter "algo interessante a cada 2 ou 3 minutos de caminhada" em 100 mil de lado, são uns **20 a 40 mil pontos de interesse** e **mil ou mais povoados**. O motor gera os blocos disso. O gargalo real vai ser o resto: quests, NPCs, diálogos, mobs e zonas para tudo isso.

Recomendação:
- Construir o motor para 100 mil desde o primeiro dia. Isso não custa quase nada a mais.
- Lançar em **anéis**: um núcleo denso (ex.: 16 mil de lado) aberto para os jogadores, e o resto já existindo como terreno, atrás de uma fronteira (borda do mundo, cordilheira, mar).
- Cada expansão é dado novo mais regenerar as regiões afetadas.

---

## 2. Princípio central

> **O que importa é dado explícito. O grão é regra determinística.**

- **Dado explícito** (decidido na ferramenta, revisado, versionado): continentes, altura macro, biomas, rios, lagos, estradas, cidades, lotes, construções, dungeons, marcos, câmaras de caverna, NPCs fixos.
- **Regra determinística** (aplicada no jogo, sempre igual para a mesma seed): rugosidade fina do terreno, grama, flores, pedras soltas, árvores comuns, minérios.

"Fixo" quer dizer: **mesmos dados + mesma versão do mod = mesmo mundo, bloco por bloco.** Nada é aleatório entre execuções.

Regra para quem implementa: **o Java nunca toma decisão de design.** Ele lê dados e aplica. Se uma escolha estética está sendo feita no Java, ela está no lugar errado.

---

## 3. Visão geral

```
 você (fala)                         você (joga e comenta)
     │                                      ▲
     ▼                                      │
 design/  (YAML, versionado no git)         │
     │                                      │
     ▼                                      │
 worldgen/ (Python)                         │
  ├─ gera terreno macro, biomas, água       │
  ├─ gera cidades, lotes, construções       │
  ├─ valida                                 │
  ├─ renderiza imagens de revisão ──► você aprova
  └─ exporta o pacote de mundo              │
     │                                      │
     ▼                                      │
 <mundo>/oldstories/worldgen/  (dados)      │
     │                                      │
     ▼                                      │
 mod Old Stories (Java, no servidor)        │
  └─ gerador de chunks lê os dados ─────────┘
```

O pacote de mundo fica dentro da pasta do save, ao lado de `oldstories/regions/` e `oldstories/spawn_zones/`, que o mod já usa. Só o servidor precisa dele.

---

## 4. Contrato: o pacote de mundo

É a única coisa que Python e Java compartilham. Tem versão própria (`format_version`) e é documentado aqui.

### 4.1 Unidades
- **Região:** 512×512 blocos, exatamente um arquivo `.mca` do Minecraft. É a unidade de exportação e de regeneração.
- **Supertile:** 8192×8192 blocos (16×16 regiões), unidade dos rasters.
- Coordenadas sempre em blocos do mundo. Mundo centrado em (0, 0).

### 4.2 Arquivos

```
<mundo>/oldstories/worldgen/
  world.json                 tamanho, nível do mar, seed, format_version, data_version
  biomes.json                índice (0..255) → id do bioma
  raster/
    height/<sx>_<sz>.png     altura macro, 16 bits, 1 pixel = 16 blocos
    biome/<sx>_<sz>.png      índice de bioma, 8 bits, 1 pixel = 16 blocos
    cave/<sx>_<sz>.png       intensidade de caverna, 8 bits, 1 pixel = 16 blocos
  patch/<id>.png             altura em resolução de bloco, só onde precisa (cidades)
  patch/<id>.json            limites e mistura do patch
  vector/<rx>_<rz>.json      por região: estradas, rios, lagos, câmaras, peças, NPCs
  templates/<estilo>/<arquétipo>/<hash>.nbt
  manifest.json              hash de cada região (para saber o que mudou)
```

### 4.3 Conteúdo de `vector/<rx>_<rz>.json`

```json
{
  "roads":  [{"id": "estrada_real_03", "class": "real", "width": 5, "style": "pedra_costa",
              "points": [[x, y, z], ...]}],
  "rivers": [{"id": "rio_claro", "width": 9, "depth": 3, "points": [[x, nivel, z], ...]}],
  "lakes":  [{"id": "lago_norte", "level": 72, "polygon": [[x, z], ...]}],
  "chambers": [{"id": "salao_anao", "center": [x, y, z], "radius": [60, 25, 45], "floor": 40}],
  "pieces": [{"id": "porto_sul/lote_14", "template": "costa/ferraria/a81f",
              "pos": [x, y, z], "rotation": 90, "mirror": false}],
  "npcs":   [{"npc": "oldstories:merchant", "pos": [x, y, z], "piece": "porto_sul/lote_07"}],
  "reserved": [[x0, z0, x1, z1], ...]
}
```

Cada item aparece na região onde está. Um item que cruza a borda aparece nas duas, com o mesmo `id`.

### 4.4 Por que essa divisão
- **Rasters grossos** (1 px = 16 blocos): um mapa de 100 mil cabe em ~80 MB de altura e ~40 MB de bioma. Pequeno.
- **Vetores** para estradas, rios e câmaras: um rio de 20 km são poucos KB, não um raster gigante. O Java calcula a distância até a linha e esculpe.
- **Patches** só em cidades, onde o terreno precisa ser plano ou em terraços exatos.
- **Templates** `.nbt` no formato de estrutura do Minecraft, que o jogo já sabe ler.

---

## 5. Ferramenta Python (`worldgen/`)

### 5.1 Estrutura

```
worldgen/
  pyproject.toml
  README.md                      como rodar, em português
  design/                        FONTE DA VERDADE (git)
    world.yaml                   tamanho, seed, nível do mar
    terrain/*.yaml               continentes, cordilheiras, planaltos
    biomes/*.yaml                definição e regiões de cada bioma
    water/*.yaml                 rios e lagos desenhados à mão (opcional)
    places/*.yaml                cidades, vilas, dungeons, marcos
    roads.yaml                   quais lugares se ligam e com que classe de estrada
    styles/*.yaml                estilo de cada cultura
    archetypes/*.yaml            programa de cada tipo de construção
    locked/*.nbt                 construções feitas à mão (nunca alteradas)
    kit/blocks.json              manifesto do kit de blocos
  osw/                           código
    core/      seeds, geometria, tiles, ids
    kit/       manifesto, paleta, papéis de bloco
    terrain/   rasterização, erosão, rios derivados
    biomes/    mapa de biomas, bordas orgânicas, JSONs de bioma para o datapack
    water/     rios, lagos, cachoeiras
    roads/     custo, A*, pontes, degraus
    settle/    cidades: contorno, ruas, lotes, cotas
    build/     gerador de construções, solver de formas de bloco
    export/    pacote de mundo, .nbt, regiões e zonas do mod
    preview/   mapa do mundo, planta de cidade, folha isométrica, visualizador HTML
    validate/  todas as checagens
  tests/
  out/                           saídas (fora do git)
```

### 5.2 Comandos

```
osw validate                         checa tudo, falha com mensagem em português
osw preview world                    out/preview/world.png + visualizador HTML
osw preview place porto_sul          planta da cidade vista de cima
osw preview building costa/ferraria  folha com 20 variantes
osw export --world <pasta do save>   escreve o pacote e lista as regiões que mudaram
osw regen  --world <pasta do save>   apaga só as regiões que mudaram (servidor desligado)
osw diff                             o que muda desde o último export
```

### 5.3 Determinismo
- Toda aleatoriedade vem de `seed(world_seed, id_do_objeto)` com hash estável (blake2b). Nunca `random` global, nunca `hash()` do Python.
- Mudar uma cidade não muda nenhuma outra, porque cada uma tem sua seed derivada do próprio ID.
- Teste automático: exportar duas vezes produz arquivos idênticos byte a byte.

### 5.4 Python e Java iguais
O Java interpola os rasters e aplica um ruído fino. A prévia em Python precisa bater com o jogo no macro. Por isso:
- Interpolação e ruído especificados neste documento (Catmull-Rom para altura, OpenSimplex2 com parâmetros fixos para o detalhe).
- A ferramenta exporta `golden.json` com valores esperados em pontos de teste. O mod tem um comando de debug que confere esses pontos.

---

## 6. Camadas de design

### 6.1 Terreno macro
Você descreve, o agente escreve formas em YAML:

```yaml
- type: continent
  id: terra_central
  polygon: [[-30000, -20000], [25000, -24000], [32000, 18000], [-28000, 22000]]
  coast: rugged
- type: range
  id: dentes_de_ferro
  line: [[-5000, -12000], [4000, -2000], [9000, 6000]]
  width: 3000
  peak: 300
  character: jagged
- type: plateau
  id: mesa_vermelha
  polygon: [...]
  height: 140
  cliffs: true
```

A ferramenta rasteriza, soma ruído de baixa frequência, aplica erosão hidráulica simples na resolução de 16 blocos e calcula onde a água correria. Rios podem ser derivados da drenagem ou desenhados à mão.

### 6.2 Biomas
Cada bioma é um YAML: id estável, blocos de superfície, vegetação, cor no mapa, cultura padrão, faixa de altura onde faz sentido. Regiões de bioma são polígonos ou regras ("acima de 220 vira pico nevado"). A ferramenta gera:
- o raster de biomas, com bordas orgânicas;
- os JSONs de bioma e as regras de superfície para o datapack do mod.

### 6.3 Água
- **Mar:** nível do mar global.
- **Lagos:** polígono + nível.
- **Rios:** linha com nível descendo de montante para jusante.
- **Cachoeira:** onde o nível do rio cai mais de 2 blocos, o rio vira degrau. A ferramenta marca e o jogo coloca a fonte na borda.

Os aquíferos aleatórios do vanilla ficam desligados. Toda água interior é dado.

### 6.4 Cavernas
- Raster de intensidade diz onde há cavernas naturais. O jogo aplica ruído 3D só nesses lugares.
- **Câmaras** são dados explícitos: elipsoide com piso plano. Uma cidade em caverna é uma câmara mais um assentamento cujo terreno é o piso dela.

### 6.5 Estradas
- Grafo de `roads.yaml`: quais lugares se ligam e com que classe (estrada real, caminho, trilha).
- A* sobre um custo que pune inclinação, água e biomas difíceis. Curvas suavizadas.
- Perfil de altura com inclinação máxima por classe. Onde não dá: serpentina, degraus ou ponte.
- Saída: polilinha 3D com largura e estilo. O jogo esculpe o terreno ao longo dela e pavimenta.
- Extras posteriores: marcos de distância, placas em bifurcações, postos de parada a cada N blocos.

### 6.6 Assentamentos
Para cada lugar em `places/*.yaml`:

```yaml
id: porto_sul
kind: town              # hamlet | village | town | city | capital
culture: costa
pos: [12400, 18200]
size: 260
walls: low_stone
features: [harbor, plaza]
must_have: [guild_hall, smithy, market, tavern, temple_flame]
```

Etapas (cada uma determinística):
1. **Sítio:** recorta o terreno e gera o patch com terraços onde precisa.
2. **Contorno:** polígono da cidade e da muralha. Portões onde as estradas chegam.
3. **Ruas:** principal entre portões, praça, secundárias por subdivisão de quarteirões.
4. **Lotes:** cada quarteirão dividido em lotes com frente para a rua.
5. **Programa:** cotas por tipo de lugar. Arquétipos públicos perto da praça, casas na periferia.
6. **Construções:** cada lote recebe uma instância que cabe nele, com a porta para a rua.
7. **NPCs:** cada arquétipo declara seus NPCs (ferraria → ferreiro).
8. **Dados do mod:** a ferramenta escreve a região da cidade em `<mundo>/oldstories/regions/wg_<id>.json` (tipo `oldstories:city`) e zonas de spawn em volta. Arquivos com prefixo `wg_` são da ferramenta. Os seus, feitos à mão, nunca são tocados.

### 6.7 Construções
**Estilo** (camada visual, por cultura):

```yaml
id: costa
roles:
  foundation: [minecraft:cobblestone, minecraft:mossy_cobblestone]
  wall:       [oldstories:cal_branca]
  frame:      [minecraft:stripped_spruce_log]
  roof:       [oldstories:telha_azul]
  floor:      [minecraft:spruce_planks]
  accent:     [minecraft:blue_wool]
roof: {shapes: [gable, hip], pitch: [0.5, 1.0], overhang: 1}
storey_height: [4, 5]
window: [cruz, estreita, dupla]
weathering: 0.12
```

**Arquétipo** (camada funcional):

```yaml
id: smithy
footprint: {width: [7, 11], depth: [7, 10]}
storeys: [1, 2]
rooms: [forja, loja]
required_props: [furnace, anvil, chimney, grindstone]
open_side: true
npcs: [oldstories:blacksmith]
```

**Gerador**, em passos, sobre uma grade 3D:
1. Footprint dentro do lote.
2. Fundação acompanhando o terreno.
3. Paredes e estrutura (vigas nos cantos e entre andares).
4. Aberturas: porta voltada para a rua, janelas em ritmo regular.
5. Telhado: duas águas, quatro águas ou meia-água, com escadas e lajes nas orientações certas.
6. Chaminé, varanda, anexo, conforme o arquétipo.
7. Interior funcional: os props obrigatórios em posições que fazem sentido.
8. Detalhe e desgaste: trocar parte dos blocos por variantes (rachado, musgoso), floreira, lanterna.
9. **Solver de formas:** calcula estados que o jogo não recalcula na geração (cantos de escada, conexão de cerca, vidro e muro).

A variação vem dos parâmetros, módulos e desgaste. A coesão vem do estilo e do arquétipo compartilhados. Instâncias são deduplicadas por hash: se duas saem iguais, viram um arquivo só.

**Construções à mão:** você ou alguém faz no jogo, salva com bloco de estrutura e coloca em `design/locked/`. A ferramenta só posiciona e nunca altera.

### 6.8 Kit de blocos (contrato com a pipeline de blocos)
`design/kit/blocks.json`:

```json
{"id": "oldstories:telha_azul",
 "shapes": ["block", "stairs", "slab"],
 "roles": ["roof"],
 "color": "o",
 "tags": ["costa", "ceramica"]}
```

- `id` nunca muda depois de publicado. Se precisar renomear, o mod registra um alias.
- `color` é uma chave de `art/palette.json`, usada nas prévias e na validação.
- Enquanto a pipeline de blocos não existe, o kit só tem blocos vanilla e alguns blocos provisórios. Trocar depois é editar o estilo.

---

## 7. Mod (Java)

Componentes novos, todos em `com.oldstories.worldgen`:

| Componente | O que faz |
|---|---|
| `WorldData` | Lê o pacote, guarda supertiles e regiões em cache (LRU) |
| `MapBiomeSource` | Bioma de cada posição a partir do raster |
| `MapTerrainDensity` | Função de densidade: altura do raster + patches + estradas + rios + câmaras + ruído fino |
| `MapWaterFeature` | Enche lagos e rios até o nível, coloca fontes de cachoeira |
| `RoadFeature` | Pavimenta as estradas no estilo da polilinha |
| `PlannedPiecesFeature` | Coloca os `.nbt` cortados no chunk atual e cria os NPCs |
| `NotReservedPlacement` | Impede árvore e pedra em cima de rua, lote ou rio |
| `WorldgenCommands` | `/oldstories wg onde` e `/oldstories wg mapa` |

**Base:** o gerador padrão do jogo (`NoiseBasedChunkGenerator`) com as nossas peças plugadas. O próprio jogo cuida de luz, fluxo de água, superfície por bioma e decoração. Os JSONs que plugam tudo (preset de mundo, configurações de ruído, dimensão, biomas) são gerados pela ferramenta e ficam no datapack do mod.

**Overworld substituído:** o preset `minecraft:normal` é sobrescrito para usar o nosso gerador. Mundo novo nasce Old Stories. Nether e End não existem.

**Peças sem limite de tamanho:** o sistema de estruturas do vanilla limita peças a ~128 blocos do centro. Como as alturas já vêm prontas, uma feature simples coloca cada `.nbt` recortado chunk a chunk. Cidades podem ter qualquer tamanho.

**`/oldstories wg onde`:** mostra lugar, lote e construção onde você está, com botão de copiar. É assim que o feedback chega: "`porto_sul/lote_14` está grande demais".

**`/oldstories wg mapa <raio>`:** renderiza uma vista de cima dos chunks gerados em `<mundo>/oldstories/renders/`. Serve para conferir o jogo contra a prévia sem screenshot.

---

## 8. Ciclo de trabalho

### 8.1 Revisão em níveis

| Nível | Você vê | Como |
|---|---|---|
| Mundo | biomas, relevo, cidades, estradas | visualizador HTML no navegador, com zoom e camadas |
| Cidade | muralha, ruas, lotes coloridos por arquétipo | 1 PNG |
| Construção | 20 variantes de um arquétipo num estilo | 1 PNG isométrico |
| Jogo | o mundo de verdade | você anda e comenta |

Regra: **você aprova famílias, não instâncias.** Aprovou a folha da ferraria da costa? Então as mil ferrarias da costa estão aprovadas. Se uma ficar feia, ela é travada, ajustada ou o estilo é corrigido.

O visualizador HTML é gerado pela ferramenta e aberto por você. Custa zero token. O agente lê os dados, não as imagens.

### 8.2 Uma iteração

1. Você: "cidade de pescadores na costa sul, muralha baixa, porto com três píeres".
2. Agente edita `design/places/porto_sul.yaml`, roda `osw validate` e `osw preview place porto_sul`.
3. Você olha a planta e aprova ou comenta.
4. Agente roda `osw export` e `osw regen` com o servidor desligado.
5. Você liga o servidor, vai lá, usa `/oldstories wg onde` e comenta.
6. Volta ao passo 2.

### 8.3 Regeneração
- `manifest.json` guarda um hash por região. `osw export` compara e lista as que mudaram.
- `osw regen` apaga os `.mca` dessas regiões em `region/`, `entities/` e `poi/`. O jogo gera de novo na próxima visita.
- Como o terreno vem de dados globais, a região nova encaixa nas vizinhas sem emenda.

---

## 9. Validador

`osw validate` roda antes de todo export e bloqueia se falhar:

- Todo bloco usado existe no kit ou no vanilla, com estados válidos.
- Toda cor de destaque está na paleta.
- IDs de bioma, lugar e bloco publicados não sumiram nem mudaram.
- Toda construção cabe no lote, não invade a rua e tem a porta voltada para uma rua.
- Todo lugar está ligado à rede de estradas.
- Estradas respeitam a inclinação máxima da classe.
- Rios só descem.
- Cotas de cada lugar atendidas.
- Nenhuma peça travada foi alterada.
- Export duas vezes dá o mesmo resultado.

---

## 10. Milestones

Divisão de trabalho em todos: o agente escreve Python e Java e roda os testes do Python. **Você compila o mod, roda o jogo e aprova**, como nos milestones do mod.

### W0: prova técnica (go/no-go)
**Objetivo:** provar o caminho inteiro numa área de 2048×2048 (16 regiões).

Python:
- Esqueleto de `worldgen/`, CLI, seeds, tiles, testes.
- Terreno de teste escrito à mão: colina, penhasco, lago elevado, rio com degrau (cachoeira).
- 2 biomas de teste, 1 estrada, 1 casa gerada como `.nbt`.
- Export do pacote e dos JSONs do datapack.

Java:
- Preset, dimensão, `MapBiomeSource`, `MapTerrainDensity` (só raster + estrada + rio).
- `MapWaterFeature`, `PlannedPiecesFeature`, `/oldstories wg onde`.

Verificações:
- [ ] Mundo novo nasce sem nada vanilla: sem vila, sem mob vanilla, sem bioma vanilla.
- [ ] Luz correta, nenhum chunk escuro.
- [ ] Lago no nível certo; cachoeira flui e não vaza.
- [ ] A casa aparece inteira, com escadas e cercas nas formas certas, cruzando a borda de chunk.
- [ ] A estrada corta e aterra o terreno sem buracos.
- [ ] `osw regen` numa região: ela volta igual e encaixa nas vizinhas.
- [ ] Medir chunks por segundo na geração e KB por chunk em disco. Projetar para 100 mil.
- [ ] Confirmar um pré-gerador para NeoForge 1.21.1 (Chunky, Chunksmith ou Chunk-Pregenerator).
- [ ] Pegar o `DataVersion` de um `.nbt` salvo pelo jogo e usar na ferramenta.

**Go:** tudo acima ok. **No-go:** voltar e revisar a camada que falhou antes de seguir.

### W1: terreno macro e mapa do mundo
- Formas em YAML (continente, cordilheira, planalto), rasterização, erosão, drenagem.
- Rios derivados e rios desenhados.
- Raster de biomas com bordas orgânicas, 4 a 6 biomas de teste.
- Visualizador HTML com camadas.
- `golden.json` e comando de conferência no mod.
- **Gate:** você aprova um continente de teste de 16 mil de lado no visualizador e anda por ele no jogo.

### W2: estilos e construções
- Kit de blocos v0, estilo `costa`, arquétipo casa.
- Gerador em 9 passos, solver de formas, deduplicação.
- Renderizador isométrico e folha de 20 variantes.
- **Gate 1:** você aprova a folha da casa.
- Depois: ferraria, taverna e guilda no mesmo estilo.
- **Gate 2:** as quatro famílias, mais uma rua de teste no jogo.

### W3: assentamentos
- Contorno, muralha, portões, ruas, lotes, cotas, patch de terreno.
- NPCs por arquétipo, regiões `wg_` e zonas de spawn para o mod.
- Planta da cidade em PNG.
- **Gate:** uma vila e uma cidade murada litorânea com porto, aprovadas na planta e no jogo, com NPCs nos lugares e a região de cidade funcionando.

### W4: estradas e região
- A* com custo, classes de estrada, serpentinas, pontes, degraus.
- 4 a 6 lugares ligados numa região de 8 mil de lado.
- `osw diff` e regeneração só do que mudou.
- **Gate:** viagem de uma cidade a outra pela estrada, sem trecho quebrado.

### W5: montanha e caverna
- Raster de cavernas, câmaras, minérios por faixa e região.
- Cidade dentro de câmara, entrada pela estrada, cachoeira saindo da montanha.
- **Gate:** você entra na montanha pela estrada e chega à cidade da caverna.

### W6: variedade
- Segundo e terceiro estilo (deserto, floresta gigante).
- Árvores gigantes custom como gerador próprio.
- Gerador de dungeons: grafo de salas, corredores, sala do chefe, ligado às zonas de spawn do mod.
- **Gate:** três regiões com culturas visivelmente diferentes.

### W7: escala
- Mapa completo de 100 mil desenhado no macro.
- Núcleo de lançamento (ex.: 16 mil) denso, resto como terreno atrás da fronteira.
- Medir export completo, pré-geração do núcleo, disco.
- **Gate:** você atravessa o núcleo de ponta a ponta e ele parece um mundo, não uma demo.

**Como ficou (2026-11-25):** o teste de escala foi feito com 32 768 de lado (pedido do usuário: ~30 mil;
o mundo final ainda não é este). O continente de 16 mil é o núcleo; em volta, seis terras só com terreno e
biomas, cultura marcada para o futuro: Norte Gelado, Planícies do Vazio (com um abismo até o fundo do
mundo), Ilhas Voadoras (em cima do abismo), Terras Mortas (vulcões com lava), Império das Areias e Selva e
Arquipélago. Abismo e ilhas voadoras pediram motor novo (pacote formato 4). Detalhes em
[WORLDGEN.md](WORLDGEN.md) e [WORLDGEN_NOTAS.md](WORLDGEN_NOTAS.md).

---

## 11. Riscos

| Risco | Impacto | Verificação |
|---|---|---|
| Geração no jogo lenta demais | Atraso ao explorar | Medir no W0; pré-gerar o núcleo |
| Prévia em Python diferente do jogo | Você aprova uma coisa e vê outra | `golden.json` no W1 |
| Formas de bloco erradas nos `.nbt` | Telhados e cercas quebrados | Casa de teste no W0, solver no W2 |
| Água vazando ou parada | Lagos e cachoeiras quebrados | Lago elevado e degrau no W0 |
| Casas repetitivas | Mundo sem vida | Folha de 20 variantes no W2 |
| Estilo bonito na prévia, feio no jogo | Retrabalho | Rua de teste no jogo no W2 |
| Mudança no mod altera regiões já geradas | Emenda visível entre regiões antigas e novas | Regenerar tudo após mudança de regra (barato, mapa indestrutível) |
| ID de bloco ou bioma renomeado | Save quebra | Validador + alias no mod |
| Conteúdo de gameplay não acompanha o mapa | Mundo grande e vazio | Lançar por anéis (seção 1) |

---

## 12. Decisões

**Tomadas neste plano:**
- Mundo materializado pelo jogo a partir de dados (Python decide, Java aplica).
- Amulet e WorldPainter fora.
- Ferramenta em `worldgen/` neste repositório.
- Motor para 100 mil de lado, conteúdo lançado em anéis.
- IDs de bloco, bioma e lugar estáveis para sempre.
- Arquivos do mod gerados pela ferramenta usam o prefixo `wg_`.

**Ainda suas** (nenhuma bloqueia o W0):
1. **Altura do mundo.** Vanilla vai até 320. Montanhas "extremas" podem pedir 448 ou mais, com custo de desempenho. Dá para mudar depois, regenerando.
2. **Viagem rápida.** Vai ter cavalo, teleporte entre cidades, barco? Isso muda a distância certa entre povoados.
3. **Tamanho do núcleo de lançamento.** Sugestão: 16 mil de lado.
