# Mundo oficial: o método

> Plano de 2026-12-27, aprovado pelo usuário no mesmo dia (seção 10). Substitui as fases de [`CAMPINA_ESCULTURA.md`](CAMPINA_ESCULTURA.md)
> (seção 3). O esqueleto da história continua o de [`CAMPINA_MAPA.md`](CAMPINA_MAPA.md) e [`ATO_1.md`](ATO_1.md).
> Marcas: **[decidido]** pelo usuário; **[proposta]** espera a aprovação dele.

## 0. Leia primeiro, se você é o agente que vai executar

1. Este documento manda na ordem, nos papéis e nas paradas. Os outros mandam no ofício: relevo
   ([`MESA_RELEVO_LICOES.md`](MESA_RELEVO_LICOES.md), [`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md)), pincéis
   ([`MESA_PINCEIS.md`](MESA_PINCEIS.md)), obra ([`MESA_OBRA.md`](MESA_OBRA.md), [`MESA_CADERNO.md`](MESA_CADERNO.md)).
2. **O que construir está em [`CAMPINA_PEDIDO.md`](CAMPINA_PEDIDO.md)**, escrito com o usuário. Se o `estado` dele não for
   `aprovado`, comece pela entrevista e escreva o pedido com ele: não invente a campina.
3. **Entreviste o usuário sempre que precisar, com sugestões** (seção 8.1), e siga trabalhando no que não depende da resposta.
   Só há três paradas completas (seção 8), e só o usuário libera cada uma.
4. **Uma versão de cada coisa.** Não faça variações para escolher: decida pelo pedido, faça uma vez e corrija.
5. O trabalho é um lugar bom por vez. A campina apagada tinha 87 pontos no mapa e nenhum trecho pronto.
6. **As ferramentas estão prontas desde 2026-12-27.** Não refaça nenhuma: a seção 7 diz o que cada uma faz, e a 7.1, quando
   usar. Os comandos rodam de dentro de `worldgen/`: `python -m mesa --vitrine <id> ...`.

## 1. O que deu errado

| Causa | Prova | O que muda |
|---|---|---|
| Relevo feito de formas empilhadas num plano, cada uma com ruído próprio | `git show c104c99:worldgen/vitrines/campina/terreno/formas.yaml`; o `ensaio` tem o mesmo problema | A água esculpe o conjunto. Pincel só para marco |
| O fundo provisório (M0) foi julgado como mundo | O arquivo dizia "não esculpir em cima disto" | Nada provisório vai ao jogo sem aviso |
| A prévia rápida não mostra árvores nem obras | `MESA_PINCEIS.md`, seção 0 | Fotos do jogo de verdade (`mesa foto`) |
| Largura antes de profundidade | 87 pontos, zero prontos | Fatia pronta antes de abrir a próxima |

## 2. Direção de arte: high fantasy em tudo, com contraste de escala **[decidido]**

Fantasia em todo distrito, da praia à cratera. Se tudo grita no mesmo volume, nada se destaca. O contraste vem da
**escala**, e não de áreas "normais":

| Camada | Distância | Regra |
|---|---|---|
| **Horizonte** | 300+ blocos | Impossível. De qualquer ponto se vê ao menos uma silhueta que não existe na Terra |
| **Meio** | 30-300 | Exagerado: formas 1,5 a 2 vezes maiores que o natural, árvores com desenho, rocha com cor |
| **Chão** | 0-30 | Legível: dá para andar, lutar e construir. O capricho está no detalhe, não no caos |

- **Uma lei impossível por distrito.** Uma frase que explica o que ali é diferente, e tudo obedece a ela. É isso que
  separa fantasia de enfeite.
- **De oeste para leste muda o tom, não a quantidade:** maravilha, depois melancolia, depois ameaça.
- **Toda maravilha tem um motor da lore** (`CAMPINA_FANTASTICA.md`, seção 2).
- **Teste do vanilla:** tire as construções e os mobs da foto. Se ela pudesse ser um mundo vanilla, reprovou.

### 2.1 Os distritos **[decidido como ponto de partida; o pedido da campina ajusta]**

| Distrito | Lei impossível | Relevo e vegetação | Construção |
|---|---|---|---|
| **Costa e Porto** | O mar parou no meio de uma onda | Falésia clara com arcos por onde passam navios; praia longa; a Onda parada como quebra-mar | O Porto sobe pela falésia e por dentro dos arcos |
| **Várzea do Vau** | As plantas da água cresceram do tamanho de casas | Rio em braços, nenúfares que aguentam gente, salgueiros cuja copa cobre uma rua | Palafitas, casas penduradas em raiz, balsa |
| **Campos da Chama** | O trigo guarda a luz do dia | Colinas em ondas, trigo que brilha de leve à noite, fileiras de árvores em forma de chama | A capital em camadas, com a chama da catedral visível de todo lado |
| **Mesa e Socalcos** | A água sobe a mesa antes de cair | Terraços alagados em curva, colunas de pedra, quedas de patamar em patamar | Moinhos sobre pilares, pontes, a Abadia no topo |
| **Bosque do Círculo** | Uma árvore é maior que um morro | Raízes que são colinas e pontes, luz filtrada, seiva brilhante | Casas em tronco oco e em raiz |
| **Planalto da Ponte** | O vento esculpiu a pedra em arcos e velas | Charneca roxa, lajes inclinadas, pontes de pedra natural | Torre do pedágio, castelo, pastores |
| **A Marca** | As coisas esquecem de cair | Rochas paradas no ar, árvores em silhueta, cor que se apaga | Granja queimada, desertores, o Fragmento |
| **Terra de cinza** | O chão é o corpo de algo enorme | Costelas de pedra, cânions, torres avermelhadas, capim cinza | Vila de caravana, forte, poços |

Limite técnico: hoje o topo do mundo é y 319 e o mar é y 63. O topo pode subir (seção 3).

> **Corrigido em 2026-12-28, com o usuário: a camada Horizonte não existe na prática.** Fotografado no jogo: com 10 ou 16 chunks
> de vista, uma torre de 300 blocos de altura some a 300 blocos de distância; só aparece com 32. O marco impossível fica **a até
> ~150 blocos**, e de cada marco se vê o próximo. Nada da composição pode depender de Distant Horizons.

### 2.2 Os degraus sem ficar feio **[decidido: manter, com cuidado]**

- **Nunca um anel.** Cada escarpa é uma sequência de 4 a 6 trechos de tipos diferentes: falésia, garganta, socalco,
  desmoronamento, arcada, queda-d'água.
- **A altura varia ao longo da linha**, e em alguns trechos o degrau some numa encosta.
- **A face nasce da erosão com camadas de rocha dura**, não do pincel `planalto`.
- **O tipo do trecho sai do `talude` por área** no pincel `erosao`: sem ele a face é encosta de ~60°. Alterne trechos com
  e sem; `mesa relevo previa` mede o maior paredão.
- **A escarpa entra nas fotos da parada 3**, do chão e de longe. Reprovada, vira encosta com afloramentos: a história pede
  que suba, não que seja degrau.

## 3. O mundo cresce sem perder nada **[decidido: tem de ser expansível]**

**Pode crescer para qualquer lado, a qualquer hora, sem mudar um bloco do que existe.** O tamanho é só a moldura do
desenho; o mod calcula tudo em coordenada absoluta.

Provas de 2026-12-27:

- **Em Python:** o `ensaio` numa moldura de 8192 e numa de 16 384, crescendo para os quatro lados. Em 120 mil colunas
  sorteadas, diferença de altura 0 e bioma diferente 0.
- **No jogo, com o servidor de verdade:** a moldura foi de 16 384² para 65 536 × 32 768, com um bioma novo. Nenhuma área
  antiga foi refeita, a edição feita à mão ficou, e 8 chunks comparados bloco a bloco saíram iguais.

Como ficou: a moldura mora em `worldgen/mundo/mundo.yaml` (código: `mesa/mundo.py`); o pacote junta todas as regiões da
lista `regioes`; o hash de cada área só conta o que a área usa; o mar não ocupa arquivo.

Já resolvido: bioma novo entra no save existente sem recriar o mundo (`osw/export/leveldat.py`).

**Regras do crescimento**

- A moldura cresce em passos de 8192 blocos (um quadro do raster), para qualquer lado. Nunca encolhe nem se desloca.
- **Começa em 32 768 × 32 768:** x de -8192 a 24575, z de -16384 a 16383. A campina fica em x e z de -1536 a 1535. É
  o tamanho inicial, não o limite.
- Quem já andou no mar fora da moldura gerou chunks de mar ali. Ao crescer, eles são refeitos, e a trava da seção 4
  protege qualquer edição.
- **A altura também cresce** (testado em 2026-12-28): com `dimension_type` e `noise_settings` de 640, o servidor aceitou bloco
  até y 575; o relevo de 196 chunks saiu igual (5 capins sorteados diferente), com o mesmo disco (5,34 MB) e 3,2 s em vez de
  2,8 s para gerar. Um mundo feito com 384 e reaberto com 640 não mudou nenhum bloco; só recalculou o mapa de alturas de cada
  chunk, com avisos no log. A primeira construção oficial já usa 640 no preset, no tipo de dimensão e no ruído.
- **O que não se expande:** o terreno já aprovado. Encostar uma região nova pode mexer na
  faixa de junção, e o portão da região mostra o que mudou.
- Fora do mapa é mar.

**Conteúdo**

- **Um mapa-mãe grosso** (`worldgen/mundo/`) desenha o continente em 16 blocos por pixel. Cada região é um recorte fino
  em cima dele, alinhado a 512, que encosta no vizinho pela altura do mapa-mãe.
- **Uma região nova:** pasta em `vitrines/<id>/` com `mundo: {oficial: true}` no `vitrine.yaml`, origem e tamanho
  múltiplos de 512, e o id na lista `regioes` do `mundo.yaml`. O mapa-mãe (`worldgen/mundo/continente.npz`) é opcional:
  sem ele, em volta das regiões é mar.
- **Em volta da região o chão continua** ~1000 blocos para fora, da altura da borda até o mar ou até o mapa-mãe
  (`mundo.arredores`). É cenário: sem rio, árvore nem estrada. Sem isso a campina acabava num paredão de 250 blocos.
- **Barreira de jogo na borda do que está pronto:** ainda não existe.

## 4. Edição à mão não se perde (Recolher)

**Pronto e provado no jogo.** O usuário constrói no jogo, em criativo; o que ele fez vai para o git e volta em toda
regeneração.

1. **O mod anota** os chunks em que alguém mexeu: pôr e tirar bloco, quadro, suporte, comando de bloco e WorldEdit, em
   `<save>/oldstories/manual/diario.txt`. Se algo escapar: `/oldstories wg anotar [raio]` no lugar.
2. **`construir` e `instalar` recusam** apagar uma área com edição não recolhida e dizem qual. Antes de apagar qualquer
   coisa, copiam para `run-server/copias/<save>/<data>/`.
3. **`python -m mesa recolher`** (servidor desligado) gera a mesma área só com o pacote e compara com o save. A diferença
   vira `vitrines/<id>/manual/<nome>.nbt` + `.yaml`: blocos, buracos, baú com itens, placas, quadros, suportes. Grama e
   plantação que cresceram sozinhas não contam.
4. **Entra por último na geração.** O que o usuário fez ganha da ferramenta. Se o chão embaixo mudou, o campo `chao` do
   `.yaml` decide: `avisar` (padrão: para e mostra), `manter` na altura ou `acompanhar` o chão.
5. `--descartar-edicoes` joga fora de propósito (a cópia fica).

Prova: casa, baú, placa, quadro, pintura, suporte e buraco voltaram depois de duas regenerações, uma delas com um morro
novo ao lado. **Um agente nunca usa `--descartar-edicoes` sem o usuário pedir.**

## 5. Casas com vida

**O que não usar:** o gerador do `osw` (`osw/build/generator.py`) sorteia caixa, telhado e móveis. É o que dá casa
repetida e sem sentido. O que serve é o kit da Mesa (`mesa/obra/`) e o inspetor.

**Toda casa tem um propósito [decidido].** Não existe "casa comum" nem porta fechada de enfeite: peixeiro, coureiro,
encantador, cartógrafo, banco. Se ninguém sabe dizer para que a casa serve, ela não é construída. Como fazer
**[proposta]**:

- **O propósito tem três partes:** quem é (NPC com nome e ofício), o que se vê de fora (tanque de couro, rede secando,
  letreiro, fumaça da cor certa), e **o que o jogador faz ali** (comprar, aprender, alugar estação, pegar contrato,
  ouvir rumor, abrir atalho, achar segredo).
- **Mora-se onde se trabalha:** loja embaixo, família em cima ou nos fundos. Assim a cidade tem gente sem precisar de
  casa vazia. Moradia pura só quando o dono importa: o nobre, a viúva da quest, o aposentado que ensina uma receita.
- **Menos casas e mais densas.** O volume da cidade vem de sobrados, anexos, pontes entre telhados, bancas, muralha e
  encosta, não de caixas repetidas.
- **A cidade é uma cadeia:** o pescador vende ao peixeiro, o curtume fornece ao coureiro, que fornece ao seleiro. O
  censo desenha as ligações antes das ruas; ofício sem fornecedor ou freguês sai. O que cheira ou faz barulho fica rio
  abaixo e na borda.
- **Cada cidade tem o seu ofício-assinatura,** que nenhuma outra tem. Assim há motivo para viajar.
- **Sistema que ainda não existe não vira porta quebrada.** Banco e encantador podem depender de mecânica futura
  (`GDD.md`, seções 14 e 17). O censo marca `agora` ou `depois`; quem é `depois` já nasce com uma função que funciona
  hoje (rumor, quest, troca).

**A ideia: o ofício e a família vêm primeiro, e a casa é consequência.** Nada é sorteado sem motivo.

1. **Censo do lugar** (`lugares/<id>/censo.yaml`; `mesa censo <id>`), aprovado antes de qualquer casa: quem mora, ofício,
   o que o jogador faz ali, fornecedor e freguês, posses, parentesco e briga com vizinho, um segredo ou mania, e
   **o que aconteceu com esta casa** (filho novo, enchente, herança dividida).
2. **Casas-modelo**, de 4 a 6 por cultura, a partir do gosto escrito no pedido. Fixam a linguagem: telhado, base, janela, cor.
3. **Receita por casa.** Um agente escreve cada casa com o kit, a partir da família e do chão. Uma modelo pode ser
   ponto de partida, mas a mudança tem de vir do censo ("puxou um quarto para o quarto filho").
4. **Entorno junto:** horta, varal, lenha, bicho, oficina. Casa sem entorno não vai ao jogo.
5. **Checagem de repetição** (`mesa repeticao <lugar>`)**:** planta, contorno do telhado, orientação, materiais e silhueta de cada casa são comparados
   com as vizinhas e com o caderno. Parecida demais, volta.
6. **Folha de rua:** o usuário vê a rua inteira numa foto e aponta as que não gostou.

**Teste das três perguntas,** respondido por um agente que só vê a foto: quem mora aqui, do que vive, o que eu faria
aqui? Se ele não acerta pelo menos o ofício, a casa volta.

| Tipo | Cuidado do usuário | Interior |
|---|---|---|
| Marco (catedral, Guilda, castelo) | entrevista, `/lote` | completo |
| Serviço ou quest (banco, encantador, ferraria) | escolhe entre opções | completo |
| Ofício e morada (peixeiro, coureiro, tecelã) | veta na folha de rua | a oficina completa; a parte da família, um ou dois cômodos |

Toda casa abre: é consequência de toda casa ter propósito.

**Piloto:** uma rua do Vau com 6 casas (parada 2). Se elas não convencerem, nenhuma outra casa começa.

O censo recusa sozinho: casa sem propósito, sem dono com ofício, sem fornecedor ou freguês, sem nada para o jogador
fazer, com o mesmo propósito de outra sem explicar, com texto copiado da vizinha, e ofício-assinatura em dois lugares. Só
o usuário põe `estado: aprovado`; antes disso nenhuma casa do lugar passa de `ficha`. Depois, `mesa censo <id> --criar`
escreve as fichas das casas e dos moradores.

## 6. Cenas

**A ferramenta existe** (`mesa cenas`, `mesa cenas folha`, `mesa cenas sugerir`), com três cenas de exemplo: carroça
tombada, cova rasa e fogueira apagada. Elas servem de modelo de formato; o visual ainda não foi aprovado pelo usuário.

Biblioteca em `worldgen/cenas/`: carroça tombada, poço, santuário de estrada, varal, pesca, fogueira apagada, cova rasa.

- Cada cena tem uma **história de uma frase**, os distritos onde cabe, o chão que pede e de 2 a 4 versões.
- **Colocada por motivo** (beira de estrada, vau, encruzilhada, quintal), nunca por sorteio uniforme.
- **Limite de repetição:** a mesma versão não aparece duas vezes a menos de 400 blocos.
- **Até 32 blocos.** Passou de 16, é julgada como obra: diz de onde se olha para ela (`VISTAS`) e segue a seção 6 do
  [`LUGAR_METODO.md`](LUGAR_METODO.md#6-a-cena-com-rigor-de-casa).
- O que se mexe conta: bicho, fumaça, folha caindo, som, luz à noite.

## 7. Ferramentas: o que existe

**[decidido]** Generalizar o que há, em vez de começar do zero: a erosão do `osw`, o fotógrafo do combate, o chão por
área, o kit de obra e as marcas viram as ferramentas abaixo. O executor não precisa pedir de novo para mexer nelas.
Uma ferramenta generalizada continua fazendo o que fazia (o fotógrafo ainda fotografa combate).

| Ferramenta | Comando | O que faz | O que ela não faz |
|---|---|---|---|
| Relevo por erosão | item `pincel: erosao` em `terreno/`; `mesa relevo erosao` | O esqueleto (costa, degraus, serra) vira vale, garganta, ravina e escarpa de rocha dura, e o alto fica na altura desenhada. `forca` aprofunda os vales. Mapa em ~15 s para 3072 × 3072, com rios sugeridos | Não inventa a composição: esqueleto ruim dá relevo ruim. Na prova de 3k os 8 rios sugeridos saíram com 1 ponto a ajustar (`mesa relevo agua` diz onde) |
| Fotógrafo | `mesa foto [ids]`, pontos em `fotos.yaml`; `--lugar <id>` usa as câmeras da ficha, `--obra <id>... --em X Z` põe construções da bancada no estúdio, `--shaders` liga o Iris | Fotos do jogo com hora, distância e folha antes/depois (~70 s para abrir, ~3 s por ponto) | Abre uma janela do jogo e acorda a tela. Uma instância por vez |
| Distritos | `distritos/<d>/` ([`MESA_FORMATO.md`](MESA_FORMATO.md)) | Um autor por pasta; chão, bioma (céu, névoa, som) e marcas próprios, fronteira misturada; recusa quem mexe fora do seu | Os biomas dos 8 distritos ainda não foram desenhados (`design/biomes/`) |
| Recolher | `mesa recolher` | Seção 4 | |
| Censo | `mesa censo <lugar> [--criar]` | Seção 5 | Não julga se o texto é bom |
| Repetição | `mesa repeticao [lugar]` | Compara planta, telhado, material e código; girar, espelhar, repintar ou mudar o tamanho não disfarça. Avisa também quando nenhuma casa do lugar sai da caixa | Só avisa; o olho é do crítico |
| Cor | `mesa paleta <bloco>`, `mesa paleta --obra <id>` ([`MESA_OBRA.md`](MESA_OBRA.md), "Cor e textura") | O que combina com um bloco pela textura, não pelo nome; onde a obra troca de cor na quebra da forma e onde é remendo | Não vê luz nem sombra; ruína sempre parece remendo |
| Quadra | `mesa --vitrine ensaio quadra [--instalar]` | Os estudos lado a lado no mundo de teste, com fotos, para andar entre eles e escolher | Só o campo do ensaio |
| Cenas | `mesa cenas [folha, sugerir, ver <versão>]` | Propõe lugares por motivo; `ver` confere e fotografa uma versão na bancada em 15 s | Não diz se é bonita |
| Lugar | `mesa conferir <lugar> [--fotos]`, skill `/lugar` ([`LUGAR_METODO.md`](LUGAR_METODO.md)) | Do conceito ao lugar: leis do mundo montado, contas do que se vê, planta e fotos num comando. As leis travam o `construir` | Conta onde e quanto; não julga beleza |
| Mundo e regiões | `mundo/mundo.yaml` | Seção 3 | |

### 7.1 Quando usar cada uma

**Regra: olhe antes de dizer que ficou bom.** Checagem que passa prova que não está quebrado, não que está bonito.

| Você acabou de | Rode | E olhe |
|---|---|---|
| Mudar o esqueleto ou a erosão | `mesa relevo erosao` (~15 s) | O mapa inteiro: a costa, os degraus e os rios contam o pedido? |
| Definir a chegada a um lugar | [Ficha de arte](MESA_ARTE.md) e `mesa validar` na vitrine escolhida | Qual é o marco, o que se revela no caminho e qual vista precisa continuar livre? |
| Dividir uma passagem entre autores | [Direção da passagem](MESA_CICLO.md) e `mesa ciclo <lugar> --tarefa` | Quem edita agora, o que precisa deixar livre e que evidência entrega? |
| Montar ou construir um trecho com ficha | `mesa terreno` ou `mesa construir` mede a montagem automaticamente. `mesa avaliar <lugar> --previa` relê a última montagem | Direção de arte na Mesa, com as vistas e as emendas que pedem revisão |
| Mexer na forma de um gigante, arco ou rocha | `mesa avaliar <lugar> --rascunho [vista ...]` (~30 s) | A silhueta nas câmeras do lugar, sem remontar o mundo. Não vale como prova no ciclo |
| Revisar uma passagem antes de abrir o jogo | `mesa avaliar <lugar> --externa --guardar <nome>` e [ciclo do Olho](MESA_CICLO.md) | As mesmas câmeras com texturas, inclusive entrada e retorno. Compare montagens entre si antes do teste jogável |
| Conferir o pacote instalado sem abrir o jogo | `mesa avaliar <lugar> --motor --exigir` (~40 s) | O que o motor escreve é o que a montagem prometeu? Gera numa cópia, não toca no save |
| Voltar ao lugar com os chunks prontos | `mesa avaliar <lugar> --comparar <base> --json` | Separar falhas técnicas, alertas de composição e fotos ainda pendentes. Comparar save com save |
| Decidir onde fica um ponto de interesse, e de que tamanho | `mesa planta <lugar>` (2 s), `mesa pontos <lugar> --onde <largura> <altura>` (15 s) | Se vê do caminho? O que separa os pontos? O que o jogador faz ali? |
| Escrever uma cena | `mesa cenas ver <versão>` (15 s) | A folha: parece feita por alguém ou é uma pilha de blocos? |
| Montar qualquer trecho | `mesa conferir <lugar> --fotos` (40 s) | Nenhuma infração, e a folha |
| Traçar um caminho obrigatório | `caminhos` na [ficha técnica](MESA_ARTE.md#a-ficha-técnica) | Uma pessoa de 1 × 2 blocos passa na ida e na volta, com a obra e as plantas já no lugar? |
| Plantar uma árvore que é marco | `bracos` na avulsa de `arvores.yaml` ([gigantes.py](../worldgen/mesa/terreno/gigantes.py)) | O galho, as raízes e o que ficou preso são da ficha do lugar. O gerador não conhece nenhuma vila |
| Pôr um marco com pincel | `mesa relevo previa <item>`, depois `mesa relevo lugar <item>` | Os 4 lados, como o jogador chega |
| Mexer em rio, lago ou no chão perto deles | `mesa relevo agua`, `mesa relevo quedas` | Zero problema novo; cada queda em perspectiva |
| Fechar um trecho de chão, pele ou árvores | `mesa foto --fonte montar <pontos>` | Uma foto de longe e uma do chão. É a única que mostra árvore, céu e névoa |
| Abrir uma passagem na pedra | pincel `arco` com `luzes: [[onde, elos]]` ([rochas.py](../worldgen/mesa/terreno/rochas.py)) | De frente **e de lado**: sem faixa pintada, sem virar monte. A lanterna só entra se sobrar passagem embaixo |
| Escolher onde fica um lugar | `mesa lote`, `mesa marcas` | O chão de verdade na ficha, não o do mapa |
| Pensar numa vila | `mesa censo <lugar>` | Quem compra de quem; ninguém sobrando |
| Escrever uma casa | `mesa obra <id>`, `mesa inspecionar <id>` | A folha por fora e por dentro; o teste das três perguntas (seção 5) |
| Escolher os blocos de uma obra | `mesa paleta <bloco>`, depois `mesa paleta --obra <id>` | Cada campo tem uma cor? O contraste está nas linhas da forma? |
| Desenhar uma torre, ponte, muralha ou portão | `mesa/obra/porte.py` e "Obra grande" em [`MESA_OBRA.md`](MESA_OBRA.md) | De longe, se lê a ideia num segundo? De perto, há algo do tamanho de gente? |
| Terminar uma rua | `mesa repeticao <lugar>`, `mesa foto` da rua | A rua inteira de uma vez, na altura do olho |
| Fechar casas e estradas de um distrito | `mesa cenas sugerir`, `mesa cenas folha` | Aceite as que contam algo dali; apague as que só enchem. Falta cena no lugar? Crie em `worldgen/cenas/` |
| Entregar qualquer coisa | `mesa validar` | Sem erro novo |
| Ir ao jogo de verdade | `mesa construir` (servidor desligado, ou `instalar` depois) | Se recusar por edição à mão: `mesa recolher`, nunca `--descartar-edicoes` |

**Pontos fixos de foto** (`fotos.yaml`): crie-os no primeiro dia, uns 2 por distrito e 3 de longe, e não mude mais. É o que
deixa comparar o antes e o depois (`mesa foto` monta a folha). Cada distrito novo ganha os seus.

**Provado junto no jogo em 2026-12-27,** numa campina de prova de 3072 × 3072 dentro do mundo oficial: erosão, rios, distrito,
censo, casa, cenas, fotos, trava e recolher. Um morro novo refez 12 arquivos de região, não só o do morro: mexa no
terreno em lotes, e recolha antes.

**Do barato para o caro:** mapa (~15 s), prévia (segundos), rascunho do Olho (~30 s), leitura externa comparada (~40 s para 11 vistas), foto do jogo (~70 s para abrir, 3 s por ponto), `construir` da campina inteira (~2 min). Só passe adiante quando a etapa barata convenceu.

**Mods de fora.** Nenhum é necessário para o agente trabalhar.

- **Axiom: não.** Só foi achado para Fabric; o projeto é NeoForge.
- **WorldEdit: opcional, para o usuário** editar à mão. Há versão para NeoForge 1.21.1. O que ele muda é anotado e recolhido.
- **Distant Horizons: testar na parada 3.** O horizonte da seção 2 precisa ser visto a mais de 500 blocos, e o jogo
  normal não mostra isso. É mod de cliente, então o jogador também teria de instalar. O plano B são silhuetas dos
  marcos desenhadas pelo nosso mod, como as ilhas distantes do `ATO_1.md`.

## 8. A ordem e as três paradas

**[decidido]** Uma campina só, conversada antes e feita uma vez. Nada de versões para escolher.

**[proposta]** O agente implementa **tudo**, em ordem, e só para por completo três vezes. No resto do tempo ele
**entrevista o usuário enquanto trabalha** (seção 8.1). A ordem não é burocracia: casa se apoia no chão, rua se apoia na
casa-modelo, e um erro visto cedo custa pouco.

| Etapa | O que o agente faz | Parada |
|---|---|---|
| **0. Pedido** | Entrevista o usuário e escreve o `CAMPINA_PEDIDO.md` | **1.** O usuário aprova o pedido |
| **1. Um pedaço pronto** | O desenho grosso da campina, só no mapa. Depois, uns 300 × 300 blocos do Vau com acabamento completo: chão, árvores, céu, a rua piloto de 6 casas com censo, cenas | **2.** O usuário anda no pedaço. Não impressionou, nada mais é feito até resolver |
| **2. Chão** | A campina inteira: relevo, água, escarpas, estradas, e pele, árvores, céu e névoa dos distritos, no nível do pedaço | **3.** O usuário vê as fotos e anda no jogo. Aprovado, o chão trava |
| **3. O resto** | O resto do Vau, Socalcos, Porto, capital, os outros distritos e as cenas | Nenhuma. Entrevista curta antes de cada lugar, commit e folha de fotos depois |

O pedaço não é uma versão para escolher: é o começo da campina e fica nela.

- **Se cair ou acabar o limite no meio,** o próximo agente continua do último commit. Por isso: um commit por lugar pronto, e a
  tabela "Andamento" do `CAMPINA_PEDIDO.md` em dia.
- **O chão só vale aprovado inteiro**, mas um defeito visível no mapa se conserta no mapa, antes da foto.
- **A lição de cada lugar entra neste documento** antes de começar o próximo.

**A campina está pronta** quando o usuário anda do Porto à cratera sem passar 150 blocos sem algo que chame, sem ver casa
repetida e com cada distrito reconhecível numa foto sem legenda.

### 8.1 A entrevista **[decidido]**

O agente entrevista o usuário sempre que precisar, **com sugestões**, para o trabalho correr o mais contínuo possível.
Perguntar cedo é melhor que adivinhar e refazer.

**Quando perguntar**

- **Antes de cada etapa, distrito e lugar grande:** uma entrevista curta, antes de gastar com obra.
- **Quando a resposta muda o que o jogador vê ou sente,** e o pedido não responde: clima, silhueta, estilo das casas, quem
  mora ali, o que o lugar tem de único, nome, ligação com a história.
- **Quando duas coisas do pedido se contradizem,** ou uma ideia melhor apareceu no caminho.
- **Quando algo ficou fraco** e a saída é de gosto, não de técnica.

**Quando não perguntar:** nome de arquivo, parâmetro de pincel, ordem das tarefas, conserto de defeito, qualquer coisa que
uma checagem ou uma foto resolve. Decida, faça e anote na seção 5 do pedido.

**Como perguntar**

1. **Sempre com sugestão.** De 2 a 4 ideias concretas, bem diferentes entre si, com a recomendada primeiro e o porquê em
   uma linha. O usuário pode misturar ou responder outra coisa. Pergunta aberta só para começar um assunto.
2. **Descreva o que se vê,** não a técnica. "Salgueiros gigantes cuja copa cobre a rua", e não "copa de raio 14".
3. **Sugestão é texto, croqui ou referência,** nunca três obras prontas para escolher (regra 4 da seção 0).
4. **Em lote:** de 2 a 4 perguntas por vez, tudo o que o próximo trecho vai precisar. Não pare a cada detalhe.
5. **Ofereça o que o usuário não pediu.** Uma ideia ousada por entrevista, ligada à lore, marcada como extra.
6. **Mostre o que é a imagem.** Toda foto ou mapa vai com uma frase: é obra de verdade ou teste, e o que olhar nela.

**Para não parar o trabalho**

- **Pergunte antes de precisar.** Enquanto faz um lugar, levante as dúvidas do próximo e entregue junto com a folha de fotos.
- **Sem resposta ainda,** siga no que não depende dela. O que depende de gosto e é caro de refazer espera. O que é barato de
  desfazer segue pela recomendada e vai anotado como `provisório`.
- **Só o coordenador pergunta.** Os autores em paralelo mandam as dúvidas para ele, que junta e tira as repetidas.
- **A resposta vai na hora para o `CAMPINA_PEDIDO.md`** (seções 3 e 6). Nunca pergunte a mesma coisa duas vezes, nem o que já
  está nos documentos.

**Exemplo**

> **O que faz o Vau ser lembrado?** Vai decidir as árvores e a rua principal.
> 1. *(recomendo)* A vila mora embaixo de três salgueiros gigantes: a copa é o teto da rua, e à noite as folhas brilham.
>    Combina com a lei da várzea e aparece de longe.
> 2. A vila boia: casas sobre nenúfares amarrados, que rangem com a correnteza.
> 3. Uma roda d'água colossal do Império, parada, com casas construídas dentro dela.
>
> *Extra:* e se a balsa do vau fosse puxada por uma carpa do tamanho de um barco?

## 9. Trabalho em paralelo

### 9.1 Papéis

| Papel | Faz | Não faz |
|---|---|---|
| **Coordenador** (1) | Cuida das paradas, escreve as tarefas, junta, roda o jogo, faz commit no `main` | Não julga o próprio trabalho |
| **Autor** (vários) | Um distrito, um lugar ou uma ferramenta | Não toca fora da sua pasta |
| **Crítico** (1 por entrega, sempre novo) | Recebe as sequências de fotos e as perguntas de leitura | Não lê a justificativa do autor nem conserta |

Em uma [passagem com direção](MESA_CICLO.md), o coordenador assume a **direção de arte**.
Os autores se dividem em **escultor de terreno**, **arquiteto** e **paisagista**. A ficha define a ordem
conforme as dependências do lugar. A mesma pessoa pode exercer mais de um ofício. A crítica exige um olhar independente.
O diretor responde pelas emendas e pela caminhada completa. Só ele registra as transições na Mesa.

### 9.2 O que pode ser paralelo

- **Pode:** peles de distritos, depois do relevo; casas de uma rua, depois do censo e das casas-modelo; lugares diferentes na
  etapa 3; cenas.
- **Paralelo não poupa limite,** só tempo: cada autor relê os documentos. Na dúvida, um agente em sequência. Paralelize
  quando as partes não se tocam e são grandes (dois lugares, não duas casas).
- **Não pode:** relevo grosso junto com qualquer lugar (o chão muda embaixo da casa); duas pessoas em `formas.yaml`
  (os itens se aplicam em ordem); duas instâncias do jogo no mesmo save.
- **Trava do chão:** passada a parada 3, o relevo congela. Mudança depois passa pelo coordenador, que lista as obras
  afetadas.

### 9.3 Regras de isolamento

- Cada autor trabalha numa cópia própria (worktree sem ramo, para respeitar o `CLAUDE.md`) e entrega um patch. Só o
  coordenador grava no `main`.
- `worldgen/out/` guarda um chão só, o da última montagem. Cada cópia tem o seu, e ninguém lê o do outro.
- Cada distrito tem a sua pasta. O que é da região (`terreno/formas.yaml`, `agua/` dos rios grandes) só o coordenador edita.
- As fotos passam por uma fila, porque o jogo roda um de cada vez.

### 9.4 A tarefa que um autor recebe

```
objetivo:     uma frase
lugar:        distrito, caixa em blocos, ficha
pasta:        o que pode escrever
ler antes:    2 a 4 documentos, com seção
referências:  imagens boas e ruins
fixo:         o que não pode mudar (chão, estrada, vizinhos)
entrega:      arquivos, fotos dos pontos fixos, o que ficou duvidoso
pronto quando: checagens que passam + parecer do crítico
```

### 9.5 O ciclo de cada entrega

Se houver ficha em `avaliacoes/<vitrine>/direcao/`, consultar `mesa ciclo <lugar>` antes de editar.
Ao retomar, ler a tarefa pendente. [Procedimento e exemplo do Vau](MESA_CICLO.md).
Este ciclo cabe dentro da fase de mundo em curso e preserva as três paradas do usuário.

Para uma passagem com [ficha de arte](MESA_ARTE.md), registre a intenção e a base antes de editar.
O autor confere a montagem e as vistas laterais, escolhe uma intervenção e prevê o efeito dela.
O crítico vê as imagens antes dos números. Anote o que melhorou, o que piorou e se o aviso ajudou.
Uma faixa artística é uma hipótese local. Uma falha de integridade precisa ser resolvida separadamente.

1. O autor faz e olha a prévia rápida.
2. Checagens automáticas da tabela 7.1.
3. Vistas do Olho nos pontos fixos durante a criação. Fotos do jogo na conferência final.
4. O crítico **compara duas imagens** (nova e anterior, ou nova e referência) e diz qual é melhor e por quê. Nota de 0 a
   10 não vale: modelo dá nota alta para si mesmo.
5. No máximo 3 voltas. Sem convencer, sobe para o usuário com o problema dito, em vez de mais uma volta.
6. O usuário recebe uma folha, não uma lista de arquivos.

### 9.6 Por onde o chão começa

1. **Criar a vitrine:** `vitrines/campina/vitrine.yaml` com `mundo: {oficial: true}`, origem (-1536, -1536) e tamanho
   3072 × 3072. Ela já está na lista `regioes`, mas a pasta não existe. O `ensaio` não muda.
2. **O esqueleto do pedido:** de 6 a 12 itens (costa, degraus, serra, cratera), e a erosão faz o resto. Comece com `celula: 8`,
   que é rápido, e baixe para 4 quando a composição estiver certa.
3. **Rios:** copie o `rios.yaml` sugerido para `agua/`, tire os que o pedido não quer e acerte os demais.
4. **Os 8 `distrito.yaml`** com contorno em cima do relevo, e então pele, árvores, céu e som de cada um.
5. **Parada 3:** a folha de fotos dos pontos fixos e o mapa. O save oficial (`run-server/oficial`) nasce no primeiro
   `construir`; até lá, `mesa foto --fonte montar` não precisa de save.

## 10. Decisões

- [x] High fantasy em tudo, com contraste de escala.
- [x] As leis dos 8 distritos, como ponto de partida.
- [x] Mundo expansível. Começa em 32 768 e cresce em passos de 8192 (seção 3).
- [x] Toda casa tem propósito (seção 5).
- [ ] Como os propósitos viram cidade: cadeia de ofícios, menos casas e mais densas (seção 5).
- [x] Generalizar as ferramentas existentes.
- [x] Uma campina só, conversada antes; sem versões para escolher (2026-12-27).
- [x] O agente entrevista o usuário sempre que preciso, com sugestões, e segue trabalhando (seção 8.1, 2026-12-28).
- [ ] Três paradas, com um pedaço pronto antes do chão inteiro (seção 8).
- [ ] Distant Horizons ou silhuetas nossas (decidir com as fotos da parada 3).
