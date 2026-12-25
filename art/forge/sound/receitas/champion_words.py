"""Receita `champion_words`: as duas vozes do Campeão e o Esquecimento (R7).

Identidade: gente, sem palavra que se entenda. Ele fala pouco e baixo: o que se ouve é o ar entrando, de um homem cansado. A entidade
é um cochicho virado ao contrário, com outro mais grave por baixo, sempre um pouco adiantado: duas bocas na mesma frase."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, seg, steady, take

_K = {"say": 0.95, "shade": 1.7, "forget": 1.5, "remember": 1.1}
TALK = ("sussurro_0005", "sussurro_0007", "sussurro_0006", "sussurro_0008", "sussurro_0004")
LOW = (0.4, 1.7, 2.9, 0.9, 3.6)


@recipe("champion_words", {k: ("impact", s, False) for k, s in _K.items()})
def champion_words(ctx, kind="say"):
    """`say`: o fôlego dele. `shade`: o cochicho ao contrário (some seco em 1,3 s). `forget`: algo é puxado para fora, `remember`: o ar volta."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "say":
        at = (0.04, 0.8, 1.66, 2.38)[v % 4]
        d.put(0, m.shape(seg("voz_0020", at, 0.85), [(0, 0.4), (0.1, 1), (0.4, 0.7), (0.82, 0)]), 0, (240, 3600), 0.12)
        d.put(0.04, m.shape(seg("respiracao_0039", 0.1 + 0.2 * v, 0.7), [(0, 0), (0.2, 0.6), (0.66, 0)]), -8, (150, 1500), 0.1)
        return d.mix(0.4, 0.4, 170, soften=3)
    if kind == "shade":
        run = [(0, 0.1), (0.3, 0.55), (0.9, 0.9), (1.26, 1.0), (1.32, 0)]
        d.put(0, m.shape(rev(m.clip(TALK[v % 5], 0.0, 1.4)), run), 0, (350, 4800), 0.3)
        d.put(0.05, m.shape(rev(seg("sussurro_0010", LOW[v % 5], 1.3)), run), -4, (180, 1500), 0.25)
        d.put(0.0, m.shape(rev(m.clip(TALK[(v + 2) % 5], 0.0, 1.3)), [(0, 0), (0.6, 0.4), (1.2, 1), (1.27, 0)]), -9, (900, 6000), 0.5)
        return d.mix(0.9, 0.6, 150, soften=4)
    if kind == "forget":
        d.put(0, m.decay(peaked(take(("papel_0080", "papel_0056")[v % 2]), 0.01, 0.4), 0.3), -4, (500, 5200), 0.2)
        d.put(0.02, m.shape(steady("vento_0075", 1.3), [(0, 1), (0.2, 0.7), (1.2, 0)]), -3, (200, 1800), 0.3)
        d.put(0.05, m.shape(m.clip(TALK[(v + 1) % 5], 0.0, 1.2), [(0, 0.9), (0.3, 0.7), (1.1, 0)]), -3, (400, 4200), 0.7)
        d.put(0.1, m.shape(rev(steady("vidro_0029", 1.0)), [(0, 0.7), (0.3, 0.4), (0.95, 0)]), -14, (1600, 6500), 0.5)
        return d.mix(1.0, 0.7, 150, soften=3)
    d.put(0, m.shape(rev(seg("voz_0020", 1.65 + 1.5 * (v % 2), 0.55)), [(0, 0.1), (0.4, 0.9), (0.5, 0)]), -3, (300, 3200), 0.2)   # remember
    d.put(0.0, m.shape(rev(steady("vento_0075", 0.5)), [(0, 0), (0.4, 0.9), (0.48, 0)]), -4, (200, 1800), 0.1)
    d.put(0.46, m.decay(take("respiracao_0039"), 0.35), -3, (250, 3000), 0.3)
    return d.mix(0.6, 0.5, 150, soften=3)
