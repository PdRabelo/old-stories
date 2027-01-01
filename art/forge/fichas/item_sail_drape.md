# Ficha: Pano Pendurado (`sail_drape`)

> Status: feito em 2027-01-01, exportado só para ensaio. Aguarda o olhar no jogo.

**Pedido.** O mesmo linho, fino e solto, para porta de tenda, cortina de barco e toldo de barraca.

**Conceito.** Lona pendurada por ilhós numa corda, com a barra desfiada e ainda molhada.

**Tipo.** `shape` de teto com sete `looks`, sem colisão: 0 inteiro (corda e ilhós), 1 alto (topo de uma coluna), 2 meio,
3 barra (pé da coluna), 4 amarrado para a esquerda, 5 amarrado para a direita, 6 toldo.

**Decisões.**
- `shape` e não `pillar`: o `pillar` não tem `facing`, e o pano precisa fechar porta nos dois eixos.
- Dobras em sanfona de larguras diferentes, com a mesma costura do Pano de Vela.
- Toldo: lona quase deitada que avança para a frente, com a sanefa em barrigas macias (a ponta em triângulo lia como
  bandeirinha de festa).

**Limites.** A coluna se monta à mão pelo `look`. Os amarrados têm dois blocos de altura (descem para o bloco de baixo).
De certos ângulos rasantes o toldo quase some, porque se vê de quina.

**Substitui.** Lã e arenito na porta da tenda, na cortina do barco e no toldo.
