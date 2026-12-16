# Ficha: Bocudo do Vau (`ford_pike`)

> Status: aprovada em 2026-12-16 | forma aprovada em 2026-12-16 (refeita: "boca de pá" + "veterano", ver Forma) |
> instalado em 2026-12-16 com o Java do nado, aguardando compilar e testar no jogo.
> Variação escolhida: "o rondador" (1 de 3; as outras eram a Mordiscadeira e o Bagre-de-ferrão).

## Conceito
- **Uma frase:** um lúcio miúdo de boca em pá que anda em cardume no rio e não deixa ninguém atravessar em paz: o
  cardume circula quem está na água e, um de cada vez, um dobra o corpo e dá o bote.
- **Papel:** comum. **Nível:** 2.
- **Impressão no jogador:** incômodo. Nenhum peixe sozinho é perigoso, mas são quatro rodando em volta, e sempre tem um
  armando. Sair da água resolve, e o jogo quer que o jogador aprenda isso ou aprenda a ler o bote.
- **Onde vive:** Campina, no rio, no vau, nos poços embaixo da ponte e do moinho e nas lagoas ligadas ao rio. Vem em
  cardume de 3 a 5. Precisa de água com pelo menos 1 bloco de fundo e 3×3 de largura.
- **Natureza (GDD §9.1):** Bestial. É peixe de rio, sem magia.
- **Lore:** gancho curto. Os pescadores do vau dizem que o bocudo nunca subia o rio tanto assim. Agora vem em cardume
  até as pedras da travessia, como se alguma coisa rio acima o espantasse (o rio desce da Fenda; ver `ATO_1.md` §1.3).
- **Referências:** nenhuma imagem. Lúcio europeu (*Esox lucius*) como base anatômica: cabeça de bico de pato, maxilar
  de baixo saliente, dorsal e anal bem lá atrás, perto da cauda.
- **Lição:** ler o bote (o peixe que para e dobra o corpo é o próximo) e revidar no que acabou de passar. Ou sair do
  rio.

## Forma
- **Plano de corpo e tamanho:** peixe, sem pé no chão (os avisos são os de `floating`). Cerca de 13 px do focinho à
  ponta da cauda (0,8 bloco, abaixo do joelho do jogador), 4,5 px de altura no meio do corpo sem contar as nadadeiras e
  3 px de largura. Hitbox 0,6 × 0,4.
- **Silhueta:** uma flecha. Na frente, a cabeça comprida e achatada como bico de pato. No meio, o corpo reto e roliço.
  Atrás, a dorsal e a anal juntas, quase na cauda, e a cauda em forquilha. De cima lê como um torpedo de bico chato; de
  lado, como uma flecha com as penas atrás.
- **Proporções:** a cabeça tem quase um terço do comprimento. O maxilar de baixo passa à frente do de cima, e os dentes
  aparecem mesmo de boca fechada. Peitorais pequenas, baixas e logo atrás das guelras. Pélvicas no meio da barriga.
- **Ponto focal:** o olho amarelo-palha, grande, alto na cabeça e virado para a frente e para cima (olhar de caçador),
  com a pupila escura e um texel de brilho, junto da fileira de dentes claros do maxilar de baixo. A cabeça é a parte de
  mais contraste; o corpo é escuro em cima e claro embaixo.
- **Onde vai o detalhe:** (1) cabeça: bico em duas peças (focinho e testa), maxilar inferior com fileira de dentes,
  dentes do céu da boca, opérculo (tampa da guelra) com borda, que abre no aviso, olho com arco; (2) nadadeiras: raios
  pintados e borda recortada por alpha, com cards nas peitorais, pélvicas, dorsal, anal e cauda; (3) corpo: escama por
  pintura e linha lateral.
- **Elementos marcantes:** guelras que abrem e mostram o vermelho (o aviso do bote), a boca de pá e as nadadeiras de
  trás em leque.
- **Orçamento:** 60 a 90 cubos, cerca de 18 ossos, k=2. Comum de 0,8 bloco: o detalhe vai todo na cabeça.

### Forma aprovada (2026-12-16)
A primeira versão (lúcio realista) foi recusada: "parece um bacalhau do vanilla, sem sal". A aprovada mistura duas
direções:
- **Boca de pá (A):** a cabeça alarga para a frente até passar o corpo (de cima, uma pá com rabo). O maxilar de baixo
  é mais largo e mais comprido que o de cima, e as agulhas tortas dele ficam **sempre para fora**, por fora do lábio,
  com duas presas espetando à frente do nariz. Os olhos saltam no alto do crânio, como os de jacaré, com uma tampa de
  meio pixel.
- **Veterano (B):** dois anzóis enferrujados em J no lábio de baixo. O principal fica no canto direito, com a linha
  velha (6 gomos) solta para trás; o velho fica mais atrás, do lado esquerdo, com um toco de linha arrebentada.
  Há também cicatrizes claras no flanco, dorsal rasgada em V, dentada na cauda e limo no alto do dorso.
- **9 texturas sorteadas:** 3 pelagens × 0, 1 ou 2 anzóis. O anzol ausente fica com alpha 0. As marcas acompanham a
  experiência: sem anzol, no máximo uma cicatriz; com 1, as cicatrizes e a dorsal rasgada; com 2, também a dentada na
  cauda.
- **Medidas:** autorado com 26 px e reduzido no jogo por `render_mul` 0,58 (~15 px, abaixo do joelho do jogador).
  87 cubos e 27 ossos.

## Cor
- **Rampas:** cor livre.
  - Dorso verde-oliva escuro, derivado de Terra puxada para o verde, com croma baixo.
  - Flanco mais claro, com as **manchas claras em feijão** do lúcio em fileiras tortas, em creme-esverdeado.
  - Ventre creme derivado de Pergaminho.
  - Nadadeiras de trás e cauda em laranja-ferrugem apagado, com pintas escuras.
  - Dentes em osso claro; interior da boca e guelras em rosa-sangue fosco.
  - Olho palha-dourado.
- **Gradiente:** contrassombra de peixe: escuro no dorso, claro no ventre (o corpo já lê de cima e de baixo d'água).
- **Variantes** (sorteadas ao nascer): oliva malhado (base), bronze de água barrenta (mais pardo e quente) e
  verde-escuro barrado (juvenil, com faixas no lugar dos feijões).
- **Brilho:** nenhum. O olho tem só o texel claro do `eye()`, sem acender.
- **Evitar:** peixe de desenho (olho redondo enorme, sorriso); azul de "peixe genérico"; escama em grade regular;
  laranja vivo nas nadadeiras (fica peixinho de aquário).

## Articulações
`root`; `body` (pivô no meio, recebe o arco em S); `head` (focinho e testa) com `jaw` (maxilar de baixo, pivô atrás) e
`gill_l`/`gill_r` (opérculos que abrem para fora); `eye_l`/`eye_r` só se precisar piscar (peixe não pisca: provavelmente
não); `pec_l`/`pec_r` e `pelv_l`/`pelv_r` (remos); cauda em 3 segmentos `tail1`→`tail2`→`tail3`, com `dorsal` e `anal`
presas em `tail1` e `fin` (a cauda em forquilha) em `tail3`.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 2,0 s, loop | parado na correnteza: as peitorais remam alternadas, a cauda ondula pouco, as guelras abrem e fecham, a boca abre um fio e fecha |
| swim | ~0,8 s, loop (marcha de passeio) | onda viajante da cabeça para a cauda, com amplitude que cresce para trás; peitorais semiabertas |
| dash | ~0,4 s, loop (marcha de perseguição) | onda curta e forte, só da metade para trás; peitorais coladas no corpo; a cabeça quase não mexe |
| leap | 1,2 s | o salto para fora d'água: arqueia em C ao sair, bate a cauda, estica e se torce de lado no alto e entra de cabeça. A trajetória é do Java; a animação só faz o corpo |
| bite | 1,25 s | o bote (ver Ataques): para, recua e dobra em S, guelras abertas, boca entreaberta; dispara reto de boca escancarada, fecha no impacto e passa direto planando torto |
| nip | 0,7 s | a beliscada (colado): recua a cabeça um palmo, abre e fecha num tranco |
| hurt | 0,4 s | torce o corpo em C para o lado do golpe, as nadadeiras abrem, a boca abre |
| flop | 0,6 s, loop | fora d'água: deitado de lado, bate a cauda e o corpo arqueia, a boca abre e fecha |

## Comportamento
- **Na água, sempre.** Nunca sai por conta própria. Passeia pelo trecho de rio da zona, com o cardume junto (cada um
  segue o primeiro do cardume, a até ~4 blocos).
- **Salta de vez em quando**, de passeio ou em luta: um arco de ~1 a 1,5 bloco de altura e 2 a 3 blocos de distância,
  com respingo na saída e na entrada. Em média um salto a cada 20 a 40 s por peixe, e só onde há superfície livre em
  cima. Em luta, às vezes um salta **por cima** do jogador para trocar de lado (sem dano): distrai e desmonta a leitura
  de quem estava olhando só para um.
- **Hostil, só contra quem está na água** (com os pés dentro d'água), a até 10 blocos. Se o alvo sai, o cardume fica na
  beira, virado para ele, por ~4 s e depois volta a passear.
- **Fora d'água** (jogado na margem por um golpe): toca `flop` e pula em direção à água mais próxima, a até ~4 blocos.
  Sem água por perto, sufoca como peixe vanilla (morre em ~15 s).

## Ataques e habilidades
| Golpe | Preparação | Impacto | Recuperação | Alcance | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| Bote (`bite`) | 0,45 s (9 ticks) | 0,6 s (tick 12) | ~0,65 s planando | de 1,5 a 4 blocos; arco 60° | 3 | para na órbita, recua e dobra o corpo em S, as **guelras abrem vermelhas**, sobem bolhas e soa um **estalo de mandíbula com borbulha** (canal que não depende de olhar) | investida reta de ~3 blocos a partir do tick 9, mirando onde o alvo vai estar; a direção trava no disparo. Depois passa ~1,5 bloco além e fica lento por ~0,6 s: é a janela |
| Beliscada (`nip`) | 0,3 s | 0,35 s (tick 7) | 0,35 s | colado, até 1 bloco; arco 90° | 2 | a cabeça recua, com um estalo curto | sem empurrão |

- **Fichas de ataque:** no máximo 2 do cardume no bote ao mesmo tempo contra o mesmo alvo (`max_divers`, como as
  gárgulas). Os outros circulam a ~2,5 blocos e esperam a vez.
- **Os instantes de impacto** (tick 12 do bote, tick 7 da beliscada) e o início da investida (tick 9) são constantes
  únicas no script, usadas na animação e no JSON.
- **Sem habilidade** (`MobAbilities`): o comum não precisa.

## Java novo: nado (aprovado pelo usuário em 2026-12-16)
O motor hoje não tem nado: todo mob boia (`FloatGoal` em `RpgMob`), a navegação evita água e um mob submerso se afoga.
O nado é feito uma vez e vale para todo mob de água que vier depois (peixes do rio, pato, garça mergulhando, criatura da
Noite do Rio). Partes:

1. **`swim` no JSON, no nível de cima** (`MobSwim`, dentro de `Habits`: o `Model` já está no limite de 16 campos): `cruise_speed` e `accel` (blocos/s, blocos/s²), `turn_rate`,
   `min_depth`, `leap` (chance, altura, distância, animação, som e partículas de respingo), `school_radius`,
   `stranded` (animação `flop`, pulo para a água, tempo até sufocar) e `combat`. O `combat` reaproveita o registro do
   voo (`orbit_radius`, `orbit_speed`, `engage_speed`, `lead_ticks`, `recover_*`, `max_divers`), com a altura da órbita
   presa dentro d'água.
2. **`SwimMoveControl`**: movimento por velocidade, como o `FlyerMoveControl`, sem gravidade na água e sem passar da
   superfície, exceto no salto.
3. **Navegação e fôlego**: `WaterBoundPathNavigation`, respirar submerso e **sem** o `FloatGoal` para quem nada.
4. **Objetivos**:
   - `SwimStrollGoal`: ponto aleatório na água da zona, com o cardume junto e o salto ocioso.
   - `SwimmerCombatGoal`: órbita, bote mirado e fichas. Parte da lógica do `FlyerCombatGoal` e só ataca alvo na água.
   - Fora d'água: debater e pular de volta.
5. **Cliente**: o corpo inclina para onde está indo (o focinho sobe no salto e desce no mergulho) e troca para `flop`
   fora d'água. As marchas `swim` e `dash` entram em `model.gaits` sem pé no chão (`m.gait(..., stride=...)`).
6. **Spawn**: a zona hoje põe o mob no topo da coluna, que é a superfície da água. Quem nada precisa nascer **dentro**
   d'água (coluna com água e fundo mínimo) e em **cardume** (3 a 5 juntos por vez).

Fica de fora por enquanto: a esteira em V na superfície (seria só partícula, dá para somar depois do teste) e a morte
boiando de barriga para cima.

## Atributos e drops
- Vida 12, dano 3 (bote) e 2 (beliscada), defesa 0.
- Nado: cruzeiro ~3 blocos/s no passeio e ~4,5 na perseguição. O jogador nada a ~2 e corre na margem a 5,6: o peixe
  alcança na água, e a margem salva.
- Percepção: 10 blocos, só na água.
- XP 8 por peixe (um cardume de 4 vale ~32). Sem moedas (é um animal).
- Drops: bacalhau cru vanilla (`minecraft:cod`, 60%, 1), até existir um peixe próprio do rio.

## Spawn
Sugestão: zonas nos trechos do rio perto do vau, da ponte e do moinho, e nas lagoas ligadas a ele. `max_mobs` 5 (um
cardume) por zona e recarga de 90 s. Gravar no save só com a autorização do usuário. A zona agora põe quem nada no
fundo de uma coluna d'água com `min_depth` e junta o cardume (metade das tentativas a ±3 blocos de um vivo do mesmo
mob). Entrada sugerida (`<mundo>/oldstories/spawn_zones/vau_bocudo.json`, cantos a ajustar no rio):

```json
{"name": "Bocudos do vau", "from": [x1, y1, z1], "to": [x2, y2, z2],
 "mobs": [{"mob": "oldstories:ford_pike", "weight": 1}],
 "max_mobs": 5, "respawn_seconds": 90, "leash_range": 12}
```
A caixa precisa pegar o leito do rio (o `y` de baixo abaixo do fundo d'água).

## Bestiário
O bocudo do vau é um lúcio miúdo de boca em pá que anda em cardume. Sozinho não assusta ninguém, mas eles circulam quem
entra no rio e, um de cada vez, um para, dobra o corpo e abre as guelras vermelhas: é o bote. Quem sai da água fica em
paz. Os pescadores dizem que ele nunca subiu tanto o rio.
