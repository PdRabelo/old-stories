"""Receitas `ley` (Linha de Ley) e `swarm` (Enxame Rúnico), terceira versão: gravações em camadas (`material.py`), sem ruído sintético.

1ª: "som de porrada" (59% abaixo de 300 Hz). 2ª, ruído filtrado agudo: a linha "melhorou muito, mas estourado e de baixa qualidade", o enxame
"nota zero". O ruído enchia 2 a 6 kHz, a faixa áspera, e as setas eram o mesmo chiado repetido oito vezes.

Papéis das camadas do corte: **fio** (espada gravada, 6 kHz para cima), **ar** (vara cortando o ar, 200 a 1500 Hz), **canto** (a lâmina soando pelo
corpo de um vibrafone tocado com arco), **nota** (sino de mão, longe) e **cauda** (sala). O acorde é aberto, ré, lá, mi: nem feliz nem triste.

Estilos: `fio` (a lâmina na frente) e `canto` (a magia na frente)."""
from __future__ import annotations

import numpy as np

from . import material as m
from .dsp import SR
from .recipes import recipe

D, A, D2, E2, A2 = 587.3, 880.0, 1174.7, 1318.5, 1760.0
BLADES = ("lamina_08", "lamina_06", "lamina_05")          # as de ataque imediato
NOTES = ((D2, "sino_mao_D5"), (E2, "sino_mao_E5"), (A, "sino_mao_A4"), (1046.5, "sino_mao_C5"), (A2, "sino_mao_Gs5"))

SHARDS = ("vidro_0014", "vidro_0018", "vidro_0016", "vidro_0021", "vidro_0013")


def _variant(ctx):
    return ctx.seed % 1000


def _near(ctx, spread=0.03):
    return float(ctx.rng.uniform(1 - spread, 1 + spread))


def _blade(ctx, i, ratio, seconds):
    return m.decay(m.vari(m.clip(BLADES[i % 3]), ratio * _near(ctx)), seconds)


def _air(ctx, k, ratio, seconds=None):
    x = m.vari(m.clip(f"ar_{k:02d}"), ratio * _near(ctx, 0.05))
    if seconds:
        x = m.stretch(x, seconds * SR / len(x), ctx.rng, 0.05)
    n = min(len(x), int(0.012 * SR))
    x[:n] *= np.linspace(0, 1, n) ** 2                     # 12 ms para nascer: ar com ataque seco vira tapa
    return x


@recipe("ley", {"mark": ("impact", 1.3, False), "draw": ("impact", 0.9, False), "cut": ("impact", 2.0, False),
                "echo": ("impact", 1.5, False), "hit": ("impact", 0.6, False)}, style="fio")
def ley(ctx, kind="cut", style="fio"):
    v, d, song = _variant(ctx), m.Desk(ctx), style == "canto"
    if kind == "mark":                                     # a runa acende: um arco encosta na corda, e um sino longe
        d.put(0, m.shape(m.note("vibra_arco_A4", A), [(0, 0), (0.05, 1), (0.16, 0.6), (0.6, 0)]), 0, (300, 7000), 0.5)
        d.put(0.015, m.decay(m.note("sino_mao_E5", E2), 0.9), -5, (300, 8000), 0.5)
        d.put(0, _air(ctx, 12, 1.0), -9, (300, 4000), 0.2)
        return d.mix(1.0, 0.9, 160)
    if kind == "draw":                                     # a ponta risca: prato com arco e as cordas crescendo; cala de uma vez
        up = [(0, 0), (0.06, 0.22), (0.45, 0.5), (0.8, 1.0), (0.83, 0)]
        d.put(0, m.shape(m.note("vibra_arco_D4", D, 0.2), up), 0, (200, 5000))
        d.put(0, m.shape(m.note("vibra_arco_A4", A, 0.3), [(0, 0), (0.3, 0.1), (0.8, 1), (0.83, 0)]), -3, (300, 6000))
        d.put(0, m.shape(m.clip("prato_arco_20", 0.4 + 0.5 * v), up), -5, (900, 9000))
        d.put(0.42, m.shape(m.reverse(m.clip("lamina_08", 0, 0.41)), [(0, 0.1), (0.39, 1), (0.41, 0)]), -6, (4000, 12000))
        return d.mix(low=150, soften=3)
    if kind == "hit":                                      # o fio passa pelo corpo: seco e curto, por baixo do corte
        d.put(0, m.punch(_blade(ctx, v, 0.92, 0.22), -9), 0, (3500, 12000), 0.1)
        d.put(0, _air(ctx, (12, 10, 11, 13)[v % 4], 1.0, 0.09), -3, (300, 3000))
        d.put(0.002, m.decay(m.note("sino_mao_D5", D2), 0.16), -9, (500, 6000), 0.2)
        return d.mix(0.5, 0.8, 160, soften=2)
    big = kind == "cut"
    k = 1.0 if big else 1.18
    #  fio: o golpe, e um segundo fio logo atrás (a lâmina entra e sai)
    d.put(0, m.punch(_blade(ctx, v, 0.84 * k, 0.75 if big else 0.45), 5), 1 if song else 4, (3000, 13000), 0.25)
    if big:
        d.put(0.055, _blade(ctx, v + 1, 0.95, 0.5), -2, (4500, 13000), 0.3)
    #  ar: o corpo do corte. O fundo entra 15 ms depois e não tem ataque
    d.put(0, _air(ctx, (12, 10, 11)[v % 3], 0.95 * k, 0.19), -1, (300, 3000), 0.1)
    if big:
        d.put(0.012, _air(ctx, 9, 0.8, 0.34), -8, (160, 900), 0.15)
    #  canto: a mesma lâmina soando pelo vibrafone com arco
    edge = m.clip(BLADES[v % 3], 0, 0.12)
    voice = m.imprint(edge, m.note("vibra_arco_A4", A) if big else m.note("vibra_arco_E5", E2), 1.3)
    d.put(0.004, m.decay(voice, 1.5 if big else 0.9), 0 if song else -4, (350, 7000), 0.45)
    if big:
        d.put(0.004, m.decay(m.imprint(edge, m.note("vibra_arco_D4", D), 1.4), 1.6), -5 if song else -8, (250, 5000), 0.45)
    #  nota: longe, quase só na cauda
    d.put(0.012, m.decay(m.note("sino_mao_D5", D2) if big else m.note("sino_mao_E5", E2), 1.4), -7 if song else -11, (400, 8000), 0.8)
    #  poeira de metal que assenta
    d.put(0.05, m.decay(m.clip("prato_raspa", 0.05 + 0.1 * v), 0.8, 0.05), -15, (3500, 11000), 0.4)
    return d.mix(1.5 if big else 1.0, 0.9, 95 if big else 150, glue=0.8, soften=3)


HARP = ((D2, "harpa_0019"), (A, "harpa_0007"), (E2, "salterio_0019"), (D, "harpa_0020"), (A2, "harpa_0036"))
GLASS = ((D, "taca_0001"), (A, "taca_0003"), (D2, "taca_0004"))
ARROWS = (0, 3, 5, 1, 6)                                   # quais das flechas de `sopro_0100`


def _soft_start(x, seconds=0.012):
    n = min(len(x), int(seconds * SR))
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n) ** 2
    return x


def _calm(x, ceiling=2.2):
    """Segura as pontas de uma gravação de bater de asa (estalo de pena): nada passa de `ceiling` vezes o volume em volta."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(1323) / 1323, "same")) * ceiling + 1e-6
    return e * np.tanh(x / e)


def _swarm_library(ctx, d, v, kind, style):
    """Dois candidatos feitos da biblioteca grande (2026-12-25), para comparar com o `canto`; o acerto é o mesmo.
    `flecha`: o objeto na frente (asas que se abrem, flechas de verdade passando). `cristal`: a magia na frente (taça esfregada, harpa)."""
    if style == "flecha":
        if kind == "fan":
            wings = (("fera_0105", 1.1, 0.0, 0.5), ("fera_0104", 1.15, 0.13, 0.4), ("fera_0080", 0.95, 0.27, 0.24))
            for i, (name, k, at, sec) in enumerate(wings):
                d.put(at, _calm(_soft_start(m.vari(m.clip(name, 0, sec), k * _near(ctx)))), -1 - i, (260, 8000), 0.2)
            for i, k in enumerate(ARROWS):
                d.put(0.06 + 0.07 * i, _soft_start(m.vari(m.pick(ctx, m.hits("sopro_0100", 0.15, 0.25), k), 0.8 + 0.08 * i)), -7 + i, (300, 6000), 0.25)
            for f, n in GLASS[:2]:
                d.put(0.1, m.shape(m.note(n, f), [(0, 0), (0.2, 1), (0.8, 0)]), -9, (300, 6000), 0.5)
            return d.mix(0.9, 0.8, 170, soften=2)
        x = m.hits("sopro_0100", 0.15, 0.25)
        d.put(0, _soft_start(m.vari(x[ARROWS[v % 5] % len(x)], (1.0, 1.1, 0.94, 1.06, 1.0)[v % 5] * _near(ctx))), 0, (260, 7000), 0.15)
        d.put(0.005, m.shape(m.vari(m.clip("sopro_0159", 0.04), (0.75, 0.82, 0.7, 0.88, 0.78)[v % 5]), [(0, 0), (0.05, 1), (0.2, 0)]), -8, (4500, 12000), 0.15)
        d.put(0.0, _soft_start(m.vari(m.clip(("sopro_0105", "sopro_0104", "sopro_0073", "sopro_0107", "sopro_0138")[v % 5]), 0.85)), -5, (240, 3500), 0.1)
        return d.mix(0.6, 0.7, 200, soften=2)
    if kind == "fan":
        for i, (f, n) in enumerate(GLASS):
            d.put(0.04 * i, m.shape(m.note(n, f), [(0, 0), (0.18, 1), (0.45, 0.6), (1.0, 0)]), -1 - 2 * i, (250, 7000), 0.5)
        for i, j in enumerate((3, 1, 0, 2, 4)):            # uma nota por runa, subindo
            f, n = HARP[j]
            d.put(0.075 * i, m.decay(_soft_start(m.note(n, f), 0.006), 0.8), -5 - 0.5 * i, (300, 9000), 0.5)
        d.put(0, _air(ctx, 9, 1.0, 0.4), -10, (250, 4000), 0.2)
        return d.mix(1.2, 0.9, 170, soften=1)
    f, n = HARP[v % 5]
    d.put(0, _soft_start(m.vari(m.clip(("sopro_0083", "sopro_0120", "sopro_0088", "sopro_0144", "sopro_0107")[v % 5], 0, 0.3), 1.15 * _near(ctx))),
          -2, (300, 6000), 0.15)
    d.put(0.006, m.decay(_soft_start(m.note(n, f), 0.006), 0.4), -1, (400, 9000), 0.45)
    gf, gn = GLASS[v % 3]
    d.put(0, m.shape(m.note(gn, gf, 0.08), [(0, 0), (0.04, 1), (0.3, 0)]), -8, (400, 6000), 0.5)
    return d.mix(0.8, 0.8, 200, soften=1)


@recipe("swarm", {"fan": ("impact", 1.3, False), "dart": ("impact", 0.6, False), "hit": ("impact", 1.0, False)}, style="canto", hit="corte")
def swarm(ctx, kind="dart", style="canto", hit="corte"):
    """Oito setas em menos de um segundo: cada uma curta, macia e **diferente** (nota, ar e lâmina rodam com a variante), senão vira chiado."""
    v, d, song = _variant(ctx), m.Desk(ctx), style == "canto"
    hz, name = NOTES[v % len(NOTES)]
    bell = lambda sec: m.decay(m.note(name, hz) if name != "sino_mao_Gs5" else m.note(name, A2), sec)      # noqa: E731
    if style in ("flecha", "cristal") and kind != "hit":
        return _swarm_library(ctx, d, v, kind, style)
    if kind == "fan":                                      # o leque se abre: páginas de ar subindo e o acorde que acende por baixo
        for i, (f, n) in enumerate(((D, "vibra_arco_D4"), (A, "vibra_arco_A4"), (E2, "vibra_arco_E5"))):
            d.put(0.05 * i, m.shape(m.note(n, f, 0.2), [(0, 0), (0.14, 1), (0.3, 0.55), (0.8, 0)]), -2 * i, (250, 6000), 0.4)
        for i, k in enumerate((9, 12, 10, 11, 13)):
            d.put(0.055 * i, _air(ctx, k, 0.95 + 0.06 * i), -6 + 0.6 * i, (250, 5000), 0.15)
            if not song:
                d.put(0.055 * i, m.shape(m.vari(m.clip(BLADES[i % 3]), 0.9 + 0.04 * i), [(0, 1), (0.03, 0.5), (0.12, 0)]), -11, (5000, 12000), 0.2)
        return d.mix(0.9, 0.8, 170, soften=2)
    if kind == "dart":                                     # sai: o sopro de uma pena que corta, sem estalo
        d.put(0, _air(ctx, (12, 10, 13, 11, 4)[v % 5], (1.0, 0.95, 0.9, 1.0, 1.5)[v % 5], 0.15), 0, (260, 4000), 0.12)
        d.put(0.01, m.shape(m.vari(m.clip(("lamina_02", "lamina_04", "lamina_07")[v % 3], 0.06), 0.8 * _near(ctx)),
                            [(0, 0), (0.05, 1), (0.16, 0)]), -6 if song else -1, (4000, 11000), 0.1)
        if song:
            d.put(0.0, m.shape(bell(0.45), [(0, 0.4), (0.03, 1), (0.4, 0)]), -8, (400, 6000), 0.5)
        return d.mix(0.6, 0.7, 200, soften=2)
    #  acerto. O primeiro (sino de mão com um clique na frente) foi "ruim": oito vezes seguidas virava campainha. Nenhum tem sino.
    turn = v % 5
    soft = lambda x, db=-9: m.punch(x, db)                                                                # noqa: E731
    if hit == "corte":                                     # o corte da Linha de Ley em miniatura: fio, ar, e a lâmina cantando grave
        root, body = ((D, "vibra_arco_D4"), (A, "vibra_arco_A4"))[turn % 2]
        d.put(0, m.decay(soft(m.vari(m.clip(BLADES[turn % 3]), (0.86, 0.9, 0.82, 0.94, 0.88)[turn])), 0.3), 1, (3000, 11500), 0.2)
        d.put(0, _air(ctx, (12, 10, 11, 13, 9)[turn], (0.9, 0.85, 0.85, 0.8, 1.2)[turn], 0.11), 0, (240, 2600), 0.1)
        d.put(0.003, m.decay(m.imprint(m.clip(BLADES[turn % 3], 0, 0.06), m.note(body, root), 0.7), 0.45), -5, (300, 4500), 0.35)
        return d.mix(0.7, 0.7, 150, glue=0.6, soften=3)
    if hit in ("talho", "runa"):                           # a segunda leva: tudo o que o corte da linha tem, no tamanho de uma seta
        (f1, n1), (f2, n2) = (((A, "vibra_arco_A4"), (D, "vibra_arco_D4")), ((D2, "vibra_arco_E5"), (D, "vibra_arco_D4")),
                              ((E2, "vibra_arco_E5"), (A, "vibra_arco_A4")), ((A, "vibra_arco_A4"), (E2 / 2, "vibra_arco_D4")),
                              ((D2, "vibra_arco_E5"), (A, "vibra_arco_A4")))[turn]                         # o mesmo acorde da linha, em outra posição
        edge = m.clip(BLADES[turn % 3], 0, 0.1)
        #  fio: entra e sai (dois gumes, 26 a 40 ms)
        d.put(0, m.punch(_blade(ctx, turn, (0.86, 0.9, 0.82, 0.94, 0.88)[turn], 0.42), 3), 2, (2600, 13000), 0.25)
        d.put((0.03, 0.026, 0.036, 0.028, 0.04)[turn], _blade(ctx, turn + 1, (1.0, 0.94, 0.97, 0.9, 1.04)[turn], 0.3), -5, (4500, 13000), 0.3)
        #  corpo: o ar partido, em cima e embaixo; o de baixo não tem ataque, para não virar baque
        d.put(0, _air(ctx, (12, 10, 11, 13, 12)[turn], (0.92, 0.88, 0.86, 0.82, 0.84)[turn], 0.14), 0, (260, 3000), 0.12)
        d.put(0.01, _air(ctx, 9, (0.8, 0.86, 0.76, 0.9, 0.82)[turn], 0.2), -7, (170, 900), 0.12)
        #  canto: a lâmina soando pelas cordas, duas notas abertas
        d.put(0.004, m.decay(m.imprint(edge, m.note(n1, f1), 0.9), 0.75), -2, (350, 7000), 0.45)
        d.put(0.004, m.decay(m.imprint(edge, m.note(n2, f2), 1.0), 0.8), -5, (250, 5000), 0.45)
        d.put(0.04, m.decay(m.clip("prato_raspa", 0.05 + 0.08 * turn), 0.4, 0.04), -14, (3500, 11000), 0.4)
        if hit == "runa":                                  # e a runa se parte: lascas de cristal logo depois do fio
            shard = m.pick(ctx, SHARDS)
            d.put(0.018, m.decay(m.vari(m.clip(shard, 0, 0.5), 0.92), 0.38, 0.004), 0, (3000, 11500), 0.4)
        return d.mix(1.1, 0.9, 110, glue=0.8, soften=3)
    if hit == "cravada":                                   # a ponta crava e para: metal abafado, com peso no médio e quase sem cauda
        d.put(0, m.decay(soft(m.vari(m.clip(("choque_01", "choque_08", "choque_10", "choque_04")[turn % 4]), 0.72 + 0.03 * turn), -6), 0.13),
              0, (900, 7500), 0.1)
        d.put(0, m.decay(m.vari(m.clip("prato_toque"), 0.6 + 0.04 * turn), 0.12), -2, (260, 2200))
        d.put(0.002, _air(ctx, (12, 10, 11, 13, 12)[turn], (0.8, 0.8, 0.8, 0.8, 0.9)[turn], 0.07), 0, (220, 1500))
        return d.mix(0.4, 0.6, 140, glue=0.8, soften=3)
    #  estouro: a runa se desfaz num sopro, com pó de metal
    d.put(0, _air(ctx, (12, 10, 11, 13, 9)[turn], (0.8, 0.8, 0.75, 0.75, 1.3)[turn], 0.2), 0, (260, 3000), 0.3)
    d.put(0.004, m.decay(soft(m.clip("prato_raspa", 0.06 + 0.07 * turn)), 0.28, 0.008), -1, (2500, 9500), 0.3)
    d.put(0, m.shape(m.note("vibra_arco_D4" if turn % 2 else "vibra_arco_A4", D if turn % 2 else A, 0.3), [(0, 0), (0.02, 1), (0.3, 0)]),
          -9, (300, 4000), 0.4)
    return d.mix(0.8, 0.7, 150, soften=3)
