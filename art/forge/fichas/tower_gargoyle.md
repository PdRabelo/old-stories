# Ficha: Gárgula de Torre (`tower_gargoyle`)

> Status: forma aprovada 2026-11-27 (v3: 276 cubos, 167 ossos, corpo ~1,9 de altura, 2,56 de envergadura) · animações, marchas e comportamento feitos 2026-11-27 · instalado 2026-11-27, aguardando compilar (Java do poleiro dormente) e testar no jogo. Ajustes em relação ao rascunho: patada até 1,5 bloco de distância entre hitboxes, varrida de 0,8 a 2,6, hitbox 1,3 × 2,0, rabo erguido, sem drops.

## Conceito
- **Uma frase:** a gárgula-guardiã de uma torre de casa nobre, pedra que há séculos vigia o portão, acordada. Fica imóvel no poleiro como uma estátua e, quando alguém chega perto demais, desce com um estrondo.
- **Papel:** elite — **nível:** 7 (zona inicial avançada; acima do Capitão Saqueador, nível 5, abaixo do Wendigo, nível 9)
- **Impressão no jogador:** ameaça pesada. Primeiro um susto ("a estátua mexeu"), depois uma luta de peso em que dá para ler cada golpe.
- **Onde vive:** Campina do Reino: torres e muralhas do castelo da capital, portões de casas nobres, topo da ruína colossal. **Um guardião grande por torre**, com as Gárgulas de Beiral (`eave_gargoyle`, ver `fichas/eave_gargoyle.md`) empoleiradas nos telhados e beirais em volta (revisão 2026-11-27: antes era "sozinha ou em dupla").
- **Natureza (GDD §9.1):** Construto (primária). Sem secundária: a "santidade" da Igreja é só decoração, não é Imutável. Rampas da natureza: Ferro. Nada de Imutável/Auréola nem de Mácula/Ferida (regra de lore).
- **Lore:** curta. As casas nobres mandaram esculpir guardiões em pedra e a Igreja da Chama os abençoou com brasa no peito. Com as casas em guerra de intriga e os mestres de obra mortos, a brasa continuou acesa e ninguém mais manda neles. O brasão no peito é o da casa que a encomendou, rachado e apagado de propósito (cada casa, um brasão; começa genérico).
- **Referências:** nenhuma imagem. Gárgulas góticas de catedral (corpo curvado, asas como capa), guardiões de portão, estátuas de leão heráldico.

## Forma
- **Plano de corpo e tamanho:** bípede (`body="biped"`), pesado e curvado para frente, com os braços longos tocando quase o chão nos nós dos dedos. ~1,9 bloco de altura em pé, ~1,3 de largura com as asas fechadas. Um pouco maior que o jogador (ajuste do usuário: menor que o rascunho de 2,3). Escala no JSON 1,0.
- **Silhueta:** massa de pedra em "C", ombros altíssimos, duas asas largas dobradas atrás como capa de pedra (ponta das asas no chão) e uma cabeça baixa entre os ombros com dois chifres curvos para frente. De longe lê como "estátua de guardião agachada".
- **Proporções:** cabeça ≈ 18% da altura, tronco largo e curto ≈ 40%, braços ≈ 45% (mais longos que as pernas, apoio nos punhos), pernas curtas e grossas ≈ 30%. Peito saliente com o brasão.
- **Ponto focal:** o **brasão rachado no peito**, com um veio de Chama acesa dentro da rachadura, e os **olhos** em órbita funda com pontinho de brasa. O brasão fica no centro do corpo e acende na telegrafia dos golpes.
- **Onde vai o detalhe:** (1) a cabeça (focinho recortado, maçãs, chifres que afinam, olhos fundos); (2) o peito e o brasão; (3) as asas (membrana de pedra com nervuras, ponta quebrada de um lado).
- **Elementos marcantes:** asa direita com a ponta quebrada, líquen nos ombros, musgo nos pés, lascas e rachaduras, argola de ferro no pulso esquerdo (resto de corrente do portão), brasão de casa em relevo.
- **Orçamento:** ~150 cubos, ~45 ossos (elite permite 100–180).

### Estrutura (px de modelo, +Y para cima, frente −Z)
| Parte | Cubos | Notas |
|---|---|---|
| Pelve + quadril | 4 | osso `pelvis`, carrega agachar/salto |
| Tronco (abdômen, peito) | 14 | `spine_low`, `chest`; peito saliente com placa do brasão |
| Brasão | 6 | placa em relevo + rachadura aberta com núcleo de Chama (tag `glow`) |
| Pescoço e cabeça | 28 | crânio recortado, focinho, mandíbula articulada, maçãs, 2 chifres em `taper_chain`, órbitas |
| Ombros (cobertura de pedra) | 6 | placas que escondem a junta do braço |
| Braços (2) | 2 × 9 | braço, antebraço, punho com 3 dedos grossos cada |
| Pernas (2) | 2 × 8 | coxa, canela, jarrete, pé de 3 dedos |
| Asas (2) | 2 × 14 | braço da asa em 3 segmentos + membrana em cards com nervuras e alpha recortado; a direita com a ponta quebrada |
| Detalhes | ~10 | líquen, musgo, argola de ferro, lascas |

## Cor
- **Rampas da casa:** primária Ferro (pedra), secundária Campo (líquen e musgo, pouco), acento Chama (só brasão e olhos, abaixo de ~8% da textura; aviso de "dominantes fora da natureza" esperado e justificável).
- **Derivações (modo `free`):**
  - pedra = Ferro dessaturado, croma baixo, com ruído celular (`worley3`) para placas e rachaduras, cada placa com tom próprio; mais clara nos ombros e na cabeça (onde bate luz), mais escura nas asas;
  - líquen = Campo "Folha" dessaturado em manchas (`fbm3`) nos ombros, topo das asas e pés;
  - brasão = moldura em Pergaminho derivado bem sujo, com a rachadura em Chama → Ouro velho, ponto quente no centro;
  - olhos = órbita funda de Tinta + pontinho de Chama (função `eye()`).
- **Brilho:** brasão e olhos emissivos (`glow` por tag e `glowmask`); halo pequeno (`m.halo`) no brasão, que sobe de intensidade na telegrafia. O resto é pedra sem brilho nenhum, para o brasão ser o único ponto aceso.
- **Evitar:** pedra lisa e uniforme (vira sabão); líquen demais (vira planta); olhos grandes e brilhantes (cartunesco); brasão colorido demais (vira adesivo): deixar sujo e rachado.

## Articulações
`root` (deslocamento do salto e da queda) → `pelvis` → `spine_low` → `chest` (brasão `crest`) → `neck` → `head` (+ `jaw`, `horn_L1..3`, `horn_R1..3`) · `shoulder_L/R` → `arm_L/R` → `forearm_L/R` → `fist_L/R` (+ `finger_*`) · `wing_L/R` (3 segmentos: `wing_L1..3`, membrana em `wing_L_web`) · `thigh_L/R` → `shin_L/R` → `hock_L/R` → `foot_L/R`.
Pés plantados com `m.plant`; asas e argola com `m.hang` + `follow_through` leve.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| perch | 4,0 s, loop | **pose de estátua**, agachada no poleiro, asas fechadas, olhos apagados. Quase nada se mexe: só uma respiração de poeira quase imperceptível (±0,2 px no peito) para não parecer travada |
| wake | 2,0 s | olhos acendem (brasa) → rachadura corre pelo peito (brasão acende) → ombros soltam lascas e a cabeça sobe → asas abrem de uma vez e estalam → ela cai do poleiro e planta os pés, de pé e pronta |
| idle | 3,0 s, loop | de pé curvada, peso alternando entre as pernas, cabeça girando devagar, asas ajustando, brasão pulsando de leve |
| walk | 1,2 s, loop | marcha de pedra: passo pesado de bípede curvado, punhos roçando o chão, asas arrastando |
| run | 0,8 s, loop | corrida de quatro apoios (nós dos dedos + pés), asas meio abertas para equilíbrio, cabeça baixa |
| claw | 1,0 s | patada dupla: recua o ombro e arma o braço direito → impacto 1 (direita descendo na diagonal) → esquerda volta → impacto 2 |
| buffet | 1,2 s | varrida de asa em arco largo: abre a asa direita para trás com o corpo girando → impacto na varrida → fecha |
| tower_fall | 1,8 s | **preparação:** agacha, asas abrem inteiras, brasão acende forte → **salto:** impulsiona para cima (root sobe ~0,6 bloco, visual) e fica um instante de asas abertas → **impacto:** cai de punhos no chão, asas chicoteiam para frente → **recuperação:** levanta pesada, asas se fecham |
| roar (`war_cry`) | 1,4 s | peito estufado, cabeça para trás, mandíbula aberta, brasão pulsa em onda |
| hurt | 0,5 s | recua o ombro atingido, lascas, brasão pisca |
| recover (volta ao poleiro, se implementado) | 2,0 s | caminha até o poleiro, agacha, olhos se apagam, vira estátua: `wake` ao contrário |

## Ataques e habilidades
Tempos de impacto compartilhados: constantes `CLAW_HIT_1 = 0.40`, `CLAW_HIT_2 = 0.70`, `BUFFET_HIT = 0.65`, `FALL_HIT = 1.10` no script, usadas na animação e no `tick` (= segundos × 20) do JSON e no `windup_ticks` da habilidade.

| Ataque | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance / arco | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| `claw` (patada dupla) | 0,0–0,30 | 0,40 e 0,70 | 0,70–1,00 | `max_range` 2,8; arco 100° | ×0,7 cada | ombro recua, punho sobe, olhos acendem | `knockback` 0,3 e 0,5; `cooldown` 30 ticks |
| `buffet` (varrida de asa) | 0,0–0,45 | 0,65 | 0,80–1,20 | `max_range` 3,4; arco 160° (varre os dois lados) | ×1,0 | corpo gira, asa abre atrás, estalo de pedra | `knockback` 1,1, `lift` 0,2; `cooldown` 60 ticks |
| `tower_fall` (queda de torre) — `ground_slam` | 0,0–1,10 | 1,10 | 1,10–1,80 | círculo de raio 4,5, `trigger_range` 7 | ×1,6 | **círculo no chão com anel crescente** (o do `ground_slam`), asas abertas e brasão forte; som de pedra rangendo antes do salto | `knockback` 1,6; `cooldown_seconds` 14; borda do círculo em Chama (laranja), preenchimento em Ferro (cinza azulado), partículas de pedra e poeira |
| `roar` — `war_cry` | 0,0–0,80 | 0,80 | 0,80–1,40 | `radius` 12; só se houver aliado perto | — | peito estufado, brasão pulsa | Força nos aliados, `cooldown_seconds` 25 |

- O jogo escolhe o golpe pelo alcance: até ~2,8 blocos `claw`; 2,8–3,4 `buffet`; acima disso o `tower_fall` (via habilidade, com `trigger_range`) ou a perseguição. Em faixas sobrepostas o sorteio decide.
- **Proatividade:** não fica esperando. Acordou, ela corre até você e, se você fugir, salta com o `tower_fall`. Dá para escapar do círculo e punir na recuperação (1,1–1,8 s).
- **Habilidades (`MobAbilities`):** `ground_slam` (queda de torre) e `war_cry` já existem. Nenhuma habilidade nova de golpe.

## Poleiro dormente (Java novo — aprovado 2026-11-27, entra já)
O motor não tinha "mob dormente". Bloco opcional no JSON, **sem hardcode no Java**:
```json
"dormant": {"wake_range": 16, "wake_height": 24, "wake_on_damage": true, "wake_anim": "wake", "wake_ticks": 40,
            "rest_ticks": 80, "leash_range": 40, "regen_per_second": 0.08,
            "rest_anim": "recover", "rest_anim_ticks": 40,
            "wake_sound": {...}, "wake_particles": [...]}
```
(dentro de `model`; a pose em loop se chama sempre `perch`, nome fixo no Java)
- Enquanto dormente: sem IA de alvo e sem movimento, anim `perch` em loop, imune a dano (ou muito resistente, decidir), não é alvo de outros mobs.
- Acorda quando um jogador (não criativo/espectador) entra em `wake_range` ou quando leva dano; toca `wake` e só depois liga a IA.
- (Opcional) volta a dormir: depois de `rest_ticks` sem alvo e de chegar ao `home`, anda até o ponto de poleiro e toca `recover`.
- Escopo estimado: um campo novo em `MobDefinition.Model`, um estado em `RpgMob`/`GeoRpgMob` (sincronizado para o cliente escolher `perch`/`wake`) e um goal. Eu escrevo; **você compila e testa**. O poleiro em si (a pose agachada) é só a animação.
- **Sem isso:** a gárgula funciona como mob normal parado em `idle` até te ver. A forma e a animação `perch` valem do mesmo jeito; o dormente entra depois sem refazer a arte.

## Atributos e drops
- Vida 240, dano 15, defesa 14, velocidade 0,26, `follow_range` 36, `movement` `{stroll 0.4, chase 1.15, return_home 1.0}` (multiplicam `cruise_speed`).
- Hitbox 1,3 × 2,0. `render_scale` 0,5 (k=2). Raios dos golpes encolhidos junto: `claw` 2,5, `buffet` 3,0, `tower_fall` círculo de 4,0.
- XP 140, moedas 10–22.
- Drops: nenhum por enquanto (falta item adequado; sugestão futura: lasca de pedra com brasa, cacos de brasão). JSON da forja ainda não tem drops.
- Marchas: `walk` (stride ≈ 1,1 blocos por ciclo de 1,2 s) e `run` (stride ≈ 2,6 blocos, 0,8 s); o `qa.txt` confere.

## Spawn
Sugestão (não gravar em save sem você autorizar): zonas junto às torres da capital, ao portão de casa nobre e ao topo da ruína colossal; máximo 2 por zona, recarga longa. Com o poleiro dormente, a zona "nasce" a gárgula no ponto de poleiro (bloco de pedra no topo da torre).

## Bestiário
Guardiã de pedra de uma torre de casa nobre. Fica agachada no poleiro, tão imóvel que se confunde com a cantaria, até alguém chegar perto demais. Então acende a brasa que a Igreja pôs no peito, abre as asas e cai. Luta de peso: duas patadas, uma varrida de asa e a queda de torre, que marca o chão antes de bater.

## Revisão 2026-11-27: chefe das Gárgulas de Beiral (família `gargoyle`)
Decisões aprovadas pelo usuário. Detalhes de implementação: `docs/` não tem spec própria, vale esta seção e a ficha da pequena.
- **Família:** `"family": "gargoyle"` no JSON (campo novo em `MobDefinition`). O alerta por dano (`setAlertOthers`) e o grito só atingem a mesma família; hoje o alerta pega qualquer `GeoRpgMob` (um Wendigo vizinho acordaria junto).
- **`war_cry` sai, `rally_cry` entra** (mesma anim `roar`, mesmos sons): `radius` 28, `vertical` 24, `max_answers` 6, `alert_seconds` 20, `cooldown_seconds` 25, `wake_dormant` true, mais a Força do antigo grito nas atendidas. Só usa se houver gárgula da família no raio que não esteja lutando. Estátuas acordam (`wake`) com atraso aleatório de 0 a 1 s; as que voltavam ao poleiro interrompem a volta; todas ganham o jogador como alvo.
- **Coleira (alerta):** quem atende entra em alerta por `alert_seconds` (renovado enquanto luta ou vê o alvo); no alerta vale `leash_range_alert` (padrão 48) em vez de `leash_range`. Desiste e volta ao poleiro (com `regen_per_second`) se o alvo morre ou passa de `follow_range` x 2, se o alerta expira sem alvo, ou se a grande desiste ou morre.
- **Brasa que apaga:** quando a grande morre, as gárgulas da família no alcance viram pedra (`stone_skin`) e morrem em poucos segundos, com XP e drops normais.
- **Pequena atingida acorda a grande** dormente, se estiver a menos de 24 blocos.
- **Visual do grito (exigência do usuário):** anel de brasa saindo do peito, linha de brasa ligando a grande a cada gárgula que atendeu, e as atendidas bufadas com sinal visível. Efeitos V2 via `/forge-skill`, feitos depois da pequena e do Java.

## Revisão 2026-11-27: gárgula voadora (pedido do usuário após o teste)
- Sempre voa (`model.flight`: pairo 3,2 blocos, teto 8, `combat_height` 1,0, `cruise_speed` 6,5 blocos/s, `accel` 30, `turn_rate` 20: passeio 2,6 b/s, perseguição 7,5 b/s, acima do jogador correndo). Parada só no poleiro; acorda e decola (`wake` termina com a camada de voo).
- Animações de ar: `idle` = pairo, `walk` = voo para a frente (sem marchas; `run` removida). Todas as de combate levam a `fly_layer` (asas abertas batendo, pernas encolhidas) em vez do IK dos pés; `recover` pousa no poleiro.
- `tower_fall` (ground_slam) em voo: o círculo marca o chão sob o alvo, ela sobe ~6 blocos (0–0,7 s), paira (até 1,2 s) e mergulha de punhos (impacto em 1,6 s). Movimento no Java (`GroundSlamAbility`, só para mobs com `flight`); recarga 10 s.
- Som de pedra arrastando (`grindstone.use`) reduzido a ~50%.
