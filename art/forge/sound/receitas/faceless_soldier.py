"""Receita `faceless_soldier`: a matéria do Soldado sem Rosto (`soldier_*`, R8 do Campeão).

Identidade: **malha de elos, placa oca e cinza seca**. Ele não tem boca, então nada aqui respira, geme ou sussurra; quem fala é a armadura
vazia. A malha (os elos) está em tudo o que ele faz; a placa soa oca (não há ninguém dentro); a cinza é o fim de toda frase. O aço dele é
gasto e grave, longe do fio limpo do Campeão e do pano da sombra."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, seg, steady, take

_K = {"rise": 2.3, "lock": 0.6, "draw": 0.7, "swing": 0.45, "chop": 0.95, "reap": 0.6, "hit": 0.6, "hurt": 0.55, "step": 0.35, "collapse": 2.3}
MAIL = ("metal_0093", "metal_0094")                                  # malha de elos
PLATE = ("metal_0022", "metal_0024", "metal_0026", "metal_0027", "metal_0023")     # chapa fina
ROCK = ("pedra_0012", "pedra_0013", "pedra_0009")
CLOTH = ("objeto_0034", "objeto_0033")
ASH = ("despejo_0048", "gota_0041")                                  # papel fino no balde: cinza que escorre


def _mail(d, t, v, db, seconds=0.3, send=0.08):
    """Os elos: um sacudir curto (duas gravações, tom por variante)."""
    d.put(t, m.decay(m.vari(take(MAIL[v % 2]), 0.86 + 0.07 * (v % 4)), seconds), db, (350, 7000), send)


def _plate(d, t, v, db, seconds=0.25, send=0.12, low=180):
    """A chapa oca."""
    d.put(t, m.decay(m.vari(take(PLATE[v % 5]), 0.72 + 0.06 * (v % 3)), seconds), db, (low, 4200), send)


def _ash(d, t, v, db, points, send=0.05, band=(700, 6500)):
    d.put(t, m.shape(seg(ASH[v % 2], 0.2 + 0.27 * (v % 5), max(p[0] for p in points) + 0.02), points), db, band, send)


@recipe("faceless_soldier", {k: ("impact", s, False) for k, s in _K.items()})
def faceless_soldier(ctx, kind="chop"):
    """O soldado: `rise` bate a palma em 0,59 e o joelho em 1,10; `collapse` cai em 1,05; `swing` tem o pico em 0,10; o resto bate em 0."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "rise":
        d.put(0.0, m.decay(take(("racha_0018", "racha_0067", "racha_0007")[v % 3]), 0.25), -7, (150, 3000), 0.15)     # o chão cede
        d.put(0.0, m.shape(seg("esmaga_0083", 0.3 + 0.4 * v, 1.2), [(0, 0.5), (0.1, 1), (0.35, 0.4), (0.55, 0.3), (0.62, 1), (0.8, 0.4), (0.88, 0.9), (1.1, 0)]), -2, (120, 3000), 0.1)
        _ash(d, 0.05, v, -9, [(0, 0.2), (0.3, 0.9), (0.6, 0.5), (1.0, 0.8), (1.6, 0.3), (1.9, 0)])
        d.put(0.59, m.punch(m.decay(take(ROCK[v % 3]), 0.2), 2), -3, (200, 4500), 0.15)                             # a palma
        _plate(d, 0.60, v, -6)
        _mail(d, 0.62, v, -6)
        _mail(d, 0.86, v + 1, -4)
        _plate(d, 1.10, v + 2, -3, 0.3)                                                                             # o joelho
        d.put(1.10, m.decay(take(ROCK[(v + 1) % 3]), 0.16), -7, (200, 3800), 0.12)
        for i, t in enumerate((1.28, 1.46, 1.63)):                                                                  # em pé, cambaleia
            _mail(d, t, v + i, -6 - 2 * i)
        d.put(1.3, m.shape(seg("rangido_0048", 0.4 + 0.3 * v, 0.5), [(0, 0.3), (0.2, 1), (0.45, 0)]), -9, (180, 2200))
        return d.mix(0.8, 0.5, 90, glue=2.0, soften=3)
    if kind == "lock":                                          # as metades encaixam (0) e a viseira abre (0,10)
        d.put(0, m.punch(m.decay(m.vari(take("metal_0027"), 0.66), 0.22), 2), 0, (150, 3600), 0.2)
        _plate(d, 0.012, v + 1, -5)
        _mail(d, 0.02, v, -7)
        d.put(0.10, m.shape(m.clip("rangido_0062", 0.8 + 0.12 * v, 0.24), [(0, 0.2), (0.1, 1), (0.2, 0)]), -11, (600, 3800), 0.15)
        _plate(d, 0.30, v + 3, -9, 0.15, low=500)
        return d.mix(0.9, 0.5, 110, glue=1.6, soften=3)
    if kind == "draw":                                          # couro que torce, malha que sobe; morre antes do golpe
        d.put(0, m.shape(seg("rangido_0048", 0.2 + 0.45 * v, 0.6), [(0, 0.4), (0.2, 1), (0.42, 0.6), (0.55, 0)]), 0, (180, 2600), 0.08)
        _mail(d, 0.02, v, -3)
        _mail(d, 0.24, v + 1, -5, 0.25)
        d.put(0.12, m.shape(m.vari(m.clip(("talher_0093", "talher_0094", "talher_0091")[v % 3], 0.0, 0.5), 0.6), [(0, 0.1), (0.25, 0.8), (0.45, 0)]), -12, (700, 4500), 0.15)
        d.put(0.05, m.decay(take(CLOTH[v % 2]), 0.25), -8, (150, 1500))
        return d.mix(0.4, 0.5, 140, soften=3)
    if kind == "swing":                                         # haste longa e cabeça pesada: ar grosso, com a malha atrás
        d.put(0, peaked(m.vari(take(("sopro_0023", "sopro_0031", "sopro_0029")[v % 3]), 0.78 + 0.05 * (v % 2)), 0.10, 0.42), 0, (120, 2600), 0.08)
        d.put(0, peaked(take(("sopro_0038", "sopro_0039", "sopro_0101")[v % 3]), 0.10, 0.36), -5, (350, 4500), 0.08)
        _mail(d, 0.03, v, -8, 0.2)
        return d.mix(0.4, 0.5, 100, glue=1.4, soften=3)
    if kind == "chop":                                          # ferro velho na pedra: parte, e a lâmina treme
        d.put(0, m.punch(m.decay(take(ROCK[v % 3]), 0.32), 3), 0, (200, 5000), 0.15)
        d.put(0, m.decay(take(("pancada_0014", "pancada_0006")[v % 2]), 0.24), -3, (70, 520))
        d.put(0, m.punch(m.decay(m.vari(take(PLATE[(v + 2) % 5]), 0.6), 0.35), 2), -3, (250, 4200), 0.2)
        d.put(0.004, m.decay(m.vari(take(("espada_0021", "espada_0022", "espada_0023")[v % 3]), 0.7), 0.3), -8, (900, 5500), 0.2)
        d.put(0.02, m.shape(seg("racha_0032", 0.2 + 0.31 * v, 0.6), [(0, 1), (0.2, 0.45), (0.5, 0)]), -7, (150, 2600), 0.2)
        _mail(d, 0.05, v, -9)
        for i, t in enumerate((0.2, 0.33)):
            d.put(t, m.decay(take(("pedra_0016", "pedra_0010", "pedra_0022")[(i + v) % 3]), 0.16), -15 - 2 * i, (900, 5500), 0.2)
        return d.mix(0.8, 0.6, 70, glue=2.4, soften=3)
    if kind == "reap":                                          # a cinza do chão varrida de um lado ao outro, rente
        d.put(0, m.shape(seg("esmaga_0078", 0.3 + 0.5 * v, 0.55), [(0, 0.3), (0.12, 1), (0.3, 0.5), (0.5, 0)]), 0, (400, 5000), 0.08)
        _ash(d, 0, v, -2, [(0, 0.4), (0.12, 1), (0.35, 0.4), (0.52, 0)])
        d.put(0, m.shape(seg("ferramenta_0058", 0.2 + 0.3 * v, 0.4), [(0, 0.2), (0.12, 1), (0.32, 0)]), -8, (350, 3200), 0.08)
        return d.mix(0.4, 0.5, 160, soften=3)
    if kind == "hit":                                           # pega no corpo: seco, com o ferro e a cinza
        d.put(0, m.punch(m.decay(take(("pancada_0013", "pancada_0006", "pancada_0015")[v % 3]), 0.18), 2), 0, (100, 1500), 0.08)
        d.put(0, m.decay(take(("racha_0018", "racha_0037", "racha_0007")[v % 3]), 0.10), -5, (400, 4500), 0.08)
        d.put(0, m.decay(m.vari(take(("espada_0022", "espada_0023", "espada_0021")[v % 3]), 0.75), 0.22), -7, (900, 6000), 0.15)
        _plate(d, 0.006, v, -7, 0.2)
        _ash(d, 0.03, v, -9, [(0, 1), (0.12, 0.6), (0.35, 0)])
        return d.mix(0.5, 0.5, 90, glue=2.8, soften=4)
    if kind == "hurt":                                          # a placa vazia afunda
        d.put(0, m.punch(m.decay(m.vari(take(PLATE[v % 5]), 0.62), 0.26), 2), 0, (150, 3800), 0.18)
        d.put(0, m.decay(take(("talher_0006", "talher_0004", "talher_0005")[v % 3]), 0.22), -5, (120, 900), 0.15)
        _mail(d, 0.012, v + 1, -4)
        _ash(d, 0.05, v, -10, [(0, 0.8), (0.12, 0.8), (0.32, 0)])
        return d.mix(0.5, 0.5, 110, glue=1.8, soften=3)
    if kind == "step":                                          # um passo: sola na pedra e o elo que balança
        d.put(0, m.decay(m.pick(ctx, m.hits("passos_0143", 0.2, 0.25)), 0.12), 0, (110, 2600), 0.05)
        _mail(d, 0.03, v, -3, 0.18, 0.05)
        if v % 2:
            _plate(d, 0.05, v, -12, 0.1, 0.05, 400)
        return d.mix(0.3, 0.4, 130, soften=3)
    # collapse: o corte estala (0,15), a viseira fecha (0,29), a metade raspa e cai (1,05), a cinza escorre até o fim
    _mail(d, 0.0, v, -8, 0.2)                                   # o tranco; sem ele a forja corta o silêncio do começo e tudo adianta
    d.put(0.12, m.decay(take(("vidro_0019", "vidro_0021", "vidro_0018")[v % 3]), 0.3), -10, (1500, 7500), 0.3)
    d.put(0.12, m.shape(rev(steady("vidro_0029", 0.5)), [(0, 0.1), (0.2, 0.6), (0.45, 0)]), -14, (1500, 6500), 0.2)
    _plate(d, 0.29, v + 3, -5, 0.2, low=300)
    d.put(0.40, m.shape(m.vari(m.clip(("talher_0093", "talher_0094", "talher_0091")[v % 3], 0.0, 0.6), 0.62), [(0, 0.2), (0.3, 0.8), (0.42, 1), (0.5, 0)]), -8, (450, 4000), 0.15)
    _mail(d, 0.55, v, -6)
    d.put(1.05, m.punch(m.decay(m.vari(take("metal_0027"), 0.6), 0.35), 2), 0, (140, 3600), 0.2)
    d.put(1.05, m.decay(take(("pancada_0014", "pancada_0006", "pancada_0014")[v % 3]), 0.22), -5, (80, 600))
    for i, t in enumerate((1.055, 1.12, 1.21, 1.33)):
        _plate(d, t, v + i, -4 - 3 * i, 0.22)
        _mail(d, t + 0.01, v + i, -5 - 2 * i)
    _ash(d, 0.2, v, -9, [(0, 0.3), (0.5, 0.7), (0.85, 1.0), (0.95, 0.3), (1.0, 0)])
    _ash(d, 1.08, v + 1, -3, [(0, 0.3), (0.15, 1), (0.6, 0.7), (1.1, 0)])
    d.put(1.1, m.shape(seg("esmaga_0078", 0.4 + 0.4 * v, 1.1), [(0, 0.2), (0.15, 0.8), (0.6, 0.35), (1.0, 0)]), -8, (500, 4500))
    return d.mix(0.9, 0.5, 90, glue=2.0, soften=3)
