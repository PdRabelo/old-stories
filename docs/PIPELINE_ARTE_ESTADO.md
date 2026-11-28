> **Aviso (2026-11-27):** as partes deste arquivo sobre a forja de efeitos V1 (`python -m forge.fx install`, `fx/*.json`, `/oldstories fx play`) estão obsoletas: o V1 foi apagado e substituído pela forja V2 (`docs/FORJA_EFEITOS_V2.md`).

# Pipeline de arte: estado dos lotes 2 a 5 (sessões de 2026-11-24)

> Continuação de [`PIPELINE_ARTE.md`](PIPELINE_ARTE.md). Este arquivo é o que importa ler primeiro
> agora: diz o que ficou pronto, o que não ficou e o que conferir.

Lotes 2, 3, 4 e 5 prontos para revisão; a tarefa "terminar o conteúdo" (quatro skins de NPC e
ícone/impacto das quatro skills de arcana e terra) também está pronta, na seção "Tarefa 2b" no
fim deste arquivo. **Nada foi compilado nem testado
no jogo** (regra do projeto: o usuário compila e testa).

## Lote 1 — itens e ícones: pronto (sessão anterior), à espera do veredito no jogo.

## Lote 2 — blocos, plantas e veios: PRONTO para revisão

Motor novo: [`art/forge/block/`](../art/forge/block/README.md) (gerador + QA + prévia, como a forja
de mobs e a de pixel). Reaproveita `Mask`/`Canvas` da forja de pixel; o que é novo é que **tudo é
periódico** (toroide), porque textura de bloco repete.

```
cd art
python -m forge.block build            # prévias e QA em art/forge/out/block/
python -m forge.block install          # escreve textura, modelo, blockstate, loot table, lang e defs
```

Nove blocos de exemplo, um por categoria pedida: `imperial_brick`, `imperial_pillar` (coluna),
`archipelago_plank`, `white_sand`, `mold_table` (bloco de profissão), `veil_crystal_vein` (minério),
`veil_cluster` (cacho com luz), `field_herb` e `rot_fungus` (plantas).

Conferir em `art/forge/out/block/`: `overview.png` (todos), `<nome>_card.png` (faces, repetição 3x3,
cubo com a luz do jogo e cena no mundo) e `qa.txt`.

### Pontos de atenção do lote 2

1. **Java novo, não compilado:** `registry/ModBlocks.java` lê `src/main/resources/oldstories_blocks.json`
   e registra os blocos no início do mod — **nenhum bloco é fixo no código**. `block/PlantBlock.java`
   é a planta (sem colisão). `OldStories.java` ganhou uma linha (`ModBlocks.BLOCKS.register`) antes
   dos itens. Se o build reclamar, o suspeito número 1 é `.offsetType(BlockBehaviour.OffsetType.XZ)`
   em `ModBlocks.register` (balanço aleatório das plantas): apagar essa linha não muda mais nada.
2. **Blocos entram na aba criativa** junto com os itens (a aba lista `ModItems.ITEMS`), sem
   comportamento, só para conferência visual — igual ao lote 1.
3. **Sem tags vanilla** (`mineable/*`, `#leaves`) e sem receita. O mundo é indestrutível, então a
   loot table gerada existe só para o log não reclamar.
4. **QA avisa "superfície ruidosa"** em pedra rachada, coluna e minério: é a junta escura de 1 px
   contando como diferença entre vizinhos. Esperado, não é erro.
5. **A cena da prévia não tem oclusão de ambiente** (o jogo escurece os cantos). Parede e chão
   aparecem um pouco mais limpos aqui do que vão ficar no jogo.
6. `white_sand` ficou bem lisa de propósito (areia fina); se parecer chapada no jogo, subir o
   `grain` e a amplitude de `dunes` no arquivo dela.

## Lote 3 — NPCs: PRONTO para revisão

Motor novo: `art/forge/npc/` (`layout.py`, `core.py`, `qa.py`, `preview.py`, `__main__.py`).
Skin de jogador 64x64 descrita por parte e face, com luz automática (topo claro, degradê, quina
escura, sombra de encaixe). A prévia usa o `forge.render` dos mobs com a geometria do modelo de
jogador, **validada contra uma skin oficial do Minecraft** (rosto na frente, mecha no lado certo).

```
cd art
python -m forge.npc build lysa_merchant
python -m forge.npc install lysa_merchant   # skin + aponta o "texture" do JSON do NPC
```

Cinco NPCs, todos instalados e apontados em `data/.../npc/*.json`: **Lysa** (mercadora),
**Aldric** (`guard_captain`), **Thalion** (`arcane_master`), **Gorm** (`earth_spirit`) e
**Nerea** (`water_spirit`). Nenhum JSON aponta mais para textura de zumbi, de jogador ou de afogado.

Decisões de cada skin (direção de `npcs/*.py`):

- **Aldric:** pele `abc`, cabelo e barba grisalhos (`ijk`), peitoral de ferro, ombreiras, cinto de
  couro; brasão de ouro (`o`/`n`) no peito; capa curta de Brasa e Chama na camada de fora, costas e
  laterais, com barra de ouro velho.
- **Thalion:** pele pálida `def`, cabelo e barba de Véu profundo (`tu`), manto de Véu com capuz na
  camada de fora, vestes de pergaminho (`efg`) na barra e nas pernas; **uma** runa de Lume no peito.
  A testa tem uma faixa de cabelo nas laterais, para não aparecer um degrau de pele entre cabelo e barba.
- **Gorm:** pedra de Ferro escuro (`hij`) com grão de ruído e rachaduras de Terra; camada de fora de
  pedra, o que dá a silhueta pesada; musgo de Campo (`pqrs`) nos ombros, por cima da pedra (a camada
  de fora cobre o torso e os braços, então o musgo vai nela), e no topo da cabeça; olhos de Broto
  (`s`) de dois pixels, sem branco.
- **Nerea:** corpo de Véu (`tuv`), cabelo de Cristal e Lume (`vw`) com ruído para as correntes; uma
  franja de cristal na camada de fora; **um** fio de Lume na bochecha.

Pontos de atenção do lote 3:

1. **Renderer trocado** (`client/render/TexturedHumanoidRenderer.java`): de `ModelLayers.ZOMBIE`
   para `new PlayerModel<>(context.bakeLayer(ModelLayers.PLAYER), false)`. Isso é o que faz a camada
   de fora (chapéu, capa, manga, bolsa) aparecer e tira o espelhamento do braço e da perna esquerdos.
   Feito depois de as quatro skins estarem instaladas. **Não compilado** (regra do projeto): a
   assinatura do construtor foi conferida nas fontes decompiladas do cache do Gradle
   (`PlayerModel(ModelPart, boolean)`). O renderer também desenha os mobs `bandit*` (que usam skins de
   jogador), e o modelo de jogador é o certo para eles.
2. **As skins não foram aprovadas esteticamente.** Conferir `art/forge/out/npc/<nome>_card.png` (quatro
   vistas, pose de conversa, mapa da skin). Pontos a olhar no jogo: o rosto do Thalion, que é escuro
   por causa do capuz e da barba, e a legibilidade da Nerea a distância.
3. O QA de skin cobre paleta, buracos na camada de dentro, pixel fora das caixas, rosto sem
   contraste e partes sem volume. Não mede legibilidade a distância. Os quatro passam sem erro; a
   Nerea teve aviso de "partes sem volume" nas pernas e foi corrigida (tons `tuv` a 0,5).
4. Lição de forja: a camada de fora (`jacket`, `sleeves`) **cobre** a de dentro; pintura por baixo
   dela não aparece. Musgo e detalhe de ombro vão na camada de fora.

## Lote 4 — efeitos de skill (tremor, lamaçal, partículas): PRONTO para revisão

Motor novo: [`art/forge/fx/`](../art/forge/fx/README.md). Um efeito é um arquivo Python em
`scripts/` que descreve **emissores** numa linha do tempo; o motor gera o JSON que o jogo lê,
simula as partículas fora do jogo e mede o orçamento por tick.

```
cd art
python -m forge.fx build              # prévias (cartão + GIF) e QA em art/forge/out/fx/
python -m forge.fx install            # escreve data/oldstories/oldstories/fx/<id>.json
```

Sete efeitos: `tremor_cast`, `tremor_row`, `mud_pool_spawn`, `mud_pool_ambient`, `water_burst`,
`wind_field` e `wind_sea` (os dois últimos servem ao lote 5).

Conferir em `art/forge/out/fx/`: `<nome>_card.png` (oito instantes + gráfico de partículas por
tick), `<nome>.gif` (a animação inteira a 20 fps) e `qa.txt`.

### A descoberta do lote 4 (vale para tudo que vier depois)

Os **fontes decompilados do Minecraft estão no cache do Gradle**, junto com os assets do jogo:

```
~/.gradle/caches/neoformruntime/intermediate_results/sourcesWithNeoForge_*_output.zip   (código)
~/.gradle/caches/neoformruntime/intermediate_results/stripClient_*_resourcesOutput.jar  (assets)
```

Foi de lá que saíram a física das partículas e o formato das texturas de água — do mesmo jeito que
a forja de mobs tinha copiado as transformações do GeckoLib. O que se aprendeu lendo:

1. **A `dust` não anda.** O construtor de `Particle` joga fora a velocidade que o servidor mandou:
   normaliza para um módulo aleatório de 0,06 a 0,18, soma 0,1 para cima, e a `DustParticleBase`
   ainda multiplica por 0,1. Como a `dust` é a única com cor exata da paleta, a conclusão é que
   **cor e movimento não vêm na mesma partícula**. Movimento se faz com partícula de controle
   exato (`cloud`, `poof`, `end_rod`, `splash` na horizontal) ou com `drift`, que anda com o
   *ponto de emissão*. É assim que o vento funciona.
2. **Velocidade exata custa um pacote por partícula** (`count = 0` no `sendParticles`; com
   `count > 0` o jogo espalha tudo em gaussiana e perde a forma). Por isso o QA tem orçamento:
   40 partículas por tick avisa, 90 recusa.
3. **A água do jogo é muito mais calma do que parece**: 1,77 de mudança média por quadro na
   parada, 3,19 na correndo. Serviu de régua para o lote 5 não entregar uma água fervendo.

### Pontos de atenção do lote 4

1. **Java novo, não compilado:** pacote `com.oldstories.fx` (`FxScript`, `FxEmitter`,
   `FxParticles`, `FxRuntime`) e `command/FxCommands.java`. `FxRuntime.tick()`/`clear()` entraram
   no `MagicEvents`, o loader no `DataReloadEvents` e `/oldstories fx` no `OldStoriesCommands`.
2. **A geometria dos emissores está escrita duas vezes**, em `core.py` (`samples`) e em
   `FxEmitter.Shape.sample`. É de propósito — é o que faz a prévia valer —, mas mexeu num, mexa no
   outro.
3. O visual antigo saiu de cena: o tremor e o lamaçal não mandam mais partícula fixa no código.
   Os ids ficam no JSON e têm padrão: `fx_cast`/`fx_row` no efeito `tremor` da skill,
   `fx_spawn`/`fx_ambient` em `combo/mud.json`, `fx_impact` no efeito `projectile` (o Jato d'Água
   já aponta para `water_burst`).
4. Conferir no jogo com `/oldstories fx list`, `/oldstories fx play <id>` e
   `/oldstories fx ambient <id>` (GM). Depois de `python -m forge.fx install`, precisa de `/reload`.
5. A prévia desenha cada partícula como um quadrado chapado, sem a textura nem o desbotar do jogo.
   Tamanho, densidade e tempo são para confiar; o brilho exato, não.

## Lote 5 — água e vento: PRONTO para revisão

### Água

Motor novo: [`art/forge/fluid/`](../art/forge/fluid/README.md).

```
cd art
python -m forge.fluid build        # prévias e QA em art/forge/out/fluid/
python -m forge.fluid install      # escreve por cima da água do jogo
```

Gera `water_still.png` (16x512, 32 quadros) e `water_flow.png` (32x1024), com os `.mcmeta`, no
formato exato lido dos arquivos do jogo. Duas camadas: um **corpo** quase chapado numa faixa
escura e estreita, e **cáusticas** — as cristas de um ruído miúdo, elevadas a uma potência alta
até sobrar só o fio fino, em dois tons claros. É a cáustica que faz a água parecer limpa; corpo
claro demais vira leite (foi a primeira tentativa, descartada).

O `install` escreve em **`assets/minecraft/`**: a água não é um bloco do mod, é a do jogo, e a
textura é cinza porque o jogo multiplica pela `water_color` do bioma.

### Pontos de atenção da água

1. **Sobrepõe a água do mundo inteiro.** Confirmar no jogo que o recurso do mod ganha do vanilla
   (deve ganhar, mas nunca foi testado aqui) e olhar como ficou no rio e no oceano, não só na
   praia.
2. **O que separa o Arquipélago é a cor do bioma, não a textura.** O campo `water_color` do YAML
   do worldgen ainda não está preenchido em nenhum bioma (todos usam o azul padrão `#3f76e4`).
   Sugestão, da faixa do Véu: perto de `#4fb0b3`. A prévia já mostra a textura com essa cor.
3. O alfa é 165 (vanilla 180): de propósito, para ver mais fundo. Se a água ficar "fina" demais no
   oceano, subir para 175 em `fluids/water.py`.
4. A prévia compõe a água sobre o fundo só com alfa; o jogo ainda põe névoa e escurece com a
   profundidade. Serve para julgar clareza, não a cor final debaixo d'água.

### Vento

Sistema novo: `data/oldstories/oldstories/ambient/<id>.json`, lido por
`com.oldstories.ambient.AmbientEffect` e tocado por `AmbientEvents`. De tempos em tempos, cada
jogador ganha uma rajada **a barlavento**, e é o script de FX que leva as partículas até ele.

Dois arquivos: `wind_field.json` (campo e floresta, efeito `wind_field`) e `wind_sea.json` (mar e
praia, efeito `wind_sea`).

A direção do vento é **uma só para o mundo inteiro** e gira devagar (uma volta a cada algumas
horas de jogo, com uma oscilação por cima): vento que muda de direção a cada rajada não parece
vento.

### Pontos de atenção do vento

1. **Java novo, não compilado:** pacote `com.oldstories.ambient`, registrado no `OldStories.java`
   e no `DataReloadEvents`.
2. Os biomas citados nos JSONs (`oldstories:campo`, `floresta`, `mar`, `praia`) são os do worldgen
   atual. Deserto, montanha e pico nevado ainda não têm ambiente — é copiar um dos dois e trocar
   o efeito.
3. O campo `push` (empurrão no jogador) existe e está em zero. Ligar só depois de ver o visual: um
   vento que empurra pode atrapalhar plataforma.
4. O custo por tick é baixo (só nos ticks múltiplos do intervalo de cada efeito é que o bioma de
   cada jogador é consultado), mas nunca foi medido com muitos jogadores.

## Tarefa 2b — NPCs, ícones e impacto das skills

Esta tarefa fechou o que faltava do lote 3 e do lote 4: quatro skins de NPC, ícones próprios e
efeito de impacto para as quatro skills que ainda usavam item do vanilla. Nenhum motor novo.

### A. Skins de NPC

Aldric, Thalion, Gorm e Nerea: ver "Lote 3" acima (decisões e pontos de atenção). Instaladas com
`python -m forge.npc install <nome>`, e o renderer trocado para `PlayerModel` depois delas.

### B1. Ícones (forja de pixel)

Quatro módulos novos em `art/forge/pixel/items/`, todos com uma forma só, grande e distinta:

| arquivo | ícone | fundo | o que é a forma |
|---|---|---|---|
| `skill_arcane_bolt.py` | Projétil Arcano | `0tv` (Véu) | orbe de Véu com rastro e núcleo de Lume |
| `skill_arcane_blast.py` | Explosão Arcana | `0tv` | coroa de Véu em volta de um núcleo de Lume (a área) |
| `skill_stone_lance.py` | Lança de Pedra | `0ab` (Terra) | haste de Terra em diagonal, com ponta de Ferro |
| `skill_arcane_barrier.py` | Barreira Arcana | `0tv` | escudo de porcelana (Imutável) com botão de Véu |

Registrados em `registry/ModItems.java` (mesmo padrão de `SKILL_TREMOR`), com as chaves de idioma
em `pt_br.json` e `en_us.json`, e o campo `"icon"` das quatro skills apontando para
`oldstories:skill_<nome>`. Os avisos de "contorno grosso" nos ícones são os de moldura (ver o
README da forja de pixel): o contorno encosta na borda do ícone. Um ajuste: o rastro do Projétil
Arcano foi clareado (de Véu para Véu claro e Lume), porque sumia no fundo escuro.

### B2. Efeitos de impacto (forja de FX)

Três scripts em `art/forge/fx/scripts/`, instalados em `data/oldstories/oldstories/fx/`:

- `arcane_burst` — impacto do Projétil Arcano: casca de Véu em dois passos, faíscas
  `enchanted_hit` na horizontal e três pixels de Lume. 29 partículas, pico 19 por tick.
- `arcane_blast` — explosão da Explosão Arcana: flash de Lume, quatro anéis que crescem até o
  **raio 3** (o mesmo `radius` da skill), e faíscas `enchanted_hit` saindo para fora em dois disparos.
  97 partículas, pico 33 por tick (abaixo do aviso de 40).
- `stone_burst` — impacto da Lança de Pedra: lascas de `block` com pedra, casca de poeira em Terra e
  um anel rasteiro de poeira clara. 36 partículas, pico 20 por tick.
- `shield_cast` (B3, opcional, feito) — conjuração da Barreira: cúpula de Imutável que abre em três
  passos, centrada na altura do peito, com um pulso de Auréola no primeiro tick. 46 partículas.

### B2 (ligação no jogo)

- `fx_impact` foi acrescentado no efeito `projectile` das três skills: `arcane_bolt` →
  `oldstories:arcane_burst`, `arcane_blast` → `oldstories:arcane_blast`, `stone_lance` →
  `oldstories:stone_burst`.
- **`SpellProjectile.explode()`** (Java, não compilado): se `impactFx != null`, toca o efeito da pasta
  fx e **pula** as partículas fixas (`EXPLOSION` e a `burst` do elemento); o som continua. É o mesmo
  padrão que `impact()` já usava. Sem `fx_impact`, o visual antigo continua.

### B3. Escudo (Java, não compilado)

- `SkillEffects.Shield` ganhou o campo `fx_cast` (opcional, padrão `oldstories:shield_cast`), no
  mesmo padrão do `Tremor`, mas tocado no `execute` (o escudo não tem tempo de conjuração próprio).
  O arquivo `arcane_barrier.json` não precisou mudar: o padrão já aponta para `shield_cast`.

### Pontos de atenção da tarefa 2b

1. **Java novo, não compilado:** `ModItems.java` (quatro itens), `SpellProjectile.explode()`,
   `SkillEffects.Shield` (campo `fx_cast`) e `TexturedHumanoidRenderer` (`PlayerModel`). Se o build
   reclamar, os suspeitos são, nessa ordem, o construtor do `PlayerModel` e a assinatura do
   `Shield`, que mudou (três campos agora).
2. **Não mexido, de propósito:** o rastro de voo dos projéteis arcanos continua fixo no código
   (`SpellProjectile.trail()`: `DRAGON_BREATH` ou `WITCH`). Só o impacto e a explosão foram ligados
   ao JSON, que era o que a tarefa pedia. Trocar o rastro é o próximo passo natural, se o visual de
   voo incomodar.
3. Conferir no jogo com `/oldstories fx play arcane_burst`, `arcane_blast`, `stone_burst` e
   `shield_cast`, e com `/oldstories npc spawn <npc>` para os NPCs. A aba criativa "Old Stories"
   lista os ícones. Depois de `install`, precisa de `/reload`.
4. Os ícones de skill continuam sendo itens registrados (provisório, como antes).

## Forja de mobs: pintor contínuo, K=2 e QA de identidade — fases A e B PRONTAS

Plano completo, decisões e o que falta: [`FORJA_MOBS_PLANO.md`](FORJA_MOBS_PLANO.md) (fases C e D).
API: seção "Pintor contínuo" do [`art/forge/README.md`](../art/forge/README.md).

- `art/forge/core.py`: `@m.face_material` (pintor por face em numpy, devolve `Paint`), rampas densas
  derivadas em OKLab (`PAL.dense`; `palette.json` não mudou), tabela `NATURES` e validação da
  natureza, `Model(k=2)` com meio pixel, `m.card(...)` (espessura zero, com alpha). O caminho antigo
  (`@m.material`) continua igual: os três mobs saem **byte a byte idênticos** ao que saíam antes.
- `art/forge/__main__.py`: QA de identidade (linhas `identity:` no `qa.txt`) e prévias que descontam o
  k. Tolerância de pé no chão apertada de 0,6 para 0,3 px.
- **Guardrails enxutos** (decisão 12 do plano): rampa reservada fora da natureza é erro de build
  (Imutável só Sagrado; Mácula só Corrompido/Abissal); chuvisco e acinzentar reprovam o QA; cor média,
  dominantes e acento são só aviso. O conceito do mob decide o resto.
- Estado dos mobs atuais (nenhum é referência de qualidade): escorpião sem reprovação, com aviso; golem
  **reprova** em saturação; o **Wendigo não recompila** (usa
  Imutável e Mácula) até a fase C — os assets dele já instalados no mod continuam valendo. Só a string
  de natureza mudou em `ash_scorpion` (`bestial/elemental:fogo`) e `magma_golem` (`elemental:fogo`),
  porque Elemental agora exige subtipo.

**Fase C, escorpião (2026-11-24): feito e instalado.** `ash_scorpion` em `k=2`, pintor contínuo, 103
cubos em meio pixel, textura 256×128 (o `pack_uv` agora encolhe a altura quando `k > 1`; `k = 1`
continua byte a byte igual). QA sem aviso nem reprovação, pé no chão consertado em todas as animações.
Números e lições em `FORJA_MOBS_PLANO.md`, seção "Fase C: escorpião". Faltam `magma_golem` e `wendigo`.

### Pontos de atenção (Java novo, não compilado)

1. `MobDefinition.Model` ganhou o 8º campo, `render_scale` (opcional, padrão 1). `GeoRpgMob` sincroniza
   em `DATA_RENDER_SCALE`; `GeoRpgMobRenderer.render()` põe em `scaleWidth`/`scaleHeight` antes do
   `super`. O `ash_scorpion` é o primeiro mob que usa (`render_scale` 0,5).
2. Quando o primeiro mob k=2 entrar, conferir no jogo: hitbox igual, pé no chão (o GeckoLib escala em
   volta do pé) e glow aparecendo (a `OptionalGlowLayer` re-renderiza com `isReRender`, que pula a
   escala — por isso não escala duas vezes).

## Forja de mobs V3: cor livre, marchas e autoria — PRONTA (2026-11-25), aguarda teste no jogo

Especificação, o que foi feito, calibração e desvios: [`FORJA_MOBS_V3.md`](FORJA_MOBS_V3.md) (seção
"Feito na V3"). API: seção "Forja V3" do [`art/forge/README.md`](../art/forge/README.md).

- **Cor livre** (`Model(color="free")`): amostra contínua das rampas, rampas derivadas por mob
  (`m.ramp`), `Paint(rgb=, glow=)`, `mix/shade/tint` em OKLab, `max_colors` opcional. Modo `"ramp"` é o
  padrão e os sete mobs antigos saem **byte a byte iguais**. Saturação e desvio de valor viraram aviso.
- **Marchas**: `step_cycle`/`leg_ik`/`FK` no motor, `m.gait()` mede a passada e escreve `model.gaits`;
  QA estima a taxa no passeio e na perseguição. Java: `PhasedAnimationController` (tempo integrado),
  marchas sincronizadas ao cliente e escolhidas pela velocidade real, `"movement"` no JSON do mob.
- **Autoria**: `Model(body, waive, head, focus, reference)`, prévias `04_head`, `05_silhouette`,
  `00_vs_ref`, avisos `focal_point`, `head_contrast`, `skull_block`, `thin_front`, `gait_lift`,
  `gait_rate`; `eye`, `strands`, `drips`, `band`, `m.taper_chain`, `m.hang`.
- Validação instalada com ids novos: `wendigo_a3_v3`, `magma_golem_v3`, `ash_scorpion_v3`,
  `espirito_cristal_v3` (originais e assets antigos intocados).

### Pontos de atenção (Java novo, não compilado)

1. `MobDefinition` tem agora **16 campos** (o máximo do `RecordCodecBuilder`): o 16º é `movement`. Um
   campo novo no nível de cima vai precisar agrupar (como `Ranged`/`Rewards`).
2. `MobDefinition.Model.walk_anim_speed` virou **opcional** (padrão 1); com `gaits` ele é ignorado.
3. `GeoRpgMob`: `DATA_GAITS` (string "anim,stride,cycle,enter,exit;..."), velocidade medida no cliente
   por `getX() - xo` com média móvel (α 0,3), permanência mínima de 10 ticks por marcha, taxa
   `clamp(v·ciclo/(stride·escala), 0,5, 2,0)`; `stride` do JSON é na escala 1 e o jogo multiplica por
   `getScale()`.
4. `PhasedAnimationController.adjustTick` reimplementa a regra de reinício do GeckoLib 4.9.3 (zera com o
   `tickOffset`); se o GeckoLib for atualizado, conferir esse método de novo.

## O que falta na tarefa 2

- Veredito do usuário, no jogo, dos lotes 1 a 5 e da tarefa 2b (skins, ícones e efeitos).
- Ícone de skill ainda é um item registrado; o certo é a barra aceitar textura direto.
- Rastro de voo dos projéteis arcanos ainda fixo no código (ver tarefa 2b, ponto 2).
