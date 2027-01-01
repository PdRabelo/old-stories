# Forja de itens e blocos V3: cor livre, 3D na mão e pontos de coleta

> Especificação para um agente implementador. Escrita em 2026-11-25, depois de uma sessão de
> brainstorming com o usuário. Leia inteira antes de mexer em código; as decisões da seção 1 não se
> rediscutem, se reportam.
>
> Leitura prévia obrigatória: [`art/forge/README.md`](../art/forge/README.md) (forja de mobs V3: é a
> referência de qualidade e de onde vem o pintor), [`art/forge/pixel/README.md`](../art/forge/pixel/README.md),
> [`art/forge/block/README.md`](../art/forge/block/README.md), [`docs/FORJA_MOBS_V3.md`](FORJA_MOBS_V3.md)
> (o formato de especificação que deu certo) e [`docs/PIPELINE_ARTE.md`](PIPELINE_ARTE.md) (regras do projeto).

### Como usar este documento (para o agente implementador)

- Siga a ordem da seção 11. Cada passo tem um critério de "pronto"; não pule para o seguinte sem cumpri-lo.
- Uma sessão por passo grande (pixel V3, exportador de elementos, pontos de coleta, blocos V3), como
  recomenda a lição de custo do `PIPELINE_ARTE.md`. Ao fim de cada sessão, registrar o feito na seção
  "Feito" no fim deste arquivo (criar quando o primeiro passo terminar), com desvios e o porquê, como em
  `FORJA_MOBS_V3.md`.
- **Fonte de verdade técnica:** os fontes decompilados do Minecraft e do NeoForge estão em
  `~/.gradle/caches/neoformruntime/intermediate_results/sourcesWithNeoForge_*_output.zip`, e os assets do
  jogo em `build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar`. Tudo o que este
  documento chama de "conferido" saiu de lá; o que não foi conferido está marcado **verificar no jogo**.
  Antes de decidir algo de formato, abra o código e confira.
- Divergiu da especificação porque o código do jogo não permite? Escolha a alternativa mais próxima,
  registre o desvio e avise o usuário no relatório. Divergiu por gosto? Não divirja: pergunte.
- Os textos do jogo e da documentação são em pt-br primeiro; nomes de código e de arquivos em inglês, como
  o resto do projeto.

## 0. Contexto: por que os itens e blocos ficaram feios

A forja de mobs saltou de qualidade na V3 (compare `wendigo` → `wendigo_a2` → `wendigo_a3_v3`): meio
pixel (`k=2`), cor livre em OKLab, ponto focal, silhueta conferida e prévias que mostram o que importa. As
forjas de pixel e de blocos nunca receberam isso. O diagnóstico, conferido nos 23 sprites instalados:

| Sintoma | Causa no motor |
|---|---|
| Sombreado em faixas chapadas, "jogo de celular 8-bit" | `forge/pixel` e `forge/block` travam todo pixel numa chave da paleta, com rampas de 3 ou 4 tons (`"hijk"`), e quantizam a luz em degraus |
| Não parece Minecraft | contorno externo em Tinta (quase preto) em tudo; item vanilla usa contorno da própria cor, escurecida |
| Espada genérica, cajado que parece lança | formas feitas de primitivas (`capsule`, `ellipse`) sem etapa de silhueta nem ponto focal |
| Tijolo e tábua de papelão | `Tile.patches` dá 2 ou 3 tons por peça e um bisel de 1 px; vanilla e mods de construção usam de 6 a 10 tons com aglomerados |
| Cristal 2D no chão, como muda | `kind="cluster"` gera `parent: minecraft:block/cross` |
| Minério com cara de adesivo | e, pior, o conceito errado: o mundo é indestrutível (ver 1.4) |

## 1. Decisões tomadas com o usuário (não rediscutir)

1. **Resolução dos itens: 32×32.** Vale para o ícone (inventário, mão em 2D) e é a densidade de texel dos
   modelos 3D de item (2 texels por pixel de modelo, o mesmo `k=2` dos mobs).
2. **Resolução dos blocos: 16×16.** Bloco em 32 ao lado de bloco vanilla em 16 fica fora de escala. O
   limite não é o número de pixels: a referência são os mods de construção em 16×16 (ver 5.1).
3. **3D:** armas, cajados e cristais são 3D. **Consumíveis** (poção, comida) ficam em 2D bem pintado
   "por enquanto".
4. **O mundo não tem quebra de bloco** (modo aventura fora das regiões de construção, ver
   `zone/RegionEvents.java`). Minérios e ervas **não são blocos que se mineram**: são **pontos de coleta**,
   modelos 3D que brotam de um bloco hospedeiro e com que o jogador interage (a "picareta" é um item
   que habilita a interação, não uma ferramenta de quebra).
5. **Estado do ponto de coleta: compartilhado.** O estágio (cheio, colhido, rebrotando) é do mundo, igual
   para todos os jogadores. Estado por jogador fica como extensão futura, desenhada mas não implementada.
6. **Estágios de crescimento** existem como recurso genérico. Nos pontos de coleta, o ciclo é
   cheio → colhido → rebrotando → cheio. Plantas futuras podem usar estágios de crescimento comuns.
7. **Clusters com tamanhos variados no mesmo bloco** (como o ovo de tartaruga): vários arranjos por ponto,
   sorteados por posição.
8. **Raridade e escola são referência aberta**, não regra de motor. Nada de enum de raridade nem de escola
   na forja. A entrevista usa a escala de "investimento" (seção 7.3) como guia de conversa e a ficha
   registra o resultado em palavras. A lição da paleta vale aqui: espinha, não gaiola.
9. **Texturas animadas** entram (baratas e com muito retorno).
10. **Prévia de todas as perspectivas** do item 3D (inventário, 1ª pessoa, 3ª pessoa, chão, moldura).
11. **Armaduras e vestimentas em 3D via GeckoLib**, numa fase posterior ao piloto (seção 8).
12. **Skills:** algumas no piloto; repintura de todas depois.
13. **Inspiração:** Minecraft vanilla (legibilidade, contorno, material) e Wynncraft (silhueta forte,
    3D na mão, item que parece recompensa). Inspirar em princípios, **nunca copiar** asset de ninguém.
14. **Bloco é forma, não só textura** (2026-11-25, depois do teste do lote C, nota 5–6: "limpo, mas básico,
    sem ar de fantasia"). O que dá caráter é a **forma**: toras com ponta redonda, colunas, vigas, cercas,
    parapeitos, lanternas, trepadeira, placas, móveis. Também as **texturas conectadas**. Isso entra **nesta
    V3**, como parte da Frente 3 (seção 5.7), não numa V4. Referências: Chisel e Rechiseled, mods de móveis e de
    arquitetura (5.7.1).

## 2. Quais módulos esta V3 toca

A forja tem seis módulos (as cinco categorias da tarefa 2 do `PIPELINE_ARTE.md`, mais os mobs):

| Módulo | Pasta | O que gera | Nesta V3 |
|---|---|---|---|
| Mobs | `art/forge/` (`core.py`, `render.py`, `mobs/`) | modelo, textura, animação e JSON de mob (GeckoLib) | **só reuso**: o pintor de cor livre e o rasterizador viram dependência dos outros. Nenhuma mudança de comportamento |
| Pixel | `art/forge/pixel/` | ícones de item, ícones de skill, ícones de efeito | **refatora** (Frente 1) e ganha o item 3D (Frente 2) |
| Blocos | `art/forge/block/` | texturas, modelos, blockstates, `oldstories_blocks.json` | **refatora** (Frente 3) e ganha modelos 3D e pontos de coleta (Frente 4) |
| NPC | `art/forge/npc/` | skins de NPC | não toca |
| Efeitos | `art/forge/fx/` | partículas | não toca (o ponto de coleta só **referencia** um efeito por id) |
| Fluidos | `art/forge/fluid/` | água | não toca |

Java tocado: `registry/ModBlocks.java` (novos tipos, inclusive os de forma da 5.7: `shape`, `family`, `pillar`,
`beam`, `connected`, `climber`, e o carregador de modelo `oldstories:ctm` no cliente), `registry/ModItems.java` (registro por JSON),
`block/` (classes novas), `data/DataReloadEvents.java` (um loader novo), `registry/ModAttachments.java`
(sessão de coleta), `entity/SpellProjectile.java` e `client/OldStoriesClient.java` (projétil com modelo,
seção 10.3). Worldgen: uma interface nova (seção 6.9), implementada numa sessão de worldgen.

### 2.1 Módulos compartilhados (base também da futura forja de efeitos V2)

Esta V3 cria peças que **não pertencem** à forja de pixel nem à de blocos. Elas ficam na raiz de
`art/forge/`, para que a forja de efeitos V2 (próxima rodada, ver seção 10) as importe sem refatorar nada:

| Arquivo | Conteúdo | Quem usa agora | Quem vai usar |
|---|---|---|---|
| `art/forge/color.py` | rampas OKLab derivadas, `ramp_color`, `mix`, `shade`, `tint`, `lab_of`, `to_rgb`, deslocamento de matiz, quantização final por mediana em OKLab | mobs (reexporta), pixel, blocos | efeitos V2 (cor de partícula, curvas de cor) |
| `art/forge/materials.py` | biblioteca de materiais (3.3) | pixel, blocos, item 3D | efeitos V2 (textura de projétil, fragmento, rastro) |
| `art/forge/elements.py` | exportador `Model` → elementos JSON e ferramentas de geometria (`crystal`, `rock_base`, `nugget`, `stump`) | item 3D, blocos `elements`, pontos de coleta | projéteis com modelo |
| `art/forge/elements_render.py` | renderizador de modelos de elementos (luz de entidade e de bloco) | item 3D, pontos de coleta | prévia de projétil |
| `art/forge/sheets.py` | exportação de quadros: textura animada (`.png` + `.mcmeta`) e folha de partícula (7.1) | Frente 5 | efeitos V2 |

Regras: os módulos compartilhados **não importam** nada de `pixel/`, `block/`, `fx/` nem `mobs/` (a
dependência é só no sentido contrário); cada um tem docstring com a API e um exemplo; mudança de
comportamento em `color.py` exige o teste de byte idêntico dos mobs (passo 1 da seção 11).

## 3. Frente 1 — Ícones V3 (forja de pixel)

### 3.1 Cor livre no `Sprite`

Hoje `Part.quantize` devolve índices de uma rampa de chaves (`"hijk"`), e `Sprite.bake` escreve chaves. Na V3:

- `Sprite(name, size=32, color="free")`. `color="ramp"` continua existindo, byte a byte igual ao de hoje,
  para não quebrar os sprites atuais até serem refeitos.
- Em modo `free`, a rampa de uma parte é uma **rampa derivada OKLab**, com as mesmas funções da forja de
  mobs (`forge.core`: `ramp`, `ramp_color`, `mix`, `shade`, `tint`, `lab_of`, `to_rgb`). Não reimplementar:
  importar. Se as funções dependerem de estado do `Model`, extraí-las para `art/forge/color.py` e fazer o
  `core.py` reexportar (mobs não podem mudar um byte: rodar o build dos `*_v3.py` antes e depois e comparar
  os PNGs).
- `s.part(nome, forma, rampa, ...)` aceita `rampa` como nome de rampa da casa (`"Ferro"`), rampa derivada
  registrada no sprite (`s.ramp("aço_frio", "Ferro", chroma=0.3, light=+0.05, hue=-8)`) ou lista explícita de RGB.
- **Deslocamento de matiz** (hue shift) por padrão: a amostragem da rampa em modo `free` puxa as sombras
  para frio (−8° a −15° de matiz, menos croma) e as luzes para quente (+5° a +10°, um pouco mais de croma).
  Parâmetro `hue_shift=(sombra, luz)` no sprite, com padrão `(-12, 8)`; `(0, 0)` desliga. É a técnica
  clássica que separa pixel art de "degradê de um matiz só".
- **Luz contínua, quantização no fim.** A parte calcula intensidade contínua (o código de `Part.intensity`
  já faz), mapeia na rampa contínua e só no fim o sprite inteiro é quantizado para `max_colors` (padrão 24,
  faixa 12–40) por mediana em OKLab, com **dithering desligado** (dither em 32×32 vira chuvisco). Depois da
  quantização, rodar a limpeza de órfãos que já existe (`Sprite._clean`).
- Brilho: `glow=` por parte (como em mobs). Em ícone 2D o brilho é só cor; quem brilha de verdade no mundo
  é o modelo 3D (4.2) ou o ponto de coleta (6.8).

### 3.2 Contorno seletivo

Substitui o contorno em Tinta como padrão (`outline="selective"`; `"ink"` e `False` continuam):

- Cada pixel de contorno pega a cor do pixel de dentro vizinho, escurecida em OKLab (L × 0,45 a 0,55),
  croma levemente reduzido e matiz puxado para frio. Resultado: contorno da cor do objeto, como no vanilla.
- **Lado da luz:** onde a normal da borda aponta para a luz (cima-esquerda), o contorno é menos escuro
  (L × 0,65), ou some (`selective_lit="open"`). Isso dá forma ao objeto pelo contorno.
- Partes internas: a separação entre partes (`sep="dark"`) passa a usar a mesma regra (cor da parte de
  baixo, escurecida), não um tom fixo.
- Por que: o contorno preto é o sinal mais forte de "isto não é Minecraft". O vanilla usa contorno
  escuro da própria cor em quase todos os itens (espada de ferro, pão, poção).

### 3.3 Biblioteca de materiais

Hoje uma parte é "forma + rampa + perfil". Na V3, `material=` escolhe um modelo de superfície que decide
luz, detalhe e brilho. Cada material é uma função em `art/forge/materials.py` (módulo compartilhado, 2.1)
que recebe um **campo de superfície** e devolve cor contínua (OKLab) mais máscara de brilho. O campo tem a
mesma forma nos dois mundos: no sprite 2D vem da parte (máscara, distância até a borda, eixo principal,
normal estimada); no modelo 3D vem do contexto de face do `face_material` da forja de mobs (`c["fy"]`,
normal da face, distância da aresta). Assim o mesmo `metal` pinta o ícone e o modelo 3D da mesma espada, e
os dois ficam com a mesma cara. Lista mínima:

| Material | O que faz | Referência mental |
|---|---|---|
| `metal` | faixa especular **dura** ao longo do eixo da peça (não um ponto), terminador nítido, fio claro de 1 px na aresta da luz, reflexo escuro do lado oposto | lâmina de ferro vanilla |
| `metal_worn` | `metal` + manchas de desgaste de baixo contraste | ferramenta velha |
| `gold`/`brass` | `metal` com rampa quente e sombra puxada para marrom avermelhado | guarda de latão |
| `wood` | veio na direção do eixo da peça (`strands` da forja de mobs, já serve), nós raros | cabo, cajado |
| `leather` | enrolamento: faixas diagonais periódicas com sombra de 1 px entre voltas | empunhadura |
| `cloth` | dobras largas e suaves, sem especular | faixa, bandeira |
| `glass` | aro claro de 1 px na borda da luz, interior escuro transparente, reflexo em "L" invertido | frasco |
| `liquid` | `clip` pelo frasco, menisco claro, gradiente de profundidade, bolhas opcionais | poção |
| `crystal` | facetas (já existe `facets=`), núcleo mais claro no centro (luz interna), aresta brilhante | cristal do Véu |
| `crust` | pão e assado: gradiente de tostado (topo mais escuro), poros, cortes com borda clara, farinha opcional | pão de viagem |
| `bone`, `stone`, `fur` | conforme o nome | itens de monstro |

Todo material aceita `wear` (0..1) e `tint` (puxar a cor, como sujeira ou geada). Novos materiais entram
nesse arquivo, nunca dentro de um sprite.

### 3.4 Silhueta primeiro

Novo passo `python -m forge.pixel silhouettes <nome>`: o arquivo do item define `silhouettes()`, que devolve
de 2 a 4 máscaras (só forma, sem cor). A prévia mostra cada uma em preto, a 1× e a 3×, em slot claro e
escuro. O usuário (ou o agente, no fluxo da skill) escolhe uma, e o `build()` parte dela. Por que: a
espada e o cajado atuais nasceram de primitivas sem nenhuma decisão de forma.

Regras de silhueta (avisos, não erros):
- **leitura a 1×**: a silhueta tem que ocupar ao menos 55% da diagonal (handheld) ou 45% da área do
  quadrado envolvente (item);
- **ponto focal**: o arquivo declara `focus=(x, y)` (ponta da lâmina, gema, cabeça do cajado). O QA mede se
  o maior contraste local cai a até 5 px dele. Mesmo espírito do `focal_point` dos mobs;
- **cajado ≠ lança**: não é regra de QA, é item de revisão (seção 6). A cabeça de um cajado tem massa
  própria (anel, garra, cristal envolto), nunca uma ponta afilada sozinha.

### 3.5 Tipos e tamanhos

| `kind` | Tamanho | Modelo gerado | Observação |
|---|---|---|---|
| `item` | 32×32 | `item/generated` | consumíveis, materiais |
| `handheld` | 32×32 | `item/handheld` | arma 2D (raro na V3; armas são 3D) |
| `held3d` | ícone 32×32 + modelo 3D | `neoforge:separate_transforms` (Frente 2) | armas, cajados, cristais |
| `skill` | 32×32 | `item/generated` | moldura em camada separada (3.6) |
| `effect` | 36×36 | textura de `mob_effect` | o jogo desenha o ícone de efeito em 18×18 de GUI, então 36 é exato em escala 2 e 4 |

**Escala de GUI e 32×32:** o slot tem 16 unidades de GUI. Em escala 2 e 4, um texel de 32×32 vira 1 ou 2
pixels de tela, exato. Em escala 3 vira 1,5, e o filtro "mais próximo" deixa colunas de largura desigual.
A escala automática num monitor 1920×1080 é 4 (o jogo escolhe a maior escala com largura ≥ 320 × escala e
altura ≥ 240 × escala), então o caso comum está coberto. Mitigação: a prévia mostra escala 3 também, e
detalhes críticos (o ponto focal) devem ter 2 texels de largura. Não é motivo para voltar a 16.

### 3.6 Ícones de skill

- A moldura vira **camada separada** (`layer1` do `item/generated`), gerada uma vez por família de
  moldura. O conteúdo do ícone (`layer0`) é pintado como um item comum, sem preocupação com a moldura.
- A família da moldura é um parâmetro livre no META (`frame="arcano"`), não um enum: as molduras ficam em
  `art/forge/pixel/frames/`, uma por arquivo, e o usuário cria novas quando quiser.
- Piloto: refazer **2** ícones (`skill_tremor`, `skill_arcane_bolt`) e 1 efeito (`effect_wet`). A
  repintura das outras skills fica para depois do piloto (decisão 12).

### 3.7 Itens registrados por JSON

`ModItems.java` hoje registra cada item à mão. Seguir o padrão do `ModBlocks`: a forja escreve
`src/main/resources/oldstories_items.json` (`{"items": [{"id", "stack", "kind"}]}`) e o `ModItems` lê e
registra todos. Itens com comportamento próprio (a picareta, seção 4.7) continuam com classe Java, mas o
registro também vem do arquivo (`"class": "harvest_tool"`). O `install` da forja de pixel passa a escrever também os
nomes (`item.oldstories.<id>` em `pt_br.json` e `en_us.json`) com `forge.lang.merge`, como a forja de blocos
já faz, a partir de `META["name"]` e `META["name_en"]`. Atenção: `GUILD_SWORD` é usado como ícone da
aba criativa; trocar por uma busca no registro pelo id.

## 4. Frente 2 — Itens 3D na mão

### 4.1 Formato no jogo (conferido no código do NeoForge 21.1.267)

- Loader `neoforge:separate_transforms` (registrado em `ClientNeoForgeMod`): um modelo `base` e um mapa
  `perspectives` por `ItemDisplayContext`. O jogo usa o modelo da perspectiva atual. É assim que o ícone
  fica 2D no inventário e o objeto fica 3D na mão.
- Modelo 3D = modelo de **elementos** (mesmo formato de bloco). Limites do `BlockElement`: coordenadas de
  −16 a 32; rotação **por elemento, em um eixo só**, valores −45, −22,5, 0, 22,5 e 45; `rescale` opcional.
- `display` por perspectiva: `rotation`, `translation` (limitada a ±80 pixels, ou seja ±5 blocos depois da
  divisão por 16) e `scale` (limitada a ±4). Conferido em `ItemTransform`.
- Brilho por elemento: `"neoforge_data": {"block_light": 15, "sky_light": 15}` (`ExtraFaceData`). Também
  aceita `color` e `ambient_occlusion`. `forge_data` dá erro no 1.21.1.

Exemplo do arquivo gerado (`models/item/veil_staff.json`):

```json
{
  "loader": "neoforge:separate_transforms",
  "base": { "parent": "oldstories:item/3d/veil_staff" },
  "perspectives": {
    "gui":   { "parent": "minecraft:item/generated", "textures": { "layer0": "oldstories:item/veil_staff" } },
    "fixed": { "parent": "minecraft:item/generated", "textures": { "layer0": "oldstories:item/veil_staff" } }
  }
}
```

`models/item/3d/veil_staff.json` tem `textures` (`"0": "oldstories:item/3d/veil_staff"`), `elements` e
`display` para `thirdperson_righthand`, `thirdperson_lefthand`, `firstperson_righthand`,
`firstperson_lefthand`, `ground` e `head`. **Decisão de padrão:** `gui` e `fixed` (moldura) usam o ícone
2D; `ground` usa o 3D. O arquivo do item pode mudar isso.

### 4.2 Autoria: reusar o `Model` da forja de mobs

Não criar um terceiro jeito de descrever geometria. O item 3D é escrito com o `Model` de `forge.core`
(com `k=2`, `color="free"`, `face_material`, rampas derivadas, `taper_chain`, utilitários de pintura) e um
**exportador novo** converte para elementos:

`art/forge/elements.py`:
- `to_elements(model) -> dict`: achata a hierarquia de ossos (aplica as matrizes de pose zero) e emite um
  elemento por cubo.
- **Validação da rotação:** a rotação final de cada cubo, no mundo, precisa ser de um eixo só e num dos
  cinco ângulos permitidos. Cubo que viola é **erro** do QA, com o nome do cubo e o ângulo encontrado. Na
  prática: modele o objeto alinhado ao eixo Y (cajado em pé, lâmina para cima) e incline só peças de
  detalhe. **A inclinação do objeto inteiro vai no `display`, não nos elementos.**
- **UV por face:** o `Model` empacota UV de caixa (estilo GeckoLib) numa textura `tex_w × tex_h`. O
  exportador converte cada retângulo de face em `uv: [u0, v0, u1, v1]` em unidades 0..16
  (`u = px × 16 / tex_w`). A orientação de cada face no formato de bloco é diferente da do GeckoLib (o
  `render.cube_quads` documenta a do GeckoLib); escrever uma tabela de conversão por face e um teste que
  renderiza um cubo com textura de setas nas duas convenções e compara.
- **Centro e limites:** o exportador translada o modelo para o espaço 0..16 do item e confere −16..32.
  Cajado maior que 48 px de modelo: usar `scale` no `display` (até 4) ou `rescale`. Aviso se precisar
  passar de 2× (o texel fica grande demais em relação ao ícone).
- **Textura:** `k=2`, a mesma densidade dos mobs. Tamanho típico 64×64 ou 128×64. Grava em
  `textures/item/3d/<id>.png` (precisa estar sob `textures/item/` para entrar no atlas de itens).
- **Brilho:** cubo com tag `"glow"` sai com `neoforge_data.block_light = 15`. **Verificar no jogo**: a
  luz embutida em quad funciona no mundo; em item na mão o NeoForge também aplica, mas isto não foi
  testado aqui. Se não funcionar, o fallback é a textura apenas clara (sem luz), sem mudar a forja.

### 4.3 Empunhadura e `display` gerados

O arquivo declara `grip=(x, y, z)` (ponto da mão no modelo) e `axis` (direção do cabo). O exportador
calcula o `display` das seis perspectivas a partir de uma **pose base** por tipo:

| Tipo (`hold=`) | Base | Uso |
|---|---|---|
| `blade` | como `item/handheld` do vanilla: 3ª pessoa `rotation [0, -90, 55]`, `translation [0, 4, 0.5]`, `scale 0.85`; 1ª pessoa `rotation [0, -90, 25]`, `translation [1.13, 3.2, 1.13]`, `scale 0.68` | espada, machado |
| `staff` | haste quase vertical, mão no terço inferior | cajado, lança |
| `held` | objeto na palma, sem inclinação | cristal, orbe |

Os números da tabela são do `handheld` vanilla para sprite 2D; para um modelo 3D alinhado ao Y, o
exportador soma a rotação que leva `axis` para a diagonal do sprite. **Isto é aproximado** e precisa de
ajuste fino no jogo. O arquivo do item aceita `display_override={...}` por perspectiva, e o ajuste final
volta para o arquivo (nunca editar o JSON instalado à mão).

### 4.4 Prévia de todas as perspectivas

Novo `art/forge/elements_render.py`, que reaproveita o rasterizador de `render.py` (só troca a montagem
dos triângulos: elementos de bloco em vez de cubos GeckoLib) e dois modelos de luz:
- **luz de item na mão/entidade:** as duas luzes do `render.py` (já validadas);
- **luz de bloco:** topo 1,0, norte/sul 0,8, leste/oeste 0,6, baixo 0,5 (mesmos números do
  `forge/block/preview.py`).

Cartão `<id>_card.png`:
1. ícone 2D em slot claro e escuro, GUI 2×, 3× e 4×, **ao lado de itens vanilla** do mesmo tipo (espada
   de ferro, cajado → tridente/blaze rod, poção, pão, ametista). As texturas vanilla saem do jar
   `build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar`, só para a prévia local
   (`art/forge/out/` está fora do git). Nunca copiar para `src/`;
2. 3ª pessoa: um jogador de referência em cubos (medidas do `PlayerModel` vanilla: cabeça 8³, tronco
   8×12×4, braços 4×12×4 com pivô no ombro) segurando o item na mão direita, frente e 3/4;
3. 1ª pessoa: aproximada (câmera na posição do olho, braço direito na pose de repouso). Avisar no
   cartão que é aproximada;
4. no chão (`ground`) e na moldura (`fixed`);
5. close 3/4 do modelo sozinho e silhueta (frente, perfil).

### 4.5 QA do item 3D

Erros: rotação inválida, coordenada fora de −16..32, `translation`/`scale` fora do limite, textura fora de
`textures/item/`, face sem UV. Avisos: mais de 120 elementos (orçamento: cada elemento são até 6 quads,
desenhados por quadro para cada entidade que segura o item); escala de `display` maior que 2; ponto focal
fora da cabeça do objeto; cor média do 3D muito diferente da do ícone (os dois são o mesmo objeto).

## 5. Frente 3 — Blocos V3 em 16×16

### 5.1 Referências

Estudar (no começo da implementação, com busca na web, e registrar as conclusões no README do bloco) as
texturas de mods de construção em 16×16: **Create** (material legível, bisel grosso, metal com fio claro),
**Chipped**, **Rechiseled** e **Macaw's** (variações do mesmo material sem perder a família),
**Supplementaries** e **Quark** (objetos pequenos com capricho), e o próprio vanilla (pedra, tijolo,
tábua de carvalho, ardósia). Extrair regras mensuráveis: tons por material, tamanho de aglomerado,
contraste de junta, como evitam o padrão repetido. Não copiar textura de ninguém.

### 5.2 Cor livre no `Tile`

Mesma mudança da 3.1 (forja de pixel): `Tile(name, color="free")`, rampas OKLab derivadas e quantização no fim. Alvo por
material: de **6 a 10 tons** (pedra e tijolo), de 5 a 8 (tábua), de 4 a 6 (areia). O QA mostra o número
de cores e avisa fora da faixa do material declarado.

### 5.3 Técnicas de textura (o que falta no `TileCanvas`)

- **Aglomerados em vez de grão:** ruído de valor periódico de duas escalas, limiar em 3 a 5 níveis, e
  limpeza de órfãos com tamanho mínimo de aglomerado (2 a 3 texels). É o "pedregulho" do vanilla.
- **Variação por peça:** em `bricks` e `planks`, cada peça sorteia tom, e algumas recebem uma lasca no
  canto (1 a 2 texels mais escuros) ou uma rachadura curta.
- **Junta funda:** a argamassa ganha dois tons (fundo escuro, borda de cima/esquerda da peça clara).
- **Veio de madeira:** linhas contínuas ao longo da tábua, com ondulação, não pontos.
- **Variantes de textura:** `META["variants"] = 2..4` gera texturas alternativas do mesmo bloco, e o
  blockstate sorteia por posição (`"": [{model: a, weight}, {model: b}]`). Corta o padrão repetido numa
  parede grande sem aumentar a resolução.

### 5.4 Prévias de bloco

Acrescentar ao cartão: **parede 5×5** (com a luz de face do jogo); a mesma parede **ao lado de pedra,
ardósia e carvalho vanilla** (do jar, como em 4.4); e a parede vista de longe (reduzida a 25%), que é como
o jogador vê a maior parte dos blocos. O teste de repetição já existe (costura); acrescentar uma medida de
autocorrelação no período de 16 texels numa parede 3×3 (aviso acima de um limiar a calibrar no piloto).

### 5.5 O que acontece com os tipos atuais

| Tipo | V3 |
|---|---|
| `cube_all`, `cube_column`, `cube_bottom_top` | continuam; ganham cor livre e variantes |
| `plant` (cruz) | continua para grama e vegetação de preenchimento, que não se coleta |
| `cluster` (cruz) | **sai**. Cristal vira `node` (seção 6). Arquivos que usam `cluster` dão erro com mensagem apontando para `node` |
| novo `elements` | bloco decorativo ou de profissão com modelo 3D (mesa de molde com pernas, por exemplo). Mesma autoria e exportador da Frente 2 (4.2), com luz de bloco |
| novo `node` | ponto de coleta (seção 6) |

### 5.6 Bug encontrado: pasta de loot table

`forge/block/__main__.py` escreve em `data/oldstories/loot_tables/blocks/`. No 1.21 a pasta é
`loot_table` (singular; conferido no jar de recursos do jogo). As tabelas atuais são ignoradas pelo jogo.
O efeito é nulo hoje (o mundo é indestrutível), mas a Frente 4 usa loot tables de verdade: corrigir o
caminho e mover os arquivos existentes.

### 5.7 Formas, móveis e texturas conectadas (decisão 14)

O passo 7 deixou o cubo que se repete mais limpo, e isso não basta (veredito do usuário). Uma casa de fantasia
lê pela **silhueta das peças**: vigas, colunas, beirais, cercas, placas penduradas, lanternas, trepadeira. Pesa
também a mistura de materiais e os padrões que atravessam vários blocos. A textura de cada cubo pode ser simples.
A textura V3 (5.2 a 5.4) continua sendo a pele das peças.

> **O que se constrói aqui é uma FÁBRICA, não um conjunto de blocos** (esclarecido pelo usuário em 2026-11-25).
> O produto desta frente é o motor: tipos de bloco, biblioteca de partes, materiais, prévias e autocrítica. Com
> ele, um agente que nunca viu esta conversa deve conseguir fazer **sozinho** uma peça decente que ninguém
> listou: um barril, uma placa de outra profissão, um vidro diferente, uma cadeira. As peças citadas aqui (placa
> de ferreiro, lanterna, tora...) são **casos de teste** do motor. Cada uma existe para provar uma capacidade,
> e não precisa ser a versão final do jogo. Por isso também não há capturas de referência a pedir ao usuário: o
> padrão sai do motor (vocabulário, materiais, autocrítica), como na forja de mobs, onde o `sky_bell` foi
> feito sem referência nenhuma.

#### 5.7.1 Referências (estudadas em 2026-11-25; princípios, nunca asset)

| Mod | O que ensina |
|---|---|
| **Chisel / Rechiseled** | um material com dezenas de **variações decorativas** (entalhado, painel, ladrilho, ornamentado); **texturas conectadas** (CTM) em vários modos: borda que some entre blocos iguais, horizontal, vertical, padrão de 2×2, 3×3 e 4×4 blocos, sorteio entre 4, 9 ou 16 pedaços (R4/R9/R16). No Rechiseled a conexão vale entre o bloco cheio, a escada e a laje da mesma variante, e o jogador alterna conectado/não conectado |
| **Macaw's** (Fences and Walls, Roofs, Windows, Bridges, Furniture) | **famílias por forma**: cercas, muros e portões em vários estilos; telhados que substituem a escada; janelas com venezianas, cortinas e vitral; pontes; móveis (cadeira, mesa, armário, gaveteiro) |
| **Yet Another Furniture**, **Furnish**, **Handcrafted** | móvel que **conecta** com o vizinho (sofá como escada, mesa que emenda na horizontal); prateleira no chão, na parede ou no teto; almofada tingível; sentar |
| **Supplementaries** (e Amendments) | detalhes **anexados**: placa pendurada que balança quando alguém passa, placa de direção num poste, lanterna de parede que liga visualmente na parede ou na cerca |
| **Conquest Reforged** (e Caliber) | **frações de bloco** para detalhe denso: laje vertical, quarto de bloco, camadas, vigas horizontais e verticais, seteira; pedras e plantas dentro da camada |

Princípios que valem para a forja:
1. **Família por material:** declarar um material gera as formas dele de uma vez (cheio, laje, escada, laje
   vertical, muro, cerca, portão, coluna, viga), com a mesma textura V3. É a maior parte do volume com pouca arte nova.
2. **Conexão com o vizinho:** coluna (base, meio, topo, sozinha), viga (ponta, meio), mesa, banco e parapeito
   (esquerda, meio, direita, sozinho), cerca e muro (os do vanilla). Peça solta e peça emendada são desenhos
   diferentes; a ponta redonda da tora só aparece na ponta.
3. **Detalhe anexado:** lanterna de parede, placa pendurada, corrente, trepadeira; cada um com orientação
   (chão, parede, teto) e suporte desenhado (o gancho de ferro é metade da graça).
4. **Padrão multibloco:** enxaimel (reboco com X de madeira), painel entalhado de 2×2, mosaico. Um desenho
   grande que nenhum bloco sozinho mostra.
5. **Móvel com uso mínimo:** sentar (cadeira, banco); o resto é decoração. Baú, prateleira com itens etc. ficam
   fora desta V3.

#### 5.7.2 Tipos novos (forja e Java)

| kind | O que é | Autoria na forja | Java |
|---|---|---|---|
| `shape` | peça 3D solta (placa de ferreiro, lanterna, barril, caixote, bigorna decorativa); é o `elements` da 5.5, que o passo 7 não fez | `model(m, face, variant)` com o `Model` (como o `node`), orientação `face` (chão, parede, teto) × `facing`, colisão das caixas dos elementos | bloco genérico com `face`/`facing` e forma por estado (reusa `NodeShapes`), `light` |
| `family` | as formas de um material | `META["family"] = ["slab", "stairs", "vertical_slab", "wall", "fence", "fence_gate"]` + as faces V3 do material | as classes vanilla (`SlabBlock`, `StairBlock`, `WallBlock`, `FenceBlock`, `FenceGateBlock`); laje vertical é classe nossa |
| `pillar` | coluna e tora vertical que conecta em cima e embaixo | `model(m, part)` com `part` ∈ `single, base, middle, top` | estado `part` calculado pelos vizinhos (`updateShape` + na colocação) |
| `beam` | viga e tora horizontal, com ponta redonda só nas pontas | `model(m, part)` com `part` ∈ `single, end_a, middle, end_b`, eixo X/Z | idem, mais `axis` |
| `connected` | móvel e parapeito que emendam na horizontal (mesa, banco, balaústre) | `model(m, part)` com `part` ∈ `single, left, middle, right` | idem, mais `facing`; `seat: true` faz sentar |
| `ctm` | textura conectada ou padrão multibloco sobre um cubo | faces V3 por pedaço: `connect` (as 47 combinações de borda montadas de 5 desenhos: centro, borda, canto de dentro, canto de fora, sozinho), `pattern` N×M (uma folha 16N × 16M cortada) e `random` N | carregador de modelo `oldstories:ctm` (`ModelEvent.RegisterGeometryLoaders`); `getModelData(level, pos, state)` lê os vizinhos e a posição e `getQuads` escolhe o pedaço (conferido em `IBakedModelExtension`, NeoForge 21.1.267) |
| `climber` | trepadeira e corrente que se anexam a faces | sprite em cruz/placa por face (forja de pixel V3, 16×16) | `MultifaceBlock`/`VineBlock` vanilla, sem crescer |

Regras comuns:
- **Densidade:** opção do motor, por peça (`META["k"]`). Padrão k=1 (16 texels por bloco, casa com os blocos;
  decisão 2). k=2 é permitido em peça pequena de detalhe (placa, lanterna), com aviso do QA quando uma peça
  grande usa k=2. O agente escolhe e registra o porquê; não é pergunta para o usuário.
- **Worldgen:** o mundo é imutável e o worldgen põe blocos sem atualizar vizinhos. Por isso cada tipo que conecta
  expõe a conta do estado (`connectionState(level, pos)`) para o worldgen chamar depois de colocar (interface
  como a 6.9).
- **Prévia:** além do cartão por peça, uma **vitrine**: uma fachada pequena montada com as peças do lote (coluna,
  viga, parede V3, placa, lanterna, trepadeira, cerca), no renderizador de elementos em perspectiva com a luz de
  bloco. É a prévia que o usuário julga, porque é como a peça aparece no jogo.
- **Qualidade vem do motor, não de referência externa:** as peças passam pela autocrítica (5.7.3) e pela vitrine.
  O julgamento final é do usuário, no jogo.

#### 5.7.2b O vocabulário da fábrica (o que torna uma peça nova barata e decente)

Os tipos da tabela acima dizem **como a peça se comporta**. O que faz um agente sozinho chegar a uma peça bonita
é o **vocabulário**, que é a maior parte do trabalho dos passos 7b a 7e:

1. **Biblioteca de partes** (`art/forge/block/parts.py`, módulo novo): funções paramétricas que acrescentam
   cubos prontos ao `Model`, cada uma com material e detalhe padrão bons, e escala em px de bloco. Mínimo: `board`
   (tábua com chanfro e veio), `plank_panel` (painel de tábuas), `post`, `turned` (balaústre ou perna torneada em
   anéis), `log` (tora com casca e **ponta de anéis**), `staves` (aduelas em volta de um eixo: barril, balde,
   tina, dentro do limite de 22,5° e 45° do formato), `hoop` (aro de metal), `bracket` (suporte em L com
   voluta), `chain`, `cage` (gaiola de lanterna), `pane` (vidro com caixilho ou chumbo), `roof_cap`
   (pirâmide em degraus), `legs` (pernas retas, em A, em X), `molding` (moldura/cornija que sai 1 px), `rivets`
   e `nails`. Cada parte tem docstring com o desenho em ASCII e um exemplo, como os ajudantes da forja de mobs.
2. **Decalque:** `decal(face, sprite)` pinta um sprite da forja de pixel V3 numa face (emblema de placa,
   rótulo de barril, brasão), com desgaste e borda descascada opcionais. É o que permite "placa de outra
   profissão" sem desenhar a tábua de novo.
3. **Materiais de face 3D:** os de `forge.materials` já pintam faces 3D. Faltam: `end_grain` (anéis na ponta
   cortada da madeira), `painted` (tinta sobre madeira, descascando nas bordas), `plaster` (reboco), `glass_block`
   (vidro de bloco com reflexo, transparente ou tingido) e `metal_forged` (ferro batido com marcas de martelo).
4. **Vidro de verdade:** `render_type` translúcido ou recortado declarado pela peça, conexão `ctm connect` para o
   caixilho sumir entre vidros iguais, e variantes: liso, tingido, com chumbo em losango e vitral.
5. **Receitas** (`art/forge/block/RECEITAS.md`): como abordar cada família de peça (placa, recipiente, luz,
   móvel, cerca, vidro, coluna): silhueta primeiro, onde fica o ponto focal, onde a peça encosta (suporte e
   fixação), contraste de material, desgaste. Uma página por família, com o caso de teste que a provou.
6. **Autocrítica:** ver 5.7.3.

#### 5.7.3 Guia do implementador (passos 7b a 7e)

Para um agente que chega sem o histórico da conversa. Leia antes: a decisão 14, as seções 5.7.1 e 5.7.2, o
"Feito" dos passos 6, 7 e 7b a 7f (o que já existe e por quê), `art/forge/block/README.md` e `RECEITAS.md`.

**O foco é o motor.** Os casos de teste são o meio de provar que ele funciona, não o fim. Quando um caso de teste
pedir algo que você faria à mão, pergunte se aquilo deveria virar parte da biblioteca, material ou receita.
Quase sempre deveria. Não há referência externa a pedir ao usuário.

**O que já existe e deve ser reusado (não reescreva):**

| Peça | Onde | Para quê |
|---|---|---|
| Autoria 3D de bloco | `art/forge/block/node.py` (docstring) + `forge.core.Model` | desenhar com o `Model` no chão, frente para o norte, origem no centro do chão (x, z de −8 a 8; y de 0 a 16) |
| Orientação chão/parede/teto | `node.py`: `X_OF`, `Y_OF`, `orient_matrix`, `host_offset`, `blockstate` | a mesma convenção do `FaceAttachedHorizontalDirectionalBlock` vanilla, conferida |
| Exportar elementos, QA, luz | `art/forge/elements.py` (`to_elements`, `check(atlas="block")`, `surface`, `light:<n>`, `neoforge_data`) | modelo JSON de bloco; limites do formato já conferidos (um eixo de rotação, 5 ângulos, −16..32) |
| Formas de colisão | `node.py: shape_boxes` → JSON; `harvest/NodeShapes.java` gira para 12 orientações | o `shape` usa o mesmo caminho (sem estágios) |
| Renderizador | `art/forge/elements_render.py` (luz de bloco, perspectiva) e `node.view`/`node.card` | base da vitrine |
| Textura V3 | `block/core.py` (`Tile(color="free")`, `clusters`, `grain_lines`, variantes) | pele das peças; o lote C (`imperial_brick`, `archipelago_plank`) é o material da família |
| Ícone 2D com cor livre | `art/forge/pixel/` (`Sprite(color="free")`, materiais) | emblema da placa e trepadeira |
| Build e install | `block/__main__.py` + `block/model.py` | ganham os tipos novos; o install regenera `src/main/resources/oldstories_blocks.json` **completo** |
| Registro no Java | `registry/ModBlocks.java` lê `oldstories_blocks.json` e cria por `kind` (`node` e `vein` são o exemplo) | os tipos novos entram aqui; nenhum bloco fixo no Java |
| Render types e reload no cliente | `client/OldStoriesClient.java` (`registerNamedRenderTypes` etc.) | registrar o carregador `oldstories:ctm` aqui (`ModelEvent.RegisterGeometryLoaders`) |
| Worldgen | `worldgen/BlockStates.java` (`parse`, `pick`), `PlannedPiecesFeature` | só a interface: o worldgen chama a conta de conexão depois de colocar |

**Contrato do `oldstories_blocks.json` para os tipos novos** (cada linha tem `id`, `kind`, `sound`, `light`;
mais):
- `shape`: `faces` permitidas, `collision` (bool), `shapes` = caixas por variante (como o `node`, sem estágio),
  `weights`.
- `family`: uma linha por forma gerada, com `kind` = `slab|stairs|vertical_slab|wall|fence|fence_gate` e
  `base` = id do material (o Java copia as propriedades dele).
- `pillar`, `beam`, `connected`: `shapes` por `part` (e `axis`/`facing`), `collision`, `seat` (só `connected`).
- `ctm`: nada além do básico; o modo vive no modelo do cliente.
- `climber`: nada além do básico.

**Formato dos modelos e blockstates:** para as formas vanilla (laje, escada, muro, cerca, portão) gere
**exatamente** a estrutura dos arquivos do jogo, abrindo como molde os do jar de recursos
(`build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar`):
`blockstates/stone_brick_stairs.json`, `stone_brick_slab.json`, `stone_brick_wall.json`, `oak_fence.json`,
`oak_fence_gate.json` e os modelos que eles citam (`block/stairs`, `inner_stairs`, `outer_stairs`,
`template_wall_*`, `fence_post`/`fence_side`, `template_fence_gate*`). Não invente o formato multipart.

**Textura conectada (`ctm`, 7e), método recomendado:** cada face é dividida em 4 quadrantes de 8×8; cada
quadrante olha 3 vizinhos no plano da face (os dois lados e a diagonal) e escolhe entre 5 desenhos (centro,
borda horizontal, borda vertical, canto de fora, canto de dentro). É o método "compacto" do CTM: 5 texturas
16×16 cobrem as 47 combinações. O `getModelData(level, pos, state)` calcula a máscara de vizinhos por face (vizinho
igual = mesmo bloco); o `getQuads` monta 4 quads por face com o UV do quadrante. **Padrão N×M:** a face usa o
pedaço `(u, v)` = posição do bloco módulo N e M, nos eixos da face (parede norte/sul: x e y; leste/oeste: z e y;
topo: x e z), com o sentido do `u` acompanhando a textura vista de fora. Teste de orientação como o do passo 3:
textura de setas, parede 4×4 nas 4 direções e no chão.

**Sentar (`seat`, 7d):** entidade invisível sem modelo (registrada em `ModEntities`), criada no clique direito
com a mão vazia, uma por bloco; o jogador monta; ela some quando ele desmonta ou o bloco sai. Altura do assento no
JSON (`seat_height`, padrão 0,45).

**Autocrítica (vale para qualquer peça, feita pelo agente antes de mostrar):**
- **QA de erro**, só o que o agente não enxerga: limites do formato (`elements.check`), elemento solto no ar (parte
  que não toca nenhuma outra nem o bloco hospedeiro), faces coplanares sobrepostas (z-fighting), textura fora do
  atlas, estado de conexão sem modelo.
- **QA de aviso:** densidade misturada (k), silhueta que some a 6 blocos (área da peça reduzida a 1/4 com menos de
  N texels distintos), contraste baixo contra a parede de fundo (pedra, tábua e reboco), número de cores fora da
  faixa do material, mais de 60 elementos.
- **Cartão da peça:** a peça na parede e no chão sobre 3 fundos (pedra, tábua V3, reboco), de perto, a 6 blocos e a
  16 blocos, de dia e com luz baixa, e as partes da conexão lado a lado (sozinha, ponta, meio).
- **Crítica escrita:** o agente olha o cartão e escreve, no relatório, em 3 linhas: "lê como o quê de longe?", "o
  que está mais genérico?", "o que eu mudaria com mais uma passada?". Faz essa passada antes de mostrar.

**Casos de teste do motor (lote C2).** Cada um prova uma capacidade; o desenho não precisa ser o final do jogo.
Tudo em cor livre, rampas da casa:
- **Placa de ferreiro** (`shape`, só `wall`): tábua de ~10×7 px e 1 px de espessura com borda chanfrada; suporte de
  ferro em L saindo da parede (barra de 1 px com voluta na ponta); duas correntes curtas; na tábua, emblema de
  **bigorna com martelo** pintado (tinta escura sobre madeira gasta, bordas descascadas). Lê de 6 blocos: a
  silhueta da bigorna precisa aparecer.
- **Lanterna de parede** (`shape`, `wall`): gaiola de ferro de ~6×8 px com teto em pirâmide, braço de ferro com
  voluta; vidro com brilho (`neoforge_data`) e `light` 13–15. Não copiar a lanterna vanilla: outra proporção,
  outro braço.
- **Tora escura com ponta redonda** (`beam` + `pillar`): casca de carvalho escuro; a ponta mostra os anéis (cara
  de tora cortada, com aro de casca); o meio é só casca; na coluna, base com pé mais largo.
- **Coluna imperial** (`pillar`): fuste de `imperial_brick` liso ou canelado, base e capitel com moldura de 2 px
  que sai 1 px para fora.
- **Família:** do `imperial_brick` e do `archipelago_plank` (cerca e portão só da tábua; muro só do tijolo).
- **Parapeito de madeira** (`connected`): corrimão + balaústres torneados (2 por bloco); pontas com poste.
- **Mesa e banco** (`connected`): tampo de tábua com pernas só nas pontas; banco com pernas em A.
- **Trepadeira** (`climber`): folhas pequenas de hera com 2 tons de verde e caule visível; sem crescer.
- **Enxaimel** (`ctm`): reboco claro (clusters suaves) com vigas escuras de 2 px; padrão 2×2 forma um X; borda
  conectada para paredes de qualquer tamanho.

O que cada caso prova: placa → `shape` na parede + `board` + `bracket` + `chain` + `decal`; lanterna → `cage`
+ `roof_cap` + brilho e `light`; tora → `log` + `end_grain` + `beam`/`pillar`; coluna → `molding` + `pillar`;
família → as classes vanilla; parapeito, mesa e banco → `turned`, `legs`, `connected`, `seat`; trepadeira →
`climber`; enxaimel → `ctm` (padrão e borda).

**Vitrine (`python -m forge.block showcase c2`):** fachada de ~7×6 blocos montada em código (as peças do lote nas
posições certas, inclusive a placa e a lanterna na parede e a trepadeira subindo), renderizada em perspectiva com
luz de bloco, de 3/4 e de frente, mais um close na placa. Salva em `out/block/showcase_c2.png`. Serve para ver as
peças juntas: o juízo final é do usuário, no jogo.

**Prova da fábrica (o critério de pronto do passo 7 inteiro):** depois do 7e, um agente **novo**, que recebe só
este documento, os READMEs e `RECEITAS.md`, faz numa sessão **duas peças que não estão no piloto**, sem mexer no
motor: um **barril** (aduelas, aros, tampa com `end_grain`, variante deitada) e uma **janela de vitral** (caixilho,
chumbo, vidro tingido translúcido, conexão entre janelas iguais). Se ele precisar mudar o motor, o que faltou
volta para a biblioteca e a prova se repete. O usuário julga o resultado no jogo.

**Pronto de cada subpasso:** está na seção 11. Ao fim de cada sessão: registrar no "Feito" (com desvios e o
porquê), deixar no "Feito" um **roteiro de teste** com os `/give` e `/setblock` de cada peça (como o do passo 6) e
avisar o usuário para compilar. Regras do projeto: não rodar Gradle, não fazer commit sem pedido, padrões em JSON
(nunca fixos no Java), textos em pt-br primeiro, guardrails enxutos.

## 6. Frente 4 — Pontos de coleta (minérios, cristais, ervas)

### 6.1 O conceito

O ponto de coleta é um bloco **não cheio** que ocupa o espaço de ar **ao lado** de um bloco hospedeiro
(chão, parede ou teto de caverna, chão de campo). Visualmente, ele brota do hospedeiro. O jogador, com a
ferramenta certa, interage (clique direito), coleta, e o ponto muda para "colhido" e volta a crescer com o
tempo. Nada é quebrado.

Formas previstas (o esboço aprovado mostra as quatro):

1. **Drusa:** cacho de cristais de tamanhos variados saindo de uma base de rocha.
2. **Drusa colhida:** os mesmos cristais quebrados em tocos foscos. O jogador entende que alguém passou ali.
3. **Afloramento de metal:** rocha saliente com faixas oxidadas e pepitas. Colhido, fica sem pepitas.
4. **Veio:** uma fenda que corre pela parede por vários blocos, com cristais ao longo dela. É feito de
   **segmentos**, cada um um ponto de coleta, colhidos um a um.

Mais a **rocha indicadora**: um bloco cheio comum (rocha manchada, oxidada) que o worldgen espalha em volta
dos pontos. Avisa que há minério por perto, como a prospecção de verdade. É um `cube_all` normal da
Frente 3, sem comportamento.

**Ervas** usam o mesmo tipo: florida → colhida (caules cortados) → rebrotando.

### 6.2 Estados do bloco

Propriedades fixas para **todos** os pontos (o Java não pode criar propriedades por bloco a partir de
JSON, porque `createBlockStateDefinition` roda dentro do construtor de `Block`, antes de qualquer campo da
subclasse existir):

| Propriedade | Valores | Uso |
|---|---|---|
| `stage` | 0..3 | 0 = cheio, 1 = colhido, 2 e 3 = rebrotando. O JSON do ponto diz quantos estágios usa (de 2 a 4); os não usados nunca são alcançados |
| `face` | `floor`, `wall`, `ceiling` (`AttachFace` do vanilla) | onde o ponto está preso |
| `facing` | `north`, `south`, `east`, `west` | direção (giro no chão e no teto; normal da parede na parede) |
| `seam` | `none`, `h`, `d1`, `v`, `d2` | só veio: direção da fenda no plano da parede (horizontal, diagonal subindo, vertical, diagonal descendo) |
| `part` | `single`, `end_a`, `mid`, `end_b` | só veio: posição do segmento na fenda |

Combinações: um ponto comum tem 4 × 3 × 4 = 48 estados; um veio, 48 × 5 × 4 = 960. Isso é aceitável (o
blockstate não cresce em memória por estado, cresce por modelo distinto). `seam` e `part` são decididos
**pelo worldgen na colocação**: como o mundo é imutável, não precisa de `updateShape` reagindo a vizinhos.

Usar uma única classe `HarvestNodeBlock` com todas as propriedades simplifica o Java. Alternativa: duas
classes (`HarvestNodeBlock` e `SeamNodeBlock extends HarvestNodeBlock`) para não multiplicar estados nos
pontos que não são veio. **Recomendação: duas classes**, escolhidas pelo `kind` do JSON (`node` ou
`seam`).

### 6.3 Modelos, variantes e orientação

A forja gera, por ponto:
- um modelo por **estágio × arranjo** (`<id>_s0_a0`, `<id>_s0_a1`, ...), todos autorados com a face no
  **chão** e a frente para o norte;
- o blockstate com todas as combinações, usando `x`/`y` do próprio blockstate para orientar: `floor` =
  `x: 0`; `ceiling` = `x: 180`; `wall` = `x: 90` mais `y` conforme `facing`. `uvlock: false`;
- em cada combinação, a **lista ponderada** dos arranjos daquele estágio. O jogo sorteia por posição, de
  forma estável (sempre o mesmo arranjo naquele lugar), a mesma mecânica que vira a grama.

**Restrição importante:** o sorteio do arranjo é por posição, e o estágio é outro modelo. O arranjo `a1`
cheio e o `a1` colhido precisam ter o **mesmo índice e o mesmo peso** na lista de cada estágio, para o
jogador ver os tocos dos mesmos cristais que estavam ali. Conferir se o jogo usa a mesma semente para
estados diferentes na mesma posição (`WeightedBakedModel` usa o `RandomSource` semeado pela posição; com
listas de mesmo tamanho e pesos, o índice coincide). **Verificar no jogo no piloto.** Se não coincidir,
o fallback é um modelo por estágio sem arranjos sorteados, e a variação vem só da rotação `y`.

Autoria: o arquivo do ponto define `arrangements(m, stage, index)` com o `Model` da forja (como 4.2) e o
exportador de elementos com luz de bloco. Ferramentas de geometria novas em `art/forge/elements.py`:
`crystal(m, base, length, width, tilt)` (prisma com ponta, facetas pintadas), `rock_base(m, ...)` (base
irregular de 4 a 6 blocos baixos), `nugget`, `stump` (cristal quebrado: mesmo prisma, cortado, topo
fosco). Cristais inclinados só em um eixo e em 22,5° (o limite do formato). Para quebrar a monotonia dos
ângulos, girar o arranjo inteiro pelo `y` do blockstate e variar os eixos de inclinação entre os cristais.

**Veio:** a fenda é uma placa fina (0,1 px de espessura, a 0,05 px da parede) com textura recortada
(`render_type: cutout`) desenhada na direção do `seam`; diagonais saem na textura, não em elemento girado.
Os cristais saem da placa. `part = end_a / end_b` afina a fenda e diminui os cristais; `mid` é o trecho cheio.

### 6.4 Forma de colisão e seleção

A forja grava, em `oldstories_blocks.json`, a lista de caixas de cada estágio (uma caixa envolvente por
cristal ou por pedra da base, arredondada para pixel e fundida quando sobrepõe):

```json
{"id": "veil_druse", "kind": "node", "sound": "crystal", "light": 6,
 "shape": {"0": [[3,0,3,13,9,12],[1,0,8,6,5,14]], "1": [[3,0,3,13,3,12]]},
 "collision": false}
```

O Java pré-calcula, no registro, as `VoxelShape` de cada estágio nas 12 orientações (3 faces × 4 direções)
e devolve por estado em `getShape`. `collision: false` deixa a seleção funcionando sem bloquear a
passagem (padrão para ervas e drusas pequenas). Afloramentos grandes usam `true`.

### 6.5 Regras de coleta em JSON

Novo tipo de dado, `data/oldstories/oldstories/harvest_node/<id>.json`, carregado como os outros (registrar
o loader em `DataReloadEvents`, ao lado de `MobDefinitions` e companhia). O bloco guarda só o próprio id; a
regra é lida no momento da coleta, então `/reload` muda tudo sem reiniciar.

```json
{
  "block": "oldstories:veil_druse",
  "tool": "#oldstories:harvest_tools/pickaxe",
  "tier": 1,
  "channel_ticks": 40,
  "loot_table": "oldstories:harvest/veil_druse",
  "stages": [ {"stage": 1, "ticks": 6000}, {"stage": 2, "ticks": 3000}, {"stage": 3, "ticks": 3000} ],
  "xp": 2,
  "sound": "minecraft:block.amethyst_cluster.break",
  "fx": "oldstories:crystal_harvest",
  "message_depleted": "oldstories.harvest.depleted"
}
```

- `tool` é tag de item ou id; ausente = mão livre (ervas). `tier` compara com o nível da ferramenta (a
  ferramenta diz o próprio nível num componente de dados ou numa tag `harvest_tier/<n>`; escolher um no
  piloto e documentar).
- `stages`: quanto tempo cada estágio dura antes de avançar; depois do último, volta a 0 (cheio).
- `loot_table`: tabela de loot padrão do jogo em `data/oldstories/loot_table/harvest/` (singular, ver 5.6),
  rolada com o jogador e a ferramenta no contexto, para que encantamentos e sorte futuros funcionem.
- `fx`: id de um efeito da forja de efeitos (já existe o loader `FxScript`), disparado na coleta.

### 6.6 Coleta no Java

**Onde tratar o clique.** Pelo `Block#useItemOn` do próprio bloco (assinatura no 1.21.1:
`useItemOn(ItemStack, BlockState, Level, BlockPos, Player, InteractionHand, BlockHitResult)`), **não** pelo
`Item#useOn`. Motivo: `RegionEvents.onRightClickBlock` e `CombatMode.onRightClickBlock` cortam o **uso do
item** (`setUseItem(FALSE)`) fora das regiões de construção e em combate, mas deixam a **interação com o
bloco**. Assim a coleta funciona em modo aventura e no mundo aberto, onde ela tem que funcionar, sem abrir
exceção nas regras de região.

**Canalização.** Coletar leva `channel_ticks` (não é instantâneo: o usuário quer que coletar seja uma ação).
Implementação:
- novo anexo de jogador `HARVEST_SESSION` em `ModAttachments` (posição, id do ponto, tick de início), sem
  serialização (sessão é volátil);
- `useItemOn` valida (estágio 0, ferramenta, nível, alcance) e abre a sessão;
- um `PlayerTickEvent.Post` no servidor avança a sessão e **cancela** se o jogador se afastar mais de 1 bloco
  da posição inicial, olhar para fora do bloco (raycast a cada 5 ticks), trocar o item da mão, levar dano
  ou entrar em combate; a cada 4 ticks, partícula e som de batida;
- ao terminar: confere de novo o estágio (outro jogador pode ter colhido no meio, já que o estado é
  compartilhado), rola o loot, dá XP, muda o estágio para 1 e agenda o próximo tick;
- progresso no cliente: pacote simples com a fração (0..1) para uma barra fina na mira. Pode ficar para
  depois do piloto; no piloto, partícula e som bastam.

**Rebrota.** `level.scheduleTick(pos, block, ticks)` na coleta; em `tick(...)`, avança o estágio e agenda o
próximo, até voltar a 0. O tick agendado é salvo no chunk com o **atraso restante** (conferido em
`LevelChunkTicks.save`/`unpack`): o tempo de rebrota **pausa** com o chunk descarregado. Para um servidor com
jogadores espalhados, isso é aceitável e é o comportamento das plantações vanilla. Se o usuário quiser
tempo real, a alternativa é um block entity guardando o tick de jogo da coleta e calculando o estágio ao
carregar; fica registrado como extensão, não entra agora.

**Estado por jogador (extensão futura, não implementar).** Exigiria: block entity com mapa jogador → tick
da coleta; pacote de sincronização por jogador ao carregar o chunk; e desenho do estágio no cliente por
jogador, o que não dá para fazer com estado de bloco (o estado é um só para todos). Seria um
`BlockEntityRenderer` ou dados de modelo por jogador. Ficaria restrito a pontos especiais (item de quest).
O JSON já reserva o campo: `"harvest": "shared"` (único valor aceito por enquanto).

### 6.7 A ferramenta

`harvest_tool`: um item com classe Java mínima (só para ter nível e animação de uso), registrado pelo
`oldstories_items.json` (3.7). A picareta é desenhada como item 3D (Frente 2). As tags
`oldstories:harvest_tools/pickaxe`, `.../sickle` e afins ficam em `data/oldstories/tags/item/`.

### 6.8 "Dá para interagir": sinais visuais

- **brilho** nas pontas e pepitas (`neoforge_data.block_light` nos elementos, 4.2);
- **textura animada** de brilho que passa (seção 7);
- **partícula de cintilância** quando o jogador segura uma ferramenta compatível: um tick no cliente, a
  cada 10 ticks, procura pontos num raio de 8 blocos (varredura só nos blocos com a tag
  `oldstories:harvest_nodes`, guardando em cache por chunk) e emite uma partícula em alguns deles. Custo
  baixo, só no cliente.

### 6.9 Interface com o worldgen (implementar numa sessão de worldgen)

Hoje `oldstories:map_ores` coloca minério vanilla enterrado por província (`ores.json`). Num mundo
indestrutível, minério enterrado é invisível e inútil. Proposta para a sessão de worldgen:
- regra nova na província: `{"kind": "node", "block", "on": ["floor","wall","ceiling"], "count", "y",
  "host": ["minecraft:stone", ...], "indicator": {"block", "radius", "chance"}}`;
- regra de veio: `{"kind": "seam", "block", "length": [3, 8], "count", ...}`. O gerador anda pela
  parede da caverna e decide `seam` e `part` de cada segmento;
- a colocação só acontece em ar encostado no hospedeiro; o `face` e o `facing` saem da direção do
  hospedeiro;
- decidir com o usuário se os minérios enterrados atuais saem.

A forja de blocos não depende disso: os pontos são testados no piloto colocando à mão (`/setblock` com estado).

## 7. Frente 5 — Texturas animadas

- Formato do jogo: PNG com os quadros empilhados na vertical mais `<textura>.png.mcmeta` com
  `{"animation": {"frametime": N, "interpolate": bool, "frames": [...]}}`. Vale para item e bloco, e para a
  textura do modelo 3D.
- Na forja: `META["animate"] = dict(frames=8, frametime=3, interpolate=False)` e a função de pintura
  recebe `t` (0..1). Toda textura animada precisa **fechar o ciclo** (o quadro final emenda no primeiro):
  reaproveitar a lógica e o QA de periodicidade da forja de fluidos (`fluid/qa.py`).
- Usos do piloto: líquido da poção ondulando (2 a 4 quadros, lento); brilho que corre no cristal (8 quadros
  com 1 ou 2 contendo o brilho, o resto parado, para não piscar); cintilância das pepitas.
- `interpolate: true` só em cor suave (líquido); nunca em pixel art com forma (borra).
- QA: mudança média por quadro (como a água: o vanilla é bem mais calmo do que parece) e nenhum quadro com
  pixel fora da silhueta do quadro 0 (a forma não pode pular).
- Implementação em `art/forge/sheets.py` (compartilhado), não dentro da forja de pixel.

### 7.1 Folha de partícula (preparação para efeitos V2)

O mesmo código que empilha quadros de textura animada exporta **folhas de partícula**: N quadros de
`size × size` (8, 16 ou 32), um PNG por quadro, nomeados `<id>_<n>.png`, mais o JSON de partícula do jogo
(`assets/oldstories/particles/<id>.json` com `{"textures": ["oldstories:<id>_0", ...]}`), que é o formato
que o jogo usa para escolher quadros de uma partícula. Nada no jogo usa isso ainda: só a exportação, a
prévia (os quadros lado a lado e um GIF) e o QA de ciclo. Um exemplo no piloto: `veil_spark` (8 quadros,
16×16, uma faísca do Véu que acende e apaga), usado pela cintilância dos pontos de coleta se a forja de
efeitos V2 chegar antes do lote B; senão fica só exportado.

Por que agora: a forja de efeitos V2 vai precisar de partículas com textura própria, e a parte de **pintar
e exportar** quadros é a mesma das texturas animadas. Fazer uma vez só, aqui.

## 8. Frente 6 — Armaduras e vestimentas 3D

> **Aberta em 2026-12-31** com a peça piloto, o Colete de Batedor (`docs/REFINO.md` 6.3). Ossos, encaixe, ícone, prévia no jogador e 1ª pessoa
> resolvidos em `art/forge/pixel/armor.py`. Em 2027-01-01, os seis conjuntos do Ato 1 (24 peças). Faltam: pano solto com movimento próprio e o teste com capa e skin estreita.

Decisão: 3D via GeckoLib (`GeoArmorRenderer` da GeckoLib 4.9.3), com a autoria do `Model` dos mobs. O
esboço aprovado tem cavaleiro (elmo com crista, ombreiras em camadas, saiote de placas, capa) e mago
(capuz com olhos acesos, manto, túnica em degraus, fragmentos em órbita). Pontos técnicos a resolver
quando a fase abrir:
- ossos com os nomes que o `GeoArmorRenderer` espera (cabeça, corpo, braços, pernas, botas) e encaixe nas
  medidas do `PlayerModel`;
- capa e túnica com `follow_through` (animação procedural);
- ícone de cada peça pela Frente 1;
- conflito com capas de jogador e com mods de skin: testar;
- prévia no jogador de referência da 4.4.

Não entra no piloto.

## 9. Frente 7 — Skill de criação (`/forja-item`)

Skill nova em `.claude/skills/forja-item/` (separada do `/forge` dos mobs, como pede a tarefa 3 do
`PIPELINE_ARTE.md`). O `/forge` ganha uma linha na descrição apontando para ela quando o pedido for item,
bloco ou ponto de coleta. Mesma estrutura do `/forge`: `SKILL.md`, `entrevista.md`, `ficha_modelo.md`,
`licoes.md`.

### 9.1 Fases

0. **Contexto:** ler este documento (seção de API do README de cada módulo, não daqui), a paleta e o GDD
   (regiões, facções, naturezas).
1. **Entrevista**, em até três rodadas curtas de múltipla escolha:
   - o que é e para que serve (arma, foco mágico, consumível, material, ponto de coleta, bloco);
   - **de quem é e de onde vem** (facção, região, quem fez, quem usa);
   - **quão simples ou especial** é, usando a escala de investimento (9.2) como guia, sem rótulo de raridade;
   - materiais e afinidade (escola, lore). Sugerir, não impor;
   - como se segura ou onde fica no mundo.
   Depois, **propor 2 ou 3 conceitos** (nome, uma frase, silhueta, ponto focal), para o usuário escolher ou
   misturar.
2. **Ficha** (`art/forge/fichas/item_<id>.md`) — **parada 1**: silhueta escolhida, ponto focal, materiais,
   direção de cor, investimento em palavras, perspectivas e, para ponto de coleta, estágios, arranjos,
   orientações e regras de coleta.
3. **Silhuetas** (3.4) e **forma** (3D e ícone) — **parada 2**: mandar cartão, close e comparação com o vanilla.
4. **Pintura, animação de textura e QA**, sem parada, iterando sozinho pelas prévias.
5. **Instalação e relatório:** `install`, lang, roteiro de teste no jogo (`/give`, `/setblock` com estados,
   conferir 1ª e 3ª pessoa, brilho, coleta e rebrota com o tempo reduzido no JSON).

### 9.2 A escala de investimento (guia de conversa, não regra)

| Nível | Sinais no desenho | Exemplo (espada) |
|---|---|---|
| simples | 1 ou 2 materiais, forma funcional, cores sóbrias | espada da guilda: ferro, couro, guarda reta |
| cuidado | mais um detalhe de ofício (enrolamento, gravura, rebite) | espada de patrulha: fio polido, cabo com fio de latão |
| nobre | material nobre e forma própria | lâmina do sargento: aço claro, guarda de latão gravada |
| mágico | gema ou núcleo aceso, textura animada sutil | fio do Véu: cristal embutido na base da lâmina, pulsando |
| único | silhueta reconhecível sem cor, elemento narrativo, halo ou partícula | uma lâmina que se reconhece só pela forma |

As afinidades (arcano: ciano do Véu, anéis e losangos; terra: ocre e musgo, camadas, quinas cortadas;
água: azul profundo, curvas, polido e molhado) também são exemplos para a conversa. A ficha pode
misturar, inventar ou ignorar. A cor da raridade, se houver, é da tooltip, não do desenho.

## 10. Piloto

Em quatro lotes, cada um com sua revisão do usuário no jogo. Não começar o lote seguinte sem o veredito do
anterior.

| Lote | Peças | Valida |
|---|---|---|
| A — ícones e 3D | `guild_sword` (simples, 3D + ícone), `veil_staff` (mágico, 3D + ícone), `potion_life` (2D, líquido animado), `travel_bread` (2D, crosta), `veil_bolt` (projétil 3D, 10.1), `veil_spark` (folha de partícula, 7.1) | Frentes 1, 2 e 5, e a base para efeitos |
| B — pontos de coleta | `veil_druse` (3 estágios, chão, parede e teto, 3 arranjos), `veil_seam` (veio na parede), `iron_outcrop` (afloramento), `field_herb` como erva coletável, rocha indicadora, a picareta | Frente 4 (+ 2 na picareta) |
| C — blocos | refazer `imperial_brick` e `archipelago_plank`, com variantes | Frente 3 (textura) |
| C2 — casos de teste do motor de formas (5.7; não são as peças finais) | placa de ferreiro (`shape`, na parede, suporte de ferro, emblema de bigorna), lanterna de parede (`shape`, luz), tora escura com ponta redonda (`beam` + `pillar`), coluna de tijolo imperial (`pillar`), família do tijolo imperial e da tábua (laje, escada, laje vertical, muro, cerca, portão), parapeito de madeira (`connected`), mesa e banco (`connected`, banco com `seat`), trepadeira (`climber`), enxaimel (`ctm` padrão 2×2 + `connect`) | 5.7, numa vitrine montada |
| D — ícones de skill | `skill_tremor`, `skill_arcane_bolt`, `effect_wet` | 3.5 e 3.6 |

Os sprites atuais continuam instalados até o substituto do mesmo id ser aprovado. `veil_cluster` e
`veil_crystal_vein` saem quando o lote B for aprovado (avisar o usuário antes de apagar).

### 10.1 Itens do lote A pensados também como projétil

> **Sem efeito** (2026-11-25): ver "Feito", passo 5b. Projétil de skill é assunto da forja de efeitos V2.

O lote A ganha uma quinta peça, `veil_bolt`: o fragmento de cristal que o cajado do Véu dispara. É um item
3D (Frente 2) sem uso como item na mão (`perspectives` só com `gui`; o resto do modelo é o 3D), feito para
ser visto **voando**: silhueta legível de todos os lados (é visto girando), ponta clara e brilho
(`neoforge_data`), no máximo 24 elementos. A prévia ganha uma vista extra para itens marcados com
`projectile=True` no META: o modelo em 8 orientações em volta do eixo de voo, mais um borrão de movimento
simulado (3 cópias com transparência), para julgar como ele lê em movimento.

### 10.2 Ids estáveis de efeito

O campo `fx` dos pontos de coleta (6.5) e os ícones de skill apontam para ids. A forja de efeitos V2 vai
substituir o **conteúdo** desses ids, nunca os ids. Regra para esta V3: não renomear ids de efeito
existentes (`data/oldstories/oldstories/fx/*.json`) e, quando um ponto de coleta precisar de efeito novo,
criar com a forja de efeitos atual um efeito simples com o id definitivo (por exemplo,
`oldstories:crystal_harvest`), já sabendo que ele será refeito.

### 10.3 Projétil com modelo (a única mudança de Java ligada a skills)

> **Sem efeito** (2026-11-25): feito e desfeito; ver "Feito", passo 5b.

Hoje `SpellProjectile` é desenhado com `NoopRenderer` (`client/OldStoriesClient.java`): o projétil é
invisível e só as partículas aparecem. Mudança mínima, para validar o caminho do `veil_bolt`:

- `SpellProjectile` ganha um dado sincronizado (`EntityDataAccessor<ItemStack>`, definido no
  `defineSynchedData`, hoje vazio) com o item de modelo, vazio por padrão. A fábrica
  `SpellProjectile.shoot(...)` recebe o item, a escala e o giro como parâmetros novos;
- o efeito `projectile` do JSON de skill ganha o campo opcional `"model": "oldstories:veil_bolt"`, mais
  `"model_scale"` (padrão 1,0) e `"model_spin"` (graus por tick em volta do eixo de voo, padrão 0). Lidos
  em `skill/SkillEffects.java`, que é quem chama `SpellProjectile.shoot` (linha 63 hoje);
- renderizador novo `SpellProjectileRenderer`: se o item estiver vazio, não desenha nada (comportamento de
  hoje); se não, alinha ao vetor de velocidade (interpolado entre ticks), aplica o giro e desenha o modelo
  do item com `ItemDisplayContext.NONE` e luz cheia (`LightTexture.FULL_BRIGHT`) quando o item tiver
  brilho;
- `arcane_bolt.json` passa a usar `veil_bolt` como modelo, para o usuário testar.

Isto **não** é a refatoração de efeitos: as partículas continuam as de hoje. É só garantir que, quando a
V2 de efeitos chegar, projétil com modelo próprio já exista e esteja testado.

## 11. Ordem de implementação e critérios de pronto

1. **Extração da cor** (`art/forge/color.py`) e esqueleto dos módulos compartilhados (2.1), com os builds
   dos mobs V3 idênticos byte a byte antes e depois. *Pronto:* diff vazio nos PNGs de `out/*_v3/`.
2. **Pixel V3**: cor livre, contorno seletivo, materiais, silhuetas, 32×32, prévia com vanilla.
   *Pronto:* lote A em 2D (sword, staff, potion, bread) com QA sem erro e cartões revisados pelo agente.
3. **Exportador de elementos e renderizador** (4.2 e 4.4), com o teste de orientação das faces.
   *Pronto:* cubo de teste com setas idêntico no renderizador nas duas convenções; espada e cajado 3D com
   as seis perspectivas no cartão.
4. **Instalação do item 3D** (`separate_transforms`) e `oldstories_items.json`. *Pronto:* JSONs gerados
   válidos pelos limites conferidos; o usuário testa o lote A no jogo.
5. **Texturas animadas e folha de partícula** (Frente 5 e 7.1) na poção, no cajado e em `veil_spark`.
   *Pronto:* QA de ciclo sem erro; o usuário vê a poção e o cajado animados no jogo.
5b. ~~**Projétil com modelo** (10.1 e 10.3)~~: **removido** (ver "Feito", passo 5b; vai para a forja de efeitos V2). *Pronto:* `arcane_bolt` dispara o
   fragmento visível no jogo, alinhado ao voo (teste do usuário).
6. **Blocos `node` e `seam`** na forja (modelos, blockstate, formas) e no Java (`HarvestNodeBlock`,
   `SeamNodeBlock`, loader de `harvest_node`, sessão de coleta, rebrota), mais a correção do caminho de loot
   table (5.6). *Pronto:* lote B testável com `/setblock` e o usuário testa coleta, canalização, rebrota e
   arranjo coincidente entre estágios.
7. **Blocos V3** (Frente 3): lote C. *Feito* (ver "Feito", passo 7); testado: textura ok como base, mas o
   resultado é básico (decisão 14). O passo 7 continua com as formas (5.7), uma sessão por subpasso:
   O produto é o **motor** (5.7, quadro "fábrica"); as peças são casos de teste.
   - **7b** `shape` + orientação + `parts.py` (primeiras partes: `board`, `bracket`, `chain`, `cage`,
     `roof_cap`) + `decal` + autocrítica e cartão da peça + vitrine. Casos: placa de ferreiro, lanterna de parede.
     *Pronto:* as duas no jogo, na parede, com a luz e a colisão certas; QA e crítica escrita no relatório;
     `RECEITAS.md` com as páginas "placa" e "luz".
   - **7c** `family`, `pillar`, `beam` + partes `log`, `post`, `molding` + material `end_grain`. Casos: famílias
     do tijolo e da tábua, coluna imperial, tora com ponta. *Pronto:* em linha, base, meio e topo (e ponta, meio
     e ponta) sem costura; receitas "coluna e viga" e "família".
   - **7d** `connected` + sentar + `climber` + partes `turned`, `legs`, `staves`, `hoop`. Casos: parapeito, mesa,
     banco, trepadeira. *Pronto:* sentar funciona; receitas "móvel" e "cerca e parapeito".
   - **7e** `ctm` (carregador `oldstories:ctm`) + `pane` + materiais `plaster`, `glass_block`. Casos: enxaimel em
     padrão e borda conectada, vidro liso. *Pronto:* parede de enxaimel 4×4 forma o desenho e a borda some entre
     blocos iguais; receita "vidro e parede".
   - 7b a 7e **feitos** numa sessão só (ver "Feito", passos 7b a 7e); falta o teste no jogo.
   - **7f — prova da fábrica** (5.7.3): um agente novo faz o barril e a janela de vitral sem mexer no motor.
     *Pronto:* o usuário aprova as duas no jogo. Se faltar algo, volta para a biblioteca.
8. **Ícones de skill e efeito**: lote D. *Feito* (ver "Feito", passo 8); falta o teste no jogo.
9. **Skill `/forja-item`**: escrita por último, a partir do que o piloto ensinou (`licoes.md` começa com
   as lições do piloto). *Feito* (ver "Feito", passo 9).
10. Atualizar `art/forge/pixel/README.md`, `art/forge/block/README.md` e `docs/PIPELINE_ARTE.md`. *Feito*
    (ver "Feito", passo 10).

Regras do projeto que valem em todos os passos: **não rodar Gradle** (o usuário compila e testa); não
fazer commit sem o usuário pedir; padrões em JSON, nunca fixos no Java; textos em pt-br primeiro; guardrails
enxutos (erro só para o que o agente não enxerga ou para regra de lore; o resto é aviso).

## 12. Viável, arriscado e inviável

| Ideia | Situação | Por quê |
|---|---|---|
| Ícone 32×32 ao lado de item vanilla 16×16 | viável | atlas de itens aceita qualquer tamanho; risco só na escala de GUI 3 (3.5) |
| 3D na mão e 2D no inventário | viável | `neoforge:separate_transforms`, conferido no código |
| Rotação livre de peças do item ou do ponto | **inviável** em modelo JSON | só um eixo e cinco ângulos por elemento. Contorno: modelar alinhado e inclinar no `display`; variar eixo entre cristais |
| Item 3D animado (partes que se mexem na mão) | fora de escopo | exigiria GeckoLib no item (`GeoItem`). Possível depois, para itens "únicos" |
| Brilho real em ponto de coleta | viável | `neoforge_data.block_light` por elemento, mais `light` no bloco |
| Brilho real em item na mão | **verificar no jogo** | mesmo mecanismo; não testado aqui |
| Vários arranjos por bloco sorteados por posição | viável | blockstate com lista ponderada (mesmo da grama) |
| Arranjo colhido coincidir com o cheio | **verificar no jogo** | depende do sorteio por posição ser estável entre estados (6.3); há fallback |
| Veio em vários blocos | viável | segmentos com `seam` e `part` decididos pelo worldgen; mundo imutável dispensa vizinhança dinâmica |
| Formação gigante (cristal de 3 blocos) | fora de escopo do bloco | elemento vai só até −16..32; fazer como estrutura de vários blocos no worldgen |
| Estado de coleta compartilhado | viável e barato | estado de bloco + tick agendado; o jogo sincroniza e salva |
| Rebrota em tempo real com chunk descarregado | arriscado / extensão | precisa de block entity com timestamp; o padrão pausa (como plantações) |
| Estado por jogador | extensão futura | block entity + pacote + renderização por jogador (6.6) |
| Bloco 32×32 | descartado | decisão 2 |
| Armadura 3D | viável, fase posterior | GeckoLib já está no projeto |
| Texturas conectadas sem depender de outro mod | viável | `getModelData(level, pos, state)` + carregador de modelo próprio (conferido no NeoForge 21.1.267). Alternativa: depender do CTM ou da Fusion (o Rechiseled usa a Fusion); descartada para não amarrar o mod |
| Família de formas com as classes vanilla | viável | `SlabBlock`, `StairBlock`, `WallBlock`, `FenceBlock`, `FenceGateBlock` só pedem modelos e blockstate |
| Coluna, viga e móvel que conectam | viável | estado pelos vizinhos; o worldgen tem que chamar a conta depois de colocar (5.7.2) |
| Sentar em banco e cadeira | viável | entidade de assento invisível (padrão dos mods de móveis) |
| Placa que balança quando alguém passa | **arriscado**, fora do piloto | precisa de block entity com renderizador animado |

## 13. Fora de escopo desta V3

NPCs; a **refatoração do motor de efeitos e habilidades** (partículas próprias simuladas no cliente,
efeitos de malha como furacão e onda de choque, rastros, explosões). Ela é a próxima rodada, com
especificação própria; esta V3 só deixa a base pronta (2.1, 7.1, 10.1 a 10.3). Também fora: água, GUI
(painéis e botões), comportamento de combate das armas, economia (preço dos itens coletados) e worldgen
(só a interface da 6.9).

## Feito

### Passo 1 — extração da cor e esqueleto compartilhado (2026-11-25)

- **`art/forge/color.py`**: recebeu, movido sem alteração de código, tudo o que era cor em `core.py`
  (OKLab, `plain`, `Palette`/`DenseRamp`/`PAL`, `TINTA`, `CHAIN_OVERRIDES`, `ramp_color`, `mix`, `shade`,
  `tint`, `lab_of`, `to_rgb`, `quantize`). `core.py` reexporta os mesmos nomes, então nenhum arquivo de
  mob mudou. A transformação de rampa derivada saiu de `Model.ramp` para `color.derive_labs` (mesmas
  operações, mesma ordem).
- Novo em `color.py` (ainda sem uso pelos mobs): `RampSet` (rampas derivadas fora de um `Model`, aceita
  também lista explícita de RGB, como pede a 3.1), `hue_rotate`, `hue_shifted` (sombra fria, luz quente;
  o giro é com sinal **por cor**, rumo ao azul ou ao laranja, porque girar −12° um laranja leva ao
  magenta, não ao frio), `darken` (cor de contorno seletivo, 3.2) e `quantize_lab` (mediana em OKLab, sem
  dithering, com máscara `keep` para preservar brilho e ponto focal).
- Esqueletos com docstring de API: `materials.py` (`SurfaceField`, `Surface`, registro `@material`),
  `elements.py` (limites conferidos do formato), `elements_render.py` (luz de bloco) e `sheets.py`, que já
  funciona (`animated_texture`, `particle_sheet`, `cycle_qa` com a regra de silhueta; limiares de mudança
  por quadro ficam para o passo 5).
- Nenhum módulo compartilhado importa de `pixel/`, `block/`, `fx/` ou `mobs/`.
- **Critério de pronto:** build de `ash_scorpion`, `espirito_cristal`, `sky_bell` e `wendigo` (os mobs V3
  atuais; a especificação ainda fala em `out/*_v3/`, nome da época anterior) antes e depois da extração:
  todos os arquivos de `out/<mob>/` idênticos byte a byte (PNGs, JSONs, `qa.txt`).

### Passo 2 — Pixel V3 (2026-11-25)

- **Motor:** `Sprite(color="free")` com cozimento próprio em `art/forge/pixel/free.py` (o modo `"ramp"` ficou
  intocado: os 8 sprites antigos que continuam no build saem idênticos byte a byte, e os 4 do lote A eram iguais aos
  instalados antes de serem refeitos). Rampas derivadas (`s.ramp`), listas de chaves ou de RGB, deslocamento de matiz,
  materiais, contorno seletivo, quantização em OKLab no fim e limpeza de órfãos por distância. `Canvas.taper` novo.
- **`materials.py`:** os 14 materiais da 3.3 implementados sobre `SurfaceField` (normal, borda, `u`/`v` ao longo e através
  do eixo, com `+v` virado para a luz), mais `wear` e `tint` comuns. `from_face_ctx` (3D) fica para o passo 3.
- **Silhuetas:** `python -m forge.pixel silhouettes <nome>` e `META["silhouette"]`; o QA compara a forma pintada com a
  escolhida (IoU). Cada item do lote tem 3 opções.
- **QA V3** (avisos): cores 12–40, contorno aberto, leitura a 1×, ponto focal (5 px), silhueta. Erros: tamanho e borda.
- **Cartão V3:** slots a GUI 2×, 3× e 4× lado a lado com vanilla (do jar) e com o ícone instalado hoje.
- **Lote A em 2D:** `guild_sword` (silhueta "reta"), `veil_staff` ("garra": duas garras de raiz seguram o cristal; lê
  como cajado, não como lança), `potion_life` ("redonda") e `travel_bread` ("filão"). QA sem erro. Os arquivos 16×16
  antigos foram para `items/_legacy/`. **Nada instalado**: os PNGs atuais continuam no jogo até o usuário aprovar.

Desvios e decisões:
1. **Quantização:** cada caixa da mediana vira a cor **pintada** mais próxima da média da caixa, não a média. A média
   misturava o contorno cinza com o couro e criava um marrom que ninguém pintou. A divisão escolhe a caixa de maior erro
   quadrático, com o matiz (a, b) pesando 2× (sem isso o vermelho do sangue invadia a rolha).
2. **Rampas sem a Tinta:** rampa da casa por nome começa na Tinta (regra da forja de mobs). Em item isso dava sombra
   quase preta; os itens usam listas de chaves (`["a", "b", "c", "d", "e"]`) ou RGB explícito. O ferro da casa para em
   "Fio" (`#a8afbb`); a lâmina usa uma rampa explícita que vai até o quase branco, porque metal polido precisa dele.
3. **Ponto focal da espada:** declarado na **guarda** (11, 20), não na ponta. Num item "simples", o encontro de couro,
   guarda e lâmina é onde o contraste cai de fato, e é o que lê no slot. Na poção, o maior contraste caiu no gargalo
   (a 8 px do líquido): ficou como aviso, para o usuário julgar no jogo.
4. Pão a 45% do quadrado envolvente (aviso no limite): filão alongado por natureza.

### Passo 3 — exportador de elementos e renderizador (2026-11-25)

- **`art/forge/elements.py`**: `to_elements` achata o `Model` (pose zero) em elementos, um por cubo, em px de modelo (a
  densidade `k=2` fica só na textura). A rotação final de cada cubo tem que ser de um eixo e num dos cinco ângulos;
  senão é erro com o nome do cubo e o ângulo. A origem da rotação sai de `(I − A) o = t`. `surface(material, rampa, ...)`
  é o `face_material` que pinta com `forge.materials` (o mesmo material do ícone); `held_model` exporta tudo (JSON,
  textura, máscara de brilho, relatório); `check` faz os erros e avisos da 4.5; `display_for` gera as perspectivas;
  `crystal` e `stump` prontos (o cristal do cajado já usa); `rock_base` e `nugget` ficam para o passo 6.
- **UV:** em vez de uma tabela fixa GeckoLib → bloco, o exportador casa os cantos de cada face por **posição** (os do
  `render.cube_quads` com os do `FaceInfo` do jogo) e resolve o retângulo e a rotação da face. A tabela que sai disso
  está em `elements.face_table()`. Ordem dos vértices e regra de UV transcritas de `FaceInfo` e `BlockFaceUV` (1.21.1)
  no docstring do módulo.
- **`art/forge/elements_render.py`**: triângulos de elementos (com rotação de elemento e `rescale`), luz de entidade, de
  bloco e brilho (`neoforge_data`), câmera ortográfica e em perspectiva. Cadeias de transformação copiadas do código
  (`ItemInHandLayer`, `HumanoidModel` pose `ITEM` = braço a −18°, `ItemInHandRenderer`, `ItemEntityRenderer`,
  `ItemTransform.apply` = `T · Rx·Ry·Rz · S`). Cartão: ícone nos slots a GUI 2×, 3× e 4× (claro e escuro) ao lado do
  vanilla; 3ª pessoa (frente, 3/4, perfil) num jogador de referência em cubos, com a espada de ferro vanilla na mão
  esquerda para escala; 1ª pessoa aproximada (FOV 70, 16:9, vanilla na esquerda); chão girando; moldura (ícone 2D);
  close 3/4 dos dois lados; silhuetas de frente e de perfil.
- **`materials.from_face_ctx`**: campo de superfície a partir do contexto de face da forja de mobs. O modelo é visto de
  frente (−Z), então a luz 2D (cima-esquerda-frente) é a do modelo (+X, +Y, −Z). `u` ao longo do eixo da **peça**
  (`span=` para a peça feita de vários cubos), `v` através do eixo dentro de cada face (+1 para a luz), luz por face
  suave (`level + relief·n·L`), porque o jogo sombreia as faces de novo.
- **Teste de orientação:** `elements_render.arrow_test()` desenha três cubos (um girado 22,5° em z pelo osso, um girado
  45° em x pelo cubo) com textura de marcas assimétricas pelos dois caminhos: **diferença máxima 0**. Limite do teste:
  ele prova que o UV exportado reproduz o mapeamento GeckoLib; a tabela `FaceInfo` em si é transcrição do código, conferida
  à mão (`north` com `uv [0,0,16,16]` aparece sem espelhar visto de fora).
- **`render.py`**: o rasterizador saiu da função interna de `render()` para `render.raster_into` (mesma aritmética),
  para o renderizador de elementos usar. Build de `ash_scorpion`, `espirito_cristal`, `sky_bell` e `wendigo` antes e depois: `out/<mob>/` idêntico byte a byte.
- **Lote A em 3D:** `guild_sword.model3d()` (11 elementos: lâmina com fio, ponta em degraus, sulco, guarda com pontas,
  cabo de couro, pomo) e `veil_staff.model3d()` (21 elementos: haste de raiz, enrolamento, colar, duas garras grandes de
  frente que abrem a 45° e voltam para dentro, duas pequenas na frente e atrás, cristal girado 45° no Y com brilho). As
  rampas viraram constantes do arquivo, usadas pelo ícone e pelo 3D. `python -m forge.pixel 3d <nome>` (o `build` de um
  `held3d` também gera o 3D) grava em `out/pixel/3d/`: `<id>.json`, `<id>.png`, `<id>_glowmask.png`, `<id>_card.png`,
  `<id>.txt`. QA sem erro nos dois; ΔE ícone/3D 0,041 (espada) e 0,077 (cajado). **Nada instalado** (passo 4).

Desvios e decisões:
1. **`display` do cajado e do `held`:** a espada usa o `handheld` vanilla composto com `Rz(−45)` (o +Y vai para a
   diagonal do sprite), com a mesma translação e escala, então fica exatamente onde fica uma espada vanilla. Para o
   cajado a rotação é outra, e a translação vanilla faria a mão escorregar pela haste. Por isso, sem `translation` na
   pose, `display_for` calcula a translação que leva a empunhadura (`grip`) ao ponto onde a mão segura o sprite vanilla
   (texel ~(3,5; 12,5)). Cajado: 3ª pessoa `[0, −90, −60]` (haste a 12° da vertical, inclinada para a frente), 1ª pessoa
   `[0, −30, 30]` (cabeça para o centro da tela), escala 0,8 e 0,6. Tudo **aproximado**: ajuste fino no jogo pelo
   `display` do `model3d()`.
2. **QA de cor média:** a comparação ícone × 3D usa o modelo **renderizado** em 3/4, não a média da textura (a textura
   pesa cada face pela área no atlas; o cajado dava ΔE 0,14 só pela haste, que ocupa a maior parte da folha).
3. **Não feito na 4.5:** o aviso "ponto focal fora da cabeça do objeto" (precisa de um `focus` 3D no arquivo; fica para
   quando a skill `/forja-item` definir a ficha). Vista de projétil (10.1) é do passo 5b.
4. **Verificar no jogo:** brilho do cristal na mão (`neoforge_data`), a pose de 1ª pessoa e se a ordem dos `display` à
   esquerda bate (o jogo nega y e z de novo na mão esquerda; segui o padrão do `handheld` vanilla).

### Passo 4 — instalação do item 3D e itens por JSON (2026-11-25)

- **`python -m forge.pixel install`** (`art/forge/pixel/__main__.py`): `held3d` grava o ícone 2D, o 3D em
  `models/item/3d/<id>.json` + `textures/item/3d/<id>.png` e `models/item/<id>.json` com
  `neoforge:separate_transforms` (base = 3D; `gui` e `fixed` = `item/generated` com o ícone; `META["icon_in"]`
  muda a lista). Antes de copiar, o 3D passa de novo pelo `elements.check` (coordenadas, rotação, UV,
  `translation`/`scale`, textura no atlas de itens): com erro, nada do item é instalado e o comando sai com 1.
- **`src/main/resources/oldstories_items.json`**: `{"tab_icon", "items": [{"id", "stack", "kind", "class"?}]}`,
  regenerado sempre completo a partir de todos os arquivos de `items/` (menos `effect`, que não é item), como o
  `oldstories_blocks.json`. `META["stack"]` (padrão 64 em `item`, 1 nos outros; `potion_life` ganhou 16, o
  valor que estava no Java).
- **`ModItems.java`** lê o arquivo e registra tudo; os campos estáticos sumiram (ninguém os usava fora do
  próprio `ModItems`). `class` cai num `switch` em `ModItems.create`, hoje sem casos (a `harvest_tool` entra
  no passo 6); classe desconhecida vira item comum com aviso no log. Aba criativa: ícone buscado no registro
  pelo id de `tab_icon` (livro se não existir), não mais `GUILD_SWORD`.
- **Lang:** o `install` junta `item.oldstories.<id>` com `forge.lang.merge`. Os 6 ícones de skill e o
  `veil_crystal_ore` ganharam `name_en` no META, e a skill recebe o prefixo "Ícone: "/"Icon: ", para o
  install não sobrescrever os textos que já estavam no jogo (conferido: lang idêntico depois do install).
- **Instalado:** lote A (`guild_sword`, `veil_staff` em 3D; `potion_life`, `travel_bread` em 2D 32×32). As
  versões 16×16 que estavam instaladas (fora do git) foram copiadas para `art/forge/out/pixel/_installed_before_v3/`;
  as fontes delas estão em `items/_legacy/`.

Desvios e decisões:
1. **`gui_light: "front"` no modelo de fora:** a especificação não pedia. O `GuiGraphics` decide a luz do ícone
   pelo `usesBlockLight()` do modelo **de fora** (o `SeparateTransformsModel.Baked`), que vem do `gui_light`
   dele, e o padrão é `side` (luz de bloco). Sem isso o ícone 2D sairia sombreado como bloco no inventário.
2. **Partícula = ícone 2D** (`textures.particle` no modelo de fora), em vez de um pedaço do atlas do 3D.
3. **Conferido no código:** `item/generated` aninhado numa perspectiva funciona (`UnbakedGeometryHelper.bake`
   trata o `GENERATION_MARKER` antes de cair nos elementos); os nomes de perspectiva são os
   `getSerializedName` do `ItemDisplayContext`, que o instalador valida.
4. **Verificar no jogo:** ícone no inventário e na moldura, espada e cajado na 1ª e na 3ª pessoa, no chão,
   brilho do cristal do cajado na mão (`neoforge_data`), pilha da poção (16) e o nome dos itens. Ajuste de
   pose volta para o `display` do `model3d()` e se reinstala.

**Teste do lote A no jogo (2026-11-25):** aprovado pelo usuário: ícone na moldura bom e brilho do cristal na
mão funciona (`neoforge_data` em item na mão confirmado). Único ajuste: o cajado tomava boa parte da visão em
1ª pessoa. O `model3d()` do `veil_staff` passou a sobrescrever `firstperson_righthand` com escala 0,42 (era
0,6) e rotação `[0, -30, 12]` (era `[0, -30, 30]`, cabeça menos inclinada para o centro); a translação continua
calculada pela empunhadura. Reinstalado; falta o usuário conferir a nova pose.

### Passo 5 — texturas animadas e folha de partícula (2026-11-25)

- **Autoria:** `META["animate"] = dict(frames, frametime, interpolate, hold | order, flipbook)`; o `build(t)` (e o
  `model3d(t)` do held3d) recebe `t = i/frames`. `hold` = ticks em que o quadro 0 fica parado antes dos outros
  (vira a lista `frames` do `.mcmeta`, então quadro repetido não ocupa espaço na folha); `order` dá a lista à mão.
- **Ícone (`pixel/free.py: bake_frames`):** os quadros são cozidos sem quantizar e quantizados **juntos** (uma
  paleta para o ciclo inteiro); sem isso a parte parada trocaria de cor entre quadros e piscaria. Depois, limpeza
  de órfãos por quadro. Saída: `<id>_anim.png` + `.png.mcmeta` + `<id>_anim.gif` (velocidade do jogo).
- **3D (`held3d.animate3d`):** `model3d(t)` por quadro; a geometria tem que ser idêntica (erro se mudar: só a
  textura anima). A textura do 3D não é quantizada, então os texels parados são iguais em todos os quadros.
  Saída: `3d/<id>_anim.png` + `.mcmeta` e `3d/<id>_anim3d.gif` (close 3/4 animado).
- **Install** copia a folha e o `.mcmeta` (`pixel/__main__._copy_texture`) e apaga um `.mcmeta` velho quando o
  item deixa de ser animado.
- **`materials.glint_band` + `crystal(glint=fase)`:** faixa inclinada atravessando o eixo da peça em `u = fase`;
  o mesmo campo no ícone e no 3D. O núcleo é luz pura e a borda escurece um pouco: no ícone o cristal já é quase
  branco, e o brilho só lê por contraste.
- **QA de ciclo (`sheets.cycle_qa`):** erro se o último quadro não emenda no primeiro (mesma regra da água:
  `> 2,2 × passo médio + 1`) ou se a forma sai da silhueta do quadro 0; aviso se nada muda (`< 0,05`) ou se ferve
  (`> 8` de mudança média de RGB por quadro). `flipbook=True` (partícula) desliga silhueta e fervura.
- **Peças:** `potion_life`: onda de ±1 px correndo na superfície, 4 quadros, 8 ticks cada (0,69/quadro).
  `veil_staff`: brilho que corre no cristal da base à ponta, quadro 0 parado 50 ticks e 5 quadros de 2 ticks
  (ícone 0,42/quadro, 3D 1,86/quadro). `veil_spark`: 8 quadros 16×16, cruz ciano que acende rápido e apaga devagar,
  exportada em `out/pixel/particles/veil_spark/` no layout de `assets/oldstories/` (`textures/particle/*.png` +
  `particles/veil_spark.json`), **sem instalar** (nada no jogo usa ainda).
- QA sem erro. Instalados: poção e cajado (ícone e 3D). Espada, pão, ícones de skill e o 3D da espada saíram
  idênticos byte a byte depois da mudança no motor.

Desvios e decisões:
1. **Brilho do cajado também no ícone**, não só no 3D: o critério de pronto fala do cajado animado, e no
   inventário o que aparece é o ícone. No ícone é sutil (o cristal pintado já é quase branco), de propósito.
2. **`veil_spark` leva avisos do QA de item** (2 cores no quadro 0, sem foco): são regras de ícone que não se
   aplicam a uma faísca; ficaram como aviso.
3. **Verificar no jogo:** a onda da poção e o brilho do cajado na mão e no inventário; se o brilho ficar fraco ou
   forte demais, mexer em `glint_width` ou no `hold`.

**Teste das animações no jogo (2026-11-25):** a poção ficou boa, mas não faz sentido o líquido mexer com o
jogador parado; o brilho que corre no cristal do cajado ficou abrupto (uma faixa passa rápido e some, o cristal
"fica igual") e o usuário esperava luz que pulsa, como o halo do `sky_bell`.

- **Poção, feito:** `META["animate"]["when"] = "moving"`. O install grava a textura parada (quadro 0) em
  `potion_life.png`, a folha animada em `potion_life_moving.png` (+ `.mcmeta`, `frametime` 4) e um override no
  modelo com o predicado `oldstories:moving`, que troca para `models/item/potion_life_moving.json`. A propriedade
  é genérica (`ItemProperties.registerGeneric` em `OldStoriesClient.registerItemProperties`): 1 quando a entidade
  que segura o item andou mais de 0,02 bloco desde o tick anterior (posição atual menos `xo/yo/zo`, então vale
  para outros jogadores e mobs também). No inventário o jogo passa o jogador como entidade, então a poção da
  hotbar também balança andando. Moldura e item no chão: parada. Verificar no jogo.
- **Cajado, decisão do usuário:** duas cópias do mesmo item para comparar no jogo; a ideia é reservar o halo
  para itens especiais ou de fim de jogo (para nem tudo brilhar demais) e usar a variação de textura nos outros.
  Se o pulso na textura não ficar bom, fica só o halo. O brilho que corre (glint) saiu dos dois (continua em
  `materials.glint_band`, sem uso).
  - **`veil_staff` (halo):** textura parada; o brilho é desenhado pelo próprio modelo do item.
    `elements.halo_model` gera cartões cruzados (planos XY e ZY, como os cartões de halo do `sky_bell`) em volta
    do cristal, duas camadas (raio 6,2 e 3,4 px, que somam no centro); `elements.halo_texture` faz a luz suave
    (degradê no RGB e no alfa) em 24 quadros interpolados de 5 ticks: 3 respiros de ±18% e uma onda +35% por
    ciclo de 6 s ("brilha, e às vezes um pouco mais"). Instalado como `neoforge:composite` na base do
    `separate_transforms`: filho `body` (o 3D) e filho `halo` com `render_type: oldstories:glow`, registrado em
    `OldStoriesClient.registerNamedRenderTypes` como `RenderType.eyes` sobre o atlas de blocos (aditivo, sem
    profundidade: o cajado na frente esconde a luz atrás dele). O `display` foi para o composite (o jogo lê as
    transformações dele, não dos filhos). Sem Java por item; aparece na mão e no chão, não no inventário nem na
    moldura (lá o modelo é o ícone). Prévia aproximada em `out/pixel/3d/veil_staff_halo_preview.png`.
  - **`veil_staff_pulse` (textura):** `items/veil_staff_pulse.py` reaproveita o `veil_staff` inteiro e só passa
    `pulse=` ao material `crystal` (novo parâmetro: a luz de dentro do cristal sobe e desce, mais no núcleo que nas
    facetas), com a mesma curva do halo, no ícone e no 3D, 24 quadros interpolados (`interpolate` vale porque só a
    cor muda). Depois do teste, um dos dois sai.
  - Desvios: (1) o halo do `sky_bell` é um sprite virado para a câmera (`HaloLayer`); no item são cartões fixos
    cruzados, porque desenhar billboard na mão exigiria Java de renderização em 1ª e 3ª pessoa. De um ângulo
    rasante um cartão vira linha; o outro cobre. (2) Raio máximo ~6 px: o elemento não passa de 32 no eixo Y e o
    cristal está em y≈25,6 no espaço do item. **Verificar no jogo:** se o aditivo aparece (luz somada, não um
    quadrado translúcido), intensidade e tamanho, e o pulso do outro cajado.

**Veredito do usuário (2026-11-25):** os dois cajados aprovados, para usos diferentes; nenhum sai.
- **Pulso na textura** (`veil_staff_pulse`): o jeito padrão de um item mágico parecer vivo.
- **Halo** (`veil_staff`): vira **efeito de encantamento**. A ideia é poder colocar uma pedra encantada num
  equipamento, e aí ele brilha. Não implementado. Caminho provável: o halo deixa de ser fixo no modelo e passa a
  ser escolhido por um componente de dados do item (o encantamento), com um override de modelo, como o
  `oldstories:moving` da poção. A forja já gera o modelo com halo separado (`<id>_halo.json`), então cada item
  poderia ter as duas versões. Decidir na fase de encantamentos/equipamento.
- Poção que só balança andando: aprovada.

### Passo 5b — projétil com modelo: feito e desfeito (2026-11-25)

Feito (`veil_bolt` como item 3D, dado sincronizado no `SpellProjectile`, `SpellProjectileRenderer`, campos
`model`/`model_scale`/`model_spin` na skill) e **desfeito no mesmo dia** por decisão do usuário. Tudo voltou ao
estado do passo 5: o Projétil Arcano é só partículas, de novo.

Por quê (lições, valem para a forja de efeitos):
1. **Projétil de skill não é item.** Fazer o modelo passar por um item obrigou a gerar ícone, pose na mão, no chão
   e na moldura, e a registrar o item no criativo: trabalho inútil para algo que nunca vai estar no inventário.
   Se um projétil precisar de modelo, ele é um modelo avulso carregado pelo Java, sem item.
2. **A 2 blocos por tick (~40 blocos/s) nenhum modelo aparece.** O que se lê num projétil rápido é o **rastro**
   no caminho, não o objeto. O visual do Projétil Arcano passa para a forja de efeitos V2.
3. Antes de desenhar a peça, perguntar como ela vai ser vista no jogo (velocidade, distância, tempo na tela).

O passo 5b sai da ordem desta V3 (seção 11) e as seções 10.1 e 10.3 ficam sem efeito.

### Passo 6 — pontos de coleta (2026-11-25)

**Forja** (`art/forge/block/node.py`, ligada ao `python -m forge.block build|install`):
- `kind="node"`: o arquivo define `arrangements(m, stage, index)` com o `Model` da forja (k=2, cor livre),
  autorado no chão com a frente para o norte e a origem no centro do chão. Sai um modelo de elementos por
  estágio × arranjo (`models/block/node/<id>_s<s>_a<a>.json` + textura própria em `textures/block/node/`),
  pai `block/block`, `render_type` cutout, sem AO.
- `kind="seam"`: o arquivo define `segment(m, stage, seam, part)`; a forja põe a placa da fenda (textura
  recortada 16×16 desenhada por `crack_texture`, uma por direção × posição) e gera 4 direções × 4 posições ×
  estágios. `seam_points`/`seam_taper` dão onde pôr os cristais. `seam=none` desenha como `h`.
- Blockstate com as 48 (ponto) ou 960 (veio) combinações; orientação por `x`/`y` do blockstate; em cada
  combinação, a lista ponderada dos arranjos do estágio, na mesma ordem e com os mesmos pesos em todos os
  estágios. Estágios que o ponto não usa apontam para o estágio 0.
- `elements.rock_base` e `elements.nugget` prontos; `elements.check(atlas="block")`.
- O install escreve também `harvest_node/<id>.json` (de `META["harvest"]`), `loot_table/harvest/<id>.json`
  (de `META["loot"]`) e a tag de bloco `oldstories:harvest_nodes`; o arquivo do bloco é a fonte única.
- Cartão `<id>_card.png`: estágios × arranjos sobre pedra vanilla, e a primeira peça no chão, na parede (norte
  e leste) e no teto; no veio, uma fenda de 4 segmentos na parede (h, d1, v; cheia e colhida).
- **5.6 corrigido:** loot tables em `data/oldstories/loot_table/` (singular); a pasta `loot_tables/` foi apagada.

**Java:** `block/HarvestNodeBlock` (stage, face, facing; coleta no `useItemOn`, loot com jogador e ferramenta no
contexto, XP, som, efeito, rebrota por tick agendado e tique aleatório como rede de segurança para ponto colhido
sem tick), `block/SeamNodeBlock` (+ seam, part), `harvest/NodeShapes` (formas por estágio e arranjo, giradas para
as 12 orientações, cache), `harvest/HarvestNode` (loader `oldstories/harvest_node`), `harvest/HarvestEvents` +
anexo `HARVEST_SESSION` (canalização e cancelamentos da 6.6), `harvest/HarvestToolItem` (`"class": "harvest_tool"`),
`client/HarvestSparkle` (6.8). `ModBlocks` registra `node`/`seam` com `dynamicShape` (a forma depende da posição).

**Lote B instalado:** `veil_druse` (3 estágios, 3 arranjos com pesos 2/2/1, luz 6/1/3), `veil_seam` (3 estágios),
`iron_outcrop` (com colisão, 2 arranjos), `field_herb` (virou ponto de coleta: mão livre, 2 arranjos),
`stained_rock` (rocha indicadora, `cube_all`), `harvest_pick` (held3d, nível 1, tag `harvest_tools/pickaxe`) e o
efeito `oldstories:crystal_harvest` (forja de efeitos atual, id definitivo). QA sem erro.

Desvios e decisões:
1. **Forma por arranjo, não só por estágio:** com uma caixa por estágio, o contorno de seleção mostraria
   cristais que não estão ali. O Java refaz a conta do jogo para saber qual arranjo foi desenhado
   (`LegacyRandomSource(Mth.getSeed(pos)).nextLong()`, como o `WeightedBakedModel`, conferido no código:
   `ModelBlockRenderer` semeia com `state.getSeed(pos)`, que não depende do estado). Por isso o JSON tem
   `"shapes": {"<estágio>": [[caixas do a0], [caixas do a1], ...]}` e `"weights"`; no veio a chave é
   `"<estágio>.<seam>.<part>"`. A mesma conta mostra que o arranjo coincide entre estágios: **verificar no jogo**.
2. **Nível da ferramenta por tag** (`oldstories:harvest_tier/<n>`, o maior n vale), escrita pela forja de pixel a
   partir de `META["harvest"] = dict(tool, tier)` do item, junto com `harvest_tools/<tipo>` e `harvest_tools`.
3. **Brilho só nas pontas** dos cristais (`neoforge_data` nos degraus da ponta): o corpo inteiro aceso ficava
   chapado, sem volume.
4. **`cluster` não dá erro ainda:** `veil_cluster` e `veil_crystal_vein` continuam instalados até o lote B ser
   aprovado (10); o build só avisa.
5. **Erva:** loot provisório `minecraft:wheat_seeds` (não há item de erva). Os arquivos da erva em cruz
   (`textures/block/field_herb.png`, `models/block/field_herb.json`) foram apagados.
6. **Fora do piloto:** barra de progresso na mira (só partícula, som e braço balançando) e o cache por chunk da
   cintilância (varredura simples de 17³ a cada 10 ticks).
7. `stained_rock` usa o motor de blocos atual (cor livre dos blocos é o passo 7); aviso de 15% de órfãos.
8. **Verificar no jogo:** sentido das diagonais `d1`/`d2` vistas de frente da parede; contorno de seleção igual
   ao arranjo desenhado; brilho das pontas; pose da picareta (usa a pose da espada).

Roteiro de teste (modo criativo para pôr, aventura para colher):
- `/give @s oldstories:harvest_pick`
- `/setblock ~ ~ ~2 oldstories:veil_druse[face=floor,facing=north,stage=0]` (e `face=wall` ao lado de uma
  parede, `face=ceiling` sob um teto); ver os 3 arranjos em posições diferentes.
- `/setblock ~ ~1 ~2 oldstories:veil_seam[face=wall,facing=north,seam=h,part=end_a]` e vizinhos `mid`, `end_b`.
- `oldstories:iron_outcrop` (colisão), `oldstories:field_herb` (mão vazia).
- Coleta: clique direito, 2 s parado olhando; andar, trocar de item, levar dano ou entrar em combate cancela.
  Os tocos do estágio 1 têm que estar onde estavam os cristais.
- Rebrota rápida: trocar os `ticks` em `data/oldstories/oldstories/harvest_node/<id>.json` (ex.: 100) e `/reload`.

### Passo 6, revisão — renascimento por âncora e veio decorativo (2026-11-25)

Veredito do usuário no jogo: usabilidade (canalização, mensagens, picareta) aprovada; ferro excelente; drusa
"parecia um foguete"; erva e veio precisavam de mais cuidado. E dois conceitos estavam errados. **Decisões (não
rediscutir):**

1. **O ponto some ao ser colhido** (minério e cristal não deixam base nem toco) e **renasce em outro lugar**,
   sorteado num **raio fixo em volta da âncora** (a posição original). Nunca em volta do último lugar: senão os
   pontos andariam e umas áreas acumulariam por sorte enquanto outras esvaziariam.
2. O sorteio respeita a **categoria do hospedeiro** (lista `hosts` da regra), as **faces permitidas** (chão,
   parede, teto) e só aceita lugar **alcançável a pé** (teto alto nunca), fora de região de construção e fora da
   vista dos jogadores.
3. **Minério nasce maduro** (não faz sentido minério crescer). **Erva nasce broto, cresce e só se colhe madura.**
4. **Só o que aponta para fora da pedra é interativo.** O veio colhível (`veil_seam`, rachadura em segmentos)
   saiu. No lugar, uma **rocha com veio decorativa** (`veil_vein_rock`, não se colhe).
5. **Veio como pista (1 + 2 + 3):** o veio indica a ÁREA, não o lugar (o worldgen espalha veios pela área das
   âncoras, mais densos onde a área é rica); há **pistas falsas** nos dois sentidos (veio sem minério perto,
   minério sem veio); e o ponto, ao nascer, **acende o veio mais próximo** (`lit=true`: fenda clara, luz 4,
   faísca rara), que apaga quando ele é colhido. Anotadas para depois: prospecção como habilidade (pulso que
   mostra a direção) e raio/densidade por área no worldgen.

O que mudou:
- **Forja (`node.py` reescrito):** só `kind="node"`. `stages` = estágios de crescimento, o último é o maduro;
  `harvest.grow` = duração de cada estágio antes do maduro (len = stages − 1); `harvest.respawn` = `radius`,
  `delay` (mín, máx em ticks), `faces`, `hosts` (ids ou `#tags`), `hidden`, `vein`, `vein_radius`. Estágios
  além dos usados desenham o maduro. Cartão: estágios × arranjos sobre o hospedeiro do `preview_host`, o maduro
  nas faces permitidas e um close de dois lados. Novo `kind="vein"` em `model.py` (faces `all` e `lit`,
  blockstate `lit=false|true`).
- **Java:** `harvest/HarvestWorld` (SavedData por dimensão, `data/oldstories_harvest.dat`): âncoras dos pontos
  renascidos, renascimentos pendentes com hora em tempo de jogo (o relógio corre com o chunk descarregado; o
  ponto nasce quando a área da âncora carrega), veios acesos. Sorteio: até 40 tentativas por segundo e por
  pendência; sem lugar, tenta de novo em 10 s. Alcançável = existe lugar de pé (chão firme e 2 de ar) a até
  3 blocos na horizontal e entre 4 abaixo e 1 acima, com o olho a até 4,5 blocos do ponto e linha livre. Fora
  da vista = ninguém a menos de 6 blocos e ninguém olhando (cone de ~70°) com linha livre até 48 blocos.
  `HarvestNodeBlock`: só colhe maduro (`oldstories.harvest.immature`), remove na coleta e agenda o renascimento;
  `onRemove` esquece o ponto tirado sem coleta (criativo, comando: não renasce); posto à mão já nasce maduro;
  crescimento por tick agendado com tique aleatório de reserva. `block/VeinRockBlock` (`lit`). Saíram
  `SeamNodeBlock` e o veio de `NodeShapes`.
- **Arte:** `veil_druse` refeita (cacho em leque, cristais inclinados para fora, alturas desencontradas, ponta em
  bisel deslocada para fora, um cristal octogonal por arranjo, brilho só nas pontas; 1 estágio, 3 arranjos);
  `iron_outcrop` com 1 estágio (visual igual); `field_herb` refeita (roseta de quatro folhas com nervura, caules
  com nó e par de folhas, espiga de grãos alternados com barba; broto, crescendo, madura); `veil_vein_rock` nova.

Desvios e decisões:
1. **Ponto posto pelo worldgen ou à mão é a própria âncora** e não acende veio ao ser posto (só ao renascer). A
   sessão de worldgen (6.9) passa a colocar âncoras e veios; avaliar se ela também acende o veio mais próximo
   na colocação inicial.
2. **Raio 3D** (esfera): pontos de caverna podem renascer um andar acima ou abaixo, se alcançável.
3. **Herb:** hospedeiros grama e terra; o loot continua provisório (`wheat_seeds`).
4. **Verificar no jogo:** colher e ver o ponto sumir; esperar o renascimento (para testar rápido, baixar
   `delay_min`/`delay_max` no `harvest_node/<id>.json` e `/reload`); que ele nunca nasce na sua frente nem no
   teto alto; o veio acender perto do ponto novo e apagar na coleta; a erva crescer (baixar `grow`) e recusar a
   coleta antes de madura.

**Teste no jogo da revisão (2026-11-25):** renascimento, âncora, alcance e veio aceso funcionam (as drusas
renasciam no teto de fora da sala de teste, que era um lugar válido). Ajustes pedidos e feitos:
- **Vista:** a regra de "não nascer na frente de alguém" agora só olha jogadores a até `seen_range` blocos
  (padrão 20, no `respawn` do JSON; era 48) e a proximidade mínima caiu de 6 para 4 blocos.
- **Drusa com colisão** (`collision=True`).
- **Faísca do ferro** trocada de `wax_off` (lia como pólvora preta) para `electric_spark`.
- **Drusa, terceira versão** (a segunda parecia mamadeira: corpo quadrado e liso, ponta redonda clara, e no
  escuro o corpo apagava): seção chanfrada (dois prismas cruzados que giram juntos num eixo), corpo em dois gomos
  com quebra para fora, ponta em três degraus deslocados (bisel), lascas pequenas em volta da base; corpo com
  **luz parcial** (tag nova `light:<n>` no `forge.elements`, aqui 9) para não sumir no escuro, ponta acesa (15).
  Aviso aceito: uma ponta inclinada a 45° passa 1 px da borda do bloco.

### Passo 7 — blocos V3, lote C (2026-11-25)

**Motor** (`art/forge/block/core.py`):
- `Tile(color="free", material=..., max_colors=..., hue_shift=...)`: as operações de sempre (`patches`, `fill`,
  `blob`, `mark`, `speckle`) com a rampa vinda de `forge.color.RampSet` (nome da casa, lista de chaves, rampa
  derivada em `t.rs.ramp(...)` ou RGB) e posição contínua; `bake` amostra em OKLab com deslocamento de matiz e
  quantiza a face no fim (`quantize_lab`, cor forçada fica exata). O modo `"ramp"` ficou idêntico: build de
  todos os outros blocos antes e depois, `out/block/` igual byte a byte (só o lote C mudou).
- Técnicas da 5.3: `TileCanvas.clusters` (ruído de duas escalas em níveis de população igual, pedaços menores
  que `min_size` absorvidos pelo vizinho), `patches(chips=, cracks=, notch=)` (lasca de 2 texels num canto e
  rachadura de 2 a 3 texels, sorteadas por peça), `patches(joint="deep")`, `TileCanvas.grain_lines` (veio
  contínuo e ondulado, fase por tábua) e `Tile.vary`. `META["variants"]` (2 a 4, `variant_weights`) com
  `build(variant)`, texturas e modelos `<nome>_v<i>` e blockstate ponderado (`model.py`, `__main__.py`).
- Bug corrigido: `bricks(bw=16)` e `planks(cuts=0)` não tinham junta vertical (a peça da largura do tile encosta
  em si mesma na volta e o label não muda); o corte agora é marcado à mão. Larguras menores não mudam.

**Prévias e QA (5.4):** cartão V3 com as variantes e a versão de antes, parede 3x3 com as variantes sorteadas como
no jogo (`preview.variant_at`, conta do `WeightedBakedModel` conferida no código), parede 5x5 ao lado de pedra,
ardósia e carvalho vanilla, parede a 25% e a cena. QA: faixa de cores por material, órfãos até 25% na cor livre,
**repetição 16** (aviso acima de 0,08).

**Lote C instalado** (versão anterior em `art/forge/out/block/_installed_before_v3/`):
- `imperial_brick`: tijolo fino e comprido (16x4, fiada corrida), pedra cinza-azulada (Ferro derivado), junta
  funda, tom por tijolo, lascas, rachaduras e aglomerados; 10 cores, 3 variantes, repetição 0,022.
- `archipelago_plank`: quatro tábuas de 4x16 com um corte cada, madeira clara desbotada (Couro → Pergaminho velho
  com menos croma), veio ondulado, cavilha perto de metade dos cortes, nó só na variante 2; 8 cores, 3 variantes,
  repetição 0,022. QA sem erro e sem aviso nos dois.

Desvios e decisões:
1. **Referências (5.1):** a busca na web sobre Create, Chipped, Rechiseled, Macaw's, Supplementaries e Quark não
   trouxe nada mensurável. As regras do README saíram de medidas das texturas vanilla do jar (cores, faixa de
   brilho, aglomerado, órfãos, repetição), mais os princípios gerais desses mods.
2. **Repetição 16 não é autocorrelação:** numa parede de um tile só a autocorrelação no período 16 é 1 por
   definição, e a versão "toda a energia de período 16" acusava qualquer pedra amorfa (vanilla 0,71). A medida
   ficou a fração da variância no **harmônico fundamental** do tile (o que se vê como grade de longe). Vanilla de
   0,002 a 0,065; limiar 0,08. O `veil_vein_rock` dá 0,11 (o veio é distintivo de propósito), mas é bloco
   antigo e não passa por essa checagem.
3. **Órfãos:** o limite de 10% do modo antigo acusaria o próprio vanilla (13% a 26%); na cor livre virou 25%.
4. **Formato do tijolo:** 16x4 em vez do 8x4 antigo (lia como chuvisco) e do 16x8 (é a pedra lavrada do vanilla).
   Decisão de gosto minha, para o usuário julgar no jogo.
5. `cluster` continua só com aviso: `veil_cluster` e `veil_crystal_vein` saem quando o lote B for aprovado.
6. `stained_rock`, `imperial_pillar`, `mold_table`, `white_sand` e o veio continuam no motor antigo (fora do
   lote C).

**Verificar no jogo:** parede grande de cada um (a grade some? as variantes trocam de verdade por posição?), de
perto e de longe, ao lado de pedra e carvalho, e a cor do tijolo (azulado demais?) e da tábua (rosada demais?).
Para comparar com a versão antiga: `art/forge/out/block/_installed_before_v3/`.

**Teste no jogo (2026-11-25):** nota 5–6. Os blocos não ficaram feios, e a tábua ficou boa, mas o resultado é
básico demais e sem ar de fantasia. O que falta são **formas** (toras com ponta redonda, colunas, cercas,
parapeitos, lanternas, trepadeira, móveis) e texturas conectadas. Isso entrou nesta V3 como decisão 14 e seção
5.7, e o passo 7 continua em 7b a 7e (seção 11). Faltou também, por erro meu, o tipo `elements` da 5.5, que virou
o `shape` do 7b. A textura V3 do lote C fica como a pele das peças.

### Passos 7b a 7e — o motor das formas (2026-11-25)

Feitos numa sessão só, a pedido do usuário ("validar o motor de criação de blocos"). O produto é o motor; as peças
são casos de teste (lote C2).

**Forja** (`art/forge/block/`):
- **`pieces.py`** (novo): o construtor das peças 3D `shape`, `pillar`, `beam` e `connected` sobre o `Model` da forja
  de mobs e o exportador de elementos (`to_elements`, `check(atlas="block")`, `node.shape_boxes`), um modelo por
  chave (face × variante, ou parte da conexão) em `models/block/piece/`, blockstate por kind, `shapes` por chave em
  `oldstories_blocks.json`. Também `skin()` (pele de bloco amostrada pela posição, contínua com o bloco cheio),
  `decal()` (emblema numa face, 1 pixel do sprite por texel, com desgaste e borda descascada) e `caps()`.
- **`parts.py`** (novo): `board`, `plank_panel`, `deck`, `post`, `turned`, `log`, `staves`, `hoop`, `bracket`,
  `chain`, `cage`, `pane`, `roof_cap`, `legs` (reta, A, X), `molding`, `fluted`, `rivets`, `nails`, com desenho
  ASCII no docstring e paletas da casa.
- **Materiais** (`forge/materials.py`): `end_grain`, `painted`, `plaster`, `glass_block`, `metal_forged` e `bark`.
  `forge.elements.surface` ganhou `extra=` (campo por face para o material: o raio dos anéis) e passa o alfa do
  material; `elements_render.draw` ganhou `dim=` (luz baixa). Os dois sem mudança de comportamento para quem não usa.
- **Autocrítica:** erro para elemento solto no ar (cadeia de contatos até o hospedeiro), faces coplanares sobrepostas
  (z-fighting), limites do formato e estado sem modelo; aviso para k=2 em peça grande, silhueta a 6 blocos, contraste
  contra pedra/tábua V3/reboco, cores e elementos. **Cartão da peça** com as partes, os 3 fundos, 6 e 16 blocos de
  dia e com luz baixa e a conexão montada. O QA de z-fighting pegou erros reais nas primeiras versões (barra × chapa
  do suporte, elo × remate, montantes × vidro da gaiola, pernas × saia da mesa).
- **`family.py`**: `META["family"]` gera as formas copiando os blockstates e modelos vanilla do jar (estrutura exata
  do jogo) com o nome e a textura trocados; laje vertical própria. Tags `walls`, `fences`, `wooden_fences`,
  `fence_gates` no install. `<nome>_family_card.png` renderiza os modelos gerados resolvendo os pais vanilla.
- **`climber.py`**: o `vine.json` do jogo com o modelo trocado; placa a 0,8 px sem tint.
- **`ctm.py`**: camadas `pattern` (folha 16N × 16M) e `connect` (5 desenhos, método compacto), `connect_set`,
  `material_tile`, a conta dos quadrantes emulada em Python para a prévia e a vitrine, e o teste de orientação
  (`python -m forge.block ctmtest`): setas para cima e pedaços avançando para a direita e para baixo nas 4 paredes e
  no piso, borda só no perímetro. Conferido.
- **`scene.py`** (cena de vários blocos, ortográfica ou em perspectiva, vidro misturado por alfa) e **`showcase.py`**
  (`python -m forge.block showcase c2` → `out/block/showcase_c2.png`).
- `RECEITAS.md` (placa, luz, coluna e viga, família, móvel, cerca e parapeito, trepadeira, vidro e parede) e a seção
  nova do `README.md`.

**Java:** `block/ShapeBlock` (face × facing, colocação pela face clicada e depois pelo olhar, só as faces
desenhadas), `PillarBlock`, `BeamBlock` (eixo X/Z), `ConnectedBlock` (facing + parte, sentar), `PieceShapes`
(formas por chave, giradas em Y, variante pela mesma conta do `WeightedBakedModel`), `PieceParts`, `Connecting`
(`connectionState` + `refresh` para o worldgen), `VerticalSlabBlock`, `ClimberBlock` (VineBlock sem crescer),
`entity/SeatEntity` (registrada em `ModEntities`, `NoopRenderer` no cliente), `client/render/CtmModel` (carregador
`oldstories:ctm` registrado em `ModelEvent.RegisterGeometryLoaders`; `getModelData` lê os 8 vizinhos de cada face,
`getQuads` escolhe entre quads já assados com `BlockModel.bakeFace`, posição pela inversa de
`BlockElement.uvsByFace`). `ModBlocks` registra os tipos novos; família pelas classes vanilla com
`Properties.ofFullCopy` do bloco base (que vem antes no arquivo). **Nada compilado** (regra do projeto).

**Lote C2 instalado:** `smith_sign`, `wall_lantern` (luz 14), `imperial_column`, `dark_log_pillar`, `dark_log_beam`,
família do `imperial_brick` (laje, escada, laje vertical, muro) e do `archipelago_plank` (laje, escada, cerca,
portão), `wooden_railing`, `tavern_table`, `tavern_bench` (senta), `ivy`, `half_timber` (padrão 2×2 + borda),
`clear_glass` e `town_plaster` (o fundo "reboco" dos cartões). QA sem erro em todos; `oldstories_blocks.json` com
33 blocos.

Desvios e decisões:
1. **`shape` sem rotação X:** a especificação mandava reusar a orientação do `node` (o modelo do chão deitado na
   parede pelo blockstate). Trocado por **um desenho por face** (`model(m, face, variant)`) e só rotação Y: o suporte
   muda com a face (lanterna de parede tem braço, de teto teria corrente), e desenhar a placa "deitada no chão" para o
   jogo levantar era contraintuitivo. Formas giram só em Y (`PieceShapes`).
2. **Silhueta:** "área a 1/4 com menos de N texels" acusava a placa (12 × 7 px dá 5 texels a 1/4) e zerava o banco
   (assento de 2 px). Virou a peça renderizada na escala de 6 blocos (57 px/bloco): área < 120 px ou menos de 3 tons.
3. **Quantização da textura da peça** a 40 cores (`META["max_colors"]`): a cor livre contínua dava 70 a 137 cores
   por textura.
4. **Material `bark`** (não pedido): `wood` em k=1 deixava a casca chapada com manchas.
5. **Peça do meio "apoiada":** no `connected`, o QA de elemento solto aceita o lado do vizinho (a mesa emendada não
   tem perna no meio).
6. **Vidro em modelo de elementos é opaco** (o jogo recorta alfa < 0,5): `pane` serve a janelinhas opacas dentro de
   peças; vidro translúcido de verdade é `ctm` com `render_type` translucent.
7. **Família usa a variante 0** da textura; a laje vertical é meia só (sem laje vertical dupla); o portão usa
   `WoodType.OAK` (sons de madeira).
8. **Sentar:** entidade de 0,1 bloco que nasce em `seat_height - 0,1` (o ponto de veículo do jogador é 0,6 abaixo):
   altura **aproximada**, verificar no jogo. Não é salva (`noSave`).
9. **Hera não é escalável** (não está na tag `climbable`); fácil de mudar se o usuário quiser.
10. **Reboco recalibrado** contra a repetição 16 (só a mancha pequena, 3 variantes: 0,077).
11. **Sobreposição de camadas do ctm** (padrão + borda na mesma posição) é o mesmo truque da sobreposição da grama
    vanilla (quads coplanares desenhados em ordem). **Verificar no jogo** que não pisca.

**Crítica escrita (lote C2):**
- *Placa:* lê como placa pendurada com uma bigorna de longe; o mais genérico é a tábua (chanfro só na frente); com
  mais uma passada, emblema com 2 tons de tinta e a tábua um pouco mais grossa nas bordas.
- *Lanterna:* lê como lanterna de ferro acesa, de dia e de noite; o vidro aceso é pequeno entre as barras; daria
  um vidro mais largo e um aro de latão no telhado.
- *Coluna imperial:* lê como pilar de tijolo com base e capitel; as juntas do tijolo competem com as caneluras;
  usaria uma pele lisa (pedra lavrada) no fuste.
- *Tora:* lê como tora de casca escura com ponta de anéis; os anéis ficam fracos em k=1 (12 texels); daria mais
  contraste aos anéis e um aro de casca de 2 texels.
- *Mesa, banco, parapeito:* leem certo e emendam sem costura; o mais genérico é o tampo (tábuas iguais); variar o tom
  por tábua.
- *Hera:* lê como hera; o padrão do tile repete visivelmente numa parede grande; daria 2 variantes por posição.
- *Enxaimel e vidro:* leem como parede de enxaimel e vidraça contínua; a diagonal em escada de 2 px é dura; com mais
  uma passada, diagonal com 1 px de antisserrilhado no reboco.

**Roteiro de teste** (criativo para pôr; o mundo é aventura fora das regiões de construção):
- Peças na parede: `/give @s oldstories:smith_sign` e `oldstories:wall_lantern`; clicar na lateral de um bloco.
  Conferir: presas na parede certa, sem colisão, contorno de seleção, a lanterna ilumina (14) e o vidro brilha.
- Colunas: `oldstories:imperial_column` e `oldstories:dark_log_pillar` empilhadas 1, 2 e 4: base, meio e topo sem
  costura; tirar uma do meio e ver as outras se ajustarem.
- Viga: `oldstories:dark_log_beam` em linha no X e no Z (clicando na lateral de um bloco ela sai dele): pontas com
  anéis só nas pontas.
- Móveis: `oldstories:tavern_table`, `oldstories:tavern_bench`, `oldstories:wooden_railing` em fileira de 1, 2 e 4
  (mesma direção): perna/poste só nas pontas. Banco: clique direito com a mão vazia senta (altura certa?),
  agachar levanta, o assento some.
- Família: `oldstories:imperial_brick_slab`, `_stairs`, `_vertical_slab`, `_wall`; `oldstories:archipelago_plank_slab`,
  `_stairs`, `_fence`, `_fence_gate`: muro e cerca conectam entre si e com o portão; escada faz canto.
- Hera: `oldstories:ivy` numa parede (emenda entre blocos? não cresce?).
- Textura conectada: parede 4×4 de `oldstories:half_timber` (os X fecham em painéis 2×2, moldura só no perímetro) e
  de `oldstories:clear_glass` (vidraça sem grade; a borda volta ao tirar um bloco do meio; não pisca).
- Worldgen: nada ainda; a interface é `Connecting.refresh(level, pos)`.

### Passo 7f — prova da fábrica, primeira rodada (2026-11-25)

Um agente novo, só com este documento, os READMEs, `RECEITAS.md` e os docstrings do motor, fez `barrel` (shape:
em pé no chão, "deitado" como face de parede; aduelas, 4 aros, tampa rebaixada com anéis, torneira de latão) e
`stained_glass` (ctm translúcido: padrão 4x4 safira com roseta, borda de chumbo e madeira, botões nos cantos).
Sem erro de QA (aviso aceito: barril deitado com 64 elementos). **Instalados** para o usuário julgar no jogo:
`/give @s oldstories:barrel` (clicar no chão = em pé; na lateral de um bloco = deitado) e `oldstories:stained_glass`.

**A prova não passou limpa:** o agente não mexeu no motor, mas reescreveu no próprio arquivo uma parte que a
biblioteca devia dar. Lacunas que voltam para o motor (e depois a prova se repete):
1. `parts.staves`/`hoop` só giram em volta de Y (o barril deitado precisa de Z); `staves` com `bulge > 0` tem o
   miolo quadrado furando as aduelas diagonais (dentes na silhueta e z-fighting que o QA não vê, pois ignora
   elementos girados); falta tampa para aduelas.
2. Não há orientação escolhida pelo jogador no `shape` (em pé/deitado, eixo): "deitado" virou face de parede.
3. O cartão do `shape` só mostra a primeira face nos fundos e distâncias; o cartão do `ctm` mostra vidro contra o
   céu (sem parede, sem 6/16 blocos, sem luz baixa).
4. O cálculo de raio do `end_grain` é interno ao `parts.log`; em tampa pequena (raio 4 texels) os anéis não leem.
5. `pattern` do ctm só por posição: não dá para centrar um desenho na janela nem desenhar o bloco isolado.
6. `connect_set` sem entrada para enfeite de canto; aro "pintado" sem geometria (orçamento de elementos); QA do
   ctm raso (faixa de alfa, cores); `qa.txt` sobrescrito por build parcial.
7. Docs: falta a receita "recipiente"; a tabela 5.7.2 dizia `model(m, variant)` para o shape (é
   `model(m, face, variant)`).

**Correções no motor depois da primeira rodada (2026-11-25):** `parts.ring` (octógono em qualquer eixo),
`staves(axis=, segments=3|5)` sem o miolo que furava as aduelas, `stave_segments`/`radius_at`, `hoop(axis=)`,
`lid` (tampa com anéis), `rings_paint`/`rings_field` (anéis em qualquer tampa, período pelo raio), `banded` (aro
pintado); face `lying` no `shape` (deitado no meio do chão, escolhido agachando; Java `PieceParts.Mount`);
cartão do `shape` com todas as faces; cartão do `ctm` com a peça embutida numa parede com cômodo atrás, 6 e 16
blocos e luz baixa; `ctm` com `isolated` (desenho do bloco sozinho; Java no `CtmModel`), `connect_set(corner=)` e
QA de alfa e cores; QA de faces coplanares também entre elementos com a mesma rotação; `qa.txt` mantém o último
resultado de cada bloco; receita "recipiente" e vitral revisado. O `barrel` e o `stained_glass` da primeira rodada
foram tirados de `blocks/` (cópia em `art/forge/out/block/_proof_round1/`) para a segunda rodada começar do zero.

### Passo 7g — correções do teste no jogo do lote C2 e da prova (2026-11-26)

Veredito do usuário: etapa do motor aprovada ("blocos potencialmente bonitos"); tora, mesa/banco e lanterna muito
bons; blocos genéricos ok (mais variação nos imperiais fica para depois). Corrigir o que estava bugado ou feio:

1. **Tremido no enxaimel e no vitral (também na mão):** o motor `ctm` desenhava padrão (1 quad 16x16) e borda
   (4 quads 8x8) coplanares; as profundidades rasterizadas diferem e, no translúcido, a ordem mudava com a câmera.
   Agora, com as duas camadas, o install compõe uma folha (`ctm.composed`: 5 tipos de borda x pedaços do padrão,
   80 x 16P) e o carregador desenha UM quad por quadrante (camada nova `composed` no `CtmModel`, com `isolated`).
   Camadas soltas (`pattern` só, `connect` só) seguem iguais.
2. **Tremido no barril:** em `parts.ring` as tábuas retas e as diagonais (45°) se cruzam perto dos vértices com
   as pontas no mesmo plano (topo do aro, borda das aduelas). As diagonais encolhem 1/32 px (`inflate` negativo,
   `RING_INSET`): a reta sempre ganha. O QA de coplanares não pega rotações diferentes (fica como limite).
3. **Barril** (segunda rodada da prova, `blocks/barrel.py`, sobre o motor corrigido): aros finos (k=2, 1 px de
   largura, 0,5 px para fora, ferro médio enferrujado); deitado agora é `lying` (no meio do chão, agachando), não
   parede; contorno de seleção numa caixa só (`META["outline"] = "bounds"`, novo em pieces.py).
4. **Enxaimel** "branco demais, falta detalhe": reboco creme, vigas de 3 px com veio e luz na aresta, sombra de
   1 px, cavilhas nos encontros, diagonal com meio-tom de antisserrilhado, sujeira na base. Testados e tirados:
   travessa no meio (com padrão 2x2 vira escada) e buraco de reboco caído (a 16 px lia como mancha).
5. **Vitral** (de volta a `blocks/`): `isolated` = roseta centrada (a janela 1x1 mostra a flor inteira).
6. **Placa refeita como placa de rua:** `parts.hanging_sign` (novo): tábua de 24 x 20 px perpendicular à parede,
   emblema nas duas faces, braço de ferro de 2 blocos com mão-francesa, tirante e voluta, correntes, moldura,
   crista e gota; o emblema do ferreiro é bigorna + martelo deitado + faíscas + filete dourado em 44 x 36 sobre
   sangue de boi. Limite do formato: nada passa de 2 blocos da parede (elementos de -16 a 32 px); placa de 2
   blocos de largura só como duas peças. O cartão do `shape` ganhou a fileira "da rua" (de lado e de três
   quartos) para peças de parede.

Instalados: `half_timber`, `stained_glass`, `barrel`, `smith_sign`. **Java mudado sem compilar:** `CtmModel`
(camada `composed`). Roteiro de teste: parede 4x4 de `oldstories:half_timber` e de `oldstories:stained_glass`
girando a câmera (sem tremer; também na mão); vitral 1x1 (roseta inteira); `oldstories:barrel` em pé e agachado
(deitado), aros finos, contorno de uma caixa; `oldstories:smith_sign` na lateral de uma casa, à altura do segundo
andar, vista da rua dos dois lados (a tábua desce para o bloco de baixo).

**Teste no jogo (2026-11-26):** passo 7g testado pelo usuário (`half_timber`, `stained_glass`, `barrel`, `smith_sign`
e a camada `composed` do `CtmModel`).

### Passo 8 — ícones de skill e efeito, lote D (2026-11-26)

- **Molduras** (`art/forge/pixel/frames/`, 3.6): uma família por arquivo, nome livre (`META["frame"]` do ícone a
  escolhe; nada de enum). O arquivo define `META["window"]` (onde o conteúdo vive) e `build()` →
  `dict(back=Sprite|None, ring=Sprite)`, ambos 32×32 em cor livre. `frames.side_facets(c)` dá a normal do lado mais
  próximo a cada texel, para um aro de 2 texels ler como trilho chanfrado. Famílias do piloto: **`arcano`** (aro de
  prata fria com fio interno, losangos de Cristal do Véu nos cantos, tachas no meio dos lados, placa índigo côncava com
  anel de runa apagado) e **`terra`** (pedra ocre de quinas cortadas, blocos de canto em camada, fio de musgo, placa de
  terra com estratos). Saída em `out/pixel/frames/<família>_back.png`, `_ring.png` e `_card.png`.
- **Build de `skill` com moldura:** o arquivo pinta só o conteúdo (como um item comum); o build compõe placa +
  conteúdo + aro (`<id>_composed.png`, que vai para o `overview`) e avisa se texels do conteúdo caem sob o aro ou fora
  da janela (`window_fill` no relatório). Cartão próprio (`preview.skill_card`): composto com o anel do foco, só o
  conteúdo, silhueta, slots a GUI 2×, 3× e 4× ao lado do ícone instalado hoje e a barra escura com as outras skills
  instaladas (a família em que o ícone entra).
- **Efeito (36×36):** `preview.effect_card` desenha a caixa do HUD (ícone de 18×18 de GUI dentro de 24×24, como o
  `Gui.renderEffects`) a GUI 2×, 3× e 4× ao lado de efeitos vanilla do jar (`vanilla(nome, ("mob_effect",))`).
- **Install:** `skill` com `frame` grava o conteúdo em `textures/item/<id>.png`, a família em
  `textures/item/skill_frame/<família>_back|ring.png` (reconstruída a cada install: moldura editada chega a todas as
  skills dela) e `models/item/<id>.json` = `item/generated` com `layer0` placa, `layer1` conteúdo, `layer2` aro.
  Ícones de skill sem `frame` (os 4 antigos em rampa) continuam como antes.
- **Lote D refeito e instalado:** `skill_tremor` (moldura `terra`: duas placas de chão com borda de grama, uma lança de
  pedra larga e quebrada inclinada para a direita com face de luz e de sombra, uma lança menor, poeira ocre e lascas),
  `skill_arcane_bolt` (moldura `arcano`: orbe de Véu com núcleo de Lume, anel de runa aberto onde o rastro entra,
  rastro ciano que afina, faíscas em losango) e `effect_wet` (36×36: gota grande de vidro d'água com reflexo em arco e
  duas gotinhas). QA sem erro. As fontes 16×16/18×18 antigas foram para `items/_legacy/`; os PNGs que estavam
  instalados, para `art/forge/out/pixel/_installed_before_v3/` (`skill_tremor.png`, `skill_arcane_bolt.png`,
  `effect_wet.png`).

Desvios e decisões:
1. **Três camadas, não duas.** A 3.6 fala em conteúdo no `layer0` e moldura no `layer1`. Uma moldura que tem placa de
   fundo (o que faz o ícone ler como habilidade, não como item solto) precisa de uma camada **embaixo** do conteúdo e
   outra **em cima**; como o conteúdo é pintado sem saber da moldura, a placa não pode estar na mesma camada do aro.
   Ficou `layer0` placa, `layer1` conteúdo, `layer2` aro (o `item/generated` aceita até `layer4`; camadas coplanares
   desenhadas em ordem, como a poção vanilla). Família sem placa (`back=None`) volta às duas camadas da especificação.
2. **Anel do Projétil Arcano:** testei um anel em perspectiva (elipse inclinada, metade atrás e metade na frente do
   orbe); a 16 px ele lia como um segundo rastro ou como um "X". Ficou um anel de runa visto de frente, aberto onde o
   rastro entra.
3. **Foco da gota (aviso):** o maior contraste cai na ponta da gota (contorno claro contra o vazio), não no reflexo
   declarado; no HUD a leitura é boa (cartão), então ficou como aviso.
4. **Verificar no jogo:** a barra de skills (o `SkillBarHud` desenha o ícone com `renderItem`, 16×16 de GUI) com os dois
   ícones novos ao lado dos 4 antigos; se as três camadas aparecem na ordem certa; o ícone Molhado no HUD e no
   inventário (efeito de 36×36 escalado para 18×18). As outras 4 skills só serão repintadas depois do veredito
   (decisão 12).

### Passo 9 — skill `/forja-item` (2026-11-26)

- **`.claude/skills/forja-item/`**: `SKILL.md` (fases 0 a 5 da 9.1, com as duas paradas: ficha e forma),
  `entrevista.md` (três rodadas, a escala de investimento da 9.2, a tabela "pedido → tipo da forja" com um
  exemplo instalado por tipo), `ficha_modelo.md` (`art/forge/fichas/item_<id>.md`, com blocos por tipo:
  item 3D, skill, bloco, peça, ponto de coleta) e `licoes.md` (referências aprovadas no jogo e as lições do
  piloto: projétil não é item, pulso × halo, poção só andando, pose de 1ª pessoa, drusa, z-fighting entre
  rotações, vidro opaco em elementos, placa de rua, enxaimel, barril, prova da fábrica).
- A descrição do `/forge` agora aponta para o `/forja-item` quando o pedido for item, bloco ou ponto de coleta.

Desvios e decisões:
1. **Vitrine como entrevista pronta:** a fase 0 lê `docs/VITRINE_1_BLOCOS.md` quando o bloco é do Reino; se o id
   tem ficha lá, a entrevista só pergunta o que falta (a spec é anterior ao pivô da vitrine).
2. **"Como é visto no jogo" é a primeira pergunta** da entrevista (lição do 5b), antes de "o que é".
3. **Repintura de id instalado:** cópia do instalado para `out/<pixel|block>/_installed_before_v3/` antes do
   install, como no piloto; nunca apagar bloco ou item antigo sem perguntar.
4. **Lacuna do motor:** a skill manda a lacuna genérica para a biblioteca (`parts.py`, `materials.py`) sem mudar o
   comportamento de quem já usa, em vez de reescrever no arquivo da peça (lição da prova 7f).
5. **Referências de qualidade** só com o que o usuário aprovou no jogo; o que aguarda veredito (lote D, barril,
   placa de rua, enxaimel v2, drusa v3) aparece como exemplo, não como piso.

Teste da skill: o usuário roda `/forja-item <peça>` numa sessão nova.

### Passo 10 — READMEs e `PIPELINE_ARTE.md` (2026-11-26)

- **`art/forge/pixel/README.md`** reorganizado: V3 como modo principal (sprite, tabela de tipos e tamanhos, item 3D
  na mão, animação/`when="moving"`/pulso/halo, ícones de skill e efeito, QA e cartão, lado do jogo com
  `oldstories_items.json`, `class`, ferramenta de coleta e cópia antes de repintar); o motor de rampa 16×16 foi para
  uma seção "Legado" no fim (coordenadas e peças valem nos dois modos). Saíram as contradições da versão anterior
  (tabela de tipos dizendo 16×16, animação dentro do motor antigo).
- **`art/forge/block/README.md`** reorganizado: uma tabela com todos os `kind` (cheio, veio, planta, ponto de coleta,
  peças, ctm, trepadeira, família), blocos cheios V3, formas com o que entrou na 7f e no 7g (`lying`,
  `outline="bounds"`, `hanging_sign`, `ring`/`staves`/`lid`, `isolated`, `ctm.composed`, `RING_INSET`, fileira "da
  rua"), pontos de coleta no modelo de âncora e renascimento, QA unificado, lado do jogo (Java por tipo, saída do
  install, worldgen). Os dois apontam para a skill `/forja-item` e listam as referências aprovadas no jogo.
- **`docs/PIPELINE_ARTE.md`**: "Mapa atual" no topo (categoria → README, especificação, skill, estado), módulos
  compartilhados, ligação com a Vitrine 1, lições da V3 e próximos passos; o resto ficou marcado como histórico.

Com isto a V3 está toda implementada; o que resta é o teste no jogo do lote D e o teste da skill (o 7g foi
testado no mesmo dia).
