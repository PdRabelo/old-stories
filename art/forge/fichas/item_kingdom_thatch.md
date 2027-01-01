# Ficha: Colmo (`kingdom_thatch`)

> Status: rascunho (Projeto Mesa, lote 1, onda 1, 2026-11-26). Fonte: ficha "Colmo" de
> `docs/VITRINE_1_BLOCOS.md` (seção 0 + ficha), que substitui a entrevista.
>
> **Aprovada na parada 1 (2026-11-26).** Conceito A (fiadas com franja). Aprovados **2 ids**: `kingdom_thatch` (novo) e `kingdom_thatch_old` (velho, com musgo), cada um com família slab+stairs e 3 variantes de detalhe; o velho importa a pintura do novo. Usar `META["roof"]=True` (L1 resolve o fio atravessado nas águas leste-oeste; cumeeira `_ridge` gerada).

## Conceito
- **Uma frase:** colmo penteado em **fiadas de meio bloco**: cada fiada é fio fino dourado que acinzenta para a
  ponta e termina numa franja desfiada; como a fiada tem 8 px, **toda laje e todo degrau de escada ganham a
  própria franja** na borda de baixo, e um telhado de escadas lê como um telhado de colmo de verdade, fiada
  sobre fiada.
- **O que é e para que serve:** telhado dos sítios, casas camponesas, celeiros e galinheiros. É o "rural" do
  mapa de cima, ao lado da terracota (`kingdom_roof_tile`, comum) e da ardósia (`kingdom_slate_roof`, rico ou
  sagrado).
- **De quem é e de onde vem:** do camponês do Reino central. Palha de trigo e centeio dos próprios campos,
  amarrada em feixes e penteada no telhado; trocada aos poucos, então nova e velha convivem na mesma casa.
- **Investimento (em palavras):** humilde e bem-feito: um material só, sem enfeite, o capricho está na ordem
  do fio e na franja.
- **Referências:** ficha da vitrine; `archipelago_plank.py` (veio contínuo, variantes só de detalhe),
  `town_plaster.py` (superfície calma calibrada contra a repetição 16), `imperial_brick` (família); a
  ficha do lote C como o que não se quer (textura limpa sem ideia).

## Os 2 conceitos

### A (escolhido): "Colmo penteado em fiadas"
- **Leitura:** pelo fino e ordenado (1 px por fio) com uma quebra desfiada a cada meio bloco. De perto, fio;
  a 8 blocos, o ritmo das fiadas; de cima, "pelo penteado" com degraus.
- **A ideia (o que o faz não ser só uma textura):** a fiada tem exatamente a altura da laje. Conferido nos
  moldes vanilla que a família copia: o lado da laje de baixo e o degrau de baixo da escada usam as linhas
  8-16 da textura; a laje de cima e o degrau de cima usam as linhas 0-8. Com a franja pintada nas linhas 7 e
  15, **cada laje e cada degrau terminam numa franja**, sem modelo novo. A forma (a escada do telhado) faz o
  desenho; a textura só obedece a ela.
- **Fiada (8 px), de cima para baixo:** 1 px de sombra irregular embaixo da franja da fiada de cima (não é
  reta: segue os dentes da franja); 4-5 px de fio vertical dourado, 3-4 tons alternados por fio, com fios
  soltos fora de fase; 2 px de ponta acinzentada; a franja: dentes de 1-2 px de comprimento sorteado, pontas
  claras (cinza-palha) contra a sombra da fiada de baixo.
- **"Dourado em cima, acinzentado embaixo"** vale **por fiada** (8 px, segundo harmônico: não desenha a grade
  na parede), nunca no tile inteiro (o README proíbe luz do tile). No telhado inteiro, o construtor faz o
  mesmo em grande: colmo novo perto da cumeeira, velho perto do beiral.

### B (alternativa): "Feixes amarrados em escama"
- Feixes distintos de 4 px de largura por 8 de altura, desencontrados meio feixe por fiada, cada um com a
  ponta cortada arredondada e uma marca de amarração em cima: leitura de "telhado de molhos", mais grossa e
  mais desgrenhada.
- **Por que não:** de cima é uma grade de unidades desencontradas, a mesma leitura da escama de ardósia e das
  fileiras da telha (os três telhados virariam o mesmo desenho em três cores); a amarração em faixa é
  exatamente o que faz o fardo de feno vanilla; o feixe de 4 px é mais grosso, não "fio mais fino". O A é o
  único dos três telhados que lê por **fio**, e isso o separa no mapa mesmo em tom parecido.

## Como é visto no jogo
- **Onde e de que distância:** (1) de cima, no mapa isométrico da mesa: a face de cima dos degraus e das lajes
  mais os espelhos dos degraus em ângulo; (2) no jogo, a 4-16 blocos, telhado de casa baixa, quase sempre de
  baixo para cima e de 3/4, onde a franja de cada degrau é o que se vê.
- **Perspectivas que importam:** telhado de escadas de 1 e de 2 águas (nos dois eixos), cumeeira de lajes,
  beiral de laje de cima sobrando para fora da parede de reboco, de dia e no fim da tarde; a 25% (de longe)
  ao lado da telha e da ardósia.

## Forma
- **Tipo da forja:** `cube_all` com cor livre (`color="free"`), `META["family"] = ["slab", "stairs"]`.
- **Silhueta escolhida:** a dos moldes vanilla (o motor não muda a família); o desenho do telhado vem da
  escada, e a franja pintada marca cada meio bloco.
- **Ponto focal:** a **linha da franja**: pontas claras contra a sombra da fiada de baixo, o maior contraste
  do bloco (ΔL ~0,25). Todo o resto (o corpo do fio) fica 1-2 tons mais calmo, ΔL pequeno entre fios.
- **Onde vai o detalhe:** (1) os dentes da franja (comprimento sorteado, fase diferente nas duas fiadas do
  tile); (2) a passagem dourado → cinza dentro da fiada; (3) fios soltos e um ou outro fio mais escuro
  (palha de centeio) para quebrar o pente.
- **Bloco:** as 6 faces iguais (`all`). Na face de cima a franja corre em X e o fio em Z.
- **Variantes:** a ficha da vitrine pede "nova" e "velha". **Recomendo 2 ids, não 2 variantes:** variante no
  motor é sorteio por posição (blockstate ponderado), e nova dourada sorteada com velha cinza vira um xadrez
  de remendos; e a família só usa a variante 0. Então:
  - `kingdom_thatch` (nova, mais dourada) e `kingdom_thatch_old` (velha, cinza-castanha com musgo na sombra
    das fiadas e em algumas pontas), cada um com a família `slab` + `stairs`; o arquivo do velho importa a
    pintura do novo e troca rampas e musgo (um desenho, duas peles);
  - dentro de cada id, **3 variantes de detalhe** (sorteio): fase dos dentes, fios soltos, e um remendo de
    palha mais nova só na variante 2 (peso menor), para a repetição 16 ficar abaixo de 0,08.
- **Orçamento:** textura 16x16; sem elementos novos.

## A franja na laje e na escada: o que o motor faz e o que falta
- **Como a família funciona hoje** (`family.py`): copia blockstates e modelos vanilla do jar
  (`stone_brick_slab`/`stairs`), troca nome e **põe a mesma textura em todas as chaves** (`#top`, `#side`,
  `#bottom`). Não aceita elemento extra, nem segunda textura, nem `render_type`.
- **O que sai com o motor atual:** a franja **pintada** do conceito A (ver acima). Lê a 4-16 blocos como
  borda de fiada; não quebra a silhueta (nada sobra para fora do degrau).
- **O que falta para uma franja de geometria** (fios pendurados para fora da borda): família com modelos
  próprios por forma (elementos extras, `render_type` cutout e uma chave `#fringe`). Mesmo assim a laje não
  sabe qual lado é o beiral (não tem estado de conexão): a franja sairia nos 4 lados e entre lajes vizinhas.
  Por isso **não vale mexer na família para isso**.
- **Alternativa proposta (P2, fora desta ficha, motor atual):**
  - `kingdom_thatch_eave` (beiral de colmo), `shape` com face `ceiling` (e `wall`): uma aba de pontas de
    palha de comprimentos desencontrados pendurada na frente do bloco, posta embaixo da laje/escada que sobra
    para fora da parede; `skin("kingdom_thatch")` para emendar com o telhado; a franja de verdade, com
    silhueta, só onde o construtor quer;
  - `kingdom_thatch_ridge` (cumeeira), `beam`: rolo de palha ao longo da cumeeira com varas cruzadas
    (espetos em losango, o enfeite clássico do colmo) e tufo nas pontas `end_a`/`end_b`. É o "Chisel" do
    colmo e o que diria "telhado de colmo" de cima mesmo com pouca área.
- **Lacuna de orientação (vale também para `kingdom_roof_tile`):** a escada vanilla usa `uvlock: true`, então
  a face de cima fica presa ao mundo: o fio corre sempre em Z. Em telhado que desce para norte ou sul, o fio
  segue a água (certo); que desce para leste ou oeste, o fio fica atravessado na água. Para resolver: família
  com textura por chave (uma `top` girada 90°) e `uvlock` desligado na escada, uma vez na biblioteca. Sem
  isso, a construção do E2 prefere águas norte-sul no colmo.

## Cor e material
- **Materiais:** palha (sem material próprio no motor). `material="plank"` (faixa 5-8) serve; se a
  passagem dourado → cinza + sombra + ponta pedir 9 tons, falta uma faixa `thatch` (6-9) em
  `core.MATERIAL_COLORS` (lacuna pequena, decisão do principal).
- **Rampas (do escuro ao claro), colmo novo:** rampa derivada de `["b", "c", "d", "e"]` com croma ~0,6
  (Palha da casa é laranja demais): sombra `#4b3f30`, fundo `#6b5a40`, fio `#94794f`, dourado `#b89a63`,
  luz `#cdb583`; ponta cinza-palha de `["i", "j", "e"]` com croma baixo: `#8f897a`, `#aca592`.
- **Colmo velho:** cinza-castanho, nunca azulado (não pode encostar na ardósia): `#4a463e`, `#6c675b`,
  `#8f8b7d`, `#a8a493`; musgo de `Campo` com croma ~0,6: `#56623a`, `#76804c`, só na sombra das fiadas e em
  poucas pontas.
- **Contraste da casa:** mais escuro que o reboco (`town_plaster`) com folga; mais frio e mais claro que a
  terracota; mais quente e com fio visível ao lado da ardósia. Conferir os três telhados juntos a 25%.
- **Brilho / animação:** nenhum.
- **Evitar:** fardo de feno vanilla (amarelo saturado, faixa reta e escura de amarração, fio de 2 px):
  **nenhuma faixa reta** cruzando o tile; a separação das fiadas é sempre a franja dentada. Luz de cima para
  baixo no tile inteiro (xadrez). Grão solto de ruído (fio é linha contínua de 3+ texels).

## Lang
- pt-br: Colmo · Colmo velho (família: "Laje de colmo", "Escada de colmo", geradas pelo `family.names`)
- en: Thatch · Old thatch

## Teste no jogo
- `/setblock` do bloco, da laje (bottom/top) e da escada (os 4 `facing`, `half=top`, `shape` inner/outer).
- Telhado de 2 águas de escadas num eixo norte-sul e num leste-oeste (conferir o fio da face de cima), com
  cumeeira de lajes e beiral de laje de cima sobrando sobre reboco.
- A franja de cada degrau a 4, 8 e 16 blocos, de baixo e de 3/4, de dia e no fim da tarde.
- Colmo novo e velho no mesmo telhado (novo em cima, velho no beiral): a passagem lê como palha trocada aos
  poucos, não como dois materiais.
- Lado a lado com terracota e ardósia, e ao lado de um fardo de feno vanilla: não pode confundir.

## Fase 3 (onda 2, 2026-11-26): forma, antes da pintura fina
- Arquivos: `art/forge/block/blocks/kingdom_thatch.py` (`paint()` + rampas `GOLD`/`TIP`) e
  `kingdom_thatch_old.py` (importa `paint`, rampas `OLD`/`OLD_TIP`, corpo `shift=-0.45`, musgo e remendo em
  cores exatas). Ambos `roof=True`, família slab+stairs(+ridge), 3 variantes com peso 4/4/2.
- Fiada de 8 px: sombra de 1 px que segue os tufos (funda sob o tufo, meia no vão), meia-sombra, corpo de
  fio de 1 px (tons vizinhos sempre diferentes, 2 fios de centeio escuros, 1 claro, 2 fios soltos), ponta
  cinza de 1-2 px e a franja: tufos de 1 a 3 fios com comprimento sorteado, vãos de 1-2 (desvio -2..+1 px).
- Julgado na cena do olho (`art/forge/out/block/kingdom_thatch_cena_telhado.png`, close em
  `kingdom_thatch_close.png`): cada degrau e cada laje terminam na franja; cantos de quatro águas certos.
- Fica para a fase 4: avisos de "ruidosa"/órfãos (no limite), 10-15 cores no velho (faixa `plank` 5-8; o
  musgo e o remendo saem exatos), remendo do novo quase invisível, tom fino das rampas contra telha e ardósia.

## Situação (2027-01-01): refeito para o Vau

- `art/forge/block/blocks/kingdom_thatch.py` escrito de novo (os arquivos da fase 3 não existem mais), conceito A,
  **só este id**: sem `kingdom_thatch_old`. Nome no jogo: "Telhado de Palha" (no lugar de "Colmo").
- `cube_all`, `roof`, família laje e escada (a cumeeira sai junto). 4 variantes, pesos 8/7/3/2: dois penteados, um
  punhado de centeio, uma palha atravessada.
- Cor: palha curtida e acinzentada (claridade 57, agitação 8,5), o claro dos três telhados do Vau. Cada fio acinzenta
  numa altura própria, para a ponta cinza não virar faixa.
- Instalado só em ensaio; julgado na cena do olho ao lado de `moss_roof` e `wet_shingle`. Falta o veredito no jogo.
- Limites conhecidos: de perto o fio de 1 px com franja reta pode lembrar ripa de madeira; de longe as fiadas formam
  riscas horizontais regulares (é o desenho do conceito). A franja é pintada, não sai da silhueta.
