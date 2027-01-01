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
| 7 | **Jogo** | `mesa construir` (recusa se houver infração), `mesa avaliar <lugar> --motor --exigir` | ~2 min, 40 s |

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

## 7. Os dez defeitos, e o que hoje os pega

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
5. **Trave ou apague.** Regra que dá alarme falso ensina a ignorar todas.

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
