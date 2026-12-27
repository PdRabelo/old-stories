"""Receita `champion_rift`: o talho que fica aberto no ar (linha, cruz e cicatriz do Eco).

Identidade: **pano que rasga** com uma lâmina passando no meio. O ar é a matéria: rasga de uma vez, puxa o fôlego da sala e fecha. O vidro só entra
quando o talho estilhaça. Nenhum tijolo e nenhuma explosão: quando havia pedra no corte o juiz ouvia Bang (parecer de 2026-12-25)."""
from __future__ import annotations

import numpy as np

from .. import material as m
from ..dsp import SR
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, steady, take

RIP = ("rasgo_0057", "rasgo_0055", "rasgo_0057")       # escolhidos na receita inteira, pano por pano: os outros cinco viravam estampido
GLASS = ("vidro_0014", "vidro_0015", "vidro_0016")


def _rip(v, seconds, deep=0):
    """O trecho em que o pano rasga mais depressa, inteiro: é o rasgo corrido que o ouvido reconhece, não o primeiro estalo."""
    x = m.clip(RIP[v % 3])
    if deep:
        x = m.vari(x, 2 ** (-deep / 12))
    n, k = int(seconds * SR), int(0.01 * SR)
    c = np.concatenate([[0.0], np.cumsum(np.abs(x))])
    x = x[int(np.argmax(c[n:] - c[:-n])) if len(x) > n else 0:][:n].copy()
    x[:k] *= np.linspace(0, 1, k)
    return m.fade(x, 0.05)


def _tear(d, at, v, db, size=1.0):
    """O ar se rasgando. Medido camada por camada (2026-12-26): o rasgo que **cresce** junto de um sopro lê como pano; o que já nasce cheio vira
    estampido, e o mesmo pano uma oitava abaixo vira metralhadora. Por isso o fio e o sopro (a mesma família do corte do Iai) marcam o instante, e o
    pano corre atrás deles."""
    run = [(0, 0.3), (0.10, 0.7), (0.26, 1.0), (0.46 * size, 0.7), (0.66 * size, 0)]
    hold = [(0, 0.9), (0.05, 1), (0.28 * size, 0.85), (0.62 * size, 0)]
    #  corpo sustentado por ~0,3 s e quase toda a energia abaixo de 2 kHz: o que os cortes aprovados (mergulho, Iai) têm em comum
    d.put(at, m.decay(m.onset(m.clip(("espada_0023", "espada_0021", "espada_0022")[v % 3]), gate=0.5), 0.16), db - 7, (2000, 9000), 0.12)
    d.put(at, m.shape(steady("vento_0075", 0.7 * size), hold), db, (220, 1700), 0.25)
    d.put(at, m.decay(take("sopro_0163"), 0.5), db + 1, (120, 1500), 0.2)
    d.put(at, peaked(take("sopro_0052"), (0.10, 0.12, 0.08)[v % 3], 0.5), db - 2, (200, 3000), 0.2)
    d.put(at + 0.01, m.shape(_rip(v, 0.7 * size, (0, 0, -2)[v % 3]), run), db - 2, (350, 4200), 0.25)
    d.put(at + 0.035, m.decay(take("espada_0020"), 0.7), db - 14, (3000, 8000), 0.35)


@recipe("champion_rift", {"lock": ("impact", 0.35, False), "open": ("impact", 1.1, False), "cross": ("impact", 1.5, False),
                          "pulse": ("impact", 0.6, False), "shatter": ("impact", 1.0, False)})
def champion_rift(ctx, kind="open"):
    """O talho no ar: `lock` risca o chão e para seco em 0,2; `open`, `cross`, `pulse` e `shatter` batem em 0."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "lock":                                      # a ponta do aço corre no piso e para
        run = [(0, 0.3), (0.05, 0.8), (0.17, 1.0), (0.205, 0)]
        d.put(0, m.shape(seg("talher_0093", (0.10, 0.15, 0.05)[v % 3], 0.24), run), -4, (900, 7000), 0.12)
        d.put(0, m.shape(seg("ferramenta_0058", 0.2 + 0.12 * v, 0.24), run), 0, (300, 4500))
        return d.mix(0.25, 0.5, 200, soften=3)
    if kind == "open":
        _tear(d, 0, v, 0)
        d.put(0.02, m.shape(steady("trovao_0002", 0.8), [(0, 0), (0.15, 1), (0.3, 0.5), (0.75, 0)]), -8, (40, 200))      # só a pressão no peito, sem ataque
        d.put(0.02, m.shape(steady("vento_0075", 1.0), [(0, 0.1), (0.25, 1), (0.45, 0.5), (0.95, 0)]), -9, (200, 1800), 0.3)
        d.put(0.10, m.shape(rev(take(GLASS[v % 3])), [(0, 0.2), (0.3, 1), (0.42, 0)]), -17, (3000, 9000), 0.4)
        return d.mix(1.1, 0.7, 60, glue=3.6, soften=3)
    if kind == "cross":                                     # dois rasgos que se atravessam, e a sala cede
        _tear(d, 0, v, 0, 1.35)
        d.put(0.12, m.shape(_rip(v + 1, 0.85), [(0, 0), (0.2, 0.8), (0.4, 1), (0.6, 0.6), (0.85, 0)]), -3, (300, 4200), 0.3)      # o segundo pano, sem ataque próprio
        d.put(0.02, m.shape(steady("trovao_0002", 1.2), [(0, 0), (0.2, 1), (0.5, 0.5), (1.15, 0)]), -10, (40, 220))
        d.put(0.09, m.decay(m.onset(take(GLASS[(v + 1) % 3])), 0.5), -18, (2500, 9000), 0.5)
        d.put(0.05, m.shape(steady("vento_0075", 1.4), [(0, 0.1), (0.25, 1), (0.6, 0.5), (1.35, 0)]), -7, (150, 1700), 0.35)
        d.put(0.25, m.shape(rev(_rip(v + 2, 0.7)), [(0, 0.1), (0.45, 0.9), (0.62, 0)]), -11, (400, 5000), 0.4)      # as beiras fecham
        return d.mix(1.5, 0.7, 50, glue=3.6, soften=3)
    if kind == "pulse":                                     # o talho respira: puxa, incha, solta
        d.put(0, rising(rev(_rip(v, 0.35)), 0.2, 1.6, 0.03), -4, (500, 5000), 0.3)
        d.put(0, m.shape(seg("sussurro_0001", 1.0 + 0.4 * v, 0.55, 0.1), [(0, 0.1), (0.18, 1), (0.5, 0)]), -3, (400, 4000), 0.35)
        d.put(0.17, m.decay(m.vari(take("pancada_0014"), 0.8), 0.3), 0, (50, 260))
        d.put(0.17, m.decay(take(("vidro_0045", "vidro_0051", "vidro_0044")[v % 3]), 0.35), -16, (2500, 8000), 0.5)
        return d.mix(0.9, 0.7, 50, soften=3)
    #  shatter: o talho estoura para fora. É ar solto de uma vez e pano que arrebenta; o vidro é só um brilho por cima. Vidro ou caco na frente soa a
    #  bloco quebrando (o juiz lia Breaking 0,58; queixa de 2026-12-27)
    d.put(0, m.punch(m.decay(take(("explosao_0145", "explosao_0083", "explosao_0141")[v % 3], 0, 1.0), 0.28), 3), -1, (60, 1100))
    d.put(0, m.decay(take("sopro_0163"), 0.4), 2, (180, 3000), 0.2)
    d.put(0, peaked(take("sopro_0070"), 0.04, 0.4), 0, (250, 5000), 0.2)
    d.put(0.01, m.shape(_rip(v, 0.5), [(0, 0.5), (0.08, 1), (0.25, 0.6), (0.48, 0)]), -3, (350, 5000), 0.25)
    d.put(0.02, m.decay(m.vari(take(("vidro_0045", "vidro_0051", "vidro_0044")[v % 3]), 0.8), 0.8), -15, (2500, 8000), 0.6)
    return d.mix(0.9, 0.8, 60, glue=1.8, soften=4)
