# Ficha: Tonel de cerveja (`ale_tun`)

> Status: pedido em 2026-11-28 (versão grande do `ale_keg`); forma aprovada e instalado em
> 2026-11-28 (120 elementos, avisos aceitos); aguardando teste no jogo.

## Conceito
- **Uma frase:** a versão grande do barril de cerveja: um tonel comprido no cavalete, com a mesma marca de cevada,
  torneira de latão e duas canecas num banco.
- **Pedido do usuário:** "outra versão com um tonel mais comprido; pode ocupar 2 blocos, até 2x2".
- **Dono, investimento, cores e materiais:** os do [`item_ale_keg.md`](item_ale_keg.md).

## Como é visto no jogo
No fundo da taverna ou da adega, de 4 a 12 blocos. É a peça grande da parede do bar.

## Forma
- `shape`, só `floor`, `k=2`, textura de 128 (a de 64 não cabe). Sem Java novo.
- Ocupa 2 de largura, 2 de fundo e 2 de altura. O bloco posto é o da frente, à direita de quem olha.
- Tonel de 28 px de comprimento (o pequeno tem 12) e 25 de diâmetro com os aros; aduelas em 5 alturas.
- Colisão e contorno numa caixa (`collision_box`).

## Limites sem Java de multibloco
- As outras 7 casas continuam sendo ar: dá para pôr blocos dentro da peça (a construção tem que deixá-las
  livres).
- O contorno só é mirado pela casa do bloco posto.
- O jogo não testa colisão nas casas em diagonal: o quadrante do fundo, do lado de fora, pode ser atravessado.
  Encostado na parede e num canto isso não aparece.

## Lang
- pt-br: Tonel de cerveja · en: Great ale tun

## Teste no jogo
`/give @s oldstories:ale_tun`; pôr nos 4 sentidos (conferir para onde cresce); contorno mirando em várias partes;
andar contra ele de frente, de lado e por cima; encostado na parede e solto; sumiço da peça ao virar a câmera;
de dia e à luz de lanterna; a 4, 8 e 16 blocos.
