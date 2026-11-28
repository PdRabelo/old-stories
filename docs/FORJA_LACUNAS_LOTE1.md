# Forja de blocos: as lacunas do lote 1 (L1 a L4)

> O lote 1 de [`MESA_BLOCOS_LOTES.md`](MESA_BLOCOS_LOTES.md) (telhados, ruas, flores, capim) achou quatro lacunas
> no motor da forja (`art/forge/block`). Este arquivo diz o que muda, o que fica igual e como testar. Escrito em
> 2026-11-26 depois de ler o código. **Quem implementa não é o agente do lote**: é o motor de todos os blocos, e o lote
> espera parado na fronteira entre as ondas.

## Feito (2026-11-26)

L1 a L4 implementadas, sem Java. Testes em `worldgen/tests/test_forja_lacunas.py` (beiral certo nas 4 direções
e em todos os cantos de um telhado em L, uvlock só sem `roof`, cumeeira, variantes na família e na planta,
sorteio do olho igual ao da forja, ensaio fora do mod). Conferido no olho com uma telha de teste (apagada).
Diferenças em relação ao plano abaixo:
- o sorteio de variante foi **copiado** para o olho (`mesa/olho/sorteio.py`) em vez de compartilhado, porque o
  olho não importa a forja; o teste garante que as duas contas batem;
- a cumeeira fica **na linha do alto** do telhado (meia altura acima da borda das escadas), não em cima de um
  bloco cheio;
- os cantos partem o topo em degraus de 2 px; no olho o degrau não aparece a 16 px por bloco;
- a família usa as variantes em todos os blocos (decisão do usuário): o próximo `install` do `imperial_brick` e
  da `archipelago_plank` muda as formas deles no jogo. Os dois serão refeitos do zero (anotado em
  `VITRINE_1_BLOCOS.md`).

## Resumo

| Lacuna | Onde mexe | Java? | Muda algum bloco que já existe? |
|---|---|---|---|
| L1 telhado | `family.py` | não | não (só liga com `META["roof"]`) |
| L2 variantes na planta | `model.py`, `__main__.py` | não | não (sem `variants`, sai igual) |
| L3 cenas de prévia | install em ensaio + `worldgen/mesa/olho` | não | não |
| L4 variantes na família | `family.py`, `__main__.py` | não | **sim, de propósito**: as formas de `imperial_brick` e `archipelago_plank` passam a variar (decisão do usuário) |

Nada disso precisa compilar: são JSON e Python. As classes Java das formas (`StairBlock`, `SlabBlock`...) não
mudam.

## L1. Modo telhado na família

**O problema.** A família copia o blockstate da escada vanilla, que usa `uvlock: true`. Com `uvlock`, a textura
fica presa à grade do mundo e não gira com a escada. Numa textura sem direção (pedra, tijolo) não se nota. Na
telha e no colmo, as fileiras correm certo numa água do telhado e atravessadas na outra.

**O que muda.**
- `META["roof"] = True` no bloco base. Sem isso, a família sai byte a byte igual (testar com as duas famílias
  que existem).
- Com `roof`, o blockstate da escada sai sem `uvlock`: a textura gira junto com a escada, e as fileiras correm
  sempre paralelas ao beiral. A textura do bloco deve ser desenhada com as fileiras na horizontal (o beiral é a
  borda de baixo da imagem, no sentido do `facing` da escada).
- **Cantos (inner/outer), corrigidos já (decisão do usuário: o motor tem que aguentar qualquer textura).** Um
  canto junta duas águas, e um modelo girado só acerta a fileira de uma delas. Com `roof`, a família gera
  modelos de canto próprios: a parte de cima é partida em retângulos, cada um com a UV girada para a sua água
  (só JSON gerado). Elemento de bloco só pode ser caixa, então a linha da emenda é em degrau, não na diagonal;
  conferir no olho se o degrau lê bem a 16 px e, se não, testar o degrau em passos de 4 px.
- **Cumeeira, corrigida já.** A laje não tem direção, então as fileiras de uma laje de cumeeira acertam só
  metade dos telhados. Com `roof`, a família gera também `<base>_ridge`: uma peça do tipo `beam` (o mesmo da
  `dark_log_beam`, com eixo X ou Z e pontas), na altura de meia laje, com a textura girada pelo eixo. Sem Java,
  porque o `BeamBlock` já existe e o registro lê o `oldstories_blocks.json`; confirmar no `ModBlocks` que uma
  linha de família com `kind: beam` entra igual a uma `beam` comum.

**Testes.** O JSON da escada com `roof` não tem `uvlock`; sem `roof`, os arquivos de `imperial_brick` e
`archipelago_plank` saem idênticos aos instalados.

## L2. Variantes na planta

**O problema.** `META["variants"]` só vale para `cube_all`, `cube_column` e `cube_bottom_top`
(`model.py`, `VARIANT_KINDS`). A planta só ganha as quatro rotações, então um campo de capim repete o mesmo
desenho.

**O que muda.**
- `plant` entra em `VARIANT_KINDS`.
- O blockstate da planta com variantes junta as duas coisas: uma lista de `variantes × 4 rotações`, com o peso
  de cada variante repetido nas quatro rotações.
- O build chama `build(v)` para cada variante (o sprite da planta), e o cartão mostra as variantes lado a lado,
  como já faz com os cubos.
- Sem `variants`, a planta sai igual a hoje (`rot_fungus` e `veil_cluster` servem de teste).

## L3. Cenas de prévia com o olho da mesa

**O problema.** A parada 2 precisa ver o telhado inteiro de cima, a rua em S, em T e no cruzamento, e um campo
misturando flores e capim. Um cubo solto no cartão não mostra isso. E a cena da forja (`scene.py`) não conhece
blockstate nem `uvlock` (e o cartão da família só mostra a escada sem girar), então não serviria para julgar a
L1.

**O que muda: um ensaio de instalação que o olho lê.**
- `python -m forge.block install --ensaio <ids>` escreve tudo o que o install escreve, mas numa pasta fora do
  mod: `art/forge/out/ensaio/` (com `assets/`, `data/` e o `oldstories_blocks.json`). O mod e o jogo não são
  tocados. As constantes `ASSETS`, `DATA` e `DEFS` de `__main__.py` passam a ser um alvo trocável.
- O olho (`worldgen/mesa/olho/recursos.py`) aceita pastas a mais na frente das do mod:
  `Recursos(extra=[art/forge/out/ensaio])`, valendo também para a luz do `oldstories_blocks.json`.
- O olho ganha o sorteio de variante como o jogo faz (hoje usa sempre a primeira). A conta já existe na forja
  (`preview.variant_at`, o `LegacyRandomSource` semeado pela posição): levar para um lugar que os dois usem.
- As cenas ficam em `worldgen/mesa/olho/cenas.py` e saem com `python -m mesa olho cena:<nome> --ensaio`:
  - `telhado`: uma casa de 7×9 com telhado de quatro águas e outra de duas águas, uma para cada telhado do
    lote, vistas de cima (como no mapa) e na isométrica;
  - `rua`: calçamento em S, um T e um cruzamento, com terra batida nas bordas, vistos de cima;
  - `campo`: 16×16 de grama com capim e flores misturados, de cima e a 6 blocos.
- **Por que no olho e não na forja:** o olho já é fiel ao jogo (blockstate, `uvlock`, rotação, CTM, AO, noite) e
  essas cenas são as mesmas que o E2 vai usar. Assim só um renderizador precisa estar certo.

**Testes.** O ensaio não escreve nada em `src/`; o olho com `extra` acha um bloco que só existe no ensaio; a
variante sorteada pelo olho bate com `preview.variant_at` em 20 posições.

## L4. Variantes na escada e na laje

**O problema.** A família usa a textura da variante 0. Num telhado quase tudo é escada e laje, então a telha
trocada e o musgo somem justo onde mais aparecem.

**O que muda.**
- Com variantes no bloco base, cada estado da escada e da laje vira uma lista de modelos com peso (os mesmos
  pesos do bloco), um modelo por variante. Muro, cerca e portão (multipart) recebem a mesma lista em cada
  `apply`.
- O arquivo de modelos cresce (variantes × modelos da forma), mas é todo gerado.

**Decidido (2026-11-26): vale para todos, sem opção no `META`.** O `imperial_brick` e a
`archipelago_plank` não são referência: as formas deles passam a variar como o bloco cheio. Se não encaixarem
com os blocos novos, o usuário prefere refazer ou melhorar os dois depois. O relatório da implementação avisa
que essas formas mudam no jogo.

## Ordem e entrega

1. L3 primeiro: sem o ensaio e as cenas, não dá para conferir L1 e L4.
2. L1 e L4 juntas (as duas mexem em `family.py`).
3. L2.
4. Testes: a forja não tem pasta de testes; os do olho em `worldgen/tests/`, os da forja num script de conferência
   (`python -m forge.block check`, ou em `worldgen/tests/` importando a forja); READMEs da forja (`README.md`, `RECEITAS.md`) e
   `MESA_OLHO.md` atualizados.
5. Avisar o agente do lote 1 que as lacunas estão prontas, com os nomes dos novos `META` e o comando das cenas.

Sem Gradle e sem commit, como sempre.
