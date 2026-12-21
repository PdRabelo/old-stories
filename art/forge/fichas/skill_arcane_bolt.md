# Ficha: Projétil Arcano (`arcane_bolt`), C4 da reforma do Mago

> Status: aprovada 2026-12-21 (C4) | prévia aprovada 2026-12-21 (depois de som menos estridente e tiro mais lento) |
> instalada 2026-12-21 (Java das cargas e do atravessar sem compilar) | aguardando teste no jogo | a ficha da migração V2 (2026-11-27) está em
> `art/forge/out/fx/_installed_before_v2/skill_arcane_bolt_ficha_migracao.md`

## Conceito
- **Uma frase:** uma **seta rúnica**: a própria runa, branca com sombra lilás, gira no ar puxando um fio fino de luz,
  e no alvo se parte em lascas e carimba um círculo rúnico no plano atingido.
- **Quem conjura:** Mago (raiz da árvore, `skill_tree/mage.json`); é o tiro de base do Arcanista. **Barra:** a do
  jogador (árvore de skills, C1/C2); continua na barra sugerida da classe.
- **Elemento e fantasia:** arcano, magia pura e escrita, sem elemento. Paleta da família arcana (decidida em
  2026-12-21): **branco com violeta pálido**, nada de azul (água e gelo). Luz somada, contida (é o jab).
- **Papel em combate:** o tiro de base, barato e instantâneo, **sem spam**: recarga própria e mana de verdade
  (C3). Tapa-buraco da rotação no começo; no fim é a raiz do Arcanista.
- **Momento-assinatura:** a runa girando no voo e o carimbo rúnico que abre e some no plano atingido.
- **Marcos no visual (discretos):** rank 3, uma runa pequena orbita a mão enquanto há carga guardada; rank 5, o tiro
  atravessa o primeiro alvo soltando lascas e segue.

## Jogo (o `skill()`), por rank (proposta calibrada na C3, `art/forge/lab/propostas/mage.json`)

| Rank | Dano (% do Poder Mágico) | Mana | Recarga | Alcance | Marco |
|---|---|---|---|---|---|
| 1 | 40 | 7 | 2,0 s (40 ticks) | 6 | — |
| 2 | 44 | 7 | 1,9 s (38) | 8 | — |
| 3 | 48 | 8 | 1,8 s (36) | 10 | **2 cargas** (a recarga enche uma por vez) |
| 4 | 49 | 8 | 1,8 s | 12 | — |
| 5 | 52 | 9 | 1,8 s | 14 | **atravessa 1 alvo** |

- **Alvo:** projétil reto na mira, velocidade **0,9 bloco/tick** (18 blocos/s; era 1,4, rápido demais para o olho,
  pedido do usuário na prévia), sai da mão (`muzzle`), acerta um alvo
  (dois no rank 5, nunca o mesmo duas vezes). Instantâneo.
- **Dano:** `{"power": n}` (sai o `base` + `per_int`), elemento arcano, tipo `indirectMagic` como hoje. Sem estado.
- **Ranks no JSON:** `values` para `events.bolt.damage.power`, `cost.mana`, `cooldown_ticks`, `events.bolt.range`;
  `milestones` `"3": {"charges": 2}`, `"5": {"events.bolt.pierce": 1}`; `notes` dos dois marcos.
- **Alcance e atenção (seção 6.3):** 14 no rank 5, abaixo do 1,5 × `follow_range` de todo mob menos os quatro de 9–10
  (pendência 4 da spec, antes da C5).

## Linha do tempo
| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| disparo | 0 | projétil nasce; gasta 1 carga | `arcane_bolt_cast`: lascas brancas para a frente e um anel lilás pequeno na mão | `arcane_bolt_shot` (o de hoje, mais baixo) |
| voo | 0 até acertar (≤ alcance / 1,4) | — | `arcane_bolt_flight`: **runa** branca girando (sprite, `essential`), **fio** fino branco → lilás (`ribbon`, `essential`), 2–3 glifos minúsculos soltos no caminho que somem em ~6 ticks | `arcane_bolt_hum` |
| acerto | tick do acerto | dano | `arcane_bolt_impact` virado pela face: clarão curto pequeno, **carimbo rúnico** (decalque somado: círculo com runas, abre e gira, some em ~12 ticks, `essential`), **lascas** da runa em leque | `arcane_bolt_hit` |
| atravessa (rank 5) | tick do 1º acerto | dano no 1º, o tiro segue | `arcane_bolt_pierce`: lascas passando pelo alvo na direção do voo, sem carimbo | `arcane_bolt_hit` baixo |
| carga guardada (rank 3+) | enquanto as cargas estão cheias | — | `arcane_bolt_charge`, preso ao conjurador: uma runa pequena orbitando a mão, devagar; solta quando a carga é gasta | `arcane_bolt_charge` (tinido curto e baixo ao encher) |

## Visual
- **Essential:** a runa e o fio no voo; o carimbo no acerto.
- **Enfeite:** glifos no caminho, lascas, clarão, anel do disparo, runa da carga.
- **Cor:** branco `#f6f3ff` (miolo), lilás `#cbb8f0` (corpo), violeta `#8a74c9` (sombra), fundo `#4b3d7a`. Tudo somado,
  sem `light` no voo (lição do jab: luz presa ao tiro enche a tela).
- **Texturas novas:** `arcane_rune` (redesenho: 4 runas brancas de traço grosso, legíveis a 0,3 bloco),
  `arcane_shard` (lascas), `fx/arcane_glyph` (carimbo: círculo duplo com runas na borda), `fx/arcane_bolt_trail`
  (fio liso, sem zigue-zague: a runa já é o "nervoso").
- **Orçamento:** < 120 vivas por tiro.
- **Avisos aceitos:** clarão curto no acerto (pequeno, 1 transição).

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `arcane_bolt_shot` | `arcane` kind `shot` (aprovado) | impact | disparo | 4 |
| `arcane_bolt_hum` | `arcane` kind `loop` (aprovado) | sustain | voo | 1 |
| `arcane_bolt_hit` | `arcane` kind `hit` (aprovado) | impact | acerto e atravessa | 4 |
| `arcane_bolt_charge` | `arcane` kind `shot`, mais agudo e curto | ui | a carga enche | 2 |
Volumes do jab: ~0,4 (lição). Sem receita nova, mas a `arcane` ganhou `soft` (0 a 1): na primeira prévia o usuário
achou o cristal estridente (centro do som em 2,8–3,5 kHz); com `soft=1` o centro vai a 0,8–1,1 kHz, quase nada
acima de 2 kHz. A Explosão e a Barreira seguem com `soft=0` (o som de antes) até a vez delas.

## Lacunas do motor (feitas em 2026-12-21, Java sem compilar; previstas na spec, seção 6.1)
1. **Cargas** (genérico): `"charges": n` na skill; a recarga enche uma por vez; `SkillState` guarda cargas e o tick
   da próxima; a barra mostra o número no ícone e escurece só sem carga. `"charge_fx"`: efeito preso ao conjurador
   enquanto as cargas estão cheias, solto quando uma é gasta (`FxReleasePayload`). Serve também ao Piscar (rank 5).
2. **Atravessar** (genérico): `"pierce": n` no projétil; o tiro segue depois de acertar até n alvos a mais, nunca o
   mesmo duas vezes; `"fx_pierce"` no acerto que atravessa. Serve à Lança (rank 3) e à Lâmina (rank 5).
3. `"power"` no dano do projétil: já existe (C1).
4. **Giro na `light`** (`spin`, radianos por tick no plano da tela): a runa do voo é um quadro só que acompanha o
   tiro; partícula renasce a cada tick e não giraria contínuo. Java (`FxLightLayer`), simulador e prévia.
5. **Bot do laboratório lê `power`** (`cerebro.kit`, `Kit.java`): sem isso ele daria dano zero ao Projétil.

## Teste no jogo
1. `/reload` sem erro; Mago com `/oldstories skill learn oldstories:arcane_bolt`: rank 1, 7 de mana, 2 s de recarga,
   alcance 6.
2. No ar: a runa gira e o fio é branco com fim lilás, sem luz grande perto da câmera; no zumbi, o carimbo abre no plano
   atingido e as lascas saem; dano ~40% do Poder Mágico (com o cajado e INT 9: ~13).
3. Subir para o rank 3 (`skill points add`, `learn` mais duas vezes): o ícone mostra **2**; dois tiros seguidos, o ícone
   vai a 0 e escurece; a primeira carga volta em 1,8 s. Com as duas cheias, a runa pequena orbita a mão (terceira
   pessoa) e some no tiro.
4. Rank 5: dois zumbis em fila: o primeiro solta lascas, o tiro segue e acerta o segundo; alcance 14.
5. `/osfx qualidade baixa`: runa, fio e carimbo ficam. Noite: brilha sem estourar.
