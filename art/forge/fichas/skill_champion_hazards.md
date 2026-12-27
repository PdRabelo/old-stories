# Ficha: Perigos do Campeão (`champion_hazards`)

> Status: aprovada em 2026-12-10 | prévia aprovada e instalada em 2026-12-17, sem teste no jogo |, R5 parte 2, efeitos 2 a 7 de docs/CAMPEAO_REFORMA.md (o usuário pediu "próximos":
> uma ficha só para os seis)
> 2026-12-26: a linha, a cruz, a cicatriz, a meia-lua, o passo, a fenda e o pouso foram refeitos em `champion_rift`, `champion_wind` e `champion_quake` (docs/CAMPEAO_REFORMA.md, "Parecer do jogo, 2ª volta"). Deste módulo só segue em uso a linha do mergulho da sombra, aprovada.

## Conceito
- **Uma frase:** tudo o que o campeão deixa no mundo depois do golpe (a linha do corte atrasado, as meias-luas de
  vento, as fendas, as cicatrizes no ar, a cruz e o pouso do salto) se lê de longe antes de doer e estoura com peso
  quando dói, na mesma família do efeito 1 (aço por fase, Mácula subindo).
- **Quem:** o Campeão Caído (e o mergulho da Sombra, que usa a mesma linha). Golpe de mob: sem `skill()`; o JSON do
  mob aponta os ids (`line_marker.fx`, `line_hits[].fx`, `projectiles[].fx`/`end_fx`, `fissures[].launch_fx`/`fx`,
  `scars[].fx`/`blast_fx`, `leap.land_fx`, `boss.moves.<golpe>.fx`).
- **Papel em combate:** telegrafia. Cada perigo mostra **onde** vai doer e **quando** (o risco acende mais perto do
  corte, a cicatriz pulsa mais rápido antes de estourar), e o estouro confirma.
- **Momento-assinatura:** a cruz da fase 2: dois riscos violeta no chão que se cruzam embaixo do jogador, acendem juntos
  e explodem num X de fumaça e estilhaços.
- **Família visual (a do efeito 1):** fase 1 aço claro e poeira; fase 2 borda violeta; fase 3 escuro com brasas. "{phase}"
  nos ids.

## Jogo
Nenhum número de jogo muda (dano, alcance, velocidade, tempos continuam no JSON). Os efeitos leem os ticks que já
existem. Sons e partículas vanilla desses perigos saem (regra 2 da reforma).

## Linha do tempo (ticks dos golpes instalados)

| Perigo | Golpe (ticks) | Antes de doer (telegrafia) | Quando dói | Depois |
|---|---|---|---|---|
| **2. corte atrasado** | `delayed_cut`: trava 14, passo 18-22, corte 32; `pillar_ricochet`: 7 / 9-13 / 23; mergulho da sombra `dive_cut`: 11 / 14-18 / 18 | `champion_line_risk_N`: um risco fino no chão ao longo da linha, que nasce quando ela trava e vai se abrindo e acendendo até o corte (o fim do efeito cai **no tick do corte**, qualquer que seja a espera) | `champion_line_cut_N`: o rasgo corre pela linha, trecho a trecho (1 tick por bloco): lâmina de luz rente ao chão, faíscas, poeira levantando dos dois lados | a cicatriz no chão some em ~2 s |
| passo-relâmpago | o mesmo, durante o passo | — | `champion_dash_N` (preso a ele): fita na altura do peito pelo caminho, poeira levantada atrás dos pés, fiapos nas fases 2-3 (no lugar da "imagem residual", que pediria desenhar o modelo de novo) | — |
| **3. meia-lua de vento** | `wind_fan(_echo)`: 17 (3), 23 (5), 29 (1 rápida + 3 do Eco) | o gesto do golpe (efeito 1) | `champion_crescent_N` preso à onda: uma meia-lua de cinco fitas de vento (o meio na frente, as pontas para trás), riscos de vento, poeira levantada do chão embaixo | `champion_crescent_end`: a meia-lua se desfaz em sopro na parede ou no fim |
| **4. fenda** | `fissure`: 18 (3 fendas), 28 (3) | o golpe no chão | `champion_fissure_N` (pontual, na saída): o chão de verdade subindo em linha (`ground_wave`), na velocidade da fenda (0,5 bloco/tick, 12 blocos), rachadura que fica; `champion_fissure_crest` preso à onda: lascas, poeira e faíscas na crista | as rachaduras somem em ~3 s |
| **5. cicatrizes no ar** | Eco da fase 2: 23 (2), 41-42 (3); estouram 20 ticks depois | `champion_scar`: um risco de vidro suspenso no ar, violeta, que pulsa cada vez mais rápido e treme | `champion_scar_blast`: estilhaços de vidro violeta caindo, lampejo, fumaça (raio = o do estouro) | — |
| **6. cruz** | `cross_cut`: travas 13 e 25, passos 16-20 e 28-32, as duas linhas cortam em 46 | `champion_line_risk_N` nas duas linhas (violeta na fase 2) | `champion_cross_burst`: em cada trecho das duas linhas, ao mesmo tempo, uma coluna de fumaça violeta, estilhaços e brasas; o X inteiro acende | o X queimado no chão some em ~3 s |
| **7. salto do pilar** | `pillar_leap`: pouso em 22 (+ a corrida e os saltos de pilar) | o salto em arco | `champion_land_N` no ponto de queda: anel de chão de verdade levantando (`ground_wave` em anel, 4 blocos), poeira, tremor de câmera curto, faíscas da lâmina no chão | — |
| **7b. sombra do salto** (R9) | `pillar_leap`: ponto travado em 2, pouso em 22 | `champion_leap_mark_N` no ponto de queda: a sombra dele, larga e difusa no começo, pequena e dura no fim; linha clara na borda exata do dano (2,4 blocos); riscos tortos fechando da borda para o meio; capa batendo no ar (`champion_fall`) | o `champion_land_N` | — |

## Visual
- **`essential`:** o risco da linha, a meia-lua, as colunas da fenda, o risco da cicatriz, a coluna da cruz, o anel do
  pouso (tudo o que diz onde dói). **Enfeite:** poeira, faíscas, fiapos, brasas, fumaça.
- **Cor:** o aço do efeito 1 (claro e somado no fio); violeta somado na Mácula; poeira e fumaça translúcidas com a luz
  do mundo.
- **Luz:** só nos estouros (cicatriz, cruz, pouso), curta. **Tremor de câmera:** só o pouso e a cruz, fraco, some em
  12 blocos.
- **Orçamento:** a cruz é o pico (até ~20 trechos tocando juntos): partículas por trecho baixas (~25).
- **Texturas novas:** risco do chão (linha fina com bordas roídas), rachadura da fenda, a cicatriz no ar (vidro rachado),
  estilhaço de vidro.

## Som (sem vanilla)
| Som | Receita | Quando |
|---|---|---|
| risco no chão | aço raspando pedra, baixo, que sobe até o corte | nasce com o risco |
| rasgo da linha | o corte no ar (receita `blade`) mais pedra rachando curta | o corte |
| passo-relâmpago | sopro curto e grave | começo do passo |
| meia-lua | rajada de vento (`wind`, o acerto de referência), curta | quando sai |
| fenda | pedra rachando e rolando (`debris`) | quando sai |
| cicatriz | vidro vibrando, baixo | quando aparece |
| estouro da cicatriz | vidro estilhaçando contido (sem sino) | estouro |
| cruz | o estouro da Mácula (chiado + baque) | as linhas cortam |
| pouso | baque pesado (`impact_heavy`) | pouso |

## Lacunas do motor (Java pequeno, a fazer junto)
- `{phase}` também nos ids dos perigos (`line_marker.fx`, `line_hits.fx`, ondas, cicatrizes, `leap.land_fx`).
- `line_marker.fx_ticks`: a duração de projeto do risco; o Java começa o efeito "adiantado" para o fim dele cair no tick
  do corte daquele passo (esperas diferentes por golpe e por passo da cruz, um efeito só).
- `fissures[].launch_fx`: efeito pontual na saída da fenda, virado para ela (o chão que sobe é calculado na saída; preso à
  zona, ele seria arrastado).

## Teste no jogo
No roteiro do doc depois de instalado: cada perigo visto de perto e de longe, de noite, `/osfx qualidade baixa`,
`/osfx tremor 0`; a cruz embaixo de você (o X se lê antes de explodir).

## Desvios e notas da prévia (2026-12-10)
- Java a mais: `map: "forward"` no decalque (o mapa local girado para a frente do efeito; o risco reto segue a
  linha). Os decalques locais que já existiam não mudam.
- Os sons dos perigos que saem várias vezes de uma vez (trechos da linha, meias-luas em leque, fendas) vão no campo de
  som do golpe/onda (uma vez), não no efeito; os efeitos desses trechos são mudos.
- Prévia composta da linha inteira: `python -m forge.fx.v2.compose line champion_hazards <risco> <rasgo> --wait N`
  (a cruz: `champion_cross_burst --wait 21 --delay 0`, uma das duas linhas).
- O mergulho da Sombra usa o risco e o rasgo da fase 3 (escuros e violeta).

## 7b. A sombra do salto (R9, 2026-12-25; instalado, sem teste no jogo)
Módulo `fx/skills/champion_leap.py`, som `sound/receitas/champion_leap.py`. Entrou porque o laboratório mostrou que o salto era o golpe
que mais machucava e o único sem marca no chão.
- **O que se lê:** onde (a sombra), quanto (a linha clara), quando (os riscos fecham em três passos; no último ela está preta e dura).
- **Cor por fase** na linha e nos riscos: aço, aço com a Mácula, Mácula. A sombra é sempre escura.
- **Saída:** sair do círculo. 20 ticks de aviso e borda de 2,4 blocos: dá para sair andando, sem esquiva. Com 3,0 não dava.
- **Refeito na prévia:** os riscos em intervalos iguais pareciam mostrador de relógio; agora são tortos e irregulares. A textura do
  decalque se repete, e a borda vizinha aparecia do lado de fora: a folga da textura passou a 25%.
- `CL.apply_champion` confere os ticks e a borda contra o JSON e para a geração se divergirem.
