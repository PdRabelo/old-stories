# Bestiário

Documentação dos mobs do Old Stories: o que são, onde vivem, como lutam e o que deixam cair. Mobs
novos entram aqui pela skill `/forge` (modelo em `.claude/skills/forge/bestiario_modelo.md`). Lore é
opcional: mob que é "só um monstro" tem entrada curta. O andamento dos mobs da Campina (o que falta
fazer) está em [`CAMPINA_MOBS.md`](CAMPINA_MOBS.md).

> Vida e dano de hoje: o JSON de cada mob, com o porquê em `art/forge/lab/balanco/numeros.json` (balanço de 2026-12-25,
> [BALANCO_COMBATE.md](BALANCO_COMBATE.md)). Os números citados nas seções abaixo podem ser os de antes.

## Índice

| Mob | id | Papel | Nível | Região | Status |
|---|---|---|---|---|---|
| Lobo | `wolf` | comum | 2 | Campina (bordas de mata, pastos) | instalado em 2026-11-29, aguardando compilar e testar |
| Javali-de-barro | `mud_boar` | comum | 2 | Campina (margens de rio, lagoas e brejo) | instalado em 2026-11-29, aguardando teste no jogo |
| Sapo-boi do Brejo | `bog_toad` | comum | 2 | Campina (brejos e margens de lagoa) | instalado em 2026-11-29, aguardando teste no jogo |
| Lobo Corrompido | `corrupted_wolf` | comum | 3 | Campina (cercas, matas e passos) | refeito do zero e instalado em 2026-11-29, aguardando teste no jogo |
| Wendigo | `wendigo` | — | 9 | — | instalado (forja V3, referência de qualidade, sem entrada detalhada) |
| Sino-do-Céu | `sky_bell` | comum | 12 | Ilhas suspensas | instalado (forja V3, referência de qualidade, aguardando teste no jogo) |
| Gárgula de Torre | `tower_gargoyle` | elite | 7 | Campina (torres, portões de casas nobres, ruína colossal) | comportamento refeito em 2026-11-27, aguardando compilar e testar; referência de qualidade (2026-11-28) |
| Vigia do Sepulcro | `crypt_watcher` | mini-boss | 8 | Catacumbas do Reino central | instalado em 2026-11-29 (2 fases), aguardando compilar e testar |
| Campeão Caído | `fallen_champion` | boss | 20 | Eco do campeão (instância do fim do Ato 1) | reforma R0 a R8 instalada (3 fases, sombra, soldados, falas e barra próprias) em 2026-12-25; compila, aguardando teste no jogo |
| Soldado sem Rosto | `faceless_soldier` | lacaio de chefe | 20 | Eco do campeão (só na fase 2 dele) | instalado em 2026-12-25, aguardando teste no jogo |
| Gárgula de Beiral | `eave_gargoyle` | comum | 4 | Campina (beirais junto das torres) | instalada em 2026-11-27, aguardando compilar e testar; referência de qualidade (2026-11-28) |
| Ceifador de Restolho | `stubble_reaper` | elite | 6 | Campina (lavouras longe da vila, sítios abandonados) | instalado em 2026-12-14 (2 fases), aguardando compilar e testar |
| Bocudo do Vau | `ford_pike` | comum | 2 | Campina (rio: vau, ponte, moinho, lagoas ligadas) | instalado em 2026-12-16 (primeiro mob que nada), aguardando compilar e testar |
| Ermitão-roda | `wheel_hermit` | comum | 3 | Campina (areia do litoral oeste) | instalado em 2026-12-17 (primeiro que se enterra), aguardando teste no jogo |

Os mobs acima são anteriores à skill. Ganham entrada completa quando forem refeitos ou revisados
pelo `/forge`. As versões de teste antigas foram apagadas (o Golem de Magma saiu por inteiro).

---

## Sapo-boi do Brejo (`bog_toad`)

![Sapo-boi do Brejo](../art/forge/out/bog_toad/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 2 | Campina: brejos e margens de lagoa, sozinho ou em dupla | Bestial | instalado em 2026-11-29 (3 pelagens), aguardando teste no jogo |

**Conceito.** O sapo-boi do brejo passa o dia atolado até os olhos, e quem não repara nos juncos que se mexem pisa perto demais. Antes de brigar ele enche o papo, três vezes, cada vez maior. Quem conhece não espera a terceira.

**Em combate.** Hostil de visão curta (9 blocos): dá para contornar. *Estouro do papo* (arma a até 2,8 blocos, recarga 7 s): o papo enche em três puxadas, um círculo de 3 blocos cresce no chão e, em 1,4 s, o coaxo fere (9) e empurra forte quem ficou dentro. Depois ele murcha, achatado e ofegante. *Chicote de língua* (até 3,5 blocos): a cabeça recua, o alto da boca se abre e a língua sai reta em 0,6 s (6 de dano, arco de 30°). Ele quase não gira enquanto arma: um passo para o lado escapa.

**Drops.** Bola de slime (50%, 1 a 2), como muco do papo, até existir item próprio. XP 22.

Arquivos: ficha `art/forge/fichas/bog_toad.md`, script `art/forge/mobs/bog_toad.py`.

---

## Sino-do-Céu (`sky_bell`)

![Sino-do-Céu](../art/forge/out/sky_bell/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 12 | Ilhas suspensas (céu, endgame), em grupos de 2–4 | Feérico | instalado, aguardando teste no jogo |

**Conceito.** Campânula que perdeu a haste: o sino de uma flor virada para baixo, com um núcleo de luz dentro, um botão fechado no topo e fios de pólen que pendem soltos. Flutua à deriva; bonito, e só depois se nota que dois dos fios têm ferrão.

**Em combate.** Duas investidas, escolhidas pela distância. *Mergulho em espiral* (de 2,2 a 5,5 blocos): sobe e encolhe (as pétalas fecham, o núcleo brilha, o sino se contrai), gira e cai sobre o alvo, com impacto em 0,7 s. *Ferroada dupla* (até 2,4 blocos): recua e arma o fio direito, ferroa em 0,4 s e o esquerdo em 0,6 s. Frágil (38 de vida, 1 de defesa): um bom golpe derruba, mas quase nunca se deixa pegar parada. Voa de verdade (paira ~1,3 bloco acima do chão e mergulha sobre o alvo); anda por pulsos de sino e corre contraído, com os fios para trás.

**Drops.** Nenhum por enquanto (falta um item adequado para o Feérico). XP 30, moedas 2–5.

Arquivos: ficha `art/forge/fichas/sky_bell.md`, script `art/forge/mobs/sky_bell.py`. O brilho usa o `HaloLayer` (ver `art/forge/README.md`, `Model.halo`).

---

## Gárgula de Torre (`tower_gargoyle`)

![Gárgula de Torre](../art/forge/out/tower_gargoyle/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| elite | 7 | Campina: torres do castelo, portões de casas nobres, topo da ruína colossal; um guardião por torre, com as de Beiral nos telhados | Construto | comportamento refeito em 2026-11-27 (voo, combate, poleiro, pele de pedra), aguardando compilar e testar no jogo |

**Conceito.** A guardiã de pedra de uma torre de casa nobre, magra e agachada, de crânio largo e curto, braços longos de garras em gancho e asas de morcego de pedra que se dobram atrás do corpo. Fica imóvel no poleiro como uma estátua cinza, de pedra fria e líquen; quando alguém passa a até 16 blocos na horizontal (ela vigia de cima: vê até 24 blocos abaixo) ou a fere, ela grita, a casca de pedra se solta em lascas, a brasa do brasão e dos olhos acende e ela decola.

**Em combate.** Voa sempre (7,5 blocos/s na perseguição, mais rápida que um jogador correndo) e não fica parada na sua frente: circula acima do alvo e investe. *Patada dupla* (colada): arma em 0,25 s seguindo o alvo e solta duas garradas cruzadas, quase sem empurrão. *Rasante* (de 2,5 a 9 blocos): sobe com as asas ao alto (o aviso, 0,5 s), fecha as asas e mergulha mirando onde o alvo vai estar; quem só anda de um lado para o outro é pego, quem esquiva no tempo certo escapa. *Lufada de asa* (perto): o ar varre um arco de 170° e afasta um pouco; emenda num rasante. Depois de cada golpe ela recua e sobe por um instante: a janela para revidar. *Queda de torre* (habilidade, até 7 blocos, recarga 12 s): um círculo de 4 blocos com borda em brasa marca o chão enquanto ela sobe, paira e despenca; no impacto, um estrondo de pedra e o chão levanta em anéis a partir do ponto (3 blocos). *Grito de chamada* (habilidade, recarga 25 s): chama até 6 Gárgulas de Beiral num raio de 28 blocos, que acordam e entram em alerta de 20 s, e dá Força a elas e a si. Se uma Gárgula de Beiral apanha a menos de 24 blocos, ela acorda. Se ela cai, a brasa das menores apaga: viram pedra e morrem. Se o alvo foge (4 s sem alvo ou mais de 40 blocos do poleiro), ela desiste, volta regenerando, pousa exatamente no poleiro e petrifica de novo; atacada ou com alguém perto do poleiro na volta, retoma a luta.

**Drops.** Nenhum por enquanto (a definir). XP 140, moedas 10 a 22.

**Lore.** As casas nobres mandaram esculpir guardiões em pedra e a Igreja da Chama os abençoou com brasa no peito. Com as casas em guerra de intriga e os mestres de obra mortos, a brasa continuou acesa e ninguém mais manda neles. O brasão no peito é o da casa que a encomendou, rachado e apagado de propósito.

Arquivos: ficha `art/forge/fichas/tower_gargoyle.md`, script `art/forge/mobs/tower_gargoyle.py`. Usa o poleiro dormente (`model.dormant` do JSON, ver `GeoRpgMob`), a pele de pedra (`tower_gargoyle_stone.png`, `StoneSkinLayer`), o voo e a luta de voadora (`FlyerMoveControl`, `FlyerCombatGoal`) e o `HaloLayer` para o brilho do brasão e dos olhos.

---

## Gárgula de Beiral (`eave_gargoyle`)

![Gárgula de Beiral](../art/forge/out/eave_gargoyle/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum (minion) | 4 | Campina: beirais e cumeeiras junto das torres, até 4 por torre | Construto | instalada em 2026-11-27 (3 texturas sorteadas), aguardando compilar e testar no jogo |

**Conceito.** A gárgula de bica do telhado, filha menor do guardião da torre: ~1 bloco de altura, magra, de asas grandes e um chifre quebrado. Fica imóvel nos beirais, tão parada que se confunde com a cantaria, até a grande gritar ou alguém chegar perto (14 blocos) ou feri-la. Não tem brasão aceso: só os olhos de brasa.

**Em combate.** Voa em círculos curtos e rápidos e nunca fica parada. *Garra* (colada): duas passadas rápidas. *Dash* (de 2,5 a 7 blocos): sobe e recua com as asas ao alto e os olhos acesos (o aviso, 0,5 s) e investe de garras à frente; fica exposta na recuperação. *Cabeçada* (perto): recua a cabeça e bate com os chifres, empurra bastante e machuca pouco. Em bando, no máximo 2 mergulham ao mesmo tempo no mesmo alvo; as outras orbitam e esperam a vez. Chamadas pelo grito da grande, ficam em alerta por 20 s e perseguem até 48 blocos do poleiro; se a grande desiste, voltam; se ela morre, viram pedra e morrem, dando XP e drops normalmente.

**Drops.** Nenhum por enquanto. XP 25, moedas 1 a 4.

**Lore.** As casas encomendaram um guardião grande para o portão e uma dúzia de pequenas para os beirais. A brasa da grande acendeu as pequenas por contágio: dependem dela. Quando a grande apaga, elas apagam.

---

## Vigia do Sepulcro (`crypt_watcher`)

![Vigia do Sepulcro](../art/forge/out/crypt_watcher/11_fases.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| mini-boss | 8 | Catacumbas do Reino central: um só, numa sala própria alta (6+ blocos) e com pilares | Abissal | instalado em 2026-11-29, aguardando compilar e testar no jogo |

**Conceito.** Um olho de além do Véu, posto de guarda diante de uma porta selada e preso numa armação de ferro. A carne cresceu por cima do aro. Dorme com o olho fechado até alguém chegar a 12 blocos ou feri-lo: então os olhos das hastes abrem um a um e o grande abre por último.

**Em combate.** Voa mais devagar que um jogador correndo e mantém de 6 a 10 blocos, recuando e circulando, sempre de frente. *Raios das hastes*: um fio fraco sai de um olho e segue o jogador; 0,3 s antes do disparo ele **trava e clareia**. Quem se mexe nesse instante escapa, e pilar bloqueia. A cor diz o efeito e cada um tem um som de aviso: rosa fere, azul deixa lento, verde enfraquece, branco empurra. *Salva* dispara dois em sequência. Colado nele: *mordida* ou *chicote de correntes* (gira e empurra quem estiver em volta). Com a vida cheia, o olho fica **meio fechado**.

**Segunda fase** (metade da vida): encolhe, treme e **grita**; o aro arrebenta, o olho se abre inteiro, rachaduras acesas ficam na carne, com clarão, tremor e empurrão em volta (3 s sem levar dano). Golpes bem mais frequentes, e os raios passam a sair **dois por golpe**, um logo depois do outro (dois desvios seguidos). Entram o *leque* (as seis hastes em sequência) e o **feixe**: 1,5 s de carga, 3 s de raio girando atrás do jogador a 30°/s, parado no lugar. De perto escapa-se correndo de lado; de longe, atrás de um pilar. Depois ele fica exausto, com o olho semicerrado: a janela para bater. Abre a fase com o feixe.

**Se o jogador foge**, ele volta ao posto regenerando; com a vida cheia, o aro volta inteiro e a luta recomeça da primeira fase.

**Drops.** Nenhum por enquanto. XP 400, moedas 30 a 60.

**Lore.** Foi acorrentado diante de uma porta selada. Quem o pôs ali, e o que há atrás, ninguém lembra. Os selos estão partindo, mas o ferro ainda o segura no posto, e ele continua olhando.

Arquivos: ficha `art/forge/fichas/crypt_watcher.md`, script `art/forge/mobs/crypt_watcher.py`, efeito do estouro `art/forge/fx/skills/crypt_watcher_break.py`.

---

## Lobo (`wolf`)

![Lobo](../art/forge/out/wolf/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 2 | Campina: bordas de mata e pastos, em grupos de 2 ou 3, ou sozinho | Bestial | instalado em 2026-11-29 (3 pelagens); forma refeita em 2026-12-04 ("lobudo"), aguardando teste no jogo |

**Conceito.** O lobo da campina: peito fundo, juba farta no cangote, cabeça larga de focinho forte e cauda de escova. Não procura gente. Nasce cinza, pardo ou escuro.

**Em combate.** É **neutro**: não ataca quem só passa. A menos de 5 blocos ele para, encara e **rosna** (cabeça baixa, juba
eriçada, rabo alto). Quem se afasta é deixado em paz; quem fica 3 s, chega a 2,5 blocos ou bate é atacado. Se há outro lobo
calmo a até 10 blocos, o provocado **uiva** antes de atacar, e os outros entram no fim do uivo: é a hora de decidir se fica.
*Mordida* (colada): cabeça baixa, estoca e **pula para trás**. *Salto* (1,5 a 3,5 blocos): agacha balançando a anca, late e
salta mordendo no ar. A lição é escolher a briga: um lobo isolado é fácil, a alcateia não.

**Drops.** Couro (60%, 1 a 2). XP 22, sem moedas.

Arquivos: ficha `art/forge/fichas/wolf.md`, script `art/forge/mobs/wolf.py`. Usa o temperamento neutro (`temperament` no
JSON: `mob/Temperament.java`, `entity/goal/NeutralWarnGoal.java`) e os sons próprios (`sounds`: `mob/MobSounds.java`).

---

## Javali-de-barro (`mud_boar`)

![Javali-de-barro](../art/forge/out/mud_boar/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 2 | Campina: margens de rio, lagoas e brejo, sozinho ou em dupla | Bestial | instalado em 2026-11-29 (3 pelagens), aguardando teste no jogo |

**Conceito.** O javali-de-barro passa a manhã se espojando no brejo, e a lama seca no lombo dele até virar casca rachada.
Não vai atrás de ninguém, mas não divide o lamaçal. Nasce com barro claro, avermelhado ou lama escura com limo.

**Em combate.** Hostil, com percepção curta (10 blocos): dá para contornar. *Investida* (de 3 a 7 blocos): raspa a terra
duas vezes com a pata direita, a crina eriça, bufa e baixa a cabeça por 1 s; dispara cerca de 6 blocos **em linha reta**
e freia derrapando. A direção trava quando a corrida começa: quem sai de lado escapa e bate nele na freada (~0,9 s).
Recarrega em 6 s. *Presada* (colado): afunda a cabeça de lado e levanta as presas num tranco que joga o jogador para o
alto. A lição é esquivar de lado.

**Drops.** Carne de porco crua (80%, 1 a 2), couro (40%, 1). XP 24, sem moedas.

Arquivos: ficha `art/forge/fichas/mud_boar.md`, script `art/forge/mobs/mud_boar.py`. Sem Java novo: a investida usa
`lunges` e a trava de direção no primeiro golpe.

---

## Lobo Corrompido (`corrupted_wolf`)

![Lobo Corrompido](../art/forge/out/corrupted_wolf/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 3 | Campina: cercas, matas e passos, sozinho ou em dupla | Bestial / Corrompido | instalado em 2026-11-29; refeito sobre o lobo novo em 2026-12-04, aguardando teste no jogo |

**Conceito.** De um lado ainda é o lobo da campina. Do outro, a Mácula tomou: ombro inchado, costelas à mostra, blocos
tortos no dorso, a canela no osso, a cauda acabando em vértebras e um olho rosa que chora. Manca ao andar.

**Em combate.** Hostil, não avisa que não quer briga. *Bocada dupla* (colado): escancara a boca e morde duas vezes,
sacudindo a cabeça. *Bote* (de 2,5 a 5 blocos, no máximo a cada 6 s): **gane agudo**, agacha, treme, e os blocos e as
costelas incham entre faíscas rosa por 1 s; salta em linha reta, sem mudar de direção no ar. Um passo para o lado
escapa. Depois de **todo** bote ele derrapa, tomba sobre o lado doente e se contorce por 1,3 s sem andar nem virar: é a
hora de bater.

**Drops.** Carne podre (60%, 1 a 2), couro (20%). XP 40, moedas 1 a 4.

**Lore.** A Mácula entrou pela ferida do lado direito e ainda não terminou.

Arquivos: ficha `art/forge/fichas/corrupted_wolf.md`, script `art/forge/mobs/corrupted_wolf.py` (kit do `wolf.py`: mudar
o lobo muda o corrompido junto).

---

## Campeão Caído (`fallen_champion`)

![Campeão Caído](../art/forge/out/fallen_champion/30_forma.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| boss | 20 | Eco do campeão: o castelo como ele lembra da noite da queda (instância do fim do Ato 1) | Corrompido (humanoide) / Abissal | reforma R0 a R9 instalada em 2026-12-25 (`docs/CAMPEAO_REFORMA.md`); balanço do nível 20 em 2026-12-27; compila, medido no laboratório (cerca de 3min30; vitória 27 / 60 / 76%), aguardando teste no jogo |

**Conceito.** O campeão de torneio da casa caída, um homem do tamanho do jogador, de capa vinho rasgada e espada com uma fita azul no punho. Ele chegou tarde. Atrás dele se levanta a sombra do herói que a Igreja fez dele: a estátua da catedral, alta, vazia e translúcida, com a espada da estátua.

**Em combate.** Espera de pé, com a espada cravada; quando alguém chega, saúda e entra em guarda. Luta como duelista: anda de lado mantendo distância, recua se apanha seguido e escolhe o golpe antes de vir. *Combos* de três golpes cujo final se lê pela pose (ponta na cintura: estocada; espada acima do ombro: varrida). **Corte Atrasado**: uma linha risca o chão, ele cruza a arena num passo-relâmpago e o corte só acende na linha meio segundo depois. *Leque de vento*, *salto no pilar* (a sombra dele aparece no chão onde vai cair, 1 s antes) e *ricochete no pilar*.

**Fases.** Aos 60% ele trava no meio do golpe, a cabeça cai de lado e a sombra sobe das costas (**A Noite**): a técnica continua, com trancos, e a sombra repete cada golpe 0,6 s depois, maior (**Eco da Sombra**). Entram a **Cruz** (dois passos em X que explodem) e as fendas. No fim da troca de fase, quatro **soldados sem rosto** se levantam em volta e cada um dá um golpe. Aos 25% a sombra o ergue, joga de joelhos e se solta (**O Vão**): ele luta cansado, e o **Iai do Vão** apaga a arena inteira na sexta nota da caixinha de música. Para escapar, role nessa nota ou fique colado nele. O rosto vai sendo tomado a cada fase. A **sombra** solta voa em volta dele e tem golpes próprios (talho, mordida que traz o *Esquecimento*, garra que puxa, grito, varrida, mergulho); todos começam por uma mancha no chão, no tamanho exato do golpe. Ela não morre: golpe pesado ou skill a empurra e a atordoa.

**Fim.** No zero de vida ele cai de joelhos, a sombra é arrancada com um grito e a caixinha termina a canção; a escolha fica com a quest.

**Drops.** Nenhum (a recompensa vem da escolha). XP 1500, moedas 80 a 140.

**Lore.** ATO_1 §5. Na noite em que a filha da casa morreu de febre, ele ganhava um torneio na capital. A Igreja diz que ele morreu lutando contra uma horda.

Arquivos: ficha `art/forge/fichas/fallen_champion.md`, script `art/forge/mobs/fallen_champion.py`, Java do kit de chefe `mob/BossKit.java`, `entity/BossMoveRunner.java`, `entity/goal/DuelistCombatGoal.java`.

---

## Soldado sem Rosto (`faceless_soldier`)

![Soldado sem Rosto](../art/forge/out/faceless_soldier/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| lacaio de chefe | 20 | Eco do campeão: quatro deles, na troca para a fase 2 do Campeão Caído; não nasce em nenhum outro lugar | Corrompido (humanoide) | instalado em 2026-12-25, aguardando teste no jogo |

**Conceito.** Um guarda do castelo que o campeão matou naquela noite, de pé de novo dentro da lembrança dele: ainda com o corte reto que o partiu ao meio, e sem rosto, porque o campeão não lembra o rosto de ninguém que matou.

**Em combate.** Levanta do chão em 2,2 s, puxando-se pela alabarda, e anda devagar até o jogador. Dá **um golpe só** e desaba em cinza. *Golpe reto*: a alabarda sobe acima da cabeça e desce em linha (2,6 blocos, 50°); um passo para o lado. *Ceifa*: o corpo inteiro torce e a lâmina varre baixo (2,5 blocos, meio círculo); um passo para trás. Nos dois, a sombra do golpe aparece no chão no tamanho exato, e o golpe dele nunca cai junto com um do Campeão nem de outro soldado. Quem não quiser esperar pode matá-lo (vida baixa) ou só fugir: em 12 s ele desaba sozinho.

**Drops.** Nenhum, nem XP: é lembrança.

**Lore.** ATO_1 §5.1 e §5.3. O corte é o do Iai do próprio campeão.

Arquivos: ficha `art/forge/fichas/faceless_soldier.md`, script `art/forge/mobs/faceless_soldier.py`, efeitos `art/forge/fx/skills/faceless_soldier.py`, sons `art/forge/sound/receitas/faceless_soldier.py`.

---

## Ceifador de Restolho (`stubble_reaper`)

![Ceifador de Restolho](../art/forge/out/stubble_reaper/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| elite | 6 | Campina: lavouras de trigo e cevada longe da vila, sítios abandonados, campos em volta da ruína colossal; um por lavoura | Construto | instalado em 2026-12-14 (2 fases, poleiro dormente), aguardando compilar e testar no jogo |

**Conceito.** Uma armação de guarda-colheita do Antigo Império, de bronze, desenterrada pelo arado e vestida de
espantalho pelos lavradores: camisa velha na travessa dos ombros, mangas vazias penduradas, saia de palha, saco na
cabeça e chapéu de aba larga. Pelos rasgos do saco aparece a máscara de bronze com a fenda acesa em Véu. Mexe-se como
um boneco: fica totalmente parado e de repente salta para a próxima pose num estalo.

**Em combate.** Parado na cruz como espantalho até alguém chegar a 7 blocos (ou feri-lo); a cabeça levanta num
tranco e os braços caem da cruz um de cada vez. Anda devagar e luta pela distância. *Ceifa* (1,2 a 2,6 blocos):
leva a foice para trás à direita num estalo e **congela** quase um segundo, com um som de pedra de amolar e centelhas
no fio; corta 240° à frente. Atrás dele é seguro, e depois do corte ele fica torcido, de costas abertas. *Chute*
(colado): o joelho sobe e trava; empurra uns 4 blocos para trás, rente ao chão, de volta para dentro da Ceifa, e ele abre distância para emendar a
Ceifa. *Passada da foice* (3,5 a 7 blocos): ergue a foice, trava, avança ~4 blocos e fisga. *Estaca* (habilidade, até
3 blocos, recarga 12 s): ergue a foice sobre a cabeça, o bronze treme e um círculo de 3,5 blocos em Véu marca o chão
em volta dele; crava a lâmina no chão e fica **preso 1 s puxando a foice**: a melhor janela da luta. **Na metade da
vida** ele crava na pose da cruz, treme e a palha **estoura** (empurra quem está a 4 blocos): sem camisa nem palha,
o bronze fica exposto e os golpes vêm mais seguidos. A Ceifa vira *Ceifa dupla*, : o primeiro corte segura quem
pegou, ele dá um passo e o revés volta pelo outro lado, arremessa e também pega quem foi para trás (saia do
alcance, não dê a volta). Entra a *Roda* (abre a fase, colado nele): gira uma volta inteira de braços abertos
avançando e desgira, cortando em volta de si; o primeiro giro segura, o segundo arremessa. Se o alvo foge para longe (22 blocos do poleiro ou 8 s
sem alvo), volta regenerando, sobe os braços para a cruz e vira espantalho de novo.

**Drops.** Trigo (60%, 1 a 3), sucata de metal (40%, 1 a 2), pó do Véu (20%, 1). XP 120, moedas 8 a 18.

**Lore.** O Império fez guardas de colheita: armações altas que vigiavam os campos e ceifavam quem roubava grão.
Quando o Império caiu elas pararam e foram enterradas pelo tempo. Hoje o arado ainda acha uma de vez em quando, e o
lavrador, sem saber o que é, aproveita a cruz de bronze para o espantalho. Na maioria das vezes não acontece nada.

Arquivos: ficha `art/forge/fichas/stubble_reaper.md`, script `art/forge/mobs/stubble_reaper.py`. Usa o poleiro
dormente (`model.dormant`), as fases (`model.phases`, textura `stubble_reaper_bare.png`), o `ground_slam` e o
`HaloLayer` para a fenda e o núcleo. Falta o efeito V2 `oldstories:reaper_stake` da Estaca (hoje só partículas).

## Bocudo do Vau (`ford_pike`)

![Bocudo do Vau](../art/forge/out/ford_pike/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 2 | Campina: o rio no vau, embaixo da ponte e do moinho, e as lagoas ligadas a ele; em cardume de 3 a 5 | Bestial | instalado em 2026-12-16 (primeiro mob que nada), aguardando compilar e testar no jogo |

**Conceito.** Um lúcio miúdo, abaixo do joelho do jogador, de boca em pá: o maxilar de baixo é mais largo e comprido
que o de cima, com agulhas tortas por fora do lábio e duas presas espetando à frente. Os olhos palha saltam no alto da
cabeça. Os mais velhos trazem anzóis enferrujados no lábio (0, 1 ou 2, com a linha velha arrastando), cicatrizes,
dorsal rasgada e limo no dorso. Nove texturas sorteadas: três pelagens (oliva malhado, bronze de água barrenta,
verde barrado) × anzóis.

**Em combate.** Só ataca quem está na água, a até 10 blocos. O cardume circula o alvo a ~2,5 blocos e, no máximo
dois por vez, um para, recua, dobra o corpo em S e **abre as guelras vermelhas**, com bolhas e um redemoinho no som:
é o *Bote* (de 1,5 a 4 blocos, investida reta mirada no tick 9, estalo da mandíbula no tick 12). Depois do bote ele
passa direto, planando torto e lento: a janela para revidar. Colado, dá a *Beliscada* (a cabeça recua e fecha num
tranco). De vez em quando um salta **por cima** do jogador e cai do outro lado, sem dano, para trocar de lado. Fora
da luta também salta à toa, com respingo. **Sair da água resolve:** o cardume fica olhando da beira por uns 4 s e
volta a passear. Jogado na margem, ele se debate e pula de volta para a água; sem água perto, sufoca em ~15 s.

**Drops.** Bacalhau cru (60%, 1). XP 8, sem moedas.

**Lore.** Os pescadores do vau dizem que o bocudo nunca subia o rio tanto assim. Agora vem em cardume até as pedras
da travessia, como se alguma coisa rio acima o espantasse (o rio desce da Fenda).

Arquivos: ficha `art/forge/fichas/ford_pike.md`, script `art/forge/mobs/ford_pike.py`. Usa o nado (`swim` no JSON:
`MobSwim`, `SwimMoveControl`, `SwimStrollGoal`, `SwimmerCombatGoal`, spawn no fundo d'água em cardume) e o balanço
no cliente (`model.dangle`) para inclinar o corpo no salto e arrastar as linhas dos anzóis.

## Ermitão-roda (`wheel_hermit`)

![Ermitão-roda](../art/forge/out/wheel_hermit/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum | 3 | Campina: a areia do litoral oeste, de 2 a 4 por trecho de praia, uns enterrados e outros passeando | Bestial | instalado em 2026-12-17 (primeiro mob que se enterra), aguardando teste no jogo |

**Conceito.** Um caranguejo-ermitão do tamanho de um cachorro, com uma concha enrolada em disco, em pé nas costas como uma
roda. Enterrado, é só uma concha velha na areia, com dois olhinhos de fora. Enfeita a concha com o que a maré traz: seis
aparências sorteadas (creme, com corda e moeda, coral, com caco de garrafa, com cracas, com rede e boia).

**Em combate.** Enterrado, acorda quando alguém chega a 4 blocos ou o acerta. *Bote da areia*: os olhos somem, a areia salta
três vezes e, em 0,75 s, ele rasga para cima e fere (6) em volta, a até ~1,6 bloco. *Pinçada* (colado): recua, a pinça grande
abre e treme, e fecha à frente (6). Depois costuma abrir espaço para *a roda* (3 a 6,5 blocos, recarga 5 s): recolhe-se
inteiro, balança duas vezes e rola uns 6 blocos em linha reta (8), jogando para o lado quem estiver na linha. No fim tomba e
fica **tonto cerca de 1 segundo**: a janela para bater. *Defesa* (recarga 8 s): três golpes seguidos, ou um acerto de 4 blocos
ou mais, e ele se fecha na concha por 1,5 s. Fechado, passa só 30% do dano; ao abrir, rola contra o último que bateu, de perto ou
de longe. Lição: sair da linha na balançada em vez de martelar; golpe dado enquanto ele está tonto não o faz se fechar. Sem
alvo por 20 a 40 s, enterra-se onde estiver, se for areia, com a vida cheia; enterrado e sem ninguém perto, às vezes sai
sozinho para passear.

**Drops.** Concha de náutilo (12%), pepita de ouro como moeda velha (20%), linha (15%), garrafa de vidro (10%). XP 26, moedas
1 a 3.

**Lore.** O que a maré traz para a praia vem do casco encalhado: corda, caco de garrafa, moeda velha, rede. Os pescadores da foz
dizem que, quem quer saber o que o navio levava, olha as conchas.

Arquivos: ficha `art/forge/fichas/wheel_hermit.md`, script `art/forge/mobs/wheel_hermit.py`. Usa o dormente que se enterra
(`burrow`: `MobBurrow`), a carapaça que se fecha (`guard`: `MobGuard`), sons com tick nos golpes e o empurrão de lado
(`push`). Falta decidir a zona de spawn: ver a seção Spawn da ficha.
