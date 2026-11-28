"""Parapeito de madeira (lote C2, caso de teste do `connected` + `turned` + `post`): corrimão largo em cima,
travessa embaixo e dois balaústres torneados por bloco; nas pontas, um poste quadrado com remate. Emendado,
o corrimão corre contínuo e os postes só aparecem nas pontas.

Receita (RECEITAS.md, "cerca e parapeito"): o ritmo dos balaústres (2 por bloco, espaçamento igual também
entre blocos) é o que lê de longe; o poste da ponta tem que ser mais grosso e mais alto que o balaústre.
"""
from forge.block import parts as P

META = dict(name="Parapeito de madeira", name_en="Wooden railing", kind="connected", sound="wood",
            desc="Corrimão com balaústres torneados. Emenda em linha; poste só nas pontas.")


def model(m, part):
    left = part in ("single", "left")
    right = part in ("single", "right")
    x0 = -5.0 if left else -8.0
    x1 = 5.0 if right else 8.0
    rail = P.wood(P.WOOD_DARK, "x", contrast=0.18)
    m.box("root", "handrail", (x0, 12.0, -1.5), (x1, 14.0, 1.5), rail)
    m.box("root", "bottom", (x0, 1.0, -1.0), (x1, 2.0, 1.0), rail)
    for i, x in enumerate((-4.0, 4.0)):
        if (x < x0) or (x > x1):
            continue
        P.turned(m, "root", f"bal{i}", x, 0.0, 2.0, 12.0, w=3.0)
    for side, on in (("l", left), ("r", right)):
        if not on:
            continue
        x = -6.5 if side == "l" else 6.5
        P.post(m, "root", f"post_{side}", x, 0.0, 0.0, 15.0, w=3.0)
        m.box("root", f"cap_{side}", (x - 2.0, 15.0, -2.0), (x + 2.0, 16.0, 2.0), P.wood(P.WOOD_DARK, "x"))
