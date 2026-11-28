# Cartazes de quest

Papel, tinta, fonte, ícones e retratos dos cartazes `quest_poster` (1×1) e `quest_poster_large` (1×2).
Especificação: [`../fichas/item_quest_poster.md`](../fichas/item_quest_poster.md). Estado: **E1 (arte) feita em
2026-11-28, aguarda aprovação**. Nada é escrito no mod ainda.

```
cd art
python -m forge.poster build      # QA, camadas soltas (pack/) e prévias em forge/out/poster/
```

As prévias são simulação 2D de frente: sem luz do jogo, perspectiva nem filtragem de textura.

## No jogo (E2)

`python -m forge.poster install` escreve a arte no mod. Java: `block/PosterBlock`, `poster/` (BlockEntity, resumo,
reenvio no /reload), `registry/ModPosters`, `client/render/PosterRenderer` + `PosterLayout`, `command/PosterCommands`.
Mineração × colheita × coleta: tags `data/oldstories/tags/item/poster/`. Por ora a Coleta usa o saco (não o item), e
o campo `cartaz:` da quest fica para a E4. Onde este README diz que nada vai ao mod ou lista pendências da E2, vale
esta seção.

## Arquivos

| arquivo | o que tem |
|---|---|
| `ink.py` | tinta sépia e medidas: **px de cartaz** = 1/96 de bloco; arte de papel a 32 px por bloco (`ART` = 3) |
| `kinds.py` | tipos de cartaz: título pt/en, cor do papel, borda, fixação, ícone, faixa, selo |
| `paper.py` | folha por tipo e tamanho, selo, rabisco cursivo e `LAYOUT` (todas as posições) |
| `font.py` | fonte de letreiro (maiúsculas, algarismos, pontuação, acentos), atlas e JSON da fonte do jogo |
| `icons.py` | ícones desenhados em código e `icone_de_item` (textura de item na mesma tinta) |
| `portraits.py` | retrato do mob a partir do modelo; tabela `MOBS` de ajustes e retratos fracos |
| `compose.py` | monta um cartaz das camadas; `wrap_name` diz se o nome cabe |
| `qa.py`, `preview.py` | verificação e folhas de prévia |

## Mob novo

Rode o `build` e olhe `3_retratos.png`. O automático mostra o osso `head` de frente (sem `head`, o corpo inteiro).
Se ficar ruim, acrescente uma linha em `portraits.MOBS` (`whole`, `yaw`, `pitch`, `zoom`). Se o modelo não rende
retrato, marque `weak="motivo"`: o cartaz usa o ícone do tipo. Tire a marca quando o modelo ou a pele melhorar.

## O que o renderer do jogo (E2) recebe

`out/poster/pack/` tem a árvore que irá para `assets/oldstories/`: `textures/poster/{paper,icon,mob,scribble}/`,
`seal.png`, a fonte (`font/poster.json` + `textures/font/poster.png`) e `layout.json`. Ordem das camadas, como em
`compose.poster`: papel → título (texto) → imagem centrada em `image` (o que sobrar é cortado) → rabisco
(`_short` quando o selo ou o carimbo ocupa o canto) → selo → carimbo `×N` → nome e recompensa (texto, só no 1×2).
No 1×1, com quantidade, o carimbo substitui o selo. O carimbo é desenhado em código (retângulo arredondado).

Pendências para a E2:
- o `install` (copiar o pack para o mod) e os dois blocos;
- a fonte só tem maiúsculas: o renderer converte o texto antes de desenhar;
- o `ascent` do `poster.json` não foi testado no jogo;
- a imagem do tipo Coleta usa a textura do item, convertida aqui em Python: no jogo, decidir entre gerar uma por
  item citado em quest (no compilador) ou converter no cliente.
