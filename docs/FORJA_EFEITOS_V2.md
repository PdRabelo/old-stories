# Forja de efeitos e skills V2: efeitos desenhados no cliente, skills completas e som em código

> Especificação para um agente implementador. Escrita em 2026-11-25, depois de uma sessão de
> brainstorming com o usuário (a mesma que produziu a [`FORJA_ITENS_V3.md`](FORJA_ITENS_V3.md)). Leia
> inteira antes de mexer em código; as decisões da seção 1 não se rediscutem, se reportam.
>
> **Depende da forja de itens V3.** Só comece depois que estes passos da V3 estiverem prontos: 1 (módulos
> compartilhados: `color.py`, `materials.py`), 3 (`elements.py` e `elements_render.py`), 5 (`sheets.py`,
> folha de partícula). O 5b (projétil com modelo) foi feito e desfeito: projétil de skill não passa por
> item, e a 2 blocos por tick nenhum modelo aparece. **O visual do Projétil Arcano é desta V2**, como rastro
> no caminho (o que se lê num projétil rápido); um modelo próprio só para projéteis lentos, e então como
> modelo avulso carregado pelo Java, nunca como item. Confira a seção "Feito" da V3.
>
> Leitura prévia: [`art/forge/fx/README.md`](../art/forge/fx/README.md) (o motor atual e o que ele ensinou
> sobre as partículas do jogo), [`art/forge/README.md`](../art/forge/README.md) (forja de mobs: tempos
> compartilhados, padrão gerador + QA + prévia), [`docs/PIPELINE_ARTE.md`](PIPELINE_ARTE.md) (regras do
> projeto) e `docs/GDD.md` (classes, elementos, combate).

### Como usar este documento (para o agente implementador)

- Siga a ordem da seção 13. Cada passo tem um critério de "pronto"; não pule para o seguinte sem ele.
- Uma sessão por passo grande. Ao fim de cada sessão, registrar o feito na seção "Feito" no fim deste
  arquivo (criar quando o primeiro passo terminar), com desvios e o porquê.
- **Fonte de verdade técnica:** fontes decompilados do Minecraft e do NeoForge em
  `~/.gradle/caches/neoformruntime/intermediate_results/sourcesWithNeoForge_*_output.zip`; assets do jogo em
  `build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar`. O que este documento chama
  de "conferido" saiu de lá (NeoForge 21.1.267); o que não foi conferido está marcado **verificar**.
- **Não rodar Gradle** (o usuário compila e testa), não fazer commit sem o usuário pedir, padrões de
  jogabilidade em JSON (nunca fixos no Java), textos em pt-br primeiro, guardrails enxutos (erro só para o
  que o agente não enxerga; o resto é aviso).
- Divergiu porque o jogo não permite? Escolha a alternativa mais próxima, registre e avise. Divergiu por
  gosto? Pergunte.

## 0. Contexto: o que existe hoje e por que não serve

| Peça atual | Onde | Problema |
|---|---|---|
| Efeitos de partícula em JSON | `fx/FxRuntime.java`, `art/forge/fx/`, `data/oldstories/oldstories/fx/*.json` | só partículas do vanilla; a única com cor exata (`dust`) não se move; **um pacote de rede por partícula** (`sendParticles` com `count = 0`), então o QA limita o tamanho dos efeitos. Por isso tudo parece vanilla reaproveitado |
| Tremor e lamaçal | `magic/Tremors.java`, `magic/MudPools.java`, `magic/BlockDisplays.java` | o visual é feito com `BlockDisplay` (blocos de verdade como entidades): o lamaçal parece um carpete no chão |
| Projéteis de magia | `entity/SpellProjectile.java` | invisível (`NoopRenderer`); a V3 de itens dá a ele um modelo (passo 5b da V3) |
| Skills | `skill/SkillEffects.java`, `skill/SkillDefinition.java`, `data/.../skill/*.json` | cada skill é um efeito único (`"effect": {"type": ...}`), sem linha do tempo, e executa só para `ServerPlayer` com `PlayerStats` |
| Habilidades de mob | `mob/ability/*.java` | interface separada (`MobAbility`, presa a `RpgMob`) |
| Reação molhado + terra = lama | `magic/MudCombo.java`, `data/.../combo/mud.json` | reação fixa, não generalizada |

## 1. Decisões tomadas com o usuário (não rediscutir)

1. **O servidor guarda o estado de jogo, o cliente desenha.** O servidor tem poucos números por efeito
   (posição, raio, força, direção, semente, tick de início) e calcula tudo o que é jogo: dano, puxão,
   status. O cliente simula e desenha o visual. É o que os mods de clima fazem com furacões gigantes em
   multiplayer. Visual não precisa ser à prova de trapaça.
2. **Semente compartilhada:** todos os jogadores veem os mesmos raios nos mesmos lugares, sem o servidor
   mandar cada raio.
3. **Forja completa, como a de mobs:** um arquivo Python por skill gera **visual, som e comportamento**
   juntos, com **tempos compartilhados** (o tick do impacto é uma constante só, usada no dano e no visual).
4. **Som feito em código** (síntese), em camadas com sons do vanilla chamados pelo nome. A prova de
   conceito desta sessão (trovão, eletricidade e furacão "ok, mas básicos"; lamaçal "muito aguado e
   bolhudo") mostrou que é viável e que o nível precisa subir (seção 8).
5. **Shaders:** o efeito precisa funcionar **sem** pacote de shaders e ficar mais bonito **com**. Nada de
   shader GLSL próprio no piloto; usar os tipos de renderização do jogo (aditivo, emissivo, translúcido),
   que os pacotes de shaders costumam ler e realçar.
6. **Conjurador genérico:** as skills executam sobre uma interface de conjurador, implementada agora só
   para o jogador. Mobs e NPCs ganham implementação quando o usuário unificar as entidades (projeto
   separado, depois deste). Nenhuma skill muda quando isso acontecer.
7. **Nunca bloquear a skill por excesso de efeitos.** O jogo reduz **o visual** por cliente (opção de
   qualidade, distância, efeitos de outros jogadores); a lógica de jogo continua inteira. Sem limite de
   zonas no servidor.
8. **Fortalecimento por terreno só no Elementalista**, e ele muda **forma e custo**, não dano (mais
   esferas, área maior, conjuração mais rápida, visual saindo da fonte real: a esfera sobe do lago). A
   afinidade do alvo muda o dano. Skills que **exigem** a fonte são opção do JSON, não regra.
9. **Piloto: Lamaçal, Furacão e Ira de Thor** (seção 10).
10. **Em aberto (não decidir, não fechar porta):** mecânica de classe do Elementalista (combinar elementos
    tipo Invoker ou reações tipo "terra em alvo molhado vira lama"); regras de PvP, duelo e cidade; skills
    que exigem fonte.
11. **Depois do piloto, mas no formato desde já:** efeitos na tela da vítima (tela azulada no
    congelamento, alucinação do futuro cultista) e efeitos visíveis no corpo do alvo (pele azulada,
    pingando água).
12. **Tremor de câmera** é parte importante do impacto (o usuário destacou na Ira de Thor), com opção de
    desligar. **Reduzir clarões** também é opção do cliente (acessibilidade).
13. **Skill de criação `/forge-skill`**, separada; o usuário unifica as entradas das forjas depois.
14. **Skills atuais são refeitas no motor novo mantendo os ids** (`tremor`, `water_jet`, `arcane_bolt`,
    `arcane_blast`, `arcane_barrier`, `stone_lance`); o lamaçal de `BlockDisplay` sai.

## 2. Arquitetura

```
 ┌───────────── SERVIDOR (data/) ─────────────┐        ┌────────────── CLIENTE (assets/) ──────────────┐
 │ skill/<id>.json  ──►  SkillTimeline         │        │ fx/<id>.json ──► FxDefinition (camadas)        │
 │   (custo, alvo, eventos por tick)           │        │                                                │
 │        │                                    │ ponto  │ FxPlayPayload ──► FxInstance (efeito pontual)  │
 │        ├─ dano, puxão, status, reações ─────┼──────► │ SpellZone (entidade) ──► FxInstance preso a ela│
 │        ├─ FxPlay (efeito pontual) ──────────┤ pacote │ SpellProjectile ──► modelo + rastro            │
 │        └─ SpellZone (efeito que dura/anda) ─┤entidade│                                                │
 │ Caster (jogador agora; mob/NPC depois)      │        │ camadas: partícula, malha, raio, decalque,     │
 │ AffectRule ("posso afetar este alvo?")      │        │ modelo, rastro, luz, tremor, tela, som         │
 └─────────────────────────────────────────────┘        └────────────────────────────────────────────────┘
```

Separação de arquivos (importante): o **visual** é recurso do cliente e mora em
`assets/oldstories/fx/<id>.json` (carregado por um `ResourceManagerReloadListener` do cliente, registrado em
`RegisterClientReloadListenersEvent`; recarrega com F3+T). O **comportamento** é dado do servidor e mora em
`data/oldstories/oldstories/skill/<id>.json` (`/reload`). Datapacks não chegam ao cliente, então o visual não
pode ficar em `data/`. O servidor só manda **ids** de efeito.

## 3. Frente 1 — Runtime de efeitos no cliente

Pacote novo `com.oldstories.fx.client` (o `FxRuntime` atual continua até a migração da seção 11 e depois sai).

### 3.1 `FxInstance` e o relógio

- `FxClient` guarda as instâncias vivas e as avança em `ClientTickEvent.Post`. Desenha em
  `RenderLevelStageEvent` (estágio `AFTER_PARTICLES` para o aditivo e `AFTER_TRANSLUCENT_BLOCKS` para o
  translúcido; **verificar** qual estágio cada pacote de shaders respeita melhor, ver 3.4).
- Uma instância tem: definição, origem, base (frente, cima, lado, como o `FxRuntime` atual), semente,
  **tick de início no relógio do mundo** (`level.getGameTime()` do servidor), parâmetros (raio, escala,
  pontos de fonte) e, opcionalmente, uma entidade a que está presa (zona, projétil, conjurador, alvo).
- **Tempo:** `t = gameTime_cliente - start + partialTick`. Quem entra no alcance no meio do efeito vê o
  efeito no ponto certo (a instância começa "adiantada"). Atraso de rede não desincroniza o visual do
  dano mais do que o ping.
- **Determinismo:** todo sorteio de uma instância sai de um `RandomSource` semeado com
  `seed ^ hash(camada) ^ índice`, nunca de `Math.random`. Dois clientes desenham a mesma coisa.

### 3.2 Camadas (o vocabulário do motor)

Cada definição é uma lista de camadas com janela de tempo (`from`, `to` em ticks) e parâmetros que podem
ser **curvas** (valor por tempo normalizado: `[[0, 0], [0.2, 1], [1, 0]]`, interpolação linear ou suave).

| Camada | O que desenha | Como (técnico) |
|---|---|---|
| `particle` | partícula com textura nossa | um `ParticleType` próprio (`oldstories:fx`), registrado uma vez (`RegisterParticleProvidersEvent`), que recebe nas opções o id do sprite e os parâmetros. Física local: gravidade, arrasto, vórtice (gira em volta de um eixo), atração para um ponto, ruído de turbulência, colisão opcional. Curvas de tamanho, cor (OKLab interpolado), alfa e rotação. Brilho cheio opcional. Emissor com forma (as mesmas do motor atual: ponto, anel, disco, coluna, cone, espiral, linha, esfera) e taxa por tick |
| `mesh` | geometria procedural texturizada | cilindro, cone, anel, disco, esfera, funil (cilindro de raio variável por altura). Parâmetros: segmentos, raio e altura por curva, giro, ondulação (deslocamento senoidal por anel, com fase por tempo), textura com **UV correndo** (rolagem em u e v por tick). Desenhada com `VertexConsumer` direto |
| `bolt` | raio procedural | polilinha por subdivisão com deslocamento aleatório (semente), ramificações com probabilidade e profundidade, **redesenhada a cada N ticks com outra semente** (raio contínuo que treme). Desenhada como fitas viradas para a câmera, como faz o `LightningBoltRenderer` do jogo (mesmo tipo de renderização: `RenderType.lightning()`, aditivo) |
| `decal` | mancha no chão que segue o relevo | ver 3.3 |
| `model` | modelo 3D de item (da forja de itens V3) | `ItemRenderer` com `ItemDisplayContext.NONE`, posição, escala, giro e alinhamento por curva. Meteoro, lanças, estacas de terra |
| `block_debris` | pedaços com a textura do bloco do lugar | lê o `BlockState` real em volta (cliente tem o mundo) e desenha cubinhos com o sprite do bloco. Destroços do furacão, estilhaços do meteoro |
| `trail` | rastro que segue uma entidade ou ponto | fita com largura e cor por idade, até 40 pontos |
| `light` | clarão | sprite aditivo grande virado para a câmera (a mesma técnica do `HaloLayer` dos mobs) e, para quem está perto, a camada `screen_flash` |
| `camera_shake` | tremor de câmera | `ViewportEvent.ComputeCameraAngles` (conferido): soma de ruído suave em pitch/yaw/roll; intensidade por curva × queda com a distância × opção do cliente |
| `screen` | sobreposição na tela | camada de GUI (`RegisterGuiLayersEvent`, conferido): cor, vinheta, clarão. Para quem está perto ou para quem foi afetado (seção 9) |
| `sound` | som | `SimpleSoundInstance` local na posição (ou preso a entidade, com `AbstractTickableSoundInstance`), com tom e volume por camada. Sons nossos e do vanilla pelo nome (seção 8) |

### 3.3 Decalque (o lamaçal de verdade)

O lamaçal de hoje é um carpete porque é feito de blocos. O decalque é uma **malha calculada uma vez** quando
a instância nasce:
1. para cada coluna (x, z) dentro do raio, procurar de `y_origem + 3` até `y_origem - 3` a primeira face
   de cima sólida com ar em cima (`BlockState.isFaceSturdy(..., Direction.UP)` ou forma de colisão);
2. gerar um quad por coluna nessa altura **+ 0,01**, com UV pelo mundo (`x / tamanho_do_tile`), para a
   textura emendar entre colunas;
3. em degraus, gerar o quad vertical que liga as alturas (a lama "escorre" pelo degrau);
4. a borda vem de uma **máscara de alfa** irregular (ruído com a semente), aplicada por vértice, mais um
   anel de borda com textura própria (lama mais seca e clara);
5. a malha cresce e encolhe por curva (`radius`), cortando pela máscara: a lama se espalha e seca.

Desenho com `RenderType.entityTranslucent(textura)` e a luz do mundo no ponto (o chão escuro deixa a lama
escura). Textura animada (folha de quadros da `sheets.py`): brilho molhado que se move devagar, bolhas
**raras e lentas** (a lição do som vale para a imagem: lama é viscosa, não é água).

### 3.4 Tipos de renderização e shaders

- **Aditivo:** `RenderType.lightning()` (conferido: transparência `SRC_ALPHA, ONE`) para raio, faísca, luz.
  `RenderType.eyes(textura)` para sprites aditivos texturizados.
- **Emissivo:** `RenderType.entityTranslucentEmissive(textura)` para malhas que brilham (funil elétrico,
  núcleo do meteoro).
- **Translúcido comum:** `RenderType.entityTranslucent(textura)` para poeira, lama, fumaça.
- **Partícula:** a `ParticleRenderType` do jogo (`PARTICLE_SHEET_TRANSLUCENT`); para partícula aditiva,
  uma `ParticleRenderType` própria que liga a mistura aditiva no `begin` (a interface é aberta no 1.21.1,
  conferido). **Verificar com shaders:** se a partícula aditiva própria sumir ou ficar opaca com um pacote
  de shaders, cair para a translúcida com brilho cheio.
- **Proibido no piloto:** shader GLSL próprio, efeitos de pós-processamento (`PostChain`), escrita no buffer
  de profundidade de forma não padrão. São o que mais quebra com pacotes de shaders.
- **Teste obrigatório no fim do piloto:** os três efeitos sem shaders e com dois pacotes populares (o
  usuário escolhe; sugerir um "leve" e um "pesado"). Registrar o que muda.

### 3.5 Qualidade e orçamento (no cliente)

- Opção do cliente "Qualidade dos efeitos": alta (1,0), média (0,6), baixa (0,3). Multiplica taxa de
  partículas, segmentos de malha e ramificações de raio. Camada que declara `essential: true` (o decalque
  do lamaçal, o funil do furacão) nunca some.
- Efeitos de **outros jogadores** × 0,6 e efeitos a mais de 32 blocos × 0,4 (valores no arquivo de
  configuração do cliente, não no código).
- Teto de partículas do motor por quadro (padrão 6000) com descarte das mais velhas e das mais longe.
- Opções "tremor de câmera" (0 a 100%) e "reduzir clarões" (corta `screen_flash` e limita a variação de
  brilho das camadas `light` a 50%).
- **Nada disso existe no servidor.** O servidor nunca recusa uma skill por causa de visual.

### 3.6 Depuração no jogo (acelera mais que qualquer prévia)

- `/oldstories fx play <id> [raio] [loop] [slow <fator>]` (comando do cliente): toca o efeito na mira, em
  loop e em câmera lenta. `fx reload` relê só `assets/oldstories/fx/` (mais rápido que F3+T).
- `/oldstories skill test <id>`: conjura a skill sem custo nem recarga, na mira.
- Sobreposição de depuração (F3 ou comando): instâncias vivas, partículas, custo por camada.

## 4. Frente 2 — Sincronização

| Situação | Mecanismo | Por quê |
|---|---|---|
| Efeito pontual (explosão, impacto, conjuração) | pacote `FxPlayPayload` (id, origem, frente, semente, tick de início, parâmetros, pontos de fonte) com `PacketDistributor.sendToPlayersTrackingChunk` (conferido) | um pacote por efeito, não por partícula |
| Efeito que dura ou anda (furacão, lamaçal, tempestade) | entidade `SpellZone` | o jogo já sincroniza posição, rastreia alcance, cuida de chunk carregado e de quem chega depois |
| Projétil | `SpellProjectile` (com modelo, V3) + camada `trail` presa a ele | idem |
| Efeito preso a uma entidade (mão do conjurador, corpo do alvo) | `FxPlayPayload` com id da entidade | a instância segue a entidade |

`SpellZone`: entidade sem colisão e sem física própria, com dados sincronizados (`EntityDataAccessor`): id
da definição de zona, semente, raio atual, dono, tick de início, estado (fase). Movimento pelo servidor
(furacão anda; o cliente interpola). **Não é salva** (zonas duram segundos; ao carregar o mundo, descartar).
O renderizador da entidade cria e mantém a `FxInstance` da zona; quando a entidade some, a instância toca
sua fase de saída (`exit`) e termina.

## 5. Frente 3 — Skills no servidor

### 5.1 Conjurador

```java
public interface Caster {
    LivingEntity entity();
    Vec3 eyePosition();            // origem dos raios de mira
    Vec3 lookDirection();
    Vec3 handPosition(HumanoidArm arm);   // de onde sai o efeito de mão (aproximado no servidor)
    float stat(String name);       // "int", "str", "power"... lido do sistema de cada conjurador
    boolean spend(SkillCost cost); // mana, vida, cargas
    Allegiance allegiance();       // a que lado pertence (jogador, facção, monstro)
}
```

`PlayerCaster` agora (embrulha `ServerPlayer` e `PlayerStats`). `MobCaster` e `NpcCaster` quando as
entidades forem unificadas. Toda a execução de skill recebe `Caster`, nunca `ServerPlayer`.

### 5.2 Regra de afetar

Um ponto único, `AffectRule.canAffect(Caster caster, LivingEntity target, AffectKind kind)` (`kind`: dano,
puxão, status nocivo, cura, buff), consultado por **toda** skill. Hoje: jogador não afeta jogador (dano e
nocivos), afeta mobs; dentro de região protegida, **sem efeito de jogo** em nada que a região proteja (o
visual toca igual). Quando o usuário decidir PvP, duelo e cidade, só esta classe muda, com as regras em JSON
(`data/oldstories/oldstories/affect_rules.json`).

### 5.3 Linha do tempo da skill

O JSON da skill deixa de ter um `effect` único e passa a ter **fases e eventos por tick**:

```json
{
  "name": "Ira de Thor",
  "icon": "oldstories:skill_thor_wrath",
  "cost": { "mana": 90 },
  "cooldown_ticks": 200,
  "target": { "type": "ground", "range": 18, "radius": 6.5 },
  "telegraph": { "fx": "oldstories:telegraph_circle_storm", "visible_to": "all" },
  "phases": {
    "cast":    { "ticks": 50, "interruptible": true, "fx": "oldstories:thor_wrath_cast", "on": "caster" },
    "active":  { "ticks": 80, "zone": "oldstories:thor_wrath_zone" },
    "recover": { "ticks": 20 }
  },
  "events": [
    { "tick": 0,  "phase": "active", "type": "fx", "fx": "oldstories:thor_wrath_impact" },
    { "every": 4, "phase": "active", "type": "damage", "shape": "zone",
      "amount": { "base": 6, "per": { "int": 1.4 } }, "element": "wind", "damage_type": "oldstories:storm",
      "hit_interval": 4, "status": { "id": "oldstories:blind", "chance": 0.15, "ticks": 60 } }
  ],
  "terrain": null
}
```

- **Tempos compartilhados:** a forja escreve o JSON da skill e o do efeito a partir das mesmas constantes
  Python. O `tick` do evento de dano e o `from` da camada de impacto saem da mesma variável.
- **Tipos de evento** do piloto: `fx`, `damage`, `pull` (vetor para o centro e para cima, por curva de
  distância), `push`, `status`, `spawn_zone`, `projectile` (o atual, só partículas; o rastro é desenhado por esta V2), `move_zone`
  (trajetória do furacão: reta, errante com semente, segue o alvo). Novos tipos entram no `TypedRegistry`
  que já existe (`SkillEffects.REGISTRY`).
- **Muitos acertos seguidos:** o jogo ignora dano dentro da janela de invulnerabilidade de 10 ticks, a
  menos que o tipo de dano tenha a tag `minecraft:bypasses_cooldown` (conferido em `LivingEntity.hurt`).
  Criar tipos de dano próprios (`data/oldstories/damage_type/storm.json` etc.) e marcar com essa tag os de
  skills de muitos acertos. A cadência fica sob controle da skill: `hit_interval` por alvo (a zona guarda o
  último tick de acerto de cada alvo). **Não** zerar `invulnerableTime` à mão.
- **Puxar jogadores:** o servidor calcula. Mob: `setDeltaMovement` direto. Jogador: o movimento é do
  cliente, então depois de mudar `deltaMovement` marcar `hurtMarked = true` (é o que faz o jogo mandar o
  pacote de movimento, como no empurrão). Limitar a velocidade somada por tick para não arremessar ninguém
  pelo mapa.
- **Status:** como `MobEffect` (o projeto já tem `ModEffects` e o efeito Molhado), com id no JSON.
- **Reações (em aberto, porta aberta):** `data/oldstories/oldstories/reaction/<id>.json` generaliza o
  `combo/mud.json`: `{"when": {"status": "oldstories:wet", "element": "earth"}, "do": [eventos]}`. O
  piloto só migra a reação do lamaçal; a mecânica de classe fica para quando o usuário decidir.

### 5.4 Terreno (só Elementalista)

```json
"terrain": {
  "source": { "blocks": "#oldstories:terrain/water", "fluids": "#minecraft:water", "radius": 6, "surface_only": true },
  "scale": [ { "count": 0, "value": 0 }, { "count": 8, "value": 1 }, { "count": 30, "value": 2 } ],
  "affects": { "projectile_count": [3, 6, 10], "radius": [1.0, 1.15, 1.3], "cast_ticks": [1.0, 0.85, 0.7] },
  "require": 0,
  "visual_sources": 6
}
```

- Na conjuração, o servidor varre o cubo do raio **uma vez** (até ~13³ = 2197 blocos, só leitura, barato) e
  conta as superfícies da fonte. `scale` dá um nível (0, 1, 2); `affects` diz o que cada nível muda.
  **Nunca muda dano** (decisão 8).
- `visual_sources`: os N pontos de fonte mais próximos vão no `FxPlayPayload`, e o visual sai deles (as
  esferas sobem da água real; o fogo sobe da lava).
- `require`: número mínimo de blocos para poder conjurar (0 = sempre pode). Opção, não padrão.
- Só o Elementalista usa: a classe declara `"terrain_affinity": true` (`data/.../class/elementalist.json`) e
  o campo só tem efeito para conjurador dessa classe.

### 5.5 Telegrafia

Toda skill pode declarar `telegraph` (efeito no chão durante a conjuração, visível para todos). Mobs vão
usar o mesmo campo quando forem conjuradores. Padrão: círculo com a área exata, para inimigos e aliados
lerem o que vem. É também o "círculo mágico" da conjuração da Ira de Thor.

## 6. Frente 4 — Forja de efeitos V2 (Python)

A pasta `art/forge/fx/` ganha o motor V2 ao lado do V1 (`fx/v2/`), até a migração. Um arquivo por skill em
`art/forge/fx/skills/<id>.py` define:

- `CONST`: os tempos compartilhados (ticks de cada fase e de cada impacto);
- `fx()`: as definições de efeito (camadas da seção 3.2), escritas com uma API Python que espelha o JSON
  (`Fx("thor_wrath_zone").bolt(...).mesh(...).decal(...)`), com curvas como listas;
- `textures()`: sprites, folhas de partícula e texturas de malha, pintados com `color.py`, `materials.py`
  e `sheets.py` (módulos da V3);
- `sounds()`: as camadas de som (seção 8);
- `skill()`: o JSON de comportamento (seção 5.3), lendo as mesmas constantes.

`python -m forge.fx build <id>` gera tudo em `art/forge/out/fx/<id>/`; `install` copia para `assets/` e
`data/` e escreve `sounds.json` e as linhas de idioma.

### 6.1 Prévia offline (aproximada, e assumida como tal)

- Simulação das camadas no Python com o mesmo algoritmo do Java (mesmas curvas, mesmo gerador de números a
  partir da semente; escrever um gerador simples igual nos dois lados, como um xorshift, em vez de
  depender do `RandomSource` do jogo).
- Render: o rasterizador da forja (`render.py` / `elements_render.py`) para malhas e modelos, sprites
  compostos por cima com mistura aditiva de verdade (soma, com saturação), chão quadriculado e um boneco de
  referência (jogador em cubos da V3) para escala.
- Saídas: cartão com 8 instantes, GIF a 20 fps com o **som junto num vídeo curto** (o `ffmpeg` desta
  máquina tem Vorbis; gerar `.mp4` ou `.webm` com áudio para o usuário ver e ouvir), gráfico de orçamento
  por tick (partículas vivas, quads), e uma vista de cima (área e decalque contra o raio do JSON de jogo).
- **Limite assumido:** brilho aditivo, tremor e shaders não se julgam offline. O veredito final é no jogo,
  com o comando da 3.6.

### 6.2 QA

Erros: id de efeito inexistente referenciado por skill; evento de dano sem efeito visual no mesmo tick (a
regra dos tempos compartilhados); curva fora de 0..1 no tempo; textura ausente; partícula aditiva sem
`essential` em efeito que depende dela para ser lido. Avisos:
- orçamento: pico de partículas vivas acima de 2000 por instância em qualidade alta (e o valor em média e
  baixa);
- **segurança de clarão:** variação de brilho médio da tela simulada acima de 3 transições fortes por
  segundo (diretriz comum de fotossensibilidade). Aviso, não erro, mas tem que ser justificado;
- área visual diferente da área de jogo em mais de 15% (o jogador precisa ver onde dói);
- som: ver 8.3.

## 7. Frente 5 — Efeitos no corpo e na tela do afetado (formato agora, uso depois do piloto)

O piloto implementa só o necessário para o Lamaçal (enlameado e molhado); o formato fica pronto para o resto.

- **Status sincronizado:** um anexo de entidade `STATUS_VISUALS` (lista de ids de status visuais e tick de
  fim), com sincronização do próprio NeoForge (`AttachmentType.Builder.sync(...)`, conferido no 21.1.267),
  para todos os clientes que veem a entidade. Os `MobEffect` do jogo não são sincronizados para outros
  jogadores, por isso o anexo.
- **No corpo:** definição `assets/oldstories/status_fx/<id>.json` com:
  - `tint`: cor e alfa somados ao modelo (pele azulada no congelamento), via camada de renderização
    adicionada aos renderizadores de jogador e de mob (`EntityRenderersEvent.AddLayers`). **Verificar**
    o custo de redesenhar o modelo com tinta; alternativa é só partícula e sobreposição;
  - `fx`: efeito preso à entidade (gotas pingando de quem está molhado, lama escorrendo das pernas, faíscas
    em quem está eletrizado).
- **Na tela da vítima:** `screen` com cor, vinheta, geada nas bordas (textura), ondulação (só como
  sobreposição de GUI, sem pós-processamento), para o próprio jogador afetado. Base para o congelamento
  ("tela meio azul") e para o futuro cultista (alucinação, debuffs visuais).
- **Lentidão** e afins continuam sendo `MobEffect` do jogo; o visual é só a camada acima.

## 8. Frente 6 — Forja de som

### 8.1 O que dá para fazer (provado nesta sessão)

`art/forge/out/sfx_demo/` (fora do git; o script é `synth_demo.py` na mesma pasta): trovão, eletricidade, furacão e lamaçal sintetizados só com numpy,
codificados em OGG Vorbis mono pelo `ffmpeg`. Veredito do usuário: viável, "ok mas básico"; o lamaçal ficou
"muito aguado e bolhudo". O motor precisa ir além disso.

### 8.2 O motor (`art/forge/sound/`)

- **Primitivas:** ruído (branco, rosa, marrom), osciladores (seno, serra, quadrada com aliasing tratado),
  FM, filtros (passa-baixa, passa-alta, passa-banda, ressonante, com frequência variando no tempo;
  implementar biquad em numpy vetorizado por blocos, porque o laço por amostra em Python é lento),
  envelopes (ADSR e curvas livres), granular (grãos de um som base com densidade e tom variando),
  distorção suave, compressão simples, reverb curto por convolução com resposta sintetizada (sala, caverna,
  ar livre), estéreo não (o Minecraft posiciona som mono).
- **Receitas por material sonoro** (como os materiais de pintura): `wind`, `fire_roar`, `fire_crackle`,
  `thunder_crack`, `thunder_roll`, `electric_arc`, `electric_hum`, `impact_heavy`, `debris`, `whoosh`,
  `magic_shimmer`, `water_splash`, `mud`. Cada receita tem parâmetros (tamanho, distância, peso, umidade).
- **Lição do lamaçal (regra do `mud`):** lama é viscosa: bolhas **raras, lentas e graves** (abaixo de
  ~150 Hz), sem ressonância brilhante; o som principal é **sucção e estalo úmido** (ruído filtrado com
  envelope de "abre e fecha", como um pé saindo da lama), mais um borbulhar baixo e espesso; nada de "plim"
  de bolha de água.
- **Variações:** cada som sai em 3 a 5 variantes (sementes diferentes), e o `sounds.json` sorteia entre
  elas, para repetição não cansar.
- **Loops:** sons de sustentação (vento do furacão, zumbido da tempestade) precisam emendar: gerar com
  período inteiro e fazer cruzamento suave no ponto de volta; o QA confere a emenda.
- **Camadas com o vanilla:** a definição de efeito pode tocar eventos do vanilla pelo nome
  (`minecraft:entity.lightning_bolt.thunder`) com tom e volume próprios, junto com os nossos. **Não**
  copiar, editar nem redistribuir arquivos de som do vanilla (é asset da Mojang).
- **Saída:** `assets/oldstories/sounds/fx/<id>_<n>.ogg` (mono, 44,1 kHz, Vorbis qualidade 5),
  `sounds.json` com `subtitle` (chave de idioma; legenda é acessibilidade), e o som é tocado pelo cliente
  com `SoundEvent.createVariableRangeEvent(id)`, sem registrar `SoundEvent` no Java (som de efeito é só do
  cliente). **Verificar** que o gerenciador de som acha o evento pelo `sounds.json` sem registro.

### 8.3 QA e o limite honesto

O agente não escuta. O QA mede o que dá: pico abaixo de −1 dBFS (sem corte), volume integrado por categoria
(impacto, sustentação, ambiente) numa faixa, sem nível contínuo, silêncio no começo e no fim, emenda de
loop, energia demais acima de 12 kHz (chiado) e espectrograma no cartão. **O julgamento "soa bem" é do
usuário:** a prévia sempre entrega os arquivos e o vídeo com som para ele ouvir, e a ficha registra o
veredito.

## 9. Frente 7 — Skill de criação `/forge-skill`

`.claude/skills/forge-skill/` (`SKILL.md`, `entrevista.md`, `ficha_modelo.md`, `licoes.md`), mesmo fluxo do
`/forge`: entrevista (o que a skill faz no jogo, quem conjura, elemento e fantasia, referências, papel em
combate, área e tempo), 2 ou 3 conceitos, **ficha** (parada 1: fases, eventos com ticks, camadas visuais e
de som por fase, telegrafia, terreno se for Elementalista), **prévia** (parada 2: cartão, vídeo com som,
vista de cima), comportamento e instalação, roteiro de teste no jogo com `/oldstories skill test`. Escrita
**depois do piloto**, com as lições dele. O usuário unifica as entradas das forjas depois.

## 10. Piloto: três skills que cobrem o motor inteiro

Números de jogo abaixo são **ponto de partida** para o usuário ajustar; o que importa é o que cada uma
valida.

### 10.1 Lamaçal (`mud_pool`) — decalque, status, reação

Conceito: lama espessa brota do chão, se espalha, prende quem pisa, e seca.
- **Jogo:** zona de raio 2,5 a 3,5 por 6 s; lentidão forte e pulo reduzido em quem está dentro; reação:
  skill de terra em alvo molhado cria a zona (a reação atual, migrada para `reaction/`).
- **Visual:** decalque que cresce do centro em 0,5 s com borda irregular e escorre nos degraus; textura de
  lama escura e brilhante com brilho molhado lento; bolhas grandes, raras e lentas que estouram em
  respingos grossos; respingos e marca de pé quando alguém se move dentro; quem está dentro fica com a
  parte de baixo do corpo suja (status `muddy`, camada de corpo). Ao secar, a cor clareia e racha antes de
  sumir.
- **Som:** brotar (sucção grave), loop de borbulhar espesso baixo, passos de sucção para quem anda dentro.
- **Valida:** decalque, status visual no corpo, reação, zona estática.

### 10.2 Furacão (`tornado`) — malha, destroços, puxão no servidor

Conceito: um funil de vento que anda devagar, levanta mobs e arrasta destroços do chão por onde passa.
- **Jogo:** zona móvel (trajetória errante com semente, velocidade baixa) por 7 s; puxão para o centro e
  para cima (mais forte perto do eixo), dano baixo e frequente (`hit_interval` 10); mobs pesados resistem
  (atributo de resistência a empurrão). Jogadores: não afetados no piloto (regra de afetar).
- **Visual:** funil feito de 3 malhas de cone e anel encaixadas, girando em velocidades diferentes, com
  textura de vento correndo em espiral e ondulação; base com anel de poeira (partícula) da **cor do chão**;
  destroços em órbita com a textura dos blocos por onde ele passa (`block_debris`); folhas e grama em
  biomas de campo; tremor leve perto.
- **Som:** loop de vento uivando (frequência acompanha a rotação), rajadas, batidas de destroços.
- **Valida:** malha com UV correndo, `block_debris`, zona móvel, puxão de mobs, loop de som.

### 10.3 Ira de Thor (`thor_wrath`) — raio contínuo, saturação de luz, tremor

Lido do GIF de referência do usuário (Ragnarok, 191 quadros, ~5,7 s), em quatro fases:
1. **Conjuração (~2,5 s):** círculo mágico no chão com a área exata (telegrafia), com filetes de
   eletricidade correndo pelo anel; o conjurador acende aos poucos (luz que sobe).
2. **Chegada:** clarão branco e laranja que toma a área e a tela de quem está perto; tremor forte.
3. **Tempestade sustentada (4 s):** nuvem escura em vórtice sobre a área (malha); **raios contínuos** que não
   somem, redesenhados a cada 2 ou 3 ticks com outra forma (camada `bolt`), descendo em vários pontos;
   **fogo onde os raios tocam** (labaredas e brasas); o chão da área acende (decalque claro aditivo); a área
   fica **superexposta** pela soma de camadas aditivas; tremor em pulsos; muitos acertos seguidos.
4. **Cauda:** o fogo cede, sobram arcos azuis estalando e se apagando.

- **Jogo:** área de raio 6,5 (o original é 13×13 células), 4 s, acertos a cada 4 ticks, cegueira com
  chance (o original vai de 15% a 60% por nível), muitos acertos com `bypasses_cooldown`.
- **Som:** zumbido crescente na conjuração, estouro de trovão na chegada, loop de estalos elétricos e rugido
  de fogo, trovões rolando ao fundo, cauda de estalos.
- **Valida:** `bolt`, saturação aditiva, `screen_flash`, `camera_shake`, telegrafia, muitos acertos,
  segurança de clarão (vai disparar o aviso: precisa da opção "reduzir clarões" funcionando).

## 11. Migração (depois do piloto aprovado)

1. Refazer `tremor`, `water_jet`, `arcane_bolt`, `arcane_blast`, `arcane_barrier` e `stone_lance` na forja V2,
   mesmos ids.
2. Habilidades de mob (`GroundSlamAbility`, `WarCryAbility`, `FrostHowlAbility`) passam a tocar efeitos V2
   (só o visual; o comportamento delas continua no `MobAbility` até a unificação de entidades).
3. Apagar `FxRuntime`, `FxEmitter`, `FxParticles`, `MudPools`, `Tremors` e `BlockDisplays` quando nada os
   usar, e o V1 da forja de efeitos (`art/forge/fx/` antigo). Avisar o usuário antes de apagar. (2026-11-27:
   `MudPools`, `Tremors` e `BlockDisplays` apagados; `FxRuntime`, `FxEmitter` e `FxParticles` seguem em uso.)

## 12. Viável, arriscado e inviável

| Ideia | Situação | Por quê |
|---|---|---|
| Efeitos grandes em multiplayer | viável | servidor manda poucos números; o cliente desenha (como os mods de clima) |
| Mesmo visual para todos | viável | semente e relógio do mundo |
| Raio contínuo procedural | viável | mesma técnica do `LightningBoltRenderer` |
| Lama que segue o relevo | viável | malha de decalque calculada uma vez por zona |
| Destroços com a textura do lugar | viável | o cliente tem o mundo; desenha com o sprite do bloco |
| Bloom de verdade sem shaders | **inviável** sem pós-processamento | aproximar com camadas aditivas; com shaders, o pacote faz o bloom |
| Pós-processamento próprio (distorção de tela real) | arriscado | quebra com pacotes de shaders; fora do piloto |
| Partícula aditiva própria com shaders | **verificar** | `ParticleRenderType` própria; fallback translúcida |
| Muitos acertos por segundo | viável | tipo de dano com `bypasses_cooldown` + cadência da skill |
| Puxar jogador | viável | `deltaMovement` + `hurtMarked` |
| Som sintetizado de qualidade | viável, com o usuário como ouvido | o agente mede, não escuta |
| Status visível para todos | viável | anexo com sincronização do NeoForge |
| Pele tingida (congelado) | **verificar** custo | camada de renderização extra; alternativa: partícula + tela |
| Skills de mob e NPC | viável depois | interface `Caster`; depende da unificação de entidades |
| Limitar skills por excesso de efeitos | descartado | decisão 7 |

## 13. Ordem de implementação e critérios de pronto

1. **Runtime mínimo no cliente:** `FxClient`, `FxInstance`, relógio, semente, carregamento de
   `assets/oldstories/fx/`, `FxPlayPayload`, camadas `particle` (tipo próprio) e `sound`, comando
   `fx play`. *Pronto:* um efeito de teste toca igual em dois clientes (o usuário confere com dois jogos
   abertos).
2. **Forja V2 mínima** (Python): API de camadas, curvas, export, prévia aproximada, QA de referência.
   *Pronto:* o efeito de teste do passo 1 sai da forja.
3. **Forja de som:** primitivas, receitas, QA, export OGG e `sounds.json`, vídeo de prévia com som.
   *Pronto:* o usuário aprova as receitas `mud`, `wind` e `electric_arc` ouvindo.
4. **Skills V2 no servidor:** `Caster`, `PlayerCaster`, `AffectRule`, linha do tempo, eventos do piloto,
   tipos de dano, `SpellZone`. *Pronto:* uma skill de teste com dano por tick numa zona.
5. **Lamaçal** (decalque, status `muddy`/`wet` com anexo sincronizado, reação). Teste do usuário.
6. **Furacão** (malha, `block_debris`, zona móvel, puxão). Teste do usuário.
7. **Ira de Thor** (`bolt`, luz, tela, tremor, telegrafia, opções de clarão e tremor). Teste do usuário.
8. **Teste com shaders** (seção 3.4) e ajuste.
9. **Opções do cliente** (qualidade, tremor, clarões) e sobreposição de depuração.
10. **`/forge-skill`**, a partir das lições do piloto.
11. **Migração** (seção 11), com o usuário.

## 13.1 Modelo recomendado para implementar

Opus para os passos 1, 4 a 7 (renderização no cliente, sincronização, raciocínio espacial e julgamento
visual). Sonnet dá conta do 2, do 9 e da migração mecânica. O passo 3 (som) depende do ouvido do usuário,
não do modelo.

## 14. Fora de escopo desta V2

Unificação de mob e NPC (projeto separado; esta V2 só deixa a interface `Caster`), mecânica de classe do
Elementalista (combinar ou reagir), regras de PvP, duelo e cidade (só o ponto único `AffectRule`), cultista
e alucinações (só o formato da seção 7), armaduras, worldgen e economia.

## Feito

### Pré-requisitos da V3 (conferido em 2026-11-26)

Passos 1 (`color.py`, `materials.py`), 3 (`elements.py`, `elements_render.py`) e 5 (`sheets.py`, folha de
partícula `veil_spark`) da forja de itens V3 feitos e aprovados no jogo. O 5b foi desfeito, como esta
especificação já prevê. Nada falta para começar.

### Passo 1 — runtime mínimo no cliente (2026-11-26; sem compilar pelo Gradle, aguardando teste no jogo)

Conferido com `javac` direto contra o jar do NeoForge 21.1.267 (sem Gradle): compila sem erro.

- **Comum:** `fx/FxRandom` (gerador determinístico, com o espelho Python no docstring), `fx/FxNet` (servidor:
  sorteia a semente, marca o tick de início, um pacote para quem acompanha o chunk),
  `network/FxPlayPayload` (id, origem, frente, semente, tick de início, raio, entidade presa, dono, pontos de
  fonte relativos em float, até 32). `ModNetwork` registra o pacote pelo `ClientBridge.playFx`; versão de
  protocolo 8 → 9.
- **Cliente (`fx/client/`):** `FxDefinitions` (carrega `assets/<ns>/fx/*.json`, registrado como reload
  listener do cliente), `FxDefinition`, `FxLayer`, `FxParticleLayer`, `FxSoundLayer`, `FxParticle`,
  `FxRenderTypes` (aditivo), `FxCurve`, `FxColorCurve` (OKLab), `FxShape` (as formas do V1 mais `sources`),
  `FxNoise` (turbulência), `FxSprites`, `FxInstance` (relógio, base, entidade seguida), `FxClient` (instâncias
  vivas, `ClientTickEvent.Post`), `FxSettings`, `FxClientCommands`. O formato de cada camada está no javadoc
  da classe dela.
- **Relógio:** `t = gameTime − start`. Pacote atrasado ou jogador que chega no meio: os ticks já passados
  tocam de uma vez, as partículas nascem envelhecidas (só a janela da vida mais longa), som com mais de 3
  ticks de atraso não toca.
- **Determinismo:** cada partícula sorteia de `FxRandom.of(semente, hash(nome da camada), tick, índice)`; a
  quantidade fracionária do tick, de `of(semente, camada, tick)`. Com qualidade menor some um **subconjunto
  das mesmas** partículas (o sorteio de "fica" é sempre o primeiro).
- **Qualidade (3.5):** outros jogadores × 0,6, a mais de 32 blocos × 0,4, teto de 6000 partículas vivas;
  `essential: true` ignora tudo isso. Valores fixos em `FxSettings` até o passo 9.
- **Efeito de teste** `assets/oldstories/fx/v2_test.json`: clarão aditivo, anel de faíscas `veil_spark`
  para fora, espiral que gira, puxa para o centro e sobe (vórtice + turbulência), poeira translúcida, três
  sons do vanilla pelo nome (um repetido a cada 6 ticks).
- **Sprites instalados:** `veil_spark_0..7` (folha da V3, passo 5) e `fx_glow` (32×32, branco com alfa, tirado
  do `textures/fx/soft_glow.png` dos halos; sprite padrão da camada `particle`).

Desvios e decisões:
1. **Sem `ParticleType oldstories:fx`.** O atlas de partículas do 1.21.1 junta todas as texturas de
   `textures/particle/` de qualquer namespace (`atlases/particles.json`, fonte `directory`), e
   `ParticleEngine.add(Particle)` é público. O cliente cria a `FxParticle` direto, com o sprite pego do atlas
   pelo id. Um tipo registrado exigiria codec de opções para nada: o servidor nunca manda partícula.
2. **Comando do cliente com raiz própria, `/osfx`**, não `/oldstories fx play`: o NeoForge tenta o comando no
   cliente primeiro e só passa ao servidor se o cliente não conhece; com a raiz `oldstories` dividida, erro de
   argumento do cliente engoliria comandos do servidor. `/osfx play <id> [raio] [loop|once] [lento]`, `stop`,
   `reload`, `list`, `stats`. Para dois clientes verem o mesmo: `/oldstories fx send <id> [raio]` (servidor;
   ele não conhece os efeitos, então não confere o id). O `fx play` do V1 continua até a migração.
3. **Gerador: SplitMix64**, não xorshift: mesmo tamanho de código, melhor distribuição, e o teste de
   referência é conhecido (`new FxRandom(42).nextLong() = 0xBDD732262FEB6E95`).
4. **Teto de partículas:** recusa partícula nova não essencial passando de 6000 vivas, em vez de descartar as
   mais velhas e mais longe (o `ParticleEngine` já descarta as mais velhas acima de 16384 por tipo). A
   contagem é a do tick anterior, então se corrige sozinha quando o jogo limpa partículas (F3+T, troca de
   mundo).
5. **Som:** só som pontual por enquanto. Som preso a entidade e laço de sustentação
   (`AbstractTickableSoundInstance`) entram com o furacão.
6. **`v2_test.json` e `fx_glow` foram escritos à mão** para este passo; o passo 2 os regera pela forja.
7. **Verificar no jogo:** a mistura aditiva fica `SRC_ALPHA, ONE` depois do lote (o motor de partículas só
   desliga o blend no fim). O que vem depois costuma definir a própria mistura, mas se algo aparecer claro
   demais depois das partículas V2 (nuvem, chuva), a causa é esta.

**Roteiro de teste (critério de pronto: o mesmo efeito em dois clientes):**
1. Compilar e abrir um mundo. `/osfx list` deve mostrar `oldstories:v2_test` (log: "1 efeitos V2 carregados").
2. Mirar no chão e rodar `/osfx play oldstories:v2_test`: clarão branco-azulado, anel de faíscas correndo para
   fora, espiral de luz girando para o centro e subindo, poeira cinza, estalo de ametista e som de feitiço.
3. `/osfx play oldstories:v2_test 3 loop 4`: o mesmo, raio 3 e 4× mais lento, em laço. Ao editar o JSON e rodar
   `/osfx reload` (ou F3+T), o laço passa a usar a versão nova. `/osfx stop` para.
4. `/osfx stats` durante o efeito: instâncias e partículas vivas.
5. **Dois jogos abertos** (LAN ou servidor), perto um do outro: um roda `/oldstories fx send oldstories:v2_test`.
   Os dois devem ver o efeito no mesmo lugar e com a **mesma forma** (as mesmas faíscas nas mesmas direções,
   a espiral com os mesmos pontos). Comparar com captura de tela das duas janelas.
   Quem **não** mandou o comando vê ~60% das partículas (efeito de outro jogador × 0,6): as que aparecem estão
   nos mesmos lugares; as que faltam são o corte de qualidade, não erro de sincronia.
6. Com shaders, se tiver um instalado: as partículas aditivas aparecem como luz somada, ou como quadrados?

**Teste no jogo, um cliente (2026-11-26):** funciona como previsto. O usuário viu, repetindo em laço, o clarão
central que expande, o anel de faíscas, a espiral girando, a poeira e os sons. Visual sem beleza, como esperado
de um teste. **Falta o critério de pronto:** o mesmo efeito em dois clientes (`/oldstories fx send`).

### Passo 2 — forja V2 mínima (2026-11-26; aguardando o teste do passo 1 no jogo)

Pronto pelo critério: o efeito de teste do passo 1 sai da forja. `python -m forge.fx.v2 install v2_test` regera
`assets/oldstories/fx/v2_test.json` (camada por camada igual ao escrito à mão, só com `to` explícito e o nome
sem a nota "passo 1") e `textures/particle/fx_glow.png` (pintado em código, alfa até 6/255 do anterior).

- **Pacote `art/forge/fx/v2/`:** `rng.py` (espelho de `FxRandom` e `FxNoise`), `curves.py` (curvas e cor em
  OKLab, mesma conta de `FxCurve` e `FxColorCurve`), `api.py` (`Fx` com `particle` e `sound`, formas, `SCHEMA`),
  `sim.py` (espelho de `FxShape`, `FxParticleLayer`, `FxParticle` e do sorteio de tom do `FxSoundLayer`),
  `preview.py`, `qa.py`, `sprites.py`, `textures.py` (sprites comuns: `fx_glow`), `__main__.py`.
- **Módulos de skill em `art/forge/fx/skills/<id>.py`** (`CONST`, `fx()`, `textures()`, `PREVIEW`); o primeiro é
  `v2_test.py`.
- **`selftest`** compila `FxRandom.java` e `FxNoise.java` com `javac` e compara: `nextLong`, `hash` (com acento),
  `of(...)`, `nextDouble`, `nextGaussian` e o ruído saem idênticos ao último bit.
- **Prévia:** cartão com 8 instantes, GIF de todos os ticks, gráfico de vivas por tick nas três qualidades com o
  mesmo sorteio de "fica" do jogo (as partículas que somem em qualidade menor são as mesmas), vista de cima contra
  o raio, lista dos sons com tick, volume e o tom sorteado. A simulação para quando a cauda esvazia.
- **QA:** erro só para o que o jogo engoliria calado ou a prévia não mostra (ver o README da forja); avisos de
  orçamento, clarão, forma, `essential`.

Desvios e decisões:
1. **Comando `python -m forge.fx.v2`**, não `python -m forge.fx`: o V1 ocupa esse comando até a migração. Na
   migração (seção 11) o V2 assume o nome.
2. **`at=(de, até)`** no Python no lugar de `from`/`to` (`from` é palavra reservada); o resto dos campos tem o
   mesmo nome do JSON.
3. **Lista de sons do vanilla:** o `sounds.json` do jogo não está em nenhum jar do `build/moddev` (o do jar do
   NeoForge só tem os 2 sons de leite); a forja lê do cache de assets do Gradle (índice → objeto por hash). Sem
   o cache, a conferência de som do vanilla é pulada.
4. **Clarão:** a luminância é a média da imagem da prévia inteira, não a tela de quem está perto. Conta
   transições de 10% entre extremos sucessivos; mais de 3 numa janela de 20 ticks avisa. Calibrar com a Ira de
   Thor (passo 7).
5. **"Aditiva sem `essential`" virou aviso geral** ("nenhuma camada essential"): o QA não sabe qual camada o
   efeito precisa para ser lido. O `v2_test` fica com o aviso de propósito, para continuar igual ao do passo 1
   (o segundo cliente vê ~60% das faíscas, que é o que o roteiro do passo 1 espera).
6. **Ficam para os passos seguintes:** vídeo com som (passo 3), evento de dano sem visual no mesmo tick e área
   visual contra área de jogo (passo 4, precisam do `skill()`; a vista de cima já aceita `PREVIEW["area"]`).
7. **Aproximações da prévia** (no docstring de `sim.py`): colisão só com o chão plano, sem luz do mundo, sem o
   teto de 6000 partículas.

**Para conferir:** `cd art; python -m forge.fx.v2 build v2_test` e abrir `art/forge/out/fx/v2_test/v2_test_card.png`.
No jogo, nada muda em relação ao roteiro do passo 1 (o JSON é o mesmo).

### Passo 3 — forja de som (2026-11-26; aguardando o ouvido do usuário)

Pacote `art/forge/sound/` (resumo e regras no [`README`](../art/forge/sound/README.md) de lá): `dsp.py` (primitivas),
`recipes.py` (13 receitas: as 13 da seção 8.2), `bank.py` (`Sound`, acabamento, QA, OGG, `sounds.json`, cartão),
`mix.py` (trilha e vídeo da prévia de efeito). Comando `python -m forge.sound audition [receita ...]`.

- **Na forja de efeitos:** o módulo da skill ganha `sounds()`. O `build` gera os OGGs, o cartão de sons e, para cada
  efeito, `<ident>.mp4` (os quadros da prévia com a trilha: nossos sons e os do vanilla, lidos do cache do Gradle só
  para ouvir, com o tom como velocidade, como o jogo faz). O `install` escreve `sounds/fx/<nome>_<n>.ogg`, junta o
  `sounds.json` e as legendas (`subtitles.oldstories.fx.<nome>`) em pt-br e en.
- **Sem `SoundEvent` no Java, conferido** no `SoundManager` do 1.21.1: evento só do `sounds.json` entra no registro do
  gerenciador de som; o jogo só registra "Not having sound event" em nível de depuração. O `v2_test` ganhou um som
  nosso (`oldstories:fx.v2_test_zap`, descarga elétrica, camada `som_descarga` no tick 0) para provar isso no jogo.
- **Laços** emendam por construção (tudo periódico, processado com folga e recortado no meio), sem cruzamento.
  O QA mede a emenda.

Desvios e decisões:
1. **Filtros pela resposta em frequência**, não biquad recursivo: o biquad RBJ aplicado numa FFT (estático) ou por
   STFT de 512 amostras com coeficientes por quadro (variando). É o "vetorizado por blocos" da 8.2 sem depender do
   scipy (não está instalado; a forja continua só com numpy, Pillow e soundfile).
2. **Vídeo `.mp4` (H.264 + AAC)**, não `.webm` com Vorbis: abre no reprodutor padrão do Windows. O jogo continua com
   OGG Vorbis q5.
3. **Volume de impacto pelo máximo momentâneo** (400 ms), não pelo integrado: num golpe de meio segundo o integrado
   mede quase só a cauda. Faixas no README da forja de som.
4. **Granular** existe como primitiva, mas nenhuma receita usa ainda (não há som gravado de base; vai servir quando
   uma receita quiser reaproveitar outra).
5. **Sem cruzamento suave no laço** (a 8.2 sugeria): a construção periódica emenda sem perder nada do fim.

**Para ouvir (critério de pronto: o usuário aprova `mud`, `wind` e `electric_arc`):**
`art/forge/out/sound/mud/mud_ouvir.mp4`, `wind/wind_ouvir.mp4`, `electric_arc/electric_arc_ouvir.mp4` (todas as
variantes de cada gesto em sequência; laços tocam duas voltas, para ouvir a emenda). Os OGGs avulsos e o cartão de
espectrogramas estão na mesma pasta. No jogo: o roteiro do passo 1 agora tem também um estalo elétrico sintetizado
no impacto do `v2_test` (com legenda "Descarga elétrica" se as legendas estiverem ligadas).

**Veredito 1 (2026-11-26):** vento aprovado ("perfeito"). Lama "melhorou, dá para trabalhar mais". Elétrico
reprovado: "estralado, irritante, parece mosca, muito artificial". Resposta: receitas ganharam **estilos** (um vídeo
de prova por estilo, para escolher ouvindo). Lama: `grosso` e `pesado` (bolhas de ruído em ressonância grave, sem
seno; sucção sem formante de voz; estalinhos viscosos; gorgolejo no laço). Elétrico: `estalo` (descargas secas com
corpo, estalinhos esparsos) e `chiado` (arco de solda, tremor de ruído sem tom, zumbido de rede grave). A versão
reprovada fica como `anterior`. O som instalado no `v2_test` ainda é o elétrico antigo; reinstalar depois da escolha.
Lições no README da forja de som.

### Passo 4 — skills V2 no servidor (2026-11-26; sem compilar pelo Gradle, aguardando teste no jogo)

Conferido com `javac` direto (o projeto inteiro compila). Fora do jogo: os três efeitos lidos pelo
`FxDefinition` do Java, e fases, alvo e telegrafia da skill de teste lidos pelos codecs; o codec dos eventos
depende dos registros do jogo e foi conferido com um substituto do mesmo padrão (despacho por `type`). O
`SkillDefinition` inteiro só se confere no jogo (log do `/reload`).

- **Pacote `spell/`:** `Caster`, `PlayerCaster`, `Allegiance`, `AffectKind`, `AffectRule`, `SkillCost`, `Amount`
  (`{"base", "per": {"int": 1.4}}`; aceita o `per_int` antigo e número solto), `Curve` (curva de comportamento,
  linear), `SpellPhase`, `SkillTimeline` (alvo, telegrafia, fases), `TimelineEvent`, `SpellAction`,
  `SpellActions` (os 8 tipos do piloto), `SkillRun` (a linha do tempo rodando), `SkillRuns` (todas, avançadas
  no `MagicEvents`), `SpellDamage`. Formato de cada evento no javadoc de `SpellActions`.
- **`entity/SpellZone`:** id do visual, semente, tick de início, raio e dono sincronizados; não é salva; some
  sozinha se a skill parar de "tocá-la" por 5 ticks; no cliente desliza entre as posições do servidor.
- **Cliente:** a zona cria o próprio visual no primeiro tick dela (`FxClient.zoneTick`), preso a ela, com a
  escala acompanhando o raio. Definição de efeito ganhou `sustain: [de, até]` (trecho que se repete enquanto a
  zona existe, cada volta com outra semente) e `hold` (por quantos ticks o `/osfx play` e a prévia seguram o
  trecho). Quando a zona some, o efeito segue do `até` ao fim (saída).
- **Dados:** `damage_type/` `spell`, `storm`, `vortex`; tags `minecraft:bypasses_cooldown` e `no_knockback`
  (`storm`, `vortex`), `bypasses_armor` (os três, como a magia indireta de hoje); mensagens de morte em pt-br e
  en; `affect_rule/default.json`.
- **Forja:** o módulo ganha `skill()` (JSON de comportamento com os ticks do mesmo `CONST`); o `install` escreve
  `data/oldstories/oldstories/skill/<id>.json`. QA da skill: campo desconhecido, efeito inexistente, dano em
  `zone` sem zona, **dano sem visual no mesmo tick** (erros); área visual da zona contra o raio (> 15%), zona sem
  `sustain` (avisos). `Fx(..., sustain=, hold=)` na API e na simulação (mesma conta do Java).
- **Skill de teste** `v2_test_zone` (`art/forge/fx/skills/v2_test_zone.py`): telegrafia de 1 s, zona de raio 3
  que anda errante por 5 s, dano `vortex` a cada 5 ticks (4 por segundo, só possível com a tag), lentidão,
  puxão com giro. Não está em barra de classe: conjura-se pelo comando.
- **Comando** `/oldstories skill test <id>` (sem custo nem recarga, na mira; conjuração sem barra nem
  interrupção) e `/oldstories skill list` (marca as V2 e conta as que estão acontecendo).

Desvios e decisões:
1. **Os dois formatos convivem** até a migração (seção 11): `effect` (antigo) ou `phases` (V2), nunca os dois.
   Custo em `cost` (`mana`, `stamina`); o `mana` solto antigo continua valendo. Na V2 o tempo de conjuração é o
   `phases.cast.ticks`, e a AGI encurta igual.
2. **A linha do tempo começa na conjuração**, não na saída: o alvo é fixado ali (a telegrafia mostra exatamente
   a área) e eventos com `"phase": "cast"` tocam. Quem decide o fim da conjuração é o conjurador: o jogador
   continua com barra, lentidão, interrupção e AGI no `SkillManager`, que chama `release()` ou `cancel()`; o
   comando de teste (e, no futuro, mobs) usa `autoRelease`. `interruptible: false` é respeitado. As partículas
   genéricas de conjuração não aparecem em skill com efeito de conjuração ou telegrafia própria.
3. **Telegrafia é uma `SpellZone`**, não pacote pontual: some quando a skill é interrompida (pacote pontual não
   tem como parar).
4. **Regra de afetar em `affect_rule/default.json`**, não `affect_rules.json`: o carregador de dados lê pastas
   (mesmo padrão do `combo/mud.json`). Sem o arquivo vale o padrão de hoje (jogador não fere jogador nem NPC;
   monstro não fere monstro). "Região protegida" = o que as regiões já protegem: decoração (suporte de armadura)
   só é afetada onde o conjurador poderia quebrá-la, como projéteis e explosões. Skill em cidade continua aberta
   (decisão 10): nenhum campo novo de região. Jogador no criativo nunca é alvo de efeito nocivo.
5. **`SpellProjectile` passou a consultar a `AffectRule`** (ponto único); o comportamento é o mesmo de antes.
6. **Alvo em cilindro** (raio na horizontal mais meia largura do alvo, de 1,5 abaixo a `height` acima; padrão 4),
   não esfera: zona de chão pega quem pula e não pega quem está no andar de cima.
7. **Puxão:** curvas pela distância ao eixo normalizada, mais `swirl` (giro em volta do eixo) e `max_speed`;
   resistência a empurrão reduz; quem é erguido tem a queda zerada (cai só da altura em que foi solto).
8. **Status pelo id do `MobEffect`** (`minecraft:blindness`); o `oldstories:blind` do exemplo da 5.3 não existe.
   O `STATUS_VISUALS` (seção 7) fica para o Lamaçal.
9. **Elementos `wind` e `fire`** entraram no `Element`, ainda sem combo.
10. **Terreno (5.4) só no formato:** `ClassDefinition` ganhou `terrain_affinity` e o `Caster` sabe dizer; a
    varredura, a escala e os pontos de fonte entram com o Elementalista. O QA avisa se a skill tiver `terrain`.
11. **Uma zona por skill em andamento** (`spawn_zone` substitui a anterior). A zona de fase dura a fase; a de
    `spawn_zone` com `ticks` pode durar além da linha do tempo.
12. **Dano da zona sai do centro dela** (a zona é a entidade direta do golpe); dano de área, do ponto-alvo. O
    causador é sempre o conjurador (números de dano, agro).

**Roteiro de teste (critério de pronto: uma skill de teste com dano por tick numa zona):**
1. Compilar e abrir um mundo. No log do servidor: "1 definições de regra de afetar carregadas", as skills sem
   erro de `v2_test_zone`. `/oldstories skill list` mostra `oldstories:v2_test_zone (V2)`. No cliente,
   `/osfx list` mostra `v2_test_zone` e `v2_test_telegraph`.
2. Chamar uns mobs (`/oldstories spawn <mob>` ou `/summon zombie`), mirar no chão perto deles a uns 8 blocos e
   rodar `/oldstories skill test oldstories:v2_test_zone`. Esperado: anel amarelo no chão por 1 s (telegrafia);
   depois o clarão do `v2_test`, um anel ciano e violeta de raio 3 com faíscas subindo, que anda devagar e
   muda de rumo por 5 s; os mobs dentro levam dano 4 vezes por segundo (números de dano), ficam lentos e são
   puxados de leve, girando. Ao fim, o anel se fecha para o centro e some.
3. Entrar na zona: você não leva dano nem é puxado (regra de afetar).
4. Zumbi do vanilla dentro: os acertos continuam a cada 5 ticks (sem a tag `bypasses_cooldown`, só 1 a cada 10).
5. Dois jogos abertos: os dois veem a zona no mesmo lugar, andando igual, e a telegrafia antes.
6. `/osfx play oldstories:v2_test_zone`: o visual segura por 4 s e toca a saída. F3+T com uma zona viva: o
   visual dela volta com a definição nova.
7. Regressão: as skills de hoje (`tremor`, `water_jet`, `arcane_bolt`...) continuam iguais; projéteis não acertam
   jogadores nem NPCs.
8. Opcional, para ver interrupção e custo: pôr `oldstories:v2_test_zone` na `skill_bar` de uma classe, dar
   `cost.mana` no JSON e levar dano durante a conjuração: a telegrafia some e nada acontece.

**Teste no jogo (2026-11-26):** comportamento aprovado ("funcionou perfeitamente"): zona, vários acertos por
segundo, números de dano e o resto. O visual é o de teste (só partículas), sem pretensão de beleza; a beleza
vem das camadas novas do piloto (passos 5 a 7). Não conferidos ainda: dois clientes e a interrupção pela barra.

### Passo 5 — Lamaçal (2026-11-26; sem compilar pelo Gradle, aguardando teste no jogo)

Conferido com `javac` direto (o projeto inteiro compila) e, fora do jogo, os seis efeitos instalados lidos pelo
`FxDefinition` do Java (decalque, passos e laço reconhecidos). Os codecs de skill e de reação dependem dos registros
do jogo: conferir no log do `/reload`.

- **Skill `mud_pool`** (`art/forge/fx/skills/mud_pool.py`): zona de raio 3 por 6 s no ponto mirado; quem está dentro
  leva lentidão IV e **Enlameado II** (`oldstories:muddy`, pulo −50%), renovados a cada 5 ticks; o Enlameado dura 2 s
  depois de sair. Sem dano. Conjuração de 0,5 s pela mira; fora das barras de classe (a mecânica do Elementalista
  segue em aberto).
- **Reação** `data/oldstories/oldstories/reaction/mud.json` (`magic/Reaction`, lida no `Elements.onHit`): golpe de
  terra em alvo Molhado consome o Molhado e conjura o `mud_pool` aos pés do alvo, sem custo nem conjuração
  (`SkillRuns.startAt`), com o autor do golpe como conjurador. `merge_distance` 1,5: não nasce outro lamaçal colado
  num que já está acontecendo.
- **Decalque** (`fx/client/FxDecalLayer`, camada `decal`): malha por coluna na face de cima mais perto da altura da
  origem (até 3 acima e abaixo; sem lama em líquido nem em cerca), subdividida 4×4, face vertical que escorre nos
  degraus, borda por máscara com ruído da semente (duas oitavas), passes de textura com UV pelo mundo (emenda entre
  colunas e entre lamaçais), luz do mundo no ponto, `entityTranslucent`. Lamaçal: lama (cor molhada no centro,
  mistura para a seca na borda), brilho molhado rolando devagar, rachaduras na saída; pegadas de quem anda dentro.
- **Passos** (`FxInstance`): quem anda dentro do alcance solta um passo por passada (pé alternado). Usados pela
  forma de partícula `steps` (respingo), pelo som com `"trigger": "steps"` (sucção) e pelas pegadas.
- **Laço de som** (`"loop": true` na camada `sound`): o borbulhar toca sem intervalo enquanto a zona existe e some
  em 6 ticks, seguindo a origem.
- **Status no corpo** (seção 7): anexo `STATUS_VISUALS` sincronizado pelo NeoForge (`effect/StatusVisuals`,
  `StatusVisualEvents`), com os efeitos da tag `#oldstories:visual` (`wet`, `muddy`). No cliente,
  `assets/oldstories/status_fx/<id>.json`: `tint` (`StatusTintLayer`, em todo renderizador de criatura e de
  jogador) e `fx` (efeito preso ao corpo, segurado enquanto o status valer). Enlameado: pernas marrons e lama
  pingando, torrões caindo a cada passo. Molhado: tinta azulada leve e gotas pingando (antes eram partículas
  mandadas pelo servidor; o `WetEffect` agora só apaga fogo).
- **Forja:** `Fx.decal(...)`, `steps(r)`, `Fx(..., steps={...})`, `sound(loop=, trigger=)`, e no módulo
  `world_textures()`, `status_fx()`, `reactions()`. Prévia com o decalque deitado no chão (textura de verdade, mesma
  borda) e um andarilho (`PREVIEW["walker"]`) para respingos, pegadas e som de passo; o vídeo toca o laço. QA do
  decalque (passes, texturas), do visual de status (tag, efeito) e área da zona medida pelo decalque.

Desvios e decisões:
1. **Reação conjura uma skill** (`"cast"`), não uma lista de eventos (`"do"`): os eventos precisam de uma linha do
   tempo (zona, cadência), e a skill já é isso. O Lamaçal também se conjura sozinho.
2. **Reação só com jogador como autor**: o conjurador genérico ainda só existe para o jogador. O Tremor de um dono
   que saiu do jogo não reage (antes o lamaçal nascia igual).
3. **`MudPools`, `MudCombo` e `combo/mud.json` ficam sem uso**, marcados para a migração (seção 11). Não apaguei:
   a seção 11 pede avisar antes. **Apagados em 2026-11-27** (pedido do usuário; ver "Queda da gárgula").
4. **Enlameado: −25% de pulo por nível no código** (modificador de atributo de `MobEffect` só existe em código).
   Nível e duração vêm do JSON da skill.
5. **Borda clara pela cor do vértice** (a cor do passe mistura para a cor da borda), não por textura de borda; uma
   textura a menos e a borda acompanha a máscara quando a lama cresce e encolhe.
6. **Brilho molhado é passe translúcido rolando, não folha de quadros nem aditivo:** lama não brilha no escuro.
7. **Bolha e estouro na mesma folha** (6 quadros inchando, 2 de estouro): o motor não encadeia uma partícula na
   morte de outra.
8. **Desenho em `AFTER_ENTITIES`** (não `AFTER_TRANSLUCENT_BLOCKS`): a água desenhada depois cobre a lama.
9. **Laço de som entrou agora** (o passo 1 o previa com o furacão).
10. **Altura da tinta pelo espaço do modelo** (inversa da pose da raiz), não pela câmera: funciona no inventário e
    com o corpo deitado. A escala própria de alguns renderizadores (limo) não entra.
11. **Renovação do status**: o anexo só é reenviado quando a lista muda ou o fim anda mais de 1 s; o cliente dá 2 s
    de folga antes de achar que acabou.
12. **Passos são locais** (cada cliente vê as entidades que tem), sem sorteio compartilhado.
13. **Ícone da skill: `minecraft:mud`** até ter ícone próprio.
14. **Som de lama no estilo `grosso`** (o padrão): o veredito do passo 3 entre `grosso` e `pesado` ainda está
    pendente. Escolhido o estilo, reinstalar `mud_pool`.

**Roteiro de teste:**
1. Compilar e abrir um mundo. Log: as reações carregadas (1), "6 efeitos V2 carregados", "2 visuais de status
   carregados", `mud_pool` sem erro. `/oldstories skill list` mostra `oldstories:mud_pool (V2)`.
2. Mobs perto (`/summon zombie`), mirar no chão a uns 8 blocos, `/oldstories skill test oldstories:mud_pool`. Esperado:
   meio segundo depois a lama brota (som de sucção, torrões) e se espalha em 0,5 s com borda irregular e mais clara;
   escura e molhada no meio, com brilho que corre devagar; bolhas grandes e raras que incham e estouram; laço de
   borbulhar grave. Os mobs dentro ficam muito lentos, pulam pouco, as pernas ficam marrons e pingam lama.
3. Fazer de novo num terreno com degraus (escada de terra, encosta): a lama segue o relevo e escorre pelos
   degraus; não aparece em cima de água nem de cerca.
4. Andar dentro: respingos no pé, pegadas que somem aos poucos, som de passo na lama. (Você não fica lento: regra
   de afetar.)
5. Depois de 6 s: a lama clareia, racha, solta pó e um estalo, e some. Os mobs continuam com as pernas sujas por
   ~2 s e voltam a pular normal.
6. Reação: molhar um mob com o jato d'água (tinta azulada e gotas pingando, visíveis), depois acertar com terra
   (Lança de Pedra ou Tremor): nasce o lamaçal aos pés dele e o Molhado some. Repetir no mesmo lugar: não empilha.
7. Em você: `/effect give @s oldstories:muddy 10 1` e `/effect give @s oldstories:wet 10`: veja em terceira pessoa
   (F5) e no inventário; pulo mais curto com o Enlameado; ícone do efeito. Com dois jogos, o outro vê igual.
8. `/osfx play oldstories:mud_pool_zone 3 loop`: o decalque sozinho, em laço; F3+T com ele tocando relê.
9. Com shaders, se tiver: a lama aparece (translúcida, com luz do mundo) e a tinta das pernas também?

### Passo 6 — Furacão (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Conferido com `javac` direto (o projeto inteiro compila) e, fora do jogo, os oito efeitos instalados lidos pelo
`FxDefinition` do Java (malhas e destroços reconhecidos). A skill depende dos registros do jogo: conferir no log do
`/reload`.

- **Skill `tornado`** (`art/forge/fx/skills/tornado.py`): conjuração de 0,75 s com telegrafia (poeira girando em
  círculo, a área exata); zona de raio 3 que anda errante e devagar por 7 s (`move_zone` `wander`, 0,06 bloco/tick);
  puxão a cada 2 ticks para o centro (mais forte na borda) e para cima (mais forte no eixo), com giro, até 6 blocos
  acima do chão da zona; dano 2 (+0,4 por INT) a cada 10 ticks, `oldstories:vortex`, elemento vento. Mobs pesados
  resistem (resistência a empurrão); jogadores não são afetados (regra de afetar). Fora das barras de classe.
- **Malha** (`fx/client/FxMeshLayer`, camada `mesh`): tubo de anéis (funil, cilindro, cone, com `profile` = raio pela
  altura), disco/anel e esfera; giro, torção, balanço do eixo (o topo mais; fase pela semente, igual em todas as
  malhas da instância), ondulação da parede, UV correndo pelo relógio contínuo, alfa por curva e esmaecido nas
  pontas, `ground_tint`. Qualidade menor tira segmentos (camada não essencial). Desenho em `AFTER_ENTITIES`, com a
  luz do mundo na origem.
- **Destroços** (`fx/client/FxDebrisLayer`, camada `block_debris`): cada pedaço pega o bloco do chão onde nasce (a
  face de cima mais perto da altura da origem) ou, com chance, a planta de cima dele (grama, flor: cartão chato com
  a figura inteira); ícone de partícula do bloco, um quarto por face, tinta do bioma onde o jogo tinge. Órbita por
  conta de tempo em volta do eixo da zona (anda com ela), capotando; desenhado com o tick parcial.
- **Cor do chão** (`ground_tint` em `particle` e `mesh`; `FxInstance.groundColor`): cor de mapa do primeiro bloco
  com colisão embaixo da origem; grama e micélio contam como terra. A poeira e a saia do furacão mudam de cor no
  campo, na areia, na neve.
- **Visual** `tornado_zone`: três funis encaixados (núcleo, véu de fora, olho de dentro) em giros diferentes, saia
  de poeira no chão, poeira da cor do chão na base (marca a área) e subindo pelo funil, destroços entrando pela borda
  e subindo em espiral; na saída o funil sobe, afina e some, e os destroços são cuspidos. Texturas `wind_streaks` e
  `wind_wisps` (`textures/fx/`), sprite `dust_puff`.
- **Som:** `tornado_form` (rajada que se forma), `tornado_loop` (laço do vento `tornado`: o uivo pulsa na rotação),
  `tornado_gust` a cada 1,5 s e na saída, `tornado_debris` (batidas) a cada ~1 s.
- **Forja:** `Fx.mesh(...)`, `Fx.block_debris(...)`, `ground_tint`; `PREVIEW["ground"]` e `["plants"]`. Simulação
  das duas camadas com os mesmos sorteios (`sim.py`: `MeshLayer`, `DebrisLayer`); prévia da malha por pontos densos
  (cada face uma camada translúcida, ordenadas pela distância). Resumo no README da forja de efeitos.

Desvios e decisões:
1. **Malha translúcida não escreve profundidade** (tipo próprio, cópia do `entityTranslucent` com `COLOR_WRITE`):
   com profundidade, a parede da frente do funil escondia a poeira e os destroços de dentro. Aditiva = `energySwirl`
   do jogo (o brilho do creeper carregado) guardado por textura.
2. **Sem tremor de câmera** neste passo: a camada `camera_shake` é do passo 7 (Ira de Thor); o "tremor leve perto"
   do furacão entra lá.
3. **O tom do vento acompanha a rotação dentro do som** (a receita `wind`/`tornado` pulsa a 1,1 Hz), não por tom
   variando no jogo.
4. **Folhas e grama são destroços** (`pick.plants`: a planta que está no chão vira um cartão), não um sprite de folha
   à parte: no campo voa a grama e a flor que estavam ali; no deserto, só areia.
5. **Destroços sem física**: não batem em parede nem caem no chão de verdade (conta de tempo, como a malha). A
   instância continua viva até o último pedaço sumir (`drawnTail`, a vida mais longa dos destroços).
6. **Telegrafia** (não estava na 10.2): a área exata no chão durante a conjuração, como pede a 5.5.
7. **Puxão e dano até 6 blocos acima** do chão da zona (`height`), para quem é erguido continuar dentro; quem passa
   disso cai (o jogo zera a queda só enquanto sobe).
8. **Bloco de reserva dos destroços** (`fallback`) é resolvido no primeiro uso, não ao ler o efeito.

**Roteiro de teste:**
1. Compilar e abrir um mundo. Log: "8 efeitos V2 carregados", `tornado` sem erro. `/oldstories skill list` mostra
   `oldstories:tornado (V2)`; `/osfx list` mostra `tornado_zone` e `tornado_telegraph`.
2. Num campo com grama e flores, mobs perto (`/summon zombie`, uns porcos), mirar no chão a uns 10 blocos,
   `/oldstories skill test oldstories:tornado`. Esperado: poeira marrom girando em círculo no chão por 0,75 s; depois
   uma rajada, o funil cresce do chão em ~1 s (três camadas girando em velocidades diferentes, faixas subindo em
   espiral, o topo balançando), saia de poeira no chão, poeira marrom na base e subindo; destroços de terra e
   tufos de grama/flores entrando pela borda e subindo em espiral; laço de vento uivando que pulsa, rajadas e
   batidas. O furacão anda devagar e muda de rumo.
3. Os mobs perto são arrastados para dentro, giram e sobem; levam dano a cada meio segundo (números de dano). Um golem
   de ferro (resistência a empurrão total) não se mexe. Você, dentro dele, não é puxado nem ferido.
4. Depois de 7 s: o funil sobe, afina e some; os destroços são cuspidos para fora e somem; o vento morre.
5. Fazer na areia (deserto) e na neve: a poeira e a saia mudam de cor; os destroços são areia/neve, sem grama.
6. À noite ou numa caverna: o funil escurece com a luz do lugar (não brilha). Olhar de dentro do funil (andar até o
   centro): as paredes continuam visíveis, a poeira de dentro aparece.
7. `/osfx play oldstories:tornado_zone 3 loop`: o visual sozinho, parado, em laço; `/osfx play oldstories:tornado_zone
   3 loop 4` em câmera lenta para ver os destroços e as faixas. F3+T com ele tocando relê.
8. Dois jogos abertos: o funil, a poeira e os destroços nos mesmos lugares (os blocos dos destroços vêm do mundo de
   cada um, iguais se o mundo é o mesmo).
9. Com shaders, se tiver: o funil aparece translúcido (não sólido nem sumido) e os destroços com a textura do bloco?

**Teste no jogo (2026-11-27):** visual e destroços aprovados ("ficou muito bom"). O puxão funcionava, mas **os mobs
não subiam**: a gravidade tira ~0,16 de velocidade a cada 2 ticks (o intervalo do puxão) e o `lift` só passava disso
bem no eixo, onde o giro não deixa ninguém ficar. Correção: `lift` maior em toda a parte de dentro e campo novo
`lift_height` no `pull`/`push` (multiplica o `lift` pela altura do alvo na área), para quem sobe flutuar a ~3,5 blocos
em vez de sair pelo topo e cair; puxão para dentro mais forte, giro e velocidade máxima menores (no ar não há atrito
e o giro cuspia os mobs para fora). Valores no `tornado.json` (vêm do `tornado.py`), para ajustar.

**Furacão em Marcha (2026-11-27, pedido do usuário):** o furacão que sai do mago e avança levantando o que encontra
virou a skill `tornado_march` (`art/forge/fx/skills/tornado_march.py`); o `tornado` (zona errante no ponto mirado)
fica guardado para uso futuro. Mesmo visual e som (`tornado_zone`) e mesmos puxão, ergue e dano (lidos do
`tornado.py`); a zona nasce aos pés do conjurador (`spawn_zone` em `caster`) e anda em linha reta a 0,15 bloco/tick
por 5 s (~15 blocos) na direção da mira do começo da conjuração. Campo novo `blocked` no `move_zone` (`turn`, `stop`,
`end`; sem ele, o errante vira e os outros param): a marcha usa `end`, então em parede ou buraco fundo o furacão se
desfaz ali. Teste: `/oldstories skill test oldstories:tornado_march` mirando numa fila de mobs; eles devem ser
arrastados, subir e girar enquanto ele passa, e cair atrás. Mirando numa parede perto: o funil para nela e some.

### Passo 7 — Ira de Thor (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Conferido com `javac` direto (o projeto inteiro compila) e, fora do jogo, os onze efeitos instalados lidos pelo
`FxDefinition` do Java (raio, luz, tela e tremor reconhecidos); o mesmo raio sorteado no Java e na `sim.py` sai igual
ao último dígito (topo, ponto no chão e ponto do meio). A skill depende dos registros do jogo: conferir no log do
`/reload`.

- **Skill `thor_wrath`** (`art/forge/fx/skills/thor_wrath.py`): conjuração de 2,5 s (interrompível) com o círculo
  mágico (telegrafia) e o conjurador acendendo; zona de raio 6,5 por 4 s. Dano da chegada no tick 0 (8 + 1,5 por INT)
  e da tempestade a cada 4 ticks a partir do 4 (3 + 0,7 por INT), `oldstories:storm` (acerta dentro da janela de
  invulnerabilidade), 15% de chance de Cegueira por 3 s. Fora das barras de classe.
- **Raio** (`fx/client/FxBoltLayer`, camada `bolt`): modos `strike`, `arc` e `ring`; cada raio fica `life` ticks no
  mesmo lugar (gerações escalonadas entre os raios) e refaz a forma a cada `refresh` com outra semente; subdivisão
  com deslocamento perpendicular e ramos; pontas pousadas no chão de verdade; fitas viradas para a câmera em duas
  passadas (brilho e núcleo, alfa zero nas bordas), tipo de desenho próprio (`FxRenderTypes.BOLT`: o shader e a soma
  do `RenderType.lightning()`, sem escrever profundidade nem descartar face).
- **Onde o raio toca** (`FxInstance.localStrikes`, forma `strikes`): os raios visíveis publicam o ponto no chão a
  cada tick; partículas com `strikes()` (faíscas, labareda, brasas) e luzes com `anchor: strikes` nascem ali.
- **Luz** (`FxLightLayer`, `light`): sprite somado virado para a câmera, textura comum `textures/fx/light_glow.png`.
- **Tela** (`FxScreenLayer`, `screen`): camada de GUI acima das sobreposições de câmera do jogo (`FxClient.renderScreen`):
  cor chapada mais vinheta (textura comum `screen_vignette`), cheia até `range[0]` blocos e sumindo até `range[1]`.
- **Tremor** (`FxShakeLayer`, `camera_shake`): somado de todas as instâncias em `ViewportEvent.ComputeCameraAngles`,
  com teto de 6 graus, pulsos opcionais e queda pela distância.
- **Decalque:** passes `additive` (o chão que acende), `map: local` com `spin` (o círculo mágico gira e segue o
  relevo) e `flicker`.
- **Opções do cliente** (`FxSettings`): `/osfx tremor <0..100>` e `/osfx claroes reduzir|normal`. "Reduzir clarões"
  corta as telas `flash`, limita as luzes a 50% e tira o piscar de luzes, raios e passes de decalque.
- **Visual:** `thor_wrath_telegraph` (círculo mágico de duas texturas girando em sentidos opostos, filetes correndo
  pelo anel, faíscas), `thor_wrath_cast` (luz que cresce no conjurador, faíscas em espiral, arcos nos pés),
  `thor_wrath_zone` (chegada: raio grosso, clarão na área e na tela, tremor forte, poeira; tempestade: nuvem escura
  girando com veias de luz, 5 raios contínuos, fogo, brasas e faíscas onde tocam, luz em cada ponto, chão aceso e
  chamuscado, luz somada no centro, tela escura nas bordas, tremor em pulsos no passo dos raios; cauda: arcos azuis no
  chão, brasas e fumaça).
- **Som:** `thor_charge`, `thor_hum` (laço da conjuração), `thor_crack` mais o trovão e o impacto do raio do jogo na
  chegada, laços `thor_arcs` e `thor_fire`, `thor_strike` no passo dos raios, `thor_roll` a cada 1 s, `thor_tail`.
- **Furacão:** ganhou o tremor leve perto (camada `tremor`, 0,35 grau, até 4 raios de distância), reinstalado.
- **Forja:** `Fx.bolt/light/screen/camera_shake`, forma `strikes()`, texturas comuns `common_world()`; simulação do raio
  com os mesmos sorteios, prévia com raios, luzes, tela e tremor; QA novo (ordem raio antes de `strikes`, tela forte
  sem `flash`, limites) e clarão medido também com "reduzir clarões". Resumo no README da forja de efeitos.

Desvios e decisões:
1. **Tela separada da luz:** a 3.2 punha o `screen_flash` dentro da camada `light`; virou a camada `screen` com
   `flash: true` (a tela escura das bordas também é `screen`, sem ser clarão).
2. **Efeito de conjuração no conjurador é pacote pontual:** se a conjuração for interrompida, o círculo (telegrafia,
   zona) some na hora, mas o brilho do conjurador segue até o fim (uns 3 s). Resolver pede um pacote de "parar" ou o
   efeito como zona presa ao conjurador; fica anotado.
3. **"Reduzir clarões" também tira o piscar dos raios e do chão**, não só das luzes: são as transições mais rápidas.
4. **Ordem da lista vale para `strikes`:** o raio precisa vir antes de quem usa os pontos (a simulação toca os raios
   primeiro; o QA avisa se a lista estiver ao contrário).
5. **O aviso de clarão não disparou:** a medida da prévia é a luminância média do quadro inteiro, e só a chegada
   passa de 10% (1 transição forte). O piscar dos raios é local e mexe pouco na média. A segunda prévia (reduzir
   clarões) também fica em 1. O veredito de fotossensibilidade é no jogo; a opção existe e funciona igual.
6. **Elemento `wind`** no dano (não há elemento de raio; é o do exemplo da 5.3) e **Cegueira do jogo**
   (`minecraft:blindness`).
7. **Telegrafia com `hold: 0`:** a zona dura a conjuração; a prévia não repete o crescimento do círculo.
8. **Opções por comando, sem salvar:** a configuração do cliente é o passo 9.
9. **Som elétrico no estilo padrão (`estalo`)**, ainda sem o veredito do passo 3; `thor_strike` ficou 0,2 LUFS abaixo
   da faixa de impacto em duas variantes (aviso).
10. **Nuvem translúcida com a luz do mundo:** de noite ela escurece com o lugar; as veias de dentro são aditivas.
11. **Ícone `minecraft:lightning_rod`** até ter ícone próprio.

**Roteiro de teste:**
1. Compilar e abrir um mundo. Log: "11 efeitos V2 carregados", `thor_wrath` sem erro. `/oldstories skill list` mostra
   `oldstories:thor_wrath (V2)`; `/osfx list` mostra `thor_wrath_zone`, `thor_wrath_telegraph`, `thor_wrath_cast`.
2. Mobs espalhados (`/summon zombie` vários, uns porcos), mirar no chão a uns 12 blocos, `/oldstories skill test
   oldstories:thor_wrath`. Esperado: círculo mágico azul de raio 6,5 crescendo no chão em 0,4 s, seguindo o relevo,
   com duas camadas girando em sentidos opostos e filetes elétricos correndo pelo anel; você acende aos poucos
   (luz, faíscas subindo em espiral, arcos nos pés, zumbido). Em 2,5 s: raio grosso no centro, clarão branco e
   laranja na área e na tela, tremor forte, trovão. Depois, 4 s de tempestade: nuvem escura girando a uns 9 blocos,
   raios contínuos tremendo e pulando de lugar, fogo e brasas onde caem, chão aceso, bordas da tela escuras, tremor
   em pulsos, estalos, fogo e trovões rolando. No fim: arcos azuis curtos no chão estalando e se apagando, fumaça.
3. Os mobs dentro levam um golpe forte na chegada e depois dano a cada 4 ticks (números de dano); alguns ficam cegos.
   Você, dentro, não leva nada (regra de afetar).
4. Ver de longe (25+ blocos): sem clarão na tela e sem tremor; de perto, os dois.
5. `/osfx claroes reduzir` e repetir: sem clarão branco na tela, luzes mais fracas, raios sem piscar. `/osfx tremor 0`:
   nenhum tremor; `/osfx tremor 50`: metade. `/osfx claroes normal` e `/osfx tremor 100` para voltar.
6. Em terreno com degraus: o círculo e o chão aceso seguem o relevo; os raios caem no chão de verdade (topo do bloco),
   o fogo nasce ali.
7. `/osfx play oldstories:thor_wrath_zone 6.5 loop 4`: a tempestade em câmera lenta para ver a forma dos raios
   (refeita a cada 2 ticks, pulando de lugar a cada 9). F3+T com ela tocando relê.
8. Furacão (`/oldstories skill test oldstories:tornado`): agora treme de leve perto dele.
9. Dois jogos abertos: raios nos mesmos lugares e com a mesma forma nos dois.
10. Com shaders, se tiver: raios e luzes somados aparecem (não somem, não viram quadrados)? A tela e o tremor não
    dependem de shader.

**Primeiro teste no jogo (2026-11-27) e ajustes:** funciona; três pedidos do usuário.
1. **Raio mal encaixado na nuvem** (nascia abaixo dela, num feixe estreito). Agora: as malhas da nuvem escrevem
   profundidade (`mesh` com `"depth": true`, o `entityTranslucent` do jogo) e o `FxClient` fecha os lotes
   translúcidos antes dos de soma; os raios nascem dentro da nuvem (entre os dois discos), espalhados por 80% do raio,
   e a parte de cima fica escondida atrás da nuvem de baixo. Uma luz nova (`anchor: "roots"`, os pontos de onde cada
   raio sai) acende a base da nuvem. As veias de luz desceram para logo abaixo da nuvem de baixo.
2. **Retângulos claros no chão:** as luzes grandes eram cortadas pelo chão (o quadrado virado para a câmera atravessa
   o terreno). Luz com `"depth": false` (tipo próprio: shader dos olhos, soma, sem teste de profundidade) no clarão,
   na superexposição, na luz onde o raio toca e na da nuvem. Efeito colateral: atravessam morro e parede.
3. **Círculo aparece, some e reaparece:** a zona da telegrafia vive um tick ou dois além dos 50 no cliente, e o trecho
   em laço era 0..49, então voltava ao crescimento. O laço agora é só o trecho estável (12..49); o crescimento toca
   uma vez.
4. **Brilho do conjurador ao interromper:** pacote novo `FxReleasePayload` (versão do protocolo 9 → 10). O
   `SkillRun` solta o efeito de conjuração no fim dela (o brilho toca a saída de 0,5 s) e o para na interrupção (some
   na hora). O efeito de conjuração ganhou sustentação (acende até o tick 30, segura até ser solto; reserva de 40
   ticks se o pacote não chegar), e soltar antes do fim do trecho pula direto para a saída (conjuração encurtada
   pela AGI). Mesma conta em `FxInstance.effective` e `Fx.effective`.

Para conferir: o roteiro acima, mais: (a) olhando de baixo, os raios saem de dentro da nuvem e a base dela acende onde
cada um sai; (b) sem retângulos claros no chão; (c) o círculo cresce uma vez e fica até a chegada; (d) com a skill na
barra de uma classe, levar dano durante a conjuração: o círculo e o brilho somem juntos.

**Segundo teste (2026-11-27): o círculo piscava e sumia.** Causa: a soma com textura (luz, malha e passe de decalque
aditivos) usava o `energySwirl` do jogo, que **escreve profundidade** mesmo onde a textura é preta. O quadrado da luz
do conjurador, virado para a câmera e quase colado nela em primeira pessoa, escondia tudo o que vinha atrás, inclusive
o círculo no chão; quanto maior a luz, mais escondia (no primeiro teste ela crescia devagar e encolhia, por isso o
círculo sumia e voltava). Correção: tipo próprio (`FxRenderTypes.meshAdditive`: shader dos olhos, `ONE, ONE`, sem
escrever profundidade, sem descarte de face) para toda soma com textura, e a luz presa a quem é a câmera não é
desenhada em primeira pessoa (como o jogo não desenha o próprio corpo; em terceira pessoa e para os outros jogadores
ela aparece). Corrige também o desvio 1 do passo 6 (malha aditiva era o `energySwirl`).

### Passo 8 — teste com shaders (preparado em 2026-11-27; aguardando o teste no jogo)

Pacotes escolhidos pelo usuário: primeiro **Complementary Reimagined** (o pesado e o mais usado); depois troca para um
leve (sugestão: MakeUp Ultra Fast). Conferido com `javac` direto; o Gradle baixa os mods na primeira compilação.

- **Ambiente:** `build.gradle` ganhou o repositório Maven do Modrinth (só o grupo `maven.modrinth`) e a configuração
  `shaderMods` com **Sodium `mc1.21.1-0.8.13-neoforge`** e **Iris `1.8.14-beta.1+1.21.1-neoforge`** (o Iris declara
  essa versão do Sodium como dependência). A tarefa `syncShaderMods` copia os dois para `run/mods` antes do
  `runClient` e do `prepareClientRun` (as execuções da IDE) e cria `run/shaderpacks`. Fica fora do jar publicado e do
  servidor (`run-server` tem a pasta de mods própria). `shaders_dev=false` no `gradle.properties` tira os dois de
  `run/mods` na próxima execução; as versões também ficam lá.
- **Chave de comparação no jogo:** `/osfx particulas soma|translucida`. `translucida` desenha as partículas
  `"additive"` na translúcida do jogo com brilho cheio (o desvio que a 3.4 manda usar se a soma própria sumir ou ficar
  opaca com shaders); vale para as partículas que nascem depois do comando. Padrão `soma`.

O que cada peça usa, para saber onde olhar se algo quebrar:

| Peça | Tipo de desenho | Programa que o Iris deve usar | Risco |
|---|---|---|---|
| Partícula somada | `FxRenderTypes.ADDITIVE` (atlas de partículas, `SRC_ALPHA, ONE` ligado no `begin`) | partículas (`gbuffers_textured_lit`) | o pacote pode impor a própria mistura: soma vira opaca ou some. Testar a chave |
| Partícula comum | `PARTICLE_SHEET_TRANSLUCENT` do jogo | idem | baixo |
| Malha translúcida, decalque, nuvem | `entityTranslucent` com e sem escrever profundidade | entidades (`gbuffers_entities`) | o pacote pode iluminar a lama/nuvem diferente (sombras); a profundidade da nuvem pode não esconder a raiz do raio |
| Malha, decalque e luz somados | shader dos olhos (`eyes`), `ONE, ONE`, sem escrever profundidade | `gbuffers_spidereyes` | baixo; pode ganhar bloom (o desejado) |
| Luz sem teste de profundidade | idem, sem teste de profundidade | idem | pacotes diferidos podem cortá-la mesmo assim, ou ela atravessar a água de outro jeito |
| Raio | shader do `lightning`, `SRC_ALPHA, ONE`, alvo do clima | `gbuffers_lightning`/`weather` | o alvo do clima só existe no "Fabuloso", que o Iris desliga; o pacote pode desenhar o raio como o do jogo (branco chapado) |
| Destroços | `entityTranslucent` sobre o atlas de blocos | entidades | baixo |
| Tela, tremor, som | GUI, ângulo da câmera, som | não passam pelo pacote | nenhum |

Tudo é desenhado no estágio `AFTER_ENTITIES`, com os translúcidos fechados antes dos somados.

**Roteiro de teste:**
1. Compilar e rodar o cliente. No menu: Opções → Vídeo → Pacotes de shaders (botão do Iris) existe; "Abrir pasta"
   cai em `run/shaderpacks`. Baixar o Complementary Reimagined (Modrinth ou CurseForge) e soltar o `.zip` lá.
2. **Sem shaders primeiro** (pacote desligado; com Sodium já carregado), num mundo de teste, de dia: tocar os três
   em sequência e guardar uma captura de cada (F2):
   `/oldstories skill test oldstories:mud_pool`, `/oldstories skill test oldstories:tornado`,
   `/oldstories skill test oldstories:thor_wrath`. Para olhar com calma: `/osfx play oldstories:thor_wrath_zone 6.5
   loop 4` (e os ids de `/osfx list` do lamaçal e do furacão).
3. **Com o Complementary**, mesmas posições, de dia e de noite (`/time set night`). Para cada efeito, anotar:
   (a) partículas somadas (faíscas, brasas, poeira clara) aparecem, ou viram quadrados, ou somem? Se ruim, `/osfx
   particulas translucida`, tocar de novo e comparar; (b) raios: aparecem, têm brilho, ficam atrás da nuvem?
   (c) luzes e chão aceso: brilham (bloom) ou viram retângulos; atravessam morros; (d) lama e nuvem: cor e
   transparência certas, com a sombra do pacote; (e) funil do furacão e destroços; (f) água: efeito atrás e na
   frente da água (furacão sobre um lago); (g) FPS com `/osfx stats` e F3 durante a Ira de Thor.
4. Trocar para o pacote leve e repetir o passo 3.
5. Trazer as capturas e as notas; os ajustes entram aqui, por pacote.

**Instalação feita pelo agente (2026-11-27):** a primeira versão da `syncShaderMods` falhava com o cache de
configuração do Gradle (`Task.project` na execução); virou uma tarefa tipada (`SyncShaderMods`, com
`FileSystemOperations` injetado, sempre roda). `gradlew build` e `syncShaderMods` passam; `run/mods` tem
`sodium-mc1.21.1-0.8.13-neoforge.jar` e `iris-1.8.14-beta.1+1.21.1-neoforge.jar`; `run/shaderpacks` tem
`ComplementaryReimagined_r5.10.zip` e `MakeUp-UltraFast-9.6a.zip` (Modrinth); `run/config/iris.properties` liga o
Complementary. O `runClient` abriu até o menu: "Using shaderpack: ComplementaryReimagined_r5.10.zip", "11 efeitos V2
carregados", sem erro do mod. Os avisos `Unknown variable: BIOME_PALE_GARDEN` etc. são do pacote (feito para versões
mais novas) e não afetam. O crash de 11:43 (`NoClassDefFoundError: PieceShapes`) era anterior, de classes velhas da
forja de blocos, e não voltou. Falta o olhar no jogo (roteiro acima, a partir do passo 2).

### Passo 9 — opções do cliente e depuração (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Feito antes do veredito do passo 8 (não depende dele; os ajustes por pacote de shaders entram no passo 8 quando
chegarem). Conferido com `javac` direto: o projeto inteiro compila.

- **Configuração do cliente** (`fx/client/FxConfig`): `ModConfigSpec` do NeoForge, tipo `CLIENT`, arquivo
  `config/oldstories-fx-client.toml` (em `run/config/` no ambiente de desenvolvimento). No topo, as três opções de
  jogador: `qualidade` (`ALTA` 1,0 / `MEDIA` 0,6 / `BAIXA` 0,3), `tremor` (0 a 100%), `reduzir_claroes`. Na seção
  `avancado`: `outros_jogadores` (60%), `longe` (40%), `distancia_longe` (32 blocos), `teto_particulas` (6000),
  `teto_tremor` (6 graus), `particulas_somadas` (a chave do passo 8). Os valores são copiados para `FxSettings` ao
  carregar e a cada mudança do arquivo (`ModConfigEvent.Loading`/`Reloading`); o motor continua lendo campos
  simples por quadro e por partícula. O teto de partículas saiu da constante `FxParticle.MAX_LIVE`.
- **Tela no jogo:** Mods → Old Stories → Configurar (a `ConfigurationScreen` genérica do NeoForge, registrada como
  `IConfigScreenFactory`), com nomes e dicas em pt-br e en (`oldstories.configuration.*`, juntados pelo `lang.py`).
- **Comandos gravam no arquivo:** `/osfx qualidade alta|media|baixa` (novo), `/osfx tremor <0..100>` (agora inteiro),
  `/osfx claroes reduzir|normal`, `/osfx particulas soma|translucida` mudam a configuração e salvam (`FxConfig.set`).
- **Sobreposição de depuração** (`fx/client/FxDebug`, camada de GUI acima de tudo, some com o F3): `/osfx debug` liga e
  desliga (não é salvo). Mostra instâncias, partículas vivas contra o teto, tempo de fechar os lotes por quadro, as
  opções em vigor e duas tabelas, ordenadas pelo custo, com as 8 primeiras linhas: **por efeito** (instâncias,
  partículas, µs por tick, µs por quadro) e **por camada** (`efeito/camada (tipo)`, partículas, µs por tick, µs por
  quadro). Médias de janela de 1 s. Desligada, não mede nada (cada ponto olha a chave antes do `nanoTime`).

Desvios e decisões:
1. **Tela genérica do NeoForge**, não uma tela própria: dá controle deslizante, lista e dica de graça, e a mesma
   tela vale para configurações futuras do mod. Se o usuário quiser as opções dentro do menu de Vídeo do jogo, é uma
   tela própria depois.
2. **"Tick" inclui a física das partículas** da camada (o `tick` da `FxParticle`), não só o nascimento: é onde o custo
   real das partículas está. O desenho delas é do `ParticleEngine` do jogo e não entra; o "quadro" mede só o que nós
   montamos (malha, decalque, raio, luz, destroços).
3. **Fonte proporcional:** as tabelas são desenhadas em colunas medidas (números alinhados à direita), não com
   espaços.

**Roteiro de teste:**
1. Compilar e abrir o jogo. Mods → Old Stories → Configurar → "Old Stories: efeitos": três opções no topo e o botão
   "Avançado"; dicas ao passar o mouse; sem aviso de chave sem tradução no log.
2. `run/config/oldstories-fx-client.toml` existe com os comentários em pt-br.
3. Num mundo: `/osfx debug`, depois `/oldstories skill test oldstories:thor_wrath`. A tabela mostra
   `thor_wrath_zone` (e telegrafia/conjuração) com partículas e custo; a de camadas mostra as mais caras
   (esperado: raios, nuvem, fogo). F3 esconde a sobreposição.
4. `/osfx qualidade baixa` e repetir: menos faíscas e brasas, raios e funil continuam (essenciais); a sobreposição
   mostra `qualidade 0.3`. Fechar e abrir o jogo: continua baixa (salvo). `/osfx qualidade alta` para voltar.
5. Pela tela: tremor 0 e "Reduzir clarões" ligado, confirmar, tocar a Ira de Thor: sem tremor e sem clarão branco.
   `/osfx tremor` e `/osfx claroes` mostram os mesmos valores da tela.
6. Editar `teto_particulas` para 500 no arquivo com o jogo aberto: em segundos a sobreposição mostra `/500` e o
   Furacão fica ralo (as camadas essenciais continuam).

### Passo 10 — `/forge-skill` (2026-11-27)

Skill de criação em `.claude/skills/forge-skill/`, mesmo fluxo do `/forge` e do `/forja-item`: `SKILL.md` (cinco
fases, duas paradas: ficha e prévia com som), `entrevista.md` (fantasia e dono; forma no jogo; leitura e sensação;
2 ou 3 conceitos), `ficha_modelo.md` (vai para `art/forge/fichas/skill_<id>.md`, com a linha do tempo em tabela:
fase, ticks, jogo, visual, som) e `licoes.md` (exemplos do piloto por tipo de skill e as armadilhas dos passos 4 a 7:
laço só no trecho estável, `energySwirl` proibido, luz grande sem teste de profundidade, ordem raio → `strikes`, luz
do conjurador some em primeira pessoa, ergue contra a gravidade, `blocked` na zona que avança, lições de ouvido).

Desvios e decisões:
1. **Escrita antes do veredito final do piloto** (pedido do usuário): Lamaçal e shaders ainda sem teste no jogo, Ira
   de Thor sem o segundo olhar. As lições que vierem desses testes entram no `licoes.md`.
2. **Sem referência de qualidade escolhida:** como nos mobs e blocos, quem nomeia o piso é o usuário. O `licoes.md`
   lista a situação do piloto (Furacão aprovado no visual) e pede para registrar quando ele escolher.
3. **Barra de classe e ícone ficam com o usuário:** a skill pergunta antes de pôr numa `skill_bar`; ícone próprio é
   `/forja-item`.
4. O usuário unifica as entradas das forjas depois (decisão 13); nada foi juntado aqui.

**Para conferir:** `/forge-skill` aparece na lista de skills; um pedido como "/forge-skill uma chuva de meteoros"
começa pela fase 0 (leitura) e segue para a entrevista.

### Migração 1 — Tremor (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Ficha `art/forge/fichas/skill_tremor.md` (aprovada pelo usuário), módulo `art/forge/fx/skills/tremor.py`, mesmo id. O
JSON antigo ficou em `art/forge/out/fx/_installed_before_v2/tremor.json`. Conferido com `javac` direto (o projeto
compila) e os 14 efeitos instalados lidos pelo `FxDefinition` do Java.

- **Jogo, igual ao de antes:** 30 de mana, 240 ticks de recarga, conjuração de 1 s interrompível (agora pelo
  `SkillRun`: AGI encurta, dano interrompe). A zona nasce nos pés e anda reto a 1 bloco/tick por 10 ticks (parede ou
  buraco: para ali); dano 10 + 2 por INT uma vez por alvo, elemento terra (a reação do Lamaçal continua), tipo
  `oldstories:spell`; cada alvo jogado para cima (0,45) e para a frente (0,2) uma vez.
- **`push`/`pull` ganharam `forward`** (curva: soma a direção da skill) **e `hit_interval`** (cadência por alvo, como no
  dano). `SkillRun.forward()` público. O QA da forja aceita os dois.
- **Camada nova `ground_wave`** (`fx/client/FxGroundWaveLayer`, espelho `GroundWaveLayer` em `sim.py`): resposta ao
  "os blocos genéricos sem textura subindo não parecem o chão real". Desenha o modelo de verdade do bloco do chão (o
  `renderSingleBlock` do jogo, usado pelos blocos falsos, pinta a grama com o verde genérico porque não passa o
  mundo; aqui a cor vem do bioma e a variante da posição), na grade, numa crista que corre; rachadura no topo depois.
- **Visual:** `tremor_cast` (o caminho tremendo em linha: poeira e pedrinhas da cor do chão ao longo dos 10 blocos, em
  três faixas; terra subindo nas pernas; tremor leve; ronco), `tremor_wave` (batida: anel de poeira, lascas, tremor
  de 1,1 grau, pancada e o som de terra do jogo; onda de chão de 3 de largura com rachaduras de 2 s), `tremor_zone`
  (na crista: poeira, pedrinhas, tremor perto, estalos de pedra e terra a cada 2–3 ticks). Sprite novo `stone_chip`
  (lascas brancas tingidas pelo chão), textura `fx/tremor_crack`.
- **Som:** `tremor_rumble` (laço grave), `tremor_slam` (impacto pesado), `tremor_clatter` (pedras).

Desvios e decisões:
1. **A onda é efeito pontual, não visual da zona:** o visual de zona segue a zona andando e arrastaria os blocos junto.
   A crista e a zona andam no mesmo passo (`CONST["speed"]`); na parede, a zona para pela regra dela e a onda pela
   dela (sem chão a até 2 blocos da fileira anterior), quase sempre no mesmo lugar.
2. **A planta em cima do bloco não sobe:** o bloco erguido a engole e ela sai pelo topo (chão empurrado de baixo).
   Subir a planta mostraria duas (a do mundo continua no lugar).
3. **Abaixo de 0,02 bloco a coluna não é desenhada** (no lugar do bloco do mundo, as faces piscariam).
4. **Aviso aceito:** a área visual da crista (`tremor_zone`, 2,4) passa do raio da zona (1,5): é poeira que sobe e se
   espalha; a área de jogo se lê pela onda de blocos, que tem exatamente 3 de largura.
5. **Partículas na forma `line`** são repartidas por igual dentro do tick; a taxa fracionária que sobe faz a contagem
   variar e a linha se encher (lição no `licoes.md` do `/forge-skill`).
6. **O efeito `tremor` antigo** (`SkillEffects.Tremor`, `Tremors`, `BlockDisplays`, `fx/tremor_cast` e `fx/tremor_row`
   do V1 em `data/`) fica sem uso, para apagar no fim da migração (avisar antes). **Apagado em 2026-11-27** (pedido do
   usuário), junto com o `shockwave` da gárgula: ver "Queda da gárgula" abaixo. O `BlockDisplays` saiu inteiro
   logo depois, com o lamaçal antigo.

**Roteiro de teste:**
1. Compilar e abrir um mundo. Log sem erro do `tremor`; `/oldstories skill list` mostra `oldstories:tremor (V2)`;
   `/osfx list` mostra `tremor_cast`, `tremor_wave`, `tremor_zone`.
2. Elementalista com a barra (o Tremor é a 4ª), mobs em fila a 3–9 blocos num campo de grama. Conjurar: 1 s de poeira
   e pedrinhas tremendo no chão ao longo do caminho (3 de largura, ~10 blocos), ronco, tremor leve.
3. Na saída: pancada, anel de poeira e lascas nos pés, tremor curto; os **blocos de grama de verdade** (topo verde do
   bioma, lateral de terra) sobem numa crista que corre ~10 blocos em meio segundo, as laterais um pouco atrás, tombam
   para a frente e assentam; rachaduras escuras no topo somem em 2 s. A grama alta sai pelo topo dos blocos erguidos.
4. Cada mob na faixa leva um golpe (números de dano) e sobe ~1 bloco uma vez, um pouco para a frente. Você na faixa:
   nada. Mob atrás de você: nada.
5. Areia, pedra, neve, caminho de terra: a onda é do bloco de lá. Degraus de 1: a onda sobe e desce com eles. Parede a
   4 blocos: a onda e a crista param nela.
6. Alvo Molhado (Jato d'Água antes): vira Lamaçal.
7. `/osfx play oldstories:tremor_wave` mirando o chão: a onda sozinha, para onde você olha; `/osfx play
   oldstories:tremor_wave 1.5 once 4` em câmera lenta. Interromper a conjuração com dano: o caminho some na hora.

### Migração 2 — Jato d'Água (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Ficha `art/forge/fichas/skill_water_jet.md` (aprovada, prévia e som aprovados), módulo `art/forge/fx/skills/water_jet.py`,
mesmo id. O JSON antigo ficou em `art/forge/out/fx/_installed_before_v2/water_jet.json`. Conferido com `javac` direto
(o projeto compila); `python -m forge.fx.v2 selftest` ok.

- **Jogo, igual ao de antes, menos a velocidade:** 8 de mana, 40 ticks de recarga, instantâneo; projétil a **1,2**
  bloco/tick (era 1,8; o usuário achou rápido demais para acompanhar a fita; alcance cai de ~72 para 48 blocos), vida
  40, dano 6 + 1,2 por INT, água, Molhado por 160 ticks. A fita segue com ~3,6 blocos (`trail_age` = comprimento /
  velocidade).
- **Encanamento de projétil V2 (serve aos quatro projéteis; cada skill segue com o visual dela):** o evento
  `projectile` ganhou `"fx"` (efeito de voo). O `SpellProjectile` sincroniza id, semente (`SkillRun.projectileSeed()`)
  e tick de início; no cliente `FxClient.projectileTick` (via `ClientBridge.projectileTick`) prende o efeito ao
  projétil, segurado enquanto ele existe. Com `fx`, o `fx_impact` é V2 (`FxNet`), virado pelo ricochete (bloco: voo
  refletido na face; mob: o contrário do voo), com o raio da explosão; sem rastro nem som fixos no Java. No cliente o
  projétil para no ponto do acerto (o rastro não atravessa a parede pelo ping). Sem `fx`: o visual antigo (V1).
- **Camada nova `ribbon`** (`FxRibbonLayer`, espelho `RibbonLayer` em `sim.py`): fita virada para a câmera pelo caminho
  andado, até `age` ticks e `max_length` blocos, largura/cor/alfa ao longo, textura com UV correndo; encolhe para o
  ponto final quando a instância para.
- **Partícula:** `along_path` (nasce repartida no caminho do tick, `FxInstance.moved()`) e `inherit`.
- **Forja:** `PREVIEW["motion"]` (instância andando presa a uma entidade de mentira), fita na prévia, QA da fita e do
  `fx` do projétil. Receita de som nova `water` (`shot`, `loop`, `splash`).
- **Visual:** `water_jet_cast` (borrifo e névoa saindo da mão), `water_jet_flight` (fita d'água + veio claro, névoa na
  cabeça, gotas no caminho que caem e quicam, laço de água), `water_jet_impact` (folha, leque, coroa, névoa,
  respingos, mancha molhada de 3 s). Sprite novo `water_spray`; texturas `fx/water_jet_stream`, `fx/water_jet_wet`.

Desvios e decisões:
1. **Impacto virado só no plano** (`FxInstance` achata a frente): no chão o leque espirra para a frente e a coroa
   (`dir="up"`) sobe; na parede, volta.
2. **Disparo na mão por `offset`** a partir dos pés, com a frente plana da skill: mirando muito para cima ou para
   baixo, o borrifo sai na horizontal (é curto; aceito).
3. **Sem efeito de voo depois de F3+T** para um projétil já no ar (dura 2 s; o próximo tiro pega a definição nova).
4. **Fica sem uso (apagar no fim da migração, avisar antes):** `data/.../fx/water_burst.json` (V1).
5. **Depois do primeiro teste no jogo (2026-11-27):** velocidade 1,8 → 1,2 (difícil de acompanhar). Saindo do olho, a
   fita ficava colada na câmera: borrão na tela e, vista de ponta, uma faixa larga e preta "no bloco" acertado (a luz
   lida dentro do bloco). Agora o evento `projectile` tem `"muzzle": [frente, baixo, direita]` a partir do olho
   (Jato: 0,5 / 0,32 / 0,32, a mão direita) e o voo mira no que o olho vê na mira (entidade, bloco ou o fim do
   alcance), então o tiro vai para onde a mira aponta; parede colada: sai do olho. A fita some perto da câmera (< 2
   blocos) e vista de ponta, e lê a luz no ar logo atrás da cabeça. O borrifo do disparo saiu para o mesmo ponto.

**Roteiro de teste:**
1. Compilar e abrir um mundo. Log sem erro do `water_jet`; `/oldstories skill list` mostra `oldstories:water_jet (V2)`;
   `/osfx list` mostra `water_jet_cast`, `water_jet_flight`, `water_jet_impact`.
2. Elementalista (o Jato é a 2ª da barra), zumbis a 8–20 blocos. Disparar: borrifo saindo da mão e o chiado do
   disparo; uma **fita d'água** de ~3 blocos correndo reto, clara na frente e escurecendo para trás, com água
   correndo dentro; gotas caindo pelo caminho e quicando no chão; som de água correndo que passa por você.
3. No mob: dano, Molhado (gotas no corpo), leque de gotas voltando para você, coroa subindo, névoa, respingo; a fita
   encolhe para o ponto do acerto. No chão: o leque espirra para a frente, mancha escura molhada que seca em 3 s. Na
   parede: o respingo volta da parede e o rastro não passa dela.
4. Errar tudo (mirar no céu): o jato some depois de ~70 blocos sem impacto (como antes).
5. Molhado + Tremor: vira Lamaçal (a reação continua).
6. De noite a fita escurece (água não brilha). `/osfx qualidade baixa`: a fita e o leque ficam (essenciais).
7. Dois jogos abertos: a mesma fita nos mesmos lugares. Os outros projéteis (Projétil Arcano, Explosão Arcana, Lança
   de Pedra) continuam com o visual antigo, sem erro.

### Migração 3 — Projétil Arcano (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Ficha `art/forge/fichas/skill_arcane_bolt.md` (aprovada, prévia aprovada), módulo `art/forge/fx/skills/arcane_bolt.py`,
mesmo id. O JSON antigo ficou em `art/forge/out/fx/_installed_before_v2/arcane_bolt.json`. Sem Java novo: usa o
encanamento de projétil do Jato (`fx`, `muzzle`, `ribbon`, `along_path`).

- **Jogo, igual ao de antes:** 4 de mana, sem recarga, instantâneo, 2,0 bloco/tick, dano 5 + 1,0 por INT, arcano.
- **Visual (luz somada):** `arcane_bolt_cast` (faíscas na mão), `arcane_bolt_flight` (núcleo, fio tremido por textura em
  zigue-zague rolando, runas girando, faíscas no caminho, luz), `arcane_bolt_impact` (clarão, anel, estilhaços, runa de
  luz no plano, poeira). Sprites `arcane_core`, `arcane_rune`, `arcane_spark`; texturas `fx/arcane_bolt_trail`,
  `fx/arcane_glyph`.
- **Som:** receita nova `arcane` (`shot`, `loop`, `hit`), cristal frio sem chiado; `arcane_bolt_shot/hum/hit`.
- **Fica sem uso (apagar no fim da migração, avisar antes):** `fx/arcane_burst.json` (V1; a Explosão Arcana ainda usa o
  visual antigo `arcane_blast`).
- **Roteiro de teste:** `/oldstories skill list` mostra `oldstories:arcane_bolt (V2)`; `/osfx list` mostra os 3
  efeitos. Elementalista (1ª da barra), zumbis a 10–30 blocos: faísca na mão, esfera clara com fio tremido de ~4,8
  blocos, runas girando; no acerto, clarão, anel, runa de luz no plano atingido, dano no mesmo quadro. Cliques
  seguidos: sem recarga, 4 de mana cada. `/osfx qualidade baixa`: núcleo, fio e anel ficam; `/osfx claroes reduzir`:
  clarão some. Explosão Arcana e Lança de Pedra seguem com o visual antigo, sem erro.

**Ajuste depois do primeiro teste do Projétil Arcano (2026-11-27, sem compilar):** o usuário achou a skill chamativa
demais para o golpe básico mais usado (clarão na tela, som alto) e o alcance enorme (80 blocos, "snipava" tudo).
- **Alcance parametrizável:** o evento `projectile` ganhou `"range"` (blocos; 0 = o padrão antigo de 40 ticks de
  voo; vida = range / speed). Java: `SpellActions.Projectile.range`, `SpellProjectile.lifetimeTicks`. **Nível 1 = 6
  blocos** para `arcane_bolt` e `water_jet`; a árvore de skills (ainda não existe) vai subir esse número por nível, e
  as outras skills ganham o campo ao migrar. QA da forja aceita `range`.
- **Calmo:** sem luz presa ao tiro nem clarão no disparo, clarão do impacto menor, sons com volume ~metade e timbre
  mais grave (`brightness` 0,7). O anel, a runa e os estilhaços ficam.
- **Ordem de grandeza para as outras:** jab = discreto; o chamativo fica para skills caras de recarga longa.

### Queda da gárgula — `ground_wave` em anel e o legado apagado (2026-11-27; sem compilar pelo Gradle, aguardando teste no jogo)

Problema: na queda da Gárgula de Torre (`ground_slam` com `"shockwave"`), a terra que levantava saía com outra textura
que a do Tremor. O shockwave ainda era o código antigo (`Tremors.startRing`: entidades `BlockDisplay`/`ItemDisplay` do
servidor): a grama era o **item** `grass_block` (sem o giro da posição, cor do bioma de onde o jogador está, não da
coluna), os outros blocos saíam sempre na mesma variante, e caminho, terra arada, laje e neve viravam terra
(`visualOf`). O Tremor V2 desenha o modelo de verdade no cliente.

- **`ground_wave` ganhou `"mode": "ring"`** (`FxGroundWaveLayer.buildRing`, espelho em `sim.py`, `SCHEMA` e tail em
  `api.py`, avisos no `qa.py`): colunas de `start` a `length` da origem, por distância; cada uma sobe
  `(distância − start) / speed` ticks depois; altura vezes a queda até `edge` na borda; tombo para fora. `width` e
  `lag` não valem. O eixo do tombo agora fica em cada coluna (no modo linha, o mesmo de antes).
- **`ground_slam` ganhou `"fx"`** (id de efeito V2, tocado no impacto pelo `FxNet`, virado para onde o mob olha) e
  **perdeu `"shockwave"`**.
- **Efeito `gargoyle_slam`** (`art/forge/fx/skills/gargoyle_slam.py`, sem `skill()`): anel até 3,75, um anel por tick,
  centro 0,9 e borda 45%, 3 ticks subindo, 5 parado, 4 descendo (os números do shockwave), e 40 lascas da cor do chão
  no lugar das partículas de bloco por coluna. `tower_gargoyle.json` (e `mobs/tower_gargoyle.py`) com
  `"fx": "oldstories:gargoyle_slam"`.
- **Apagado** (ninguém mais usava): `magic/Tremors.java` (o tremor V1 e o shockwave), `SkillEffects.Tremor` (tipo
  `"tremor"`), `BlockDisplays.spawnVisual` e `visualOf`, a cor da grama sem mundo em `OldStoriesClient`
  (`registerBlockColors`, só servia aos displays), `data/.../fx/tremor_cast.json` e `tremor_row.json` (V1) e os
  scripts `art/forge/fx/scripts/tremor_cast.py` e `tremor_row.py`.
- **Lamaçal antigo apagado também** (o lamaçal de hoje é a skill V2 `mud_pool` pela reação `reaction/mud.json`,
  desenhada pelo `decal`; o antigo não tinha mais chamada): `magic/MudPools.java`, `magic/MudCombo.java` (e o loader
  em `DataReloadEvents`), `data/.../combo/mud.json`, os efeitos V1 `mud_pool_spawn` e `mud_pool_ambient` (data e
  scripts da forja) e `magic/BlockDisplays.java` inteiro. **Nenhum código cria mais block display.** Ficou só a
  limpeza em `MagicEvents` (`LEGACY_DISPLAY_TAG`): bloco falso antigo salvo num mundo some ao carregar.

**Roteiro de teste:**
1. Compilar e abrir um mundo. `/osfx list` mostra `gargoyle_slam`; log sem erro da gárgula nem do Tremor.
2. Gárgula de Torre num campo de grama: na queda, o chão sobe em anéis do ponto do impacto com o **mesmo bloco do
   chão** (grama com o verde do bioma e o mesmo giro dos vizinhos), o centro mais alto, tombando para fora, e
   assenta; lascas da cor do chão. Comparar lado a lado com o Tremor: a mesma textura.
3. Em pedra, areia, caminho de terra: o anel é do bloco de lá (caminho continua caminho).
4. Em degrau ou borda de buraco: colunas sem chão a até 2 blocos da altura do impacto ficam de fora; o resto do anel
   sobe.
5. Tremor de novo (o modo linha mudou por dentro): igual ao de antes.
6. `/osfx play oldstories:gargoyle_slam` mirando o chão: o anel sozinho.
7. A grama no inventário volta ao verde padrão do jogo (a cor "de onde o jogador está" era do código apagado).
8. Lamaçal (Jato d'Água e depois Tremor no mesmo mob): igual ao de antes (decalque de lama, Enlameado), log sem erro
   de `combo` no `/reload`.

- **Migração `stone_lance` (2026-11-27):** feita na forja V2 sem Java novo (ficha `art/forge/fichas/skill_stone_lance.md`): `stone_lance_cast`, `stone_lance_flight` (lança em `ribbon` + poeira `along_path`) e `stone_lance_impact` (cone cravado, rachadura radial, tremor). JSON antigo em `art/forge/out/fx/_installed_before_v2/stone_lance.json`. Aguarda teste no jogo. Com ela, as seis skills do Elementalista estão migradas; resta a limpeza da 11.3 (avisar antes de apagar).

- **Limpeza da seção 11.3 (2026-11-27), javac sem Gradle passou:** `wind_field`/`wind_sea`, `iron_outcrop_harvest` e `veil_druse_harvest` migrados para V2 (módulos `art/forge/fx/skills/wind.py` e `harvest.py`; receita de som nova `ore`; sprite `wind_straw`); `AmbientEffect` e `HarvestNodeBlock` tocam por `FxNet`. Apagados: `FxRuntime`, `FxEmitter`, `FxParticles`, `FxScript` (e o registro `data/.../fx`), o formato antigo de skill (`SkillEffects`, `SkillEffect`, campo `effect` do `SkillDefinition`, ramos legados do `SkillManager`/`SkillCommands`), `/oldstories fx list` e `fx play` (ficam `fx send` e `fx ambient`), e a forja V1 (`art/forge/fx/core.py`, `qa.py`, `__main__.py`, `scripts/`). `art/forge/fx/preview.py` foi apagado por engano e **recriado** só com o que o V2 usa (câmera, chão e caixas de referência); a prévia pode ter diferenças visuais pequenas de fundo. Aguardando teste no jogo.

### Skills corporais — `dash`, `weapon_strike`, `forms` (2026-12-22; `javac` direto passou, aguardando teste no jogo)

Feito para a Investida (`warrior_charge`); serve às skills que batem com a arma na mão. O modelo é o JSON dela.

- **`weapon_strike`** `{"type": "weapon_strike", "strike": {...}}`: o golpe da arma na mão, pela conta do golpe comum
  (`MeleeStrike`). `strike`: `power`, `power_mul`, `shape`, `max_targets`, `controls` (lista de `{push, stun, max_size}`),
  `hit_fx` (troca o acerto pesado da arma), `mark_fx` (efeito a mais no alvo). Vira para a mira do tick do evento. Não
  tem animação nem trava próprias: para isso, `windup_strike` ou `dash`.
- **`dash`** (`DashSpec`): corre em linha reta e golpeia no fim. `delay`, `speed`, `distance`, `stop`
  (`target`/`behind`/`none`), `gap`, `behind`, `pass_width`, `fx_run`, `fx_stop`, `run_anim`, `strike_anim`,
  `strike_delay`, `recover`, `trail` (`blade`/`sound`/`none`), `strike`. O movimento é do cliente (`DashMotion`, o mesmo no
  robô do laboratório); o servidor (`DashServer`) acompanha, acerta e trava as outras ações.
- **`windup_strike`** (`WindupSpec`, feito para o Golpe Esmagador): ergue a arma na conjuração e descarrega no fim dela. O
  evento fica no tick 0 da fase `active`; o preparo é `phases.cast` e começa sozinho.
  - `heavy`: potência em vezes o pesado da arma na mão (com `power_mul` por forma). Sem `shape`, o golpe **é** o pesado
    dela (acertos, outra mão, costas).
  - `shape`, `max_targets`, `active`, `area` (multiplica a área: marco de rank), `controls`, `hit_fx`, `mark_fx`.
  - `speed`: a linha corre pelo chão a tantos blocos por tick e fere quem alcança; de `range` para cima, sai inteira num
    tick. Segue degrau, para em parede e buraco, e não depende mais do corpo (o Arrastão pode usar).
  - `effect` `{mul, ticks, percent, distance}`: o efeito da arma garantido. Vale também dentro de qualquer `strike`.
  - `fx` nos pés com o raio do alcance; `wide_fx` no lugar dele quando `area` passa de 1 (o `ground_wave` não cresce
    com o raio).
  - `again` `{delay, range, fx, ground_fx}`: segundo impacto no mesmo alvo; a esquiva o cancela.
  - `body` `{anim, windup, freeze, recover, step, glint_fx, glint_at, break_push}`: `windup` é o preparo com que a animação
    foi escrita; o de verdade estica ou encurta essa parte. `windup + recover` = duração da animação.
  - Servidor: `WindupServer`. Corpo (cliente e robô do laboratório): `WindupMotion`. Desenho: `ClientWindup`.
- **`gesture`** (`GestureSpec`, feito para o Brado): gesto com a arma, sem golpe. Fica no tick 0 da fase `active`; o preparo é
  `phases.cast`. `anim`, `windup`, `freeze`, `recover` como no `body` do `windup_strike` (`windup + recover` = duração da
  animação), `break_push`, `beats` (ticks do preparo em que toca `beat_fx`; esticam com o preparo de verdade). A esquiva
  cancela no preparo e corta a recuperação. Servidor: `GestureServer`; corpo e pacote são os do `windup_strike`.
- **`taunt`** (`Taunts`): `radius`, `height`, `ticks`, `travel` (ticks da onda até a borda; cada mob é provocado quando ela
  chega), `boss` (fração do tempo), `voices` (quantos respondem com a própria voz), `fx` (recebe o raio), `status`
  (efeito a mais nos provocados) e `guard` `{ticks, percent, per_mob, per_mob_max, allies}`, a redução de dano. Pede linha
  de visão. O alvo fica preso em `RpgMob.taunt`, por cima da ameaça; no fim a ameaça iguala a maior. Estados: `taunted`
  (Provocado, com marca) e `braced` (Firme, passo 7 do `DamagePipeline`).
- **`forms`**: `{"shield": {"caminho.do.campo": valor}, ...}`, com os caminhos dos marcos. Chave = `shield` (vale antes)
  ou o caminho da família da arma. É aplicado por cima de cada rank, então **não ponha numa forma um campo que cresce por
  rank**: para isso existe `power_mul`.
- **Animação de skill**: `{"id", "length", "loop_from"}`, em `player_animations/`, feita na forja `melee`.
- Skill com um desses eventos só sai com arma de corpo a corpo na mão. O `qa.py` confere campos, efeitos e animações.

**As 13 skills que faltavam do Guerreiro (2026-12-22; `javac` direto e leitura pelo codec passaram, aguardando o jogo).** O modelo
é `art/forge/fx/skills/_warrior_skills.py`.

- **`state`** (`StateSpec`, `WarriorStates`): um estado do Guerreiro por uns segundos: `state` (`hungry_blade`/`last_breath`/
  `unshakable`), `ticks`, `icon`, `fx` (nos pés), `attach` (laços presos ao corpo), `proc_fx` (cura; golpe que mataria; recusa),
  `beat_fx`, `beat_delay`, `end_fx`, `heal`, `bleed`, `on_kill` (`renew`/`forgive`), `debt`, `damage`, `attack_speed`,
  `push` `{radius, distance, max_size}`. Sai na hora: não prende o corpo nem espera golpe, conjuração ou atordoamento.
- **`anim`** `{"anim": {id, length}}`: só a animação, sem prender nada (o pisão do Inabalável).
- **`hurl`** (`HurlSpec`, `HurlServer`): agarra, ergue e joga. `body` `{anim, hold}` (`hold` = uma linha por tick, de `grab` a
  `throw`: frente, altura, direita, arfagem e, se quiser, guinada), `grab`, `up`, `throw`, `recover`, `reach`, `gap`, `max_size`,
  `distance`, `speed`, `arc`, `thrown` e `struck` (golpes), `wall_stun`, `shoulder` `{anim, at, recover, strike, fx}` (quem é grande
  demais), `fx` `{grab, aim, throw, flight, land, wall}`. Sem alvo, não sai e não cobra.
- **`leap`** (`LeapSpec`, `LeapServer`, `LeapMotion`): salta até o ponto-alvo (`target.type: "ground"`). `height` e `path`: um valor por
  tick, do 0 ao impacto; `body` `{anim, crouch, freeze, recover}`, `strike`, `again` (ticks em que pode repetir, só pela stamina), `fx`
  `{mark, jump, air, land}` (`mark` e `land` com o raio do golpe).
- **`dash.carry`** (`DashCarry`): a corrida que leva mobs. `max_size`, `width`, `gap`, `queue` (distância entre um e o próximo da fila),
  `stop` (grande demais para a corrida), `guard` (bloqueio de graça; pede escudo), `ground`, `touch_fx`, `pass` (golpe em quem é
  alcançado), `press` `{strike, reach, freeze, fx, anim}` (contra a parede), `trail` `{every, fx (lista em rodízio), width, ticks, slow,
  ahead}`, `tip` `{ahead, plant_at, plant_fx, drag, strike_fx, land_fx}` (a arma no chão), `then` (skill que sai de graça no fim). Com
  `strike.power` 0 não há golpe na chegada.
- **`windup_strike`**: `shield` `{power, cut_fx, silence, riposte}` = o golpe é do escudo (pede um; corta o golpe armado; gasta as
  cargas). No `body`: `exact` (bate no fim da conjuração e a recuperação é a daqui, não a do pesado), `prep_fx` e `swing_fx`. `effect.roll`:
  o sorteio comum no lugar do garantido. **`gesture`** também tem `prep_fx`.
- **`strike`**: `heavy` (em vezes o pesado da arma, no lugar de `power`), `body` (corpo ou escudo: sem efeito nem crítico da arma);
  `controls[].lift` (blocos para o alto).
- **`passive.riposte`** (`Riposte`): `charge_power`, `max`, `ticks`, `flash` `{strike, fx}`, `marks` (uma lista de pontos por carga), `spend_fx` (um efeito, ou
  uma lista com um por número de cargas gastas).
- **`cost`**: `health_percent` (da vida máxima, cobrada no começo; sem vida, não sai) e `refund_on_kill`.
- **Animação de skill**: `from` (o tick em que começa a tocar) e `sweep` `{from, to, up, down}` (janela do rastro da arma, em ticks da
  animação, e até quantos graus ele sobe e desce; sem isto, −30° a +40° no ativo do golpe).
- **Ponto do corpo** `{fx, bone, at, early}` (`BoneFx`), nas listas `attach`, `drag`, `prep_fx`, `swing_fx` e `marks`: `player:main`/`off` (o
  rastro), `blade`/`blade_off` (do punho à ponta), `edge`/`edge_off` (o gume), `arm`/`arm_off`, `shield`, `rivet_N`, `head`, `body`.
  `early`: solta o laço tantos ticks antes do fim. O gume de cada arma: `assets/oldstories/weapon_points/<item ou família>.json`; os
  rebites: `shield_points/<item>.json`.
- **Camadas**: `particle.own_view: false` (some na primeira pessoa de quem carrega o efeito), `screen.own_only: true` (só na tela dele, em
  qualquer câmera), `blade.line` e `blade.grow` (uma tira parada no fio, no lugar do rastro).
- **Efeito preso** (campos do efeito, não da camada): `turn: true` = a frente gira com o corpo de quem ele segue (padrão: a de quando
  nasceu); `bone_at` = a origem a esta fração do pivô à ponta do osso (a camada `blade` não muda). Na malha, `lean` `[x, z]`.
- **`own_scale`** (partícula e `blade` com `line`): na primeira pessoa de quem carrega o efeito, o tamanho vezes isto; na lâmina, a largura e
  o que passa da ponta.
- **Fio na primeira pessoa:** a mão é desenhada depois do mundo e com campo de visão próprio (70), então a `blade` com `line` de quem
  segura a arma é desenhada junto do item (`WeaponPoints.draw`), e os outros pontos da mão são levados ao lugar do mundo que cai no mesmo
  ponto da tela (`MeleeHandFrames`). Conferir sempre com o campo de visão do jogo longe de 70.
- **`state` com cura** (`hungry_blade`): `proc_fx` voa do mob à lâmina que acertou e a persegue (`FxNet.playToBone`); `beat_delay` ticks
  depois, `land_fx` toca nessa lâmina (`player:blade`) e `beat_fx` no braço dela (`player:arm`), este no máximo um por segundo.
- **Camada `hue_keep`** (`FxHueKeepLayer`, `FxPost`, `GameRendererMixin`, `assets/oldstories/shaders/`): tira as cores da tela, menos as
  de uma faixa de matiz, só para quem carrega o efeito, em qualquer câmera. `strength` 0..1 ao longo da camada (a entrada e a saída),
  `hue` `[de, até]` em graus (240 azul, 280 roxo, 300 magenta; pode cruzar o 360), `soft` (graus de queda fora da faixa), `min_sat`
  (saturação abaixo da qual a cor sai mesmo dentro dela). Pós-processamento próprio (`PostChain`), depois da mão e do efeito de câmera do
  jogo e antes da interface: o HUD e as camadas `screen` ficam com cor. Falhou ao carregar: uma linha no log, desligado até o F3+T. A
  prévia da forja mostra a mesma conta. Testar sozinho: `/osfx play <efeito>`.
- **Chefe**: atordoado, fica imune por `stun_returns.boss_immunity_ticks` (regras do corpo a corpo) contados do fim (`BossStun`).
  `boss_mobs` dá só essa imunidade; `unmovable_mobs` = também não é carregado, agarrado nem arrastado.
- **Marco de rank que só troca o visual** (`events.<id>.fx.*`) não aparece na dica da árvore e não pede nota.

**Forma `body` (2026-12-22):** partícula na pele da entidade seguida (`client/render/BodySkin.java`). O `GeoRpgMobRenderer`
sorteia 24 pontos por tick nas faces desenhadas, na pose do quadro; quem não é GeckoLib usa a caixa do corpo. Tamanho,
velocidade e `offset` da camada seguem o volume da hitbox (1 = jogador, de 0,45 a 1,6). `height` = só até essa fração da altura (lama: 0,4); `dir: away` sai pela
normal da pele. Usam: Queimando e Molhado. Prévia: `python -m forge.fx.v2.onbody`.

**Tinta de status nos mobs GeckoLib (2026-12-22):** `GeoStatusTintLayer`, porque a `StatusTintLayer` só entra em
`LivingEntityRenderer`. Mesma conta de altura; `below` 1 pinta o corpo todo, mesmo o que passa da hitbox.

**Pele suja (`tint.dirt`, 2026-12-22):** manchas da cor na fração `dirt` da pele, texel a texel, mais fortes embaixo
(`DirtTextures.java`; prévia: 5º número do `--tint` do `onbody`). É o Enlameado, que perdeu a partícula `muddy_body`.
Pele de jogador vinda da rede não dá para ler: recebe um véu liso da cor.
`film` (0 a 1, padrão 0,5; 2026-12-30) é o pó da mesma cor entre as manchas: com 0 ficam só elas, como no Sangrando (6º número do
`--tint`), e a pele que não dá para ler fica como está.

**Ícone solto (`"icon": true` no `status_fx`, 2026-12-30):** o desenho do efeito em cima da cabeça, sem moldura
(`StatusIconRenderer`). Só para o que o corpo não consegue contar: a Armadura rachada. Os outros não têm ícone em cima do mob.

### Lote do Mago — carga, blink, captura, No ar (2026-12-22; `javac` direto e codec passaram, aguardando teste no jogo)

Tudo opcional: skill que não usa os campos não muda. Exemplos: `art/forge/fx/skills/_mage_skills.py`.

- **`phases.cast.charge`** (`CastCharge`): conjuração de segurar. `ticks` da fase = até encher (a velocidade de conjuração encurta);
  `min_ticks`, `hold_ticks` (cheia, sai sozinha depois disto), `power`/`range`/`scale` = a fração do toque rápido, `fx_full` troca o
  efeito quando enche, `fx_ticks` = para quantos ticks o efeito da conjuração foi escrito. Paga ao soltar. Use `target.lock: release`.
- **`blink`** (`Blink`): `distance`, `through_mobs`, `fx_out`, `fx_path` (raio = blocos andados), `fx_in`. Vai para as teclas de andar.
- **`projectile`**: `status` e `status_full` (só na carga cheia), `fx_stick` (no mob em que para, no lugar do `fx_impact`) e `capture`
  (`Captures`): `ticks` (desde o contato), `level`, `rise_delay` e `rise_ticks` (a subida; 0 = `spell_rules`), `fx`, `fx_tremble`, `tremble_ticks`, `margin`, `burst`, `refused_status`, `recast`, `extra`,
  `extra_range`. Com `capture`, quem fere é só o `burst`.
- **`spawn_zone`** com `fan` (graus) e `fan_fx`: mais zonas na mesma skill, cada uma na sua direção e parando na própria parede;
  `hit_interval` longo = um acerto por mob. **`fx`** com `yaw` (lista de graus): toca uma vez por ângulo.
- **`transform_zone`** (com `every: 1`, antes do dano): a zona troca de visual quando há alguém com `status` nela ou quando encosta numa
  zona viva de `skills`; levanta a marca `mark` e roda `then`, uma vez por conjuração.
- **`"if": "marca"` / `"!marca"`** em qualquer evento. A skill de reação nasce com o porte do alvo como marca (`large`).
- **`damage.react: false`** não dispara reação; **`status.hit_interval`**; forma **`subject`** = quem levou a reação.
- **`slam`**: `delay`, `speed`, `stun`. Crava no chão. **`reaction.priority`**: a maior primeiro; todas olham o estado de antes do golpe.
- **`shield`**: `fx_stages` `[{below, fx}]` pela fração que resta, `break_mana`; `fx_hit` vira para o atacante.
- **Passivas** (`CharacterStats`): `mana_calm_ticks`, `mana_calm_bonus` (%), `cast_forgive`.
- **No ar** (`Airborne`): altura, tempos e porte em `spell_rules/default.json`; retornos decrescentes de `stun_returns`. **Rachado**
  (`cracked`): amplifier n = −(n + 1)% das duas defesas. Pele: `tint.cracks` (largura da linha) em `status_fx`.
- **Árvore**: `skill.oldstories.value.<skill>.<campo>` dá nome próprio a um valor; `-` o esconde.
- Golpe que vem até 10 ticks depois de outro precisa de tipo de dano em `bypasses_cooldown` (Esmagar e o estouro usam `vortex`).

## Linha de Ley e Enxame Rúnico: peças novas (2026-12-25)

Compila com `javac` direto e os JSONs passam no codec; sem teste no jogo. Protocolo de rede 26: cliente e servidor da mesma versão.

- **Camada `sheet`** (`FxSheetLayer`): folha ao longo de um caminho, virada para a câmera. O caminho são os `sources` do pacote (até 32 pontos) ou, num
  efeito local, o que o cliente dá a cada quadro (`FxClient.Held.path`). No jogo só existe `plane: "face"`; os outros planos dão erro ao carregar.
- **`lift` na partícula:** altura em blocos que não cresce com o raio.
- **`phases.cast.fixed_time`:** a velocidade de conjuração não encurta. **`phases.cast.free_walk`:** conjura sem a lentidão.
- **Evento `draw_line`** (`LeyLine`): tick 0 da fase `active`, com `every: 1`. `range`, `length`, `margin`, `mark`, `tap_under`, `tap_length`, `jump`,
  `depth_min`, `depth_max`, `cut`, `wait`, `amount`, `element`, `status`, `echo` {`delay`, `power`, `fx`} e os efeitos `fx_mark`, `fx_pen`, `fx_draw`,
  `fx_lock`, `fx_cut`, `fx_hit`. A fase `active` precisa de `wait` + o segundo corte + 2 ticks.
- **Evento `swarm`** (`Swarm`): `count`, `amount`, `range`, `cone`, `open`, `gap`, `speed`, `speed_ticks`, `turn`, `fan`, `element`, `damage_type`,
  `retarget`, `master` {`power`, `fx`, `fx_hit`}, `fx`, `fx_go`, `fx_hit`. O intervalo entre setas é `gap`: `every` é da linha do tempo e repetiria o evento.

## Golpes da sombra, 2ª versão: peças novas (2026-12-25)

Compila; instalado; sem teste no jogo. Exemplos em `art/forge/fx/skills/shade_blows.py` e `_ink.py`. O pacote de rede (`FxPlayPayload`) ganhou o alvo:
cliente e servidor da mesma versão.

- **Corda entre dois corpos:** `mesh(tether=True)` com `"tether": true` no cue de osso. Vai do osso ao peito do alvo e segue os dois a cada quadro.
  `sag` (barriga), `splay` (espalha a chegada), `snap` (distância em que arrebenta). Serve para dizer **quem** é o alvo, que o chão não diz.
- **Silhueta acesa:** `mesh(rim={color, strength, power})` e `soft`. Malha escura e lisa sem isso lê como recorte de papel.
- **Malha some perto da câmera**, para nada tapar a primeira pessoa inteira.
- **Aviso de fora da vista:** `screen(from_side=True)`: entra pela beirada do lado em que a origem está e some quando ela aparece na tela.
- **Braço de tinta** (`_ink.tendril`, `crown`): o que sai do chão nas coisas da Mácula. Tubo curvo que nasce, vira e volta. Não usar cone.
- **Cena:** `python -m forge.fx.v2.cena ... --virar 120` vira a câmera, para ver o aviso de fora da vista.

**Escolha do aviso** (parecer do usuário): golpe que varre o chão avisa no chão; golpe que vem do corpo avisa no corpo (deformação) e no alvo (corda); os dois
avisam na beirada da tela quando quem ataca está fora da vista.

## Golpes do Campeão, 2ª versão: peças novas (2026-12-26)

Compila; instalado; sem teste no jogo. Exemplos: `champion_rift.py`, `champion_wind.py`, `champion_steel.py`, `champion_quake.py`.

- **Malha achatada e girada:** `mesh(squash=(a, b), roll=...)`. Um cilindro com `profile` e `squash` é uma lâmina com corpo: de frente é larga, de lado é
  fina, e nunca vira papel.
- **Efeito de linha inteira:** o golpe em linha pode tocar **um** efeito com as pontas da linha como origem (`sources`), em vez de um por bloco. Corda e
  decalque vão de ponta a ponta no mesmo quadro.
- **Rastro de lâmina:** `blade(smooth=True)` arredonda a borda em giro rápido; `arc=True` faz a textura correr no comprimento do arco (a lua já aparece no
  quadro do impacto); `edge=<blocos>` desenha só o caminho da ponta, virado para a câmera: o corte que vem reto em você não some. Grave **só os ticks do
  golpe** (do impacto menos 2 até mais 1): o rastro da volta da espada faz quina.
- **Fita presa em osso:** `ribbon(smooth=True)`, pelo mesmo motivo.
- **Some perto da câmera:** `mesh(clear=(some, inteiro))`, em blocos até a origem do efeito. Todo `hit_fx` usa: o que marca o corpo da vítima não pode
  tapar a vista dela. Ela recebe uma camada `screen` (com `vignette=1.0`, senão a textura não é usada).
- **Talho com volume:** `_ink.split`. Substitui a figura chapada `rite_slit`, que foi apagada.
- **Faísca com direção:** `champion_steel._needles` (agulhas com volume que saltam do ponto do choque). Substitui a estrela de pixels, que de frente lia
  como adesivo.
- **Momento `aparar`** na cena: `python -m forge.fx.v2.cena <mob> aparar <skill>` mostra a guarda, o choque e a resposta.
- **Quadro borrado:** é do mob, não do efeito: `smear()` em `art/forge/mobs/fallen_champion.py` (a lâmina engorda, o corpo estica no passo e na queda).
- **Ver o que ainda não está instalado:** `FORJA_NOVOS=modulo1,modulo2 python -m forge.fx.v2.cena ...`. Sem isso a cena mostra o efeito velho.
