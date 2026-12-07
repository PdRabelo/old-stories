# Campina fantástica: o relevo como lore

> Proposta de 2026-12-07, para revisar. Substitui o relevo e a posição dos pontos de
> [`CAMPINA_PONTOS.md`](CAMPINA_PONTOS.md) (as regras de densidade, side quests e exploração continuam valendo) e
> resolve as inconsistências de [`ATO_1.md`](ATO_1.md) com folga para mudar a história. O mapa pintado está em
> [`mapas/campina_fantastica.html`](mapas/campina_fantastica.html) (artifact: https://claude.ai/artifact/ApMRE3P3BKXvcYwZtFareK); os números abaixo são os marcadores dele. As
> coordenadas são em blocos, (0,0) no canto noroeste da Campina, x para leste e y para o sul, em 2560 × 2048. Nomes
> provisórios. Não é o mapa do jogo: é o desenho para decidir antes de esculpir.

## 1. A ideia em uma frase

**A Campina é o lugar onde um pedaço da capital caiu.** O impacto dobrou a terra em degraus, como as ondas de uma
pedra num lago, só que de pedra e paradas. Tudo o que é extremo no relevo vem desse dia, e tudo o que é estranho vem
da lore que já temos: os Imutáveis congelam, a Mácula desfaz, o Véu é fino onde a capital esteve.

O problema do mapa anterior era que o fantástico ficava na borda leste e fora da tela. Aqui ele mora no chão que o
jogador pisa desde o primeiro minuto, e cresce para leste junto com o perigo.

## 2. Os motores (de onde sai cada coisa estranha)

| Motor | O que faz na paisagem | Estética | Quem sabe o que é no Ato 1 |
|---|---|---|---|
| **A queda** | O Dente, a Torre afogada, os andares, o Gigante | Pedra imperial, escala impossível | Todos veem; ninguém sabe que veio do céu |
| **Imutáveis** (congelar) | A Onda parada, a Cachoeira parada, o Raio parado, o Campo dourado | Luz, cristal, silêncio | "Milagre da Santa" (a Igreja reivindica) |
| **Mácula** (desfazer) | A terra esquecida, o Lago negro, o rio escuro no leste | Forma que some, cinza, silêncio abafado | "Peste da terra" |
| **O Véu fino** | Os Pairantes (pedras que esqueceram de cair), cristais rompendo o chão | Gravidade errada, brilho frio | Ninguém |

Regra de produção: **toda maravilha tem um motor.** Nada de "é bonito porque sim". Isso mantém o fantástico coerente
e faz cada uma virar pista de lore.

## 3. O relevo

### 3.1 Os andares

Três degraus concêntricos, abertos para oeste, centrados no Dente (2150, 800). As escarpas são irregulares, quebradas
e com rampas; nunca um paredão liso (regra 0: irregularidade > padrão).

| Andar | Altura (y) | Onde | Níveis | Caráter |
|---|---|---|---|---|
| **Várzea** (baixo) | 62-75 | Costa até a 1ª escarpa (~x 700) | 1-5 | Verde vivo, rio largo, campos de quadrinhos, mar |
| **1ª escarpa** | 75 → 112 (35-45 de parede) | Arco que passa pela Cidade da Chama | | Falésia de calcário claro, cachoeiras |
| **Campina do meio** | 110-125 | Entre as escarpas | 5-10 | Trigo dourado, ruínas pontuais, o Gigante |
| **2ª escarpa** | 120 → 160 (40-50) | Arco a ~950 blocos do Dente | | Pedra escura; uma única rampa oficial (a ponte do pedágio) |
| **Terras altas** | 155-170 | Entre a 2ª escarpa e a borda | 10-15 | Seco, oliva para cinza, abandono, terra esquecida |
| **A borda** | 185-195 | Anel a ~420 do Dente | | Crista de pedra quebrada, o cemitério dos nobres |
| **A Cova** | 130-140 | Dentro da borda | 13-15 | Fundo da cratera, o Lago negro, o Dente |
| **O Dente** | até ~310 | O centro | | Fura as nuvens (as nuvens do jogo ficam perto de y 192) |

**Subir o rio é subir os andares.** O gradiente de dificuldade agora se vê de qualquer ponto: o jogador olha para leste
e enxerga as paredes que ainda vai subir, e o Dente sobre tudo.

### 3.2 Fora dos andares

- **A Mesa da Abadia** (1000, 380), raio ~190: um platô isolado de topo plano a y ~215, com paredes verticais de 100
  blocos. A face sul é toda **socalcos** (terraços de 10-12 blocos de altura cada, com moinhos de vento). O topo tem a
  abadia e o Campo dourado.
- **O Gigante caído** (1060,1360) → (1520,1600): um construto imperial de ~500 blocos deitado no meio, encostado na
  2ª escarpa. O corpo é uma serra de 40-60 blocos, coberta de grama e mato. A mão (1230,1220) fica aberta no meio do
  trigo, com os dedos como rochedos. A vila mineira cava dentro das costelas.
- **As agulhas:** os Dedos (sea stacks de 60-70 blocos no mar do noroeste, com um arco marinho), a Agulha do eremita
  (80 blocos, ermida no topo) e o Ninho do corvo (pilar de 50 blocos).
- **A costa:** alta e recortada no norte (colinas que terminam em falésia de 25-35 blocos, os Dedos no mar) e praia baixa ao sul da foz.
- **O Morro do Raio** (1100,1720): uma colina de 45 blocos com o raio parado no topo.

### 3.3 Água

- **O rio** vem do leste (do Pântano), atravessa a Cova (vira o **Lago negro**, tingido pela Mácula), sai pela
  **Garganta** (um cânion de 50 blocos cortado na borda), cai a **Queda alta** na 2ª escarpa (sob a ponte do pedágio),
  cruza o meio, despenca na **Queda da Chama** no meio da cidade e se espalha pela várzea até a foz.
- **Afluente do Círculo:** nasce no Bosque do Círculo e desce até o vau.
- **Córrego da Mesa:** cai da Mesa pela **Cachoeira parada** e se junta ao rio no meio.
- **Lagos:** o Lago negro (na Cova), o lago da Torre afogada (cratera pequena no meio) e a Lagoa dos sapos (brejo da
  várzea).
- **O rio escurece para leste:** limpo na várzea, turvo no meio, negro nas terras altas. É a pista visual mais simples
  de que a Mácula desce com a água.

## 4. As maravilhas

São os marcos vistos de longe (tipo **M** no mapa). Cada uma tem um motor e uma pergunta que o jogador leva consigo.

| # | Maravilha | Onde | Motor | O que é | A pergunta |
|---|---|---|---|---|---|
| — | **O Dente** | (2150, 800) | Queda | Um pedaço da capital fincado de bico na Cova, inclinado ~25°, de y 135 até ~310. Torres de lado, pontes penduradas no vazio, um domo rachado. O castelo da casa nobre foi construído no pé dele, e a **cripta imperial veio junto lá de cima**: é por isso que o Véu é fino aqui. | "De onde veio isso?" |
| 1 | **A Onda parada** | (150, 1080) | Imutável | Uma onda de ~60 blocos congelada no meio da quebra, de vidro azul, sobre a Aldeia da foz. Dentro dela, um navio inteiro. A Igreja diz que a Santa a parou e salvou a aldeia. | "Por que ela não cai?" |
| 2 | **Os Dedos** | (140, 540) | Queda | Agulhas de pedra no mar e um arco marinho; o farol fica na maior. | — (beleza, mirante) |
| 3 | **A Cachoeira parada** | (1190, 430) | Imutável | A queda do córrego da Mesa parada no ar, como vidro. Sem som. Dá para subir por ela. | "Por que não faz barulho?" |
| 4 | **O Campo dourado** | (1060, 300) | Imutável | No topo da Mesa, um trigal que nunca morre e cujas sementes nunca germinam (a "colheita eterna" do GDD). Os monges vendem o trigo santo, que não apodrece. Substitui o Jardim que não murcha. | "Por que nada mais cresce em volta?" |
| 5 | **O Raio parado** | (1100, 1720) | Imutável | Um raio preso no meio da descida, coluna de luz do céu até o topo do morro. À noite ilumina o sul inteiro; os pastores se guiam por ele. | "O que ele atingiu?" |
| 6 | **A Torre afogada** | (1020, 1130) | Queda | Um pedaço menor da capital caiu aqui, abriu uma cratera que virou lago e deixou uma torre imperial inclinada saindo da água. Mergulhar nela dá as primeiras inscrições. | "Tem mais destes?" |
| 7 | **O Gigante caído** | (1060-1520, 1360-1600) | Queda | Um construto imperial que caiu junto. A vila mineira tira dele o metal imperial. A mina que foi fundo demais chegou ao coração, e ele ainda bate. | "Ele está morto?" |
| 8 | **A terra esquecida** | manchas de (1480, 720) até a Cova | Mácula | Lugares onde o chão esqueceu a própria forma: liso, cinza, árvores que viraram silhueta, som abafado. As manchas crescem ao longo do rio e são maiores perto do Dente. | "Isso está crescendo?" |
| 9 | **Os Pairantes** | anel em volta do Dente | Véu fino | Rochas e pedaços de muralha parados no ar, a 10-60 blocos do chão. Dá para pular de uma para outra. | "Por que não caem?" |
| 10 | **A ilha à deriva** | céu do nordeste | Queda | A ilha desenhada no céu (ATO_1 §9). Agora tem rima com o chão: o jogador vê o Dente e a ilha e liga as duas coisas sozinho. | "É igual ao Dente?" |

## 5. Lugares grandes

| Lugar | Onde | O que muda com o relevo novo |
|---|---|---|
| **Vila do vau** | (520, 1170), várzea | O vau é a última travessia rasa antes do mar. Da vila se vê a Queda da Chama ao longe e, atrás, as paredes até o Dente. |
| **Aldeia da foz** | (240, 1200) | Vive **embaixo da Onda parada**. Pescam na sombra de vidro; ninguém entra no mar sob ela. |
| **Cidade da Chama** | (710, 900), na 1ª escarpa | **Dividida pela parede e pela cachoeira.** A Cidade alta, no topo, tem a catedral, as casas nobres e a Inquisição. A Cidade baixa, no pé, tem o mercado, o porto do rio e a Guilda. Ligam-se por escadarias e um elevador de carga ao lado da queda. A diferença social vira relevo. |
| **Solar da casa nobre** | (730, 640) | Na beira da 1ª escarpa, ao norte da cidade, olhando a várzea de cima. |
| **Socalcos** | (1020, 600) | A face sul da Mesa em terraços, moinhos de vento em cada degrau. A festa da colheita acontece aqui. |
| **Abadia do planalto** | (960, 330), no topo da Mesa | Só se sobe pela escadaria dos peregrinos (um rasgo na parede da Mesa). Guarda o Campo dourado. |
| **Encruzilhada** | (640, 1450), várzea sul | O cruzamento da costa (Arquipélago) com a estrada do sul (Deserto). A cartógrafa. |
| **Ponte do pedágio** e **Pouso da ponte** | (1200, 830) e (1160, 900) | A ponte fica **no alto da Queda alta**, e a estrada sobe a 2ª escarpa por ela. É a única rampa oficial para as terras altas, e por isso a casa nobre cobra. As outras saídas (a trilha das cabras, o caminho dos contrabandistas pela Garganta) são as opções da side quest. |
| **Vila mineira** | (1330, 1430) | Dentro das costelas do Gigante. Ferreiro e mineiro; o metal imperial é o gancho da ferraria. |
| **Bosque do Círculo** | (380, 280) | A primeira árvore colossal (~150 blocos), que já é a beira das Florestas colossais. A nascente do afluente. |
| **Desertores** | (1720, 1160) | Abrigados sob a borda, no sul das terras altas, de onde veem o castelo sem chegar perto. |
| **Aldeia vazia** | (1560, 640) | Na beira da primeira mancha de terra esquecida. Os diários contam a noite em que a mancha chegou. |
| **Granja queimada** | (1700, 1050) | Queimaram a granja para a mancha não passar. Não adiantou. |
| **Vila do moinho parado** | (1600, 900) | Covil maior dos saqueadores, com o Capitão. O moinho d'água parou porque o rio ali já corre negro. |
| **O Dente e o castelo** | (2150, 800) | O fechamento do ato. Desce-se da borda para a Cova pela estrada antiga, que passa à beira do Lago negro. |

## 6. Marcadores

Tipos: **M** maravilha (seção 4) · **Q** side quest · **E** exploração (formação, ruína, mirante) · **C** covil ou
caverna. Os números 1-10 são as maravilhas; os outros seguem por andar.

### 6.1 Várzea (níveis 1 a 5)

| # | Ponto | Tipo | Onde | Gancho |
|---|---|---|---|---|
| 11 | Farol dos Dedos | Q | (175, 470) | A faroleira vê luzes no mar: contrabandistas de cristais usam o farol. |
| 12 | Naufrágio na Onda | E | (115, 1100) | O navio preso no vidro. Só se chega por fora, de barco, na maré baixa. |
| 13 | Gruta da maré | C | (250, 1380) | Abre só na maré baixa; esconderijo dos contrabandistas do farol. |
| 14 | Sítio do pastor | Q | (400, 950) | As ovelhas somem. Uma volta, e "não tem cheiro". |
| 15 | Cabana da apicultora | Q | (360, 1300) | Vespões atacam as colmeias de uma viúva. |
| 16 | Sítio do lavrador | Q | (600, 1030) | As crianças juram que o espantalho se mexe. Ele se mexe mesmo. |
| 17 | Torre caída | Q | (480, 600) | Uma criança foi tocar a porta de uma ruína, pelo desafio das outras, e não voltou. |
| 18 | Cabana do lenhador | Q | (300, 400) | Na beira das árvores colossais, uma árvore que sangra seiva vermelha. |
| 19 | Menires do norte | E | (560, 220) | Círculo de pedras na falésia sobre o mar; mirante. |
| 20 | Lagoa dos sapos | Q | (450, 1450) | A herbalista precisa de ovas do sapo-boi. |
| 21 | Agulha do eremita | Q | (620, 1580) | No topo de uma agulha de 80 blocos, um eremita que esqueceu o próprio nome: um tocado antigo. |

### 6.2 Campina do meio (níveis 5 a 10)

| # | Ponto | Tipo | Onde | Gancho |
|---|---|---|---|---|
| 22 | Pomar velho | Q | (880, 1010) | Um corvo ladrão levou o anel de noivado; o ninho é no Ninho do corvo. |
| 23 | Ninho do corvo | E | (850, 1300) | Pilar de pedra de 50 blocos; subir dá a recompensa. |
| 24 | Pedreira dos saqueadores | C | (950, 1560) | Cavada na face da 1ª escarpa; covil dos saqueadores da estrada (contratos). |
| 25 | Ponte de pedra imperial | E | (960, 870) | Uma ponte do Império ainda de pé sobre o rio, com inscrições. |
| 26 | Arco de pedra | E | (800, 420) | Arco natural ao pé da Mesa; mirante para a várzea e o mar. |
| 27 | Sítio das cabras | Q | (870, 250) | A pastora da Mesa e o bode que fugiu pela trilha das cabras (a passagem escondida da 2ª escarpa). |
| 28 | Torre de vigia | E | (1330, 300) | Ruína de vigia da casa nobre na crista da 2ª escarpa. |
| 29 | Fogueira da Inquisição | Q | (840, 1160) | Uma mulher acusada de carregar a Mácula espera o julgamento na beira da estrada. |
| 30 | Mão do Gigante | E | (1230, 1220) | Os dedos de pedra no meio do trigo; os lavradores aram em volta. Mirante. |
| 31 | O coração | C | (1290, 1470) | O fundo da mina da vila: a câmara onde o coração do Gigante ainda bate. |

### 6.3 Terras altas e a Cova (níveis 10 a 15)

| # | Ponto | Tipo | Onde | Gancho |
|---|---|---|---|---|
| 32 | Sítio do cão | Q | (1400, 1000) | A família fugiu; o cachorro ficou guardando a casa. |
| 33 | Acampamento de refugiados | Q | (1370, 1150) | Gente que fugiu do leste; abrigar quem pode estar doente? |
| 34 | A primeira mancha | E | (1480, 720) | Onde a terra esquecida começou. O pastor do #14 achou aqui a ovelha que voltou. |
| 35 | Capela selada | Q | (1800, 500) | A Inquisição selou a capela e quer alguém que entre sem perguntar. |
| 36 | Cemitério dos nobres | E | (1850, 1060) | Na crista sudoeste da borda: os túmulos da casa extinta, virados para o Dente. |
| 37 | Mina velha | C | (1600, 380) | Mina abandonada nas terras altas; besouros-bigorna. |
| 38 | Garganta | E | (1780, 820) | O cânion por onde o rio sai da Cova; a ponte imperial quebrada e o caminho dos contrabandistas. |
| 39 | Covil dos lobos | C | (1560, 1380) | A alcateia corrompida e o alfa, dentro de uma mancha de terra esquecida. |
| 40 | Veio de cristal | E | (2300, 1180) | Cristais do Véu rompendo o chão na borda sudeste. |
| 41 | Posto da estrada leste | E | (2440, 1100) | Na brecha sudeste da borda, por onde a estrada segue para o Pântano: o último posto de guarda, abandonado. |
| 42 | Lago negro | E | (2150, 920) | O rio parado na Cova. Os Esquecidos bebem aqui (o rito). |

Total: 16 lugares grandes, 10 maravilhas e 32 marcadores (58). Os ~30 achados pequenos de
[`CAMPINA_PONTOS.md`](CAMPINA_PONTOS.md) §6 continuam para fechar a grade de 250 blocos.

## 7. Estradas e passagens

- **Estrada do rio** (a main quest): foz → vau → Cidade baixa → escadarias → Cidade alta → ponte imperial (#25) →
  Pouso → ponte do pedágio (sobe a 2ª escarpa) → Aldeia vazia → borda → Cova → Dente.
- **Estrada da Mesa:** Cidade alta → Solar → Socalcos → escadaria dos peregrinos → Abadia.
- **Estrada do sul:** vau → Encruzilhada → rampa sul da 1ª escarpa (perto do Morro do Raio) → vila mineira.
- **Estrada da costa:** foz → Farol → Bosque do Círculo.
- **Passagens da 2ª escarpa:** a oficial (pedágio), a trilha das cabras (norte, perigosa) e o caminho dos
  contrabandistas (Garganta, só depois de achar a gruta da maré). Três opções para a quest do pedágio, todas com
  motivo no relevo.

## 8. O continente: um milagre por região

As regiões seguem como "a definir", mas cada uma ganha agora a sua assinatura extrema, ligada a um motor. É a régua
para quando chegarmos nelas.

| Região | O milagre | Motor |
|---|---|---|
| Florestas colossais | Árvores do tamanho de morros (200+ blocos); cidades nas copas, rios que correm por dentro dos troncos caídos | Vida antiga que a Mácula ainda não tocou |
| Montanhas | Uma serra de cristal do Véu: picos translúcidos que cantam com o vento, mais densos perto da Fenda | Véu fino |
| Clãs do norte | Um mar congelado em ondas (o mar inteiro parado, não só uma onda) | Imutável em escala grande |
| Deserto de cinzas | Dunas de cinza com a capital enterrada aparecendo: torres na diagonal, domos meio cobertos | A queda |
| Pântano | Água que esquece de ser água: poças que flutuam, a lama que desfaz as pegadas na hora | Mácula |
| Arquipélago | As ilhas são pedaços caídos no mar; o porto foi construído num pátio imperial de lado | A queda |
| Império | A bolha de cristal, a Fenda, as ilhas suspensas | Tudo |

## 9. O que isso pede da técnica

- **Altura:** com o mundo de hoje (y de -64 a 320) tudo cabe: o Dente chega a ~310. Para o Dente furar ainda mais o
  céu, ou para as Florestas colossais, dá para subir o teto do mundo (tipo de dimensão próprio). Decidir antes de
  esculpir.
- **A mesa de relevo** já tem pincéis para escarpa, platô, agulha e cânion. Faltam: **anel de escarpa** (arco com
  rampas e quebras), **cratera**, **socalcos** e as **manchas de terra esquecida** (achatar + paleta cinza).
- **As maravilhas são obras, não relevo:** a Onda, a Cachoeira e o Raio são construções de blocos (vidro, gelo,
  bloco de luz) feitas pelo /lote, com som e partículas de área. O Dente é a maior obra do ato e merece fase própria.
- **Os Pairantes** são blocos parados no ar: não precisam de motor nenhum.
- **A ilha à deriva** continua sendo desenho no céu (ATO_1 §9).

## 10. Em aberto

- [ ] Aprovar a ideia central (a queda e os andares) antes de qualquer outra coisa.
- [ ] Altura do mundo: ficar em 320 ou subir.
- [ ] Quais maravilhas entram no protótipo (sugestão: o Dente, a Onda, a Queda da Chama e uma mancha de terra
      esquecida).
- [ ] Nomes de tudo.
- [ ] Atualizar ATO_1 (o Dente explica a cripta e o Véu fino; a Cidade dividida; a Igreja e a Onda).
- [ ] A main quest passo a passo sobre este mapa.
