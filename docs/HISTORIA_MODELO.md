# História: modelo de NPCs, quests e dependências

> Especificação (Q0), 2026-11-27. Nada implementado ainda. Ordem de trabalho na seção 10.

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
  faccoes.yaml                     facções, faixas em palavras ("desconfiam de você"...)
  campina/                         uma pasta por região
    npcs/<id>.yaml
    arcos/<arco>/arco.yaml         o resumo do arco: premissa, NPCs, fatos que consome e produz
    arcos/<arco>/<quest>.yaml
    eventos/<id>.yaml
  roteiros/<id>.yaml               jogadas de teste (seção 6)
  canone.lock.json                 assinaturas do que é cânone (seção 5)
worldgen/historia/                 o compilador (`python -m historia ...`)
```

### 4.2 NPC

```yaml
id: aldric
nome: Aldric
titulo: Capitão da Guarda
faccao: guarda_da_capital
aparencia: oldstories:textures/entity/npc/aldric_captain.png
ocupante: campina/capitao_da_guarda   # posição e casa vêm da mesa
visivel_quando: []                    # vazio = sempre; regras na seção 7
loja: null
conversas:                            # falas fora de quest; a primeira que valer, na ordem
  - quando: [regiao campina >= ameacada]
    fala: "Dobramos a ronda. Não saia da estrada à noite."
  - quando: [marco camp_cleared]
    fala: "A estrada está mais calma graças a você."
    opcoes:
      - texto: "Precisa de mais alguma coisa?"
        ir: contratos
  - fala: "Circulando, viajante."
```

A identidade (nome, título, aparência, facção, falas) fica na história; **onde o NPC mora e trabalha fica no
ocupante da mesa** (`mora_em`, `trabalha_em`), e a posição sai da construção. Um dado, um dono.

### 4.3 Quest

```yaml
id: estrada_segura
arco: campina/aldric
tipo: arco            # principal | arco | lateral | contrato | rumor
titulo: Ameaça na estrada
diario: "Aldric quer os saqueadores longe da estrada leste."
oferece: aldric
entrega: aldric       # sem entrega = conclui sozinha ao ficar pronta
requer: [nivel >= 1]
objetivos:
  - matar: oldstories:bandit x4
    onde: lugar:acampamento_leste     # lugar ou marca da mesa; só informativo no jogo, conferido no compilador
  - matar: oldstories:bandit_archer x2
recompensas: [xp 80, moedas 20, faccao guarda_da_capital +10]
produz: []
falas:
  oferta:   "Saqueadores tomaram o caminho do leste. Dê um jeito neles."
  aceitar:  "Aceito."
  lembrete: "Ainda há saqueadores na estrada."
  entrega:  "Bom trabalho. A estrada respira de novo."
```

Objetivos: `matar`, `coletar` (com `consumir`), `falar`, e novos `chegar` (um lugar da mesa) e `entregar`
(item a um NPC).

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

Isso produz `escolha:mina=norte` **ou** `escolha:mina=sul`, nunca os dois.

### 4.5 O diálogo é gerado

O diálogo de cada NPC é **montado pelo compilador**: para cada quest que o NPC oferece ou recebe, nós de
oferta, lembrete e entrega, guardados pelo estado certo; depois as `conversas`; por fim a saudação. A
prioridade é fixa: entregar > lembrar > oferecer > conversa > saudação. Ninguém mais escreve a escada de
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
  faixa em palavras de `faccoes.yaml`, nunca o número (GDD §5).
- **Condições novas:** `fact`, `not_fact`, `choice`, `faction_at_least`, `global_event`, `region_state`,
  `any_of`, `not`.
- **Ação nova:** `choose` (grava a opção e aplica os efeitos dela).
- **Quest:** campo `giver` (quem oferece, para o diário), objetivos `reach` (caixa ou raio vindo da mesa) e
  `deliver` (item a um NPC), `retired`.
- **NPC com lugar:** `npc/<id>.json` ganha `position` (vinda da mesa) e `visible_when`. O servidor garante, ao
  carregar e a cada reload, que cada NPC existe uma vez na posição certa, e some com quem foi aposentado. Fim do
  `/npc spawn` à mão. Essa é a ponte mesa → NPC.

## 9. A mesa (Q3)

- `ocupantes/*.yaml` ganham o id do NPC que mora ali; a posição sai da construção (porta, balcão, cadeira).
- A página da mesa ganha uma camada **História**: NPCs como pinos, arcos como linhas entre NPCs e lugares,
  quest selecionada acende os lugares dos objetivos, erros do verificador aparecem no mapa.
- Uma marca nova `gancho` ("uma quest aqui, sobre isto") vira entrada para a skill `/quest`.
- Lugares que quests citam (`lugar:acampamento_leste`) são lugares ou marcas da mesa; o verificador confere.

## 10. Etapas

| Etapa | O que | Pronto quando |
|---|---|---|
| **Q0** | Esta especificação | O usuário aprovou as decisões da seção 11 |
| **Q1** | Compilador e verificador em Python (`worldgen/historia/`), sem mexer no mod | As 4 quests atuais migradas para `historia/prototipo/`; o diálogo do Aldric **gerado** é equivalente ao escrito à mão; testes com casos quebrados de propósito para cada código H01-H16 |
| **Q2** | Acréscimos no mod (seção 8) | Compila; a cadeia do Aldric roda no jogo só com JSON gerado; NPCs aparecem sozinhos na posição |
| **Q3** | Mesa: camada História e ocupante → NPC | NPCs da Campina na página e no jogo vindos da mesma fonte |
| **Q4** | Skill `/quest`: brainstorm → ficha do arco → aprovação → YAML → verificar → roteiro → compilar → instalar | Um arco novo criado do brainstorm sem tocar em nada canônico, com o verificador limpo |

Q1 é o teste do modelo: se ele não pega os problemas da escada do Aldric, o modelo está errado e se corrige
antes de tocar no Java.

## 11. Em aberto

1. **Escopo pessoal x global** (seção 7). Proposta: escolha pessoal nunca muda o mundo dos outros; phasing só
   nos clímax, depois.
2. **Party** na fase 1 ou depois. Proposta: depois.
3. **Onde mora o diálogo livre:** dentro do NPC (`conversas`, proposto) ou em arquivos de conversa à parte quando
   ficar grande.
4. **Rumores e diário** (GDD §6.3): rumor como quest `tipo: rumor` sem entrega que só anota no diário, ou um tipo
   próprio. Proposta: quest `rumor`, para entrar no mesmo grafo.
5. **Contratos da Guilda** (GDD §6.4): repetíveis, fora do grafo de história (não produzem fatos canônicos).
   Precisam de `repetivel` e de um quadro; entram depois do Q2.
6. **Língua dos ids:** português na história (`estrada_segura`), como a mesa; o mod já aceita qualquer id.
