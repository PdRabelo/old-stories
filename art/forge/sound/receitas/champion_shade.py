"""Receita `champion_shade`: a sombra do Campeão (`mob_champion_shade_*`).

Identidade: o mesmo corpo sem o aço. Pano, ar rouco sem garganta, sussurro sempre ao contrário e vidro molhado. Cada aviso tem um
desenho próprio (crescer contínuo, chupar molhado, sopro curto, dois fôlegos, pano torcendo) e corta seco antes do golpe. Ela nunca
morre: a dor é o ar que é empurrado para fora, o sumiço é a boca que se recolhe."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import WHISPER, peaked, rev, rising, seg, take

_K = {"cleave_warn": 0.9, "bite_warn": 0.85, "bite": 0.45, "dive_warn": 0.45, "claw_warn": 0.55, "claw_hit": 0.6,
      "scream_warn": 0.7, "scream": 1.3, "rag_warn": 0.65, "rag_hit": 0.45, "hurt": 0.45, "vanish": 1.4, "emerge": 1.5}

CLOTH = ("objeto_0033", "objeto_0034", "objeto_0033")


@recipe("champion_shade", {k: ("impact", s, False) for k, s in _K.items()})
def champion_shade(ctx, kind="hurt"):
    """Avisos, golpes e corpo da sombra."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    mouth = take(m.pick(ctx, WHISPER))
    if kind == "cleave_warn":                               # braço alto: um crescer longo e grave
        d.put(0, rising(rev(take(("sopro_0038", "sopro_0031", "sopro_0039")[v % 3], 0.0, 1.2), 0.9), 0.9, 1.5), 0, (150, 1400), 0.1)
        d.put(0, rising(rev(seg("sussurro_0012", 0.4 + v, 1.0), 0.9), 0.9, 2.0), -4, (600, 5000), 0.1)
        d.put(0, m.decay(take(CLOTH[v % 3]), 0.25), -7, (100, 1200))
        return d.mix(0.9, 0.6, 90, soften=3)
    if kind == "bite_warn":                                 # chupa para dentro, molhado
        d.put(0, rising(rev(take(("gorgolejo_0014", "respingo_0047")[v % 2], 0.0, 1.0), 0.85), 0.85, 1.4), 0, (150, 1800))
        d.put(0, rising(rev(take("respiracao_0039", 0.0, 1.0), 0.85), 0.85, 1.7), -5, (200, 1900), 0.1)
        d.put(0.35, rising(rev(mouth, 0.5), 0.5, 2.0), -9, (1200, 4500), 0.1)
        return d.mix(0.85, 0.6, 110, soften=5)
    if kind == "bite":                                      # a mandíbula fecha: estalo e vidro
        d.put(0, m.punch(m.decay(take("racha_0018", 0.0, 0.4), 0.2), 2), 0, (300, 5000), 0.1)
        d.put(0, m.decay(take(("pancada_0013", "pancada_0001")[v % 2]), 0.2), -3, (100, 900))
        d.put(0.005, m.decay(take(("vidro_0019", "vidro_0021")[v % 2]), 0.25), -10, (2500, 8000), 0.2)
        d.put(0.03, m.decay(take(("respingo_0043", "respingo_0047")[v % 2]), 0.25), -6, (500, 4000))
        return d.mix(0.45, 0.6, 90, glue=1.8, soften=3)
    if kind == "dive_warn":                                 # recolhe e aponta: ar fino que sobe rápido
        d.put(0, rising(rev(take(("sopro_0071", "sopro_0070")[v % 2]), 0.45), 0.45, 1.4), 0, (600, 4500), 0.05)
        d.put(0, rising(rev(mouth, 0.45), 0.45, 2.2), -3, (1200, 7000))
        d.put(0, rising(rev(take("vidro_0043", 0.0, 0.7), 0.45), 0.45, 2.8), -12, (2500, 8000))
        d.put(0, m.decay(take(CLOTH[v % 3]), 0.16), -7, (100, 1000))
        return d.mix(0.45, 0.6, 140, soften=3)
    if kind == "claw_warn":                                 # dois raspados secos de garra, abrindo
        for i, t in enumerate((0.0, 0.2)):
            d.put(t, m.decay(take(("ferramenta_0058", "ferramenta_0059")[(i + v) % 2]), 0.18), -4 + 2 * i, (900, 5000), 0.15)
        d.put(0, rising(rev(take("sopro_0031"), 0.55), 0.55, 1.5), 0, (200, 1600))
        d.put(0.2, rising(rev(mouth, 0.35), 0.35, 1.5), -7, (900, 6000))
        return d.mix(0.55, 0.6, 130, soften=3)
    if kind == "claw_hit":                                  # o puxão: ar arrancado para trás e o baque
        d.put(0, peaked(take(("sopro_0032", "sopro_0038")[v % 2]), 0.08, 0.55), 0, (200, 2200), 0.2)
        d.put(0, m.decay(take("rasgo_0039"), 0.3), -4, (600, 5000), 0.15)
        d.put(0, m.decay(take(("pancada_0006", "pancada_0015")[v % 2]), 0.2), -3, (90, 900))
        return d.mix(0.6, 0.6, 90, glue=1.6, soften=3)
    if kind == "scream_warn":                               # dois fôlegos, o segundo maior
        breath = m.shift(take("respiracao_0039", 0.0, 0.8), (-2.0, -5.0)[v % 2], ctx.rng)
        d.put(0, rising(rev(breath, 0.25), 0.25, 1.2), -5, (200, 1700), 0.1)
        d.put(0.33, rising(rev(breath, 0.37), 0.37, 1.5), 0, (200, 1900), 0.1)
        for t, n in ((0.0, 0.25), (0.33, 0.37)):
            d.put(t, rising(rev(take(("sopro_0021", "sopro_0038")[v % 2]), n), n, 1.6), -2, (150, 1200))
        d.put(0.33, rising(rev(mouth, 0.37), 0.37, 2.0), -12, (1200, 5000), 0.1)
        return d.mix(0.7, 0.6, 130, soften=3)
    if kind == "scream":                                    # grito sem voz: muitas bocas e o ar
        d.put(0, m.decay(take("sopro_0163"), 0.8), 0, (300, 3000), 0.3)
        d.put(0, m.decay(take(("rasgo_0039", "sopro_0038")[v % 2]), 0.7), -5, (600, 5000), 0.3)
        for i, (name, at, band) in enumerate((("sussurro_0011", 2.1, (900, 6500)), ("sussurro_0012", 0.3, (500, 4000)),
                                              ("sussurro_0016", 1.1, (200, 1800)))):
            d.put(0.02 * i, m.decay(m.reverse(seg(name, at + 0.5 * (v % 2), 1.2, 0.3)), 1.0), -3, band, 0.4)
        d.put(0, m.decay(take("vidro_0030"), 0.6), -13, (2500, 8000), 0.3)
        return d.mix(1.3, 0.8, 80, glue=1.6, soften=3)
    if kind == "rag_warn":                                  # o pano torce e junta atrás
        for i, t in enumerate((0.0, 0.17, 0.3)):
            d.put(t, m.decay(take(CLOTH[(i + v) % 3]), 0.2), -6 + 2 * i, (150, 2500), 0.1)
        d.put(0, rising(rev(take(("sopro_0028", "sopro_0026")[v % 2]), 0.65), 0.65, 2.0), -1, (250, 2500))
        d.put(0.25, rising(rev(mouth, 0.4), 0.4, 1.8), -9, (900, 6000))
        return d.mix(0.65, 0.6, 130, soften=3)
    if kind == "rag_hit":                                   # o tapa do pano
        slap = take("objeto_0033") if v % 2 == 0 else m.shift(take("rasgo_0039", 0.0, 0.5), -2.0, ctx.rng)
        d.put(0, m.punch(m.decay(slap, 0.25), 3), 0, (200, 4000), 0.1)
        d.put(0, m.decay(take(("pancada_0015", "pancada_0051")[v % 2]), 0.18), -4, (90, 800))
        d.put(0, peaked(take(("sopro_0057", "sopro_0060")[v % 2]), 0.03, 0.3), -6, (300, 3000))
        return d.mix(0.45, 0.6, 90, glue=1.8, soften=3)
    if kind == "hurt":                                      # o ar empurrado para fora, o vidro trinca
        d.put(0, m.decay(m.shift(take(("sopro_0057", "sopro_0059", "sopro_0060")[v % 3]), (0.0, -4.0, 3.0)[v % 3], ctx.rng), 0.3), 0, (200, 2500), 0.15)
        d.put(0, m.decay(seg("sussurro_0001", 1.2 + 0.5 * (v % 3), 0.4, 0.2), 0.35), -3, (400, 4000), 0.2)
        d.put((0.0, 0.07, 0.03)[v % 3], m.decay(take(("vidro_0020", "vidro_0018", "vidro_0021")[v % 3]), 0.2), -9, (2000, 7000), 0.2)
        d.put(0, m.decay(take(("pancada_0033", "pancada_0028", "pancada_0034")[v % 3]), 0.15), -5, (120, 900))
        return d.mix(0.45, 0.6, 100, glue=1.4, soften=3)
    if kind == "vanish":                                    # a boca se recolhe e some num sopro
        d.put(0, rising(rev(seg("sussurro_0012", 2.1, 1.3), 0.9), 0.9, 1.0, 0.02), 0, (500, 5000), 0.3)
        d.put(0, rising(rev(take("vidro_0044"), 0.9), 0.9, 2.0, 0.02), -11, (2500, 8000))
        d.put(0.9, m.decay(take("sopro_0038"), 0.4), -3, (150, 1500), 0.4)
        d.put(0.9, m.decay(take("vidro_0014"), 0.4), -12, (2000, 8000), 0.4)
        return d.mix(1.4, 0.8, 90, soften=3)
    #  surge: o pano se desdobra, as bocas acordam
    d.put(0, m.shape(m.reverse(seg("sussurro_0016", 1.1, 1.5, 0.3)), [(0, 0.15), (1.0, 1.0), (1.45, 0.1)]), -2, (200, 3000), 0.3)
    d.put(0, m.shape(m.reverse(seg("sussurro_0015", 1.0, 1.5, 0.3)), [(0, 0), (1.1, 1.0), (1.45, 0.1)]), -5, (1000, 6500), 0.3)
    d.put(0.0, m.decay(take("objeto_0034"), 0.35), -1, (100, 1500), 0.2)
    d.put(0.55, take("respiracao_0039", 0.0, 0.8), -4, (300, 3500), 0.3)
    d.put(1.0, m.decay(take("vidro_0021"), 0.45), -13, (2500, 8000), 0.3)
    return d.mix(1.5, 0.7, 90, soften=3)


#  cada golpe dela como aviso e impacto nos ticks do JSON, depois a dor e o sumiço
SEQUENCIA = [
    (0, "mob_champion_shade_emerge", 1.5, 1.0, None, 1.0, 1.0),
    (40, "mob_champion_shade_cleave_warn", 1.5, 1.0, "champion_whisper", 1.4, 1.0),
    (75, "mob_champion_shade_bite_warn", 1.5, 1.0, "champion_whisper", 1.4, 1.0),
    (94, "mob_champion_shade_bite", 1.2, 1.0, None, 1.0, 1.0),
    (120, "mob_champion_shade_dive_warn", 1.5, 1.0, "champion_whisper", 1.4, 1.0),
    (150, "mob_champion_shade_claw_warn", 1.5, 1.0, "champion_whisper", 1.4, 1.0),
    (164, "mob_champion_shade_claw_hit", 1.0, 1.0, "champion_whisper", 1.4, 0.7),
    (195, "mob_champion_shade_scream_warn", 1.5, 1.0, "champion_whispers", 2.0, 1.2),
    (212, "mob_champion_shade_scream", 2.0, 1.0, None, 1.0, 1.0),
    (255, "mob_champion_shade_rag_warn", 1.5, 1.0, "champion_whisper", 1.4, 1.0),
    (272, "mob_champion_shade_rag_hit", 1.0, 1.0, "champion_whisper", 1.4, 1.3),
    (300, "mob_champion_shade_hurt", 1.5, 1.0, "champion_whisper", 1.6, 0.6),
    (330, "mob_champion_shade_vanish", 2.0, 1.0, "champion_whispers", 2.0, 0.8),
]
