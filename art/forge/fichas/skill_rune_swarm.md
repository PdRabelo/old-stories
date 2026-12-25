# Ficha: Enxame Rúnico (`rune_swarm`)

> Status: visual e sons aprovados (acerto `talho`); **instalada em 2026-12-25** com o Java. Compila (`javac` direto) e o JSON passa no codec; sem teste no jogo.

## Conceito
- **Uma frase:** setas de runa se abrem em leque às costas do Mago e voam sozinhas, em curva, cada uma num mob.
- **Quem conjura:** Mago, ramo arcano. **Árvore:** ← Explosão Arcana 1 (proposta). **Barra:** o jogador monta a dele.
- **Papel em combate:** dano garantido e espalhado, **andando**. É o que o Mago usa fugindo, já que não esquiva.
- **Diferente de:** Projétil Arcano (reto, exige mira, um alvo) e Linha de Ley (parado, posicionar). Aqui a mira só diz a região.
- **Momento-assinatura:** as setas entram em curva pelas beiras da tela e se fecham sobre os alvos, uma atrás da outra.

## Jogo

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Setas | 5 | 5 | 6 | 7 | 8 |
| Dano por seta (% do Poder Mágico) | 16 | 17 | 16 | 15 | 15 |
| Total, todas no mesmo mob | 80 | 85 | 96 | 105 | 120 |
| Alcance (blocos) | 10 | 11 | 12 | 13 | 14 |
| Mana | 16 | 17 | 18 | 19 | 20 |
| Recarga (s) | 8 | 8 | 7,5 | 7,5 | 7 |

- **Alvos:** mobs que você vê, a até 35 graus da mira, o mais perto da mira primeiro. As setas se repartem uma a uma entre eles; com um mob
  só, vão todas nele. Sem alvo, voam retas até o alcance.
- **R3:** seta cujo alvo morreu no caminho procura outro. **R5:** a última seta é a runa mestra: bate em dobro (total 135 %).
- Conjura em 0,4 s andando normal; dano interrompe. Parede para a seta. Tipo de dano sem janela de proteção (senão as setas se anulam).

## Linha do tempo

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| leque | 0–8 | conjura | as setas surgem uma a uma em arco nas costas (`essential`) | folhas de papel abrindo |
| revoada | 8 + 2 por seta | cada seta sai e persegue | seta fina com fio violeta longo, em curva (`essential`) | um bater de folha por seta, baixo |
| acerto | cada chegada | dano | lascas pequenas; a mestra, maior | toque seco e curto |

## Como ficou no motor
- Evento `swarm` (`spell/Swarm`) e entidade `SwarmDart`: espera no leque junto do conjurador e voa pela conta de `flight()`, igual nos dois lados.
- Tipo de dano `oldstories:swarm`, sem janela de proteção e sem empurrão. `free_walk`: conjura sem a lentidão.

## Teste no jogo
Um mob, três mobs, cinco mobs; correndo de costas para o grupo (nada sai para trás); alvo que morre no meio (R3); alvo atrás de parede;
jogador e NPC na mira nunca viram alvo; som das oito setas juntas não pode chiar.
