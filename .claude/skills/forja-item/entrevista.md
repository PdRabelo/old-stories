# Entrevista do /forja-item

Objetivo: sair com o conceito decidido em poucos minutos, sem interrogatório. Use a ferramenta de perguntas de
múltipla escolha (até 4 perguntas por vez, 2 a 4 opções cada; o usuário sempre pode responder livre). Pule o
que a descrição inicial ou a ficha da vitrine já responderam. Quando tiver recomendação, ela é a primeira
opção. Traga ideias; não seja só questionário.

## Rodada 1 — O que é e como se vê

1. **O que é:** arma · foco mágico (cajado, varinha, orbe) · ferramenta · consumível (poção, comida) ·
   material ou troféu · ícone de skill ou de efeito · bloco de construção · peça de bloco (placa, lanterna,
   móvel, recipiente) · ponto de coleta (minério, cristal, erva).
2. **Como vai ser visto no jogo** (pergunte sempre; foi o erro mais caro do piloto, ver `licoes.md`): na mão
   e no slot · num slot pequeno de HUD · na parede ou no chão a 4–16 blocos · de cima, no mapa isométrico ·
   brotando da pedra, procurado pelo jogador · de passagem, muito rápido (aí o que lê é o rastro, e isso é
   forja de efeitos, não item).
3. **Para que serve** (uma linha): o que o jogador faz com ela, ou o que ela conta do lugar.

## Rodada 2 — De quem é e quanto vale

Monte as opções a partir do GDD (§4 reinos e biomas, §5 facções) e do que já existe.

1. **De quem é e de onde vem:** quem fez, quem usa, em que região. Ex.: Guilda dos Aventureiros, Igreja da
   Chama, ferreiro da vila, ruína do Antigo Império, algo tocado pelo Véu.
2. **Quão simples ou especial**, pela escala de investimento abaixo, **sem rótulo de raridade**.
3. **Materiais e afinidade** (sugira, não imponha): o que a peça é feita e se tem escola ou lore.

### A escala de investimento (guia de conversa, não regra)

| Nível | Sinais no desenho | Exemplo (espada) |
|---|---|---|
| simples | 1 ou 2 materiais, forma funcional, cores sóbrias | espada da guilda: ferro, couro, guarda reta |
| cuidado | mais um detalhe de ofício (enrolamento, gravura, rebite) | espada de patrulha: fio polido, cabo com fio de latão |
| nobre | material nobre e forma própria | lâmina do sargento: aço claro, guarda de latão gravada |
| mágico | gema ou núcleo aceso, textura que pulsa sutil | fio do Véu: cristal embutido na base da lâmina, pulsando |
| único | silhueta reconhecível sem cor, elemento narrativo | uma lâmina que se reconhece só pela forma |

Afinidades como exemplo para a conversa (a ficha pode misturar, inventar ou ignorar): **arcano** = ciano do
Véu, anéis e losangos; **terra** = ocre e musgo, camadas, quinas cortadas; **água** = azul profundo, curvas,
polido e molhado. Cor de raridade, se houver, é da tooltip, não do desenho.

Bloco do Reino: a paleta e a regra "como é visto" estão em `docs/VITRINE_1_BLOCOS.md` §0.

## Rodada 3 — Forma e uso (só o que o tipo pedir)

- **Item na mão:** como se segura (uma mão como espada, cajado na vertical, arremesso, só no inventário);
  3D ou 2D (armas, cajados e cristais são 3D; consumíveis ficam em 2D); anima? (pulso de magia, líquido que
  balança andando).
- **Ícone de skill:** família de moldura (as que existem em `art/forge/pixel/frames/`, ou uma nova); o gesto
  da skill em uma imagem que lê a 16 px de GUI.
- **Bloco:** cubo com textura · família (laje, escada, muro, cerca, portão) · textura conectada ou padrão
  multibloco · com variantes por posição.
- **Peça de bloco:** onde encosta (chão, parede, teto, deitada) e o que a segura; emenda com a vizinha
  (coluna, viga, móvel, parapeito)? senta? dá luz?
- **Ponto de coleta:** hospedeiro (pedra, terra, grama), faces (chão, parede, teto), arranjos, cresce
  (erva) ou nasce maduro (minério, cristal), ferramenta e nível, raio de renascimento, veio indicador perto?

## Escolher o tipo da forja

| Pedido | Tipo | Exemplo |
|---|---|---|
| arma, cajado, ferramenta, cristal na mão | `held3d` (ícone 32 + modelo 3D) | `guild_sword`, `veil_staff_pulse`, `harvest_pick` |
| poção, comida, material | `item` (32, 2D) | `potion_life`, `travel_bread` |
| ícone de skill | `skill` com `frame` | `skill_tremor`, `skill_arcane_bolt` |
| ícone de efeito | `effect` (36) | `effect_wet` |
| bloco que repete | `cube_all`/`cube_column`/`cube_bottom_top`, cor livre, variantes | `imperial_brick`, `archipelago_plank` |
| formas de um material | `META["family"]` | família do `imperial_brick` |
| peça solta (placa, lanterna, barril) | `shape` | `smith_sign`, `wall_lantern`, `barrel` |
| coluna / viga que emendam | `pillar` / `beam` | `dark_log_pillar`, `dark_log_beam` |
| móvel, parapeito | `connected` | `tavern_table`, `tavern_bench`, `wooden_railing` |
| enxaimel, vitral, vidraça | `ctm` | `half_timber`, `stained_glass`, `clear_glass` |
| trepadeira | `climber` | `ivy` |
| minério, cristal, erva | `node` | `iron_outcrop`, `veil_druse`, `field_herb` |
| rocha com veio indicadora | `vein` | `veil_vein_rock` |

Peça que não cabe em nenhum: ver fase 1 do `SKILL.md` (tipo novo = Java, decidir com o usuário). Objeto de
vários blocos (chaminé, carroça, fonte) é da construção do mundo: a forja entrega as peças.

## Proposta

Depois das rodadas, **2 ou 3 conceitos**, cada um com:
- nome (pt-br) e id (inglês);
- uma frase;
- silhueta em uma linha (o que se reconhece de longe ou no slot);
- ponto focal (para onde o olho vai);
- tipo da forja e, se 3D, como se segura ou onde encosta;
- uma ideia de cor e material ("ferro preto-azulado gasto nas bordas, tábua cor de mel, emblema em sangue de boi").

Os conceitos têm que ser **diferentes de verdade** (silhueta ou leitura), não a mesma ideia com outra cor.
