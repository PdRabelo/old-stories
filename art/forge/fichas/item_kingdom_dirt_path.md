# Ficha: Terra batida de caminho (`kingdom_dirt_path`)

> Status: rascunho (Projeto Mesa, lote 1, onda 1, 2026-11-26), aguardando a parada 1.
>
> **Aprovada na parada 1 (2026-11-26).** Conceito A (`ctm`, sulco paralelo à margem). Estrada canônica de **2 de largura** (calibra o RUT). O terreiro das fazendas usa este mesmo bloco. Margem de capim também contra o calçamento. Encosta: estrada rente ao terreno por enquanto; a conexão em y±1 (Java) fica para outra sessão.

## Fase 3 (forma), onda 2, 2026-11-26
- Arquivo: `art/forge/block/blocks/kingdom_dirt_path.py` (`ctm`, `pattern` 64x64 4x4 + `connect` pintado à mão por
  campo de distância à margem, quadrante a quadrante). Cartão `art/forge/out/block/kingdom_dirt_path_card.png`;
  chão montado (S, T, cruzamento de 2, L de 1, reta de 3, terreiro encostando no calçamento, de cima, longe,
  andando, luz baixa) `art/forge/out/block/kingdom_dirt_path_chao.png`; cena do olho com o calçamento
  `art/forge/out/block/kingdom_dirt_path_cena_rua.png` (e sozinho como rua de 3: `..._cena_rua_sozinho.png`).
- **RUT = 6** (bitola de 20 px na estrada de 2, ~1,25 bloco). Canto de fora (`single`) com margem de raio 9: o
  sulco dobra num arco de raio 3; canto de dentro (`inner`): quarto de volta de raio 6 em volta do canto.
  `vertical` = `horizontal` girado. Margem e fundura do sulco por ruído periódico em 16 (emendam entre blocos).
- Conferido: o sulco dobra em S, T, cruzamento, L e ponta morta e nunca desenha grade; o terreiro fica com a
  trilha contornando a borda e o miolo liso.
- Crítica depois da passada: de longe lê como estrada de terra clara com borda de capim e um traço fino de
  roda de cada lado; o mais genérico ainda é o miolo (terra lisa quase de areia; casco e pedrinha repetem a cada
  4 blocos e a poça seca quase não aparece); na fase 4: sombra/lábio do sulco com a luz de cima coerente nas 4
  direções, miolo com mais vida (casco menos visível em grade de 4, poça legível) e pedrisco do calcário
  combinado com o `kingdom_cobble_street`.
- Abaixo da ficha: o bloco sozinho (e o cubo na mão) vira um "alvo" (margem redonda + anel do sulco de raio
  3); a estrada de 1 tem os dois sulcos quase colados (lê como uma faixa escura no meio, aceito: trilha);
  laterais expostas mostram a margem (lacuna 1, já prevista); sem 15/16 (degrau só pintado).

## Conceito
- **Uma frase:** a estrada que se desenha sozinha: a terra batida tem uma margem que esfarela em pedrisco e
  capim, e o sulco de roda corre paralelo a essa margem, então ele vira junto com qualquer curva da estrada e
  nunca desenha grade.
- **O que é e para que serve:** chão das estradas entre sítios, trilhas e terreiros das fazendas da Campina
  (ficha `docs/VITRINE_1_BLOCOS.md`, seção 1, "Terra batida de caminho", P1). De cima, é o traço que liga as
  coisas no mapa isométrico.
- **De quem é e de onde vem:** do Reino central, rural e próspero mas gasto. Ninguém fez: é terra que carroça
  de boi, casco e bota compactaram em anos. Quem usa são camponeses, mercadores e a patrulha.
- **Investimento (em palavras):** simples e honesto, mas com uma ideia: terra clara e lisa no meio, a vida toda
  na borda (pedrisco, capim, a sombra do degrau) e o sulco seguindo a borda. Nada de enfeite no miolo além de
  casco, pedrinha e uma rachadura de poça seca.
- **Referências:** ficha da vitrine (seção 0 e a ficha do bloco); `blocks/stained_glass.py` (padrão 4x4 +
  borda `connect` composta numa folha só, o piso de qualidade); `blocks/half_timber.py` (como pintar a folha
  do padrão com `Tile(size=64)`); `blocks/white_sand.py` e `town_plaster.py` (superfície amorfa que não
  desenha a grade); `ctm.py` (a conta dos quadrantes). Faz par com `kingdom_cobble_street` (lote 1, outro
  subagente) e com a grama do terreno.

## Como é visto no jogo
- **Onde e de que distância:** (1) de cima, no mapa isométrico da mesa: é o traço da estrada entre o verde, e
  precisa ler como "estrada de terra" e não como "buraco de terra"; (2) andando sobre ela, a 2-16 blocos, de
  dia e de noite, sempre olhando para baixo e para a frente, ao longo da estrada.
- **Perspectivas que importam:** de cima numa curva em S, num T e num cruzamento; estrada de 1, 2 e 3 de
  largura; ao lado da grama e encostando no calçamento; de perto andando; a 16 blocos (a estrada vira uma
  faixa clara com duas linhas finas). O cubo na mão e na prateleira importa pouco.

## A investigação pedida: o `ctm` segue a direção num chão?
**Sim, sem mexer na biblioteca**, se o sulco morar na borda e não no miolo. A conta do `ctm` (`ctm.py`,
`CtmModel.java`) é o método compacto: cada quadrante 8x8 da face de cima olha o vizinho do lado (X), o de
cima/baixo (Z) e a diagonal, e escolhe entre `single`, `horizontal`, `vertical`, `inner` e `center`. Isso é
uma borda que acompanha o contorno da área conectada, então:

| trecho | quadrantes que aparecem | o que se vê |
|---|---|---|
| estrada leste-oeste, 1 de largura | `horizontal` | margem nos dois lados e o sulco paralelo a ela, correndo em X |
| estrada norte-sul | `vertical` | o mesmo, correndo em Z |
| estrada de 2 ou 3 de largura | `horizontal` nas fileiras de fora, `center` no meio | um sulco perto de cada margem; o meio liso |
| curva em L | `single` no canto de fora, `inner` no de dentro | o sulco dobra: um quarto de volta por fora, um L pequeno por dentro |
| T e cruzamento | `inner` nos cantos | os sulcos se encontram sem cruzar como grade |
| fim da estrada | `single` na ponta | o sulco faz a volta (lê como o retorno da carroça) |
| terreiro grande | `center` dentro, borda em volta | miolo liso, a trilha de roda contornando a borda |

O sulco nunca desenha grade porque ele não existe por bloco: existe por **contorno**. Uma variante rara com
sulco (a outra saída da ficha) não segue a curva.

**O truque da distância do sulco à margem (`RUT`, a testar na fase 3, 5 a 7 px):** na estrada de 1 de
largura, os dois sulcos (o da metade de cima e o da de baixo) ficam a 16 − 2·RUT px um do outro; na de 2, a
32 − 2·RUT px. Com RUT ≈ 6: trilha de 1 = dois sulcos finos juntos no meio (trilha de carrinho de mão, ou
"o meio pisado"); estrada de 2 = bitola de ~1,25 bloco (carroça de boi, a escala certa); de 3 = sulcos perto
das margens. A estrada canônica do Reino é **de 2**.

**Custo:** zero na biblioteca. O arquivo do bloco devolve `pattern` (folha 64x64, 4x4 blocos) e `connect` (5
desenhos 16x16 pintados à mão, não `connect_set`, porque a margem precisa de pedrisco e capim e o sulco é
uma linha a RUT px da borda); o install já compõe a folha `composed` (80 x 272: 5 tipos × 16 pedaços + nenhum
`isolated`). O que custa é o que o motor **não** faz (ver "Lacunas").

## Forma
- **Tipo da forja:** `ctm` (`render_type` cutout, opaco), `pattern` 4x4 + `connect` desenhado à mão.
  Sem variantes (o `ctm` não sorteia; quem quebra a repetição é a folha 4x4 por posição). Sem família.
- **Silhueta escolhida:** é um cubo; a "silhueta" é de cima: faixa clara de terra com margem irregular de
  pedrisco e capim e dois traços escuros finos paralelos à margem.
- **Ponto focal:** **o sulco junto à margem.** É a única linha escura contínua do bloco (1 px de sombra + 1 px
  de fundo + 1 px de lábio claro, com a luz vindo de cima, como o bisel do `patches`), e é o que diz
  "estrada" de cima e de longe. O miolo fica um ou dois tons mais calmo.
- **Onde vai o detalhe:**
  1. **A margem (`connect`, 2-3 px):** a terra esfarela em pedrinhas de 1-2 px (calcário creme do Reino, o
     mesmo da cantaria e do calçamento: a estrada e a cidade são da mesma pedra), dois ou três tufos de capim
     de 1-2 px entrando, e 1 px de sombra do lado de dentro, como se a estrada fosse 1 px mais baixa que a
     grama (o "15/16" pintado, ver abaixo). Desenhada para casar em qualquer corte: `horizontal` e
     `vertical` são o mesmo desenho girado; `single` e `inner` são os cantos arredondados (o sulco dobra num
     arco de 2-3 px, nunca em ângulo reto).
  2. **O sulco (`connect`, a RUT px da borda):** contínuo de quadrante a quadrante (as pontas do desenho
     `horizontal` têm que bater com as do `inner` e do `single`; conferir no `ctmtest` e no cartão).
  3. **O miolo (`pattern`, folha 64x64):** terra compactada clara e lisa, com aglomerados grandes
     (`clusters(period=8)`) e pouca granulação; por folha: 5-7 marcas de casco (crescente de 3 px, um tom
     mais escuro, em orientações variadas: casco não tem direção), 8-12 pedrinhas de 1 px, uma laje de pedra
     cravada de 3x2 px, e uma mancha de poça seca rachada (placas de 3-4 px com fissura fina) num dos 16
     pedaços. Nada de faixa nem de direção no miolo.
- **Tamanho e orçamento:** folha `pattern` 64x64 + 5 desenhos 16x16; o QA do `ctm` avisa acima de 64 cores
  nas texturas: miolo com 6-8 tons, margem e sulco reaproveitando os tons do miolo mais pedra (3) e capim (3).
- **Bloco:** faces todas iguais (limite do motor, ver "Lacunas"); `sound="gravel"` (passo de terra com
  pedrisco; `mud` fica para a lama de margem); sem luz; colisão cheia.
- **Altura 15/16:** **não nesta onda.** O carregador `oldstories:ctm` monta os quads nos planos do cubo
  inteiro e a forja não tem bloco de colisão rebaixada (ver "Lacunas"). No lugar, o degrau é **pintado**: 1 px
  de sombra na margem, do lado de dentro, dá a leitura de "estrada mais baixa que a grama" de cima. Se o jogo
  mostrar que não basta, o 15/16 entra no lote 6 com o Java.

## Cor e material
- **Materiais:** `Tile(..., size=64, color="free", material="sand")` no miolo (faixa de 4 a 6 tons, a mais
  perto de terra lisa; se o QA pedir mais, `stone`); pedrinhas em `blob` pequeno com bisel; margem e sulco
  pintados direto (RGBA) com as rampas abaixo.
- **Rampas (escuro -> claro), a calibrar no cartão:**
  - terra batida: ocre de argila seca, quente e clara, **mais amarela e mais clara que o dirt vanilla**
    (avermelhado) e mais quente que o `dirt_path` vanilla; derivada de Couro `b` -> Palha `d` -> Pergaminho
    velho `e` (ex.: `#5a4330`, `#7d6044`, `#9c7d58`, `#b59772`, `#c9ae88`); o miolo vive nos 3 tons do meio;
  - sulco: os dois tons de baixo da mesma rampa (o sulco é sombra da própria terra, nunca preto);
  - pedrisco: o calcário creme do Reino (a mesma rampa do calçamento e da cantaria; combinar com o subagente
    do `kingdom_cobble_street`);
  - capim da margem: Folha `q` / Campo `r` / Broto `s`, puxado para o verde da grama do bioma da Campina.
- **Par com o calçamento e a grama, de cima:** grama = verde médio; terra = ocre claro (a faixa mais clara do
  chão); calçamento = creme acinzentado com juntas de terra escura (a junta é o tom de sulco da terra: as duas
  são a mesma família). Ordem de L de cima: calçamento ≈ terra > grama, separados por matiz (cinza-creme x
  ocre x verde).
- **Brilho:** nenhum. **Animação:** nenhuma.
- **Evitar:** cara de dirt / coarse dirt vanilla (granulação fina uniforme, avermelhada, pintas pretas);
  sulco em todo bloco ou em direção fixa; contorno escuro em volta do bloco (a borda só existe onde a estrada
  acaba); marca grande que só existe uma vez por tile (a repetição 16 no miolo; a folha 4x4 resolve, mas a
  mancha de poça precisa estar num pedaço só e ser pequena); sulco largo demais (a 16 blocos vira "trilho").

## Lacunas do motor (nada implementado; o principal decide)
1. **O `ctm` vale nas 6 faces.** Onde a estrada fica exposta de lado (barranco, degrau, borda do mapa
   isométrico), a face lateral mostra a margem e o sulco deitados, como estrias. Faltaria uma opção por face
   no carregador (ex.: `"faces": ["up"]` no modelo e uma textura lisa para as outras; `CtmModel.java` +
   `ctm.model_json`). Sem ela: worldgen põe a estrada rente ao terreno (laterais escondidas) e a margem é
   desenhada para não ficar feia de lado (pedrisco e capim, sem linha reta forte).
2. **"Igual" = o mesmo bloco, no mesmo plano.** Num degrau de subida (vizinho em y ± 1) a conexão quebra: o
   sulco faz a volta em U dos dois lados de cada degrau, e a estrada em encosta vira segmentos. Faltaria, só na
   face de cima, contar como igual o mesmo bloco em y ± 1 (como o fio de redstone). É a lacuna que mais pesa
   na Campina, que é ondulada.
3. **Junção com outro bloco.** Onde a terra encosta no `kingdom_cobble_street` (ou no futuro
   `kingdom_cobble_worn`) aparece a margem com capim. Pode ser desejável (a terra termina na rua de pedra), mas
   se não for, faltaria um grupo de conexão (tag) no carregador.
4. **Altura 15/16:** o carregador teria que aceitar uma altura (`"height": 15`) para a face de cima e as
   laterais, e o bloco precisaria de colisão e sombra de 15/16 (tipo novo em Java, lote 6).
5. **Sem família no `ctm`:** laje e escada de terra batida (para a estrada subir a encosta liso) não saem;
   faltaria família a partir do pedaço `center` da folha, sem conexão.
6. **Cartão do `ctm` é de parede.** Para julgar um chão faltaria uma fileira de piso no `ctm.card`: estrada de
   1, 2 e 3 de largura em S, T e cruzamento vista de cima e em 3/4, ao lado de grama, encostando no calçamento,
   a 6 e a 16 blocos e com luz baixa. Sem ela, a fase 3 julga pelo "piso 3x3" e pelo `ctmtest`.
7. **O olho isométrico da mesa** (E3) tem que aplicar a conta do `ctm` (o `ctm.add_to_scene` da forja já
   faz); se pintar só a partícula, o mapa mostra a terra sem margem nem sulco.

## Alternativa (não escolhida): "Terreiro pisado"
- **Uma frase:** `cube_all` com 4 variantes sorteadas (pesos ~55/20/20/5): terra batida clara com marcas de
  casco, pedrisco e lajinha cravada, e a variante rara com uma **poça seca rachada** em placas; sem sulco de
  roda nenhum (sulco com direção fixa num bloco sorteado sempre erra a curva).
- **Leitura:** textura sem direção; a estrada lê só pelo contraste de cor com a grama. Funciona em degrau,
  encosta, lateral exposta, família (laje e escada) e em qualquer renderizador, sem nenhuma lacuna.
- **Por que não:** é exatamente o risco do lote C ("limpo, mas básico"): uma textura boa sem ideia de forma, e
  de cima a estrada vira uma mancha ocre sem margem nem rumo. Fica como **reserva barata**: o miolo do conceito
  escolhido é esta mesma textura (a folha `pattern`), então, se as lacunas 1 e 2 pesarem demais no jogo, ela
  sai do mesmo arquivo, e também serve de bloco de terreiro e de laje/escada.

## Por que o escolhido
A ficha pede "um `ctm` que siga a direção" e o motor já faz isso, desde que o sulco seja parte da borda: a
ideia própria do bloco é a estrada que traça o próprio contorno e a própria trilha de roda, em qualquer curva,
sem o construtor girar nada. De cima, no mapa, é isso que separa uma estrada de um remendo de terra. O custo é
zero na biblioteca; as lacunas são do lado do jogo (degrau e laterais) e têm saída de construção (estrada
rente ao chão) até o Java do lote 6.

## Dúvidas para a parada 1
- A estrada canônica do Reino é de **2 de largura**? (O `RUT` é calibrado para ela; a de 1 vira trilha de
  carrinho de mão, a de 3 tem os sulcos perto das margens.)
- O terreiro das fazendas usa este bloco (sulco contornando a borda do terreiro) ou o "terreiro pisado" da
  alternativa como bloco à parte?
- A margem com capim também onde a terra encosta no calçamento, ou isso pede o grupo de conexão (lacuna 3)?
- Vale pedir já ao principal a lacuna 2 (degrau em y ± 1) para o lote 6, ou a construção segura com estrada
  rente e laje de outro material?

## Lang
- pt-br: Terra batida de caminho · en: Packed dirt road
- desc: "Terra pisada por casco e roda. Caminhos iguais emendam: a margem e o sulco seguem a curva."

## Teste no jogo
- Criativo: estrada de 1, 2 e 3 de largura, reta (leste-oeste e norte-sul), curva em L, S, T, cruzamento e
  ponta morta; olhar de cima (F5 alto) e andando. O sulco tem que dobrar na curva e nunca formar grade.
- Uma estrada subindo um degrau de 1 bloco (lacuna 2: o sulco faz a volta no degrau?) e um barranco com a
  lateral exposta (lacuna 1).
- Ao lado de grama do bioma da Campina (o capim da margem casa com a grama?), encostando no calçamento.
- A 8 e a 16 blocos, de dia e à noite; som de passo; o cubo sozinho na mão (moldura de margem em volta).
