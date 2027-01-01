# Refino, sorte nos itens e armaduras

> **Estado (2027-01-01): R1 a R5 estão no jogo**, conferidas por foto no laboratório; falta o teste do usuário. A R5 tem os seis conjuntos de armadura (24
> peças). **Nenhum mob solta equipamento, Corisco ou Fragmento**: de onde eles caem é decisão do usuário, mais tarde. Por isso o dano dos mobs ainda
> **não** subiu (6.2). A ordem está na seção 8 e o roteiro de teste na 9.

**Decidido pelo usuário em 2026-12-31:**
1. **Corisco** refina os tiers 0 a 3. Tiers 4 e 5 pedem a **Brasa Funda**, a criar. **Nada do Véu** em equipamento antes de níveis muito mais altos; a Espada Curta de Ferro Velado (tier 2) foi apagada.
2. O item raro é o **Fragmento do Império**. A flor que não murcha fica guardada para outro tipo de item, como poção.
3. Peça quebrada **tem conserto**: uma igual, inteira, é gasta.
4. Armadura **só por atributo**, sem trava de classe.
5. As chances e os custos servem para começar; serão revistos quando o drop do jogo oficial existir.

## 1. Refino, do +1 ao +10

| Para chegar a | Chance | Se falhar | Minério | Moedas | O item cresce |
|---|---|---|---|---|---|
| +1, +2, +3, +4 | 100, 95, 90, 85% | nada | 1 | 5, 8, 12, 16 | 3% cada |
| +5, +6, +7 | 75, 65, 55% | desce um nível | 2 | 30, 40, 55 | 4% cada |
| +8, +9, +10 | 45, 35, 25% | **quebra** | 4 | 90, 130, 180 | 5, 5, 6% |

- **O que cresce:** só o número principal da peça (ataque, Poder Mágico, bloqueio, defesa e resistência), **+40% no +10**. Velocidade, alcance e
  bônus sorteados não crescem, para não multiplicar uma coisa pela outra.
- **Bloqueio** cresce ao contrário: é o que *passa* pelo escudo que encolhe, senão o +10 bloquearia 100%.
- **Tudo mora em `data/oldstories/oldstories/refine/corisco.json`.** Mudou lá, mudam o jogo, a tela, a calculadora (`python -m forge.lab.balanco.refino`, de
  `art/`) e o laboratório.
- **O segundo grupo** (tiers 4 e 5) será outro arquivo na mesma pasta, com o minério dele. Proposta de custo: 4 vezes mais moedas.

**Quanto custa em média**, somando as falhas:

| Até | Sem proteção | Com o Fragmento do +8 em diante |
|---|---|---|
| +4 | 4 minérios, 46 moedas | |
| +7 | 20 minérios, 349 moedas | |
| +8 | 52 minérios, 976 moedas, **1,2 arma perdida** | 29 minérios, 549 moedas, 2 raros |
| +9 | 161 minérios, 3.159 moedas, 5 armas | 40 minérios, 920 moedas, 5 raros |
| +10 | 662 minérios, 13.356 moedas, **24 armas** | 56 minérios, 1.640 moedas, 9 raros |

O +7 é a meta de quem joga normalmente. O +10 só existe, na prática, com o Fragmento. Hoje uma quest de nível 3 a 9 paga de 18 a 90 moedas.

**Quanto vale no golpe** (o dano do personagem inteiro, com dois terços dos pontos no atributo principal):

| | +4 | +7 | +10 |
|---|---|---|---|
| Aço, nível 12 | 4% | 8% | 13% |
| Cajado Chamuscado, nível 12 | 5% | 11% | 18% |
| Em níveis de personagem | cerca de 1 | cerca de 2 | 3 a 4 |

O Mago ganha mais porque o cajado pesa mais no dano dele.

**Em luta, contra o Campeão no nível 20** (jogador médio, 10 lutas por build, as cinco builds da árvore, todas as armas no mesmo +N):

| | +0 | +7 | +10 |
|---|---|---|---|
| Vitória | 54% | 66% | 66% |
| Duração, Arcanista e Elementalista | 285 e 280 s | 268 e 259 s | 242 e 243 s |
| Duração, Guardião | 183 s | 171 s | 167 s |
| Duração, Ímpeto e Sacrifício | 166 e 200 s | 168 e 194 s | 169 e 205 s |

- **Não quebra o jogo:** nem o +10 transforma o Campeão em passeio. A vitória sobe uns 10 pontos, mas com 50 lutas por coluna a margem é desse
  tamanho: vale como "ajuda e não atropela", não como número exato.
- **Por golpe**, o +10 dá 13% no Mago e de 3 a 16% na maioria dos golpes do Guerreiro, no nível 20. No nível 9 são de 17 a 21% para os dois.
- **Ímpeto e Sacrifício quase não sentem** na duração. Se o Guerreiro achar que refinar não compensa, é aqui que se mexe (`gain`).
- Luta curta (Wendigo, 9 s) não serve para medir refino: um golpe a mais ou a menos esconde a diferença.

## 2. Os minérios

| Itens | Minério | Onde |
|---|---|---|
| Tiers 0 a 3 (0 = as armas do vau) | **Corisco** | drusas em topo de morro e onde um raio bateu |
| Tiers 4 e 5 | **Brasa Funda** (nome aprovado), drusa vermelho-escura, ainda morna, do fundo de mina velha | a criar |

- **Corisco** é crendice de verdade: a pedra que o povo diz que desce com o raio e guarda em casa contra tempestade. É simples, é da roça e parece
  mágico sem explicar nada. Drusa pequena e escura, com um risco claro por dentro que acende quando chove.
- Coleta de mineração nível 1, para o começo do jogo já ter refino.

**A drusa (`corisco_druse`, pronta).** Pedra escura rachada, com o raio preso no miolo. Dá de 1 a 2 por vez, vezes o rendimento do mineiro, e renasce em 7 a 12
minutos por perto.

- **Onde nasce, sem ninguém pôr:** o jogo olha cada pedaço do mapa uma vez, longe dos jogadores. Cume a céu aberto, 4 blocos acima de quase tudo em volta,
  tem 60% de chance de ter uma, com pelo menos 56 blocos entre duas. A mesma semente dá sempre os mesmos lugares. Cidade e lote ficam de fora.
  Conta sobre o terreno exportado em 2026-12-31 (só relevo, sem casas): 41 cumes na Campina, 14 a 22 drusas por semente; quatro a menos de 260 blocos do
  centro. Para mudar: `chance`, `spacing` e `drop`.
- **Raio de verdade também deixa uma** onde bateu (70%, mesma distância mínima). Quem viu o raio cair e foi olhar aprendeu a regra sozinho.
- **Na chuva ela estala** e solta fagulha: dá para achar pelo ouvido.
- Tudo em `harvest_node/corisco_druse.json`, campo `sky`; o código é `HarvestSky`. Comandos (GM): `/oldstories harvest sky` lista as mais próximas,
  `/oldstories harvest resow` olha o mapa de novo (chunk recém-gerado já é olhado sozinho, mesmo com a pasta `data` de antes).

## 3. O item que poupa a peça: Fragmento do Império
Um caco de obra imperial. O que o Antigo Império fez não muda nem se gasta (GDD §3): a quebra é de mil anos e parece de hoje. Posto no fogo com a arma, ele
empresta isso a ela, e vira pó.

- Vale do +8 em diante. Na falha, a peça **não quebra e não desce**. É gasto acertando ou errando.
- **De onde vem:** a definir pelo usuário. Hoje, só por comando.

## 4. Onde se refina

**Na cidade, com o ferreiro NPC (pronto).** Na conversa, "Quero refinar uma peça." abre a bancada, no caderno dele. **A tela não tem nenhuma frase**
(regra do usuário, 2026-12-31: a mecânica se explica por aparência, cor e animação):

| O que o jogador precisa saber | Como a tela mostra |
|---|---|
| O que ganha | "+7 ▸ +8" e o número da peça antes e depois |
| O que gasta | o corisco e a moeda, cada um com "tem/precisa"; o que falta fica vermelho, e treme se ele clicar assim mesmo |
| A chance | uma faixa dividida: o lado verde tem o tamanho dela |
| O que acontece em cada caso | em cima de cada lado da faixa, **a própria peça como vai ficar**: +8 em verde; igual, em cinza; um nível abaixo, em ocre; em pedaços, em vermelho |
| Quanto já arriscou e o que vem | a correia: couro bom até o +4, gasto e com o furo corrido até o +7, queimado e rachado até o +10 |
| Que dá para se proteger | do +8 em diante aparece um escudo tracejado com o vulto do Fragmento; clicou, vira bronze, e a peça em pedaços some da faixa |
| Que é perigoso | um pavio em volta do martelo, que precisa queimar inteiro; enquanto isso a peça treme e trinca |
| O resultado | o ponteiro corre a faixa com as três marteladas e para no sorteio de verdade, que vem do servidor; a peça escolhida salta, a outra apaga |
| Peça quebrada | a mesma página, com outra igual no lugar do minério e a peça inteira como único resultado |

**Jogador ferreiro, na bigorna da oficina (R4, pronta): a Têmpera de Corisco.** Sem moedas, sem precisar de fogo aceso. A mesma tela, em que quem bate é ele:
o corisco faísca em três pontos da peça, um anel se fecha em cada um, e a martelada certa (clique ou espaço) soma chance:

| Nível de ferraria | Refina até | Soma à chance, com três batidas perfeitas |
|---|---|---|
| 5 | +4 | 4 pontos |
| 15 | +7 | 7 pontos |
| 30 | +10 | 10 pontos |

Batida boa vale três quartos de uma perfeita; ruim, um terço; errada, nada. A Destreza alarga o tempo de cada uma em 2% por ponto. Com os 10 pontos, o +10
sai por 43 minérios e 7 Fragmentos, contra 56 e 9 no NPC: vale procurar um bom ferreiro, mas ninguém depende dele. Cada tentativa dá 4 de XP de ferraria
vezes o nível tentado, pegue ou não.

| O que o jogador precisa saber | Como a tela mostra |
|---|---|
| Até onde o martelo dele pode levar a chance | um trecho tracejado de dourado depois do verde da faixa |
| O que cada batida rendeu | o tracejado vira dourado cheio e a porcentagem sobe; na peça, o clarão é grande e dourado, azul ou pequeno |
| O que o nível dele não alcança | os rebites dali em diante ficam na sombra, e o nível que falta aparece em vermelho no martelo |

- **Como se usa:** martelo na bigorna. Com ela vazia, a primeira arma que ele tem já vai para lá; na tela, clicar em outra troca. Fechou a tela, a arma volta
  ao lugar de onde saiu. Sem lingote nem minério para fundir, o próximo passo da oficina aponta a bigorna.
- **Arma de outro jogador:** com um ferreiro trabalhando na oficina, qualquer um põe a arma na bigorna com o clique direito. Ela tem dono: o ferreiro
  refina com o Corisco dele, mas só o dono a recebe, no clique dele, quando o ferreiro a tira ou quando o aluguel vence. Se o dono saiu do jogo, ela espera
  e vai para a mochila dele quando voltar.
- **O custo sai na primeira batida**; fechar a tela no meio conta o resto como errado e sorteia assim mesmo. O sorteio é do servidor; a nota de cada batida
  vem do cliente, como já era na forja da espada.
- Tudo no campo `smith` de `refine/corisco.json`; o código é `smithing/Tempering`.

## 5. A arma quebrada
- Vira a **versão quebrada do mesmo item**: ícone em dois pedaços, feito por programa (`python -m forge.pixel broken`, que a instalação de item já chama). Não
  equipa, não bate, não bloqueia, e se estava na mão vai para a mochila.
- Perde o refino, mas guarda os bônus sorteados e a marca do ferreiro.
- **Conserto:** a quebrada mais uma igual, inteira, devolvem a peça em **+0, com os bônus dela**. Entre várias iguais, gasta a de menor refino. Sem custo em
  moedas.

## 6. Sorte nos itens e armaduras

### 6.1 O sorteio
Vale para arma e armadura que cai, está em baú ou sai da forja. Item de quest e de loja vem comum. Hoje só a forja sorteia: nenhum mob nem baú solta equipamento.

| Qualidade | No drop | Número principal | Bônus |
|---|---|---|---|
| Comum | 60% | x1 | 0 |
| Bem feita | 28% | x1,08 | 1 |
| Excelente | 10% | x1,16 | 2 |
| Obra-prima | 2% | x1,25 | 3 |

Os multiplicadores são os que a ferraria já usa. No forjado, a técnica decide a qualidade e a sorte só decide os bônus.

| Bônus (cada um uma vez por peça) | Arma física | Cajado | Armadura |
|---|---|---|---|
| Atributo da linha da peça | +1 a +3 | +1 a +3 | +1 a +2 |
| Chance de crítico | +1 a +3% | | |
| Velocidade de ataque | +2 a +5% | | |
| Precisão | +2 a +5 | | |
| Velocidade de conjuração | | +2 a +6% | |
| Mana / regeneração de mana | | +5 a +20 / +0,2 a +0,5 | +5 a +15 |
| Vida | | | +5 a +20 |
| Stamina | | | +3 a +10 |

Um nível dá 3 pontos de atributo, então um bônus no máximo vale perto de um nível. A ficha mostra a faixa do sorteio ("+2 FOR, de 1 a 3"), para o
jogador saber se vale continuar caçando.

**No jogo (R3, 2026-12-31).** A regra inteira mora em `data/oldstories/oldstories/roll/default.json` (pesos, quantos bônus, a faixa de cada um por tipo e
família de peça). Adaga e katar sorteiam Agilidade no lugar de Força; o escudo sorteia Vitalidade (+1 a +2), vida e stamina.

- **Ver sem ler:** na mochila, a peça boa tem cantoneiras na cor da qualidade. Na ficha, cada bônus tem losangos: cheios são o quanto ele chegou do máximo
  da faixa, e todos cheios ficam dourados. O ponto de atributo que vem da peça aparece à parte, em verde, ao lado do atributo.
- **No chão:** fagulhas (bem feita), fio de luz azul (excelente) ou coluna dourada com o chão aceso (obra-prima). As duas últimas têm som ao cair.
- **Ponto de atributo de bônus não conta para requisito**: senão uma peça abriria a outra.
- **Sorte:** cada ponto de quem matou aumenta em 1% o peso de tudo que não é comum (20 pontos: obra-prima de 2,0% para 2,2%).
- **A qualidade só multiplica o número principal** (ataque, Poder Mágico, bloqueio, defesa, resistência). Antes ela também inchava o resto, como o custo do
  bloqueio na ficha.
- A peça guarda os valores sorteados: mudar a regra não mexe no que já caiu. Peça de loja e de quest vem comum.

**De onde cai: a decidir.** O usuário tirou os drops que a R3 tinha posto nos mobs e vai decidir isso depois. O mecanismo está pronto: em `drops` do mob,
`one_of` sorteia uma peça da lista e `least` é a pior qualidade que pode sair (`{"one_of": [...], "chance": 0.1, "least": "fine"}`); em loot table de baú,
equipamento já sai sorteado sozinho.

O Campeão não morre, ele se ajoelha: até 2026-12-31 a derrota dele não pagava a XP (2.300) nem as moedas (80 a 140) do arquivo, porque tudo saía só na
morte; agora paga.

**Quanto isso pesa** (`python -m forge.lab.balanco.sorteio`, de `art/`): dano por segundo a mais que a mesma arma comum, na média dos sorteios (e com tudo no máximo).

| Arma de ferro | Bem feita | Excelente | Obra-prima | Refino +7, para comparar |
|---|---|---|---|---|
| nível 6 | 6% (14%) | 12% (23%) | 19% (28%) | 10% |
| nível 12 | 5% (10%) | 9% (18%) | 14% (22%) | 7% |
| nível 20 | 4% (7%) | 7% (14%) | 11% (17%) | 5% |

No cajado o ganho é um pouco maior (obra-prima no nível 12: 17%, máximo 25%), porque o Poder dele pesa mais no dano.

### 6.2 Armaduras: três linhas, sem "leve" e "pesada" no papel
**Recomendo não criar as categorias nem travar por classe.** O requisito de atributo já separa, e a peça diz o resto nos próprios números. Dá para
misturar peças; quem mistura paga dois requisitos.

| Linha | Pede | Conjunto simples | Conjunto de aço | O que dá e o que tira |
|---|---|---|---|---|
| Ferro e placa | FOR 3, depois 6 | 14 defesa, 4 resistência | 20 e 6 | cada peça encarece a esquiva em 1 de stamina (3%) |
| Couro | AGI ou DES 3, depois 6 | 8 defesa, 6 resistência | 12 e 9 | +2 e +4 de fôlego por segundo |
| Pano | INT 3, depois 10 | 4 defesa, 12 resistência | 6 e 18 | +10 e +20 de mana |

O peito leva 40% do conjunto, as pernas 30%, cabeça e pés 15% cada. Para quem tem 10 de defesa, o conjunto simples de ferro corta 11% do dano físico;
o de couro, 7%; o de pano, 4%.

**Em luta** (2027-01-01, `python -m forge.lab.balanco.roupa`, de `art/`). Só lutas que acontecem: cada mob contra jogadores **do nível dele**, com a arma do
nível; novato, médio e bom; ninguém parado, ninguém que já passou do nível. 392 lutas, cada uma repetida com a mesma semente sem armadura e vestido (o
conjunto simples até o nível 7, o de aço a partir do 8).

| | Vida perdida, sem → com | Vitória do novato | Vitória do médio |
|---|---|---|---|
| Sapo-boi, Javali-de-barro, Lobo, Bocudo, Ermitão-roda, Lobo Corrompido (níveis 2 e 3) | 5 a 13% → 5 a 11% | 100 → 100% | 100 → 100% |
| Gárgula de Beiral (4) | 37 → 32% | 100 → 100% | 100 → 100% |
| Ceifador de Restolho (6) | 42 → 39% | 86 → 86% | 95 → 100% |
| Gárgula de Torre (7) | 46 → 43% | 79 → 86% | 86 → 90% |
| Vigia do Sepulcro (8) | 64 → 55% | 57 → 64% | 90 → 90% |
| Wendigo (9) | 13 → 11% | 100 → 100% | 100 → 100% |
| Sino-do-Céu (12) | 6 → 5% | 100 → 100% | 100 → 100% |
| **Campeão Caído (20)**, cinco builds da árvore, 50 lutas do médio | | | **50 → 76%** |
| O mesmo, com 10% a mais de dano na luta toda | | | 50 → 58% |

- **A armadura não desequilibra os mobs em geral.** Na média dos 12 a vida perdida vai de 27% para 24%, e nenhum sai da faixa de vitória do contrato
  (`metas.json`). Vestir o conjunto de aço assim que o atributo deixa muda quase nada (23%).
- **Desequilibra o Campeão:** 20 derrotas viraram vitória e 7 vitórias viraram derrota. Os 76% passam do teto do contrato para o médio (70%).
- A tabela anterior daqui (26 a 49% nos níveis 2 a 4) somava o jogador que fica parado apanhando: inflava a vida perdida, e só cobria 6 mobs.
- **Não medido:** armadura refinada ou de qualidade alta, conjunto misturado, a linha de couro (nenhum personagem do laboratório a veste).

**Pendência de balanço (decisão do usuário, 2027-01-01: fica para depois).** Nada mudou no dano dos mobs: hoje ninguém tem de onde tirar armadura.
Quando existir a fonte, no mesmo lote: o Campeão com 10% a mais (dano 42 → 46, sombra 40 → 44, soldados 34 → 37; variante `com_armadura` em
`variantes_mob.json`); olhar de novo o Vigia do Sepulcro, o segundo que mais sente; os outros 11 ficam como estão. Medir antes a armadura refinada.

### 6.3 O visual no Ato 1 (régua: as armas do vau)
| Linha | Primeiro conjunto | Segundo conjunto |
|---|---|---|
| FOR | **Ferragens de Barqueiro:** meio barril apertado por dois aros, panela de elmo, a tampa no joelho, tamancos ferrados | **Placas de Vigia:** aço fosco, um ombro de latão de outro dono, a lanterna da ronda no quadril |
| AGI/DES | **Pelego de Pastor:** pelego amarrado com barbante, gorro de tricô, alpargatas | **Couro de Batedor:** o colete feito de sela, lenço da manta do cavalo, perneira, uma espora só |
| INT | **Roupa de Aprendiz:** capuz azul com a pena, túnica amora sobre camisa de manga queimada, o livro nas costas, meias trocadas | **Manto de Estrada:** pano encerado, cachecol mostarda, chapéu mole, o canudo de mapas na coxa |

**Parecer do usuário sobre a peça piloto** (Colete de Batedor, 2026-12-31): gostou da ombreira; "um pouquinho gordo demais"; "está no nível do Ato 1, mas não
no nível mais básico". Por isso o Batedor virou o **segundo** conjunto de couro, e o primeiro é um mais simples, o de Pastor. O Couro de Caçador que estava
na proposta saiu do Ato 1.

- **Rente ao corpo:** a roupa que dá a volta no corpo passa dele no máximo 1 px, e quase sempre 0,3 a 0,6; só um detalhe por peça sai mais (a aba, a manta, a
  lanterna). `test_armadura.py` confere.
- **O caminho:** cada peça é um arquivo da forja (`kind="armor"`, `set="<conjunto>"`, `forge/pixel/armor.py`; tintas em `items/_veste.py`), com uma caixa por osso
  do corpo. O jogo veste pelo lugar de armadura dele e a GeckoLib encaixa cada osso na parte já animada (`WornArmorItem`, `WornArmorRenderer`). Os números são os
  do JSON de equipamento; do Minecraft não vem nenhum.
- **Ver um conjunto inteiro:** `python -m forge.pixel conjunto batedor` (de `art/`).
- **1ª pessoa:** a manga acompanha o braço no golpe e aparece na mão vazia.
- **Requisito "um ou outro":** `"requires": {"any": {"agility": 6, "dexterity": 6}}`.
- **Peso do ferro:** `"dodge_cost": 1` (stamina a mais na esquiva). Na ficha sai em vermelho, e a comparação com a peça vestida aponta ao contrário.
- **Fichas:** `art/forge/fichas/item_{ferragens_barqueiro,pelego_pastor,roupa_aprendiz,placas_vigia,couro_batedor,manto_estrada}.md`.
- **Conferir no jogo:** `python -m forge lab foto armadura` e `conjuntos`. Dentro do jogo: `/function oldstories:teste/armaduras` (os seis em
  manequins, com nome), `teste/armaduras_apagar` e `teste/veste_<conjunto>`.

## 7. Em aberto
- De onde caem equipamento, Corisco e Fragmento, e quanto disso o jogador acha por hora (decisão 5).

## 8. Ordem do trabalho
| Etapa | O quê | Estado |
|---|---|---|
| R1 | Refino no jogo: `refine/*.json`, conta nos números, peça quebrada e conserto, ferreiro NPC e a tela; medida no laboratório | **feita 2026-12-31**, aguarda o teste no jogo |
| R2 | Drusa de Corisco: ponto de coleta, mineração nível 1, nasce nos cumes e onde cai raio | **feita 2026-12-31**, aguarda o teste no jogo |
| R3 | Sorteio de qualidade e bônus, ficha do item e luz no chão (os drops dos mobs saíram a pedido do usuário) | **feita 2026-12-31**, aguarda o teste no jogo |
| R4 | A Têmpera de Corisco do jogador ferreiro | **feita 2026-12-31**, aguarda o teste no jogo |
| R5 | Peça piloto de armadura; depois as três linhas, com o dano dos mobs revisto | **as 24 peças feitas 2027-01-01**, aguardam o teste no jogo; o dano dos mobs está medido e espera existir de onde tirar armadura |

## 9. Testar no jogo
Compilar servidor e cliente. `/give @s oldstories:corisco 99`, `/give @s oldstories:empire_fragment 16`, `/oldstories coins add 3000`.

1. **Fale com o ferreiro** e escolha "Quero refinar uma peça." (ou `/oldstories refine open`, sem NPC).
2. Suba uma arma até +4: nada se perde. Os números da ficha sobem?
3. De +5 a +7: numa falha, o rebite salta e volta um?
4. `/oldstories refine set 7` com a arma na mão e tente o +8 **sem** o Fragmento: dá para entender, sem ninguém dizer, que tem de segurar e que ela pode quebrar? Se quebrar, a arma sai da mão?
5. O mesmo **com** o Fragmento: na falha, a peça fica em +7 e o Fragmento some?
6. `/oldstories refine break` com a arma na mão, tenha outra igual e conserte na bancada.
7. O som das marteladas e de cada resultado, e se três marteladas cansam na décima vez.
8. **A drusa:** aprenda a minerar com o ferreiro, ande pelos morros (ou `/oldstories harvest sky` e vá até uma) e colha com a picareta. Dá para ver de longe
   que aquilo é diferente de uma pedra?
9. `/weather rain`: ela estala e acende? `/weather thunder` e espere, ou `/summon lightning_bolt ~20 ~ ~`: fica uma drusa onde bateu (7 em cada 10)?

10. **O sorteio:** com uma arma na mão, `/oldstories refine roll` (ou `roll masterwork`). Dá para achar a melhor peça na mochila antes de ler qualquer ficha? Jogue no
    chão, de dia e de noite: a luz e o som dizem "isto vale", sem cansar?
11. Forje uma espada até bem feita ou melhor: ela sai com bônus?
12. **A Têmpera de Corisco:** `/oldstories profession setlevel oldstories:smithing 15`, chegue à oficina com uma arma e Corisco e bata o martelo na bigorna. Dá para
    entender, sem ninguém dizer, quando bater e o que a batida ganhou? O tempo do anel está fácil ou difícil demais?
13. Com o nível em 4 e depois em 15 numa peça +7: dá para ver que falta nível?
14. Com outro jogador: ele põe a arma na bigorna, você refina, e ela volta para ele?
15. **Os conjuntos:** estão na aba do mod no criativo, ou por `/give @s oldstories:<id>`. Dos mais básicos: `pot_helm barrel_jack boatman_trousers iron_clogs`,
    `shepherd_cap fleece_vest shepherd_trousers rope_shoes`, `apprentice_hood apprentice_tunic apprentice_breeches felt_shoes`. Do segundo degrau:
    `watch_helm watch_cuirass watch_greaves watch_boots`, `scout_bandana scout_vest scout_trousers scout_boots`, `road_hat road_coat road_trousers road_boots`.
    Em 3ª pessoa: andando, correndo, agachado, em cada golpe, a cavalo. Com a sua skin e com capa, algo atravessa?

Comandos (GM): `/oldstories refine open | set <n> | break | roll [common|fine|excellent|masterwork]`. No laboratório, `/lab refino <0–100>` fixa o sorteio e `forge lab balanco ... --refino N` luta com
todas as armas em +N.
