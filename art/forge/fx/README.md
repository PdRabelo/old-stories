> **Aviso (2026-11-27):** o motor V1 (`python -m forge.fx build|install`, `scripts/`, `core.py`, `qa.py`) foi apagado junto com o `FxRuntime` do Java. Tudo abaixo que fala dele é história; hoje só vale o Motor V2 (`python -m forge.fx.v2 ...`, módulos em `skills/`).

# Forja de efeitos: partículas em código

> **Motor V2 (efeitos desenhados no cliente):** `fx/v2/` + `fx/skills/<id>.py`, especificação em
> [`docs/FORJA_EFEITOS_V2.md`](../../../docs/FORJA_EFEITOS_V2.md). Resumo no fim deste arquivo. O V1 abaixo
> continua até a migração (seção 11 da especificação).

> Lote 4 da tarefa 2 do [`docs/PIPELINE_ARTE.md`](../../../docs/PIPELINE_ARTE.md). Mesmo padrão das outras forjas: gerador, QA numérico e prévia offline fiel ao jogo.

Um efeito é um arquivo Python em `scripts/`. Ele descreve **emissores** numa linha do tempo, e o motor gera o JSON que o jogo lê, simula as partículas fora do jogo e mede o orçamento.

```
cd art
python -m forge.fx build                 # todos
python -m forge.fx build water_burst     # um só
python -m forge.fx build --no-gif        # sem GIF (mais rápido)
python -m forge.fx install               # build + escreve os JSONs em data/oldstories/oldstories/fx
```

Saída em `art/forge/out/fx/` (fora do git): `<nome>.json`, `<nome>_card.png` (oito instantes + orçamento por tick), `<nome>.gif` (todos os ticks a 20 fps), `overview.png` e `qa.txt`.

## A lição que manda neste motor

A física das partículas foi **lida do código do jogo** (1.21.1, fontes decompiladas no cache do Gradle), não estimada. A tabela `PARTICLES` em `core.py` diz de qual classe veio cada número. E o que ela mostra muda o jeito de escrever efeito:

| controle | o que o jogo faz com a velocidade que o servidor mandou | partículas |
|---|---|---|
| `exata` | usa como está | `cloud`, `poof`, `end_rod`, `splash` (só na horizontal) |
| `parcial` | soma a um empurrão aleatório pequeno | `crit`, `smoke`, `white_ash`, `flame` |
| `ignorada` | **joga fora**: normaliza para um módulo aleatório de 0,06 a 0,18, soma 0,1 para cima e a subclasse ainda multiplica por 0,1 | `dust`, `block`, `glow` |

A `dust` é a única partícula com **cor exata da paleta** — e é justamente a que não anda. Então:

- forma e cor: `dust`, parada;
- movimento: ou uma partícula de controle exato, ou **`drift`**, que move o *ponto de emissão* a cada tick (funciona com qualquer partícula). O vento é feito assim: uma cortina de `dust` emitida num ponto que avança.
- "anel que fecha" não se faz com velocidade: se faz com três emissores de raios diferentes em instantes diferentes.

Outra, do mesmo lugar: cada partícula vai **num pacote por partícula** (`count = 0` no `sendParticles`), porque é o único caso em que o cliente usa a velocidade que veio. Por isso o QA limita o número de partículas por tick: é tráfego de rede.

## Emissor

| campo | o que faz |
|---|---|
| `shape` | `point`, `ring`, `disc`, `column`, `cone`, `spiral`, `line`, `sphere` |
| `radius`, `inner`, `height`, `arc`, `angle`, `length`, `turns` | medidas da forma (cada forma usa as suas; o QA avisa se sobrar campo) |
| `yaw` | gira a forma em torno do eixo vertical (90 = atravessada; é assim que `line` vira a largura de uma fileira) |
| `particle`, `color`, `scale`, `block` | o que nasce (`color` é chave da paleta; `block` é id de bloco) |
| `count`, `start`, `end`, `every` | quantas por emissão e em que ticks |
| `offset`, `drift` | onde nasce e quanto esse ponto anda por tick |
| `dir`, `speed`, `spread`, `jitter` | velocidade pedida, ruído da velocidade e ruído da posição |

Coordenadas: **(frente, cima, lado)**, em blocos. "Frente" é a direção de quem lançou, então o mesmo efeito serve para qualquer direção. Tempo em ticks (20 por segundo).

## QA

Orçamento por tick (40 avisa, 90 recusa), partículas vivas, duração, alcance (o jogo só manda partícula para quem está a 32 blocos), campo de forma sem uso, `inner` maior que `radius`, partícula acesa (pela paleta só Lume e Ferida brilham) e — o mais útil — `speed` numa partícula de controle `ignorada`.

## Fidelidade da prévia

- **Geometria e tempo: exatos.** Saem do mesmo JSON que o jogo lê, pela mesma conta (`core.samples` é o espelho de `FxEmitter.Shape.sample`, em Java; se mexer num, mexa no outro).
- **Física: exata** na forma (gravidade, atrito, vida, velocidade inicial saíram das classes do jogo); os valores aleatórios é que são outros.
- **Desenho: aproximado.** Cada partícula é um quadrado chapado do tamanho certo, sem textura, sem desbotar com a idade e sem a névoa do jogo. As de nuvem (`cloud`, `poof`, `smoke`, `white_ash`) são desenhadas translúcidas para não enganarem o olho.
- O chão da cena é um quadriculado de 1 bloco em verde de campo; o boneco tem 0,6 x 1,8 bloco e o mob, 0,9 x 1,3. É daí que vem o senso de escala.

## No jogo

Os JSONs ficam em `data/oldstories/oldstories/fx/` e são recarregados com `/reload`. Quem toca é `com.oldstories.fx.FxRuntime`:

- o Jato d'Água toca `water_burst` no impacto (campo `fx_impact` do efeito `projectile`);
- `wind_field` e `wind_sea` são tocados pelo ambiente dos biomas (`data/oldstories/oldstories/ambient/`).

Para conferir no jogo: `/oldstories fx list`, `/oldstories fx play <id>`, `/oldstories fx ambient <id>`.

## Motor V2 (passo 2 da FORJA_EFEITOS_V2)

```
cd art
python -m forge.fx.v2 build v2_test          # art/forge/out/fx/v2_test/: JSON, cartão, GIF, vídeo com som, qa.txt
python -m forge.fx.v2 install v2_test        # build + assets/oldstories/fx/ e textures/particle/ (recusa com erro)
python -m forge.fx.v2 selftest               # gerador e ruído contra o Java (javac)
```

- Um módulo por skill em `fx/skills/<id>.py`: `CONST` (tempos compartilhados), `fx()` (lista de `Fx`),
  `textures()` (sprites; lista de imagens = folha), `PREVIEW` (câmera, raio, semente, pontos de fonte),
  `sounds()` (sons sintetizados, ver [`../sound/README.md`](../sound/README.md)), `skill()` (o JSON de
  comportamento, com os ticks do mesmo `CONST`; o install escreve `data/oldstories/oldstories/skill/<id>.json`).
  Exemplo completo: `v2_test_zone.py` (`/oldstories skill test oldstories:v2_test_zone` no jogo).
- Visual de zona: `Fx(..., sustain=(de, até), hold=n)`. O trecho `de..até-1` se repete enquanto a zona existe
  (cada volta com outra semente); quando ela some, o efeito segue do `até` ao fim. A prévia segura `hold` ticks
  (padrão duas voltas). Mesma conta de `FxInstance.effective` (Java) e `Fx.effective` (Python).
- O `build` também gera `<ident>.mp4`: a prévia com a trilha de som (nossos e os do vanilla) nos ticks certos.
- `v2/api.py`: `Fx(...).particle(...).sound(...)`, com os mesmos nomes de campo do JSON (`at=(de, até)` vira
  `from`/`to`). O vocabulário de cada camada está em `SCHEMA`; o QA recusa campo que o jogo ignoraria.
- `v2/rng.py` e `v2/sim.py` são a **mesma conta** de `FxRandom`, `FxNoise`, `FxShape`, `FxParticleLayer` e
  `FxParticle` (Java). Mexeu num lado, mexa no outro e rode `selftest`.
- Prévia: sprites de verdade, cor em OKLab, translúcido por cima do chão e aditivo **somado** por cima de tudo;
  gráfico de vivas por tick nas três qualidades (alta, média, baixa) e vista de cima contra o raio. Não julga
  brilho real, shaders, tremor nem som: o veredito é no jogo (`/osfx play <id> [raio] loop [lento]`).
- QA: erro para campo desconhecido, valor fora do vocabulário, curva com `t` fora de 0..1 ou voltando, cor
  inválida, `inner > radius`, sprite sem textura, som que não existe no `sounds.json` (o do vanilla vem do cache
  de assets do Gradle). Aviso: campo de forma sem uso, `speed` sem `dir`, nome de camada repetido (mesma
  semente), nenhuma camada `essential`, pico acima de 2000 vivas, mais de 3 transições fortes de luz por segundo.
- QA da skill: erro para campo desconhecido (skill, fase, evento), efeito que não existe (nem no módulo nem em
  `assets/oldstories/fx/`), dano em forma `zone` sem zona viva e **dano sem visual no mesmo tick**. Aviso: área
  visual da zona (percentil 90 do raio das partículas na sustentação) diferente do raio de projeto em mais de 15%,
  visual de zona sem `sustain`, `terrain` (ainda sem efeito).

### Passo 5: decalque, passos, laço de som e status no corpo

- `fx.decal(...)`: mancha no chão que segue o relevo (`FxDecalLayer`). `radius` (curva, fração do raio), `edge`
  (borda irregular: amplitude, tamanho das ondas, esmaecer), `rim` (faixa e cor da borda), `passes` (cada um uma
  textura de `textures/fx/<nome>.png` repetindo a cada `tile` blocos pelas coordenadas do mundo, com rolagem,
  cor que multiplica a textura, alfa, e `rim`: `tint` mistura para a cor da borda, `fade` some antes dela),
  `prints` (pegadas de quem anda dentro). As texturas saem do `world_textures()` do módulo
  (`{"fx/<nome>": Image}`; também serve para ícone de efeito, `mob_effect/<nome>`).
- **Passos:** `Fx(..., steps={"stride": 0.8, "reach": 1.0})` e qualquer camada que os use: forma `steps(r)`
  (partícula nasce no pé; `rate` vira partículas por passo), som com `trigger="steps"`, pegadas do decalque. Na
  prévia, `PREVIEW[ident]["walker"] = {"path": [[x, z], [x, z]], "speed", "from", "width"}` anda pelo efeito (a
  caixa que se move) com a mesma regra de passada do `FxInstance`.
- **Laço de som:** `sound(..., loop=True)` toca sem intervalo enquanto a camada estiver ativa (o trecho de
  sustentação de uma zona viva) e some em 6 ticks quando ela sai. Na prévia e no vídeo, o laço aparece como
  `tN..M (laço)`.
- **Som do bloco pisado:** `sound(..., surface="step")` (ou `"break"`) toca o passo do bloco que está embaixo; o `sound`
  da camada é o que a prévia toca (e a reserva sem chão).
- **Status no corpo:** `status_fx()` -> `{id do efeito: {"tint": {...}, "fx": "oldstories:<efeito>", "icon": True}}`, instalado
  em `assets/oldstories/status_fx/`. O status precisa estar na tag `#oldstories:visual`
  (`data/oldstories/tags/mob_effect/visual.json`), senão o servidor não o manda a ninguém (o QA confere). O
  efeito preso ao corpo tem raio de projeto 1 para quem tem 1,8 de altura. `"head": True` leva o
  efeito para cima da cabeça de verdade (no lobo ela fica na frente do corpo). O estado tem que se ler no corpo; `icon` (o desenho do
  efeito solto em cima da cabeça) é só para o que o corpo não consegue contar. Exemplo: `weapon_states.py`.
- **Reações:** `reactions()` -> `{nome: {"when": {"status", "element"}, "consume", "cast", "merge_distance"}}`,
  instalado em `data/oldstories/oldstories/reaction/`.
- Exemplo completo: `mud_pool.py` (decalque, bolhas, respingos e pegadas do andarilho, laço de borbulhar, passos
  de sucção, status Enlameado e Molhado, reação terra + molhado).

### Passo 6: malha, destroços e cor do chão

- `fx.mesh(...)`: geometria procedural texturizada (`FxMeshLayer`). `form` (`funnel`, `cylinder`, `cone`: tubo de
  anéis; `disc`, `ring`: disco deitado; `sphere`), `segments` e `rings`, `radius` (curva no tempo, fração do raio),
  `height` (curva no tempo, blocos), `profile` (raio relativo pela altura: é o que faz o funil), `inner`, `spin`
  (rad/tick), `twist` (rad por bloco de altura), `sway` (o eixo balança, o topo mais; mesma fase em todas as malhas
  da instância, então funis encaixados continuam encaixados), `ripple` (a parede ondula em lóbulos), textura de
  `textures/fx/<nome>.png` com `repeat` [em volta, na altura] e `scroll` por tick (relógio contínuo), `blend`
  (`translucent`: luz do mundo, **sem escrever profundidade**, então a poeira de dentro aparece; `additive`;
  `emissive`), `fade` [base, topo] (pontas macias). Textura de malha aditiva precisa ser preta onde é transparente.
- `fx.block_debris(...)`: pedaços com a textura do chão do lugar (`FxDebrisLayer`). Nascem num ponto do chão em volta
  (`pick`: alcance, busca na vertical, chance de levar a planta de cima em vez do bloco), giram em volta do eixo
  (`spin`), com distância (`radius`, fração do raio) e altura (`height`, blocos) pela vida, e capotam (`tumble`).
  Tudo conta de tempo (sem física), desenhado com o tick parcial. Na prévia são cubos e tufos da cor
  `PREVIEW["ground"]`/`PREVIEW["plants"]`.
- `ground_tint` (0..1) em `particle` e `mesh`: a cor multiplica a do chão embaixo do efeito (cor de mapa do bloco;
  grama conta como terra). A poeira sai da cor da terra, da areia, da neve. Na prévia, `PREVIEW["ground"]`.
- Prévia: a malha é a mesma superfície amostrada em pontos densos, cada face (frente e trás) uma camada
  translúcida, compostas da mais longe para a mais perto; sem a luz direcional do shader de entidade.
- Exemplo completo: `tornado.py` (três funis encaixados, saia de poeira, poeira da cor do chão, destroços e plantas
  arrancadas, laço de vento girando, rajadas, batidas de destroços, zona errante que puxa e ergue).

### Passo 7: raio, luz, tela e tremor

- `fx.bolt(...)`: raio procedural (`FxBoltLayer`). `mode` `strike` (do céu ao chão: `top` {height, spread}),
  `arc` (arco curto no chão: `length` em blocos, `bow`) ou `ring` (corre pelo anel de `reach`: `length` em graus).
  `count` raios ao mesmo tempo (curva), cada um fica `life` ticks no mesmo lugar e refaz a forma a cada `refresh`
  (treme sem sumir); `pulse` é a intensidade pela idade no lugar. Forma: `segments` subdivisões com `jitter`, ramos
  (`branch`). Desenho: fitas viradas para a câmera (brilho largo e núcleo, `width` [núcleo, brilho]), soma do raio do
  jogo sem escrever profundidade. As pontas pousam no chão de verdade. Com `strikes` (padrão no `strike`), os pontos
  onde tocou alimentam a forma `strikes()` das partículas e as luzes `anchor="strikes"` que vêm **depois** na lista
  (o QA avisa). Mesmos sorteios na `sim.py` (`BoltLayer`), conferidos contra o Java.
- `fx.light(...)`: clarão somado virado para a câmera (`FxLightLayer`), textura `textures/fx/<texture>.png` (padrão
  `light_glow`, comum do motor: o brilho está no RGB, preto = nada), `size` em blocos, `flicker`, `anchor`. `anchor="roots"`: onde cada raio sai (base da nuvem). `depth=False`: o chão não corta o quadrado (mas atravessa
  parede). Malha `depth=True`: escreve profundidade (a nuvem esconde a raiz do raio; sem isso as nuvens do céu são
  pintadas por cima da malha). Malha `flat=True`: sem a sombra que o jogo dá pela direção da face (ar claro continua claro).
- `fx.screen(...)`: sobreposição na tela de quem está perto (`FxScreenLayer`, camada de GUI): cor, alfa, `vignette`
  com `texture` (padrão do motor: `screen_vignette`), `range` [cheio, some] em blocos. `flash=True` = clarão.
- `fx.camera_shake(...)`: tremor (`FxShakeLayer`): `intensity` em graus, `pulse` {every, decay, floor}, `range`,
  `freq`, `roll`. Somado de todas as instâncias, com teto de 6 graus.
- Decalque, opções novas do passe: `blend="additive"` (o chão que acende), `map="local"` com `tile` em raios da
  instância e `spin` (textura centrada na origem, girando: o círculo mágico que segue o relevo) e `flicker`.
- Opções do cliente (até o passo 9, sem salvar): `/osfx tremor <0..100>` e `/osfx claroes reduzir|normal`. "Reduzir
  clarões" corta as telas `flash`, limita as luzes a 50% e tira o piscar de luzes, raios e passes de decalque.
- Prévia: raios desenhados como linhas (brilho borrado e núcleo, somados), luzes com a textura de verdade, tela por
  cima do quadro (a câmera da prévia conta como "perto"), tremor como deslocamento do quadro (~3 pixels por grau). O
  QA de clarão mede também uma segunda prévia com "reduzir clarões" e avisa se ela continuar acima do limite.
- Exemplo completo: `thor_wrath.py` (telegrafia com círculo mágico e filetes no anel, conjurador que acende, chegada
  com raio grosso, clarão na tela e tremor forte, tempestade com nuvem, raios contínuos, fogo onde tocam, chão aceso
  e chamuscado, tremor em pulsos, cauda de arcos).

### Migração: onda de chão (Tremor)

- `fx.ground_wave(...)`: o chão de verdade subindo numa onda que corre para a frente (`FxGroundWaveLayer`). O cliente
  desenha **o modelo do próprio bloco** de cada coluna (textura de cada face, a variante sorteada pela posição como no
  chunk, cor do bioma pelo `BlockColors` com o mundo), alinhado na grade, erguido `height × rise(t)` e tombando
  `tilt` para a frente quando a crista passa. A crista anda `speed` blocos/tick de `start` a `length` à frente da
  origem, com `width` de meia largura; `lag` atrasa as laterais (forma de seta). Sem chão no eixo (parede alta ou
  buraco além de `search`), a onda para ali. `crack` deixa uma rachadura (`textures/fx/<texture>.png`) no topo de cada
  coluna assentada. Tudo calculado no `from` (efeito pontual, não preso a zona: a zona andando arrastaria a onda).
- `mode="ring"`: a onda sai da origem para todos os lados (impacto). Colunas de `start` a `length` blocos da origem,
  cada uma sobe `(distância − start) / speed` ticks depois; a altura cai de 1 no centro até `edge` (fração) na borda e
  o tombo é para fora. `width` e `lag` não valem (o QA avisa). Exemplo: `gargoyle_slam.py` (queda da Gárgula de Torre,
  tocado pelo `"fx"` do `ground_slam`). É o único jeito de mostrar o chão levantando: os blocos falsos do servidor
  (`BlockDisplay`) foram apagados por sair com textura diferente do chão.
- Prévia: chão plano, cubos da cor `PREVIEW["ground"]`; a rachadura não aparece. O volume das colunas só se julga
  no jogo.
- Exemplo completo: `tremor.py` (conjuração com o caminho tremendo, batida, onda de chão, crista presa à zona que
  anda, empurrão uma vez por alvo com `forward` e `hit_interval`).

### Migração: projétil, fita e partícula no caminho (Jato d'Água)

- **Projétil com visual V2:** o evento `projectile` do `skill()` ganha `"fx": "oldstories:<id>_flight"`. O
  `SpellProjectile` sincroniza o id, a semente e o tick de início, e o cliente prende o efeito ao projétil, segurado
  enquanto ele existe (use `sustain` curto em laço; ao sumir, toca a saída). Com `fx`, o `fx_impact` também é V2,
  virado pelo ricochete no plano (bloco: o voo refletido na face; mob: o contrário do voo) e com o raio da explosão
  (`radius` > 0). O som do disparo e do impacto vem dos efeitos; nada fixo no Java. No cliente o projétil para no
  ponto do acerto. Sem `fx`, o visual antigo por elemento (V1). `"muzzle": [frente, baixo, direita]` (blocos, a partir do olho) faz o
  projétil sair da mão e mirar no ponto da mira; do olho, a fita fica colada na câmera. A fita some perto da câmera e
  vista de ponta (só no jogo; a prévia não tem câmera perto).
- **Projétil em arco** (Bola de Fogo): `"arc": {"ticks": [perto, longe], "height": [perto, longe]}` no evento `projectile` leva
  até o ponto-alvo por cima de obstáculos; sob teto baixo o arco se achata. Com a fase `"land": {"ticks": n}`, a skill espera a
  queda e os eventos dessa fase acontecem onde o projétil caiu (chão, parede ou mob). `"target": {..., "lock": "release"}` trava a
  mira ao soltar, e a telegrafia aparece aí e fica até a queda.
- `fx.ribbon(...)`: fita virada para a câmera pelo caminho que a instância andou (`FxRibbonLayer`), da posição de agora
  para trás até `age` ticks e `max_length` blocos; `width`, `color`, `alpha` ao longo dela (0 cabeça, 1 cauda);
  textura em `textures/fx/` com `u` atravessando e `v` correndo (`uv_length`, `scroll`); `translucent` ou `additive`.
  Quando a instância para, a cauda alcança a cabeça em `age` ticks. Empilhe duas (corpo e veio claro) para dar volume.
- Partícula: `along_path: true` reparte as partículas do tick no caminho andado nesse tick (sem buracos atrás de algo
  rápido); `inherit` soma uma fração desse movimento à velocidade.
- Prévia: `PREVIEW[<ident>]["motion"] = {"start", "velocity", "ticks"}` faz a instância andar presa a uma entidade de
  mentira e a solta no `ticks` (use o mesmo número no `hold` do efeito). A fita sai amostrada como a malha.
- Exemplo completo: `water_jet.py` (disparo na mão, voo com duas fitas, gotas no caminho, acerto com leque, coroa e
  mancha molhada).

### Árvore de skills: ranks, passivas e Poder Mágico (docs/CLASSES_MAGO.md)

- **Ranks:** o `skill()` pode ter `"ranks": {"max": 5, "values": {...}, "milestones": {...}}`. `values` dá um número
  por rank para um campo que já existe (`"events.bolt.range": [6, 8, 10, 12, 14]`); `milestones` muda ou cria campos
  a partir de um rank (`"3": {"events.bolt.charges": 2}`, `"5": {"events.+": {...}}` acrescenta um evento). Nas
  listas, o caminho usa o índice ou o `"id"` do elemento: dê `"id"` aos eventos que os ranks mexem. A conta está em
  `v2/ranks.py` (igual ao `SkillRanks.java`); a QA confere cada rank inteiro e diz em quais ranks está o problema.
- **Notas dos marcos:** `"notes": {"3": "Duas cargas: guarda um segundo disparo."}` é o texto que a dica da árvore
  mostra para o próximo marco (o jogador não lê o remendo de JSON). Marco sem nota é aviso na QA. Os números de
  `values` aparecem na dica como "atual → próximo", com o rótulo pelo último pedaço do caminho (`range` → "Alcance
  (blocos)"; as chaves `skill.oldstories.value.*` do lang; campo terminado em `_ticks` sai em segundos).
- **Poder Mágico:** dano e escudo de skill de jogador usam `{"power": 60}` (60% do `magic_power` do personagem) no
  lugar de `base` + `per_int`.
- **Passiva:** `skill()` sem `phases`/`events`, com `"passive": {"stats": {"mana_regen": 1.5}}` (números do
  personagem, os de `CharacterStats`). Também aceita `ranks`.
- **Descrição:** `"description"` aparece na dica da árvore.

### Prévias de golpe de mob

- `python -m forge.fx.v2.onmob <mob> <golpe> --phase N --skill <skill>`: rastros de osso na animação de verdade.
- `python -m forge.fx.v2.compose line ...`: efeitos em trechos ao longo de uma linha.
- `python -m forge.fx.v2.compose seq <skill> <efeito>@<tick>[:<corte>] ...`: a skill inteira como o jogo toca
  (vários efeitos no mesmo lugar, cada um no seu tick, com som); vídeo, GIF e quadros-chave em `out/fx/<skill>/`.
- `python -m forge.fx.v2.compose shot <skill> <disparo> <voo> <atravessa> <acerto> --hits 4,7,10 [--behind]`: o projétil
  inteiro contra uma fila de mobs, com som; `--behind` põe a câmera atrás do conjurador. A malha presa a um projétil
  agora acompanha o `motion` na prévia (antes ficava parada na origem).
- `python -m forge.fx.v2.compose lob <skill> [--rank 5] [--behind] [--name arco]`: a skill de projétil em arco inteira (conjuração,
  voo, telegrafia, queda e zona), lida do `skill()`, por cima de um muro e contra três mobs.
- **Raio por rank:** `phases.<fase>.radius` (efeito da fase, ex.: a telegrafia da conjuração) e `radius` nos eventos
  `fx`; -1 (padrão) = o raio de projeto. A Explosão Arcana sobe os dois junto com `target.radius` nos ranks 4 e 5.
- `python -m forge.fx.v2.pov <mob> <golpe> <skill> --phase N --dist 10 --side 0 --sheet 15,54,62`: o que o jogador vê,
  em perspectiva, no salão (`--hall`), com o mob, decalques, luzes, partículas, telas e sons do golpe. ~1 min.
- `python -m forge.fx.v2.cena <mob> <momento> <skill> [--terceira] [--dist 3] [--side 0] [--sheet 12,18] [--tag x]`: a cena
  inteira, em primeira ou terceira pessoa, com o mob animado e as linhas do tempo do JSON dele. `momento` é um golpe ou `fase2`,
  `fase3`, `fim`, `sumir`, `atordoar`, `acordar` (as deixas fora de golpe: `phases[].fx`, `defeat.fx`, `minion.wake_fx`/`vanish_fx`).
- `python -m forge.gui.falas <mob> <momento> <skill>`: a mesma cena com as falas e a barra do chefe por cima, na fonte do jogo.
- **Deixa num osso** (`anchor: "bone"`): o `offset` é em unidades do geo (32 por bloco com k=2), não em pixels do modelo.
- **O alcance de um golpe de mob** medido do centro dele é `largura/2 + 0,83 + reach`: é esse o raio que se desenha no chão
  (`fx/skills/shade_blows.py`, `area`). Em chefe e lacaio a área é redonda; nos outros, é a caixa do Minecraft.
