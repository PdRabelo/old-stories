# Ficha: armas de ofício (uma por família do corpo a corpo)

> Status: escrita 2026-12-22 sem a parada da ficha nem a da forma (o usuário pediu para fazer as seis de uma vez,
> sem parar, e revisar de manhã). Referência de qualidade: as espadas curtas (`short_sword`, `steel_short_sword`,
> `veiled_short_sword`). A espada da família `sword` já é a `short_sword`.
> **Feito 2026-12-22:** as seis construídas, QA sem erro e instaladas (modelo, textura, registro, lang) com os
> JSONs de equipamento (`data/oldstories/oldstories/equipment/iron_*.json`: família, tier 1, ataque físico 5, como a
> de treino). Revisão: `art/forge/out/pixel/armas_oficio.html`. Aguardam o olho do usuário e o teste no jogo.

## A linha
- **Uma frase:** o que o ferreiro de vila que fez o Gládio de forja faz para cada jeito de lutar.
- **Investimento (em palavras):** de ofício, como o gládio. Ferro, couro e freixo, sem latão nem ouro.
- **O que une as seis:** o mesmo ferro e couro do gládio (as rampas são as dele), a **carepa** escura na base do
  ferro com o **talho do ferreiro** (a marca da casa), ferragens com **botões** nas pontas e **rebite**, couro enrolado
  em voltas de 3 texels, virolas oitavadas e o **pomo em roda** quando a arma tem pomo.
- **Tipo:** `held3d`, k=2, ícone 32x32 texel a texel na diagonal, mesmas rampas no ícone e no 3D.
- **Tamanho:** medido pela short sword (27,5 px do punho à ponta, ~1,46 bloco na mão) e pela escala que cada
  animação usou (`art/forge/melee/golpes/<família>.py`, `ITENS`).

## As seis
| id | nome | silhueta (o que tem que ler) | ponto focal | tamanho |
|---|---|---|---|---|
| `iron_greatsword` | Espadão de forja | lâmina longa de fios paralelos, sulco escuro, **ricasso** com dois **ganchos** acima da guarda reta e larga, cabo longo de duas mãos com anel no meio | o ricasso e os ganchos | ~1,9 bloco na mão (escala da pose sobe) |
| `iron_war_axe` | Machado barbado | cabeça com **barba** longa curvando para baixo, fio claro em meia-lua, nuca curta de martelo, presa por **tiras de ferro** no cabo de freixo | a cabeça (carepa, marca, fio) | cabo ~ a short sword |
| `iron_mace` | Maça de aletas | cabeça de **aletas** (seis lâminas em volta), topo em botão, cabo de ferro curto com couro e pomo em roda | as aletas | um pouco menor que a short sword |
| `iron_spear` | Lança de folha | ponta em **folha** (a do gládio, pequena) com crista, alvado com anel e **asas** curtas, haste longa de freixo com couro onde a mão pega e ponteira de ferro | a ponta e as asas | ~2,8 blocos no total |
| `iron_dagger` | Adaga de rondel | lâmina triangular com crista, **disco** de guarda e **disco** de pomo (os rondéis), cabo curto de couro | os dois discos | ~0,6 da short sword |
| `iron_katar` | Katar de forja | **H**: duas barras laterais ao longo do antebraço, a pega atravessada de couro entre elas, lâmina larga triangular com ponta reforçada saindo da barra da frente | a base da lâmina na barra | lâmina ~0,4 bloco além do punho |

## Pintura
- Poucos tons chapados (k=2), contorno seletivo no ícone, reflexo inclinado na lâmina como o do gládio.
- Fio amolado no tom mais claro, com falhas do uso; carepa escura na base (de borda irregular) com o talho.
- Freixo: madeira clara de veio reto, chapado, em duas ou três faixas de tom.

## Teste no jogo
`/give @s oldstories:<id>`: inventário, moldura, chão, 1ª e 3ª pessoa, mão esquerda, tamanho na mão contra a
animação da família (o golpe tem que sair pela lâmina), e lado a lado com a `short_sword`. Adagas duplas: uma
`iron_dagger` em cada mão. Katar: hoje o jogo só desenha a da mão direita.
