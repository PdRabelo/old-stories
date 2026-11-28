# Sprites

Cada sprite é um arquivo `.sprite`: um cabeçalho e um grid em que cada caractere é uma cor de [`../palette.json`](../palette.json) (`.` é transparente).

```
name: Cristal do Véu
desc: Minado nas montanhas e contrabandeado no Arquipélago.
tags: mineração, contrabando
status: concept               # concept | approved
out: item/veil_crystal.png    # relativo a assets/oldstories/textures/
---
................
.........0wz0...
```

- **Recolor:** sem grid, com `base: <id>` e `map: 1=i 2=j` (troca caracteres por cores).
- **GUI esticável:** `mcmeta: nine_slice 4` gera também o `.png.mcmeta`.
- O id é o nome do arquivo.

## Comandos (na raiz do projeto)

```
python art/tools/sprites.py check            # valida
python art/tools/sprites.py build            # PNGs + review.html em art/export/sprites/
python art/tools/sprites.py install          # leva os "approved" para o mod
python art/tools/sprites.py new nome         # cria um .sprite vazio
```

`install` nunca sobrescreve um PNG que não foi gerado pelo script (ou que foi editado à mão depois), a não ser com `--force`. O registro do que ele instalou fica em `installed.json`.
