# Ficha: Rede Estendida (`slung_net`)

**Ideia.** A rede de pesca grossa, esticada na horizontal sobre o rio, onde o jogador acorda.
**Tipo.** `shape`, face `floor`, `looks` (6), com `facing`, COM colisão (placa fina), `on_water`, sem luz.

| look | desenho | facing |
|---|---|---|
| 0 | quina: corda grossa em dois lados, nó e laço até a estaca | north = quina noroeste, east = nordeste, south = sudeste, west = sudoeste |
| 1 | borda com corda grossa | o lado da corda |
| 2 | meio, bacia funda | livre |
| 3 | meio com bota, galho e folhas | livre |
| 4 | borda rasgada | o lado da corda |
| 5 | meio com a manta | o rolo (cabeceira) fica ao norte em facing north |

**Montagem (3 × 4; x para leste, z para sul).** Linha z0: quina N, borda N, quina L. Linhas z1 e z2: borda O, meio, borda L.
Linha z3: quina O, borda S, quina S. As estacas (`thin_pole`) ficam nas diagonais, fora das quinas.

**Decisões.** Malha e corda da Rede de Pesca (três malhas por bloco). Alturas: 13 px na corda, 8 px nas emendas, 5 px no fundo.
A borda é um plano a 22,5 graus; a quina, a meia-esquadria de dois; o meio, uma bacia de quatro planos.

**Limites.** Um fio transparente desce do meio até y = 0, só porque a forja exige apoio no chão. A colisão é uma placa chata por
desenho, não segue a curva. Entre dois blocos de meio há um ressalto (a emenda é sempre em 8 px).
