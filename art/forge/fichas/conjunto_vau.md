# Ficha do conjunto: os blocos do Vau

> Status: lista aprovada pelo usuário em 2026-12-30 ("pode fazer todos os essenciais"), com nenúfar e nepente. Sem parada
> por peça: ele julga o conjunto no jogo. **Instalados, compilados e fotografados no
> jogo em 2026-12-30; falta o veredito dele.** A vegetação: [`conjunto_vau_vegetacao.md`](conjunto_vau_vegetacao.md).

**O lugar.** O Vau é uma vila de rio sob três salgueiros gigantes (`docs/CAMPINA_PEDIDO.md`, 3.2 e 3.5). A lei do
distrito: *as plantas da água cresceram do tamanho de casas*. Tom de maravilha calma, úmida e vivida; nada de néon, de
brinquedo nem de enfeite de festa.

**A noite.** Só duas luzes: **verde-água** (salgueiro e nenúfar) e **âmbar** (nepente). As plantas estão sempre acesas: de
dia a luz quase some e a peça tem que valer pela forma e pela cor; de noite, pela luz. Só a parte que acende tem a tag de
brilho, e ela é a menor parte da peça.

**A nepente (lore).** O povo cultiva as nepentes ao longo da rua como lanternas; o líquido que acende é o que a curandeira usa
nas pomadas. Parente das plantas que o rio engordou.

**Os achados.** O povo pendura num salgueiro o que o rio traz, com etiqueta, à espera de quem lembre. Batem com o vento. São
de gente que perdeu a memória rio acima: cada objeto é melancólico, gasto pela água, de uso comum. Nada de tesouro.

| Bloco | id | Tipo | Luz |
|---|---|---|---|
| Nepente pendurada | `hanging_pitcher` | `shape` de teto, `looks` (3 tamanhos), `sway` | âmbar, 12 |
| Nepente de chão | `ground_pitcher` | `shape` de chão, `looks` (3), até 2 blocos | âmbar, 10 |
| Cortina de salgueiro | `willow_curtain` | `pillar`, `variants` (3), sem colisão, `light_parts` | verde-água na ponta, 9 |
| Folha de nenúfar gigante | `giant_lily_pad` | `pad` | verde-água na nervura, 10 |
| Achado do rio | `river_keepsake` | `shape` de teto, `looks` (8), `sway` com som | nenhuma |
| Corda de salgueiro | `willow_rope` (em pé) e `willow_rope_line` (deitada) | `pillar` e `beam`, sem colisão | nenhuma |

Cores, cordão e etiqueta em comum: `art/forge/block/blocks/_vau.py`.

**Mostruário.** `/function oldstories:teste/vau`, só em mundo de teste: apaga cerca de 33 x 14 x 35 blocos à frente (+Z). Gerado por
`python -m forge.block.showcase_vau`.

**Limites conhecidos.** O canto de dentro da folha de nenúfar é vivo (arredondar pede estado novo no `PadBlock`). A cortina numa coluna
só parece faixa: use em grupo. De costas, à noite, a nepente pendurada quase não mostra luz: a boca olha para a rua. O remo de perfil
vira ripa. As folhas não seguem a cor do bioma.
