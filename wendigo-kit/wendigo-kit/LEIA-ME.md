# Wendigo: kit de modelo procedural para Minecraft (NeoForge 26.3)

Um mob Wendigo completo, com modelo detalhado, textura, animações e comportamento. Inclui também **as ferramentas
que geram tudo isso**, para você modificar o Wendigo ou criar outros mobs no mesmo nível de detalhe.

Nada aqui foi feito à mão em Blockbench. Geometria, textura e animações saem de um único script Python
(`tools/wendigo/gen.py`), que também renderiza prévias em PNG e GIF das mesmas animações que vão para o jogo.

Para ver o resultado antes de qualquer coisa, abra a pasta [`previews/`](previews/).

| Prévia | O que mostra |
|---|---|
| `three_quarter.png`, `side.png`, `front.png`, `head.png` | modelo parado |
| `anim_idle.gif` | respiração ofegante, espasmos de cabeça, estalo de mandíbula, dedos tamborilando |
| `anim_walk.gif` | andar à espreita |
| `anim_run.gif`, `anim_run_side.gif` | corrida de quatro (galope) |
| `anim_bite.gif` | mordida: empina, dá o bote, fecha e sacode a cabeça para rasgar |
| `anim_swipe.gif`, `anim_swipe_side.gif` | patada de corpo inteiro: passo, giro de quadril, pés plantados |
| `anim_scream.gif`, `anim_scream_front.gif` | grito para o céu com as costelas se abrindo e as mãos se contorcendo |
| `texture_x3.png` | a textura ampliada 3× |

---

## O que tem no kit

```
tools/
  modelgen/            ferramentas genéricas (servem para qualquer mob)
    modelgen.py          empacotamento de UV e emissão do Java da malha
    detail.py            construtor de modelo, pintura 3D, ruído, keyframes, IK, emissão das animações
    zrender.py           renderizador de prévias (z-buffer, iluminação, transparência, brilho, GIF)
  wendigo/
    gen.py               O WENDIGO: geometria + textura + animações (fonte única de tudo)
    frames.py            inspeção rápida: folha de quadros de uma animação e contato dos pés no chão
src/main/java/com/lontrus/fantasy/      código Java (gerado + escrito à mão)
  client/model/WendigoMesh.java           GERADO: geometria e UVs
  client/model/WendigoAnimations.java     GERADO: animações (AnimationDefinition do vanilla)
  client/model/WendigoModel.java          combina as animações por peso e faz a cabeça seguir o olhar
  client/model/WendigoRenderState.java
  client/WendigoRenderer.java             escala 1/2 + camada de brilho dos olhos
  entity/WendigoEntity.java               IA, ataques, grito, sons, spawn
src/main/resources/                       texturas, ovo gerador, loot, spawn natural
previews/                                 imagens e GIFs
GUIA_PARA_O_CLAUDE.md                     o método completo (entregue para o Claude)
```

O modelo tem 83 peças e 194 caixas. A textura tem 256×256, com **2 texels por pixel do Minecraft** (o dobro do
normal). Ele tem cerca de 2,6 blocos de altura no corpo e quase 4 blocos contando as galhadas.

## Requisitos

- **Para gerar e ver prévias**: Python 3.10+ com `pip install pillow numpy`.
- **Para usar no jogo**: um mod NeoForge para **Minecraft 26.3**. Em outras versões a parte Python funciona igual;
  o Java precisa de ajustes de API (veja o guia).

## Ver e regenerar

Rode a partir da raiz do kit (ou do seu mod):

```bash
python tools/wendigo/gen.py                                   # regenera Java + texturas em src/
python tools/wendigo/gen.py --preview previews                # + todas as prévias (~3 min)
python tools/wendigo/gen.py --preview previews --only stills  # só imagens paradas (rápido)
python tools/wendigo/gen.py --preview previews --only anims --clips scream,swipe   # só alguns GIFs
python tools/wendigo/frames.py SWIPE_RIGHT --yaw -60 --out patada.png   # folha de 8 quadros
python tools/wendigo/frames.py BITE --feet                    # confere se os pés deslizam ou afundam
```

`WendigoMesh.java`, `WendigoAnimations.java` e as texturas são **gerados**: não edite à mão. Edite o `gen.py`
e rode de novo.

## Instalar no seu mod

1. Copie `tools/` e `src/` para a raiz do seu mod.
2. **Troque o pacote e o modid.** O código usa o pacote `com.lontrus.fantasy`, o modid `lontrusfantasy` e o
   helper `LontrusFantasy.id(path)` (que é só `Identifier.fromNamespaceAndPath(MODID, path)`). Troque pelos do seu
   mod nos `.java`, nas pastas de `assets/` e `data/` e no `gen.py` (procure por `lontrusfantasy` e
   `com.lontrus.fantasy`).
3. Registre tudo. Os trechos estão abaixo, e cada mod organiza isso num lugar diferente.

**Entidade** (no seu `DeferredRegister.Entities`):

```java
public static final Supplier<EntityType<WendigoEntity>> WENDIGO = ENTITIES.registerEntityType(
        "wendigo", WendigoEntity::new, MobCategory.MONSTER,
        b -> b.sized(1.1F, 2.6F).eyeHeight(2.25F).clientTrackingRange(10));
```

**Atributos e spawn** (eventos do mod bus):

```java
// EntityAttributeCreationEvent
event.put(ModEntities.WENDIGO.get(), WendigoEntity.createAttributes().build());

// RegisterSpawnPlacementsEvent
event.register(ModEntities.WENDIGO.get(), SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
        WendigoEntity::checkSpawnRules, RegisterSpawnPlacementsEvent.Operation.REPLACE);
```

**Cliente** (apenas no lado do cliente):

```java
// EntityRenderersEvent.RegisterRenderers
e.registerEntityRenderer(ModEntities.WENDIGO.get(), WendigoRenderer::new);

// EntityRenderersEvent.RegisterLayerDefinitions
e.registerLayerDefinition(WendigoModel.LAYER, WendigoMesh::createBodyLayer);
```

**Ovo gerador** (no seu `DeferredRegister.Items`, e coloque na aba `CreativeModeTabs.SPAWN_EGGS`):

```java
public static final DeferredItem<SpawnEggItem> WENDIGO_SPAWN_EGG = ITEMS.registerItem("wendigo_spawn_egg",
        SpawnEggItem::new, p -> p.spawnEgg(ModEntities.WENDIGO.get()));
```

**Traduções** (adicione ao seu `lang/en_us.json` e `lang/pt_br.json`):

```json
"entity.lontrusfantasy.wendigo": "Wendigo",
"item.lontrusfantasy.wendigo_spawn_egg": "Ovo Gerador de Wendigo"
```

## Como o Wendigo se comporta

- **Vida e força**: 90 de vida, 9 de dano, 4 de armadura, resistência a empurrão de 0,6. Persegue alvos a até 40 blocos.
- **Alvos**: caça jogadores e aldeões e revida quando é atacado.
- **Grito**: ao avistar uma presa nova, para e grita para o céu com o peito aberto. Jogadores a até 12 blocos
  ficam com Lentidão II por 3 s e Escuridão por 5 s. Tem recarga de 30 s.
- **Corrida**: anda ereto e à espreita; se a presa está a mais de 6 blocos, cai de quatro e corre 60% mais rápido.
- **Mordida** (45% das vezes): causa Fome II por 10 s e cura o Wendigo em 1,5 coração.
- **Patada** (direita ou esquerda): empurra o alvo para longe.
- **Momento do dano**: entra no quadro em que o golpe acerta na animação, não quando ela começa.
- **Spawn natural**: raro, à noite, na superfície de biomas nevados (`#c:is_snowy`).
- **Loot**: ossos, carne podre e couro.

Ajustes rápidos ficam em `WendigoEntity.java` (atributos, raio do grito, distância da corrida) e em
`WendigoModel.java` (`WALK_SPEED` e `RUN_SPEED`, se as passadas parecerem patinar em relação ao chão).

## Criar outro mob

Peça ao seu Claude para ler o [`GUIA_PARA_O_CLAUDE.md`](GUIA_PARA_O_CLAUDE.md) e usar o `tools/wendigo/gen.py`
como exemplo. As ferramentas em `tools/modelgen/` não têm nada específico do Wendigo.
