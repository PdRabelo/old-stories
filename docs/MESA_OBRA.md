# Projeto Mesa: o kit de construção (E2)

> O método das construções do E2 de [`MESA_PILOTO.md`](MESA_PILOTO.md). Código: `worldgen/mesa/obra/`. As
> construções ficam em `worldgen/vitrines/campina/construcoes/<id>.py`. Testes: `worldgen/tests/test_mesa_e2.py`.

**Referências de construção** (do usuário; exemplo de nível, não molde):
[`referencias/construcao/`](referencias/construcao/README.md).

## Comando (de dentro de `worldgen/`)

```
python -m mesa obra ferraria            # constrói, grava o template e a folha do olho
python -m mesa obra ferraria --so-nbt   # só o template
python -m mesa obra ferraria --jogo     # também a maquete para ver no jogo (abaixo)
python -m mesa inspecionar ferraria     # só o inspetor (caminho, soltos, invasão, escuro, portas, cabeça)
python -m mesa percorrer ferraria       # fotos de dentro, na altura dos olhos, sem abrir o jogo (MESA_PERTO.md)
python -m mesa blocos                   # os blocos do mod: papel, cor, em quantas obras cada um já entrou
python -m mesa faltas                   # o que as obras pediram à forja com o.falta
python -m mesa paleta mud_bricks        # o que combina com um bloco pela cor da textura; --obra <id> acha os remendos
python -m mesa --vitrine ensaio quadra --shaders --instalar    # os estudos lado a lado no mundo de teste, com fotos
```

O `obra` roda o inspetor no fim (`--sem-inspetor` desliga). A obra só vai ao usuário com o inspetor limpo ou com
cada aviso aceito (`o.aceitar(chave, motivo)`). Como ele decide está em [`MESA_INSPETOR.md`](MESA_INSPETOR.md),
seção 4. **De perto** (encaixe, vazio, história, liso, bloco do mod), em [`MESA_PERTO.md`](MESA_PERTO.md): toda obra nova passa por lá.

**Ver no jogo (`--jogo`):** grava a maquete (a obra com o terreno de teste em volta e ar por cima, para limpar o
lugar) em `run-server/campina/generated/oldstories/structures/bancada/<id>.nbt`, que o jogo lê sem recompilar o
mod, e imprime o `/place template oldstories:bancada/<id> x y z` na posição da obra na bancada. `--jogo w4` grava
em outro save de `run-server`. O save `campina` ainda não existe: para criá-lo plano, com o chão em y=64 (o
`bancada.y` do `vitrine.yaml`), o `server.properties` leva, antes da primeira subida:

```
level-name=campina
level-type=minecraft\:flat
generator-settings={"layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:stone","height":124},{"block":"minecraft:dirt","height":3},{"block":"minecraft:grass_block","height":1}],"biome":"minecraft:plains"}
```

A obra fica como no olho, com a encosta.

Saída: `worldgen/out/obras/<id>.nbt` (o template do jogo, com o ar dos cômodos) e `worldgen/out/olho/<id>.png`
(a folha). Leva cerca de 1 minuto, quase todo na folha.

## Uma construção = um arquivo

`construcoes/<id>.py` tem `construir() -> Obra`. Coordenadas locais: x para leste, y para cima, z para sul. `y=0`
é o piso do térreo e o chão de fora fica em `y=-1`. A porta olha para o sul (rotação 0). O que a obra põe abaixo
de `y=0` (caminho, cascalho, grama) é o chão: a folha desenha, mas não conta no tamanho nem nos andares.

O ciclo de cada construção segue o piloto: ficha → silhueta → módulos → interior → desgaste → folha →
autocrítica escrita → mais uma passada → mostrar. O `estado` no `.yaml` acompanha.

## As peças

| Arquivo | O quê |
|---|---|
| `kit.py` | `Obra` (a grade), `S()` (vanilla) e `F()` (forja), **papéis**, `acaso` e `ruido` com semente fixa, `mistura` |
| `modulos.py` | paredes, piso, porta, janela (vidraça, persianas abertas, peitoril, vaso), viga, pilar, mísulas, cornija, telhado de duas águas (escada sobre forro), empena, trapeira, meia-água em lajes, chaminé (com estreitamento, coroa e fumaça), escada interna, `acabar` |
| `desgaste.py` | musgo na base, rachaduras, fuligem, telhas remendadas, hera, mato no pé da parede, chão gasto em manchas |
| `telhado.py` | **telhado por volumes**: a obra descreve os corpos (duas águas, quatro águas, uma água, pirâmide, cone), com perfil (reto, baixo, sino, íngreme, torre ou uma lista de passos), telha e pontas levantadas; o kit junta pela maior altura e assenta escada, laje, enchimento e forro, com rincão, espigão e cumeeira cruzada saindo sozinhos; contorno numa família de pedra nas bordas pedidas (empena, cumeeira, espigão, beiral) |
| `forma.py` | **casa que não é caixa**: planta por uma linha que curva, telhado por curvas (beiral, cumeeira, corte de lado), corpos de rodelas empilhadas (bico torto, forno, agulha). Entra no mesmo `Telhado`. Veja a seção abaixo |
| `porte.py` | **obra grande que não é casa** (torre, ponte, muralha): uma pele com pilares, cornija, pé e coroa. Veja "Obra grande" |
| `coroa.py` | **o alto da obra grande, em camadas**: telhado redondo com trapeira e nervura, torreão, gaiola, rampa em volta com canal. Veja "A coroa" |
| `agua.py` | **para onde a água corre**, pelas regras do jogo, sem abri-lo. Veja "A água" |
| `paleta.py` | **a cor do bloco, medida da textura**: o que se mistura, o que desenha linha, e onde a obra troca de cor sem motivo. Veja "Cor e textura" |
| `detalhe.py` | a linha que resume cor, variedade de material e **quanto a obra é de caixa**; aparece em `mesa obra`, `mesa cenas ver` e `mesa repeticao` |
| `inspetor.py` | o inspetor: anda pela obra com as formas dos modelos (caminho de ida e volta, alvos, andares), acha o que o jogo derruba, o que fica sem contato, fresta e peça que atravessa, invasão de cômodo, escuro, portas e cabeça |
| `encaixe.py` | terreno de teste (só para o olho), fundação que desce até o chão e corta o morro, patamar com arrimo, escada que desce o barranco, estacas |
| `provas/` | versões antigas guardadas para comparar (`ferraria_v1.py`) |

**Até onde o kit vai:** ele faz o ofício (como assentar uma forma), nunca a forma. A regra e o caderno de cada obra
estão em [`MESA_CADERNO.md`](MESA_CADERNO.md).

**Terreno:** `o.chao` guarda a altura do chão por coluna e `o.g(x, z)` lê. O terreno de teste vai em `o.terreno`,
desenhado na folha e fora do template. As peças de encaixe vão no template, e o mesmo arquivo lê o chão de verdade
quando a obra for posta no mapa. Na folha, as isométricas recortam o terreno perto da obra e as fachadas usam a
encosta inteira. `o.pisos` diz os andares quando a conta automática erra.

**Papel** é o nome do que o bloco faz na obra (`braseiro`, `fole`, `bigorna`, `tempera`, `ferramentas`...). Cada
papel aponta para o bloco da forja e, enquanto ele não existe, para um vanilla no lugar. Quando a forja instala o
bloco (o blockstate aparece em `assets/oldstories/blockstates/`), a obra troca sozinha. O comando lista os
papéis que ainda estão com vanilla.

**`acabar`** faz o que o jogo não refaz ao pôr um template: as partes das peças conectadas da forja (viga, pilar,
parapeito, mesa, banco), com a mesma regra do `Connecting.refresh`, e as formas vanilla (cantos de escada,
cercas, vidraças, muros).

**Acaso:** todo sorteio passa por `obra.acaso(chave...)` ou `obra.ruido(nome, x, z, escala)`, com a semente do
id da construção. A mesma obra sai sempre igual. O desgaste usa `ruido` (manchas contínuas), não sorteio bloco a
bloco, que lê como confete.

## Cômodos, estrutura e apoio (MESA_INSPETOR.md 3.1, feito 2026-11-27)

- **Cômodos reservados:** `o.comodo(nome, x0, y0, z0, x1, y1, z1)` declara o volume de ar. `o.por()` barra o que
  entrar nele sem ser dele (anota em `o.invasoes`, e o inspetor lista cada grupo como "barrado"). Só passa quem está
  em `with o.em(nome):` ou leva `comodo=nome` (mobiliário, escada, luz do cômodo). Abrir vão (ar) é sempre
  permitido. O telhado (enchimento, forro, empena) e a fundação (enchimento do pé) pulam cômodo sozinhos, sem aviso.
  Declare os cômodos no começo do arquivo; um cômodo por andar e por quarto, até onde o pé-direito é livre.
- **Estrutura é tora vanilla:** `pilar()` e `viga()` põem `stripped_dark_oak_log` (bloco cheio, encosta em tudo).
  `papel("pilar")` e `papel("viga")` (a peça da forja, com aba e fresta) ficam só para viga à vista.
- **Escada reta:** `escada_reta(..., andar=y_do_piso_de_cima)` calcula os degraus (o último fica no plano do piso;
  com um a menos, o andar só se alcança pulando). `escada_de_terreno(..., soleira=True)` faz o primeiro degrau uma
  laje (0,5 + 0,5), para a porta não abrir direto sobre escada; o primeiro degrau fica no nível do piso, não 1 abaixo.
- **Telhado:** `tel.excluir(colunas)` tira colunas dos volumes (a torre atravessa o telhado em vez de ele passar por
  dentro dela). As pontas assentam em bloco cheio (sobre laje ficavam com meio bloco de ar).
- **Janela:** a persiana não entra na frente de porta nem de outra vidraça.
- **Apoio:** o que pende (lanterna, tabuleta) precisa de bloco em cima; lanterna em pé precisa de bloco cheio embaixo
  (baú e barril da forja não valem: use `lanterna_parede` numa parede ou lanterna pendurada).

## Casa que não é caixa (`forma.py`, 2026-12-31)

O usuário, sobre as casas até aqui: "sempre um telhado caidinho em formatos de combinações de retângulos [...] Nada de ruim sobre ter casas
quadradas e retangulares. O problema é que parece que só conseguimos fazer isso". Era verdade, e era da ferramenta: `telhado.py` só conhece
corpos de retângulo e cone. `forma.py` parte de curvas, e a caixa continua valendo ao lado dela.

```python
linha = Espinha([(-8, 8), (-8, 4), (-5.5, 0), (0, -2), (8, 2)], 3.4, pontas=("reta", "redonda"))   # a linha do meio, e a meia largura
casa = Planta(linha.colunas(0))                                            # .parede, .dentro, .trechos(3): onde cabe janela
cob = Cobertura("lombada", linha, base=7, crista=lambda t, lado: 11 + 2 * abs(t - .5), perfil="sino", aba=1, aba_fim=lambda u: 2 + 2 * u)
cob.faixas = [quilha("deepslate_brick"), proa(cob, "spruce")]              # relevo: costela, quilha, testeira, proa, beirada, Faixa
tel = Telhado(); tel.juntar(cob); tel.assentar(o); firmar(o, tel)          # firmar: nenhuma telha presa só pela quina
casa.ate_o_telhado(o, tel, 1, material)                                    # a parede sobe até a curva, qualquer que seja
Fatias(centro=lambda y: (.1 * y, 0), raio=lambda y: 3 - .3 * y, y0=8, y1=17).erguer(o, "oak", sobre=tel)     # o bico do chapéu
```

**O repertório.** Do mapa oficial do Wynncraft (15 cidades vistas de cima e de lado, 31/12/2026). Cada linha é um jeito de sair da caixa, com o que
a ferramenta usa; misture dois por casa, não todos.

| O que se vê lá | Como se faz aqui |
|---|---|
| Telhado em barril com costelas de madeira para fora (Selchar) | `perfil="barril"`, `costela(a, familia)` a cada 4 ou 5 blocos |
| Ponta redonda, como abside (Corkus) | `pontas=(..., "redonda")` |
| Palha que cede no meio e enruga (Hyloch) | `crista` com a barriga no meio, `soma=` com ruído largo |
| Cone côncavo com agulha; saias empilhadas, como cogumelo (Hyloch, Detlas) | `Espinha` de um ponto só, `perfil="sino"`; `Fatias` em cima |
| Borda de pedra mais alta que o telhado (Corkus, Detlas) | `testeira`, `proa`, `beirada` com `sobe=1` |
| Telhado que desce até o alpendre, ou até o chão | `base` e `aba` mudando com `t` e `lado`; `ate_o_chao` |
| Beiral que se levanta sobre a porta | `soma=` com um monte suave na posição da porta |
| Retângulo simples com muito relevo (Olux, Ragni, Nemract) | `telhado.py`, como sempre: elas convivem com as outras |

**Os três estudos** (em `vitrines/ensaio/construcoes/`, fora do mapa): `casa_do_calafate` (uma barcaça virada é a casa), `olaria_do_gargalo` (casa
redonda de palha com o chapéu torto, encostada num forno-garrafa) e `botica_da_curva` (planta em arco, cumeeira que afunda, estufa na ponta redonda,
torre com agulha). São exemplos do que dá para fazer, não moldes: a forma nasce de **quem mora e do que aconteceu com a casa**.

**O que se aprendeu fazendo:**

- **A forma vem de uma frase.** "Mora debaixo do último barco que não teve conserto" dá planta, telhado e fachada de uma vez. "Casa redonda" não dá nada.
- **O casco lê como casco quando as tábuas correm com ele.** Cor por coluna vira listra em pé; cor por altura, dividida pela altura do casco ali, vira fiada.
- **Muro alto mata o telhado.** Na primeira versão da barcaça metade do lado era pedra e ela lia como casa com telhado curvo. Uma fiada de pedra bastou.
- **Ponta fina que dobra** precisa de degrau curto: `Fatias` garante que uma rodela nunca perde a de baixo.
- **A passagem para uma escada que já começa subindo** pede três blocos de altura, não dois.
- **O que a ficha promete tem de estar na foto.** "De noite são as plantas que iluminam a estufa" pedia nepentes acesas lá dentro.

Ver no jogo sem pôr no mapa: `mesa --vitrine campina foto --obra <id> [<id>...] --em X Z --shaders` (estúdio, ~50 s para abrir e 3 s por vista).
`--em` é um chão plano e sem árvore; na Campina, `1420 2664` serve. Para andar entre todos eles no mundo de teste, veja "A quadra".

## Cor e textura (`paleta.py`, 2026-12-31)

O usuário, sobre os três estudos: "parece que muitas vezes você faz uma combinação semântica da função/nome daquele bloco mais do que uma combinação
estética". Medido contra recortes do mapa do Wynncraft, ele tinha razão, e o defeito tem nome:

- **O contraste é parecido; o lugar dele é outro.** Lá, um campo de telhado é de **uma cor só** (a claridade varia de 1,5 a 4 pontos). Nos nossos
  variava de 6 a 12, porque bétula, carvalho e abeto são "madeira clara" no nome e três cores no olho (16 a 34 pontos de distância).
- **A variedade vem do relevo**, não do bloco: fiada que sobrepõe, telha que cedeu, costela que salta. O mesmo material na sombra já são dois tons.
- **O contraste forte fica nas linhas onde a forma quebra:** cumeeira, beiral, costela, quina. No meio de uma face lisa ele é remendo.
- **A parede tem três fundos:** o esteio na frente, o pano atrás, a janela mais atrás. Parede num plano só lê reta mesmo com textura boa.
- **Um acento vivo, pequeno** (o cobre, o vitral), e a mesma temperatura no resto. A pedra do jogo é fria (b perto de 0) e a deles é quente (+11):
  por isso a nossa briga com madeira laranja. Até haver pedra quente, barro, arenito e tufo ligam melhor com abeto do que o tijolo de pedra.

`mesa paleta <bloco>` lista o que **mistura** (distância até 7) e o que **desenha linha** (claridade a 15 pontos ou mais). Entre 7 e 15 não é nem um nem
outro: vira remendo. `mesa paleta --obra <id>[:paleta]` diz quanto do contraste cai em quebra, linha, campo e remendo, e os três pares que mais remendam.

| Remendos por 100 faces | |
|---|---|
| Vila do Minecraft (mediana) | 1,1 |
| Casas aprovadas do `ensaio` | 6 a 8 |
| Os três estudos, antes e depois | botica 10,2 → 3,5 · calafate 11,7 → 5,2 · olaria 13,7 → 6,7 |
| Santuário afundado (elogiado), `casa_palafita` | 10,4 e 17,4 |

**É pergunta, não porteiro.** O santuário é ruína, e ruína é remendo por ofício. E a conta não vê tudo: no calafate ela acusava o par carvalho escuro com
abeto, eu li como pouco, e foi a foto com sombra que mostrou o retalho. Nem vê
a trama: o mosaico de bambu tem a cor média da palha, e no telhado da olaria virou cesto mostarda. Bétula resolveu. A conta escolhe os candidatos; a
foto escolhe o bloco.

**Duas paletas por estudo** (`PALETAS` no arquivo, `PALETA` a padrão): uma obra, duas leituras de cor, para o usuário escolher vendo.

## Obra grande (`porte.py`, 2026-12-31)

Estudo das obras grandes do Wynncraft (a represa, a torre de tambor, a torre da amnésia, as torres de Cinfras, a grande ponte). O que elas têm em comum:

1. **Uma ideia só**, que se lê num segundo de longe. "Uma tocha de pedra." "Um dorso com uma torre em cima."
2. **Metade da altura é calma.** Um fuste escuro e liso. A riqueza fica nas passagens: o pé, a cornija, a coroa.
3. **Vão repetido com fundo de verdade.** Pilar claro de 3 blocos a cada 5 a 7, e a parede escura 2 atrás dele.
4. **A cornija ondula em volta de cada pilar**, com uma linha de cor viva só no lábio. Três famílias de material e um acento.
5. **O que é do tamanho de gente fica pendurado nela** (a casinha, o guincho, a escada). É o que dá a escala e quebra a simetria.
6. **O pé se desfaz em rocha**, e o piso grande é de manchas largas de tons vizinhos, nunca bloco sorteado.

A ferramenta é uma **pele**: cada coluna sabe onde está ao longo da face, quanto está para fora dela e a que distância está do pilar mais próximo.
`Tambor` (corpo redondo), `Lados` (ponte, muralha, sobre uma `Espinha`) e `Quadra` (corpo de quina) são três peles com a mesma conta.

```python
T = Tambor(0, 0, 9.5, pilares=9, giro=110)
relevo = lambda v, y: 1.2 if v.u < 1.6 else -0.8                            # até que distância da linha há bloco: o pilar salta, o pano recua
fuste = vestir(o, T, T.colunas(14), 0, 37, relevo, lambda v, y, r: "mud_brick" if v.u < 1.6 else "dark_oak", oco=3)
chanfrar(o, fuste)                                                          # degrau de um bloco vira escada: a mísula, a água do pé
```

Ao lado: `remate` (pináculo), `manchas` e `degrade` (piso e parede em placas), `rocha` (o pé), `caracol` (escada por dentro), `arco`.

**Os dois estudos** (`vitrines/ensaio/construcoes/`, fora do mapa): `torre_do_sinal` (78 de altura, sobe-se da porta ao cesto do fogo) e
`ponte_do_pedagio` (100 de comprimento, cinco arcos desiguais, torre com mirante e quatro casinhas penduradas).

**O que se aprendeu fazendo:**

- **Vão raso some.** Com a parede 1 atrás do pilar, a 40 blocos só se via um cilindro. Com 2 atrás e 3 de largura, os pilares aparecem.
- **Simetria inteira lê como peça de xadrez.** A garra que partiu, a casinha de um lado só, o guincho do outro: três quebras bastaram.
- **O parapeito não pode seguir o degrau do piso**, ou atravessa o tabuleiro. Ele acompanha a largura, não a altura.
- **O bloco vivo pede limite.** O cobre é a linha do lábio, com 1 de altura. Na mísula embaixo dele volta a pedra.
- **O terreno faz parte.** O rio reto com barranco em listras entregava a bancada, mesmo com a ponte boa.
- **No inspetor:** `o.pisos` para o andar a céu aberto, `o.passeio` para o tabuleiro, `o.so_de_ver(caixa, motivo)` para a cornija que ninguém pisa.

## A coroa (`coroa.py`, 2027-01-01)

Lado a lado com Cinfras e a torre da represa, a nossa torre perdia sempre em cima. Contando de baixo para o alto, as deles trocam de corpo de 6 a 9 vezes
(galeria, tambor, cornija, telhado com trapeira, segundo tambor, torreões, cúpula, agulha); as nossas trocavam 3.

| Peça | O quê |
|---|---|
| `perfil(...)` | a curva de um corpo redondo (sino, bulbo, cone), por pontos, sem barriga onde ninguém pediu |
| `Redondo` | telhado redondo ou facetado que entra no `Telhado` como volume: junta sozinho com empena, trapeira e alpendre |
| `nervurar`, `trapeiras`, `frentes` | a nervura em relevo, a fileira de trapeiras e a frente acesa de cada uma: é o que dá a escala de longe |
| `torreao` | um corpo pequeno descrito em camadas: fuste, mísula, anel, vão aberto, cúpula, agulha |
| `gaiola`, `dentes` | cúpula vazada de costelas e aros; anel de peças repetidas |
| `RampaEmVolta` | a subida por fora, em mísulas de pilar a pilar, com canal de água na beira; já se declara em `o.passeio` |
| `carimbar`, `obra_pronta` | a mesma peça girada para os quatro lados; ou uma casa inteira de outro arquivo, com cômodos, moradores (`o.vida`), postos, faltas e avisos aceitos |
| `aparece(blocos, olho, nomes)` | quantos blocos do foco (fogo, vitral, luz) se veem daquele ponto. **Zero é um foco que só existe de longe.** |

**Regra de uso:** cada camada muda **duas** coisas em relação à de baixo (o raio e o material, ou o cheio e o vazado), e a cor viva fica só no lábio que
separa as duas.

**A prova:** `abadia_da_gota` (`vitrines/ensaio/construcoes/`): 147 blocos de altura, cerca de 170 mil blocos. Uma gota acesa numa gaiola de cobre; a água cai
dela por dentro da torre até o tanque da nave, e por fora pelo telhado, pela rampa e pelo lago. Anda-se da margem à bacia, por dentro e por fora.

**O que se aprendeu fazendo:**

- **Uma ideia que atravessa a obra inteira** vale mais que dez enfeites. A água liga a coroa, o telhado, a rampa, a nave e o lago, e cada andar mostra um trecho dela.
- **O foco se mede de quem está no chão.** O fogo da Torre do Sinal somava zero bloco visível da rua: a bandeja tapava. Trocar o fundo da bandeja por grelha acesa
  levou a 25. Rode `aparece` para cada câmera antes de gostar da foto de longe.
- **De noite é outra obra.** De dia a torre se sustentava; à noite sumia. Lanterna em cada pilar da rampa, em cada arco e em cada dado do parapeito desenha a forma
  inteira. Toda obra grande pede uma câmera `noite`.
- **A hora da foto decide o juízo.** Com o sol atrás da torre, a fachada inteira era sombra. `hora` na VISTA (`tarde`, 10800) põe o sol na frente.
- **O pé também é fachada.** A passarela lisa estragava a foto de perto: talha-mar no pilar, aduela clara no arco, beira de cobre e as primeiras fiadas na pedra
  da ilha (`pe_de_pedra`) resolveram.
- **Piso de manchas é de tons vizinhos.** Cinco pedras de cores distantes na escada leram como remendo. Uma faixa vermelha no eixo, da margem ao tanque, leu como caminho.
- **Chão alto a céu aberto precisa ser declarado** (`o.pisos`, `o.passeio`): sem isso o inspetor toma a pista por telhado e diz que não se chega.

## A água (`agua.py`, 2027-01-01)

O plano diz onde estão as fontes; o resto é o jogo que decide. Na primeira foto da abadia o salão estava alagado: a mureta da bacia era de laje.

```python
agua.cavar(o, LAGO)                                 # antes: o fio que escorre na rocha cava o próprio rego até o nível do lago
agua.assentar(o)                                    # no fim do construir: corre a água e deixa na obra como ela fica no jogo
```

Conferido com o jogo: dos 2409 blocos que vazaram de verdade, a conta achou 2400, em menos de um segundo. O inspetor usa a mesma conta e acusa a poça que escorre
em chão firme (`[Água]`); canal raso de propósito se aceita pela chave. As regras que enganam:

- **Laje, escada e cerca ao lado de duas fontes enchem e passam a ser fonte.** Mureta de tanque é bloco inteiro.
- **Coluna de fontes se espalha em todo andar.** Queda é `level=8`, com fonte só no topo, entre paredes (`coroa.queda`).
- **Queda que bate em chão firme corre sete blocos; a que bate em fonte não corre nada.** O pé da queda é um tanque maior que ela.
- **A mureta do canal acompanha o degrau de cima**, não o de baixo, ou a água pula por ela.
- **Peça sem corpo a água leva**, planta do mod inclusive (`moita`, `petala`): a conta a trata como ar.
- **Água que correu com meia obra no lugar não volta.** A língua que se formou na emenda de duas fatias fica para sempre, mesmo com a obra completa. A quadra
  congela o tempo (`tick freeze`) até a última fatia.

## Encravar (`mesa/encravar.py`, 2027-01-01)

Uma obra com terreno próprio (`o.leva_terreno`) não cabe em campo plano nem pode acabar num corte reto. Em `quadra.yaml`, `encravadas:` a assenta no morro natural:
o chão nasce de novo na caixa dela, o miolo é o da obra, e numa faixa de 20 blocos a altura passa de uma ao outro sem degrau de mais de um bloco e sem cova. O que o
morro tinha no caminho sai. Depois de assentar, a quadra diz quanta água ficou fora do plano.

## A quadra (`mesa --vitrine ensaio quadra`, 2026-12-31)

O `ensaio` tem um campo plano de 256 × 256 fora da vitrine (x 1088 a 1343, z -128 a 127). `vitrines/ensaio/quadra.yaml` diz que estudo fica onde e com
que paleta. O comando põe tudo no estúdio e fotografa; `--instalar` leva só as regiões do campo ao save do ensaio e se recusa a trocar arquivo que ele
mesmo não escreveu. **Antes, todas as obras passam pelo inspetor com as regras de perto, e as câmeras de `VISTAS` também**: um aviso só, e nada vai (o que não mudou
não roda de novo; `--mesmo-assim "motivo"` leva e escreve o motivo). Com o servidor do ensaio ligado, o campo fica pendente e entra no próximo
`mesa --vitrine ensaio run`, antes de o servidor subir. Opções: `--so <ids>`, `--vistas rua noite ...`, `--shaders`, `--sem-fotos`. No jogo: `/tp 1262 66 24`; a abadia, ao sul, `/tp 1200 75 328 180 -25`.

## Lições da ferraria

- Uma seção de chaminé 2 × 2 deixa a fogueira da fumaça à mostra pelo lado: a coroa (anel de pedra com mísulas
  nas duas últimas fiadas) fecha e ainda dá o remate visto de longe.
- O chão sorteado bloco a bloco vira confete. Manchas de ruído com a força do uso caindo com a distância leem
  como terreiro pisado.
- A placa colada na parede sob o balanço some a 16 blocos. Pendurada num braço de viga na quina, de lado para a
  rua, ela aparece de longe e de perto.
- Telhado de 45° liso é o que mais denuncia "casa de Minecraft": a trapeira e a cornija quebram a água.
- A v1 levou 6-7: caixa com um V em cima, num platô. A v2 parte da silhueta vista de cima (telhado por volumes,
  contorno, pontas) e do encaixe na encosta.
