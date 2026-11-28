# Vitrine 1: Campina do Reino

> Decisões das conversas de 2026-11-25 e 2026-11-26 sobre a nova direção do worldbuilding. Ainda não é o
> plano: registra o que já foi decidido e o que falta decidir. Os blocos pedidos à forja estão em
> [`VITRINE_1_BLOCOS.md`](VITRINE_1_BLOCOS.md).

## 1. A virada

- **O motor `osw` foi feito para escala** (80-100k de lado, milhares de vilas). O resultado ficou enorme e sem
  vida: 9 lugares em 268 km², biomas por faixa de altitude, vegetação vanilla, vilas iguais e casas vazias.
- **A referência é o Wynncraft.** O mapa dele (cerca de 4,4 × 5,5 mil blocos) foi construído à mão por um
  build team ao longo de anos, com ferramentas (WorldEdit, VoxelSniper, pacotes de árvores). Não foi gerado.
  O que impressiona é a **densidade** e a **identidade de cada zona**, não o tamanho.
- **A nova premissa:** pouco, denso e com qualidade, crescendo aos poucos. Cada construção recebe o cuidado que
  um mob recebe na forja. Ninguém constrói à mão: a IA constrói e o usuário dirige, revisa no olho e decide
  onde cada coisa fica.
- **O que acontece com o motor:**
  - **a impressora** (pacote de dados + Java que aplica: terreno, peças `.nbt`, água, regen) fica;
  - **as decisões em escala** (continentes, biomas por altitude, cotas, vilas em grade, A* ligando tudo)
    ficam congeladas;
  - geradores úteis viram **pincéis** chamados num lugar específico.
  - Depois da vitrine, o que não foi usado sai.

## 2. As três vitrines (em ordem de dificuldade)

| # | Vitrine | O que ela obriga a provar |
|---|---|---|
| 1 | **Campina do Reino** | densidade, composição, construções com função, vegetação própria, rio de primeira classe, a ferramenta autoral inteira |
| 2 | **Montanha com cavernas** | volume: túneis que sobem e descem, cidades dentro da rocha, rios subterrâneos, cachoeiras, minas; vida dentro e fora da montanha |
| 3 | **Ilhas suspensas** | compor no vazio, navegar entre ilhas, direção de arte exótica ("o indie do jogo") |

A montanha da vitrine 2 pode ser a borda da vitrine 1.

## 3. A Campina: o que tem

Referência: a Província de Wynn (Detlas, Ragni, Nemract). Ela não tem nada geologicamente impressionante; o
interesse vem de bordas fortes, um marco visível de toda parte (o Mt. Wynn), retalho agrícola, rios e lagos,
contraste de perigo e segurança, e um ponto de interesse a cada 150-250 blocos.

Lore (GDD 4.2): Reino central feudal, casas nobres em intriga, Igreja forte. Ameaças: lobos, bandidos,
desertores, construtos em ruínas. Dungeon típica: catacumbas sob um castelo. Ruínas do Império por toda parte.
É a zona inicial, com a cidade de entrada e a Guilda dos Aventureiros.

**Conteúdo da vitrine (cerca de 2k × 2k):**
- **1 capital,** o hub: castelo, catedral, Guilda, taverna, mercado, muralha.
- **1 vila pequena** com uma função forte (proposta: vila pastoril, com curtume e coureiro).
- **10 a 15 sítios espalhados,** cada um muito detalhado e com o entorno contando quem mora ali. Exemplo: o
  sítio do fazendeiro tem cerca bonita, plantação, espantalho, pomar.
- **1 ruína colossal** do Império (âncora visual; ver seção 5).
- **1 dungeon:** catacumbas sob o castelo, ou dentro da ruína.
- **Geologia:** um planalto com formações (mesas, arcos, menires) e cachoeira.
- **Hidrografia:** um rio atravessando, lagos, vau, pontes.

## 4. Regras

1. **Cidade viva: nenhuma casa sem função.**
   - Cada construção tem um ocupante: ofício, loja, quest ou morador com nome.
   - A identidade de um lugar vem da economia e da lore dele. A vila dos bois tem coureiro, a vila da igreja
     tem padre, a vila dos mineiros tem ferreiro e minerador. Nem todo lugar tem tudo.
   - Uma casa bonita sem função só existe **sozinha** no mapa, como ponto de interesse, nunca num aglomerado
     de casas vazias.
2. **O assentamento nasce de uma ficha:** economia, lista de ocupantes, o que o diferencia dos outros. As
   construções vêm depois, uma por ocupante.
3. **Cada estabelecimento tem um objeto assinatura,** visível de fora ou da porta (fole, couro esticado,
   balança, frascos brilhando).
4. **Quests encadeadas entre sítios,** para o jogador andar pela região em vez de fazer bate-volta na vila.
5. **O rio é de primeira classe,** com a mesma prioridade do relevo. As construções conversam com ele: casa com
   metade sobre o rio em estacas, palafitas no lago, píer de pesca, moinho d'água, ponte de pedra, cachoeira.
6. **Fronteira com a forja:** um bloco só (mesmo com modelo 3D) é da forja. Qualquer arranjo de blocos
   (chaminé, estátua, fonte, praça, árvore) é da construção do mundo.
7. **Singularidade = função + objeto assinatura + encaixe no terreno.**
   - As casas importantes são um arquivo cada, como os mobs.
   - As casas comuns saem de um gerador com variantes, mas cada uma com dono e um detalhe próprio.

## 5. A ruína colossal precisa ser interessante, não só grande

Uma âncora visual a que o jogador chega e não tem nada para fazer é o mesmo erro de quantidade sem qualidade.
Ideias para discutir:
- **Ela é um lugar, não um enfeite:**
  - os construtos em ruínas (ameaça do GDD) vivem nela;
  - um acampamento de bandidos ocupa a parte baixa;
  - a dungeon fica dentro, ou embaixo.
- **Ela se lê:** painéis em relevo contam a história do Império (a Grande Perda, a Fenda). Uma quest manda o
  jogador decifrá-los.
- **Ela recompensa a subida:** um caminho por dentro e por fora leva ao topo, que é o mirante da vitrine
  inteira (de lá se veem a capital, o rio e a montanha).
- **Ela tem escala de verdade:** cantaria cuja pedra ocupa 3x3 blocos (`colossal_masonry`) e entulho do
  tamanho de casas em volta.
- **Formato a decidir:** uma estátua colossal caída (do Imperador?), uma torre partida ou um aqueduto.

## 6. A ferramenta: a mesa do mapa

- **Página HTML local** mais um servidor pequeno em Python, que grava num arquivo o que o usuário desenha. A
  IA lê esse arquivo e também escreve nele as suas propostas.
- **Vista:**
  - preferida: **isométrica, como o mapa do Wynncraft**, em ladrilhos renderizados offline, com zoom e
    arrastar;
  - a vista de cima fica como camada de apoio.
- **Ferramentas:** pintar áreas, traçar linhas (estrada, rio, muro), soltar alfinetes com texto.
- **O olho:** a mesma vista mostra o resultado depois de construído, bloco a bloco. O ciclo é: a mesa recebe
  a intenção, a IA constrói, o olho mostra o resultado, e o jogo fica para o teste final.
- **Pensada desde já para crescer** até um painel do mod inteiro: NPCs, quests, casas e cidades como dados
  ligados ao mapa.

## 7. Em aberto

- O conceito da capital e o nome dela; a função da vila pequena (pastoril?).
- A lista dos 10-15 sítios.
- O formato da ruína colossal.
- As bordas da vitrine: a montanha de um lado e a costa do outro?
- As casas nobres (2-3) com cores e brasão; o símbolo da Igreja; o emblema da Guilda.
- Os tipos novos da forja de blocos (porta, peça de 2 de altura, 2x2 de parede, folha).
- A ordem de construção: mesa e olho primeiro, ou blocos P1 em paralelo.
