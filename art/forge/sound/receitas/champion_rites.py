"""Receita `champion_rites`: a matéria dos quatro ritos do Campeão (possessão, vão, fim ajoelhado, sombra arrancada).

Identidade: só o mundo reagindo. Pedra que racha de baixo para cima, terra que escorre, corda e couro no limite, pano que rasga,
vidro, aço na pedra. A voz e o corpo dele e as bocas dela não estão aqui: são `mob_fallen_champion_*` e `mob_champion_shade_*`, que
tocam por cima. Cada som para seco onde o golpe vem, e o maior de cada par é sempre o golpe (o rasgo passa a tensão em ~5 dB)."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, steady, take

_K = {"crawl": 2.25, "snap": 1.7, "strain": 1.6, "rip": 1.8, "plant": 1.5, "fall": 0.9, "pull": 1.35, "torn": 2.0,
      "body": 5.2, "cane": 0.75, "ribbon": 1.6, "hand": 0.5}


def _rock(d, at, db, names, tail=0.35, band=(180, 5000)):
    """Um estalo de rocha: a lasca, o corpo, o que rola."""
    a, b = names
    d.put(at, m.punch(m.decay(take(a), tail), 2), db, band, 0.15)
    d.put(at, m.decay(take("pancada_0014"), 0.28), db - 1, (60, 480))
    d.put(at + 0.04, m.decay(take(b), tail * 1.2), db - 7, (500, 5500), 0.2)
    d.put(at + 0.01, m.decay(seg("racha_0032", 0.1 + at * 0.3, 0.5), 0.42), db - 3, (150, 2500), 0.12)


@recipe("champion_rites", {**{k: ("impact", s, False) for k, s in _K.items()}, "rest": ("sustain", 5.0, False)})
def champion_rites(ctx, kind="rip"):
    """Os ritos: `crawl` (cavar por baixo: rasga em 0,40 s, cava em 0,80 e 1,20, para em 2,25), `snap`, `strain` (para em 1,6), `rip`,
    `body` (o fim inteiro, no tempo da animação), `cane`, `plant`, `fall`, `rest`, `ribbon`, `hand`, `pull` (puxões em 0,80, 1,00 e 1,15, para em 1,3), `torn` (some no alto em 0,3)."""
    d = m.Desk(ctx)
    if kind == "crawl":
        d.put(0, rising(seg("esmaga_0083", 0.35, 0.42), 0.4, 1.6, 0.02), -8, (200, 2200))                  # o pó escorre para o buraco
        _rock(d, 0.40, 0, ("pedra_0012", "pedra_0017"), 0.4)
        _rock(d, 0.80, -4, ("pedra_0009", "pedra_0016"), 0.3)
        _rock(d, 1.20, -2, ("pedra_0013", "pedra_0010"), 0.35)
        for t, name in ((0.62, "talher_0093"), (1.02, "talher_0094"), (1.42, "talher_0091")):              # a garra riscando
            d.put(t, m.shape(m.clip(name, 0.0, 0.3), [(0, 0.2), (0.12, 1), (0.28, 0)]), -11, (900, 5000), 0.1)
        swell = [(0, 0.25), (0.4, 0.5), (1.65, 0.9), (2.12, 1.0), (2.2, 0)]
        d.put(0.42, m.shape(seg("ferramenta_0058", 0.4, 1.8), [(0, 0.3), (1.2, 0.8), (1.75, 1), (1.8, 0)]), -5, (120, 1500))
        d.put(0, m.shape(steady("mar_0048", 2.2), swell), -4, (60, 500))
        d.put(0, m.shape(rev(seg("sussurro_0001", 1.0, 2.2)), swell), -10, (150, 1600), 0.2)
        d.put(1.3, rising(rev(take("estilhaco_0038", seconds=0.9), 0.85), 0.85, 2.4), -12, (1500, 8000), 0.1)
        return d.mix(0.8, 0.6, 60, glue=2.0, soften=2)
    if kind == "snap":
        d.put(0, m.decay(take("pancada_0014"), 0.4), 0, (50, 420))
        d.put(0, m.punch(m.decay(take("pedra_0013"), 0.45), 3), -1, (250, 5500), 0.15)
        d.put(0, m.decay(take("metal_0093"), 0.35), -5, (400, 5000), 0.15)                                    # a cota bate de uma vez
        d.put(0.0, m.decay(m.clip("racha_0010", 0.0, 0.5), 0.3), -6, (200, 3000))
        for i, t in enumerate((0.0, 0.04, 0.08)):                                                              # três voltas de espinhos
            d.put(t, m.decay(peaked(take(("espada_0021", "espada_0023", "espada_0022")[i]), 0.03, 0.4), 0.25, 0.03), -6 - i, (1800, 8000), 0.2)
            d.put(t, m.decay(take(("pedra_0016", "pedra_0022", "pedra_0015")[i]), 0.3), -7 - i, (400, 5000), 0.2)
        d.put(0.02, m.shape(seg("racha_0032", 0.4, 1.3), [(0, 1), (0.35, 0.7), (1.2, 0)]), -4, (120, 2200), 0.2)
        d.put(0.0, m.shape(steady("vento_0075", 1.5), [(0, 0.6), (0.12, 1), (0.5, 0.5), (1.45, 0)]), -4, (150, 1600), 0.3)
        d.put(0.5, m.decay(take("pedra_0010"), 0.5), -15, (900, 6000), 0.3)
        return d.mix(1.2, 0.6, 50, glue=3.2, soften=3)
    if kind == "strain":
        up = [(0, 0.08), (0.7, 0.35), (1.3, 0.85), (1.54, 1.0), (1.57, 0)]
        d.put(0, m.shape(steady("vento_0075", 1.6), up), 0, (180, 1800))
        d.put(0, m.shape(seg("rangido_0048", 0.3, 1.6), up), -3, (150, 2200), 0.1)                            # couro e corda no limite
        d.put(0.35, m.shape(m.clip("rangido_0054", 0.0, 1.25), [(0, 0.2), (0.9, 0.9), (1.19, 1), (1.22, 0)]), -6, (200, 2600), 0.1)
        d.put(0, m.shape(seg("esmaga_0083", 0.35, 1.6), up), -8, (300, 3000))                                  # a poeira correndo na pedra
        d.put(0, m.shape(rev(steady("vidro_0029", 1.6)), up), -13, (1800, 8000), 0.15)
        for i, t in enumerate((0.3, 0.62, 0.88, 1.08, 1.24, 1.36, 1.45)):                                      # a armadura tremendo, cada vez mais junto
            d.put(t, m.decay(take(("metal_0094", "metal_0092", "metal_0093")[i % 3]), 0.12), -14 + 0.8 * i, (600, 4500))
        return d.mix(0.3, 0.5, 90, glue=1.6, soften=3)
    if kind == "rip":
        d.put(0, m.punch(m.decay(take("rasgo_0021"), 0.55), 3), 0, (200, 4500), 0.12)                          # pano grosso rasgando
        d.put(0, m.decay(take("rasgo_0016"), 0.5), -5, (900, 7000), 0.15)
        d.put(0, m.decay(take("pancada_0014"), 0.4), -1, (50, 420))
        d.put(0.0, m.punch(m.decay(take("estilhaco_0046"), 0.5), 2), -4, (900, 9000), 0.2)
        d.put(0.02, m.decay(take("pedra_0013"), 0.4), -5, (250, 5000), 0.2)
        d.put(0.03, m.shape(seg("racha_0032", 0.2, 1.3), [(0, 1), (0.4, 0.6), (1.2, 0)]), -5, (120, 2200), 0.2)
        d.put(0, m.shape(steady("vento_0075", 1.7), [(0, 0.5), (0.1, 1), (0.6, 0.45), (1.6, 0)]), -4, (150, 1500), 0.3)
        d.put(0.18, m.decay(take("vidro_0019"), 0.5), -14, (3000, 9000), 0.35)
        d.put(0.42, m.decay(take("pedra_0010"), 0.4), -15, (900, 6000), 0.3)
        return d.mix(1.4, 0.7, 50, glue=3.2, soften=3)
    if kind == "plant":                                     # o maior golpe do fim: aço que entra, laje que parte e rola, a lâmina que fica vibrando
        d.put(0, m.punch(m.decay(take("pedra_0012"), 0.4), 3), 0, (220, 5200), 0.2)
        d.put(0, m.decay(take("pancada_0014"), 0.35), -1, (55, 460))
        d.put(0, m.punch(m.decay(take("espada_0025"), 0.3), 2), -6, (700, 6000), 0.2)
        d.put(0.004, m.decay(take("racha_0010"), 0.3), -5, (200, 3000), 0.1)
        d.put(0.03, m.shape(seg("racha_0032", 0.25, 1.0), [(0, 1), (0.3, 0.55), (0.9, 0)]), -4, (140, 2400), 0.25)
        d.put(0.05, m.decay(take("pedra_0016"), 0.35), -8, (500, 5000), 0.25)
        d.put(0.02, m.shape(m.tremble(m.clip("talher_0093", 0.03, 1.0), 17, 0.6), [(0, 0.3), (0.03, 1), (0.9, 0)]), -16, (500, 3000), 0.3)
        for i, t in enumerate((0.24, 0.37, 0.52, 0.74)):
            d.put(t, m.decay(take(("pedra_0010", "pedra_0022", "pedra_0016", "pedra_0010")[i]), 0.22), -12 - 2 * i, (300, 3500), 0.3)
        return d.mix(1.4, 0.7, 50, glue=2.6, soften=3)
    if kind == "cane":                                      # a ponta bate, escorrega e risca (0,35 s)
        d.put(0, m.punch(m.decay(take("espada_0025"), 0.18), 2), -2, (900, 7000), 0.15)
        d.put(0, m.decay(take("pancada_0006"), 0.14), -5, (120, 900))
        d.put(0.04, m.shape(m.clip("talher_0093", 0.05, 0.4), [(0, 0.5), (0.12, 1), (0.26, 0.5), (0.34, 0)]), -4, (900, 5500), 0.15)
        d.put(0.04, m.shape(seg("ferramenta_0058", 0.5, 0.4), [(0, 0.5), (0.15, 1), (0.34, 0)]), -6, (300, 3500))
        d.put(0.02, m.decay(take("objeto_0034"), 0.25), -8, (130, 1500))                                       # a bota que ampara
        return d.mix(0.6, 0.6, 110, glue=1.6, soften=3)
    if kind == "body":                                      # o fôlego e a armadura dele, no tempo da animação (fallen_champion.END)
        hum = lambda name, at, sec, semi=0.0: m.fade(m.shift(m.clip(name, at, sec), semi, ctx.rng) if semi else m.clip(name, at, sec), 0.08)
        d.put(0.10, m.decay(hum("criatura_0056", 0, 0.5, -2), 0.5), -2, (140, 3500), 0.2)                      # o tranco lhe tira o ar
        for t, a, c in ((0.12, "metal_0093", -9), (0.44, "metal_0094", -7), (1.56, "metal_0092", -9)):
            d.put(t, m.decay(take(a), 0.22), c, (500, 4500), 0.15)
        for t in (0.42, 0.86, 1.12):
            d.put(t, m.decay(take("objeto_0034"), 0.2), -10, (130, 1500))
        d.put(0.92, peaked(take("respiracao_0057"), 0.40, 0.62), -9, (250, 5000), 0.15)                        # enche o peito
        d.put(1.50, m.decay(m.crunch(hum("criatura_0063", 0, 0.6, -2.5), 2.0, 4000), 0.55), 1, (140, 3800), 0.3)    # e crava
        d.put(2.06, m.shape(m.tremble(hum("criatura_0057", 0, 0.7, -3), 13, 0.55), [(0, 0.2), (0.25, 0.8), (0.45, 1), (0.6, 0)]), -4, (140, 3200), 0.2)
        d.put(2.04, m.shape(m.clip("rangido_0054", 0.1, 0.6), [(0, 0.1), (0.4, 1), (0.55, 0)]), -10, (200, 2600), 0.1)   # couro e tiras no limite
        d.put(2.60, m.fade(take("respiracao_0058", 0.0, 0.9), 0.4), -6, (150, 3800), 0.3)                      # não dá: o ar sai todo
        for i, t in enumerate((3.35, 3.98)):
            d.put(t, m.fade(take(("respiracao_0057", "respiracao_0058")[i], 0.0, 0.5), 0.25), -15 - 2 * i, (200, 3500), 0.3)
        d.put(4.75, m.fade(take("respiracao_0058", 0.0, 0.5), 0.3), -16, (150, 3000), 0.4)
        return d.mix(1.4, 0.6, 90, glue=1.4, soften=3)
    if kind == "ribbon":                                    # seda: escorrega do punho, estala mole duas vezes no ar, pousa
        d.put(0, m.shape(m.clip("papel_0010", 0.0, 0.4), [(0, 0.3), (0.12, 1), (0.3, 0)]), -5, (900, 8000), 0.3)
        for t, name, db in ((0.16, "objeto_0033", -4), (0.55, "sopro_0089", -8), (0.88, "sopro_0089", -11)):
            d.put(t, m.decay(peaked(take(name), 0.06, 0.4), 0.35, 0.05), db, (500, 5000), 0.4)
        d.put(1.15, m.decay(take("papel_0012"), 0.3), -7, (700, 6000), 0.4)
        return d.mix(1.8, 0.7, 250, soften=2)
    if kind == "hand":                                      # manopla sem força na laje
        d.put(0, m.decay(take("metal_0094"), 0.16), 0, (400, 4500), 0.25)
        d.put(0, m.decay(take("objeto_0034"), 0.16), -2, (120, 1400), 0.1)
        d.put(0.07, m.decay(take("talher_0091"), 0.12), -11, (900, 5000), 0.3)
        return d.mix(1.0, 0.6, 100, glue=1.2, soften=3)
    if kind == "fall":                                      # um joelho, o outro, a cota assentando
        for t, db, a, b in ((0.0, 0, "metal_0093", "pancada_0014"), (0.14, -3, "metal_0094", "pancada_0006")):
            d.put(t, m.decay(take(b), 0.25), db, (60, 700), 0.15)
            d.put(t, m.decay(take(a), 0.3), db - 5, (400, 4000), 0.2)
            d.put(t, m.decay(take("objeto_0034"), 0.22), db - 6, (120, 1600), 0.1)
        d.put(0.34, m.decay(take("metal_0092"), 0.35), -13, (500, 4500), 0.3)
        d.put(0.02, m.decay(take("pedra_0009"), 0.2), -10, (400, 4000), 0.2)
        return d.mix(0.9, 0.7, 60, glue=1.6, soften=3)
    if kind == "rest":                                      # quase nada: o ar do salão, a cinza no chão, um pano leve
        d.put(0, m.shape(steady("vento_0066", 4.9), [(0, 0), (0.8, 0.8), (3.2, 0.7), (4.8, 0)]), 0, (150, 900), 0.4)
        for i, t in enumerate((0.7, 1.5, 2.1, 2.9, 3.6)):
            d.put(t, m.decay(take(("papel_0010", "papel_0012", "papel_0010", "papel_0012", "papel_0010")[i]), 0.25), -12 - i, (1500, 7000), 0.4)
        for i, t in enumerate((0.9, 1.9, 2.8)):
            d.put(t, m.decay(take("objeto_0033"), 0.25), -11 - i, (250, 2200), 0.4)
        return d.mix(2.0, 0.6, 120, soften=2)
    if kind == "pull":
        up = [(0, 0.3), (0.12, 0.8), (0.3, 0.35), (1.0, 0.75), (1.27, 1.0), (1.3, 0)]
        d.put(0, m.decay(take("sopro_0038"), 0.3), -3, (250, 3000), 0.15)                                      # o gancho pega
        d.put(0, m.decay(take("vidro_0016"), 0.3), -11, (2000, 9000), 0.2)
        d.put(0, m.shape(seg("rangido_0048", 1.1, 1.32), up), -4, (150, 2500), 0.1)
        d.put(0, m.shape(steady("vento_0075", 1.32), up), -5, (180, 1500))
        for i, (t, snap) in enumerate(((0.80, "sopro_0147"), (1.0, "sopro_0076"), (1.15, "sopro_0039"))):       # os três puxões, subindo
            d.put(t, m.decay(take(snap), 0.16), -2 + i, (200, 3500), 0.12)
            d.put(t, m.decay(take("rasgo_0016"), 0.16), -7 + i, (900, 6000), 0.12)
            d.put(t, m.decay(take("objeto_0034"), 0.16), -5 + i, (150, 1600))
        return d.mix(0.35, 0.5, 100, glue=1.8, soften=3)
    #  torn: o risco sobe e fecha no alto; depois só o que cai
    d.put(0, m.punch(m.decay(take("rasgo_0021"), 0.4), 3), 0, (250, 5000), 0.15)
    d.put(0, peaked(take("sopro_0036"), 0.2, 0.55), -1, (200, 2800), 0.2)
    d.put(0, peaked(take("vento_0002"), 0.24, 0.5), -8, (2500, 8000), 0.2)
    d.put(0.28, m.punch(m.decay(take("estilhaco_0038"), 0.5), 2), -2, (900, 9000), 0.3)
    d.put(0.28, m.decay(take("pancada_0014"), 0.35), -3, (60, 450), 0.2)
    d.put(0.3, m.shape(steady("vento_0075", 1.5), [(0, 1), (0.3, 0.6), (1.4, 0)]), -6, (150, 1200), 0.4)
    for i, t in enumerate((0.55, 0.74, 0.88, 1.1, 1.32)):                                                       # os cacos no chão
        d.put(t, m.decay(take(("vidro_0019", "vidro_0021", "vidro_0018")[i % 3]), 0.3), -13 - i, (2500, 9000), 0.35)
    return d.mix(1.4, 0.7, 55, glue=2.8, soften=3)
