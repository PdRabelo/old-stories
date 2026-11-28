# Pipeline de arte em código: estado e próximos passos

> Documento de passagem entre sessões. **Leia este arquivo primeiro** antes de continuar as tarefas 2 e 3.
> Escrito em 2026-11-23, no fim da sessão que concluiu a tarefa 1; o mapa abaixo foi atualizado em 2026-11-26
> (passo 10 da [`FORJA_ITENS_V3.md`](FORJA_ITENS_V3.md)). As seções depois dele são o histórico da tarefa 1 e do
> começo da tarefa 2.

## Mapa atual (2026-11-26)

Um motor só (`art/forge/`), um módulo por categoria, todos com o trio gerador + QA numérico + prévia offline fiel ao
jogo. Para **criar** algo novo, use a skill da categoria; para mexer no motor, leia o README do módulo e a
especificação.

| Categoria | Motor (API) | Especificação e histórico | Skill de criação | Estado |
|---|---|---|---|---|
| Mobs | [`art/forge/README.md`](../art/forge/README.md) | [`FORJA_MOBS_V3.md`](FORJA_MOBS_V3.md), [`FORJA_MOBS_PLANO.md`](FORJA_MOBS_PLANO.md) | `/forge` | V3 pronta; `wendigo_a3_v3` e `sky_bell` são o piso de qualidade |
| Itens, armas 3D na mão, ícones de skill e efeito | [`art/forge/pixel/README.md`](../art/forge/pixel/README.md) | [`FORJA_ITENS_V3.md`](FORJA_ITENS_V3.md) | `/forja-item` | V3 pronta; lote A aprovado no jogo, lote D aguarda veredito |
| Blocos, famílias, peças 3D, móveis, texturas conectadas, pontos de coleta | [`art/forge/block/README.md`](../art/forge/block/README.md) + [`RECEITAS.md`](../art/forge/block/RECEITAS.md) | [`FORJA_ITENS_V3.md`](FORJA_ITENS_V3.md) | `/forja-item` | V3 pronta (passos 1 a 10); motor das formas aprovado; correções do 7g testadas no jogo (2026-11-26) |
| Efeitos de skill, partículas, vento | [`art/forge/fx/README.md`](../art/forge/fx/README.md) | [`FORJA_EFEITOS_V2.md`](FORJA_EFEITOS_V2.md) (próxima rodada) | ainda não | V1 (lote 4); V2 especificada, não começada |
| Água | [`art/forge/fluid/README.md`](../art/forge/fluid/README.md) | [`PIPELINE_ARTE_ESTADO.md`](PIPELINE_ARTE_ESTADO.md), lote 5 | ainda não | lote 5, aguarda veredito |
| NPCs (skins) | `art/forge/npc/` | [`PIPELINE_ARTE_ESTADO.md`](PIPELINE_ARTE_ESTADO.md), lote 3 e tarefa 2b | ainda não | lote 3, aguarda veredito |

Módulos compartilhados (base de todas as categorias): `color.py` (OKLab, rampas derivadas, `RampSet`, quantização),
`materials.py` (materiais de superfície para 2D, 3D e bloco), `elements.py` (exportador de modelo de elementos do
jogo, limites conferidos), `elements_render.py` (renderizador de elementos com luz de bloco/entidade e as poses da mão)
e `sheets.py` (textura animada, folha de partícula, QA de ciclo).

**Uso atual da forja de blocos:** a [Vitrine 1](VITRINE_1_CAMPINA.md) (Campina do Reino, um recorte denso e autoral)
pede os blocos em [`VITRINE_1_BLOCOS.md`](VITRINE_1_BLOCOS.md); a forja faz **um bloco** por peça, a construção do
mundo monta os arranjos de vários blocos.

**Lições da V3 de itens e blocos** (detalhe em `FORJA_ITENS_V3.md`, "Feito", e em
`.claude/skills/forja-item/licoes.md`):
1. Antes de desenhar, perguntar **como a peça é vista no jogo** (velocidade, distância, tempo na tela). Projétil rápido
   não mostra modelo, mostra rastro; projétil de skill não é item.
2. Textura boa sozinha não dá caráter (lote C, nota 5–6): o caráter vem das formas (toras, colunas, placas, móveis,
   texturas conectadas).
3. O produto é o **motor**; as peças são casos de teste. Lacuna genérica vai para a biblioteca, nunca reescrita dentro
   do arquivo da peça (prova da fábrica, 7f).
4. Duas camadas coplanares tremem no jogo (ctm, z-fighting entre rotações): compor numa camada só ou recuar.
5. Item mágico vivo = pulso na textura; halo fica para itens especiais (futuro brilho de encantamento).

## Contexto e objetivo

O primeiro mob com modelo próprio (Lobo Corrompido) foi feito com Blockbench + GeckoLib + MCP. A qualidade ficou ótima, mas custou cerca de 40% da janela de 5 horas do plano Pro, só para um mob e sem efeitos. A hipótese a testar: LLMs trabalham melhor com código do que com ferramentas visuais (que são uma ponte entre o humano e a máquina). Então dá para scriptar modelo, textura, animação e comportamento direto em código, com a mesma qualidade e bem mais barato.

O usuário pediu três tarefas, em ordem:

1. **Mobs em código** (feita). Recriar o lobo sem Blockbench, comparar a qualidade e, se der certo, criar outro mob do mesmo nível usando as paletas e a lore.
2. **Estender para as outras categorias de criação** (próxima). Uma pipeline barata e de alta qualidade para:
   - mobs com modelo, textura e ações totalmente customizáveis, fora do vanilla (já coberto pela tarefa 1);
   - blocos estilizados para construção nas paletas do mundo, e blocos de interação/profissão (moldes, bigornas, blocos de profissão em geral);
   - itens: espadas, cajados, poções, comidas, minérios;
   - entidades do mundo: plantas, veias de minério;
   - NPCs;
   - skills de classe: ícones, partículas e efeitos visuais (tremor, lamaçal);
   - blocos e efeitos de mundo: vento, a água cristalina e clara do Arquipélago.
   **Atenção:** o visual atual do mod **não é referência de nada**, exceto o lobo (o lamaçal é horrível, os ícones são feios). A tarefa 2 deve gerar exemplos dessas categorias **sem** referência de boas práticas. Se alguma categoria não alcançar a qualidade, o plano B do usuário é fazer uma referência bem detalhada no Blockbench para ela, com checagens visuais, e depois generalizar num script barato, como foi feito com o lobo. Pode ser um motor único ou um motor por categoria; o que for mais correto.
3. **Workflow de criação por entrevista** (opcional, experimental). O usuário diz o nome e alguns detalhes. Claude faz um brainstorm/entrevista (agressivo ou não, tamanho, facção, natureza, ex.: Imutável ou Corrompido), devolve o conceito final, pede confirmação, gera o modelo, faz a validação visual **antes** de entrar no Minecraft, implementa comportamentos e o mob no jogo, e deixa o teste manual para o usuário. Pode virar skill e rotear por categoria. **Deve ficar separada:** copiar para arquivos novos em vez de alterar o que as tarefas 1 e 2 produziram.

## O que a tarefa 1 entregou

- **Motor:** `art/forge/` (documentação de uso e convenções em [`art/forge/README.md`](../art/forge/README.md)).
  - `render.py`: renderizador offline que reproduz as transformações do GeckoLib 4.9.3, copiadas do código-fonte dele. Foi validado contra as capturas do Blockbench do lobo de referência.
  - `core.py`: autoria de modelo, pintura procedural com paleta travada, animação com easing, camadas procedurais, molas (follow-through), solver de pés (`plant`) e exportação.
  - `__main__.py`: `python -m forge build <mob> [--gif] [--install]`, mais QA automático (pés no chão em todos os quadros, paleta, tamanho, UV) e prévias.
- **Mobs** (instalados, com JSON em `data/oldstories/oldstories/mob/`):
  - `corrupted_wolf_forged`: o lobo refeito. Ficou idêntico ao original e foi **apagado** a pedido do usuário para não duplicar (nunca foi commitado). As técnicas dele estão no README da forja.
  - `ash_scorpion`: o Escorpião de Cinzas, novo e sem referência.
- **Java:** `entity/goal/TimedMeleeAttackGoal.java` ganhou `closeLastGap()` (mob largo ficava parado fora do alcance); `client/render/OptionalGlowLayer.java` (partes emissivas, desenhadas só se existir `<textura>_glowmask.png`), registrado no `GeoRpgMobRenderer`.
- **Veredito do usuário:** qualidade "perfeita, completamente equiparável ao lobo". Hipótese confirmada.
- **Ainda não commitado** no fim da sessão (conferir `git status`).

## Lições que valem para a tarefa 2

1. **O padrão que funcionou:** dados/código descrevem o objeto → gerador produz os arquivos do jogo → **QA numérico** pega os erros mensuráveis → **renderizador offline** mostra o resultado → 2 ou 3 imagens por iteração para o julgamento estético. Para cada categoria nova, construir esse mesmo trio: gerador, QA e prévia offline fiel ao jogo.
2. **Fidelidade da prévia vem do código-fonte do jogo/biblioteca**, não de suposição. Os fontes do GeckoLib estão em `~/.gradle/caches/.../geckolib-neoforge-1.21.1-4.9.3-sources.jar`, e os do **Minecraft** (mais os assets do jogo) em `~/.gradle/caches/neoformruntime/intermediate_results/sourcesWithNeoForge_*_output.zip` e `stripClient_*_resourcesOutput.jar` — foi de lá que saíram a física das partículas (lote 4) e o formato da água (lote 5). Para blocos e itens, a referência é o formato de modelo JSON do Minecraft (elements, faces, uv, rotation limitada a ±45° em passos de 22,5°) e a iluminação de blocos.
3. **Custo:** imagens foram menos de 10% da sessão; o caro foi construir o motor (custo de uma vez só) e o tamanho do contexto acumulado. **Uma sessão nova por categoria ou por lote de conteúdo**, carregando só o README e um exemplo, é a principal otimização. Não vale a pena cortar as imagens de conferência: foram elas que pegaram os erros estéticos (cauda do bote ao contrário, pinças achatadas, textura ruidosa).
4. Resolver poses e encaixes por cálculo (busca numérica com o renderizador) em vez de chutar ângulos.
5. Telegrafia de ataque por vários canais ao mesmo tempo (corpo, cabeça, mandíbula, orelhas, cauda, crescimentos, tremor).

## Regras do projeto que continuam valendo

- **Não rodar Gradle** (`build`, `runServer`, `runClient`). O usuário compila e testa; pede revisão por marco.
- **Paleta única:** `art/palette.json`. Só Lume (`w`) e Ferida (`D`) podem brilhar.
- Conteúdo e valores padrão em JSON, nunca fixos no código. É um overhaul: o jogador não quebra blocos, não projetar em cima de comportamento vanilla.
- Textos de jogo e documentação em pt-br primeiro.
- Lore e natureza dos mobs: `docs/GDD.md` (seções 3, 4.4, 4.5, 9). Marcos do protótipo: `docs/PROTOTIPO.md`.

## Ponto de partida para cada categoria da tarefa 2 (histórico, 2026-11-23)

> Superado pelo "Mapa atual" no topo. `art/sprites/` e `art/tools/sprites.py` são o fluxo antigo, anterior à forja.

| Categoria | O que já existe | Onde olhar |
|---|---|---|
| Itens (sprites 16×16) | `.sprite` em grid de caracteres com a paleta; build e review | `art/sprites/README.md`, `art/tools/sprites.py`, `art/export/sprites/review.html` |
| Ícones de GUI | idem (`gui/`, nine-slice) | `art/sprites/gui/` |
| Efeitos de skill (tremor, lamaçal) | os dois no V2 (`ground_wave` e `decal`); o código antigo de block displays (`Tremors`, `MudPools`, `BlockDisplays`, `combo/mud.json`) foi apagado em 2026-11-27 | `data/.../skill/*.json`, `data/.../reaction/mud.json`, `art/forge/fx/skills/` |
| Ícone de efeito | `textures/mob_effect/wet.png` | `effect/WetEffect.java` |
| NPCs | humanoide com skin de jogador | `entity/NpcEntity.java`, `client/render/TexturedHumanoidRenderer.java`, `data/.../npc/*.json` |
| Mobs | a forja | `art/forge/` |
| Blocos, plantas, veias, água, vento | nada ainda | começar do formato de modelo de bloco do Minecraft |

`art/mobmaker.md` registra as lições do fluxo antigo com Blockbench e MCP. Para mobs ele está superado pela forja, mas a parte sobre aprovação por etapa ainda vale.

## Tarefa 2, lote 1: itens e ícones (histórico, 2026-11-23)

> Superado pela V3 (32×32, cor livre, 3D na mão): ver [`FORJA_ITENS_V3.md`](FORJA_ITENS_V3.md). As fontes 16×16
> deste lote estão em `art/forge/pixel/items/_legacy/`; os lotes 2 a 5 estão em
> [`PIPELINE_ARTE_ESTADO.md`](PIPELINE_ARTE_ESTADO.md).

Ordem aprovada pelo usuário:

1. itens e ícones;
2. blocos, plantas e veias;
3. NPCs;
4. efeitos de skill;
5. água e vento.

Arquitetura: um motor só, com um módulo por categoria dentro de `art/forge/`.

- **Motor:** `art/forge/pixel/` (uso em [`art/forge/pixel/README.md`](../art/forge/pixel/README.md)). Faz luz por normal, quantização na rampa, sombra entre partes, contorno automático, QA e prévias em slot de inventário (exata) e em 3D extrudado (aproximada).
- **Exemplos da primeira passada, sem referência:** espada da guilda, cajado do Véu, poção de vida, pão de viagem, cristal do Véu bruto, ícones de skill (tremor, jato d'água) e efeito Molhado (18×18).
- **Lições:**
  - Faces planas (`facets`) funcionam melhor que relevo automático em cristais e rochas.
  - Um objeto a 16 px precisa de uma silhueta grande e única. Os ícones com várias peças pequenas ficaram ilegíveis até virarem uma forma só.
  - A face de sombra não pode ter o mesmo tom do fundo, ou some.
- **Instalado** para conferência no jogo com `python -m forge.pixel install`:
  - itens registrados em `registry/ModItems.java`, sem comportamento, na aba criativa "Old Stories";
  - ícones de skill registrados como itens (`oldstories:skill_tremor`, `oldstories:skill_water_jet`) e apontados nos JSONs das skills;
  - `mob_effect/wet.png` substituído.
- **Pendente:**
  - veredito do usuário no jogo;
  - o ícone de skill ainda é um item; o ideal é a barra aceitar textura direto.

## Próximos passos (2026-11-26)

1. Veredito no jogo do lote D (ícones `skill_tremor`, `skill_arcane_bolt`, efeito `effect_wet`); depois dele,
   repintar as outras 4 skills com moldura. (As correções do 7g já foram testadas no jogo, 2026-11-26.)
2. Teste da skill `/forja-item` numa sessão nova, de preferência com um bloco da `VITRINE_1_BLOCOS.md`.
3. Forja de efeitos e skills V2 ([`FORJA_EFEITOS_V2.md`](FORJA_EFEITOS_V2.md)): efeitos desenhados no cliente, rastro
   do Projétil Arcano, som em código.
4. Pendências antigas: a barra de skills aceitar textura direto (hoje o ícone é um item registrado) e o halo como
   brilho de encantamento (componente de dados + override de modelo).
