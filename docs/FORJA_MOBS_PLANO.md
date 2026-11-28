# Forja de mobs: pintor contínuo, rampas densas, K=2 e geometria densa

> **Estado (2026-11-25):** a rodada **V3** do motor está implementada (cor livre, marchas guiadas pela
> velocidade real, ferramentas de autoria): ver `docs/FORJA_MOBS_V3.md` (seção "Feito na V3"). Mob novo
> usa `Model(color="free")`, `step_cycle` + `m.gait`. Os quatro mobs de validação (`*_v3`) estão
> instalados com ids novos e aguardam o teste no jogo. A decisão 12 abaixo foi atualizada.

> **Estado (2026-11-24):** fases **A e B feitas** (motor + `render_scale` Java + QA de identidade).
> Depois vieram os guardrails enxutos (decisão 12). Fase **C** foi **redefinida pelo usuário** (ver
> "Fase C: A1 × A2" logo abaixo): não se repinta os mobs antigos; cada mob ganha uma versão **A2**
> nova (K=2, pintor contínuo) ao lado do **A1** (engine antiga, já conhecido, guardado como baseline).
> `ash_scorpion`, `magma_golem_a2` e `wendigo_a2` já são A2 (instalados com ids novos, aguardam o olho
> no jogo). A **D** (Espírito de cristal, v1 × v2) está feita, ver seção 7. Leia primeiro a seção "Decisões tomadas nas fases
> A e B": ela **substitui** o texto original onde os dois discordam. O resumo do que mudou no código está
> em `docs/PIPELINE_ARTE_ESTADO.md` e a API em `art/forge/README.md`.

## Fase C: A1 × A2 (2026-11-24, redefinido pelo usuário)

Terminologia:
- **A1** = engine antiga: `k=1`, pintura por texel (`@m.material`), geometria em pixel inteiro. É o que
  o jogo já tem e o que o usuário já conhece. Não é reconstruído: fica como **baseline** em
  `art/forge/out/a1/` (cópias das saídas de `magma_golem` e `wendigo` antes desta fase) e nos assets
  instalados (`magma_golem`, `wendigo`, que não foram tocados).
- **A2** = engine nova: `k=2`, `face_material`, cadeia por natureza. Cada mob A2 é um **arquivo novo com
  id novo**, para A1 e A2 coexistirem no jogo sem sobrescrever nada.

Escopo desta fase (o que o usuário pediu):
1. `magma_golem_a2` (`art/forge/mobs/magma_golem_a2.py`): mesma silhueta, mesma geometria e mesmas
   animações do A1; só muda engine (k=2) e pintura. Geometria igual de propósito: a diferença medida é da
   engine, não de modelagem.
2. `wendigo_a2` (`art/forge/mobs/wendigo_a2.py`): K=2, natureza corrigida para `bestial/espiritual` com
   Terra + Pergaminho + Véu (Lume brilha) e geometria igual ao A1 (só arredonda o que não cabe em meio px).
   `wendigo.py` (o A1 legado) continua sem compilar pela regra de Imutável; não é mexido.
3. Comparação A1 × A2 (prévias: `art/forge/out/compare_magma_contact.png` e `compare_wendigo_contact.png`).

A versão anterior desta fase (re-autorar e repintar os três mobs existentes no lugar) fica **substituída**.
O escorpião já é A2 pela fase C original e segue como está.

Instalados no mod com ids novos (`magma_golem_a2`, `wendigo_a2`; JSON com `render_scale` 0,5). **Não
sobrescrevem** os A1 instalados. No jogo: `/reload`, depois `/oldstories spawn oldstories:magma_golem` e
`/oldstories spawn oldstories:magma_golem_a2` (idem para o wendigo), andando entre um e outro.

| | Golem A1 (k=1) | Golem A2 (k=2) | Wendigo A1 (k=1, não compila hoje) | Wendigo A2 (k=2) |
|---|---|---|---|---|
| Cubos / bones | 32 / 17 | 32 / 17 | 92 / 29 | 92 / 29 |
| Textura | 128×128 (90 linhas) | 256×256 (180 linhas) | 256×256 (50 linhas) | 256×256 (180 linhas) |
| Texels por pixel do jogo | 1 | 4 | 1 | 4 |
| Cor média (albedo) | (98, 81, 76) | (110, 53, 34) | (144, 140, 146) | (106, 85, 67) |
| ΔE da assinatura | 0,217 (Chama), aviso | 0,245 (Chama), aviso | 0,190 (Terra), reprova | 0,023 (Terra), ok |
| Dominantes a 16 px | Ferro 51%, Terra 43% (aviso) | Terra 49%, Chama 45% (aviso) | Ferro 66%, Imutável 16% | Terra 86% |
| Desvio de valor (máx 55) | 40,9 | 27,0 | 65,3 **reprova** | 47,0 |
| Saturação (mín 60% da cadeia) | 50,3 (mín 71,4) **reprova** | 79,2 ok | 26,2 (mín 32,3) **reprova** | 42,2 ok |
| Acento (Véu / Chama) | — | — | 1% | 1% Véu (Lume nos olhos e goela) |
| Pé no chão (tolerância 0,3) | até 0,59 | até 0,59 | até 0,60 | até 0,60 |

Leitura do que se viu (prévias e QA):
- **Os dois A2 passam nos dois reprovadores hard** (chuvisco e acinzentamento). Os A1 não: o golem
  acinzenta, o wendigo reprova em chuvisco e saturação e não compila pela regra de Imutável.
- **Pé no chão não mudou.** As animações são as mesmas, e os mergulhos de 0,35–0,60 px são herdados do
  A1 (não da engine). Corrigir isso é repensar a animação, não a pintura; fica para depois da comparação.
- **Golem A2:** a natureza `elemental:fogo` puxa a média para a faixa da Chama, mas o basalto escuro ainda
  é Terra à distância (aviso). O QA não barra; cabe ao olho. Ficou mais coerente, mas perdeu o contraste
  de placa cinza com fogo que o A1 tinha; a cinza do topo foi reduzida a manchas (fora da natureza).
- **Wendigo A2:** pele seca em Terra sobre osso em Pergaminho, lido bem à distância. A luz do Véu cobre só
  1% da textura (olhos, goela, frestas), então em jogo ela pode ficar fraca; é o primeiro ajuste a fazer se
  o olho pedir.

Calibração feita nesta fase (para registro, não é regra nova): a crosta do golem subiu de Tinta para Brasa
(`CRUST_UP`, sem isso a saturação ficava em 69) e as fendas ficaram mais quentes. Ambos são escolhas de
pintura, não de limiar.

## Decisões tomadas nas fases A e B (valem sobre o texto original)

Decididas com o usuário:

1. **Uma rampa por material, não cadeias concatenadas.** Concatenar rampas vira serrote: em
   Tinta → Terra → Ferro a Palha (clara) é seguida do Ferro escuro, e `v` contínuo deixa de ser
   "escuro → claro". Cadeia = **Tinta + uma rampa** (`Paint(v, chain="ferro")`). A natureza lista as
   rampas que pode usar, primária primeiro; a cor-assinatura do QA vem da primeira. É o que `pixel/`,
   `block/` e `npc/` já fazem (rampa por parte).
2. **Sintaxe da natureza com dois-pontos:** `"bestial/elemental:fogo"`, `"elemental:fogo"`,
   `"corrompido:bestial"`. Elemental sem subtipo **falha no build**. Corrompido pede o que a criatura
   era, a menos que a outra natureza do par já diga (`"bestial/corrompido"`). Por isso o
   `ash_scorpion` virou `bestial/elemental:fogo` e o `magma_golem` virou `elemental:fogo` (só a
   string; nada da pintura mudou).
3. **Degraus automáticos:** `steps = max(12, 3 por intervalo entre âncoras + 1)`. Tinta + Terra = 13.
   `Model(steps=...)` força outro valor.
4. Escopo desta sessão: A + B juntas.

Decididas na implementação (conferir se discordar):

5. **Posição de animação também multiplica por K.** O plano dizia que as animações "não mudam";
   rotação e escala não mudam, mas **posição** é em pixels e a geometria emitida é K vezes maior, então
   `Anim.export` multiplica a posição por K. Sem isso o bote andaria metade em K=2.
6. Tabela de naturezas (`NATURES` em `core.py`): igual à do plano, mais **Pergaminho em Bestial**
   (osso, chifre, dente — exigido pela decisão do Wendigo de pintar galhada em Pergaminho) e em
   Humanoide (linho, pela lore da paleta). Elemental: `fogo` → Chama, `gelo`/`agua` → Véu, `pedra`/`terra` → **Ferro** + Terra (a lore da paleta diz "metal, pedra";
   decidido com o usuário). `tempestade` (citada no GDD) **não tem rampa** ainda: dá erro até alguém
   decidir. A tabela é ponto de partida e fonte de **avisos**, não gaiola (ver decisão 12).
7. Rampas cuja última cor não é "mais luz": a cadeia de **Imutável** é Tinta → x → y → z (a Auréola
   `H` fica de fora, usar como chave solta `chain="H"`) e a de **Corpo** é Tinta → Sangue → Sangue
   vivo (a Bile fica de fora).
8. **Cards:** `m.card(...)` (ou `m.box` com um eixo de tamanho 0). O jogo e a prévia mostram uma só
   das duas faces coincidentes dos dois lados, então **pinte as duas faces iguais**. Alpha é cortado em
   0,5 (render type cutout).
9. `Paint` ganhou um quarto campo, **`mask`**: um material pode devolver uma lista de `Paint`, cada um
   cobrindo só os texels da máscara (rachadura em Chama dentro da crosta em Terra, olho, cicatriz). É o
   `_paint(mask, ramp, value)` do `block/core.py`.
10. QA de identidade mede sobre o **albedo** (o render dividido pela luz, obtida renderizando o mesmo
    modelo com textura branca), exceto o desvio de valor, que é sobre o render iluminado (é o que o
    plano calibrou). Cor média: ΔE ≤ 0,15 em OKLab da assinatura (Wendigo antigo 0,19; um Terra bem
    pintado fica perto de 0,01). Dominante = rampa com ≥ 15% das células do downsample a 16 px. Piso de
    saturação: 60% da saturação média (max − min, Tinta incluída) da cadeia da **assinatura**.
11. Pé no chão: tolerância de animação apertada de 0,6 para **0,3 px** (a mesma do repouso).
12. **Guardrails enxutos (decidido com o usuário depois das fases A e B).** Regra só para o que o
    agente não enxerga nas próprias prévias e que o usuário não deveria pegar toda vez; o resto vem do
    conceito do mob e do olho do usuário. Na prática:
    - **Erro de build:** rampas **reservadas** fora da natureza dona (`RESERVED` em `core.py`): Imutável
      (com a Auréola) só em Sagrado; Mácula (com a Ferida) só em Corrompido e Abissal. É regra de lore,
      não de estética — foi o erro do Wendigo.
    - ~~Reprova o QA: desvio de valor > 55 (chuvisco) e saturação abaixo do piso (acinzentar).~~
      **Atualizado na V3 (2026-11-25, `docs/FORJA_MOBS_V3.md` 1.7):** a reprovação por saturação saiu e o
      desvio de valor virou aviso. Com a cor livre (rampas derivadas, mistura em OKLab) esses medidores
      deixaram de pegar defeito invisível e passaram a empurrar a pintura para a métrica. A única regra
      dura de cor que sobra é a de lore (`RESERVED`), checada pela **base** das rampas usadas.
    - **Só aviso** (`<- aviso` no `qa.txt`, para julgar na prévia): cor média longe da assinatura,
      dominantes fora da tabela da natureza, acento acima de 25%, desvio de valor, saturação; e, desde a
      V3, os avisos de marcha e de autoria (ponto focal, cabeça, silhueta).
    - **Adiado até aparecer um mob que precise:** faixa de rampa por subtipo (gelo × água), rampa de
      facção no Humanoide, regras de Corrompido × Abissal (hospedeiro visível), teto de 1/3 para a
      secundária. A fase D é o teste: se o mob novo sair cinza ou chuviscado, volta só a regra que faltou.
13. **Os mobs atuais da forja não são régua.** Golem, escorpião, Wendigo e o lobo do Blockbench são
    objeto de teste, não referência de qualidade. Limiar e regra se calibram só com o que sabidamente é
    bom (a paleta, a referência externa do `wendigo-kit`) e com o que sabidamente é ruim (o Wendigo
    antigo). Nunca afrouxar uma regra porque um mob existente reprova: a reprovação é informação para a
    fase C. E passar no QA é **necessário, não suficiente** — quem aprova é o olho do usuário.

### Fase C: escorpião (2026-11-24) — feito, aguarda veredito no jogo

`mobs/ash_scorpion.py` reescrito: `k=2`, só `face_material`, geometria em meio pixel (103 cubos, eram
45), mesmos 33 ossos com os mesmos nomes (as animações valem sem mudança de estrutura). Instalado.

| | antes (k=1) | depois (k=2) |
|---|---|---|
| Cubos | 45 | 103 |
| Textura | 64×64 | 256×128 |
| Cor média (albedo) | (84, 61, 53), ΔE 0,090 | (81, 50, 39), ΔE 0,117 |
| Dominantes a 16 px | Terra 61%, Ferro 21% (aviso) | Terra 81% |
| Desvio de valor | 34,5 | 22,5 |
| Saturação | 44,2 | 45,9 |
| Acento (Chama) | 10% | 12% |
| Pé no chão | walk 0,58, attack 0,52 | todas ≤ 0,23 |

Geometria: carapaça em três camadas (escudo, placa dorsal, lábio), olhos medianos sobre tubérculo +
laterais, quelíceras com ponta, seis tergitos que alternam meio pixel com quilha mediana, cauda com
pescoço estreito na frente de cada segmento e duas quilhas dorsais, télson em duas caixas cruzadas com
acúleo curvo em dois degraus, pedipalpo com joelho e mão com bojo e dedos afinados em gancho, pernas com
fêmur de 1,5, joelho, tíbia de 1 e tarso de 0,5. Sem cards (escorpião não tem pelo nem franja).

Pintura (o que se aprendeu, vale para os próximos):
- **Fissura Worley com espessura em texel:** limiar fixo em `f2 − f1` vira mancha larga onde a parede
  da célula 3D corta a face em ângulo raso. `seam_distance` divide `f2 − f1` pelo gradiente na face
  (`np.gradient`) e dá a distância em texels; meia-largura 0,75 fica com 1 texel e conectada. Candidato
  a ir para `core.py` se o golem precisar (rocha rachada).
- **Superfície porosa sem chuvisco:** células Worley de ~1 px (2×2 texels) com tom próprio e um domo
  (`0.10 * (0.45 − f1)`), tudo numa faixa curta de `v`. Dá textura de perto e a média fica limpa.
- **Calor onde a forma pede:** o fogo principal está nas juntas (meio pixel atrás de cada tergito, os
  pescoços da cauda, os joelhos do pedipalpo); nas fissuras da superfície ele só aparece em trechos
  longos da rede (`noise3` de baixa frequência), o resto da fissura é fria. Fissura fria virada para
  cima vira cinza (Ferro), o que substituiu as placas grandes de cinza que pintavam o topo de azul.
- Bile só numa elipse escura embaixo do bulbo: com a cauda enrolada a face de baixo do télson olha
  para a frente, e um quadrado verde inteiro ali lia como erro.

Motor: `pack_uv` agora encolhe a **altura** da textura até a próxima potência de 2 quando `k > 1`
(`Model.tex_h`; o escorpião ficaria 256×256 com 70% vazio). Com `k = 1` continua quadrada, e o golem
foi conferido byte a byte igual. Animações: elevação da tíbia no apoio do andar (`STANCE_LIFT`,
resolvida contra o QA), garra no golpe e o apoio das pernas no ataque suavizados. O ferrão continua
caindo logo à frente da cabeça (z ≈ −14) apesar da cauda 1,5 px mais longa.

No jogo, conferir: primeiro mob com `render_scale` 0,5 (hitbox igual, pé no chão, tamanho igual ao
antigo) e primeira textura não quadrada (256×128) num GeckoLib.

### Resultado do QA nos mobs atuais (ponto de partida da fase C)

| Mob | Identidade | Pé no chão |
|---|---|---|
| wendigo (`bestial/espiritual`) | **não compila**: Imutável (2297 texels) e Mácula (647) reservadas. Sem essa regra, reprovaria em chuvisco (65,3) e saturação (26,2 < 27,9), com avisos de cor média e dominantes Ferro/Imutável | idle, gore, pounce, rake_ground, hurt (até 0,60) |
| ash_scorpion (`bestial/elemental:fogo`) | sem reprovação; aviso: Ferro 21% dominante (o cinza da cinza) | walk 0,58, attack 0,52 |
| magma_golem (`elemental:fogo`) | **reprova** em saturação (50,3 < 71,4 da Chama); avisos: cor média ΔE 0,217 da Chama, Ferro 51% + Terra 43% dominantes | idle, walk, attack (até 0,59) |

Nenhum dos três é tido como bom: os números acima são o ponto de partida, não um alvo. A repintura de
cada um se julga pelas prévias contra o conceito e a referência externa.

O desvio de valor do Wendigo, medido no render do QA, dá 65 (o 80,8 do plano foi medido no
`01_contact.png`, que tem fundo em degradê e rótulos). Até a fase C o Wendigo não recompila; os assets
já instalados no mod continuam valendo.

---

## Plano original

## Contexto

A forja (`art/forge/`) produz mobs de qualidade bem abaixo do que o motor permite, e a causa foi
medida, não suposta. Comparando o Wendigo de `art/forge/out/wendigo/` com um Wendigo equivalente
feito por um pipeline externo (`wendigo-kit/`, ambos renderizados com iluminação de entidade fiel):

| | forja hoje | referência externa |
|---|---|---|
| Cor média do mob (o que se vê a distância) | **(140, 137, 143)** → Ferro/Aço | (71, 58, 54) → Terra/Couro |
| Desvio do valor (medidor de chuvisco) | **80,8** | 45,4 |
| Peças / caixas | 29 / 92 | 83 / 194 |
| Resolução de geometria | pixel inteiro | meio pixel |
| Texels por pixel do Minecraft | 1 (e só 50 das 256 linhas de UV usadas) | 2 |

Três causas, todas no gerador:

1. **O pintor sorteia chave de paleta por texel.** `paint_texture` chama uma função que devolve
   *uma chave*, e os mobs decidem com `hash01(...) > 0.4` — cara-ou-coroa independente por texel entre
   duas cores distantes da rampa. Sem coerência espacial, a 1 texel/pixel, isso é dithering de
   contraste máximo: a silhueta se dissolve e a média vai para cinza.
2. **As rampas têm 3–4 degraus.** Um pintor que quer 20 níveis de sombreamento numa rampa de 4
   degraus *não tem escolha* senão dithering. O sorteio acima é consequência, não desleixo.
3. **Não existe fator de densidade.** A geometria é autorada e emitida em pixel inteiro, e a textura
   de 256 fica 80% vazia.

O padrão correto já existia no projeto: `art/forge/pixel/core.py` (`Part.intensity()` /
`Part.quantize()`) e `art/forge/block/core.py` (`Tile`: cada pixel guarda (rampa, posição float) e
`bake()` arredonda). A forja de mobs era o único módulo fora do padrão da casa.

### O bug de identidade

`Model.__init__` aceitava `nature=` e nada usava. Por isso `mobs/wendigo.py` declara
`nature="bestial/espiritual"` e pinta com a rampa **Imutável**, que pelo GDD §9.1 é a natureza
**Sagrado**. Decidido com o usuário: o Wendigo passa a usar **Terra (corpo) + Pergaminho (osso e
galhada) + Véu/Lume (luz espiritual), sombra em Tinta**.

### Resultado pretendido

Mobs com a densidade e a leitura de forma da referência externa, sem abrir mão do que funciona:
comportamento em JSON, QA automático, paleta fechada, determinística e gerada do `art/palette.json`.

---

## 1. Pintor contínuo (`art/forge/core.py`) — FEITO

`@m.face_material(nome)` registra um pintor por face que recebe `ctx` (arrays) e devolve `Paint`;
`@m.material(nome)` continua intocado (caminho legado, por texel, devolve chave). Os dois coexistem no
mesmo modelo. Utilitários: `edge_ao`, `face_shade`, `grain`, `ragged`, `noise3`/`fbm3` com frequência
por eixo, `cell_rand`, `worley3`, `smoothstep`. Glow: um degrau derivado acende se a âncora mais
próxima em índice estiver em `Model.glow_keys`; a tag `"glow"` do cubo continua valendo.

## 2. Rampas densas derivadas — FEITO

`art/palette.json` **não muda** (tem quatro outros consumidores). `PAL.dense(chain, steps)` interpola
em OKLab entre as cores autoradas (âncoras, sempre presentes e exatas), distribuindo os degraus por
distância perceptual. `Model.nature` é validado contra o GDD e resolve a cadeia padrão.

## 3. QA de identidade percebida (`art/forge/__main__.py`) — FEITO

Cor média, dominantes a 16 px, teto de desvio de valor (55), piso de saturação auto-calibrado (60%),
teto de área do acento (25%). Ver limiares na decisão 10; só o desvio e a saturação reprovam, o resto
é aviso (decisão 12).

## 4. Fator de densidade K=2 — FEITO

Verificado nos fontes do GeckoLib 4.9.3: `scaleModelForRender` faz só `poseStack.scale(...)` em
`preRender`, em volta do pé, e pula quando `isReRender`. É só visual (a hitbox vem de
`model.width`/`model.height`) e independe do atributo SCALE (campo `"scale"` do JSON, que escala
modelo **e** hitbox).

- `Model(ident, texture, nature, k=1)`. Autoria em pixels; a emissão multiplica por `k`; `pack_uv`
  dimensiona por `k` e tenta crescer a textura duas vezes (×2, ×4).
- `Model.box` valida tamanhos múltiplos de `1/k`.
- Prévias e QA dividem por `k` (escala da câmera, centro, pé no chão, tamanho).
- `plant()`, `walk_anim_speed`, rotações e escalas de animação: espaço de autoria, não mudam.
  **Posição de animação multiplica por `k`** (decisão 5).
- `Model.build` escreve `mob_json["model"]["render_scale"] = round(1/k, 4)` quando `k != 1`.

Java: `MobDefinition.Model.render_scale` (opcional, padrão 1), `GeoRpgMob.DATA_RENDER_SCALE` setado em
`applyDefinition`, e `GeoRpgMobRenderer.render()` seta `scaleWidth`/`scaleHeight` a partir da entidade
antes do `super` (há uma instância só do renderer para todos os mobs, então `withScale` no construtor
seria global).

## 5. Cards de espessura zero — FEITO

Render type padrão do GeckoLib é `entityCutoutNoCull`; `BakedModelFactory` monta os 6 quads e, com uma
dimensão 0, dois viram planos coincidentes opostos. Funciona sem mexer no renderer. `Model.box` aceita
**um** eixo com `to == frm`; `Paint.alpha` dá o recorte; `ragged(...)` é utilitário.

## 6. Repintura e re-autoria dos três mobs existentes — FASE C (falta)

Escopo: **textura + K=2 + geometria densa** para `ash_scorpion`, `magma_golem` e `wendigo`. Por mob:
`k=2`, materiais reescritos com `face_material` e a cadeia da natureza, geometria re-autorada em meio
pixel (apêndices afinados, articulações que as animações pedem, cards onde houver pelo ou franja). O
Wendigo ganha costelas articuladas, falanges e perna digitígrada de 4 segmentos, e troca a rampa
Imutável pela cadeia Bestial+Espiritual decidida acima.

Aproveitar a reabertura de cada animação longa (>2 s: `rake_ground` 2,8 s, `howl` 3,0 s, `pounce`
2,3 s) para somar uma camada de respiração com `Anim.add` (camada procedural aditiva). Isso substitui,
a custo quase zero, a mistura aditiva por peso que o GeckoLib não tem
(`AnimationProcessor.tickAnimation` faz `bone.setRotX(...)` — atribuição, não acumulação).

Consertar também os mergulhos no chão que o QA (tolerância 0,3) agora acusa.

## 7. Mob novo de comparação, nas duas versões — FASE D (feita, 2026-11-25)

**Feito:** o mob escolhido com o usuário foi o **Espírito de cristal** (espiritual; memória de um mineiro
presa no cristal do Véu; GDD, "Cavernas de cristal"). Arquivos:
- `art/forge/mobs/espirito_cristal.py`: **v2** (engine nova, `k=2`, `face_material`, cards do véu, Lume
  nos veios e olhos). Também guarda a geometria, as animações e o `mob_json` compartilhados.
- `art/forge/mobs/espirito_cristal_v1.py`: **v1** (engine antiga: `k=1`, `@m.material` por texel, geometria
  arredondada para pixel inteiro e **sem cards**: o véu vira placa opaca de 1 px). Usa a geometria e as
  animações da v2, para que a diferença seja só de engine.
- Instalados com ids novos: `espirito_cristal_v1` e `espirito_cristal`, nomes "(v1)" e "(v2)".

QA (ambas passam nos reprovadores; `qa.txt` em `art/forge/out/`):

| | v1 (engine antiga) | v2 (engine nova) |
|---|---|---|
| Cubos / ossos | 22 / 13 | 22 / 13 |
| Textura | 64×64 (43 linhas) | 128×128 (84 linhas) |
| Texels por pixel do jogo | 1 | 4 |
| Cards | não (placa de 1 px) | sim (véu com alpha desfiado) |
| Cor média (ΔE da Véu) | (56, 123, 133), 0,054, aviso: Ferro 34% | (69, 129, 136), 0,034, aviso: Ferro 34% |
| Desvio de valor (máx 55) | 34,8 | 41,4 |
| Saturação (mín 38,4) | 77,9 | 70,9 |
| Pé no chão (tolerância 0,3) | até 0,29 px (walk) | até 0,22 px (walk) |

O aviso de Ferro é o tom mais escuro do Véu sendo lido como Ferro escuro, não cinza pintado de propósito.

Leitura das prévias (`compare_cristal_contact.png` em `out/`): v1 é um totem de pixel com chuvisco em
cada face; v2 tem facetas legíveis, veios de Lume e o véu com a borda desfiada. Os dois leem como um
pilar de cristal; o braço só aparece bem pela lateral (o véu da frente o cobre). Esse é o primeiro ponto
a julgar no jogo.

**Ajustes feitos para ambas passarem no pé no chão:** o véu balança menos (4° no passo, 3° no golpe
de dano; era 6° e 8°, que afundavam 0,35 px na v1). Na v1 o arredondamento leva o véu 0,5 px para trás,
e por isso ela fica mais perto do limite (0,29 contra 0,22).

**Para testar no jogo:** `/reload`, depois `/oldstories spawn oldstories:espirito_cristal_v1` e
`/oldstories spawn oldstories:espirito_cristal`, andando entre um e outro. Conferir: o véu não afunda
no chão, o brilho dos olhos e dos veios, e a silhueta à distância.

Especificação original (mantida):

Um mob **inédito**, gerado duas vezes:

- `art/forge/mobs/<novo>_v1.py` — pipeline **atual**: `k=1`, `@m.material` devolvendo chave,
  geometria em pixel inteiro.
- `art/forge/mobs/<novo>.py` — pipeline **novo**: `k=2`, `face_material`, cadeia por natureza,
  geometria densa, cards.

Mesma silhueta, lore, animações e `mob.json` de comportamento (só mudando id e modelo). Escolher o mob
com o usuário antes de autorar; tem que exercitar **cards** (pelo ou franja), **meio pixel**
(apêndices finos) e **brilho** (Lume ou Ferida).

Mob novo não exige Java: há uma única `EntityType` genérica (`GEO_RPG_MOB`), escolhida em runtime pela
presença do campo `"model"` no JSON; o id do modelo é sincronizado como string e o cliente monta os
caminhos a partir dela. JSONs entram por reload listener (`data/oldstories/oldstories/mob/<nome>.json`
→ `oldstories:<nome>`). O nome exibido é o campo `"name"` literal.

**Cuidado com o id.** `install` nomeia os arquivos de destino por **`model.id`**. Então
`mobs/<novo>_v1.py` tem que declarar `Model("<novo>_v1", ...)`, senão o v1 sobrescreve o v2.

---

## Verificação

Regra do projeto: **não rodar Gradle**. O usuário compila e testa.

Offline, a cada mob:
1. `cd art && python -m forge build <mob>` — `qa.txt` tem que passar nas checagens de identidade.
2. Conferir `01_contact.png` e `02_texture_x8.png`; mandar ao usuário a cada iteração significativa.
3. `03_anim_*.png` em todas as animações (pé deslizando, membro atravessando o corpo).
4. Na fase D, comparar v1 × v2 na tabela do Contexto (cor média, desvio, cubos, texels/pixel).

No jogo, pelo usuário (permissão nível 2):

```
/oldstories spawn oldstories:<novo>_v1
/oldstories spawn oldstories:<novo>
```

`spawnMob` não aceita posição nem quantidade: spawna 1 no bloco do jogador. Para o lado a lado,
spawnar, andar, spawnar. `command.oldstories.spawn.no_space` = falta espaço para a hitbox. Depois de
reinstalar assets, `/reload`. `/summon` direto no `geo_rpg_mob` não serve (sai sem modelo e sem IA).

Conferir no jogo: que o `render_scale` não mudou a hitbox, que o pé não afundou nem flutuou, e que o
glow continua aparecendo (`<id>_glowmask.png` por convenção de nome).

## Para quem for executar (sessões novas)

Uma sessão por fase; na C, uma por mob.

Leitura inicial de cada sessão:
1. Este plano (a seção de decisões primeiro).
2. `docs/PIPELINE_ARTE_ESTADO.md` — documento de estado atual.
3. `art/forge/README.md` (convenções, espaço de autoria e a API do pintor contínuo).
4. `art/forge/block/core.py` (`Tile`, `bake()`) e `art/forge/pixel/core.py` (`Part.intensity`,
   `Part.quantize`): o padrão da casa.
5. Um mob como exemplo: `art/forge/mobs/ash_scorpion.py`.

Ao terminar, atualizar `docs/PIPELINE_ARTE_ESTADO.md` e a linha de estado no topo deste arquivo.

### Material de referência

`wendigo-kit/` na raiz é **referência, não código do projeto** — não copiar, não instalar, não
commitar. Ler as técnicas:

- `wendigo-kit/wendigo-kit/tools/modelgen/detail.py` — `paint_model`, `noise3`/`fbm3`/`cell_rand`,
  `gmap`, `smoothstep`, `blend`.
- `wendigo-kit/wendigo-kit/tools/wendigo/gen.py` — `fur_rgb` (frequência anisotrópica
  `(2.4, 0.3, 2.4)`), `edge_ao`, `face_shade`, `ragged`, `drips`, `paint_card`.
- `wendigo-kit/wendigo-kit/GUIA_PARA_O_CLAUDE.md` §4 (textura), §5 (animação) e §6 (armadilhas: ordem
  de Euler em braço erguido, torção em peito inclinado, compensações de repouso).

Fontes do GeckoLib:
`~/.gradle/caches/modules-2/files-2.1/software.bernie.geckolib/geckolib-neoforge-1.21.1/4.9.3/e2e10d33dbda2004a334840a1d96220451cf14a8/geckolib-neoforge-1.21.1-4.9.3-sources.jar`

### Como medir à mão (o QA já faz isso sozinho)

```python
a = np.array(Image.open(path).convert("RGB").crop(box), float)
bgrow = np.median(a, axis=1, keepdims=True)
px = a[np.abs(a - bgrow).sum(2) > 45]
media      = px.mean(0)            # cor a distância
desvio     = px.mean(1).std()      # medidor de chuvisco (teto ~55)
saturacao  = (px.max(1) - px.min(1)).mean()
```

Referência externa medida nas prévias dela: média (71, 58, 54), desvio 32–36, saturação 16–22.

## Fora de escopo

- Camadas aditivas de verdade (segundo `AnimationController`, ou assar a mistura). Reabrir só se um dia
  houver camada **reativa em runtime** (flinch, olhar).
- Mudar o `art/palette.json`, o módulo `pixel/`, o `mob.json` de comportamento ou gameplay.
- Trocar a emissão GeckoLib por `AnimationDefinition` do vanilla.
