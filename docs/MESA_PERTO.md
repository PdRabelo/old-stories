# Projeto Mesa: a obra vista de perto

> O inspetor ([`MESA_INSPETOR.md`](MESA_INSPETOR.md)) pergunta se dá para andar. Aqui a pergunta é se o que se encontra andando está bem encaixado, tem
> conteúdo e conta alguma coisa. Código: `worldgen/mesa/obra/perto.py`, `arremate.py`, `mobilia.py`, `feicao.py`, `cais.py`, `worldgen/mesa/percorrer.py`,
> `blocos.py`. Testes: `worldgen/tests/test_perto.py`.

Nasceu em 2027-01-01. A Abadia da Gota era "linda por fora, perfeita", e de perto o usuário achou 16 defeitos que nenhuma regra via. O pedido: **"ela tem que
pegar todo esse tipo de falha para que eventualmente eu não tenha mais que revisar isso"**. E uma regra de mundo: **em Old Stories, toda construção conta uma
história; casca vazia não passa.**

## O caminho de uma obra

```
python -m mesa blocos                     # o catálogo do mod: papel, cor, em quantas obras entrou; --novos: o que ninguém usou
python -m mesa inspecionar <id>[:paleta]  # tudo, inclusive as regras daqui
python -m mesa percorrer <id>[:paleta]    # fotografa cada cômodo, escada e passarela na altura dos olhos, sem abrir o jogo
python -m mesa faltas                     # o que as obras pediram e o mod não tem: a lista do /forja-item
```

1. Construa. Mobílie por cantos (`mobilia`), vista as superfícies (`feicao`), faça o tabuado com `cais.passarela`.
2. Diga para que serve cada cômodo: `o.vida(nome, x, y, z, uso, quem=..., vestigio=..., prova=(x, y, z))`.
3. No fim do arquivo, `arrematar(o, guarda="dark_oak_fence")`: conserta sozinho o que tem um conserto só.
4. `inspecionar` limpo, depois `percorrer`, e **olhe as folhas**. A regra diz que há móvel; só o olho diz se o cômodo presta.

**Quem é cobrado.** Toda obra nova. As aprovadas antes disto (`estado: aprovada` ou `no_jogo` na ficha) só são contadas, até alguém mexer nelas e pôr
`perto: sim`. O mundo oficial (`mesa construir`), as cenas (`mesa cenas ver`) e o campo de teste (`quadra --instalar`) recusam obra com aviso.

## As regras

| Regra | A foto que a pediu | O que ela mede |
|---|---|---|
| `vidro` | vidraça em esquina impossível | os braços que a peça liga no jogo: sozinha, com um braço só, ou na quina sem fechar o vão |
| `espelho`, `buraco`, `beira` | buraco na escada | pisada alta sem nada embaixo; coluna sem chão ao lado de onde se anda, com queda de 2,5 ou mais |
| `quina` | (achada aqui) | dois mourões em diagonal deixam 0,75 de vão, e o jogador tem 0,6 |
| `apoio` | ponte que não conecta nos suportes | esteio que para antes do que devia segurar |
| `rasteiro` | vão entre o platô e a base | fresta comprida de meio a um bloco e meio, à vista de quem passa |
| `terra` | casa cheia de terra | chão do lugar dentro de um cômodo |
| `partido`, `sem_caminho` | encaixe da escada bugado, lugar inacessível | o passeio declarado em pedaços, ou aonde não se chega a pé |
| `crua` | entrada de cômodo feia | passagem de um por dois, dois ou mais de fundo, sem porta nem moldura |
| `nua` | ponte chata e sem graça | 15 tábuas seguidas sem poste, corda ou lampião a 3 blocos |
| `lampada` | (foto com shaders) | cubo de luz solto no ar ou na água. Luz que não se quer ver é o bloco `light` |
| `vazio` | cômodos vazios, salão enorme sem conteúdo | peças por 10 blocos de chão, tipos de peça e o maior quadrado sem nada |
| `sem_dono`, `falta_*`, `sem_prova`, `muda` | casca vazia | cômodo sem `o.vida`; uso sem os móveis dele; história sem quem nem vestígio na obra |
| `parede`, `piso`, `teto`, `monotono` | corredor totalmente liso | o maior retângulo de uma textura só ao alcance de quem passa; 150 blocos seguidos de chão com a mesma cara |
| `muro` | (poço da escada da torre) | 60 blocos seguidos de uma textura só, virando as quinas, sem peça nem janela a dois blocos, com 4 ou mais de altura em média |
| `breu` | nave escura, salão | um quarto da parede alta e do teto de um cômodo com luz abaixo de 4. O piso claro nunca acusou isto |
| `apagado` | (foto com shaders) | telha e beiral a menos de 10 de cor: de longe o telhado vira uma massa |
| `porta`, `porta_partida` | porta simples em construção grandiosa | porta de gente em fachada de 16 ou mais sem moldura; duas folhas separadas por um esteio |
| `improviso` | escada usada como banco | escada, laje ou tábua fazendo papel de móvel |
| `trocar`, `sem_mod` | "usem os blocos do mod" | bloco do jogo onde o mod tem o dele; obra com cômodo e menos de 6 tipos da forja |
| `vista` (na quadra) | (foto preta) | câmera de `VISTAS` dentro da parede ou de cara para ela |

**Cômodo não depende de declaração.** É todo piso coberto com parede em sete das oito direções, a até 24 blocos, separado do vizinho pelo estreitamento da
passagem. Por isso a obra não escapa esquecendo de declarar.

**De onde vêm os números.** Das construções que o usuário aprovou: ferraria, taverna, granja, palafita e sítio têm de 1,6 a 5,8 peças por 10 blocos e vazios de 2 a 5;
as reprovadas tinham de 0 a 1,2, com vazios de 7. O telhado aprovado de menos contraste tem 11. São pisos, não metas.

## Bloco que falta

Nunca se improvisa: `o.falta("cadeira de espaldar", x, y, z, "a cabeceira da mesa do abade")`. O lugar fica vazio e o pedido entra em `mesa faltas`.
Um subagente sonnet o forja no meio da obra, e quem pediu julga (quando se justifica: [`LUGAR_METODO.md`](LUGAR_METODO.md), seção 14). Com o id que o bloco vai ter e as propriedades (`o.falta("iron_safe", x, y, z, "o cofre", face="floor", facing="south")`), ele entra
sozinho no dia em que a forja o instalar.

## O que cada ferramenta faz

- **`arrematar`**: vidro, apoio, espelho, buraco pequeno, fresta, guarda-corpo, quina, cumeeira da forja, luz no chão e lampiões na parede alta que some no escuro. Anda pela obra antes e depois e desfaz a cerca que
  fechou um caminho. Não toca no que pede gosto.
- **`mobilia`**: cantos prontos, cada um com uma coisa fora do lugar (`cama`, `mesa_posta`, `deposito`, `estante`, `bancada`, `lareira`, `lustre`, `em_roda`).
  Cada um devolve uma célula que serve de `prova`.
- **`feicao`**: `parede_de_nichos`, `piso_em_faixas`, `vigas`, `nervuras`, `portao`.
- **`cais.passarela`**: estaca que chega à tábua, corda, arco no meio do vão, ponta torta, luz.
- **`carimbar` + `obra_pronta`**: uma casa inteira entra num lugar maior com cômodos, moradores, faltas e avisos aceitos.

## Lições

- **Chaminé não é fogueira.** De lado, ou atrás de alçapão, ela se entrega. `chimney_pot` e `smoke_vent` soltam a fumaça e têm cara de chaminé; a lei `fogo` recusa a fogueira no telhado.
- **As juntas têm leis próprias** (`mesa/juntas.py`: ponta, emenda, par, cerca, barranco, moldura, rede, fogo): uma obra pode estar inteira e a vizinha ter apagado o poste dela.
- **A regra nova se prova com a casa sã e um defeito de cada vez.** Os testes acharam três furos que as obras reais escondiam: uma fileira de escadas contra a parede
  passava por escada de verdade (o alto da vizinha contava como destino), escada sob teto da mesma madeira passava por pé de pilastra, e a passagem entre dois
  cômodos não era vista por ser chão de um deles.
- **Conserto automático cria defeito novo.** Tapar o buraco fechou a cabeça de quem subia a escada de caracol. Todo conserto anda pela obra outra vez.
- **Degrau não segura ninguém de lado**, e o parapeito do mod corre pelo meio do bloco. Guarda-corpo se mede pela caixa da peça, não pelo nome.
- **A água arranca peça sem corpo**, planta do mod inclusive. A conta tratava o capim como parede; eram os 8 blocos fora do lugar no lago.
- **A foto com shaders ainda acha o que a conta não acha**, e cada achado vira conta: lâmpada solta, telhado apagado, câmera na parede.
- **Catálogo que ninguém lê não é usado.** As três cumeeiras da forja nunca tinham entrado numa obra.
- **Textura boa não salva telhado sem desenho.** A tabuinha com beiral de carvalho escuro (9 de distância) sumia. Com beiral de tufo (23), a mesma casa apareceu.
- **Foto velha mente.** Depois do último conserto, refaça as fotos dos pontos reprovados antes de dizer que passaram: tirar as lâmpadas da queda d'água apagou o
  salão, e só a foto nova mostrou.
- **`mesa` sem `--vitrine` é o `ensaio`.** Para o mundo oficial: `python -m mesa --vitrine campina construir`.
- **Câmera de dentro não se chuta:** pegue o `olho` e o `alvo` que o `percorrer` escolheu.
- **A escada que sobe por dentro de um piso pede cerca no lado aberto do vão.** Sem ela, o arremate vê um buraco e o fecha com laje, em cima da cabeça de quem sobe.
- **`so_vazio=True` respeita o ar que alguém pediu.** Dentro de um cômodo esvaziado, a célula conta como ocupada; ali se põe sem `so_vazio`.
- **Estante sobre barril fica em y=3**, não em y=2: na altura da cabeça ela vira aviso, e com razão.
- **Telhado mais baixo que atravessa um cômodo** se resolve declarando o cômodo depois do telhado e do corte dele.
- **Poste com dois braços é uma cruz.** Um braço só, com mão-francesa, lê como poste de corda.
