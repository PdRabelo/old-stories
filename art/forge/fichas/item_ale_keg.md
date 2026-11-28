# Ficha: Barril de cerveja (`ale_keg`)

> Status: aprovada em 2026-11-28 (conceito "Tonel no cavalete", marca da cervejaria, acabamento "cuidado");
> forma aprovada e instalado em 2026-11-28 (91 elementos, aviso aceito); aguardando teste no jogo. Versão grande:
> [`item_ale_tun.md`](item_ale_tun.md)

## Conceito
- **Uma frase:** um tonel gordo de carvalho deitado num cavalete de vigas, com a marca da cervejaria na tampa,
  torneira de latão e uma caneca num banquinho aparando o pingo.
- **O que é e para que serve:** é a cerveja da casa, atrás do balcão. Só decora: diz de longe "aqui é a taverna".
- **De quem é e de onde vem:** do taverneiro da Campina. Tanoaria de vila do Reino; a cevada na tampa é a marca
  de quem faz a cerveja.
- **Investimento (em palavras):** cuidado: carvalho encerado, aros de ferro com rebites e torneira de latão. Gasto
  onde a mão pega, com mancha de cerveja sob a torneira.
- **Referências:** `docs/MESA_BLOCOS_LOTES.md` (Taverna); `barrel` (mesma família de aduelas e aros, ponto de
  partida e não molde); `bar_stool`, `bar_counter` e `bottle_shelf` (vizinhos na cena).

## Como é visto no jogo
- **Onde e de que distância:** dentro da taverna, atrás do balcão e encostado na parede, de 3 a 10 blocos, de
  frente e de três quartos. O balcão (1 bloco) esconde a parte de baixo: o tonel tem que aparecer por cima dele.
- **Perspectivas que importam:** frente a 6 blocos, três quartos (barriga e cavalete), de lado, dois ou três em
  fileira, luz baixa de taverna.

## Forma
- **Tipo da forja:** `shape`, só `floor`, `k=2`. Sem Java novo.
- **Silhueta escolhida:** disco alto e barrigudo erguido do chão sobre um cavalete aberto (vão escuro embaixo),
  com a torneira saindo para a frente.
- **Ponto focal:** a torneira de latão (o único metal quente e claro), na parte de baixo da tampa, com a caneca de
  espuma logo abaixo. A marca da cevada é o segundo ponto, mais calmo que o latão.
- **Onde vai o detalhe:** (1) tampa: tábuas ou anéis, aro escuro das aduelas em volta, cevada pintada e gasta,
  número a giz; (2) torneira, mancha sob ela, caneca e banquinho; (3) cavalete: dois berços grossos recortados que
  abraçam a barriga, com travessa.
- **Tamanho e orçamento:** cerca de 16 px de largura e 24 de altura (1,5 bloco: eixo em y ~15), 16 de
  profundidade, contando torneira e caneca. A tampa da frente fica recuada (z ~ -4) para a torneira e a caneca
  caberem no bloco. Meta: até 70 elementos (o aviso de 60 pode ser aceito).
- **Peça:** hospedeiro é o chão. Colisão sólida com contorno numa caixa (`outline="bounds"`). Sem luz, sem sentar.
  A peça passa meio bloco para cima: o bloco de cima deve ficar livre.

## Cor e material
- **Materiais:** carvalho encerado, mais quente e escuro que o do `barrel`, em dois tons de aduela; ferro com
  rebites nos aros; vigas escuras (`WOOD_DARK`) no cavalete; latão (`BRASS`) na torneira; caneca de madeira ou
  estanho com espuma creme.
- **Rampas:** carvalho mel-escuro, tampa um a dois tons mais clara; cevada em ocre palha sobre um fundo verde
  garrafa apagado; giz em branco sujo.
- **Brilho:** nenhum.
- **Animação:** nenhuma.
- **Evitar:** parecer o `barrel` ampliado; aros grossos (já recusados no jogo); aros de latão; emblema grande e
  vivo que dispute com a torneira; caneca virando um cubo solto sem alça.

## Regras de jogo
Decorativo (mundo imutável).

## Lang
- pt-br: Barril de cerveja · en: Ale keg

## Teste no jogo
`/give @s oldstories:ale_keg`; pôr nos 4 sentidos; um só, 2 e 3 lado a lado; atrás do balcão com a prateleira na
parede; colisão e contorno (inclusive o meio bloco de cima); de dia e à luz de lanterna; a 3, 8 e 16 blocos.
