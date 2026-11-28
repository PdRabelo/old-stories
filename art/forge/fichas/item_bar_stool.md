# Ficha: Banqueta de balcão (`bar_stool`)

> Status: aprovada e forma aprovada em 2026-11-27 | instalado em 2026-11-27 | aguarda teste no jogo (Java de sentar sem compilar)

## Conceito
- **Uma frase:** tamborete alto de três pernas, assento redondo de carvalho gasto no meio pelo uso e aro de ferro
  para apoiar o pé, que fica junto ao balcão da taverna.
- **O que é e para que serve:** assento alto do bar da taverna da Campina. Decora (a fileira de banquetas é o que
  diz "aqui se bebe no balcão") e **dá para sentar** (clique direito com a mão vazia), uma por bloco, sem emendar
  com a vizinha: cada banqueta é um objeto.
- **De quem é e de onde vem:** do taverneiro, mobília de carpinteiro de vila. Madeira de carvalho da Campina, o
  aro é do ferreiro da mesma rua.
- **Investimento (em palavras):** cuidado. Três pernas e um aro de ferro simples, mas com marcas de uso: o centro
  do assento polido pelo atrito, uma rachadura, pés lascados, ferro escurecido e claro só nas bordas.
- **Referências:** `tavern_bench` (mesma madeira, mesmo sentar), `barrel` (anéis na tampa, `shape` k=2),
  `bar_counter` (ficha em VITRINE_1_BLOCOS 3.2: a banqueta fica ao pé dele).

## Como é visto no jogo
- **Onde e de que distância:** dentro da taverna, de 3 a 10 blocos, em fileira junto ao balcão; de frente e de 3/4.
  Quem passa pela rua vê pela janela.
- **Perspectivas que importam:** dia e luz baixa de taverna, de lado (as três pernas), de cima (o assento com
  anéis), sentado (o assento tem que ficar abaixo do tampo do balcão).

## Forma
- **Tipo da forja:** `shape`, face `floor`, `k=2`, com colisão e contorno em caixa única (`outline="bounds"`).
  **Sentar:** `shape` ainda não senta (só `connected`, que emenda). Mudança pequena de Java: `ShapeBlock` ganha
  `seat`/`seat_height` (mesmo `SeatEntity`), o install grava no JSON, `ModBlocks` lê. Sem tipo novo.
- **Silhueta escolhida:** cogumelo alto: disco grosso sobre três pernas abertas, com o aro de ferro entre elas.
- **Ponto focal:** o topo do assento: anéis de tora claros, o centro polido mais claro que a borda. É o maior
  contraste da peça (mel claro contra pernas café e ferro preto-azulado).
- **Onde vai o detalhe:** (1) topo do assento: anéis, polimento, rachadura; (2) aro de ferro com gasto nas bordas;
  (3) pés lascados.
- **Tamanho e orçamento:** 12 px de altura de assento (balcão tem 16), disco de 11 px de diâmetro, 2 px de
  espessura, pernas abertas para ~13 px no chão. Menos de 30 elementos.
- **Peça:** só `floor` (banqueta não vai na parede nem no teto); `facing` gira a peça (a perna da frente é a que
  aponta para o norte). Colisão sólida. Sem luz. Senta com a mão vazia, altura de assento 0,75.

## Cor e material
- **Materiais:** assento = fatia de tora de carvalho (`parts.log` com `profile`, anéis nas faces de cima e de
  baixo, madeira clara `WOOD_LIGHT`); pernas = `P.wood(WOOD_DARK)`; aro = `P.iron(IRON)`.
- **Rampas:** as da casa (`WOOD_LIGHT`, `WOOD_DARK`, `IRON`, `RINGS`), mais uma rampa de madeira polida só no
  centro do assento, derivada da `WOOD_LIGHT` (um tom acima).
- **Brilho:** nenhum.
- **Animação:** nenhuma.
- **Evitar:** quatro pernas retas (vira banquinho de cozinha); perna grossa e pesada (a peça tem que ficar leve
  para sentar ao lado de outra); aro que atravessa a perna sem tocá-la (solto no ar) ou que vira disco; couro e
  tacha de latão (taverna de campina, não casa nobre).

## Regras de jogo
- Decorativa (mundo imutável). Sentar: `seat=True`, `seat_height=0.75` no META.

## Lang
- pt-br: Banqueta de balcão · en: Bar stool

## Teste no jogo
`/give @s oldstories:bar_stool`; pôr em fileira de 1, 2 e 4 encostadas num balcão (não podem emendar nem colidir
com ele); virar para os 4 lados; sentar com a mão vazia (o quadril tem que ficar na altura do assento, as pernas
abaixo do tampo do balcão); agachar-se não senta; duas pessoas na mesma banqueta (a segunda não senta); levantar
(cai em cima da banqueta, não dentro dela); contorno de seleção e colisão; de dia e de noite; a 4, 8 e 16 blocos.
