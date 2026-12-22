# Ficha: Investida (`warrior_charge`), G1 do Guerreiro

> Status: ficha e prévia aprovadas em 2026-12-22; **instalada em 2026-12-22**, Java compila (`javac`), aguarda teste no jogo;
> ícone próprio `skill_warrior_charge` (greva) | regras e números de `docs/CLASSE_GUERREIRO.md` §4
> (aprovados em 2026-12-22); aqui se decide o tempo, a leitura, o visual, o som e o Java que falta

## Conceito
- **Uma frase:** o Guerreiro abaixa o corpo, dispara em linha reta e descarrega a arma em quem estiver no fim.
- **Quem conjura:** Guerreiro (tronco, sem pré-requisito). **Barra:** já está na barra sugerida da spec (posição 1).
- **Fantasia:** peso em movimento. Aço, poeira e faísca; nenhuma cor de magia (G5).
- **Papel em combate:** entrar na briga e escolher o alvo. Também serve para sair, mirando para longe. Não dá
  invulnerabilidade: correr para dentro de um golpe dói (a única janela é a da esquiva).
- **Momento-assinatura:** a **freada**. O corpo para de uma vez, a arma continua, e a poeira que vinha atrás
  alcança o jogador e passa por ele, em leque, para cima do mob.

## Jogo

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância (blocos) | 5 | 5,5 | 6 | 6,5 | 7 |
| Potência na chegada | 150% | 170% | 190% | 210% | 230% |
| Stamina | 20 | 20 | 22 | 22 | 24 |
| Recarga (ticks) | 160 | 150 | 140 | 130 | 120 |
| Marco | | | a chegada derruba mob `small` (10 ticks) | | 2 cargas |

- **Direção:** a da mira, só no plano. Mirando o chão mais perto que a distância, para ali.
- **Velocidade:** 0,9 bloco por tick (18 blocos/s): 6 ticks no rank 1, 8 no rank 5. O tempo é a distância ÷ 0,9,
  nunca um segundo número.
- **Terreno:** sobe degrau de 1 bloco. Parede encerra a corrida e o golpe sai ali mesmo. Buraco não segura: a
  gravidade vale e o jogador cai.
- **Parada no mob:** para com 1 bloco de folga até o corpo do primeiro mob encostado, para o golpe caber na tela.
- **Golpe da chegada:** arco de 90°, alcance 3, até 3 alvos; a sorte do efeito da arma é a de um golpe comum. Conta como
  golpe de skill para o Segundo Fôlego.
- **Cancelar:** a esquiva corta a recuperação, não a corrida. Atordoar encerra a corrida sem golpe.

### Formas pela arma (G7)

| Arma | O que muda no jogo | O que se vê |
|---|---|---|
| Escudo na outra mão | potência ×0,8; empurra 2 blocos; atordoa 10 ticks até `medium` | corre atrás do escudo; "clang" e faíscas em leque |
| Espadão | acerta todos no caminho (largura 1,5), potência cheia; não para em mob | a lâmina vem arrastando no chão, com faíscas, e abre num arco |
| Adagas duplas | atravessa o alvo e para 2 blocos atrás; só o corpo gira e corta, a câmera fica com o jogador; conta como pelas costas (×1,5) | dois riscos finos cruzados que ficam no ar sobre o mob |
| Lança | nenhuma | ponta em riste a corrida toda; estocada na chegada |
| Espada, machado, maça, adaga, katar | nenhuma | arma recolhida atrás do ombro; golpe de cima na chegada |

Escudo e espadão nunca se misturam (o espadão usa as duas mãos).

## Linha do tempo (rank 1, 5 blocos)

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| arranque | 0–1 | paga a stamina, fixa a direção | corpo abaixa; o chão **estoura para trás** num leque de poeira e torrões do bloco pisado (`essential`) | arranque: pé cavando a terra |
| corrida | 2–7 | anda 0,9/tick; procura o primeiro mob | pose inclinada; dois fios de poeira baixa marcam o caminho (`essential`); riscos de vento finos nos ombros | três passos pesados acelerando |
| chegada | 8 | o golpe da arma | freada: a poeira **passa pelo jogador** em leque; faíscas no alvo; tremor leve; pausa no impacto de 3 ticks (a do pesado) | pancada da arma + baque grave |
| recuperação | 9–16 | livre para esquivar | dois sulcos curtos da freada no chão (decalque, 2 s); poeira assenta | cascalho assentando |

Sem telegrafia: a corrida é o aviso, e o alcance é curto. Se nada foi encontrado, a chegada sai igual, sem faísca.

## Visual
- **`essential`:** o leque do arranque, os dois fios do caminho e o leque da chegada.
- **Enfeite:** riscos de vento, torrões, sulcos da freada.
- **Primeira pessoa:** nada nasce entre a câmera e a mira; a poeira fica abaixo do joelho até a chegada. O campo de
  visão não muda (enjoa).
- **Texturas:** reaproveita `dust_puff` e `steel_spark`; nova só `fx/skid_marks`.
- **Orçamento:** menos de 200 partículas vivas. Sem luz de mundo e sem clarão de tela.

## Animação do jogador (forja `melee`)
Três poses de corrida e quatro chegadas:
- **corrida:** `charge_guard` (escudo), `charge_low` (espadão), `charge_lean` (as outras; a lança com a ponta em riste).
- **chegada:** escudada, arco do espadão, corte cruzado das adagas, golpe de cima; a lança usa a estocada que já existe.

Passam pela folha de revisão com GIF junto da prévia, antes do jogo.

## Som

| Som | Receita | Quando | Variantes |
|---|---|---|---|
| `warrior_charge_start` | nova (`step`): terra cavada, curta e grave | tick 0 | 3 |
| `warrior_charge_run` | nova (`step`): três passos com couro e metal, mais juntos a cada um | tick 2 | 3 |
| `warrior_charge_hit` | o acerto pesado da arma na mão (`melee_heavy_<família>`, receita `arms`) | chegada | 4 |
| `warrior_charge_shield` | `blade` gesto `parry`, mais grave, com baque | chegada com escudo | 4 |

O acerto de cada arma vem dos sons novos do corpo a corpo: a maça soa como maça.

## Lacunas do motor (feitas em 2026-12-22; servem às próximas skills)
1. **Evento `dash`:** o movimento é do cliente, como na esquiva. O servidor manda começar; uma classe comum move o
   jogador e o robô do laboratório; o servidor acompanha, acha o contato e dispara a chegada. O Arrastão e o Avanço de
   Muralha usam o mesmo.
2. **Evento `weapon_strike`:** o golpe com a arma na mão, com potência, forma e efeito próprios, pela mesma conta do golpe
   comum (`MeleeStrike`), marcado como skill. É a base do Golpe Esmagador e de quase tudo do Guerreiro.
3. **Formas por arma no JSON:** um bloco `forms` que remenda a skill conforme a família na mão, com o mesmo mecanismo
   dos marcos.
4. **Animação de skill** no `MeleeAnimator`, vista pelos outros jogadores.
5. **Aviso de stamina:** hoje a falta de stamina mostra a mensagem de mana.

## Decidido
- **Adagas pelas costas:** ×1,5 na Investida, por enquanto (usuário, 2026-12-22): 225% no rank 1, 345% no rank 5.

## O que mudou na prévia (2026-12-22)
- A arma bate **1 tick depois da freada** (tick 9 no rank 1): no mesmo tick não havia tempo de ver o golpe sair.
- Cinco corridas em vez de três: a lança e as adagas duplas ganharam a sua.
- Espadão e maça têm acerto próprio (`warrior_charge_hit_*`): o pesado deles ergue o chão, e aqui ninguém bate no chão.
- Passos: o som do bloco pisado, como na caminhada do jogo (pedido do usuário); os sintetizados `warrior_charge_start` e
  `warrior_charge_run` saíram. A freada, a lâmina no chão e o escudo usam a receita nova `steps`. No Java, calar o passo
  automático do jogo durante a corrida, para não dobrar.
- A lâmina do espadão chega ao último mob 1 tick depois das outras: o Java deve dar o dano dele nesse tick.

## Teste no jogo
1. Rank 1 com espada, sem mob: 5 blocos em 0,3 s, freada, 20 de stamina, recarga de 8 s.
2. Mob a 3 blocos: para nele e bate; dano perto de 1,5× um golpe comum. Mob a 8: não chega.
3. Degrau, parede, beira de buraco, mirando o chão a 2 blocos.
4. Cada forma: escudo empurra e atordoa; espadão corta uma fila de três; adagas terminam atrás do mob
   (o corpo gira no corte; a câmera não).
5. Rank 3 derruba lobo; não derruba chefe. Rank 5 dá duas seguidas.
6. Sem stamina: a mensagem fala de stamina. Esquivar logo depois da chegada funciona.
7. `/osfx qualidade baixa` e `/osfx tremor 0`: o caminho e a chegada continuam legíveis.
8. Sem arma de corpo a corpo na mão: a skill não sai, avisa e não cobra stamina nem recarga.
9. Outro jogador vendo (se der): a corrida, o golpe e o rastro aparecem para ele.

## Como ficou no jogo (o que a prévia não diz)
- Mirando o chão mais perto que a distância, a corrida encurta até lá (mínimo de 1 bloco).
- O golpe do espadão sai 2 ticks depois da freada (as outras armas, 1) e quem está no caminho leva na passagem.
- O escudo na outra mão manda na forma, seja qual for a arma da mão direita.
- Clique durante a recuperação não fica guardado: o golpe comum só sai depois dela.
- Se o cliente não avisar que chegou em 40 ticks além do previsto, a corrida acaba sem golpe.
