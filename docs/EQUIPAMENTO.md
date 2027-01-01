# Equipamento: atributos de item, requisitos, durabilidade e a ficha do item

> Status: E1 e E2 escritas em 2026-11-29 (Java sem compilar; ver seção 12). Pré-requisito da ferraria
> (OFICIOS_FERRARIA.md seções 19 e 20) e de todo drop do jogo.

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
- `requires`: `{"attributes": {"strength": 80}, "classes": ["oldstories:paladin"]}`, os dois opcionais. Com `"any": {"agility": 3, "dexterity": 3}` basta um.
- **Sem o requisito, não usa** (decidido 2026-11-29): a armadura não equipa e a arma não ataca, com aviso na tela.
  Nada de penalidade parcial. Vale também para quem perde o atributo depois (2026-12-31): arma, escudo e armadura saem do
  corpo para a mochila em até um segundo, com o motivo na tela (`Places.sweep`).
- A ficha mostra o requisito em vermelho quando o jogador não tem.

## 5. Tier, qualidade e de onde vêm os números
- **Família e tamanho** dão a base (espada curta: rápida e leve; espada longa: lenta e pesada).
- **Tier do material** multiplica (ferro, aço, material mágico, material de chefe; ver `OFICIOS_FERRARIA.md` §5). Regra da ferraria mantida: o material dá
  o tier, a técnica dá a qualidade, o chefe dá o material para o ferreiro.
- **Qualidade** (comum, bem feita, excelente, obra-prima): da técnica na forja, ou rolada no drop e no baú. Multiplica **só o número principal** da peça
  (lista `main` de `roll/default.json`) e decide quantos bônus ela tem (0 a 3). Pode abrir slots de runa (seção 8).
- **Bônus sorteados** (feitos em 2026-12-31, `REFINO.md` 6.1): atributo, crítico, velocidade, vida, mana, sempre pela sorte, na forja e no drop. Moram no
  `equipment_state` da peça. Ponto de atributo de bônus soma nos números, mas não conta para requisito.

## 6. Durabilidade e reparo
- Arma e armadura gastam com o uso; em 0 a peça **não quebra**: fica "danificada" e para de dar os números até o
  reparo (decidido 2026-11-29).
- **Ferreiro (jogador):** repara na própria oficina, gastando material do metal da peça (O9 da ferraria; a
  afinação pelo autor também).
- **Ferreiro NPC:** repara por moedas, preço pelo tier e pelo quanto falta. Couro e tecido, os ofícios deles.

## 7. A ficha do item (o tooltip do mod)
Ao passar o mouse, uma janela própria no lugar da dica vanilla, para **todo** item do mod:
- nome com a cor da qualidade e o tipo. **O tier não aparece em lugar nenhum** (2026-12-31): é só lógica interna;
- números principais (ataque físico ou mágico, velocidade, alcance; ou defesa e resistência);
- requisitos (vermelho se faltar);
- afixos; slots de runa (vazios e preenchidos);
- durabilidade;
- origem: "Forjada por X", a qualidade da técnica e a têmpera; ou de onde caiu.
Itens sem número (material, consumível) mostram o que fazem em uma linha.

## 8. Refino e pedras rúnicas
> O refino está no jogo desde 2026-12-31: regras, bancada, peça quebrada e o que vem depois (sorteio e armaduras) em `REFINO.md`.

Objetivo decidido: **o item de endgame chega cru e cresce com o jogador.** Decidido em 2026-11-29:
- **Refino** (+1 a +10): sobe os números do próprio item. Custo, chance, falha e teto em `refine/<grupo>.json`.
- **Runas:** encantamento **à parte do refino**, nos slots do item; dão mais números ou números novos (e, depois,
  um efeito visual na arma, como brilho). **Fora do escopo por enquanto.**
O nível de refino e a quebra ficam no `equipment_state`; a ficha mostra os números já refinados e "+N" no nome.

## 9. Dados (proposta)
| Pasta | O que tem |
|---|---|
| `attribute/` | o que cada ponto de atributo soma (FOR → ataque físico...) |
| `equipment_stat/` | cada chave de número: nome, formato na ficha, como entra na conta |
| `equipment/<item>.json` | item de números fixos: família, tier, números, requisitos, durabilidade, slots |
| `refine/<grupo>.json` | o refino de uma faixa de tiers: minério, chance, o que a falha faz, custo e quanto cresce |
| `roll/default.json` | o sorteio: peso de cada qualidade, quantos bônus e a faixa de cada um por tipo de peça |
| componente `oldstories:equipment` | os números rolados de um item forjado ou dropado (qualidade, afixos, durabilidade, runas) |

## 10. Etapas (proposta, a aprovar)
| Etapa | O quê |
|---|---|
| **E0** | Esta spec fechada (seções 4, 6 e 8 decididas) |
| **E1** | Chaves de equipamento, `attribute/` em JSON, ataque e defesa físicos e mágicos no `DamagePipeline`, defesa e resistência dos mobs |
| **E2** | Requisitos (atributo e classe) e a ficha do item |
| **E3** | Durabilidade e reparo no NPC (o do ferreiro jogador é a O9) |
| **E4** | Refino (**feito 2026-12-31**, `REFINO.md` R1); runas depois, quando decididas |

A ferraria (O5b, O6) passa a escrever nesse componente; o combate físico, quando vier, lê dele.

## 11. Em aberto
- **FOR é o atributo de todas as armas físicas** (decidido 2026-11-29). O papel de AGI, DES, SOR, VIT e INT está em
  discussão (rumo na conversa: dano físico em faixa, DES sobe o piso e a precisão, FOR o teto, SOR o crítico que não
  erra e ignora a defesa; mobs podem desviar do golpe; sem esquiva passiva do jogador, que já tem a esquiva de ação).
- Runas: depois.
- Arco e armas à distância: chave própria (`projectile_attack`) ou o ataque físico?

## 12. Estado

- 2026-11-29: **E1 e E2 escritas, Java sem compilar; aguardam o teste no jogo.**
  - **Números do personagem em JSON:** `combat/default.json` (base, por nível, tetos, acerto, esquiva, arco do golpe)
    e `attribute/<atributo>.json` (o que cada ponto soma). `CharacterStats` soma base + nível + atributos +
    equipamento ativo e aplica os tetos; `PlayerStats.stats()` guarda o último cálculo. As fórmulas fixas do
    `StatFormulas` (vida, mana, stamina, esquiva) saíram do Java. Números iniciais: FOR +1 teto; DES +1% piso, +1
    precisão, +3 conjuração; AGI +3 stamina, +0,5/s recuperação, +1% ataque, +1% fôlego e +0,5% distância de esquiva;
    SOR +0,5% crítico, +1% chance de efeito; VIT +10 vida, +1 defesa, +0,8% controle, +1% empurrão; INT +8 mana, +1
    resistência, +0,8% efeitos mágicos. Vida, mana e stamina de base iguais às de antes. **Desde 2026-12-27** (BALANCO_COMBATE, seção 10): FOR +0,35
    teto, INT +0,7 Poder Mágico (era 2), VIT +8 vida, cada nível +7 de vida (era 5); ferro 4, aço 5 de ataque (eram 5 e 8).
  - **FOR aceita pontos.** A conjuração passou da AGI para a DES. A esquiva tem janela de invulnerabilidade fixa e
    fadiga: cada esquiva colada (1,5 s) custa +50%, menos o que a AGI tira; a AGI também alonga o dash.
  - **Dano físico × mágico:** tag de dano `oldstories:magic` (skills e magia vanilla); o resto é físico. Mobs têm
    `defense`, `resistance` (sem ela, vale a defesa: os mobs de antes continuam iguais contra magia) e `evasion`.
    O jogador também reduz o dano pela defesa (físico) e resistência (mágico).
  - **Golpe físico do jogador** (enquanto o combate físico novo não existe, o ataque de arma do jogo passa por
    `PhysicalAttack`): arma sem requisito não ataca; erro contra a evasão ("Errou"); dano sorteado entre piso e
    teto; crítico = teto + 40%, ignora a defesa, nunca erra, número com "!"; clique sem carga vale menos; o arco do
    golpe passa 25% aos vizinhos. O foco mágico soma `magic_power`% ao dano das magias (trocado em 2026-12-20:
    `magic_power` virou o Poder Mágico em pontos, e as skills dão uma porcentagem dele; docs/CLASSES_MAGO.md seção 3).
  - **Status:** tags `oldstories:crowd_control` (lentidão, lama) e `oldstories:magic_affliction` (cegueira,
    escuridão, náusea) duram menos com a VIT e a INT. A SOR sobe a chance de efeito secundário das magias.
  - **Equipamento:** `equipment/<item>.json` (tipo, lugar, família, tier, números, requisitos, durabilidade, slots
    de runa) e o componente `oldstories:equipment_state` (desgaste, refino, qualidade). Requisito de atributo e de
    classe; sem ele a arma não ataca, a armadura volta ao inventário e nada soma. Arma gasta 1 por golpe que acerta,
    armadura e escudo 1 por golpe levado; no fim fica danificada (aviso, para de somar). Velocidade de ataque,
    resistência a empurrão e alcance vão como modificadores do próprio jogo. Equipamentos de hoje: Espada da Guilda,
    espada curta, espada curta de ferro velado e os dois cajados (Galho Retorcido, tier 1; Cajado Chamuscado, tier 2).
  - **A ficha do item:** todo item do mod e todo equipamento ganham uma ficha com moldura na cor da qualidade (vermelha
    se danificada): nome, tipo · qualidade · tier, números, "Seu golpe: X a Y · crítico Z%" com o personagem de agora,
    slots de runa, requisitos (vermelhos quando faltam), durabilidade, as linhas dos outros sistemas e uma linha do que
    o item é (descrições novas no lang, pt-br e inglês). As definições vão ao cliente ao entrar e a cada /reload.
  - **Tela de personagem:** descrição nova de cada atributo; dano físico sem arma, crítico, precisão, defesa e
    resistência.
  - Fora daqui: reparo no NPC (E3), refino (E4, feito depois), runas, o combate físico novo, armaduras do mod.
  - Roteiro de teste:
    1. Tela de personagem (K): pôr pontos em FOR, DES, SOR, VIT e INT e ver os números de baixo mudarem; a vida sobe
       com VIT, a mana com INT.
    2. Passar o mouse na Espada da Guilda, na espada curta e no cajado: ficha com moldura, números, "Seu golpe",
       requisito (FOR 3 da espada curta em vermelho com FOR baixa) e durabilidade.
    3. Espada curta com FOR abaixo de 3: não ataca e avisa. Com FOR 3: ataca; números de dano variam entre piso e
       teto; "Errou" às vezes contra um mob com `evasion`; crítico com "!" (pôr muita SOR para ver).
    4. Bater até gastar a durabilidade (ou dar `oldstories:equipment_state={wear:299}` por comando): aviso de
       danificada e a ficha vermelha; ela para de somar.
    5. Esquivar várias vezes seguidas: a stamina cai mais rápido a cada esquiva colada. AGI alta: dash mais longo e a
       fadiga menor; a janela de invulnerabilidade igual.
    6. Elementalista com DES alta conjura mais rápido; cajado na mão aumenta o dano das magias e a mana.
    7. Levar golpe de mob com VIT baixa e alta: com VIT alta empurra menos; lama dura menos.
