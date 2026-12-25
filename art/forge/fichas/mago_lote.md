# Fichas em lote: o que falta do Mago

> Status: **fichas aprovadas pelo usuário em 2026-12-22 (parada 1)**; em produção. Piscar segue as teclas de andar; Esmagar não acontece em chefe (decisões dele) | regras de `docs/CLASSES_MAGO.md` §4 a §6; aqui se decide tempo,
> leitura, visual, som, ícone e as correções à spec. Onde diferir da spec, vale este arquivo. Depois de aprovado, cada skill
> ativa ganha (ou atualiza) a própria `skill_<id>.md`, com o roteiro de teste.

Prontas e fora deste lote: Projétil Arcano, Explosão Arcana, Bola de Fogo, Lâmina de Vento, Queimando, Incêndio.

## Correções à spec (valem para o lote)

1. **Prender não encadeia para sempre.** Bolha, Tremor e Redemoinho deixam No ar; em sequência, um mob comum passaria 8 s sem
   agir. O No ar entra nos retornos decrescentes que o atordoamento já usa (`stun_returns`: 100%, 50%, 25%, janela de 5 s).
2. **Chefe nunca fica No ar.** Vale a lista que já existe (`unmovable_mobs` e porte `boss`): leva o dano, o Molhado e, na
   Bolha, um lento de 1 s. Logo, Esmagar não acontece em chefe; Incêndio e Lamaçal, sim.
3. **Mob de porte `large`** fica No ar pela metade do tempo.
4. **Tremor: No ar de 1 s → 1,5 s.** Com a recarga global de 0,6 s, 1 s não dá tempo de emendar a Lança e fazer o Esmagar.
5. **Lança: segurar tem fim.** Cheia, dá para segurar por mais 3 s; depois ela sai sozinha. A mana é cobrada ao soltar.
6. **Rachado vale para as duas defesas.** O `armor_crack` do katar só tira defesa física, inútil para um Mago sozinho. O Rachado
   é estado próprio (`oldstories:cracked`): −15% de defesa física e de resistência mágica por 5 s. O katar não muda.
7. **Escudo em % do Poder Mágico.** O de hoje (20 + 4 por INT) vira 130 a 180%: 46 de escudo no nível 6, 160 no 20.

## Resumo

| Skill | id | Tipo | Momento-assinatura |
|---|---|---|---|
| Barreira Arcana | `arcane_barrier` | repintura e ranks | a casca de runas estala e os cacos afastam todos |
| Piscar | `arcane_blink` | nova | o corpo fica para trás feito de runas e se desfaz |
| Lança de Pedra | `stone_lance` | refeita, segurar | a lança se monta pedra a pedra acima do ombro |
| Tremor | `tremor` | ranks | a onda de chão que levanta todo mundo da faixa |
| Bolha d'Água | `water_bubble` | nova | o mob boiando dentro da bolha |
| Redemoinho | `whirlwind` | nova | o redemoinho limpo engole o fogo e vira fogo |
| Fluxo de Mana | `mana_flow` | passiva | — |
| Concentração | `concentration` | passiva | — |
| Esmagar | reação | No ar + terra | o mob pregado no chão |
| No ar, Rachado | estados | | |

## Lado arcano (branco e violeta pálido, sem azul; som grave, sem tinido)

### Barreira Arcana (`arcane_barrier`)
A mecânica fica; mudam os números, a cor e o som.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Escudo (% do Poder Mágico) | 130 | 145 | 160 | 170 | 180 |
| Duração (s) | 6 | 6,5 | 7 | 7,5 | 8 |
| Mana | 25 | 25 | 24 | 23 | 22 |
| Recarga (s) | 15 | 14 | 13 | 12 | 12 |

- Instantânea. Só quem deixa a casca **quebrar** ganha o empurrão; se ela expira, não há empurrão.
- **R3:** o empurrão vai de 3 para 4 blocos e joga mais longe. **R5:** quebrar devolve 12 de mana.
- **Visual:** casca no contorno do corpo, com facetas de vidro e runas do mesmo traço do Projétil (`essential`). A cada golpe, só a
  faceta atingida acende. Quanto menos escudo, mais rachada. Na quebra, cacos rúnicos voam até o raio exato do empurrão.
  Em primeira pessoa, quase transparente. O `arcane_legacy.py` é apagado: ela era a última a usá-lo.
- **Som:** um fechar grave de vidro grosso; laço quase inaudível; golpe seco e baixo; a quebra é o som mais alto.
- **Ícone:** a casca facetada, rachada num canto (repintura do atual).

### Piscar (`arcane_blink`)
Some e aparece alguns blocos adiante, no mesmo tick. Não passa por parede.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância (blocos) | 4 | 5 | 6 | 7 | 8 |
| Mana | 40 | 36 | 32 | 28 | 25 |
| Recarga (s) | 20 | 18 | 16 | 14 | 12 |

- **Direção:** a das teclas de andar; parado, para a frente. Dá para fugir de costas sem tirar a mira do mob.
- Sempre no plano. Sobe degrau de 1 bloco, passa por cima de buraco e para antes de parede. Sem lugar para chegar, não sai e
  não cobra. Sem invulnerabilidade e sem dano.
- **R1 e R2:** mob no caminho também para. **R3:** atravessa mobs. **R5:** 2 cargas.
- **Visual:** no lugar de saída fica a silhueta do corpo feita de runas, que se desfaz em 0,4 s (`essential`, também para os
  outros); um fio rúnico fino marca o caminho; na chegada, um selo pequeno abre e fecha sob os pés. Na tela de quem usa, só a
  borda clareia por 3 ticks.
- **Som:** um sopro leve que passa, de ar em movimento, sem batida nem grave. (O "vump" grave soou como uma porrada na parada 2.) Nada do teleporte do Ender.
- **Ícone:** a silhueta em runas de um lado, o corpo saindo do outro.

## Terra (cor do chão do lugar, luz do mundo, nada brilha)

### Lança de Pedra (`stone_lance`)
Segure para arrancar pedras do chão e montar a lança; solte para atirar.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Dano na carga cheia (%) | 110 | 120 | 130 | 133 | 140 |
| Tempo até encher (s) | 1,0 | 0,95 | 0,9 | 0,85 | 0,8 |
| Mana | 14 | 15 | 16 | 17 | 18 |
| Recarga (s) | 4 | 4 | 3,5 | 3,5 | 3,5 |

- **Toque rápido** (mínimo 0,25 s): 40% do dano e 6 blocos. Cresce por igual até a carga cheia: 100% e 10 blocos.
- Andar fica lento; golpe interrompe, como nas outras conjurações; esquivar cancela sem cobrar.
- Atravessa 1 alvo. **R3:** atravessa 2. **R5:** na carga cheia, deixa **Rachado**.
- **Visual:** pedras saem do chão e se encaixam acima do ombro direito: ponta, corpo, cauda (`essential`). O tamanho mostra a
  carga. Cheia, ela trava com um estalo de poeira. Em voo, a lança é um modelo de verdade que gira e aponta para onde vai (hoje é
  uma fita). Crava inclinada no ângulo do voo e esfarela.
- **HUD:** barra de carga sob a mira, com marca no cheio.
- **Som:** pedras encaixando, cada uma mais grave; um "toc" seco no cheio; arremesso pesado; cravada com estilhaço.
- **Ícone:** a lança em diagonal com as últimas pedras chegando (repintura do atual).

### Tremor (`tremor`)
O visual já instalado fica. Entram os ranks, o No ar e o leque.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Dano (%) | 170 | 190 | 210 | 216 | 230 |
| Distância (blocos) | 10 | 11 | 12 | 13 | 14 |
| Mana | 32 | 34 | 36 | 38 | 40 |
| Recarga (s) | 12 | 12 | 11 | 11 | 11 |

- Conjuração de 1 s. Quem a onda levanta fica **No ar** por 1,5 s.
- **R3:** a faixa vai de 3 para 4 blocos de largura. **R5:** o No ar sobe de 1,5 s para 2 s. (Eram três ondas em leque; na parada 2 o usuário achou o rank 5 quebrado.)
- **Visual:** a telegrafia mostra o tamanho do rank. Som e ícone ficam.

### Esmagar (reação: No ar + terra)
Consome o No ar, 60% do Poder Mágico a mais, prega o mob no chão e o atordoa por 0,5 s.
- **Visual:** dois punhos de pedra se fecham no mob e descem com ele; o chão afunda e racha no tamanho do corpo.
- **Som:** pedra contra pedra e um baque surdo. Tem de soar mais alto que a Lança comum: é a recompensa.

## Água

### Bolha d'Água (`water_bubble`)
Uma bolha que sai da mão, engole o primeiro mob e o ergue. No fim, estoura e molha todos em volta.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Preso (s) | 2,0 | 2,25 | 2,5 | 2,75 | 3,0 |
| Estouro (%) | 40 | 45 | 50 | 52 | 55 |
| Raio do estouro (blocos) | 2 | 2,25 | 2,5 | 2,75 | 3 |
| Recarga (s) | 10 | 9,5 | 9 | 9 | 9 |

- Mana 18. Instantânea, alcance 10, voo de 0,7 bloco por tick: lenta, dá para ver chegando.
- O mob preso boia a 1 bloco do chão, sem atacar e sem andar. Bater nele não estoura a bolha; golpe de terra estoura e esmaga.
- O estouro dá o dano e deixa **Molhado** por 8 s. Se não pegar ninguém, estoura onde bateu, com o mesmo efeito.
- **R3:** usar de novo estoura na hora, de graça. **R5:** prende também o mob mais perto do primeiro, a até 3 blocos.
- **Visual:** esfera de água do tamanho do mob, parede ondulando, reflexo claro em cima, bolhinhas subindo dentro (`essential`). A
  água é funda e esverdeada, translúcida, para não parecer escudo arcano. No último meio segundo ela treme. O estouro abre
  uma coroa até o raio exato, com pingos e chão molhado.
- **Som:** um "glup" ao engolir; borbulho abafado; o estouro é água caindo em peso, sem "plim".
- **Ícone:** a bolha com um vulto dentro.

## Ar

### Redemoinho (`whirlwind`)
Um ciclone baixo, parado onde você mirou, que puxa e levanta.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (s) | 4 | 4,5 | 5 | 5,5 | 6 |
| Dano a cada 0,5 s (%) | 12 | 13 | 14 | 14 | 15 |
| Mana | 35 | 36 | 37 | 38 | 40 |
| Recarga (s) | 18 | 17 | 16 | 16 | 16 |

- Conjuração de 0,5 s, alcance 12, raio 2,5, altura 3. O puxão cresce com o rank. Quem está dentro fica **No ar**, com os
  retornos decrescentes: na prática, ~2 s sem agir e depois só o puxão.
- **R3:** anda devagar até o inimigo mais perto. **R5:** raio 3,5.
- **Redemoinho de fogo:** se pega alguém Queimando (ou passa por cima do chão da Bola de Fogo), vira fogo até o fim: dá o Incêndio
  uma vez e põe Queimando em quem entrar.
- **Diferença para o Furacão do Elementalista:** aquele tem 6 blocos de altura, nuvem escura e arranca blocos. Este é baixo, claro,
  rápido e limpo: fitas de ar, poeira do chão, folhas e capim. É a mesma família da Lâmina de Vento.
- **Visual:** duas espirais de ar encaixadas e a saia de poeira no raio exato (`essential`). Em fogo, as fitas viram labaredas somadas
  (o fogo da Bola de Fogo), sem línguas 2D.
- **Som:** o vento aprovado, girando; em fogo, entra o rugido grave, sem estalos.
- **Ícone:** o redemoinho estreito com folhas, na moldura `vento`.

## Passivas

- **Fluxo de Mana** (`mana_flow`): +0,4 / 0,8 / 1,2 / 1,6 / 2,0 de mana por segundo, em combate também. **R5:** depois de 2 s sem
  conjurar, a regeneração dobra. Ícone: fio de runas correndo em volta de uma gota clara.
- **Concentração** (`concentration`): golpe abaixo de 3 / 6 / 9 / 12 / 15% da vida máxima não interrompe; conjura 2 / 4 / 6 / 8 /
  10% mais rápido (vale para a carga da Lança). **R5:** o primeiro golpe que interromperia, em cada conjuração, não interrompe.
  Ícone: um olho calmo dentro de um círculo de runas.

## Estados
- **No ar** (`oldstories:airborne`): não ataca nem anda, cai devagar no fim. Corpo: fiapos de ar por baixo dos pés, poucos.
  Ícone: seta de vento para cima sob um vulto.
- **Rachado** (`oldstories:cracked`): correção 6. Corpo: rachaduras escuras na pele, sem partícula. Ícone: placa partida.

## Java novo (um agente só; genérico e em JSON)
1. Conjuração que se segura (`charge`): apertar e soltar, dano, alcance e efeito pela carga, barra no HUD.
2. Teleporte (`blink`), com a direção das teclas mandada pelo cliente.
3. Captura (`capture`): projétil que prende o alvo; recast que estoura; segundo alvo.
4. Estados No ar e Rachado, com os retornos decrescentes e as listas de chefe.
5. Várias zonas na mesma skill (era o leque do Tremor, que saiu na parada 2) e zona que troca de visual (redemoinho de fogo).
6. Barreira: mana de volta na quebra e casca que mostra o quanto falta.
7. Passivas: regeneração parado, primeira interrupção perdoada.
8. Malha que aponta para onde o projétil vai (a Lança), com o espelho na prévia.

## Execução depois da aprovação
1. Em paralelo, um agente para cada: **arcano** (Barreira, Piscar), **terra** (Lança, Tremor, Esmagar, Rachado), **água e ar** (Bolha,
   Redemoinho, No ar), **ícones** (6 de skill, 2 de estado e as 2 repinturas), **Java**.
2. O Java só entra nos arquivos comuns depois que o lote do Guerreiro terminar neles: as duas sessões usam a mesma pasta.
3. **Parada 2:** uma página com todos os vídeos com som e os ícones.
4. Correções, instalação, `javac` do projeto, números pelo codec, calculadora da C3 com os números finais. Commit se pedido.
5. A barra sugerida do Mago (Projétil, Explosão, Barreira) não muda.
