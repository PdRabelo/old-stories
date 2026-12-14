# Ficha: Ceifador de Restolho (`stubble_reaper`)

> Status: aprovada em 2026-12-14

## Direção de movimento (pedido do usuário na aprovação)
Movimento **travado e antinatural**, de boneco: longos instantes **totalmente parado** (nem respiração, nem
balanço do corpo; só a palha e as abas do saco se mexem com o vento) e de repente um **estalo** brusco para a
próxima pose, sem amortecer, e trava de novo. Pense em stop-motion com quadros faltando: chaves com easing em degrau
(segura, salta em 1 a 3 quadros, segura), cabeça que gira em estalos e às vezes passa do ponto e corrige, membros
que chegam antes do corpo. A passada é rígida e em solavancos; a corrida é um tropel desengonçado e inclinado. A
telegrafia aproveita o contraste: **antes de cada golpe ele congela** por um instante, e o golpe sai como um
estalo. Os penduricalhos (palha, saco, chapéu) são a única coisa "natural" nele, o que reforça o estranhamento.

## Conceito
- **Uma frase:** uma armação de guarda-colheita do Antigo Império, de bronze, desenterrada pelo arado, vestida de
  palha e chapéu pelos lavradores e plantada como espantalho no meio da lavoura. O núcleo dela nunca apagou.
- **Papel:** elite. **Nível:** 6 (acima do Capitão Saqueador, que é 5, e abaixo da Gárgula de Torre, que é 7).
- **Impressão no jogador:** inquietação e depois respeito. Primeiro "aquele espantalho mexeu", depois uma luta de
  distância em que cada golpe tem um lugar seguro, e o lugar seguro muda.
- **Onde vive:** Campina do Reino, nas lavouras de trigo e cevada longe da vila, nos sítios abandonados e nos campos
  em volta da ruína colossal. **Um por lavoura**, sempre parado no meio do campo como espantalho. Pode dividir o campo
  com o espantalho decorativo (`scarecrow`): de longe os dois têm a mesma cruz e o mesmo chapéu, e o jogador aprende a
  desconfiar.
- **Natureza (GDD §9.1):** Construto (primária), sem secundária. Rampas: Ferro e Pergaminho, com acento Véu (o
  núcleo). A palha e o chapéu são roupa, não corpo: Terra entra como "coisa feita à mão" (aviso de dominantes fora da
  natureza esperado e justificado).
- **Lore:** curta. O Império fez guardas de colheita: armações altas que vigiavam os campos e ceifavam quem roubava
  grão. Quando o Império caiu elas pararam e foram enterradas pelo tempo. Hoje o arado ainda acha uma de vez em quando,
  e o lavrador, sem saber o que é, aproveita a cruz de bronze para o espantalho. Na maioria das vezes não acontece
  nada.
- **Referências:** nenhuma imagem. Espantalho clássico de cruz, ceifador de foice, armações de bronze de autômato
  antigo. O espantalho decorativo da casa (`art/forge/fichas/item_scarecrow.md`) é a "rima" visual: mesma cruz e
  mesmo chapéu de aba larga, mas este é **mais alto, mais magro e de pernas de metal**.

## Forma
- **Plano de corpo e tamanho:** bípede (`body="biped"`), alto e magro, ~2,8 blocos de altura (45 px) com o chapéu,
  ~2,6 de envergadura na pose de cruz. Hitbox ~0,9 × 2,7. Escala no JSON 1,0.
- **Silhueta:** de longe, a **cruz de espantalho com chapéu de aba larga**. De perto, as diferenças: uma foice
  comprida pendurada do braço direito, pernas finas de bronze aparecendo sob a barra de palha, e o tronco que é uma
  gaiola de costelas de bronze recheada de palha.
- **Proporções:** pernas longas (~45% da altura) de bronze articulado, tronco curto e estreito (~30%) com uma
  **travessa de ombros larga** (a "canga" da cruz), braços longos e finos (até o joelho), cabeça pequena de saco
  (~12%) sob um chapéu grande. Postura ereta e rígida, um pouco inclinada para frente quando caça.
- **Ponto focal:** a **cabeça**. Sob o saco de aniagem rasgado há uma máscara de bronze com **uma fenda de olho
  acesa em Véu** que aparece pelos rasgos do saco, na sombra da aba do chapéu. O **núcleo** (cristal do Véu entre as
  costelas do peito, visto pelos vãos da palha) é o segundo ponto, mais fraco. Na fase 2 o núcleo fica exposto e
  vira o foco.
- **Onde vai o detalhe:** (1) a cabeça (saco com costura e rasgos, máscara por baixo, fenda acesa, chapéu surrado
  com a aba caída de um lado e um furo de bicada de corvo); (2) a foice (cabo de madeira com anéis de
  bronze, lâmina longa e curva em `taper_chain`, fio claro, dentes de serra perto do cabo); (3) o tronco (costelas de
  bronze, palha saindo em tufos de cards, corda amarrando a camisa velha).
- **Elementos marcantes:** camisa de linho remendada e rasgada sobre a gaiola; barra de palha na cintura caindo
  como saia até o meio da coxa; tufos de palha nos punhos; pernas de bronze com joelhos de esfera e pés de três dedos
  como garra; corda no pescoço; azinhavre (verde do bronze velho) nas juntas.
- **Orçamento:** ~160 cubos, ~55 ossos (elite: 100–180).

### Estrutura (px de modelo, +Y para cima, frente −Z)
| Parte | Cubos | Notas |
|---|---|---|
| Pelve e barra de palha | 14 | `pelvis`; saia de palha em cards (`straw_skirt_*`, penduricalhos com `hang` + `follow_through`) |
| Tronco (gaiola, núcleo, camisa) | 26 | `spine`, `chest`; costelas de bronze, núcleo de Véu (tag `glow`), camisa em placas finas com rasgos (alpha) |
| Travessa dos ombros | 6 | `yoke`, a "canga" da cruz que passa dos ombros |
| Pescoço, cabeça e chapéu | 26 | `neck`, `head` (máscara, fenda, saco por cima com rasgos), `hat` (aba larga, copa amassada; `hang` leve) |
| Braço da foice (direito) | 10 | `arm_R`, `forearm_R`, `hand_R` |
| Foice | 14 | `scythe` (cabo 26 px com 2 anéis), `blade_1..4` (`taper_chain` curva) |
| Braço esquerdo | 12 | `arm_L`, `forearm_L`, `hand_L` com 3 dedos de bronze (2 segmentos cada) |
| Pernas (2) | 2 × 10 | `thigh`, `knee` (esfera), `shin`, `foot` + 3 dedos-garra |
| Palha solta | ~24 | tufos em cards nos punhos, no peito, nas costas e sob o chapéu (somem na fase 2) |

## Cor
- **Rampas da casa:** primária Ferro (bronze derivado), secundária Pergaminho (linho, aniagem), Terra (palha,
  madeira do cabo, corda), acento Véu (núcleo e fenda).
- **Derivações (modo `free`):**
  - bronze = Chama "Ouro velho" bem dessaturado e escurecido, puxado para Ferro, com **azinhavre** (Campo "Broto"
    dessaturado, puxado para Véu) nas juntas e frestas (`edge_ao` invertido nas cavidades); polido nas arestas que
    mais se mexem (joelho, fio da lâmina);
  - palha = Terra "Palha" com fios irregulares (`strands`), pontas mais claras e queimadas de sol, base suja;
  - linho e aniagem = Pergaminho dessaturado e sujo de terra na barra, costuras em Terra escura;
  - lâmina = Ferro "Aço" com fio "Fio" claro e ferrugem em manchas perto do cabo;
  - núcleo e fenda = Véu "Cristal" → "Lume", ponto mais claro no centro.
- **Brilho:** só a fenda do olho e o núcleo (tag `glow` + `glowmask`), cada um com um `m.halo` pequeno que **sobe na
  telegrafia**. Um halo fino no fio da lâmina acende na preparação da Ceifa (é o aviso visual principal).
- **Fase 2:** variante de textura `bare` (sem a camisa, bronze mais exposto, núcleo mais forte); a palha some por
  escala zero nos ossos de palha (animação `phase2`).
- **Evitar:** espantalho fofo (boca costurada sorrindo, olhos de botão); bronze dourado demais (vira estátua de
  troféu); palha uniforme (vira tábua); Véu espalhado pelo corpo (perde o foco).

## Articulações
`root` → `pelvis` (+ `straw_skirt_1..6`) → `spine` → `chest` (+ `core`, `shirt_*`, `straw_chest_*`) → `yoke` →
`neck` → `head` (+ `sack_flap_L/R`, `hat`) · `arm_R` → `forearm_R` → `hand_R` → `scythe` → `blade_1..4` ·
`arm_L` → `forearm_L` → `hand_L` → `finger_1..3` (2 segmentos) · `thigh_L/R` → `shin_L/R` → `foot_L/R` (+
`toe_*`).
Pés com `step_cycle` + `leg_ik`; saia de palha, abas do saco e chapéu com `hang` + `follow_through`.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| perch | 4,0 s loop | Pose de espantalho: braços abertos na cruz, cabeça caída para um lado, foice pendurada reta do punho direito, pés juntos. Só a palha balança ao vento (quase nada). |
| wake | 1,6 s | A cabeça se ergue de estalo, a fenda acende, os braços descem da cruz rangendo (um de cada vez), a foice gira na mão e para em guarda. Palha cai em volta. |
| recover | 2,4 s | Volta à cruz devagar, rangendo: o braço esquerdo sobe tremendo, depois os dois, e a cabeça tomba por último (cai com `easeInQuad`, assenta com `easeOutBack`). |
| idle | 3,0 s loop | Em guarda, inclinado para frente, a foice baixa atrás do corpo; o peso troca de perna; a cabeça vira em estalos curtos (como quem procura). |
| walk | 1,3 s loop | Gingado mole de espantalho: quadril balança, gira e inclina em seno, o tronco contra-gira, o braço esquerdo pendula; a foice vai em pé na mão. Só a cabeça dá trancos (vira num estalo e volta). |
| run | 0,64 s loop | Corpo bem inclinado, passadas compridas, a foice arrastada atrás; braços, tronco e cabeça soltos em seno junto com as pernas (nada travado). |
| kick | 0,85 s | Chute de sola com a perna esquerda (ver ataques). |
| reap | 1,8 s | Ceifa larga (ver ataques). |
| hook | 1,6 s | Passada da foice (ver ataques). |
| stake | 2,4 s | Estaca (habilidade, ver ataques). |
| reap_double | 1,8 s | Fase 2: ceifa de ida e de volta. |
| whirl | 2,0 s | Fase 2: roda de ceifa. |
| break | 2,5 s | Transição para a fase 2: treme, o núcleo pulsa, a palha estoura para fora. |
| phase1 / phase_break / phase2 | — | Controlador de fase: `phase2` zera a escala dos ossos de palha e da camisa. |
| hurt | 0,5 s | Tranco para trás, o chapéu sacode, a palha solta. |

## Ataques e habilidades
Tempos em segundos a partir do começo da animação. O instante de impacto é constante única no script (animação e
JSON).

| Ataque | Preparação | Impacto | Recuperação | Alcance / arco | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| **Chute** (`kick`) | 0,35 | 0,40 | 0,45 | 0 a 1,2 bloco / 90° | 0,6× | o joelho esquerdo sobe e o corpo recua; rangido de metal | joga o jogador para cima e ~4 blocos para trás: de volta de volta para a zona da foice. Depois do chute ele abre distância (`spacing`) e emenda a Ceifa |
| **Ceifa** (`reap`) | 0,9 | 1,0 | 0,8 | 1,2 a 2,6 blocos / **240° à frente** | 1,3× | a foice vai para trás do corpo, o pé de trás planta, o fio da lâmina acende (halo) e um **som de lâmina na pedra de amolar** sobe; a mira trava 0,3 s antes | empurrão médio. **Lugar seguro: atrás dele** (os 120° de trás) ou fora do alcance. Na recuperação a lâmina fica enterrada no chão: janela para bater |
| **Passada da foice** (`hook`) | 0,6 | 0,9 | 0,7 | 4 a 8 blocos (investida mirada) / 70° | 1,0× | agacha, a foice vai à frente na horizontal, a fenda pisca | avança ~4 blocos e golpeia de cima. É o que impede o jogador de só fugir da Ceifa |
| **Estaca** (`stake`, habilidade `ground_slam`) | 1,3 | 1,3 | 1,1 | círculo de 3,5 blocos em volta dele / 360° | 18 | ergue a foice com as duas mãos sobre a cabeça; o **círculo marca o chão** e cresce; o núcleo brilha forte | crava a foice no chão: o chão levanta em anel (efeito V2) e empurra. Fica **preso 1,1 s puxando a foice**: a melhor janela da luta. Recarga 12 s, dispara a até 4 blocos |
| **Ceifa dupla** (`reap_double`, fase 2, troca a Ceifa) | 0,7 | 0,75 e 1,35 | 0,45 | 1,2 a 2,6 / 240° e depois 360° | 1,1× cada | igual à Ceifa, mais rápida, e o corpo **já torce de volta** depois do primeiro corte | o segundo corte volta pelo outro lado e pega quem foi para trás dele. **Fase 2 ensina a sair do alcance, não a dar a volta** |
| **Roda** (`whirl`, fase 2) | 0,6 | 0,7 e 1,3 | 0,7 | 0 a 2,8 blocos / 360°, em área | 0,9× cada | agacha e gira a foice sobre a cabeça com um assobio crescente | dois giros completos; depois ele cambaleia tonto (0,95 s). É o primeiro golpe da fase 2 |

**Ritmo:** o Chute serve para devolver o jogador à faixa da Ceifa; a Passada fecha a distância de quem fugiu; a
Estaca castiga quem fica colado e abre a janela grande. Quem lê bem passa a luta atrás dele ou na borda do alcance.

**Fase 2** (`model.phases`, 50% da vida): o golpe em curso é cancelado; `break` (2,5 s, sem levar dano): treme, o
núcleo pulsa três vezes, a camisa rasga e **a palha estoura para fora** em `burst_tick` (1,4 s) com partículas de
palha, estalo de metal e empurrão de 4 blocos. Troca para a textura `bare`; a Ceifa sai, entram a Ceifa dupla e a
Roda (abre com a Roda); intervalo entre golpes × 0,7. Sem a palha ele fica mais magro e mais rápido nos golpes, não no
andar.

Habilidades: só `ground_slam` (a Estaca), com cor do círculo em Véu (borda `[0.31, 0.69, 0.70]`, preenchimento
`[0.16, 0.44, 0.50]`) e um efeito V2 de anel (`oldstories:reaper_stake`, a fazer na forja de efeitos, como o
`gargoyle_slam`). Nada de Java novo.

**Poleiro dormente** (`model.dormant`): nasce em `perch`; acorda com um jogador a 7 blocos na horizontal (ou com
dano), toca `wake` por 32 ticks com um rangido longo de metal e um farfalhar de palha. Volta ao ponto depois de 8 s
sem alvo (`rest_ticks` 160), toca `recover` e vira espantalho de novo. Desiste a mais de 22 blocos do poleiro,
regenerando 5% da vida por segundo na volta. Voltando com a vida cheia, volta à fase 1.

## Atributos e drops
- Vida 210 · dano 14 · defesa 12 · resistência 8 · velocidade 0,24 (anda devagar; as investidas fazem a distância) ·
  perseguição 24 blocos · `movement`: passeio 0,7, perseguição 1,2.
- XP 120 · moedas 8 a 18.
- Drops: trigo (60%, 1 a 3), sucata de metal `oldstories:metal_scrap` (40%, 1 a 2), pó do Véu
  `oldstories:veil_dust` (20%, 1), como resto do núcleo.

## Spawn
Sugestão (só gravar no save com autorização):
`<mundo>/oldstories/spawn_zones/<lavoura>.json`: um `stubble_reaper` por lavoura, no centro do campo, máximo 1,
recarga de 15 min depois de morto. Começa dormente, então a zona só precisa do ponto.

## Bestiário
**Conceito.** O arado ainda acha, de vez em quando, uma armação de bronze do Império enterrada no campo. O lavrador
veste a cruz com uma camisa velha e um saco, põe um chapéu e finca no meio do trigo. Quase sempre não acontece nada.

**Em combate.** Parado como espantalho até alguém chegar a 7 blocos. Anda devagar e luta pela distância. *Ceifa*
(1,2 a 3,8 blocos): leva a foice para trás com um som de lâmina sendo amolada e o fio acende; corta 240° à frente.
Atrás dele é seguro. *Chute* (colado): empurra de volta para dentro da Ceifa. *Passada da foice* (4 a 8 blocos):
avança e golpeia de cima. *Estaca* (habilidade): ergue a foice, um círculo marca o chão e ele a crava, levantando o
chão em anel; fica preso puxando a foice. **Na metade da vida** a palha estoura, o núcleo fica exposto e a Ceifa passa
a voltar pelo outro lado: ir para trás não salva mais. Abre a fase com a *Roda*, dois giros em volta de si.

**Drops.** Trigo, sucata de metal, pó do Véu. XP 120, moedas 8 a 18.

## Notas da animação (fase 4, 2026-12-14)
O que mudou em relação ao texto acima, e por quê:
- **Golpes duplos com 12 ticks entre os impactos** (Ceifa dupla 0,75 e 1,35; Roda 0,70 e 1,30): o jogo trata dois
  acertos a menos de 10 ticks como um só.
- **A Roda é um giro de ida e volta** (uma volta inteira para a esquerda, trava de costas, desgira), com os braços
  abertos na cruz, e não "dois giros completos": a lição do loop proíbe 360° contínuo, e a cruz rima com o poleiro.
- **Ceifa dupla:** o segundo corte é 360° (pega quem foi para trás), como o texto da fase 2 pede.
- **Andar e correr:** 1,3 s e 0,64 s, medidos pela velocidade de passeio (1,22 b/s) e de perseguição (3,58 b/s); as
  pernas não alcançavam o chão com passadas maiores.
- **Em guarda** é o repouso aprovado na forma (foice em pé na mão direita), não a foice baixa atrás do corpo.
- **O fio da lâmina acende** com centelhas de Véu ao longo do fio durante a trava da Ceifa (partículas do golpe), não
  com halo: o halo não liga e desliga pelo JSON.
- **Alcance da Ceifa 1,2 a 3,4 blocos** (o que a lâmina alcança de fato), não 3,8.
- **Cabo da foice 3 px mais curto embaixo:** o pé do cabo afundava no chão sempre que o corpo abaixava.
- **Fase 2:** a textura `bare` deixa transparentes a palha, a camisa e as mangas; o controlador de fase faz a palha
  voar e sumir (escala) no estouro.
- **Efeito V2 `oldstories:reaper_stake`** ainda não existe: a Estaca sai com partículas (poeira em disco, anel de Véu,
  torrões) até ele ser feito na forja de efeitos.

## Notas da animação, rodada 2 (2026-12-14)
Retorno do usuário pela galeria: volta à cruz abrupta, mão muito alta na foice, andar robótico, corrida com braços
travados, chute fraco, passada e estaca feias, "z-fighting", golpes sem efeito.
- **Empunhadura no pé do cabo:** a mão direita segura a 5 px da ponta de baixo (cabo de 35 px acima da mão). A foice
  fica comprida e o arco dos golpes abre. Hook e estaca foram reangulados com um script de cinemática direta para
  a ponta da lâmina só raspar o chão (a estaca crava ~11 px de propósito no impacto).
- **Andar e correr sem estalo:** o "parado e estalo" ficou só nos golpes e na cabeça. Locomoção travada lê como
  robô; o andar é seno contínuo (quadril, tronco, braço solto) e a corrida é uma pose-base com camadas em seno.
- **Chute:** joelho mais alto (coxa 98°, canela −128°), treme na carga, o quadril avança 2,6 px e o tronco tomba 22°
  no golpe e segura até 0,60 s; avanço curto (`forward` 0,35), knockback 0,2 com `lift` 0,5 (sobe alto e cai a ~4 blocos, de volta à faixa da Ceifa), som de rajada de vento.
- **Passada:** foice atrás do ombro, golpe de cima para baixo cravando o gancho à frente e arrastando.
- **Estaca:** a mão esquerda pega o cabo por IK (`grip_left`) da subida até depois do impacto.
- **Efeitos:** rastro de Véu e de corte na lâmina (`blade_trail`), restolho voando rente ao chão (`stubble`), terra
  no avanço e na ponta, rajadas (`small_gust`, `gust`), anel de rajada e explosão na estaca.
- **"Z-fighting" nos vídeos era pontilhado do GIF:** cada quadro pontilhava diferente e cintilava. A checagem de
  geometria não acha faces coplanares; o `anim_gif` agora quantiza sem pontilhado e a galeria usa WebP.

## Alcance e prévia dos efeitos (rodada 3, 2026-12-14)
- **Caixa de acerto medida contra a lâmina.** O golpe do mod acerta quem encosta na caixa
  `hitbox + sqrt(2,04) - 0,6 + reach` (um quadrado, não um círculo). O `reach` foi ajustado para a borda da caixa
  cair onde a lâmina chega no quadro do golpe: Chute 0,4 (pé a 1,62 b, caixa 1,68), Ceifa 1,8 (2,94 / 3,08),
  Passada 2,2 (3,53 / 3,48), Ceifa dupla 1,8 e 2,1 (2,95 / 3,08 e 3,34 / 3,38), Roda 2,0 (3,27 / 3,28). Antes a
  Ceifa acertava a 3,9 b com a lâmina a 2,9. Na diagonal o quadrado vai até 1,41 vez mais longe (limite do Java).
- `max_range` da Ceifa e da Ceifa dupla caiu para 2,6 e o do Chute para 1,2, para ele não armar fora do alcance.
- **Chute:** o knockback 2,4 da rodada 2 jogava o jogador a ~24 blocos (física do jogador: 0,91 de arrasto no ar).
  Agora 0,35 com `lift` 0,05: ~4,4 blocos para trás e só 1,4 de altura (o usuário quis mais horizontal).
- **Prévia dos efeitos:** `forge/mobfx.py` desenha as partículas do JSON por cima dos quadros do `--gif`, mais o
  boneco-alvo e a área de acerto no chão.

## Golpes de dois acertos (rodada 4, 2026-12-14)
O 1º acerto da Ceifa dupla (knockback 0,5) e da Roda (0,9) jogava o jogador para fora do 2º: simulado com a física
do jogador, o 2º **nunca** pegava quem levou o 1º. Agora:
- o 1º acerto tem knockback 0,05. O dano vanilla já dá `knockback(0,4)`; o push do mod chama `knockback(k)` de novo,
  que divide o anterior por 2: horizontal 0,2 + k. Com k entre 0 e 0,2 o jogador anda MENOS que sem knockback;
- entre os acertos há uma investida mirada (`aim`): Ceifa dupla no tick `AT(0,95)` com `forward` 0,7 (o tranco
  para o revés); Roda 3 ticks depois do 1º giro com `forward` 0,6 (avança girando). Ela para 0,2 bloco antes do
  jogador, então não atravessa;
- a Roda arma só até 1,4 bloco (`max_range`), que é golpe de quem está colado.
O `qa.txt` ganhou a linha `combo` (jogador parado na metade e no fim do `max_range`): as duas dão `XX`.

