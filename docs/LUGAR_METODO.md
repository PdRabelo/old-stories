# Do conceito ao lugar: o método

> 2026-12-31. Nasceu da primeira caminhada do usuário no Vau, que achou dez defeitos que nenhuma ferramenta tinha acusado.
> Serve para uma passagem, um ponto de interesse, uma ilha, uma praça. Para casas e lotes, o ofício é o do [`/lote`](../.claude/skills/lote/SKILL.md).
> Para a ordem do mundo inteiro, manda o [`MUNDO_METODO.md`](MUNDO_METODO.md). O fluxo pronto para um agente está na skill `/lugar`.

## 1. A tese, e até onde ela vai

Boa parte do que faz um lugar funcionar é conta: quanto uma coisa ocupa do que se vê, a que distância, de quanto em quanto tempo
aparece algo novo, quanta água separa duas margens. Conta se faz antes de construir e custa segundos.

O que a conta provou no Vau: o varal de pertences, que o usuário chamou de "apagado", ocupava **0,23%** do campo de visão de quem
atravessa. O cais, 0,09%. Os números viram o que o usuário viu, na mesma ordem. Depois da mudança de lugar e de tamanho, na
mesma conta: 4,80% e 0,37%.

O que a conta **não** provou: que ficou bonito. Nenhum número acusou que o galho florido parecia outra árvore, que o cais era "extremamente
básico" ou que o barco não tinha detalhe. Isso é forma, e forma se decide olhando. Por isso o método tem as duas coisas, nesta ordem:
**conta para decidir onde e quanto; lei para não quebrar; olho para decidir se presta.**

## 2. A volta

| # | Passo | Comando | Custo |
|---|---|---|---|
| 1 | **Conceito**: a ficha de pontos, do mais ao menos importante, cada um com o que o jogador **faz** ali | `avaliacoes/<vitrine>/pontos/<lugar>.yaml` | – |
| 2 | **Planta**: distâncias, água, fundura, o que encosta em quê | `mesa planta <lugar>` | 2 s |
| 3 | **Onde pôr**: o ponto em que uma coisa daquele tamanho seria mais vista | `mesa pontos <lugar> --onde <largura> <altura>` | 15 s |
| 4 | **Cena** na bancada, com chão e água de teste: inspetor, leis e fotos numa folha | `mesa cenas ver <versão>` | 15 s |
| 5 | **Montagem** do mundo | `mesa terreno --sem-imagens --sem-regiao` | 45 s |
| 6 | **Conferir** tudo de uma vez: leis, pontos, planta e as fotos | `mesa conferir <lugar> --fotos` | 40 s |
| 7 | **Densidade** de cada caminho, contra o trecho que o usuário aprovou | `mesa densidade <lugar>` | 5 s |
| 8 | **Passeio**: uma foto a cada 11 blocos, em pé, olhando para onde se anda | `mesa passeio <lugar> --cada 11` | 1 a 3 min |
| 9 | **Críticos cegos**, dois, com as fotos embaralhadas. Não é opcional (seção 6.1) | um agente novo por crítico | ~5 min |
| 10 | **Jogo** | `mesa construir` (recusa se houver infração), `mesa avaliar <lugar> --motor --exigir` | ~2 min, 40 s |

Erre no passo barato. As versões de uma cena rodam em paralelo (uma por processo); a montagem, uma por vez.

## 3. O conceito vira ficha

```yaml
percurso:                                   # por onde se anda, na ordem de quem chega
  - {id: chegada, linha: ia0003}
  - {id: ilha, linha: [[978, 1977], [1011, 1982]]}
pontos:                                     # do que mais importa para o que menos importa
  - id: arvore_dos_achados
    papel: marco                            # marco: se vê de longe · destino: se vai até ele · achado: se descobre de perto
    camadas: [arvore:salgueiro_dos_achados]
    ilhado: {de: [962, 1990], para: [1024, 1980], agua: [20, 60]}
    faz: atravessa a água e procura, entre os pertences pendurados, o que é de alguém
```

- **Sem `faz`, o ponto não entra.** A ficha recusa. Se não há o que fazer ali, é enfeite de outro ponto ou não existe.
- **Se a ficha diz ilha, a água tem de separar.** `ilhado` mede a menor travessia e acusa se dá para chegar a pé ou aos saltos.
- **Se a ficha diz passagem, ela tem de poupar caminho.** `encurta` compara o tempo com e sem ela.
- **Distância não é vazio.** O que separa duas coisas também é cena: no Vau, um arco no meio da água, um naufrágio debaixo dele, um sino afundado.
- **Muitos pontos perto é um padrão aprovado** pelo usuário ("esse é um padrão que quero manter"). O que ele cobra é o motivo de cada um.

## 4. As contas

De onde vem cada número: **[jogo]** é regra do Minecraft; **[percepção]** é de estudo de visão e urbanismo; **[palpite]** é nosso e espera calibração.

| Conta | Fórmula | Limite | O que pega |
|---|---|---|---|
| Evidência | parte do campo de visão, com o que tapa, na média dos passos dados fora do ponto, ida e volta | a ordem medida segue a da ficha **[palpite: folga de 15%]**; destino ≥ 0,15% **[palpite]** | o importante que ninguém vê |
| Escala | graus = atan(altura ÷ distância) | 45° detalhe, 27° o objeto, 18° o objeto e o entorno **[percepção, Maertens]** | pequeno ou longe demais |
| Tamanho mínimo | para um destino ser lido de `d` blocos, altura ≥ `d ÷ 3` (18°) | | a conta feita **antes** de desenhar |
| Detalhe que sobrevive | um bloco a `d` blocos ocupa ~`770 ÷ d` pixels (1080p, campo de 70°) | abaixo de ~12 px (`d` > 64) o bloco some: ali só conta massa e cor | detalhe gasto onde não se vê |
| Ritmo | o maior tempo a pé sem nada novo e fora de qualquer ponto, a 4,3 blocos/s **[jogo]** | 20 s **[palpite]** | trecho mudo |
| Travessia | menos colunas de água de margem a margem; salto de até 4 blocos **[jogo]** | o que a ficha pedir | a ilha a que se chega pulando |
| Densidade | a cada 4 blocos andados, parte dos quadrados de 4 × 4 num raio de 14 que tem assunto na altura dos olhos, e quantos assuntos diferentes, contra a média da `regua` da ficha | `VAZIO`: mais de dois passos seguidos abaixo da metade **[uma calibração: o centro da ilha do Vau]** | o trecho em que a cena boa acaba e sobra gramado |
| Atalho | tempo sem ela ÷ tempo com ela | ≥ 1,3 **[palpite]** | cais e ponte que não servem para nada |
| Variedade de material | entropia dos blocos à vista, em bits (`detalhe.py`) | ≥ 3,0 **[onze obras aprovadas contra um cais reprovado]** | a coisa feita às pressas. Não é meta: mais materiais não é melhor |
| Remendo | pares de blocos que o olho separa, no meio de uma face lisa, por 100 faces (`paleta.py`) | ≤ 8 **[casas aprovadas: 6 a 8; ruína passa]** | bloco escolhido pelo nome e não pela cor |

O Vau que o usuário caminhou dava 4,8 encontros por minuto, e ele elogiou a densidade. É a única calibração do ritmo. Cada lugar novo que ele julgar bom ou ruim acrescenta uma linha aqui, e é isso que transforma palpite em fórmula.

**A revelação também é conta.** Na trilha que chega ao Vau, a árvore ocupa 4% da vista antes da crista, 25% quando o remanso abre e mais de 30%
na descida, tudo em uns 15 blocos. É a curva de uma boa chegada: pouco, e de repente muito. Um lugar só não faz fórmula; anote a curva do próximo.

**Meça de onde o jogador está.** Câmera no ar aprova uma vista que ninguém tem. Quando o relevo muda, a câmera da ficha fica para trás: aconteceu
aqui, e `mesa avaliar` agora avisa se ela não está a 1,62 do chão.

**Limites da conta.** Ela trata tudo como cubo, não sabe de cor, contraste, luz nem movimento, e anda pela linha que você desenhou. Dois
pontos com a mesma evidência podem ser um belo e um feio. Se o número pede uma coisa e a imagem pede outra, vale a imagem, e a diferença
vira anotação aqui.

## 5. As leis

`mesa leis` percorre o mundo montado, com tudo de todos os autores já colado. É o que separa "a minha cena está certa" de "o lugar está certo".
`mesa construir` não exporta com infração.

| Lei | Diz | Pega |
|---|---|---|
| posse | duas coisas não ficam com a mesma célula | raiz atravessando folha, folha comendo folha, vaso dentro da pedra |
| inteireza | o que tem partes está inteiro; o bloco existe no jogo; nada abre bolsa de ar dentro d'água | pétala sozinha, meia porta, telhado com fresta, escada seca no rio |
| apoio | tudo encosta, pela forma de verdade da peça, em algo que chega ao chão ou boia | vaso voando, lanterna solta, cogumelo sem tronco |
| vão | o piso em que se anda não tem buraco | buraco no cais, vala entre parede e barranco |

Quando a exceção é de propósito, ela é escrita na ficha da coisa: `aceita: {vao: "ruína: o piso partido é parte do lugar"}`. A causa tem de ter
sido olhada. **Checagem que só avisa não é lida**: ou trava, ou alguém aceita por escrito.

## 6. A cena com rigor de casa

O cais, o barco e o varal que o usuário reprovou eram pilhas de blocos sem função nem projeto. Agora toda cena passa pelo que uma casa passa:

1. **Quem usa e o quê faz ali**, no cabeçalho do arquivo. Se alguém trabalha, `o.posto(...)`; por onde se chega, `o.chegada(...)`.
2. **Silhueta por curva, não por caixa.** Casco sai de [`casco.py`](../worldgen/mesa/obra/casco.py) (planta, caverna, quilha, borda); telhado, de `telhado.py`
   (corpos de caixa e cone) ou de `forma.py` (planta que curva, cumeeira que cede, bico torto: [`MESA_OBRA.md`](MESA_OBRA.md)); galho, de `gigantes.py`. Uma forma boa no gerador serve ao bote, à balsa e ao naufrágio.
3. **O material conta a história**: réguas de 3 a 5 blocos por ruído, madeira escura perto da água, remendo onde quebrou.
4. **Duas versões de verdade**, vistas lado a lado na folha.
5. **`VISTAS` na altura de quem chega**, de dia e à noite, mais uma de cima e uma de lado.
6. **Na água:** `agua_de_teste` na bancada; escada, laje e cerca molham sozinhas na montagem (`encaixe.molhar`); o porão do barco fica seco com ar da obra.
   Encostou em barranco, termine com `encaixe.rejunte(o)`.

### 6.1 O crítico cego faz parte da volta

Quem construiu não enxerga mais o que fez. No Vau, o autor julgou sozinho e deu por pronto; o usuário perguntou se os críticos tinham sido usados, e não tinham. As
mesmas fotos, entregues depois a dois leitores novos, deram 5,5 de composição e uma lista que nenhuma conta tinha: o salgueiro de folha cheia que virava um **cubo
verde** na frente das casas, a terra crua em cada degrau do morro, a alavanca que ninguém entendia, o tapete branco no chão, a parede nua na altura do olho.

- **O que recebe.** Só as fotos do `mesa passeio`, que o comando copia embaralhadas para uma pasta de nome neutro. Nada do projeto, da conversa nem da intenção.
- **O que responde.** Nota de composição e de densidade; o que cada cena parece ser; as cinco piores fotos com posição na tela; o que consertaria primeiro.
- **Dois por volta**, na mesma mensagem, sem um saber do outro. O que os dois apontam é defeito. O que só um aponta se olha.
- **Cena que ninguém decifra se refaz.** Não se explica com placa. O sino novo do Vau, deitado, parecia um forno, e de boca no chão, uma caldeira; pendurado, todo mundo diz que é um sino. A coisa se reconhece na posição em que se usa.
- **Consertou, roda de novo**, com críticos novos.
- **Quando parar.** Sete rodadas no Vau: a composição foi de 5,5 a 7,5 e a história de 7 a 8, e dali cada rodada só trocou de exemplo. A nota parada com a queixa também
  parada quer dizer que o defeito é do **sistema** (chão, casca, luz), não da cena: conserta-se na ferramenta, uma vez. Queixa nova em cena velha é gosto de quem olha.

### 6.2 O que a densidade do centro ensinou

- **Assunto não é enfeite.** O que encheu o Vau foram dezessete cenas pequenas, cada uma com quem a fez e o que sobrou dela. Capim a mais não conta como assunto.
- **Uma cena fraca vale por onde está.** A mesma coisa a 25 blocos da trilha não existe; encostada nela, muda o trecho.
- **O caminho é desenho.** Leito plano da largura da trilha (`folga`, `janela` na marca da estrada), miolo de um barro só (`miolo`), meio bloco na subida (`degrau`) e a quina do
  morro vestida (`quebras`), tudo no `chao.yaml`. Era metade da sensação de "terreno gerado".
- **Caminho que molha não é caminho.** Do mercado à rua faltavam quatro blocos de água, e da praia à primeira folha, nove; ninguém tinha notado, nem os críticos. A
  densidade agora acusa `NADO`. O conserto também é cena: folhas de pisar de um lado, e do outro uma passadeira em que cada um amarrou um pedaço.
- **Mistura de chão é escala, não sorteio.** Com `ordem: true` a lista vai do capim à pedra e cada mancha só encosta na vizinha de lista; `manso` faz o mesmo na face do
  barranco. Sorteado bloco a bloco, dois críticos leram "xadrez" e "colcha de retalhos" em três rodadas seguidas.
- **Chão pisado gasta do meio para a beira.** `natureza.chao` ordena a lista pela distância da beira, com ruído largo para entortar: barro limpo no miolo, mato na borda, e cada
  bloco na sua proporção. Terra com raiz não entra em trilha: de perto o salpico rosado dela é o próprio retalho.
- **Folha gigante não é piso liso.** Verde frio de um tom, nervura reta e mureta em volta de tudo que se punha nela: dois críticos leram "campo de minigolfe", e era um terço do
  quadro em oito vistas. Hoje o tampo é oliva, um bloco em cada três tem marca do tempo (ocre, orvalho, furo de bicho, folhinha caída), a nervura serpenteia, e a beirada só
  sobe **contra a água** (`gigantes.emendar`): em canteiro e estrado o tampo encosta.
- **Toldo tem listra.** Pano todo branco, em meio bloco, lê como laje de concreto em qualquer forma. Duas cores descendo na água do toldo, e uma cor por banca, e ninguém hesita.
- **A obra também abre degrau.** As `quebras` vestem o morro natural; o aterro do `rejunte` nascia de grama com o lado de terra. Agora ele se veste de musgo onde a pele do lugar
  tem musgo (`encaixe.vestir_quinas`). E na lista com `ordem` não se deixa "só um pouco" de terra: o pouco se junta numa mancha só, e caiu na porta da taverna.
- **Fechar buraco não fecha porta.** O `rejunte` tampa o vão entre parede e barranco, e para no vão que tem parede dos dois lados: ali o fundo é soleira.
- **A trilha sobe de meio em meio bloco, na largura toda.** O que sobra em pé aparece como `TROPEÇO` na densidade.
- **Luz de bloco no máximo vira lâmpada no shader.** A nervura da folha com luz 15 estourava de dia como risco de quadra; com 6 ela só não apaga de noite.
- **O lado do bloco de grama é terra.** Encosta de grama, degrau a degrau, lê como arquibancada marrom. Na quina vai musgo (`quebras: topo`), e onde o morro cai de dois em
  dois, a `saia` cobre o que sobra de terra embaixo. Paredão liso pede `hera`, que cai da crista em cortinas.
- **A vegetação tem um dono só.** O bioma ainda sorteava `patch_grass_plain` por cima do chão da Mesa: capim na trilha e na frente das cenas, e só no jogo, porque o Olho não
  o via. Bioma de distrito fica com `vegetation: []`, e a relva inteira sai do `chao.yaml`.
- **Foto de cena pede sol do lado certo.** O sol da manhã vem do leste; quem olha para leste ganha `hora: tarde` na câmera. Contra o sol, raiz e casco viram borrão.
- **Pano tem meio bloco de espessura e uma queda só.** Plano ou estufado, o toldo branco leu duas vezes como laje de concreto. Galho morto é comprido, caído e para um lado;
  curto e em roda, o pinheiro lia como totem.
- **Terreiro na encosta pede talude.** `natureza.aterro` enche até o nível e desce em volta sem passar de um bloco por passo; muro de terra é erro.
- **A peça se lê em um segundo, ou se refaz.** Quem constrói sabe o que é; o crítico só vê o bloco. O que falhou e o que resolveu: sino deitado lia forno (pendurado, com boca larga
  e badalo, lê sino); favo em placa lia parede (lâminas verticais que pendem); canoa em cima de tora lia disco (um bordo no barranco, o outro no cavalete fino); caldeirão sobre a
  chama lia bloco no ar (`natureza.panela`: dois paus, travessa e corrente); costela nua sobre as mesas lia obra parada (a vela amarrada entre elas); tronco de uma madeira só lia
  caixa (`natureza.tronco(veio=)`, hera em fios); corte da folha gigante visto entre tábuas lia caixote preto (a tábua começa na ponta do corte).
- **Cena de ofício tem bancada, ferramenta e sobra.** Só o objeto principal no gramado lê como estátua: falta onde se trabalha, com quê, e o que caiu no chão.
- **O que não foi construído** (tronco caído, pedra, raiz, clareira, poço) sai de [`natureza.py`](../worldgen/mesa/obra/natureza.py), para não ganhar cara de caixa.

## 7. Os defeitos que o usuário achou, e o que hoje os pega

| O que o usuário viu | Causa | Onde foi consertado | O que pega na próxima |
|---|---|---|---|
| Cipó não encosta na planta | corda de um bloco não descia até o vaso | `ligar_colunas` | apoio pela forma |
| Folha com textura rosa | o Iris descarta textura terminada em `_n` ou `_s` | nome da textura na forja | `art/forge/recursos.py`, no install |
| Raiz e folha no mesmo bloco | cada gerador plantava sem saber do outro | solucionador de lugar das folhas; raiz desce ao leito | posse |
| Folha contra folha | idem | idem | posse |
| Vaso e altar voando | apoio julgado por "há bloco embaixo" | altar sobre jangada | apoio |
| Pétala sozinha | edição à mão recolhida pela metade | edição apagada | inteireza |
| Buraco no cais | degrau tirado, piso esquecido | cais virou casa do barco | vão |
| Barco e cais feios | cena sem função nem projeto | três cenas novas | seção 6 e o olho; a variedade de material dá a pista |
| Cais sem motivo, ilha colada | ninguém media a travessia | lago refeito, 21 blocos no ponto mais curto, ~30 desde a casa do barco | travessia |
| Varal apagado | posição escolhida no olho | barco dos achados no meio da passagem | evidência |

Da vistoria de 2027-01-02 (26 fotos, com o Vau já "pronto"):

| O que o usuário viu | Causa | Onde foi consertado | O que pega na próxima |
|---|---|---|---|
| Varal sem um poste | a obra vizinha apagou o poste | a cena | `ponta`: fio estendido acaba em alguma coisa dos dois lados |
| Plantação que termina num barranquinho de terra | canteiro cortado a prumo | talude na horta | `barranco`: terra posta em pé, nua, ou cubo solto |
| Rede de um bloco na parede | largura um lê como fio | rede de duas ou mais | `rede` |
| Moldura de porta sem casa | enfeite que só o autor entendia | tirada | `moldura`: dá-se a volta nela em dez passos |
| Portas que abrem ao contrário | as duas folhas com a mesma dobradiça | `acabar` vira a folha sozinho | `par` |
| Fogueira à vista na chaminé | fogueira é o único bloco do jogo que solta fumaça | dois blocos da forja, `chimney_pot` e `smoke_vent` | `fogo`: fogueira em cima de parede ou com o lado à mostra |
| Cerca na varanda que não fecha a quina | pontas em diagonal | módulo da varanda | `cerca` (só a diagonal; cerca solta de propósito passa) |
| Varetas que não se encaixam | vara sobre vara, cada uma com três pontas | `emenda` no gerador | `emenda`: pé embaixo, ponta em cima, meio no meio |
| Escada do píer esburacada | o caminho do chão passou por baixo da obra | a cena | `vao`, agora também em degrau sobre água |
| Vão entre a folha gigante e a tábua | a folha só encostava em outra folha | `pad.py` na forja | foto de perto; o recorte da folha não tem lei |
| Clique no barco trocou as peças | atalho de criativo no bloco de vários desenhos | atalho tirado do Java | nenhuma: o desenho agora só muda com o Bastão de Depuração |
| Estrada escura | flor luminosa a passo fixo | `terreno/luzes.py` | `BREU` em `mesa densidade` |
| Cachoeira chapada | cada nível era um tanque de fontes | `obra/cascata.py`, `terreno/queda.py` | `CORTINA` |
| Rio sem nada no fundo | só uma cena tinha fundo | `terreno/fundo.py` | `FUNDO` |
| Mata de uma árvore só | um gerador de copa para tudo | `terreno/tortas.py` e os pesos do bosque | `IGUAL` |

Os críticos cegos da mesma rodada acharam mais quatro, que a foto mostra e a conta não pegava:

| O que o crítico viu | Causa | Onde foi consertado | O que pega na próxima |
|---|---|---|---|
| Grama verde no fundo do rio | a cena alarga a água em cima do gramado | a montagem troca sozinha (`encaixe.molhar`) | nada a pegar: não sai mais |
| Tronco tombado com a ponta no ar | o molde é rígido e a raiz ficou na beira do barranco | `arvores.no_ar` vira o molde para onde ele assenta | o plantio recusa o ponto em que nenhum giro serve |
| Favo de mel que lia como barra amarela | três versões coladas na parede (barra, disco, meia-lua), e a parede sempre virava "textura errada" | um ninho **solto** da parede, gota em gomos pendurada no beiço da rocha, com o bloco `wild_comb` e a fenda acesa | se críticos diferentes acham a mesma coisa duas voltas seguidas, muda a **forma**, não a cor nem o bloco |
| A queda de cima escondida de quem chega pelo norte | a cena foi desenhada de uma vista só | o riacho cai para o lado da trilha | rascunho de **todas** as chegadas (`VISTAS`), nunca de uma |

Na rua do Vau (2027-01-01) as leis acharam, antes de qualquer caminhada, um barco do mercado atravessado na popa do outro, 15 vãos de um bloco entre palha, raiz e cais, e a
folha da praça que tinha sumido. Três coisas mudaram por causa disso:

- **A folha se recorta em volta da obra.** Folha com `fixa: true` fica onde a ficha manda, e a célula em que a obra põe estrado ou poste sai dela, com beirada nova
  (`arvores.aparar_folhas`). Folha sem `fixa` continua procurando água livre, e pode sumir: leia as notas do `construir`.
- **`mesa avaliar` visita cada morador a pé** (`moradores: true` num caminho de `avaliacoes/<vitrine>/<lugar>.yaml`): abre porta, sobe degrau e volta. Os lugares saem dos postos do último `construir`, então casa
  nova entra sozinha.
- **Folha gigante é fina.** O tampo fica a um dedo acima da água: o estrado ao lado dela vai no nível da água, e a mercadoria, um acima.

No caminho as leis e os testes acharam mais do que ele listou: escadas que secavam ao entrar no mundo (o resolvedor de formas apagava a água de
**toda** escada e cerca), a tora redonda que não segurava água em nenhum píer, sete famílias de telhado sem bloco inteiro e cipós soltos em
todas as variantes do salgueiro antigo.

## 8. Quando aparecer um defeito novo

É o que impede tanto a repetição quanto a regra feita para um caso só:

1. **Reproduza** num teste pequeno. Sem isso não se sabe se consertou.
2. **Conserte onde nasce**: no gerador ou no ofício, não no lugar em que apareceu.
3. **Pergunte de que classe ele é.** "Este vaso voa" é um caso; "nada fica sem apoio" é uma lei. Só a classe vira checagem.
4. **Rode contra o que já foi aprovado** (`mesa --vitrine ensaio leis`, com 12 construções). Se acusar o que o usuário aprovou, ou a regra está errada ou há
   um defeito que ninguém tinha visto. Olhe antes de decidir qual.
5. **Trave ou apague.** Regra que dá alarme falso ensina a ignorar todas. Na vistoria de 2027-01-02, a primeira versão das leis novas acusou 1.800 blocos; quase todos
   eram a lei que não conhecia o rego, o nicho na rocha e a copa que encosta na copa. Sobraram 2, e os 2 eram defeito. Cada ressalva tem um teste com o caso bom e o ruim.

## 9. Para onde vai o tempo

`mesa tempo [sessão]` lê o registro da sessão e reparte o relógio entre o agente (pensar, escrever) e cada ferramenta, sem contar a espera pelo
usuário. Antes de otimizar, rode-o; palpite sobre gargalo costuma errar.

**O que ele mostrou em 2026-12-31**, em quatro horas de trabalho no Vau: 39% agente (21% pensando, 15% escrevendo comandos e código, 3% resumindo a
conversa) e **61% ferramenta**. O maior gasto isolado eram os testes (24%), depois as fotos do Olho (10%) e a montagem do terreno (7%). Numa sessão
só de casas, a ferramenta chegou a 76%.

| | Antes | Depois | O que mudou |
|---|---|---|---|
| Suíte de testes inteira | 8 a 10 min | 2 min | `mesa testar`: processos lado a lado, continente guardado pelo hash do código |
| `mesa construir` da campina | ~11 min | 2 min 6 s | a soma das linhas de baixo |
| `mesa terreno` | 3 min 20 s | 45 s | ruído sorteia os gradientes da grade uma vez só; lago só cava dentro da própria caixa; a água de uma coluna não refaz o mapa |
| Olho de região | 4 min 30 s | 34 s | o pintor de sprites compilado; imagens gravadas em paralelo |
| Uma foto do Olho | 15 s | 0,8 s | o rasterizador compilado |
| `mesa obra` (folha de uma casa) | 94 s | 5 a 18 s | o mesmo rasterizador |
| Continente do `osw` | 157 s | 58 s | A* e escoamento compilados; o template vira NBT pelo numpy |

O resultado é o mesmo: 2.294 arquivos do pacote idênticos byte a byte, a montagem igual bloco a bloco, os mesmos testes.

**A regra que ficou.** Nessa ordem: medir com `cProfile`; mudar a **conta** (quase todo o ganho veio de não refazer o que já se sabia); só então
compilar o laço que sobrou com Numba ([`mesa/compilado.py`](../worldgen/mesa/compilado.py), [`osw/core/compilado.py`](../worldgen/osw/core/compilado.py):
cinco laços, umas 250 linhas). Portar para outra linguagem foi avaliado e descartado: o que resta está espalhado em Python miúdo, sem um laço
que valha a reescrita, e custaria manter as regras em dois lugares. Toda otimização prova que a saída não mudou antes de entrar.

**O que ele mostrou em 2027-01-01**, na rodada das dezessete cenas: 5 h 49 min, 33% agente (pensar 59 min, escrever 45, resumir 10) e **67% ferramenta**. Só o
`mesa construir` levou 82 min: 35 voltas de 2 min 21 s, quase sempre para ver uma cena mudada. Depois vêm os scripts soltos de conferir (51 min), os subagentes (24),
os testes (19), a folha de lote (10) e as fotos do jogo (10). Duas mudanças atacam isso:

| | Antes | Depois | O que mudou |
|---|---|---|---|
| `mesa construir` com uma cena mudada | 2 min 21 s | 48 s com `--sem-regiao` | obra e relevo que não mudaram saem guardados (`obra/guardada.py`, `terreno/guarda.py`); a chave é o código que cada um usa mais o chão embaixo |
| o mesmo, depois de mexer no motor das obras | 2 min 21 s | 3 a 4 min | tudo se refaz, e agora há fundo, luzes e leis a mais. Junte as mudanças de motor numa volta só |

**Um laço por bloco não lê propriedade que refaz conta.** `c.molhado` compara o mapa inteiro a cada leitura; dentro do laço da trepadeira, levou a montagem de 49 s para
607. Guarde em variável antes do laço. Montagem que passou do dobro do tempo de costume tem uma causa: procure na hora, pelos tempos que ela imprime.

O que sobra de demorado é o agente, e o que o encurta é errar no passo barato: a conta antes da cena, a cena antes da montagem.

## 10. O que ainda falta

- **Calibrar os palpites** com o julgamento do usuário em mais lugares. Um lugar só não prova fórmula.
- **Feiura quase não tem medida.** Quatro contas de detalhe foram testadas contra as onze obras aprovadas e o cais reprovado. A variedade de
  material separou (3,0 bits ou mais contra 2,5). As outras não: o santuário afundado, a obra mais elogiada, tem 19% de peças que não são cubo,
  quase o mesmo que o cais (17%); recorte da silhueta e faces expostas também se misturam. Com um só exemplo ruim, é pista, não lei: aparece
  em `mesa cenas ver` e não trava nada. O resto do julgamento é a folha de fotos e o crítico independente do [`MESA_CICLO.md`](MESA_CICLO.md).
- **A forma já tem uma conta, para o conjunto.** Duas leituras separam o "certinho": quanto do telhado olha exatamente para norte, sul, leste ou
  oeste, e quanto do contorno corre reto por cinco blocos ou mais. As 111 casas de vila do Minecraft têm mediana de 100% e 65%; as casas aprovadas de
  caixa, de 61% a 82% e de 22% a 67%; os três estudos de forma, de 32% a 50% e de 10% a 33%; o santuário afundado, a mais elogiada, 26% e 7%. Uma casa
  de caixa não é defeito, então ela não trava nada sozinha: quem avisa é `mesa repeticao`, quando um lugar tem quatro casas ou mais e **nenhuma** sai da
  caixa. O corte (55%) é palpite entre os dois grupos.
- **Uma conta que parecia boa e era engano:** a direção das bordas na vista isométrica separava o Wynncraft (27%) de nós (65%). Era o gramado quadrado da
  nossa bancada. Sem ele deu 27%, 25% e 36% (Minecraft). Antes de acreditar num número, tire da imagem o que não é a obra.
- **A cor já tem uma conta, a luz não.** `mesa paleta --obra <id>` diz onde a troca de bloco desenha a forma e onde é remendo ([`MESA_OBRA.md`](MESA_OBRA.md),
  "Cor e textura"). Sol, sombra e shader só a foto mostra, e foi ela que achou o que a conta tinha dado como pouco.

## 11. Água

"Você não faz a menor ideia de como trabalhar com água" (2027-01-02). Cada nível era um tanque de fontes: a água não corria, a queda era uma folha reta e a pedra em volta estava
seca. O que se mediu no mapa do Wynncraft e em cachoeira de verdade, e que hoje está no código:

- **A queda é estreita.** De 3 a 6 de largura para 20 a 60 de altura. Passou de um terço da altura, lê como cortina. A nossa tinha 40 de largura por 10 de altura.
- **O rio largo cai em braços**, com costela de rocha entre eles, cada um de uma altura e de uma largura, o maior fora do meio (`queda.lances`). O desenho da boca é medido antes de valer: todo braço tem de ter por onde cair (`queda._sai`); braço represado na beira é desenhado de novo, até oito vezes, e no fim a boca cai inteira.
- **A queda alta quebra em prateleira**, e cada lance sai um pouco para o lado do de cima (`cascata.prateleiras`).
- **No pé há poço**, três vezes mais largo que a queda, e a água sai dele por uma boca só.
- **Nada parado por mais de sete blocos.** O que faz a água do jogo andar são os níveis 1 a 7: fonte só na cabeceira e no poço, e `correr_e_fechar` roda a água e tapa com pedra o que vazou.
- **O poço fica à vista.** A água um bloco abaixo da trilha some atrás da beira para quem chega andando: o poço da fonte está na altura da grama.
- **Queda que é marco acende** (`cascata.acender`): luz na pedra de trás, só onde a água cobre. Uma por vista; luz em toda queda não aponta para nada.
- **A pedra molhada é verde**, e há véu, espuma e bruma (`cascata.vestir`; blocos `waterfall_veil`, `river_foam`, `fall_mist`).

**Fundo.** A conta é uma janela de 9 por 9 com três ou mais de fundura: quantas colunas têm no leito alguma coisa que não é alga, e de quantos tipos. Em volta do barco elogiado,
25% e 6 tipos. No resto do rio, 0%, e 81% das janelas vazias. Hoje, 16%, 4 tipos e 15% vazias. `FUNDO` avisa quando quase metade das janelas não tem nada: a clareira
entre os canteiros é de propósito, e fundo cheio por igual é o mesmo erro do outro lado.

## 12. O relevo de fantasia

O relevo da Mesa é uma altura por coluna, e com ele só sai morro. Arco, arcada, gruta e pedra que avança pedem um corpo no espaço: [`formacao.py`](../worldgen/mesa/obra/formacao.py).

1. **Forma grande primeiro**: três ou quatro corpos que se leem a 150 blocos. O ruído vem depois e é pequeno.
2. **Vazio é forma.** O que faz fantasia é o buraco por onde se vê o outro lado: um vão de dez blocos ou mais por formação.
3. **Altura desigual**: a maior passa da segunda em um terço, e nunca no meio.
4. **Duas cores e um acento**, da pedra do lugar (`pele_de`), com verde só onde a terra segura.
5. **A formação também é lugar.** O arco da estrada da capital tem um cais do Antigo Império pendurado: o rio já correu ali em cima. Sem isso é pedra bonita, e se passa reto.
6. **Encontro com o chão.** Pedra que pousa na grama lê como coisa largada. `rejunte`, depois `sem_terra_nua`.

**Árvore diferente** é o sal do bosque: um quinto ou um quarto das árvores (`tortas.py`: vento, palafita, candelabro, arco). `IGUAL` avisa quando sete de cada dez árvores em
volta têm a mesma silhueta; carvalho e carvalho jovem contam como uma. A mata do norte reprovada tinha 86%.

## 13. A noite

Passo fixo põe lanterna embaixo de janela acesa e deixa o resto no breu. `vegetacao/luzes.yaml` diz quantos blocos de escuro cada trecho aguenta, e a conta vê tudo o que já brilha
(casa, cena, planta) e completa só o que falta, nunca com a mesma peça duas vezes seguidas. A rua pede 7; a estrada da capital, 6; a trilha de quem volta sozinho, 12.
**Estrada que não está na lista fica escura de propósito**: nem toda estrada é iluminada, e a escuridão é o que dá valor à luz.

## 14. Repetição, e quando um bloco novo se justifica

**Repetir** se mede de onde o jogador está: dentro de 22 blocos, quantas vezes aparece o mesmo assunto e que parte ele é de tudo que se vê. Sete vezes **e** três em cada dez é
`REPETE`. As duas juntas, porque numa vila cheia sete lanternas são poucas. A matéria do lugar (capim, seixo, musgo) não conta: é para estar em toda parte.
Um elogio do usuário não vira carimbo: a ideia boa entra uma vez, e o que se repete é o princípio dela.

**Bloco novo** se forja quando uma destas é verdade:
- o que existe só consegue **fingir**, e o fingimento aparece de perto (a fogueira que era chaminé);
- a peça é o **centro** de uma cena, ou aparece em três lugares ou mais;
- ela precisa **fazer** alguma coisa: luz, fumaça, balanço, som, viver dentro d'água.

Nenhuma delas? Use o que há: `mesa blocos` mostra o que a forja já fez e nunca entrou em obra. Cor diferente de um bloco que existe não é bloco novo.
Justificou, **um subagente sonnet forja no meio da obra** (`Agent`, em primeiro plano, um por bloco, vários na mesma mensagem), com a ficha, para que serve e a cor medida dos vizinhos.
Quem pediu julga o resultado dentro da cena, ao lado dos outros blocos, e devolve quantas vezes precisar. Nesta rodada foram catorze, e a canoa partida voltou uma vez.

## 15. A primeira imagem

O ponto em que o jogador acorda vale mais do que qualquer outro: é a única vista que todo mundo tem, e ninguém escolhe para onde olhar. A rede da corrente teve dois lugares no mesmo
dia. No primeiro, a cena era boa e a vista não tinha fim: rio aberto, sol na cara, e os dois críticos perguntaram para onde se vai. No segundo, a mesma cena, 24 blocos a leste e
virada para o norte, tem a pedra furada com as quedas do outro lado da água. O que ficou:

1. **Escolha o lugar pelo que se vê dele**, e só depois desenhe a cena. Três planos: o que se toca (a rede), o que conta a história (a corda com os pertences), e o destino, de 30 a 60
   blocos, que ocupa um terço do quadro e tem movimento (água caindo).
2. **O primeiro plano emoldura, não tapa.** Os paus da corda ficam fora da pedra que está atrás, e os pertences dos lados. Com a corda a 20 graus acima do olho, os dois críticos disseram que
   ela cortava a montanha ao meio; a 30 graus, com o meio livre, ela é moldura.
3. **A lei do lugar aparece sem texto.** No Vau, as plantas da água são do tamanho de casas: há duas flores gigantes entre a rede e a pedra.
4. **Sol de lado.** Olhar para leste de manhã é olhar para o sol.
5. **De noite é outra cena**: uma luz em cada ponta do que conta a história, e a água acesa entre o jogador e o destino.
6. **A saída fica atrás ou ao lado, à vista quando ele se vira.** Ele olha primeiro, e anda depois.
