# Ficha do conjunto: a vegetação do Vau

> Status: segunda leva, pedida pelo usuário em 2026-12-30 ("pode fazer do mesmo jeito"). Sem parada por peça: ele julga o
> conjunto no jogo. Compilada e fotografada no jogo em 2026-12-30. Leia antes [`conjunto_vau.md`](conjunto_vau.md): o lugar, a noite de duas luzes, a lei do distrito.

**O papel dela.** Os essenciais são os protagonistas; isto é o que enche a margem, as raízes e os galhos entre eles. Cada peça
tem que ser mais calma que a nepente e o nenúfar gigante e aparecer às dezenas sem virar papel de parede: arranjos que não se
reconhecem como cópia, contraste baixo, um ponto de interesse só.

**A luz.** Só o verde-água (`AQUA`), e só na flor do nenúfar e na beirada do cogumelo, fraca. O resto não acende.

| Bloco | id | Tipo | Luz | O que é e o que o diferencia |
|---|---|---|---|---|
| Junco | `river_reed` | `pillar`, `variants`, `waterlog`, sem colisão | nenhuma | touceira de junco com taboas (espiga marrom) no topo, de 1 a 4 blocos, com o pé no rio |
| Nenúfar com flor | `blooming_lily` | `shape` de chão, `looks`, `on_water`, sem colisão | verde-água na flor, 7 | folhas pequenas na água com botão ou flor: o filhote do gigante |
| Raiz pendente | `hanging_root` | `pillar`, `variants`, `waterlog`, sem colisão | nenhuma | fios de raiz sob as raízes em arco e as casas; madeira molhada, galho que se divide |
| Musgo pendente | `hanging_moss` | `pillar`, `variants`, sem colisão | nenhuma | barba macia e fosca em galho e beiral; massa, não fio nem folha (a cortina já é isso) |
| Cogumelo de tronco | `shelf_fungus` | `shape` de parede, `looks`, sem colisão | verde-água na beirada, 5 | prateleiras na casca do salgueiro |
| Broto enrolado | `giant_fiddlehead` | `shape` de chão, `looks`, até 2 blocos | nenhuma | samambaia em espiral do tamanho de gente |
| Erva da curandeira | `healer_herb` | `node`, 3 estágios, colhe-se com a mão | nenhuma | a erva da margem que a curandeira usa; loot provisório até existir o item |

Cores e o que é comum: `art/forge/block/blocks/_vau.py` (não mude as cores de lá: as peças instaladas usam).
