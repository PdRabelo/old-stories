# Ficha: Sapo-boi do brejo (`bog_toad`)

> Status: aprovada em 2026-11-29 | forma aprovada em 2026-11-29 | instalado em 2026-11-29. Variação escolhida: "Papo-de-Fole".

## Conceito
- **Uma frase:** o sapo velho do lamaçal, quase todo boca e papo, que incha antes de estourar um coaxo.
- **Papel:** comum — **nível:** 2
- **Impressão no jogador:** nojo bem-humorado que vira pressa. Parado parece lento e manso; quando o papo enche, corra.
- **Onde vive:** brejos e margens de lagoa da Campina; sozinho ou em dupla.
- **Natureza (GDD §9.1):** Bestial. É um bicho do brejo crescido; o lodo e o musgo são do lugar, sem magia.
- **Lore:** só um animal.
- **Referências:** nenhuma imagem.
- **Lição:** sair da área marcada no chão. De longe, a língua ensina a sair da linha.

## Forma
- **Plano de corpo e tamanho:** quadrúpede agachado. ~13 px no topo dos olhos (0,8 bloco, no joelho do jogador),
  ~18 px de largura contando as coxas dobradas, ~20 px do focinho à traseira. Hitbox 1,1 × 0,8.
- **Silhueta:** uma gota achatada e larga, com a boca de ponta a ponta, os olhos em dois calombos no topo e as coxas
  dobradas em Z saindo dos lados, com o joelho alto. Inflado, o papo vira um balão que **quase dobra a altura da
  frente** e passa à frente do queixo.
- **Proporções:** cabeça e boca são mais da metade do comprimento, sem pescoço. Braços finos e tortos, com os
  cotovelos para fora e dedos abertos para dentro. Pés traseiros longos, com dedos separados e membrana entre eles.
- **Ponto focal:** o papo claro com veias e manchas, logo abaixo dos olhos âmbar de pupila deitada. É a parte mais
  clara do bicho, e o aviso está nela.
- **Onde vai o detalhe:** (1) cabeça: calombos dos olhos com pálpebra grossa, narinas, lábio saliente e torto, tímpano
  redondo atrás do olho, mandíbula larga, língua; (2) papo em gomos separados, que enchem por partes; (3) dorso e
  patas: verrugas em relevo de tamanhos diferentes, duas dobras de pele nas costas, dedos individuais e membranas.
- **Elementos marcantes:** placas de lodo e musgo no dorso; dois ou três juncos quebrados presos nas costas, que
  balançam; algas pendendo da barriga e do queixo (cards).
- **Orçamento:** ~140 a 170 cubos, ~40 ossos, k=2.
- **Na forma modelada (2026-11-29):** 211 cubos e 32 ossos. O papo é um ovo em fatias com um osso só (em três gomos
  ele inflava como caixa; as três puxadas saem da escala). A língua tem haste e ponta (2 ossos): a haste estica.

## Cor
- **Rampas:** cor livre. Couro verde-oliva derivado e apagado; dorso com lodo escuro puxado para Terra; musgo em um
  verde mais amarelo e fosco; ventre e papo em creme-amarelado derivado de Pergaminho; língua e interior da boca em
  rosa-pardo; olhos âmbar.
- **Gradiente:** escuro no alto e nas costas, claro por baixo; lama úmida nas patas.
- **Variantes:** três sorteadas ao nascer: oliva (base), pardo de lama e verde-escuro mosqueado.
- **Brilho:** nenhum.
- **Evitar:** verde vivo de desenho; olho grande e redondo (vira mascote); verrugas em grade regular; couro liso que
  pareça um bloco de slime.

## Articulações
Corpo e quadril separados; cabeça; mandíbula; língua em 4 segmentos (estica para o chicote); papo em 3 ossos
(frente e dois lados, que incham por escala); 2 olhos com pálpebra (piscam e afundam); 2 braços com 3 ossos; 2 pernas
com 4 ossos (coxa, canela, tarso, pé); 2 ou 3 juncos; algas.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 4,0 s, loop | o papo pulsa depressa, pisca um olho e depois o outro, engole empurrando os olhos para dentro, os juncos balançam |
| walk | ~0,9 s, loop | marcha arrastada de sapo: uma pata de cada vez, o corpo gingando |
| run | ~0,6 s, loop | pulinhos: junta as pernas, estica no ar e cai amortecendo nos braços |
| croak | ~2,6 s | planta os braços, o papo enche em **três puxadas** cada vez maiores, o corpo se ergue e treme; no estouro a boca abre e o papo solta de uma vez; depois ele murcha achatado e ofegante |
| tongue | 1,3 s | recua a cabeça e abre a boca devagar, mostrando o rosa; a língua dispara reta, bate e volta; ele engole piscando |
| hurt | 0,5 s | encolhe, fecha os olhos, o papo esvazia num solavanco |

## Comportamento (hostil de visão curta)
Percepção de 9 blocos: dá para contornar o brejo. Quem foge além disso é deixado em paz.

## Ataques e habilidades
| Golpe | Preparação | Impacto | Recuperação | Alcance | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| Estouro do papo (`ground_slam`) | 1,4 s (28 ticks) | 1,4 s | ~1,2 s murcho | usa a até 2,8; **raio 3,0** | 9 | papo enche em três puxadas, um coaxo mais agudo a cada uma, círculo no chão que enche até a borda | fere e empurra forte; recarga de 7 s |
| Chicote de língua (`tongue`) | 0,6 s | 0,6 s (tick 15) | até 1,3 s | de 1,5 a 3,5; **arco 30°** | 6 | cabeça recua, boca abre devagar, um estalo úmido | puxa de leve na direção do sapo, se o motor aceitar |

- **Círculo:** verde-lodo na borda e creme no preenchimento, com o som, a animação `croak` e partículas de lama
  e bolhas no estouro, tudo pelos campos do `ground_slam`.
- **Como se escapa:** colado nele, são ~2,5 blocos até a borda (menos de 1 s correndo), com 1,4 s de aviso.
- **Língua:** o sapo mira rápido no começo da armação (`turn_speed` 25) e trava a direção 6 ticks antes do impacto
  (`lock_ticks`): um passo de lado depois da trava escapa. `reach_up` 1,25 alcança quem está um degrau acima.
- Os instantes de impacto são constantes únicas no script, usadas na animação e no JSON.

## Como ficou na instalação
- A língua **não puxa** (o golpe não aceita empurrão negativo) e dá um empurrão leve de 0,1.
- A língua vale **de 0 a 3,5 blocos** (a ficha dizia a partir de 1,5): sem isso, quem colasse no sapo durante a recarga
  do estouro nunca seria atacado.
- O estouro toca som **no começo e no impacto**; o `ground_slam` não tem som por puxada.
- A boca abre **levantando o alto da cabeça**: baixando a mandíbula ela atravessaria o papo.
- O estouro arma no tick 31 (1,4 s mais a transição) e a língua acerta no tick 15.
- O bloco `sounds` (sons de sapo em tom grave) já foi usado: o Java dele está no repositório.

## Limite do motor
**Nenhum Java novo na instalação** (a correção da mira da língua depois criou `lock_ticks` e `reach_up` no golpe). Uma ressalva sobre a janela para revidar: o motor não obriga o mob a ficar parado depois que o
`ground_slam` sai. A animação murcha toca, mas o sapo pode voltar a andar antes de ela acabar. Garantir a pausa pediria
um ajuste pequeno em Java; a decisão fica para depois do teste no jogo.

## Atributos e drops
- Vida 50, dano 6 (língua), estouro 9, defesa 1, velocidade 0,23, alcance de perseguição 9.
- XP 22. Sem moedas (é um animal).
- Drops: bola de slime (50%, 1 a 2), como muco do papo, até existir um item próprio.

## Spawn
Sugestão: zonas nos brejos da lagoa, `max_mobs` 2, recarga de 60 s. Só gravar no save com autorização.

## Bestiário
O sapo-boi do brejo passa o dia atolado até os olhos, e quem não repara nos juncos que se mexem pisa perto demais.
Antes de brigar ele enche o papo, três vezes, cada vez maior. Quem conhece não espera a terceira.
