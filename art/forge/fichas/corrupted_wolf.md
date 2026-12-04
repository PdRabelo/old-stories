# Ficha: Lobo Corrompido (`corrupted_wolf`)

> Status: ficha aprovada | forma aprovada | **instalado em 2026-11-29** no lugar do antigo, aguardando teste no jogo.
> 225 cubos, 39 ossos, `art/forge/mobs/corrupted_wolf.py`. Os tempos finais são as constantes `BITE_*` e `POUNCE_*`.

## Conceito
- **Uma frase:** o lobo da campina que a Mácula tomou pela metade: de um lado ainda é lobo, do outro apodreceu.
- **Papel:** comum — **nível:** 3
- **Impressão no jogador:** pena e inquietação. De longe parece um lobo; de perto, o lado errado aparece.
- **Onde vive:** onde já vivia (cercas da Campina, matas e passos). Sozinho ou em dupla.
- **Natureza (GDD §9.1):** Bestial / Corrompido (era lobo; é o doente, sem vontade própria).
- **Lore:** curta. A Mácula entrou pela ferida do lado direito e ainda não terminou.
- **Referências:** o corrompido antigo (de onde ficam as costelas, os blocos do dorso, o rosa no rosto e o lado
  torto) e o esqueleto do `wolf`.
- **Lição:** esquivar do bote e revidar enquanto ele se recupera.

## Forma
Parte do `wolf` aprovado (mesmo esqueleto, `corrupted_wolf.py` importa o `wolf.py` sem mudar o lobo sadio).

- **Plano de corpo e tamanho:** quadrúpede, o lobo a 1,1 de escala. Hitbox 1,0 × 1,2.
- **Silhueta:** torta. Ombro direito inchado e mais alto, um feixe de **blocos tortos** saindo do dorso (maiores no
  ombro, menores na anca), cabeça pendendo um pouco para a direita, orelha direita rasgada e caída.
- **Lado esquerdo:** ainda é o lobo, só mais magro, com o pelo falhado e o cinza mais frio e escuro.
- **Lado direito (o tomado):**
  - **costelas à mostra** em peças soltas, com a carne escura e funda atrás;
  - pelagem arrancada em placas, com a carne da Mácula por baixo;
  - canela da pata dianteira **no osso** (é a que manca);
  - cauda que **termina em vértebras**;
  - bochecha rasgada que deixa ver os dentes, e um crescimento pequeno na cabeça.
- **Ponto focal:** o rosto. Os dois olhos rosa, como no antigo: o **direito maior**, numa ferida que escorre pela
  face; o esquerdo pequeno e fundo.
- **Elementos marcantes:** 5 ou 6 crescimentos em blocos de tamanhos e ângulos diferentes, afinados em k=2 (base
  escura, ponta mais clara), poucos filetes de bile, juba em cartas rala do lado direito.
- **Orçamento:** ~220 cubos, ~42 ossos.

## Cor
- **Rampas:** as do lobo cinza, mais frias e escuras; **Mácula** (Abismo, Mácula, Podridão, Ferida) no lado tomado;
  Pergaminho sujo para costelas e ossos; um pouco de **Bile** (rampa Corpo).
- **Distribuição:** o lado direito é o doente; a mancha invade o dorso e o rosto com borda irregular. Acento da
  Mácula perto de um quarto da textura, para ainda ler como lobo.
- **Brilho:** só a **Ferida** (rosa): os dois olhos, poucas fendas fundas entre as costelas e a ponta de alguns
  blocos. O resto não acende. Os blocos pulsam no `idle`, na escala.
- **Evitar:** roxo por todo lado (vira boneco roxo); brilho que dispute com os olhos.

## Articulações
As do `wolf`, mais: um osso por crescimento do dorso (para tremer e pulsar), caixa de costelas (abre no bote), orelha
rasgada solta e a ponta da cauda de osso.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 3,5 s, loop | respira torto e com falhas; um espasmo sacode a cabeça uma vez por ciclo; os blocos pulsam |
| walk | ~0,75 s, loop | manca: a pata de osso toca o chão por pouco tempo e o corpo cai sobre ela |
| run | ~0,58 s, loop | galope desigual, cabeça baixa, boca aberta |
| bite | ~1,1 s | **duas** bocadas com a cabeça sacudindo de um lado para o outro |
| pounce | ~2,6 s | o bote: aviso, salto longo, derrapada e **convulsão** na recuperação |
| hurt | 0,5 s | encolhe o lado doente e os blocos tremem |

## Comportamento
Hostil: ataca quem vê. Não rosna antes, não uiva. Corrompidos próximos reagem quando um apanha. Família própria
(`corrupted_wolf`): o lobo sadio não o ajuda, nem ele ao lobo.

## Ataques
| Ataque | Preparação | Impacto | Recuperação | Alcance (blocos) | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| bite (peso 3) | 0,45 s | 0,45 s e 0,75 s (ticks 9 e 15) | até 1,1 s | até 1,1; arco 100° | 7 + 7 | cabeça recua e a mandíbula escancara; rosnado engasgado | duas bocadas, empurrão fraco |
| pounce (peso 4, recarga 6 s) | **1,0 s** | 1,2 s (tick 24) | **1,3 s parado** | de 2,5 a 5; arco 120° | 15 | ganido agudo, agacha, o corpo treme, os olhos e os blocos incham; partículas rosa | salto longo em linha reta; empurra bastante |

- **O aviso do bote** é longo e vem por som, postura e partícula. Ele mira até sair do chão; no ar a direção fica
  travada, então um passo para o lado escapa.
- **A janela:** depois de cair, ele derrapa, tomba sobre o lado doente e se contorce por 1,3 s, sem andar nem virar.
  Quem esquivou fica ao lado ou atrás dele. **Isso vem depois de todo bote, acertando ou não:** o jogo ainda não
  distingue erro de acerto (seria Java novo).

Habilidades: nenhuma. **Não precisa de Java.**

## Atributos e drops
- Vida 75, dano 10 (bocada × 0,7; bote × 1,5), defesa 2, velocidade 0,3 (passeio ~2,5 b/s, perseguição ~5,1 b/s),
  alcance de perseguição 18.
- XP 40, moedas 1 a 4 (como hoje).
- Drops: carne podre (60%, 1 a 2), couro (20%, 1).

## Troca do antigo
Mantém o id: o contrato `lobos_corrompidos`, as quests e os lugares do `osw` continuam. Na instalação, o modelo, a
textura, as animações e o JSON antigos são substituídos.

## Spawn
Os lugares do `osw` já o citam. Na Campina, sugestão: zonas longe dos sítios, `max_mobs` 2, recarga de 90 s. Só
gravar no save com autorização.

## Bestiário
De um lado ainda é o lobo da campina. Do outro, as costelas aparecem, blocos tortos rasgam o dorso e um olho rosa
chora. Ele não avisa que não quer briga: só avisa o bote. Quem sai da frente o encontra caído, se contorcendo.

## Ajuste de combate (2026-11-29, aguarda compilar e testar)
- O bote mede a força pela distância (`aim`; teto 1,9) e agora trava de fato ao sair do chão (`lock_ticks` 4).
- Com o bote carregado, 35% das mordidas viram um recuo curto para armá-lo (`spacing`).

## Refação sobre o lobo novo (2026-12-04)
O lobo base virou "lobudo" (ver `wolf.md`, Refação v2) e este herdou o corpo. Reposicionados no corpo mais largo:
flanco aberto e costelas (+0,75 em X), ombro inchado, blocos do dorso (cernelha mais alta), rosto ferido (focinho a −5°,
bochecha, gengiva, molares, nós da cabeça). Cartas novas do lobo que caem no lado doente saem (`ruff3`, `hip_fur_r`,
`cheek_tuft_r_1`, `forearm_r:flexor`, `tail_3:puff`). Bote: as patas traseiras sobem um pouco caído no chão. Aviso
`head_contrast` 0,90 (mín 1,0) no qa: o rosto continua sendo o foco pelo olho aceso; julgar no jogo.
