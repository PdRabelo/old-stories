# Modelo da ficha do arco

Fica em `historia/<regiao>/arcos/<arco>/ficha.md` (versionada junto com o arco; o compilador ignora `.md`).
Curta: o usuário lê em dois minutos. Tudo o que vira YAML está aqui; o que não está aqui não entra no arco.

```markdown
# <Título do arco> — `<regiao>/<arco>`

Origem: brainstorm de <data> | gancho `marca:<id>` ("<texto do gancho>")
Estado: ficha

## Premissa
Duas a quatro frases: quem, o que está errado, o que o jogador faz, o que muda para ele no fim.

## Tom
Uma linha por NPC (como fala, o que quer). Para NPC existente, o tom das falas que ele já tem.

## NPCs
| id | quem | novo? | ocupante | onde está no jogo |
|---|---|---|---|---|
| pescador | Tobias, pescador da palafita | dá nome ao rascunho | campina/pescador | casa_palafita/porta (-476, 72, 111) |

## Quests em ordem
### 1. <Título> — `<id>` (tipo lateral | arco | principal | rumor)
- oferece / entrega: <npc> / <npc ou "sozinha">
- requer: nivel >= N, quest X concluida, marco Y ...
- objetivos: matar oldstories:bandit x3 em marca:u0010; falar pescador ("o que ele diz")
- recompensas: xp N, moedas N, item ..., faccao F +N
- produz: marco ...
- escolha (se houver): `<id>` — "<pergunta>": <opção> → <efeito/custo>; <opção> → <efeito/custo>
- fala-chave da oferta: "..."

## Interface (vira o arco.yaml)
- consome: (o que vem de fora: quests, marcos, escolhas, facções, classe, eventos)
- produz: (o que outros arcos poderão ler: marcos, a escolha)
- cânone tocado: nenhum (só lido: ...)

## Roteiros
- <arco>_caminho: o caminho principal; esperado: concluídas, marco, `npc X diz "..."`
- um por opção de escolha

## Fora do arco (pedidos para outras skills)
- mob novo, construção, lugar na mesa, item com fonte — ou "nada"
```
