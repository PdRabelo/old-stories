# Ficha: Armas do vau (o primeiro conjunto de armas, em madeira)

> Status: ficha aprovada em 2026-12-22; forma aprovada no mesmo dia ("ficou perfeito"; só o machado
> foi virado, gume para baixo); instaladas, `training_*` removidas. Falta o teste no jogo. Conceito, peças, números e a troca das armas de treino
> foram escolhidos pelo usuário na entrevista.

## Conceito
- **Uma frase:** utensílios de uma vila de pescadores e lavradores, aparados e tostados no fogo até servirem de arma.
- **O que é e para que serve:** o primeiro equipamento do jogador, uma arma por família do corpo a corpo, para ele
  experimentar todas antes de ter classe (o "kit do tocado", `docs/ATO_1.md` 4.1).
- **De quem é e de onde vem:** a vila do vau, na Campina. O jogador foi achado no rio, sem nada; isto é o que lhe dão.
- **Investimento (em palavras):** simples. Madeira, corda de rede e fogo. Nenhum metal em nenhuma das sete: ferro é o
  passo seguinte e tem que ser sentido como ganho.
- **Ponto de partida técnico:** `short_sword` e `pixel/items/_oficio.py` (placas recortadas, ícone na diagonal). As
  formas são novas; nenhuma reaproveita o contorno de uma `iron_*`.

## O que une as sete
1. **Gume tostado:** só a parte que fere é queimada, quase preta, com borda irregular e um fio claro onde foi raspada.
   É o ponto focal e o maior contraste.
2. **Corda de rede** crua, em voltas largas, na empunhadura e nas amarrações, com uma ponta solta.
3. **Madeira clara gasta pela água**, em poucos tons chapados; mais lisa e clara onde a mão pega.
4. **Uma marca de uso ou conserto por peça**, sempre fora do centro (canto quebrado, lasca, nó). Nada simétrico
   demais.

## As sete
| id | nome | silhueta (o que tem que ler) | detalhe próprio | tamanho |
|---|---|---|---|---|
| `ford_sword` | Pá de bater roupa | tábua larga de lados retos, ombros que caem para um cabo redondo, ponta cortada de viés | três sulcos atravessados na tábua; só um dos lados tostado; um canto lascado | o da `short_sword` |
| `ford_greatsword` | Remo aparado | haste longa e fina que só abre em pá no terço final; ponta partida em diagonal | gola de corda no meio, onde o remo roçava no barco | o do `iron_greatsword` |
| `ford_axe` | Forquilha de cunha | galho em Y com uma cunha grossa atravessada na forca, saindo mais de um lado | cunha de cerne escuro, amarração em X; um braço da forca mais curto | o do `iron_war_axe` |
| `ford_mace` | Cepo de raiz | bola de raiz torta com tocos de tamanhos diferentes, sobre um cabo que engrossa para cima | tocos serrados mostrando a madeira clara por dentro; topo tostado | o da `iron_mace` |
| `ford_spear` | Fisga de vara | vara comprida com nós e uma ponta longa tostada, mais duas farpas curtas desencontradas | uma boia de pesca pequena, ocre desbotado, amarrada abaixo da ponta | o da `iron_spear` |
| `ford_dagger` | Agulha de rede | lasca chata e pontuda com um **vazado** no meio e uma lingueta dentro; calcanhar em forquilha | o próprio fio da rede ainda enrolado, servindo de cabo | ~0,6 da `short_sword` |
| `ford_katar` | Estacas de punho | duas estacas paralelas, de comprimentos diferentes, saindo do punho | travessa de pega presa por voltas de corda; as duas pontas tostadas | o da `iron_katar` |

## Como é visto no jogo
- Na mão em 3ª pessoa e no golpe, onde a silhueta decide; no slot de 16 px de GUI, onde as sete têm que se distinguir
  entre si; no chão e na moldura.
- **Riscos a conferir na parada da forma:** remo × pá (um abre só no fim, a outra é larga inteira); o vazado da agulha
  a 1×; a cunha ler como machado e não como martelo; as estacas não lerem como garfo.

## Forma
- **Tipo da forja:** `held3d`, k=2, ícone 32×32 na diagonal, cor livre, mesmas rampas no ícone e no 3D.
- **Módulo comum:** `pixel/items/_vau.py` (rampas, tostado, corda, corte de madeira).
- **Alcance:** igual ao da família; a madeira não encurta o golpe, só o dano.

## Cor e material
- **Madeira:** freixo lavado, bege acinzentado (mais frio e claro que o cabo das de ferro).
- **Cerne** (só cunha do machado e raiz da maça): castanho fechado, avermelhado.
- **Tostado:** marrom quase preto, subindo para um castanho queimado na transição.
- **Corda:** palha crua. **Boia da fisga:** ocre desbotado, a única cor própria do conjunto.
- **Brilho e animação:** nenhum.
- **Evitar:** metal, couro bem trabalhado, laranja vivo de madeira nova, veio em listras regulares, limo e cristal.

## Regras de jogo
- `equipment/ford_*.json`: `tier` 0, `physical_attack` 3, sem requisito de atributo nem de classe, `durability` 120. A
  `family` de cada uma é a da tabela; a velocidade fica no padrão da família.
- Receita ou quem entrega (curandeira, posto da Guilda) fica para a quest de abertura, fora desta tarefa.

## Troca das armas de treino
Depois de instalar as sete, saem as seis `training_*` (registro, equipamento, nomes).
- **O laboratório de combate** já não depende delas (2026-12-22): aceita qualquer arma
  (`python -m forge lab armas --armas ferro,madeira`). O conjunto `madeira` já existe e passa a funcionar no install.
- Item de treino que já estiver num inventário de um save some ao abrir o mundo.

## Lang
- pt-br: Pá de bater roupa · Remo aparado · Forquilha de cunha · Cepo de raiz · Fisga de vara · Agulha de rede ·
  Estacas de punho
- en: Washing Bat · Trimmed Oar · Wedged Branch · Root Cudgel · Fishing Gig · Netting Needle · Fist Stakes

## Teste no jogo
`/give @s oldstories:ford_<...>`: inventário com as sete lado a lado, moldura, chão, 1ª e 3ª pessoa, mão esquerda; um
golpe leve e um pesado de cada família (o golpe sai pela ponta); uma `ford_dagger` em cada mão; ao lado das `iron_*`, o
ferro tem que parecer melhor. O katar hoje só aparece na mão direita.
