# Campina: a escultura do mapa na Mesa

> **Substituído em 2026-12-27** por [`MUNDO_METODO.md`](MUNDO_METODO.md), que troca as fases da seção 3.

> **2026-12-27:** a vitrine `campina` (3072 × 3072) foi apagada (ficou feia, feita de uma vez só). Está no git até o commit
> `c104c99` (`git show c104c99:worldgen/vitrines/campina/marcas.json`). O padrão do `mesa` voltou a ser o `ensaio`.

> Plano de 2026-12-07. Leva o rascunho ([`CAMPINA_MAPA.md`](CAMPINA_MAPA.md), v2) para a Mesa e daí para o jogo,
> do grande para o pequeno. As ferramentas são as da Mesa ([`MESA_RELEVO.md`](MESA_RELEVO.md),
> [`MESA_PINCEIS.md`](MESA_PINCEIS.md), [`MESA_LOTE.md`](MESA_LOTE.md)); as lições que valem antes de qualquer
> relevo estão em [`MESA_RELEVO_LICOES.md`](MESA_RELEVO_LICOES.md). Cada fase acrescenta aqui o que custou e o que
> virou ferramenta (seção 6).

## 1. Decisões

1. **A Campina antiga virou a vitrine `ensaio`** (`worldgen/vitrines/ensaio`). Ela fica inteira e construível
   (`python -m mesa --vitrine ensaio ...`), mas congelada. O save foi renomeado para `run-server/ensaio`
   (`level-name=ensaio`), então o servidor continua abrindo o mundo de sempre, onde estão os testes pendentes
   (mobs, ferraria, Guilda). A história (região `campina`) aponta para a vitrine `ensaio` até a Campina nova ter
   vilas; os ocupantes viraram `ensaio/<id>`.
2. **A Campina nova começa do zero** em `worldgen/vitrines/campina`: **3072 × 3072**, centrada no spawn (origem
   `(-1536, -1536)`). É só a região da Campina; as outras nações serão vitrines em volta (o pacote do mundo tem
   8192 de lado). A bancada das obras saiu para `x 1664, z -128` (de mundo), fora da vitrine.
3. **Por que 3072 quadrado:** o rascunho de 2560 × 2048 apertava as terras altas numa faixa de ~200 blocos. Com
   3072 de lado, a densidade fica a do rascunho com ~85-90 pontos (são 87), e cruzar a pé correndo leva ~9 min.
   O 4096 pediria ~160 pontos e montaria (ainda não existe montaria nem viagem rápida no mod).
4. **Transplantes do ensaio** (santuário afundado, labirinto, gaveta, granja) entram ponto a ponto, quando
   encaixarem na lore. Os dois primeiros já estão no mapa como candidatos (#74, #75).

## 2. O mapa na Campina nova (M0)

O rascunho v2 foi redistribuído por [`rascunho/mapa_v3.py`](../worldgen/vitrines/campina/rascunho/mapa_v3.py):

- **A planície não muda** de largura (a 1ª escarpa continua em x ~1150 no oeste). Ela só desce 512 blocos, para
  abrir a faixa norte.
- **Em volta da cratera**, cada ponto conserva o ângulo e a distância é esticada por faixa. O centro da cratera vai
  para `(2600, 1312)`.

| Faixa | Raio (do centro da cratera) | Largura | Altura (y) | Níveis |
|---|---|---|---|---|
| Planície | além de 1450 | ~1150 no oeste | 62-75 | 1-5 |
| 1ª escarpa | 1450 | | +40 | |
| Planalto | 850-1450 | ~600 | 110-125 | 5-10 |
| 2ª escarpa | 850 | | +40 | |
| Terras altas | 400-850 | ~450 | 150-165 | 10-15 |
| Borda da cratera | 400 | | ~180 | |
| Cratera | até 400 | | ~120 | 13-15 |

- **Faixa norte** (y < ~450): a borda das Florestas no oeste e o sopé das montanhas da Fortaleza, subindo para os
  passos (níveis 2-9).
- **Faixa sul** (y > ~2560): a transição para o Deserto de cinzas, onde o capim vira cinza (níveis 3-12).

### 2.1 Os pontos novos (51 a 87)

Os pontos 1 a 50 são os do rascunho v2, nas posições novas. Os novos:

| # | Ponto | Tipo | Faixa | Gancho |
|---|---|---|---|---|
| 51 | Aldeia dos carvoeiros | G | norte | Faz o carvão das forjas da Fortaleza; o chefe deve mais do que o carvão paga. |
| 52 | Posto da Fortaleza | Q | norte | A aduana dos mineiros no pé do passo; um fiscal vende salvo-conduto falso. |
| 53 | Lago do degelo | E | norte | No fundo, uma carroça imperial com a carga intacta. |
| 54 | Fenda do sopé | C | norte | Algo grande hiberna na fenda. |
| 55 | Marco da fronteira | Q | norte | Os arqueiros das Florestas barram uma família de refugiados. |
| 56 | Tronco colossal caído | E | norte | Uma árvore colossal tombada faz ponte sobre o afluente; casa no tronco oco. |
| 57 | Enseada dos naufrágios | E | norte | Cascos do Arquipélago que a corrente deixa ali. |
| 58 | Pastagem de verão | Q | planalto norte | A Ponte e a Fortaleza brigam pelo pasto; quem mudou o marco? |
| 59 | Passo dos clãs | E | planalto norte | O passo velho para os Clãs: ponte de corda, gelo, altar. |
| 60 | Vila da cinza | G | sul | A última vila antes do Deserto; vive de água e de guia. |
| 61 | Poço das caravanas | Q | sul | Envenenaram o poço imperial, e as caravanas culpam a vila. |
| 62 | Caravana atacada | Q | sul | O sobrevivente diz que os atacantes eram do Porto. |
| 63 | Marcos das léguas | E | sul | A estrada imperial com os marcos até a capital que caiu; o último foi arrancado. |
| 64 | Ninho dos abutres de cinza | C | sul | Num pilar de pedra; os ossos não são só de bicho. |
| 65 | Praia de cinza | E | sul | Areia cinza e um navio encalhado. |
| 66 | Forte da fronteira sul | G | sul | Meia guarnição; o capitão vende o silêncio. |
| 67 | Toca dos escorpiões de cinza | C | sul | Onde os contratos da Guilda mandam (o contrato já existe). |
| 68 | A leitora das caravanas | Q | sul | Soube da Mácula antes de todo mundo. |
| 69 | Costelas de pedra | E | sul | Arcos naturais de algo enorme no capim cinza; mirante. |
| 70 | Castelo da Ponte | G | planalto | A sede da Casa da Ponte (faltava no v2). |
| 71 | Forca da Ponte | Q | planalto | Um dos enforcados ainda fala: o Véu é fino aqui. |
| 72 | Feira do gado | Q | planalto | Vende-se de tudo, até o que veio da Marca. |
| 73 | Sumidouro | C | planalto | O rio some num buraco e chega à mina funda da vila mineira. |
| 74 | Santuário afundado | E | planície sul | Transplante do ensaio, se encaixar. |
| 75 | Labirinto de fendas | E | planalto | Transplante do ensaio, se encaixar. |
| 76 | Torre do sinal | E | planalto | A torre de fogo que ninguém acende há um mês. |
| 77 | Carroça do ferreiro andarilho | Q | planalto | Conserta armas por notícias do leste. |
| 78 | Mirante da queda | E | terras altas | O primeiro lugar de onde se vê o Fragmento inteiro. |
| 79 | Acampamento da Inquisição | G | terras altas | A Igreja prepara o selo da cratera. |
| 80 | Campo de destroços | E | terras altas | Pedaços da cidade imperial espalhados; uma porta de pé sozinha. |
| 81 | A velha da mancha | Q | terras altas | Mora dentro da mancha e não esquece. |
| 82 | Ninho na borda | C | terras altas | Algo faz ninho na borda leste e caça na cratera. |
| 83 | Escada dos gigantes | E | terras altas | Degraus de basalto: a subida norte para a borda. |
| 84 | Sino da casa extinta | E | terras altas | O sino toca sozinho quando a mancha cresce. |
| 85 | Bairro caído | E | cratera | Um bairro que se soltou do Fragmento na queda. |
| 86 | Cripta imperial | C | cratera | A entrada sob o Fragmento: a dungeon do fim do ato. |
| 87 | Ilhota dos contrabandistas | C | mar | O depósito de cristais antes do Porto. |

Total: 21 lugares grandes, 24 side quests, 26 explorações, 11 covis e 5 maravilhas (87).

### 2.2 Na Mesa

Tudo entrou no `marcas.json` como **proposta da IA**:

- os pontos são alfinetes numerados, com a cor do tipo (campo `poi`);
- a costa, as escarpas e o contorno da Mesa são linhas `costa` e `escarpa`;
- rios e estradas são linhas `rio` e `estrada`;
- os lagos são áreas `lago`.

Por baixo há um **fundo provisório** (`terreno/formas.yaml`, gerado pelo mesmo script), com degraus lisos só para
ver onde ficam. Ele não é o relevo: a M1 o substitui.

**Não rode o `mapa_v3.py` de novo** depois que o usuário mexer na Mesa: ele regrava as marcas.

**Portão da M0:** o usuário arruma o mapa na Mesa. Arrasta pontos, refaz escarpas, aceita ou descarta. O que ficar
`aceita` é o desenho que a M1 segue.

## 3. As fases

| Fase | O que se faz | Portão |
|---|---|---|
| **M0. O mapa na Mesa** | Feita (seção 2). | O usuário arruma na Mesa. |
| **M1. O esqueleto** | O mar e a costa, os degraus, a borda, o fundo da cratera, a Mesa da Abadia e o sopé. Pincel novo `escarpa`: uma linha (a marca aceita) que vira paredão **quebrado**, com baías, esporões, ravinas e blocos caídos. Pela regra 0, nunca anel liso nem escada. | A vista do mapa inteiro e mirantes de longe: da capital olhando a 1ª escarpa e da borda olhando a planície. |
| **M2. A água** | O rio principal (lago negro, Garganta, planalto, queda do pedágio, ilha da catedral, vau, foz), o afluente do Bosque, o córrego da Mesa e os lagos. | `relevo agua` e `relevo quedas`. **1ª ida ao jogo:** nasce o save `run-server/campina`. |
| **M3. Estradas e assentos** | As estradas, as três subidas da 1ª escarpa e os **chãos reservados** dos lugares grandes (a capital nos dois lados do rio, o Porto na foz). | `relevo lugar` em 4-5 pontos da estrada do rio. |
| **M4. As formações** | Uma por vez, pelo `/relevo`: Socalcos, Dedos, Agulha, Morro do Raio, arco, Garganta, gruta da maré, Torre afogada, Costelas de pedra, Escada dos gigantes, rochas dos Pairantes. | O portão de cada uma. |
| **M5. Pele e vida** | O chão por faixa (planície verde, planalto, terras altas tingidas pela mancha, cratera cinza, capim cinza no sul), as árvores, a borda das árvores colossais. | **2ª ida ao jogo:** o mapa inteiro. |
| **M6. O Fragmento** | Croquis de 2-3 jeitos de ele estar deitado; depois a escultura (meio relevo, meio obra). | A vista da borda e de dentro da cratera. |

Fora deste plano, para depois: as cidades e os lugares (`/lote`, sobre os chãos da M3); as maravilhas (bloco novo
na forja, ou Java para o raio); atualizar o ATO_1 e o GDD.

## 4. Regras de toda fase

- O portão é o lugar inteiro visto de longe, não a peça nova ([`MESA_RELEVO_LICOES.md`](MESA_RELEVO_LICOES.md) 1).
- Irregularidade antes de padrão. Se algo só sair padronizado, avisar antes de fazer.
- Todo script que resolver algo vira comando ou fica anotado na seção 6.
- Ida ao jogo: eu rodo `construir`, `instalar` e o regen, e só chamo o usuário com os `/tp` prontos.

## 5. Como rodar

De `worldgen/`:

```
python -m mesa validar                                # a vitrine campina (padrão)
python -m mesa terreno --sem-vegetacao                # o fundo da página (sem exportar)
python -m mesa serve                                  # a Mesa, em http://127.0.0.1:8766
python -m mesa --vitrine ensaio <comando>             # a Campina antiga
```

## 6. O que custou e o que ficou

- **M0 (2026-12-07):** a Campina antiga estava amarrada pelo nome a três lugares: a história (ocupantes
  `campina/<id>`, a vitrine da região em `historia/mundo.yaml`), os testes (que leem as obras, a água e as marcas
  dela) e o save do servidor. Arquivar foi renomear os três juntos. A página ganhou as classes `escarpa`, `costa`
  e `lago` e o alfinete numerado (`poi`).
- **A armadilha do nome:** todo ruído da Mesa (relevo, chão, árvores, teto das câmaras, pacote) tirava a semente
  do **id** da vitrine. Renomear `campina` para `ensaio` mudou o terreno inteiro dela (um teste de água acusou: a
  lagoa do marco com três níveis). Agora a semente sai de `Vitrine.semente`, que é o id a não ser que o
  `vitrine.yaml` diga `semente:`; o ensaio guarda `semente: campina`. O cache do relevo
  (`out/cache/relevo_<id>`) passou a conferir a semente também. **Regra:** nunca renomear uma vitrine sem fixar
  a `semente` do nome antigo.
- **O chão guardado era um só:** `out/terreno/lugar` (o chão que a ficha do lote e as obras de lote leem) não dizia de
  que vitrine era; com duas vitrines, um `/lote` no ensaio leria o chão da Campina nova. Primeiro o
  `meta.json` passou a gravar a `vitrine`. Não bastou: em 2026-12-31 a suíte de testes montou o ensaio e apagou o chão
  da campina no meio de uma avaliação. Agora cada vitrine tem a sua pasta, `out/terreno/lugar/<vitrine>/`.
  O resto de `out/terreno` (mapa, olho de região) continua sendo da última vitrine montada.
- **Fora do git:** `worldgen/osw/build/` (o gerador de casas do osw) está ignorado pelo `build/` do `.gitignore`.
  Um checkout limpo não roda os testes do terreno (`ModuleNotFoundError: osw.build`). Não mexi: fica anotado.
