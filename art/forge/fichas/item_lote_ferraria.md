# Ficha: lote de itens da ferraria (O3 de `docs/OFICIOS_FERRARIA.md`)

> Status: instalado em 2026-11-28. Martelo e tenaz aprovados como textura base (tier 1; os de nível alto vêm
> depois). Espadas curtas = placeholder, "péssima" no veredito do usuário: refazer pela skill inteira mais tarde.
> Refeitas em 2026-11-29: `item_short_sword.md` (vale sobre as linhas de espada desta ficha).
> Os outros itens sem veredito. Uma ficha para o lote inteiro: as peças são do mesmo ofício, da mesma oficina e
> dividem rampas. Os blocos da oficina (barril de têmpera, rebolo, bancada, lingoteira) o usuário faz em paralelo.

## Conceito do lote
- **Uma frase:** as ferramentas e os materiais de uma ferraria de vila do Reino, e a espada curta que sai dela.
- **De quem é e de onde vem:** do ferreiro da Campina e de quem aprende com ele. Feito na vila, gasto de uso.
- **Investimento (em palavras):** de ofício. Ferro preto-azulado, freixo e couro, barro queimado. Sem latão e sem
  enfeite. A exceção é o **ferro velado**: o mesmo ferro com veios do cristal do Véu (o Lume ciano das drusas e do
  Cajado do Véu, não violeta como a spec dizia; a spec é corrigida para ciano).
- **Referências:** `guild_sword` (ícone + 3D, piso de item simples), `harvest_pick` (ferramenta diagonal),
  `veil_druse_fragment` e `veil_staff` (cristal do Véu), blocos `forge_hearth`, `forge_bellows`, `kingdom_anvil`.

## Como é visto no jogo
- Tudo no **slot** do inventário e na **hotbar de ferramentas** do modo oficina (seção 6.4 da spec), a GUI 2× a 4×.
- **Martelo e tenaz** também na mão, em 1ª pessoa, o tempo todo durante a forja (gesto de martelar e de segurar a
  peça): por isso são 3D.
- **Espada curta** na mão e na cintura dos outros: 3D, como a Espada da Guilda.
- **Peça em obra** também em cima da bigorna e do braseiro, desenhada pelo bloco a partir do item (O4/O5): o ícone
  precisa ler deitado, de cima, a 2–4 blocos. O calor (vermelho → branco) é pintado por cima no jogo; o ícone é o
  ferro **frio**.

## As peças

| id | Nome | Tipo | Silhueta e leitura | Ponto focal | Materiais |
|---|---|---|---|---|---|
| `smith_hammer` | Martelo de forja | `held3d` | Cabeça de bloco com face reta de um lado e **pena** (cunha) do outro, cabo de freixo com cunha no olho. Diagonal como a picareta. | a face batida, mais clara e gasta | `metal_worn` (cabeça), `wood` (cabo) |
| `smith_tongs` | Tenaz | `held3d` | Dois braços longos que se cruzam num **rebite** e fecham em bico. Diagonal; as pontas dos cabos levemente abertas. | o rebite e o bico | `metal_worn`, ferro escurecido de fogo |
| `slag_scraper` | Raspador de escória | `handheld` | Haste de ferro fina com uma **lâmina chata em ângulo** na ponta e cabo curto de madeira. Lê como "rodo", não como enxada. | a lâmina, com crosta de escória | `metal_worn`, `wood`, `crust` |
| `crucible` | Cadinho | `item` | Pote **cônico** de barro refratário, boca larga com bico de verter, borda queimada. De frente, um pouco de cima, para ver a boca. | o bico e a borda escura | `stone`/`crust` (barro claro, queimado em cima) |
| `veil_dust` | Pó de drusa do Véu | `item` | **Montinho** de pó ciano com grãos acesos, sem recipiente. | o cume do monte | `crystal` em grãos |
| `veiled_iron_ingot` | Lingote de ferro velado | `item` | Lingote trapezoidal (o do vanilla de lado), ferro escuro com **veios ciano** que pulsam devagar. | os veios | `metal`, `crystal` (pulso) |
| `quench_oil` | Óleo de têmpera | `item` | Frasco de vidro bojudo com óleo âmbar escuro e rolha amarrada. Diferente da poção: mais baixo e largo. | o reflexo no vidro | `glass`, `liquid` |
| `salt` | Sal grosso | `item` | Saquinho de pano amarrado, boca aberta com **sal branco** aparecendo. | o sal na boca | `cloth`, `crust` |
| `smith_sketch` | Esboço de ferreiro | `item` | Pergaminho **enrolado pela metade**, a parte aberta com uma lâmina desenhada a tinta, fita de couro. | o desenho | papel (`cloth`), tinta |
| `workpiece` | Peça em obra | `item` com **4 estágios** | barra → barra alongada → lâmina bruta → lâmina. Mesma diagonal da espada, sem cabo nem guarda; a espiga à mostra. | a ponta e o fio do estágio | `metal_worn`, carepa escura |
| `sword_grip` | Cabo de espada | `item` | Cilindro de freixo enrolado em couro, pomo redondo de ferro. | o pomo | `wood`, `leather`, `metal` |
| `sword_guard` | Guarda de espada | `item` | Barra curta de ferro escuro com o furo da espiga no meio e pontas levemente viradas. | o furo | `metal` |
| `short_sword` | Espada curta de ferro | `held3d` | Mais curta e mais larga que a Espada da Guilda, ponta em folha, guarda reta curta, cabo de couro. Precisa ler diferente da Guilda no slot. | a guarda | `metal`, `leather` |
| `veiled_short_sword` | Espada curta de ferro velado | `held3d` | A mesma forma, ferro escuro com veio ciano no fio e no sulco, que **pulsa** (padrão de item mágico vivo). | o veio no sulco | `metal`, `crystal` (pulso) |

Não entram como item novo: **lingote de ferro**, **minério de ferro** e **carvão** usam os do jogo (`iron_ingot`,
`raw_iron`, `charcoal`), com o componente de pureza. As **ferramentas da casa** são o martelo, a tenaz e o raspador
com uma marca no item (componente, O4), sem ícone próprio.

## Estágios da peça em obra (forja: `META["variants"]`, novo)
O motor ganha uma lacuna genérica: um item com **variantes de desenho escolhidas por uma propriedade** (aqui
`oldstories:stage`, 0 a 3). O build pinta cada variante (`build(variant=i)`) e o install escreve uma textura e um
modelo por variante e os `overrides` no modelo do item. A propriedade é registrada no Java na O5, quando a peça
ganhar o componente; até lá o item mostra o estágio 0.

## Cor e material
- **Ferro de forja** (`FERRO_FORJA`): o ferro da Espada da Guilda mais frio e mais escuro nas sombras, com carepa
  (manchas pretas-azuladas) nas peças que passaram pelo fogo (tenaz, peça em obra, raspador).
- **Freixo** e **couro**: as rampas da picareta e da Espada da Guilda.
- **Barro refratário:** bege acinzentado, queimado até o preto na borda.
- **Véu:** `CRISTAL` do Cajado do Véu (do Véu profundo ao Lume).
- **Brilho:** só nas peças de ferro velado (pulso na textura, nunca halo).
- **Animação:** pulso nos veios do lingote e da espada de ferro velado; nada mais.
- **Evitar:** latão e ouro; ferramenta lendo como arma (o martelo não pode virar martelo de guerra); peça em obra
  lendo como espada pronta (sem guarda nem cabo, espiga crua); o cadinho lendo como vaso de flor.

## Regras de jogo
- Pilha: ferramentas e espadas 1; cadinho 16; materiais e peça em obra 64 (a peça em obra com dados diferentes não
  empilha mesmo assim).
- Sem classe Java nova nesta etapa. Na O4 (2026-11-29) a tenaz segura a peça (`oldstories:held_piece`) e o
  martelo bate na bigorna da oficina; o raspador só ocupa o slot 3 até a fundição (O5). Falta a arte da
  **tenaz cheia** (propriedade `oldstories:holding`: 1 fria, 2 quente).

## Lang
O install junta `name`/`name_en` de cada arquivo.

## Teste no jogo
`/give @s oldstories:<id>` para cada um; inventário, moldura, chão, 1ª e 3ª pessoa nos três 3D; os ferro velado
pulsando; `workpiece` mostra a barra (estágio 0).
