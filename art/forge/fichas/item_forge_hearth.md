# Ficha: Braseiro de forja (`forge_hearth`)

> Status: aprovada em 2026-11-28 (conceito "Leito de forja", com pulso e faíscas); forma aprovada e instalado em
> 2026-11-28; falta compilar e testar no jogo. O cabo da barra encurtou 1 px (atravessava o bloco da frente).
> A forma ganhou 3 arranjos de carvão sorteados por posição, para a fileira não repetir.

## Conceito
- **Uma frase:** o leito de carvão em brasa da forja: um cocho baixo de tijolo refratário, aro de ferro e uma barra
  esquentando no meio do fogo.
- **O que é e para que serve:** o coração da ferraria; a construção monta a alvenaria e a coifa em volta.
- **De quem é e de onde vem:** o ferreiro da vila, Reino central; usado todo dia.
- **Investimento (em palavras):** cuidado: tijolo queimado, ferro cravado, fuligem; nada de ornamento.
- **Referências:** ficha `forge_hearth` de `docs/VITRINE_1_BLOCOS.md` (o cubo dela foi trocado por peça com forma);
  `blocks/bar_counter.py` (peça que emenda); `construcoes/ferraria.py` (o lugar).

## Como é visto no jogo
- Sobre a base de alvenaria, dois lado a lado, fole a um lado e carvão ao outro, sob a coifa.
- Da porta e do terreiro, a 4–12 blocos, um pouco de cima; de dia à sombra da coifa e de noite.

## Forma
- **Tipo da forja:** `connected` (single, left, middle, right), sem sentar.
- **Silhueta escolhida:** cocho baixo (perto de meio bloco) com borda de ferro e monte irregular de carvão que
  passa da borda.
- **Ponto focal:** o miolo quase branco da brasa, em volta da barra de ferro.
- **Onde vai o detalhe:** o monte de carvão (pedras em três tons: apagada, vermelha, amarela); o aro com rebites;
  a barra com a ponta incandescente e a outra ponta preta para fora do fogo.
- **Emenda:** o cocho e a brasa correm sem parede entre os blocos; as paredes de ponta só em `single`, `left` e
  `right`. A barra aparece só no `single` e no `left`, para não repetir numa fileira.
- **Tamanho e orçamento:** k=2; até 60 elementos por parte, se couber.

## Cor e material
- **Materiais:** tijolo refratário escurecido (marrom-avermelhado, fuligem na boca), ferro batido (`IRON`), carvão.
- **Rampa da brasa:** preto-quente → vermelho escuro → laranja → amarelo → quase branco só no miolo.
- **Brilho:** o miolo aceso (tag `glow`), as pedras vermelhas com luz parcial, o resto apagado. `light` = 12.
- **Animação:** pulso lento da textura (2 a 4 quadros, ciclo de uns 3 s), sem piscar. Só a brasa muda; tijolo e
  ferro ficam iguais em todos os quadros.
- **Partículas:** faísca e fumaça ocasionais, subindo do monte; raras, para não virar fogueira. Chance e tipo
  ficam no JSON do bloco, não fixos no Java.
- **Evitar:** chama de fogueira, lenha, cara de fornalha vanilla, brasa uniforme (chapada).

## Motor (lacunas que esta peça abre)
- Textura animada em peça (`pieces.py` + install: folha de quadros e `.mcmeta`), genérica e opcional.
- Partículas de peça que emenda: Java novo, lido do `oldstories_blocks.json`. **Fica sem compilar** até o teste.
- O olho da mesa mostra o primeiro quadro.

## Regras de jogo
- Decorativo: sem dano ao encostar, sem interação.

## Lang
- pt-br: Braseiro de forja · en: Forge hearth

## Teste no jogo
`/give @s oldstories:forge_hearth`; fileira de 1, 2, 3 e 4 nos 4 sentidos (emenda sem parede no meio); luz 12;
pulso (sem salto); faíscas e fumaça (frequência); contorno e colisão; sob a coifa; a 4, 8 e 12 blocos, de dia e
de noite.
