# Projeto Mesa: a lista de blocos da forja para a Campina

> Decisão do usuário de 2026-11-26. **Substitui os 6 lotes com subagentes** que estavam aqui antes. As fichas de
> cada bloco continuam em [`VITRINE_1_BLOCOS.md`](VITRINE_1_BLOCOS.md). A forja é a skill `/forja-item`. O plano
> geral está em [`MESA_PILOTO.md`](MESA_PILOTO.md).

## A regra

1. **Bloco cúbico de material fica com o vanilla.** Pedra, tábua, telha, chão, tronco, folha, capim e flor
   comum não são feitos na forja. Olhando o Wynncraft por dentro do jogo, os prédios são feitos de blocos
   vanilla com um pacote de textura por cima: o ID é o mesmo, só o desenho muda. A forja não ia bem nesses
   blocos: textura de 16×16 que se repete na parede inteira, vista de longe e ao lado do vanilla, é o caso
   mais difícil, e cada cubo novo ainda pede escada, laje e muro.
2. **A identidade de cada região vem da paleta vanilla agora e da retextura depois.** A retextura é um pacote
   de recursos sobre os IDs vanilla, como o do Wynncraft. Ela não muda nenhuma construção, então pode ser
   decidida no fim, com o mundo pronto. A licença não preocupa: no começo é um servidor entre amigos.
3. **A forja faz só blocos com forma ou de lore:** móvel, utensílio, ferramenta, letreiro, iluminação, planta
   de lore e ponto de coleta (minério). São os objetos que dão vida: a banqueta perto do balcão, as garrafas
   atrás do bar, o barril grande com torneira. É o que a forja já faz bem (o piso de qualidade
   `wooden_railing` e `wall_lantern` é desse tipo).
4. **O usuário faz um bloco por vez com `/forja-item`.** Sem lotes e sem subagentes em paralelo. Quando uma
   construção pede um objeto que não está aqui, ele entra na lista e ganha ficha.

## A paleta vanilla do Reino (no lugar dos cubos cortados)

Ponto de partida para as construções. A paleta original (calcário quente, reboco caiado, carvalho escuro,
terracota) continua valendo como intenção; esta tabela diz com que blocos chegar perto dela.

| Papel | Blocos |
|---|---|
| Fundação, muro de campo | `cobblestone`, `mossy_cobblestone`, `stone_bricks` (e rachado, com musgo), `andesite` |
| Cantaria (igreja, castelo, casa rica) | `stone_bricks`, `chiseled_stone_bricks`, `tuff_bricks`, `polished_tuff`, `mud_bricks` (mais quente) |
| Reboco | `town_plaster` ✔, `calcite`, `mushroom_stem`, `polished_diorite` |
| Madeira estrutural | `dark_oak_log`/`_wood`, `stripped_dark_oak_log`, `spruce_log`; `dark_log_beam` ✔ e `dark_log_pillar` ✔ |
| Tábua de piso e móvel | `oak_planks`, `spruce_planks` (escadas, lajes e alçapões fazem o detalhe) |
| Telhado comum (barro) | `brick_stairs`/`_slab`, `mud_brick_stairs`, `polished_granite_stairs` |
| Telhado rico ou sagrado (ardósia) | `deepslate_tile_stairs`/`_slab`, `cobbled_deepslate_stairs` |
| Telhado camponês (colmo) | `hay_block` com beiral de `spruce_stairs` ou `bamboo_mosaic_stairs` |
| Rua | `cobblestone`, `stone_bricks`, `andesite`, `gravel`, misturados |
| Caminho de terra | `dirt_path`, `coarse_dirt`, `packed_mud`, `rooted_dirt` |
| Janela | `glass_pane` com alçapão; `clear_glass` ✔, `stained_glass` ✔ |
| Cerca | `oak_fence`, `spruce_fence`; `wooden_railing` ✔ |
| Palafita e píer | `stripped_spruce_log`, `spruce_fence`, `spruce_planks` e lajes |
| Margem e leito | `mossy_cobblestone`, `andesite`, `gravel`, `mud`, `clay` |
| Ruína do Império | `tuff_bricks`, `chiseled_tuff`, `cracked_stone_bricks`, `polished_andesite` |
| Copas, campo | folhas de carvalho, carvalho escuro, bétula e azaleia; `short_grass`, `tall_grass`, `fern`, flores vanilla |

## O que saiu da lista (vira vanilla)

`kingdom_fieldstone`, `kingdom_ashlar`, `kingdom_ashlar_trim`, `kingdom_plank`, `kingdom_plank_worn`,
`kingdom_roof_tile`, `kingdom_slate_roof`, `kingdom_thatch`, `kingdom_window`, `kingdom_cobble_street`,
`kingdom_cobble_worn`, `kingdom_dirt_path`, `pier_deck`, `stilt_post`, `rail_fence`, `riverbank_stone`,
`riverbed_gravel`, `riverbank_mud`, `chapel_tiles`, `colossal_masonry`, `imperial_inscription`, as variantes
rachadas de `imperial_brick`, `kingdom_leaves`, `apple_leaves`, `willow_leaves`, os troncos, as flores do campo
comuns e `tall_meadow_grass`.

- O rascunho `art/forge/block/blocks/kingdom_roof_tile.py` e as fichas desses blocos em `art/forge/fichas/`
  ficam parados, sem uso.
- Os cubos que já estão instalados (`archipelago_plank`, `imperial_brick`, `stained_rock`, `white_sand` e os
  outros) continuam no mod, mas a vitrine não depende deles. A retextura decide se saem.
- `town_plaster`, `half_timber` e as vigas ficam: já existem, e enxaimel e viga não têm equivalente vanilla bom.

## Já existe (✔)

`smith_sign`, `mold_table`, `tavern_table`, `tavern_bench`, `bar_stool`, `bar_counter`, `barrel`, `wall_lantern` (agora também poste, teto e chão), `wooden_railing`,
`stained_glass`, `clear_glass`, `town_plaster`, `half_timber`, `dark_log_beam`, `dark_log_pillar`, `ivy`,
`field_herb`, `iron_outcrop`, `kingdom_anvil`.

## A lista, na ordem das construções do E2

As fichas estão em `VITRINE_1_BLOCOS.md`; os **novos** ainda não têm ficha e ganham uma na entrevista do
`/forja-item`. P3 e os "também" das fichas entram quando uma construção pedir.

### Taverna

| Bloco | O que é | Prio |
|---|---|---|
| `bar_counter` ✔ | balcão do bar, emenda em linha e dobra em L. Pronto 2026-11-28 (forma e instalação; falta compilar e testar no jogo): castanho escuro, frente de almofadas, barra de latão | P1 |
| `bar_stool` ✔ | banqueta alta encostada no balcão, assento redondo e apoio de pé. Pronta 2026-11-27 (forma e instalação; falta testar no jogo): `shape` que senta, 3 pernas, aro de ferro | P1 |
| `bottle_shelf` ✔ | prateleira de parede com garrafas verdes e âmbar de alturas diferentes. Pronta 2026-11-28 (instalada; falta testar no jogo): uma prateleira, garrafas de bebida, canecas penduradas de lado, 3 arranjos por posição | P1 |
| `ale_keg` (**novo**) | barril grande de cerveja atrás do bar, com torneira de latão e caneca embaixo; maior que o `barrel`. Pode pedir peça de 2 de altura ou 2×2 (tipo novo) ou ser montado com dois blocos: decidir na ficha | P1 |
| `cask` | barril deitado no berço, para empilhar em pirâmide | P2 |
| `table_setting` | o que fica sobre a mesa (jantar, só bebida, dados, restos) | P2 |
| `wheel_chandelier` | roda de carroça com velas, pendurada (luz) | P2 |
| `notice_board` | quadro de recados, sempre na taverna | P2 |

### Ferraria

| Bloco | O que é | Prio |
|---|---|---|
| `forge_hearth` ✔ | braseiro aceso (luz 12). Pronto 2026-11-28 (instalado; falta compilar e testar no jogo): leito baixo que emenda, com cratera, estados de calor (4) e carvão (3), labaredas, faíscas e fumaça | P1 |
| `forge_bellows` ✔ | fole, o objeto assinatura. Instalado 2026-11-28, respira (partes móveis); falta compilar e testar no jogo | P1 |
| `kingdom_anvil` ✔ | bigorna sobre toco cintado. Instalada 2026-11-28 (falta testar no jogo): chifre longo, cepo com raízes e dois aros, martelo encostado | P1 |
| `quench_barrel` | barril de têmpera com lâmina na água | P2 |
| `tool_rack` | ganchos de parede com tenaz, martelo, lima | P2 |
| `weapon_rack` | cavalete de armas, emenda em fileira | P2 |

### Toda a vila

| Bloco | O que é | Prio |
|---|---|---|
| letreiros de ofício | a família inteira, pendurados na fachada | P1 |
| `chimney_cap` | topo de chaminé | P2 |
| `kingdom_shutter` | persiana de janela | P2 |
| `window_flower_box` | floreira de janela | P2 |
| `street_lamp` | lampião de rua (2 de altura ou dois blocos) | P2 |
| `kingdom_door` | porta do Reino (tipo novo) | P2 |

### Sítio do fazendeiro

`scarecrow` (P2, 2 de altura), `water_trough`, `loose_hay`, `cart_wheel`, plantações (P2).

### Casa sobre a água

`reeds` (P1, planta da margem), `mooring_post`, `fishing_net`, `water_lily`, `pebbles` (P2).

### Vau: o essencial da várzea (2026-12-30)

Ficha do conjunto: [`art/forge/fichas/conjunto_vau.md`](../art/forge/fichas/conjunto_vau.md). Compilados e fotografados
no jogo em 2026-12-30; falta o veredito do usuário (`/function oldstories:teste/vau` monta o mostruário, num mundo de teste).

| Bloco | O que é |
|---|---|
| `hanging_pitcher` | nepente pendurada, 3 tamanhos, balança com o vento, luz âmbar |
| `ground_pitcher` | nepente de chão, 3 desenhos, até 2 blocos, luz âmbar |
| `willow_curtain` | cortina de salgueiro, ponta acesa em verde-água |
| `giant_lily_pad` | folha de nenúfar que emenda, com nervura acesa; pisa-se nela |
| `giant_lotus` | flor gigante em nove peças, com o miolo aceso em verde-água |
| `river_keepsake` | os achados: bota, sapato de criança, relógio, gaiola, remo, chave, boneca, chaleira |
| `willow_rope`, `willow_rope_line` | corda de salgueiro, em pé e esticada |

**A vegetação (segunda leva, 2026-12-30).** Ficha: [`conjunto_vau_vegetacao.md`](../art/forge/fichas/conjunto_vau_vegetacao.md);
mostruário `/function oldstories:teste/vau_vegetacao`.

| Bloco | O que é |
|---|---|
| `river_reed` | junco com taboa, 1 a 4 blocos, com o pé dentro da água |
| `blooming_lily` | nenúfar pequeno, 4 desenhos, põe-se sobre a água, flor acesa em verde-água |
| `hanging_root`, `hanging_moss` | raiz e musgo que pendem |
| `shelf_fungus` | cogumelo de tronco, 4 desenhos, beirada acesa |
| `giant_fiddlehead` | broto de samambaia em espiral, 3 desenhos, até 2 blocos |
| `healer_herb` | erva da curandeira, ponto de coleta; o loot é provisório, falta o item |

**Papéis para as obras** (`mesa/obra/kit.py`): `nepente`, `nepente_chao`, `achado`, `corda`, `corda_esticada`,
`cortina_salgueiro`, `folha_nenufar`, `nenufar_flor`, `flor_nenufar_gigante`, `junco`, `raiz`, `musgo_pendente`, `cogumelo_tronco`, `broto`,
`erva_curandeira`. O chão e as árvores da Várzea já os usam ([`MESA_TERRENO.md`](MESA_TERRENO.md)).

**As casas e o ofício do rio (terceira leva, 2027-01-01).** Ficha: [`conjunto_vau_casas.md`](../art/forge/fichas/conjunto_vau_casas.md); mostruário
`/function oldstories:teste/vau_casas`. Feita por cinco subagentes a pedido do usuário, com a minha revisão peça por peça; falta o veredito dele no jogo.

| Bloco | O que é |
|---|---|
| `kingdom_thatch`, `wet_shingle`, `moss_roof` | três telhados da Campina (colmo, tabuinha molhada, musgo), cada um com escada, laje e cumeeira (`_ridge`) |
| `sail_cloth`, `sail_drape` | pano de vela: bloco, escada e laje para toldo e barraca; e sete panos pendurados |
| `fishing_net`, `net_heap` | a rede no varal, que emenda, e a rede largada no chão |
| `mooring_post`, `thin_pole` | estaca de amarra com corda e vara torta, em coluna, com o pé na água |
| `river_shutter`, `window_flower_box` | a veneziana (de um e de dois blocos, aberta ou entreaberta) e a floreira que emenda |
| `wicker_basket`, `cart_wheel`, `patched_bedroll` | cestos de vime, roda de carroça (em pé ou deitada), enxerga remendada |
| `river_pebbles`, `driftwood`, `marsh_tussock` | seixos, galho lavado e moita de brejo, para a margem |
| `floating_petals`, `glowing_waterweed` | pétalas na água parada e a alga acesa do fundo |

**Papéis:** `estaca`, `vara`, `rede`, `rede_monte`, `pano`, `floreira`, `veneziana`, `cesto`, `roda`, `enxerga`, `seixo`, `galho`, `moita`, `petala`, `alga`. Os
telhados entram pelo nome da família (`"oldstories:kingdom_thatch"`), e as cores deles já estão em `mesa paleta`.

### Depois do E2, por estabelecimento

- Igreja: `church_pew`, `altar`, `tall_candelabra`, `church_banner`, `gravestone`.
- Mercado: `market_awning`, `produce_crate`, `merchant_scale`, `grain_sack`, `shop_counter`.
- Boticário: `apothecary_shelf`, `drying_herbs`, `mortar_pestle`.
- Curtume: `hide_frame`, `tanning_vat`, `hanging_hides`.
- Guilda: `guild_crest`, `monster_trophy`, `wall_map`.
- Casas nobres: `house_tapestry`, `house_banner`, `wall_torch_sconce`, `high_seat`.
- Ruína: `rubble` (monte com forma, não cubo), `imperial_relief`, a coluna quebrada.
- Minérios e pontos de coleta: conforme o sistema de coleta pedir (`iron_outcrop` ✔ é o modelo).

Os tipos que a forja ainda não tem (porta, peça de 2 de altura, peça 2×2 de parede, textura animada) estão na
seção 7 de `VITRINE_1_BLOCOS.md`. "Folha de árvore" saiu dessa lista: as folhas agora são vanilla.
