# Ficha: Capim alto (`tall_meadow_grass`)

> Status: rascunho (Projeto Mesa, lote 1, onda 1, 2026-11-26). Fonte: `docs/VITRINE_1_BLOCOS.md`, seção 0 e
> "Capim alto" na seção 5 ("2 alturas; verde e palha. Faz o campo ondular de perto"). Sem entrevista.
>
> **Aprovada na parada 1 (2026-11-26).** Conceito A (capim de pendão). As 2 alturas são variantes do mesmo id (L2 já existe).
>
> **Fase 3 (onda 2, 2026-11-26): forma feita, aguardando a parada 2.** `blocks/tall_meadow_grass.py`, 2 variantes
> (alto 16 px, três hastes; baixo 11 px, uma haste), pintura chapada (fase 4 não feita). Ensaio instalado; olho em
> `cena:campo`. Três passadas: (1) palha 49% e hastes dobradas lia como trigal; (2) hastes verdes até o meio,
> pendões em tons médios, mais folhas: palha 32%; (3) haste do meio curvada (não espeta) e folha seca em arco.
> Abaixo da ficha: palha do alto em ~32% (meta 25-30%); o verde claro some sobre o `grass_block` tingido (de cima,
> o tufo é raiz escura + pontos de palha); peso 1:1 sem ajuste fino; a cena sem deslocamento XZ desenha fileiras.

## Conceito
- **Uma frase:** capim de pendão: um tufo verde e baixo de onde sobem duas ou três hastes finas cor de palha,
  com pendões leves que pendem para um lado, em duas alturas sorteadas pela posição, para a linha de cima do
  campo subir e descer.
- **O que é e para que serve:** a vegetação de enchimento da campina. Cobre o chão entre as flores, quebra a
  lisura do `grass_block` e dá ao campo uma segunda camada (verde embaixo, palha em cima) que ondula de perto e
  pinta o campo de dourado de cima.
- **De quem é e de onde vem:** de ninguém. É o campo de feno nativo do Reino central, que ninguém ceifou ainda;
  o fim do verão da zona inicial (próspero, mas gasto).
- **Investimento (em palavras):** simples. Uma planta de enchimento, repetida aos milhares: poucos tons, sem
  brilho e sem enfeite. A ideia está na silhueta (duas camadas, pendão que pende) e no sorteio das alturas, não
  no detalhe.
- **Afinidade e lore:** nenhuma.
- **Referências:** ficha da vitrine (acima); `blocks/ivy.py` (ponto de partida da pintura: `Sprite` 16x16 cor
  livre, partes "caule" e "folha" em dois verdes); `blocks/field_herb.py` (o que **não** repetir: a espiga de
  grãos dourados é o sinal de "erva colhível"); o vanilla `short_grass` e `tall_grass` (o que **não** virar:
  um leque de folhas verdes pontudas, todas da mesma cor e da mesma altura).

## Os dois conceitos

**A. Capim de pendão (escolhido).** Base verde densa e baixa (folhas de 1 px, em leque desencontrado, uma ou duas
dobradas no meio e caindo); por cima, duas ou três hastes de palha de 1 px que passam do verde e terminam num
pendão aberto, ralo, que **pende** para um lado (cacho de 3 a 5 px de pontos soltos, não uma espiga). Verde e
palha são mistura **dentro** do tufo (verde embaixo, palha em cima; uma folha seca de palha no meio do verde), não
variantes de cor. As 2 alturas são duas variantes: alto (pendão em 15-16 px) e baixo (pendão em 10-11 px, só uma
haste).
- *Lê de perto:* a camada de palha flutua acima da massa verde e a linha dos pendões sobe e desce de tufo em tufo
  (variante + 4 rotações + deslocamento XZ do jogo). *De cima:* os pendões são a parte mais alta e mais clara do
  sprite, então o campo vira verde salpicado de dourado, diferente do gramado liso.
- *Por que ele:* a onda vem da diferença de altura **da camada clara**, que é a que o olho segue; funciona com o
  sorteio aleatório de rotação que o `plant` já faz (o tufo é quase simétrico, só o pendão pende); não confunde
  com o vanilla (que não tem pendão nem palha) nem com a `field_herb` (espiga de grãos em blocos, 3D); e o verde
  embaixo, baixo e escuro, é o canteiro onde as flores do campo aparecem.

**B. Capim acamado (alternativa).** O vento deitou o capim: as folhas sobem e se curvam em arco para um lado,
com as pontas caindo, e o tufo vira uma crista de onda (um gancho, não um leque). Verde e palha viram as duas
variantes: o alto é verde e em pé até a curva; o baixo é palha, mais deitado, quase rente. Lê como campo
penteado pelo vento, de longe.
- *Por que não:* a crista só lê como onda se todos os tufos se curvarem para o mesmo lado, e o `plant` sorteia
  4 rotações (o campo ficaria descabelado, não penteado); exigiria uma opção nova no motor (`rotate=False`) e
  mesmo assim as duas placas do X se curvam para lados diferentes. Fica como alternativa se o usuário preferir
  a leitura "vento" à leitura "duas camadas".

## Como é visto no jogo
- **Onde e de que distância:** no chão da campina, aos montes, entre as flores do campo (outro subagente, lote 1)
  e nas beiradas de caminho e cerca. De perto, andando no meio dele (0 a 6 blocos: o pendão e a altura
  desencontrada); a 16 blocos (a massa de duas camadas); de cima, no mapa isométrico (o salpicado de palha
  sobre o verde).
- **Perspectivas que importam:** o tufo sozinho de lado (o pendão pende e não fura o céu como um espeto); um
  campo de 6x6 com as variantes e o deslocamento do jogo, de pé, a 6 e a 16 blocos; o mesmo campo de cima, a
  ~45°, sobre `grass_block` com a cor do bioma `oldstories:campo` (`#8db360`); de noite (sem brilho, tem que
  sumir junto com o chão, não acender); misturado com as flores (a flor tem que ganhar o olho).

## Forma
- **Tipo da forja:** `plant` (cruz, sem colisão; o Java já põe deslocamento XZ e o blockstate já sorteia 4
  rotações). Sprite 16x16, cor livre, `outline=False`, como a hera.
- **As 2 alturas:** **duas variantes do mesmo id**, sorteadas pela posição (como a pedra vanilla): `alto`
  (variante 0, pendão em 15-16 px, duas ou três hastes, a do meio com o pendão mais alto) e `baixo` (variante 1,
  base verde até 7-8 px, uma haste, pendão em 10-11 px). Peso 1:1 (ajustar olhando o campo: se o alto dominar,
  2:3 a favor do baixo). Cada variante também tem a crista **assimétrica** (um lado mais alto que o outro), então
  as 4 rotações e as duas placas do X dão mais alturas aparentes sem custo. Variantes em `plant` **não existem
  hoje** (ver Lacunas); sem elas, o plano B é um sprite só com a crista bem assimétrica (a onda sai das rotações
  e do deslocamento, mais fraca) ou dois ids.
- **Por que não 2 blocos de altura:** o `plant` vai até 16 px; capim de 2 blocos seria tipo novo (Java, seção 7
  da vitrine) e taparia a vista do mapa e do jogador numa zona inicial. Capim até o joelho-coxa (1 bloco) basta;
  o "alto" é contra o `short_grass` vanilla (13 px), não contra o `tall_grass`.
- **Silhueta escolhida:** leque verde baixo e ralo + hastes finas que passam dele e pendões que pendem; ~35-45%
  do sprite cheio, o resto vazio (o chão aparece entre os tufos).
- **Ponto focal:** os pendões de palha clara contra o céu e contra o verde de baixo (o maior contraste de valor
  da peça, e o ponto mais alto). Todo o resto é mais calmo: base verde escura, folhas médias, a folha seca num
  tom de palha mais escuro.
- **Onde vai o detalhe:**
  1. o pendão: pontos soltos em 2 tons de palha, pendendo (a ponta mais baixa que o nó), sem forma de espiga;
  2. a quebra do leque: uma folha dobrada no meio caindo para fora e uma folha seca de palha, que tiram a cara
     de "leque vanilla";
  3. a raiz: 2 linhas de baixo mais escuras e largas (5-7 px), encostando no chão (o QA cobra), para o tufo
     não parecer espetado.
- **Tamanho e orçamento:** 16x16, até ~10 cores por variante, 1 a 2 pedaços (QA); haste e pendão ligados.
- **Bloco:** sem faces de cubo; 2 variantes; som `grass`; sem luz; sem item especial (o item do plant é o
  próprio sprite, `item/generated`).

## Cor e material
- **Materiais:** `plain` (folha e haste chapadas de 1 px; volume só pelo tom claro em cima de cada folha, como a
  hera). Pendão: pontos sem perfil.
- **Rampas (do escuro ao claro, RGB explícito; afinar no cartão):**
  - verde (base e folhas): ~(34,54,30), (58,88,42), (92,126,56), (132,162,78) — o meio-tom perto da média do
    `grass_block` tingido de `#8db360`, a raiz bem mais escura (sombra no chão);
  - palha (hastes, pendão, folha seca): ~(116,92,54), (168,138,82), (206,182,120), (230,212,160) — ocre
    desbotado, puxando para a "Palha" (`d`) e o "Pergaminho velho" (`e`) da casa.
- **Brilho:** nenhum.
- **Animação:** nenhuma (ver Lacunas).
- **Evitar:**
  - virar o vanilla: leque só de folhas verdes, mesma altura, pontas em espeto;
  - virar a `field_herb`: espiga de grãos dourados em degraus (é o sinal de colhível; o pendão é ralo e pende);
  - palha amarela-limão (briga com o botão-de-ouro) ou creme-branca (vira margarida): o pendão é ocre desbotado;
  - palha demais: o campo fica seco e morto; a palha é ~25-30% dos pixels cheios, no topo;
  - massa cheia sem vazio: de cima vira tapete e esconde as flores.

## Lacunas do motor (só relatadas; nada implementado)
1. **Variantes em `plant`** (a que importa). Hoje `model.VARIANT_KINDS` = só cubos, e o blockstate do `plant`
   é a lista fixa de 4 rotações. Faltaria, só em Python (o `PlantBlock` não muda): aceitar `variants`/
   `variant_weights` em `CROSS_KINDS`, gerar `<nome>`, `<nome>_v1` (textura e modelo), e um blockstate com a
   lista ponderada **variante × 4 rotações** (peso de cada entrada = peso da variante); o QA de planta por
   variante (o laço do build já roda por variante). Sem isso: sprite único assimétrico (plano B).
2. **Prévia de campo.** O `preview.scene` de planta põe 7 tufos espaçados num chão cinza, sem variante, sem
   rotação e sem o deslocamento XZ. Para julgar "ondula de perto" precisa de um canteiro denso (6x6 ou 8x8,
   todo cheio) sobre `grass_block` com a cor do bioma, com variante e rotação sorteadas como no jogo
   (`variant_at`) e o deslocamento XZ, de pé (a 6 e a 16 blocos) e de cima (o mapa). Junto com as flores, se
   der.
3. **Cor fixa, sem tinta de bioma.** O `plant` não tem `BlockColor`; o verde é fixo. Serve na `campo`
   (`#8db360`); em `floresta` (`#79a84f`) ou outros biomas vai destoar do chão. Tingir só o verde e não a palha
   pediria modelo próprio (duas cruzes, uma com `tintindex`) e Java. Proposta: não fazer; o capim é da campina.
4. **Sem vento.** Planta em cruz não balança sem shader, e textura animada (`.mcmeta`) balançaria todos os tufos
   **em sincronia**, o que lê mecânico. Não proposto.
5. **Onda de campo inteiro é do worldgen.** O bloco dá a onda de perto (alturas desencontradas). A onda grande
   (faixas de capim denso e ralo, o campo "penteado") é densidade por ruído no worldgen/construção, não forja.
   Nota para a sessão de worldgen: trocar o `patch_grass_plain` vanilla do `oldstories:campo` por este capim.

## Regras de jogo
- Mundo indestrutível: planta sem colisão, sem coleta, sem loot útil (o install faz a loot table padrão).

## Lang
- pt-br: Capim alto · en: Tall meadow grass
- desc: "Capim de pendão da campina, verde embaixo e cor de palha em cima."

## Teste no jogo
- `/setblock ~ ~ ~ oldstories:tall_meadow_grass` em várias posições: as duas alturas aparecem sorteadas, com
  rotação e deslocamento.
- Um campo de ~8x8 cheio, numa clareira da `campo`: de pé andando no meio, a 6 e a 16 blocos; a linha dos pendões
  sobe e desce? O verde da base casa com o `grass_block`?
- O mesmo campo com flores do campo no meio: as flores ganham o olho e aparecem acima do baixo?
- Do alto (voando, ~45°) e no mapa da mesa: salpicado de palha sobre verde, sem grade.
- Ao lado do `short_grass` vanilla e da `field_herb` madura: não pode parecer nenhum dos dois.
- De noite: some com o chão, sem acender. Contorno de seleção (caixa 12x14 do `PlantBlock`) e som de grama.
