# Ficha: Flores do campo (família, 7 espécies)

> Status: rascunho (onda 1 do lote 1 do Projeto Mesa, 2026-11-26). Ficha de **família**: um bloco `plant` por
> espécie, uma subseção por espécie. A entrevista foi substituída pela ficha "Flores do campo" de
> `docs/VITRINE_1_BLOCOS.md` (seção 5) e pela seção 0 do mesmo arquivo.
>
> **Aprovada na parada 1 (2026-11-26).** Conceito A (mancha e sentinela, cruz), **7 espécies**; o trevo-vermelho fica para depois. Flores e capim em cor livre, sem tinta de bioma. L2 já existe: as espécies de mancha podem ter 2 variantes.

> **Fase 3 feita (onda 2, 2026-11-26), aguardando a parada 2.** Silhueta e forma das 7, pintura básica (sem a
> fina). Cada sprite é uma grade 16x16 no arquivo da espécie, pintada por `blocks/_meadow_common.py` (verdes
> iguais à rampa "verde" do `tall_meadow_grass`). Variantes: botão-de-ouro, não-me-esqueças, margarida e papoula
> têm 2. Fração de flor medida: botão-de-ouro 37%, não-me-esqueças 57%, margarida 38%, papoula 31% (v0, a da
> cápsula) e 41% (v1, duas taças), verbasco 26%, centáurea 45%, cenoura-brava 26%. Desvios: a margarida ficou com
> 2 cabeças de frente + 1 de três quartos (a faixa contínua de 4-5 cabeças virava um "X" branco na cruz vista de
> lado); o verbasco voltou uma vez (lia como espiga de trigo): roseta felpuda maior e mais clara, haste grossa
> cinza-esverdeada, espiga de botões cinza-verde com flores amarelo-manteiga espaçadas (amarelo ~11% dos px);
> o não-me-esqueças tem 7 px (o QA avisa "some no mundo": de propósito, vive no capim baixo).

## Conceito
- **Uma frase:** *Mancha e sentinela.* Sete flores da campina divididas em dois papéis: as de **mancha**
  (muitas cabeças, baixas ou médias, plantadas em manchas de uma espécie só) e as **sentinelas** (altas, poucas
  cabeças acima do capim, espalhadas uma a uma). Cada cor da ficha tem uma de cada papel, e cada espécie tem um
  gesto que só ela tem.
- **O que é e para que serve:** decoração de chão. Dá cor à planície vista de cima (mapa isométrico da mesa) e
  vida ao campo de perto, crescendo no meio do `tall_meadow_grass`. Não se colhe, não tem efeito.
- **De quem é e de onde vem:** da campina do Reino central: pasto, beira de caminho, borda de lavoura, solo
  revolvido, ruína. Ninguém plantou (exceto o não-me-esqueças nos túmulos).
- **Investimento (em palavras):** simples de propósito. Uma textura 16×16 por espécie, cor livre, sem brilho,
  sem animação. O trabalho está na silhueta e em onde ficam as pétalas no sprite, não no número de cores.
- **Afinidade e lore:** uma espécie carrega lore sem virar item mágico: o **não-me-esqueças** nasce sobre as
  pedras das ruínas do Antigo Império, em muros velhos e em túmulos. O povo diz que ele nasce "onde alguém foi
  lembrado" e põe a flor nas covas. Visto do mapa, é um azul-claro que marca ruína e cemitério: a memória (tema
  do GDD §3) aparecendo como paisagem, sem luz nem efeito. As outras são flores comuns.
- **Referências:** `docs/VITRINE_1_BLOCOS.md` (seções 0 e 5); `art/forge/block/blocks/ivy.py` (sprite de cor
  livre com dois tons de folha, o ponto de partida do código); `field_herb.py` (rampas de caule e folha que já
  existem na campina); `veil_cluster.py` (o tipo cruz e o seu cartão). Plantas reais: *Ranunculus acris*,
  *Centaurea cyanus*, *Leucanthemum vulgare*, *Papaver rhoeas*, *Myosotis*, *Daucus carota*, *Verbascum
  thapsus* (o gesto de cada uma, não a ilustração botânica).

## Como é visto no jogo
- **Onde e de que distância:**
  1. **De cima, no mapa isométrico da mesa (55°).** É a função do bloco. A 55° uma placa vertical encolhe para
     ~57% da altura e as duas placas da cruz mostram juntas mais ou menos metade da área de um topo de bloco. O
     que dá a mancha não é uma flor: é **a fração de pixels de pétala** em cada bloco vezes **quantos blocos
     seguidos** têm a mesma espécie. Uma flor sozinha vira um ponto; dez papoulas juntas viram vermelho.
  2. **No jogo, a 2–16 blocos, andando pelo campo** (de pé, olho a 1,62). As flores ficam no meio do capim: o
     capim vizinho esconde a parte de baixo de cada cruz. As espécies de mancha baixas vivem onde o capim é
     baixo; as sentinelas têm a cabeça acima do capim alto.
  3. **De perto (1–3 blocos),** cada espécie tem que ser outra planta, não a mesma recolorida, e não a flor
     vanilla (papoula, centáurea, margarida e dente-de-leão vanilla são uma cabeça numa haste; aqui nenhuma é).
- **Perspectivas que importam:** cena de campo a 55° (mapa), a 6 e 16 blocos no meio do capim, de dia e ao
  pôr do sol (a luz baixa avermelhada come a papoula), de perto, e o ícone no inventário (o sprite plano). A
  cruz é espelhada pelas rotações do blockstate: todo sprite tem que ficar bom espelhado.

## Forma
- **Tipo da forja:** `plant` (cruz, sem colisão; `PlantBlock` com `offsetType XZ`, que desloca cada flor até
  ¼ de bloco como a flor vanilla) — um arquivo `art/forge/block/blocks/<id>.py` por espécie, `build()` →
  `{"plant": Sprite 16×16}` com `color="free"`.
- **Regra da família (vale para as sete):**
  - **Verde embaixo, cor em cima.** As pétalas ficam na metade de cima da silhueta da espécie; caule e folha
    embaixo. É a parte de cima que aparece acima do capim e a que o mapa vê primeiro.
  - **Várias cabeças por bloco** (3 a 10, conforme a espécie), em alturas desencontradas: uma touceira, não uma
    flor. É o que separa de vanilla e o que enche o mapa de cor.
  - **Fração de pétala:** espécies de mancha com pétala em **≥ 35%** dos pixels opacos; sentinelas ≥ 20%.
    (Conferir na fase 3 contando pixels; se o motor ganhar a estatística, melhor.)
  - **Contorno:** sem contorno de Tinta (planta de 16 px com contorno preto vira desenho animado e cria uma
    grade escura no campo). `outline=False` como na hera, ou o seletivo da própria cor só nas pétalas claras.
    O contraste com o fundo vem do valor da pétala contra o verde.
  - **Caule e folha da campina:** os verdes saem das rampas que a campina já tem (`CAULE`/`FOLHA` do
    `field_herb`, Campo da casa) e **combinam com o `tall_meadow_grass`** (o principal confere as duas fichas
    juntas): as flores crescem no meio do capim e dois verdes que brigam viram ruído.
  - **Espelhável:** nada que dependa de lado (sem "luz da esquerda" forte no sprite; luz de cima).
  - **Raiz:** sempre algo nas duas linhas de baixo (o QA avisa se a planta flutua).
- **Ponto focal (da família):** a cabeça de cada espécie, com o detalhe-assinatura (ver cada subseção). O verde
  fica um ou dois tons mais calmo.
- **Onde vai o detalhe:** (1) o recorte da cabeça e o detalhe-assinatura; (2) o gesto do caule (ramificado,
  curvo, reto, em vela); (3) a forma da folha de baixo (lobada, linear, em colher, felpuda).
- **Tamanho e orçamento:** 16×16, 6 a 10 cores por espécie, sem animação.

### Bloco: as espécies
Alturas em px do sprite (a linha 15 é o chão). "Mancha" = plantar em grupos de uma espécie; "sentinela" =
plantar solta, uma a cada tantos blocos.

| papel | amarelo | azul-violeta | branco | vermelho |
|---|---|---|---|---|
| mancha | botão-de-ouro (8 px) | não-me-esqueças (6 px, lore) | margarida-do-campo (10 px) | papoula-dos-campos (14 px) |
| sentinela | verbasco (16 px) | centáurea-azul (13 px) | cenoura-brava (15 px) | — (opcional: trevo-vermelho é mancha baixa) |

#### 1. Botão-de-ouro · `buttercup` · mancha baixa, amarelo
- **Silhueta:** cúpula baixa e solta, 8 px de altura, 12–13 px de largura. 5 a 6 copinhos de 2×2/3×2 px nas
  linhas 8–11, presos por hastes de 1 px que se bifurcam em Y; embaixo (linhas 13–15) folhas recortadas em "pé
  de galinha" (3 lobos).
- **Assinatura:** o **brilho de laca**: 1 px quase branco em cada copinho (o botão-de-ouro é a única flor do
  campo que reflete). É o único pixel especular da família.
- **Cor:** amarelo-gema saturado, do âmbar ao amarelo-limão claro; laca creme quase branca. Interior do
  copinho um tom mais escuro.
- **Onde cresce:** pasto e beira de caminho, em capim baixo; tapetes largos (é a mancha amarela grande do mapa).

#### 2. Não-me-esqueças · `forget_me_not` · mancha baixa, azul-claro (a espécie de lore)
- **Silhueta:** almofada redonda de 6 px de altura (linhas 10–15), 11–12 px de largura. 8 a 10 florzinhas em
  "+" de 3×3 px com o olho de 1 px no centro, encostadas umas nas outras; numa ponta, o **cacho enrolado**
  (cauda de escorpião) com 2–3 botões rosados. Folhinhas ovais verde-macio por baixo.
- **Assinatura:** botão **rosa** que abre **azul** (a planta real faz isso) e o olho amarelo com anel branco.
- **Cor:** azul-céu claro e frio (mais claro e menos violeta que a centáurea, para os dois azuis não se
  confundirem), olho amarelo, anel creme, botões rosa-pálido. Pode puxar um fio para o Véu (ciano) sem chegar
  nele: nada de brilho, nada de Lume.
- **Onde cresce:** só sobre e em volta das **ruínas imperiais**, muros velhos, túmulos e beira d'água úmida.
  Visto de cima, uma névoa azul-clara em volta da pedra: o mapa conta onde houve gente.
- **Desc (lang):** "Florzinha azul que cobre as pedras das ruínas e os túmulos. Dizem que nasce onde alguém foi
  lembrado."

#### 3. Margarida-do-campo · `field_daisy` · mancha média, branco
- **Silhueta:** monte de 10 px, largo (13–14 px), com 4 a 5 cabeças **todas na mesma altura** (linhas 5–9),
  encostadas, de frente e de três quartos (elipses de 5×3 e 4×2), mais 1 botão fechado; hastes retas; folhas
  em colher na base.
- **Assinatura:** a "mesa branca": as cabeças niveladas formam uma faixa branca contínua no alto do sprite, que
  é o que o mapa lê. Miolo amarelo de 2×1/2×2, raios brancos com 1 px de sombra entre eles.
- **Cor:** branco-creme quente (não branco puro: o branco puro estoura no mapa e briga com o reboco caiado),
  sombra lilás-cinza nas pétalas de baixo, miolo amarelo-ovo.
- **Onde cresce:** prado aberto, manchas médias; mistura bem nas bordas com o botão-de-ouro.

#### 4. Papoula-dos-campos · `corn_poppy` · mancha alta, vermelho
- **Silhueta:** 14 px. Três hastes sinuosas e peludas: na mais alta, **uma taça aberta** de 5×4 px (linhas 2–5)
  com 4 pétalas amarrotadas; na do meio, **o botão de cabeça baixa** (haste em gancho, botão pendurado para
  baixo, verde com o vermelho aparecendo pela fenda); na terceira, **a cápsula** (pimenteiro cinza-verde com
  coroa chata). A vida inteira da flor numa planta. Folhas recortadas só embaixo.
- **Assinatura:** o botão em gancho e a **mancha escura** (preto-violeta) no fundo da taça.
- **Cor:** escarlate (vermelho-garança puxando para o laranja), com a borda das pétalas um tom mais claro e
  quente: vermelho é a cor de menor valor da família, e sem a borda clara ele some no verde a 16 blocos e no
  mapa. Haste verde-acinzentada clara.
- **Onde cresce:** solo revolvido: borda de lavoura, beira de estrada, pé de ruína e entulho. Manchas compridas
  (faixas) ao longo das bordas.

#### 5. Verbasco · `mullein` · sentinela, amarelo
- **Silhueta:** 16 px, o bloco inteiro. Roseta de folhas **largas e felpudas** na base (linhas 11–15, 12–13 px
  de largura, cinza-esverdeado prateado) e **uma vela**: espiga grossa de 3 px subindo reta até o topo, com as
  flores amarelas abrindo num anel no meio da espiga (embaixo nós de semente, em cima botões verdes).
- **Assinatura:** a vela. Uma exclamação no campo; nenhuma outra espécie tem uma haste só.
- **Cor:** folha prata-oliva (bem diferente do verde do capim), flores amarelo-manteiga (menos saturado que o
  botão-de-ouro, para não serem a mesma flor).
- **Onde cresce:** chão pedregoso, pé de ruína, beira de caminho seco. Sozinho, um a cada 20–40 blocos.

#### 6. Centáurea-azul · `bluebottle` · sentinela, azul-violeta
- **Silhueta:** 13 px, um **candelabro**: haste fina que se divide em 2–3 braços, com 3 cabeças em alturas
  diferentes (topos nas linhas 3, 5 e 7). Cada cabeça: leque franjado de 5×3 px (florzinhas tubulares em
  ponta, 1 px de vão entre elas = a franja), miolo violeta-escuro, e embaixo **a pinha de brácteas** (2×2,
  cinza-verde com pontinhos escuros). Folhas lineares e estreitas, cinza-prateadas, poucas.
- **Assinatura:** a franja em leque e a pinha escamada embaixo da cabeça.
- **Cor:** azul-cobalto médio (nunca marinho: escuro some de cima), miolo violeta, haste cinza-verde.
- **Onde cresce:** no meio do capim alto e na borda do trigo; as cabeças ficam acima do capim. Uma a cada
  8–15 blocos, às vezes em trios.

#### 7. Cenoura-brava · `wild_carrot` · sentinela, branco
- **Silhueta:** 15 px. Haste reta que se abre em raios no alto num **guarda-chuva chato**: uma faixa rendada de
  10–11 px de largura e 2–3 px de altura (linhas 1–3), pontos brancos com vãos, levemente abaulada; um segundo
  guarda-chuva menor, mais baixo, **fechado em ninho** (côncavo, palha-acastanhado: o que já sementou). Folhas
  finamente recortadas (de samambaia) só na base.
- **Assinatura:** **a florzinha púrpura-escura no centro** do guarda-chuva (a cenoura-brava real tem). É o
  ponto que faz a pessoa chegar perto.
- **Cor:** branco-osso (mais frio e mais cinza que a margarida, para os dois brancos não serem iguais), ponto
  púrpura-vinho, ninho palha.
- **Onde cresce:** beira de caminho e pasto alto. É o traço horizontal mais forte que uma cruz consegue: no
  mapa, um risco branco acima do capim.

#### (opcional) 8. Trevo-vermelho · `red_clover` · mancha baixa, rosa-avermelhado
- Só se o principal quiser 8. Cabeças redondas de 3×3 px rosa-carmim sobre folhas de três folíolos com a
  divisa clara; 7 px. Dá ao vermelho uma mancha baixa de pasto. Sem ele a família fecha em 7.

### Leitura de cima (o que a fase 3 tem que provar)
- **Mancha = espécie × vizinhança.** O motor só faz um bloco; a mancha é da construção do mundo. Regra proposta
  para quem pinta o campo (pincel da mesa): mancha de uma espécie de 6 a 20 blocos, 40% a 70% de cobertura no
  miolo e rarefazendo na borda, 1 em cada 5 blocos de outra espécie da mesma faixa de altura; sentinelas soltas
  por cima. Nunca confete uniforme das sete.
- **Ordem de valor de cima** (o que acende primeiro): margarida e cenoura-brava (branco) > botão-de-ouro e
  verbasco (amarelo) > não-me-esqueças (azul-claro) > centáurea > papoula. A papoula compensa com tamanho de
  taça e borda clara; a centáurea fica em azul médio.
- **Com o capim:** as de mancha baixa (botão-de-ouro, não-me-esqueças, trevo) vivem onde o capim é baixo ou
  falta; margarida e papoula aguentam o capim baixo; sentinelas nascem no capim alto e passam por cima. O
  principal confere com a ficha do `tall_meadow_grass` as duas alturas do capim (se a alta passa de 12 px, a
  centáurea sobe para 14).
- **O mapa da mesa (olho) não desloca as plantas** (o jogo desloca até ¼ de bloco) e sempre usa o primeiro
  modelo: no olho o campo vai parecer mais em grade que no jogo. Julgar a mancha no jogo também.

## Cor e material
- **Materiais:** sprite da forja de pixel em cor livre; pétala `plain`/`round` com profundidade baixa (pétala
  é fina), caule `plain`/`flat` (como a hera), folha felpuda do verbasco com `cloth` se ler (senão `plain` mais
  claro na borda).
- **Rampas:** verdes da campina compartilhados entre as sete (constantes copiadas do `field_herb`, `CAULE` e
  `FOLHA`, ajustadas junto com o capim); cada espécie com a sua rampa de pétala (3–4 tons do escuro ao claro,
  RGB explícito; nunca rampa da casa por nome, que começa na Tinta). Direções:
  - botão-de-ouro: âmbar → gema → limão-claro, + laca creme;
  - não-me-esqueças: azul-ardósia → azul-céu → azul-gelo, + olho amarelo, anel creme, botão rosa-pálido;
  - margarida: lilás-cinza → creme → branco-quente, miolo ocre → amarelo-ovo;
  - papoula: vinho → escarlate → vermelho-alaranjado claro, + mancha preto-violeta, cápsula cinza-verde;
  - verbasco: folha prata-oliva (3 tons), flor amarelo-manteiga;
  - centáurea: azul-ardósia escuro → cobalto → azul-claro, miolo violeta, brácteas cinza-verde;
  - cenoura-brava: cinza-osso → branco-osso, ponto púrpura-vinho, ninho palha.
- **Brilho:** nenhum. Nem o não-me-esqueças (a lore é de lugar, não de magia).
- **Animação:** nenhuma.
- **Evitar:**
  - a mesma planta recolorida (cada espécie tem outro gesto de caule e outra cabeça);
  - a flor vanilla (uma cabeça numa haste com duas folhas);
  - contorno de Tinta; verde mais saturado que o do capim;
  - branco puro e amarelo-ouro da casa (Ouro é Chama: igreja e moeda, não campo);
  - o não-me-esqueças puxar para o ciano do Véu a ponto de parecer cristal;
  - flores no meio da altura que o capim esconde (a cor tem que estar acima da linha do capim).

## Alternativa (conceito B, não escolhido): canteiro de cabeças em 3D
Cada espécie como `shape` de chão (`faces=["floor"]`, `collision=False`, k=2, 2–3 `variants` sorteadas pela
posição), montada com elementos como a erva do campo: cabeças **horizontais** (discos da margarida, guarda-chuva
da cenoura, taças da papoula viradas para o céu) sobre hastes de caixa. De cima é a leitura mais forte possível
(cabeça horizontal recebe a luz de topo, 1,0, e mostra a área inteira) e de perto é 3D de verdade.
**Por que não:** cada bloco viraria 15–30 elementos (90–180 faces) contra as 4 da cruz, e um campo tem milhares
de flores; o `ShapeBlock` não tem o deslocamento XZ (o campo fica em grade); o capim é cruz e as flores em caixa
falariam outra língua ao lado dele; e sete espécies com variantes em elementos custam muito mais autoria. Fica
guardada para a **floreira de janela** (`window_flower_box`, P2, poucas por casa) e para uma flor-herói se a
construção pedir.

## Escolha e justificativa
**Conceito A (mancha e sentinela, cruz).** É leve para campo grande, fala a mesma língua do capim, já tem o
deslocamento XZ das flores vanilla e não pede nada novo ao motor para existir. O ponto fraco da cruz (de cima ela
afina) é tratado no desenho (cor só no alto, várias cabeças, fração de pétala) e na plantação (manchas de uma
espécie). A divisão em papéis dá ao conjunto uma leitura que não é só de cor: de cima, manchas largas de quatro
cores pontuadas por sentinelas; de perto, sete gestos diferentes.

## Lacunas do motor (relatar ao principal; nada implementado)
1. **`plant` não tem variantes.** `model.VARIANT_KINDS` não inclui `plant` e o blockstate da cruz é a mesma
   textura em 4 rotações. Para as espécies de mancha (que se repetem lado a lado) 2 variantes ajudariam:
   blockstate = variante × rotação na mesma lista ponderada (`model.blockstate`) e o `build(variant)` já é o
   caminho genérico do `__main__`. Não bloqueia: fazer sem e decidir pelo cartão.
2. **Falta uma cena de campo para a família.** O cartão de planta mostra uma espécie sozinha em 7 lugares sobre
   chão neutro, sem capim, sem deslocamento e sem a vista de 55° do mapa. Para julgar a família faltaria uma
   prévia que misture vários ids de `plant` (as flores + `tall_meadow_grass`) num campo de ~10×10 em manchas,
   a 55° e na escala do mapa, e outra de pé no meio do campo. Sem isso, a fase 3 julga cada espécie no próprio
   cartão e o principal monta a folha do lote com os cartões lado a lado.
3. **Estatística de pétala:** o QA de planta mede vazio, altura e pedaços; não mede quanto da planta está na
   metade de cima nem a fração de cada cor. Útil para a regra "cor em cima" (opcional; dá para contar à mão).
4. **Caixa de seleção fixa** (`PlantBlock`: 2–14 × 14 px de altura) para todas: grande para o não-me-esqueças
   (6 px), curta para o verbasco (16 px). Cosmético; só com Java (altura por bloco no JSON). Não pedir agora.
5. **Sem tint:** não é preciso (flor não muda com o bioma), mas se o `tall_meadow_grass` usar tint de grama e
   as flores não, os verdes vão divergir conforme o bioma. Decidir junto: ou os dois em cor livre sem tint, ou
   as folhas das flores também tingidas (isso pediria duas camadas no modelo, lacuna maior).
6. **Mesa/olho:** sem deslocamento XZ e sempre o primeiro modelo (está no `MESA_OLHO.md`): o campo no olho vai
   parecer mais regular que no jogo.

## Lang
| id | pt-br | en |
|---|---|---|
| `buttercup` | Botão-de-ouro | Buttercup |
| `forget_me_not` | Não-me-esqueças | Forget-me-not |
| `field_daisy` | Margarida-do-campo | Field daisy |
| `corn_poppy` | Papoula-dos-campos | Corn poppy |
| `mullein` | Verbasco | Mullein |
| `bluebottle` | Centáurea-azul | Bluebottle |
| `wild_carrot` | Cenoura-brava | Wild carrot |
| `red_clover` (opcional) | Trevo-vermelho | Red clover |

Os nomes evitam os da vanilla em pt-br ("Papoula", "Centáurea", "Margarida") para as duas não se confundirem no
inventário. Ids em nomes de espécie em inglês, sem prefixo; `bluebottle` (nome popular inglês da centáurea) e
`corn_poppy` evitam colidir de nome com `minecraft:cornflower` e `minecraft:poppy`. `META`: `kind="plant"`,
`sound="grass"`, `desc` curta por espécie (a do não-me-esqueças está na subseção 2).

## Teste no jogo
- Criativo: pôr as sete lado a lado em grama, uma fileira de cada e um quadrado 4×4 de cada; conferir o
  deslocamento XZ (não podem ficar em grade) e as rotações (espelhadas, nenhuma estranha).
- No meio do capim alto e baixo (`tall_meadow_grass`): a 2, 6 e 16 blocos de pé; as sentinelas passam por cima?
  As de mancha somem no capim alto (esperado) e aparecem no baixo?
- De cima: voar a ~30–40 blocos sobre um campo pintado em manchas, olhando para baixo a ~55°: as quatro cores
  leem como manchas? O vermelho e o azul não somem no verde?
- Ao pôr do sol e à noite (a papoula e a centáurea escurecem primeiro).
- Ícones no inventário: as sete distintas a 16 px.
- O não-me-esqueças sobre `imperial_brick` e ao pé de uma lápide (quando existir): lê como lembrança, não
  como magia.
