# Forja de mobs V3: cor livre, locomoção por marchas e ferramentas de autoria

> **Estado (2026-11-25): implementada nas três frentes.** O registro do que foi feito, a calibração dos
> avisos e os desvios em relação ao texto abaixo estão na seção **"Feito na V3"** no fim deste arquivo.
> Nada foi compilado nem testado no jogo (regra do projeto); os quatro mobs `*_v3` estão instalados.

> **Para o agente implementador.** Este documento é a especificação. Leia antes:
> `art/forge/README.md`, `docs/FORJA_MOBS_PLANO.md` (seção "Decisões tomadas nas fases A e B") e
> `art/forge/mobs/wendigo_a3.py` (o mob de teste que motivou tudo isto).
> Regras do projeto: **não rodar Gradle** (o usuário compila e testa) e **não fazer commit**.
> Implemente na ordem das frentes (1 → 2 → 3). Cada tarefa tem critério de aceite.

## Contexto (o que o teste do wendigo_a3 provou)

O `wendigo_a3` (k=2, meio pixel, 265 cubos, 87 ossos) foi aprovado pelo usuário **na forma**. Ficou
abaixo do esperado em três pontos, e cada um tem uma causa no motor:

| Problema visto | Causa medida |
|---|---|
| Pelo parece tábua; textura monótona | Toda cor passa por `PAL.dense(...)` e é **arredondada** para um degrau (`core.py:779-784`). A textura do A3 usa poucas dezenas de cores; a do `wendigo-kit` usa ~6.000. A rampa Terra é "madeira, couro" (`#5e3f2c`, `#8a5e3c`), mais saturada e laranja que o pelo de referência (~`(60,46,36)`). |
| Crânio é um tijolo; sem ponto focal; palito de frente | O motor não mostra ao agente a cabeça de perto nem a silhueta de frente, e não tem utilitários para olho, cadeia afinada (galhada) ou penduricalho. O acento do Véu ficou em 0% da textura e ninguém foi avisado. |
| Anda "deslizando" | A caminhada toca a **velocidade fixa** `walk_anim_speed` (`GeoRpgMob.java:484-489`), qualquer que seja a velocidade real. No A3 a passada é de 7 px (0,44 bloco) por ciclo de 1,6 s; com taxa 1,5 as pernas "cobrem" ~0,4 bloco/s. A velocidade real é ~3 b/s passeando e ~6 b/s perseguindo (atributo 0,29; modificadores 0,8 e 1,15 fixos no Java; a velocidade no chão do vanilla cresce com o **quadrado** de atributo × modificador, então perseguir é ~2× passear). Uma taxa fixa não serve para os dois casos. |

Princípio dos guardrails (decisão 12 do plano, vale aqui): **regra dura só para o que o agente não
enxerga ou para invariante de lore**; o resto é aviso ou prévia nova. Ferramenta não substitui gosto:
o objetivo é deixar o certo barato e o errado visível.

**Generalização (obrigatório).** O `wendigo_a3` é o piloto que revelou os problemas, **não o molde**.
Tudo aqui tem que servir à maioria dos mobs: bípedes, quadrúpedes, artrópodes de muitas patas,
criaturas pesadas de pedra, criaturas sem pernas (flutuam, rastejam, voam) e criaturas sem cabeça
definida. Nenhuma API, limiar ou aviso pode assumir pelo, galhada, postura curvada ou duas pernas.
A validação usa **três planos de corpo diferentes** (ver "Conjunto de validação"); um recurso que só
melhora o A3 não está pronto.

### Conjunto de validação
Toda frente é aceita contra estes três mobs, não só contra o A3:

| Mob | Plano de corpo | O que exercita |
|---|---|---|
| `wendigo_a3` | bípede digitígrado, peludo, cabeça detalhada | pelo, osso, sangue, ponto focal nos olhos, walk + run |
| `magma_golem_a2` | bípede pesado, pedra + fogo, cabeça em bloco **de propósito** | rocha, brilho de fenda, passada curta e pesada, aviso de crânio desligado com justificativa |
| `ash_scorpion` | artrópode de 8 patas, comprido e baixo | quitina, muitas patas no `step_cycle`, silhueta comprida sem aviso falso |

O `espirito_cristal` entra como quarto caso só para a marcha com passada informada à mão (não tem pé
apoiado de verdade) e para cor com brilho dominante.

Cada validação gera uma variante com id novo (`<mob>_v3`), em arquivo novo que reusa a geometria e as
animações do original. Os originais e seus assets instalados não são tocados.

---

## Frente 1 — Cor livre (paleta como espinha, não gaiola)

`art/palette.json` **não muda** (tem outros quatro consumidores).

### 1.1 Modo de cor no `Model`
- `Model(..., color="ramp" | "free")`. Padrão `"ramp"` (o comportamento atual, para os mobs antigos
  saírem idênticos). Mob novo usa `"free"`.
- **Aceite:** `magma_golem`, `magma_golem_a2`, `ash_scorpion`, `espirito_cristal`, `espirito_cristal_v1`
  e `wendigo_a2` reconstruídos com o código novo geram PNG **byte a byte iguais** aos atuais.

### 1.2 Amostragem contínua da rampa
- `DenseRamp.sample(v) -> OKLab (H, W, 3)`: interpolação contínua entre as âncoras, na mesma
  distribuição perceptual que `dense()` já usa, **sem arredondar para degrau**.
- No modo `"free"`, `_paint_face` usa `sample` em vez de `index` + `D.rgb[idx]`. A conversão para sRGB
  acontece uma vez, no fim, por face.
- **Aceite:** um cubo pintado com `Paint(fy)` (gradiente simples) em modo free tem um valor distinto por
  linha de texel; em modo ramp continua com os degraus de hoje.

### 1.3 Rampas derivadas por mob
- `m.ramp(nome, base, chroma=1.0, light=0.0, hue=0.0, warm=0.0)`: registra uma cadeia nova derivada de
  uma cadeia da casa, transformando cada âncora em OKLab (`chroma` multiplica a croma, `light` soma em L,
  `hue` gira em graus). Usável em `Paint(chain=nome)`.
- Exemplos que devem funcionar: `m.ramp("pelo", "terra", chroma=0.45, light=-0.06)` (pelo dessaturado
  do Wendigo), `m.ramp("osso_sujo", "pergaminho", chroma=0.7, light=-0.05)`,
  `m.ramp("sangue_seco", "corpo", chroma=0.8, light=-0.12)`.
- A rampa derivada **guarda a base**: a regra de lore `RESERVED` (Imutável só em Sagrado, Mácula só em
  Corrompido/Abissal) é checada pela **base** das cadeias usadas, não pela cor final. Isso continua
  sendo erro de build.

### 1.4 Cor explícita e mistura
- `Paint` ganha campos opcionais `rgb` (array (H, W, 3) em sRGB 0..255) e `glow` (máscara booleana).
  Se `rgb` vier, `v`/`chain` são ignorados para a cor. Isso só é permitido em modo free (erro em ramp).
- Utilitários novos em `core.py`, todos em OKLab:
  - `ramp_color(ctx, chain, v)`: cor contínua de uma cadeia (também derivada).
  - `mix(a, b, t)`: mistura (pele → pelo, osso → sangue).
  - `shade(color, amount)`: escurece ou clareia em L (para AO e luz multiplicativos).
  - `tint(color, toward, amount)`: puxa para um matiz (sujeira, geada).
- Os utilitários atuais (`edge_ao`, `face_shade`, `grain`, `ragged`) continuam funcionando como offsets
  de `v`.

### 1.5 Brilho
- No modo free, o texel acende se `Paint.glow` for verdadeiro **ou** se a âncora mais próxima (em
  OKLab) estiver em `glow_keys` **ou** se o cubo tiver a tag `"glow"`.

### 1.6 Quantização opcional
- `Model(max_colors=None)`. Se for um número (64–256), o PNG final é reduzido a esse número de cores
  (Pillow `quantize` em RGB, sem dithering, alpha preservado). Só para o caso de um mob perder a cara de
  pixel art. Padrão: desligado.

### 1.7 Estatísticas e QA
- `ramp_area` e `used` passam a ser calculados pela âncora mais próxima em OKLab (só relatório).
- `qa.txt` ganha a linha `colors: N distinct`.
- **Remover** a reprovação por saturação (`SAT_RATIO`). Desvio de valor (`VALUE_STD`) passa a **aviso**.
  Cor média e dominantes continuam como aviso. A única regra dura de cor que sobra é `RESERVED`.
- Atualizar a decisão 12 em `docs/FORJA_MOBS_PLANO.md` e o `art/forge/README.md` (API nova e
  "mob novo usa `color="free"`").

### 1.8 Validação no conjunto
Repintar em modo free os três mobs do conjunto de validação (`wendigo_a3_v3`, `magma_golem_v3`,
`ash_scorpion_v3`), reusando geometria e animações:
- **Wendigo:** rampa derivada para o pelo, mistura pele↔pelo, AO multiplicativo, osso sujo, filetes de
  sangue seco.
- **Golem:** basalto com variação de tom por placa, fendas de Chama com gradiente contínuo até o
  brilho, cinza nas faces de cima, sem perder o contraste placa × fogo do A1.
- **Escorpião:** quitina com reflexo nas bordas das placas, juntas quentes com gradiente.
- **Aceite:** `colors` ≥ 1.000 nos três; nenhum com cara de "uma cor só" à distância; pelo do Wendigo
  sem listras verticais regulares (fios com frequência anisotrópica **e** variação de comprimento/tom por
  fio); `00_vs_ref.png` do Wendigo contra `wendigo-kit/wendigo-kit/previews/three_quarter.png` e dos
  outros dois contra a versão atual deles.
- Se um recurso de pintura só ajudar um dos três, ele é utilitário opcional, não comportamento
  padrão.

---

## Frente 2 — Locomoção por marchas, guiada pela velocidade real

### 2.1 Tempo integrado no controlador (Java)
O GeckoLib 4.9.3 calcula `adjustedTick = speed * (tick - tickOffset)` (`AnimationController.adjustTick`).
Mudar `speed` no meio reescala **todo** o tempo decorrido e a animação pula de quadro.
- Criar `PhasedAnimationController<T> extends AnimationController<T>` que sobrescreve `adjustTick` para
  **integrar**: guarda o último `tick` e soma `speed * (tick - último)` num acumulador; zera o
  acumulador quando o GeckoLib zera o `tickOffset` (troca/reset de animação).
- Usar esse controlador no lugar do atual em `GeoRpgMob` (linha ~452).
- **Aceite:** com a velocidade variando a cada tick, a animação avança suave, sem pulo (conferir lendo
  o código; o usuário confirma no jogo).

### 2.2 Marchas no JSON
- `MobDefinition.Model` ganha `gaits` (opcional): lista ordenada da mais lenta para a mais rápida.
  ```json
  "gaits": [
    {"anim": "walk", "stride": 2.6, "cycle": 1.6},
    {"anim": "run",  "stride": 5.0, "cycle": 0.8, "enter": 0.20, "exit": 0.15}
  ]
  ```
  `stride` = blocos que o corpo avança por ciclo; `cycle` = duração do ciclo em segundos; `enter` /
  `exit` = velocidade horizontal (blocos/tick) para entrar e sair da marcha (histerese). A primeira
  marcha não tem `enter`.
- Sem `gaits`, vale o comportamento atual (`walk_anim_speed`), para não quebrar mobs instalados.

### 2.3 Escolha da marcha e taxa (cliente)
- Velocidade medida no cliente pela variação da posição horizontal por tick, suavizada (média móvel
  exponencial, α ≈ 0,3). Não usar `limbSwingAmount` (é limitado e escalado pelo vanilla).
- Marcha: a mais rápida cujo `enter` ≤ velocidade; só sai quando a velocidade cai abaixo do `exit`;
  permanência mínima de 10 ticks numa marcha.
- Taxa durante a locomoção: `clamp(velocidade_b_por_s * cycle / stride, 0,5, 2,0)`, aplicada
  continuamente graças a 2.1. Ações (golpes) continuam com taxa 1.
- Troca de marcha usa a transição do controlador (`TRANSITION_TICKS`).

### 2.4 Modificadores de velocidade no JSON
Hoje estão fixos no Java: passeio 0,8 (`RpgMob.java:145`), perseguição 1,15 (`RpgMob.java:155`,
`GeoRpgMob.java:151`) e volta para casa 1,2 (`RpgMob.java:135`). Isso viola a regra "padrão mora no
JSON".
- Mover para o mob JSON: `"movement": {"stroll": 0.8, "chase": 1.15, "return_home": 1.2}`, com esses
  valores como padrão quando o campo faltar.

### 2.5 IK de perna e ciclo de passos no motor (Python)
O A3 precisou escrever o próprio IK (`wendigo_a3.py:601-708`, `FK` + `plant` por Gauss-Newton) e o
próprio gerador de passada (`walk`, linha 883). Isso tem que estar no motor.
- Promover para `core.py`: `FK` e `leg_ik(anim, chain_names, targets, reg=0.04)` (pós-processo
  sobre os quadros assados, como o do A3), aceitando cadeias de 2 a 4 segmentos.
- `step_cycle(anim, sides, stride, lift, stance, phases, toe_pitch)`: gera os alvos de pé de um
  ciclo (apoio deslizando para trás exatamente `stride`, balanço com elevação `lift` e alcance
  suavizado) e chama `leg_ik`. Recebe uma lista de N patas, cada uma com sua cadeia e sua fase, então
  serve para bípede, quadrúpede e artrópode de 6 ou 8 patas. Nada de nomes fixos de osso: as cadeias
  vêm do mob.
- Manter a `plant(bone, axis)` atual (é outra coisa: assenta o repouso).

### 2.6 Medição e QA de marcha (Python)
- `m.gait(anim, enter=None, exit=None, stride=None, feet=None)` declara uma animação como marcha.
  - Com `feet` (lista de ossos de pé/pata; padrão: ossos cujo nome contém `foot`, `paw`, `tarsus` ou
    `hoof`), o motor **mede** `stride` (avanço do pé durante o contato, contato = ponto mais baixo do pé
    ≤ chão + 0,3 px; com várias patas, a mediana) e `cycle`.
  - Sem pés que toquem o chão (flutua, rasteja, voa), `stride` é **obrigatório e informado à mão**
    (blocos por ciclo que a animação "promete"); sem ele, erro de build com mensagem explicando.
  - Em ambos os casos o motor escreve `gaits` no mob JSON.
- `qa.txt` por marcha: `stride`, `lift` (folga máxima do pé no balanço), fração de apoio, e a taxa que
  o jogo vai usar no passeio e na perseguição (estimada pelo atributo e pelos modificadores do JSON,
  com a física do vanilla: velocidade no chão ∝ (atributo × modificador)²).
- **Avisos** (não reprovam): `lift` < 1 px ou < 4% da altura do mob ("pé arrastando"); taxa estimada
  fora de 0,6–1,8 em algum estado ("falta marcha: anime mais rápido/lento ou crie outra marcha").
- Os avisos de marcha valem para todo plano de corpo; o de `lift` só roda quando há pés medidos.
- **Aceite no conjunto:**
  - `wendigo_a3_v3`: marcha `run` nova (galope ou corrida de quatro, a critério do autor) e `walk`
    refeita com `step_cycle` e passada proporcional à perna.
  - `magma_golem_v3`: `walk` refeita com `step_cycle` (passada curta, peso, pé que sobe pouco mas
    sobe); uma marcha só basta se a taxa estimada ficar em 0,6–1,8 no passeio e na perseguição.
  - `ash_scorpion_v3`: `walk` com `step_cycle` em 8 patas com fases alternadas (tetrápode duplo).
  - `espirito_cristal`: só declarar `m.gait("walk", stride=...)` à mão e conferir o `qa.txt`.
  - Nenhum `qa.txt` do conjunto com aviso de marcha.

---

## Frente 3 — Ferramentas de autoria para cabeça, ponto focal e silhueta

Nada aqui reprova build. São prévias novas, avisos e utilitários.

### 3.0 Plano de corpo e avisos desligáveis
- `Model(body=...)` com um de: `"biped"`, `"quadruped"`, `"multileg"`, `"serpent"`, `"floating"`,
  `"amorphous"`. Opcional; sem ele, só rodam os avisos universais.
- `Model(waive={"aviso": "justificativa"})`: desliga um aviso específico neste mob. O `qa.txt` mostra
  `<aviso>: dispensado (justificativa)`. Ex.: golem `waive={"skull_block": "cabeça em bloco é o
  conceito"}`. Dispensa sem justificativa é erro de build.

### 3.1 Prévias novas (todo build)
- `Model(head=...)`: nome do osso da cabeça; padrão `"head"` se existir, senão nenhum. Sem cabeça, a
  prévia de close usa o osso de `Model(focus=...)` se houver, senão é pulada.
- `04_head.png`: close da subárvore da cabeça (ou do foco) em 3/4 frente, frente e perfil, câmera
  ajustada à caixa da subárvore, iluminação de entidade.
- `05_silhouette.png`: silhuetas pretas de frente, perfil e topo.
- `Model(reference="caminho.png")` (opcional): `00_vs_ref.png` com o mob em 3/4 ao lado da imagem de
  referência, na mesma altura. Se o caminho faltar, nada é gerado.

### 3.2 Avisos no `qa.txt`
Cada aviso tem um id (para `waive`) e um escopo. Fora do escopo ele não roda (o `qa.txt` diz
`<aviso>: não se aplica (body=...)`).

| id | Escopo | Medida | Aviso se |
|---|---|---|---|
| `focal_point` | **todo mob** | região de maior contraste local + pixels acesos/acento, nas vistas de frente e 3/4. Se houver `head`/`focus`, essa região tem que cair dentro da caixa dele | nenhum pixel aceso/acento visível **e** contraste uniforme no corpo todo ("sem ponto focal") |
| `head_contrast` | com `head` | desvio de luminância na cabeça ÷ desvio no corpo (3/4) | < 1,0 ("a cabeça tem menos detalhe que o corpo") |
| `skull_block` | com `head` | maior cubo do osso da cabeça (sem filhos) ÷ volume dos cubos desse osso | > 0,5 ("cabeça é um bloco único") |
| `thin_front` | `body="biped"` | área da silhueta de frente ÷ de perfil | < 0,45 ("lê como palito de frente") |

- O `thin_front` não roda em quadrúpede, artrópode ou serpente: neles a frente estreita é a forma
  certa.
- **Calibração no conjunto de validação, não num mob só:** os limiares são aceitos quando (a) no
  `wendigo_a3` atual disparam `focal_point`, `skull_block` e `thin_front`; (b) no `ash_scorpion` atual
  não dispara nada que o olho não confirme; (c) no golem, `skull_block` dispara e é dispensado por
  `waive`. Registrar os valores medidos de cada um neste documento.

### 3.3 Utilitários de geometria
- `m.taper_chain(parent, name, start, direction, segments, base, tip, bend=(0,0,0), branches=[])`:
  gera uma cadeia de ossos/cubos que afina da base à ponta, com curvatura por segmento e galhos
  (`branches=[(segmento, direção, n_segmentos)]`). Para galhada, chifre, cauda, dedo, tentáculo.
  Tamanhos arredondados para múltiplos de `1/k`.
- `m.hang(bone)`: calcula a rotação de repouso para o osso pendurar na vertical apesar da rotação dos
  pais (o `counter_hang` do guia do kit). Combinar com `follow_through` para balançar nas animações.

### 3.4 Utilitários de pintura
- `eye(ctx, center, radius, depth, pupil, highlight=True, glow=True)`: órbita funda escura em campo 3D,
  pupila pequena e um texel de brilho (o "olhando para você"). Devolve `Paint` com `glow`.
- `strands(ctx, axis, freq, length_var, seed)`: campo de fios de pelo irregulares (frequência
  anisotrópica + comprimento e tom por fio), para não virar veio de madeira.
- `drips(ctx, mask_src, length, seed)`: filetes escorrendo em +Y local (sangue, lava, lodo).
- `band(ctx, axis, at, width, ragged=0.2)`: faixa de pintura de guerra/marca, como fatia num eixo.

### 3.5 Documentação
- `art/forge/README.md`: seção "Checklist de autoria": a cabeça recebe o maior investimento de
  detalhe; definir o ponto focal antes de pintar; conferir `04_head.png` e `05_silhouette.png` a cada
  iteração; penduricalhos com `hang`; locomoção com `step_cycle` + `gait`.

---

## Verificação final (offline, pelo agente)
1. Os seis mobs antigos idênticos byte a byte (1.1).
2. `python -m forge build <mob>_v3` (a partir de `art/`) para os três do conjunto: `colors` ≥ 1.000, sem
   aviso de marcha, nenhum aviso de autoria falso (ou dispensado com justificativa), `00_vs_ref.png`,
   `04_head.png` e `05_silhouette.png` gerados.
3. Mandar ao usuário, lado a lado, as prévias dos três e os GIFs das marchas (incluindo a `run` do
   Wendigo).
4. Atualizar `docs/PIPELINE_ARTE_ESTADO.md`, o estado no topo de `docs/FORJA_MOBS_PLANO.md` e este
   documento (o que foi feito, o que ficou).

No jogo, pelo usuário: `/reload`, depois `/oldstories spawn oldstories:<mob>_v3` para os três;
conferir que a passada acompanha o chão passeando **e** perseguindo em todos, que a troca walk↔run do
Wendigo não pisca, e o brilho dos olhos e das fendas.

## Fora de escopo
- A skill de criação de mob (vem depois, em cima deste motor).
- Mudar `art/palette.json`, `pixel/`, `block/`, `npc/`.
- Mistura aditiva de várias animações ao mesmo tempo (idle somado ao andar). Reabrir depois.

---

## Feito na V3 (2026-11-25)

Tudo abaixo está no código; o que difere do texto da especificação está em **Desvios**, com o motivo.
Não foi feito commit nem Gradle.

### Frente 1 — cor livre
- `Model(color="ramp"|"free")`, `max_colors`; `DenseRamp.sample` (contínua, âncoras no mesmo `v` do
  `dense()`), `m.ramp(nome, base, chroma, light, hue, warm)` (`warm`: 0,04 por unidade em direção ao
  laranja, negativo para o azul), `Paint(rgb=, glow=)` (só em free), `ramp_color`, `mix`, `shade`
  (multiplica L; a croma acompanha pela raiz), `tint`, `lab_of`, `to_rgb`, `quantize`.
- Aceite 1.1: `magma_golem`, `magma_golem_a2`, `ash_scorpion`, `espirito_cristal`,
  `espirito_cristal_v1`, `wendigo_a2` e também `wendigo_a3` reconstruídos com o código novo saem
  **byte a byte iguais** (PNG, glowmask, geo, animação e JSON do mob), conferido por hash.
- Aceite 1.2: um cubo com `Paint(fy)` em free tem um valor distinto por linha de texel (33 cores numa
  coluna de 40 texels, as 8 de cima são a face de cima); em ramp continua com 13 degraus.
- Regra de lore em free: conta só texels pintados **de uma cadeia**, pela base (uma rampa derivada da
  Mácula num bestial dá erro de build, testado). QA: `colors: N distinct`; saturação e desvio de valor
  viraram aviso; nada de cor reprova além da regra de lore.
- Utilitários de pintura da 3.4 que a 1.8 já pedia: `strands` (fios com frequência anisotrópica,
  comprimento e tom por fio, ondulação lateral; nas faces que olham ao longo do fio, o fio deita na
  face em vez de mostrar a ponta cortada), `drips`, `band`.

### Frente 2 — marchas
- Java: `PhasedAnimationController` (integra `velocidade × Δtick`, zera junto com o `tickOffset` do
  GeckoLib, inclusive no caso "parado" do original); `MobDefinition.Gait` e `Model.gaits`;
  `MobDefinition.Movement` (`stroll`, `chase`, `return_home`, padrões 0,8 / 1,15 / 1,2) usado em
  `RandomStrollGoal`, perseguição (`LeashedMeleeAttackGoal`, `TimedMeleeAttackGoal`) e `ReturnHomeGoal`;
  `GeoRpgMob` sincroniza as marchas numa string, mede a velocidade no cliente, escolhe a marcha com
  histerese e permanência de 10 ticks e aplica a taxa a cada quadro. Sem `gaits`, tudo como antes.
- Motor: `rot3`, `FK`, `leg_ik` (cadeias de 2 a 4 ossos, `end`, `base`, `dofs` com rotação **ou
  posição**, `forward`/pitch opcional), `step_path`, `step_cycle` (N patas, fase por pata),
  `m.gait(anim, enter, exit, stride, feet)`, medição nos arquivos exportados, `enter/exit` automáticos
  (±10% da média geométrica das velocidades naturais das duas marchas), linhas `gait` no `qa.txt`.
- Física conferida nos fontes do 1.21.1 (`LivingEntity.travel`, `Mob.setSpeed`, `MoveControl`):
  deslocamento no chão = 0,98·s² / (1 − 0,546) bloco/tick ≈ **43,2·s² blocos/s**, s = atributo ×
  modificador. O Wendigo (0,29) passeia a 2,3 b/s e persegue a 4,8 b/s (a estimativa da seção
  "Contexto", 3 e 6, era alta).
- O walk do A3, medido pelo motor: 0,70 bloco/ciclo (deslize de 7 px ÷ 64% de apoio), garras do pé
  raspando o chão no balanço (folga 0,24 px) e taxas de 5,3 (passeio) e 10,9 (perseguição) que o jogo
  precisaria; com a taxa fixa 1,5 ele deslizava. É exatamente o defeito visto.

### Frente 3 — autoria
- `Model(body, waive, head, focus, reference)`; dispensa sem justificativa ou com id desconhecido é erro.
- Prévias `04_head.png`, `05_silhouette.png`, `00_vs_ref.png` (renderizador ganhou `only=` e `flat=`).
- Avisos `focal_point`, `head_contrast`, `skull_block`, `thin_front` (e `gait_lift`, `gait_rate`, também
  dispensáveis), com escopo; fora dele o `qa.txt` diz "não se aplica (...)".
- `eye()` (campo 3D: a sombra da órbita também escurece o osso em volta; pupila e halo acendem; um texel
  de brilho em cima), `m.taper_chain` (com galhos), `m.hang` (inversa da rotação dos pais).

### Desvios da especificação (e por quê)
1. **Passada = velocidade do pé no apoio × ciclo**, não o deslize do pé durante o contato. Com o
   animação no lugar, o pé apoiado anda para trás na velocidade do chão só durante a fração de apoio; o
   corpo avança deslize ÷ apoio por ciclo. Usar o deslize faria o pé patinar de novo (no A3, 0,44 contra
   0,70 bloco). `step_cycle(stride=...)` tem o mesmo significado (avanço do corpo por ciclo).
2. **Contato** = ponto mais baixo no chão **e** a mancha de contato indo para trás (+Z). Só a altura
   marcava como apoio o balanço do A3, que arrasta as garras; o pivô do pé não serve (nas patas do
   escorpião o pivô é o joelho). A velocidade é medida num ponto fixo no osso do pé (a média da mancha
   de contato no referencial do osso), que não pula de calcanhar para ponta num pé grande e chato.
3. **Pés por padrão**: além dos nomes `foot/paw/tarsus/hoof`, ossos com um cubo de tag `"foot"` (o
   escorpião e o golem já usavam a tag).
4. **`stride` no JSON é na escala 1 do modelo**; o jogo multiplica por `getScale()`. Assim mudar `scale`
   no JSON não quebra a marcha.
5. **`focal_point`**: "visível" = pelo menos 6 px e 0,05% do mob nas vistas de 240 px (o Lume de 1 texel
   do A3 dá 4 px: não conta, e no jogo não se vê). O contraste é o **da pintura** (desvio de L dentro de
   cada face, na textura) em **centro ÷ entorno**, porque o contraste na tela pega a borda de forma
   (crânio claro × pelo escuro), que é região e não ponto. A cláusula de contraste discrimina pouco
   (2,1–3,6 em todos os mobs); quem decide na prática é "aceso/acento visível". O local do foco é o
   aglomerado mais denso de pixels acesos. `Model(focus=...)` tem prioridade sobre a cabeça para onde o
   foco deve cair. Acento = rampas da natureza secundária (e listas de acento), menos as da primária.
6. **`thin_front`** compara as silhuetas de **massa** (abertura morfológica de 3% da altura, que tira
   pernas, galhada, dedos e cards) e o limiar é **0,60**: a razão de área bruta da especificação dá 0,86
   no A3 (os braços e a galhada contam inteiros de frente) e nenhum limiar separava o A3.
7. **`skull_block`** com limiar **0,40** (a especificação dizia 0,5): o A3 mede 0,45.
8. Uma cor `rgb` explícita só acende por `glow=` ou pela tag do cubo (não tem âncora; usar a cor mais
   próxima da paleta inteira acenderia um azul claro qualquer por acaso).
9. Espírito: além da passada à mão, a v3 passa para `color="free"` (é o caso de "brilho dominante").

### Calibração dos avisos (valores medidos, vistas de 240 px)

| Mob | aceso/acento visível (frente, 3/4) | contraste centro/entorno | head_contrast | skull_block | thin_front massa (bruta) | Disparam |
|---|---|---|---|---|---|---|
| `wendigo_a3` (body=biped para o teste) | 0, 4 px | 3,20 | 1,78 | 0,45 | 0,54 (0,86) | focal_point, skull_block, thin_front |
| `wendigo_a2` (idem) | 152, 286 px | 3,43 | 1,21 | 0,52 | 0,80 (1,01) | skull_block; focal_point (o Véu mais denso fica no corpo) |
| `magma_golem_a2` (idem) | 0, 0 | 3,07 | 0,98 | 0,65 | 1,90 | focal_point, head_contrast, skull_block |
| `ash_scorpion` (multileg) | 1350, 2355 px | 3,14 | — | — | — (0,72) | nenhum |

Critérios da 3.2: (a) A3 dispara os três; (b) escorpião não dispara nada; (c) golem dispara
`skull_block`, dispensado no `magma_golem_v3` com justificativa. Limiares em `art/forge/authoring.py`.

### Verificação final (offline)

| Mob | colors | marchas (stride blocos/ciclo, ciclo, lift) | taxa passeio / perseguição | avisos de autoria |
|---|---|---|---|---|
| `wendigo_a3_v3` | 5689 | walk 1,75 / 1,0 s / 3,25 px; run 2,73 / 0,7 s / 4,06 px | walk 1,33 / run 1,23 | skull_block e thin_front dispensados (geometria do A3 reaproveitada) |
| `magma_golem_v3` | 4708 | walk 0,65 / 0,7 s / 1,75 px | 0,75 / 1,54 | skull_block e focal_point dispensados (conceito) |
| `ash_scorpion_v3` | 1968 | walk 0,90 / 0,42 s / 1,67 px (8 patas) | 0,87 / 1,80 | nenhum |
| `espirito_cristal_v3` | 304 | walk 2,70 (manual) / 1,6 s | 0,79 / 1,64 | head_contrast 0,92 (aviso real); skull_block e focal_point dispensados |

Nenhum aviso de marcha. Prévias: `art/forge/out/v3_review.png` (00_vs_ref, 04_head, 05_silhouette dos
três) e os GIFs em `art/forge/out/<mob>_v3/`. As referências do golem e do escorpião são renders 3/4 da
versão atual, gerados em `out/` (fora do git).

**O que ficou:** a forma do Wendigo (crânio em bloco, frente fina) continua a do A3, de propósito;
os mergulhos de pé do golem no idle (0,40 px) e no attack (0,59 px) vêm das animações do A1; o
pelo dos cards (franjas) ainda é por coluna de texel, não `strands`. No jogo, pelo usuário:
`/reload` e `/oldstories spawn oldstories:<mob>_v3`.
