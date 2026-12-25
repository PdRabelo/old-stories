# Ficha: Golpe Esmagador (`crushing_blow`), G1 do Guerreiro

> **Sons, versão 2 (2026-12-24): em prévia, não instalados.** O usuário achou os da primeira "meio paias" no jogo: saíam iguais ao golpe pesado
> e abafados. Receita `crushing`, um som por arma (o machado, a lança e as armas curtas não tinham o seu); `crushing_blow_stab` é novo.
>
> Status: **visual, animação e sons aprovados; instalada em 2026-12-22; o Java compila, aguarda teste no jogo** | regras de `docs/CLASSE_GUERREIRO.md` §4 (aprovadas); aqui se
> decide o tempo, a leitura, o visual, o som, o Java que falta e três correções à spec (seção "Decidido")

## Conceito
- **Uma frase:** o Guerreiro ergue a arma, segura meio segundo e descarrega tudo num golpe que cada arma dá do seu jeito.
- **Quem conjura:** Guerreiro (tronco, sem pré-requisito). **Barra:** posição 2, já na barra da classe.
- **Fantasia:** peso e intenção. Aço, poeira, pedra e sangue vermelho; nenhuma cor de magia (G5).
- **Papel em combate:** o golpe que você guarda para a janela do mob. Preparo longo, dano alto, efeito da arma garantido.
- **Momento-assinatura: o corpo trava e o chão continua.** No impacto o Guerreiro fica cravado, imóvel por 4 ticks, e só
  o que ele soltou se mexe: a rachadura corre, o anel abre, o sangue espirra.

## O que separa do golpe pesado
O pesado já ergue o chão no espadão e na maça. Se a skill for "o pesado maior", ninguém nota que usou uma skill. Então:
- o **preparo** é próprio: a arma sobe até o alto e um brilho de aço corre do punho à ponta no tick 8;
- a **marca no chão fica** 3 s (a do pesado some em meio segundo);
- o **alcance** passa do da arma em quase todas as formas.

## Jogo

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Preparo (ticks) | 10 | 10 | 9 | 9 | 8 |
| Potência, × o pesado da arma | 1,3 | 1,45 | 1,6 | 1,75 | 1,9 |
| Stamina | 25 | 25 | 27 | 27 | 30 |
| Recarga (ticks) | 200 | 190 | 180 | 170 | 160 |
| Marco | | | área 30% maior | | efeito da arma em dobro |

- **Preparo:** anda a 50%. Levar dano não corta; atordoar, derrubar ou empurrão forte corta.
- **Finta:** a esquiva cancela o preparo sem custo nenhum: o motor só cobra stamina e recarga quando o golpe sai.
- **Direção:** a da mira no tick do impacto. Dá para corrigir a mira durante o preparo.
- **Recuperação:** 12 ticks, a esquiva corta desde o primeiro. Velocidade de ataque não encurta o preparo; o rank, sim.
- Conta como golpe de skill para o Segundo Fôlego e interrompe o preparo de mob `small`, como o pesado.

### Formas pela arma (G7)

| Arma | O golpe | Área (R1 → R3) | Potência R1 → R5 | Efeito | R5 |
|---|---|---|---|---|---|
| Espada | um passo e corte vertical; abre uma fenda fina | linha 1 × 5 → 1,3 × 6,5 | 286 → 418% | sangramento garantido | dura 6 s em vez de 3 |
| Espadão | de cima, racha o chão; a rachadura corre | linha 2 × 7 → 2,6 × 9 | 416 → 608% | derruba e empurra 3 | fica caído 20 ticks em vez de 10 |
| Machado | crava, e 6 ticks depois arranca | arco 45° × 4,2 → 60° × 5,5, 1 alvo | 2 × 182 → 2 × 266% | 1 acúmulo por impacto | 2 por impacto |
| Maça | pulo curto, martelada em volta de si | círculo 3,5 → 4,5 | 312 → 456% | atordoa 20 ticks | 40 ticks |
| Lança | avança 2 e atravessa a fila | linha 1 × 6,5 → 1,3 × 8,5, até 5 | 260 → 380% | ignora 60% da defesa | ignora 90% |
| Adaga | a estocada do pesado | a do pesado | 260 → 380%, ×1,5 pelas costas | crítico garantido | bônus de crítico em dobro |
| Adagas duplas | o corte em X do pesado | a do pesado | 280 → 408% somando as duas mãos | crítico garantido na principal | bônus de crítico em dobro |
| Katar | as três estocadas do pesado | a do pesado | 351 → 513% somando as três | 3 rachaduras na armadura | 6 (até o teto da arma) |

- **Machado:** o segundo impacto vai no mesmo alvo, se ele estiver vivo e a até 5,5 blocos. Errou o primeiro, não há
  segundo: a arma não cravou em nada.
- **Espadão:** a rachadura corre a 1,4 bloco por tick e **cada alvo leva o dano quando ela passa por ele**. Corre no plano,
  sobe e desce 1 bloco, para em parede ou buraco.
- **Maça:** o pulo é só da animação; a câmera e a posição não saem do lugar.
- Atordoar, derrubar e empurrar seguem o porte do mob e os retornos decrescentes do corpo a corpo.

## Linha do tempo (rank 1)

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| preparo | 0–9 | 50% da velocidade; esquiva cancela de graça | a arma sobe ao alto; poeira se junta aos pés; **brilho corre pela lâmina no tick 8** (`essential`) | couro e metal se retesando; esforço no tick 6 |
| impacto | 10 | paga stamina e recarga; dano e efeito | o corpo trava 4 ticks; a forma da arma (abaixo, `essential`); tremor | o pesado da arma + estrondo da forma |
| consequência | 11–16 | espadão: a rachadura fere até o tick 15; machado: arranca no 16 | a rachadura corre; o segundo jorro | pedra partindo; rasgo |
| recuperação | 11–22 | esquiva corta | levanta a arma devagar | torrões caindo |
| marca | 10–70 | nenhum | a fenda, a estrela ou o sulco fica e some | |

Sem marca no chão antes do golpe: o aviso é a arma erguida, visível para todos.

## Visual por forma

| Arma | No impacto | A marca (3 s) |
|---|---|---|
| Espada | uma linha reta de faíscas claras rente ao chão, num tick só | fenda fina e reta, do pé até o fim do alcance |
| Espadão | as bordas do chão se abrem para os dois lados atrás da ponta da rachadura; torrões e cortina baixa de poeira | rachadura larga em zigue-zague, com ramos |
| Machado | lascas vermelhas para dentro na cravada; jorro maior, puxado para o Guerreiro, na arrancada | respingo no chão, sob o alvo |
| Maça | anel de poeira que abre do pé até o raio exato; o chão pula num anel baixo | rachadura em estrela, até a borda da área |
| Lança | um rastro reto de vento da ponta ao fim da linha; o alvo da frente sobe um palmo | dois riscos de arrasto dos pés |
| Adaga, adagas duplas, katar | o acerto pesado da arma, com o rastro mais claro | nenhuma |

- **`essential`:** o brilho do preparo e, em cada forma, o que desenha a área: a linha, a rachadura, o anel ou o rastro.
- **Diferente do Tremor do Elementalista:** lá uma onda de blocos sobe, larga; aqui o chão **abre**, estreito, com pouca
  altura (até 0,25 bloco no espadão e na maça).
- **Chão erguido:** só pelo `ground_wave` com o bloco de verdade. A spec falava em block displays, mas a forja os proíbe.
- **Primeira pessoa:** a poeira do preparo não passa do joelho; nada nasce entre a câmera e a mira.
- **Tremor:** forte só no espadão e na maça; leve nas outras. Sem clarão de tela.
- **Texturas novas:** `fx/cleave_line`, `fx/cleave_rift`, `fx/cleave_star`, `fx/blood_splat`; reaproveita `dust_puff`,
  `stone_chip`, `steel_spark` e `thrust_streak`.
- **Orçamento:** menos de 350 partículas vivas na pior forma (espadão).

## Animação do jogador (forja `melee`)
Preparo e golpe num arquivo só por forma, casados ao `CONST`: espada, espadão, machado (cravar e arrancar), maça e lança.
Adaga, adagas duplas e katar ganham só o preparo e emendam no pesado que já existe. Prévia igual à da Investida: vídeo com
som, câmera lenta e folha por arma.

## Som

| Som | De onde sai | Quando | Variantes |
|---|---|---|---|
| `crushing_blow_ready` | nova: couro e metal se retesando, curto e baixo | tick 0 | 4 |
| acerto | o pesado instalado da arma (`melee_heavy_<família>`, versão B) | impacto | as que existem |
| `crushing_blow_rift` | nova: pedra partindo em sequência, afastando-se | espadão, ticks 10–15 | 4 |
| `crushing_blow_ring` | nova: baque largo e torrões caindo | maça, tick 10 | 4 |
| `crushing_blow_cleave` | nova: um risco seco no chão | espada, tick 10 | 4 |
| `crushing_blow_rip` | nova: rasgo e estalo de madeira | machado, tick 16 | 4 |

Todas com gravação do jogo por baixo (a versão B, que foi a escolhida nas armas), ataque preservado e nada de tom que
desliza (lições de 2026-12-22). O que é pedra ou terra usa gravação de bloco como base, não só síntese.

## Lacunas do motor
**As mesmas da Investida** (escritas uma vez, para as duas): `weapon_strike`, `forms`, animação de skill, aviso de stamina.

**Só desta skill, tudo dentro do `weapon_strike`:**
1. potência relativa ao pesado da família;
2. efeito da arma garantido, com multiplicador;
3. dano que viaja: a forma `line` com velocidade (o Arrastão usa depois);
4. segundo impacto no mesmo alvo, com atraso;
5. pausa no impacto com número próprio (hoje só existem leve e pesado).

## Como ficou (2026-12-22)
O golpe é o evento novo `windup_strike` (`FORJA_EFEITOS_V2.md`, "Skills corporais"), não um pedaço do `weapon_strike`:
começa junto com a conjuração, e o `weapon_strike` é um golpe de um tick só. Escolhas que a ficha não dizia:
- **Rank 3 nas armas do pesado** (adaga, adagas duplas, katar): a área do pesado também cresce 30%, senão o marco não
  daria nada a elas.
- **Empurrão forte** = 0,7 bloco por tick ou mais (`body.break_push`); o soco comum de um mob fica perto de 0,55.
- **DES encurta o preparo** (`cast_speed`), como em toda conjuração. A animação acompanha.
- **Espada e espadão no chão:** a linha segue degrau de 1 bloco e para em parede ou buraco; a marca encolhe junto.
- A pausa no impacto está escrita na animação; o golpe da skill não usa a pausa do corpo a corpo.
- Avisos do QA aceitos: `_glint` e `_axe_stain` sem camada `essential` do tipo que ele conta (o brilho é uma luz
  `essential`; o respingo é enfeite).

## Decidido (usuário, 2026-12-22: três correções à spec)
1. **Potência relativa ao pesado.** A spec dá 250% no rank 1 para todas. O pesado, que é grátis, já dá 320% no espadão,
   270% na katar e 240% na maça (que na skill cairia para 212%): nessas três a skill bateria **menos** que o golpe comum.
   Proposta: 1,3× a 1,9× o pesado de cada arma. Some o ×0,85 da maça; o machado divide o total em dois impactos iguais.
2. **Alcances.** Os da spec são de antes de 2026-12-21, quando o alcance das armas subiu. A linha de 4 da espada ficaria
   mais curta que a estocada comum (4,8). Proposta: a coluna "Área" acima.
3. **Voz.** A spec pede um grunhido. A forja só sintetiza material, não voz, e gravação de aldeão ou zumbi soaria errado.
   Proposta: sem voz agora, só o esforço no couro e no metal.

## Teste no jogo
1. Espada sem mob: arma ao alto por meio segundo, brilho, corte, fenda de 5 blocos. 25 de stamina, 10 s de recarga.
2. Esquivar no preparo: nada é cobrado e a skill pode sair de novo em seguida.
3. Levar um golpe no preparo: não corta. Atordoado: corta.
4. Espadão numa fila de mobs: levam dano um depois do outro, conforme a rachadura chega; todos são empurrados.
5. Machado: dois números de dano e dois acúmulos. Matar no primeiro impacto não trava nem dá erro.
6. Maça cercado por mobs: todos no anel atordoam; quem está um passo fora do anel, não.
7. Lança: atravessa cinco em fila.
8. Mesmo mob, skill e pesado com cada arma: a skill bate mais em todas.
9. Nível de DES alto: o preparo encurta e a arma continua batendo junto com o dano.
10. Atordoar com o rank 5 na maça (2 s) e ver o bônus de crítico da adaga dobrar.
11. Outro jogador vendo: preparo, brilho, rastro e golpe nos mesmos tempos.
12. Degrau, parede e beira de buraco com o espadão; `/osfx qualidade baixa` e `/osfx tremor 0`: a área continua legível.
