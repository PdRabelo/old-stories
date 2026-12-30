# Projeto Mesa E3: terreno e rio da vitrine

> Etapa E3 de [`MESA_PILOTO.md`](MESA_PILOTO.md). Formato dos arquivos em [`MESA_FORMATO.md`](MESA_FORMATO.md).
> Código: `worldgen/mesa/terreno/`. Começou em 2026-11-27, depois do portão do E2.

## 1. As decisões técnicas

1. **O Java não muda.** A vitrine sai no mesmo pacote de mundo do `osw` (formato 4, [`WORLDGEN.md`](WORLDGEN.md)).
   - **A altura de bloco** da vitrine inteira vai em **16 patches de 512 × 512**, alinhados às regiões `.mca`
     (a origem `(-1024, -1024)` é múltipla de 512). Cada região só lê o seu patch. A memória fica em
     ~0,75 MB por patch, carregado na primeira vez que a região é gerada. Era o risco do início do E3
     ("um patch desse tamanho pesa no Java?"): ficou pequeno porque é cortado.
   - Na borda da vitrine, o alfa do patch cai para 0 em 48 blocos. Fora dela vale o raster de 16 blocos, feito
     com as mesmas pinceladas. A serra continua ao norte e o mar ao sul, sem um degrau na borda.
2. **O rio é cavado no Python, e a água vai como "lagos" por patamar.** O rio do `osw` tem largura fixa e
   leito parabólico, o que não serve para meandros com vau, poço e corredeira. Então:
   - o Python desenha o leito e as margens direto na altura (largura e profundidade variam ao longo do rio);
   - a água vai ao jogo como um lago por patamar de nível. Cada lago é o polígono do trecho com nível constante
     e `depth: 0` (o lago não cava nada, só enche);
   - onde o nível desce de um patamar para o seguinte, o `MapWaterFeature` já marca a água da borda para
     correr: são as corredeiras e a cachoeira.
3. **Biomas próprios da Campina, sem árvores vanilla:** `oldstories:campina`, `campina_serra` e
   `campina_costa` entram no fim de `design/biomes/continente.yaml`. Isso pede `python -m osw datapack` e
   recompilar o mod uma vez. O mar usa `oldstories:mar`. O chão por área e as árvores vêm da sessão 2
   (seção 4), também sem Java.
4. **Mundo:** os limites do pacote vão de -1536 a 1535 nos dois eixos. Isso cobre a vitrine, uma moldura
   de 512 blocos e a bancada do E2 (x 1088..1343), que vira um aplainado (`pad`) com o chão em y 64.
5. **O save é o mesmo.** O `run-server/campina` já usa o gerador do mod (sem pacote, ele fazia mar raso). Basta
   exportar, pôr os biomas novos no `level.dat` (o `--exportar` faz isso) e regenerar as regiões. Ver a seção 6.

## 2. Pinceladas (`terreno/formas.yaml`)

Aplicadas na ordem do arquivo, em coordenadas locais (podem sair da vitrine: a serra e o mar continuam na
moldura). `h` é a altura do primeiro ar (chão = `h - 1`), como em todo o pacote.

| `pincel` | Campos | O que faz |
|---|---|---|
| `base` | `altura`, `ondulacao`, `comprimento`, `semente` | a planície: altura média e ondulação larga (fbm), mais um ruído miúdo de 1 bloco |
| `colina` | `pontos` (1 = centro, com `raio`; 3+ = contorno), `altura`, `degraus`, `semente` | morro com contorno irregular; `altura` negativa vira bacia; `degraus: N` faz o morro em N terraços (patamar plano, degrau íngreme) |
| `vale` | `pontos` (linha), `largura`, `profundidade` | sulco largo e raso ao longo da linha |
| `planalto` | `pontos` (contorno), `altura` (relativa) ou `topo` (absoluto), `borda: penhasco \| suave`, `largura_borda`, `semente` | mesa alta. No penhasco, a face é quase vertical, com um patamar no meio quando passa de 18 blocos e um talude de entulho no pé; o contorno é recortado por ruído. Com `topo`, o planalto é um nível: onde o chão em volta já é mais alto (a encosta da serra), ele emenda sem degrau |
| `serra` | `pontos` (linha da crista), `largura`, `altura`, `semente` | cordilheira de cristas (ruído *ridged*), somada por máximo suave |
| `mar` | `pontos` (contorno do mar), `profundidade`, `praia`, `semente` | abaixo do nível do mar dentro do contorno; praia de `praia` blocos na beirada |
| `desfiladeiro` | `pontos` (linha), `largura` (em cima), `fundo`, `profundidade`, `piso` | garganta de paredes íngremes com um patamar no meio da parede; `piso` é o chão mínimo absoluto (fora da crista vira vale raso, e nunca desce abaixo do mar, que inundaria) |
| `agulhas` | `pontos` (centros) ou centro + `quantidade` + `espalhar`, `raio`, `altura` | pedras-agulha: pilares de parede reta com entulho no pé; o tamanho de cada uma é sorteado pela semente |
| `suavizar` | `pontos` (contorno) ou centro + `raio`, `forca` | média local |
| `rugosidade` | `pontos` ou centro + `raio`, `amplitude`, `comprimento` | relevo miúdo local |

Erosão por área fica para quando ajudar (o `osw/terrain/erosion.py` está pronto para ser chamado numa janela).

## 3. Água (`agua/`)

- **Rio** (`rios.yaml`): `pontos` é a linha de controle, da nascente à foz. A ferramenta suaviza (Catmull-Rom),
  reamostra a 1 bloco e soma dois meandros: o grande (curvas de ~10 larguras, amplitude `sinuosidade` × 2,5
  larguras, quase nada na corredeira) e o miúdo (`meandro`, em blocos). A largura e a profundidade variam ao
  longo do rio (`variacao`, padrão 1). Na curva o rio fica mais fundo, e o fundo vai para o lado de fora (o
  barranco), enquanto o lado de dentro fica raso (a prainha da curva). `trechos`: a partir do ponto `de`,
  a `largura`, a `profundidade` e o `tipo` (`normal`, `vau` raso e largo, `fundo` poço, `corredeira` estreito e
  raso), com transição suave entre trechos.
  - O **nível** sai do terreno, em **estirões**: trechos longos de nível constante (até 260 blocos), separados
    por degraus de até 3 blocos (a corredeira) ou por quedas de verdade, onde o chão despenca (a cachoeira). O
    estirão fica no menor chão do trecho, e o leito é cavado até lá. Antes da sessão 3 o nível descia bloco a
    bloco: eram 124 degraus no rio principal, e a água corria em cada um.
  - **Rio e lago:** dentro de um lago o rio fica no nível do lago e não emite água própria. O trecho antes da
    entrada sobe até o nível do lago (até 80 blocos), e o estirão que sai do lago começa nele.
  - **Margens** (`margens: {padrao, trechos}`): `pedra` (barranco de 2 blocos), `lama` e `junco` (rampa
    longa e rasa), `varzea` (a forma da lama, com o chão do Vau), `areia`. A margem também abre uma **várzea**: o terreno a até `varzea` blocos desce
    suavemente na direção do nível do rio, para o rio correr num vale e não numa vala.
- **Ordem e encontros:** os lagos são cavados primeiro, depois os rios na ordem do arquivo (o principal antes dos
  afluentes). Cada rio enxerga a água de antes e chega nela num trecho plano, já no nível dela. As regras todas,
  a forma dos rios e as cachoeiras estão em [`MESA_PINCEIS.md`](MESA_PINCEIS.md), seção 3 (motor reescrito em
  2026-11-29: água por coluna, polígonos pelo contorno exato, várzea com teto).
- **Lago** (`lagos.yaml`): `contorno`, `nivel`, `profundidade`, `ilhotas`, `prainhas`, `margem`. O fundo tem
  uma plataforma rasa na beira (largura variando em volta), o declive, e covas e lombas no fundo. As ilhotas
  sobem acima do nível e descem em rampa até o fundo, com uma plataforma rasa em volta. As prainhas abrem uma
  rampa de areia.
- **Dique** (no fim): o jogo enche cada coluna até o maior nível dos polígonos de água e, onde há ar ao lado
  no nível da água, marca a água para correr. Então nenhuma água pode encostar em chão seco mais baixo que ela:
  a coluna seca vizinha sobe até segurar a água. A única água que corre é a das emendas de corredeira.
- **Cachoeira** (`cachoeiras.yaml`): marca o ponto do rio onde a queda deve ser um paredão limpo. A queda em si
  sai do nível.

## 4. Chão, árvores e o olho de região (sessão 2)

Arquivos em `vitrines/<id>/vegetacao/`. Código em `terreno/chao.py`, `terreno/arvores.py` e `terreno/regiao.py`.

**Como vai ao jogo (sem Java).** O chão e as árvores são **peças**, como as árvores gigantes do `osw`:
- o chão sai em uma peça por quadra de 64 × 64 blocos. O template só tem os blocos que mudam, sem ar: o bloco
  de cima onde ele difere do que a regra de superfície do bioma já põe, e as plantas;
- cada árvore é uma peça; o template é o da variante, repetido entre árvores iguais;
- tudo com `reserve: false`. As peças são coladas depois da água e antes da vegetação do bioma, então a grama
  baixa do bioma (`patch_grass_plain`) continua nascendo em volta, só no bloco de grama;
- a encosta forte fica de fora: lá o jogo põe pedra (`SlopeSurfaceFeature`), e o chão não mexe. O chão usa a
  altura final do jogo (patch com alfa, raster na borda) e o bioma com o deslocamento da borda, com as mesmas
  contas do Java (`osw/core/heightmodel.py`).

**Chão (`vegetacao/chao.yaml`).** Camadas, cada uma por cima da anterior:
1. `padrao` (o tipo da campina inteira) e `serra` (onde o bioma é a serra);
2. `areas`, na ordem do arquivo: `{id, tipo, pontos}` (contorno) ou `{id, tipo, centro, raio}`, com `borda`
   (quantos blocos a beirada é recortada por ruído);
3. a **praia**: o tipo `praia` até `faixa` blocos do mar e no máximo `ate_acima` blocos acima do nível. É em
   resolução de bloco, então a borda em degraus de 16 blocos da sessão 1 sumiu;
4. as **margens**: o tipo de margem de cada rio (`margens` em `rios.yaml`) e de cada lago (`margem` em
   `lagos.yaml`; sem ela, `grama`, que não muda nada) vira um tipo de chão numa `faixa` a partir da água, com
   `na_agua` (`{planta}` ou `{mistura}`, com `densidade`, na água rasa). As `prainhas` dos lagos viram areia;
5. as **beiras**: `{id, linha, mistura, passo, afasta}` põe uma planta a cada `passo` blocos da linha, ora de um lado, ora
   do outro (as nepentes que iluminam a rua do Vau).

Um **tipo** é `topo: {bloco: peso}` em manchas (`manchas` = tamanho, `grao` = quanto sorteio por bloco entra) e
`plantas: {densidade, mistura: {planta: peso}, tufos, variacao, manchas}`. A densidade varia em tufos e a espécie
em manchas maiores (campo florido de verdade, não confete). A planta que não para em pé sai: fora de solo, na
água, na encosta. A cana só fica encostada na água, e a vitória-régia só na água rasa. Plantas de 2 blocos
(capim alto, roseira, lilás) saem com as duas metades.

**Plantas da forja na mistura** (`terreno/plantas.py`; o `validar` recusa as outras): `oldstories:river_reed` (junco; na terra ou
no leito de até 3 de fundo, com o pé molhado), `blooming_lily` (só sobre a água rasa), `ground_pitcher`, `giant_fiddlehead` e
`healer_herb`. Desenho, lado e altura saem da posição; para fixar um, `oldstories:healer_herb[stage=2]`.

Tipos da Campina: `campo`, `campo_florido`, `pasto`, `terra_batida`, `lama`, `junco`, `pedra_de_margem`, `areia`,
`praia`, `serra`.

**Árvores (`vegetacao/arvores.yaml`).** Nenhuma árvore vanilla (os biomas `campina*` não têm).
- `especies`: `gerador`, `tronco`, `folha`, `altura`, `copa`, `variantes` (cada uma nas 4 rotações) e
  `distancia` (tronco a tronco). Folha sempre `persistent`. O tronco desce 3 blocos no chão. Os geradores:
  - `carvalho`: copa principal e 2 a 4 galhos com tufo;
  - `betula`: coluna estreita;
  - `macieira`: tronco curto, copa larga e baixa; uma fração das folhas vira `flor`;
  - `salgueiro`: copa em cúpula e uma cortina de folha caindo, com cipó na ponta;
  - `gigante`: o gerador das árvores gigantes do `osw`, com `base` numa espécie de `design/flora`;
  - `salgueiro_gigante` (`terreno/gigantes.py`, 2026-12-28): só em `avulsas`, feito sob medida para o ponto. A cortina acaba perto
    do chão de verdade, na subida e na descida; `livre` segura a copa fora de uma casa; `luz` acende a copa à noite. Usa os blocos do Vau:
    cortina, corda, achados (`pendurados`), `nepentes`, `raizes`, `musgo`, `cogumelos`. Campos no topo do arquivo.
- Onde nascem, nesta ordem (o marco tem prioridade):
  - `nenufares`: folhas de `giant_lily_pad` do tamanho de praças em que se pisa (`em`, `raio`, `corte`, `flor`, `luz`; `terreno/gigantes.py`);
  - `avulsas`: a árvore-marco em `em`; procura chão bom a até 8 blocos;
  - `pomares`: fileiras num retângulo girado;
  - `bosques`: contorno, espécies com peso, `espaco`, `densidade`;
  - `beira_agua`: entre `faixa: [min, max]` blocos da água, só nas `margens` pedidas;
  - `espalhadas`: soltas, só nos `tipos_chao` pedidos.
- Regras de todas:
  - fora da água, da encosta de pedra, da praia e da borda de 48 blocos da vitrine;
  - a pelo menos `longe_da_agua` blocos da água (menos `beira_agua`);
  - chão quase plano em volta do tronco (`declive`);
  - nenhum tronco a menos da `distancia` de outro.

**Olho de região (`out/terreno/regiao/index.html`).** A vitrine inteira em ladrilhos isométricos texturizados,
com zoom (roda) e arrastar, nomes por camada (relevo, água, áreas de chão, árvores) e a tecla 0 para ver tudo.
- Cada bloco vira um sprite feito pelo próprio olho do E1 (modelos e texturas do jogo, tinta, luz de face),
  numa projeção presa à grade de pixels: o bloco é um losango de 16 px de largura, e um bloco de altura sobe
  10 px. Todo bloco cai num deslocamento inteiro, e os sprites encaixam sem costura.
- A cena é o chão final, a água (mais escura onde é funda), as plantas, as árvores e a grama baixa do bioma.
  Essa última é **simulada** (o jogo sorteia a dele): 12% das colunas de grama sem planta.
- Ordem do pintor: o bloco com maior x + y + z fica na frente, com z-buffer entre as passadas.
- Nível 0 = 16 px por bloco (32 768 × 18 432 px em ladrilhos de 512). Cada nível reduz pela metade (7 níveis).
- Para a mesa do E4, o olho grava também `info.json` (a projeção), `altura.bin` (o y da superfície por coluna) e
  `cima.jpg` (a vista de cima) ([`MESA_PAGINA.md`](MESA_PAGINA.md)).
- Abrir: direto no navegador (`index.html`) ou servido (`python -m http.server 8765 --directory
  worldgen/out/terreno/regiao`). A página é a base da mesa do E4 (marcar, arrastar, propor).

## 5. Sessões

| Sessão | Entrega |
|---|---|
| 1 (2026-11-27) | pinceladas, rio, lago, export do pacote, biomas da Campina, mapa de cima e vista isométrica geral, primeiro rascunho da Campina |
| 2 (2026-11-27) | chão por área (com margens e praia em resolução de bloco), pincel de árvores por espécie, olho de região em ladrilhos isométricos texturizados com zoom |
| 3 (2026-11-27) | primeiro retorno do jogo: água sem degrau e sem derrame, rios com meandro e largura variando, fundo de lago e ilha com relevo, árvores pelo gerador do carvalho gigante, planalto e morro do marco mais altos |
| 4 | o próximo retorno do usuário, a cachoeira no capricho, portão |

## 6. Comandos e teste no jogo

```
python -m mesa terreno                 # monta, veste e desenha: mapa.png, iso.png e regiao/ (~3 min)
python -m mesa terreno --sem-regiao    # ... sem o olho de região (~1,5 min)
python -m mesa terreno --exportar      # ... e escreve o pacote no save da vitrine (servidor desligado)
```

**Primeira vez:**
1. `python -m osw datapack` (já rodado na sessão 1: os três biomas `campina*`) e **recompilar o mod**.
2. **Desligar o servidor e o cliente.**
3. `cd worldgen; python -m mesa terreno --exportar`: escreve `run-server/campina/oldstories/worldgen/` e põe
   os biomas novos no `level.dat` (com cópia em `level.dat_osw_backup`).
4. `python -m osw regen --world ../run-server/campina`: apaga as regiões que mudaram, ou seja, todas na
   primeira vez. As maquetes do E2 que estavam na bancada somem junto, mas os `.nbt` continuam em `generated/`,
   e o `/place template` as põe de volta: a bancada agora é um aplainado com o chão em y 64, no mesmo lugar.
5. Subir o servidor. O spawn fica no centro da vitrine. `/oldstories wg check` confere as alturas com o
   `golden.json`.

**Depois, para iterar:** mudar os `.yaml`, rodar `python -m mesa terreno --exportar` e
`python -m osw regen --world ../run-server/campina`, e subir.

## 7. Estado (2026-11-27)

Feito: pinceladas (`base`, `colina`, `vale`, `planalto` com `topo`, `serra`, `mar`, `suavizar`, `rugosidade`),
rio com trechos, margens, várzea, níveis em patamares, poço no pé das quedas; lago com beira recortada, ilhota
(buraco no polígono) e prainha; export no pacote; mapa e vista isométrica; testes em
`worldgen/tests/test_mesa_e3.py`. O rascunho da Campina tem a serra ao norte, o planalto do leste com a queda
de ~24 blocos em dois degraus, o rio até a baía do sul, o lago do oeste com ilhota, cinco colinas e o mar com
praia.

**Rascunho 2 (mesmo dia), a pedido do usuário ("mais acidentado, mais rios, mais lagos, mais fantasy"):**
- planície mais ondulada;
- espigão rochoso no oeste e crista no meio, que o rio atravessa por uma garganta;
- planalto em dois andares com duas quedas, e uma terceira queda pela face leste;
- cinco rios (o principal, dois afluentes, o sangradouro do lago do oeste e o ribeirão do leste);
- quatro lagos (lago do oeste, lago do planalto, lagoa alta, lagoa dos juncos);
- morros em terraços, campo de pedras-agulha, cabo de falésia e agulhas no mar.

Limites conhecidos:
- A areia da praia segue o bioma, que tem pixels de 16 blocos (com o deslocamento de 10 blocos do ruído). A borda
  fica em degraus. Isso se resolve com o chão por área na sessão 2.
- As margens do rio são todas de grama por enquanto: o tipo de margem só muda a forma e o leito.
- A planície ainda é mansa. Os acentos (formações, menires) são peças do E6. Mais relevo é só ajustar os `.yaml`.

**Sessão 2 (mesmo dia):** chão por área, margens com material, praia em resolução de bloco, árvores e o olho
de região (seção 4). O rascunho da Campina ganhou:
- campos floridos no vale do afluente, ao sul do lago do oeste, no pé do morrote do vau e no planalto alto;
- pastos no leste (até a colina do sul) e no oeste, a trilha de terra batida do vau e os brejos da lagoa dos
  juncos e da boca do sangradouro;
- margens de pedra, areia, lama e junco nos rios; junco no lago do oeste e na lagoa dos juncos; pedra nos dois
  lagos do planalto; a praia do mar;
- ~2 000 árvores:
  - o carvalho-marco gigante, sozinho no alto da colina do oeste;
  - o pomar de macieiras entre o rio e o pasto;
  - a mata do espigão (carvalho e bétula), o bosque do pé da serra (bétulas) e o capão de carvalhos da colina
    do sul;
  - as bétulas do planalto alto, os salgueiros nas margens de junco e lama e os carvalhos soltos no campo.

O export leva tudo para o jogo, mas ainda não foi testado lá: falta o primeiro export depois de recompilar
(seção 6). Limites conhecidos:
- A margem de tipo `pedra` é só uma faixa de 2 blocos de pedra. O barranco alto continua de grama onde não é
  encosta forte.
- A grama baixa do bioma no olho é sorteada pelo olho, não pelo jogo: as touceiras não estão no mesmo lugar.
- Nenhuma árvore desvia de construção: as construções só ganham lugar no E5, e o chão por área terá de abrir
  espaço para elas.

**Sessão 3 (mesmo dia), o primeiro olhar no jogo.** O usuário: "já ficou 10000x mais interessante que o
osw". Pediu:
- rios menos retos, com profundidade e forma variando;
- árvores com mais graça: as básicas no nível do carvalho gigante, mas sem virar floresta (é campina);
- relevo debaixo d'água em volta da ilha;
- nada de planta de terra debaixo d'água;
- consertar as alturas dos rios e lagos;
- o planalto do carvalho mais extremo, chamando atenção.

O que mudou:
- **Água (seção 3):** estirões, rio no nível do lago, dique, meandro grande, largura e fundo variando, curva
  assimétrica, fundo de lago e encosta submersa da ilha. Resultado medido na Campina: as colunas de água que
  derramavam no seco caíram de 566 para 19 (todas em emenda de corredeira), os corpos de água no pacote de 280
  para 85, e cada lago tem um nível só (a lagoa dos juncos tinha 64 e 66).
- **Plantas:** nenhuma planta de terra onde a água vizinha está acima do chão dela.
- **Árvores:** o gerador `galhada` (o do carvalho gigante do osw: raízes em aleta, base que alarga, galhos com
  tufo, copa achatada) para todas as espécies, em tamanho de campina: `carvalho` (12-17 blocos), `carvalho_jovem`,
  `betula`, `macieira` (com flor) e `salgueiro` (com a cortina). Corrigido um erro do gigante: a árvore ficava
  1 bloco acima do chão, com as raízes soltas na grama. Ficaram ~1 200 árvores, maiores e mais espaçadas.
- **Relevo:** o planalto do leste subiu de 112 para 132 e o alto de 134 para 168 (os dois lagos subiram junto).
  O planalto alto agora entra na serra: antes havia uma vala no pé da serra, e o córrego chegava 21 blocos
  abaixo da lagoa alta. A colina do oeste ganhou o **morro do marco**, uma mesa de penhasco no topo 156 com o
  carvalho gigante sozinho em cima.
