# Ficha: Lingoteira (`ingot_mold`)

> Status: ficha e forma aprovadas em 2026-11-28; instalada no mesmo dia, Java sem compilar, aguarda o teste no jogo.
> Etapa O3 de `docs/OFICIOS_FERRARIA.md`. QA sem erro nem aviso.
> **Peça incompleta de propósito:** o uso fica para a O4 e a O5: ver "Voltar nesta peça".

## Conceito
- **Uma frase:** um molde grosso de ferro preto, com um munhão de cada lado, atravessado sobre dois calços de
  tijolo refratário.
- **O que é e para que serve:** recebe o metal derretido do cadinho e mostra o lingote esfriando (spec 8.1). O
  jogador lê a hora de tirar pela cor, sem abrir menu.
- **De quem é e de onde vem:** o ferreiro da vila, Reino central. Fica no chão, ao lado do braseiro.
- **Investimento (em palavras):** de ofício: ferro fundido e tijolo, carepa, fuligem. Sem madeira, latão ou enfeite.
- **Referências:** `forge_hearth` (mesmo tijolo, mesmo ferro e mesma rampa de brasa), `quench_barrel` (estados e
  ferro da oficina), `crucible`, `veiled_iron_ingot` (a forma e o veio ciano do lingote), `wall_lantern` (piso:
  ferro contra algo aceso).

## Como é visto no jogo
- **Trabalhando:** a 1 a 3 blocos, de pé, olhando para baixo. A cavidade é o que o jogador olha.
- **Da porta e do terreiro:** a 4 a 12 blocos, de dia e de noite. De longe vale a silhueta (molde no alto, vão
  embaixo); quente se lê pela cor e pela luz.

## Forma
- **Tipo da forja:** `shape`, face `floor`, com estados. `k=2`.
- **Silhueta escolhida:** "Berço de tijolo": duas pilhas curtas de tijolo, vão escuro no meio, o molde pousado em
  cima, um pouco mais largo que o apoio, com os munhões saindo pelas pontas.
- **Ponto focal:** a boca da cavidade, com o metal ou o lingote.
- **Onde vai o detalhe:** (1) a cavidade: uma só, grande, em trapézio, com paredes inclinadas em degraus e a borda
  grossa com um bico de entrada num dos lados longos; (2) os munhões, com a ponta mais grossa, por onde a tenaz
  vira o molde; (3) os tijolos: fiadas desencontradas, um canto lascado, fuligem em cima e escorrido de carepa.
- **Cavidade:** 8 × 6 px na boca (7 × 5 no fundo); o metal fundido fica 0,5 px abaixo da borda (mais fundo, sumia visto de lado). Vazia, mostra o fundo com o desmoldante claro
  (cinza de giz nos cantos) para não ler como buraco preto.
- **Medidas (como ficou):** molde de 11 px de comprimento (15 com os munhões), 9 px de fundo, 3 px de altura; topo a
  8 px do chão, na altura do aro do braseiro. Pilhas de 4,5 px com vão de 3 px (mais finas liam como pernas de
  banquinho). Bico na frente. Tudo dentro do bloco.
- **Orçamento:** até ~40 elementos.
- **Colisão e contorno:** uma caixa só (`outline="bounds"`). Não senta. Só no chão; gira com `facing` (o lado longo
  fica de frente para quem pôs).

## Estados (`metal` + `cast`)
`metal`: `iron`, `veiled`. `cast`: `empty`, `molten`, `orange`, `red`, `cold`. `empty` só vale com `iron` (o outro é
corrigido). São 9 combinações.

| `cast` | Ferro | Ferro velado | Luz |
|---|---|---|---|
| `empty` | cavidade vazia | (não existe) | 0 |
| `molten` | líquido branco-amarelo, nível, com a superfície se mexendo | o mesmo, com filetes ciano rodando no branco | 12 |
| `orange` | lingote formado, laranja vivo, quinas mais escuras | laranja com os veios ainda apagados, mais claros | 9 |
| `red` | vermelho fundo, pele escura se fechando | vermelho com os veios aparecendo em ciano fraco | 5 |
| `cold` | ferro cinza, com carepa e um reflexo no topo | ferro escuro com os veios ciano pulsando devagar | 0 (veiled: 3) |

- **Líquido × lingote:** `molten` é plano e enche a cavidade até as paredes; do `orange` em diante o lingote tem
  quinas, encolhe (fresta escura em volta) e sobe um degrau no meio. Dá para distinguir pela forma, não só pela cor.
- **Calor no molde:** em `molten` e `orange`, a borda de dentro da cavidade pega um reflexo quente. O resto do ferro
  e o tijolo são iguais em todos os estados.
- **Estado padrão** (na mão, no cartão, na mesa e na obra): `iron`, `orange`, para a ferraria posta na obra ler
  como em uso.

## O8-6: o lingote frio de ferro e de aço (2026-12-07, aprovada e instalada; aguarda o jogo)
O lingote que esfria no molde passa a ser o mesmo dos itens novos, para quem tira da lingoteira reconhecer o que tem
na mão:
- **`iron` / `cold`:** o ferro do mod (`oldstories:iron_ingot`, "Ferro de molde"): cinza neutro fosco, mais claro, uma
  mancha alongada de carepa de través no topo, quinas de perto um tom acima (gasto, não polido). Hoje é um cinza
  azulado com manchas pontilhadas.
- **`steel` / `cold`:** o aço do mod (`steel_ingot`, "Barra de revenido"): cinza-azulado frio, fio polido na quina
  longa de perto e o revenido (palha, bronze, azul) numa ponta, só nas rampas. Hoje é só o ferro em azul.
- **Quente (`molten`, `orange`, `red`):** igual ao ferro nos dois (metal quente é cor de calor); no `red` do aço a pele
  escura se fecha menos (o aço sai mais limpo).
- O velado não muda (arte guardada para o tier do Véu).
- **Como ficou:** o revenido do aço é uma mancha só, contínua e de borda irregular (palha onde o fio polido acaba,
  bronze, azul fraco na ponta), forte no fio e nas laterais, fraca no degrau de cima, nunca no topo. A 1ª versão, em
  quatro faixas chapadas com púrpura, lia como arco-íris ("bandeira") e foi recusada: púrpura fora.

## Cor e material
- **Materiais:** tijolo refratário (o do braseiro), ferro fundido (`IRON` da oficina, mais fosco), metal quente
  (a rampa da brasa do braseiro), ferro frio e o `CRISTAL` do Véu (as do lote).
- **Brilho:** só pela luz do bloco e pela cor. Sem halo.
- **Animação:** `molten` 4 quadros (~1,6 s, interpolado); `orange` e `red` um pulso lento (~4 s); `cold` velado
  pulsa os veios (~4 s); `cold` de ferro e `empty` parados.
- **Evitar:** ler como bigorna, comedouro, forma de pão ou floreira; lingote de ouro (o `orange` não pode virar
  barra amarela lisa); cavidade rasa que vira um adesivo; lava vanilla.

## Motor
- Nenhuma lacuna prevista: `shape` com `states`, `state_fix` e `state_light` já existem (barril e braseiro).
- Java: `IngotMoldBlock` (um `ShapeBlock` com `metal` e `cast`) e o registro em `ModBlocks`. **Fica sem compilar.**
- **Fora desta etapa:** partículas, som, esfriar sozinho e tudo o que está em "Voltar nesta peça".

## Voltar nesta peça (O4 e O5)
**O4:** [x] ligado ao núcleo (braseiro) a até 4 blocos e contado como estação da oficina (2026-11-29). Ainda sem clique; o direito de uso entra com ele, na O5. O nível de equipamento na nota é da O6.

**O5:**
- [ ] Receber o despejo do cadinho com a tenaz (gesto, jato de metal, faíscas, som).
- [ ] Esfriar sozinho (`molten` → `cold`), com os tempos em JSON.
- [ ] Guardar pureza e autor; tirar o lingote `cold` (ou antes, com a tenaz) e voltar a `empty`.
- [ ] Vapor ou fumaça rala enquanto quente; queimadura em quem puser a mão.

## Regras de jogo
- Nesta etapa é decorativa, e o estado só muda por `/setblock`.

## Lang
- pt-br: Lingoteira · en: Ingot mold

## Teste no jogo
`/give @s oldstories:ingot_mold`; as 9 combinações por `/setblock` com `metal` e `cast` e os quatro `facing`;
animações sem salto; luz por estado; contorno e colisão; a 1 a 3 blocos de cima e a 6 e 12 blocos, de dia e de
noite; ao lado do braseiro, do barril e da bigorna.
