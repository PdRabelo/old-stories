# Projeto Mesa: o olho de estrutura (E1)

> Entrega do E1 de [`MESA_PILOTO.md`](MESA_PILOTO.md). O olho mostra uma construção **com as texturas e os
> modelos do jogo**, sem abrir o jogo. É a régua do E2 em diante. Código: `worldgen/mesa/olho/`.

## Comandos (de dentro de `worldgen/`)

```
python -m mesa olho portao                 # as três folhas do portão do E1
python -m mesa olho <arquivo.nbt>          # folha de qualquer estrutura .nbt (do E2, do osw, do jogo)
python -m mesa olho vanilla:village/plains/houses/plains_small_house_1
python -m mesa olho <fonte> --frente sul   # força o lado da frente (padrão: o lado de fora da porta)
python -m mesa olho <fonte> --sem-chao     # sem a grama em volta
python -m mesa ladrilhos <fonte> [--escala 16]
python -m mesa olho cena:telhado --blocos kingdom_roof_tile,kingdom_thatch --ensaio
python -m mesa olho cena:rua --blocos kingdom_cobble_street,kingdom_dirt_path --ensaio
python -m mesa olho cena:campo --blocos tall_meadow_grass,poppy --ensaio
```

**Cenas de blocos** (`mesa/olho/cenas.py`): o bloco montado como vai ser usado, para julgar antes de instalar.
`--ensaio` lê também `art/forge/out/ensaio`, o `install --ensaio` da forja. Sem `--blocos`, a cena usa vanilla.
- `telhado`: por material, uma casa de 4 águas, uma de 2 águas e uma em L. A forma de cada escada (reta, canto de
  fora, canto de dentro) sai da mesma regra do `StairBlock` do jogo, e a linha do alto é a cumeeira.
- `rua`: calçamento em S, em T e num cruzamento, com borda de terra batida, sobre grama.
- `campo`: 16 x 16 de grama com as plantas misturadas por sorteio fixo.

A folha da cena tem a isométrica dos dois lados, a vista de cima (60°) e uma perspectiva a 6 blocos.

Saída em `worldgen/out/olho/` (fora do git). Uma folha leva de 15 a 40 s.

## A folha de construção

| Vista | O quê |
|---|---|
| isométrica 1 a 4 | as quatro diagonais, na mesma escala; a 1 e a 2 mostram a frente |
| corte por andar | as paredes cortadas a 2 blocos de cada piso, vistas de cima (55°); os pisos são achados sozinhos |
| fachada a 6 e a 16 blocos | perspectiva do jogo (FOV 70, olho a 1,62 do chão), medida da parede da porta |
| noite | a isométrica e a fachada a 6 blocos com a luz de bloco propagada e a lua |

O cabeçalho diz o tamanho, o número de blocos e de andares, a frente, a escala e, em amarelo, o que foi
aproximado ou não desenhado.

## O que é fiel ao jogo

- Os mesmos arquivos que o jogo lê: blockstates (variants e multipart), modelos com herança, elementos com
  rotação, rotação x/y do blockstate, uvlock, rotação de UV e cullface. Fonte: os assets do mod
  (`src/main/resources/assets`) e o jar de recursos do cliente (`build/moddev/artifacts`, só leitura).
- A textura conectada da forja (`oldstories:ctm`), com a mesma conta do `CtmModel.java`.
- Tinta de grama, folhas e água da planície; vidro ao lado de vidro sem a face do meio; cutout e translúcido.
- Luz de face (topo 1,0; norte/sul 0,8; leste/oeste 0,6; baixo 0,5) e oclusão suave nos cantos.
- Noite: luz de bloco propagada como no jogo (a luz que o mod declara em `oldstories_blocks.json` vale) e as
  cores do lightmap; o céu entra só por onde há céu.

## Aproximações conhecidas

- **Baú e cama** são desenhados pelo jogo em código (block entity). Aqui viram caixas com a textura certa,
  e a folha avisa.
- **Não desenhados:** placas de madeira, estandartes, cabeças, sino, vaso decorado e entidades (moldura,
  pintura, suporte de armadura). A folha lista o que ficou de fora.
- A oclusão das faces que não encostam na borda do bloco é mais simples que a do jogo.
- De dia não há sombra de céu dentro de casa (o corte fica legível; no jogo o interior é um pouco mais escuro).
- Textura animada: só o primeiro quadro.
- Variantes com peso: sorteadas pela posição com a mesma conta do jogo (`mesa/olho/sorteio.py`, igual a
  `preview.variant_at` da forja). No multipart, cada parte usa o sorteio da posição (o jogo sorteia por parte).

## Ladrilhos

A isométrica presa à grade do mundo: o px (0, 0) da tela é o ponto (0, 0, 0) do mundo, e cada ladrilho é um
quadrado fixo da tela. Ladrilhos vizinhos emendam sem diferença de um pixel (testado). É a base do olho de região
do E3, que vai renderizar só os ladrilhos que mudaram.

## Referência do Wynncraft

Para comparar lado a lado, ponha recortes do mapa do Wynncraft em `worldgen/out/referencias/` (fora do git, só
para o seu olho). A ferramenta não baixa nada.
