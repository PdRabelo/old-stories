# Ficha: Canoa do Rio (`river_canoe`)

> Status: feita e instalada em 2026-12-31, no lugar do barco de escadas e lajes da cena da lanterna ("horrível e sem detalhes").
> Aguarda o olhar no jogo.

**Pedido.** O barco da cena da lanterna precisa ter detalhe. Escada e laje não dão curva de casco a um barco de um bloco e meio de boca:
a peça virou da forja.

**Conceito.** A canoa de quem subiu o rio e não voltou. A vila a mantém pronta para ele: manta dobrada com camisa limpa, botas,
remos, corda. Na tábua pintada da borda há um risco para cada noite em que a lanterna foi acesa.

**Visto.** Do cais, de cima, a 2 a 10 blocos. À noite, de longe, pela lanterna.

**Silhueta.** Casco trincado (cada fiada monta por fora da de baixo), borda que sobe nas pontas, proa em broto de samambaia
enrolado, que é o motivo da várzea. **Ponto focal:** a lanterna na volta do broto; depois, os riscos.

**Tipo.** `shape` de chão com `looks`, uma peça por bloco ao longo do eixo: 0 proa, 1 cavernas, 2 banco, 3 manta, 4 remos, 5 popa. A do
Vau é 0, 1, 3, 4, 2, 5, com a popa virada ao contrário. Oito blocos de ponta a ponta. O comprimento se escolhe pelo número de meios.

**Limites.** Só o bloco do meio tem colisão; a boca passa 6 px para os vizinhos. A luz de verdade é um bloco `light` na cena.
A proa tem 62 elementos (aviso do QA em 60).
