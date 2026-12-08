# Campina: rascunho do mapa (v2)

> Proposta de 2026-12-07, para iterar. Substitui [`CAMPINA_FANTASTICA.md`](CAMPINA_FANTASTICA.md) (o mapa pintado
> foi deixado de lado). O mapa rudimentar fica em [`mapas/campina_rascunho.html`](mapas/campina_rascunho.html); os
> números abaixo são os dele. Coordenadas em blocos, (0,0) no canto noroeste, x para leste, y para o sul, em
> 2560 × 2048. Nomes provisórios.

> **2026-12-07, depois:** a Campina passou a 3072 × 3072 e o mapa foi para a Mesa, com 37 pontos novos
> (87 ao todo). As posições valendo agora são as da Mesa; o plano e a transformação estão em
> [`CAMPINA_ESCULTURA.md`](CAMPINA_ESCULTURA.md).

## 1. O que ficou e o que mudou

**Ficou:**
- **O impacto.** Um pedaço da capital imperial caiu no leste da Campina. A cratera é o fim do ato, e o terreno sobe
  até a borda em degraus de planalto.
- **Os lugares:** a vila do vau, o Solar, os Socalcos, a Abadia, a Encruzilhada, a Torre afogada e os marcadores com
  side quest.

**Mudou:**
- **A planície ganhou duas cidades grandes do mesmo reino.** O **Porto**, na foz, vai ser a ligação com o
  Arquipélago. A **Cidade da Chama**, a capital, fica no meio da planície.
- **O vau fica entre as duas.** O jogador acorda no meio da planície, com uma cidade a cada lado.
- **O Dente saiu.** No lugar dele entra **o Fragmento** (seção 4), um pedaço de cidade deitado na cratera e não uma
  torre espetada.
- **As maravilhas difíceis viraram candidatas** (seção 6), cada uma com o jeito de fazer.
- **Saíram o Gigante caído** (a vila mineira volta a cavar a escarpa), **o rio que muda de cor** (fica para o
  relevo) e **a ilha à deriva** (continua no céu, como no ATO_1).

## 2. O relevo em degraus

São quatro degraus em volta da cratera, mais altos no leste. As escarpas são tortas e quebradas, nunca um anel liso.

| Faixa | Altura (y) | Onde | Níveis | Domínio |
|---|---|---|---|---|
| **Planície** | 62-75 | Do mar até a 1ª escarpa (x ~1150) | 1-5 | Coroa, Porto e Casa do Solar |
| **1ª escarpa** | +40 | Arco a ~1000 blocos da cratera | | |
| **Planalto** | 110-125 | Entre as escarpas | 5-10 | Casa da Ponte |
| **2ª escarpa** | +40 | Arco a ~600 blocos da cratera | | |
| **Terras altas** | 150-165 | Até a borda | 10-15 | A Marca vazia |
| **Borda da cratera** | ~180 | Anel a ~400 blocos do centro (2150, 800) | | |
| **Cratera** | ~120 | Dentro da borda | 13-15 | A Marca vazia |

Fora dos degraus, a **Mesa da Abadia** é um platô isolado na planície norte. Tem paredes de pedra, a Abadia no topo e
os Socalcos na face sul.

## 3. Política

### 3.1 O continente: quem é quem

O Império cobria tudo. Os países de hoje são províncias que sobraram, cada uma com um jeito de governar.

| Nação | Onde | Quem manda | Com o Reino | Onde termina o Reino |
|---|---|---|---|---|
| **O Reino** (Campina) | Oeste, no mar | Um rei fraco, a Igreja da Chama e as casas nobres | — | — |
| **Florestas colossais** | Noroeste | O povo das árvores (conselho dos anciãos) | Fronteira fechada, até para refugiados. O Bosque do Círculo é o último pedaço aberto. | Na primeira árvore colossal (#8) |
| **Fortaleza das montanhas** | Centro-norte | Os descendentes dos mineiros (uma oligarquia das minas) | Vende ferro e cristal ao Reino; é dona dos passos | No sopé, ao norte do planalto |
| **Clãs do norte** | Além das montanhas | Clãs, sem rei | Desconfiança; mercenários | Não encosta: chega-se pelos passos |
| **Arquipélago** | Sudoeste, no mar | O Conselho de Capitães | Sócio do Porto; o contrabando de cristais passa por ele | No mar, além do Porto (#2) |
| **Deserto de cinzas** | Sul | Ninguém: caravanas, saqueadores e cidades-oásis | Rota de comércio pela Encruzilhada | Na Encruzilhada (#7), onde o capim vira cinza |
| **Pântano pútrido** | Centro-leste | Ninguém | É de onde a Mácula vem | No posto da estrada leste (#49) |
| **Ruínas do Império** | Borda leste | — | O passado | — |

### 3.2 O Reino por dentro

Há quatro forças em disputa, e cada uma tem um lugar no mapa.

1. **A Coroa** (a Cidade da Chama e o miolo da planície). O rei reina, mas quem coroa é a Igreja e quem empresta o
   dinheiro é o Porto. Ele precisa dos dois e não confia em nenhum.
2. **A Igreja da Chama** (a catedral, a Abadia e os postos da Inquisição). A capital tem o nome da Igreja, e a Santa
   mora na catedral. É o poder de verdade na cidade.
3. **O Porto** (uma carta de cidade franca). Governado pela Liga mercante, tem metade do povo vinda do Arquipélago.
   Paga tributo à Coroa e não deve nada à Igreja. O contrabando de cristais que desce o rio termina aqui.
4. **As casas nobres:**
   - A **Casa do Solar** domina a planície norte, até a Mesa. Os lavradores dos Socalcos são dela, mas a Abadia não é.
   - A **Casa da Ponte** domina o planalto e cobra o pedágio na única subida oficial da 1ª escarpa.
   - A **casa extinta** (a do castelo na cratera) guardava a fronteira leste. As terras dela viraram **a Marca vazia**:
     terras altas e cratera sem senhor, com desertores, saqueadores e a mancha que cresce.

**A pergunta política do ato** (ATO_1: "quem fica com as terras da casa extinta?"): o Solar e a Ponte disputam a
Marca, a Igreja quer a cratera selada, e o Porto financia quem abrir a estrada leste.

## 4. O Fragmento (no lugar do Dente)

- **Não é uma torre fincada.** É um **pedaço de cidade** (~300 × 200 blocos) que caiu de lado e ficou meio enterrado,
  inclinado uns 30°.
- **Uma beira entrou no chão e abriu a cratera.** A outra ficou 80-100 blocos acima do fundo.
- **Por cima:** ruas que viraram rampas, casas de lado, uma muralha que agora é parede, uma cúpula rachada.
- **O castelo da casa extinta** foi construído no fundo da cratera, à sombra do Fragmento, usando-o como muralha.
- **A cripta imperial veio junto com o pedaço que caiu.** É por isso que o Véu é fino ali.
- **A forma é provisória:** quando chegarmos à obra, eu trago croquis de 2-3 jeitos de ele estar deitado.

## 5. Pontos

Tipos:
- **G** lugar grande
- **Q** side quest
- **E** exploração (ruína, formação, mirante)
- **C** covil ou caverna
- **M?** maravilha candidata (seção 6)

### 5.1 Lugares grandes

| # | Lugar | Onde | O que é |
|---|---|---|---|
| 1 | **Vila do vau** | (520, 1120) | O início. Vila agrícola no último trecho raso do rio: moinho d'água, pasto, curtume, balsa, a curandeira e um posto da Guilda. Fica entre as duas cidades, a meio dia de cada. |
| 2 | **Porto** | (220, 1215) | A cidade da foz, a segunda maior do Reino. Tem cais, estaleiro, o bairro do Arquipélago, a casa da Liga e o mercado de peixe. Ali sai o navio para o Arquipélago (Ato 2). Por baixo, o submundo e o contrabando. |
| 3 | **Cidade da Chama** | (880, 990) | A capital, no meio da planície e dos dois lados do rio. A **catedral fica numa ilha do rio**, com pontes para os dois lados. Tem o castelo do rei, a Santa, a Inquisição, o salão da Guilda, o Colegiado, as casas nobres e a estátua do campeão. |
| 4 | **Solar da Casa do Solar** | (700, 640) | A sede da casa do norte, num morro baixo que olha a capital: intriga, casamento arranjado, criados com segredos. |
| 5 | **Abadia** | (960, 360) | No topo da Mesa. Monges, peregrinos, a biblioteca e o copista. Só se sobe pela escadaria dos peregrinos. |
| 6 | **Socalcos** | (980, 590) | A face sul da Mesa em terraços, com moinhos de vento. Lavradores da Casa do Solar; a festa da colheita. |
| 7 | **Encruzilhada** | (640, 1480) | Estalagem onde a estrada do Porto cruza a estrada do sul (Deserto). A cartógrafa. |
| 8 | **Bosque do Círculo** | (360, 260) | A primeira árvore colossal, na fronteira fechada das Florestas, e a nascente do afluente. A classe Druida. |
| 9 | **Torre afogada** | (1000, 1350) | Um pedaço menor da capital caiu aqui e abriu uma cratera, que virou lago. Uma torre imperial inclinada sai da água, e mergulhar nela dá as primeiras inscrições. É a primeira rima com a cratera grande. |
| 10 | **Ponte do pedágio e Pouso** | (1160, 900) | A torre da Casa da Ponte, no alto da cachoeira onde o rio desce a 1ª escarpa. É a única subida oficial, e por isso cobra. O Pouso é a estalagem ao pé. |
| 11 | **Vila mineira** | (1180, 1480) | No pé da 1ª escarpa, no sul. Ferreiro e mineiro. A mina entra na escarpa e foi fundo demais, para baixo do planalto. |
| 12 | **Vila do moinho parado** | (1400, 850) | No planalto, sobre o rio. Covil maior dos saqueadores, com o Capitão. O moinho parou. |
| 13 | **Aldeia vazia** | (1450, 600) | No planalto norte. Os diários contam a noite em que todos saíram. |
| 14 | **Granja queimada** | (1650, 1000) | Nas terras altas. Queimaram a granja para a mancha não passar. Não adiantou. |
| 15 | **Desertores** | (1700, 1150) | Abrigados sob a borda, de onde veem o castelo sem chegar perto. |
| 16 | **A cratera: o Fragmento e o castelo** | (2150, 800) | O fechamento do ato. Desce-se da borda pela estrada antiga. |

### 5.2 Planície (níveis 1 a 5)

| # | Ponto | Tipo | Onde | Gancho |
|---|---|---|---|---|
| 17 | Farol | Q | (135, 520) | A faroleira vê luzes no mar: contrabandistas do Porto usam o farol. |
| 18 | Os Dedos | E | (60, 640) | Rochedos no mar e um arco de pedra; mirante. |
| 19 | Gruta da maré | C | (225, 1420) | Só abre na maré baixa; o esconderijo dos contrabandistas. |
| 20 | Sítio do pastor | Q | (360, 930) | As ovelhas somem. Uma volta, e "não tem cheiro". |
| 21 | Cabana da apicultora | Q | (400, 1330) | Vespões atacam as colmeias de uma viúva. |
| 22 | Sítio do lavrador | Q | (680, 1230) | As crianças juram que o espantalho se mexe. Ele se mexe mesmo. |
| 23 | Torre caída | Q | (520, 620) | Uma criança foi tocar a porta de uma ruína e não voltou. |
| 24 | Cabana do lenhador | Q | (260, 400) | Na beira das árvores colossais, uma árvore que sangra seiva vermelha. |
| 25 | Menires | E | (520, 180) | Círculo de pedras no alto da costa norte; mirante. |
| 26 | Lagoa dos sapos | Q | (430, 1600) | A herbalista precisa de ovas do sapo-boi. |
| 27 | Agulha do eremita | Q | (800, 1720) | No topo de uma agulha de pedra, um eremita que esqueceu o próprio nome: um tocado antigo. |
| 28 | Pomar velho | Q | (820, 1250) | Um corvo levou o anel de noivado; o ninho fica num pilar de pedra ao lado. |
| 29 | Fogueira da Inquisição | Q | (720, 880) | Uma mulher acusada de carregar a Mácula espera o julgamento na beira da estrada. |
| 30 | Ponte de pedra imperial | E | (1010, 900) | Uma ponte do Império ainda de pé, com inscrições. |
| 31 | Arco de pedra | E | (760, 500) | Arco natural ao pé da Mesa; mirante para a capital. |
| 32 | Morro do Raio | M? | (1050, 1750) | Um morro alto no sul com o raio parado no topo (seção 6). |
| 33 | A Onda parada | M? | (90, 1200) | Uma onda congelada na boca do Porto, que serve de quebra-mar (seção 6). |

### 5.3 Planalto (níveis 5 a 10)

| # | Ponto | Tipo | Onde | Gancho |
|---|---|---|---|---|
| 34 | Cachoeira parada | M? | (800, 420) | O córrego da Mesa cai pela face oeste e ficou parado no ar (seção 6). Está em altura de planalto, mas na planície. |
| 35 | Campo que nunca morre | M? | (1020, 300) | No topo da Mesa, ao lado da Abadia (seção 6). |
| 36 | Sítio das cabras | Q | (1180, 420) | A pastora e o bode que fugiu pela **trilha das cabras**, a subida escondida da 1ª escarpa (uma das saídas do pedágio). |
| 37 | Torre de vigia | E | (1620, 450) | Ruína da casa extinta na crista da 2ª escarpa. |
| 38 | Pedreira dos saqueadores | C | (1300, 1300) | Cavada na face da 1ª escarpa; contratos da Guilda. |
| 39 | Sítio do cão | Q | (1420, 1000) | A família fugiu; o cachorro ficou guardando a casa. |
| 40 | Acampamento de refugiados | Q | (1380, 1180) | Gente que fugiu do leste. Abrigar quem pode estar doente? |
| 41 | Mina velha | C | (1500, 300) | Abandonada pela Fortaleza quando o veio secou; besouros-bigorna. |
| 42 | Covil dos lobos | C | (1600, 1350) | A alcateia corrompida e o alfa. |

### 5.4 Terras altas e cratera (níveis 10 a 15)

| # | Ponto | Tipo | Onde | Gancho |
|---|---|---|---|---|
| 43 | A primeira mancha | E | (1650, 620) | Terra esquecida: chão liso e cinza, árvores que viraram silhueta, som abafado. Onde a mancha começou. |
| 44 | Capela selada | Q | (1800, 480) | A Inquisição selou a capela e quer alguém que entre sem perguntar. |
| 45 | Cemitério dos nobres | E | (1850, 1060) | Na crista da borda: os túmulos da casa extinta, virados para o castelo. |
| 46 | Garganta | E | (1760, 830) | O cânion por onde o rio sai da cratera. Tem uma ponte imperial quebrada e o **caminho dos contrabandistas**, outra saída do pedágio. |
| 47 | Veio de cristal | E | (2350, 1150) | Cristais do Véu rompendo a borda. |
| 48 | Lago negro | E | (2150, 960) | O rio parado no fundo da cratera. Os Esquecidos bebem aqui (o rito). |
| 49 | Posto da estrada leste | E | (2500, 1000) | Na brecha leste da borda, por onde a estrada segue para o Pântano: o último posto de guarda, abandonado. |
| 50 | Os Pairantes | M? | (2330, 620) | Rochas paradas no ar dentro da cratera (seção 6). |

Total: 16 lugares grandes, 29 marcadores e 5 maravilhas candidatas (50). Os achados pequenos de
[`CAMPINA_PONTOS.md`](CAMPINA_PONTOS.md) §6 continuam para fechar a grade de 250 blocos.

### 5.5 Estradas

- **Estrada do rio** (a main quest): Porto → vau → capital → ponte imperial (#30) → pedágio (#10) → moinho parado →
  rampa imperial da 2ª escarpa → granja → borda → cratera.
- **Estrada do norte:** capital → Solar → Socalcos → escadaria dos peregrinos → Abadia.
- **Estrada do sul:** vau → Encruzilhada → Deserto. Da Encruzilhada, a **estrada da costa** volta ao Porto.
- **Estrada da costa norte:** Porto → Farol → Bosque.
- **Estrada da mina:** capital → Torre afogada → vila mineira.
- **Subidas da 1ª escarpa:** o pedágio (oficial), a trilha das cabras (#36, norte) e o caminho dos contrabandistas
  (pela Garganta, depois da gruta da maré). A side quest do pedágio dá as três opções.

## 6. As maravilhas: dá para fazer?

Todas dão. Nenhuma precisa de bloco se mexendo: é tudo parado, que é o mais barato que existe no Minecraft. O risco
não é técnico, é estético, e por isso cada uma passa pelo olho antes de ir ao mundo.

| # | Maravilha | Como se faz | Dificuldade | Risco |
|---|---|---|---|---|
| 35 | **Campo que nunca morre** | Um bloco novo (trigo dourado no último estágio, que não cresce nem quebra) e o chão em volta morto. Partículas de pólen dourado no ar. | Fácil | Nenhum |
| 34 | **Cachoeira parada** | Um bloco novo de "água parada": textura de água, translúcido, sem fluxo, com um brilho que corre devagar. A obra é uma coluna dele com a espuma congelada embaixo. | Fácil | Baixo |
| 33 | **Onda parada** | O mesmo bloco de água parada, esculpido pelo /lote como uma onda de ~40-60 blocos. Na borda da crista, a espuma usa *block displays* (blocos que aceitam rotação e escala) para quebrar o degrau do voxel. | Média | Ficar uma escada azul se for feita no grosso. A crista precisa da rotação. |
| 32 | **Raio parado** | Feito de blocos, um raio vira um zigue-zague de Lego, então não. O certo é um renderizador no cliente que desenha um raio fixo (a forja de efeitos já desenha raios), preso num bloco marcador no topo do morro, com luz invisível ao longo dele. | Média (é Java) | A distância de visão: precisa ser visto de longe. |
| 50 | **Pairantes** | Mistura de dois tamanhos. As **rochas grandes** são esculpidas (dá para pisar), com contorno de pedra de verdade e não de cubo, como as ilhas do céu do W7. O **entulho pequeno** são *block displays* girados em ângulos variados (não dá para pisar), com um balanço lento se quisermos. | Média | Ficar "monte de bloco voando". A rotação do entulho é o que resolve. |

*Block display* é uma entidade do próprio Minecraft (desde a 1.19.4; temos 1.21.1) que mostra um bloco com
qualquer rotação e escala, sem colisão. É o recurso para tudo o que precisa sair da grade.

## 7. Em aberto

- [ ] O desenho do mapa (posições, cidades, degraus).
- [ ] A política: as quatro forças e as fronteiras do continente.
- [ ] O Fragmento: croquis quando chegarmos à obra.
- [ ] Quais maravilhas entram, e quando.
- [ ] Nomes: o Reino, o Porto, as casas, a Liga.
- [ ] Atualizar ATO_1 e GDD §4.2 depois de aprovado.
