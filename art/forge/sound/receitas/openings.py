"""Receita `openings`: o arremate (som `finisher_hit`), a skill que cobra um alvo desequilibrado, atordoado ou no ar.

Identidade: a coisa que cedeu. Toca **junto** com o acerto da própria skill, que já traz o peso; por isso aqui não há baque grande nem
grave: é o estalo seco de madeira que parte, o esmigalhar que vem atrás e a chapa que canta curto. Tem de se reconhecer por cima de uma
luta cheia, e de servir a espada, machado e corte arcano: nenhum material de magia nem nota. Quatro variantes, cada uma com outra
gravação de cada papel. Ataque no tick 0, tudo dentro de 0,45 s."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe

SNAP = ("racha_0027", "racha_0026", "racha_0046", "racha_0021")          # o que parte: galho, galho, galho grosso, gelo
CRUNCH = ("esmaga_0007", "esmaga_0002", "esmaga_0014", "esmaga_0015")    # o que esmigalha logo atrás
PLATE = ("metal_0022", "metal_0023", "metal_0016", "metal_0021")         # a chapa que cede
BODY = ("pancada_0001", "pancada_0006", "pancada_0030", "pancada_0008")  # o corpo, curto


@recipe("openings", {"finish": ("impact", 0.7, False)})
def openings(ctx, kind="finish"):
    """`finish` o arremate: estalo, esmigalhar, chapa e um corpo curto."""
    v, d = ctx.seed % 1000 % 4, m.Desk(ctx)
    d.put(0, m.shape(m.onset(m.clip(SNAP[v])), [(0, 1), (0.12, 0.7), (0.24, 0)]), 0, (350, 11000), 0.05)
    d.put(0, m.decay(m.onset(m.clip(BODY[v])), 0.2), 1, (90, 1400))
    d.put(0.018, m.shape(m.onset(m.clip(CRUNCH[v], 0, 0.5)), [(0, 1), (0.18, 0.5), (0.34, 0)]), -3, (300, 7000), 0.06)
    d.put(0.008, m.decay(m.onset(m.clip(PLATE[v])), 0.28), -7, (400, 7500), 0.1)
    return d.mix(0.4, 0.8, 90, glue=2.2, soften=2)
