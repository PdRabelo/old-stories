# Ficha: Iai do Vão (`champion_iai`)

> Status: aprovada em 2026-12-17 (B, pilar continua protegendo) | segunda prévia aprovada e
> instalada em 2026-12-17, sem teste no jogo | R5 parte 2, efeito 8 de docs/CAMPEAO_REFORMA.md

## Conceito
- **Uma frase:** o mundo prende a respiração por seis notas, e um único traço branco corta tudo, menos o círculo onde
  ele está.
- **Quem:** o Campeão Caído, fase 3 (abre a fase, depois a cada 25 s). Golpe de mob: sem `skill()`; o JSON do mob
  aponta os ids (`boss.moves.iai.fx`, `hits[].hit_fx`).
- **Papel em combate:** exame da luta. Duas saídas honestas: entrar no círculo de 2 blocos ou rolar na sexta nota. O
  efeito tem que dizer **onde** é seguro e **quando** vem, para quem ouve e para quem joga sem som.
- **Momento-assinatura:** a sexta marca acende, o escuro some e a linha branca atravessa a arena inteira na altura do
  peito, de parede a parede; um instante de silêncio (0,3 s); só então o baque e a cinza.

### Propostas
- **A, "silêncio":** escurecer, círculo liso e o traço. Sóbrio, mas o tempo do corte só existe no ouvido.
- **B, "seis notas" (recomendada):** o mesmo, e o círculo no chão tem **seis marcas**; cada nota da caixinha acende
  uma. A sexta é o corte. Onde e quando ficam no mesmo desenho, e quem olha para ele já olha para o lugar seguro.
- **C, "o Vão fecha":** uma parede de escuridão encolhe de 24 até 2 blocos a cada nota e empurra o jogador para ele.
  Dramático, mas cega a arena, esconde a saída de rolar e faz parecer que a parede é que machuca.

## Jogo
Dano 2,2, alcance 24, raio seguro 2, corte no tick 62, 100 ticks no total e recarga 500 não mudam. Só o silêncio da
trilha estica do tick 62 para o 68 (`silence_to_tick`), para o instante entre o corte e o baque ficar vazio.

**Regra confirmada (manter):** hoje o corte exige linha de visão, então **ficar atrás de um pilar também salva**. A ficha do
campeão só previa as duas saídas (círculo e rolar).
- **Manter (recomendado):** o pilar é leitura natural de um corte, e a arena já usa pilares no ricochete e no salto.
- Tirar: o corte atravessa o pilar, como a ficha original dizia. É uma condição no Java (`GeoRpgMob`, o teste de
  visão do impacto quando o golpe tem `iai`).

## Linha do tempo
Ticks do golpe instalado (`IAI` em `fallen_champion.py`). O módulo importa esses tempos; não repete números.

| Tick | Animação | Visual | Som |
|---|---|---|---|
| 8-10 | embainha | `champion_iai_circle` nasce: anel fino de luz fria abrindo até **2 blocos** exatos, seis marcas apagadas na borda; a tela começa a escurecer pelas beiradas | clique da bainha (tick 10); a trilha para |
| 14, 24, 34, 44, 53 | imóvel, mão no punho | a cada nota **uma marca acende** e o anel dá um pulso curto; as beiradas escurecem mais um degrau | notas 1 a 5 (já existem) e o coração entre elas |
| 54-61 | imóvel | o círculo fica firme, cinco marcas acesas e a sexta vazia; poeira e cinza param de cair perto dele | nada |
| **62** | o saque | `champion_iai_cut`: a sexta marca acende, o escuro some de uma vez e **um plano branco fino na altura do peito** cobre a arena de 2 a 24 blocos por 3 ticks (visto de dentro dele, é uma linha de parede a parede); na tela, um traço diagonal. O rastro da lâmina da fase 3 sai junto | a sexta nota e o corte seco, juntos |
| 62, em quem levou | | `champion_iai_hit`: uma linha branca no corpo, que 6 ticks depois se abre em faíscas e Mácula | o estalo do acerto, junto com o visual |
| 68 | de costas | o peso chega atrasado: tremor curto | baque grave |
| 68-100 | de costas, imóvel: a janela | cinza caindo devagar na arena toda; o círculo já apagou (a janela é livre) | volta da trilha |

## Visual
- **`essential`:** o anel, as seis marcas, o plano do corte, a linha no corpo de quem levou.
- **Enfeite:** escurecimento, traço na tela, cinza, faíscas, rastro.
- **O escuro não pode comer a leitura:** ele vai só nas beiradas (vinheta), com um véu central leve (no máximo ~15%).
  O círculo e as marcas são somados (brilham) e o campeão fica no meio do quadro de quem olha para ele.
- **Cor:** o único momento da luta **sem violeta**. Anel e marcas em azul-acinzentado pálido, corte branco puro: é a
  técnica do homem, não da Mácula. O violeta volta no acerto e na cinza.
- **O raio do desenho é o raio do jogo:** 2 blocos, lido do `safe_radius`. O jogo mede pelo centro do corpo; a borda
  de dentro do anel marca esse limite.
- **Texturas novas:** anel com seis encaixes, seis marcas acesas, traço diagonal da tela (3 quadros: nasce, inteiro,
  some), floco de cinza se o atual não servir.
- **Orçamento:** pico na cinza, ~300 partículas.
- **Avisos aceitos de propósito:** um clarão fraco (alfa ~0,25) no tick 62, marcado `flash` ("reduzir clarões"
  corta). O traço e o plano são finos e continuam.

## Som (sai o vanilla: `equip_chain` e `attack.sweep`)
| Som | Receita | Quando |
|---|---|---|
| clique da bainha | receita `blade`, tipo novo `sheath`: aço correndo curto e o encaixe | tick 10 |
| o corte | receita `blade`, tipo novo `iai`: seco, muito curto, quase sem cauda | tick 62 |
| baque atrasado | `impact_heavy`, grave | tick 68 |
| acerto | o acerto do efeito 1, um pouco mais grave | em quem levou, com o visual |

## Lacunas do motor
Nenhuma para a proposta B: o decalque já aceita passes com curva própria (as marcas), a malha `ring` faz o plano, e a
camada `screen` estica textura na tela (o traço). Só a regra do pilar, se mudar, pede Java.

## Teste no jogo
1. Fase 3: o primeiro golpe é o Iai. De longe (20 blocos), as marcas se contam sem esforço?
2. Dentro do círculo, com os pés na borda de dentro: sem dano. Um passo fora: dano.
3. Com o som desligado, rolar na sexta marca.
4. Atrás de um pilar (conforme a regra escolhida).
5. Matá-lo ou trocar de fase no meio: o círculo e o escuro somem na hora.
6. `/osfx claroes reduzir`, `/osfx tremor 0`, `/osfx qualidade baixa`: onde e quando continuam claros. Com shaders.

## Desvios da prévia (2026-12-17)
A prévia em primeira pessoa (`python -m forge.fx.v2.pov fallen_champion iai champion_iai --phase 3 --dist 10`) mudou
quatro coisas que o cartão visto de cima não mostrava:
- **O plano branco virou uma linha.** Um véu na altura do peito cobria metade da tela de branco. Agora é um aro fino
  em pé, visto de dentro: a 11,5 blocos (para o salão de ~24x24, senão a parede esconde) e outro a 23,5 (lugar aberto).
- **Cada marca ganhou uma chama fina em pé**, e as seis giraram 15 graus: só no chão elas não se contavam de longe, e de
  frente para ele uma cobria o corpo e outra sumia atrás.
- **Escuro próprio** (`iai_dark`), mais fechado que a vinheta comum; o véu do meio ficou em 14%.
- **Rastro próprio do saque** (`champion_iai_blade`), de aço claro sem violeta e sem o som do corte comum.
- Não foi feito: a poeira parando de cair perto do círculo (não há poeira constante na arena para parar).
- Aviso aceito: o traço na tela não é `flash`; com "reduzir clarões" o QA mede zero transições fortes.

## Segunda prévia (2026-12-17, parecer do usuário sobre a primeira)
Parecer: carga aprovada ("muito impactantes"); **não dava para ver se o golpe era para a frente, para o lado ou em
volta**; o golpe quase não tinha som perto da carga; a paleta clara parecia cortante mas destoava das trevas. Valem no
lugar do que está acima:
- **Forma, antes:** a cada nota as rachaduras da Mácula correm mais longe pelo chão para todos os lados, até os 24
  blocos, e param na borda do anel: o círculo é a única ilha limpa.
- **Forma, no corte:** uma foice negra de gume claro dá a volta completa em 4 ticks (da esquerda para a direita dele,
  como a espada), o horizonte acende em volta e o traço na tela é um arco, não uma reta. O dano continua todo no tick 62.
- **Forma, depois:** talhos em arco riscados no chão em volta dele, que somem em ~3,5 s, e o chão levantando em anel da
  borda segura até 11 blocos (só visual: não é outro golpe).
- **Som:** o ar puxado nos 9 ticks antes; no tick 62, dois arquivos somados (gume: estalo, ar dando a volta, aço escuro;
  peso: queda grave e acorde em Ré, o tom da caixinha, sujo); no 68, baque duplo com pedra caindo. Na mixagem da prévia a
  carga fica em −16 a −18 LUFS e o corte em −11,6 (antes o corte ficava abaixo da carga).
- **Paleta:** negro e violeta; o quase branco (`#f3e4ff`) só no fio, com halo violeta e sombra negra dos dois lados. No
  corte a tela **apaga** em vez de clarear (zero transições fortes de luz no QA).

## Som final (2026-12-27, instalado; vale mais que as linhas de som acima)
A carga (bainha, coração, as seis notas de 440 a 220 Hz) é a aprovada em 17/12, mais baixa. O golpe é novo, do pedido de 25/12: "mais trovão, as pedras, um
grave quase como um 808".

| Tick | Som | O que é |
|---|---|---|
| 10 | `champion_iai_sheath` | a bainha, de 17/12 |
| 14, 24, 34, 44, 53, 62 | `champion_iai_1` a `_6` | caixinha (`receitas/champion_iai.notas`); as cinco primeiras crescem e morrem no tick 60 |
| 19, 29, 39, 49 | `champion_iai_heart` | o mesmo coração da luta, 7 dB mais baixo |
| 53 a 60 | `champion_iai_inhale` | o ar puxado, que some no tick 60 |
| 60 a 62 | nada | silêncio: é ele que faz o golpe parecer grande |
| 62 | `champion_iai_cut` + `champion_iai_weight` | lâmina enorme (aço a 0,68 da velocidade) e o soco grave junto |
| 68 | `champion_iai_boom` + `champion_iai_sub` | trovão real com as pedras do salão, e o 808 inteiro |
| 94 | volta da trilha | `silence_to_tick`; antes era 68 e a música tapava o baque |
