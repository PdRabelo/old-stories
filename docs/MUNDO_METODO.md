# Mundo oficial: o método

> Plano de 2026-12-27, para aprovar antes de executar. Substitui as fases de [`CAMPINA_ESCULTURA.md`](CAMPINA_ESCULTURA.md)
> (seção 3). O esqueleto da história continua o de [`CAMPINA_MAPA.md`](CAMPINA_MAPA.md) e [`ATO_1.md`](ATO_1.md).
> Marcas: **[decidido]** pelo usuário; **[proposta]** espera a aprovação dele.

## 0. Leia primeiro, se você é o agente que vai executar

1. Este documento manda na ordem, nos papéis e nos portões. Os outros mandam no ofício: relevo
   ([`MESA_RELEVO_LICOES.md`](MESA_RELEVO_LICOES.md), [`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md)), pincéis
   ([`MESA_PINCEIS.md`](MESA_PINCEIS.md)), obra ([`MESA_OBRA.md`](MESA_OBRA.md), [`MESA_CADERNO.md`](MESA_CADERNO.md)).
2. Não pule portão. Os marcados com **U** são do usuário, e só ele aprova.
3. O trabalho é um lugar bom por vez. A campina apagada tinha 87 pontos no mapa e nenhum trecho pronto.

## 1. O que deu errado

| Causa | Prova | O que muda |
|---|---|---|
| Relevo feito de formas empilhadas num plano, cada uma com ruído próprio | `git show c104c99:worldgen/vitrines/campina/terreno/formas.yaml`; o `ensaio` tem o mesmo problema | A água esculpe o conjunto (F1). Pincel só para marco |
| O fundo provisório (M0) foi julgado como mundo | O arquivo dizia "não esculpir em cima disto" | Nada provisório vai ao jogo sem aviso |
| A prévia rápida não mostra árvores nem obras | `MESA_PINCEIS.md`, seção 0 | Fotos do jogo de verdade (F0) |
| Largura antes de profundidade | 87 pontos, zero prontos | Fatia pronta antes de abrir a próxima |

## 2. Direção de arte: high fantasy em tudo **[decidido]**, com esta regra **[proposta]**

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

### 2.1 Os distritos **[proposta]**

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

Limite técnico: o topo do mundo é y 319 e o mar é y 63. A silhueta mais alta tem uns 250 blocos acima do mar.

### 2.2 Os degraus sem ficar feio **[decidido: manter, com cuidado]**

- **Nunca um anel.** Cada escarpa é uma sequência de 4 a 6 trechos de tipos diferentes: falésia, garganta, socalco,
  desmoronamento, arcada, queda-d'água.
- **A altura varia ao longo da linha**, e em alguns trechos o degrau some numa encosta.
- **A face nasce da erosão com camadas de rocha dura**, não do pincel `planalto`.
- **A escarpa tem portão próprio** (F1), visto do chão e de longe. Reprovada, vira encosta com afloramentos: a história
  pede que suba, não que seja degrau.

## 3. O mundo é muito maior que a campina **[decidido]**

| Fato, conferido no código | Consequência |
|---|---|
| O exportador da Mesa tem 8192 de lado fixo (`mesa/terreno/montar.py`, `MUNDO_TAM`) | É constante da Mesa, não do mod. O W7 rodou com 32 768 (`WORLDGEN.md`, "Escala") |
| `MUNDO_MIN` é um número só para x e z | Separar em dois, para a moldura não ser simétrica |
| Fora da moldura o mod gera mar raso, não vazio | Enquanto a região vizinha não existe, há mar, sem buraco |
| O hash de cada região inclui `world.json` e `biomes.json` (`osw/export/package.py`, `region_hashes`) | Mudar o tamanho do mundo **ou acrescentar um bioma** hoje regenera tudo |
| O pacote leva uma vitrine por mundo | Tem de juntar várias |

**Moldura [proposta]:** 32 768 × 32 768, x de -8192 a 24575 e z de -16384 a 16383. A campina fica onde estava
(x e z de -1536 a 1535), perto do (0, 0). Sobram 23 mil blocos a leste, 14 mil ao norte e ao sul, e 6 mil de mar a
oeste para o Arquipélago.

- **Um mapa-mãe grosso** (`worldgen/mundo/`) desenha o continente em 16 blocos por pixel. Cada região é um recorte fino
  em cima dele, alinhado a 512, que encosta no vizinho pela altura do mapa-mãe.
- **O resto do continente começa vazio de conteúdo:** relevo grosso e névoa, sem estrada. Barreira de jogo na borda.
- **Hash por uso:** a região só depende dos biomas que usa e dos parâmetros que a afetam. Assim, criar o Deserto não
  regenera a Campina. Até isso existir, todos os biomas dos distritos entram de uma vez.

## 4. Edição à mão não se perde (Recolher)

**O que acontece hoje:** reiniciar o servidor não apaga nada. Quem apaga é o `construir` ou o `instalar`: eles
removem o arquivo inteiro de cada área de 512 × 512 em que algo mudou, com blocos e entidades, sem cópia e sem aviso.
Uma cerca nova apaga tudo o que foi feito à mão nos 512 blocos em volta.

**O que construir, nesta ordem:**

1. **Trava e cópia.** O mod anota os chunks em que alguém em criativo pôs ou tirou bloco. O `regen` recusa apagar uma
   área com edição não recolhida e copia para `run-server/copias/` o que for apagar.
2. **`mesa recolher`.** Gera a mesma área num mundo-gabarito, só com o pacote, e compara com o save. A diferença vira
   `vitrines/<id>/manual/<nome>.nbt` + `.yaml`, no git. Bloco tirado entra como ar.
   - Ruído a filtrar: grama que espalha, água, plantação que cresce, folha. Só valem os chunks anotados ou marcados.
   - Edição por WorldEdit pode não passar pelos eventos do mod: por isso há também "recolher esta área".
   - Conteúdo de baú, placa e entidades (quadro, suporte de armadura) precisa de tratamento próprio. O colocador de
     peças ignora entidades hoje.
3. **Camada manual por último.** Na geração, ela entra depois de tudo. **O que o usuário fez ganha da ferramenta.**
4. **Conflito avisa.** Se o chão embaixo mudou, a ferramenta para e mostra: manter na altura, descer junto ou descartar.

**Portão U:** o usuário constrói algo, põe e tira blocos, quebra uma parede; a área é regenerada duas vezes, e uma
delas muda o terreno ao lado; tudo volta.

**Até lá:** não editar à mão nada que precise durar.

## 5. Casas com vida

**O que não usar:** o gerador do `osw` (`osw/build/generator.py`) sorteia caixa, telhado e móveis. É o que dá casa
repetida e sem sentido. O que serve é o kit da Mesa (`mesa/obra/`) e o inspetor.

**A ideia: gerar a família, e a casa é consequência.** Nada é sorteado sem motivo.

1. **Censo do lugar** (`lugares/<id>/censo.yaml`), aprovado antes de qualquer casa: quem mora, ofício, posses,
   parentesco e briga com vizinho, um segredo ou mania, e **o que aconteceu com esta casa** (filho novo, enchente,
   herança dividida).
2. **Casas-modelo** desenhadas com o usuário, de 4 a 6 por cultura. Fixam a linguagem: telhado, base, janela, cor.
3. **Receita por casa.** Um agente escreve cada casa com o kit, a partir da família e do chão. Uma modelo pode ser
   ponto de partida, mas a mudança tem de vir do censo ("puxou um quarto para o quarto filho").
4. **Entorno junto:** horta, varal, lenha, bicho, oficina. Casa sem entorno não vai ao jogo.
5. **Checagem de repetição:** planta, contorno do telhado, orientação, materiais e silhueta de cada casa são comparados
   com as vizinhas e com o caderno. Parecida demais, volta.
6. **Folha de rua:** o usuário vê a rua inteira numa foto e aponta as que não gostou.

**Teste das três perguntas,** respondido por um agente que só vê a foto: quem mora aqui, do que vive, o que aconteceu
aqui? Se ele não acerta pelo menos o ofício, a casa volta.

| Tipo | Cuidado do usuário | Interior |
|---|---|---|
| Marco (catedral, Guilda, castelo) | entrevista, `/lote` | completo |
| Casa com função ou quest | escolhe entre opções | completo |
| Casa comum | veta na folha de rua | um cômodo com sentido, ou porta fechada |

**Piloto:** uma rua do Vau com 6 casas. Se elas não convencerem, a capital não começa.

## 6. Cenas pequenas

Biblioteca em `worldgen/cenas/`: carroça tombada, poço, santuário de estrada, varal, pesca, fogueira apagada, cova rasa.

- Cada cena tem uma **história de uma frase**, os distritos onde cabe, o chão que pede e de 2 a 4 versões.
- **Colocada por motivo** (beira de estrada, vau, encruzilhada, quintal), nunca por sorteio uniforme.
- **Limite de repetição:** a mesma versão não aparece duas vezes a menos de 400 blocos.
- O que se mexe conta: bicho, fumaça, folha caindo, som, luz à noite.

## 7. Ferramentas: o que existe

| Ferramenta | Hoje | Falta |
|---|---|---|
| Relevo por erosão | Uma erosão simples no `osw`, em células de 32 blocos, que a Mesa não usa. Uma prova descartável em células de 4 blocos fez 3072 × 3072 em ~4 s | Levar à Mesa, com camadas duras, rios saindo da drenagem e detalhe até 1 bloco |
| Fotógrafo | `forge lab foto`, só para cena de combate | Pontos fixos no mundo, hora do dia, folha antes/depois, fechar o cliente no Mac |
| Distritos | Chão e árvores por área; 3 biomas da Campina | Mistura na fronteira, bioma, névoa e som por distrito |
| Recolher | **Não existe** | Seção 4 |
| Bairro | Kit e inspetor prontos; o gerador velho não serve | Censo, receita, checagem de repetição, folha de rua |
| Cenas | Cercas, pontes e lavouras por marca | A biblioteca e a colocação |
| Mundo maior, várias regiões | O mod aguenta; a Mesa não | Seção 3 |

**Mods de fora.** Nenhum é necessário para o agente trabalhar.

- **Axiom: não.** Só foi achado para Fabric; o projeto é NeoForge.
- **WorldEdit: opcional, para o usuário** editar à mão. Há versão para NeoForge 1.21.1. Só depois do Recolher.
- **Distant Horizons: testar na fatia 1.** O horizonte da seção 2 precisa ser visto a mais de 500 blocos, e o jogo
  normal não mostra isso. É mod de cliente, então o jogador também teria de instalar. O plano B são silhuetas dos
  marcos desenhadas pelo nosso mod, como as ilhas distantes do `ATO_1.md`.

## 8. As fases

| Fase | Entrega | Portão |
|---|---|---|
| **F0. Chão firme** | Moldura do mundo, várias regiões, trava e Recolher, fotógrafo | **U**: o teste da seção 4 |
| **F1. Relevo grosso** | 3 versões da campina inteira, sem obra. Depois, as escarpas da escolhida | **U**: escolhe uma; aprova as escarpas em foto |
| **F2. Distritos** | As 8 fichas; pele, árvores, névoa e som. Primeiro só Várzea, Mesa e Costa | **U**: primeira caminhada no jogo; teste do vanilla |
| **F3. Vau** | Censo, casas-modelo, a rua piloto de 6 casas, a vila, cenas | **U**: a rua; depois a vila |
| **F4. Fatia 1** | Socalcos, Porto e, por último, a capital | **U** por lugar; a fatia inteira no fim |
| **F5. Receita** | Este documento corrigido com o que a fatia ensinou. Depois, distrito por distrito | **U** por distrito |

**A fatia 1 está pronta** quando o usuário anda do Porto aos Socalcos sem passar 150 blocos sem algo que chame, sem
ver casa repetida e com cada distrito reconhecível numa foto sem legenda.

## 9. Trabalho em paralelo

### 9.1 Papéis

| Papel | Faz | Não faz |
|---|---|---|
| **Coordenador** (1) | Lê os portões, escreve as tarefas, junta, roda o jogo, faz commit no `main` | Não julga o próprio trabalho |
| **Autor** (vários) | Um distrito, um lugar ou uma ferramenta | Não toca fora da sua pasta |
| **Crítico** (1 por entrega, sempre novo) | Vê só fotos, ficha e referências | Não lê a justificativa do autor nem conserta |

### 9.2 O que pode ser paralelo

- **Pode:** ferramentas independentes da F0; versões da F1; fichas e peles de distritos; casas de uma rua depois do
  censo e das casas-modelo; cenas.
- **Não pode:** relevo grosso junto com qualquer lugar (o chão muda embaixo da casa); duas pessoas em `formas.yaml`
  (os itens se aplicam em ordem); duas instâncias do jogo no mesmo save.
- **Trava do chão:** aprovada a F1, o relevo grosso congela. Mudança depois passa pelo coordenador, que lista as obras
  afetadas.

### 9.3 Regras de isolamento

- Cada autor trabalha numa cópia própria (worktree sem ramo, para respeitar o `CLAUDE.md`) e entrega um patch. Só o
  coordenador grava no `main`.
- `worldgen/out/` guarda um chão só, o da última montagem. Cada cópia tem o seu, e ninguém lê o do outro.
- `marcas.json` e `formas.yaml` são arquivos únicos. Antes da F2, separar por distrito; até lá, só o coordenador edita.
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

1. O autor faz e olha a prévia rápida.
2. Checagens automáticas: `mesa validar`, `relevo agua`, inspetor, repetição.
3. Fotos do jogo nos pontos fixos.
4. O crítico **compara duas imagens** (nova e anterior, ou nova e referência) e diz qual é melhor e por quê. Nota de 0 a
   10 não vale: modelo dá nota alta para si mesmo.
5. No máximo 3 voltas. Sem convencer, sobe para o usuário com o problema dito, em vez de mais uma volta.
6. O usuário recebe uma folha, não uma lista de arquivos.

## 10. Em aberto

- [ ] Aprovar a regra de arte (seção 2) e as leis dos distritos (2.1).
- [ ] Aprovar a moldura do mundo (seção 3).
- [ ] Capital: quantas casas têm interior.
- [ ] Distant Horizons ou silhuetas nossas (decidir com o teste da fatia 1).
