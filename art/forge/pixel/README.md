# Forja de pixel: itens e ícones em código

> Parte da tarefa 2 do [`docs/PIPELINE_ARTE.md`](../../../docs/PIPELINE_ARTE.md). Mesmo padrão da forja de mobs:
> gerador, QA numérico e prévia offline. Especificação, histórico e desvios: [`docs/FORJA_ITENS_V3.md`](../../../docs/FORJA_ITENS_V3.md)
> (seção "Feito"). Para **criar** uma peça nova do começo ao fim (entrevista, ficha, forma, pintura, instalação), use a
> skill `/forja-item` (`.claude/skills/forja-item/`); este README é a referência da API.

Item novo usa o modo **V3** (32×32, cor livre). O motor de rampa 16×16 de antes continua no fim deste arquivo, só para os
sprites que ainda não foram refeitos; as fontes 16×16 substituídas estão em `items/_legacy/` (não entram no build).

**Aprovados no jogo:** `potion_life` (anima só andando), `travel_bread`. A `guild_sword` NÃO é referência de qualidade (usuário, 2026-12-21). Os cajados do
Véu saíram do jogo em 2026-12-31; os novos são `gnarled_staff` (tier 1) e `scorched_staff` (tier 2). Lote D (`skill_tremor`, `skill_arcane_bolt`, `effect_wet`) aguarda o
veredito.

```
cd art
python -m forge.pixel silhouettes <nome>   # out/pixel/<nome>_silhouettes.png: cada opção em preto, 1x e 3x, claro, escuro e slot
python -m forge.pixel build              # todos
python -m forge.pixel build guild_sword  # um só: PNG, grade + legenda (.txt), cartão e QA (o held3d também gera o 3D)
python -m forge.pixel 3d <nome>          # só o 3D de um held3d
python -m forge.pixel install            # build + copia PNG e modelo para src/main/resources
python -m forge.pixel install guild_sword gnarled_staff   # só esses (o oldstories_items.json sai sempre completo)
```

## Sprite V3: cor livre, contorno seletivo e materiais

Exemplos: `items/gnarled_staff.py`, `items/scorched_staff.py`, `items/potion_life.py`, `items/travel_bread.py`.

```python
from forge.pixel.core import Sprite, Canvas

META = dict(name="Espada da Guilda", name_en="Guild Sword", kind="held3d", out="item/guild_sword.png",
            focus=(11, 20), silhouette="reta", compare=["iron_sword", "stone_sword"])

def silhouettes():                       # 2 a 4 opções de forma, só máscara
    c = Canvas(32)
    return {"reta": ..., "larga": ..., "fina": ...}

def build():
    s = Sprite("guild_sword", size=32, color="free", focus=META["focus"])   # max_colors=24, hue_shift=(-12, 8)
    s.silhouette = silhouettes()[META["silhouette"]]                        # o QA compara a forma pintada
    s.ramp("couro", "terra", chroma=0.9)                                    # rampa derivada (OKLab)
    s.ramp("raiz", ["a", "b", "c", "d", "e"])                               # lista de chaves: sem a Tinta no começo
    ferro = [(36, 40, 54), (62, 68, 86), (100, 108, 126), (150, 158, 172), (205, 210, 218), (240, 242, 245)]
    s.part("blade", s.c.taper(base, tip, 2.4, 0), ferro, material="metal", band=0.42, axis=(0.707, -0.707))
    s.part("grip", grip, "couro", material="leather", period=2.2)
    s.part("gem", gem, cristal, material="crystal", glow=True, facets=[...], shine=((240, 255, 250), 2, (24, 5)))
    return s
```

- **Rampa** de uma parte: nome de rampa da casa (`"ferro"`, começa na Tinta), rampa derivada do sprite (`s.ramp`), lista de
  chaves (sem Tinta) ou lista explícita de RGB (do escuro para o claro). Todas viram cor **contínua** em OKLab. Em item,
  prefira lista de chaves ou RGB: a rampa da casa começa na Tinta e dá sombra quase preta.
- **Deslocamento de matiz** (`hue_shift=(sombra, luz)`, padrão `(-12, 8)`): a sombra gira rumo ao azul e perde croma, a luz
  gira rumo ao laranja e ganha um pouco. O giro é com sinal por cor (girar −12° um laranja levaria ao magenta).
- **Materiais** (`material=`, em `art/forge/materials.py`, compartilhado com blocos e 3D): `plain`, `metal`, `metal_worn`,
  `gold`/`brass`, `wood`, `leather`, `cloth`, `glass`, `liquid`, `crystal`, `crust`, `bone`, `stone`, `fur` (mais os de
  bloco: `bark`, `end_grain`, `painted`, `plaster`, `glass_block`, `metal_forged`). Parâmetros extras de `s.part` vão para
  o material (`band=`, `period=`, `knots=`, `pores=`, `pulse=`...); todos aceitam `wear=` e `tint=(cor, quanto)`.
  O material recebe o campo de superfície da parte: normal (do perfil `round`/`bevel`/`flat`, de `facets` ou `normal`),
  distância à borda, `u` ao longo do eixo (`axis=` ou o eixo principal da máscara) e `v` através dele (+1 do lado da luz).
- **`part.mark(máscara, n)`**: n > 0 clareia, n < 0 escurece (12% de L por passo); `part.mark(máscara, (r, g, b))` ou chave
  da paleta fixa a cor. **`shine=(cor, n, perto_de)`** e **`s.touch(máscara, (r, g, b))`** também fixam a cor.
- **Contorno seletivo** (padrão em cor livre): a cor do texel de dentro, escurecida (L × 0,48, croma × 0,8, matiz para o
  frio); do lado da luz (cima-esquerda) L × 0,65, ou sem contorno com `selective_lit="open"`. `outer="ink"` numa parte
  devolve a Tinta só para ela; `outline="ink"` ou `False` no sprite.
- **Fim**: quantização para `max_colors` (padrão 24) por mediana em OKLab, sem dithering; cada caixa vira a cor pintada mais
  próxima da média dela (nunca uma cor que ninguém pintou). Brilho, `shine`, `touch` e marcas de cor fixa não entram na
  quantização. Depois, limpeza de órfãos por distância em OKLab.
- **`Canvas.taper(p0, p1, r0, r1)`**: segmento que afina (lâmina, haste, chifre); `r1=0` dá ponta.
- **Ponto focal** (`META["focus"]`): onde o contraste deve cair de fato. Num item simples costuma ser o encontro das partes
  (a guarda da espada), não a ponta.

### Tipos e tamanhos (`META["kind"]`)

| kind | tamanho | o que é |
|---|---|---|
| `item` | 32×32 | item plano (comida, poção, material) |
| `handheld` | 32×32 | ferramenta/arma plana, na diagonal, cabo embaixo à esquerda |
| `held3d` | 32×32 | ícone 2D no inventário + modelo 3D de elementos na mão (`model3d()`) |
| `armor` | 32×32 | ícone 2D + armadura 3D no corpo (`worn()`, `META["slot"]`); ver "Armadura no corpo" |
| `skill` | 32×32 | ícone de skill: conteúdo + moldura de uma família de `frames/` |
| `effect` | 36×36 | ícone de efeito (`mob_effect`); não é item |
| `particle` | 16×16 | folha de partícula animada (`flipbook=True`), exportada sem instalar |

Outros campos de `META`: `name` (pt-br), `name_en`, `out`, `focus`, `silhouette`, `compare` (itens vanilla para o cartão),
`stack` (padrão 64 em `item`, 1 nos outros), `class` (comportamento Java, ver "Do lado do jogo"), `icon_in`, `animate`,
`harvest`, `frame`.

## Armadura no corpo (`armor`)
`worn()` devolve o Model de `armor.suit(id, slot)`, e cada caixa vai na parte que ela segue: `m.put("rarm", "manga", (x0, x1), (y0, y1), (z0, z1), tinta)`.
Medidas do corpo, ossos e folgas no docstring de `armor.py`. O build gera `out/pixel/armor/<id>_card.png` (12 poses no jogador de referência) e
`_close.png`, e acusa faces no mesmo plano. O install grava `geo/armor/` e `textures/armor/`. Exemplo: `items/scout_vest.py`. Tintas e partes prontas
(couro, pano, lã, acolchoado, ferro; manga, perna, bota; o ícone da calça e do par de botas) em `items/_veste.py`. Peças com o mesmo `META["set"]` se veem juntas com
`python -m forge.pixel conjunto <nome>`. `desc` e `desc_en` vão para o lang no install. No jogo: `python -m forge lab foto armadura` e `conjuntos`.

## Item 3D na mão (`held3d`)

O arquivo do item define também `model3d()`, com o `Model` da forja de mobs (`k=2`, `color="free"`), alinhado ao +Y
(lâmina para cima, cajado em pé). As faces se pintam com `forge.elements.surface(material, rampa, ...)`: o mesmo material
e a mesma rampa do ícone (deixe as rampas como constantes do arquivo e use nos dois).

```python
from forge.core import Model
from forge.elements import crystal, surface

def model3d():
    m = Model("guild_sword", texture=64, k=2, color="free")
    m.ramp("couro", **COURO)
    m.bone("root")
    m.box("root", "blade", (-1, 0, -0.5), (1, 11, 0.5), surface("metal", FERRO, span=(0, 13.5), band=0.42))
    m.box("root", "grip", (-0.75, -5, -0.75), (0.75, -1, 0.75), surface("leather", "couro", period=2.2))
    crystal(m, "root", "gem", (0, 15.5, 0), 10, 3, surface("crystal", CRISTAL, glow=True), yaw45=True)
    return dict(model=m, hold="blade", grip=(0, -3, 0), display=None)   # display={perspectiva: {...}} ajusta
```

- **Escudo** (`hold="shield"`, desde 2026-12-22): autore em coordenadas do item, com a frente em +Z e a mão em (0, 0, -2),
  `grip=(0, 0, 0)`. A pose erguida é a variante 1 com `hold="shield_raised"` (`META["variants"] = dict(property=
  "minecraft:blocking", names=["rest", "raised"])`) e `META["class"] = "shield"` dá o item que levanta. Julgue por
  `python -m forge.pixel.shield_preview <id>`: o cartão comum só mostra a mão direita. Exemplo: `items/ford_shield.py`.
- `hold`: `blade` (pose da espada vanilla), `staff` (haste quase vertical), `held` (na palma). `grip`: o ponto da mão; sem
  `translation` na pose, `display_for` calcula a translação que leva a empunhadura à mão.
- Regras do formato (erro no QA): rotação de cada cubo, somada à dos ossos, num eixo só e em ±22,5 ou ±45; coordenadas
  de −16 a 32 depois de pôr a empunhadura no lugar. A inclinação do objeto inteiro vai no `display`, nunca nos cubos.
- `surface(..., span=(y0, y1))`: o `u` do material corre pela peça inteira (lâmina feita de vários cubos); `post=fn(ctx,
  campo, lab)` para toques finais (o sulco da espada); `glow=True` mais a tag `"glow"` no cubo para brilhar no jogo
  (`neoforge_data`, luz 15); a tag `"light:<n>"` dá luz parcial (0 a 15). Peças prontas: `crystal`, `stump`, `rock_base`,
  `nugget`.
- **Pose:** o ajuste fino fica no `display` do `model3d()` (ex.: `_cajado.POSE` põe `firstperson_righthand` em
  escala 0,42 porque o cajado tomava a tela, e o `gnarled_staff` em 0,35), nunca no JSON instalado. A 1ª pessoa do cartão é aproximada: confira no jogo.
- `python -m forge.pixel 3d <nome>` → `out/pixel/3d/<nome>.json`, `.png`, `_glowmask.png`, `_card.png` (slots, 3ª pessoa
  num jogador de referência com a espada de ferro vanilla, 1ª pessoa aproximada, chão, moldura, closes e silhuetas) e
  `.txt` (QA, com a diferença de cor média entre ícone e 3D renderizado).

## Animação, pulso e halo

- **Textura animada:** `META["animate"] = dict(frames=6, frametime=2, hold=50)` faz o `build(t)` (e o `model3d(t)`) ser
  chamado com `t = i/frames`. Os quadros do ícone são quantizados juntos (paleta única, nada pisca); a geometria do 3D não
  pode mudar entre quadros (erro). Sai `<id>_anim.png` + `.mcmeta` + `<id>_anim.gif` (e `3d/<id>_anim3d.gif`), que o
  `install` copia. `hold` deixa o quadro 0 parado N ticks; `order` dá a lista de quadros do `.mcmeta` à mão; `interpolate`
  só quando só a cor muda (líquido, pulso). QA de ciclo em `forge.sheets.cycle_qa` (emenda do último quadro, forma fora
  da silhueta, nada muda, ferve).
- **Só andando:** `animate["when"] = "moving"` (ex.: `potion_life`): a textura instalada fica parada e a folha animada vai
  para `<id>_moving.png`, trocada por override com o predicado `oldstories:moving` (registrado em `OldStoriesClient`; vale
  para qualquer entidade que segura o item). Líquido parado com o jogador parado: aprovado.
- **Pulso na textura** (o jeito padrão de um item mágico parecer vivo): `pulse=` no material `crystal`, a luz de dentro
  sobe e desce, no ícone e no 3D. Exemplo: `items/scorched_staff.py`.
- **Halo** (reservado para itens especiais; no futuro, o brilho de um encantamento): `model3d()` devolve
  `halo=dict(halos, color, ...)`; `elements.halo_model` gera cartões cruzados em volta da peça e `elements.halo_texture` a
  luz suave pulsante. O install monta um `neoforge:composite` (filho `body` + filho `halo` com `render_type:
  oldstories:glow`, aditivo). Aparece na mão e no chão, não no inventário. Nenhum item
  usa hoje; o exemplo está no git, `items/veil_staff.py` no commit 5ce9eba.
- O brilho que corre no cristal (`materials.glint_band`, `crystal(glint=)`) existe mas ficou sem uso: no jogo leu abrupto.
- **Variantes por propriedade** (`META["variants"] = dict(property="oldstories:stage", names=["bar", "drawn", ...])`):
  o `build(variant=i)` desenha cada uma; a 0 é o ícone e as outras viram `<id>_<nome>.png` (prévia lado a lado em
  `<id>_variants.png`). O install escreve `textures/item/<id>_<nome>.png`, `models/item/<id>_<nome>.json` e os
  `overrides` no modelo do item (predicado = índice da variante). A propriedade é registrada no Java
  (`ItemProperties`); sem ela o item mostra a variante 0. Em `item`/`handheld`, sem `animate.when`. Exemplo:
  `items/workpiece.py` (estágios e trincas da peça em obra, 12 variantes numa propriedade só).
  **Em `held3d`** (desde 2026-11-29): `build(variant=i)` e `model3d(variant=i)`; o build gera um 3D por variante
  (`out/pixel/3d/<id>_<nome>`) e o install escreve, para cada uma, o modelo 3D, o ícone e um `separate_transforms`
  próprio, com os `overrides` no modelo de fora. Sem animação nas variantes. Exemplo: `items/smith_tongs.py`
  (vazia, peça fria, peça quente). Confirmar no jogo que o `separate_transforms` respeita os `overrides`.
- **Partícula:** `kind="particle"` + `flipbook=True` exporta uma folha em `out/pixel/particles/<id>/` (layout de
  `assets/oldstories/`), sem instalar. Projétil de skill **não** é item: o visual dele é da forja de efeitos.

## Ícones de skill e de efeito

Ícone de skill = **conteúdo** (o arquivo em `items/`, pintado como um item comum dentro da janela da moldura) +
**moldura** em camadas separadas, de uma família em `frames/<família>.py` (`META["frame"] = "arcano"`; nome livre,
crie famílias novas à vontade). A família define `META["window"]` e `build()` → `dict(back=Sprite|None,
ring=Sprite)`; `frames.side_facets(c)` chanfra um aro fino. O modelo instalado é `item/generated` com `layer0` placa,
`layer1` conteúdo e `layer2` aro (família sem placa: duas camadas). O build avisa conteúdo sob o aro ou fora da janela e
grava `<id>_composed.png` e o cartão (com as outras skills instaladas ao lado). Moldura editada chega a todas as skills
dela no próximo install. Efeito: `kind="effect"`, 36×36, cartão com a caixa do HUD ao lado de efeitos vanilla.
Vários ícones lado a lado, grandes e no tamanho da barra: `python -m forge.pixel.bar_preview <saida.png> <id> ...`.
Exemplos: `items/skill_tremor.py` (terra), `items/skill_arcane_bolt.py` (arcano), `items/effect_wet.py`; famílias em
`frames/arcano.py` (mago), `frames/terra.py` e `frames/ferro.py` (Guerreiro: ferro escuro, rebites, couro cor de sangue seco), `frames/fogo.py` (ferro queimado com brasa) (prévia em `out/pixel/frames/<família>_card.png`).

## QA e cartão

**QA** (avisos, salvo indicado): tamanho pelo `kind` (erro), cor encostada na borda (erro), número de cores fora de 12–40,
contorno aberto, leitura a 1× (diagonal ≥ 55% em arma; ≥ 45% do quadrado envolvente em item), **ponto focal** (o maior
contraste local, somado numa janela 3×3, a até 5 px de `META["focus"]`) e forma pintada contra a silhueta escolhida
(IoU ≥ 0,80). Guardrails enxutos: erro só para o que o agente não enxerga; aviso aceito vai escrito no relatório.

**Cartão:** zoom em fundo claro (com o anel do foco) e escuro, silhueta a 1× e 3×, extrusão 3D, e o ícone em slots de
inventário a GUI 2×, 3× e 4× e na barra escura, **ao lado dos itens vanilla** de `META["compare"]` (lidos do jar de
recursos do jogo em `build/moddev/artifacts/`, só para a prévia) e do PNG instalado hoje. A GUI 3× mostra as colunas
desiguais que o jogo faz com 32×32 nessa escala.

**Fidelidade da prévia:** a GUI é exata (o jogo desenha `item/generated` plano, cores sem alteração, 1 texel = `gui_scale`
pixels). O 3D na mão usa as cadeias de transformação copiadas do jogo, mas a 1ª pessoa é aproximada (FOV e proporção de
tela).

Saída em `art/forge/out/pixel/` (fora do git): `<nome>.png`, `<nome>.txt` (grade), `<nome>_card.png`, `3d/`, `frames/`,
`particles/`, `sheet.png`, `overview.png` (todos em slots e na barra escura) e `qa.txt`.

## Do lado do jogo

- O id do item é o nome do arquivo em `items/`. O `install` regenera `src/main/resources/oldstories_items.json` com
  **todos** os itens (`id`, `stack`, `kind` e, se houver, `class`) e o ícone da aba criativa (`TAB_ICON` em
  `__main__.py`); `registry/ModItems.java` registra exatamente o que estiver nele: item novo não mexe no Java.
- `META["class"]` pede uma classe Java com comportamento (o `switch` de `ModItems.create`; hoje `harvest_tool`, `smith_sketch` e `shield`). Classe
  desconhecida vira item comum com aviso no log.
- **Ferramenta de coleta:** `META["harvest"] = dict(tool="pickaxe", tier=1)` (+ `class="harvest_tool"`, ex.:
  `harvest_pick`): o install escreve as tags `harvest_tools/<tool>`, `harvest_tools` e `harvest_tier/<n>`.
- `held3d`: ícone em `textures/item/<id>.png`, 3D em `models/item/3d/<id>.json` + `textures/item/3d/<id>.png` e
  `models/item/<id>.json` com `neoforge:separate_transforms` (ícone 2D nas perspectivas de `META["icon_in"]`, padrão
  `("gui", "fixed")`; 3D no resto; `gui_light: "front"`). Antes de copiar, o 3D passa de novo pelo `elements.check`:
  com erro, nada do item é instalado.
- `skill`: conteúdo em `textures/item/<id>.png`, moldura em `textures/item/skill_frame/<família>_back|ring.png`. Ícones de
  skill ainda são registrados como itens (provisório), porque a barra de skills desenha o ícone com `renderItem`.
- `effect`: vai para onde o `META["out"]` aponta (`mob_effect/wet.png` → `textures/mob_effect/wet.png`); não entra no
  `oldstories_items.json`.
- Lang: o install junta `item.oldstories.<id>` a partir de `name`/`name_en` (skill ganha o prefixo "Ícone: "/"Icon: ").
- Texturas de item ficam em `textures/item/`, porque só essa pasta entra no atlas de itens do jogo.
- **Repintura de id instalado:** copie o PNG instalado para `out/pixel/_installed_before_v3/` antes do install (a skill
  faz isso); nunca apague item antigo sem perguntar.

## Legado: motor de rampa (16×16, antes da V3)

Os sprites que ainda não foram refeitos (ícones de skill sem moldura, `veil_crystal_ore`) usam o modo `"ramp"`, que sai
idêntico byte a byte. Cada parte tem forma, rampa da paleta e modelo de luz, e o motor:

1. ilumina cada parte com uma luz fixa vinda de cima à esquerda (normal a partir da distância até a borda, de facetas ou
   de uma normal fixa);
2. quantiza a luz na rampa (do escuro para o claro);
3. limpa pixels órfãos;
4. aplica sombra projetada de 1 px entre partes e separação (`sep="dark"` ou `"ink"`);
5. desenha o contorno externo em Tinta.

Todo pixel sai como uma chave da paleta, então a trava de paleta vem da construção, não de uma checagem. Tamanhos do modo
antigo: `item` e `handheld` 16×16, `skill` 16×16 com moldura pintada junto, `effect` 18×18.

### Coordenadas (valem nos dois modos)
Índices de pixel: x para a direita, y para baixo, e o centro do pixel (x, y) fica em (x, y). Assim,
`capsule((2, 13), (13, 2), 0.5)` é exatamente a diagonal de 1 px. Use raio 0.75 para uma faixa diagonal de 3 px, ou um
eixo deslocado meio pixel (`x + y = 16.5`) para 2 px.

### Peças (valem nos dois modos)
- **Formas** (`s.c`): `capsule`, `path`, `ellipse`, `rect` (inclusivo), `poly`, `halfplane` (lado esquerdo da reta
  orientada, com y para baixo), `stencil` (máscara em ASCII), `taper`, `at`. Combinam com `| & - ~` e `shift`.
- **`s.part(nome, forma, rampa, ...)`**:
  - `profile`: `round`, `bevel` ou `flat`; `depth` controla o relevo.
  - `facets=[(máscara, normal)]`: faces planas (cristais, rocha); funcionam melhor que relevo automático.
  - `normal=`: uma normal só para a parte inteira.
  - `clip=`: a parte é sombreada pela forma inteira, mas só aparece no recorte (ex.: o líquido da poção).
  - `shine=(chave, n, perto_de)`: n pixels de brilho especular.
  - `levels=`: limiares da quantização (modo rampa).
  - `sep`, `cast`: separação e sombra projetada sobre as partes de baixo.
  - `outer`: cor do contorno externo, `"ink"` ou `"self"`.
- **`part.mark(máscara, ±n | "chave")`**: detalhes como sulco, nós da madeira, cortes do pão ou menisco.
- **`s.touch(máscara, chave)` / `s.touch_grid(...)`**: retoque final à mão (reflexos), aplicado por último.

### QA do modo antigo
Paleta, tamanho, contorno fechado, cor encostada na borda, contorno grosso (bloco 2x2 de Tinta), pixels órfãos, silhueta
pequena, número de cores e, em itens `handheld`, se a empunhadura está no canto inferior esquerdo.
