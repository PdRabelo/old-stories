# Ficha: Sino-do-Céu (`sky_bell`)

> Status: aprovada 2026-11-25 · forma aprovada 2026-11-25 · instalado 2026-11-25 (aguardando teste no jogo). Mudanças em relação ao rascunho: 6 pétalas (não 8), sem fitas de véu, 4 fios curtos, fios longos de 7 segmentos, escala 0,85, hitbox 0,9 × 1,8.

## Conceito
- **Uma frase:** uma campânula do céu que se soltou da haste: o sino de uma flor virada para baixo, com uma luz dentro e filamentos de pólen que ferroam, à deriva entre as ilhas.
- **Papel:** comum — **nível:** a definir com o usuário (sugestão: 12, ilhas suspensas são endgame; vida e dano abaixo foram calibrados para nível ~8–10 e escalam depois)
- **Impressão no jogador:** maravilha e estranhamento. Bonito, calmo, e só depois você nota que os fios têm ferrão.
- **Onde vive:** Ilhas suspensas (céu, endgame). Em grupos de 2–4 à deriva perto das bordas das ilhas.
- **Natureza (GDD §9.1):** Feérico (alheio ao bem e ao mal). Rampas da natureza: Campo + Véu.
- **Lore:** só um monstro.
- **Referências:** nenhuma imagem. Campânula/campainha (flor), medusa de ar, lanterna de papel.

## Forma
- **Plano de corpo e tamanho:** flutuante (`body="floating"`). ~1,5 bloco de altura total, ~0,7 de largura. Menor que o jogador. O sino paira com a borda a ~0,75 bloco do chão e os fios descem até ~0,15 do chão.
- **Silhueta:** sino de flor com a borda recortada em pétalas, uma coroa de botão no topo e cinco fios caindo (dois longos, três curtos), mais duas fitas de véu. Lê de longe como "sino com cauda".
- **Proporções:** sino ≈ 40% da altura (11 px de diâmetro na borda, 7 px de altura), botão de topo ≈ 8%, fios ≈ 45%. Sem cabeça: a "cabeça" para o QA é o sino inteiro.
- **Ponto focal:** o **núcleo aceso** dentro do sino, visto pela membrana (ouro quente sobre sino azul-esverdeado). Três lascas de luz orbitam o núcleo. Dispensar `skull_block` e `head_contrast` (não tem crânio); `focal_point` deve passar naturalmente com `focus="sino"`.
- **Onde vai o detalhe:** (1) a borda de pétalas do sino, (2) as costelas e o núcleo dentro dele, (3) as pontas farpadas dos dois fios longos.
- **Elementos marcantes:** pétalas que abrem e fecham (a telegrafia), costelas de pólen na membrana, fios que balançam com mola, fitas de véu desfiadas.
- **Orçamento:** ~75 cubos, ~38 ossos (comum permite 40–100).

### Estrutura (px de modelo, +Y para cima, frente −Z)
| Parte | Cubos | Notas |
|---|---|---|
| Sino (cúpula) | 5 camadas empilhadas + 4 caixas giradas 45° (octógono) | diâmetro 11 na borda, 7 de altura, formato de sino que se fecha em cima |
| Pétalas | 8 pétalas × 2 segmentos (base e ponta curvada para fora) | cada uma é um osso para abrir e fechar |
| Costelas | 8, levemente salientes na cúpula | pólen em fio, fazem o brilho aparecer em listras |
| Núcleo | caixa 3×3×3 + duas cartas em cruz (halo) | osso `core`, escala pulsa |
| Lascas orbitais | 3 cubos de 1×1×1 | osso `motes`, giram em volta do núcleo |
| Botão de topo | haste 2 + 3 pétalas-carta | |
| Fios longos | 2 × `taper_chain` de 6 segmentos, ponta farpada (3 mini-cubos) | os dois que ferroam |
| Fios curtos | 3 × `taper_chain` de 4 segmentos | só balançam |
| Fitas de véu | 2 × 2 cartas | borda desfiada (`ragged`), pintar as duas faces iguais |

## Cor
- **Rampas da casa:** primária Campo (folhas, fios, botão), secundária Véu (a membrana do sino), acento Chama/Ouro (só o núcleo e a ponta dos fios, abaixo de ~15% da textura, avisos de "dominantes fora da natureza" já esperados e justificáveis).
- **Derivações (modo `free`):**
  - membrana = Véu, croma 0,6, mais clara no topo e translúcida na borda; costelas em Campo "Broto" derivado mais claro;
  - pétalas = mistura Véu→Lume na ponta, Campo na base;
  - fios = Campo dessaturado, ponta em Ouro (pólen), farpas em Aço derivado;
  - núcleo = Ouro com ponto quente quase branco no centro.
- **Brilho (decidido com o usuário em 2026-11-25):** é luz de verdade, não só cor. A textura/`glowmask` deixa emissivos a cúpula (escura, degradê de Véu), as pétalas, o botão, o núcleo e o pólen; por cima, o jogo desenha halos aditivos (`HaloLayer`, arquivo `sky_bell_halo.json`, declarados com `m.halo()`): aura larga + média + ponto quente no núcleo, aura fria na cúpula, brilho no pólen dos fios longos. O pulso do halo sobe ao telegrafar (a definir na animação).
- **Evitar:** núcleo grande e saturado (vira lâmpada cartunesca); o sino todo translúcido sem estrutura (vira bolha); costelas regulares demais (parecem guarda-chuva).

## Articulações
`root` → `body` (flutua, carrega o bob, o mergulho e a inclinação) → `bell` → `petal_1..8` (base, ponta) · `core` → `motes` · `bud` → `bud_petal_1..3` · `fio_L1..L6`, `fio_R1..R6` (longos, em cadeia) · `fio_s1..s3` (curtos, em cadeia) · `ribbon_a`, `ribbon_b` (cada um em 2).
Os fios saem de um anel `fringe` preso ao `bell`, para a contração do sino não arrastar a ponta de baixo para dentro do chão. Fios e fitas usam `m.hang` + `follow_through` (mola).

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 3,0 s, loop | paira (±0,5 px), o sino respira (escala ±4%), pétalas abrem e fecham devagar, núcleo pulsa, lascas orbitam, fios balançam com atraso, fitas ondulam |
| drift (marcha `walk`) | 1,2 s, loop | sino inclina para a frente (~8°) com o passo, pulso de contração (escala em Y) uma vez por ciclo empurrando para a frente, fios arrastam para trás, pétalas se fecham no pulso |
| dart (marcha `run`) | 0.8 s, loop | sino ~25° para a frente, pétalas coladas, núcleo mais forte, fios esticados para trás, giro lento no eixo Y |
| dive | 1,3 s | **preparação:** sobe e encolhe (`body` +3 px, `bell` escala 0,85 em XZ, pétalas fecham, fios recolhem, núcleo brilha forte) → **espiral:** giro de 360° no eixo Y com inclinação de 50° para a frente → **impacto:** pétalas explodem abertas, fios chicoteiam à frente → **recuperação:** volta a pairar, fios caindo |
| sting | 0,9 s | **preparação:** sino recua e inclina para trás (~12°), o fio longo R recua → **impacto 1:** R estoca → **impacto 2:** L estoca → **recuperação:** fios balançam, sino volta |
| hurt | 0,6 s | sino se contrai de uma vez (escala 0,8 e 8° para trás), núcleo estoura brilho, fios chicoteiam, volta amortecendo |

## Ataques e habilidades
Tempos de impacto compartilhados: constantes `DIVE_HIT = 0.70`, `STING_HIT_1 = 0.40`, `STING_HIT_2 = 0.60` no script, usadas na animação e no `tick` (= segundos × 20) do JSON.

| Ataque | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance / arco | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| `dive` (mergulho em espiral) | 0,0–0,55 | 0,70 | 0,70–1,30 | `min_range` 2,2, `max_range` 5,5; arco 120°, `reach` 0,9 | ×1,0 | sobe e encolhe, núcleo brilha forte, pétalas fecham, partículas de pólen girando | impulso: `lunge` para cima no tick 3 (~0,25), para a frente no tick 12 (~0,55); `knockback` 0,6, `lift` 0,15; `cooldown` 50 ticks |
| `sting` (ferroada dupla) | 0,0–0,35 | 0,40 e 0,60 | 0,60–0,90 | `max_range` 2,4; arco 80°, `reach` 0,8 | ×0,55 cada | recua e inclina para trás, fio R se arma; ponta do fio acende | `knockback` 0,1 e 0,3; `cooldown` 24 ticks |

- O jogo escolhe o golpe pelo alcance: acima de 2,2 blocos só o `dive` entra; abaixo, só o `sting`. Em 2,2–2,4 os dois valem e o sorteio decide.
- **Habilidades (`MobAbilities`):** nenhuma. `ground_slam`, `war_cry` e `frost_howl` não combinam com ele.
- **Voo (resolvido 2026-11-25):** o motor não tinha voo; foi adicionado `model.flight` no JSON (ver `MobDefinition.Flight`, `GeoRpgMob`). Texto antigo, já superado: o mob era de chão (`RpgMob` não tem voo nem pairo). O pairo é só visual: o modelo fica deslocado para cima do pé da hitbox, e o `lunge` com `up` dá um pulo curto. O mergulho "do alto" é simulado por esse pulo. Voo real (navegação aérea) seria Java novo, fora do que dá para fazer agora.

## Atributos e drops
- Vida 38, dano 8, defesa 1 (frágil, pouca vida e muito movimento), velocidade 0,20, `follow_range` 16, `movement` `{stroll 0.8, chase 1.15, return_home 1.2}`.
- Hitbox 0,8 × 1,5. `render_scale` 0,5 (k=2).
- XP 30, moedas 2–5.
- Drops (**a confirmar**, preciso saber quais itens existem para o Feérico): sugestão de pó brilhante (chance 0,6, 1–2) e uma pétala rara (chance 0,08). Hoje o JSON dos mobs da forja não tem drops, então começa sem eles se não houver item adequado.
- Marchas: `walk` (stride ≈ 1,1 blocos, ciclo 1,2 s) e `run` (stride ≈ 2,3 blocos, ciclo 0,8 s). O motor exige `stride` declarado, porque não há pé no chão para medir.

## Spawn
Sugestão (não gravar em save sem o usuário autorizar): zona nas ilhas suspensas, máximo 6 mobs, recarga longa, agrupado em 2–4. Só depois de achar a zona certa no mundo.

## Bestiário
Campânula que perdeu a haste. Flutua com a luz de dentro acesa e deixa pendurados cinco fios de pólen, dois deles longos e farpados. Mergulha em espiral sobre quem se aproxima das bordas das ilhas e fecha com duas ferroadas. Frágil: um bom golpe a derruba, mas quase nunca se deixa pegar parada.
