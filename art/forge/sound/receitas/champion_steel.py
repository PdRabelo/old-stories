"""Receita `champion_steel`: a lâmina do Campeão entrando em alguém (`champion_strike`).

Identidade: um corte, não uma pancada. O fio abre o pano e o couro, entra, e o peso do braço chega um instante depois. O acerto antigo era baque na
frente e lâmina atrás: soava como soco num saco."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import WHISPER, rev, take


def _best(name, i, seconds):
    return m.onset(sorted(m.hits(name, 0.15, seconds), key=lambda h: -float(abs(h).max()))[i], gate=0.15)


@recipe("champion_steel", {"strike": ("impact", 0.6, False), "gash": ("impact", 0.75, False)})
def champion_steel(ctx, kind="strike"):
    """O corte que acerta: fio, pano, carne, peso. `gash`: a espada da sombra, que não tem aço: pano pesado que rasga, molhado, e um sopro de boca."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "gash":
        d.put(0, m.decay(m.shift(take(("pancada_0050", "pancada_0054", "pancada_0050")[v % 3]), (0, 0, -3)[v % 3], ctx.rng), 0.28), -1, (70, 900), 0.15)
        d.put(0, m.decay(m.vari(_best("rasgo_0101", v % 3, 0.4), 0.8), 0.3), -3, (400, 5000), 0.2)
        d.put(0.01, m.decay(take(("respingo_0043", "respingo_0047", "respingo_0043")[v % 3], 0.02 * (v == 2)), 0.35), -4, (300, 3600), 0.15)
        d.put(0, m.decay(take(("sopro_0163", "sopro_0052", "sopro_0163")[v % 3]), 0.4), -3, (130, 2200), 0.25)
        d.put(0.03, m.decay(rev(take(WHISPER[(v * 2) % len(WHISPER)]), 0.5), 0.5), -8, (700, 5000), 0.4)
        return d.mix(0.7, 0.6, 65, glue=2.4, soften=3)
    d.put(0, m.decay(m.onset(take(("espada_0023", "espada_0013", "espada_0018", "espada_0016")[v % 4])), 0.18), -5, (2200, 9000), 0.15)        # o fio
    d.put(0, m.punch(m.decay(_best("pancada_0220", v % 4, 0.3), 0.26), 3), 0, (250, 6500), 0.1)                                               # a faca entrando
    d.put(0.006, m.decay(_best("rasgo_0101", v % 3, 0.25), 0.18), -4, (700, 7000), 0.1)                                                        # o pano abre
    d.put(0.012, m.decay(take(("respingo_0043", "gosma_0003", "respingo_0047", "gosma_0005")[v % 4]), 0.2), -7, (350, 3800))                  # carne
    d.put(0.018, m.decay(take(("pancada_0014", "pancada_0009", "pancada_0026", "pancada_0014")[v % 4]), 0.24), -3, (60, 420))                 # o peso do braço
    d.put(0.05, m.decay(take(("metal_0092", "metal_0094", "metal_0093", "metal_0091")[v % 4]), 0.22), -11, (600, 5000), 0.15)                 # a cota responde
    return d.mix(0.4, 0.6, 80, glue=2.0, soften=2)
