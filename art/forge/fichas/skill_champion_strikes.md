# Ficha: Golpes do Campeão e da Sombra (`champion_strikes`)

> Status: aprovada em 2026-12-10 (B) | prévia com som enviada em 2026-12-10, aguarda aprovação | R5 parte 2, efeito 1 de docs/CAMPEAO_REFORMA.md
> 2026-12-26: rastro, estocada, acerto e aparo dele foram refeitos em `champion_steel` (docs/CAMPEAO_REFORMA.md, "Parecer do jogo, 2ª volta"). Deste módulo só seguem em uso `shade_blade` e `shade_hit`, da varrida e do mergulho aprovados.

## Conceito
- **Uma frase:** todo golpe de espada (dele e da sombra) deixa no ar o leque exato que a lâmina varreu, e todo
  acerto estala no corpo de quem levou; a Mácula sobe pelo rastro de fase em fase.
- **Quem conjura:** o Campeão Caído e a Sombra (golpes de mob, sem barra). Não é skill de jogador: sem `skill()`, só
  `fx()`; o JSON do mob aponta os ids (`boss.moves.<golpe>.fx`, `hits[].hit_fx`, `guard.parry_fx`).
- **Elemento e fantasia:** aço gasto de campeão de torneio tomado pela Mácula (violeta, cinza, brasa fria).
- **Papel em combate:** leitura. O rastro mostra o arco e o lado de cada corte (de onde veio, para onde varreu: o
  jogador aprende a esquiva para o lado certo); o acerto confirma o dano sem depender da barra de vida; o lampejo da
  guarda diz "ele defendeu, vem a resposta".
- **Momento-assinatura:** o terceiro golpe do combo na fase 3: um leque escuro de aço e Mácula que fica meio segundo
  no ar soltando cinza violeta, enquanto a faísca do acerto ainda cai.
- **Proposta escolhida (B, "a lâmina que sangra Mácula")**, entre:
  - A, "aço gasto": rastro claro e fino que some rápido, faísca no acerto; a Mácula só tinge nas fases 2 e 3. Sóbrio.
  - **B (recomendada)**: o mesmo rastro de aço, mas com borda violeta que solta fiapos e cinza que ficam no ar um
    instante; fase 1 quase só aço, fase 3 o rastro escuro com brasas violeta. Conta a corrupção por fase sem texto.
  - C, "runa acesa": o rastro na cor das runas da espada, deixando os desenhos das runas no ar ao longo do corte.
    Bonito, mas briga com a telegrafia que as runas já fazem antes do golpe.

## Jogo
Nenhum número de jogo muda: dano, janela, varrida e arco continuam no JSON do mob (R3). Os efeitos só leem os ticks
que já existem. O acerto (`hit_fx`) só sai quando o dano entrou de verdade (não sai no escudo nem na esquiva).

## Linha do tempo
Os ticks vêm dos golpes instalados (`hits[].tick` e `window`). Regra: o rastro abre **3 ticks antes** do impacto (a
lâmina já está acelerando) e fecha **2 ticks depois** do fim da janela; ele mesmo some em 5 ticks (o leque esmaece da
cauda para a cabeça). O acerto toca no tick em que o dano entrou.

| Golpe | Impactos (tick, janela, sentido) | Rastro | Acerto |
|---|---|---|---|
| `combo_thrust` / `_echo` | 10 (3, dir→esq), 18 (3, esq→dir), 29 (2, estocada) | leque em 7-15 e 15-23; estocada: traço reto curto 26-33 com lampejo na ponta | faísca de aço; fase 2-3 + respingo de Mácula |
| `combo_sweep` / `_echo` | 10, 18 como acima; 29 (3, giro de 360°) | leques em 7-15, 15-23; o giro inteiro 26-34 (o leque fecha um círculo) | idem |
| Eco (fase 2, a sombra presa) | 23/31/41-42 (2) | rastro da sombra no osso `shade_sword` do campeão, 20-27, 28-35, 38-46 | acerto da sombra |
| `riposte` | 6 (2, dir→esq) | leque rápido 3-10, mais claro (a resposta) | faísca maior |
| `rising_cut` | 11 (3, diagonal para cima) | leque de baixo para cima 8-16 | faísca |
| `iai` | 62 | **fica para o efeito do Iai** (item 8 do plano) | — |
| guarda (aparar) | no aparo | — | lampejo branco curto na lâmina + leque de faíscas para o lado do golpe aparado |
| `shade_cleave` | 22 | rastro da sombra 19-26 | acerto da sombra |
| `rag_sweep` | 17 (4, 300°) | rastro da sombra 14-23 + fiapos dos farrapos | acerto da sombra |
| `claw_pull` | 14 | três riscos finos das garras (osso `shade_hand_l`) 11-17 | acerto da garra (rasgo curto) |
| `memory_bite` | 20 | — (a mordida é da boca) | acerto da mordida: estalo violeta |

Os golpes de passo, salto, ondas, fendas, cicatrizes, cruz, pilar e Iai têm efeito próprio nos itens 2 a 10 do
plano; aqui entram só os cortes de lâmina e garra.

## Visual
- **Rastro do campeão (`champion_blade_1/2/3`)**, camada nova `blade` (ver lacunas): a cada quadro guarda o punho e a
  ponta da lâmina e desenha a faixa entre os dois pelo caminho que ela fez. Cabeça (onde a lâmina está) opaca e fina
  na borda, cauda esmaecendo.
  - fase 1: aço cinza-claro translúcido (luz do mundo), um fio branco somado só na borda de fora (o fio da lâmina);
  - fase 2: o mesmo aço, a borda de dentro tingida de violeta, fiapos violeta soltando da borda (partícula somada);
  - fase 3: o leque escuro (cinza-ferro quase preto), borda violeta forte, cinza caindo e brasas frias violeta que
    ficam no ar ~0,5 s depois que o leque some.
- **Estocada (`champion_thrust_N`)**: o rastro estreito (a lâmina vai reta) e um lampejo em estrela curta na ponta
  no tick do impacto.
- **Rastro da sombra (`shade_blade`)**: preto-violeta translúcido, mais largo e mais lento para sumir (8 ticks), as
  bordas desfiadas (textura com recortes), fumaça escura soltando da cauda. **Garras (`shade_claws`)**: três faixas
  finas, uma por dedo.
- **Acerto (`champion_hit_N`, `shade_hit`)**: no peito de quem levou, virado para o lado do golpe: faíscas de aço
  somadas em leque curto (8-14, vida 4-7 ticks, com gravidade), um lampejo de 2 ticks; fase 2-3 + gotas pretas de
  Mácula translúcidas que caem. Sombra: estalo de fumaça violeta e fiapos.
- **Aparo (`champion_parry`)**: lampejo branco na lâmina dele (osso `sword`, meio da lâmina), faíscas para o lado
  aparado, sem luz de mundo grande.
- **`essential`:** a faixa do rastro (a leitura do arco) e as faíscas do acerto. **Enfeite:** fiapos, cinza, brasas,
  gotas, fumaça.
- **Luz:** nenhuma luz de mundo no rastro (enche a tela perto da câmera: lição do Projétil Arcano); só um ponto de
  luz curto (2 ticks) no acerto forte e no aparo.
- **Orçamento:** golpe é o efeito mais repetido da luta (dele e dela, juntos na fase 3): pico ~150 partículas por
  instância, rastro sem partícula na faixa.
- **Avisos aceitos de propósito:** nenhum clarão de tela.

## Som
Golpe é ouvido toda hora: volume ~0,4-0,5 e sem agudo que canse (lição do Projétil Arcano). A trilha de som inteira
da luta é a R6; aqui entram os sons dos golpes para a prévia já sair completa, e a R6 só refina.

| Som | Receita / estilo | Categoria | Quando toca | Variantes |
|---|---|---|---|---|
| lâmina cortando o ar | vento (a referência de acerto do usuário) em sopro curto, filtro varrendo de grave para médio | golpe | começo do rastro | 3 |
| estocada | sopro mais curto e seco | golpe | começo do rastro da estocada | 2 |
| aço na carne | baque grave + raspa curta, sem tinido | impacto | acerto | 3 |
| Mácula no acerto (fase 2-3) | chiado baixo, molhado | impacto | acerto, por cima | 2 |
| aparo | tinido de aço contido (sem sino longo), lowpass | impacto | aparo | 2 |
| sombra cortando | sopro rouco e mais lento | golpe | começo do rastro dela | 2 |

Sons do vanilla em camada: nenhum (regra 2 da reforma).

## Lacunas do motor (Java novo; o usuário mandou seguir com a camada nova)
- **Camada `blade`** (`FxBladeLayer` + espelho no `sim.py`): faixa entre dois pontos do osso preso (o ponto do
  `offset` = ponta; `inner` = fração do caminho do pivô até a ponta onde a faixa começa, o fim do punho), amostrada a
  cada quadro e não a cada tick (golpe de 3 ticks vira um leque liso). Campos como os da `ribbon`: `age`, `color`,
  `alpha`, `width` não (a largura é a lâmina), `texture`, `blend`, `bright`.
- **`hits[].hit_fx`** no golpe de mob (`MobAttack.Hit`): efeito no corpo do alvo quando o dano entrou, virado do mob
  para ele; `{phase}` no id como no `fx` dos golpes.
- **`guard.parry_fx`**: efeito no aparo, preso ao osso da lâmina.
- **Prévia**: o cartão destes efeitos é desenhado em cima da animação de verdade do campeão (o osso `sword` da forja
  de mobs), não num ponto parado: GIF do combo com o rastro.

## Teste no jogo
- `/oldstories spawn fallen_champion` no salão; `/oldstories boss debug` ligado.
- Fase 1, parado: cada golpe do combo deixa um leque que mostra o lado; o acerto faísca no seu peito só quando a vida
  cai (de escudo: só o som de aço, sem faísca de carne).
- Fase 2: borda violeta, fiapos; o Eco desenha o rastro da sombra presa nas costas dele.
- Fase 3: leque escuro, cinza e brasas; a sombra solta com rastro próprio e garras.
- De perto (encostado): o rastro não tapa a tela; `/osfx qualidade baixa`: o leque e a faísca continuam; com shaders.

## Desvios da prévia (2026-12-10)
- **Estocada virou fita, não leque:** na estocada a lâmina anda no próprio eixo e o leque não tem área (sumia). O
  rastro é o caminho da ponta (`ribbon` com a origem presa ao ponto do osso), com o fio claro e, nas fases 2 e 3, o
  veio violeta.
- **Garras presas à garra do meio** (`shade_claw_l2_1`, ponta a [0, 15, 0]), não à mão: a base das garras é virada
  para baixo no modelo e os riscos saíam longe dela.
- Prévia honesta: `python -m forge.fx.v2.onmob <mob> <golpe> --phase N` desenha os rastros na animação de verdade (o
  osso da forja, com root motion) e junta os sons num .mp4; as faíscas e fiapos estão nos cartões de cada efeito.
- Sons novos na receita `blade` (estilo do vento). O acerto e o aparo saem ~1 dB abaixo da faixa de impacto, de
  propósito (o som mais repetido da luta).
