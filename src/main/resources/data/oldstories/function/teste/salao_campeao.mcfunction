# Gerado por `python -m forge lab salao` (art/forge/lab/arenas.py). Não edite à mão.
# Ergue o salão em volta de quem chama, com o chão embaixo dos pés: chame no ar, longe de tudo.
fill ~-13 ~-1 ~-13 ~13 ~8 ~13 minecraft:air
fill ~-13 ~-1 ~-13 ~13 ~-1 ~13 minecraft:stone_bricks
fill ~-1 ~-1 ~-12 ~1 ~-1 ~12 minecraft:polished_andesite
fill ~-13 ~ ~-13 ~13 ~8 ~-13 minecraft:deepslate_bricks
fill ~-13 ~ ~13 ~13 ~8 ~13 minecraft:deepslate_bricks
fill ~-13 ~ ~-13 ~-13 ~8 ~13 minecraft:deepslate_bricks
fill ~13 ~ ~-13 ~13 ~8 ~13 minecraft:deepslate_bricks
fill ~-13 ~8 ~-13 ~13 ~8 ~13 minecraft:dark_oak_planks
fill ~-7 ~ ~-6 ~-6 ~7 ~-5 minecraft:polished_deepslate
fill ~-7 ~ ~4 ~-6 ~7 ~5 minecraft:polished_deepslate
fill ~6 ~ ~-6 ~7 ~7 ~-5 minecraft:polished_deepslate
fill ~6 ~ ~4 ~7 ~7 ~5 minecraft:polished_deepslate
fill ~-12 ~ ~-7 ~-10 ~ ~2 minecraft:stone_bricks
fill ~10 ~ ~-7 ~12 ~1 ~2 minecraft:stone_bricks
fill ~10 ~ ~3 ~12 ~ ~3 minecraft:stone_bricks
fill ~-4 ~ ~9 ~4 ~ ~12 minecraft:polished_andesite
fill ~-9 ~7 ~-9 ~-9 ~7 ~-9 minecraft:light[level=13]
fill ~-9 ~7 ~-3 ~-9 ~7 ~-3 minecraft:light[level=13]
fill ~-9 ~7 ~3 ~-9 ~7 ~3 minecraft:light[level=13]
fill ~-9 ~7 ~9 ~-9 ~7 ~9 minecraft:light[level=13]
fill ~-3 ~7 ~-9 ~-3 ~7 ~-9 minecraft:light[level=13]
fill ~-3 ~7 ~-3 ~-3 ~7 ~-3 minecraft:light[level=13]
fill ~-3 ~7 ~3 ~-3 ~7 ~3 minecraft:light[level=13]
fill ~-3 ~7 ~9 ~-3 ~7 ~9 minecraft:light[level=13]
fill ~3 ~7 ~-9 ~3 ~7 ~-9 minecraft:light[level=13]
fill ~3 ~7 ~-3 ~3 ~7 ~-3 minecraft:light[level=13]
fill ~3 ~7 ~3 ~3 ~7 ~3 minecraft:light[level=13]
fill ~3 ~7 ~9 ~3 ~7 ~9 minecraft:light[level=13]
fill ~9 ~7 ~-9 ~9 ~7 ~-9 minecraft:light[level=13]
fill ~9 ~7 ~-3 ~9 ~7 ~-3 minecraft:light[level=13]
fill ~9 ~7 ~3 ~9 ~7 ~3 minecraft:light[level=13]
fill ~9 ~7 ~9 ~9 ~7 ~9 minecraft:light[level=13]
tp @s ~ ~ ~-9 0 0
tellraw @s {"text": "Salão pronto. Suba no patamar do fundo, /oldstories spawn oldstories:fallen_champion, e volte à porta.", "color": "gray"}
