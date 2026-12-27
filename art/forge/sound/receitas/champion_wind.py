"""Receita `champion_wind`: as meias-luas do Campeão (`champion_crescent`), as da sombra (`champion_shade_crescent`) e o ar que se junta na lâmina
antes (`mob_fallen_champion_wind_warn`).

Identidade: vento cortado por aço. O corpo é gravação de vara e haste rasgando o ar (sopro longo, sem boca nem cuspe: `respingo_*` e `sussurro_*`
na frente viram espirro), com um fio fino de lâmina por dentro. A da sombra é o mesmo golpe sem o aço: mais grave, com o ar rouco atrás."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, steady, take


@recipe("champion_wind", {"crescent": ("impact", 0.8, False), "shade": ("impact", 0.9, False), "warn": ("impact", 0.6, False)})
def champion_wind(ctx, kind="crescent"):
    """O vento que se junta e o que sai."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "warn":                                      # o ar vem para a espada: tudo ao contrário, sobe e corta
        T = 0.6
        d.put(0, rising(rev(take(("sopro_0106", "sopro_0036", "sopro_0131")[v % 3]), T), T, 1.5), 0, (180, 4500), 0.05)
        d.put(0, rising(rev(steady(("vento_0066", "vento_0075", "vento_0069")[v % 3], T)), T, 1.8), -3, (250, 2500))
        d.put(0, rising(rev(take("sopro_0031"), T), T, 2.6), -6, (900, 7000))
        d.put(0, rising(rev(take("espada_0014"), T), T, 3.0), -16, (3000, 9000))
        return d.mix(0.4, 0.5, 90, soften=2)
    #  o vento **enche e passa**: sem ataque nenhum (com ataque vira pancada), tom mudado junto com a velocidade (mudar só o tom cria estalos)
    low = kind == "shade"
    a, b = (("sopro_0106", "sopro_0036"), ("sopro_0131", "sopro_0031"), ("sopro_0131", "sopro_0106"))[v % 3]
    r = 0.72 if low else 0.86
    swell = [(0, 0.1), (0.09, 0.5), (0.2, 1), (0.36, 0.7), (0.6, 0.3), (0.86, 0)] if low else [(0, 0), (0.10, 1), (0.26, 0.8), (0.5, 0.35), (0.78, 0)]
    d.put(0, m.shape(peaked(m.vari(take(a), r), 0.2 if low else 0.12, 0.8), swell), 0, (120, 4000 if low else 6000), 0.15)          # a massa de ar
    d.put(0, m.shape(peaked(m.vari(take(b), r), 0.18 if low else 0.10, 0.6), swell), -3, (200, 5000 if low else 8000), 0.12)           # o rasgo
    d.put(0, m.shape(steady("vento_0075" if v % 2 else "vento_0066", 0.8), swell), -3, (200, 2500), 0.15)
    if low:
        d.put(0.02, m.shape(m.vari(take("madeira_0141"), 0.75), [(0, 0.2), (0.15, 1), (0.8, 0)]), -14, (90, 1200), 0.2)   # rouco, por baixo
    else:
        d.put(0.03, peaked(take("espada_0004"), 0.08, 0.35), -14, (3000, 10000), 0.15)                                    # um fio de aço por dentro
    return d.mix(0.7, 0.6, 90, soften=2)
