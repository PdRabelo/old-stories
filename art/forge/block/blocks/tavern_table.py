"""Mesa de taverna (lote C2, caso de teste do `connected` + `deck` + `legs`): tampo de tábuas claras com borda
escura (saia) e pernas retas só nas pontas; emendada, vira uma mesa comprida de banquete sem perna no meio.

Receita (RECEITAS.md, "móvel"): o tampo é a peça e cobre o bloco quase inteiro; as pernas ficam recuadas 1
px da borda (sombra embaixo do tampo); a saia escura separa o tampo claro da sombra.
"""
from forge.block import parts as P

META = dict(name="Mesa de taverna", name_en="Tavern table", kind="connected", sound="wood",
            desc="Tampo de tábuas sobre pernas retas. Emendada vira mesa de banquete.")


def model(m, part):
    left = part in ("single", "left")
    right = part in ("single", "right")
    x0 = -7.0 if left else -8.0
    x1 = 7.0 if right else 8.0
    P.deck(m, "root", "top", x0, x1, -7.0, 7.0, 14.0, thick=2.0, plank=3.5)
    dark = P.wood(P.WOOD_DARK, "x")
    a0 = x0 + 1.0 if left else -8.0                    # a saia corre contínua entre mesas emendadas
    a1 = x1 - 1.0 if right else 8.0
    m.box("root", "apron_n", (a0, 12.0, -6.0), (a1, 14.0, -5.0), dark)
    m.box("root", "apron_s", (a0, 12.0, 5.0), (a1, 14.0, 6.0), dark)
    ends = tuple(e for e, on in (("a", left), ("b", right)) if on)
    if ends:
        P.legs(m, "root", "leg", "straight", x0 + 1.0, x1 - 1.0, -6.0, 6.0, 0.0, 12.0, w=2.0, ends=ends)
        for e in ends:
            x = x0 + 1.0 if e == "a" else x1 - 3.0
            m.box("root", f"apron_{e}", (x, 12.0, -5.0), (x + 2.0, 14.0, 5.0), dark)
