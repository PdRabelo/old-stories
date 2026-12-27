"""Receita `champion_quake`: o chão do Campeão. O pouso (`champion_crash`) e a fenda (`champion_fissure`, e o aviso dela).

Pouso: um homem de armadura caindo com o joelho e a espada no piso de pedra: a pedra parte, a cota bate, e só depois a poeira e os pedaços assentam.

Fenda: não é pedra quebrando, é o **chão sendo empurrado por baixo**. Ele geme (atrito gravado, tocado devagar), ronca (terremoto) e a laje
arrasta enquanto a rachadura corre. Pedra solta batendo (`pedra_*`, `racha_*`) está proibida aqui: toda gravação dessas soa a bloco do jogo
quebrando, e foi a queixa do usuário em 2026-12-27."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import rev, rising, seg, steady, take


@recipe("champion_quake", {"crash": ("impact", 1.6, False), "fissure": ("impact", 1.7, False), "fissure_warn": ("impact", 0.66, False)})
def champion_quake(ctx, kind="crash"):
    """O pouso e a fenda, cheios em 0; o aviso da fenda cresce e corta."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "fissure":
        groan = m.vari(take(("madeira_0141", "madeira_0135", "madeira_0141")[v % 3]), (0.60, 0.50, 0.52)[v % 3])
        drag = m.vari(m.clip("madeira_0135", 0.15 + 0.45 * (v % 3), 1.2), (0.62, 0.68, 0.56)[v % 3])
        d.put(0, m.punch(m.decay(take(("explosao_0145", "explosao_0083", "explosao_0141")[v % 3], 0, 1.2), 0.5), 4), 0, (40, 700))         # o empurrão que abre
        d.put(0, m.decay(take("pancada_0173"), 0.3), -4, (60, 1200))
        d.put(0, m.shape(m.clip("ambiente_0041", 1.0 + 1.5 * (v % 3), 1.8), [(0, 1), (0.5, 0.8), (1.6, 0)]), 0, (32, 160))                 # o ronco embaixo
        d.put(0.02, m.shape(m.crunch(groan, 2.5, 3000), [(0, 0.5), (0.12, 1), (0.7, 0.7), (1.6, 0)]), 1, (90, 2200), 0.15)                 # o chão geme
        d.put(0.04, m.shape(m.crunch(drag, 2.0, 5000), [(0, 0.4), (0.2, 1), (0.8, 0.6), (1.5, 0)]), -2, (160, 4500), 0.15)                 # e a laje arrasta, correndo
        d.put(0, m.shape(m.vari(m.clip("rasgo_0039", 0, 0.9), 0.6), [(0, 1), (0.3, 0.5), (1.1, 0)]), -6, (300, 5000), 0.15)
        return d.mix(1.2, 0.5, 32, glue=2.6, soften=2)
    if kind == "fissure_warn":                                                 # treme e sobe por baixo dos pés; corta seco e o estouro tem o espaço dele
        T = 0.66
        d.put(0, rising(m.clip("ambiente_0041", 2.0 + 1.2 * (v % 3), T), T, 1.3), 0, (35, 220))
        d.put(0, rising(m.crunch(m.vari(m.clip("madeira_0135", 0.2 + 0.5 * (v % 3), 1.0), 0.6), 2.5, 4000), T, 1.5), 0, (120, 3500), 0.05)
        d.put(0, rising(rev(m.vari(take("madeira_0141"), 0.7), T), T, 2.0), -3, (100, 2500), 0.05)
        return d.mix(0.66, 0.5, 34, glue=2.0, soften=2)
    d.put(0, m.decay(take("pancada_0014"), 0.5), 0, (45, 380))
    d.put(0, m.punch(m.decay(take(("pedra_0012", "pedra_0009", "pedra_0013")[v % 3]), 0.45), 3), 0, (250, 5500), 0.2)         # a laje parte
    d.put(0, m.decay(m.vari(take(("pedra_0004", "pedra_0016", "pedra_0004")[v % 3]), 0.75), 0.5), -2, (90, 1500), 0.15)
    d.put(0.008, m.decay(take(("metal_0093", "metal_0094", "metal_0092")[v % 3]), 0.4), -7, (500, 5000), 0.15)                 # a armadura
    d.put(0.004, m.decay(m.onset(take(("espada_0012", "espada_0009", "espada_0007")[v % 3])), 0.35), -12, (2500, 8500), 0.3)   # a ponta da espada crava
    d.put(0.02, m.shape(seg("racha_0032", 0.1 + 0.3 * v, 0.9), [(0, 1), (0.25, 0.6), (0.8, 0)]), -4, (150, 2800), 0.2)         # corre para fora
    d.put(0.05, m.shape(steady("vento_0075", 1.4), [(0, 0.3), (0.1, 1), (0.5, 0.45), (1.35, 0)]), -9, (180, 1500), 0.3)        # a poeira
    for i, t in enumerate((0.22, 0.35, 0.47, 0.66)):                                                                          # o que sobe tem de cair
        d.put(t, m.decay(take(("pedra_0017", "pedra_0022", "pedra_0015", "pedra_0020", "pedra_0010")[(v + i) % 5]), 0.3), -9 - 2 * i, (400, 5500), 0.25)
    return d.mix(1.0, 0.7, 45, glue=2.6, soften=3)
