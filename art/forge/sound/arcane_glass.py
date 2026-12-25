"""Receitas `arcane_glass` (a Barreira Arcana) e `blink` (o Piscar).

Vidro grosso não é sino: é ruído batendo em ressonâncias graves e inarmônicas que apagam em décimos de segundo. Nada de
seno puro, nada de tom que desliza, quase nada acima de 2,5 kHz (o cristal da primeira família foi "estridente").
Isto vale só para o vidro. O `blink` é um sopro que passa, e o movimento vem do filtro que anda: a primeira versão
(ruído grave, tom parado, baque e chapa) foi reprovada pelo usuário em 2026-12-22, "soa mais como uma porrada"."""
from __future__ import annotations

import numpy as np

from . import dsp
from .arms import _g, _Mix
from .recipes import recipe

THICK = (205, 465, 790, 1270, 1890)         # modos de uma chapa grossa


def _unit(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def _slab(ctx, tone=1.0, decay=0.16, seconds=0.7, q=14, tilt=0.84, modes=THICK):
    """Chapa grossa: um estalo de ruído de 4 ms excita os modos (ataque seco), com um pouco de ruído na mesma ressonância
    por cima (tira o tinido limpo). Cada modo apaga mais rápido quanto mais agudo."""
    g, t, on = _g(ctx, seconds)
    hit = g.noise("white") * np.exp(-t / 0.004) * on
    out = np.zeros(g.n)
    for i, f in enumerate(modes):
        f = f * tone * (1 + g.rng.uniform(-0.03, 0.03))
        d = decay * (modes[0] / modes[i]) ** 0.45
        ring = dsp.bandpass(hit, f, float(np.clip(np.pi * f * d * 0.7, 3, 60)))
        grit = dsp.bandpass(g.noise("white"), f, q) * np.exp(-t / d) * on
        out += (ring / (np.abs(ring).max() + 1e-9) + 0.3 * grit / (np.abs(grit).max() + 1e-9)) * tilt ** i
    return out * on * np.exp(-t / (decay * 1.6))


def _knock(ctx, low=170, ms=55, top=1500):
    """A pancada: ruído grave curto com um toque seco na frente."""
    g, t, on = _g(ctx, 0.4)
    body = _unit(dsp.lowpass(g.noise("brown"), low, order=2)) * np.minimum(t / 0.003, 1) * np.exp(-t * 1000 / ms)
    tap = _unit(dsp.bandpass(g.noise("white"), top, 0.8)) * np.minimum(t / 0.0006, 1) * np.exp(-t / 0.007)
    return (body + 1.5 * tap) * on


def _air(ctx, seconds, rise, fall, tone, width=0.7):
    """Ar grave que enche e fecha."""
    g, t, on = _g(ctx, seconds)
    env = np.where(t < rise, (t / rise) ** 2.2, np.exp(-(t - rise) / fall)) * on
    env = env * np.clip((seconds - t) / (0.25 * seconds), 0, 1)
    low = _unit(dsp.bandpass(g.noise("pink"), tone, 1.1))
    mid = _unit(dsp.bandpass(g.noise("pink"), tone * 2.4, width))
    return (low + 0.7 * mid) * env


@recipe("arcane_glass", {"close": ("impact", 0.9, False), "hit": ("impact", 0.45, False), "shatter": ("impact", 1.5, False)})
def arcane_glass(ctx, kind="hit"):
    """Barreira: `close` (três chapas se encaixam, a última trava), `hit` (golpe seco e baixo), `shatter` (tudo estala,
    os pedaços pesados caem)."""
    m = _Mix(ctx)
    if kind == "close":
        for when, tone, peak in ((0.0, 1.3, 0.3), (0.085, 1.12, 0.45), (0.21, 0.86, 1.0)):
            m.add(when, _slab(ctx.child(f"c{when}"), tone, 0.13 if when < 0.2 else 0.2), peak)
        m.add(0.0, _air(ctx, 0.5, 0.2, 0.09, 210), 0.45)
        m.add(0.21, _knock(ctx, 150, 70, 1100), 0.7)
    elif kind == "hit":
        m.add(0.0, _knock(ctx, 190, 42, 1300), 1.0)
        m.add(0.0, _slab(ctx, 0.95, 0.055, 0.35), 0.75)
    else:
        m.add(0.0, _knock(ctx, 150, 80, 1700), 1.0)
        m.add(0.0, _slab(ctx, 0.72, 0.24, 1.0), 0.65)
        m.add(0.012, _slab(ctx.child("b"), 1.35, 0.12), 0.5)
        when = 0.03
        for k in range(15):                                 # pedaços: juntos no começo, cada vez mais raros e fracos
            e = ctx.child(f"p{k}")
            m.add(when, _slab(e, e.rng.uniform(1.2, 2.6), e.rng.uniform(0.03, 0.075), 0.25, 9),
                  0.48 * np.exp(-when / 0.42) * e.rng.uniform(0.6, 1.0))
            when += e.rng.uniform(0.018, 0.05) * (1 + k * 0.17)
    return dsp.reverb(dsp.lowpass(dsp.highpass(m.out, 50, order=2), 3400, order=2), "room", 0.1, ctx.seed)


def _breath(ctx, seconds, rise, fall, path, air=0.5, width=0.8):
    """Um sopro que passa: ruído rosa num filtro largo que anda por `path` [(s, Hz)], e o ar alto que anda junto,
    uma oitava e meia acima. O volume é um arco (meio cosseno para subir, meio cosseno para sumir), sem pico seco."""
    g, t, on = _g(ctx, seconds)
    when, hz = zip(*path)
    f = np.exp(np.interp(t, when, np.log(hz)))
    n = 2205                                                        # 50 ms: arredonda as quinas do caminho
    f = np.convolve(np.pad(f, n // 2, mode="edge"), np.ones(n) / n, "same")[n // 2:n // 2 + len(t)]
    f = f * g.wander(4, 0.93, 1.07)
    pink = g.noise("pink")
    body = _unit(dsp.bandpass(pink, f, width, order=2))
    high = _unit(dsp.lowpass(dsp.bandpass(pink, np.clip(f * 2.8, 1100, 6000), 0.7), 8000, order=2))
    up = 0.5 - 0.5 * np.cos(np.pi * np.clip(t / rise, 0, 1))
    down = (0.5 + 0.5 * np.cos(np.pi * np.clip((t - rise) / fall, 0, 1))) ** 1.4
    return (body + air * high) * up * down * on * g.wander(7, 0.8, 1.0)


def _dust(ctx, seconds, start, end, hz, count):
    """Poeira de runas: grãos de ruído de borda macia (20 a 45 ms para nascer), em ressonâncias largas demais para
    soar como nota, cada um mais fraco que o anterior."""
    g, t, _ = _g(ctx, seconds)
    out = np.zeros(len(t))
    for i in range(count):
        c = g.child(f"dust{i}")
        k = (i + 0.5) / count
        at = start + (end - start) * k + c.rng.uniform(-0.012, 0.012)
        up, down = c.rng.uniform(0.02, 0.045), c.rng.uniform(0.06, 0.12)
        u = np.clip((t - at) / up, 0, 1)
        env = (0.5 - 0.5 * np.cos(np.pi * u)) * np.exp(-np.clip(t - at - up, 0, None) / down)
        f = np.exp(np.interp(k, (0, 1), np.log(hz))) * c.rng.choice((1.0, 1.26, 1.59, 0.84))
        out += _unit(dsp.bandpass(c.noise("pink"), f, 9.0, order=2)) * env * (1 - 0.65 * k)
    return out * np.clip((seconds - t) / 0.2, 0, 1)


@recipe("blink", {"out": ("impact", 0.75, False), "in": ("impact", 0.65, False)}, dust=0.0, air=0.5)
def blink(ctx, kind="out", dust=0.0, air=0.5):
    """Piscar: o corpo vira ar e passa. `out` é o sopro que arranca e sobe; `in`, 2 ticks depois, é o resto dele que
    desce e pousa. Um gesto só: o `in` começa no tom em que o `out` está. `dust` põe a poeira de runas por cima."""
    m = _Mix(ctx)
    if kind == "out":
        m.add(0.0, _breath(ctx, 0.50, 0.075, 0.38, ((0, 480), (0.18, 1900), (0.46, 2500)), air), 1.0)
        if dust:
            m.add(0.0, _dust(ctx, 0.6, 0.05, 0.36, (1100, 2600), 11), dust)
    else:
        m.add(0.0, _breath(ctx, 0.42, 0.06, 0.32, ((0, 1900), (0.20, 720), (0.40, 560)), air), 1.0)
        if dust:
            m.add(0.0, _dust(ctx, 0.5, 0.04, 0.28, (1900, 620), 8), dust)
    return dsp.reverb(dsp.highpass(m.out, 260, order=3), "open", 0.12, ctx.seed)
