# Old Stories — Documento de Design (GDD)

> Guia vivo de design do mod. Registra as decisões tomadas e o que ainda está em aberto.
> Nomes marcados com *(provisório)* ainda podem mudar.

---

## Sumário

1. [Visão e pilares](#1-visão-e-pilares)
2. [Decisões técnicas](#2-decisões-técnicas)
3. [Lore](#3-lore)
4. [Mundo: reinos, raças e biomas](#4-mundo-reinos-raças-e-biomas)
5. [Facções](#5-facções)
6. [História e quests](#6-história-e-quests)
7. [Mundo vivo: o diretor](#7-mundo-vivo-o-diretor)
8. [Combate](#8-combate)
9. [Naturezas e afinidades](#9-naturezas-e-afinidades)
10. [Classes](#10-classes)
11. [Atributos e equipamento](#11-atributos-e-equipamento)
12. [Progressão e grind](#12-progressão-e-grind)
13. [Morte, sanidade e corrupção pessoal](#13-morte-sanidade-e-corrupção-pessoal)
14. [Profissões](#14-profissões)
15. [Construção e território](#15-construção-e-território)
16. [Pets, mascotes, montarias e transporte](#16-pets-mascotes-montarias-e-transporte)
17. [Economia e comércio](#17-economia-e-comércio)
18. [Ferramentas de GM / builder](#18-ferramentas-de-gm--builder)
19. [Em aberto](#19-em-aberto)
20. [Glossário](#20-glossário)

---

## 1. Visão e pilares

Um mod de Minecraft que transforma o jogo num **RPG multiplayer de mundo aberto**, com tom **high fantasy** em algumas regiões e **dark fantasy** em outras.

### O meio-termo entre "theme park" e "sandbox"
- **WoW** (theme park demais): o jogo escolhe seu caminho.
- **Ragnarok** (sandbox demais): dá para jogar sem nunca fazer uma quest.
- **Old Stories**: **a história existe e puxa o jogador, mas nunca é o único caminho para progredir.** Quests dão contexto, atalhos e recompensas únicas. Grind, exploração e profissões também levam ao poder.

### Pilares
1. **Mundo livre, limitado pela própria força.** Nenhuma área é trancada. Um nível 1 pode andar até a zona de endgame; ele só não vai sobreviver lá.
2. **Mundo vivo.** Cidades, NPCs e facções reagem ao que os jogadores fazem e ao avanço da ameaça.
3. **Escolhas cinzentas.** Nenhum lado está totalmente certo. Decisões éticas difíceis, com consequências.
4. **Descoberta em vez de marcador.** Rumores, pistas e exploração valem tanto quanto setas de quest.
5. **Overhaul quase total.** Sem fome, sem crafting vanilla. Tudo segue os sistemas próprios do mod.
6. **Tema central: o luto.** O mundo inteiro nasce da incapacidade de aceitar a perda (ver [Lore](#3-lore)).

---

## 2. Decisões técnicas

| Tema | Decisão |
|---|---|
| Loader | **NeoForge** |
| Versão | **Minecraft 1.21.1** |
| Modo | **Multiplayer** (inicialmente um grupo pequeno de amigos) |
| Escopo | Mod único, feito sob medida (não é modpack) |
| Mundo | **Fixo, feito à mão** (sem worldgen procedural) |
| Overhaul | Quase total: sem fome, sem crafting vanilla |

### Princípios técnicos
- **O servidor decide tudo** (dano, loot, quests, progresso). O cliente só mostra. Isso também evita trapaça.
- **Conteúdo em dados, não em código.** Quests, NPCs, diálogos, lojas, mobs, loot, zonas e nós de recurso ficam em arquivos de dados no servidor, versionáveis com git e recarregáveis sem reiniciar.
- **Nunca assumir um único jogador** em nenhum sistema.
- **Escala não é prioridade agora.** Os hábitos acima bastam para não fechar portas no futuro.

### Ferramentas de construção do mapa
- Terreno em escala: WorldPainter.
- Detalhes: Axiom / WorldEdit.
- O mapa é distribuído junto com o servidor.

### Bibliotecas previstas
- **GeckoLib**: modelos e animações de mobs.
- Animação do jogador (para skills).
- Shaders de tela próprios (debuffs de visão, sanidade).

> **Aviso de escopo:** o gargalo do projeto é **conteúdo** (mapa, modelos, NPCs, diálogos, quests), não código. As ferramentas de GM existem para atacar esse gargalo.

---

## 3. Lore

### 3.1 O Véu
Existe um **Véu** que separa o mundo dos vivos do que vem depois: a morte, a memória, o não-ser. Os mortos não desaparecem; continuam existindo como **memória** dentro do Véu.

### 3.2 A história do Antigo Império

1. **A Grande Perda.** Uma catástrofe *(a definir: praga, guerra...)* mata grande parte do Império. O próprio Imperador perde quem amava.
2. **A descoberta.** Os magos imperiais descobrem que os mortos continuam existindo como memória dentro do Véu.
3. **A Grande Lembrança.** Um ritual para puxar essas memórias de volta e dar corpo a elas. Funciona: os mortos voltam com o mesmo rosto, voz e personalidade. É uma era de celebração.
4. **O defeito.** Os que voltaram **não mudam**: não envelhecem, não aprendem, não formam memórias novas, repetem gestos e frases. E voltam **como foram lembrados, não como eram**: idealizados, perfeitos, sem humanidade. São os primeiros **Imutáveis**.
5. **A Fenda.** O Império não para. Puxar memória demais **rasga o Véu**. Pela Fenda vaza o outro lado: a **Mácula**, que **devora memória**.
6. **A queda.** A capital é consumida. Parte do Império vira as terras corrompidas. Os Imutáveis, feitos de memória cristalizada, sobrevivem.

### 3.3 Os dois polos

| | Mácula / Esquecidos | Imutáveis |
|---|---|---|
| A resposta à perda | Esquecer | Nunca mudar |
| A promessa | O fim da dor | O fim da perda |
| O preço | Perder quem você é | Deixar de estar vivo |
| A estética | Podridão, névoa, sombra | Luz, cristal, silêncio |
| Papel narrativo | **Ameaça visível com um mestre escondido** | **Ameaça escondida disfarçada de bem** |

**Por que os dois estão errados:** são respostas diferentes para a mesma dor. O mundo vivo, onde o jogador está, é o meio-termo: **lembrar sem se prender, perder e continuar.**

### 3.4 A Mácula
- Não é exatamente "o mal": é o **desfazer**. Consome forma, vida e memória.
- O que ela toca apodrece, distorce ou é esquecido.
- O culto dos **Esquecidos** a vê como misericórdia: quem esquece não sofre.
- Por trás dela existe uma **entidade abissal** além do Véu, que se alimenta do que é esquecido. Fica como mistério revelado aos poucos pela main quest.

### 3.5 Os Imutáveis
- São **memória cristalizada**. Não comem, não dormem, não envelhecem: simplesmente persistem.
- São **sagrados** porque a memória idealiza os mortos. A "santidade" deles é essa idealização.
- A Mácula se alimenta de memória e eles **são** memória: são o inimigo natural dela e o banquete favorito dela.
- Defendem-se **cristalizando**: congelam as coisas no tempo para que a Mácula não as apague. A conclusão lógica deles é transformar tudo o que vive em Imutável.

#### Aparência
Bonitos, e errados de um jeito difícil de apontar:
- Pele de porcelana ou cristal translúcido, com luz fraca vinda de dentro.
- Olhos fechados ou sem pupila; rostos simétricos demais.
- Não respiram, não fazem som de passos, não reagem ao clima (neve não acumula, vento não mexe a roupa).
- A música ambiente some perto deles.

*Técnico:* modelo próprio com textura emissiva, sem som de passos, sem partículas, música silenciada por área.

#### Raridade em camadas
| Camada | Frequência | Como o jogador lê |
|---|---|---|
| **Vestígios** (flor que nunca murcha, poeira que não assenta, corpo que não apodrece, pequenas zonas cristalizadas) | Comuns | "Magia antiga" |
| **Guardiões** de templos e ruínas | Raros | Anjos ou guardiões celestiais, neutros ou benevolentes |
| **Santos** (cerca de uma dezena, em santuários da Igreja) | Muito raros | Santos de verdade |
| **O Imperador** | Único | — |

#### Milagres
Os milagres funcionam, mas são **milagres de memória**: devolvem as coisas a como eram e as prendem ali.
- **Cura que fixa:** o doente sara, mas para de envelhecer, de sonhar e aos poucos de sentir.
- **Colheita eterna:** o campo nunca morre, mas as sementes não germinam.
- **Volta de um morto:** a família recebe de volta quem perdeu, perfeito, repetindo sempre as mesmas palavras.

### 3.6 A Igreja da Chama e o Primeiro Santo
- A Igreja foi fundada pelos sobreviventes que fugiram da queda guiados pelo **"Primeiro Santo"**. O mito de origem fala dele sem dizer quem ele é.
- Os santos da Igreja são **Imutáveis**, e os fiéis não sabem. As pistas estão à vista ("os santos jejuam eternamente", "nunca dormem"), lidas como milagre.
- A Inquisição queima a Mácula para "preservar", o que está mais perto da ideologia Imutável do que ela imagina.

### 3.7 O Imperador
- O **primeiro e maior dos Imutáveis**, convencido de que ainda pode consertar tudo congelando o mundo.
- Vive no **coração das terras corrompidas**, numa **bolha de cristal**: um pedaço da capital congelado no instante antes da queda.
- **A cristalização dele segura a Mácula.** Se ele cair, a Fenda pode piorar. É o maior dilema do jogo: o antagonista é também o que está segurando o fim do mundo.
- Ele é o "Primeiro Santo" da Igreja.

### 3.8 Os Ecos
Lugares onde uma memória forte ficou presa no mundo: versões distorcidas de momentos marcantes.
- Justificam as **instâncias** dos clímax da história (ver [História e quests](#6-história-e-quests)).
- Também servem como dungeons e conteúdo de grind.
- Alguns mostram fragmentos do ritual imperial.

### 3.9 Ordem de revelação
| Ato | O que o jogador entende |
|---|---|
| 1 | A Mácula é o inimigo. Guardiões sagrados parecem aliados; os santos são santos. |
| 2 | Milagres com efeitos estranhos, zonas cristalizadas, Ecos com fragmentos do ritual. |
| 3 | A verdade sobre os Imutáveis e a Igreja. |
| Final | O Imperador e o dilema da bolha de cristal. |

- Os atos dependem de **pistas espalhadas por várias regiões**, não de uma ordem fixa de lugares.
- **Encontrar não é entender:** a explicação nunca está na criatura, está na lore. Quem cruza um Imutável cedo vê algo bonito e estranho, mas não entende.

### 3.10 Ganchos de classe na lore
- **Necromante:** não aceita a morte, como o Império, mas usa a energia da Mácula. A questline da mãe que quer o filho de volta é **a história do Império em miniatura**.
- **Inquisidor:** serve a uma Igreja que venera, sem saber, o causador de tudo.
- **Ocultista:** conversa com os abissais, os seres do outro lado do Véu.

---

## 4. Mundo: reinos, raças e biomas

### 4.1 Mapa
- **Fixo e feito à mão:** montanhas grandes, florestas enormes, rios, cachoeiras, cidades.
- A identidade de cada região vem do **bioma e da cultura**, não de títulos como "Reino da Luz".
- Há **ruínas do Antigo Império em toda parte**, o que leva lore a todas as regiões.
- **Macro (2026-11-30):** a Campina fica no oeste e o Império na borda leste, aberta para crescer; a dificuldade sobe
  com a distância da Campina, e cada região tem um gradiente interno. Detalhes em [`ATO_1.md`](ATO_1.md) seção 1.

### 4.2 Reinos

1. **Reino central humano.** Feudal: planícies, campos, castelos. Zona inicial. Intriga política entre casas nobres. A Igreja tem muito poder aqui.
2. **Florestas colossais.** Árvores gigantes, cidades suspensas, o lado mais high fantasy. Para se proteger da Mácula, **fecharam as fronteiras**, inclusive para refugiados.
3. **Fortaleza das montanhas.** Minas profundas, forjas, cachoeiras subterrâneas. Minam **cristais do Véu**, valiosos, que talvez alimentem a Fenda (dilema econômico).
4. **Clãs do norte gelado.** Tundra e fiordes, tribos de guerreiros e xamãs. Desconfiados de todos. Berço dos Berserkers e dos Xamãs.
5. **O Arquipélago mercante.** Ilhas tropicais de areia branca e água azul clara (pegada Caribe / sudeste asiático): recifes, manguezais, vilas em palafitas, faróis, portos movimentados.
   - Foi um ninho de **piratas** e se estabilizou numa nação mercante governada por um **Conselho de Capitães**.
   - O passado continua presente: dinheiro sujo, contrabando de cristais do Véu, rivalidade entre casas mercantes, mercenários.
   - Conteúdo: contratos mercenários, leilões, contrabando, piratas que não aceitam o Conselho, naufrágios como dungeons, cavernas submersas, criaturas marinhas.
   - Hub natural de comércio entre jogadores e casa da Trupe Errante.
6. **Ruínas do Antigo Império.** Terras corrompidas, endgame. Contém a Fenda e a bolha de cristal do Imperador.

### 4.3 Raças
- **Só humanos são jogáveis**, com **origens** (reino central, clãs do norte, arquipélago, família exilada das montanhas etc.).
- **Todos começam no mesmo lugar:** a vila do vau, na Campina, com um posto da Guilda dos Aventureiros (o salão
  principal fica na capital). Todo personagem é um **tocado**: achado no rio, sem memória (ver [`ATO_1.md`](ATO_1.md)).
- A origem muda diálogos, reações de NPCs, alguma quest pessoal e talvez um bônus pequeno.
- **Povos não humanos existem como NPCs**, com conceitos originais amarrados à lore (fugindo do elfo e do anão clássicos):
  - **Povo das árvores colossais** *(nome provisório)*: vive em simbiose com as árvores gigantes e envelhece como elas.
  - **Descendentes dos mineiros do Império** *(nome provisório)*: viveram tanto tempo perto dos cristais do Véu que foram mudados por eles.

### 4.4 Biomas

| Bioma | Onde | Mecânica ambiental |
|---|---|---|
| Planícies e campos | Reino central | Nenhuma (zona inicial) |
| Florestas colossais | Florestas | Verticalidade: caminhos nas copas e no chão |
| Picos e cachoeiras | Montanhas | **Vento e altitude**: correntes que derrubam, frio no topo |
| Cavernas de cristal | Sob as montanhas | Cristais do Véu; mobs atraídos por eles |
| Tundra e fiordes | Norte | **Frio** acumulado; exige fogueira, acampamento, equipamento |
| Praias, recifes e manguezais | Arquipélago | Rotas de navio, ilhas com segredos |
| Deserto de cinzas | Sul | **Calor e sede**; tempestades de cinza que tiram a visão |
| Pântano pútrido | Fronteira corrompida | **Doença**: debuffs que acumulam |
| Florestas mortas | Transição para as ruínas | Zona onde a Mácula avança; mobs mistos |
| Terras do Vazio | Ruínas do Império | **Sanidade**: ilusões, sons, mobs falsos |
| Ilhas suspensas | Céu (endgame) | Acesso por balão ou montaria voadora; turbulência |

*Técnico:* biomas customizados por datapack; efeitos ambientais checados por tick conforme o bioma ou zona do jogador.

### 4.5 Adversidade em todo lugar
As mecânicas ambientais são uma camada extra. **Toda região tem fauna, inimigos, dungeons e lore.**

| Região | Ameaças | Exemplo de dungeon |
|---|---|---|
| Reino central | Lobos, bandidos, desertores, construtos em ruínas | Catacumbas sob um castelo |
| Florestas colossais | Feéricos, predadores gigantes, aranhas | Santuário de raízes; Imutáveis guardando um templo |
| Montanhas | Grifos, golems de pedra, mineiros enlouquecidos pelos cristais | Mina que foi fundo demais |
| Norte | Feras do gelo, clãs rivais, espíritos ancestrais furiosos | Túmulo de reis antigos |
| Arquipélago | Piratas, criaturas marinhas, mercenários | Navio fantasma, cavernas submersas |
| Deserto de cinzas | Escorpiões, saqueadores, elementais de fogo | Cidade imperial enterrada |
| Pântano | Bruxas, mortos que se levantam, criaturas doentes | Vila afundada |
| Terras do Império | Corrompidos, Imutáveis, construtos | A Fenda (endgame) |

---

## 5. Facções

As facções atravessam os reinos.

| Facção | Visão | Notas |
|---|---|---|
| **Guilda dos Aventureiros** | Neutra | Quadro de contratos; ponto de entrada de todo jogador |
| **Igreja da Chama / Inquisição** | Purificar a Mácula a qualquer custo | Venera Imutáveis sem saber |
| **Colegiado Arcano** | Estudar e controlar a Mácula | Acadêmicos brilhantes, alguns perigosos |
| **Círculo do Ciclo** | A Fenda é parte da natureza | Druidas e xamãs; bosques sagrados em todas as regiões |
| **Trupe Errante** | Aparentemente artistas itinerantes | Secretamente, a maior rede de informação do mundo; fonte de rumores |
| **Liga Mercante** | Dinheiro acima de tudo | Lucra com a guerra e com a reconstrução |
| **Os Esquecidos** | A Mácula é libertação | Culto antagonista; alguns só querem esquecer uma dor |

### Regras
- **A classe abre uma porta, não fecha as outras.** A questline de classe apresenta uma facção (o Inquisidor começa na Inquisição, o Druida no Círculo), mas o jogador pode romper com ela.
- **Classe gera tensão, não bloqueio.** Um Necromante é visto com desconfiança pela Igreja, mas pode até conquistá-la pelo caminho certo.
- Dois jogadores da mesma classe podem terminar o jogo em lados opostos.

### Visibilidade
- **Facções conhecidas** aparecem no diário, **sem número**: a relação é descrita em palavras ("desconfiam de você", "te respeitam", "te consideram um aliado").
- **Facções secretas** só aparecem quando descobertas (ex.: a Trupe como rede de espionagem).
- **Reputação com NPCs individuais** é sempre oculta, percebida pelo diálogo e comportamento.

---

## 6. História e quests

### 6.1 Duas camadas de mundo
| Camada | O que contém | Escopo |
|---|---|---|
| **Pessoal** | Main quest, questlines de classe, escolhas, reputação | Por jogador (ou party) |
| **Global** | Corrupção, covis, ataques, estado das cidades, economia | Compartilhada por todos |

### 6.2 Main quest
- Dividida em **arcos regionais**, para incentivar a exploração de regiões diferentes.
- **Não existe "destravar o final":** o final está sempre lá; o que limita o jogador é a própria força.
- Cerca de **90% acontece no mundo aberto**, com NPCs e lugares reais.
- **Phasing leve:** NPCs que só aparecem para quem está numa etapa da história, ou aliados que te seguem, ficam visíveis só para você e sua party. *(Técnico: esconder entidades por jogador é viável; blocos por jogador não.)*
- **Instâncias só nos clímax,** justificadas como **Ecos** (ver [3.8](#38-os-ecos)).

### 6.3 Rumores e diário
- NPCs de taverna, bardos, mapas e garrafas trazem **pistas vagas** ("dizem que algo grita nas minas do norte à noite").
- Rumores levam a **side quests** com recompensas únicas.
- Algumas quests podem dar destino marcado; outras são só pista. As duas formas convivem.
- **Diário:** o caderno do personagem. Anota o que ele ouviu e descobriu, e as anotações se atualizam conforme ele investiga. Também mostra as facções conhecidas.

### 6.4 Quadro de contratos
No **hall da Guilda dos Aventureiros**: caçar, escoltar, entregar, limpar covis. É o grind com contexto.

### 6.5 Escolhas cinzentas
- **Escolhas fecham ramos, não facções inteiras.** Apoiar o norte na disputa pela mina fecha a questline do mercador do sul, mas o sul continua falando com você.
- **Reputação por pessoa e por grupo,** não só por reino.
- **Consequências tardias:** a decisão reaparece horas de jogo depois.
- **Dilemas sem resposta certa** (ex.: abrigar refugiados que carregam a corrupção?).

---

## 7. Mundo vivo: o diretor

O inimigo age por meio de um **diretor**, uma IA de campanha que distribui pressão pelo mundo.

### 7.1 Pressão guiada pelos jogadores
- Cada região acumula **pressão** com o tempo.
- A pressão cresce **mais rápido perto de onde os jogadores estão**, com nível compatível com a região. Ataques sérios acontecem onde alguém pode responder.
- Regiões vazias têm pressão de fundo que **trava num teto baixo** (inquieta).
- A ameaça escala com o número de jogadores online.
- **Com o servidor vazio, o tempo do diretor para.**

### 7.2 Estados de região (invisíveis ao jogador)
1. Próspera
2. Inquieta (rumores, mobs a mais à noite)
3. Ameaçada (caravanas atacadas, preços sobem, NPCs somem)
4. Sitiada (comércio fechado, guardas na rua, serviços indisponíveis)
5. Corrompida (só em locais específicos)

- **Não há barra nem número:** o jogador percebe pelo diálogo dos NPCs, preços, guardas, lojas fechadas e visual da vila.
- **Cidades principais nunca passam de "Sitiada".** Só vilas e postos menores podem cair, e sempre de forma reversível.

### 7.3 Purificação e reconstrução
- A vila caída vira um **evento ou quest de purificação**.
- Depois os NPCs voltam **aos poucos**: acampamento, depois mercado, depois a vila inteira.
- *Técnico:* cada estágio é uma versão salva da estrutura, trocada pelo servidor.

### 7.4 Covis num mundo fixo
- O mapa tem **dezenas de locais de covil feitos à mão** (cavernas, ruínas, clareiras), adormecidos.
- O diretor **ativa** alguns por vez: mobs, decoração corrompida e um "coração" a destruir.
- Sem ninguém para limpar, o covil cresce de estágio e manda patrulhas atacarem caravanas e a vila próxima, subindo o estado da região (respeitando o teto).

### 7.5 Ideia opcional
Duas forças no diretor: algumas regiões ameaçadas pela **corrupção**, outras pela **cristalização** Imutável. *(Pode ficar para depois.)*

---

## 8. Combate

Objetivo: **decisão em vez de número.** O forte vence o fraco no PvE, e isso é desejado, mas entre níveis parecidos o combate exige habilidade.

- **Ataques telegrafados:** mobs fortes e bosses marcam no chão onde vão bater.
- **Esquiva e stamina:** esquivar, bloquear com escudo e usar skills físicas gastam stamina; o golpe básico nunca gasta. Corpo a corpo de ação (golpe por área, sequência e golpe pesado por arma): `COMBATE_CORPO_A_CORPO.md`.
- **Conjuração interrompível:** skills fortes têm tempo de cast que mobs podem interromper.
- **Combos elementais e de controle:** congelar e quebrar, molhar e eletrizar, lamaçal e tremor.
- **Recursos por classe** (mana, fúria, fé, foco...), com ritmos próprios que freiam o spam.
- **Mobs com papéis:** curandeiro, escudeiro, arqueiro. Escolher quem matar primeiro importa.
- **Retornos decrescentes em controle:** prender o mesmo alvo repetidamente fica cada vez menos eficaz.

### Crowd control e debuffs (área a explorar bastante)
- **Lamaçal:** lentidão forte e o mob "afunda" visualmente.
- **Tremor que levanta blocos:** feito com *block displays* (entidades que parecem blocos), sem alterar o mundo protegido.
- **Debuffs de visão:** cegueira, *Darkness* e shaders de tela próprios (visão turva, sombras nas bordas, cores distorcidas).

### Teclas e caderno
- **Não há modo de combate nem hotbar.** O jogador está sempre pronto para lutar (`INTERFACE_COMBATE.md`).
- **Skills** em 1 2 3 Q E R C V e no botão direito; no Alt também, em classe sem esquiva. Cada tecla leva até duas: solta a primeira e, enquanto ela recarrega, a segunda. A tecla acende quando a skill dela aproveita o estado do alvo.
- **Cinto:** Z X 4 5 usam o item com um toque, sem trocar de mão. **F** fala, abre e colhe, com a ferramenta certa indo à mão sozinha.
- **Caderno** (Tab): personagem, mochila, atributos, skills, teclas e diário, no lugar do inventário do Minecraft.
- No criativo, tudo do Minecraft continua.

### PvP
*Em aberto.*

---

## 9. Naturezas e afinidades

Em vez de elementos clássicos, cada mob tem uma **natureza**.

### 9.1 Naturezas
| Natureza | O que é |
|---|---|
| **Bestial** | Fauna, feras, predadores |
| **Humanoide** | Bandidos, piratas, soldados, cultistas |
| **Construto** | Guardiões e máquinas arcanas do Império |
| **Espiritual** | Espíritos de lugares, do clima, ancestrais |
| **Elemental** | Seres de fogo, gelo, terra, tempestade |
| **Feérico** | Criaturas da floresta, alheias ao bem e ao mal |
| **Corrompido** | Algo **deste mundo tocado pela Mácula**: vítima, infecção, sem vontade própria |
| **Abissal** | Algo que **sempre foi do outro lado do Véu**: tem vontade e intenção (patronos do Ocultista) |
| **Sagrado** | Os Imutáveis |

> Corrompido é **o doente**; Abissal é **quem vem de onde a doença vem**.

### 9.2 Natureza primária e secundária
- Cada mob tem **1 ou 2 naturezas**: a primária pesa por inteiro, a secundária pela metade.
- Se uma skill é forte contra uma e fraca contra a outra, os efeitos quase se anulam.
- A natureza dupla **conta história:** mostra o que a criatura era e o que virou.

Exemplos: lobo corrompido (Bestial / Corrompido), paladino imutável (Sagrado / Humanoide), guardião de cristal (Construto / Sagrado), fantasma de vila caída (Espiritual / Corrompido), cultista possuído (Humanoide / Abissal).

### 9.3 Regras de balanceamento
- **Resistência, nunca imunidade.** Matchups ruins são difíceis, nunca impossíveis.
- **A afinidade vale para a propriedade da skill, não para a classe.** Um golpe sagrado contra um Imutável perde força; o ataque básico de arma funciona normalmente.
- **Toda classe tem um kit neutro:** ataques básicos e algumas skills sem propriedade.
- **Números moderados:** cerca de 25 a 40% de redução ou bônus.

### 9.4 Matchups (resumo)
| Natureza | Resiste a | Vulnerável a |
|---|---|---|
| Bestial | Venenos do Ladino (feras grandes) | Caçador, Armadilheiro |
| Humanoide | — | Ladino, Duelista (controle e medo) |
| Construto | Veneno e sangramento; medo e ilusão | Guerreiro, Elementalista (trovão) |
| Espiritual | Dano físico | Clérigo, Xamã |
| Elemental | Skills do mesmo elemento | Arcanista (dano arcano sem elemento), elemento oposto |
| Corrompido | Necromante (absorve o poder dele) | Inquisidor, Sacerdote |
| Sagrado | Skills sagradas (Clérigo, Inquisidor) | Feiticeiro, Ocultista, Cavaleiro das Trevas |
| Abissal | Skills de pacto do Ocultista | Paladino, Inquisidor |
| Feérico | *A definir* | *A definir* |

---

## 10. Classes

### 10.1 Princípios
- **Aprendiz → classe base → evolução** (modelo Ragnarok / MapleStory). Todo personagem começa como **Aprendiz**, sem classe e sem skill: os primeiros níveis são quests que ensinam o mundo e as mecânicas básicas. Por volta do **nível 5**, uma quest de classe abre a classe base escolhida; a evolução vem no nível 20, junto com o fim do Ato 1 (o Campeão Caído, também nível 20; decidido em 2026-12-27). Plano do Mago em `docs/CLASSES_MAGO.md`.
- **Pontos de skill** (3 por nível, a partir da classe base) são separados dos **pontos de atributo**. Cada rank de uma skill melhora alguma coisa; alguns ranks são **marcos** que mudam o comportamento. Árvore com pré-requisitos: as skills da classe base destravam as da evolução.
- **Skills básicas** chegam com o nível.
- **Skills-assinatura** vêm de questline, mestre escondido, santuário ou descoberta, criando uma relação da classe com o mundo.
- Para o primeiro protótipo: **2 ou 3 classes base**.
- O número de evoluções por classe ainda está desbalanceado; tratar depois.

### 10.2 Visão geral
| Base | Evoluções |
|---|---|
| Guerreiro | Paladino / Cavaleiro das Trevas / Berserker |
| Mago | Elementalista / Arcanista |
| Feiticeiro | Necromante / Ocultista |
| Clérigo | Sacerdote / Monge / Inquisidor |
| Caçador | Arqueiro / Armadilheiro / Batedor |
| Ladino | Assassino / Duelista / Sombra |
| Circense | Bardo / Cartomante |
| Druida | Xamã |
| Domador | Senhor das Feras |

### 10.3 Detalhes

#### Guerreiro
**Ideia:** linha de frente; aguenta e protege. **Mecânica:** stamina (sem recurso próprio), bloqueio com escudo e maestrias de arma; três ramos que dão uma prévia de cada evolução. Spec: `CLASSE_GUERREIRO.md` (2026-12-20). A **Fúria** é só do Berserker.
- **Paladino:** protetor sagrado; auras que protegem o grupo, golpes que curam aliados. *Introdução:* um **juramento** (proteger os fracos, nunca recuar, nunca mentir...). O voto muda o bônus; quebrá-lo tem consequência.
- **Cavaleiro das Trevas:** troca vida por poder; ao morrer **vira espectro** e pode renascer. *Introdução:* uma **armadura amaldiçoada que fala**. Você a domina ou ela te domina.
- **Berserker:** recurso **Fúria**, acumulada ao receber e causar dano; quanto menos vida, mais dano; fica imparável por alguns segundos. *Introdução:* prova de sobrevivência com os clãs do norte.

#### Mago
**Ideia:** magia frágil e poderosa. **Mecânica:** mana, conjuração interrompível e árvore de skills com pré-requisitos. O Mago tem os dois lados, **skills elementais** de **terra, fogo, ar e água** (cada uma com seu jeito, não só projéteis) e **skills arcanas**, e o que ele investe na primeira classe decide qual evolução fica aberta: os pré-requisitos da segunda classe estão na árvore do Mago. A **Barreira Arcana** é das duas linhas.
- **Elementalista:** **controle de grupo e dano em área**, o mais forte dos dois nisso. **Combina elementos**: um elemento deixa um estado no alvo (molhado, queimando, congelado...) e outro o aproveita (água + terra = lamaçal; congelado + impacto de terra = estilhaçar). Trocar de elemento é o jeito de dar dano; o spam de um elemento só rende pouco. Aprofunda os quatro elementos do Mago e acrescenta **gelo, trovão e gravidade** (gravidade nas skills de topo). Do antigo Sábio herda a **zona anti-magia** (controle do terreno). *Introdução:* cada elemento é aprendido num **santuário espalhado pelo mundo**; as skills de topo vêm só por quest. *Paleta:* a cor de cada elemento.
- **Arcanista:** o duelista dos magos: **dano forte num alvo só**, algum dano em grupo (menos que o Elementalista) e **utilidade**. Magia pura, **sem elemento** (passa pela afinidade elemental do alvo). **Ressonância**: as skills arcanas acumulam carga e as grandes a consomem. Runas e selos no chão. Do antigo Sábio herda **dissipar buffs, refletir feitiços e revelar fraquezas**. *Paleta:* branca e rúnica, mágica, distinta das cores dos elementos. *Introdução:* biblioteca antiga, enigmas, livros perdidos.

#### Feiticeiro
**Ideia:** magia proibida; poder com preço. **Mecânica:** algumas skills custam **vida ou corrupção**; especialista em debuffs, inclusive de visão.
- **Necromante:** levanta como servos temporários os mobs que acabou de matar; drena vida; usa cadáveres como recurso. *Introdução:* uma mãe pede que você traga o filho morto de volta (o Império em miniatura).
- **Ocultista:** **pactos com entidades abissais**; o patrono escolhido muda o conjunto de skills (maldições, ilusões, cegueira, sussurros). *Introdução:* ouvir vozes perto do Vazio e segui-las.

#### Clérigo
**Ideia:** fé como arma e escudo. **Mecânica:** **Fé**, gerada por ações do papel da classe.
- **Sacerdote:** cura, barreiras, purificação de debuffs, ressurreição.
- **Monge:** corpo a corpo sem armadura pesada, **combos de golpes** e esquiva. *Introdução:* mosteiro isolado nas montanhas, provas de disciplina.
- **Inquisidor:** dano sagrado contra corrompidos; marca alvos para "julgamento". *Introdução:* entra na Inquisição e decide sobre culpados que talvez não sejam culpados.

#### Caçador
**Ideia:** paciência, preparo, distância. **Mecânica:** **marcar a presa** e **rastrear** (pegadas e trilhas).
- **Arqueiro:** tiros carregados, chuva de flechas, flechas especiais (explosiva, gelo, corda).
- **Armadilheiro:** prepara o campo: armadilhas de lama, rede, espinhos, explosivas.
- **Batedor:** mobilidade (gancho, saltos), reconhecimento, ver invisíveis, completar o bestiário mais rápido.

#### Ladino
**Ideia:** decidir a luta antes de ela começar. **Mecânica:** furtividade, venenos, **pontos de combo**.
- **Assassino:** dano explosivo pelas costas; execução.
- **Duelista:** **aparar e contra-atacar**; foco em 1 contra 1.
- **Sombra:** teleporte entre sombras, clones ilusórios, escuridão em área.

#### Circense
**Ideia:** performance, carisma e caos. **Mecânica:** **acrobacia**: movimentos encadeados carregam uma barra de "espetáculo" que potencializa as skills.
- **Bardo:** **canções** que buffam o grupo e debuffam inimigos. *Introdução:* canções **colecionadas** em tavernas, ruínas e com NPCs; cada uma conta um pedaço da lore.
- **Cartomante:** usa **um baralho**: compra cartas aleatórias, efeito depende da carta. *Introdução:* cartas encontradas no mundo e dropadas por bosses; o jogador **monta o deck**.

#### Druida
**Ideia:** a natureza como forma, não como magia. **Mecânica:** **transformação** em criaturas com bônus próprios (lobo: velocidade e matilha; urso: tanque; corvo: planar e reconhecimento; aranha: escalar e venenos).
- *Introdução das formas:* aprende formas novas **estudando criaturas no bestiário**.
- O Círculo do Ciclo nasceu nas florestas colossais, mas tem bosques em todas as regiões.
- **Xamã:** totens, espíritos ancestrais, clima (chuva, raio, névoa). *Introdução:* **peregrinação ao norte** para ser aceito pelos espíritos ancestrais; a viagem e as provas são a questline. Na lore, o ramo mais antigo do Círculo: os druidas estudam a natureza viva, os xamãs lembram que ela também tem os mortos.

#### Domador
**Ideia:** um vínculo, não uma ferramenta. **Mecânica:** um **mascote de combate** que evolui, ganha skills e pode ser trocado entre os capturados.
- *Introdução:* o **filhote de uma besta ferida** que se torna o primeiro mascote.
- **Senhor das Feras:** sinergias com o mascote (ataques combinados, buffs compartilhados, trocar de lugar, montar o mascote em combate) e captura de criaturas mais fortes e raras.

---

## 11. Atributos e equipamento

### Atributos
**FOR, AGI, INT, VIT, DES, SOR** (modelo clássico), modificando atributos do jogo.

*Técnico:* sistema de Attributes do Minecraft com atributos próprios registrados.

### Tipos de armadura
| Tipo | Classes | Profissão |
|---|---|---|
| Tecido | Mago, Feiticeiro, Clérigo | Alfaiataria |
| Couro | Ladino, Caçador e classes ágeis | Couraria |
| Placas | Guerreiro, Paladino | Ferraria |

O couro não é "armadura ruim": é a armadura de endgame das classes ágeis.

---

## 12. Progressão e grind

- **Nível e classe** com XP próprio.
- **XP de profissão separado** do XP principal.
- **Bestiário:** matar uma espécie revela fraquezas e dá bônus permanentes contra ela. Também libera formas do Druida.
- **Loot com raridade e afixos** (prefixos e sufixos aleatórios). *Técnico: Data Components.*
- **Sets de equipamento** ligados a regiões ou dungeons.
- **Bosses de mundo** com respawn, evento público e drops específicos.
- **Desafios opcionais** suportados por lore: modo hardcore em dungeons, torre infinita, arena.
- **Profissões como grind:** equipamentos, poções e evoluções que exigem domínio de uma profissão.
- **Ecos** como dungeons de grind.

---

## 13. Morte, sanidade e corrupção pessoal

### Morte
- Consequência leve: **perde parte da XP**.
- **Não perde itens** *(perda parcial ainda em aberto)*.
- **Espectro ao morrer** é exclusivo do Cavaleiro das Trevas.

### Sanidade
- Existe nas **Terras do Vazio** e em zonas de endgame e corrompidas.
- Efeitos: assombrações, ilusões de som, coisas que aparecem e somem, mobs falsos.
- Recuperada em acampamentos e locais seguros.

### Corrupção pessoal
- Ligada a **trilhas de história e de classe**.
- Pode tornar o jogador **temido por NPCs** ou **caçado por mobs**.

### Itens amaldiçoados
Dão poder com efeitos colaterais.

---

## 14. Profissões

### Lista
**Coleta**
- **Mineração:** minérios e pedras de nós regenerativos.
- **Herbalismo:** ervas e flores para alquimia e culinária.
- **Lenhador:** madeiras, inclusive raras.
- **Pesca:** ingredientes, materiais de alquimia, garrafas com rumores e mapas de tesouro.

**Produção**
- **Ferraria:** armas e armaduras de placas.
- **Couraria:** armaduras de couro; inclui esfolar mobs.
- **Alfaiataria:** armaduras de tecido, bolsas e mochilas.
- **Alquimia:** poções, elixires, venenos, óleos para armas.
- **Culinária:** comida com buffs temporários (não existe fome).
- **Encantamento Rúnico:** runas aplicadas a equipamentos.

**Conhecimento**
- **Cartografia:** mapas de tesouro e de regiões não exploradas.
- **Arqueologia:** escavação de relíquias, lore, itens antigos.

**Para depois**
- **Engenharia:** balão próprio, mecanismos para casas, equipamento de cerco para guilda.

### Regras
- **Interdependência:** ferraria precisa de mineração; encantamento rúnico precisa de materiais de várias fontes; alquimia precisa de herbalismo e pesca.
- **Nenhuma profissão pode quebrar a economia.**
- **Receitas dadas e descobertas:** algumas são ensinadas ou compradas (e comercializáveis entre jogadores), outras só por experimentação, pergaminhos ou mestres escondidos.
- **Estações de crafting próprias** com interface própria.
- **Nós de recurso regenerativos** com spawn semi-aleatório dentro de uma região: o jogador aprende uma área, não uma coordenada.

---

## 15. Construção e território

- **O mundo é protegido por padrão:** não se quebra nem se coloca bloco fora de áreas permitidas.
- **Lotes com escritura:** comprados ou conquistados, com construção livre dentro. A casa pode ter estações da profissão do jogador.
- **Forja (e outras estações) para alugar** na cidade para quem não tem terreno.
- **Fortalezas de guilda** como conteúdo de endgame *(a detalhar)*.

### Acampamento temporário
Dormir não passa a noite em multiplayer, então o acampamento tem outros usos:
- **Ponto de respawn temporário** em regiões hostis.
- **Zona segura contra o bioma:** aquecer na tundra, recuperar sanidade no Vazio.
- **Estações de campo:** cozinhar, reparar, preparar poções.
- **Bônus de descanso:** deslogar no acampamento ou numa estalagem dá XP bônus na volta.
- **Ponto de reunião:** membros da party podem viajar até ele.

*Técnico:* cancelar quebra e colocação de blocos fora das claims; claims salvas por região; nós de recurso como block entities com timer.

---

## 16. Pets, mascotes, montarias e transporte

### Vocabulário
| Termo | O que é | Quem tem |
|---|---|---|
| **Mascote** | Companheiro de **combate**; evolui, ganha skills; algumas espécies servem de montaria | **Domador** |
| **Invocação** | Criaturas conjuradas | **Feiticeiro** (Necromante, Ocultista) |
| **Pet** | **Utilitário**: baú ambulante, coletor de itens, buff leve, cura leve | Todas as classes |
| **Montaria** | Transporte; evolui de filhote a adulto a forma ancestral | Todas as classes |

- **Captura e doma de mascotes** é exclusiva do Domador, inclusive de mobs fortes e raros do mundo e de criaturas exclusivas de quests difíceis.
- Pets e montarias podem vir de domesticação, quests ou mobs específicos.
- **Montarias por região:** lagarto de areia no deserto, alce na tundra, grifo e wyvern no endgame.

### Voo
- **Dificultado, não proibido:** nada de parede invisível.
- Correntes de ar que empurram ou derrubam, tempestades nas montanhas, predadores aéreos, névoa corrompida que causa dano em altitude.

### Transporte de mundo
- **Transporte pago entre cidades** (às vezes caro): carruagens, barcos com rotas, navio voador, balão. Com **conteúdo no trajeto** (ataques, NPCs com quests a bordo).
- **Pedras de teleporte (waypoints)** que precisam ser descobertas antes de usar.
- **Balão próprio** (engenharia, depois): lento, gasta combustível, vulnerável, pousa só em plataformas, sofre com as correntes. Mais conquista de status do que atalho.
- Tom medieval: sem veículos modernos.

---

## 17. Economia e comércio

- **Comércio entre jogadores** é central.
- O **Arquipélago** é o hub de comércio, com leilões.
- **Escoadouros de dinheiro** (ex.: aluguel de estações, transporte pago) para segurar a inflação.
- Receitas comercializáveis fazem parte da economia.
- Nenhuma profissão pode inflacionar tudo.

---

## 18. Ferramentas de GM / builder

### Princípio
Todo conteúdo é salvo como **arquivo de dados**. As ferramentas dentro do jogo são editores desses arquivos.

### Fases
1. **Agora:** edição direta nos arquivos de dados do servidor; o jogo só lê.
2. **Depois:** interfaces dentro do jogo para as operações que mais gerarem atrito no dia a dia.
3. **Por último:** editores completos de diálogo e quest (dentro do jogo ou num editor web fora dele).

### Ferramentas previstas
- **Modo GM** (por permissão): mostra o invisível (zonas de spawn, nós de recurso, covis adormecidos, regiões do diretor) e permite construir no mundo protegido.
- **Editor de NPC:** aparência, função (mercador, guarda, quest giver, treinador), facção, **rotina diária**, diálogo.
- **Editor de diálogo:** árvore com **condições** (flags, reputação, classe, etapa de quest) e **ações** (dar item, iniciar quest, mudar reputação, ativar flag).
- **Editor de quest:** etapas, objetivos, recompensas, pré-requisitos, consequências. Modelo de história (fatos,
  grafo derivado, verificador, cânone): ver `docs/HISTORIA_MODELO.md`.
- **Editor de mob:** modelo, naturezas, atributos, skills, comportamento, loot.
- **Ferramenta de zonas:** varinha para desenhar regiões (protegida, lote, efeito de bioma, turbulência, região do diretor, área de spawn).
- **Editor de loja e de nós de recurso.**
- **Painel ao vivo:** mudar estado de região, disparar evento, spawnar boss de mundo, ver progresso dos jogadores.

---

## 19. Em aberto

- [ ] A catástrofe da **Grande Perda** (praga, guerra...).
- [ ] Nome e natureza da **entidade abissal** por trás da Mácula.
- [ ] Nomes definitivos dos reinos, cidades e povos não humanos.
- [ ] Balanceamento do número de evoluções por classe (Druida e Domador têm uma só; Mago, Feiticeiro e Circense têm duas).
- [ ] Afinidades da natureza **Feérico**.
- [ ] **PvP**: se existe, onde e com quais regras.
- [ ] Perda parcial de itens na morte.
- [ ] Fortalezas de guilda e cercos.
- [ ] Diretor com duas forças (corrupção e cristalização).
- [ ] Engenharia.
- [x] Mapa macro: posição das regiões e distribuição de dificuldade (2026-11-30, [`ATO_1.md`](ATO_1.md)).
- [ ] Escopo do primeiro protótipo jogável (uma cidade, uma região, 2–3 classes, uma profissão, um covil dinâmico).

---

## 20. Glossário

| Termo | Significado |
|---|---|
| **Véu** | Fronteira entre os vivos e o que vem depois; guarda a memória dos mortos |
| **Fenda** | O rasgo no Véu causado pela Grande Lembrança |
| **Mácula** | O que vaza da Fenda; devora memória e forma |
| **Imutáveis** | Memórias dos mortos cristalizadas em corpo; sagrados, idealizados, incapazes de mudar |
| **Ecos** | Memórias fortes presas no mundo; instâncias e dungeons |
| **Grande Lembrança** | O ritual imperial que trouxe os mortos de volta |
| **Primeiro Santo** | Figura fundadora da Igreja da Chama; na verdade, o Imperador |
| **Esquecidos** | Culto que vê a Mácula como libertação |
| **Diretor** | Sistema que distribui a pressão da ameaça pelo mundo |
| **Phasing** | NPCs visíveis só para quem está numa etapa da história |
| **Mascote / Pet / Montaria / Invocação** | Ver [seção 16](#16-pets-mascotes-montarias-e-transporte) |
