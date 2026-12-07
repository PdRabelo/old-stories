# Ficha: Espada curta de aço (`steel_short_sword`) — "Gládio revenido"

> Status: ficha e pintura aprovadas e instalado em 2026-12-07; aguarda o teste no jogo. Revenido no ícone em 3 cores
> (palha, bronze, azul; a púrpura virava confete), no 3D em 4. Arte provisória em
> `out/pixel/_installed_before_v3/steel_short_sword_o8-2/`. Substitui a arte provisória da O8-2 (o Gládio de ferro recolorido). Terceira peça da
> O8-6 (docs/OFICIOS_FERRARIA.md 23.1), depois dos lingotes de aço e de ferro do mod.

## Conceito
- **Uma frase:** o Gládio de forja em aço temperado em óleo: a mesma forma, lâmina fria e clara, fio polido quase
  branco e, no lugar da carepa escura da base, uma faixa de revenido (palha, bronze, azul) logo acima da guarda.
- **O que é:** a arma do tier 2 da ferraria (ataque físico 8, força 6, durabilidade 400, 1 slot de runa).
- **De quem é:** do ferreiro de vila que aprendeu o aço (esboço); a marca dele continua na base.
- **Investimento (em palavras):** de ofício, um passo acima do ferro: o mesmo desenho, acabamento de óleo. Guarda,
  cabo e pomo iguais aos do ferro (o que muda é a lâmina).
- **Família:** a assinatura do `steel_ingot` (fio polido + revenido) na lâmina; o Gládio de ferro fica com a carepa.
- **Referências:** `short_sword.py` (forma, aprovada), `steel_ingot.py` (rampa de revenido), `guild_sword` e
  `veil_staff` (escala, k=2).

## Como é visto no jogo
- Slot (ao lado da espada de ferro), mão em 1ª e 3ª pessoa, chão, moldura; a base da lâmina é o que se vê de perto
  na 1ª pessoa.

## Forma
- **Tipo:** `held3d`, k=2, a mesma geometria do Gládio (`short_sword.blade_boxes` e `hilt_boxes`): forma já aprovada.
- **Ponto focal:** a base da lâmina: a faixa de revenido entre a guarda e o aço limpo, com a marca do ferreiro.
- **Onde vai o detalhe:** (1) a faixa de revenido, 3 a 4 fileiras de texel, palha junto do aço limpo e azul junto da
  guarda, em degraus irregulares como a carepa (não uma reta); (2) o fio polido quase branco; (3) a marca do
  ferreiro, agora um talho escuro sobre o revenido.

## Cor e material
- **Lâmina:** a rampa de aço frio do provisório (azulada, mais clara que o ferro); o fio no tom mais claro.
- **Revenido:** a rampa do lingote (palha (214,182,106), bronze (176,120,72), púrpura (124,80,122), azul (72,104,170)),
  dois tons por cor (luz e sombra), sem misturar com cinza além do necessário para não virar arco-íris.
- **Guarda, cabo e pomo:** os do Gládio de ferro.
- **Brilho/animação:** nenhum. **Evitar:** arco-íris, faixa reta de régua, revenido subindo pela lâmina toda.

## Lang
- pt-br: Espada curta de aço — "Aço temperado em óleo. Mais dura e mais fiel que a de ferro, com a marca de quem a
  forjou." (mantida)

## Teste no jogo
`/give @s oldstories:steel_short_sword` e `oldstories:short_sword`: slot lado a lado, 1ª e 3ª pessoa, chão, moldura,
mão esquerda; forjar uma pela ferraria (liga, bigorna, óleo, rebolo, bancada).
