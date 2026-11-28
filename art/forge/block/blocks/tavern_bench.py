"""Banco de taverna (lote C2, caso de teste do `connected` + `seat` + pernas em A): assento de duas tábuas
grossas sobre pernas em A nas pontas, com travessa. Clique direito com a mão vazia: senta.

Receita (RECEITAS.md, "móvel"): altura do assento ~10 px (seat_height 0,62 = o topo da tábua); perna em A
abre para fora do assento, nunca além do bloco.
"""
from forge.block import parts as P

META = dict(name="Banco de taverna", name_en="Tavern bench", kind="connected", sound="wood", seat=True,
            seat_height=0.62, desc="Banco de tábuas sobre pernas em A. Dá para sentar.")


def model(m, part):
    left = part in ("single", "left")
    right = part in ("single", "right")
    x0 = -7.0 if left else -8.0
    x1 = 7.0 if right else 8.0
    P.deck(m, "root", "seat", x0, x1, -4.0, 4.0, 8.0, thick=2.0, plank=4.0)
    ends = tuple(e for e, on in (("a", left), ("b", right)) if on)
    if ends:
        P.legs(m, "root", "leg", "A", x0 + 1.0, x1 - 1.0, -4.0, 4.0, 0.0, 8.0, w=2.0, ends=ends)
