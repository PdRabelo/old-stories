"""Receita `champion_strikes`: os golpes de lâmina do Campeão e da Sombra (`champion_swing/thrust/hit/parry/macula`, `shade_swing`).

Identidade: aço de gente treinada, limpo e contido (gravações reais de espada; nada de tom que desliza, nada de seno). O golpe no ar
é sopro com fio e sem toque; o acerto é carne e cota (faca entrando, pano, malha) sem tinir; o aparo é aço contra aço, seco, sem sino:
os três não dividem material. A Mácula é sussurro ao contrário e vidro molhado por cima, só no acerto das fases 2 e 3. A sombra usa o
mesmo gesto sem aço: sopro rouco, mais lento, com sussurro no lugar do fio. Não é a Linha de Ley (lâmina de mago, aguda e azul)."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import WHISPER, peaked, rev, rising, seg, take


@recipe("champion_strikes", {"swing": ("impact", 0.4, False), "thrust": ("impact", 0.3, False), "shade": ("impact", 0.55, False),
                             "hit": ("impact", 0.45, False), "parry": ("impact", 0.55, False), "macula": ("impact", 0.45, False),
                             "shade_hit": ("impact", 0.45, False)})
def champion_strikes(ctx, kind="swing"):
    """Lâmina no ar, estocada, sombra, acerto, aparo e Mácula."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "swing":
        blade = m.pick(ctx, ("espada_0001", "espada_0004", "espada_0023", "espada_0021"))
        d.put(0, peaked(take(blade), 0.10, 0.36), 0, (1800, 9500), 0.08)                                           # o fio
        d.put(0, peaked(take(m.pick(ctx, ("sopro_0032", "sopro_0029", "sopro_0036", "sopro_0027"))), 0.095, 0.36), -1, (250, 1800))   # o ar
        d.put(0, peaked(take(m.pick(ctx, ("sopro_0071", "sopro_0070", "sopro_0038", "sopro_0028"))), 0.10, 0.34), -8, (700, 4000))
        return d.mix(0.3, 0.6, 180, soften=3)
    if kind == "thrust":                                    # reta: curta, seca, o fio passa uma vez
        blade = m.pick(ctx, ("espada_0021", "espada_0022", "espada_0003"))
        d.put(0, peaked(take(blade), 0.10, 0.24), 0, (2500, 9000), 0.05)
        d.put(0, peaked(take(m.pick(ctx, ("sopro_0073", "sopro_0026", "sopro_0033"))), 0.09, 0.24), -2, (400, 2500))
        d.put(0, peaked(take(m.pick(ctx, ("sopro_0057", "sopro_0059", "sopro_0060"))), 0.095, 0.2), -9, (200, 1200))
        return d.mix(0.25, 0.5, 200, glue=1.6, soften=3)
    if kind == "shade":                                     # o mesmo gesto, sem aço: rouco, lento, com uma boca
        air = m.pick(ctx, ("sopro_0038", "sopro_0031", "sopro_0039"))
        d.put(0, peaked(m.shift(take(air), -5, ctx.rng), 0.14, 0.5), 0, (180, 1500), 0.2)
        d.put(0, peaked(take(m.pick(ctx, ("sopro_0071", "sopro_0070", "sopro_0028"))), 0.15, 0.5), -4, (600, 3500), 0.2)
        d.put(0.0, rising(rev(take(m.pick(ctx, WHISPER)), 0.22), 0.22, 1.5), -7, (900, 6500), 0.25)
        d.put(0.18, m.decay(take(("vidro_0043", "vidro_0044", "vidro_0045")[v % 3]), 0.2), -20, (3000, 9000), 0.3)
        return d.mix(0.8, 0.6, 130, soften=2)
    if kind == "hit":                                       # entra: o baque do corpo, a ponta, a malha que cede
        thud = m.decay(take(("pancada_0013", "pancada_0006", "pancada_0015", "pancada_0048")[v % 4]), 0.3)
        d.put(0, m.punch(m.shift(thud, (-0.5, -2.5, -4.0, -1.5)[v % 4], ctx.rng), -6), 0, (90, 1400), 0.1)
        d.put(0, m.decay(take(("talher_0084", "pancada_0220", "talher_0083", "pancada_0043")[v % 4]), 0.14), -3, (900, 6500), 0.05)
        d.put((0.012, 0.03, 0.006, 0.045)[v % 4], m.decay(take(("metal_0094", "metal_0093", "metal_0092", "metal_0091")[v % 4]), 0.4), -5, (500, 5000), 0.08)
        d.put(0.004, m.decay(take(("variado_0156", "variado_0154", "variado_0155", "variado_0153")[v % 4]), 0.18), -7, (500, 4500))
        d.put(0.02, m.decay(take(("pancada_0014", "pancada_0009", "pancada_0026", "pancada_0038")[v % 4]), 0.25), -5, (60, 500))
        d.put(0, m.decay(take(("espada_0019", "espada_0016", "espada_0018", "espada_0015")[v % 4]), 0.07), -15, (4000, 9000))
        return d.mix(0.4, 0.6, 85, glue=2.8, soften=2)
    if kind == "parry":                                     # aço contra aço, curto: o choque e o segundo contato da guarda
        clash = ("espada_0013", "espada_0018", "espada_0019")[v % 3]
        d.put(0, m.punch(m.decay(m.shift(take(clash), (0.0, -2.5, -1.2)[v % 3], ctx.rng), 0.5), -5), 0, (600, 5200), 0.25)
        d.put(0, m.decay(take(("espada_0016", "espada_0012", "espada_0017")[v % 3]), 0.35), -3, (300, 3800), 0.1)
        d.put(0, m.decay(take(("bigorna_0004", "bigorna_0006", "bigorna_0001")[v % 3]), 0.11), -10, (500, 3200))
        d.put(0, m.decay(take(("objeto_0034", "objeto_0033", "pancada_0042")[v % 3]), 0.12), 0, (120, 900))
        d.put((0.034, 0.047, 0.026)[v % 3], m.decay(take(("talher_0082", "metal_0097", "metal_0096")[v % 3]), 0.12), -9, (1800, 6000), 0.1)
        low = m.shift(take(("bigorna_0004", "metal_0050", "metal_0058")[v % 3]), (-7, -2, -3)[v % 3], ctx.rng)
        d.put(0, m.decay(low, 0.16), -5, (350, 1800))
        return d.mix(0.6, 0.8, 120, glue=2.2, soften=6)
    if kind == "shade_hit":                                 # a sombra toca: pano molhado e ar, nenhum metal
        d.put(0, m.punch(m.decay(take(("pancada_0050", "pancada_0054", "pancada_0057")[v % 3]), 0.22), -4), 0, (100, 1200), 0.15)
        d.put(0, m.decay(take(("respingo_0043", "respingo_0047", "gorgolejo_0014")[v % 3]), 0.28), -3, (400, 4000), 0.15)
        d.put(0, m.decay(take(("sopro_0057", "sopro_0059", "sopro_0060")[v % 3]), 0.25), -4, (250, 2500), 0.2)
        d.put(0, m.decay(rev(take(WHISPER[(v * 2) % len(WHISPER)]), 0.3), 0.3), -8, (900, 5000), 0.3)
        return d.mix(0.45, 0.6, 90, glue=2.0, soften=3)
    #  Mácula: chiado molhado que chupa para dentro
    d.put(0, rising(rev(take(WHISPER[(v * 2 + 1) % len(WHISPER)]), 0.2), 0.2, 1.2, 0.03), -3, (1500, 7000), 0.15)
    d.put(0.02, m.decay(take(("gorgolejo_0014", "respingo_0043", "respingo_0047")[v % 3]), 0.28), 0, (500, 4000))
    d.put(0.01, m.decay(rev(take(("vidro_0020", "vidro_0018", "vidro_0021")[v % 3]), 0.2), 0.3), -9, (3000, 9000), 0.2)
    d.put(0.05, seg("sussurro_0001", 1.9 + 0.2 * (v % 3), 0.3, 0.2), -6, (250, 1500))
    return d.mix(0.5, 0.6, 200, soften=2)


#  combo de três na fase 2 (rastro, acerto, Mácula), um aparo, o golpe da sombra
SEQUENCIA = [
    (8, "champion_swing", 0.9, 0.95, "champion_swing", 0.45, 0.95), (10, "champion_hit", 1.0, 1.0, "champion_hit", 0.6, 1.0),
    (16, "champion_swing", 0.9, 0.95, "champion_swing", 0.45, 0.95), (18, "champion_hit", 1.0, 1.0, "champion_hit", 0.6, 1.0),
    (18, "champion_macula", 0.35, 1.0, "champion_macula", 0.35, 1.0), (27, "champion_thrust", 0.55, 1.0, "champion_thrust", 0.45, 1.0),
    (29, "champion_hit", 1.0, 1.0, "champion_hit", 0.6, 1.0), (29, "champion_macula", 0.5, 1.0, "champion_macula", 0.5, 1.0),
    (50, "champion_parry", 0.75, 1.0, "champion_parry", 0.55, 1.0), (58, "champion_swing", 0.9, 0.85, "champion_swing", 0.45, 0.85),
    (75, "shade_swing", 0.45, 1.0, "shade_swing", 0.45, 1.0), (77, "shade_hit", 0.85, 1.0, "champion_hit", 0.5, 0.85),
    (77, "champion_macula", 0.45, 0.8, "champion_macula", 0.45, 0.8), (95, "champion_swing", 0.9, 0.95, "champion_swing", 0.45, 0.95),
    (103, "champion_swing", 0.9, 0.95, "champion_swing", 0.45, 0.95), (110, "champion_parry", 0.75, 1.0, "champion_parry", 0.55, 1.0),
    (125, "shade_swing", 0.35, 1.3, "shade_swing", 0.35, 1.3),
]
