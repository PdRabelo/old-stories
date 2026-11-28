"""Coluna imperial (lote C2, caso de teste do `pillar` + `molding` + pele de bloco): fuste quadrado de 12 px
com a pele do tijolo imperial (a mesma textura do bloco, contínua) e caneluras rasas; base e capitel com
moldura de 2 px que sai 1 px para fora, só nas pontas da coluna empilhada.

Receita (RECEITAS.md, "coluna e viga"): o fuste é o bloco (mesma pele, k=1), o caráter está nas pontas
(base e capitel que saem do fuste); o meio é liso para a pilha não virar uma escada de molduras.
"""
from forge.block import parts as P
from forge.block.pieces import skin

META = dict(name="Coluna imperial", name_en="Imperial column", kind="pillar", sound="stone",
            particle="oldstories:block/imperial_brick",
            desc="Fuste de tijolo imperial canelado, com base e capitel moldurados.")

HALF = 6.0


def model(m, part):
    shaft = P.fluted(skin("imperial_brick"), period=3, depth=0.84)
    trim = skin("imperial_brick", tone=1.08)
    m.box("root", "shaft", (-HALF, 0, -HALF), (HALF, 16, HALF), shaft)
    if part in ("single", "base"):
        P.molding(m, "root", "base", half=HALF, y=0.0, h=2.0, out=1.0, paint=trim)
        P.molding(m, "root", "plinth", half=HALF + 1, y=0.0, h=1.0, out=1.0, paint=skin("imperial_brick", tone=0.92))
    if part in ("single", "top"):
        P.molding(m, "root", "capital", half=HALF, y=14.0, h=2.0, out=1.0, paint=trim)
        P.molding(m, "root", "abacus", half=HALF + 1, y=15.0, h=1.0, out=1.0, paint=skin("imperial_brick", tone=1.12))
