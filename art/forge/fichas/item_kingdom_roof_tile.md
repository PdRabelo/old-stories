# Ficha: Telha de barro (`kingdom_roof_tile`)

> Status: forma feita (fase 3), aguardando a aprovação da forma (parada 2). Projeto Mesa, lote 1, 2026-11-26.
> Conceito escolhido com o usuário: **C, capa-canal "assentada à mão"**, só textura (sem relevo real no modelo),
> 4 variantes. Se o resultado ficar fraco, o usuário melhora o motor (relevo em elementos) depois.

## Conceito
- **Uma frase:** telhado de capa-canal de gente trabalhadora, remendado ao longo de gerações: fiadas que não
  alinham, telhas de fornadas diferentes, uma ou outra trocada, rachada ou com musgo na junta.
- **O que é e para que serve:** telhado das casas comuns e oficinas e da maior parte da capital. É o bloco mais
  visto do mapa isométrico e **define a cor do Reino**. Cheio + laje + escada + cumeeira.
- **De quem é:** gente trabalhadora do Reino central; telha cozida em olaria de vila.
- **Investimento (em palavras):** simples e honesto, barro e musgo; a riqueza está no ritmo das fiadas e na
  variação de telha a telha, não em enfeite.
- **Ideia própria:** a **boca** da capa (lábio claro + meia-lua escura) no fim de cada fiada. No degrau da
  escada (espelho de 8 px) ela vira beiral de verdade, com as bocas de frente.

## Como é visto no jogo
- **De cima, no mapa isométrico:** faces de cima de escadas e lajes, em águas de 4 a 12 blocos.
- **No jogo, a 4–16 blocos:** o espelho dos degraus, o oitão e o beiral.
- **Perspectivas que importam:** 2 águas nos dois eixos, 4 águas, telhado em L; de cima, a 6 blocos, a 25%.

## Forma
- **Tipo da forja:** `cube_all`, `variants=4` (pesos 8/4/3/2), `roof=True`, `family=["slab", "stairs"]` (+ cumeeira
  `_ridge` automática do modo telhado).
- **Silhueta:** a da escada e da laje vanilla (o motor não tem relevo); o caráter vem do desenho casar com o
  degrau: 2 fiadas de 8 px, a aresta do degrau cai numa beira de fiada.
- **Ponto focal:** o lábio claro sobre a boca escura no fim de cada fiada.
- **Desenho (16×16):** 2 fiadas de 8 px. Cada fiada tem 3 unidades (canal de 1 px + capa de 4 ou 5 px), com
  largura e fase diferentes por fiada e por variante, então os canais não correm em linha reta de ponta a ponta.
  Capa em meio-cilindro (crista clara, flanco escuro à direita); sombra da fiada de cima nas 2 primeiras linhas;
  lábio na linha 5; boca em meia-lua nas linhas 6 e 7. Tom por telha (fornadas).
- **Variantes:** v0 limpa (8); v1 reparo: uma telha nova e mais clara + uma velha e escura (4); v2 uma telha
  rachada em zigue-zague + lasca no lábio de outra (3); v3 musgo só nos canais da metade de baixo, nas bocas e
  uns texels no flanco (2). O padrão e a cor base são os mesmos, para a escada e a laje casarem com o cubo.

## Cor e material
- **Material:** `brick`, 10 cores por variante.
- **Rampas:** terracota queimada em 7 âncoras (da sombra marrom-vinho ao laranja-tijolo suave); ocre mais claro
  para a telha nova; marrom-cinza para a velha; musgo olivado dessaturado (nunca verde-grama).
- **Brilho / animação:** nenhum.
- **Evitar:** laranja saturado, tijolo vanilla, escama (é a ardósia), grade de capas e fiadas no mesmo contraste,
  contorno e luz do tile inteiro.

## Teste no jogo
- `/setblock` das 4 `facing` da escada (`half=bottom` e `top`, `shape=straight/inner_left/outer_right`), laje e
  cumeeira (eixo X e Z), e as 4 variantes do cheio.
- Casa de reboco com 2 águas nos dois eixos e 4 águas, de cima, a 8 e a 16 blocos, de dia e de tarde.
  Conferir: canais descendo no sentido da água; sem xadrez nem faixa a 16 blocos; o espelho do degrau como beiral;
  variação visível sem virar manchas.

## Lang
- pt-br: Telha de barro · en: Clay roof tile

## Alternativa (não escolhida): rabo-de-castor
Telha plana de ponta redonda, desencontrada meia telha por fiada. Lê como escama (leitura da ardósia), então
os dois telhados mais comuns do mapa só difeririam na cor.
