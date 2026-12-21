# Ficha: Explosão Arcana (`arcane_blast`), C4 da reforma do Mago

> Status: aprovada 2026-12-21 (C4) | prévia aprovada 2026-12-21 | instalada 2026-12-21 (Java do raio da conjuração
> sem compilar) | aguardando teste no jogo | a ficha da migração V2 (2026-11-27) está em
> `art/forge/out/fx/_installed_before_v2/skill_arcane_blast_ficha_migracao.md`; o JSON de antes, em `arcane_blast_c1.json`

> Desvios da ficha: o fechamento do eco é o **próprio selo** acendendo branco (o carimbo do Projétil não cabe: o
> decalque fixa a textura no raio da instância, então um carimbo pequeno dentro de um efeito de raio 4 mostraria só o
> miolo da textura). As rachaduras e o fechamento moram no efeito do pulso (é o mesmo selo); o eco só traz as lascas
> e o anel. Prévia da sequência inteira: `art/forge/out/fx/arcane_blast/previa.html`.

## Conceito
- **Uma frase:** um **selo rúnico**: o Mago carimba no chão um selo grande, com o mesmo traço do carimbo do Projétil,
  e o detona em dois tempos. No **pulso**, o selo se parte em lascas rúnicas que voam para fora empurrando o enxame.
  No **eco**, as lascas voltam ao centro, puxam de leve e o selo se fecha num clarão.
- **Quem conjura:** Mago (árvore, pede Projétil 2). **Barra:** a do jogador; continua na barra sugerida da classe.
- **Elemento e fantasia:** arcano, magia escrita. Paleta da família: branco `#f6f3ff`, lilás `#cbb8f0`, violeta
  `#8a74c9`, fundo `#4b3d7a`. Tudo somado. É a mesma linguagem do Projétil (runa, lasca, carimbo) em escala de área.
- **Papel em combate:** "sai de perto": a ferramenta de afastar quem encostou. Dano em área médio, controle de
  posição. A decisão que ela cria é a mesma de hoje: recuar na janela entre pulso e eco, ou ficar e acertar o
  aglomerado que o eco junta. No rank 3 o eco quase não puxa mais, e ela vira afastar de verdade.
- **Momento-assinatura:** o selo aceso no chão **estilhaçando** em lascas que correm até a borda, e as lascas
  **voltando** e fechando o selo num clarão.
- **Marcos no visual:** nenhum próprio (discreto, como no Projétil). O raio maior dos ranks 4 e 5 aparece sozinho,
  porque o efeito escala com o raio. O lento do rank 5 usa as partículas do próprio jogo.

## Jogo (o `skill()`), por rank (proposta calibrada na C3, `art/forge/lab/propostas/mage.json`)

| Rank | Dano por golpe (% do Poder Mágico) | Mana | Recarga | Raio | Marco |
|---|---|---|---|---|---|
| 1 | 35 + 35 | 14 | 7 s (140 ticks) | 4 | — |
| 2 | 38 + 38 | 14 | 6,5 s (130) | 4 | — |
| 3 | 41 + 41 | 15 | 6 s (120) | 4 | **empurra mais, o eco puxa menos** |
| 4 | 42 + 42 | 15 | 6 s | **4,5** | — |
| 5 | 44 + 44 | 16 | 6 s | **5** | **Lento II por 1,5 s** em quem o pulso pegou |

- **Conjuração:** 10 ticks (0,5 s), interrompível, como hoje.
- **Alvo:** `self`, cilindro de altura 3 nos pés, raio por rank (`target.radius`). O conjurador nunca é empurrado;
  regra de afetar padrão.
- **Pulso** (ativa 0, `id: pulse_hit` e `pulse_push`): dano `{"power": n}`, arcano, `oldstories:spell`, uma vez por
  alvo. Empurrão para fora, mais forte perto do centro: força `[[0, 0.5], [1, 0.2]]`, `lift` `[[0, 0.12], [1, 0.05]]`,
  `max_speed` 0,55 (os de hoje).
- **Eco** (ativa 12 = 0,6 s, `id: echo_hit` e `echo_pull`): o mesmo dano, de novo, uma vez por alvo (12 passa da
  invulnerabilidade de 10). Puxão para o centro, zero junto do conjurador: `[[0, 0], [0.4, 0.1], [1, 0.2]]`,
  `max_speed` 0,35.
- **Rank 3 (marco):**
  - **Pulso:** força `[[0, 0.75], [1, 0.35]]`, `lift` `[[0, 0.15], [1, 0.08]]`, `max_speed` 0,8.
  - **Eco:** `[[0, 0], [0.4, 0.04], [1, 0.08]]`, que quase não traz ninguém de volta.

  As curvas são pela distância dividida pelo raio, então valem igual com raio 5.
- **Rank 5 (marco):** `status` no dano do pulso: `minecraft:slowness`, amplificador 1, 30 ticks. Só quem o pulso
  pegou, que é quem foi empurrado.
- **Ranks no JSON:**
  - **`values`:** `events.pulse_hit.amount.power`, `events.echo_hit.amount.power`, `cost.mana`, `cooldown_ticks`,
    `target.radius`, `phases.cast.radius`, `events.pulse_fx.radius` e `events.echo_fx.radius`.
  - **`milestones`:** `"3"` (as três curvas e o `max_speed`) e `"5"` (`events.pulse_hit.status`).
  - **`notes`:** uma para cada um dos dois marcos.
- **Calculadora:** a C3 já conta os dois golpes em área com estes números; o laboratório lê `power`.

## Linha do tempo
Todos os ticks são constantes do `CONST`, lidas pelo `fx()`, pelo `skill()` e pelos sons.

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| conjuração | 0–9 | — | `arcane_blast_cast`, preso ao conjurador, **telegrafia vista por todos**. O **selo rúnico** no chão com o raio exato abre em 6 ticks e acende de lilás a branco (decalque, `essential`). Uma faixa de runas na borda gira devagar (`essential`). Poeira rúnica (`rune_mote`) sobe da borda; lascas pequenas sobem pelas pernas. | `arcane_blast_charge`, zumbido grave crescendo (`soft`) |
| pulso | ativa 0 | dano 1, empurrão, Lento no rank 5 | `arcane_blast_pulse`: o selo dá um **clarão** e se **parte**. O traço some e uma passada de rachaduras aparece por 3 ticks. **Anel** branco abre do centro à borda em 5 ticks (borda do decalque, `essential`). **Lascas rúnicas** (`rune_shard`) correm junto com o anel até a borda (`essential`), mais um leque de lascas soltas e uma batida leve de câmera. | `arcane_blast_pulse`, batida grave de cristal abafado; `amethyst_block.chime` tom 0,5, baixo |
| entre | ativa 1–11 | — | As lascas **pairam na borda**, girando devagar (as mesmas do pulso, que freiam na borda). O selo, apagado, volta a acender aos poucos, em lilás. Poeira rúnica puxada para dentro. | — |
| eco | ativa 12–15 | dano 2, puxão | `arcane_blast_echo`: as lascas **voltam** da borda ao centro em 4 ticks (`essential`), com um anel lilás fechando junto (`essential`). No tick 4 do eco, o **selo se fecha**: clarão pequeno no centro e o carimbo do Projétil (`rune_stamp`) abrindo pequeno no chão. | `arcane_blast_echo`, sucção curta com queda de tom (`soft`) |
| cauda | ativa 16 + recuperação 8 | — | O selo apaga girando; ficam umas runas subindo. | — |

## Visual
- **Essential:** o selo da telegrafia, a faixa de runas da borda, o anel do pulso e as lascas que vão, o anel do eco e
  as lascas que voltam.
- **Enfeite:**
  - clarões e o carimbo do fechamento;
  - o leque de lascas soltas e a poeira rúnica;
  - as rachaduras e a batida de câmera.
- **Cor:** a paleta do Projétil. Tudo somado; sem `light` pontual (o clarão é partícula curta).
- **Texturas:**
  - **Nova:** `fx/rune_seal`, o selo grande. Aro duplo na borda exata do raio, faixa de runas entre os aros, estrela
    de seis pontas, círculo interno com 3 runas grandes. É o mesmo traço do `rune_stamp`, com mais detalhe porque cobre
    8–10 blocos.
  - **Nova:** `fx/rune_seal_cracks`, as rachaduras do pulso.
  - **Reaproveitadas do Projétil:** `rune_shard`, `rune_mote` e `fx/rune_stamp`.
  - **Barreira:** `arcane_circle`, `arcane_wash` e `arcane_glyph` continuam para ela até a vez dela. As funções vão
    para o `arcane_legacy.py`.
- **Orçamento:** < 400 vivas no pico (pulso).
- **Avisos aceitos:** dois clarões curtos (pulso e fechamento do eco); batida leve de câmera no pulso, a de hoje.

## Som
Tudo pela receita `arcane` com `soft=1` (a lição do Projétil: centro do som perto de 1 kHz, quase nada acima de 2 kHz).

| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `arcane_blast_charge` | `arcane` kind `loop`, `soft=1`, mais grave e mais longo que o do Projétil | sustain | conjuração | 1 |
| `arcane_blast_pulse` | `arcane` kind `hit`, `soft=1`, pesado | impact | pulso | 4 |
| `arcane_blast_echo` | `arcane` kind `shot`, `soft=1`, com queda de tom | impact | eco | 4 |

Vanilla por cima: `block.amethyst_block.chime` no pulso com tom 0,5 e volume 0,25. Sai o `experience_orb.pickup` do
eco, que é agudo e brigava com o pedido de som menos estridente.

## Lacunas do motor
1. **Raio no efeito da conjuração** (Java pequeno, aprovado na escolha do raio por rank):
   - **Java:** `phases.<fase>.radius` (opcional, -1 = o raio de projeto, como hoje) em `SkillTimeline.Phase`;
     `SkillRun` o passa ao `playFx`.
   - **QA:** o `qa.py` aceita o campo.

   Sem isso, o selo da telegrafia ficaria com raio 4 enquanto o golpe pega 5. Os efeitos do pulso e do eco já aceitam
   `radius` no evento `fx`.
2. Nada mais: `damage` com `status`, `push`, `pull` e ids de evento para os ranks já existem.

## Teste no jogo
1. **Rank 1:** `/reload` sem erro. Mago com Projétil 2 aprende a Explosão: 14 de mana, 7 s de recarga, raio 4.
2. **A skill inteira:** zumbis e porcos em volta, usar a skill.
   - **Conjuração:** 0,5 s de selo abrindo no chão, que se vê de fora.
   - **Pulso:** o selo estala, lascas correm até a borda e os mobs são empurrados com ~35% do Poder Mágico de dano.
   - **Eco:** 0,6 s depois as lascas voltam, os mobs são puxados de leve e levam o segundo golpe.
3. **Borda da área:** um mob a 4,5 blocos não é afetado; um a 3,9, sim. O conjurador não se move.
4. **Rank 3:** o empurrão joga mais longe e o eco quase não traz de volta.
5. **Rank 4:** o selo abre maior (4,5) e pega quem está a 4,4.
6. **Rank 5:** raio 5. Os empurrados ficam lentos ~1,5 s (partículas de lentidão), e o selo bate com a área.
7. **Leitura em baixa e de noite:** `/osfx qualidade baixa` mantém o selo, as lascas e os anéis. De noite, brilha sem
   estourar.
