---
name: quest
description: Cria um arco de quests do Old Stories a partir de um brainstorm ou de um gancho da mesa (Q4, docs/HISTORIA_MODELO.md) — lê o contexto da história (fatos, NPCs, lugares, cânone), conduz a entrevista, escreve a ficha do arco para aprovação, gera os YAML em historia/, passa o verificador limpo (H00-H19), gera e confere os roteiros no motor, compila e instala no mod. Use quando o usuário digitar /quest, "/quest gancho <id>", ou pedir para criar, escrever ou planejar uma quest, um arco, uma cadeia de missões, um NPC com história, um rumor ou uma escolha. Não serve para contrato repetível da Guilda (fora do grafo: um YAML curto em historia/<regiao>/contratos/, seção 13 do HISTORIA_MODELO.md), para mob (/forge), item (/forja-item), construção (/lote) nem skill (/forge-skill).
---

# /quest — do brainstorm ao arco instalado

O usuário traz uma ideia ("um pescador que perdeu a rede para algo no lago") ou aponta um **gancho** da mesa
(tecla `G` na página: um ponto com "uma quest aqui, sobre isto"). Você lê o que já existe, entrevista, escreve a
**ficha do arco**, e só depois da aprovação escreve os YAML. O compilador prova o resto. **O arco novo só se
pendura no mundo; nunca o muda por dentro.**

Especificação: `docs/HISTORIA_MODELO.md` (vocabulário na seção 3, formato na 4, cânone na 5, verificador na 6,
pessoal × global na 7, estado e comandos na 12). Exemplo completo: `historia/prototipo/`. Comandos rodam de
`worldgen/` (`python -m historia ...`). Modelo da ficha: `ficha_modelo.md` nesta pasta.

Regras que valem o tempo todo:
- **Nunca rode `canonizar` nem `descanonizar`.** Só o usuário promove ou rebaixa cânone.
- **Não toque em nada canônico** (lista no contexto). Um arco novo pode *exigir* um fato canônico, nunca
  *produzir* um fato de outro dono, nem mudar `requer`/`produz`/objetivos/escolhas/falas de peça canônica.
- **Ids são eternos** (o save guarda o estado das quests): ids novos em português, a-z 0-9 _, o id é o nome do
  arquivo. Quest que já foi instalada nunca se apaga: `aposentada: true`.
- **Nunca edite o JSON gerado** em `src/main/resources/data/oldstories/oldstories/` (lista em
  `historia/instalado.json`): edite o YAML e rode `compilar --instalar`.
- **Não rode Gradle.** O usuário compila e testa no jogo.
- Escolha pessoal muda fala, oferta e reputação, **nunca o mundo dos outros**: `evento:`/`regiao:` só em quest
  `global: true`, rara e combinada com o usuário (H14).
- Textos do jogo em pt-br, com `%player%` onde couber; tom de cada NPC coerente com as falas que ele já tem.

## As etapas e as paradas

`arco.yaml` tem `estado`: `ficha → aprovado → instalado`. **Duas paradas** esperam o usuário: a ficha do arco
(antes de qualquer YAML de quest) e a ficha derivada com os roteiros (antes de instalar). A terceira, o jogo, é
dele.

### 1. Ler o mundo (sem parar)

```
python -m historia verificar                      # tem de estar limpo ANTES; se não estiver, avise e não comece
python -m historia contexto                       # out/historia/contexto.md
python -m historia contexto --gancho <id>         # com gancho: out/historia/contexto_<id>.md, começa pelo gancho
```

Leia o contexto inteiro. Anote: o cânone (intocável), os fatos que já existem e quem os lê (onde o arco pode se
pendurar), os NPCs e onde estão no jogo, os **ocupantes sem NPC** (candidatos naturais a NPC novo: o id do NPC é
o id do ocupante), os lugares e marcas com coordenada (para `onde:`/`chegar:`), os mobs com nível, os itens com
fonte (H10). Com gancho: o texto dele é o pedido do usuário; o "perto" diz quem mora ali e o que há em volta.

Se o arco pedir um NPC cuja casa não está no jogo, um mob que não existe ou um lugar que a mesa não tem, diga já
(é trabalho de `/lote`, `/forge` ou da mesa) e proponha o que dá para fazer com o que existe.

### 2. Entrevista e ficha — PARADA 1

Poucas perguntas por vez, sempre com a sua proposta já escrita para o usuário só corrigir: a premissa em duas
frases, quem pede e por quê (o que o NPC ganha ou perde), o tom, onde acontece, quantas quests (um arco bom tem 2
a 4), se há escolha e o que cada lado custa, o que o mundo lembra depois (os marcos que outros arcos poderão ler),
o nível e a classe. Confira o pedido **contra o contexto**: "o pescador ainda não tem nome nem falas; dou nome e
voz a ele neste arco?", "o lago tem mob? só há `wolf` nível 2 perto; uso esse ou pedimos um mob novo?".

Escreva a ficha em `historia/<regiao>/arcos/<arco>/ficha.md` (modelo em `ficha_modelo.md`) e o `arco.yaml`
com `estado: ficha`, `gancho: marca:<id>` se veio de um, `npcs`, `consome` e `produz` (a interface). Mostre a
ficha ao usuário. Ele aprova ou pede ajuste; refaça só o pedido. Aprovada: `estado: aprovado`.

### 3. Escrever os YAML (sem parar)

Um arquivo por quest em `historia/<regiao>/arcos/<arco>/<quest>.yaml`; NPC novo em
`historia/<regiao>/npcs/<id>.yaml` com `ocupante: <vitrine>/<id>` (nunca `posicao` junto, H18). O formato está na
seção 4 da especificação; copie a forma de `historia/prototipo/arcos/`. Pontos que pegam:

- **Oferta:** sem `entrada: false`, a oferta vira entrada do NPC sozinha (o diálogo é gerado). Use
  `entrada: false` + `ir: oferta <quest>` numa fala só quando o NPC **não** for canônico: acrescentar opção num
  NPC canônico muda a assinatura dele (H12).
- **Nível:** quest com `nivel >= N` precisa de `falas.nao_pronto` (senão H15).
- **Fala que dá algo** (xp, moedas, item, facção, classe) fora da recompensa da quest precisa de guarda (H17):
  `quando: [{nao: marco X}]` e `efeitos: [..., marco X]`.
- **Escolha** só na entrega (seção 4.4); as opções são exclusivas de graça.
- **Marco que ninguém lê ainda** mas é de propósito (um gancho para o futuro): ponha em `terminais` da quest (H04)
  e em `produz` do `arco.yaml`.
- **Atuação:** `gesto` e `plano` nas falas que pedem (`docs/CONVERSA.md`, seção 2). As falas de quest já têm um padrão; marque só onde
  o gesto muda o que a frase diz, e guarde `plano: perto` para o que pesa.
- **YAML 1.1:** `no`, `sim`, `yes`, `on`, `off` como chave viram booleano (por isso a fala do objetivo é
  `conversa`). Aspas em toda fala com `:`.
- NPC de rascunho (o Q3 deixou 4 na Campina, nome = ofício): dar nome, aparência e falas a ele é permitido se a
  ficha disse; ele não é canônico. Mantenha o id.

### 4. Verificador limpo (sem parar)

```
python -m historia verificar
```

O alvo é **zero erros e zero avisos do arco novo** (H19 confere a interface do `arco.yaml` contra o que as
quests fazem de verdade). Aviso que fica precisa de causa verificada e dita ao usuário; nunca encolha o arco
para calar o verificador. Aviso que já existia antes do arco não é seu: deixe e mencione.

### 5. Ficha derivada e roteiros — PARADA 2

```
python -m historia arco <regiao>/<arco> --roteiros
```

Escreve `out/historia/arcos/<regiao>_<arco>.md` (a ficha **derivada** dos YAML: interface, quests em ordem de
jogo, objetivos, falas-chave, e os caminhos) e um roteiro por ramo em `historia/roteiros/<arco>_*.yaml`: o motor
joga o arco pelo diálogo de verdade, quest por quest, cada opção de cada escolha. Leia:
- **"não jogou X"** num caminho: é a quest do outro lado da escolha (esperado; o roteiro já diz
  `nao disponivel X`) ou um furo (oferta que não aparece, objetivo impossível): conserte o YAML.
- Compare a ficha derivada com a aprovada, item por item. Divergiu: o YAML está errado, não a ficha.
- Acrescente em cada roteiro pelo menos um `npc <id> diz "trecho"` que prove a conversa certa depois do arco.
  Os roteiros entram no verificador (H16) para sempre: são o teste de regressão do arco.

```
python -m historia roteiros
python -m historia verificar
```

Guarda final, **antes de mostrar**: `git status --short historia/` e `git diff historia/`. Só podem aparecer os
arquivos novos do arco, NPCs novos, roteiros novos e as mudanças em NPCs de rascunho que a ficha previu. Qualquer
outra coisa (quest de outro arco, `canone.lock.json`, `ids.json` à mão): desfaça.

Mostre ao usuário a ficha derivada (o caminho do arquivo e um resumo), os roteiros e o que você acha fraco
(fala genérica, objetivo de "mate 4 X" sem motivo, escolha sem custo). Ele aprova ou pede ajuste.

### 6. Instalar e entregar o teste

```
python -m historia compilar --instalar            # escreve o JSON no mod e acrescenta os ids em historia/ids.json
```

`arco.yaml` passa a `estado: instalado`. Na mesa (`python -m mesa serve`, camada "história"), o arco aparece como
linhas entre o NPC e os lugares dos objetivos: confira você mesmo pela `GET /api/historia` (o arco e as quests
estão lá, sem problemas). Entregue ao usuário o roteiro de teste no jogo: `/reload` (ou reiniciar o servidor),
o `/tp` do NPC que oferece (o contexto tem a coordenada do posto), a ordem das quests, o que dizer, onde ir, e o
que conferir no fim (a fala de depois, o diário). O Java do Q2 precisa estar compilado pelo usuário.

Commit quando o usuário aprovar o arco (o projeto faz commit por feature, com a árvore limpa).

## Armadilhas

- `python -m historia contexto` lê o `postos.json`: NPC cuja construção mudou só aparece no lugar novo depois de
  `python -m mesa postos` (ou `mesa construir`) e de `compilar --instalar`.
- Objetivo `chegar` em `marca:<id>` usa o centro e o raio dos pontos da marca; um gancho é um ponto só (raio 8).
- O fecho do verificador é otimista; o que ele não pega, o roteiro pega. Não pule a parada 2.
- A ficha aprovada é o contrato: arco que cresceu no meio do caminho volta à parada 1.
