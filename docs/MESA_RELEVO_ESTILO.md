# Carta de estilo do relevo (o piso do épico)

> R0 do plano do relevo ([`MESA_RELEVO.md`](MESA_RELEVO.md), seção 8). A IA confere esta carta na prévia **antes**
> de mostrar uma proposta. É **piso, não molde**: as referências dizem o nível, não a forma; cada lugar tem silhueta
> própria. **Só o usuário troca as referências** (como as listas de qualidade de mobs e blocos).

## 1. As referências (do usuário, 2026-11-28)

Prints do Wynncraft em [`referencias/relevo/`](referencias/relevo/). O que cada uma ensina:

| Print | O que ensina |
|---|---|
| [`1_mt_wynn_vulcao`](referencias/relevo/1_mt_wynn_vulcao.webp) | o marco visto de longe: cone escuro e nu em cima, borda branca, cratera funda; **floresta densa subindo a saia**; faixas de penhasco cinza nos flancos de baixo; a planície em volta já é ondulada, com lagos e trilhas |
| [`2_macico_nevado_costa_arcos`](referencias/relevo/2_macico_nevado_costa_arcos.webp) | massa nevada em **domos empilhados**, não em cristas finas; a costa é falésia com **arcos e bocas de caverna no pé**; uma cachoeira cai do platô direto no mar; terraços de grama com as curvas de nível aparentes (faixas de 1 bloco) |
| [`3_falesias_brancas_torres`](referencias/relevo/3_falesias_brancas_torres.webp) | rocha clara em **torres de blocos verticais** (paredes retas, topos achatados); a face desce em degraus até a praia; campo de pilares no mar; vegetação só nos bolsões planos |
| [`4_arcadas_sobre_bacia`](referencias/relevo/4_arcadas_sobre_bacia.webp) | a montanha **abre arcadas** (bocas enormes em arco) sobre uma bacia habitada; a parede de baixo em faixas avermelhadas; o teto avança sobre o vazio |
| [`5_mesas_cogumelo_estratos`](referencias/relevo/5_mesas_cogumelo_estratos.webp) | mesas-cogumelo com **estratos coloridos** em faixas; abismos escuros entre elas; pontes ligando topos; vilas em cima |
| [`6_BOM_arco_irregular_porta_da_gaveta`](referencias/relevo/6_BOM_arco_irregular_porta_da_gaveta.png) | **o bom, nosso** (2026-11-30): a porta da gaveta. Arco cheio de irregularidade, "coisa de Avatar", fantasy, não parece da realidade. Visto no jogo por cima da floresta de bétulas, chama atenção no bom sentido |
| [`7_RUIM_paredao_escada_gaveta`](referencias/relevo/7_RUIM_paredao_escada_gaveta.png) | **o ruim, nosso** (2026-11-30): o paredão da gaveta. Chapado, com padrão visível; mesmo com níveis, **parece uma escada**; formas retas e geométricas, "feito em lote para cumprir tabela" |

(As 6 e 7 são a vista do jogador, `relevo rochas` / `relevo lugar`, dos mesmos lugares das prints do usuário.)

## 2. As regras (o que a IA confere)

**Regra 0 (do usuário, 2026-11-30): irregularidade é melhor do que padrão.** Em world building, forma irregular
chama atenção no bom sentido (quando faz sentido); padrão visível, degraus iguais, faces chapadas e formas retas e
geométricas parecem coisa feita em lote. A prova é o mesmo lugar: o arco (6) aprovado, o paredão (7) reprovado.
Na prática:
- prefira **forma 3D irregular** (pedra no ar: arco, lábio, cogumelo, prateleira; salão de bolhas) a parede de mapa
  de alturas, que só sabe ser vertical, em degraus ou rampa;
- nada de **degraus de mesma altura** (`planalto` com `patamar`, patamares 119/104/90 de 15 em 15): varie
  (17, 41, 23), some degraus, emende com encosta;
- nada de **beira em linha reta**: recorte, avance pontas, abra reentrâncias;
- **se o pedido só sai com padrão** (um paredão alto e longo só com o mapa de alturas, um muro de montanhas
  reto), **avise antes de fazer**: "alerta: assim vai ficar chapado/em escada; proponho X para ficar irregular".
  A carta mede (seção 3: `escada`, `reto`) e o aviso aparece na prévia.

**Forma**
1. **Toda área de destaque tem um protagonista vertical**: algo que se vê de longe e passa a mediana do lugar em 40+
   blocos.
2. **Transição é escarpa ou degrau, nunca rampa morna.** Entre o épico e a campina: patamares, falésia, garganta.
3. **Paredão alto tem reentrância ou boca** (câmara, gaveta, arcada, caverna): face lisa de 60+ blocos sem nada é
   parede de caixa.
4. **Nada regular sem ruído**: contorno circular, anéis de mesma largura, patamares todos iguais, laterais retas
   (cara de caixa). Varie o raio, quebre os anéis em manchas, curve as pontas para dentro do vizinho.
5. **Topos por tipo de rocha**: neve em domos e cristas arredondadas; rocha clara em blocos de topo achatado; mesas
   com borda recortada.

**Pele**
6. Neve **por altura com a linha ondulando** (`faixa`), e na encosta forte rocha clara misturada (`ingreme: "so"`).
7. Paredes altas em **faixas** (estratos de 3 a 6 blocos de cor diferente) quando a rocha pede (mesas, arcadas).
8. Vegetação **nos patamares e na saia**, nunca na face vertical; floresta densa sobe a saia dos marcos.

**Água**
9. Cachoeira épica é **lagoa na beira + salto** (ver [`MESA_PINCEIS.md`](MESA_PINCEIS.md), seção 3); quedas em
   andares são bem-vindas (salto, poço, salto).
10. Lagos pequenos nos patamares; nenhuma água em escada descendo encosta.

## 3. As medidas automáticas (a prévia calcula)

`python -m mesa relevo previa ...` imprime e grava em `previa.json` (`carta`), por `mesa/terreno/carta.py`:

| Medida | O que é | Limite num lugar de destaque |
|---|---|---|
| morno | fração das janelas de 64 x 64 com desnível < 10 | até 35% |
| protagonista | quanto o ponto mais alto passa da mediana | 40+ blocos |
| maior paredão | o maior desnível em 4 blocos de distância | 30+ blocos |
| parede | fração das colunas com desnível de 12+ em 4 blocos | (informativo) |
| desnível p90 | o desnível típico das janelas de 128 | 30+ blocos |
| **escada** (regra 0) | os patamares ao lado de paredão caem em 3+ níveis de espaçamento quase igual | variação do espaçamento 25%+ (a gaveta: 89/103/118, 3% → aviso) |
| **reto** (regra 0) | fração das janelas de 64 com paredão de 24+ cuja beira é quase uma reta | até 45% (a gaveta 57% → aviso; o vale encantado 41%) |

Passar do limite gera **aviso**, não trava. A campina mansa entre os destaques tem direito a ser morna: a carta vale
para o recorte do lugar épico, não para a vitrine inteira.

**Calibração (2026-11-28, Campina):**

| Recorte | morno | protagonista | maior paredão | p90 | Leitura |
|---|---|---|---|---|---|
| maciço da gaveta | 1% | 174 | 135 | 190 | passa em tudo |
| vulcão do sul | 30% | 175 | 20 | 157 | **falta paredão**: o Mt. Wynn tem faixas de penhasco nos flancos de baixo; os degraus de 7 da saia não chegam lá |
| planalto do leste (topo) | 68% | 38 | 38 | 62 | o topo é uma mesa grande e lisa: morno demais para destaque |
| meio da campina | 42% | 80 | 14 | 42 | campina: morno é esperado |

## 4. A autocrítica antes de mostrar (checklist)

- [ ] As medidas passam, ou cada aviso tem motivo dito ao usuário.
- [ ] Olhei a oblíqua de **pelo menos dois lados** (a forma engana de um lado só).
- [ ] Nada com cara de caixa, anel ou régua (regra 4).
- [ ] A transição para o vizinho é escarpa ou degrau (regra 2).
- [ ] O paredão alto tem boca ou reentrância (regra 3).
- [ ] A água foi desenhada junto e o `mesa relevo agua` está limpo.
- [ ] Comparei lado a lado com a referência que o usuário deu para este lugar e dei uma nota honesta.
