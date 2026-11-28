# História: modelo de NPCs, quests e dependências

> Especificação (Q0) aprovada em 2026-11-28. Q1 a Q4 feitas no mesmo dia (seção 12); Q2 e Q3 aguardam compilar e o
> teste no jogo; o Q4 aguarda o primeiro arco de verdade pela skill `/quest`. Ordem de trabalho na seção 10.

## 0. Em uma frase

A história do mundo oficial (NPCs, quests, escolhas e eventos) é escrita em YAML no repositório. Um compilador
em Python lê esses arquivos, **deriva sozinho o grafo de dependências**, prova que nada quebrou e gera o JSON que o
mod já sabe ler. Assim um agente pode criar NPCs e quests a partir de um brainstorm sem conseguir estragar a
história que já existe.

## 1. Por que agora, e o que estava errado

O M7 deixou um runtime que funciona: quests com `requires` (nível, quests anteriores, classe), objetivos
`kill`/`collect`/`talk`, recompensas com `flags`, diálogos com condições (`quest_state`, `has_flag`,
`level_at_least`, `class`, `money_at_least`, `quest_available`) e ações (`start_quest`, `complete_quest`,
`set_flag`, `give_*`, `open_shop`). O que falta é **modelo**, não motor:

- **A dependência está escrita duas vezes.** A cadeia do Aldric existe nos `requires` das quests e de novo nos
  `entry_points` do `dialogue/guard_captain.json`, uma escada de condições escrita à mão (entregar > lembrar >
  oferecer, quest por quest). Nada confere se as duas cópias concordam.
- **Ninguém confere nada.** Uma quest pode exigir uma flag que nenhuma outra produz, ou citar um NPC que não
  existe, e isso só aparece no jogo.
- **NPC não tem lugar.** NPCs nascem por `/npc spawn` e moram no save; os ocupantes da mesa
  (`worldgen/vitrines/campina/ocupantes/`) são só referência.
- **Flags soltas.** `PlayerFlags` é um conjunto de strings sem dono, sem escopo e sem tipo.

## 2. Princípios

1. **Uma fonte da verdade.** Cada fato é declarado por quem o produz; o grafo é derivado, nunca desenhado.
2. **O runtime continua burro.** O mod só avalia condições sobre o estado do jogador e do mundo. Toda a
   inteligência (ordem, alcançabilidade, coerência) fica no compilador, fora do jogo, onde dá para testar.
3. **Restritivo onde quebra, livre onde é gosto.** Erro duro para o que quebra a história ou o save; aviso
   para o resto (mesma regra das guardas de arte).
4. **O cânone só cresce.** O que o usuário aprovou não muda de estrutura; conteúdo novo só se pendura nele.
5. **A mesa é o mapa da história.** NPCs moram em construções da mesa; objetivos apontam para lugares da mesa.
6. **Nunca assumir um jogador só** (GDD §2). Todo fato tem escopo declarado.

## 3. O vocabulário: fatos, condições e efeitos

### 3.1 Fatos

Um **fato** é algo que aconteceu e o jogo lembra. Cada fato tem um id, um **escopo** e **um dono só** (o
arquivo que o produz).

| Família | Forma do id | Escopo | Quem produz |
|---|---|---|---|
| Estado de quest | `quest:<id>` + estado (`disponivel`, `ativa`, `pronta`, `concluida`) | pessoal | implícito, pela própria quest |
| Marco | `marco:<id>` | pessoal | uma quest (`produz`) ou uma fala (`efeitos`) |
| Escolha | `escolha:<id>=<opcao>` | pessoal | a quest que declara a escolha; as opções são exclusivas |
| Facção | `faccao:<id>` (número) | pessoal | ganhos e perdas em quests e falas |
| Evento | `evento:<id>` | global | GM, diretor, ou quest marcada `global` (seção 7) |
| Região | `regiao:<id>` (`prospera` … `corrompida`) | global | GM agora, diretor depois |

Os marcos de hoje (`camp_cleared`, flags de diálogo) viram `marco:` na migração; o save mantém as strings.

### 3.2 Condições

Uma condição é uma lista (todas valem) de átomos em texto curto, fáceis de escrever por gente e por agente:

```yaml
requer:
  - nivel >= 3
  - quest estrada_segura concluida
  - marco chegou_na_capital
  - escolha mina = norte
  - faccao guarda_da_capital >= 20
  - classe mago                    # ou: classe mago+ (a classe ou qualquer evolução dela)
  - evento feira_de_outono
  - regiao campina <= inquieta
  - nao: marco traiu_aldric
  - qualquer:                      # pelo menos uma vale
      - marco ajudou_o_curtume
      - faccao liga_mercante >= 10
```

O compilador lê cada átomo, confere se o fato existe e traduz para as condições JSON do mod. Átomo
desconhecido é erro.

### 3.3 Efeitos

```yaml
efeitos:
  - marco ouviu_sobre_a_mina
  - faccao guilda +10
  - faccao esquecidos -5
  - item oldstories:carta_lacrada x1
  - moedas 20
  - xp 80
  - inicia quest a_carta              # só se disponível
```

`produz` de uma quest é açúcar para efeitos de marcos.

## 4. O que se escreve

### 4.1 Pastas

```
historia/                          conteúdo (fonte da verdade)
  mundo.yaml                       nível máximo, classes iniciais e evoluções, facções (faixas em palavras), regiões
  campina/                         uma pasta por região (declarada em mundo.yaml, com a vitrine da mesa)
    npcs/<id>.yaml
    arcos/<arco>/arco.yaml         o resumo do arco: premissa, NPCs, fatos que consome e produz
    arcos/<arco>/<quest>.yaml
    eventos/<id>.yaml
  roteiros/<id>.yaml               jogadas de teste (seção 6)
  canone.lock.json                 assinaturas do que é cânone (seção 5)
  ids.json                         todo id que já foi instalado (H13)
  instalado.json                   o que o último `compilar --instalar` escreveu no mod
worldgen/historia/                 o compilador (`python -m historia ...`)
```

**O id é o nome do arquivo** (`arcos/aldric/road_threat.yaml` é a quest `road_threat`): id e arquivo não têm como
discordar. Os exemplos abaixo usam o formato real, conferido pela Q1; o protótipo em `historia/prototipo/` é o
exemplo completo.

### 4.2 NPC

```yaml
# historia/campina/npcs/aldric.yaml
nome: Aldric
titulo: Capitão da Guarda
faccao: guarda_da_capital
aparencia: oldstories:textures/entity/npc/aldric_captain.png
ocupante: campina/capitao_da_guarda   # posição e casa vêm da mesa
visivel_quando: []                    # vazio = sempre; só fatos globais (seção 7)
loja: null
inicio: saudacao                      # o nó quando nenhuma entrada vale
entradas:                             # depois das entradas geradas pelas quests; a primeira que valer
  - {quando: [regiao campina >= ameacada], ir: ronda}
  - {quando: [marco camp_cleared], ir: hub}
nos:
  saudacao:
    fala: "Alto lá, %player%."
    opcoes:
      - {texto: "Que tipo de encrenca?", ir: oferta road_threat}   # leva à oferta gerada da quest
      - {texto: "Só estou de passagem."}                           # sem 'ir' = encerra
  ronda:
    fala: "Dobramos a ronda. Não saia da estrada à noite."
    resposta: "Entendido."                                          # atalho: uma opção que encerra
  hub:
    fala: "A estrada está mais calma graças a você."
    opcoes:
      - texto: "Uma gorjeta?"
        quando: [{nao: marco gorjeta_aldric}]                       # H17: efeito que dá algo precisa de guarda
        efeitos: [moedas 5, marco gorjeta_aldric]
terminais: []                         # marcos produzidos aqui que de propósito ninguém usa (H04)
```

A identidade (nome, título, aparência, facção, falas) fica na história; **onde o NPC mora e trabalha fica no
ocupante da mesa** (`mora_em`, `trabalha_em`), e a posição sai da construção. Um dado, um dono.

### 4.3 Quest

```yaml
# historia/campina/arcos/aldric/estrada_segura.yaml   (o arco é a pasta)
tipo: arco            # principal | arco | lateral | contrato | rumor
titulo: Ameaça na estrada
diario: "Aldric quer os saqueadores longe da estrada leste."
oferece: aldric
entrega: aldric       # sem entrega = conclui sozinha ao ficar pronta
requer: [nivel >= 3, quest chegada concluida]
objetivos:
  - matar: oldstories:bandit x4
    onde: lugar:acampamento_leste     # lugar ou marca da mesa; conferido no compilador (H01, H11)
  - coletar: minecraft:leather x3     # consumir: false para não tirar do inventário
  - falar: lysa
    conversa:                         # o que a Lysa diz enquanto a quest está ativa
      fala: "O Aldric mandou você?"
      resposta: "Obrigado."
recompensas: [xp 80, moedas 20, faccao guarda_da_capital +10]
produz: [estrada_limpa]               # marcos
falas:
  oferta:
    fala: "Saqueadores tomaram o caminho do leste. Dê um jeito neles."
    aceitar: "Posso ajudar."          # padrão "Aceito."
    recusar: "Agora não."             # opcional
    entrada: true                     # padrão: a oferta vira entrada do NPC; false = só por 'ir: oferta <quest>'
    ao_aceitar: [item minecraft:bread x3]
  nao_pronto:                         # opção na oferta abaixo do nível pedido (sem ela: aviso H15)
    opcao: "Preciso ficar mais forte."
    fala: "Volte no nível 3."
    resposta: "Até logo."
  aceito:   {fala: "Volte quando acabar.", resposta: "Pode deixar."}
  lembrete: {fala: "Ainda há saqueadores na estrada.", resposta: "Estou cuidando disso."}
  entrega:
    fala: "Bom trabalho. A estrada respira de novo."
    entregar: "Aqui está."            # padrão "Aqui está."
    ir: oferta proxima_quest          # opcional: emenda na oferta seguinte
  entregue:                           # opcional: a fala depois de entregar
    fala: "Tome, você mereceu."
    opcoes: [{texto: "Obrigado.", ir: oferta proxima_quest}]
```

Objetivos: `matar`, `coletar` (com `consumir`), `falar` (com `conversa`), e do Q2 `chegar` (um lugar da mesa) e
`entregar` (item a um NPC, com `para`). Cuidado com o YAML 1.1: `no`, `sim`, `yes`, `on`, `off` como chave viram
booleanos; por isso a fala do objetivo é `conversa`, não `no`.

### 4.4 Escolha

Uma quest pode terminar numa escolha, feita na fala de entrega:

```yaml
escolha:
  id: mina
  pergunta: "A quem entregar a escritura da mina?"
  opcoes:
    norte: {texto: "Aos clãs do norte.", efeitos: [faccao cla_do_norte +15]}
    sul:   {texto: "Ao mercador do sul.", efeitos: [faccao liga_mercante +15]}
```

Isso produz `escolha:mina=norte` **ou** `escolha:mina=sul`, nunca os dois. No JSON, a fala de entrega ganha uma
opção por lado, cada uma com `complete_quest` + `set_flag escolha:mina=<lado>` + os efeitos do lado: depois de
entregue, nenhuma das opções vale mais, então a exclusividade vem de graça e o mod não precisa de ação nova.

### 4.5 O diálogo é gerado

O diálogo de cada NPC é **montado pelo compilador**: para cada quest que o NPC oferece ou recebe, nós de
oferta, lembrete e entrega, guardados pelo estado certo; depois as `entradas` do autor; por fim o `inicio`. A
prioridade é fixa: entregar > objetivo de falar > lembrar > oferecer > entradas do autor > inicio. Ninguém mais escreve a escada de
`entry_points`. O resultado é o mesmo `dialogue/<id>.json` que o mod já lê.

## 5. O cânone

O usuário promove o que aprovou: `python -m historia canonizar <arco ou quest>` (o agente nunca roda isso por
conta própria). O `canone.lock.json` guarda a **assinatura estrutural** de cada peça canônica: id, `requer`,
`produz`, escolhas e efeitos, oferece/entrega, objetivos.

Regras para tudo que é cânone:
- não pode sumir, nem mudar de id;
- a assinatura não pode mudar (o texto das falas pode, com aviso);
- **ninguém além do dono produz um fato canônico.** Uma quest nova pode *exigir* `escolha:mina=norte`, mas não
  pode *produzir* esse fato: é isso que impede um atalho de pular a história;
- mudar o cânone de verdade exige o usuário rodar `descanonizar` com o motivo, que fica no lock.

Ids são eternos, canônicos ou não, porque o save de um jogador guarda o estado das quests: tirar uma quest do
jogo é `aposentada: true` (continua carregando, não é mais oferecida), nunca apagar o arquivo.

## 6. O verificador

Roda em `python -m historia verificar` e antes de toda compilação. Saída: lista de erros e avisos com código,
arquivo e o caminho do grafo que explica o problema.

| Código | Severidade | Regra |
|---|---|---|
| H00 | erro | Leitura: YAML válido, chave conhecida, átomo bem escrito, id de arquivo só com a-z, 0-9 e _. |
| H01 | erro | Toda referência existe: quest, NPC, ocupante, mob, item, lugar da mesa, facção, fato. |
| H02 | erro | Nenhum ciclo nos `requer`. |
| H03 | erro | Todo fato exigido tem produtor. |
| H04 | aviso | Fato produzido que ninguém consome (pode ser de propósito: marque `terminal: true`). |
| H05 | erro | Alcançável: partindo de um jogador novo, toda quest pode ficar disponível (fecho de fatos, por classe). |
| H06 | erro | Nenhuma condição exige os dois lados de uma escolha. |
| H07 | erro | A linha `principal` é alcançável com qualquer opção de qualquer escolha. |
| H08 | erro | Facção: o requisito cabe na soma dos ganhos alcançáveis antes dele. |
| H09 | erro | Continuidade: um NPC que oferece ou recebe uma quest está visível em todo estado em que ela está ativa. |
| H10 | erro | Item a coletar ou entregar é obtenível (drop de mob, nó de coleta, loja ou outra quest). |
| H11 | aviso | O lugar do objetivo tem faixa de nível compatível com o `requer` da quest. |
| H12 | erro | Cânone: nada canônico sumiu, mudou de id ou de assinatura; ninguém produz fato canônico alheio. |
| H13 | erro | Id de quest que já existiu não sumiu (sem `aposentada`). |
| H14 | erro | Global só nasce de global (seção 7): escolha pessoal não produz `evento:` nem `regiao:`. |
| H15 | aviso | NPC com duas falas que valem no mesmo estado e nenhuma ordem entre elas (fala morta). |
| H16 | erro | Roteiros: toda jogada de `historia/roteiros/` dá o resultado esperado. |
| H17 | erro | Efeito que dá algo (xp, moedas, item, facção, classe) numa fala tem guarda: `quando: [nao: marco X]` e `efeitos: [..., marco X]`; senão se repete a cada clique. |
| H18 | erro/aviso | NPC na mesa (Q3). Erro: `ocupante` e `posicao` juntos (a posição vem da mesa); dois NPCs no mesmo ocupante; ocupante de outra vitrine. Aviso: o NPC ainda não aparece no jogo (a construção do ocupante não foi construída, ou não tem o posto pedido); NPC de região com vitrine sem ocupante. |
| H19 | aviso | Interface do arco (Q4): o `arco.yaml` declara em `consome` tudo o que as quests do arco leem de fora, em `produz` tudo o que o arco entrega e alguém de fora lê, e em `npcs` os NPCs que o arco usa; nada declarado sobra. Erro (H00/H01) para `arco.yaml` com chave desconhecida, item mal escrito ou `gancho` que não existe. |

**Como o fecho funciona.** O estado abstrato é um conjunto de fatos. Nível conta como alcançável até o teto do
jogo (há grind), a não ser que a quest tenha `nivel <= x`. Classe roda uma vez por classe. Facção acumula os
ganhos possíveis. Escolhas: cada escolha é tentada opção por opção, uma de cada vez (não o produto de todas, que
explode); isso pega quase tudo e o que escapa é coberto pelos roteiros.

**Roteiros** são o teste de regressão da história:

```yaml
id: aldric_norte
classe: mago
passos:
  - concluir estrada_segura
  - concluir mercadoria_roubada
  - escolher mina = norte
esperado:
  - disponivel capitao_saqueador
  - nao disponivel acordo_do_sul
  - npc aldric diz "A estrada está mais calma"
```

O simulador do roteiro roda sobre o modelo compilado, não no jogo: é rápido e o agente pode rodar sempre.

## 7. Pessoal e global

GDD §6.1: a história é pessoal (por jogador ou party); o mundo (corrupção, covis, ataques, cidades, economia) é
global. Num servidor com vários jogadores isso força uma regra:

- **Escolha pessoal muda fala, oferta e reputação, nunca o mundo dos outros.** Se você "mata" o Aldric na sua
  história, ele continua de pé para os outros; para você, ele vira outra fala ou some só da sua lista de
  ofertas.
- **O mundo global muda só por evento global**: GM, diretor, ou quest marcada `global: true` (raras, de
  servidor: "a feira começa quando 3 jogadores entregarem madeira"). H14 garante isso.
- **`visivel_quando` só aceita fatos globais na fase 1.** Esconder um NPC só para um jogador é *phasing*
  (GDD §6.2): viável no NeoForge, mas é o item mais caro desta lista. Fica para os clímax, depois.
- **Party:** não existe hoje. Fase 1 é por jogador; depois a party compartilha crédito de objetivo e,
  opcionalmente, a escolha do líder.

## 8. O que muda no mod (Q2)

Pequeno, porque o compilador gera o JSON que o mod já lê:

- **Fatos pessoais:** `PlayerFlags` passa a guardar `marco:`/`escolha:` (strings, compatível com o save); as flags
  antigas migram com prefixo `marco:`.
- **Fatos globais:** um `SavedData` do servidor para `evento:` e `regiao:`, com comando de GM para ver e mudar.
- **Facção:** valor por jogador (attachment), condição `faction_at_least` e ação `faction_add`; o diário mostra a
  faixa em palavras de `mundo.yaml`, nunca o número (GDD §5).
- **Condições novas:** `fact`, `not_fact`, `choice`, `faction_at_least`, `global_event`, `region_state`,
  `any_of`, `not`.
- **Ações novas:** `faction_add`, `set_class`, `set_event`, `set_region_state` (as três últimas só onde o
  verificador deixa). A escolha **não** precisa de ação nova (seção 4.4).
- **Quest:** `giver` (quem oferece, para o diário; a Q1 já escreve e o mod hoje ignora), `requires.conditions`
  (qualquer condição além de nível/quest/classe), `rewards.factions`, `rewards.actions`, objetivos `reach` (caixa
  ou raio vindo da mesa) e `deliver` (item a um NPC), `retired`.
- **A referência de comportamento é `worldgen/historia/motor.py`:** ele já implementa em Python todas as condições
  e ações acima. O Java do Q2 copia dali.
- **NPC com lugar:** `npc/<id>.json` ganha `position` (vinda da mesa) e `visible_when`. O servidor garante, ao
  carregar e a cada reload, que cada NPC existe uma vez na posição certa, e some com quem foi aposentado. Fim do
  `/npc spawn` à mão. Essa é a ponte mesa → NPC.

## 9. A mesa (Q3)

- O NPC aponta para o ocupante (`ocupante: campina/taverneiro`, o filho aponta para o pai, como em toda a mesa);
  a página calcula o caminho inverso. A posição sai da construção onde o ocupante trabalha (ou mora): o **posto**
  (seção 12, Q3).
- A página da mesa ganha uma camada **História**: NPCs como pinos, arcos como linhas entre NPCs e lugares,
  quest selecionada acende os lugares dos objetivos, erros do verificador aparecem no mapa.
- Uma marca nova `gancho` ("uma quest aqui, sobre isto") vira entrada para a skill `/quest`.
- Lugares que quests citam (`lugar:acampamento_leste`) são lugares ou marcas da mesa; o verificador confere.

## 10. Etapas

| Etapa | O que | Pronto quando |
|---|---|---|
| **Q0** | Esta especificação | O usuário aprovou as decisões da seção 11 |
| **Q1** ✅ | Compilador e verificador em Python (`worldgen/historia/`), sem mexer no mod | As 4 quests atuais migradas para `historia/prototipo/`; o diálogo do Aldric **gerado** é equivalente ao escrito à mão; testes com casos quebrados de propósito para cada código H01-H16 |
| **Q2** 🧪 | Acréscimos no mod (seção 8) | Compila; a cadeia do Aldric roda no jogo só com JSON gerado; NPCs aparecem sozinhos na posição |
| **Q3** 🧪 | Mesa: camada História e ocupante → NPC | NPCs da Campina na página e no jogo vindos da mesma fonte |
| **Q4** 🧪 | Skill `/quest`: brainstorm → ficha do arco → aprovação → YAML → verificar → roteiro → compilar → instalar | Um arco novo criado do brainstorm sem tocar em nada canônico, com o verificador limpo |

Q1 é o teste do modelo: se ele não pega os problemas da escada do Aldric, o modelo está errado e se corrige
antes de tocar no Java.

## 11. Em aberto

1. **Escopo pessoal x global** (seção 7). Proposta: escolha pessoal nunca muda o mundo dos outros; phasing só
   nos clímax, depois.
2. **Party** na fase 1 ou depois. Proposta: depois.
3. **Onde mora o diálogo livre:** dentro do NPC (`nos`, proposto) ou em arquivos de conversa à parte quando
   ficar grande.
4. **Rumores e diário** (GDD §6.3): rumor como quest `tipo: rumor` sem entrega que só anota no diário, ou um tipo
   próprio. Proposta: quest `rumor`, para entrar no mesmo grafo.
5. **Contratos da Guilda** (GDD §6.4): repetíveis, fora do grafo de história (não produzem fatos canônicos).
   Precisam de `repetivel` e de um quadro; entram depois do Q2.
6. **Língua dos ids:** português na história (`estrada_segura`), como a mesa; o mod já aceita qualquer id.

Decidido em 2026-11-28 (o usuário aprovou as propostas): 1 escolha pessoal nunca muda o mundo dos outros, phasing
só nos clímax e depois; 2 party depois; 3 diálogo livre dentro do NPC (`nos`); 4 rumor é quest `tipo: rumor`;
5 contratos da Guilda fora do grafo, depois do Q2. Sobre 6: ids novos em português; os do protótipo ficaram em
inglês (`road_threat`...) porque ids são eternos (seção 5) e o save de teste já os guarda.

## 12. Estado

**Q1 feita (2026-11-28).** Pacote `worldgen/historia/` (rode de dentro de `worldgen/`):

| Comando | O que faz |
|---|---|
| `python -m historia verificar` | H00-H19 e os roteiros; sai com 1 se houver erro |
| `python -m historia compilar` | verifica e escreve o JSON em `worldgen/out/historia/`; lista o que precisa do Q2 |
| `python -m historia compilar --instalar` | escreve no mod (`src/main/resources/data/oldstories/oldstories/`), apaga só o que a compilação anterior escreveu (`historia/instalado.json`) e acrescenta os ids em `historia/ids.json` |
| `python -m historia comparar` | compara pelo comportamento o gerado com o JSON do mod (estados alcançáveis × conversa inteira de cada NPC) |
| `python -m historia roteiros` | só os roteiros |
| `python -m historia canonizar <quest\|npc\|regiao/arco\|regiao>` | **só o usuário** |
| `python -m historia descanonizar <id> --motivo "..."` | **só o usuário** |

Módulos: `condicoes` (átomos), `carregar` (leitura estrita), `catalogo` (mobs, itens, lojas, classes, fontes de
item, lugares e ocupantes da mesa), `verificar` (H00-H17 e o fecho otimista de alcance), `gerar` (JSON do mod e o
diálogo montado), `motor` (as regras do mod em Python, incluindo as do Q2), `comparar`, `roteiros`, `canone`.

Resultado: as 4 quests e os 5 NPCs do protótipo estão em `historia/prototipo/` com 4 roteiros; o verificador sai
limpo; o JSON gerado tem **0 diferença de comportamento** contra o escrito à mão em 268 estados alcançáveis
(diálogo do Aldric incluído) e não precisa de nada do Q2. Testes: `worldgen/tests/test_historia.py` (41, com um
caso quebrado de propósito para cada código).

**Q2 escrita (2026-11-28), sem compilar; aguarda o teste no jogo.** Tudo da seção 8, exceto o que ficou para
o Q3 (o lugar do NPC vir do ocupante da mesa: no Q2 a posição é escrita no NPC, `posicao: {x, y, z, olhar,
dimensao}`, em coordenada de mundo).

Java:
- `story/`: `WorldFacts` (eventos e estado de região, `data/oldstories_world_facts.dat`), `RegionState`,
  `FactionDefinition` (`data/.../faction/<id>.json`, gerado de `mundo.yaml`), `PlayerFactions` (anexo
  `player_factions`), `Factions` (somar, linhas do diário).
- Condições `not`, `all_of`, `any_of` (codec preguiçoso `TypedRegistry.lazyCodec`), `faction_at_least`,
  `faction_below`, `global_event`, `region_state`; `DialogueCondition.testWorld` para as que não precisam de
  jogador. Ações `faction_add`, `set_class`, `set_event`, `set_region_state`.
- Quest: `giver`, `retired`, `requires.conditions`, `rewards.factions`, `rewards.actions` (ação sem NPC);
  objetivos `reach` (círculo no plano, conferido a cada segundo) e `deliver` (os itens saem ao abrir a conversa
  com o NPC).
- `PlayerFlags`: flag antiga sem prefixo vira `marco:` ao carregar o save; `/oldstories flag set x` grava
  `marco:x` (e aceita `escolha:mina=norte`).
- NPC: `position`, `visible_when`, `faction`, `occupant`, `retired`; `NpcManager` (a cada 2 s, só em área
  carregada) mantém um NPC "gerenciado" por definição com posição e some com ele quando `visible_when` deixa de
  valer, a definição some, é aposentada ou muda de lugar. NPC posto por GM nunca é tocado.
- Diário: seção "Facções" com a faixa em palavras (só facções conhecidas e definidas).
- Comandos: `/oldstories world`, `world event <id> <true|false>`, `world region <id> <estado>`,
  `/oldstories faction list|add|set|forget`.

Python: o compilador escreve `faction/`, resolve `chegar` para coordenada de mundo (lugar da mesa: `posicao` +
`origem_mundo` da vitrine, raio `raio` ou 16; marca: centro e raio dos pontos), escreve `position` do NPC; o motor
faz `deliver` como o Java. **A história está instalada no mod**: os JSON de quest, diálogo, NPC e facção do
protótipo (lista em `historia/instalado.json`) agora são gerados; não edite à mão. O JSON escrito à mão do M7 ficou
em `worldgen/tests/dados/prototipo_escrito_a_mao/`, e o teste de equivalência compara contra ele. 47 testes.

**Roteiro de teste no jogo (Q2):**
1. Compilar e abrir num save que já jogou o protótipo: `/oldstories flag list` mostra `marco:camp_cleared` (ou
   `marco:heard_rumor_mines`) no lugar das flags antigas, e o Aldric reconhece o que você já fez.
2. Personagem novo: a cadeia do Aldric e a prova do Elementalista funcionam como antes (mesmas falas, pão ao
   aceitar, "não estou pronto" abaixo do nível 3/5).
3. `/oldstories faction add guarda_da_vila 25` e abrir o diário: seção "Facções" com "Guarda da Vila: te
   respeitam". `faction add guarda_da_vila -40`: "desconfiam de você".
4. `/oldstories world event feira true`, `/oldstories world region prototipo ameacada`, `/oldstories world`:
   mostra os dois; reiniciar o servidor e conferir que continuam.
5. NPC com lugar: pôr `posicao: {x: ..., y: ..., z: ..., olhar: 90}` (coordenada de onde você está, F3) num NPC
   de `historia/prototipo/npcs/` que ainda não está no mundo, `python -m historia compilar --instalar` e `/reload`:
   ele aparece ali em até 2 s. Com `visivel_quando: [evento feira]` (e um `eventos/feira.yaml`), ligar e
   desligar a feira faz ele aparecer e sumir. Tirar a `posicao` e `/reload`: some.

**Q3 feita (2026-11-28), sem compilar; aguarda o teste no jogo e o olhar na página.**

O NPC no lugar, vindo da mesa:
- **Posto:** onde um NPC fica de pé numa obra. `o.posto(nome, x, y, z, olhar)` no programa da construção (a
  taverna tem `balcao`, atrás do balcão). Sem posto declarado: dois blocos para dentro da porta principal (a
  porta entre um cômodo e o lado de fora, de preferência na frente), olhando para a porta; sem porta, o chão
  andável mais perto do meio.
- **`vitrines/<v>/postos.json`** (versionado, gerado: não edite): os postos de cada construção que está no jogo,
  em coordenada de mundo. `python -m mesa postos` refaz a partir do relatório do último `mesa construir` (que
  também refaz sozinho no fim). Mudou uma obra ou o posto dela: rode `mesa postos` e depois
  `historia compilar --instalar`; o teste `test_postos_json_em_dia_com_as_obras` acusa o esquecimento.
- **O compilador** escreve a `position` do NPC que tem `ocupante`: o posto da construção em que ele trabalha
  (`trabalha_em`, ou `mora_em` se não trabalha numa construção). O ocupante escolhe outro posto com
  `posto: <nome>`. A construção que ainda não está no jogo deixa o NPC sem posição (H18 aviso), e ele não aparece.
- **Região `campina`** em `mundo.yaml`, com 4 NPCs de rascunho nos ocupantes cujas casas estão no mundo
  (taverneiro, pescador, fazendeiro_das_ervas, herbalista_da_granja): nome = ofício, pele vanilla provisória, uma
  fala. Nome, aparência e falas de verdade vêm da ficha do E5 ou do `/quest`. Ferreiro e fazendeiro (do sítio do
  E2) ficam sem NPC enquanto as casas deles não estiverem na vitrine.

A mesa (camada **História**, `GET /api/historia`, código em `worldgen/historia/mapa.py`):
- NPCs como bonecos verdes no posto (com um ponto amarelo quando têm quest); clicar mostra ocupante, construção,
  posto, coordenada, `/tp`, quests e problemas.
- Arcos como linhas tracejadas na cor do arco, de quem oferece até o lugar ou o NPC de cada objetivo; a quest
  escolhida (na lista ou no painel do NPC) acende as linhas dela e desenha o círculo de cada lugar de objetivo com
  o número e o texto.
- Problemas do verificador como selos (vermelho erro, âmbar aviso) no NPC ou no primeiro lugar da quest; a lista
  da esquerda tem todos, clicáveis.
- A camada se refaz sozinha quando muda um arquivo da história, dos ocupantes, das marcas ou o `postos.json`.
- **Gancho** (`G`): uma marca de um ponto com o texto "uma quest aqui, sobre isto"; vira entrada para o `/quest`
  (Q4) e pode ser lugar de objetivo (`marca:<id>`), como qualquer marca.

Python: `mesa/postos.py`, `historia/mapa.py`, H18 em `verificar.py`, `Catalogo.lugar_do_ocupante`; testes em
`worldgen/tests/test_historia_q3.py` (16).

**Roteiro de teste (Q3):**
1. Página: `python -m mesa serve`, camada "história" ligada. Os 4 NPCs aparecem como bonecos: taverneiro na
   taverna, pescador na palafita, fazendeiro na porta do celeiro, herbalista no secador. Clique em um: o painel
   mostra o posto e o `/tp`.
2. Jogo (com o Q2 compilado), no save da campina: `/tp` do painel do taverneiro. Ele está atrás do balcão,
   virado para o salão. Os outros três nos lugares da página. Nenhum `/npc spawn`.
3. Gancho: tecla `G`, clique e escreva; o losango com "?" aparece e fica no `marcas.json`.

**Q4 feita (2026-11-28); aguarda o primeiro arco de verdade.** A skill `/quest` (`.claude/skills/quest/`,
com o modelo da ficha) e três peças no compilador:

| Comando | O que faz |
|---|---|
| `python -m historia contexto [--regiao R] [--gancho <id>]` | `out/historia/contexto.md`: cânone, arcos, fatos (quem produz, quem lê), NPCs e onde estão, ocupantes sem NPC, lugares e marcas com coordenada, construções com postos, mobs, lojas, itens com fonte, o verificador agora. Com gancho: o texto e o que há em até 300 blocos, do mais perto ao mais longe |
| `python -m historia arco <regiao>/<arco> [--roteiros] [--sobrescrever]` | `out/historia/arcos/<regiao>_<arco>.md`: a ficha **derivada** (interface, quests em ordem de jogo, objetivos, falas-chave) e os caminhos que o motor jogou; com `--roteiros`, escreve um roteiro por ramo em `historia/roteiros/<arco>_*.yaml` |

O `arco.yaml` é a interface do arco, lida com rigor e conferida por H19:

```yaml
titulo: Peixe para a taverna
premissa: O taverneiro está sem peixe e o pescador sem rede.
estado: aprovado            # ficha | aprovado | instalado (informativo; a skill muda)
gancho: marca:u0031         # opcional: o gancho da mesa que originou o arco
npcs: [taverneiro, pescador]
consome: [quest chegada concluida, faccao guarda_da_vila >= 10]   # o que vem de fora (o comparador é ignorado)
produz: [marco rede_recuperada, escolha barril]                    # o que outros podem ler ("escolha x" = qualquer opção)
```

"Fora" é outro arco ou um NPC que não é do arco: os NPCs que o arco usa (e os que ele lista) leem o arco por
dentro. Os **caminhos** (`historia/arco.py`) jogam o arco no motor pelo diálogo de verdade: as quests do arco e
tudo de que dependem em ordem de jogo (dependência primeiro, depois nível), subindo o nível quando a quest pede,
um ramo por opção de cada escolha; o que o motor não conseguiu jogar sai como "não jogou X" com o motivo (a quest
do outro lado da escolha, ou um furo). O esperado traz as concluídas, a escolha, os marcos e a classe do fim; a
skill acrescenta uma fala de NPC. A ficha aprovada mora com o arco (`historia/<regiao>/arcos/<arco>/ficha.md`; o
compilador ignora `.md`). Os problemas `arco:` aparecem na camada História da mesa no NPC da primeira quest.
Testes: `worldgen/tests/test_historia_q4.py` (18).

**Pronto quando** (seção 10): o primeiro arco criado pelo `/quest` a partir de um brainstorm ou gancho, sem tocar
em nada canônico e com o verificador limpo.
