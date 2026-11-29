# Ficha: espada curta (Gládio de forja)

> Status: forma aprovada em 2026-11-29 ("em 2 ficou bom, pode manter") e instalada no mesmo dia, junto com a de ferro
> velado. Aguarda o teste no jogo. Substitui o placeholder do lote da ferraria.

## Conceito
- **Uma frase:** a arma que o ferreiro de vila faz do minério ao cabo, curta, larga e com a marca dele.
- **Ids:** `short_sword` e `veiled_short_sword`. Tipo `held3d`, ícone 32x32 desenhado texel a texel.
- **Investimento (em palavras):** de ofício. Ferro e couro, sem latão nem ouro.
- **Pedido do usuário:** refazer do zero; nem a Espada da Guilda é parâmetro. O placeholder tinha lâmina chapada, 3D
  de tijolo, ficava pequeno na mão e não tinha personalidade.

## Forma
- Lâmina em folha com **cintura e barriga**, ponta em ogiva, crista central em duas águas.
- Base escura de **carepa** de borda irregular com a **marca do ferreiro** (um talho de punção atravessado).
- **Guarda** de ferro curvada para a lâmina, com botões nas pontas e rebite no centro.
- Cabo de couro enrolado entre duas virolas oitavadas e **pomo em roda** com o botão da espiga.
- **Ponto focal:** a base da lâmina (carepa, marca e guarda).

## Resolução e pintura
- **k=2**, padrão de toda arma do mod, em poucos tons chapados (estilo do Cajado do Véu). A versão em k=4 foi
  recusada por destoar do resto.

## Ferro velado
- A mesma forma, guarda, cabo e pomo. Aço puxado ao azul do Véu; o veio de cristal ciano toma o lugar da crista e
  **pulsa** na textura (luz 9 no 3D). Sem halo.

## Em aberto
- **Comprimento:** o modelo tem 31,5 px de altura contra 20,5 px da Espada da Guilda, ou seja, não é curto na mão.
  A forma foi aprovada na comparação com o cajado. Ver no jogo; se ficar longa, encurtar as fileiras de `HALF`
  mantendo o desenho (e o ícone).
- Pose da 1ª pessoa: a padrão das armas (`hold="blade"`); a prévia é aproximada.

## Teste no jogo
`/give @s oldstories:short_sword` e `/give @s oldstories:veiled_short_sword`: inventário, moldura, chão, 1ª e 3ª
pessoa, mão esquerda, comprimento ao lado da Espada da Guilda, veio pulsando.
