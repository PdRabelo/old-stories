# Ficha: Espantalho (`scarecrow`)

> Status: aprovada e forma (v2, neutra) aprovada em 2026-11-28 | instalado em 2026-11-28 | aguarda teste no jogo

## Conceito
- **Uma frase:** espantalho de cruz de madeira, camisa velha rasgada, cabeça de saco de aniagem com olhos de pano
  preto e boca de pontos retos, chapéu de palha surrado e palha seca saindo dos punhos e da barra: o marco
  **neutro e gasto** da plantação (revisão 2026-11-28: a primeira versão, simpática, foi recusada por infantil).
- **O que é e para que serve:** peça decorativa de 2 blocos de altura para os campos e hortas da Campina. É o que
  diz "aqui se planta" de longe e dá personalidade ao sítio do fazendeiro. A cabeça faz parte da mesma peça.
- **De quem é e de onde vem:** do fazendeiro da Campina, feito com a camisa velha da casa e palha da colheita
  passada. Madeira de carvalho, tecido de linho remendado.
- **Investimento (em palavras):** cuidado. Poucos materiais (madeira, linho, saco, palha), mas com marcas de uso:
  remendos, barra esfiapada, chapéu desbotado pelo sol, corda de amarração.
- **Referências:** `VITRINE_1_BLOCOS.md` §3.7 (`scarecrow`, P2), `MESA_PILOTO.md` (horta com espantalho no terraço),
  `smith_sign` (peça que passa do bloco, elementos até 32 px), `bar_stool` (`shape` com sentar e `outline`).

## Como é visto no jogo
- **Onde e de que distância:** no meio de plantações e hortas, a 4 a 16 blocos, de frente e de 3/4, também de
  cima (no mapa e voando sobre o campo, onde só o chapéu e os braços abertos aparecem).
- **Perspectivas que importam:** dia e fim de tarde, silhueta contra o céu (é onde o espantalho se lê), de perto
  (rosto de saco, remendos, barra esfiapada), de lado (a cruz tem que ter espessura, não parecer um papelão).

## Forma
- **Tipo da forja:** `shape`, face `floor`, `k=2`, 2 blocos de altura (elementos de 0 a 32 px; limite do formato
  é 32), 3 variantes sorteadas por posição (`variants`/`weights`). Sem Java novo.
- **Silhueta escolhida:** conceito A, o "T" clássico: poste vertical, travessa de braços abertos (~26 px de ponta
  a ponta), cabeça de saco e chapéu redondo de aba larga no alto.
- **Ponto focal:** o rosto de saco (olhos de pano preto, boca de pontos retos) sob a aba caída do chapéu.
- **Onde vai o detalhe:** (1) rosto e chapéu; (2) camisa com remendo e gola; (3) palha saindo das mangas e da
  barra, com tufos desencontrados; (4) pé do poste espetado no chão com uma pedra e um nó de corda.
- **Tamanho e orçamento:** ~32 px de altura, braços ±13 px, cabeça ~7 px, chapéu 14 px de aba. 72 elementos por modelo (79 na v2; acima dos 60 do aviso, aceito por ser peça de 2 blocos com detalhe).
- **Variantes:**
  - v0: camisa azul desbotada, remendo marrom, chapéu reto.
  - v1: camisa vermelha-tijolo, chapéu mais caído para um lado, palha mais comprida.
  - v2: como v0 com um **corvo** pousado no braço ou no ombro (poucos elementos, preto-azulado, bico claro).
- **Peça:** só `floor`, `facing` gira (frente para o norte). Contorno em caixa única (`outline="bounds"`) para a
  seleção não desenhar cada tufo. Colisão: **nenhuma** (decidido na fase 3: o `ShapeBlock` usa a mesma forma para
  contorno e colisão, então "só o poste" pediria Java novo; sem colisão o jogador atravessa o espantalho como a
  placa e a lanterna). Sem luz, não senta.

## Cor e material
- **Materiais:** poste e travessa = `P.wood(WOOD_DARK)` com `wear` alto e veio; camisa = pano remendado (material
  `painted`/linho a escolher, remendo em outro tom); saco = linho claro com costura; chapéu e palha =
  `WOOD_LIGHT` amarelado, palha com tufos desencontrados; corvo = ferro escuro (`IRON`) com reflexo azulado.
- **Rampas:** da casa onde existirem (`WOOD_DARK`, `WOOD_LIGHT`, `IRON`); azul e vermelho da camisa derivados
  de um tom desbotado (não saturado); saco e palha em ocre claro.
- **Brilho:** nenhum.
- **Animação:** nenhuma (textura estática; se um dia tiver vento, é de efeito, não de textura).
- **Evitar:** sorriso, botões, cor viva e ar de boneco (recusado na 1ª versão); cabeça de cubo liso; braços retos sem palha
  (viram uma cruz de cemitério); chapéu da mesma cor da palha da manga (perde o ponto focal); corvo grande
  demais; preto puro (use ferro azulado).

## Regras de jogo
- Decorativa (mundo imutável). Sem sentar, sem coleta. A construção deixa o ar do bloco de cima livre.

## Lang
- pt-br: Espantalho · en: Scarecrow

## Teste no jogo
`/give @s oldstories:scarecrow`; pôr no meio de uma plantação (a cabeça precisa de ar acima); virar para os 4
lados; ver as 3 variantes em fileira de campo; a 4, 8 e 16 blocos, de dia e de noite; contorno de seleção;
colisão do poste (e os braços não bloqueiam); pôr um bloco no espaço da cabeça (confere se atravessa o modelo).
