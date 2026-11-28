# Guia para o Claude: modelos procedurais de alto detalhe para Minecraft

Este guia descreve como o Wendigo deste kit foi feito, para você reproduzi-lo, modificá-lo ou criar outros mobs com
o mesmo nível de detalhe. Leia junto com o código: `tools/wendigo/gen.py` é o exemplo completo e
`tools/modelgen/detail.py` e `tools/modelgen/zrender.py` são as ferramentas.

**Ponto central:** um único script Python é a fonte de verdade para geometria, textura e animações. Ele emite o Java
e as texturas e renderiza prévias **das mesmas animações** que vão para o jogo. Você itera olhando as prévias, sem
abrir o jogo. Mande prévias para o usuário a cada iteração significativa; ele quer acompanhar e corrigir cedo.

---

## 1. Fluxo de trabalho

1. **Referência**: entenda a silhueta pedida (proporções, postura, elementos marcantes).
2. **Geometria** no `gen.py`: hierarquia de peças, caixas e materiais.
3. **Textura**: pintura procedural em coordenadas 3D por material.
4. **Prévias estáticas** (`--preview DIR --only stills`): olhe de frente, de lado, em 3/4 e de perto na cabeça.
   Corrija proporções e textura antes de animar.
5. **Animações** em keyframes no `gen.py`.
6. **Inspeção** com `tools/wendigo/frames.py`: folhas de quadros de vários ângulos e `--feet` para conferir o
   contato dos pés. Só depois gere os GIFs (`--clips ...`), que são lentos.
7. **Java**: modelo (camadas de animação), render state, renderer e entidade (IA com o momento do dano casado com
   os quadros da animação).
8. **Compile** (`./gradlew compileJava`).

Verifique numericamente sempre que puder: imprima extremos (`Model.extents`), a altura das mãos e a posição dos pés
por quadro. Muitos erros de animação são invisíveis numa imagem parada e óbvios num número.

## 2. Convenções de coordenadas

- **Unidades**: pixels do Minecraft (16 = 1 bloco). **+Y para baixo**, a criatura olha para **−Z**, o **chão fica em
  y = 24**.
- O lado **direito** da criatura fica em **−X**. Escreva só o lado direito e espelhe com `Model.sided()`, usando
  `mx(s, x, w)` para a origem das caixas, `sx(s, x)` para pivôs e `srot(s, r)` para rotações (inverte y e z).
- **Fator de densidade K = 2**: a geometria é escrita em pixels com precisão de meio pixel (todos os tamanhos são
  múltiplos de 0,5) e emitida K vezes maior. A textura fica com 2 texels por pixel. O renderer sobrescreve
  `LivingEntityRenderer#scale` com `poseStack.scale(1/K)`. Isso **mantém os pés no chão**, porque nesse renderer a
  escala é aplicada **antes** do `translate(0, -1.501, 0)`. As peças raiz escalam em torno de y = 24.
- **Rotação**: `ModelPart` aplica X, depois Y, depois Z (`rotationZYX`). `zrender.rot_matrix` replica isso
  exatamente.

## 3. Geometria (`detail.Model`)

```python
M = Model()
M.part(name, parent, pivot, rot=(rx, ry, rz), boxes=[(id, origin, size, material, inflate), ...])
```

- **Hierarquia do Wendigo**: `body` (quadril, sem caixas) → `pelvis` → `abdomen` → `chest` → `neck` → `head` →
  `jaw`. O peito (`chest`) tem `ribcage`, com 12 costelas como **peças separadas** articuladas no esterno, além de
  braços, antebraços, mãos, 4 dedos × 3 falanges e o polegar. As galhadas são cadeias de peças com pontas afinadas.
  As pernas são digitígradas (coxa, canela, jarrete e pé) e ficam penduradas em `body`, **não** em `pelvis`, para
  que torcer o tronco não torça as pernas.
- **Cards**: caixas com espessura zero e alpha recortado servem para pelos esfiapados, barbela, pelos eriçados e
  penas. O `entityCutout` descarta a face de trás, e as duas faces do card existem, então ele é visível dos dois
  lados.
- **`counter_hang(nome)`**: calcula a rotação de repouso para que uma peça pendure reto na vertical, apesar da
  rotação dos pais. Foi usado nos penduricalhos das galhadas.
- **Apoio no chão**: depois de montar tudo, ajuste o pivô de `body` com `M.lowest_y([...pés...])` para os pés
  tocarem y = 24.
- **Materiais** podem ser tuplas com parâmetros, por exemplo `("antler", t0, t1)` para o gradiente ao longo da
  galhada ou `("card", min, max, para_cima)`.
- **Mais caixas e partes articuladas dão mais vida.** Costelas, dedos, mandíbula e orelhas separados permitem as
  animações mais expressivas. Planeje as articulações pensando nas animações que serão pedidas.

## 4. Textura em 3D (`detail.paint_model`)

O pintor recebe, **por face de caixa**, as coordenadas locais da peça (X, Y, Z em pixels) de cada texel, mais face,
normal, material e dimensões. Pinte **campos 3D**, não imagens 2D:

- `noise3(X, Y, Z, freq)`: ruído de valor determinístico (hash, sem estado). Use frequência **anisotrópica** para
  fios de pelo: alta através, baixa ao longo. `fbm3` gera oitavas; `cell_rand` dá um valor por célula/texel.
- Assim o padrão **continua entre faces e entre caixas** da mesma peça, e as duas faces de um card batem
  exatamente.
- Detalhes posicionais também são campos 3D: órbitas dos olhos como elipsoides em coordenadas da cabeça, costelas
  pintadas seguindo a mesma curva das costelas de geometria, faixas de pintura de guerra como fatias em Z.
- `gmap(v, paradas)` é um mapa de gradiente. `ragged(...)` faz bordas pelo↔pele recortadas. `drips(...)` faz
  sangue escorrendo em +Y local. `edge_ao` escurece as bordas (bom para osso e chifre).
- **Brilho**: a função de pintura pode devolver um segundo array; ele vira `*_glow.png`, desenhado com
  `RenderTypes.eyes` numa `EyesLayer`.
- **Armadilhas de textura**: polvilhar gelo em cada texel parece ruído branco (deixe raro e sutil). Sangue uniforme
  parece luva vermelha; use filetes com ruído esticado. Muito vermelho no crânio (pintura e sangue juntos) fica
  sujo. Olhos grandes e brilhantes ficam cartunescos; pontos pequenos dentro de órbitas fundas assustam mais.

## 5. Animações (`detail.Anim`) → `AnimationDefinition` do vanilla

```python
a = Anim(comprimento, loop=False)
a.rot("bone", (t, x, y, z), ..., (t, x, y, z, "l"))   # graus; "l" = linear (estalos e tiques)
a.pos("bone", ...)                                     # pixels, +Y para baixo (o emissor converte)
a.scale("bone", ...)                                   # deslocamentos aditivos (0.05 = +5%)
```

- Tudo é **aditivo** sobre a pose da malha (o vanilla usa `offsetRotation`, `offsetPos` e `offsetScale`). Por isso
  as animações se combinam por peso no Java: `idle` (sempre, atenuado em movimento), `walk` com peso
  `(1 - corrida) * velocidade`, `RUN_POSE` estático com `apply(0L, corrida)` mais o ciclo `RUN`, e as de um disparo
  só (`BITE`, `SWIPE_*`, `SCREAM`) via `AnimationState`, iniciadas por eventos de entidade.
- A interpolação Catmull-Rom do vanilla é replicada exatamente em `zrender.sample_channel`, então a prévia é fiel.
- **Sinais** (espaço da malha): +xRot leva o fundo de uma peça para trás (+Z) e o topo para frente. Em peças do lado
  direito, +zRot abre o fundo para fora (−X). Peças que se estendem ao longo de −Z (pescoço, pé) descem a ponta com
  +xRot.
- **Utilitários**: `both(anim, canal, "osso", chaves_direita[, chaves_esquerda])` espelha para o lado esquerdo.
  `periodic(pontos, comprimento, defasagem)` gera ciclos defasados (galope rotatório: membros esquerdos atrasados).
  `Anim.mirrored(keep=...)` gera a versão esquerda (peças assimétricas em `keep` mantêm o nome). `jitter` e `wave`
  no `gen.py` geram tremores e ondulações (dedos em sequência, mãos fora de fase).
- **`plant(anim, lado, controles)`**: IK de pé por Gauss-Newton (`detail.solve_ik`). Os controles são
  `(t, deslocamento_dedo_z, altura_dedo, altura_calcanhar)` em relação à postura de repouso. Ele resolve coxa,
  canela, jarrete e pé a cada 0,05 s, preferindo as chaves já escritas (regularização baixa, `reg=0.002`; com uma
  regularização forte o IK não alcança o alvo). Use em qualquer animação em que o corpo se desloca com os pés no chão.
- O emissor gera **um método por animação** para não estourar o limite de 64 KB de bytecode por método da JVM.

### O que tornou as animações convincentes

- **Corpo inteiro.** Um ataque não é só o braço: o peso vai para uma perna, o outro pé dá um passo e planta, o
  quadril prepara e depois chicoteia para dentro do golpe, o braço livre faz contrapeso, a cabeça mantém os olhos na
  presa (contra-rotação do pescoço) e chega atrasada depois do golpe. O movimento passa do ponto e assenta com um
  quique. O usuário rejeitou explicitamente a patada com as pernas paradas.
- **Antecipação → ação → continuação → acomodação** em todo movimento grande.
- **Tiques com chaves lineares** (cabeça que estala para o lado, mandíbula que bate) num idle longo e irregular
  (6 s) dão o ar "errado" e assustador. Cada entidade usa uma defasagem no idle (`idleOffset`) para um grupo nunca
  sincronizar.
- **Exagero anatômico**: costelas que se abrem a partir do esterno, mandíbula que desencaixa (rotação além do
  natural mais posição deslocada), dedos ondulando em sequência.
- **Ouça o pedido do usuário**: o primeiro grito era um bote para frente; ele queria **olhando para cima com o peito
  aberto e as mãos mexendo**. Mostre o GIF e pergunte antes de seguir para a jogabilidade.

## 6. Armadilhas que encontramos (evite)

- **Ordem de Euler em braço erguido**: com o braço apontando para cima, o sinal "para fora" do zRot **inverte**.
  Com +z, o braço atravessou por cima da cabeça para o outro lado.
- **Torção no peito inclinado**: o peito em repouso está inclinado ~52°, então o yRot dele gira em torno de um eixo
  torto e joga o ombro oposto através do corpo. Faça torções de tronco na **pelve** (quase vertical).
- **Compensações de repouso**: o braço em repouso compensa a inclinação do peito (xRot −60°). Se uma animação
  endireita o peito, o braço gira para frente junto ("braços de zumbi"). Compense com +xRot no braço.
- **Curvas que se somam**: dobrar pelve, abdômen, peito e pescoço juntos soma os ângulos e enfia a cabeça no chão.
  Distribua e contra-gire o pescoço para manter a cabeça nivelada.
- **Pés**: qualquer `body.pos` desloca os pés. Ou compense com IK (`plant`), ou aceite deslizar só quando a criatura
  está andando.
- **Espelhamento** de peças sem par (os penduricalhos) quebra a emissão; use `mirrored(keep=...)`.
- **Corrida**: amplitudes grandes no braço (mais de 90° somando pose e ciclo) deixam os braços horizontais. Tome
  cuidado com coxas que sobem demais e tiram os pés do chão.

## 7. Jogabilidade (Java, NeoForge 26.3)

- **Dano no quadro certo**: o objetivo de corpo a corpo só **inicia** o ataque (evento de entidade → `AnimationState`
  no cliente). A entidade conta ticks e aplica o dano no tick do impacto da animação (mordida a 0,36 s, patada a
  0,46 s, grito a 0,7 s), verificando o alcance de novo nesse momento.
- **Corrida de quatro**: a flag de sprint (sincronizada) liga a mistura `runAmount` no cliente; no servidor, um
  modificador de velocidade transitório.
- **Grito**: um objetivo de prioridade 1 com flags `MOVE`, `LOOK` e `JUMP` segura a criatura parada enquanto
  `screamTick > 0`.
- **APIs do 26.3 que diferem de versões antigas**: `Identifier` (não `ResourceLocation`); `entity.syncVelocity`
  (não `hurtMarked`); loot tables usam `"modifier"` com entradas `"type"` (não `"functions"`/`"function"`);
  `RenderTypes.eyes(...)`; render states (`extractRenderState`); `KeyframeAnimation.apply(long ms, float escala)`
  e `bake(root)`; `level().isClientSide()`. Em outra versão, adapte apenas o Java: a parte Python é independente
  de versão (exceto `emit_animations_java`, que segue a API de `AnimationDefinition`).

## 8. Checklist para um mob novo

1. Copie `tools/wendigo/gen.py` para `tools/<mob>/gen.py`; troque as saídas (nomes de classe e pastas).
2. Escreva a geometria do lado direito com `sided`; ajuste os pés ao chão.
3. Defina os materiais e o `paint(ctx)`.
4. Gere prévias estáticas, mostre ao usuário e itere.
5. Escreva as animações (idle longo e irregular; locomoção; ataques de corpo inteiro com `plant`).
6. Inspecione com `frames.py` (vários ângulos e `--feet`) e depois gere os GIFs para o usuário.
7. Escreva no Java: modelo com camadas, render state, renderer (escala 1/K e camada de brilho) e entidade (dano no
   quadro do impacto).
8. Registre e adicione recursos: lang, ovo gerador, loot, spawn.
9. Compile.
