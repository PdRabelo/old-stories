"""Receita `arms`: as armas do jogador por material, não por "ruído com outro tom" (a primeira, `weapon`, foi reprovada:
"tudo abafado e genérico"). Medido em gravações: o ataque fica 20 a 25 dB acima do corpo, o subgrave é pouco (< 15%) e
20 a 50% da energia mora acima de 2 kHz. Por isso aqui:

- cada golpe é uma **história curta** de eventos em instantes diferentes (toca, morde, quebra, sai), não um estouro só;
- o material vibra: `modal` soma os modos de uma lâmina, de um cabo ou de uma cabeça de ferro, cada um apagando no seu
  tempo (metal batendo em corpo apaga rápido: nada de sino);
- osso, lasca, elo e pano são grãos (`grains`), cada um com o próprio tom;
- nada de saturar a soma nem de empurrar contra o limitador: o som sai mais baixo no arquivo e o volume sobe na camada.
"""
from __future__ import annotations

import numpy as np

from . import dsp
from .dsp import SR
from .recipes import recipe, sub

FAMILIES = ("sword", "greatsword", "axe", "mace", "spear", "dagger", "katar")

#  modos (Hz) de cada peça: inarmônicos, e o tempo (s) em que o primeiro apaga
MODES = {
    "sword": ((1870, 2630, 3480, 4720, 6150), 0.13),
    "greatsword": ((410, 1010, 1790, 2930, 4350, 6100), 0.34),
    "axe": ((760, 1690, 3120, 4870), 0.07),
    "mace": ((520, 905, 1480, 2270, 3390, 4800), 0.12),
    "spear": ((1420, 3260, 5480), 0.09),
}
WOOD = (310, 690, 1240, 2050)


class _Mix:
    """Acumula peças com o pico pedido (0..1) no instante pedido."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.out = np.zeros(ctx.n)

    def add(self, when, piece, peak):
        self.ctx.place(self.out, max(0.0, when), piece / (np.abs(piece).max() + 1e-9), peak)


def _g(ctx, seconds):
    g = sub(ctx, seconds)
    return g, np.clip(g.t, 0, None), (g.t >= 0).astype(float)


def _tick(ctx, bright=5000.0, ms=4.0):
    """O contato: 1 a 5 ms de ruído claro. É o que diz "duro" ou "mole" ao ouvido."""
    g, t, on = _g(ctx, 0.05)
    return dsp.highpass(dsp.lowpass(g.noise("white"), bright), 500) * np.exp(-t * 1000 / ms) * on


def _modal(ctx, freqs, decay, seconds=0.6, tilt=0.75, spread=0.02):
    """Peça que vibra: cada modo é um par de senos quase iguais (batimento) que apaga mais rápido quanto mais agudo."""
    g, t, on = _g(ctx, seconds)
    out = np.zeros(g.n)
    k0 = 1 + g.rng.uniform(-spread, spread)
    for i, f in enumerate(freqs):
        f = f * k0 * (1 + g.rng.uniform(-0.008, 0.008))
        d = decay * (freqs[0] / f) ** 0.6
        amp = tilt ** i * g.rng.uniform(0.6, 1.0)
        for det in (1.0, 1 + g.rng.uniform(0.002, 0.006)):
            out += np.sin(2 * np.pi * f * det * t + g.rng.uniform(0, 6.28)) * np.exp(-t * 4.6 / d) * amp
    return out * on * (1 - np.exp(-t * 6000))


def _knock(ctx, f, decay, drop=0.5):
    """Baque curto que cai de tom: o peso, sem virar subgrave."""
    g, t, on = _g(ctx, decay * 2.5)
    ph = np.cumsum(f * (1 - drop + drop * np.exp(-t * 28)) * on) / SR
    return np.sin(2 * np.pi * ph) * np.exp(-t * 4.6 / decay) * on * (1 - np.exp(-t * 2500))


def _grains(ctx, count, span, lo, hi, size=(0.002, 0.009), q=(3, 9), dense=1.8):
    """Osso, lasca, elo: estalos curtos, cada um com o próprio tom, mais juntos no começo."""
    g, t, _ = _g(ctx, span + 0.08)
    out = np.zeros(g.n)
    for _k in range(count):
        s, ts, on = _g(g, 0.05)
        f = float(np.exp(g.rng.uniform(np.log(lo), np.log(hi))))
        x = dsp.bandpass(s.noise("white"), f, g.rng.uniform(*q)) * np.exp(-ts / g.rng.uniform(*size)) * on
        g.place(out, span * g.rng.random() ** dense, x / (np.abs(x).max() + 1e-9), g.rng.uniform(0.15, 1.0) ** 1.5)
    return out


def _rip(ctx, f0, f1, length, rough=0.85, q=1.3):
    """Pano, couro e carne abrindo: faixa clara que desce rasgando em trancos."""
    g, t, on = _g(ctx, length * 1.4)
    env = np.minimum(t / 0.004, 1) * np.clip(1 - t / length, 0, 1) ** 1.4 * on
    f = f1 + (f0 - f1) * np.exp(-t * 3 / length)
    teeth = np.clip(g.wander(130, -0.5, 1.4), 0, None)
    return dsp.bandpass(g.noise("white"), f, q) * env * (1 - rough + rough * teeth)


def _wet(ctx, length=0.12, f=700):
    """O molhado: estalinhos médios colados, que afundam."""
    g, t, on = _g(ctx, length * 1.5)
    env = np.minimum(t / 0.012, 1) * np.exp(-t * 3.5 / length) * on
    gate = np.clip(g.wander(55, -0.9, 1.3), 0, None) ** 2
    return dsp.bandpass(g.noise("white"), f * (1.35 - 0.6 * np.clip(t / length, 0, 1)), 2.2) * env * gate


def _air(ctx, seconds, f_lo, f_hi, at=0.3, q=3.5, flutter=0.0, rate=30.0, hiss=0.25):
    """O fio passando: a faixa sobe até o meio do golpe e cai mais devagar (Doppler), com o chiado do gume por cima."""
    g, t, on = _g(ctx, seconds)
    u = np.clip(t / seconds, 0, 1)
    bell = np.where(u < at, (u / at) ** 2, np.clip((1 - u) / (1 - at), 0, 1) ** 2.4) * on
    f = f_lo + (f_hi - f_lo) * bell ** 0.7
    white = g.noise("white")
    pink = g.noise("pink")
    body = dsp.bandpass(pink, f, q) + 0.5 * dsp.bandpass(pink, f * 1.9 * g.wander(4, 0.95, 1.05), q * 1.6)
    edge = dsp.lowpass(dsp.bandpass(pink, np.minimum(f * 2.8, 6000), 1.2), 7000)
    rms = lambda v: np.sqrt(np.mean((v * bell) ** 2)) + 1e-9     # noqa: E731
    x = body / rms(body) + hiss * edge / rms(edge)               # o chiado entra medido: solto, cobria tudo
    if flutter:
        x *= 1 - flutter * (0.5 + 0.5 * np.sin(2 * np.pi * rate * t * (1 + 0.25 * u)))
    return x * bell


def _thud(ctx, cut, decay):
    """O peso sem nota: ruído grave curto. O `_knock` cai de tom, e numa lâmina leve isso vira "boing"."""
    g, t, on = _g(ctx, decay * 2)
    return dsp.lowpass(g.noise("white"), cut, order=2) * np.exp(-t * 4.6 / decay) * on


def _steel(ctx, freqs, decay, q=22):
    """Aço áspero: os modos da lâmina excitados por ruído, não senos puros (seno parado no agudo soa a brinquedo)."""
    g, t, on = _g(ctx, decay * 2)
    out = np.zeros(g.n)
    for i, f in enumerate(freqs):
        x = dsp.bandpass(g.noise("white"), f * g.rng.uniform(0.97, 1.03), q)
        out += x / (np.std(x) + 1e-9) * 0.7 ** i * np.exp(-t * 4.6 / (decay * (freqs[0] / f) ** 0.4))
    return out * on


def _sword(ctx, m, act, style):
    """A espada sem desenho animado: nenhum tom desliza. O movimento vem do volume e do grão. `seca`: gume e corpo;
    `aco`: a mesma, com a lâmina raspando por cima."""
    heavy, steel = act == "heavy", style == "aco"
    blade = (1870, 2630, 3480, 4720, 6150)
    if act == "air":
        m.add(0, _air(ctx, 0.24, 820, 1080, 0.2, 0.9, hiss=0.45), 0.85)
        if steel:
            m.add(0.02, _steel(ctx, blade[1:], 0.16, 18), 0.32)
        return
    m.add(0, _tick(ctx, 8000, 3), 0.95)
    m.add(0.001, _thud(ctx, 420, 0.11 if heavy else 0.065), 0.75 if heavy else 0.55)
    m.add(0.003, _rip(ctx, 2900, 2300, 0.17 if heavy else 0.1, 0.9, 0.8), 0.6)
    m.add(0.012, _grains(ctx, 12 if heavy else 6, 0.09 if heavy else 0.05, 700, 2400, (0.002, 0.007), (2, 5)), 0.55)
    m.add(0.035, _wet(ctx, 0.12, 650), 0.35)
    if steel:
        m.add(0.004, _steel(ctx, blade, 0.3 if heavy else 0.2), 0.6)
    if heavy:
        m.add(0.1, _rip(ctx, 2300, 1900, 0.14, 0.95, 0.8), 0.35)


def _dagger(ctx, m, act):
    """Adaga: pouca massa, muito fio. Um estalo seco que entra e sai; nada de nota nem de baque que desce."""
    if act == "air":
        m.add(0, _air(ctx, 0.12, 2100, 2500, 0.22, 0.9, hiss=0.5), 0.8)
        return
    heavy = act == "heavy"
    m.add(0, _tick(ctx, 9500, 1.6), 1.0)
    m.add(0.001, _thud(ctx, 620, 0.07 if heavy else 0.04), 0.6 if heavy else 0.4)
    m.add(0.002, _rip(ctx, 3900, 3300, 0.09 if heavy else 0.055, 0.85, 0.8), 0.6)
    m.add(0.002, _steel(ctx, (3150, 4480, 6050), 0.07, 14), 0.22)
    m.add(0.02, _wet(ctx, 0.08, 1000), 0.35)
    if heavy:                                       # entra até o cabo, para no osso e é arrancada
        m.add(0.014, _grains(ctx, 7, 0.035, 1100, 2900, (0.001, 0.004), (2, 5)), 0.6)
        m.add(0.028, _thud(ctx, 380, 0.06), 0.6)
        m.add(0.13, _rip(ctx, 3000, 2600, 0.09, 0.95, 0.8), 0.4)
        m.add(0.14, _wet(ctx, 0.09, 850), 0.35)


def _katar(ctx, m, act):
    """Katar: um soco com lâmina. Primeiro o punho e a armação de ferro (corpo), a ponta entra no meio dele."""
    if act == "air":
        m.add(0, _air(ctx, 0.15, 620, 820, 0.25, 0.9, hiss=0.3), 0.8)
        m.add(0.01, _air(ctx, 0.1, 2300, 2600, 0.3, 1.0, hiss=0.3), 0.3)
        return
    heavy = act == "heavy"
    m.add(0, _tick(ctx, 8000, 2.2), 0.95)
    m.add(0.001, _thud(ctx, 330, 0.1 if heavy else 0.07), 0.9)
    m.add(0.003, _rip(ctx, 3100, 2700, 0.08 if heavy else 0.06, 0.8, 0.8), 0.55)
    m.add(0.006, _steel(ctx, (1480, 2350, 3820), 0.05, 9), 0.3)        # as barras do H na mão: ferro preso, sem sino
    m.add(0.012, _grains(ctx, 9 if heavy else 5, 0.05, 700, 2200, (0.0015, 0.006), (2, 5)), 0.6)
    m.add(0.03, _wet(ctx, 0.08, 800), 0.3)


@recipe("arms", {**{f"{f}_air": ("impact", 0.45, False) for f in FAMILIES},
                 **{f"{f}_hit": ("impact", 0.55, False) for f in FAMILIES},
                 **{f"{f}_heavy": ("impact", 0.95, False) for f in FAMILIES}},
        style="seca")
def arms(ctx, kind="sword_hit", style="seca"):
    """Armas por material: `<família>_air` (o golpe no ar), `_hit` (o acerto) e `_heavy` (o acerto do pesado)."""
    fam, act = kind.rsplit("_", 1)
    m = _Mix(ctx)
    modes, ring = MODES.get(fam, ((), 0))
    heavy = act == "heavy"

    if fam == "sword":
        _sword(ctx, m, act, style)
        if act == "air":
            return dsp.highpass(m.out, 90)
    elif fam in ("dagger", "katar"):
        (_dagger if fam == "dagger" else _katar)(ctx, m, act)
        if act == "air":
            return dsp.highpass(m.out, 90)
    elif act == "air":
        if fam == "greatsword":               # muita lâmina: o ar bate nela e ela treme (vuom-vuom)
            m.add(0, _air(ctx, 0.52, 160, 520, 0.16, 2.0, flutter=0.6, rate=17, hiss=0.3), 0.9)
            m.add(0.02, _air(ctx, 0.36, 700, 1700, 0.2, 3.0, hiss=0.3), 0.35)
            m.add(0.05, _modal(ctx, modes[:3], 0.4, 0.5), 0.08)
        elif fam == "axe":                      # cabeça chata: ronco curto e o assobio do bico
            m.add(0, _air(ctx, 0.32, 230, 720, 0.22, 2.2, flutter=0.4, rate=38, hiss=0.3), 0.9)
            m.add(0.02, _air(ctx, 0.16, 1200, 2100, 0.4, 7, hiss=0), 0.3)
        elif fam == "mace":                     # as abas cortam o ar em pás: tremor rápido, dois assobios
            m.add(0, _air(ctx, 0.36, 190, 560, 0.2, 2.0, flutter=0.85, rate=46, hiss=0.25), 0.9)
            m.add(0.0, _air(ctx, 0.22, 700, 1350, 0.5, 11, flutter=0.6, rate=46, hiss=0), 0.35)
        elif fam == "spear":                    # a haste corre na mão e a ponta fura o ar
            m.add(0, _air(ctx, 0.18, 800, 2100, 0.2, 2.6, hiss=0.55), 0.85)
            m.add(0, _rip(ctx, 1500, 800, 0.08, 0.6), 0.2)
            m.add(0.05, _modal(ctx, (190, 430, 820), 0.14, 0.25), 0.18)
        return dsp.highpass(m.out, 90)

    if fam in ("sword", "dagger", "katar"):
        pass
    elif fam == "greatsword":
        # dois tempos: a massa chega e quebra, o gume atravessa; a lâmina comprida fica vibrando
        m.add(0, _tick(ctx, 6500, 4), 1.0)
        m.add(0.001, _knock(ctx, 130, 0.13), 0.6)
        m.add(0.004, _modal(ctx, modes, ring * (1.4 if heavy else 1), 0.9), 0.42)
        m.add(0.02, _grains(ctx, 16 if heavy else 10, 0.11, 500, 2100, (0.003, 0.012)), 0.75)
        m.add(0.045, _rip(ctx, 3400, 800, 0.24), 0.6)
        m.add(0.09, _wet(ctx, 0.2, 520), 0.35)
    elif fam == "axe":
        # TOC no osso como lenha, a fibra racha, e a cabeça é arrancada
        m.add(0, _tick(ctx, 7000, 2), 1.0)
        m.add(0.001, _modal(ctx, WOOD, 0.07, 0.3, 0.8), 0.7)
        m.add(0.001, _modal(ctx, modes, ring), 0.3)
        m.add(0.001, _knock(ctx, 150, 0.07), 0.5)
        m.add(0.012, _grains(ctx, 18 if heavy else 9, 0.1 if heavy else 0.06, 1100, 4200, (0.001, 0.005)), 0.7)
        out_at = 0.17 if heavy else 0.12
        m.add(out_at, _wet(ctx, 0.12, 900), 0.4)
        m.add(out_at + 0.01, _rip(ctx, 2600, 1300, 0.09), 0.3)
    elif fam == "mace":
        # ferro em placa: o "clanc" morto da cabeça, a chapa amassando e o osso embaixo
        m.add(0, _tick(ctx, 5200, 3), 1.0)
        m.add(0, _modal(ctx, modes, ring * (1.5 if heavy else 1), 0.6, 0.85), 0.75)
        m.add(0.001, _knock(ctx, 115, 0.11), 0.65)
        m.add(0.014, _grains(ctx, 14 if heavy else 8, 0.08, 350, 1500, (0.004, 0.014)), 0.8)
        m.add(0.05, _grains(ctx, 7, 0.16, 2300, 5200, (0.002, 0.008), (8, 20), 1.0), 0.2)
    elif fam == "spear":
        # a ponta fura (seco), entra com atrito, a haste treme e ela sai
        m.add(0, _tick(ctx, 9500, 1.6), 1.0)
        m.add(0.002, _rip(ctx, 4300, 2000, 0.06, 0.6), 0.6)
        m.add(0.001, _knock(ctx, 210, 0.05), 0.4)
        m.add(0.005, _modal(ctx, (205, 470, 905, 1480), 0.16, 0.4), 0.35)
        m.add(0.003, _modal(ctx, modes, ring), 0.18)
        m.add(0.13, _wet(ctx, 0.09, 1100), 0.4)
        if heavy:
            m.add(0.05, _grains(ctx, 8, 0.07, 800, 2400), 0.55)
            m.add(0.075, _tick(ctx, 6000, 2), 0.5)
            m.add(0.077, _rip(ctx, 3600, 1400, 0.12), 0.45)

    if heavy and fam in ("greatsword", "mace"):    # o chão cede: rachadura e torrões, bem depois do golpe
        m.add(0.012, _knock(ctx, 72, 0.3), 0.6)
        m.add(0.03, _grains(ctx, 26, 0.24, 300, 1700, (0.004, 0.02), (2, 6)), 0.6)
        m.add(0.22, _grains(ctx, 12, 0.5, 500, 2600, (0.002, 0.008), (3, 8), 1.2), 0.16)
    return dsp.highpass(dsp.reverb(dsp.lowpass(m.out, 11000), "open", 0.1 if heavy else 0.05, ctx.seed), 45)
