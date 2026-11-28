# Forja de fluidos: a água animada em código

> Lote 5 da tarefa 2 do [`docs/PIPELINE_ARTE.md`](../../../docs/PIPELINE_ARTE.md), junto com o vento (que é um efeito da [forja de efeitos](../fx/README.md)).

```
cd art
python -m forge.fluid build        # prévias e QA em art/forge/out/fluid/
python -m forge.fluid install      # build + escreve por cima da água do jogo
```

## O que o jogo espera

Lido dos arquivos do próprio jogo (1.21.1):

```
water_still.png   16 x 512   = 32 quadros de 16x16    .mcmeta {"animation": {"frametime": 2}}
water_flow.png    32 x 1024  = 32 quadros de 32x32    .mcmeta {"animation": {}}
```

Os dois em **escala de cinza**, com alfa constante 180. A cor não está na textura: o jogo multiplica cada pixel pela `water_color` do bioma. Números do vanilla, usados como referência no QA: média 177,1 (parada) e 168,8 (correndo), 13 e 26 tons de cinza, e apenas **1,77 e 3,19 de mudança média por quadro** — a água do jogo é bem mais calma do que parece.

Por isso o `install` escreve em `assets/minecraft/`, não em `assets/oldstories/`: a água não é um bloco do mod, é a do jogo, e o mod sobrepõe a textura dela no mundo inteiro. Quem separa o Arquipélago é a `water_color` do bioma, que vem do worldgen (`worldgen/osw/export/datapack.py`, campo `water_color` do YAML). Sugestão para o Arquipélago: a faixa do Véu, perto de `#4fb0b3`.

## Como a água é feita

Duas camadas, e é a separação delas que dá "água limpa" em vez de "leite":

1. **corpo** — ruído periódico de duas escalas, achatado em poucos degraus numa faixa estreita e escura (164 a 200). Água limpa quase não tem corpo.
2. **cáusticas** — as cristas de um ruído miúdo elevadas a uma potência alta, até sobrar só o fio fino, pintadas em dois tons claros (210 e 236) por cima. São a única coisa clara na textura.

Na água parada o corpo só **morfa** e as cáusticas **deslizam**; na enxurrada tudo desce um pixel por quadro (32 quadros = a textura inteira) e a rede do ruído é estreita em x e comprida em y, senão a cáustica vira uma cobra atravessada em vez de um fio de queda.

Tudo é periódico nos três eixos (x, y e tempo). O arrasto de um ciclo inteiro precisa ser um número inteiro de **texturas**, não de células da rede — meia textura já faz o último quadro não emendar no primeiro. O motor recusa um `drift` que quebre isso.

## QA

Tamanho e número de quadros exatos, textura sem cor (senão o tingimento por bioma estraga), alfa constante, emenda horizontal, vertical e de volta do ciclo comparadas com o miolo, brilho mínimo e máximo, número de tons e mudança por quadro (a conta que pega "a água vai ferver").

## Fidelidade da prévia

- **Tingimento e repetição: exatos** (é a mesma multiplicação que o jogo faz).
- **A composição sobre o fundo é aproximada:** só alfa. O jogo ainda põe névoa de água, escurece com a profundidade e desenha a face de cima com reflexo. Serve para julgar se dá para ver o fundo, não para julgar a cor final debaixo d'água.
