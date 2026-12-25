# Ficha: Soldado sem Rosto (`faceless_soldier`)

> Status: aprovada em 2026-12-25 pela delegação do usuário (finalização da reforma do Campeão, R8; ele não parou para
> aprovar a ficha: as decisões tomadas no lugar dele estão no fim). **Instalado em 2026-12-25**, sem teste no jogo.

## Conceito
- **Uma frase:** um guarda do castelo que o campeão matou naquela noite, de pé de novo dentro da lembrança dele: ainda
  com o corte que o partiu ao meio, e sem rosto, porque o campeão não lembra o rosto de ninguém que matou.
- **Papel:** lacaio de chefe (fase 2 do Campeão Caído). **Nível:** 15, o dele.
- **Impressão no jogador:** pena e aperto. Não são quatro inimigos para matar: são quatro mortes que se repetem em volta,
  e o jogador tem de sair da frente de cada uma.
- **Onde vive:** só na luta do Campeão; nasce no fim da possessão, some em até 12 s. Não tem zona de spawn.
- **Natureza (GDD §9.1):** corrompido (humanoide). A Mácula mora só no corte.
- **Lore:** `docs/ATO_1.md` §5.1 e §5.3: "lá dentro as pessoas do castelo não têm rosto".
- **Referências:** a ficha do campeão ("Soldados sem rosto"); o corte é o do Iai dele, o mesmo risco reto.

### Propostas consideradas
1. **O Cortado** (escolhida): a armadura inteira partida por um corte reto em diagonal, as duas metades um pouco fora do
   lugar, presas por um fio de luz violeta. Morre de novo pelo mesmo corte. É a única que conta o que aconteceu sem texto.
2. O de Cinza: estátua de cinza que se desfaz enquanto anda. Bonita, mas é "monstro de areia" e não fala do campeão.
3. O Vazio: armadura oca com um rosto liso flutuando. Lê como assombração qualquer, e a sombra do campeão já é a armadura
   vazia desta luta.
Da 2 ficou o fim: as duas metades viram cinza.

## Forma
- **Plano de corpo e tamanho:** bípede de gente, a altura do jogador (2 blocos; 2,4 com o bico da viseira). Hitbox 0,6 × 1,95.
- **Silhueta:** elmo pontudo com a **viseira de bico levantada** (um segundo bico para cima) e a **alabarda** comprida
  em pé ao lado. De frente, um risco claro em diagonal atravessa o peito.
- **Proporções:** as do jogador, como todo humano do mod (cabeça 8, tronco 8 × 12, membros de 12); o que muda é que nada
  é uma caixa inteira: tronco em colunas de 1 px cortadas em escada, placas de meio pixel, dedos, malha, tiras de pano.
- **Ponto focal:** o rosto liso e pálido no fundo do elmo escuro; depois o corte.
- **Onde vai o detalhe:** elmo e viseira; o corte no tronco; a lâmina da alabarda e as mãos nela.
- **Elementos marcantes:** viseira articulada (cai fechada quando ele morre), sobreveste vinho da casa rasgada em tiras, o
  brasão da torre **cortado ao meio**, flâmula na alabarda, lascas de cinza subindo do corte e do ombro esquerdo.
- **Orçamento:** ~190 cubos, ~55 ossos.

## Cor
- **Rampas da casa:** ferro (armadura), corpo muito dessaturada (o vinho da casa, lembrado de longe), pergaminho sem cor
  (o rosto). Acento: Mácula, só no corte.
- **Derivações:** tudo com metade do croma do campeão: ele está vivo, eles são lembrança. Cinza por cima do que olha para
  cima e subindo pelas pernas.
- **Brilho:** o corte (violeta com o miolo quase branco) e um resto de claridade no rosto. Nada mais acende.
- **Evitar:** olhos, boca ou qualquer traço no rosto; violeta espalhado (vira "zumbi mágico"); preto (é a cor da sombra).

## Articulações
`body` (quadril e barriga, embaixo do corte) · `cut` (desliza pelo corte) · `chest` · `neck` · `head` · `visor` ·
`arm/forearm/hand` com dedos fechados · `halberd` · `pennon_1..2` · `thigh/shin/foot` · saia de malha (4) · sobreveste
(2 tiras na frente, 3 atrás, 3 trechos cada) · `flake_1..8` (cinza solta).

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| `perch` | laço | enterrado, invisível (a pose em que nasce) |
| `rise` | 2,2 s | a ponta da alabarda sai primeiro; a mão crava no chão; ele se puxa de joelho, a metade de cima torta sobre a de baixo; levanta, cambaleia; as metades encaixam com um tranco e a viseira abre: não há rosto |
| `idle` | 3,0 s | pendurado como num fio: a cabeça cai de lado, a metade de cima escorrega e volta |
| `walk` | 1,1 s | passo pesado, o pé esquerdo atrasado, a alabarda balança; a cabeça não tira a mira |
| `chop` | 1,5 s | ergue a alabarda sobre a cabeça com as duas mãos, para no alto, desce em linha reta |
| `reap` | 1,5 s | torce o corpo inteiro para a direita, a alabarda deitada atrás, e ceifa baixo de um lado ao outro |
| `hurt` | 0,4 s | a metade de cima salta para fora do corte e volta |
| `collapse` | 1,9 s | o corte acende; a viseira cai fechada; a metade de cima escorrega pela diagonal e despenca; os joelhos cedem; tudo vira cinza |

## Ataques
| Ataque | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance / arco | Dano | Telegrafia | Saída |
|---|---|---|---|---|---|---|---|
| `chop` | 0–0,80 | 0,80 | até 1,5 | 2,6 / 50° | 0,7 | alabarda no alto com a lâmina acesa; faixa estreita de sombra no chão, na frente dele; rangido de couro e malha | um passo para o lado |
| `reap` | 0–0,80 | 0,80–0,95 (varre) | até 1,5 | 2,5 / 170° | 0,7 | corpo torcido, a lâmina acesa atrás; leque raso de sombra no chão | um passo para trás |

- **Alcance** medido do centro do corpo dele, e é o que está desenhado no chão: fora da linha clara, sem dano. A área é redonda.
- **Quatro no fim da possessão, uma vez por luta.** Os que sobram caem quando a fase 3 começa.
- **Um golpe só** (`minion.max_attacks 1`), depois desaba. Se ninguém for atingido, desaba 10 s depois de levantar
  (`lifetime_ticks`).
- **Justiça:** o perigo dele nunca cai a menos de 8 ticks de um perigo do Campeão nem de outro soldado
  (`minion.fair_gap`, novo no `BossKit`; a mesma regra da sombra na fase 3). Quem não pode bater espera andando.
- **Golpe pesado do jogador** interrompe a armação (já é do motor, mob pequeno). Matar o soldado antes do golpe também
  resolve: vida baixa, de 2 a 4 golpes comuns.
- **Morto antes da hora**, ele desaba igual (o mesmo `collapse`): sem a morte de tombar de lado do Minecraft.

## Efeitos (fx/skills/faceless_soldier.py)
| Id | Quando | O que é |
|---|---|---|
| `soldier_rise` | `rise`, 0,0 | o chão racha em volta, cinza cai para CIMA, terra levantada; o risco do corte aparece no ar antes dele |
| `soldier_chop_warn` / `soldier_reap_warn` | começo do golpe | a sombra do golpe no chão, no alcance exato, e a lâmina acendendo |
| `soldier_edge` | na armação | a lâmina da alabarda acende, cor de osso, presa ao osso da arma |
| `soldier_swing` | no golpe | o rastro da lâmina, da ponta até o meio do cabo |
| `soldier_chop_fall` | impacto do `chop` | o chão racha em linha reta na frente dele; lascas e poeira baixa |
| `soldier_reap_sweep` | impacto do `reap` | a varrida rasa, com a poeira correndo no sentido da lâmina |
| `soldier_hit` | no jogador atingido | cinza estourando no peito e um risco reto |
| `soldier_collapse` | `collapse` | o clarão do corte, a cinza que escorre das duas metades e a nuvem que sobe |

## Sons (sound/receitas/faceless_soldier.py; camadas de gravação CC0)
Levantar (terra e malha), passo (malha e placa), viseira abrindo, armação dos golpes (couro, madeira), corte pesado de ar,
lâmina no chão, dor (placa oca), desabar (placas caindo, cinza escorrendo). **Sem voz:** não têm boca.

## Atributos e drops
- Vida, dano, velocidade: em `art/forge/lab/balanco/numeros.json`, medidos na R9.
- XP, moedas e drops: zero. São lembrança.

## Spawn
Nenhum. Só a invocação da fase 2 do Campeão (`boss.phases[0].summon`: 4, em volta dele).

## Bestiário
Ver `docs/BESTIARIO.md`, "Soldado sem Rosto".

## Decisões no lugar do usuário
- **O corte do Iai no corpo** (proposta 1), e o fim em cinza.
- **Dois golpes, não um:** cada soldado continua dando um golpe só, mas são quatro na arena; com dois desenhos (reto e
  largo) o jogador lê e escolhe a saída, em vez de repetir quatro vezes o mesmo passo.
- **Sem voz**, sem XP, sem drop.
- **`fair_gap`** no motor: sem ela, um golpe do Campeão e o de um soldado podiam cair juntos.
