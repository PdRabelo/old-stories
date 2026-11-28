# Ficha: <Nome> (`<id>`)

> Status: rascunho | aprovada em <data> | forma aprovada em <data> | instalado em <data> | aprovado no jogo em <data>

## Conceito
- **Uma frase:**
- **O que é e para que serve:**
- **De quem é e de onde vem:** facção / região / quem fez / quem usa
- **Investimento (em palavras):** (ex.: "simples: ferro e couro, sem enfeite"; nunca um rótulo de raridade)
- **Afinidade e lore:** (opcional)
- **Referências:** caminhos de imagens, ficha da vitrine, peça da forja que serve de ponto de partida

## Como é visto no jogo
- **Onde e de que distância:** (na mão e no slot; na parede a 4–16 blocos; de cima no mapa; brotando da pedra)
- **Perspectivas que importam:** (inventário, moldura, chão, 1ª e 3ª pessoa; ou dia, noite, de perto, de longe)

## Forma
- **Tipo da forja:** `held3d` | `item` | `skill` | `effect` | `cube_all`... | família | `shape` | `pillar` |
  `beam` | `connected` | `ctm` | `climber` | `node` | `vein`
- **Silhueta escolhida:** (das opções da fase 3, em uma frase)
- **Ponto focal:** o que tem o maior contraste e por quê
- **Onde vai o detalhe:** as 2 ou 3 regiões que recebem mais investimento
- **Tamanho e orçamento:** (px de modelo, elementos; ícone 32×32)

Conforme o tipo (apague o que não se aplica):
- **Item 3D:** como se segura (empunhadura), perspectivas com o ícone 2D (`icon_in`), escala na 1ª pessoa.
- **Skill:** família de moldura; o gesto da skill numa imagem.
- **Bloco:** faces, variantes e pesos, família (quais formas).
- **Peça:** faces (`floor`, `wall`, `ceiling`, `lying`), o suporte em cada face, partes da conexão, luz,
  colisão e contorno, sentar.
- **Ponto de coleta:** hospedeiros, faces, estágios (o último é o maduro), arranjos e pesos, colisão, luz.

## Cor e material
- **Materiais:** (da biblioteca `forge/materials.py`; ex.: `metal_worn` na lâmina, `leather` no cabo)
- **Rampas:** derivadas da casa, lista de chaves ou RGB explícito (do escuro ao claro)
- **Brilho:** onde acende e por quê (ou nenhum)
- **Animação:** quadros, ritmo e quando toca (sempre, só andando); ou nenhuma
- **Evitar:**

## Regras de jogo (só o que o tipo pedir)
- **Item:** pilha, classe Java existente (`harvest_tool`...), ferramenta de coleta (`tool`, `tier`).
- **Ponto de coleta:** ferramenta e nível, canalização, loot (item, chance, quantidade), XP, efeito por id
  (ids estáveis, spec 10.2), crescimento (`grow`), renascimento (`radius`, `delay`, `faces`, `hosts`, veio).

## Lang
- pt-br: · en:

## Teste no jogo
O que conferir (vira o roteiro do relatório).
