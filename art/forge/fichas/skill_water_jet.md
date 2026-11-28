# Ficha: Jato d'Água (`water_jet`)

> Status: aprovada em 2026-11-27 | prévia e som aprovados | instalada em 2026-11-27 (migração V2, seção 11) | aguardando teste no jogo
> Desvio: o impacto é virado pelo ricochete **no plano** (o motor vira efeitos só no horizontal): no chão o leque
> espirra para a frente e a coroa sobe; na parede, volta.

## Conceito
- **Uma frase:** o Elementalista estende a mão e dispara um jato de água comprimida que corre reto, deixando uma fita
  de água no ar, e estoura num respingo que encharca o alvo.
- **Quem conjura:** Elementalista. **Barra:** sim, 2ª posição (já está lá; id mantido, decisão 14).
- **Elemento e fantasia:** água; "água sob pressão", não bolha mágica. Água limpa, translúcida, com reflexo claro.
- **Papel em combate:** golpe barato e rápido à distância que **molha** (prepara a reação do Lamaçal: terra em alvo
  molhado). É o "jab" da barra.
- **Momento-assinatura:** a fita d'água esticada atrás da cabeça do jato, ainda pingando no caminho depois que o jato
  passou, e o leque de respingo no impacto.
- **Referências:** o Jato de hoje (projétil sem modelo, rastro de respingos do vanilla, impacto `fx/water_burst` V1).

## Jogo (o `skill()`): igual ao de hoje, no formato V2
- **Custo e recarga:** 8 de mana, 40 ticks. Sem conjuração (instantâneo).
- **Alvo:** projétil na direção da mira, sem gravidade, velocidade **1,2** bloco/tick (era 1,8; ajustada depois da prévia: rápido demais para acompanhar), vida de 40 ticks (48 blocos);
  acerta um alvo (raio 0).
- **Dano:** 6 + 1,2 por INT, elemento água, `indirectMagic` (como hoje).
- **Status:** Molhado por 160 ticks (o corpo já tem visual V2: `wet_body`).
- **Afeta:** regra padrão (não fere jogador nem NPC; criativo nunca).

## Linha do tempo
| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| disparo | 0 | projétil nasce na mira | `water_jet_cast`: borrifo curto saindo da mão para a frente (cone estreito de gotas e névoa), anel d'água pequeno no ar | disparo: jorro de pressão curto ("tchsss") + `entity.player.splash` baixo, tom alto |
| voo | 0 até acertar (≤ 40) | — | `water_jet_flight`, preso ao projétil: **fita d'água** (essential) de ~3 blocos atrás da cabeça, larga na frente e afinando, textura de água correndo para trás; cabeça mais densa com névoa; **gotas soltas ao longo de todo o caminho** que caem com gravidade e quicam no chão; a fita termina de sumir em ~6 ticks depois que o jato acaba | laço de água correndo, baixo, preso ao projétil |
| impacto | tick do acerto | dano + Molhado | `water_jet_impact` orientado pela face atingida (no mob: contra o voo): leque de respingo (essential), gotas grossas caindo, névoa, anel no chão; **mancha molhada** escura no chão sob o impacto que seca em ~3 s | respingo forte + `entity.generic.splash` (tom 1,4, como hoje) |
| corpo | 160 ticks | Molhado | `wet_body` (já existe) | — |

## Visual
- **Essential:** a fita (a leitura do jato em voo) e o leque do impacto.
- **Enfeite:** gotas no caminho, névoa, anel, mancha molhada, borrifo da mão.
- **Cor e luz:** tudo **translúcido com a luz do mundo** (água não brilha): corpo `#3f9fb5`, borda clara `#bfeff0`,
  fundo `#1f5f78`. Reflexo é passe translúcido claro rolando, não aditivo.
- **Orçamento:** baixo (< 250 partículas vivas por jato; o jab é usado muito).

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `water_jet_shot` | `water` (receita nova) kind `shot` | impact | disparo | 4 |
| `water_jet_rush` | `water` kind `loop` | sustain | voo (laço, baixo) | 1 |
| `water_jet_splash` | `water` kind `splash` | impact | impacto | 4 |
Vanilla por cima: `entity.generic.splash` (tom 1,4) no impacto, como hoje. A receita `water` é nova: vai para
audição antes (água é tom que sobe rápido e bolhas pequenas, o oposto da lama).

## Lacunas do motor (Java, sem compilar; o usuário testa)
Encanamento comum aos projéteis; **cada skill continua com o visual dela** (o Jato, a Lança de Pedra e os arcanos
terão efeitos próprios, desenhados cada um na sua ficha).
1. **Visual de voo no cliente:** o evento `projectile` ganha `"fx": "oldstories:<id>_flight"`. O `SpellProjectile`
   sincroniza o id, a semente e o tick de início (como a `SpellZone`) e o cliente prende um `FxInstance` a ele. Quando o
   projétil some, o efeito é solto (toca a cauda, sem cortar). Sem `fx`, o projétil continua com o rastro antigo por
   elemento (os outros três até migrarem).
2. **Impacto V2:** com `fx`, o `fx_impact` vira efeito V2 (`FxPlayPayload`), com a direção = normal da face atingida
   (bloco) ou o contrário do voo (mob). O som e as partículas fixas no Java saem nesse caso (o som vem do efeito).
3. **Emissão ao longo do caminho:** a 1,8 bloco/tick, partícula emitida só na posição do tick deixa buracos. Campo novo
   na camada de partícula, `"along_path": true`: os pontos do tick são repartidos no segmento entre a posição anterior
   e a atual. Espelho em `sim.py`.
4. **Camada nova `ribbon`** (fita): guarda as últimas posições da instância (amostras por quadro, interpoladas), monta
   uma tira virada para a câmera ao longo do caminho, com largura e alpha por curva ao longo do comprimento, textura com
   UV correndo, tipo translúcido ou somado. Genérica: serve para qualquer coisa que corre (o arcano talvez somado, a
   pedra talvez nem use). Espelho em `sim.py` para a prévia.

## O QA deve avisar de propósito
- Nada de clarão nem tremor. Se avisar "área visual > área de jogo" no impacto, é respingo (área de jogo = 1 alvo).
