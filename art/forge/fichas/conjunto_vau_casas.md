# Ficha do conjunto: as casas e o ofício do rio

> Status: terceira leva do Vau, pedida pelo usuário em 2027-01-01 ("chama subagents [...] para criar esses blocos"). Instalada e vista fora do jogo;
> falta o veredito dele no jogo (`/function oldstories:teste/vau_casas`). Leia antes [`conjunto_vau.md`](conjunto_vau.md): o lugar e as duas luzes.

**O papel dela.** As duas primeiras levas deram a planta e os achados; esta dá a gente que mora ali: com que se cobre a casa, o que se pendura na janela, o que
fica largado no quintal de quem vive do rio. Tudo é usado, remendado e molhado, e nada é enfeite sem dono.

**A luz.** Só a alga do fundo (`glowing_waterweed`) acende, no verde-água do conjunto, e fraca.

| Bloco | Tipo | O que o diferencia |
|---|---|---|
| `kingdom_thatch` | cubo, escada, laje, `_ridge` | colmo em camadas; lê como palha a quarenta blocos, sem virar listra |
| `wet_shingle` | cubo, escada, laje, `_ridge` | tabuinha escura de rio, cada uma de um tom |
| `moss_roof` | cubo, escada, laje, `_ridge` | a tabuinha que o musgo tomou |
| `sail_cloth`, `sail_drape` | cubo, escada, laje; `shape` de teto, 7 desenhos | pano cru com costura discreta: toldo, barraca, cortina |
| `fishing_net`, `net_heap` | `connected`; `shape` de chão, 3 | a rede estendida, com boia e chumbo, e a largada |
| `mooring_post`, `thin_pole` | `pillar`, com água | estaca grossa com corda; vara torta de varal |
| `river_shutter` | `shape` de parede, 8 | 0 e 1 de um bloco; 2 e 3 a esquerda, 4 e 5 a direita, de dois; 6 e 7 entreaberta |
| `window_flower_box` | `connected` | floreira que emenda debaixo da janela |
| `wicker_basket`, `cart_wheel`, `patched_bedroll` | `shape` | o que se larga no quintal |
| `river_pebbles`, `driftwood`, `marsh_tussock` | `shape` de chão | a margem, sem pisada que trave |
| `floating_petals`, `glowing_waterweed` | `shape` na água; `pillar` na água | o que a água parada junta, e a luz do fundo |

Cada bloco tem a própria ficha em `item_<id>.md`. O que as peças têm em comum está em `art/forge/block/blocks/_telhados.py`, `_margem.py`, `_madeira.py`,
`_sail.py`, `_net.py` e `_plantas_agua.py`.
