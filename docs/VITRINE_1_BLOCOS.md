# Vitrine 1 (Campina do Reino): blocos pedidos à forja

> Pedido da construção do mundo para a forja de blocos (`art/forge/block`). Cada ficha diz **para que o bloco
> serve, o que deve transmitir, como deve ser e onde costuma errar**. Rascunho de 2026-11-26, para discutir.
> O conceito da vitrine está em [`VITRINE_1_CAMPINA.md`](VITRINE_1_CAMPINA.md).
>
> **Corte de 2026-11-26:** os blocos cúbicos de material (pedra, tábua, telha, chão, folha, tronco, flor
> comum) saíram e ficam com o vanilla; a identidade vem da paleta vanilla e, depois do E2, de uma retextura.
> A forja faz só blocos com forma ou de lore. A lista que vale, em ordem, e a paleta vanilla estão em
> [`MESA_BLOCOS_LOTES.md`](MESA_BLOCOS_LOTES.md). As fichas dos blocos cortados ficam aqui só como referência
> de intenção (cor, desgaste) para escolher os blocos vanilla e para a retextura.

## 0. Para o agente que vai fazer estes blocos

**A fronteira.** A forja faz **um bloco** (mesmo com modelo 3D: fole, bigorna, letreiro). Qualquer arranjo de
vários blocos (chaminé, carroça, lareira, fonte, estátua, roda d'água) é da construção do mundo e **não** entra
aqui. Quando um objeto grande precisa existir, a forja entrega as peças e a construção monta.

**O lugar.** O Reino central é feudal, rural e próspero, mas gasto. É a zona inicial do jogo: uma capital com
castelo, catedral e Guilda dos Aventureiros, uma vila pastoril, sítios espalhados, rio e lagos, e ruínas do
Antigo Império aparecendo no meio do campo. A Igreja manda muito; casas nobres disputam poder.

**Paleta do Reino (todas as fichas puxam daqui):**
- pedra: calcário claro, quente (creme acinzentado), nunca cinza frio de pedregulho vanilla;
- reboco: caiado, branco-creme, sujo embaixo;
- madeira estrutural: carvalho escuro, quase marrom-café;
- madeira de móvel e piso: carvalho médio, mel;
- telhado: terracota queimada (comum), ardósia azul-acinzentada (rico ou sagrado), palha dourada-acinzentada
  (camponês);
- ferro: preto-azulado com bordas gastas mais claras; latão só em objeto de valor (balança, castiçal);
- tecido: cores de tingimento natural e desbotado (vermelho garança, azul pastel, verde musgo, ocre).

**Como os blocos serão vistos.**
1. **De cima, pelo mapa isométrico da mesa**, como o mapa do Wynncraft. Telhados, chão e copas são o que
   aparece. Por isso telha, calçamento e folha são P1.
2. **No jogo, a 4 a 16 blocos.** Vale o checklist do [`RECEITAS.md`](../art/forge/block/RECEITAS.md):
   silhueta primeiro, um ponto focal, contraste de material, desgaste só nas bordas.

**Barra de qualidade.** O lote C levou nota 5-6 ("limpo, mas básico"). O alvo é caráter de mod de construção
(Chisel, Macaw's, Supplementaries): cada bloco tem que ter **uma ideia** própria, não só uma textura limpa.

**A regra da cidade viva.** Cada estabelecimento tem um **objeto assinatura** que só existe nele e que se vê
de fora ou da porta. É ele que diz ao jogador "aqui mora um ferreiro" antes de qualquer NPC.

**Legenda:**
- ✔ = já existe na forja.
- Prioridade: **P1** = sem isso não há vitrine; **P2** = é o que dá vida; **P3** = capricho.
- Os tipos são os da forja: `cube_all` (+ `family`), `shape`, `pillar`, `beam`, `connected`, `ctm`,
  `climber`, `plant`, `node`. "Tipo novo" = a forja ainda não tem (ver seção 7).

---

## 1. Base do Reino (aparece em todas as construções)

### Pedra de fundação · `kingdom_fieldstone` · `cube_all` + família (muro, escada, laje) · P1
- **Para quê:** soco das casas (as 1 a 3 primeiras fileiras), muros de divisa de campo, poços, pontes rústicas,
  base de moinho. É a pedra "do povo".
- **Transmitir:** pedra catada no campo e assentada à mão; firme, velha, sem esquadro.
- **Forma:** pedras irregulares de 3 a 7 px, arredondadas, de tamanhos misturados; junta funda e larga (um tom
  escuro da própria pedra, não preto). Lascas raras.
- **Variantes (3):** limpa; com musgo verde-oliva só na parte de baixo das pedras (mais perto do chão); uma com
  uma pedra mais escura, de outra cor, encaixada.
- **Cuidado:** não pode virar o pedregulho vanilla. Ele é cinza e granuloso; esta é creme e pedra a pedra. O
  muro da família é muito usado em divisa de pasto: tem que ficar bonito comprido.

### Cantaria aparelhada · `kingdom_ashlar` · `cube_all` + família (escada, laje, muro, laje vertical) · P1
- **Para quê:** igreja, catedral, castelo, muralha da capital, casas ricas e portais. É a pedra "do poder".
- **Transmitir:** obra de pedreiro, cara, ordenada; a mesma pedra da fundação, só que cortada.
- **Forma:** blocos retangulares regulares, 2 fiadas por bloco (8 px), juntas finas e desencontradas; face
  quase lisa com leve picotado de cinzel.
- **Variantes (3):** limpa; com uma fiada mais gasta; com mancha de escorrimento de chuva (vertical, sutil).
- **Cuidado:** precisa contrastar com a fundação (mais clara e lisa) e combinar com ela. Lado a lado, a casa
  rica tem a cantaria em cima da mesma fundação.

### Moldura de cantaria · `kingdom_ashlar_trim` · `beam` + `pillar` · P2
- **Para quê:** cunhais (quinas de pedra), pilastras, vergas de porta e janela, cornija sob o telhado de
  prédio de pedra.
- **Forma:** como coluna e viga, mas de seção quadrada com chanfro e uma moldura simples (um friso). As
  pontas (`end_a`/`end_b`, `top`/`base`) têm um ressalto.
- **Cuidado:** é o que tira a "cara de caixa" das fachadas de pedra. Encaixe limpo com a cantaria.

### Reboco da vila ✔ · `town_plaster` · `cube_all` · P1
- **Já existe** com 3 variantes. **Falta uma variante descascada:** uma placa de reboco caída mostrando a
  pedra de fundação ou tijolo por baixo, com borda irregular. Ela deve ser rara (peso baixo), para quebrar
  paredes grandes.

### Enxaimel ✔ · `half_timber` · `ctm` · P1
- **Já existe.** Conferir para a vitrine: padrões em X, em diagonal e em "K" para fachadas de 3 a 7 blocos;
  emenda limpa com a viga e a coluna escuras. É a assinatura visual das casas da capital.

### Viga e coluna de tora escura ✔ · `dark_log_beam` / `dark_log_pillar` · P1
- **Já existem.** Usadas em toda estrutura: esqueleto de enxaimel, beirais, varandas, palafitas (ver 2.1).

### Tábua do Reino · `kingdom_plank` · `cube_all` + família (escada, laje, cerca, portão) · P1
- **Para quê:** pisos internos, forros, paredes de celeiro, mobília construída, varandas, píeres.
- **Transmitir:** madeira boa e cuidada, cor de mel.
- **Forma:** 4 tábuas de 4 px, um corte por tábua desencontrado, veio contínuo e suave, pregos discretos nas
  pontas.
- **Variantes (3):** só seed de tom e um nó numa delas.
- **Cuidado:** não pode ficar igual ao carvalho vanilla; um tom mais quente e menos alaranjado.

### Tábua gasta · `kingdom_plank_worn` · `cube_all` + família · P2
- **Para quê:** taverna, celeiro, casas pobres, docas.
- **Forma:** a mesma tábua mais escura e cinzenta, com veio aberto, uma tábua mais curta remendada e manchas
  de umidade.
- **Cuidado:** tem que ler como a mesma madeira, envelhecida, e não como outra espécie.

### Telha de barro · `kingdom_roof_tile` · `cube_all` + família (escada, laje) · P1
- **Para quê:** telhado de casas comuns e oficinas, e da maior parte da capital. **É o bloco mais visto do
  mapa de cima: define a cor do Reino.**
- **Transmitir:** casa de gente trabalhadora, quente, antiga, com telhado de muitas chuvas.
- **Forma:** fileiras horizontais de telha capa-canal, 4 fileiras por bloco; cada fileira faz sombra na de
  baixo; ondulação das capas visível (alternância de claro e escuro a cada 2-3 px).
- **Cor:** terracota queimada, do laranja-tijolo ao marrom-avermelhado, com telhas soltas mais claras.
- **Variantes (3):** normal; com 1-2 telhas trocadas (outra cor, remendo); com musgo nas canaletas.
- **Cuidado:**
  - na escada (telhado inclinado), as fileiras correm no sentido da água;
  - de longe não pode virar xadrez nem faixa repetida (QA de repetição 16);
  - precisa de contraste forte contra o reboco branco.

### Telha de ardósia · `kingdom_slate_roof` · `cube_all` + família (escada, laje) · P1
- **Para quê:** igreja, catedral, castelo, guilda, solares. Marca no mapa de cima "aqui é importante".
- **Forma:** escamas pequenas desencontradas (meia-escama por fileira), cinza-azulado com brilho úmido na
  borda de cima de cada escama.
- **Variantes (2):** normal; com algumas escamas mais escuras ou quebradas.
- **Cuidado:** não pode virar a ardósia profunda vanilla (deepslate). Mais azul, mais clara, escama visível.

### Colmo · `kingdom_thatch` · `cube_all` + família (escada, laje) · P1
- **Para quê:** telhado dos sítios, casas camponesas, celeiros, galinheiros. É o "rural" do mapa de cima.
- **Transmitir:** palha grossa amarrada em feixes; aconchegante e meio desgrenhada.
- **Forma:** fios verticais de palha em feixes, com franja na borda da laje e da escada; dourado em cima,
  acinzentado embaixo (palha velha).
- **Variantes (2):** nova (mais dourada); velha (cinza, com musgo).
- **Cuidado:** não pode virar o fardo de feno vanilla. Fio mais fino e ordenado, cor menos amarela.

### Janela de caixilho · `kingdom_window` · `ctm` · P1
- **Para quê:** todas as casas. Janelas largas emendam numa só.
- **Forma:** vidro em losangos (chumbo escuro), caixilho de madeira escura na borda; o vidro levemente
  esverdeado com reflexo de 1 px.
- **Comportamento:** emenda na horizontal e na vertical (o caixilho some entre blocos vizinhos).
- **Cuidado:** de dentro para fora tem que dar para ver; de fora, à noite, combina com luz quente atrás.

### Persiana · `kingdom_shutter` · `shape` (parede) · P2
- **Para quê:** ladeia as janelas e dá cor às fachadas brancas.
- **Forma:** folha de tábuas verticais com travessa em Z, dobradiças de ferro; pintada (verde musgo,
  vermelho garança, azul pastel) e descascada nas bordas.
- **Variantes:** 3 cores; aberta (encostada na parede) e fechada.
- **Cuidado:** a cor é o ponto focal. Desbotada, não saturada.

### Floreira de janela · `window_flower_box` · `shape` (parede) · P2
- **Para quê:** vida nas fachadas da capital e da vila; mostra "aqui mora gente".
- **Forma:** caixote de tábua sob a janela, flores em cima e ramos pendentes pela frente.
- **Variantes (3):** combinações de cor (vermelho e branco, amarelo e azul, só verde com ervas).

### Topo de chaminé · `chimney_cap` · `shape` (chão) · P1
- **Para quê:** coroa de toda chaminé (o corpo é feito com blocos pela construção). **Casa com fumaça é casa
  habitada.**
- **Forma:** anel de tijolo com aba de pedra, boca escura com fuligem, telhadinho de 2 águas opcional.
- **Comportamento:** solta **fumaça** contínua e lenta (partícula).
- **Variantes:** com telhadinho e sem.
- **Cuidado:** a fumaça é o que se vê de longe. A peça em si é discreta.

### Lanterna de parede ✔ · `wall_lantern` · P1
- **Já existe.** É a luz padrão das fachadas.

### Lampião de rua · `street_lamp` · tipo novo (2 blocos de altura) ou dois blocos · P2
- **Para quê:** iluminar ruas e praça da capital à noite.
- **Forma:** poste de ferro fino com base de pedra, braço em voluta e lanterna pendurada (mesmo desenho da
  lanterna de parede, para formar família).
- **Luz:** 14, com vidro aceso.

### Calçamento de rua · `kingdom_cobble_street` · `cube_all` · P1
- **Para quê:** ruas e praças da capital. **Segundo bloco mais visto de cima.**
- **Forma:** pedras arredondadas de 3-5 px, juntas de terra escura, algumas pedras afundadas mais escuras.
- **Variantes (3):** com tufos de grama na junta numa delas.
- **Cuidado:** de cima tem que desenhar a rua sem virar ruído. A versão gasta (abaixo) faz a transição para a
  terra.

### Calçamento gasto · `kingdom_cobble_worn` · `cube_all` · P2
- **Para quê:** vila pequena e borda das ruas da capital, onde o calçamento vira terra.
- **Forma:** o mesmo calçamento com pedras faltando, terra e capim aparecendo.

### Terra batida de caminho · `kingdom_dirt_path` · `cube_all` · P1
- **Para quê:** estradas entre sítios, trilhas, terreiro das fazendas.
- **Forma:** terra compactada com dois sulcos de roda (só numa variante), pedrisco solto e marcas de casco.
- **Cuidado:** os sulcos não podem desenhar grade quando a estrada faz curva. Variante com sulco rara, ou um
  `ctm` que siga a direção.

### Porta do Reino · `kingdom_door` · tipo novo (porta) · P2
- **Para quê:** as portas são a "cara" de cada casa.
- **Variantes:**
  - **casa:** tábuas verticais, dobradiças longas, postigo;
  - **reforçada:** cravos de ferro e travessas, para castelo, guarda e tesouro;
  - **dupla de igreja:** em arco, entalhada, com o símbolo da Igreja.
- **Cuidado:** vanilla não tem porta "rústica de verdade". É uma das peças que mais mudam a sensação da rua.

### Letreiros de ofício · família de `shape` (parede) · P1
- **Para quê:** **dizer a função de cada casa de longe.** É a peça mais importante da cidade viva.
- **Forma:** o mesmo braço de ferro e a mesma tábua da placa de ferreiro ✔; muda só o emblema (silhueta
  larga, legível a 6 blocos).
- **Emblemas pedidos:**
  - taverna: caneca com espuma;
  - estalagem: cama, ou chave grande;
  - boticário: frasco redondo;
  - mercador: balança;
  - coureiro: pele esticada;
  - padaria: pão;
  - guilda: escudo com espadas;
  - templo: símbolo da Igreja (a definir);
  - moleiro: saco com mó;
  - alfaiate: tesoura.
- **Cuidado:** um emblema por silhueta, formas largas. A lição da bigorna vale para todos.

### Quadro de recados · `notice_board` · `shape` (parede), de preferência 2 de largura (tipo novo ou `connected`) · P1
- **Para quê:** **onde as quests aparecem.** Fica na taverna, na guilda, na praça e em alguns sítios.
- **Forma:** moldura de madeira com cortiça; 4 a 6 papéis pregados de tamanhos diferentes, um com selo de cera
  vermelho (o ponto focal), um meio rasgado.
- **Variantes:** cheio, meio vazio, com cartaz de "procurado" (silhueta de rosto).
- **Cuidado:** os papéis claros contra a cortiça escura têm que ler de longe. É um ímã para o jogador.

### Hera ✔ · `ivy` · `climber` · P2
- **Já existe.** Usada em ruínas, muros velhos e casas antigas.

---

## 2. Água e margem (o rio é de primeira classe)

> As construções conversam com o rio: casa com metade sobre a água em estacas, palafitas no lago, píer de
> pesca, moinho d'água, ponte de pedra. Estes blocos são as peças dessas cenas.

### Estaca de palafita · `stilt_post` · `pillar` · P1
- **Para quê:** sustentar casas, varandas e píeres sobre o rio e o lago.
- **Forma:** tora roliça (mais fina que a coluna escura), com casca só em partes.
  - `base` e `middle` baixos: molhados, mais escuros, com faixa de limo verde e cracas na linha d'água;
  - `top`: seco, com um anel de ferro ou de corda.
- **Cuidado:** a faixa de limo tem que bater na altura do nível da água. A construção escolhe a parte certa
  para isso.

### Tábua de píer · `pier_deck` · `cube_all` + família (laje, escada) · P1
- **Para quê:** píeres, varandas sobre a água, passarelas entre palafitas.
- **Forma:** tábuas largas e espaçadas (fresta escura entre elas), madeira gasta e cinzenta, pregos
  enferrujados.
- **Cuidado:** a laje é o que mais se usa (passarela). A fresta tem que ler como "dá para ver a água embaixo".

### Poste de amarração · `mooring_post` · `shape` (chão) · P2
- **Para quê:** borda dos píeres; onde se amarra o barco.
- **Forma:** toco grosso com corda enrolada e uma ponta solta caindo para o lado da água.

### Rede de pesca · `fishing_net` · `ctm` ou `shape` (parede) · P2
- **Para quê:** pendurada em parede de casa de pescador e em varal no píer.
- **Forma:** malha de corda em losango, com boias de cortiça e algas presas; semitransparente (vazada).

### Covo de pesca · `fish_trap` · `shape` · P3
- Cesto alongado de vime para pegar peixe, encostado no píer.

### Pedra de margem · `riverbank_stone` · `cube_all` · P1
- **Para quê:** margens rochosas, pé de cachoeira, base de ponte.
- **Forma:** pedra arredondada pela água, mais lisa que a fundação, com limo verde escuro na metade de baixo e
  manchas úmidas.
- **Variantes (3).**

### Cascalho de leito · `riverbed_gravel` · `cube_all` · P2
- **Para quê:** fundo do rio raso e do vau (onde se atravessa a pé). Visto através da água.
- **Forma:** seixos arredondados de cores variadas (creme, cinza, ocre), mais coloridos que o cascalho vanilla.

### Lama de margem · `riverbank_mud` · `cube_all` · P2
- **Para quê:** margens baixas, beira de lago, pasto encharcado.
- **Forma:** barro escuro e molhado, brilho úmido em pontos, marcas de pegada de animal numa variante.

---

## 3. Por estabelecimento

### 3.1 Ferraria (objeto assinatura: o fole ao lado do braseiro aceso)

**Placa de ferreiro ✔ e Mesa de molde ✔** (`smith_sign`, `mold_table`): já existem.

#### Braseiro de forja ✔ · `forge_hearth` · `connected` · P1
- **Feito em 2026-11-28** como peça com forma (leito que emenda, depois a "Cratera" com estados), no lugar do cubo
  desta ficha: ver
  `art/forge/fichas/item_forge_hearth.md`.
- **Para quê:** o coração da ferraria; a construção monta a forja de alvenaria em volta dele.
- **Forma:** topo de carvão em brasa (laranja a amarelo no centro, cinza nas bordas); lados de tijolo
  refratário escurecido.
- **Comportamento:** **luz 12**; faísca e fumaça ocasionais; o topo pulsa devagar (textura animada de 2-4
  quadros), se a forja permitir.
- **Cuidado:** o brilho é o ponto focal da oficina inteira. Visto pela porta, ele chama o jogador.

#### Fole ✔ · `forge_bellows` · `shape` (chão) · P1
- **Feito (2026-11-28):** gota em cavalete que respira (partes móveis); instalado, falta compilar e testar no jogo.
- **Para quê:** o objeto assinatura; encostado no braseiro.
- **Forma:** duas tábuas em forma de gota, couro sanfonado entre elas, bico de ferro apontando para a frente,
  alça em cima.
- **Cuidado:** a silhueta da gota com sanfona tem que ler a 6 blocos. É o que diferencia esta ferraria de "uma
  sala com bigorna".

#### Bigorna do Reino ✔ · `kingdom_anvil` · `shape` · P1
- **Para quê:** o centro da oficina.
- **Forma:** "Ponte": mesa longa de ferro preto-azulado sobre dois pés com um vão no meio, em dois cepos cintados,
  com o selo de latão do martelo na frente; a peça em obra deita sobre a mesa
  (`art/forge/fichas/item_kingdom_anvil.md`).
- **Cuidado:** o vão e o chifre são o que lê "bigorna" de longe; nada de martelo apoiado (é item na mão).

#### Barril de têmpera · `quench_barrel` · `shape` · P2
- **Forma:** barril aberto e baixo com água escura no topo e o cabo de uma lâmina saindo dela; respingos no
  chão.

#### Suporte de ferramentas · `tool_rack` · `shape` (parede) · P2
- **Forma:** tábua com ganchos segurando tenaz, martelo, lima e ferradura. Silhuetas escuras sobre a madeira
  clara.

#### Suporte de armas ✔ · `weapon_rack` · `connected` · P2
- **Para quê:** frente da ferraria e quartel; mostra mercadoria.
- **Forma:** cavalete de madeira com espadas e lanças em pé; emenda em fileira (left/middle/right).

#### Também (P3)
- **Pilha de barras:** `iron_ingot_pile`, `shape`. Lingotes em cruz; 2 tamanhos.
- **Monte de carvão:** `coal_heap`, `shape`. Carvão solto num canto.
- **Pedra de amolar:** `grindstone_wheel`, `shape`. Roda de pedra em cavalete com manivela.

### 3.2 Taverna (objeto assinatura: o balcão com barris deitados)

**Mesa ✔ e Banco ✔** (`tavern_table`, `tavern_bench`): já existem.

#### Balcão do bar · `bar_counter` · `connected` · P1 ✔ (2026-11-28, com canto em L; aguarda teste no jogo)
- **Para quê:** onde fica o taverneiro.
- **Forma:** tampo grosso e escuro, polido no uso (faixa mais clara na borda), frente de tábuas verticais com
  apoio de pé de ferro embaixo; altura de bloco cheio.
- **Cuidado:** emenda em linha. Em L seria ótimo, mas não é obrigatório.

#### Barril deitado · `cask` · `shape` · P1
- **Para quê:** atrás do balcão, empilhados; adega; carroça de mercador.
- **Forma:** barril na horizontal sobre berço de madeira; tampo com torneira de latão e anel de aros escuros;
  frente com número pintado a giz.
- **Variantes:** 2 madeiras (clara e escura).
- **Cuidado:** empilhar 3 em pirâmide tem que ficar bonito. A construção faz isso com blocos vizinhos.

#### Prateleira de garrafas ✔ · `bottle_shelf` · `connected` (parede) · P2
> Instalada em 2026-11-28. A pedido do usuário ficou com **uma** prateleira (com duas as garrafas liam como
> frascos): ficha `art/forge/fichas/item_bottle_shelf.md`.
- **Forma:** duas prateleiras com garrafas verdes e âmbar de alturas diferentes, uma tombada, canecas
  penduradas embaixo.

#### Mesa posta · `table_setting` · `shape` (sobre a mesa) · P2
- **Para quê:** as mesas não ficarem vazias.
- **Forma:** canecas, prato com pão e queijo, vela.
- **Variantes (4):** jantar, só bebida, jogo de dados, restos.

#### Lustre de roda · `wheel_chandelier` · `shape` (teto) · P2
- **Forma:** roda de carroça pendurada por correntes, velas acesas na borda. **Luz 13.**

#### Também (P3)
- **Espeto de assado:** `roast_spit`, `shape`. Carne no espeto entre dois cavaletes, sobre a lareira.
- **Troféu de caça:** `hunting_trophy`, `shape` de parede. Cabeça de cervo com galhada, numa placa.

> O **quadro de recados** (seção 1) fica sempre na taverna.

### 3.3 Igreja e templo (objeto assinatura: o vitral iluminado)

**Vitral ✔** (`stained_glass`): já existe. Falta definir os motivos da Igreja (símbolo, cores sagradas) e
fazer uma rosácea, um padrão `ctm` 3x3 redondo para a fachada da catedral.

#### Banco de igreja · `church_pew` · `connected` · P1
- **Forma:** banco longo de madeira escura, encosto alto com friso entalhado, pontas (left/right) com braço
  curvo. Dá para sentar.

#### Altar ✔ · `altar` · `connected` · P1
- **Forma:** bloco de cantaria com toalha bordada caindo pela frente (com o símbolo da Igreja), dois
  castiçais e um livro aberto.
- **Cuidado:** a toalha é o ponto focal (branco com bordado em ouro velho).

#### Candelabro alto · `tall_candelabra` · `shape` (chão) · P2
- **Forma:** haste de ferro forjado com 3 a 5 velas, cera escorrida. **Luz 12.**

#### Piso de ladrilho · `chapel_tiles` · `ctm` (padrão multibloco) · P2
- **Para quê:** nave da igreja, salão do castelo.
- **Forma:** xadrez de pedra clara e escura em diagonal, ou mosaico que forma um desenho a cada 3x3 blocos.

#### Estandarte da Igreja · `church_banner` · tipo novo (2 de altura) · P2
- **Forma:** tecido longo com o símbolo, franja dourada, haste horizontal no topo.

#### Lápide · `gravestone` · `shape` (chão) · P2
- **Para quê:** cemitério ao lado da igreja da capital e da capela da vila.
- **Variantes (4):** arredondada, em cruz, inclinada, quebrada; todas gastas e com musgo.

#### Também (P3)
- **Púlpito:** `pulpit`. De madeira entalhada.
- **Pia batismal:** `font`. Taça de pedra com água.
- **Sino:** `bell`. De bronze esverdeado, para a torre.

### 3.4 Mercador e mercado (objeto assinatura: a balança de latão)

#### Toldo de feira · `market_awning` · `connected` · P1
- **Para quê:** cobertura das barracas da praça. **De cima, é a mancha de cor do mercado.**
- **Forma:** tecido listrado com borda recortada em ondas, inclinado.
- **Variantes:** vermelho e creme, azul e creme, verde e creme.

#### Caixote de mercadoria · `produce_crate` · `shape` · P1
- **Para quê:** barracas, armazéns, docas, carroças.
- **Forma:** caixote de ripas aberto em cima, cheio.
- **Variantes (6):** maçãs, repolhos, peixe no gelo, rolos de tecido, especiarias coloridas, garrafas na
  palha.
- **Cuidado:** o conteúdo é o ponto focal e tem que ler de cima.

#### Balança · `merchant_scale` · `shape` · P2
- **Forma:** balança de pratos de latão num pedestal, com pesinhos ao lado. Vai no balcão da loja.

#### Saco de grão · `grain_sack` · `shape` · P2
- **Forma:** 2-3 sacos de juta encostados, um aberto mostrando o grão.
- **Variantes:** cereal; farinha branca, com farinha derramada (serve ao moinho).

#### Balcão de loja · `shop_counter` · `connected` · P2
- **Forma:** mais baixo e mais limpo que o do bar, com gavetas e puxadores de latão.

#### Cesto · `wicker_basket` · `shape` · P3
- Cesto de vime com pães, ovos ou ervas.

### 3.5 Boticário (objeto assinatura: a parede de frascos que brilham)

#### Prateleira de frascos · `apothecary_shelf` · `connected` (parede) · P1
- **Forma:** prateleiras estreitas com frascos de tamanhos e cores vivas (verde, âmbar, roxo, azul).
- **Comportamento:** **brilho fraco**, luz 4-6, só nos líquidos. É a mancha de cor que se vê da rua pela
  janela.

#### Ervas secando · `drying_herbs` · `shape` (teto) · P1
- **Forma:** 3 a 4 maços pendurados de cabeça para baixo num cordão, verdes e roxos (lavanda).
- **Uso:** também vai no sítio do eremita ervanário.

#### Também
- **Almofariz:** `mortar_pestle`, `shape`, P2. Pilão de pedra com folhas amassadas.
- **Alambique:** `alembic`, `shape`, P3. Vidro e cobre, com bolhas (partícula).

### 3.6 Curtume e coureiro (objeto assinatura: o couro esticado na armação)

#### Couro esticado · `hide_frame` · `shape` (chão), idealmente 2 de altura · P1
- **Para quê:** pátio do curtume na vila pastoril; vê-se de longe.
- **Forma:** moldura de varas amarradas nos cantos, couro bege-marrom esticado por cordões, bordas
  irregulares.

#### Tanque de curtume · `tanning_vat` · `cube_bottom_top` · P1
- **Para quê:** fileira de tanques no pátio. **De cima, faz um mosaico de cores.**
- **Forma:** borda de pedra com líquido no topo.
- **Variantes:** marrom (tanino), vermelho, azul e amarelo (corantes).

#### Também
- **Peles penduradas:** `hanging_hides`, `shape` de teto, P2. Peles e couros secando numa vara.
- **Banca de coureiro:** `leather_bench`, `shape`, P3. Mesa com faca curva, couro cortado e fivelas.

### 3.7 Fazenda, celeiro e pastagem (os sítios do fazendeiro)

#### Cerca de varas · `rail_fence` · família (cerca, portão) ou `connected` · P1
- **Para quê:** pastos e plantações. **É ela que desenha o retalho do campo visto de cima.**
- **Forma:** varas tortas e descascadas em zigue-zague ou em 2 travessas, amarradas nos postes.
- **Cuidado:** bem mais rústica que a cerca vanilla; precisa ficar bonita em linhas longas e em curva.

#### Espantalho · `scarecrow` · `shape` de 2 blocos de altura · P2 ✔ (2026-11-28, aguarda teste no jogo)
- **Para quê:** o marco de toda plantação; dá personalidade ao sítio.
- **Forma:** cruz de madeira, camisa remendada, cabeça de saco com chapéu de palha, palha saindo das mangas.
- **Variantes:** 2 roupas, e uma com corvo pousado.

#### Cocho · `water_trough` · `connected` · P2
- **Forma:** tronco escavado ou caixa de tábuas com água no topo, sobre pés baixos.

#### Feno solto · `loose_hay` · `shape` (chão) · P2
- **Forma:** monte de feno com forcado espetado; diferente do fardo vanilla.

#### Roda de carroça · `cart_wheel` · `shape` (parede) · P2
- **Para quê:** encostada em paredes de celeiro; e é a peça com que a construção monta carroças.

#### Plantações · `plant` · P2
- Repolho, nabo, cevada e linho (flor azul), para os campos terem cores diferentes do trigo vanilla.
- **De cima, cada cultura é uma faixa de cor do retalho.**

#### Também (P3)
- **Colmeia de palha:** `straw_skep`, `shape`. Cesto de palha em cone sobre um toco, com abelhas (partícula).
- **Ninho de galinheiro:** `nest_box`, `shape`. Caixote com palha e ovos.

### 3.8 Moinho (vento e água)
- **Mó ✔:** `millstone`, `shape`, P2. Pedra redonda grossa com sulcos radiais e furo no centro; deitada ou
  encostada.
- **Engrenagem de madeira:** `wooden_gear`, `shape` de parede, P3. Roda dentada de madeira com cavilhas.

> As pás do moinho e a roda d'água são construção. Se um dia tiverem que **girar**, viram entidade animada.

### 3.9 Guilda dos Aventureiros (objeto assinatura: os troféus de monstros)

#### Brasão da Guilda · `guild_crest` · tipo novo (2x2 na parede) · P1
- **Para quê:** fachada e salão da Guilda; o símbolo dos jogadores.
- **Forma:** escudo grande pintado sobre tábuas, com o emblema da Guilda (a definir), espadas cruzadas atrás.

#### Troféus de monstros · `monster_trophy` · `shape` (parede) · P2
- **Para quê:** a parede de troféus mostra o bestiário. Cada troféu é um mob que o jogador vai enfrentar.
- **Variantes:** cabeça de lobo corrompido, garra de escorpião de cinza, crânio de wendigo, todos em placa de
  madeira.

#### Mapa de parede · `wall_map` · `ctm` 2x1 · P2
- **Forma:** pergaminho pregado com o mapa da região, manchas de vinho e alfinetes vermelhos.

#### Mesa de mapas · `map_table` · `connected` · P3
- Mesa com mapa aberto, compasso, velas e um punhal segurando a ponta.

> O **quadro de recados** (seção 1) vai na Guilda em versão grande.

### 3.10 Castelo, solar e casas nobres (a intriga política)

#### Tapeçaria das casas · `house_tapestry` · `ctm` vertical (2-3 de altura) · P1
- **Para quê:** **mostrar quem manda onde.** O salão do castelo e os solares têm a tapeçaria da casa dona;
  quem entra sabe de quem é o lugar.
- **Forma:** tecido pesado com o brasão da casa no centro, barra bordada, franja embaixo.
- **Variantes:** uma por casa nobre (2 a 3 na vitrine), cada uma com cores e símbolo próprios (a definir com
  a lore).

#### Também
- **Estandarte de casa nobre:** `house_banner`, P2. Como o da Igreja, nas cores da casa; muralhas e salão.
- **Tocha de muralha:** `wall_torch_sconce`, `shape` de parede, P2. Suporte de ferro em cesto com chama, luz
  14; muralha e castelo.
- **Trono:** `high_seat`, `shape`, P2. Espaldar alto de madeira escura, almofada de veludo nas cores da casa.
- **Armadura de enfeite:** `armor_stand_deco`, tipo novo (2 de altura), P3. Armadura completa no suporte.

### 3.11 Guarda e quartel
- **Suporte de lanças:** `spear_rack`, `connected`, P2. Lanças e escudos com o brasão do Reino.
- **Alvo de treino:** `archery_target`, `shape`, P3. Alvo de palha com anéis pintados e flechas cravadas.
- **Boneco de treino:** `training_dummy`, tipo novo, P3. Saco de palha num poste com elmo amassado.

---

## 4. Ruínas do Antigo Império (e a ruína colossal)

> As ruínas são lore espalhada pelo mapa inteiro. A ruína colossal da vitrine precisa parecer **grande de
> verdade**, e o maior inimigo disso é o bloco de 1 metro: um paredão de 40 blocos feito de tijolo de 16 px
> parece uma parede comum, só que alta. O pedido-chave desta seção é a **cantaria colossal**.

**Tijolo imperial e Coluna imperial** (`imperial_brick`, `imperial_column`): existem, mas o **tijolo imperial
precisa ser refeito do zero** (decisão do usuário, 2026-11-26): foi feito antes das lacunas da forja
(`docs/FORJA_LACUNAS_LOTE1.md`) e não é referência. Refazer no lote 4 junto com o rachado, na qualidade dos
lotes, podendo trocar a família e as variantes. O mesmo vale para a `archipelago_plank` (fora da Campina,
fica para o lote do Arquipélago).

#### Cantaria colossal · `colossal_masonry` · `ctm` (padrão de 3x3 blocos) · P1
- **Para quê:** paredes, base e estátua da ruína colossal.
- **Ideia:** cada pedra da textura ocupa **vários blocos**: um bloco de pedra imperial "de 3 metros", com a
  junta passando a cada 3 blocos. Assim o olho lê escala gigante.
- **Forma:** pedra imperial lisa e gasta pelo tempo, juntas largas, arestas arredondadas pela erosão.
- **Variantes:** inteira; com rachadura atravessando o padrão; com escorrimento escuro de séculos de chuva.
- **Cuidado:** o padrão não pode mostrar costura entre blocos. É o teste de fogo do `ctm`.

#### Relevo imperial · `imperial_relief` · `ctm` (painel de 3x3 ou 4x3) · P2
- **Para quê:** painéis esculpidos na ruína colossal que **contam a história do Império** (a Grande Perda, a
  Fenda). Dá motivo para o jogador chegar perto: a ruína se lê.
- **Forma:** baixo-relevo de figuras em silhueta (o Imperador, multidões, a Fenda), gasto e partido.
- **Variantes:** 3 painéis, cada um uma cena.

#### Tijolo imperial rachado · variantes de `imperial_brick` (refeito do zero, ver acima) · P1
- **Forma:** rachado, lascado, com raiz atravessando uma das variantes. Peso alto nas ruínas.

#### Entulho · `rubble` · `shape` (chão) · P1
- **Para quê:** pé das paredes caídas, chão das ruínas.
- **Forma:** pedaços de cantaria e de tijolo imperial caídos, com pó.
- **Variantes (4):** de tamanhos diferentes.

#### Inscrição imperial · `imperial_inscription` · `cube_all` · P2
- **Forma:** pedra com letras antigas gravadas; numa variante, as letras **brilham fraco** na cor do Véu
  (luz 3).
- **Para quê:** pista de lore e de quest.

#### Coluna quebrada · peça `top` partida da `imperial_column` · P2
- **Forma:** o topo da coluna estilhaçado em ângulo, para colunatas em ruína.

#### Fissura do Véu · `veil_seam_stone` · `cube_all` (ou `vein`) · P3
- **Ideia:** pedra imperial com uma rachadura por onde vaza luz do Véu.
- **Para quê:** marcar o ponto de interesse dentro da ruína colossal (a câmara, a dungeon, a quest). Deve ser
  raro.

---

## 5. Natureza da campina (insumos das árvores e do chão)

> As árvores são construção (arranjo de blocos). A forja entrega folha, tronco e plantas.

#### Folhas do Reino · `kingdom_leaves` · tipo novo (folha) · P1
- **Para quê:** carvalhos e árvores comuns da campina. **Terceiro elemento mais visto de cima.**
- **Forma:** folhagem em tufos (aglomerados de 2-3 texels), com buracos que deixam ver o céu.
- **Variantes:** 3 tons (verde-oliva, verde médio, verde-amarelado), para as copas terem luz e sombra.
- **Cuidado:** a folha vanilla vira grade de longe. Esta tem que ler como massa de copa.

#### Folhas de macieira · `apple_leaves` · tipo novo (folha) · P2
- **Para quê:** pomares dos sítios.
- **Variantes:** com flor branca-rosada e com maçã vermelha.

#### Folhas de salgueiro · `willow_leaves` (folha) + `willow_curtain` (`climber` pendente) · P2
- **Para quê:** salgueiros-chorões na beira do rio e do lago, com a cortina caindo até a água.
- **Forma:** folha fina e alongada, verde-clara prateada.

#### Troncos · `pillar` · P1
- **Variantes:**
  - carvalho velho (casca grossa e funda, para a árvore solitária gigante que é marco);
  - bétula (branca com faixas);
  - salgueiro (casca torcida).
- **Cuidado:** a ponta (anéis) aparece em galhos horizontais. `beam` também.

#### Flores do campo · `plant`, 6 a 8 espécies · P1
- **Para quê:** manchas de campo florido que dão cor à planície vista de cima.
- **Grupos de cor:** amarelo (botão-de-ouro), azul-violeta (centáurea), branco (margarida) e vermelho
  (papoula). Cada espécie com altura e silhueta diferentes.

#### Capim alto · `tall_meadow_grass` · `plant` · P1
- 2 alturas; verde e palha. Faz o campo ondular de perto.

#### Junco e taboa · `reeds` · `plant` · P1
- **Para quê:** margens de rio e lago; marcam onde a água encontra a terra.
- **Forma:** hastes altas e finas; a taboa com a espiga marrom.

#### Nenúfar com flor · `water_lily` · `plant` (na água) · P2
- Folha redonda com flor branca ou rosa; em grupos nos lagos.

#### Pedrisco · `pebbles` · `shape` (chão) · P2
- Pedras soltas no chão, nos caminhos e na margem; quebra a lisura do terreno.

---

## 6. Contas

- **Total:** cerca de 105 blocos (contando variantes de função, sem contar formas de família).
- **P1:** cerca de 45.

## 7. Tipos que a forja ainda não tem

| Tipo | Quem precisa |
|---|---|
| Porta | `kingdom_door` |
| Peça de 2 blocos de altura | lampião, espantalho, estandartes, armadura, couro esticado |
| Peça de 2x2 (ou 2x1) na parede | brasão da Guilda, quadro de recados grande |
| Folha de árvore | folhas do Reino, de macieira, de salgueiro |
| Textura animada | topo do braseiro (desejável, não obrigatório) |

Para cada um, decidir se vira tipo novo ou se a construção monta com dois blocos.

## 8. Ordem

Substituída pelo corte de 2026-11-26: a ordem que vale está em [`MESA_BLOCOS_LOTES.md`](MESA_BLOCOS_LOTES.md),
seguindo as construções do E2 (taverna, ferraria, vila, sítio, casa sobre a água). A folha de árvore deixou de
ser tipo novo necessário, porque as folhas agora são vanilla.
