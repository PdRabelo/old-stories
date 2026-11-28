# Ficha: Telha de ardósia (`kingdom_slate_roof`)

> Status: rascunho (Projeto Mesa, lote 1, onda 1, 2026-11-26) | aprovada em — | forma aprovada em — |
> instalado em — | aprovado no jogo em —
>
> **Aprovada na parada 1 (2026-11-26).** Conceito A (losango com trama de catedral) mantido. L1 e L4 já existem: usar `META["roof"]=True` se o desenho tiver direção (o gume molhado em cima tem), e a variante 1 chega à escada, então a peça quebrada não precisa morar na v0. Trama: mirar repetição ≤ 0,10 e justificar.

> **Fase 3 (onda 2, 2026-11-26): forma pronta, aguardando a parada 2.** `blocks/kingdom_slate_roof.py`:
> junta = diagonais `(x±y) % 8 == 0` (8 losangos, labels à mão, sem gerador na biblioteca); `patches` com
> bisel 0 e o relevo pintado com `mark` (gume "^" +0,8, aresta de baixo −0,7 = linha de sombra de 2 px com a
> junta). Trama: rampa `ardosia_roxa` (hue +26) nas peças (4,0) e (12,8); repetição 16 = 0,059. `roof=True`
> (+ cumeeira). Órfãos 48–56% (aviso): é a natureza da linha diagonal de 1 px, não grão; justificado.
> Ficou para a fase 4: a variante 1 (peça nova e lasca) quase não aparece; tom por peça e desgaste finos.

## Conceito
- **Uma frase:** ardósia cortada em **losango** (a "escama de ponta"), assentada em diagonal, azul-acinzentada e
  molhada no gume de cima de cada peça: o telhado que, visto do mapa, diz "aqui é a Igreja, o castelo, a guilda".
- **O que é e para que serve:** telhado de igreja, catedral, castelo, Guilda dos Aventureiros e solares (ficha
  em `docs/VITRINE_1_BLOCOS.md`, seção 1, "Telha de ardósia"). Bloco cheio + escada e laje; a escada é o telhado
  inclinado, a laje o beiral e a água rasa, o bloco cheio a cumeeira e o enchimento.
- **De quem é e de onde vem:** do Reino central, das obras caras: ardósia trazida de longe, cortada por mestre
  telhador a serviço da Igreja e das casas nobres. Contrasta de propósito com a telha de barro do povo
  (`kingdom_roof_tile`) e o colmo dos sítios (`kingdom_thatch`).
- **Investimento (em palavras):** caro e ordenado, mas não novo: pedra cortada e pregada uma a uma, com chuva de
  muitos anos; uma ou outra peça trocada, mais escura. Nada de ouro, nada de brilho mágico.
- **Afinidade e lore:** a Igreja manda muito no Reino (GDD §4, reino central). A ardósia é o sinal visível do
  poder dela e das casas nobres no mapa de cima.
- **Referências:** ficha da vitrine (acima); ponto de partida técnico `blocks/imperial_brick.py` (cor livre,
  `patches` com junta funda, família) e `blocks/town_plaster.py` (calibragem da repetição 16); telhados reais
  de ardósia em losango (cobertura "em diamante" francesa e alemã) e a policromia de ardósia das igrejas
  góticas tardias (losangos de outro tom formando desenho no telhado).

## Os dois conceitos

### A. "Ardósia em losango" (escolhido)
- **Leitura:** grade **diagonal** de losangos que se sobrepõem (cada ponta de baixo cobre o encontro das duas
  de baixo). Losango com diagonais de 8 px: 8 peças por bloco, em 4 fileiras de 2, cada fileira deslocada meia
  peça (é a "meia-escama por fileira" da ficha, só que em ponta).
- **A ideia própria (Chisel/Macaw's):** o **losango de catedral**. Um quarto das peças, sempre as mesmas
  posições do tile (os centros (4,0) e (12,8)), um tom mais escuro e um pouco mais violeta. Como o tile repete
  em cada bloco, essas peças desenham no telhado inteiro uma **trama maior de losangos pontilhados**, a
  policromia de ardósia das igrejas. De perto é escama; a 8–16 blocos e no mapa aparece o desenho. A repetição
  por bloco aqui é o motivo, não um defeito; contraste baixo (um passo de rampa, ΔL ≈ 0,05) para não virar
  xadrez.
- **Por que ganhou:**
  1. **Lê diferente dos outros dois telhados em qualquer distância:** barro = fileiras horizontais com capas
     alinhadas em coluna; colmo = fio vertical fino; ardósia = **diagonal**. Mesmo em cinza (daltonismo, noite)
     as três se separam pela direção das linhas.
  2. **Sobrevive ao motor (ver "Lacunas"):** o topo da escada da família é travado no mundo (uvlock), então
     a textura não acompanha a queda do telhado. O losango quadrado é simétrico em 90° e 180°: fica certo nas 4
     águas de um telhado de quatro águas, no bloco cheio e na laje. A escama redonda (B) só fica certa numa
     água.
  3. **Não é deepslate:** `deepslate_tiles` e `deepslate_bricks` são grades **ortogonais** escuras (L 0,26–0,54);
     esta é diagonal, mais clara (L ≈ 0,48–0,78) e mais azul.
  4. **Não é o tijolo imperial** (o outro cinza-azulado da casa, fiadas 16x4, escuro e gasto): mais claro, mais
     azul, diagonal e com gume molhado claro.

### B. "Escama de peixe miúda" (alternativa)
- **Leitura:** escamas redondas de 4 px de largura, 4 fileiras por bloco, meia escama de deslocamento; cada
  escama com o gume de cima claro e molhado e uma meia-lua de sombra embaixo da borda curva (a escama de cima
  cobrindo a de baixo). É a leitura literal da ficha e o telhado de "castelo de conto".
- **Por que perdeu:**
  1. **Direção:** a escama tem "para baixo". Com o topo da escada travado no mundo, ela só aponta morro abaixo
     na água que cai para o **sul**; na do norte aponta para cima e nas de leste e oeste corre de lado. No mapa
     isométrico de cima, 3 das 4 águas de uma catedral saem erradas.
  2. **Grão:** 16 peças de 4 px é o mesmo grão de `deepslate_tiles` e o mesmo ritmo de 4 fileiras da telha de
     barro; a 16 blocos o recorte redondo some e sobra uma grade fina, só a cor separa.
- **Quando volta:** se a família ganhar o modo "telhado" (lacuna 1), a escama redonda passa a apontar morro
  abaixo nas 4 águas e vira uma alternativa forte, mais "fantasia" de perto. Mesmo assim, o grão de 4 px precisa
  ser conferido contra o deepslate no cartão.

## Como é visto no jogo
- **Onde e de que distância:** (1) **de cima, no mapa isométrico da mesa** (o principal: telhados são o que o
  mapa mostra); (2) no jogo, de baixo e de 3/4, a 8–32 blocos (o telhado da catedral é visto de longe pela
  vila); (3) de perto, só de cima de uma torre ou andando no telhado.
- **Perspectivas que importam:** topo de escada (as duas metades do degrau) e espelho do degrau; telhado de
  duas e de quatro águas lado a lado com o de barro e o de colmo; contra o reboco creme e a cantaria clara; de
  dia e com luz baixa (o gume molhado não pode sumir à noite nem virar faísca de dia).

## Forma
- **Tipo da forja:** `cube_all` + família `["slab", "stairs"]` (ficha da vitrine). Laje vertical e muro não
  (telhado não usa).
- **Silhueta escolhida:** a da escada e da laje vanilla (a família copia os moldes do jar). A "forma" deste
  bloco é a do **telhado montado**: degraus de escada com a trama diagonal correndo contínua de um degrau a
  outro (uvlock garante a continuidade na projeção de cima).
- **Ponto focal:** o **gume molhado** (o "^" claro de 1 px nas duas arestas de cima de cada losango), o
  contraste mais alto do tile; ele desenha as escamas e brilha "úmido". Todo o resto (corpo da peça, junta,
  as peças escuras da trama) fica um ou dois passos mais calmo.
- **Onde vai o detalhe:**
  1. as arestas: gume claro em cima, sombra de 1 px embaixo de cada ponta (a peça de cima projetando sobre as
     duas de baixo); a junta é um tom escuro da própria ardósia, nunca preto;
  2. o tom por peça (cada losango o seu, `tone` baixo) e as peças escuras da trama;
  3. desgaste mínimo: um canto lascado em uma ou duas peças por tile (`chips` baixo), mais nada no meio.
- **Tamanho e orçamento:** tile 16x16, 8 losangos (diagonais de 8 px), cor livre, material `stone`/`brick`
  (faixa de 6 a 10 tons; mirar 8). Repetição 16: a trama é intencional, mas o QA vai acusar acima de 0,08;
  mirar ≤ 0,10 e justificar no relatório, ou baixar o contraste da trama até passar.
- **Bloco: faces, variantes e pesos, família:**
  - faces: as 6 iguais (`cube_all`);
  - **variante 0 = a do telhado** (a família usa só a 0; um telhado é 90% escada): trama de catedral, mais
    **uma** peça quebrada/escura discreta já dentro dela, porque as variantes não chegam à escada;
  - **variante 1** (ficha: "algumas escamas mais escuras ou quebradas"): 2–3 peças trocadas (uma mais escura e
    mais nova, uma com a ponta lascada mostrando a junta); só aparece em bloco cheio (cumeeira, enchimento,
    parede revestida). Pesos 3:1;
  - família: `slab`, `stairs`.

## Cor e material
- **Materiais:** pedra cortada (`patches` com bisel e junta funda, como o `imperial_brick`), sem grão solto.
- **Rampas:** derivada da `Ferro` da casa (`h i j k`), **mais clara e mais saturada para o azul** que a do
  tijolo imperial: algo como `t.rs.ramp("ardosia", "ferro", chroma≈1.3, light≈+0.10)`, matiz puxando para o
  azul-ardósia (não para o verde-azulado do Véu: ciano é magia na casa). Corpo das peças em L ≈ 0,58–0,68;
  gume molhado até L ≈ 0,78 (perto do "Fio" `#a8afbb`, um pouco mais azul); junta e sombra em L ≈ 0,45–0,50
  (nunca abaixo de 0,40: deepslate começa ali). Peças da trama: um passo mais escuras e com o matiz levemente
  para o violeta (ardósia roxa de Gales), não para o preto.
- **Brilho:** só o gume molhado (pintura, sem luz). Nenhuma emissão.
- **Animação:** nenhuma.
- **Evitar:** cinza neutro (vira pedra vanilla); escuro (vira deepslate e some de cima no mapa); ciano (vira
  Véu); preto na junta; luz do tile inteiro (claro em cima, escuro embaixo: xadrez de blocos); a trama forte
  (vira tabuleiro, o erro que a ficha da telha de barro também teme).

## Lacunas do motor (relatar ao agente principal; nada implementado aqui)
1. **A escada não sabe que é telhado.** `family.py` copia o blockstate vanilla de `stone_brick_stairs`, que usa
   `uvlock: true` nas rotações; e o modelo `stairs` dá ao topo a UV da posição. Resultado (conferido no jar):
   o topo de toda escada mostra a textura com o "alto" sempre para o **norte**. Qualquer desenho com sentido
   (escama redonda, fileira capa-canal, fio de colmo) só corre certo na água que cai para o sul. Isto atinge
   também `kingdom_roof_tile` e `kingdom_thatch` (a ficha da telha pede "as fileiras correm no sentido da
   água"). O que faltaria: um modo `family=["stairs:roof"]` (ou `META["roof"]=True`) em que a escada sai **sem
   uvlock** nas rotações em Y e com a textura do topo girada para a face de queda do modelo base (`facing=east`
   cai para oeste), mais uma textura `top` própria. Cantos (inner/outer) de telhado de quatro águas continuam
   com emenda; é o limite do vanilla. **Este bloco contorna com o losango simétrico; não depende disso.**
2. **Variantes não chegam à família.** A escada e a laje usam só a variante 0; num telhado (quase todo
   escada) a variante 1 da ficha quase não aparece. Contorno: a peça quebrada vai discreta dentro da variante
   0. O que faltaria: a família gerar o blockstate da forma com a lista ponderada de modelos por variante
   (`model`, `model_v1`... em cada estado).
3. **Não há gerador de escamas no `TileCanvas`.** Existem `bricks`, `planks`, `bands` e `cells`; nenhum faz
   losango nem escama redonda com deslocamento. Fazer no arquivo do bloco com numpy seria reescrever o que a
   biblioteca devia dar (`licoes.md`, "prova da fábrica"). Proposta: `c.scales(w=8, h=8, shape="diamond" |
   "round" | "pointed", offset=0.5)` → `(labels, junta)`, periódica, com a máscara "aresta de cima" e "sombra
   embaixo" de cada peça (serve também à telha de barro, ao colmo em feixes e a escamas de mob/peixe).
   Enquanto não existir, dá para compor os labels peça a peça com `c.poly` (losango) — é só composição, mas
   avisar.
4. **O bisel do `patches` é claro em cima E à esquerda.** No losango, isso acende a aresta de baixo à
   esquerda também (errado para a sobreposição). Contorno: `bevel` baixo e o gume pintado com `t.mark` só na
   máscara "aresta de cima". Com a lacuna 3 resolvida, a máscara vem pronta.
5. **O cartão não mostra telhado.** O `_family_card` põe a escada solta no chão; não há cena de telhado de
   duas e quatro águas, de cima, nem os três telhados do Reino lado a lado. Sem isso, a fase 3 não consegue
   julgar o sentido da escama nem a separação ardósia × barro × colmo no mapa. Proposta: uma cena `roof` no
   `scene.py`/`showcase.py` (telhado de 4 águas 5x7 com cumeeira, vista isométrica a 16 e 32 blocos, e os três
   telhados juntos sobre reboco).

## Lang
- pt-br: Telha de ardósia (família: "Laje de telha de ardósia", "Escada de telha de ardósia", gerados) ·
  en: Slate Roof Tiles (família: "Slate Roof Tiles Slab", "... Stairs")
- `META`: `name="Telha de ardósia"`, `name_en="Slate roof tiles"`, `kind="cube_all"`, `sound="stone"`,
  `variants=2`, `variant_weights=[3, 1]`, `family=["slab", "stairs"]`, `desc="Ardósia cortada em losango. O
  telhado da Igreja, do castelo e das casas nobres."`

## Teste no jogo
- `/give @s oldstories:kingdom_slate_roof`, `..._stairs`, `..._slab`; criativo para pôr.
- Montar um telhado de **quatro águas** 5x7 (escadas nos 4 sentidos, cantos inner/outer, laje no beiral,
  bloco cheio na cumeeira) sobre paredes de `town_plaster`: conferir que a trama diagonal fica certa nas 4
  águas e contínua entre os degraus.
- Ao lado, os mesmos telhados em `kingdom_roof_tile` e `kingdom_thatch`: de cima (voar a 30–40 blocos), a 16
  e a 32 blocos de 3/4; as três têm que se separar pela direção das linhas, não só pela cor.
- Lado a lado com `deepslate_tiles` e `imperial_brick`: não pode confundir com nenhum.
- Uma parede 5x5 de bloco cheio: a variante 1 sorteada não pode desenhar mancha; a trama de catedral não pode
  virar tabuleiro.
- De dia e à noite (o gume molhado lê nos dois, sem faiscar).
