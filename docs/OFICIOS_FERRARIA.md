# Ofícios: mineração e ferraria (piloto das profissões)

> Especificação (O0) aprovada em 2026-11-28. Revista em 2026-11-29 (seção 19, depois do primeiro teste: pureza,
> escória, guarda e cabo saem; forja curta) e em 2026-12-05 (seção 23: tensão sai; o tier 2 é o **aço**, uma liga de
> receita fixa; o ferro velado sai do piloto). As seções 0 a 15 já estão escritas com essas revisões. O que foi feito
> está na seção 18, a ordem de trabalho na 16 e o que falta na 22. Base: GDD §11 (atributos), §12 (XP de profissão),
> §14 (profissões), §15 (estações para alugar), §17 (escoadouros de dinheiro).

## 0. Em uma frase

O jogador escolhe **uma profissão de coleta e uma de ofício**. O piloto é **mineiro + ferreiro**: o mineiro tira
minério (mais ou menos, conforme o nível), e o ferreiro transforma esse minério numa espada **com as próprias mãos**,
numa forja de verdade. Ele bombeia o fole, segura a peça na tenaz, martela no ritmo, tempera no barril, amola no
rebolo e monta na bancada. Quem ainda não tem casa **aluga a forja** de um ferreiro NPC por 15 minutos. O
**material dá o tier** (ferro, depois aço) e a **técnica dá a qualidade**: a execução, a oficina e os atributos DES e
SOR. Uma peça bem feita sai com o nome de quem a forjou.

**A regra de design (2026-12-05):** é uma profissão de RPG, não um simulador. O grind está no nível, nos
ingredientes e no equipamento da oficina; a habilidade está no mini-jogo de ritmo. Nada de estado escondido que pune
sem ensinar, nada de dosar ou adivinhar. **Cada tier novo acrescenta no máximo uma coisa nova** ao ciclo.

## 1. O que o usuário já decidiu

| Assunto | Decisão |
|---|---|
| Profissões por pessoa | **1 de coleta** (mineiro, herbalista, pescador, lenhador…) + **1 de ofício** (ferreiro, cartógrafo, encantador, boticário…) |
| Quem mexe na estação | Só quem tem o ofício **e** o direito de uso (dono ou contrato). Para os outros, o bloco recusa: o martelo em vermelho, ou um cadeado com o nome de quem usa (6.5) |
| Mini-jogo | **Ritmo de verdade**: errar baixa a qualidade. A peça **nunca racha** (tensão fora, 2026-12-05) |
| Aluguel | **15 min de tempo real**, cronômetro **na tela do jogador** (HUD), não no bloco |
| Tempo acaba no meio | A peça esfria e vai pro **penhor** do ferreiro; dá pra **prorrogar** pagando |
| Fole | **Bombeado pelo jogador**: braseiro frio não esquenta a peça |
| Hotbar | Na oficina vira **ferramentas** (como o modo de combate vira skills) |
| Tenaz | **Obrigatória** pra mexer em metal quente |
| Status | DES alarga as janelas de tempo; SOR faz aparecer **faíscas** (Golpe de Mestre) |
| Depois da venda | **Marca do ferreiro**, **reparo só com ferreiro**, **afinação pelo autor**, **encomendas** |
| Receitas | Do ferreiro NPC; as secretas vêm de **mestres escondidos** ou de **drops de mob**. Receita de arma e de liga vêm do mesmo **esboço** |
| Drusa do Véu | Entra agora na mineração: extração **delicada**, com nível mínimo e chance que sobe com o nível. Na ferraria, só quando houver o tier do Véu |
| Liga | Entra agora como **receita fixa**: **aço** = ferro + carvão no cadinho, tier 2 (2026-12-05). Sem faixa de proporção nem liga quebradiça |
| Ferro velado | **Fora do piloto** (2026-12-05): o cristal do Véu pesa demais na história para ser o tier 2. Volta num tier mágico, com spec própria |
| Fora | Damasco, forja comunitária, ajudante no fole, pureza (2026-11-29), tensão (2026-12-05) |

## 2. Princípios

1. **A peça mora no mundo, não num menu.** O estado dela é lido olhando pro metal: cor, forma e som. Um HUD mínimo
   diz o próximo passo.
2. **Um dono, um lugar.** Todo o estado de uma oficina (calor, carvão, peça, contrato) fica num **bloco central**
   só, o braseiro. Os outros blocos apontam pra ele. Isso corta a maioria dos casos de borda (seção 14).
3. **Material dá o tier, técnica dá a qualidade.** A forja nunca sobe o tier de um material (seção 5).
4. **Errar custa qualidade, nunca a peça.** Falha vira peça pior, fragmento ou penhor. Não há perda total na
   forja.
5. **Sem simulador.** Cada regra precisa ser visível e ensinar alguma coisa. Se o jogador não consegue ver um
   estado nem entender por que errou, ele sai. O que diferencia um material do outro é o mini-jogo que já existe
   (janela de golpe, velocidade de esfriar, meio de têmpera), não uma mecânica nova.
6. **Tudo em JSON.** Metais, ligas, receitas, meios de têmpera, curvas de XP, afixos, preços e tempos. O Java só
   sabe jogar as regras (design-no-vanilla-assumptions).
7. **Nunca um jogador só.** Toda regra pensa em servidor: duas pessoas, fila, desconexão, reinício.

## 3. Lista do que precisa existir

### 3.1 Blocos

| Bloco | Situação | O que precisa |
|---|---|---|
| **Braseiro** (`forge_hearth`) | existe | Vira o **núcleo da oficina** (block entity). Fogo em 4 estados conforme o calor (apagado, brasa, vivo, branco), carvão visível, a peça ou o cadinho aparecendo em cima com o brilho da temperatura, fumaça e faísca conforme o calor |
| **Fole** (`forge_bellows`) | existe, **mexe sozinho** | Deixa de soprar em loop. **Cada bombeada do jogador toca um ciclo**: abre devagar e sopra rápido. Som de sopro, faísca saindo do braseiro. Parado quando ninguém bombeia |
| **Bigorna** (`kingdom_anvil`) | existe | Mostra a peça em cima, no estágio de forma atual. Desenha os **pontos de batida** do mini-jogo na peça. Faíscas a cada golpe |
| **Barril de têmpera** | **novo** | **Um bloco com 4 estados**: vazio, água, óleo e salmoura (cor e brilho do líquido mudam). Vapor e chiado ao mergulhar. O óleo pode pegar fogo se a peça entrar quente demais (seção 8.4) |
| **Rebolo de pedal** | **novo** | Pedra redonda num cavalete com pedal. A pedra gira enquanto o jogador pedala (peça móvel, como o fole). Faísca ao amolar. **Também mói drusa em pó** |
| **Bancada de montagem** | **novo** | Tampo de madeira com morsa. Onde a lâmina e os materiais comuns da receita (couro, madeira) viram arma e onde entra a marca do ferreiro. Mostra as partes em cima |
| **Lingoteira** | **novo** | Molde de ferro pequeno, no chão ou na borda da lareira. Recebe o metal fundido do cadinho e mostra o lingote esfriando (laranja até cinza) |
| Suporte de ferramentas | novo, **opcional** | Parede com martelos e tenazes. Só decoração, que diz "oficina" de longe |
| Carvoeira | novo, **opcional** | Caixote de carvão ao lado da lareira. Clicar abastece o braseiro (atalho de conforto) |

Não tem **forno** nem **cadinho em bloco**: a fundição acontece **no próprio braseiro**, com o cadinho como item
(seção 8.1). É um sistema de calor só, um fole só, e menos casos de borda.

A arte sai pela forja de blocos (`/forja-item`), com ficha, e respeita o piso de blocos
(reference-block-quality-bar).

### 3.2 Itens

| Item | Papel |
|---|---|
| **Martelo de forja** | Ferramenta da bigorna. Tem tier e qualidade, e o bônus dela entra na nota |
| **Tenaz** | Única forma de segurar metal quente. Leva a peça entre braseiro, bigorna, barril e rebolo |
| *Martelo e tenaz de nível* | Depois do piloto: cada material pede martelo e tenaz de tier igual ou maior (os materiais acima do aço não se trabalham com ferramenta de ferro). O martelo e a tenaz de hoje são a textura base, tier 1 (decisão de 2026-11-28) |
| Raspador | **Fora do ciclo** desde a O5b-2 (sem escória). O item existe e não tem uso |
| **Cadinho** | Vai no braseiro com o minério (ou com os ingredientes da liga). Despeja na lingoteira |
| **Minério de ferro** | O drop do `iron_outcrop`. O nível de mineração decide **quanto** sai (seção 13) |
| **Lingote de ferro** | O do jogo base. Tier 1 |
| **Lingote de aço** | A primeira liga: ferro + carvão (seção 5.2). Tier 2. **Arte nova** |
| **Fragmento de drusa** | Sai quando a extração da drusa falha |
| **Drusa do Véu** (inteira) | Sai quando a extração dá certo |
| **Pó de drusa** | Fragmento moído no rebolo. **Sem uso na ferraria** até o tier do Véu (seção 21); fica como bem de troca do mineiro |
| Lingote de ferro velado | **Fora do piloto** (seção 23). A arte fica guardada para o tier do Véu |
| **Peça em obra** | O metal sendo trabalhado (seção 7). Muda de modelo conforme a forma: barra, barra alongada, lâmina bruta, lâmina |
| **Lâmina** | A peça pronta, temperada e amolada, que vai pra bancada |
| **Espada curta** | A receita do piloto, em ferro e em aço (**arte nova** para a de aço) |
| **Frasco de óleo** e **sal** | Enchem o barril (a água vem de balde) |
| **Carvão** | O combustível do braseiro e o ingrediente do aço (o vanilla serve; trocar pelo do mod quando houver) |
| **Esboço** | Pergaminho que ensina **uma receita de arma ou de liga** ao ser lido. Vendido pelo ferreiro, dado em quest ou caído de mob (seção 12) |
| Ferramentas da casa | Versão básica de martelo e tenaz emprestada no aluguel, que **some quando o contrato acaba** |

Guarda e cabo saíram como itens na O5b-3: a bancada pede materiais comuns da receita (seção 8.6).

### 3.3 Fora de bloco e item

- **Base de profissões** (seção 4, etapa O1): escolha, XP, nível, travas.
- **Ligar DES e SOR** (`RpgAttribute` hoje marca os dois como inativos no protótipo).
- **HUD da oficina**: cronômetro do contrato e, opcionais, calor do braseiro e temperatura da peça.
- **Animação do jogador**: martelar, bombear, mergulhar e pedalar em primeira pessoa (no mesmo caminho do
  `CombatModeHandRenderer`) e uma pose em terceira pessoa.
- **Sons**: sopro, crepitar por nível de calor, *tink* que muda com a temperatura, chiado, roda do rebolo.

## 4. Profissões: a base

### 4.1 Escolha

- Cada jogador tem **um slot de coleta** e **um slot de ofício**, os dois vazios no começo.
- A profissão se aprende com um **mestre** (NPC): o ferreiro da Campina ensina ferraria, e um capataz de mina
  (ou o próprio ferreiro, no piloto) ensina mineração. É uma ação de diálogo nova, `learn_profession`.
- **Trocar** de profissão: seção 17 (em aberto).

### 4.2 XP e nível

- XP de profissão é **separado** do XP principal (GDD §12) e fica por profissão.
- Nível de **1 a 50** (o teto e a curva ficam em JSON). XP vem de coletar, de cada etapa da forja (mais por
  execução boa) e de encomendas.
- Cada profissão declara em JSON o que o nível libera: receitas, ligas, metais, chance de extração.
- Uma aba **Ofícios** no diário mostra nível, XP, receitas conhecidas e o **caderno de ligas**: a lista das ligas
  que o jogador já aprendeu, com os ingredientes de cada uma. Não é descoberta por tentativa: só entra o que veio de
  um esboço ou de um mestre.

### 4.3 Travas

- **Coleta**: um nó de recurso declara a profissão que o colhe (`"profession": "mining"` no
  `harvest_node/*.json`). Sem a profissão: "Você não sabe extrair isso".
- **Ofício**: os blocos da oficina só respondem a quem tem o ofício **e** o direito de uso (seção 6.2).

### 4.4 DES e SOR

Os dois passam a aceitar pontos. No piloto o efeito é **só nos ofícios e na coleta**. O efeito em combate vem
depois, em outra spec.

| Atributo | Efeito no piloto |
|---|---|
| **DES** | Alarga as janelas de tempo (batida, mergulho, ângulo do rebolo). Sobe o rendimento do minério e a chance de extrair a drusa |
| **SOR** | Chance de **faísca dourada** por golpe (Golpe de Mestre, seção 9.2). Pequeno bônus no rendimento do minério |

As fórmulas ficam em JSON (`StatFormulas` ganha a parte de ofícios).

## 5. Materiais e tiers: forjado contra drop

O mundo é de alta fantasia, então uma espada de ferro, por melhor que seja, não pode valer uma espada celestial.
A regra:

- **O material dá o tier.** Ferro é tier 1, aço tier 2. Acima vêm os materiais mágicos (o do Véu é o candidato) e
  os de boss (seção 21).
- **A técnica dá a qualidade dentro do tier**: comum, bem feita, excelente, obra-prima (O6) e, quando o Golpe de
  Mestre existir, lendária. Uma espada de ferro obra-prima é a **melhor tier 1 possível**, bem abaixo de qualquer
  coisa tier 3.
- **O épico chega pela forja.** Bosses e quests dão **materiais** (o "núcleo celestial"), e um ferreiro forja a
  arma com eles. O boss continua épico e o ferreiro continua necessário.
- **Itens únicos de quest** podem cair prontos, com efeito fixo e sem a variação da forja. Eles competem por
  efeito, não por número.
- **A faixa de cada tier se sobrepõe pouco**: uma obra-prima tier 1 encosta numa comum tier 2, nunca numa bem
  feita. Os números ficam em JSON (`equipment/`, `smith_material/`), e o balanceamento é revisto quando houver
  combate com equipamento.

### 5.1 Tabela do piloto

| Material | Tier | De onde vem | Nível de ferraria | O que muda no jogo (a "uma coisa nova") |
|---|---|---|---|---|
| Ferro | 1 | `iron_outcrop` (mineiro nv. 1+), fundido no cadinho | 1 | Janela de trabalho larga, têmpera em água |
| Aço | 2 | liga de receita fixa: ferro + carvão no cadinho | 15 | **Têmpera em óleo**. A janela de trabalho é um pouco mais estreita e a peça esfria mais rápido a cada golpe (só números do mini-jogo, nenhuma regra nova) |

O tier 3 (materiais mágicos, com a salmoura como meio novo) fica para a rodada de tiers da seção 21.

### 5.2 Liga

A liga é uma **receita**, não uma dosagem. Quem conhece a receita e tem o nível faz a liga sempre; não há como
errar a mistura.

- **Receita fixa.** A liga declara ingredientes e quantidades exatas. Aço, por exemplo: 3 de ferro (minério, sucata
  ou lingote) + 1 carvão = 1 lingote de aço. Custa mais minério que o lingote de ferro; os números ficam em JSON
  (`smith_alloy/steel.json`).
- **Liga entra agachada.** Tudo o que vai para a liga entra no cadinho **agachado**: o carvão (sem agachar, ele
  continua indo para o fogo), o lingote e o minério. O que entra agachado marca a mistura como liga, e ela só funde
  quando fecha a receita; assim 2 minérios de ferro num cadinho já quente não fundem como ferro antes de o carvão
  entrar. De pé, o minério continua sendo metal puro, até a conta do metal (cheio, o cadinho avisa que liga é
  agachado). Uma mistura que começou de pé vira liga no primeiro item agachado.
- **O cadinho só aceita o que a receita pede.** Recusa o que passa da receita ("O cadinho já tem Carvão bastante") e
  o que não entra em liga nenhuma. Quando a mistura fecha e o fogo chega ao calor de fusão do metal que sai (o aço
  funde a 80), ela funde como o ferro funde hoje. A cada item, a barra de ação diz o que falta ("Aço: falta 1
  Carvão").
- **Sem a receita ou sem o nível, não funde**, e o HUD diz por quê: "Você não conhece essa liga" ou "Pede ferraria
  15". Nada se perde: os ingredientes continuam no cadinho e saem **agachado, de mão vazia**, de volta ao inventário.
  A conferência é de quem está usando a oficina; sem ninguém nela, a liga não funde.
- **De onde vem a receita.** De um **esboço** (seção 12). O esboço de aço é vendido pelo ferreiro da Campina e cai,
  raro, de saqueadores. Ler o esboço pede o nível da liga e grava a receita no **caderno de ligas** do diário, para
  sempre.
- **Por que o aço e não o ferro velado** (decisão de 2026-12-05): o segundo degrau tem de ser básico. O aço ensina
  o conceito de liga com ingredientes baratos e sem peso de história. O cristal do Véu é ligado à Fenda (GDD §3) e
  fica para um tier mágico mais alto, quando o jogador já sabe o que ele significa.
- **A troca entre profissões** continua: o mineiro abastece o ferro, e o ferreiro gasta mais dele por lingote de
  aço. A drusa volta a ligar as duas profissões no tier do Véu.

## 6. A oficina

### 6.1 Montagem

- Uma **fileira de braseiros emendados é um braseiro só** (um calor, um carvão, um dono); a peça pousa no ninho do
  bloco da ponta direita de quem olha a frente (decisão de 2026-11-28).
- O **braseiro é o núcleo**. Fole, bigorna, barril, rebolo, bancada e lingoteira a até **8 blocos** dele (raio em
  JSON, O5b-1) se **ligam automaticamente** quando colocados. Cada bloco se liga a um núcleo só, o mais próximo.
- Uma oficina sem fole não esquenta acima de "brasa". Sem bigorna não forja. Os outros blocos só fazem falta na
  etapa deles. A oficina funciona com o que tem; o que falta aparece em vermelho na placa (6.5).
- **Qualidade da oficina**: cada bloco tem um nível de equipamento (oficina alugada = básica). Isso entra na nota
  (seção 9). Melhorar a oficina do lote é progressão de casa (GDD §15).

### 6.2 Direito de uso

- **Oficina própria**: dono do lote e quem ele autorizar com o mesmo ofício.
- **Oficina alugada**: só quem tem o contrato ativo. Os outros veem o cadeado com o nome de quem usa e o tempo.
- Sem o ofício: o martelo de ferreiro em vermelho, com ou sem contrato.
- Uma oficina atende **uma pessoa por vez**, sem exceção.

### 6.3 Calor e carvão

- O braseiro guarda **calor (0–100)** e **carvão** (unidades).
- O calor **cai sozinho** com o tempo, mais rápido quanto mais alto está.
- **Cada bombeada** no fole sobe o calor e gasta uma fração de carvão. **Sem carvão, o fole só levanta cinza**.
- **Ritmo no fole**: bombear com o fole todo aberto dá um **sopro cheio** (sobe mais). Bombear afobado dá
  sopros curtos. Sem cooldown artificial: o próprio ciclo do fole é o limite.
- O calor aparece no fogo (4 estados), no som e na régua da placa, na cor do metal àquela temperatura.

### 6.4 Modo oficina

- Entra ao chegar perto do núcleo **com direito de uso**. Sai ao se afastar, com uma tecla, ou quando o contrato
  acaba.
- **A hotbar vira ferramentas**, como o modo de combate faz com as skills: tenaz, martelo, e espaço pra peça e
  carvão. Cada slot usa **a melhor ferramenta do inventário**. Numa oficina alugada, o que faltar vem das
  ferramentas da casa.
- **O que o próximo passo pede vem da mochila sozinho** (minério, couro, pederneira) para um lugar vazio da barra, de 5 a 9, e volta ao sair.
- A câmera **fica livre** enquanto o jogador anda entre os blocos. Só na bigorna, durante uma passada (seção
  8.2), ela **aproxima e trava** na peça, e solta quando a passada acaba.

### 6.5 Sem nenhuma frase (2026-12-31)

O usuário reprovou o texto de "próximo passo" e as mensagens de aviso: a mecânica se explica por aparência, cor, forma e animação. Não há frase na
oficina nem na coleta; `test_oficina.py` guarda a regra. O aluguel ainda manda recado de conta e prazo, porque é contrato, não mecânica.

| O que o jogador precisa saber | Como aparece |
|---|---|
| Onde é o próximo clique | uma casa flutua sobre o bloco certo e balança; fora da vista, encosta na beira da tela e aponta |
| O que fazer lá | a ferramenta dentro da casa **faz o gesto**: o martelo bate, o fole achata, a peça mergulha, o cadinho entorna. O lugar da barra com ela acende |
| Se está na hora | a régua de calor com a faixa boa emoldurada; dentro dela, a moldura pulsa |
| Quanto falta de material | cada ingrediente uma vez: aceso se já entrou, só o vulto se falta |
| O que a peça vai ser | a arma pronta em vulto, que se enche de baixo para cima com a forma |
| Que não deu | o que faltava, em vermelho, treme sobre o bloco clicado (com o nível, se for nível) |
| Como cada golpe saiu | clarão com raios (perfeito), anel (bom), anel apagado (ruim), X (errou). O mouse desenhado diz o botão |
| Como a peça ficou | o item com uma barra na cor da nota |
| Fogo e carvão | na placa: a régua do fogo e oito carvões, na cor do fogo, que se gastam |

O servidor decide o passo (`WorkshopSteps` monta um `WorkshopStep`), e o cliente desenha (`WorkshopMarker`, `WorkshopHud`, `CueHud`). Recusa e
resultado saem de `player/Cues`, que qualquer sistema pode usar. Botão segurado não pega de volta da bancada o que acabou de pousar.

**A casa não pula.** Ela desliza em 0,45 s quando o passo muda de bloco ou de beira da tela, e nada do que aparece em volta (a régua de calor, os
ingredientes) a empurra. Passo que depende de calor tem folga: quem bombeia segue até 12 graus acima do necessário, e peça no ninho só é dada como
pronta 6 graus acima; sem isso, perto do limite, ela ia e voltava entre o fole e o braseiro. `lab foto ferraria` confere quadro a quadro, parado, andando
e virando.

Arma pronta na bigorna é a Têmpera de Corisco (docs/REFINO.md 4).

## 7. A peça em obra

É um item com um Data Component `oldstories:workpiece`:

| Campo | O que é |
|---|---|
| `material` | ferro, aço… |
| `receita` | o que está sendo feito (espada curta) |
| `forma` | 0–100: quanto falta pra receita ficar pronta |
| `temperatura` | 0–100, com o momento em que foi lida (o servidor calcula o resfriamento sem tick) |
| `etapa` | fundida, forjada, temperada, amolada |
| `tempera` | o meio usado e o acerto do tempo |
| `execucao` | as notas de cada etapa, que viram a qualidade no fim |
| `mestre` | quantos Golpes de Mestre já entraram |
| `autor` | quem começou a peça |

- **Forma** sobe com golpes certos. O modelo da peça troca nos marcos da receita (barra, alongada, lâmina bruta,
  lâmina).
- **Sem tensão** (decisão de 2026-12-05). Errar só pesa na nota da execução: golpe errado não sobe a forma e
  conta como nota baixa. A peça **nunca trinca nem racha**, e não há recozimento. A sucata continua existindo como
  minério de ferro (a sobra que volta ao cadinho), mas não sai mais de uma peça quebrada.
- **Quente**: acima do limiar de "quente" (JSON), a peça **só anda na tenaz**. Clicar nela com outra ferramenta,
  ou de mão vazia, **queima** (dano leve e a peça não sai do lugar).
- **Fria**: abaixo do limiar, a peça pode ir pro inventário e sair da oficina. É assim que se guarda trabalho pela
  metade numa oficina própria, e é assim que ela vai pro penhor.

## 8. O ciclo

### 8.1 Fundir

1. Encher o cadinho com minério (ou com os ingredientes da liga, seção 5.2) e colocar no braseiro. Um cadinho por
   bloco de braseiro.
2. Bombear até o **calor de fusão** do material (JSON). Abaixo dele, nada acontece.
3. Com a tenaz, despejar na **lingoteira**. O lingote esfria em alguns segundos.

Sem escória e sem raspador desde a O5b-2.

### 8.2 Aquecer e martelar

- **Aquecer**: a peça no braseiro se aproxima do calor do braseiro numa velocidade em JSON. Cada material tem uma
  **janela de trabalho**: a cor da peça diz onde ela está.
- **Escolher a receita**: um lingote quente na bigorna vira a peça da receita conhecida pra aquele material. Com
  uma receita só, vai direto; a tela de escolha vem quando houver a segunda.
- **Passada**: com a peça na bigorna, cada clique com o martelo começa uma passada. A receita define a
  sequência de **pontos de batida** de cada passada:
  - um ponto brilha na peça e um **anel se fecha** em volta dele. A batida certa é quando o anel encosta no ponto;
  - **botão esquerdo = golpe plano** (alonga), **botão direito = golpe de borda** (afia). A cor do ponto diz qual;
  - cada batida recebe **perfeito / bom / ruim / errou**. DES alarga a janela;
  - perfeito e bom sobem a forma; ruim sobe pouco; errou e golpe errado não sobem. Todas entram na nota da
    execução.
- **A peça esfria a cada golpe** e com o tempo. Golpe abaixo da janela conta como "ruim" no máximo. Quando ela sai
  da janela, a passada acaba e é hora de voltar pro braseiro. O material mexe nesses números (o aço esfria mais
  rápido por golpe e tem a janela mais estreita).
- Uma espada curta leva **3 passadas de 7 golpes** (JSON, O5b-4). Com o vai-e-vem do braseiro, uma espada cabe
  folgada nos 15 min do aluguel.

### 8.3 Animação e som

- Primeira pessoa: o braço com o martelo sobe e desce no tempo da batida; a tenaz segura a peça do outro lado.
  Bombear, mergulhar e pedalar têm o próprio gesto curto.
- Terceira pessoa: pose de martelar sincronizada pros outros jogadores verem.
- O *tink* fica mais agudo conforme a peça esfria. Ouvir isso é metade da técnica.

### 8.4 Temperar

- Com a peça na forma final e na janela de têmpera (cor certa), a tenaz mergulha no barril. O jogador **segura**
  o botão. O chiado e o vapor mudam e ele **solta no momento certo** (janela larga ou estreita conforme DES).
- O **meio é progressão, não escolha** (O5b-4): cada meio tem um degrau, e a peça pede o maior entre o degrau da
  receita e o do material. Ela aceita esse meio ou um acima; com o meio errado, o marcador pede o balde certo.

| Meio | Degrau | Quem pede |
|---|---|---|
| Água | 1 | ferro |
| Óleo | 2 | aço |
| Salmoura | 3 | o tier 3 (seção 21) |

- **Óleo e peça quente demais**: o barril **pega fogo** por alguns segundos (FX, dano se ficar perto) e a têmpera
  sai pior. Um erro visível, que ensina. É o único risco do óleo; a salmoura não trinca nada (sem tensão).
- Cada enchimento do barril vale um número de têmperas (JSON). Água vem de balde; óleo de frasco; salmoura de água
  com sal.

### 8.5 Amolar

- Com a lâmina temperada na tenaz, o jogador **pedala** o rebolo (segurar) e mantém um **marcador de ângulo**
  dentro de uma faixa, que deriva sozinho, mexendo o mouse na vertical. DES alarga a faixa.
- O clique começa e a amolação corre alguns segundos, com barra de tempo (O5b-1).
- O tempo dentro da faixa vira a nota de fio e polimento. Sair muito tempo da faixa tira um pouco de forma.
- O mesmo rebolo **mói fragmentos de drusa em pó** (sem mini-jogo, só pedalar). O pó fica sem uso na ferraria até
  o tier do Véu.

### 8.6 Montar

- Na bancada, sem tela: a lâmina e os **materiais comuns** da receita (espada curta = lâmina + 1 couro + 1 tábua)
  aparecem em cima, e o martelo monta (O5b-3).
- É aqui que a nota final é calculada e a **marca do ferreiro** é gravada.

## 9. Qualidade, afixos e marca

### 9.1 Nota

```
nota = execução (golpes 50%, têmpera 25%, fio 25%)
     × fator da oficina (blocos e ferramentas)         ← depois
     + bônus de nível acima do mínimo da receita       ← depois
```

Os pesos e as faixas ficam em JSON (`forge_workshop/default.json`, bloco `quality`). As faixas de hoje (O6):
**comum, bem feita (60%), excelente (80%), obra-prima (93%)**. A **lendária** entra com o Golpe de Mestre: nota
quase perfeita **e** pelo menos um Golpe de Mestre. Pureza (2026-11-29) e tensão (2026-12-05) saíram da nota.

### 9.2 Golpe de Mestre

- A cada batida, há uma chance (SOR) de saltar uma **faísca dourada** da peça num ponto qualquer.
- Se o jogador **bater naquele ponto** em até ~0,5 s (a janela também cresce com DES), entra um Golpe de Mestre.
  Errar a faísca não tem custo, mas perder o ritmo da passada pra correr atrás dela tem.
- Golpes de Mestre aumentam a força dos afixos e são a porta do Lendário.

### 9.3 Afixos

> **Primeira versão no jogo desde 2026-12-31** (`REFINO.md` 6.1): a técnica decide a qualidade, a qualidade decide quantos bônus (bem feita 1, excelente 2,
> obra-prima 3) e a sorte decide quais. Ferreiro **escolher o tipo** do bônus, como descrito abaixo, continua em aberto.

- O número de afixos vem da qualidade (por exemplo, excelente 1, obra-prima 2, lendária 3). A ideia original era a
  **família** vir do perfil de têmpera, para o ferreiro **escolher o tipo** e a sorte escolher o afixo dentro dele.
  Como o meio virou progressão (O5b), a família precisa de outra fonte: **decidir na etapa dos afixos** (22.2).
- É isso que separa o forjado do drop: o drop é aleatório em tudo, o forjado é previsível no tipo.
- Tabelas em JSON (`forged_affix`), reaproveitando o que o sistema de loot com afixos usar (GDD §12) quando ele
  existir.

### 9.4 Marca do ferreiro

- "Forjado por Fulano" na dica do item, com a qualidade. Não sai nem com reparo.
- Serve pra reputação entre jogadores e pra afinação (seção 11).

## 10. Aluguel

### 10.1 Contrato

- O ferreiro NPC tem **uma ou mais oficinas de aluguel** registradas (o GM liga o núcleo ao NPC com um comando).
- No diálogo, "alugar a forja" mostra o preço e o tempo. Pagando, o NPC escolhe uma oficina livre.
- **15 min de tempo real** (900 s, em JSON), contados pelo relógio do servidor, não por tick. Lag não come tempo
  e o relógio **não para** se o jogador sair do jogo.
- As **ferramentas da casa** entram no modo oficina pra quem não tem as próprias, e somem no fim.
- **Cronômetro no HUD**, no canto da tela, com aviso aos 2 min e aos 30 s e um sino no último minuto.

### 10.2 Prorrogar

- Falando com o NPC de novo, compra-se mais **5 min** (JSON). Cada prorrogação no mesmo contrato custa mais que
  a anterior.
- Prorrogar só vale enquanto o contrato ainda está ativo.

### 10.3 Penhor

- Quando o tempo acaba, a peça em obra **esfria na hora** (vira fria, com a forma que tinha) e vai pro
  **penhor**, que fica salvo **no jogador**, não no bloco. A oficina é limpa e liberada.
- Material ainda no cadinho vai pro penhor como "cadinho com metal". O carvão comprado fica com a casa.
- Pra tirar do penhor, paga-se uma taxa ao NPC. Ou se aluga de novo e a peça volta direto pra bigorna.

### 10.4 Preço

- Preço base em JSON. Sobe com a **ocupação** das oficinas daquele NPC (horário de pico) e com o tier do material
  que a pessoa vai trabalhar, se der pra saber. É um escoadouro de dinheiro (GDD §17).
- Sem oficina livre: o NPC diz quanto falta pra próxima vagar.

### 10.5 Aprendiz (etapa própria, depois do piloto)

- O ferreiro **não forja** nem anima nada: ele fica parado e conversa.
- Ele oferece uma **encomenda de aprendiz** (5 pregos, 2 ferraduras) com **uma forja de graça** por 15 min. O
  jogador faz, entrega e ganha XP e um pouco de dinheiro.
- Reaproveita os contratos da Guilda (HISTORIA_MODELO §13) e o contrato de aluguel. É o caminho de quem começa
  sem dinheiro, e também o tutorial: o ferreiro comenta o que viu ("tá frio, bombeia mais").

## 11. Depois da venda

- **Reparo só com ferreiro**: equipamento perde durabilidade de verdade. Reparar é uma passada curta na bigorna,
  com material do mesmo tier. O reparo bem feito devolve toda a durabilidade; o mal feito, menos.
- **Afinação pelo autor**: só quem tem a marca reabre a peça, **uma vez**, e tenta subir **um degrau** de
  qualidade (nunca até Lendário). Falhar não piora a peça, mas gasta a chance.
- **Encomendas**: o quadro da Guilda ganha encomendas de ferraria ("3 lâminas Finas temperadas em óleo"), que
  conferem material, qualidade e perfil na entrega.

## 12. Receitas

Um sistema só de conhecimento: o **esboço** ensina tanto uma **receita de arma** (forma) quanto uma **liga**.

- **Conhecidas de saída**: a espada curta de ferro (`"known": true`).
- **Do ferreiro NPC**: as básicas, na loja dele. O esboço de aço é a primeira.
- **Secretas**: esboços em loot de mob (entram nas loot tables, como qualquer drop), em baús de covil ou com
  mestres escondidos.
- **Ler** (clique direito) ensina **pra sempre** e consome o pergaminho. Ler pede o nível da receita: abaixo dele,
  "Você ainda não entende este esboço (ferraria 15)" e o esboço fica. Já conhecida: "Você já sabe isto" e fica.
  Esboços podem ser vendidos entre jogadores (GDD §14).
- **Um item só** (`smith_sketch`), com o que ele ensina num componente (`oldstories:sketch`: tipo e id). A dica diz
  o nome e o nível ("Esboço: Aço · ferraria 15").
- O que o jogador sabe fica no anexo do jogador e aparece na página Ofícios do caderno (O): receitas e ligas (`INTERFACE_COMBATE.md`, T6).
- A receita em JSON declara: família, materiais da bancada, nível mínimo, passadas (pontos e golpes), marcos de
  forma, janelas, degrau de têmpera e o item final por material. A liga declara: ingredientes, nível, metal que
  sai.

## 13. Mineração

### 13.1 Rendimento

- Desde a O5b-2, o nível de mineração, DES, SOR e o tier da picareta decidem **quanto** sai de cada coleta (de nada
  a vários minérios), não a qualidade. A pureza saiu do jogo. Quem minera bem abastece mais, e o aço gasta mais
  ferro por lingote.

### 13.2 Drusa do Véu

- Os nós `veil_druse*` passam a declarar **nível mínimo** de mineração. Abaixo dele: "Você não tem mão pra isso
  ainda".
- No nível mínimo, a extração dá certo com uma chance baixa, que **sobe com o nível e com DES**. O tamanho da
  drusa (small, large, giant) muda a chance e o que sai.
- **Falha não é nada**: sai **fragmento**, que mói em menos pó que a drusa inteira.

## 14. Casos de borda

| Caso | O que acontece |
|---|---|
| Jogador sai andando com a peça na tenaz | Ao sair do raio do núcleo, a peça volta sozinha pra bigorna (ou pro braseiro, se estava nele) |
| Jogador sai do raio no meio de uma passada | A passada acaba como se ele tivesse parado. Nenhum golpe conta como erro |
| Jogador cai, desloga ou morre na oficina | A peça fica onde estava. Numa oficina própria, espera. Numa alugada, o relógio continua e no fim vai pro penhor |
| Peça esquecida no braseiro quente | **Só esquenta com o dono no raio.** Sem ninguém, ela esfria devagar e não queima |
| Chunk descarrega ou servidor reinicia | O núcleo salva o estado. A temperatura é recalculada pelo tempo passado (fórmula, sem tick) |
| Duas pessoas tentam usar | Impossível: a oficina tem um usuário. A segunda recebe "Em uso por Fulano" |
| Outra pessoa bombeia o fole | Não responde (sem direito de uso) |
| Quebrar ou mover um bloco da oficina no meio | Fora de lote não se quebra bloco (o mundo é protegido). No lote, quebrar o braseiro devolve a peça fria ao dono e desliga os outros blocos |
| Bloco a menos de 8 blocos de dois braseiros | Liga no mais próximo. Empate: no primeiro colocado |
| Cadinho com ferro e carvão de quem não conhece a liga | Não funde; o HUD diz "Você não conhece essa liga". Agachado, de mão vazia, tira os ingredientes |
| Ferro posto de pé num cadinho quente, querendo aço | Fecha a conta do ferro e funde como ferro. Por isso a liga entra agachada; cheio de pé, o cadinho avisa |
| Carvão demais para a receita | O cadinho recusa o que passa da receita; o carvão fica na mão |
| Ferro e carvão misturados na pilha do cadinho, mas a mistura não fecha | Não funde e o HUD diz o que falta ("Aço: falta 1 Carvão no cadinho") |
| Esboço lido abaixo do nível | Não ensina e não é consumido |
| Contrato acaba com o metal no cadinho | Vai pro penhor como "cadinho com metal" |
| Contrato acaba com o barril pegando fogo | O fogo apaga e a peça vai pro penhor |
| Lag no mini-jogo | O cliente julga a batida e o servidor confere se o golpe é plausível (intervalo mínimo, temperatura, posição). O servidor manda o relógio da passada, não cada frame |
| Batida trapaceada (macro) | O servidor recusa batidas fora do possível. O afixo exige Golpe de Mestre, que vem de um ponto sorteado no servidor |
| Peça quente posta no inventário por outro caminho (tecla Q, hopper, morte) | A peça quente nunca sai do núcleo: ela não vira item enquanto está quente. Só a fria vira item |
| Jogador perde o ofício (troca) com peça no penhor | O penhor continua, mas só dá pra retomar com o ofício de novo |
| O NPC ferreiro morre ou some | As oficinas de aluguel ficam ligadas à oficina, não ao corpo do NPC. Sem NPC, não há aluguel novo; os contratos ativos terminam normal |

## 15. Dados

Em `data/oldstories/oldstories/`:

| Pasta | O que tem |
|---|---|
| `profession/` | mineração, ferraria: tipo (coleta/ofício), curva de XP, o que cada nível libera |
| `smith_material/` | ferro, aço: itens, minérios, lingote, calor de fusão, janela de trabalho, esfriamento, degrau de têmpera |
| `smith_alloy/` | aço: ingredientes e quantidades exatas, nível, metal que sai |
| `smith_recipe/` | espada curta: família, materiais da bancada, nível, passadas, marcos de forma, degrau de têmpera, resultado por metal |
| `quench_medium/` | água, óleo, salmoura: degrau, janela, usos por enchimento, fogo do óleo |
| `forged_affix/` | famílias e afixos, força por qualidade e por Golpe de Mestre (depois) |
| `forge_workshop/` | calor, carvão, peça quente, amolação, moagem, sons e o bloco `quality` (pesos da nota e faixas) |
| `forge_rental/` | por NPC: oficinas, preço, tempo, prorrogação, penhor |
| `harvest_node/` (existe) | ganha `profession`, `gathering` (`min_level`, `yield`, `extraction`) e a falha (fragmento) |
| `shop/` (existe) | a loja do ferreiro vende o esboço de aço |

## 16. Etapas (em sequência)

| Etapa | O quê | Fecha quando |
|---|---|---|
| **O0** | Esta spec | O usuário aprova |
| **O1** | Base de profissões: slots 1+1, `learn_profession`, XP e nível em JSON, travas, aba Ofícios no diário, DES e SOR ligados | Escolher mineiro + ferreiro, ganhar XP, ver na aba |
| **O2** | Mineração: pureza no drop, nível mínimo e chance na drusa, fragmento | Minerar ferro com pureza e tentar drusa em níveis diferentes |
| **O3** | Arte da oficina pela forja de blocos: barril de têmpera, rebolo, bancada, lingoteira, estados novos do braseiro, fole sem loop, peça em obra (4 estágios), ferramentas, cadinho, lingotes, pó | Tudo instalado e aprovado no olho |
| **O4** | A oficina: núcleo e ligação, calor e carvão, fole bombeado, modo oficina e hotbar de ferramentas, tenaz e queimadura | Acender, bombear, ver o fogo mudar, carregar peça na tenaz |
| **O5** | O ciclo: fundir e raspar, passadas na bigorna (forma, tensão, temperatura), têmpera, amolação, montagem; animações e sons | Fazer uma espada curta de ferro do minério à arma |
| **O6** | Qualidade, Golpe de Mestre, afixos, marca | Espadas de qualidades diferentes saindo de execuções diferentes |
| **O7** | Aluguel: contrato, HUD, travas, prorrogação, penhor, preço por ocupação | Alugar, estourar o tempo, recuperar do penhor |
| **O8** | Revisão de 2026-12-05 (seção 23): tensão sai; liga de receita fixa (aço), caderno de ligas, esboços (loja do NPC e drop de mob); arte do aço | Espada curta de aço, do esboço à arma |
| **O9** | Reparo, afinação pelo autor, encomendas no quadro da Guilda | Reparar, afinar e entregar uma encomenda |
| **O10** | Aprendiz | Começar sem dinheiro e forjar a primeira peça pelo aprendizado |

As linhas O1 a O7 descrevem o que cada etapa fez na época; a pureza, a escória e a tensão saíram depois (seções 19
e 23).

O3 (arte) depende só da spec e pode andar antes do código, mas segue a ordem linear do projeto
(feedback-linear-no-parallel). Cada etapa termina com revisão do usuário e commit.

**Peças da O3 que ficam incompletas de propósito.** Na O3 elas são só arte (e estados trocados por `/setblock`).
Vapor, efeitos, som, animação e uso ficam para a O4 e a O5, e **o agente dessas etapas tem que voltar em cada peça**,
mexendo no bloco, na arte e na ficha. A lista do que falta mora na ficha, na seção "Voltar nesta peça".

- **Barril de têmpera** (`art/forge/fichas/item_quench_barrel.md`): na O4, ligação ao núcleo e direito de uso; na O5,
  encher e esvaziar, usos por enchimento, vapor, chiado, o óleo pegando fogo, a peça mergulhando, a superfície
  reagindo e o gesto do jogador.

## 17. Em aberto

- **Piso e teto por arma** (ideia do usuário, 2026-11-29, não decidida): em vez dos degraus multiplicarem tudo igual,
  cada `equipment/<item>.json` forjável teria um piso e um teto de cada número, e a nota da técnica poria a peça
  entre os dois; os degraus de qualidade virariam só o nome da faixa.

- **Martelo e tenaz de nível alto:** tier na ferramenta (tag, como a picareta de coleta) e o material exigindo o
  tier; arte nova por tier a partir da base de hoje. Entra junto com o primeiro material acima do aço.

- **Trocar de profissão**: proposta, custo alto em dinheiro com o mestre e o XP da antiga guardado (volta se
  reaprender). Precisa decisão.
- **Coleta básica pra todos**: hoje a regra é estrita (só mineiro minera). Talvez uma coleta de "lasca" sem
  profissão, de rendimento muito baixo, pra ninguém ficar travado. Decidir depois de jogar.
- **Linha de fratura** no minério (bater no ponto certo tira mais): ficou de fora do piloto.
- **O tier do Véu** (o antigo ferro velado, fora do piloto desde 2026-12-05): material mágico com pó de drusa, a
  arte já feita (lingote e espada com veios ciano que pulsam). Ideia guardada para ele: trabalhar só fora da luz do
  sol, pontos de batida pulsando com o brilho da drusa. Antes, decidir o peso de história: o cristal do Véu é ligado
  à Fenda e ao contrabando (GDD §3), então forjar com ele deveria custar alguma coisa (raridade, reputação, Mácula).
- **Penhor que vence**: se a peça fica N dias reais no penhor, o NPC vende (escoadouro). Quanto é N?
- **Números do item forjado**: dependem do sistema de equipamento em combate, que ainda não existe. O piloto grava
  qualidade e afixos e só aplica atributos quando esse sistema chegar, ou aplica um modificador simples de dano e
  durabilidade agora.
- **Lote e autorização**: depende das escrituras de lote (GDD §15). No piloto, a oficina própria pode ser
  testada com um comando de GM que dá a posse.

## 18. Estado

> **2026-12-31: a oficina sem frases (6.5).** As mensagens e o "próximo passo" escrito que os roteiros abaixo citam não existem mais: no lugar deles há o
> marcador, a recusa em vermelho e a peça se enchendo. Compilado e conferido por foto (`python -m forge lab foto ferraria`); falta o teste do usuário.

- 2026-11-28: O0 escrita e aprovada.
- 2026-11-28: **O1 escrita, Java sem compilar; aguarda o teste no jogo.**
  - Dados: `profession/mining.json` (coleta) e `profession/smithing.json` (ofício), com curva de XP
    `40 × nível^1,3` e os desbloqueios que o diário mostra.
  - Jogador: anexo `player_professions` (slot de coleta, slot de ofício, nível e XP de cada profissão que já teve;
    sobrevive à morte), pacote `sync_professions` (protocolo 12), enviado ao entrar e a cada `/reload`.
  - Diálogo: ação `learn_profession`; condições `has_profession`, `profession_level_at_least`,
    `profession_slot_free`. Na história (`historia/`): efeito `aprende <id>`, condições `profissao <id>`,
    `profissao <id> >= N`, `sem coleta`, `sem oficio` (verificador, motor e testes).
  - NPC **Ferreiro** (`historia/campina/npcs/ferreiro.yaml`) ensina ferraria e mineração. Posição provisória na
    taverna, ao lado da atendente da Guilda, até a ferraria entrar na vitrine.
  - Coleta: `harvest_node` ganhou `profession` e `profession_xp`. Afloramento de ferro e as quatro drusas pedem
    mineração (20 XP no ferro, 8 × o XP antigo nas drusas). A erva do campo continua livre (não há herbalismo ainda).
    A forja de blocos (`node.py`) escreve os dois campos.
  - Diário: aba **Ofícios** com os dois slots, nível, XP, descrição e desbloqueios.
  - DES e SOR aceitam pontos. O efeito chega na O2 (pureza, drusa) e na O5/O6 (janelas, faíscas).
  - GM: `/oldstories profession [learn|forget|xp|setlevel]`.
  - Roteiro de teste: falar com o ferreiro (ou `/oldstories npc spawn ferreiro`), aprender as duas profissões,
    ver que as opções somem, abrir o diário (J) na aba Ofícios, tentar colher ferro sem mineração (em outro
    personagem ou após `profession forget gathering`), colher com mineração e ver o XP subir, pôr pontos em DES e SOR.
- 2026-11-28: **O2 escrita, Java sem compilar; aguarda o teste no jogo.**
  - Pureza: componente `oldstories:purity` (1 a 100) nos itens, com linha na dica ("Pureza: 60%", cor por faixa).
    A fórmula fica em `profession/mining.json` (`purity`: base 35, +1,2 por nível, +0,8 por DES, +5 por nível de
    picareta acima do 1, ±12, até +0,5 por SOR) e é **arredondada de 10 em 10**, para a pilha de minério não se
    partir em cem pilhas diferentes. Vale nos pontos com `"gathering": {"purity": true}`: o afloramento de ferro
    (o `raw_iron` sai com pureza).
  - Drusa: `harvest_node` ganhou `gathering` (`min_level`, `purity`, `extraction`). Nível mínimo e chance no
    mínimo: broto 10 (40%), média 15 (35%), grande 20 (30%), colossal 30 (25%); +4% por nível acima, +1% por DES,
    teto 95%. Abaixo do mínimo: "Sua mão ainda não serve para isso".
  - Falha: a drusa se estilhaça (som de vidro, aviso na tela), rola `loot_table/harvest/<id>_fail` e dá metade da XP.
    Item novo **Fragmento de drusa do Véu** (`veil_druse_fragment`, forja de pixel V3): 1 / 2-3 / 4-6 / 8-12
    fragmentos por tamanho. Virar pó no rebolo é da O5/O8.
  - A forja de blocos escreve tudo isso (`gathering`, `fail_loot` → `<id>_fail.json`); `druse.meta` recebe
    `min_level`, `chance` e `fragments`.
  - Roteiro de teste: `/oldstories profession setlevel oldstories:mining 1`, colher ferro e ver a pureza na tela e
    na dica; subir o nível e pôr DES para ver a média subir; tentar a drusa abaixo de 10 (recusa); em 10, colher
    várias e ver falhas com fragmentos; em 30 com DES alto, quase sempre inteira.
- 2026-11-28: **O3, fole sem loop escrito e instalado, Java sem compilar; aguarda o teste no jogo.**
  - Parado todo aberto. Clique direito = uma bombeada: sopra em 1 s e reenche em 1,5 s (sopro e depois
    reenchimento, para responder ao clique). Clicado enquanto reenche, sopro curto, mais rápido e mais baixo.
    Tempos, ângulos e som no `motion` da peça; o som é vanilla provisório até a O5.
  - Faísca no braseiro, calor, carvão e quem pode bombear ficam para a O4 (hoje qualquer jogador bombeia).
  - Roteiro de teste: `art/forge/fichas/item_forge_bellows.md`.
- 2026-11-28: **O3, parte dos itens, instalada** (14 itens pela forja de pixel, ficha
  `art/forge/fichas/item_lote_ferraria.md`): martelo e tenaz (3D, aprovados como textura base), raspador, cadinho,
  pó de drusa, lingote de ferro velado e espada de ferro velado (pulso ciano), óleo, sal, esboço, cabo, guarda,
  espada curta (placeholder) e a **peça em obra** com 4 estágios (`META["variants"]`, novo na forja: propriedade
  `oldstories:stage`, registrada no Java na O5). Os blocos da oficina o usuário faz em paralelo.
- 2026-11-28: **O3, barril de têmpera aprovado e instalado, Java sem compilar (`QuenchBarrelBlock`); aguarda o teste
  no jogo.** Decorativo, com os quatro meios por `/setblock` (`medium`). Roteiro de teste e a lista do que volta na
  O4 e na O5: `art/forge/fichas/item_quench_barrel.md`.
- 2026-11-28: **O3, rebolo de pedal (`grindstone_wheel`) aprovado e instalado, Java sem compilar (giro a pedal:
  `SpinShapeBlock`); aguarda o teste no jogo.** Decorativo: clique pedala. Amolar (seção 8.5), faíscas e moer drusa
  são da O5. Roteiro de teste e a lista do que volta: `art/forge/fichas/item_grindstone_wheel.md`. Faltam na O3: a
  bancada de montagem, a lingoteira, os opcionais (suporte de ferramentas, carvoeira) e refazer a espada curta.
- 2026-11-28: **O3, lingoteira (`ingot_mold`) aprovada e instalada, Java sem compilar (`IngotMoldBlock`); aguarda o
  teste no jogo.** Decorativa, com ferro e ferro velado em quatro pontos de esfriamento (mais a vazia) por
  `/setblock` (`metal`, `cast`). Roteiro de teste e a lista do que volta: `art/forge/fichas/item_ingot_mold.md`.
- 2026-11-28: **O3, bancada de montagem (`assembly_bench`) aprovada e instalada; aguarda o teste no jogo.** 2 blocos
  de largura sem Java (a segunda casa é ar), decorativa. Roteiro de teste e o que volta na O4 e na O5:
  `art/forge/fichas/item_assembly_bench.md`.
- 2026-11-29: **espada curta refeita (Gládio de forja), aprovada e instalada; aguarda o teste no jogo.** Ferro e ferro
  velado com a mesma forma, em k=2 (padrão de toda arma). Ficha e roteiro: `art/forge/fichas/item_short_sword.md`.
- 2026-11-29: **O4 escrita, Java sem compilar; aguarda o teste no jogo.**
  - **Núcleo:** `ForgeHearthBlockEntity` em todo braseiro; manda o da **cabeça** da fileira (o bloco sem vizinho
    do lado anti-horário da frente, ponta `single`/`left`, onde está o ninho). Um calor, um carvão, um ninho e um
    dono por fileira, e a fileira inteira troca de `heat`/`coal` junto. Braseiro posto à mão ou pela mesa fica
    **decorativo** (a ferraria da vila continua acesa) até alguém mexer: aí o calor e o carvão nascem do estado que
    ele mostrava e passam a ser simulados. Emendar um braseiro na ponta passa tudo para a nova cabeça; quebrar a
    cabeça derruba a peça do ninho.
  - **Ligação:** fole, bigorna, barril, rebolo, lingoteira e bancada se ligam ao braseiro mais próximo a até
    `link_radius` (4) blocos de qualquer bloco da fileira, calculado na hora (nada salvo). Qual bloco é qual vem das
    tags de bloco `oldstories:workshop/<estação>`. Ao entrar, a oficina avisa o que falta.
  - **Calor e carvão** (6.3), números em `forge_workshop/default.json`: carvão e carvão vegetal (tag `forge_fuel`)
    valem 4 unidades, até 16; isqueiro ou bola de fogo (tag `forge_igniters`) acende em 18 (brasa), com carvão. Cada
    bombeada sobe até 7 × o quanto o fole estava aberto (mínimo 25%) e gasta 0,25 de carvão; o fogo aceso gasta
    0,6 por minuto. O calor cai `0,15 + 0,012 × calor` por segundo, 3 vezes isso sem carvão. Estados: brasa a partir
    de 1, vivo de 35, branco de 75; sem carvão o fogo não passa de brasa. Sem fole não passa da brasa do acender.
    Fole com o fogo apagado levanta cinza e avisa; sem carvão, só cinza.
  - **Direito de uso** (6.2): precisa do ofício (`profession`); oficina com dono só o dono usa; **uma pessoa por
    vez** ("Em uso por Fulano"). Dono por comando de GM até existirem as escrituras de lote; aluguel é da O7.
  - **Modo oficina** (6.4, `WorkshopSessions`): entra sozinho a `enter_radius` (3) blocos com direito de uso, ou ao
    usar um bloco da oficina; sai a mais de `exit_radius` (6), ao morrer, trocar de dimensão, deslogar, ligar o
    combate, ou pela tecla **G** (Modo oficina; entra de novo pela mesma tecla). Os slots 1 a 5 da hotbar recebem
    tenaz, martelo, raspador, peça e carvão, por **troca de lugar** com o inventário (nada é copiado), e voltam ao
    sair. O que falta fica com véu vermelho no slot. HUD à direita da hotbar: barra de calor com as marcas de vivo
    e branco, carvão, a peça no ninho e na tenaz com a temperatura.
  - **Temperatura** (7): componente `oldstories:temperature` (valor, momento, esfriamento do metal), calculado sem
    tick. No ninho a peça se aproxima do calor do braseiro na velocidade do metal; fora, esfria. Metais em
    `smith_material/` (ferro: lingote e peça em obra; ferro velado: lingote), por enquanto só com `heat_per_second`
    e `cool_per_second`. Acima de `hot_above` (25) a peça é quente: pegar de mão queima (2 de dano, a peça fica) e
    a peça brilha no ninho e na bigorna. Na dica: "Quente (64°)" ou "Morno".
  - **Tenaz** (componente `oldstories:held_piece`): vazia pega do ninho ou da bigorna, cheia pousa; clique no ar
    solta a peça no inventário se já esfriou, senão avisa. Na dica: "Segurando: …". A propriedade de item
    `oldstories:holding` (0/1/2) já existe para a arte da tenaz cheia, que ainda não existe.
  - Bigorna, fole e rebolo da oficina pedem braseiro perto e direito de uso; o barril, a lingoteira e a bancada
    contam como estações mas ainda não têm clique (O5).
  - GM: `/oldstories workshop` (estado do braseiro mais perto), `owner <jogador>`, `unowner`, `heat <0-100>`,
    `coal <unidades>`.
  - Fora da O4, de propósito: qualidade da oficina e das ferramentas (O6), ferramentas da casa e aluguel (O7), som de
    crepitar e gestos (O5), câmera travada na bigorna (O5), cor da peça pela temperatura (O5).
  - Roteiro de teste:
    1. `/oldstories profession learn oldstories:smithing`; pegar `smith_tongs`, `smith_hammer`, `slag_scraper`,
       `iron_ingot`, carvão e isqueiro. Montar braseiro (1 a 3 blocos), fole e bigorna a até 4 blocos.
    2. Chegar perto: entra no modo oficina, a hotbar se arruma, a HUD aparece, o aviso diz o que falta. G sai
       (ferramentas voltam) e G entra de novo. Afastar 7 blocos sai sozinho.
    3. Braseiro apagado (`/oldstories workshop heat 0` e `coal 0`): carvão no braseiro (até cheio), isqueiro acende
       em brasa, fole bombeia: o fogo passa a vivo e a branco, a fileira inteira junto. Parar de bombear: volta a
       vivo, brasa, apaga. Sem carvão: só cinza.
    4. Lingote frio no ninho (de mão), ver esquentar na HUD e brilhar. Pegar de mão quente: queima e fica. Pegar com a
       tenaz, levar à bigorna, pousar; martelar (faísca); tirar com a tenaz; esperar esfriar e clicar no ar para
       soltar no inventário.
    5. Segundo jogador com o ofício: "Em uso por …". Sem o ofício: "Você não sabe usar isso."
       `/oldstories workshop owner <outro>`: "Esta oficina é de …". Fole ou bigorna longe de braseiro: "Precisa de
       um braseiro…".
    6. Emendar um braseiro novo na ponta da cabeça com peça no ninho: a peça passa para o novo ninho. Sair e voltar
       ao mundo: calor, carvão e ninho continuam. Braseiro da vila (posto pela mesa) segue aceso até alguém mexer.
- 2026-11-29: **O5 escrita, Java sem compilar; aguarda o teste no jogo.** Código no commit `39a6fed`; arte dos estados
  pela forja de itens (fichas `item_metal_scrap.md` e `item_ferraria_estados.md`).
  - **Dados:** `smith_material/` ganhou minérios, lingote, sucata, fusão, escória, janela de trabalho e de têmpera,
    esfriamento por golpe, recozimento e trincas; `smith_recipe/short_sword.json` (passadas, ritmo, janelas em ms, forma,
    tensão, marcos do modelo, partes, resultado por metal, XP por etapa); `quench_medium/` (água, óleo, salmoura);
    `forge_workshop/default.json` ganhou `smithing` (lingoteira, cadinho, raspão, amolação, moagem, sons).
  - **Fundir (8.1):** cadinho no ninho; minério (ou sucata) de mão entra nele, com a pureza; cheio (2) e no calor de
    fusão (70, fogo branco) derrete e solta escória (um raspão a cada 20 de pureza que falta); raspador tira. Tenaz pega o
    cadinho e despeja na lingoteira (acima da fusão; o barro guarda calor: esfria a 40%). A lingoteira esfria sozinha
    (líquido, laranja, vermelho, frio); a tenaz tira o lingote quente, a mão só frio. Pureza = média − escória × 6.
  - **Martelar (8.2):** lingote quente na bigorna + martelo vira peça em obra da receita (a primeira que o jogador
    conhece; a tela de escolha vem com a segunda receita). Cada martelada com a peça na janela abre uma passada: câmera
    aproxima e trava, pontos ao longo da peça com anel que fecha, laranja = esquerdo (plano), azul = direito (borda).
    Notas perfeito/bom/ruim/errou/golpe errado no cliente (DES alarga), aplicadas no servidor: forma, tensão, queima de
    pureza acima da janela, esfriamento por golpe, tink mais agudo frio, faíscas. Passada acaba quando a peça esfria.
    Trincas a partir de tensão 60 e 80 (modelo e aviso), racha em 100 = sucata. No ninho, na janela, a tensão cai.
    Forma 100 = forjada (nome "Lâmina de ferro forjada").
  - **Temperar (8.4):** barril enche com balde d'água, óleo, sal na água; balde vazio esvazia. Tenaz com a lâmina
    forjada na janela de têmpera: segurar o botão, vapor e chiado acalmam até o ponto, soltar. Nota pela distância ao
    ponto (DES alarga). Óleo com peça acima de 65 pega fogo (5 s, queima quem está perto, nota × 0,5); salmoura racha a
    peça com tensão 40+ (35%). Usos por enchimento.
  - **Amolar (8.5):** tenaz com a lâmina temperada no rebolo, segurar: a roda pedala sozinha, a câmera trava, o mouse na
    vertical segura o marcador (que deriva) na faixa; a fração do tempo dentro é o fio. Abaixo de 50%, perde forma.
    Fragmento de drusa na mão + rebolo: a cada 6 pedaladas, 1 pó.
  - **Montar (8.6):** lâmina amolada, guarda e cabo na manta da bancada (aparecem em cima, `META["bench"]` na forja);
    martelo monta a arma do metal, com o componente `oldstories:forged` (notas, tensão, pureza, autor; a O6 lê).
    Mão vazia tira a última peça. **Decisão:** sem tela; as partes ficam na bancada (pedir a tela se fizer falta).
  - **Visual e som:** propriedades `oldstories:stage` (estágio + 4 × trincas), `oldstories:crucible` e
    `oldstories:holding` com a arte nova; crepitar do braseiro pelo calor; sons vanilla provisórios no JSON. Gesto do
    jogador = o balanço do braço (golpe, mergulho, raspão); gestos próprios ficam para depois.
  - **Itens novos/estados:** `metal_scrap` (sucata, minério do ferro); cadinho com 4 estados; peça em obra com trincas
    (12 modelos); tenaz vazia/fria/quente em 3D (a forja de pixel ganhou variantes em held3d).
  - Fora da O5, de propósito: qualidade, Golpe de Mestre, afixos e marca (O6); ferramentas da casa e aluguel (O7);
    liga e esboços (O8; a sucata de ferro velado volta como ferro).
  - Roteiro de teste:
    1. Ofício de ferreiro, oficina montada (braseiro, fole, bigorna, barril, rebolo, lingoteira, bancada); `raw_iron`,
       cadinho, tenaz, martelo, raspador, carvão, isqueiro, balde d'água, `sword_guard`, `sword_grip`.
    2. Cadinho no ninho, dois minérios, fogo até branco (`/oldstories workshop heat 95` acelera): derrete; raspar a
       escória; tenaz pega o cadinho, despeja na lingoteira; esperar esfriar a laranja e tirar com a tenaz.
    3. Lingote quente na bigorna, martelo: "Forjando: Espada curta"; jogar as passadas, voltando ao ninho quando
       esfria. Errar de propósito numa peça para ver trincas, o recozimento no ninho e a racha em sucata.
    4. Lâmina forjada no ninho até passar da cor e esfriar na tenaz até a janela; barril com água: segurar e soltar
       quando o chiado acalmar. Testar óleo quente demais (fogo) e salmoura com tensão alta.
    5. Rebolo: segurar e manter o marcador na faixa com o mouse. Moer fragmento de drusa.
    6. Bancada: lâmina, guarda e cabo; martelo monta. Ver a dica "Forjada por".
    7. Conferir os modelos: cadinho nos 4 estados (no ninho e no slot), trincas na peça, tenaz cheia na mão (fria e
       quente, 1ª e 3ª pessoa).
- 2026-11-29: **O5b-1 a O5b-4 escritas, Java sem compilar; aguardam o teste no jogo** (commits `0c97487`, `bf604f1`,
  `f9cb9b6`, `b629142`). Vale a seção 19; o que mudou no código:
  - **O5b-1, atrito fora.** Fole: cada bombeada sobe `pump × abertura²` (`pump` 18, `pump_exponent` 2): 3 a 4 cheias
    levam do acender (18) ao branco (75); bombear afobado (fole meio aberto) rende um quarto. Sem o mínimo do sopro
    curto. Braseiro esfria devagar (`decay_base` 0,08, `decay_per_heat` 0,005: do branco a vivo em ~1 min sem
    bombear). Alcance da oficina `link_radius` 8 (saída `exit_radius` 10). **Um ninho por bloco de braseiro**: cada
    bloco guarda e desenha o seu (fileira de 3 = 3 cadinhos), a cabeça esquenta todos com o calor da fileira; emendar
    um braseiro não mexe nos ninhos; quebrar um bloco derruba o dele. **Rebolo**: o clique começa e a amolação corre
    os 5 s inteiros (soltar não encerra), com barra de tempo embaixo do marcador. **Idioma**: metal, receita e meio de
    têmpera sem `name` no JSON; chaves `oldstories.smith_material.<id>`, `oldstories.smith_recipe.<id>`,
    `oldstories.quench_medium.<meio>`.
  - **O5b-2, pureza fora.** Componente `oldstories:purity` sem uso (registrado só para os itens antigos carregarem).
    Mineração: `profession/mining.json` ganhou `yield` (base 1, +0,04 por nível, +0,03 por DES, +0,03 por SOR, +0,3 por
    nível de picareta, ±0,6, até 5): quantas vezes a tabela do ponto rola, com a fração arredondada ao acaso; 0 =
    "O veio não rendeu nada desta vez". Vale nos pontos com `"gathering": {"yield": true}` (o afloramento de ferro;
    a forja de blocos escreve `yield_=True`). A drusa segue com a chance de extração e os fragmentos na falha.
    Cadinho sem escória (desenho 3 sem uso), lingote, peça, sucata e arma sem pureza; **raspador fora do ciclo** (o
    item continua existindo; saiu da hotbar da oficina e a tag `forge_scrapers` foi apagada). Hotbar da oficina:
    tenaz, martelo, peça, carvão.
  - **O5b-3, bancada genérica.** `sword_guard` e `sword_grip` saíram do jogo (registro, modelo, textura, idioma e
    fonte da forja). A receita ganhou `family` (`blade`, `head`, `plate`: nomes da peça em obra por família,
    `item.oldstories.workpiece.<família>.<etapa>`) e `materials` (até 2, item ou tag com quantidade). Espada curta =
    lâmina + 1 couro + 1 tábua (`#minecraft:planks`). Na bancada, o material vai para a casa dele até a quantidade
    pedida; o martelo monta e gasta só o que a receita pede.
  - **O5b-4, forja curta e legível.** Espada curta em 3 passadas de 7 golpes (forma: perfeito 7, bom 5, ruim 1,5;
    tudo bom fecha a forma). **HUD com o próximo passo** acima da hotbar, calculado no servidor
    (`WorkshopHints`: tenaz, bigorna, ninhos, lingoteira, bancada; senão o fogo); some nos mini-jogos. **Tenaz
    automática**: no modo oficina, clique de mão vazia que precisa da tenaz (pegar peça quente, pousar o que ela
    segura, despejar, temperar, amolar, pôr a lâmina na bancada) põe a tenaz da hotbar na mão e age; com o martelo na
    mão, a bigorna vazia recebe o que a tenaz segura. A peça fria com a tenaz vazia continua indo para a mão.
    **Têmpera por degrau**: `quench_medium` ganhou `tier` (água 1, óleo 2, salmoura 3); a peça pede o maior entre o
    `quench_tier` da receita e o do metal (ferro 1, ferro velado 2) e aceita esse meio ou um acima ("Esta peça pede
    têmpera em óleo"). Mão vazia no barril diz para que o meio serve. Protocolo de rede 16.
  - Fica para a **O5b-5** (arte, pela skill, com aprovação): modelos 3D do cadinho, do lingote e da peça em obra por
    família no braseiro, na bigorna e na bancada; o ninho desenhado em cada bloco do braseiro (hoje a arte só tem o
    da cabeça).
  - Roteiro de teste:
    1. Ofício de ferreiro, oficina com braseiro de 2 ou 3 blocos, fole, bigorna, barril, rebolo, lingoteira e bancada
       espalhados a até 8 blocos. `raw_iron`, cadinho, tenaz, martelo, carvão, isqueiro, balde d'água, couro, tábuas.
    2. Minerar o afloramento de ferro algumas vezes (nível 1 e depois `profession setlevel oldstories:mining 30` com
       DES alta): a quantidade varia, às vezes nada; sem linha de pureza.
    3. Acender e bombear: 3 a 4 bombeadas cheias levam ao branco; cliques afobados quase não sobem. Parado, o fogo
       demora a cair. Ler a linha de próximo passo em cada momento.
    4. Um cadinho em cada bloco do braseiro, minério nos dois: os dois fundem juntos. Mão vazia pega o cadinho (a
       tenaz vem para a mão), mão vazia na lingoteira despeja, depois tira o lingote quente.
    5. Lingote no ninho até a cor, mão vazia leva à bigorna (ou martelo na mão clica a bigorna vazia), 3 passadas e a
       forma fecha. Mão vazia no barril sem peça: a dica do meio. Têmpera com água (ferro); ferro velado na água recusa
       e pede óleo.
    6. Rebolo: um clique, a amolação corre com a barra de tempo. Bancada: couro e tábua, martelo monta a espada.
- 2026-11-29: **O5b-5 e O6 escritas, Java sem compilar; aguardam o teste no jogo** (commits `c0a84e7`, `36c38fd`,
  `00ab6c3`). O usuário pediu tudo de uma vez e o teste no fim: as paradas da skill de arte ficam para o jogo.
  - **O5b-5, arte.** O braseiro desenha um ninho (cratera) em **todo** bloco da fileira. Cadinho, peça em obra e
    lingote de ferro velado viraram `held3d`: o ícone segue no inventário e o **3D aparece no ninho, na bigorna e na
    bancada** (`client/render/SmithPieceRender`, tags `smith_upright`, `smith_lying_3d`, `smith_bar_stand_in`).
    Cadinho em pé com boca vazia, torrões ou metal líquido aceso; peça em obra deitada nos 4 estágios com carepa,
    sulco e trincas; lingote velado com veios que pulsam. O lingote de ferro (do jogo base) aparece como a barra 3D.
    Ficha: `art/forge/fichas/item_ferraria_3d.md`. O calor ainda não muda a cor do 3D (só a luz cheia).
  - **O6, qualidade.** Na montagem, a nota da técnica = golpes 50% + têmpera 25% + fio 25%, menos 0,3 × tensão/100
    (`forge_workshop/default.json`, bloco `quality`). Degraus: comum; bem feita a partir de 60% (números ×1,08,
    durabilidade ×1,15); excelente de 80% (×1,16, ×1,3); obra-prima de 93% (×1,25, ×1,5). O degrau vai para o
    `equipment_state` (`quality`, `stat_bonus`, `durability_bonus`), que a soma de equipamento, a durabilidade e a
    ficha do item leem; a dica ganhou "Forjada por X · técnica N% · têmpera em água". Afixos e marca do ferreiro
    ficam para depois.
- 2026-11-29: **primeiro teste da O5b: "melhorou bastante, bem mais intuitivo".** Ajustes pedidos, escritos (Java sem
  compilar): o fole tinha ficado forte demais (duas bombeadas e um carvão duravam o processo inteiro), então o fogo
  esfria mais rápido (`decay_base` 0,12, `decay_per_heat` 0,009: manter o branco pede uma bombeada cheia a cada 15 a
  20 s; `pump` 16) e o carvão queima ~3 vezes mais (`per_minute_lit` 2, `per_pump` 0,5: um braseiro cheio dá um
  processo). Pegar peça quente de mão vazia **volta a queimar**: a tenaz automática só pousa e usa o que ela já
  segura. A tenaz cheia, **agachado**, pousa a peça quente no chão, onde ela esfria (sem sumir com o tempo e sem
  ninguém pegar pela mão enquanto quente); a tenaz vazia pega de volta o que estiver na mira. A ficha da arma mostra
  "Qualidade: +N% nos números, +M% de durabilidade" (a comum não mostra: é a base).

- 2026-11-30: **O7, aluguel, escrita; Java sem compilar, aguarda o teste no jogo.**
  - **Dados:** `forge_rental/<npc>.json` (o id do arquivo é o do NPC: `forge_rental/ferreiro.json` = `oldstories:ferreiro`):
    tempo (900 s), preço (40), ocupação (+100% quando só sobra uma livre), prorrogação (300 s; 15 e +10 a cada vez),
    taxa do penhor (20), avisos (120 e 30 s), sino (60 s) e as ferramentas da casa. Tudo em JSON.
  - **Ligar a oficina ao NPC:** `/oldstories workshop rental oldstories:ferreiro` no braseiro mais perto (`rental none`
    desliga; tira o dono). As oficinas, os contratos e o penhor ficam no mundo (`smithing/RentalData`,
    `oldstories_forge_rentals.dat`). **Decisão:** o penhor fica no mundo, por jogador, e não no anexo do jogador,
    porque o contrato pode vencer com ele deslogado; continua "no jogador, não no bloco".
  - **Contrato** (`smithing/Rentals`): um por jogador, na primeira oficina livre do NPC, contado em milissegundos de
    verdade (lag não come, deslogar não para). Só o dono do contrato entra; os outros veem "Em uso por Fulano
    (faltam ~N min)", e sem contrato "fale com o ferreiro". Sem vaga: o NPC diz em quantos minutos vaga a próxima.
    O tier do material **ainda não** entra no preço (o NPC não sabe o que vai ser forjado).
  - **Ferramentas da casa:** ao entrar no modo oficina alugada, quem não tem tenaz ou martelo recebe os da casa
    (componente `house_tool`, linha "Ferramenta da casa" na dica). Somem no fim do contrato (ou no login, se venceu
    com o jogador fora); jogadas fora somem na hora.
  - **Cronômetro:** canto de cima à esquerda (`client/hud/RentalHud`), visível mesmo longe da oficina; dourado nos
    últimos 2 min, vermelho piscando nos últimos 30 s. Avisos na tela aos 2 min e 30 s, e o sino a 1 min.
  - **Fim:** ninhos, bigorna, lingoteira e bancada são esvaziados; tudo esfria na hora (forma e tensão ficam) e vai
    para o penhor, com a peça que a tenaz da casa segurava. O jogador sai do modo oficina. O carvão fica com a casa.
    **Fora, de propósito:** o barril não guarda peça (não há "barril pegando fogo" para apagar), e a peça na tenaz
    **do próprio jogador** fica com ele.
  - **Penhor:** "Vim buscar o que ficou no penhor" paga a taxa e devolve ao inventário (só com o ofício, seção 14). Ou
    alugar de novo com o mesmo NPC: a peça em obra volta direto para a bigorna, o cadinho para um ninho vazio e o resto
    para o inventário, sem taxa. Penhor que vence (seção 17) continua em aberto.
  - **Diálogo do ferreiro:** "Quero alugar a forja" (preço de agora e vagas no texto), "Quero mais tempo na forja" e
    "Vim buscar o que ficou no penhor". Ações `forge_rent`, `forge_extend`, `forge_redeem`; condições `forge_renting`
    e `forge_pawned`; marcadores `%rent_price%`, `%rent_free%`, `%rent_left%`, `%extend_price%`, `%pawn_fee%` etc.
  - **GM:** `/oldstories workshop` mostra o aluguel e o contrato; `workshop rent time <jogador> <s>` põe quanto falta;
    `workshop rent end <jogador>` acaba agora.
  - Roteiro de teste:
    1. Oficina completa, sem dono. Nela, `/oldstories workshop rental oldstories:ferreiro`. Jogador com o ofício e
       moedas (`/oldstories coins add 500`), **sem** tenaz nem martelo.
    2. Chegar perto sem contrato: "fale com o ferreiro". Falar com o ferreiro, "Quero alugar a forja": paga, o
       cronômetro aparece. Entrar na oficina: tenaz e martelo da casa vêm para a hotbar.
    3. Com um segundo jogador (ou só olhar a mensagem): "Em uso por Fulano (faltam ~N min)".
    4. Começar uma peça (lingote no ninho, uma passada na bigorna). `/oldstories workshop rent time @s 130`: aviso de
       2 min; esperar o sino a 1 min e o aviso dos 30 s; ou `rent end @s`. A peça some da bigorna e do ninho, a tenaz
       e o martelo da casa somem, a mensagem diz quantas coisas foram para o penhor.
    5. Ferreiro: "Vim buscar o que ficou no penhor" paga 20 e devolve fria; ou "Prefiro alugar de novo" e a peça volta
       direto para a bigorna.
    6. Prorrogar com contrato ativo: o preço sobe a cada vez e o cronômetro soma 5 min.
    7. Deslogar com contrato e voltar depois do fim: o penhor espera e as ferramentas da casa somem no login.
- 2026-12-05: **revisão O8 decidida e escrita na spec** (seção 23): tensão sai, aço como tier 2 por liga de receita
  fixa, esboços como sistema de conhecimento, ferro velado fora da forja. Seções 0 a 15 reescritas com as revisões
  O5b e O8. Código ainda não mexido; próxima é a O8-1.
- 2026-12-05: **O8-1, tensão fora, escrita; Java sem compilar, aguarda o teste no jogo.**
  - **Peça em obra** sem `tension` e `cracks` (os campos dos itens antigos são ignorados ao carregar); `withTension`
    saiu. **Arma forjada** (`oldstories:forged`) sem `tension`.
  - **Bigorna:** perfeito, bom e ruim sobem a forma; errou e golpe errado não sobem; tudo entra na nota dos golpes.
    Golpe com a peça fria vale no máximo "ruim" (como antes). Sem trinca, sem racha, sem sucata, sem aviso "o metal
    range". **Ninho** sem recozimento. **Salmoura** sem trinca. **Nota** = golpes 50% + têmpera 25% + fio 25%, sem
    desconto.
  - **Dados:** saíram `crack_from`, `anneal_per_second` e `scrap` dos metais, `tension` da receita, `crack_*` da
    salmoura, `tension_penalty` e os sons `crack` e `creak` da oficina. A sucata continua como minério do ferro.
  - **Arte:** a peça em obra tem só os 4 estágios (forja `workpiece.py` sem variantes de trinca; os 24 modelos e
    texturas `_crack`/`_split` apagados; a propriedade `oldstories:stage` = estágio). Dica: "Forma N%". Idioma das
    trincas apagado; a salmoura no barril não fala mais em rachar.
  - Roteiro de teste: forjar uma espada curta de ferro errando golpes de propósito (golpes errados, peça fria): a
    forma sobe devagar, nada trinca nem racha, a dica mostra só "Forma N%"; terminar e ver a técnica menor na ficha.
    Peça em obra antiga (de antes da O8-1) no inventário carrega sem erro e mostra o modelo do estágio. Barril com
    salmoura: mão vazia diz só para que serve.
- 2026-12-05: **O8-2, aço como material, escrita; Java sem compilar, aguarda o teste no jogo.**
  - **Dados:** `smith_material/steel.json` (lingote `steel_ingot`, sem minério: só sai da liga, O8-3; funde a 80;
    janela de trabalho 52 a 86 contra 45 a 85 do ferro; esfria 3,2 por golpe contra 2,5; têmpera 45 a 72, degrau 2 =
    óleo). A espada curta dá `steel_short_sword` no aço; `equipment/steel_short_sword.json` (tier 2: ataque físico 8, que virou 5
    na escala de 2026-12-27, `docs/BALANCO_COMBATE.md` seção 10; força 6, durabilidade 400, 1 slot de runa: os números que eram do velado). Tags da bigorna, do ninho e do 3D
    deitado com o lingote de aço. `profession/smithing.json`: nível 15 = "Aço (liga de ferro e carvão)".
  - **Ferro velado fora da forja:** saiu `smith_material/veiled_iron.json` e o resultado velado da receita. A espada
    velada foi apagada em 2026-12-31; o `veiled_iron_ingot` e o estado `veiled` da lingoteira continuam no mod, só por `/give` e
    `/setblock` (arte guardada para o tier do Véu). O pó de drusa diz que ainda não serve à ferraria; o óleo no barril
    fala em aço.
  - **Arte provisória (aprovação na O8-6):** `steel_ingot` (o lingote trapezoidal do velado, sem veio, aço azulado
    com a quina polida e o talho da lingoteira) e `steel_short_sword` (o Gládio de ferro com rampa de aço mais clara e
    fria e carepa mais rala), os dois `held3d` k=2. Lingoteira com o metal `steel` (só muda o lingote frio; quente e
    fundido é igual ao ferro), enum `IngotMoldBlock.Metal.STEEL`.
  - Roteiro de teste (antes da O8-3 o aço só vem por comando): `/give @s oldstories:steel_ingot`, ferraria 15
    (`/oldstories profession setlevel oldstories:smithing 15`). Lingote no ninho até a cor, bigorna: a janela é mais
    estreita e a peça esfria mais rápido que o ferro. Barril com água recusa ("pede têmpera em óleo"); com óleo,
    tempera. Amolar e montar: sai a espada curta de aço, tier 2 na ficha. Ver o lingote e a espada no slot, na mão e
    deitados no ninho e na bigorna; `/setblock ~ ~ ~ oldstories:ingot_mold[metal=steel,cast=cold]` para ver a
    lingoteira.
- 2026-12-06: **O8-3, a liga no cadinho, escrita; Java sem compilar, aguarda o teste no jogo.**
  - **Dados:** `smith_alloy/steel.json`: `result` = `oldstories:steel`, nível 15, ingredientes 3 de
    `material: oldstories:iron` (minério, sucata ou lingote de ferro) + 1 da tag `oldstories:forge_fuel` (carvão ou
    carvão vegetal). `known: true` por enquanto: na O8-4 vira `false` e conhecer passa a ser ler o esboço.
    Carregador `SmithAlloy.ALLOYS`. O nome da liga é o do metal que sai.
  - **Cadinho:** o componente guarda a mistura (`items`: cada item que entrou e quantos, na ordem), `alloy` (entrou
    algo agachado), `molten` e o metal que saiu (no campo `material`, o mesmo nome de antes, para os cadinhos
    derretidos de mundos antigos). Cadinhos de antes da O8-3 com minério e sem derreter carregam vazios (o minério
    antigo não tinha o item gravado). A dica do item lista a mistura ("Dentro: 2 Minério de ferro", "Liga: 3 Minério
    de ferro, 1 Carvão", "Derretido: Aço").
  - **Braseiro:** agachado com carvão, minério ou lingote, o clique vai para o bloco (evento que força o uso do
    bloco; sem ele o jogo pula o bloco quando se agacha com item na mão). Agachado de mão vazia com o cadinho sem
    derreter: os ingredientes voltam ao inventário. A fusão confere a liga contra quem usa a oficina (conhece e tem o
    nível).
  - **HUD de próximo passo:** cadinho vazio no ninho = "Ponha minério no cadinho (agachado, para liga)"; liga
    incompleta = "Aço: falta 1 Carvão no cadinho (agachado)"; sem conhecer = "Você não conhece essa liga (Aço)"; sem
    nível = "Aço pede ferraria 15"; mistura que não fecha nada = esvaziar agachado.
  - **Sem envio ao cliente por enquanto:** a dica é montada no servidor e a dica do item lê a própria mistura, então
    o cliente não precisa das ligas ainda. Elas vão ao cliente na O8-5, junto com o caderno.
  - Roteiro de teste: ferraria 14 (`/oldstories profession setlevel oldstories:smithing 14`), cadinho no ninho,
    agachado: 3 `raw_iron` e 1 carvão (a barra de ação conta o que falta a cada item). Um quarto minério ou um
    segundo carvão agachado é recusado. Fogo branco: não funde, o HUD diz "Aço pede ferraria 15". Agachado de mão
    vazia: tudo volta. Pôr de novo, ferraria 15, fogo branco: funde a 80; despejar na lingoteira, que mostra o aço;
    forjar e temperar em óleo como na O8-2. Conferir também: 2 minérios de pé ainda fazem ferro como antes (um
    terceiro de pé avisa "Para liga, agachado"); carvão de pé continua indo para o fogo; um lingote de ferro agachado
    vale como 1 ferro na liga; agachado com a tenaz quente a peça ainda vai ao chão.
- 2026-12-07: **O8-4, esboços e o que o jogador sabe, escrita; Java sem compilar, aguarda o teste no jogo.**
  - **Saber:** anexo do jogador `oldstories:smith_knowledge` (receitas e ligas lidas; fica depois da morte). Conhecer
    = `known: true` no JSON ou ter lido o esboço; a bigorna e o cadinho perguntam a `Sketches`. `steel.json` passou a
    `known: false`: o aço agora pede o esboço.
  - **Esboço:** um item só, `smith_sketch` (classe `smith_sketch` na forja e no `oldstories_items.json`), com o
    componente `oldstories:sketch` = `{type: alloy|recipe, id}`. Clique direito lê: sem o ofício de ferreiro, "Só um
    ferreiro entende este esboço"; já sabendo, "Você já sabe isto" e fica; abaixo do nível, "Você ainda não entende
    este esboço (ferraria 15)" e fica; senão ensina, some um e toca a página virando.
  - **Cliente:** `SyncSmithKnowledgePayload` (protocolo 18) leva todas as receitas e ligas com nível, nome e se o
    jogador sabe; vai ao entrar, a cada /reload e quando aprende ou esquece. A dica do esboço lê dali: "Esboço: liga
    de Aço · ferraria 15" e, se já sabe, "Você já sabe isto". Os ingredientes não aparecem antes de ler (o caderno
    da O8-5 mostra o que se sabe).
  - **Loja do ferreiro:** `shop/ferreiro.json` (esboço de aço a 80 moedas; compra tudo pelo preço base), `loja:
    ferreiro` e a opção "Vende esboços?" no YAML dele. As falas de aluguel da O7, antes escritas à mão no
    `dialogue/ferreiro.json` (e apagadas por `historia compilar --instalar`), passaram para o YAML: o compilador
    aprendeu `alugando <npc>`, `penhor <npc>`, `aluga forja`, `prorroga forja` e `resgata penhor`
    (HISTORIA_MODELO 3.2 e 3.3), e o JSON compilado saiu igual ao feito à mão.
  - **Drop:** o capitão saqueador (`bandit_captain`) solta o esboço de aço com 10%. O `drops` dos mobs passou a
    aceitar item com componentes (`{"id": ..., "components": {...}}`), como as lojas.
  - **GM:** `/oldstories smithing list [jogador]`, `learn|forget <recipe|alloy> <id> [jogador]` e
    `sketch <recipe|alloy> <id>` (dá o esboço).
  - Roteiro de teste: ferraria 14. Cadinho com 3 `raw_iron` + 1 carvão agachado, fogo branco: o HUD diz "Você não
    conhece essa liga (Aço)". `/oldstories smithing sketch alloy oldstories:steel`: a dica mostra "Esboço: liga de
    Aço · ferraria 15". Clique direito: "Você ainda não entende este esboço (ferraria 15)", o esboço fica. Ferraria
    15, clique direito: aprende, o esboço some; o cadinho agora funde. Segundo esboço: a dica diz "Você já sabe
    isto" e o clique não o gasta. `/oldstories smithing list` mostra `oldstories:steel`; morrer e conferir de novo;
    sair e entrar e ver a dica. `forget alloy oldstories:steel` e o cadinho volta a recusar. No ferreiro, "Vende
    esboços?" abre a loja com o esboço de aço; conferir que "Quero alugar a forja" continua no diálogo. Matar
    capitães saqueadores (`/oldstories spawn oldstories:bandit_captain`) até cair um esboço. Sem o ofício de
    ferreiro, ler avisa e não gasta.
- 2026-12-07: **O8-5, o caderno no diário, escrito; Java sem compilar, aguarda o teste no jogo.**
  - Na aba **Ofícios**, debaixo do ofício de ferreiro: **Receitas** (as conhecidas, com o nível de cada uma) e o
    **Caderno de ligas** (as ligas aprendidas, com o nível e os ingredientes: "3 Ferro, 1 Carvão"). Só entra o que se
    sabe (`known` no JSON ou lido no esboço); o que pede nível acima do atual aparece apagado. Sem nenhuma liga:
    "Nenhuma liga ainda. Esboços se compram com ferreiros ou se acham pelo mundo."
  - O pacote do que o jogador sabe passou a levar o id do ofício (`forge_workshop/default.json`, `profession`), para o
    diário saber debaixo de qual ofício pôr o caderno (protocolo 19).
  - Roteiro de teste: com ferraria, abrir o diário (aba Ofícios): Receitas mostra a espada curta; o caderno diz que
    não há ligas. Ler o esboço de aço no 15 (ou `/oldstories smithing learn alloy oldstories:steel`): o caderno mostra
    "Aço  nível 15" e "3 Ferro, 1 Carvão" logo abaixo (com o diário aberto, um `learn` pelo console já aparece). Baixar para
    ferraria 10: a linha fica apagada. `forget`: some. Sem ofício de ferreiro o caderno não aparece.
- 2026-12-07: **O8-6 (arte pela `/forja-item`) feita; aguarda o teste no jogo.**
  - **Lingote de aço** ("Barra de revenido", `fichas/item_steel_ingot.md`) aprovado e instalado: lingote de molde,
    aço frio, fio polido e revenido na ponta. Na mão e no chão usa o ícone; o 3D (2 px, trapézio) só nos apoios.
  - **Lingote de ferro do mod** (`oldstories:iron_ingot`, "Ferro de molde", `fichas/item_iron_ingot.md`), pedido do
    usuário: o do jogo destoava ao lado do aço. Mesmo molde, ferro fosco com carepa. Substitui o `minecraft:iron_ingot`
    no material ferro (`ingot` e `items`), nas tags `anvil_workable`, `hearth_nestable` e `smith_lying_3d` (3D
    próprio), no preço base (8) e no drop do capitão saqueador; `smith_bar_stand_in` ficou vazia. O minério continua o
    `minecraft:raw_iron`. Lingotes de ferro do jogo que já estão em mundos salvos deixam de servir à forja.
  - Roteiro de teste: `/give @s oldstories:iron_ingot` e `oldstories:steel_ingot` lado a lado no inventário, na mão e
    no chão; fundir 2 `raw_iron` e despejar: sai o lingote de ferro do mod; ele no ninho, na bigorna e na tenaz (3D
    deitado); liga do aço com 3 lingotes do mod + 1 carvão; o lingote do jogo agora é recusado pela bigorna e pelo ninho.
  - **Espada curta de aço** ("Gládio revenido", `fichas/item_steel_short_sword.md`) aprovada e instalada: a forma do
    Gládio, lâmina de aço frio com fio polido e, no lugar da carepa, uma faixa de revenido (azul junto da guarda,
    bronze, palha) com a marca do ferreiro em talho escuro. Teste: `/give` dela e da `short_sword`, slot lado a lado,
    1ª e 3ª pessoa, chão, moldura.
  - **Lingoteira fria** (`fichas/item_ingot_mold.md`, seção O8-6) aprovada e instalada: o lingote `cold` é o dos
    itens. Ferro: cinza fosco, mancha de carepa de través no topo, quina da frente gasta. Aço: cinza-azulado, fio polido
    na quina da frente e o revenido como mancha de calor (palha, bronze, azul fraco, sem púrpura) só numa ponta; a 1ª
    versão em quatro faixas chapadas lia como arco-íris e foi recusada. No `red` do aço a pele escura se fecha menos.
    Teste: `/setblock ~ ~ ~ oldstories:ingot_mold[metal=iron,cast=cold]` e `metal=steel` lado a lado (e `cast=red`),
    de perto e de cima; tirar o lingote e comparar com o item na mão.
  - **Peça em obra:** as variantes de trinca já tinham saído na O8-1 (forja e mod conferidos). O que faltava era o aço:
    **peça em obra de aço** (`fichas/item_workpiece_steel.md`) aprovada e instalada, os 4 estágios com a mesma forma,
    pintura do aço (carepa rala cinza-azulada nos crus, fio polido na lâmina, sem revenido). A propriedade
    `oldstories:stage` vale estágio + 4 quando o metal é `oldstories:steel` (`OldStoriesClient`, sem compilar).
    Teste: forjar aço e deixar esfriar em cada estágio; comparar no inventário, na moldura, no ninho e na bigorna com
    uma peça de ferro no mesmo estágio (a de ferro não muda).
  - **O8-6 completa** (arte do aço), aguarda o teste no jogo.

## 19. Revisão O5b (decidida em 2026-11-29, depois do primeiro teste no jogo)

O primeiro teste mostrou um ciclo realista demais: muitas etapas, estado escondido, peças que não mudam nada e
escolhas sem explicação. Decisões do usuário (desde 2026-12-05 já escritas nas seções 0 a 15):

- **Pureza sai do jogo inteiro.** A mineração (nível, DES, SOR) decide a **quantidade**: de nada a vários minérios,
  com fragmento na falha. Sem escória para raspar (o raspador sai do ciclo), sem queima de pureza na bigorna, sem
  pureza na sucata. A qualidade da peça vem só da técnica (bigorna, têmpera, fio) e o material pesa pelo tier.
- **Guarda e cabo saem como itens.** A bancada de montagem fica: ela pede a peça forjada mais **materiais genéricos**
  da receita (ex.: espada longa = lâmina + couro + madeira; empunhadura de ferro = lâmina + lingote). Abstração: a
  receita lista materiais comuns, nunca peças específicas de cada arma.
- **Óleo e salmoura viram progressão, não trade-off.** No começo só água. Peças de nível alto (receita ou material)
  passam a exigir óleo e depois salmoura. O barril diz o que cada meio serve.
- **Forja mais curta:** menos passadas na bigorna (umas 3). **Fole forte:** 3 a 4 bombeadas cheias levam ao branco,
  e bombear afobado rende pouco (sem o abuso do sopro curto com mínimo). **O braseiro esfria mais devagar.**
- **Rebolo legível:** o clique começa e a amolação dura alguns segundos, com barra de tempo; nada instantâneo.
- **HUD com o próximo passo** da peça; **tenaz automática** no modo oficina; **modelos 3D** das peças no braseiro, na
  bigorna e na bancada; **um cadinho por bloco de braseiro** (fileira de 3 = 3 cadinhos); **alcance da oficina 8**.
- **Idioma padronizado:** nada de nome em português vindo dos JSONs; tudo por chave de tradução.
- **Receitas por família de forma** (lâmina, cabeça, placa...), para escalar a armas e armaduras sem arte nova por arma.
- Pré-requisito descoberto: **atributos de equipamento e a ficha do item** (dano físico e mágico, propriedades, slots
  de pedra rúnica, tooltip próprio do mod). É spec própria do mod, antes da O6.

O desenho em etapas está na seção 20; o que foi feito, na seção 18.

## 20. A O5b em etapas (aprovada em 2026-11-29; O5b-1 a O5b-5 e O6 escritas, ver seção 18)

A revisão da seção 19 em etapas, depois da spec de equipamento (docs/EQUIPAMENTO.md, E1 e E2 escritas em
2026-11-29). A ferraria agora escreve nos números de equipamento: a peça forjada sai com `equipment_state`
(qualidade pela técnica) e a ficha do item mostra tudo.

| Etapa | O quê |
|---|---|
| **O5b-1** | **Atrito fora:** fole forte (3 a 4 bombeadas cheias até o branco; calor pelo quadrado da abertura, sem o mínimo do sopro curto); braseiro esfria mais devagar; alcance da oficina 8; um cadinho por bloco de braseiro; rebolo que começa no clique e dura alguns segundos com barra de tempo; idioma por chave (nomes de receita e de metal fora dos JSONs). |
| **O5b-2** | **Pureza sai:** mineração rende quantidade (nível, DES, SOR; fragmento na falha); cadinho sem escória (raspador sai do ciclo); bigorna sem queima de pureza; sucata sem pureza. Limpar componente, dica e dados. |
| **O5b-3** | **Bancada com materiais genéricos:** guarda e cabo saem como itens; a receita pede a lâmina e materiais comuns (couro, madeira; lingote para empunhadura de ferro). Receitas por família de forma (lâmina, cabeça, placa). |
| **O5b-4** | **Forja mais curta e legível:** 3 passadas; HUD da oficina com o próximo passo; tenaz automática no modo oficina; têmpera só com água até as peças de nível alto (óleo e salmoura como progressão, com o barril dizendo para que serve). |
| **O5b-5** | **3D no braseiro, na bigorna e na bancada:** modelos da forja de blocos para o cadinho (estados), o lingote e a peça em obra (estágios e trincas), pela skill. |
| **O6** | **Qualidade:** a nota da técnica vira a qualidade do `equipment_state` (comum, bem feita, excelente, obra-prima) e um ajuste nos números; afixos depois. |

Ordem sugerida: O5b-1 e O5b-2 primeiro (o que mais incomodou no teste), depois O5b-3 e O5b-4, a arte (O5b-5) e a O6.

## 21. Para depois: tiers, balanceamento e tipos de item (anotado em 2026-11-29)

Depois do primeiro teste da O5b o usuário decidiu seguir a ordem da seção 16 (a O7, aluguel, foi escrita em 2026-11-30) e deixar
para uma rodada própria, mais à frente, o que segue. Nada disto tem etapa marcada ainda; quando chegar a hora, vira
uma spec curta aprovada antes do código, como a O5b.

- **Tiers.** Depois da O8 existem dois materiais (`smith_material/iron.json` tier 1 e `steel.json` tier 2) e uma
  receita (`smith_recipe/short_sword.json`). Falta: a escada de materiais acima do aço (de onde vem cada um:
  mineração, liga, drop de boss; o tier do Véu é o candidato ao 3, seção 17), sempre com a regra de **uma coisa nova
  por tier** (seção 0), o nível de ferraria de cada tier, a janela de trabalho e o calor de cada um, o
  meio de têmpera exigido (água, óleo, salmoura), e o tier da ferramenta (martelo e tenaz, ver seção 17).
- **Balanceamento.** Os números da qualidade (degraus 60/80/93% e multiplicadores ×1,08/×1,16/×1,25 nos números,
  ×1,15/×1,3/×1,5 na durabilidade, em `forge_workshop/default.json`) foram chutados para o piloto. Rever junto com o
  combate de verdade: quanto uma obra-prima tier 1 encosta numa comum tier 2 (seção 5), o peso da técnica contra o
  tier, a curva de XP do ferreiro, custo em carvão e minério por peça, preço de venda e de compra no NPC. A ideia de
  **piso e teto por arma** (seção 17) é a candidata para trocar os multiplicadores iguais para tudo.
- **Tipos de item.** Hoje só a espada curta (de ferro e, com a O8, de aço). Falta escolher a lista de armas e peças forjáveis
  (espada longa, machado, maça, lança, adaga, escudo, peças de armadura, ferramentas) e, para cada uma: a família de
  forma (lâmina, cabeça, placa, seção 19), os materiais genéricos da bancada, o `equipment/<item>.json` com os números
  base e a arte 3D (k=2, comparada com o cajado e a `guild_sword`). A espada curta placeholder ainda precisa ser
  refeita pela skill inteira (O3).
- **O que a O6 deixou para depois:** Golpe de Mestre, afixos e marca do ferreiro (seção 9); a cor do calor no 3D
  das peças (hoje só a luz cheia).

## 22. Lacunas para fechar a ferraria (anotado em 2026-11-30)

Checklist do que falta para a ferraria ficar pronta. Marcar `[x]` quando a etapa fechar com teste no jogo e commit.
Origem de cada item entre parênteses.

### 22.1 Etapas da seção 16

- [ ] **O8, revisão de 2026-12-05** (seção 23): tensão sai; aço como tier 2 por liga de receita fixa, caderno de
      ligas no diário, esboços (loja do ferreiro e drop de saqueador), nível 15; arte do aço; ferro velado fora da
      forja. Fecha com a espada curta de aço (seção 5.2, 12).
- [ ] **O9, depois da venda**: reparo só com ferreiro (depende do E3 de `docs/EQUIPAMENTO.md`), afinação pelo autor
      (uma vez, um degrau) e encomendas no quadro da Guilda. Depende da marca do ferreiro (22.2) (seção 11).
- [ ] **O10, aprendiz**: encomenda de graça para quem começa sem dinheiro, com o ferreiro comentando o que a pessoa
      faz (seção 10.5).

### 22.2 Pendências da O6 (contam para "pronta")

- [ ] **Golpe de Mestre**: faísca dourada por golpe (SOR), janela de ~0,5 s que cresce com DES. Sem ele o Lendário
      não existe, porque o topo hoje é a obra-prima (seção 9.2).
- [ ] **Afixos forjados**: tabela `forged_affix`, número de afixos pela qualidade e força pelo Golpe de Mestre.
      A família não vem mais do meio de têmpera (virou progressão): decidir de onde vem (seção 9.3).
- [ ] **Marca do ferreiro completa**: "Forjada por X" já aparece na dica. Falta a marca que não sai com reparo e
      serve à afinação (seção 9.4).

### 22.3 Lacunas sem etapa marcada

- [ ] **Tiers, balanceamento e tipos de item** (seção 21): escada de materiais acima do aço, números de
      qualidade (chutados no piloto) e lista de armas e peças forjáveis. Pede spec curta aprovada antes do código.
- [ ] **Animações próprias do jogador**: martelar, bombear, mergulhar e pedalar, em primeira e terceira pessoa. Hoje
      é o balanço de braço vanilla (seção 3.3, 8.3).
- [ ] **Drusa inteira no rebolo**: hoje só o fragmento vira pó, e o pó fica sem uso até o tier do Véu. Decidir
      junto com esse tier (seção 8.5, 17).
- [ ] **Martelo e tenaz de nível**: tier na ferramenta, antes do primeiro material acima do aço (seção 17).
- [ ] **Opcionais da oficina**: suporte de ferramentas e carvoeira (seção 3.1).
- [ ] **Cor do calor no 3D** das peças (hoje só a luz cheia) (seção 18, O5b-5; seção 21).

### 22.4 Em aberto (seção 17)

- [ ] Penhor que vence (quanto tempo real antes do NPC vender).
- [ ] Piso e teto por arma, no lugar de multiplicadores iguais para tudo.
- [ ] Trocar de profissão (custo e XP guardado).
- [ ] Coleta básica sem profissão (lasca de rendimento baixo, se ninguém ficar travado).
- [ ] Linha de fratura no minério.
- [ ] O tier do Véu (o antigo ferro velado): peso de história e regra própria.

### 22.5 Fora desta pasta

- [ ] Vitrine: o ferreiro ainda está provisoriamente na taverna até a ferraria entrar na vitrine (seção 18, O1).
      A ferraria v1 da vitrine foi avaliada em 6-7 (memória `feedback-building-silhouette`); reavaliar antes de
      fechar.

## 23. Revisão O8 (decidida em 2026-12-05)

A O8 original (liga com faixa de proporção, ferro velado quebradiço fora dela, caderno de ligas por descoberta)
empilhava estado escondido em cima da tensão. Era o mesmo problema que a O5b tirou: cara de simulador, não de
profissão de RPG. Decisões do usuário, já escritas nas seções 0 a 15:

- **Tensão sai do jogo inteiro.** Sem trincas, sem racha em sucata, sem recozimento no ninho, sem trinca na
  salmoura, sem desconto na nota. Errar só baixa a nota da execução (seção 7, 8.2, 9.1).
- **O tier 2 é básico: aço**, liga de ferro + carvão (seção 5.1). O ferro velado sai do piloto; a arte fica guardada
  para o tier do Véu (seção 17).
- **Liga é receita fixa**, nunca dosagem. O cadinho só aceita o que a receita pede; sem a receita ou sem o nível, não
  funde e o HUD diz por quê. Nada se perde (seção 5.2, 14).
- **O esboço é o sistema de conhecimento**: um item só ensina receita de arma ou liga, pede o nível para ler e vem da
  loja do ferreiro ou de drop. O caderno de ligas é a lista do que se aprendeu, não descoberta (seção 4.2, 12).
- **Uma coisa nova por tier**: no aço, é a têmpera em óleo. O resto é só número do mini-jogo (seção 0, 5.1).

### 23.1 A O8 em etapas (O8-1 a O8-5 escritas de 2026-12-05 a 07, ver seção 18)

| Etapa | O quê |
|---|---|
| **O8-1** | **Tensão sai.** Peça em obra sem `tension` e sem `cracks` (o codec lê e descarta o campo dos itens antigos); bigorna sem tensão, sem trincas e sem racha; ninho sem recozimento; salmoura sem trinca; nota sem `tension_penalty`; arma forjada e penhor sem tensão; a dica sem a linha das trincas; o modelo da peça em obra só pelo estágio (os 8 modelos `_crack` e `_split` saem, na forja e no mod). Limpar `smith_material` (`crack_from`, `anneal_per_second`), `smith_recipe` (`tension`), `quench_medium/brine` (`crack_*`), `forge_workshop` (`tension_penalty`, sons `crack` e `creak`) e o idioma. |
| **O8-2** | **Aço como material, ferro velado fora da forja.** `smith_material/steel.json` (tier 2, óleo, janela um pouco mais estreita, esfria mais rápido por golpe), item `steel_ingot`, `equipment/steel_short_sword.json` (tier 2), a receita da espada curta com o resultado do aço, a lingoteira com o metal `steel`, as tags (`anvil_workable`, `hearth_nestable`, `smith_lying_3d`). Sai `smith_material/veiled_iron.json` e o resultado velado da receita; os itens de ferro velado continuam registrados (arte guardada, só por `/give`). `profession/smithing.json`: nível 15 = "Aço (liga de ferro e carvão)". A descrição do pó de drusa deixa de falar em ferro velado. |
| **O8-3** | **Liga.** `smith_alloy/` (ingredientes exatos, nível, metal que sai) com carregador (o envio ao cliente ficou para a O8-5); o cadinho guarda a mistura (o que entrou e quanto); carvão **agachado** entra no cadinho; recusa o excesso; funde só com a receita conhecida e o nível; o HUD de próximo passo diz o que falta ou por que não funde. |
| **O8-4** | **Esboços e o que o jogador sabe.** Anexo do jogador com receitas e ligas aprendidas (sincronizado), lido pela bigorna (receitas além das `known`) e pelo cadinho (ligas); componente `oldstories:sketch` no `smith_sketch` (tipo e id), ler com clique direito (nível, já sabe, consome); dica "Esboço: Aço · ferraria 15". Loja do ferreiro (`shop/ferreiro.json`, `loja:` no YAML dele) com o esboço de aço; o esboço raro no loot de um saqueador. GM: `/oldstories smithing learn|forget <id>`. |
| **O8-5** | **Caderno no diário.** A aba Ofícios lista as receitas conhecidas e o caderno de ligas (nome, ingredientes, nível). |
| **O8-6** | **Arte do aço** (pela `/forja-item`, com aprovação): lingote de aço (`held3d`, como o velado, deitado no ninho e na bigorna), espada curta de aço (mesma forma do Gládio, k=2, aço mais claro e frio que o ferro), lingoteira com o aço nos pontos de esfriamento, e a peça em obra sem as variantes de trinca. |

Fecha quando: comprar o esboço de aço do ferreiro, tentar ler abaixo do 15 (recusa), ler no 15, ver no caderno,
fundir ferro + carvão no cadinho, forjar, temperar em óleo e montar a espada curta de aço; e uma espada de ferro feita
com erros de propósito sai pior, sem trincar.
