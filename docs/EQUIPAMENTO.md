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

### 3.4 Os atributos (rumo decidido em 2026-11-29; números em `attribute/*.json`)
RPG de ação: o jogador **não tem esquiva passiva** (a esquiva é a de ação) e **o mob nunca erra por dado**: só a
esquiva do jogador evita um golpe. Quem pode errar é o **golpe físico do jogador**, contra a evasão do mob, com o
erro visível (o mob desvia ou apara, com animação e "Errou") e com teto.

| Atributo | O que faz |
|---|---|
| **FOR** | Teto do dano físico (e um pouco do piso). Requisito de toda arma física. |
| **DES** | Piso do dano físico (dano mais constante) e precisão contra a evasão do mob. **Velocidade de conjuração** (sai da AGI). Janelas dos mini-jogos de ofício. |
| **AGI** | Atributo das classes físicas: stamina, velocidade de ataque e mobilidade. O que ela faz na esquiva de ação está em aberto (nunca janela de invulnerabilidade maior: ver abaixo). |
| **SOR** | Chance de crítico físico. Coleta e drops. |
| **VIT** | Vida, defesa base, menos tempo em controle e status físicos (lamaçal, atordoar, congelar) e **resistência a empurrão** (o paladino toma o golpe e fica; o mago voa). |
| **INT** | Dano mágico e mana; resistência mágica base e resistência a efeitos mágicos (escuridão e afins, mobs do Vazio). |

- **Dano físico em faixa:** cada golpe sorteia entre mínimo e máximo; o máximo vem da arma e da FOR, o mínimo é uma
  fração do máximo que sobe com a DES (com teto).
- **Crítico físico:** não erra, ignora a defesa física e não sorteia: é o **dano máximo + o bônus de crítico** (base
  no JSON; arma, afixo e runa podem somar).
- **Esquiva de ação, regra de segurança:** a janela de invulnerabilidade é **fixa para todos**. Atributo nenhum a
  aumenta, senão quem empilha AGI e stamina nunca é acertado.
- Em aberto: crítico na magia (proposta: não; o pico da magia vem dos combos elementais e das naturezas) e o papel da
  AGI na esquiva (distância, custo, fadiga de esquivas seguidas).

### 3.3 Dos mobs
A `defense` única de hoje (dano × 100 / (100 + defesa), `DamagePipeline`) vira **defesa** contra físico e
**resistência** contra mágico. Um construto com defesa alta cai na magia; um espírito com resistência alta, no
físico. A natureza continua por cima, pela propriedade da skill.

## 4. Requisitos
- `requires`: `{"attributes": {"strength": 80}, "classes": ["oldstories:paladin"]}`, os dois opcionais.
- **Sem o requisito, não usa** (decidido 2026-11-29): a armadura não equipa e a arma não ataca, com aviso na tela.
  Nada de penalidade parcial.
- A ficha mostra o requisito em vermelho quando o jogador não tem.

## 5. Tier, qualidade e de onde vêm os números
- **Família e tamanho** dão a base (espada curta: rápida e leve; espada longa: lenta e pesada).
- **Tier do material** multiplica (ferro, ferro velado, material de chefe). Regra da ferraria mantida: o material dá
  o tier, a técnica dá a qualidade, o chefe dá o material para o ferreiro.
- **Qualidade** (comum, bem feita, excelente, obra-prima): da técnica na forja, ou rolada no drop. Ajusta os números
  dentro de uma faixa e pode abrir slots de runa (seção 8).
- **Afixos:** propriedades especiais (prefixo/sufixo, GDD §12), da técnica na forja ou da sorte no drop.

## 6. Durabilidade e reparo
- Arma e armadura gastam com o uso; em 0 a peça **não quebra**: fica "danificada" e para de dar os números até o
  reparo (decidido 2026-11-29).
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

## 8. Refino e pedras rúnicas (dois sistemas; desenho depois)
Objetivo decidido: **o item de endgame chega cru e cresce com o jogador.** Decidido em 2026-11-29:
- **Refino** (+1, +2, +3...): sobe os números do próprio item. Custo, chance de falhar e teto: a desenhar.
- **Runas:** encantamento **à parte do refino**, nos slots do item; dão mais números ou números novos (e, depois,
  um efeito visual na arma, como brilho). **Fora do escopo por enquanto.**
A ficha do item já reserva o nível de refino e os slots.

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
| **E4** | Refino; runas depois, quando decididas |

A ferraria (O5b, O6) passa a escrever nesse componente; o combate físico, quando vier, lê dele.

## 11. Em aberto
- **FOR é o atributo de todas as armas físicas** (decidido 2026-11-29). O papel de AGI, DES, SOR, VIT e INT está em
  discussão (rumo na conversa: dano físico em faixa, DES sobe o piso e a precisão, FOR o teto, SOR o crítico que não
  erra e ignora a defesa; mobs podem desviar do golpe; sem esquiva passiva do jogador, que já tem a esquiva de ação).
- Refino: custo, falha e teto. Runas: depois.
- Arco e armas à distância: chave própria (`projectile_attack`) ou o ataque físico?
