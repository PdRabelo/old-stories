# W1
- Formato do pacote foi para 2 (raster de detalhe, surface.json, golden com bioma, estradas com kinds). Pacotes W0 velhos são recusados pelo mod: re-exportar.
- Design do W0 movido para worldgen/examples/w0 (testes do W0 usam ele). design/ agora é o continente. Biomas w0_* saem do datapack quando rodar `osw datapack`: o mundo w0 de teste fica obsoleto (precisa mundo novo).
- Teste do W0: o preset só com overworld funcionou (level.dat do w0 mostra só minecraft:overworld) — risco resolvido.
- level.dat: ida-e-volta byte a byte confirmada no level.dat real do w0. export agora acrescenta biomas novos ao level.dat (backup level.dat_osw_backup). Precisa servidor desligado.
- Ruído fino no Java: só soma/produto/floor (sem exp/sin) para bater com o Python bit a bit. Conferir /oldstories wg check no jogo é o teste decisivo.
- Polilinhas (rios/estradas) agora vão recortadas por região (faixa contígua); teste prova que a altura fica igual.
- Encosta íngreme: feature oldstories:slope_surface no passo 0, usa TerrainModel nas colunas vizinhas. Resolve a grama no meio do penhasco.
- Visualizador: worldgen/out/viewer/index.html (abrir no navegador). Gerar leva ~55 s a 2048 px (5 avaliações de altura por pixel por causa da inclinação); --px 1024 é ~4x mais rápido.
- Erosão: stream power explícito com clamp + térmica, grade de 32 blocos. É simples; rios saem da drenagem com zigue-zague de D8 suavizado (Chaikin). Lagos automáticos por depressão NÃO foram feitos (só lake level: auto em lago desenhado).
- Atenção: qualquer terreno abaixo do nível do mar no interior vira água (o gerador enche tudo abaixo de sea_level). Depressões abaixo de 63 viram lagoas no nível do mar.

# W2
- Gerador novo (osw/build/generator.py) com os 9 passos; telhado gable/hip/shed, anexo (quarto ou forja aberta), varanda, chaminé com fogueira apagada, interior por props, desgaste, solver (escadas com cantos, cercas, vidraças, muros). Folhas de 20 variantes: `python -m osw preview building costa/house` (também smithy, tavern, guild) em out/preview/. Nas 4 folhas: 20 de 20 diferentes.
- Kit de blocos v0 em design/kit/blocks.json (só vanilla, cores pela paleta); formas (escada/laje/cerca) são derivadas do bloco base. O validador exige todo bloco de estilo/estrada no kit.
- Telhado "azul" do costa é dark_prismarine provisório (vanilla não tem telha azul). Troca no estilo quando a pipeline de blocos existir.
- Rua de teste no jogo: lugar rua_de_teste em (0,0), perto do spawn, com as 4 famílias (gate 2 do W2).
- Pontos fracos conhecidos: interior é simples (props encostados nas paredes, 1 mesa por 3x3); sem escada de verdade entre andares (escada de mão); venezianas não feitas; sem espelhamento.
- O house.py antigo do W0 continua só por compatibilidade dos testes do W0.

# W3
- settle reescrito com 3 layouts: lots (à mão, W0), street (rua reta: usado na rua de teste) e grid (vila/cidade com contorno orgânico, muralha, portões, praça com poço, porto). Planta: `python -m osw preview place porto_do_sul`.
- A cidade inteira fica num nível só (patch que aplaina dentro do contorno). Em terreno muito acidentado isso vira plataforma com talude; terraços em vários níveis NÃO foram feitos.
- Ruas e lotes são alinhados aos eixos (as construções do Minecraft são de grade); o "orgânico" fica no contorno e nos tamanhos de quarteirão. Pode parecer quadriculado demais: avaliar na planta.
- Litoral: o contorno recua até 6 blocos da água e esse trecho fica sem muralha (porto). Píeres são peças com postes até o fundo.
- NPCs: cada arquétipo declara npcs com âncora (forge, counter...). Usei oldstories:merchant e oldstories:guard_captain (os únicos NPCs existentes que fazem sentido). Todas as ferrarias/tavernas terão o MESMO NPC (mesmo nome e diálogo) — precisa de definições de NPC por instância ou genéricas (ferreiro, taverneiro) do lado do mod.
- NPC nasce na geração (PlannedPiecesFeature), uma vez, no chunk dele. Usa setPersistenceRequired.
- Zonas de spawn wg_<lugar>_<n> em anel em volta, com mobs do YAML do lugar (bandit, bandit_archer, corrupted_wolf).
- Arquivos wg_ das regiões/zonas são reescritos a cada export; os feitos à mão nunca são tocados.

# W4
- A*: grade de 8 blocos, 16 direções, penalidade de inclinação quadrática (x12 acima de 2,5 vezes a máxima
  da classe), mar/lago/interior de lugar proibidos, rio custa `bridge_cost * 8`, estrada que já existe sai
  por 0,45. A caixa do A* é a dos dois portões com margem (no mínimo 400 blocos), recortada no mundo.
- Junções (o que faltava para as estradas se juntarem de verdade): o traçado é aparado onde anda em cima de
  outra estrada. Constantes em `osw/roads/__init__.py`: JOIN_BAND 4 (folga para dizer "é a mesma estrada"),
  JOIN_TOUCH_BAND 0,5 (onde as pistas encostam mesmo — é onde o ramo termina), JOIN_TOUCH 24 (cruzamento não
  divide a estrada em dois), JOIN_MIN 200 (atalho curto no meio da rede é absorvido), JOIN_STUB 3 (ligação
  do portão até a pista sempre vale). As ruas dos dois lugares da ligação NÃO contam como rede, senão o
  portão nunca ganha estrada.
- O ramo encosta na pista da outra estrada (folga medida: 0,1 a 0,5 bloco) e leva o y dela na ponta: junção
  sem degrau. Ligação inteiramente aparada não é erro, é nota (`world.notes`, impressa pelo `validate`).
  `rua_de_teste -> porto_do_sul` é esse caso no design: a rede já ligava os dois pela Vila do Vale.
- Lugares novos: `pousada_meia_legua` (existe para testar junção na estrada real) e `forte_do_corvo` (outro
  lado do Passo do Corvo; prova que o A* acha o vale em vez de subir 180 blocos).
- Pegadinha do W3 que só apareceu agora: `quota` é mínimo, quem enche o lugar é `density` (padrão 0,85).
  Um "hamlet" de size 55 vira 23 construções. Nos dois lugares novos o `density` está no YAML.
- Validador: ponta solta de estrada, estrada andando em cima de outra por mais de 48 blocos e lugares de
  `links` que a rede não liga (union-find sobre estradas que se encostam e portões).
- Medido no continente: corte e aterro abaixo de 2 blocos, nenhum degrau maior que 1 no eixo das estradas,
  inclinação sempre dentro da classe, 7 segmentos de ponte, nenhum trecho de chão na água.
- Serpentina não é feita de propósito: o A* desvia da encosta. Se algum lugar obrigar a subida, o caminho é
  proibir passo acima de k vezes a inclinação máxima (hoje só penaliza).
- Túnel: o pacote, o `RoadFeature` e o perfil já aceitam, mas nada gera túnel ainda (é W5). O vão também
  ainda não é escavado pela densidade.
- Rodei `osw datapack` (estava desatualizado desde o W1): os biomas `w0_*` saíram e entraram os 7 do
  continente. Precisa recompilar o mod e criar mundo novo; o save `w0` ficou obsoleto.

# W5
- Formato do pacote foi para 3 (ores.json, raster/ore, raster/cave sempre que há "caves", golden_caves.json,
  câmara com rough, túnel com side, estrada com tunnel_light). O mod recusa pacote 2: exportar de novo.
- Aquíferos desligados enchem de água TODO ar abaixo do nível do mar (e de lava abaixo de -54). Mixin no
  fluid picker do NoiseBasedChunkGenerator resolveria na raiz, mas o projeto não tem mixin e ele valeria
  para o Nether também; ficou o CaveFluidsFeature (passo 0, primeiro): onde a coluna tem vão, fluido abaixo
  da superfície do pacote (que sem o vão seria rocha) vira ar ou lava. Boca de túnel abaixo do mar seria
  água entrando: o validador recusa.
- A regra de superfície do vanilla usa a densidade INICIAL para achar a superfície preliminar. Por isso o
  router tem initial = map_terrain (sem vão) e final = map_terrain com caves: true, e o topo dos biomas está
  dentro de above_preliminary_surface (senão chão de caverna vira grama). Ela aceita até ~13 blocos abaixo
  da superfície: roof das cavernas naturais = 14.
- Ardósia: o datapack não tinha nenhuma (as variantes deepslate dos minérios nunca apareciam). Entrou o
  gradiente do vanilla (0 a 8) pela regra de superfície, configurável em world.yaml.
- Arco do túnel: a primeira versão comparava y - piso <= arco e, com o eixo na borda de bloco (z = -3160.0),
  a coluna do meio ficava a 0,5 do eixo e perdia o último bloco (5 em vez de 6). Agora é o centro do bloco:
  (y - piso) - 0,5 < arco.
- Cidade em câmara: nada de pad/patch/reserved (pad e patch mexem na altura da superfície, que lá é o alto
  da montanha; reserved é 2D e deixaria a montanha careca em cima). Peças com reserve: false. Ruas com kind
  tunnel (pavimento sem mexer no terreno; tunnel_items ignora class rua porque o vão já é a câmara). Teto:
  lote precisa de min_headroom nos cantos e a construção sorteia até 4 variantes até caber com ceiling_gap.
  Na Forja Funda todas couberam de primeira (o salão é alto: 38 de raio vertical, centro 11 acima do piso).
- Boca do túnel: anda reto do portão (as ruas principais são cardeais, então o túnel também é). Ponto vale
  se o chão fica abaixo da linha (slope x inclinação da classe), tem rocha em cima do vão até 24 blocos da
  boca e não é água/lugar. Custo = túnel x cost + distância à rede (pontos das estradas ground já traçadas)
  + climb x diferença de altura até ela. Com custo pela distância à rede, a boca da Forja Funda caiu em
  cima da estrada do passo e o A* inteiro foi aparado: a "estrada" é só o túnel, começando no y da estrada
  do passo (101,4) e terminando no portão (100).
- profile(): túnel que termina em ponta fixa (portão) agora interpola até o y fixo (antes extrapolava
  constante a partir da última amostra de chão). Sem efeito nas estradas do W4 (portão nunca era túnel).
- Atalho em túnel (shortcut_tunnels, `tunnel: auto` na ligação): corcova >= min_hump, linha reta dentro da
  inclinação com cover + height de rocha fora dos 24 blocos de cada boca, e custo L x cost menor que
  comprimento + climb x 2 x corcova. Nenhuma ligação do continente tem corcova que compense (o Passo do
  Corvo sobe ~35 em 2 km), então ficou desligado; o teste usa um morro sintético.
- Cachoeira: os rios da drenagem nascem quase todos em y ~74 (área >= 5 km² só na planície; o vale erodido
  é plano). add_falls sobe pela vizinha de montante de mais área até `reach` (4000) e acha o primeiro trecho
  com drop 20 em search 160. Garganta Q->B no nível do pé, poço P->Q no alto (chão(Q) - 2), margem do poço
  checada. A extensão do rio pode ter km (rio_auto_007 sobe da costa norte até a encosta): passa antes das
  estradas, então as pontes já contam com ela.
- Minérios saíram do datapack: MapOreFeature lê ores.json e chama Feature.ORE.place do vanilla (trapezoid e
  uniform iguais aos height providers do vanilla; rarity = 1 chunk em N; seed = mundo ^ chunk ^ regra).
  Mudar minério agora é só export (e regen).
- Cavernas naturais medidas: ~5% de ar nos Dentes de Ferro (intensidade 1), 0,3% na planície (0,12). O
  vanilla tem mais; para mais buraco, threshold do queijo menor ou width do espaguete maior.
- Desempenho no jogo não medido: o vão é avaliado por bloco onde a coluna tem caverna (fbm3 de 2 oitavas
  + 2 de 1 oitava = 32 hashes por bloco na faixa da caverna). Se pesar: interpolar o ruído numa grade de
  4x4x4 (Python e Java iguais) ou cortar o espaguete.
- Bug do W4 achado no W5: o poste de luz só saía em colunas a mais de w/2 - 0,75 do eixo. Em estrada
  alinhada ao eixo com coordenada inteira (o túnel da Forja Funda em z = -3160,0, as ruas da caverna) a
  borda fica a 0,5 + k e nenhuma coluna entrava: túnel sem lanterna. Agora é a coluna da borda (w/2 - 1)
  do lado direito do sentido da estrada. Muda também onde os postes da estrada real aparecem.


# W6
- Gerador: o estilo manda na forma do telhado (`roof_shapes()`): `roof.archetypes` do estilo, senão a
  preferência do arquétipo filtrada pelas formas do estilo, senão as do estilo. Sem isso a guilda (que
  prefere quatro águas) ganhava telhado inclinado no deserto. O sorteio do costa continua igual (mesma
  sequência de chamadas ao Rng); `test_costa_did_not_change` prende o hash, e o `diff` contra o save do
  W5 deu 0 regiões antes de entrarem estilo, bioma e lugar novos.
- Palafitas: o prédio é montado no chão (fundação com profundidade 0, borda do piso no papel `rim`) e no
  fim tudo sobe H blocos (`stilt_posts`): estacas nos cantos e no meio dos lados de 7 ou mais, enterradas
  2, e escada lateral na frente (degrau k em x = porta + k, y = H - k). Âncoras sobem junto; `door_out`
  fica no pé da escada. Palafita desliga a varanda e o toldo.
- `_pillar`: só tronco/pilar recebe `axis` (o arenito do `frame` do areia não tem eixo). Trocar o
  `State.of(frame, axis=...)` não mudou o costa (abeto descascado tem eixo).
- Telhado íngreme (`pitch: 2`): cada passo tem bloco inteiro (`roof_block`, musgo no bosque) embaixo e
  escada em cima; com p = 1 o laço é o mesmo de antes.
- Árvores gigantes são peças (nada no Java). Folhas com `persistent=true` (sem isso somem: o tronco fica
  a mais de 6 de boa parte da copa). A grade com seed por célula deixa a floresta estável: mudar uma
  estrada só tira as árvores que ela toca. O filtro de obstáculos ignora peças com `reserve: false`
  (senão a dungeon embaixo da terra carecaria a superfície). 10 574 árvores e 96 templates no continente;
  o export cresce em peças por região (até ~200 por região na mata), não em template.
- Bioma `floresta_gigante` no fim da lista (índice 7). Mudar `biomes.json` invalida todas as regiões:
  o teste do W6 pede `regen --all` (de qualquer jeito o datapack mudou).
- Dungeon sem Java: ar explícito no template escava (o StructureTemplate cola ar por padrão). Abaixo do
  nível do mar não entra água porque a peça é colada depois do ruído (só o ar do ruído vira água). Peças
  em ladrilhos de 48 (cada chunk só cola o ladrilho dele, em vez de varrer um template de 150 blocos).
  Só a boca vai para `reserved`. O raster de cavernas zera numa caixa em volta (`boxes` em
  `caves.raster`), então o golden do vão já leva isso.
- Covil da Mesa no pé da Mesa Vermelha: o platô (y 118) tem penhasco de ~42 blocos, por isso a cidade do
  deserto ficou embaixo, no pé (estrada não sobe o penhasco sem rampa esculpida, que não existe). A
  dungeon aproveita o platô como teto (rocha de 13 a 60 blocos em cima).
- Estradas: duas falhas antigas só apareceram com a estrada que costeia um rio a ~10 blocos. (1) O
  trecho piscava ponte/chão/ponte em pedaços de 1 a 3 blocos: agora chão com até 12 amostras entre duas
  pontes vira ponte, com o nível de água mais alto das duas. (2) O ponto que fechava a ponte era a
  primeira amostra de chão (0,18 abaixo, pela rampa) e a interpolação afundava o fim da ponte abaixo da
  folga: agora a última amostra de ponte também é exportada. Isso muda os pontos das pontes antigas.
- Validador e teste de inclinação aceitam 0,0015 de folga (os pontos saem com 3 casas; 0,1801 contra
  0,18 era só arredondamento). O teste de degrau do W4 passou a medir o topo pela regra do jogo (sólido
  se y < h - 0,5); `floor(h - 1)` acusava degrau de 2 onde o jogo tem 1 (h = 76,96 na ponta do
  acostamento de um segmento, que entra 6 blocos na pista do anterior numa rampa de 0,18).


# W7
- Tamanho: o usuário pediu ~30 mil; ficou 32 768 (4 x 4 supertiles, borda limpa de região e de supertile).
  Não é o mundo final, é o teste de escala. O continente do W1 é o núcleo, no meio, com as mesmas
  coordenadas: nenhum lugar, estrada ou dungeon mudou de lugar.
- O núcleo saiu igual porque: (1) as formas novas não tocam nele (só os istmos e a máscara de terra mexem na
  costa perto dos encontros); (2) a erosão por priority-flood dá o mesmo resultado dentro de cada bacia que
  não encosta numa terra nova (a ordem relativa das células do núcleo no heap não muda com a grade maior);
  (3) rios com cota por terra (`max_rivers: {nucleo: 24, "*": 16}`), senão os rios grandes das terras
  novas tiram a vaga dos do núcleo (ou, subindo o teto, entram rios novos no núcleo e a boca do túnel da
  Forja Funda muda de lugar); (4) as regras de bioma usavam a POSIÇÃO na lista como semente do warp e do
  ruído: regra nova no meio mexia nas manchas de floresta do núcleo inteiro. Agora `salt:` dá semente própria
  e as regras sem salt contam só entre elas. Conferido com o golden.json do save do W6: 623 pontos, só os 6
  da costa nos istmos mudaram.
- A máscara de terra de cada `continent` cai na própria borda: dois polígonos que se sobrepõem na costa
  viram canal de mar (as duas máscaras valem ~0,5 ali). Os encontros precisam de istmos explícitos.
- Abismo: forma `abyss` no terreno, mas NÃO entra no raster. Um degrau de 150 blocos no raster de 16 faria
  o Catmull-Rom ondular em volta da borda (lombada acima do chão e buraco fora). Fica como item vetorial
  (polígono denso com a borda já irregular, um vértice a cada 10 blocos) e o passo 3b do heightmodel
  despenca o chão até min_y - 16 em `edge` blocos. Para a erosão o abismo é ralo (como o mar), mas o raster
  exportado volta ao valor de antes dentro dele. Rio da drenagem termina antes da borda (ponta presa no
  chão), senão o MapWaterFeature encheria a coluna do abismo de água até o nível.
- Água no abismo: com os aquíferos desligados o gerador põe água em todo ar abaixo do mar, então o abismo
  nasceria com 127 blocos de água. O CaveFluidsFeature seca toda coluna dentro do polígono do abismo. O
  validador exige chão acima do mar logo fora da borda (senão o mar escorre para dentro para sempre).
- Bedrock: a regra de superfície só troca bloco sólido, então a coluna do abismo fica sem nada, nem bedrock.
  Cair lá é morrer no vazio.
- Ilhas voadoras: sólidas só na densidade FINAL. A inicial fica sem elas para a superfície preliminar
  continuar no chão (senão o chão embaixo da ilha perderia a grama). No topo da ilha a regra de superfície
  põe o topo do bioma da coluna (above_preliminary_surface vale porque o topo está bem acima do chão). Por
  isso o bioma em cima do abismo (`abismo`) tem grama e cerejeira: o topo do bioma só aparece nas ilhas.
- Forma da ilha sem pow (Java e Python divergiriam na última casa): cone com sqrt(q) e domo com 1 - q.
- O MapWaterFeature acha o chão pelo heightmap: ilha em cima de rio ou lago deixaria a água sem lugar. O
  gerador das ilhas recusa ilha perto de rio, lago, lote ou estrada (pelos pontos, não pela caixa do rio).
- Lago de lava: `fluid: minecraft:lava` no lago (formato 4); o leito das crateras é magma.
- Tempo (máquina do usuário, Python 3.13): montar o mundo de 32 768 ~3 min 25 s (era 2 min 18 s no de 16 384).
  O que cresceu foi raster, bioma e erosão (~4x a área); estradas e lugares são os mesmos. O hash dos
  templates das árvores gigantes era calculado em cada árvore (84 s): agora uma vez por variante. As
  regras de bioma pulam supertile fora da caixa do polígono (o warp custava 55 s).
