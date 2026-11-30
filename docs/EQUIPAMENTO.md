# Equipamento: atributos de item, requisitos, durabilidade e a ficha do item

> Status: rascunho de conversa (2026-11-29). Pré-requisito da ferraria (OFICIOS_FERRARIA.md seção 19 e O6) e de todo
> drop do jogo. Nada aqui tem código ainda.

## 0. Em uma frase

Todo equipamento do mod tem números próprios (não os do Minecraft), pede atributos e às vezes classe para ser usado,
gasta com o uso e se conserta no ferreiro, e mostra tudo numa ficha própria ao passar o mouse.

## 1. O que o usuário já decidiu (2026-11-29)

- **Dano físico e dano mágico separados**, com defesas separadas nos mobs. A **natureza** do mob (Sagrado,
  Corrompido, Abissal...) é outra camada, por cima: vale para a propriedade da skill (GDD §9), não troca o tipo do dano.
- **Requisitos opcionais em todo item:** de atributo (ex.: FOR 80) e de classe (ex.: Paladino). Sem requisito de
  atributo = 0; sem requisito de classe = todas as classes. Ninguém é travado por classe por padrão: o mago pode usar
  a espada se tiver a FOR que ela pede, e bate menos que uma classe física porque não investe em FOR.
- **O atributo dá a base; a arma dá bônus em cima:** a FOR aumenta o dano físico do personagem; a espada soma ataque
  físico, velocidade de ataque, alcance e afins.
- **Durabilidade em arma e armadura.** O ferreiro conserta os próprios itens; quem não é ferreiro paga o ferreiro NPC
  da cidade (itens de metal; outros materiais, o ofício deles).
- **Pedras rúnicas** existem para que o item de endgame **não chegue pronto**: o grind continua depois do drop. O
  desenho está em aberto (seção 8).

## 2. Princípios

- **Combate não é vanilla.** Nada aqui supõe clicar no mob com espada: o combate físico vai ser refeito (como o mágico
  já é, por skills). Os números do item alimentam o que o combate físico vier a ser (golpes, skills de arma).
- **O papel de cada atributo ainda está aberto** (AGI, DES e SOR em discussão; a Elementalista é a única classe
  pronta). Por isso: **a regra de cada atributo mora em JSON** (`attribute/<id>.json`: o que cada ponto soma), e o
  item só fala de números de equipamento e de requisitos. Redefinir um atributo não toca em item nenhum.
- **Números em JSON, nunca no Java** (o projeto inteiro). Item forjado leva os números rolados no próprio item (Data
  Component); item de drop fixo lê do JSON.
- **Resistência, nunca imunidade** (GDD §9.3), também no físico × mágico.

## 3. Os números

### 3.1 Do personagem (calculados)
| Número | De onde vem |
|---|---|
| Ataque físico | atributos (FOR na proposta) + bônus de arma |
| Ataque mágico | atributos (INT) + bônus de foco |
| Defesa (física) | armadura + atributos/buffs |
| Resistência (mágica) | armadura + atributos/buffs |
| Velocidade de ataque, alcance | arma |
| Vida, mana, stamina | atributos (já existem: VIT, INT, AGI) |

### 3.2 Do item (chaves de equipamento, lista aberta em JSON)
`physical_attack`, `magic_attack`, `attack_speed`, `reach`, `defense`, `resistance`, `max_health`, `max_mana`,
`cast_speed`, `mana_cost`... Cada chave diz como aparece na ficha e como entra na conta. Item novo combina as chaves
que quiser; chave nova é JSON (e o Java que a lê, uma vez).

### 3.3 Dos mobs
A `defense` única de hoje (dano × 100 / (100 + defesa), `DamagePipeline`) vira **defesa** contra físico e
**resistência** contra mágico. Um construto com defesa alta cai na magia; um espírito com resistência alta, no
físico. A natureza continua por cima, pela propriedade da skill.

## 4. Requisitos
- `requires`: `{"attributes": {"strength": 80}, "classes": ["oldstories:paladin"]}`, os dois opcionais.
- **Em aberto:** o que acontece sem o requisito. Proposta: **não equipa** (armadura) e **não ataca** com a arma
  (aviso na tela), em vez de penalidade parcial: mais claro e sem conta escondida.
- A ficha mostra o requisito em vermelho quando o jogador não tem.

## 5. Tier, qualidade e de onde vêm os números
- **Família e tamanho** dão a base (espada curta: rápida e leve; espada longa: lenta e pesada).
- **Tier do material** multiplica (ferro, ferro velado, material de chefe). Regra da ferraria mantida: o material dá
  o tier, a técnica dá a qualidade, o chefe dá o material para o ferreiro.
- **Qualidade** (comum, bem feita, excelente, obra-prima): da técnica na forja, ou rolada no drop. Ajusta os números
  dentro de uma faixa e pode abrir slots de runa (seção 8).
- **Afixos:** propriedades especiais (prefixo/sufixo, GDD §12), da técnica na forja ou da sorte no drop.

## 6. Durabilidade e reparo
- Arma e armadura gastam com o uso; em 0 a peça **não quebra**, fica "danificada" e para de dar os números até o
  reparo (perder um item de endgame por desgaste é punição demais; **em aberto**, confirmar).
- **Ferreiro (jogador):** repara na própria oficina, gastando material do metal da peça (O9 da ferraria; a
  afinação pelo autor também).
- **Ferreiro NPC:** repara por moedas, preço pelo tier e pelo quanto falta. Couro e tecido, os ofícios deles.

## 7. A ficha do item (o tooltip do mod)
Ao passar o mouse, uma janela própria no lugar da dica vanilla, para **todo** item do mod:
- nome com a cor da qualidade, tipo e tier;
- números principais (ataque físico ou mágico, velocidade, alcance; ou defesa e resistência);
- requisitos (vermelho se faltar);
- afixos; slots de runa (vazios e preenchidos);
- durabilidade;
- origem: "Forjada por X", a qualidade da técnica e a têmpera; ou de onde caiu.
Itens sem número (material, consumível) mostram o que fazem em uma linha.

## 8. Pedras rúnicas (em aberto)
Objetivo decidido: **o item de endgame chega cru e cresce com o jogador.** Direções para a conversa:
- **Slots que se abrem com uso:** o item ganha experiência no combate e abre slots; as runas vêm de grind (dungeon,
  chefe, Ecos).
- **Refino em níveis:** cada refino (+1, +2...) pede material raro e pode falhar; runa é o catalisador.
- **Runas que despertam:** a runa encaixada é fraca e cresce ao matar o tipo de mob dela (casa com o bestiário e as
  naturezas).
Decidir o caminho antes do código; a ficha do item já reserva o espaço.

## 9. Dados (proposta)
| Pasta | O que tem |
|---|---|
| `attribute/` | o que cada ponto de atributo soma (FOR → ataque físico...) |
| `equipment_stat/` | cada chave de número: nome, formato na ficha, como entra na conta |
| `equipment/<item>.json` | item de números fixos: família, tier, números, requisitos, durabilidade, slots |
| componente `oldstories:equipment` | os números rolados de um item forjado ou dropado (qualidade, afixos, durabilidade, runas) |

## 10. Etapas (proposta, a aprovar)
| Etapa | O quê |
|---|---|
| **E0** | Esta spec fechada (seções 4, 6 e 8 decididas) |
| **E1** | Chaves de equipamento, `attribute/` em JSON, ataque e defesa físicos e mágicos no `DamagePipeline`, defesa e resistência dos mobs |
| **E2** | Requisitos (atributo e classe) e a ficha do item |
| **E3** | Durabilidade e reparo no NPC (o do ferreiro jogador é a O9) |
| **E4** | Pedras rúnicas, depois de decididas |

A ferraria (O5b, O6) passa a escrever nesse componente; o combate físico, quando vier, lê dele.

## 11. Em aberto
- O papel de AGI, DES e SOR (e se FOR é o atributo físico de todas as armas ou só das pesadas).
- Sem requisito: não usa, ou usa com penalidade?
- Durabilidade em 0: danificada (proposta) ou quebra?
- Pedras rúnicas: qual das direções da seção 8 (ou outra).
- Arco e armas à distância: chave própria (`projectile_attack`) ou o ataque físico?
