# Ficha: Ritos do Campeão (`champion_rites`)

> Status: 1ª versão jogada em 2026-12-25; o fim (espada e fita) e os espinhos da possessão foram refeitos no mesmo dia, sem teste no
> jogo | R5 parte 2, efeito 9 de docs/CAMPEAO_REFORMA.md
> Aprovação delegada: o usuário pediu a finalização inteira; as decisões e o porquê estão no fim.

## Conceito
- **Uma frase:** a Mácula vem de baixo e puxa para cima; no fim, o mesmo fio a leva embora pelo alto e o que sobra é
  cinza, silêncio e uma fita azul.
- **Quem:** o Campeão Caído e a sombra dele, nos quatro momentos em que a luta **muda**: possessão (fase 1 → 2), vão
  (2 → 3), fim ajoelhado e a sombra arrancada.
- **Papel em combate:** nenhum golpe. Os dois estouros empurram (4 blocos), e o desenho tem que dizer o raio; o resto
  é cena. Ninguém pode levar dano sem ver de onde.
- **Momento-assinatura:** no vão, uma lâmina de escuridão fecha como íris em volta dele, o ar para, e uma fenda negra de
  pé, com fio de navalha aceso, se abre onde os dois eram um só.

### Propostas
- **A, "fumaça e clarão":** as partículas de hoje, melhores. Descartada: é troca de número, não de linguagem.
- **B, "de baixo para cima" (escolhida):** um fio só amarra os quatro. A mesma regra física ao contrário (o que se solta
  sobe) na possessão, no vão e na arrancada; no fim ela para, e tudo volta a **cair**: a cinza e a fita. A luta inteira
  ensina a regra para o último segundo quebrá-la.
- **C, "portal":** um rasgo no céu do salão puxa tudo. Grande, mas promete uma cena que a história do Ato 1 não paga.

## Linha do tempo (ticks da animação)
| Momento | Tick | Visual | Som |
|---|---|---|---|
| Possessão (60) | 5 | o buraco negro abre atrás dele, calado; a poeira do chão escorre para dentro | pedra roçando por baixo |
| | 13, 21, 29 | rasgo e duas cavadas: chão de verdade levanta, rachaduras avançam, a garra e a lâmina dela deixam rastro | pedra que racha, cada vez mais perto |
| | 38 a 47 | fiapos compridos sobem do buraco; as beiradas da tela fecham | o ar entrando |
| | **50** | uma coroa de braços de tinta rompe em volta dos dois até o raio do empurrão | o estalo |
| Vão (70) | 2 a 33 | as lâminas da íris fecham no chão, os fiapos são puxados do corpo dele | tecido e aço esticando |
| | **34** | a fenda negra em pé, vidro, o chão partido em dois; o empurrão | o rasgo seco |
| | 69 | ela se solta (o Java já fazia) | |
| Fim (108 + a pose) | 11 | ele falha e apoia a espada no chão como bengala: a ponta risca a pedra | ponta de aço na pedra |
| | 24 a 32 | junta as mãos no punho e levanta a espada | a respiração dele, do começo ao fim |
| | **34** | crava com o peso do corpo e cai em um joelho: racha a laje, saia de poeira, lascas, o maior tremor da cena | aço entrando na pedra |
| | 45 a 54 | tenta se levantar pela espada, treme, não consegue: os dois joelhos | armadura e pedra |
| | 60 | o nó se desfaz; **a fita azul da espada** escorrega do punho, cai em S e pousa na frente dele | pano |
| | 98 | a mão esquerda vai até a fita e pousa no chão ao lado; "...ela tinha uma fita azul." | a manopla no chão |
| Arrancada (38) | 2 a 27 | três fios de marionete descem do alto, enganchem nela e puxam em três trancos | corda tesa |
| | 28 a 34 | ela estica numa coluna preta e some numa fenda que fecha acima | o puxão e o fecho |

## Visual
- **`essential`:** o buraco, a coroa, a íris, a fenda, a onda de chão do rasgo, os fios, a fita.
- **Enfeite:** gotas, faíscas, névoa, lascas, vinheta, tremor.
- **Cor:** a da família: corpo negro-violeta, claro só no fio. A fita azul (`#8fb4e6`) é a **única** cor da luta que não é
  aço nem violeta.
- **Texturas novas:** `rite_pool`, `rite_pool_rim`, `rite_cracks`, `rite_star` (rachas finas de laje), `rite_iris` (folha polar) e os
  sprites `rite_slit`, `rite_strand`. A fita **não é partícula**: são sete ossos do modelo (`fita_0..6`), com a queda simulada na forja
  (`fall_of_ribbon` em `mobs/fallen_champion.py`: peso, ar que segura a face e não o fio, chão que a amassa).

## Som
Nove eventos próprios (`champion_possess_*`, `champion_void_*`, `champion_kneel_*`, `champion_torn_*`), em camadas de
gravação CC0 (receita `art/forge/sound/receitas/champion_rites.py`). **Divisão de papéis com a reforma dos sons:** aqui fica
a *matéria* (pedra, ar, vidro, aço, pano); voz e corpo são os `mob_fallen_champion_*` e `mob_champion_shade_*`, que
tocam por cima quando aquela sessão for aprovada.

## O que o Java ganhou
- `boss.phases[].fx`, `boss.defeat.fx`, `minion.vanish_fx`, `minion.wake_fx`: linhas do tempo de efeito fora de golpe, no mesmo
  formato dos golpes (`FxCue`).
- `minion.vanish_anim` + `vanish_ticks`: a saída com animação; enquanto dura ela não anda, não bate e não leva dano.
- `stagger.hit_fx` e `stagger.stun_fx`: o encaixe do atordoamento (usado pelo efeito 10).

## Decisões tomadas no lugar do usuário
1. **A fita azul cai de verdade.** A última fala é "...ela tinha uma fita azul"; mostrar a fita só nesse instante dá ao
   texto um lugar no mundo. Ela está amarrada na espada a luta inteira, então quem a viu balançar a reconhece no chão.
2. **A sombra não explode: é puxada.** D2 (ela nunca morre). Três trancos e uma coluna preta que some para cima dizem
   "alguém a levou", que é o gancho da história.
3. **Nada de clarão branco no vão.** O branco é do Iai, que abre a fase 3 logo depois; gastar o branco aqui apagaria o
   dele.
4. **Os ids de som das fases viram os do efeito já**, sem esperar o parecer da outra sessão: ali só havia vanilla.

## Desvios da prévia
Três voltas, sempre pela cena em perspectiva (`python -m forge.fx.v2.cena`), que não existia e foi escrita aqui, porque nem o
cartão nem a primeira pessoa mostravam um rito de corpo inteiro:
- fiapos girando ao acaso viraram "porco-espinho" → `roll=False` em todo sprite comprido;
- a coroa crescia de altura e virava prato peludo → espinhos nascem inteiros e se desfazem em lascas;
- a íris como decalque ladrilhava → malha de anel com textura polar;
- os fios de marionete liam como neon → negros, com um brilho fraco só no tranco.
