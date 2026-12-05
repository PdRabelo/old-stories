# Ficha: estados da ferraria na O5 (`crucible`, `workpiece`, `smith_tongs`)

> Status: aprovada em 2026-11-29 | forma aprovada em 2026-11-29 | instalado em 2026-11-29 (antes: cópia em
> `art/forge/out/pixel/_installed_before_v3/o5_2026-11-29/`). Três itens que já existem (ficha `item_lote_ferraria.md`) ganham variantes
> escolhidas por propriedade de item, registradas no Java na O5. A forma e a cor de base de cada um não mudam.
>
> **2026-12-05 (O8-1):** a tensão saiu do jogo (OFICIOS_FERRARIA seção 23). As variantes de trinca e racha da peça em
> obra (seção 2 desta ficha) foram apagadas da forja e do mod; ficam só os 4 estágios. O resto da ficha vale.

## Conceito
- **Uma frase:** o cadinho mostra o que tem dentro, a peça em obra mostra as trincas da tensão, e a tenaz mostra a
  peça que segura, fria ou em brasa.
- **Para que serve:** ler o estado da forja sem abrir dica (docs/OFICIOS_FERRARIA.md 7 e 8). O jogador vê no slot,
  no ninho do braseiro e na mão.
- **De quem é:** do ferreiro da vila, Reino central. **Investimento:** de ofício, o mesmo do lote.
- **Referências:** os próprios `crucible.py`, `workpiece.py` e `smith_tongs.py`; o calor do `forge_hearth` (rampa da
  brasa: preto-quente, vermelho escuro, laranja, amarelo, quase branco) para o metal derretido e a peça quente.

## 1. Cadinho com estados ("Boca acesa")
- **Variantes** (`META["variants"]`, propriedade `oldstories:crucible` = `CrucibleContents.look()`):
  `empty` (o ícone de hoje) · `ore` · `molten` · `slag`.
- **Minério:** dois ou três torrões escuros de ferro cru (o pardo-cinza do `raw_iron`, sem copiar) passando da borda
  da boca, por cima do escuro de dentro.
- **Derretido:** a boca vira um disco de metal líquido laranja-amarelo, o ponto mais claro do ícone (centro amarelo,
  borda laranja contra o barro); a borda de barro de dentro esquenta para vermelho escuro.
- **Escória:** o mesmo derretido com duas ou três placas cinza-pardas foscas boiando em cima, cobrindo um terço da
  boca. Tem que ler como "sujeira por cima do brilho", não como outro metal.
- **Visto:** no slot e deitado no ninho do braseiro (desenhado chapado, de cima, a 1 a 3 blocos, ao lado do fogo
  aceso). O derretido acende no jogo (luz cheia quando quente, `ForgeHearthRenderer`).
- **Evitar:** que o derretido leia como laranja de fruta ou mel; que o minério leia como terra ou pão.

## 2. Trincas na peça em obra ("Fio de cabelo e racha")
- **Variantes:** os 4 estágios de hoje (`bar`, `drawn`, `rough`, `blade`) e mais 8, na ordem da propriedade
  `oldstories:stage` = estágio + 4 × trincas: `*_crack` (nível 1) e `*_split` (nível 2), para cada estágio.
- **Nível 1 (trincas finas, tensão a partir de 60):** um ou dois fios escuros de 1 px atravessando o metal na
  diagonal da peça, quebrados em zigue-zague curto, sem tocar a borda.
- **Nível 2 (perto de rachar, tensão a partir de 80):** uma racha serrilhada aberta no meio do corpo, de borda a
  quase borda, 1 a 2 px de largura, com o lado de dentro escuro e uma borda clara de metal vivo; mais um fio fino.
- **Mesma forma, mesma carepa, mesmo lugar no ícone** de cada estágio: só a trinca entra por cima, para o modelo não
  pular quando a trinca aparece.
- **Visto:** no slot, na tenaz, no ninho e na bigorna (de cima, a 1 a 3 blocos, onde o jogador martela). A trinca
  tem que ler sobre o metal frio e sobre o metal com luz cheia (quente).
- **Evitar:** trinca que lê como sulco (o sulco da lâmina já existe no estágio `blade`) ou como risco de desenho.

## 3. Tenaz cheia
- **Variantes** (propriedade `oldstories:holding`: 0 vazia, 1 peça fria, 2 peça quente): `empty` (a tenaz de hoje),
  `cold`, `hot`. No ícone e no modelo 3D na mão.
- **Peça presa:** uma barra curta genérica presa pela ponta entre as mandíbulas, saindo para um lado só (dos dois
  lados, o perfil virava uma cruz) (não a peça exata; a tenaz não sabe o
  estágio). Fria: o ferro da peça em obra. Quente: a rampa da brasa, laranja com miolo amarelo, e no 3D com brilho
  (`glow`), para acender na mão à noite.
- **Visto:** na mão o tempo todo da forja (1ª e 3ª pessoa) e no slot 1 do modo oficina.
- **Motor (lacuna genérica):** a forja de pixel ainda não faz variantes em `held3d`. Passa a fazer: `build(variant)`
  e `model3d(variant)` por variante, um modelo 3D e um `separate_transforms` por variante, e os `overrides` no
  modelo do item. Sem Java novo (a propriedade já está registrada).
- **Evitar:** barra tão grande que a tenaz leia como espeto; brilho que tome a 1ª pessoa.

## Cor e material
- Rampas do `_smithy` (FERRO_FORJA, FERRO, CAREPA, BARRO). Nova só a do metal quente/líquido, tirada da rampa da brasa
  do braseiro (do vermelho escuro ao amarelo, sem chegar ao branco).
- **Animação:** nenhuma (o líquido não ferve no ícone; o brilho vem da luz do jogo).

## Lang
- Nada novo (os nomes da peça por etapa já estão no lang).

## Teste no jogo
- Cadinho: no ninho vazio; um minério (estado `ore`); cheio e no fogo branco até derreter (`molten`, com escória =
  `slag`); raspar até limpar (volta a `molten`); na tenaz e na mão; no slot.
- Peça em obra: errar golpes de propósito até aparecerem as trincas (aviso "O metal range") e a racha; ver no slot,
  na bigorna e no ninho, fria e quente; recozer no ninho e ver a trinca sumir quando a tensão cai.
- Tenaz: vazia, com a peça fria e com a peça quente; 1ª e 3ª pessoa, de dia e de noite; slot.
