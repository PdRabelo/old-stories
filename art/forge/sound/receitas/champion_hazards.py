"""Receita `champion_hazards`: o que o Campeão deixa no mundo (`champion_line_scrape/tear`, `dash`, `crescent`, `fissure`, `scar_hum`,
`shatter`, `land`).

Identidade: aço dele contra a pedra do salão, e depois o vidro do Eco. Aviso de linha = lâmina arrastando na pedra, crescendo até
calar; o rasgo = sopro seco mais pedra que parte; o vento enche e passa (sem transiente); fenda é rocha que racha e rola; cicatriz é
vidro que vibra ao contrário e estoura em cacos secos (sem sino); o pouso é corpo com armadura na pedra."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, steady, take


@recipe("champion_hazards", {"scrape": ("impact", 0.55, False), "scrape_short": ("impact", 0.26, False), "tear": ("impact", 0.55, False), "dash": ("impact", 0.34, False),
                             "crescent": ("impact", 0.85, False), "fissure": ("impact", 1.3, False), "scar_hum": ("impact", 1.0, False),
                             "shatter": ("impact", 0.75, False), "land": ("impact", 0.75, False),
                             "shade_crescent": ("impact", 0.85, False)})
def champion_hazards(ctx, kind="tear"):
    """Os perigos da luta."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "scrape":                                    # arrasta cada vez mais forte e cala: o rasgo tem o espaço dele
        metal = m.pick(ctx, ("talher_0093", "talher_0094", "talher_0091"))
        d.put(0, rising(peaked(m.clip(metal), 0.44, 0.52), 0.52, 0.8, 0.03), 0, (2000, 9000), 0.05)
        d.put(0, rising(seg("ferramenta_0058", 0.55 + 0.33 * (v % 3), 0.52), 0.52, 1.2, 0.03), -4, (300, 2600))
        d.put(0, rising(seg("ferramenta_0059", 0.3 + 0.7 * (v % 3), 0.52), 0.52, 1.8, 0.03), -9, (3000, 8000))
        return d.mix(0.4, 0.6, 180, soften=3)
    if kind == "scrape_short":                              # o mesmo risco para o mergulho da sombra (7 ticks até o corte)
        metal = m.pick(ctx, ("talher_0093", "talher_0094", "talher_0091"))
        d.put(0, rising(peaked(m.clip(metal), 0.2, 0.25), 0.25, 0.8, 0.02), 0, (2000, 9000))
        d.put(0, rising(seg("ferramenta_0058", 0.55 + 0.33 * (v % 3), 0.25), 0.25, 1.2, 0.02), -4, (300, 2600))
        d.put(0, rising(seg("ferramenta_0059", 0.3 + 0.7 * (v % 3), 0.25), 0.25, 1.8, 0.02), -9, (3000, 8000))
        return d.mix(0.26, 0.6, 180, soften=3)
    if kind == "tear":                                      # o corte corre a linha: sopro, fio, pedra partindo
        d.put(0, m.punch(m.decay(m.onset(m.clip(m.pick(ctx, ("espada_0021", "espada_0023", "espada_0022"))), gate=0.4), 0.14), 3), 0, (2500, 9500), 0.08)
        d.put(0, m.decay(take(m.pick(ctx, ("sopro_0058", "sopro_0056", "sopro_0057"))), 0.16), -2, (250, 3000))
        d.put(0.015, m.punch(m.decay(take(m.pick(ctx, ("pedra_0012", "pedra_0009", "pedra_0008"))), 0.4), -3), -2, (300, 5000), 0.2)
        d.put(0.03, m.decay(take(m.pick(ctx, ("pedra_0016", "pedra_0018", "pedra_0022"))), 0.2), -10, (900, 6000), 0.2)
        d.put(0, m.decay(take("pancada_0006"), 0.3), -2, (80, 500))
        d.put(0.01, m.decay(steady("vento_0075", 0.5), 0.4), -3, (250, 1800), 0.2)
        d.put(0.05, m.decay(seg("racha_0032", 0.1 + 0.2 * (v % 3), 0.45), 0.4), -4, (200, 2500), 0.1)
        return d.mix(0.6, 0.6, 95, glue=3.6, soften=3)
    if kind == "dash":                                      # o corpo que passa: ar grave, capa, bota
        d.put(0, peaked(take(m.pick(ctx, ("sopro_0036", "sopro_0032", "sopro_0028"))), 0.07, 0.3), 0, (150, 2000))
        d.put(0, peaked(take(m.pick(ctx, ("objeto_0033", "objeto_0034", "objeto_0033"))), 0.05, 0.26), -4, (200, 2500))
        d.put(0, m.decay(take(m.pick(ctx, ("passos_0191", "pancada_0030", "passos_0191"))), 0.12), -7, (150, 2500))
        d.put(0.01, peaked(take(m.pick(ctx, ("sopro_0069", "sopro_0021", "sopro_0070"))), 0.09, 0.28), -10, (2000, 7000))
        return d.mix(0.3, 0.5, 100, soften=2)
    if kind == "crescent":                                  # vento que enche e passa, com um fio de lâmina por dentro
        swell = [(0, 0), (0.09, 0.8), (0.22, 1.0), (0.5, 0.45), (0.82, 0)]
        air = steady(("vento_0066", "vento_0075")[v % 3], 0.85) if v % 3 < 2 else seg("vento_0069", 0.3, 0.85)
        d.put(0, m.shape(air, swell), 0, (300, 2200), 0.1)
        d.put(0, peaked(m.shift(take(m.pick(ctx, ("sopro_0071", "sopro_0070", "sopro_0038"))), -3, ctx.rng), 0.14, 0.7), -3, (150, 1200), 0.15)
        d.put(0, peaked(take(("vento_0002", "espada_0004", "vento_0003")[v % 3]), 0.12, 0.55), -9, (3500, 9000), 0.15)
        return d.mix(0.8, 0.6, 130, soften=3)
    if kind == "shade_crescent":                            # a mesma onda sem lâmina: ar rouco, baixo, com uma boca
        air = m.shift(take(("sopro_0065", "sopro_0093", "sopro_0017")[v % 3]), -6, ctx.rng)
        d.put(0, peaked(air, 0.16, 0.8), 0, (130, 1100), 0.2)
        d.put(0, m.shape(rev(take(("sussurro_0005", "sussurro_0007", "sussurro_0003")[v % 3]), 0.7), [(0, 0.3), (0.18, 1), (0.68, 0)]), -4, (700, 4500), 0.3)
        d.put(0, peaked(take(("respingo_0043", "respingo_0047", "gorgolejo_0014")[v % 3]), 0.08, 0.5), -9, (300, 2500), 0.2)
        return d.mix(0.85, 0.7, 100, soften=3)
    if kind == "fissure":                                   # racha e corre: o primeiro estalo de rocha e o que rola atrás
        d.put(0, m.punch(m.decay(take(m.pick(ctx, ("pedra_0012", "pedra_0009", "pedra_0013"))), 0.3), 2), 0, (200, 5000), 0.15)
        d.put(0, m.decay(take("pancada_0014"), 0.3), -2, (60, 450))
        d.put(0.04, m.shape(seg("racha_0032", 0.02 + 0.3 * (v % 3), 1.2), [(0, 0.6), (0.3, 1), (1.15, 0)]), -4, (120, 2500), 0.1)
        for i, t in enumerate((0.13, 0.27, 0.43, 0.62, 0.84)):
            name = ("pedra_0016", "pedra_0017", "pedra_0008", "pedra_0010", "pedra_0022", "pedra_0015")[(i + 2 * v) % 6]
            d.put(t, m.decay(take(name), 0.3), -5 - 1.6 * i, (350, 5500), 0.2)
        d.put(0, m.shape(seg("ferramenta_0058", 0.4, 1.2), [(0, 0.3), (0.2, 1), (1.1, 0)]), -10, (150, 1400))
        d.put(0, m.shape(seg("racha_0032", 0.5, 1.2), [(0, 1), (0.4, 0.8), (1.15, 0)]), -3, (250, 1800), 0.2)
        d.put(0.02, m.shape(steady("vento_0075", 1.1), [(0, 0.8), (0.3, 1), (1.05, 0)]), -5, (150, 900), 0.2)
        return d.mix(1.0, 0.5, 60, glue=3.0, soften=2)
    if kind == "scar_hum":                                  # vidro que se junta ao contrário, com uma boca presa nele
        d.put(0, rising(rev(steady(("vidro_0029", "vidro_0058", "vidro_0039")[v % 3], 0.95)), 0.95, 1.4, 0.03), -2, (1500, 7000), 0.2)
        d.put(0, rising(rev(steady(("vidro_0058", "vidro_0039", "vidro_0029")[v % 3], 0.95)), 0.95, 2.2, 0.03), -8, (500, 2500), 0.15)
        d.put(0, rising(rev(seg("sussurro_0001", 1.0 + 0.6 * (v % 3), 0.95)), 0.95, 1.6, 0.03), -7, (300, 2000), 0.1)
        d.put(0, rising(rev(take(("sussurro_0004", "sussurro_0006", "sussurro_0008")[v % 3]), 0.95), 0.95, 2.0, 0.03), -6, (500, 4000), 0.1)
        return d.mix(0.5, 0.7, 250, soften=2)
    if kind == "shatter":                                   # cacos secos, sem sino
        name = m.pick(ctx, ("estilhaco_0046", "estilhaco_0038", "estilhaco_0041"))
        d.put(0, m.punch(m.decay(take(name), 0.45), 2), 0, (700, 9000), 0.15)
        d.put(0, m.decay(take(("vidro_0016", "vidro_0014", "vidro_0012")[v % 3]), 0.3), -6, (2000, 10000), 0.1)
        d.put(0, m.decay(take("pancada_0006"), 0.16), -5, (120, 700))
        d.put(0.06, m.decay(take(("vidro_0019", "vidro_0021", "vidro_0018")[v % 3]), 0.4), -12, (3000, 9000), 0.3)
        d.put(0, m.decay(rev(take("sussurro_0005"), 0.3), 0.3), -14, (500, 3000), 0.2)
        return d.mix(0.8, 0.8, 110, glue=3.0, soften=3)
    #  pouso: o peso do homem armado e o chão
    d.put(0, m.decay(take("pancada_0014"), 0.35), 0, (50, 400))
    d.put(0, m.punch(m.decay(take(m.pick(ctx, ("pedra_0012", "pedra_0009", "pedra_0004"))), 0.25), 2), -4, (300, 4500), 0.15)
    d.put(0, m.decay(take(("metal_0094", "metal_0093", "metal_0094")[v % 3]), 0.3), -5, (500, 5000), 0.05)
    d.put(0.005, m.decay(take(m.pick(ctx, ("pancada_0001", "pancada_0006", "pancada_0013"))), 0.2), -3, (150, 1800))
    d.put(0.07, m.decay(take(m.pick(ctx, ("pedra_0017", "pedra_0016", "pedra_0015"))), 0.45), -11, (600, 6000), 0.2)
    d.put(0.02, m.decay(steady("vento_0075", 0.5), 0.35), -5, (200, 1400), 0.2)
    return d.mix(0.6, 0.5, 55, glue=3.4, soften=2)


#  corte atrasado (raspa, passo, rasgo), o leque, a fenda, a cicatriz que estoura, o pouso do pilar
SEQUENCIA = [
    (14, "champion_line_scrape", 0.8, 1.0, "champion_line_scrape", 0.8, 1.0), (18, "champion_dash", 0.72, 1.0, "champion_dash", 0.6, 1.0),
    (32, "champion_line_tear", 1.0, 0.95, "champion_line_tear", 1.0, 0.95),
    (57, "champion_crescent", 1.0, 1.0, "champion_crescent", 1.0, 1.0), (63, "champion_crescent", 1.0, 1.0, "champion_crescent", 1.0, 1.0),
    (69, "champion_crescent", 1.0, 1.0, "champion_crescent", 1.0, 1.0),
    (75, "champion_shade_crescent", 1.0, 1.0, "champion_crescent", 1.0, 1.0),
    (98, "champion_fissure", 1.4, 0.8, "champion_fissure", 1.4, 0.8), (108, "champion_fissure", 1.4, 0.8, "champion_fissure", 1.4, 0.8),
    (140, "champion_scar_hum", 0.3, 1.0, "champion_scar_hum", 0.35, 1.0), (160, "champion_shatter", 0.65, 1.0, "champion_shatter", 0.55, 1.0),
    (185, "champion_land", 1.0, 1.0, "champion_land", 0.9, 1.0),
    (210, "champion_line_scrape", 0.8, 1.0, "champion_line_scrape", 0.8, 1.0), (222, "champion_line_scrape", 0.8, 1.0, "champion_line_scrape", 0.8, 1.0),
    (243, "champion_line_tear", 1.0, 0.8, "champion_line_tear", 1.0, 0.8),
    (240, "champion_line_scrape_short", 0.8, 1.0, "champion_line_scrape", 0.8, 1.0),
]
