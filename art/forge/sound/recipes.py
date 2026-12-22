"""Receitas por material sonoro (seção 8.2): cada uma é `fn(ctx, kind=..., **parâmetros) -> vetor de ctx.n`.

Como os materiais de pintura: a receita sabe o que faz o material soar como ele mesmo, e os parâmetros mudam
tamanho, distância, peso e umidade. `kind` escolhe o gesto (um estouro, um laço, um passo...). Toda receita
funciona em laço (`Ctx(loop=True)`) quando o gesto é de sustentação.

Regras de ouvido aprendidas (ver também `licoes` no README da forja de som):
- **mud** (8.2): lama é viscosa. Bolhas raras, lentas e graves (abaixo de ~150 Hz), que incham antes de
  estourar; nada de "plim" (tom subindo rápido e agudo é água). O corpo do som é sucção e estalo úmido.
- **wind**: o uivo vem de ressonâncias estreitas que derivam devagar, não de um filtro só varrendo.
- **electric_arc**: estalos densos em rajadas (não um chiado contínuo) mais um zumbido áspero que só existe
  enquanto o arco está aceso.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import dsp
from .dsp import SR, Ctx

RECIPES: dict[str, "Recipe"] = {}


@dataclass
class Recipe:
    name: str
    fn: object
    kinds: dict          # gesto -> (categoria, duração padrão em s, é laço?)
    params: dict = field(default_factory=dict)
    doc: str = ""
    styles: dict = field(default_factory=dict)     # estilo -> parâmetros (a prova de ouvido toca todos)


def recipe(name, kinds, styles=None, **params):
    def deco(fn):
        RECIPES[name] = Recipe(name, fn, kinds, params, (fn.__doc__ or "").strip(), styles or {})
        return fn
    return deco


def sub(ctx, seconds):
    """Contexto curto, fora de laço, para desenhar um grão (bolha, estalo, passo)."""
    return Ctx(seconds, seed=int(ctx.rng.integers(1 << 31)))


def env_at(ctx, env):
    """Função t -> valor de um envelope do contexto (para afinar a taxa de eventos)."""
    return lambda t: float(np.interp(t * SR + ctx.pad, np.arange(ctx.n), env))


def bursts(ctx, times, length, attack=0.002, shape=4.0):
    """Envelope que sobe em cada instante e cai em `length` s (somado e limitado a 1)."""
    out = np.zeros(ctx.n)
    lengths = ctx.per_event(times, length) if callable(length) else np.full(len(times), float(length))
    for when, L in zip(times, lengths):
        ctx.place(out, when, dsp.perc(int(L * SR * 1.6), attack, L, shape))
    return np.minimum(out, 1.0)


def impulses(ctx, times, amps):
    out = np.zeros(ctx.n)
    idx = np.array([ctx.index(t) for t in times], int)
    ok = (idx >= 0) & (idx < ctx.n)
    np.add.at(out, idx[ok], np.asarray(amps)[ok])
    return out


def convolve(x, kernel):
    n = len(x)
    nfft = dsp._nextpow2(n + len(kernel))
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(kernel, nfft), nfft)[:n]


# ================================================================================================ lama

def _mud_bubble(ctx, f0, size):
    """Bolha espessa: incha devagar (membrana esticando), estoura num 'blop' grave abafado."""
    grow = ctx.rng.uniform(0.12, 0.28) * size
    pop = 0.09 * size
    g = sub(ctx, grow + pop + 0.15)
    t = g.t
    swell = np.clip(t / grow, 0, 1) ** 2.2 * (t < grow)
    pitch = f0 * (1 + 0.35 * np.clip(t / grow, 0, 1) ** 2)            # sobe pouco e devagar
    membrane = dsp.sine(g, pitch) + 0.25 * dsp.sine(g, pitch * 2.02)
    skin = dsp.lowpass(g.noise("brown"), 260) * 0.6
    body = (membrane * 0.8 + skin) * swell * 0.5
    after = np.clip(t - grow, 0, None)
    blop = dsp.sine(g, f0 * 0.75 * (1 - 0.3 * np.clip(after / pop, 0, 1))) * np.exp(-after / (0.035 * size))
    blop *= (t >= grow)
    burst = dsp.lowpass(g.noise("white"), 520, 1.2) * np.exp(-after / 0.018) * (t >= grow) * 0.9
    drops = np.zeros(g.n)
    for _ in range(int(ctx.rng.integers(1, 4))):                         # respingos grossos caindo de volta
        w = grow + ctx.rng.uniform(0.04, 0.12)
        k = sub(ctx, 0.05)
        d = dsp.bandpass(k.noise("white"), ctx.rng.uniform(180, 320), 2.0) * dsp.perc(k.n, 0.002, 0.025)
        g.place(drops, w, d, ctx.rng.uniform(0.2, 0.45))
    y = body + blop * 0.9 + burst + drops
    return dsp.lowpass(y, 900, order=2)


def _mud_suck(ctx, length, depth=1.0):
    """Sucção: um pé saindo da lama. Ruído em duas formantes que abrem e fecham, pulsação úmida irregular e
    o estalo do vácuo soltando no fim."""
    g = sub(ctx, length + 0.12)
    t = g.t
    u = np.clip(t / length, 0, 1)
    opening = np.sin(np.pi * u ** 0.8) ** 1.5 * (t < length)
    f1 = 170 + 260 * u ** 1.3 * depth                                    # formante sobe enquanto o vácuo abre
    f2 = 520 + 500 * u * depth
    src = g.noise("pink")
    voice = dsp.bandpass(src, f1, 5.0) * 1.2 + dsp.bandpass(src, f2, 6.0) * 0.5
    # pulsação úmida: portão irregular de 18-45 Hz (bolhinhas de ar passando pela lama)
    gate = dsp.lowpass(g.noise("white"), 40) * 3
    gate = np.clip(gate + 0.2, 0, 1) ** 1.5
    wet = voice * opening * (0.45 + 0.55 * gate)
    after = np.clip(t - length, 0, None)
    release = (dsp.sine(g, 95 * (1 - 0.35 * np.clip(after / 0.05, 0, 1))) * np.exp(-after / 0.03)
               + dsp.lowpass(g.noise("white"), 700, 1.5) * np.exp(-after / 0.012) * 0.8) * (t >= length)
    return dsp.lowpass(wet + release * 0.9 * depth, 1400, order=2)


def _mud_bubble_thick(ctx, f0, size):
    """Bolha de lama grossa (estilos `grosso` e `pesado`): sem seno puro. O corpo é ruído passando por uma
    ressonância grave que sobe devagar (soa como massa, não como tom), e o estouro é um baque de ruído abafado
    com a mesma ressonância caindo."""
    grow = ctx.rng.uniform(0.15, 0.35) * size
    g = sub(ctx, grow + 0.3)
    t = g.t
    u = np.clip(t / grow, 0, 1)
    swell = u ** 2.0 * (t < grow)
    src = g.noise("brown") + 0.4 * g.noise("pink")
    body = dsp.lowpass(src, f0 * (1 + 0.3 * u ** 2), 6.0) * swell * 0.6
    after = np.clip(t - grow, 0, None)
    hit = (t >= grow)
    blop = dsp.bandpass(src, f0 * 0.8 * (1 - 0.35 * np.clip(after / 0.08, 0, 1)), 4.0) * np.exp(-after / (0.05 * size)) * hit
    thud = dsp.lowpass(g.noise("white"), 320, 1.5) * np.exp(-after / 0.022) * hit
    drops = np.zeros(g.n)
    for _ in range(int(ctx.rng.integers(1, 3))):
        k = sub(ctx, 0.05)
        d = dsp.bandpass(k.noise("white"), ctx.rng.uniform(120, 240), 1.6) * dsp.perc(k.n, 0.003, 0.03)
        g.place(drops, grow + ctx.rng.uniform(0.05, 0.14), d, ctx.rng.uniform(0.15, 0.35))
    return dsp.lowpass(body + blop * 2.2 + thud * 1.1 + drops, 700, order=2)


def _mud_squish(ctx, length, density=60.0, level=1.0):
    """Estalinhos viscosos: muitos poppings pequenos e graves (ar escapando pela massa), o que separa lama de
    água ou de gosma lisa."""
    g = sub(ctx, length + 0.05)
    out = np.zeros(g.n)
    env = np.sin(np.pi * np.clip(g.t / length, 0, 1))
    for when, ev in g.scatter(density, rate_curve=lambda t: float(np.sin(np.pi * min(max(t / length, 0), 1)))):
        k = sub(ev, 0.04)
        f = ev.rng.uniform(140, 480)
        pop = dsp.bandpass(k.noise("white"), f, ev.rng.uniform(2, 4)) * dsp.perc(k.n, 0.001, ev.rng.uniform(0.008, 0.02))
        g.place(out, when, pop, ev.rng.uniform(0.2, 1.0) * level)
    return dsp.lowpass(out * (0.4 + 0.6 * env), 1200)


def _mud_suck_thick(ctx, length, depth=1.0):
    """Sucção mais grossa: formantes largas e mais graves (sem o 'uá' de voz), estalinhos viscosos por dentro
    e um baque surdo quando o vácuo solta."""
    g = sub(ctx, length + 0.15)
    t = g.t
    u = np.clip(t / length, 0, 1)
    opening = np.sin(np.pi * u ** 0.7) ** 1.2 * (t < length)
    src = g.noise("brown") + 0.5 * g.noise("pink")
    voice = dsp.bandpass(src, 110 + 170 * u * depth, 2.2) * 1.4 + dsp.bandpass(src, 380 + 220 * u * depth, 2.5) * 0.4
    out = voice * opening
    g.place(out, 0.0, _mud_squish(g, length, 45 * depth, 0.8))
    after = np.clip(t - length, 0, None)
    pop = (dsp.bandpass(src, 85 * (1 - 0.3 * np.clip(after / 0.06, 0, 1)), 3.0) * 2.0
           + dsp.lowpass(g.noise("white"), 380, 1.2) * 0.9) * np.exp(-after / 0.03) * (t >= length)
    return dsp.lowpass(out + pop * depth, 900, order=2)


@recipe("mud", {"emerge": ("impact", 1.6, False), "loop": ("sustain", 4.0, True),
                "step": ("impact", 0.6, False)},
        styles={"anterior": {"style": "anterior"}, "grosso": {"style": "grosso"},
                "pesado": {"style": "grosso", "size": 1.4, "wetness": 0.35}},
        size=1.0, wetness=0.6, style="grosso")
def mud(ctx, kind="loop", size=1.0, wetness=0.6, style="grosso"):
    """Lama espessa: brotar (sucção grave que cresce), laço de borbulhar baixo e passo de sucção.
    Estilos: `grosso` (bolhas de ruído com ressonância grave, estalinhos viscosos, padrão), `pesado` (grosso,
    maior e mais lento), `anterior` (bolhas de seno, a primeira versão)."""
    thick = style != "anterior"
    bubble = _mud_bubble_thick if thick else _mud_bubble
    suck = _mud_suck_thick if thick else _mud_suck
    out = np.zeros(ctx.n)
    body_ctx = ctx.child("corpo")
    goo = dsp.lowpass(body_ctx.noise("brown"), 120, order=2)
    goo *= body_ctx.wander(1.2, 0.35, 1.0)
    if kind == "loop":
        out += goo * 0.35
        if thick:          # gorgolejo: massa se mexendo devagar por baixo das bolhas
            gl = ctx.child("gorgolejo")
            out += dsp.lowpass(gl.noise("brown"), 260, 2.0) * gl.wander(2.5, 0, 1) ** 3 * 0.5
        bub = ctx.child("bolhas")
        for when, ev in bub.scatter(0.9 * (0.5 + wetness), regular=0.3):
            f0 = ev.rng.uniform(55, 130) / size ** 0.3
            ev.place(out, when, bubble(ev, f0, ev.rng.uniform(0.8, 1.3) * size), ev.rng.uniform(0.35, 0.9))
        sk = ctx.child("sucção")
        for when, ev in sk.scatter(0.22):
            ev.place(out, when, suck(ev, ev.rng.uniform(0.25, 0.45), 0.6), ev.rng.uniform(0.15, 0.3))
        return dsp.reverb(out, "open", 0.12, ctx.seed)
    if kind == "step":
        L = ctx.rng.uniform(0.22, 0.34) * size
        ctx.place(out, 0.01, suck(ctx, L, 1.0))
        for _ in range(2):
            ctx.place(out, L + ctx.rng.uniform(0.02, 0.1), bubble(ctx, ctx.rng.uniform(70, 120), 0.5), 0.35)
        out += goo * 0.12 * dsp.curve(ctx, [(0, 1), (ctx.seconds, 0)])
        out *= dsp.curve(ctx, [(ctx.seconds - 0.12, 1), (ctx.seconds - 0.02, 0)])
        return dsp.reverb(out, "open", 0.1, ctx.seed)
    # emerge: o chão cede; ronco que cresce, sucções sobrepostas, bolhas grandes e a lama assentando
    swell = dsp.curve(ctx, [(0, 0.25), (0.45, 1), (1.0, 0.55), (ctx.seconds, 0)])
    rumble = dsp.lowpass(ctx.child("ronco").noise("brown"), dsp.curve(ctx, [(0, 70), (0.5, 240), (1.4, 110)]),
                         1.4, order=2)
    out += rumble * swell * 0.9 * size
    for k, (w, L) in enumerate(((0.02, 0.42), (0.18, 0.5), (0.4, 0.38))):
        c = ctx.child(f"s{k}")
        ctx.place(out, w + (c.rng.uniform(0, 0.05) if k else 0.0), suck(c, L * size, 1.2), 0.7 - 0.12 * k)
    bub = ctx.child("bolhas")
    for when in (0.55, 0.8, 1.05):
        when += bub.rng.uniform(-0.05, 0.08)
        bub.place(out, when, bubble(bub, bub.rng.uniform(55, 95), 1.3 * size), bub.rng.uniform(0.5, 0.8))
    out += goo * 0.3 * dsp.curve(ctx, [(0.3, 0), (0.8, 1), (ctx.seconds, 0)])
    out *= dsp.curve(ctx, [(ctx.seconds - 0.25, 1), (ctx.seconds - 0.03, 0)])
    return dsp.reverb(out, "open", 0.15, ctx.seed)


# ================================================================================================ vento

@recipe("wind", {"loop": ("sustain", 6.0, True), "tornado": ("sustain", 6.0, True),
                 "gust": ("impact", 2.4, False)},
        speed=1.0, size=1.0, rotation=1.1)
def wind(ctx, kind="loop", speed=1.0, size=1.0, rotation=1.1):
    """Vento: corpo de ruído, uivo de ressonâncias estreitas que derivam, assobio nas rajadas, ronco grave.
    `tornado` gira: o uivo e o corpo pulsam na `rotation` (Hz), como algo passando em volta."""
    c = ctx.child("vento")
    gust = c.wander(0.25 * speed, 0.0, 1.0)
    if kind == "gust":
        gust = dsp.curve(ctx, [(0, 0), (0.7, 1), (1.3, 0.8), (ctx.seconds, 0)]) * (0.8 + 0.2 * gust)
    spin = np.zeros(ctx.n)
    if kind == "tornado":
        spin = ctx.lfo(rotation) * (0.7 + 0.3 * c.wander(0.1))
    base_f = (260 + 260 * speed) * (1 + 0.25 * gust) * (1 + 0.12 * spin) / size ** 0.25
    pink = c.noise("pink")
    body = dsp.lowpass(pink, base_f * 1.6, 0.9) * (0.45 + 0.55 * gust)
    howl = np.zeros(ctx.n)
    for k, (mult, q, g) in enumerate(((1.0, 14, 1.0), (1.48, 18, 0.6), (2.27, 24, 0.35))):
        drift = c.wander(0.15 + 0.05 * k, 0.9, 1.1)
        level = c.wander(0.3, 0.3, 1.0) * (0.5 + 0.8 * gust)
        howl += dsp.bandpass(pink, base_f * mult * drift, q) * level * g
    howl *= 2.2
    whistle = dsp.bandpass(c.noise("white"), base_f * 4.2 * c.wander(0.2, 0.92, 1.08), 45) * gust ** 3 * 0.9
    rumble = dsp.lowpass(c.noise("brown"), 90, order=2) * (0.5 + 0.5 * gust) * size * 0.9
    out = body + howl + whistle + rumble
    if kind == "tornado":
        # a parede do funil passando: corpo médio pulsa forte, mais um ronco que nunca para
        swoosh = dsp.bandpass(pink, 500 + 400 * (spin + 1) / 2, 1.2) * (0.35 + 0.65 * (spin + 1) / 2) ** 2
        out = out * (0.8 + 0.2 * spin) + swoosh * 1.3 + dsp.lowpass(c.noise("brown"), 140) * 0.7 * size
        rattle = ctx.child("destroços")
        out += _clatter(rattle, rate=5 * size, level=0.25)
    if kind == "gust":
        out *= dsp.curve(ctx, [(0, 0.2), (0.5, 1), (ctx.seconds - 0.6, 0.7), (ctx.seconds, 0)])
    return dsp.highpass(out, 30)


# ================================================================================================ eletricidade

def _crackle(ctx, activity, rate, hp=1200, tone=3500, boost=5.0, cap=4.0):
    """Estalos densos: impulsos de Poisson afinados pela atividade do arco, amplitudes de cauda pesada,
    quatro formatos de estalo (nenhum estalo é igual ao vizinho)."""
    out = np.zeros(ctx.n)
    times = ctx.events(rate, rate_curve=env_at(ctx, activity))
    if not len(times):
        return out
    amps = ctx.per_event(times, lambda r, k: np.minimum(r.pareto(2.2, k) + 0.15, cap) * np.sign(r.standard_normal(k)))
    pick = ctx.per_event(times, lambda r, k: r.integers(0, 4, k))
    for k in range(4):
        L = int(SR * (0.0006 + 0.0012 * k))
        ker = ctx.rng.standard_normal(L) * np.exp(-np.linspace(0, 7, L))
        sel = pick == k
        out += convolve(impulses(ctx, times[sel], amps[sel]), ker)
    out = dsp.highpass(out, hp, order=2)
    return dsp.peak(out, tone, 1.2, boost)


def _discharge(ctx, size=1.0):
    """Uma descarga ('tsak'): estalo largo com corpo no médio, não só agudo, e um baque curto embaixo, como um
    trovão de bolso."""
    g = sub(ctx, 0.12)
    click = dsp.highpass(g.noise("white"), 400) * dsp.perc(g.n, 0.0002, 0.003)
    body = dsp.bandpass(g.noise("pink"), ctx.rng.uniform(900, 1800), 0.8) * dsp.perc(g.n, 0.0005, 0.05 * size, 4)
    thump = dsp.lowpass(g.noise("white"), 250, 1.2) * dsp.perc(g.n, 0.001, 0.03 * size)
    return click * 1.0 + body * 2.2 + thump * 1.6


def _electric_soft(ctx, kind, intensity, style):
    """Estilos `estalo` e `chiado` do arco: sem zumbido tonal (o serrote em 110 Hz é o que lembra mosca),
    agudos mais contidos, silêncios entre as rajadas.
    - `estalo`: descargas secas com corpo e uma cama de estalinhos esparsos (eletricidade estática, bobina).
    - `chiado`: arco sustentado como solda: ruído médio que tremula de forma irregular (sem tom), zumbido de
      rede grave e baixinho por baixo, e uma descarga de vez em quando."""
    c = ctx.child("arco")
    if kind == "loop":
        strikes = c.events((2.2 if style == "estalo" else 1.2) * intensity)
        base = 0.06 if style == "estalo" else 0.55
        act = base + (1 - base) * bursts(c, strikes, lambda r, k: r.uniform(0.04, 0.18, k), 0.002, 3)
        act *= c.wander(1.5, 0.5, 1.0)
    elif kind == "burst":
        strikes = np.concatenate([[0.005], 0.06 + np.sort(c.rng.uniform(0, 0.45, 3))])
        act = bursts(c, strikes, lambda r, k: r.uniform(0.05, 0.16, k), 0.002, 3)
        act = np.maximum(act, dsp.curve(ctx, [(0, 0), (0.01, 0.7), (0.5, 0.35), (0.85, 0)]))
    else:
        strikes = np.array([0.004])
        act = bursts(c, strikes, 0.4, 0.001, 2.5)
    act = np.clip(act, 0, 1)
    rate = (380 if kind == "loop" else 900) if style == "estalo" else 700
    crack = _crackle(c, act ** 1.5, rate * intensity, hp=500, tone=2000, boost=1.5, cap=2.0)
    crack = dsp.lowpass(crack, 6500)
    snaps = np.zeros(ctx.n)
    sizes = c.per_event(strikes, lambda r, k: r.uniform(0.8, 1.3, k))
    gains = c.per_event(strikes, lambda r, k: r.uniform(0.4, 0.9, k))
    seeds = c.per_event(strikes, lambda r, k: r.integers(0, 1 << 31, k))
    for i, when in enumerate(strikes):
        ev = Ctx(0.01, seed=int(seeds[i]))
        c.place(snaps, when, _discharge(ev, sizes[i]), 1.0 if (i == 0 and kind != "loop") else gains[i])
    out = crack * 0.6 + snaps
    if style == "chiado":
        flick = np.clip(dsp.lowpass(c.noise("white"), 60) * 2.5 + 0.5, 0, 1.5)     # tremor sem período
        hiss = dsp.bandpass(c.noise("pink"), 1400 * c.wander(0.7, 0.85, 1.15), 0.7) * flick * act
        mains = (dsp.sine(c, 50) + 0.5 * dsp.sine(c, 100) + 0.2 * dsp.sine(c, 150)) * act * 0.12
        out += dsp.lowpass(hiss, 5500) * 0.9 + dsp.lowpass(mains, 300)
    out = dsp.lowpass(out, 8000, order=2)
    out /= np.abs(out).max() + 1e-9
    out = dsp.compress(out, -14, 3, 0.002, 0.06)
    return dsp.reverb(out, "open", 0.15, ctx.seed)


@recipe("electric_arc", {"burst": ("impact", 0.9, False), "loop": ("sustain", 4.0, True),
                         "strike": ("impact", 0.5, False)},
        styles={"anterior": {"style": "anterior"}, "estalo": {"style": "estalo"}, "chiado": {"style": "chiado"}},
        intensity=1.0, hum=110.0, style="estalo")
def electric_arc(ctx, kind="loop", intensity=1.0, hum=110.0, style="estalo"):
    """Arco elétrico. Estilos: `estalo` (descargas secas com corpo, estalinhos esparsos; padrão), `chiado`
    (arco sustentado de solda, tremor de ruído sem tom e zumbido de rede grave), `anterior` (rajadas densas com
    zumbido áspero em 110 Hz, a primeira versão: "mosca")."""
    if style != "anterior":
        return _electric_soft(ctx, kind, intensity, style)
    c = ctx.child("arco")
    if kind == "loop":
        strikes = c.events(3.2 * intensity)
        act = 0.25 + 0.75 * bursts(c, strikes, lambda r, k: r.uniform(0.05, 0.25, k), 0.002, 3)
        act *= c.wander(2.0, 0.6, 1.0)
    elif kind == "burst":
        strikes = np.concatenate([[0.005], 0.05 + np.sort(c.rng.uniform(0, 0.5, 4))])
        act = bursts(c, strikes, lambda r, k: r.uniform(0.06, 0.2, k), 0.002, 3)
        act = np.maximum(act, dsp.curve(ctx, [(0, 0), (0.01, 0.9), (0.5, 0.5), (0.85, 0)]))
    else:   # strike: uma descarga só
        strikes = np.array([0.004])
        act = bursts(c, strikes, 0.3, 0.001, 2.5)
    act = np.clip(act, 0, 1)
    crack = _crackle(c, act, 1100 * intensity)
    jitter = 1 + 0.05 * c.wander(9) + 0.02 * c.wander(40)
    f = hum * jitter
    buzz = dsp.saw(c, f) + 0.6 * dsp.square(c, f * 2.003, 0.3)
    crk_env = dsp.follow(crack, 0.001, 0.02)
    crk_env /= crk_env.max() + 1e-9
    buzz *= act * (0.4 + 0.6 * crk_env)
    buzz = dsp.soft(buzz * 0.8, 4)
    buzz = dsp.lowpass(dsp.bandpass(buzz, 1700, 0.9) + dsp.lowpass(buzz, 400) * 0.4, 6500)
    sizzle = dsp.lowpass(dsp.highpass(c.noise("white"), 4000), 9000) * act ** 2 * 0.25
    snaps = np.zeros(ctx.n)
    for when in strikes:
        g = sub(c, 0.06)
        click = g.noise("white") * dsp.perc(g.n, 0.0002, 0.004)
        thump = dsp.sine(g, 150 * np.exp(-g.t * 20)) * dsp.perc(g.n, 0.001, 0.03)
        c.place(snaps, when, dsp.highpass(click, 700) * 1.6 + thump * 0.8)
    out = crack * 0.5 + buzz * 0.55 + sizzle + snaps
    out = dsp.lowpass(out, 10500, order=2)
    out /= np.abs(out).max() + 1e-9                     # arco é denso: comprime os picos para o corpo aparecer
    out = dsp.compress(out, -16, 4, 0.002, 0.06)
    return dsp.reverb(out, "open", 0.12, ctx.seed)


@recipe("electric_hum", {"loop": ("ambient", 4.0, True)}, freq=60.0, harsh=0.5)
def electric_hum(ctx, kind="loop", freq=60.0, harsh=0.5):
    """Zumbido de carga parada: pilha de harmônicos com batimento lento e um fio de aspereza."""
    c = ctx.child("zumbido")
    out = np.zeros(ctx.n)
    for k in range(1, 12):
        det = 1 + 0.002 * c.rng.standard_normal()
        g = 1 / k ** (1.4 - 0.6 * harsh)
        out += dsp.sine(c, freq * k * det) * g * c.wander(0.4, 0.6, 1.0)
    out = dsp.soft(out * 0.6, 1 + 3 * harsh)
    out += dsp.bandpass(c.noise("white"), 2500, 1.5) * 0.04 * harsh
    return dsp.lowpass(out, 5000)


# ================================================================================================ trovão

@recipe("thunder_crack", {"near": ("impact", 3.0, False), "far": ("impact", 4.0, False)}, distance=0.2)
def thunder_crack(ctx, kind="near", distance=0.2):
    """Estouro de trovão: rasgo de estalos em 150 ms, estrondo grave que cai de tom, e a distância abafando."""
    distance = 0.8 if kind == "far" else distance
    c = ctx.child("trovão")
    tear = bursts(c, [0.0], 0.18, 0.001, 3)
    crack = _crackle(c, tear, 3000, hp=500, tone=1800) * 0.6
    sh = dsp.highpass(c.noise("white"), 800) * dsp.curve(ctx, [(0, 0), (0.003, 1), (0.15, 0.25), (0.5, 0)])
    boom = dsp.sine(c, 70 * np.exp(-np.clip(ctx.t, 0, None) * 2.5) + 30) * dsp.curve(
        ctx, [(0, 0), (0.02, 1), (0.6, 0.3), (ctx.seconds, 0)])
    roll = dsp.lowpass(c.noise("brown"), 220) * dsp.curve(ctx, [(0, 0), (0.1, 1), (ctx.seconds, 0)]) * 1.5
    roll *= c.wander(2.5, 0.3, 1.0) ** 2
    out = crack + sh * 0.5 + boom * 0.9 + roll
    out = dsp.lowpass(out, 9000 * (1 - distance) + 600)
    return dsp.reverb(out, "open", 0.25 + 0.2 * distance, ctx.seed)


@recipe("thunder_roll", {"roll": ("ambient", 5.0, False), "loop": ("ambient", 8.0, True)}, distance=0.6)
def thunder_roll(ctx, kind="roll", distance=0.6):
    """Trovão rolando ao longe: ronco grave em ondas irregulares."""
    c = ctx.child("rolo")
    bumps = c.wander(1.6, 0, 1) ** 3 + 0.3 * c.wander(6, 0, 1) ** 4
    out = dsp.lowpass(c.noise("brown"), 160 + 300 * (1 - distance), order=2) * bumps
    out += dsp.lowpass(c.noise("pink"), 900 * (1 - distance) + 200) * bumps ** 2 * 0.3
    if kind == "roll":
        out *= dsp.curve(ctx, [(0, 0.15), (0.3, 1), (ctx.seconds * 0.5, 0.6), (ctx.seconds, 0)])
    return dsp.reverb(out, "open", 0.3, ctx.seed)


# ================================================================================================ fogo

@recipe("fire_roar", {"loop": ("sustain", 4.0, True), "burst": ("impact", 1.6, False)}, size=1.0)
def fire_roar(ctx, kind="loop", size=1.0):
    """Rugido de fogo: turbulência grave (ar quente subindo) com lambidas no médio."""
    c = ctx.child("fogo")
    turb = c.wander(7, 0.3, 1.0) * c.wander(1.5, 0.6, 1.0)
    low = dsp.lowpass(c.noise("brown"), 180 / size ** 0.3, order=2) * (0.6 + 0.4 * turb)
    mid = dsp.bandpass(c.noise("pink"), 380 * c.wander(0.8, 0.8, 1.25), 1.1) * turb ** 2
    out = low + mid * 0.8 + dsp.lowpass(c.noise("pink"), 1500) * turb ** 3 * 0.25
    if kind == "burst":
        out *= dsp.curve(ctx, [(0, 0), (0.08, 1), (0.5, 0.6), (ctx.seconds, 0)])
        out += dsp.bandpass(c.noise("pink"), dsp.curve(ctx, [(0, 300), (0.3, 900), (1.2, 400)]), 1.5) * \
            dsp.curve(ctx, [(0, 0), (0.05, 1), (0.8, 0)]) * 0.8
    return out


@recipe("fire_crackle", {"loop": ("ambient", 4.0, True)}, density=8.0, dryness=0.6)
def fire_crackle(ctx, kind="loop", density=8.0, dryness=0.6):
    """Estalos de lenha e brasa: estouros curtos de corpo ressonante e chuvinha de faíscas."""
    c = ctx.child("brasa")
    out = np.zeros(ctx.n)
    for when, ev in c.scatter(density):
        g = sub(ev, 0.08)
        f = ev.rng.uniform(700, 3500)
        pop = dsp.bandpass(g.noise("white"), f, ev.rng.uniform(2, 6)) * dsp.perc(g.n, 0.0005, ev.rng.uniform(0.008, 0.03))
        c.place(out, when, pop, min(ev.rng.pareto(2.5) + 0.2, 3))
        for _ in range(int(ev.rng.integers(0, 4))):
            k = sub(ev, 0.01)
            c.place(out, when + ev.rng.uniform(0.005, 0.06),
                    dsp.highpass(k.noise("white"), 2500) * dsp.perc(k.n, 0.0002, 0.003), 0.3 * dryness)
    return dsp.lowpass(out, 10000)


# ================================================================================================ impacto, destroços, passagem

def _clatter(ctx, rate, level=1.0, falling=False):
    out = np.zeros(ctx.n)
    if falling:                                         # quiques cada vez mais próximos, como pedra caindo
        evs = [(float(w), ctx) for w in np.cumsum(0.25 * 0.72 ** np.arange(12))]
    else:
        evs = ctx.scatter(rate)
    for when, ev in evs:
        g = sub(ev, 0.08)
        f = ev.rng.uniform(300, 2500)
        knock = dsp.bandpass(g.noise("white"), f, ev.rng.uniform(5, 12)) * dsp.perc(g.n, 0.0008, ev.rng.uniform(0.015, 0.05))
        ctx.place(out, when, knock, ev.rng.uniform(0.3, 1.0) * level * 2.5)
    return out


@recipe("debris", {"clatter": ("impact", 2.0, False), "loop": ("ambient", 4.0, True)}, rate=10.0)
def debris(ctx, kind="clatter", rate=10.0):
    """Destroços: pedras e galhos batendo, cada batida com o próprio tom."""
    c = ctx.child("destroços")
    if kind == "clatter":
        out = _clatter(c, rate, falling=False) * dsp.curve(ctx, [(0, 1), (ctx.seconds, 0)])
        out += _clatter(ctx.child("queda"), 0, falling=True)
    else:
        out = _clatter(c, rate)
    return dsp.reverb(out, "open", 0.1, ctx.seed)


@recipe("impact_heavy", {"hit": ("impact", 1.8, False)}, weight=1.0)
def impact_heavy(ctx, kind="hit", weight=1.0):
    """Impacto pesado: baque grave que cai de tom, estalo de superfície e destroços assentando."""
    c = ctx.child("baque")
    t = np.clip(ctx.t, 0, None)
    thump = dsp.sine(c, (65 / weight ** 0.3) * (0.55 + 0.45 * np.exp(-t * 9))) * dsp.perc(ctx.n, 0.002, 0.5 * weight, 4)
    smack = dsp.lowpass(c.noise("white"), 1800) * dsp.perc(ctx.n, 0.0005, 0.06, 5)
    out = thump * 1.2 + smack * 0.8 + _clatter(ctx.child("pedras"), 0, 0.35, falling=True)
    return dsp.reverb(out, "open", 0.18, ctx.seed)


@recipe("whoosh", {"pass": ("impact", 0.9, False)}, speed=1.0, pitch=1.0)
def whoosh(ctx, kind="pass", speed=1.0, pitch=1.0):
    """Passagem rápida de ar: faixa estreita varrendo para cima e voltando, em forma de sino."""
    c = ctx.child("passa")
    T = ctx.seconds
    bell = dsp.curve(ctx, [(0, 0.12), (T * 0.55, 1), (T, 0)]) ** 1.5
    f = 300 * pitch + 1400 * pitch * speed * bell
    out = dsp.bandpass(c.noise("pink"), f, 2.5) * bell + dsp.lowpass(c.noise("pink"), 400) * bell * 0.4
    return out


@recipe("blade", {"swing": ("impact", 0.42, False), "thrust": ("impact", 0.3, False),
                  "shade": ("impact", 0.55, False), "hit": ("impact", 0.45, False),
                  "parry": ("impact", 0.6, False), "macula": ("impact", 0.5, False),
                  "scrape": ("impact", 1.4, False), "tear": ("impact", 0.8, False),
                  "glass_hum": ("impact", 1.0, False), "shatter": ("impact", 0.9, False),
                  "sheath": ("impact", 0.5, False)}, speed=1.0, weight=1.0)
def blade(ctx, kind="swing", speed=1.0, weight=1.0):
    """Golpes de espada (R5 do Campeão Caído). O corte no ar segue a lição do vento (o uivo vem de ressonâncias
    estreitas que derivam, não de um filtro só varrendo): três faixas estreitas sobem e descem num sino rápido, sobre
    um sopro largo e grave. `thrust`: mais curto e seco. `shade`: rouco, mais grave e lento, com um sussurro raspado.
    `hit`: aço entrando em gente de armadura, baque grave curto mais uma raspa, sem tinido. `parry`: aço contra aço
    contido (tinido inarmônico que apaga rápido, sem sino longo, passa-baixa). `macula`: chiado baixo e molhado por
    cima do acerto nas fases 2 e 3. Tudo com agudo contido: golpe se ouve toda hora."""
    c = ctx.child("lamina")
    T = ctx.seconds
    t = np.clip(ctx.t, 0, None)
    if kind in ("swing", "thrust", "shade"):
        peak_at = {"swing": 0.45, "thrust": 0.3, "shade": 0.55}[kind]
        bell = dsp.curve(ctx, [(0, 0.0), (T * peak_at, 1), (T, 0)]) ** (1.3 if kind != "thrust" else 2.0)
        base = {"swing": 420, "thrust": 560, "shade": 230}[kind] * speed
        pink = c.noise("pink")
        out = dsp.lowpass(pink, base * 1.3, 0.8) * bell * 0.7
        for k, (mult, q, g) in enumerate(((1.0, 9, 1.0), (1.55, 12, 0.6), (2.35, 16, 0.35))):
            drift = c.wander(0.8 + 0.3 * k, 0.94, 1.06)
            f = base * mult * drift * (0.65 + 0.7 * bell)
            out += dsp.bandpass(pink, f, q) * bell * g * 1.8
        if kind == "shade":
            rasp = dsp.bandpass(c.noise("white"), 1500 * c.wander(1.5, 0.85, 1.15), 3) * bell ** 2 * 0.35
            out = out + rasp + dsp.lowpass(c.noise("brown"), 120) * bell * 0.6
        return dsp.lowpass(dsp.highpass(out, 60), 6500)
    if kind == "hit":
        thump = dsp.sine(c, (95 / weight ** 0.3) * (0.6 + 0.4 * np.exp(-t * 14))) * dsp.perc(ctx.n, 0.002, 0.16, 5)
        body = dsp.lowpass(c.noise("pink"), 700) * dsp.perc(ctx.n, 0.001, 0.09, 4)
        scrape = dsp.bandpass(c.noise("white"), 2200 * c.wander(3.0, 0.9, 1.1), 2.5) * dsp.perc(ctx.n, 0.004, 0.07, 3)
        out = thump * 1.3 * weight + body * 0.9 + scrape * 0.35
        return dsp.highpass(dsp.reverb(dsp.lowpass(out, 7000), "open", 0.08, ctx.seed), 30)
    if kind == "parry":
        hit = dsp.lowpass(c.noise("white"), 3500) * dsp.perc(ctx.n, 0.0005, 0.03, 6)
        ring = np.zeros(ctx.n)
        f0 = 620 * c.rng.uniform(0.95, 1.05)
        for mult, g, d in ((1.0, 1.0, 0.22), (2.41, 0.5, 0.14), (3.93, 0.28, 0.09), (5.6, 0.14, 0.06)):
            ring += dsp.sine(c, f0 * mult) * dsp.perc(ctx.n, 0.001, d, 5) * g
        out = hit * 0.9 + ring * 0.55 + dsp.lowpass(c.noise("pink"), 400) * dsp.perc(ctx.n, 0.001, 0.08, 4) * 0.5
        return dsp.highpass(dsp.reverb(dsp.lowpass(out, 5500), "open", 0.12, ctx.seed), 30)
    if kind == "scrape":
        # aço raspando pedra: grão de ruído em faixa média com micro-trancos, subindo de tom e de volume até o fim
        env = dsp.curve(ctx, [(0, 0), (0.15, 0.35), (T * 0.85, 1), (T, 0)])
        grit = dsp.bandpass(c.noise("white"), 1100 * (0.8 + 0.5 * t / T) * c.wander(6.0, 0.9, 1.1), 3.5)
        jolt = 0.6 + 0.4 * c.wander(14.0, 0.0, 1.0)
        body = dsp.lowpass(c.noise("brown"), 220) * 0.7
        out = (grit * jolt + body) * env
        return dsp.highpass(dsp.lowpass(out, 6000), 40)
    if kind == "tear":
        # o rasgo: um corte no ar (como o swing, mais largo e rápido) e pedra rachando curta embaixo
        bell = dsp.curve(ctx, [(0, 0.0), (0.06, 1), (T, 0)]) ** 1.4
        pink = c.noise("pink")
        air = sum(dsp.bandpass(pink, 520 * m * c.wander(1.0, 0.95, 1.05) * (0.7 + 0.6 * bell), q) * g
                  for m, q, g in ((1.0, 8, 1.0), (1.6, 11, 0.6), (2.4, 14, 0.3))) * bell * 1.8
        crack = _clatter(ctx.child("pedra"), 0, 0.6, falling=True) * 0.8
        thud = dsp.sine(c, 70 * (0.6 + 0.4 * np.exp(-t * 12))) * dsp.perc(ctx.n, 0.003, 0.15, 4) * 0.8
        return dsp.highpass(dsp.reverb(dsp.lowpass(air + crack + thud, 6500), "open", 0.12, ctx.seed), 30)
    if kind == "glass_hum":
        # vidro vibrando, baixo: parciais inarmônicas com batimento, entrando devagar, sem ataque de sino
        env = dsp.curve(ctx, [(0, 0), (T * 0.3, 1), (T * 0.8, 0.8), (T, 0)])
        f0 = 330 * c.rng.uniform(0.96, 1.04)
        out = np.zeros(ctx.n)
        for m, g in ((1.0, 1.0), (2.32, 0.4), (4.1, 0.15)):
            out += (dsp.sine(c, f0 * m) + dsp.sine(c, f0 * m * 1.004)) * 0.5 * g
        out = out * env * (0.75 + 0.25 * c.wander(3.0, 0.0, 1.0))
        return dsp.highpass(dsp.lowpass(out + dsp.bandpass(c.noise("pink"), 900, 4) * env * 0.15, 4000), 40)
    if kind == "shatter":
        # estilhaço contido: estalo, chuva de cacos curtos que caem, um baque grave; sem sino longo
        snap = dsp.lowpass(c.noise("white"), 4500) * dsp.perc(ctx.n, 0.0005, 0.04, 6)
        shards = np.zeros(ctx.n)
        times = ctx.events(30, rate_curve=env_at(ctx, dsp.curve(ctx, [(0, 1), (T * 0.6, 0.3), (T, 0)])))
        for i, tt in enumerate(times):
            ev = ctx.child(f"caco{i}")
            f = ev.rng.uniform(1800, 3800)
            L = int(SR * ev.rng.uniform(0.02, 0.06))
            seg = np.sin(2 * np.pi * f * np.arange(L) / SR) * np.exp(-np.linspace(0, 6, L)) * ev.rng.uniform(0.2, 0.6)
            k0 = int(tt * SR)
            k1 = min(ctx.n, k0 + L)
            if k0 < ctx.n:
                shards[k0:k1] += seg[:k1 - k0]
        thud = dsp.sine(c, 90 * (0.6 + 0.4 * np.exp(-t * 15))) * dsp.perc(ctx.n, 0.002, 0.12, 4)
        return dsp.highpass(dsp.reverb(dsp.lowpass(snap + shards * 0.7 + thud, 6000), "open", 0.15, ctx.seed), 30)
    if kind == "sheath":
        # a lâmina corre na bainha (couro e aço, grão em faixa que sobe) e encaixa: estalo seco, madeira por baixo
        at = 0.17
        slide = dsp.curve(ctx, [(0, 0), (0.03, 0.5), (at - 0.01, 1), (at + 0.01, 0), (T, 0)])
        run = dsp.bandpass(c.noise("white"), 1500 + 1300 * np.clip(t / at, 0, 1), 3.0) * slide * 0.55
        k = np.clip(t - at, 0, None)
        on = (t >= at).astype(float)
        click = dsp.lowpass(c.noise("white"), 4200) * np.exp(-k * 170) * on
        wood = np.sin(2 * np.pi * 210 * k) * np.exp(-k * 38) * on
        steel = sum(np.sin(2 * np.pi * f * k) * g for f, g in ((1180, 1.0), (2710, 0.4))) * np.exp(-k * 30) * on
        out = run + click * 1.3 + wood * 0.8 + steel * 0.22
        return dsp.highpass(dsp.reverb(dsp.lowpass(out, 6000), "open", 0.14, ctx.seed), 60)
    # macula: chiado molhado que afunda, com estalinhos raros
    env = dsp.curve(ctx, [(0, 0), (0.03, 1), (T * 0.5, 0.5), (T, 0)])
    hiss = dsp.bandpass(c.noise("pink"), 900 * (1.2 - 0.5 * t / T), 1.4) * env
    low = dsp.lowpass(c.noise("brown"), 150) * env * 0.8
    pops = _crackle(ctx.child("estalos"), env * 0.6, 18, hp=500, tone=1400, boost=2.0, cap=1.5) * 0.25
    return dsp.highpass(dsp.lowpass(hiss + low + pops, 5000), 30)


@recipe("weapon", {"swing": ("impact", 0.4, False), "thrust": ("impact", 0.28, False),
                   "slash": ("impact", 0.4, False), "chop": ("impact", 0.45, False),
                   "blunt": ("impact", 0.5, False), "pierce": ("impact", 0.35, False),
                   "heavy": ("impact", 0.8, False), "quake": ("impact", 1.2, False)}, pitch=1.0, weight=1.0, edge=1.0)
def weapon(ctx, kind="swing", pitch=1.0, weight=1.0, edge=1.0):
    """Armas do jogador (docs/COMBATE_CORPO_A_CORPO.md 15.8). Tocam a cada golpe: curtas, graves, agudo contido.
    No ar: `swing` (arco) e `thrust` (estocada); `pitch` sobe na arma leve, `edge` é o fio (0 = cabeça de maça, só
    sopro). No alvo: `slash` (o fio abre e corre), `chop` (crava: estalo seco e madeira), `blunt` (surdo, sem fio),
    `pierce` (furo curto e a volta da ponta), `heavy` (corte pesado), `quake` (o chão cede)."""
    c = ctx.child("arma")
    T = ctx.seconds
    t = np.clip(ctx.t, 0, None)
    if kind in ("swing", "thrust"):
        at = T * (0.36 if kind == "swing" else 0.22)
        bell = dsp.curve(ctx, [(0, 0.05), (at, 1), (T, 0)]) ** (1.5 if kind == "swing" else 2.2)
        pink = c.noise("pink")
        base = 430 * pitch
        out = dsp.lowpass(pink, base * 1.2, 0.8) * bell * (0.6 + 0.5 * weight)
        for k, (mult, q, g) in enumerate(((1.0, 6, 1.0), (1.6, 9, 0.55), (2.5, 12, 0.25))):
            f = base * mult * c.wander(1.0 + 0.3 * k, 0.94, 1.06) * (0.6 + 0.6 * bell)
            out += dsp.bandpass(pink, f, q) * bell * g * 1.7 * edge
        return dsp.lowpass(dsp.highpass(out, 60), 5500)

    def thump(f0, decay, drop=14.0):
        f = f0 * pitch * c.rng.uniform(0.95, 1.05)
        return dsp.sine(c, f * (0.55 + 0.45 * np.exp(-t * drop))) * dsp.perc(ctx.n, 0.002, decay, 5)

    def body(cut, decay):
        return dsp.lowpass(c.noise("pink"), cut * pitch) * dsp.perc(ctx.n, 0.001, decay, 4)

    def rip(f0, f1, length, rough=0.5):
        # pano e couro abrindo: ruído em faixa que desce, com micro-trancos (não é chiado liso)
        env = dsp.curve(ctx, [(0, 0.3), (0.012, 1), (length, 0)]) ** 1.6
        f = (f1 + (f0 - f1) * np.exp(-t * 3.5 / length)) * pitch
        grain = 1 - rough + rough * c.wander(70.0, 0.0, 1.6)
        return dsp.bandpass(c.noise("white"), f, 1.8) * env * grain

    def blend(wet, *parts):
        # cada camada entra com a energia pedida: ruído filtrado sai fraco, e somado cru o grave comia o golpe inteiro
        # (na caixa pequena não sobrava nada). O jogo põe ~40% da energia do acerto abaixo de 120 Hz.
        x = sum(p / (np.sqrt(np.sum(p ** 2)) + 1e-9) * g ** 0.5 for p, g in parts)
        x = dsp.soft(x / (np.abs(x).max() + 1e-9), 2.2)
        return dsp.highpass(dsp.reverb(dsp.lowpass(x, 6000), "open", wet, ctx.seed), 40)

    if kind == "slash":
        return blend(0.07, (thump(105, 0.13), 0.35 * weight), (body(650, 0.08), 0.3), (rip(1900, 750, 0.15), 0.35 * edge))
    if kind == "chop":
        knock = dsp.bandpass(c.noise("white"), 290 * pitch, 3) * dsp.perc(ctx.n, 0.0006, 0.09, 5)
        snap = dsp.lowpass(c.noise("white"), 2600) * dsp.perc(ctx.n, 0.0005, 0.022, 6)
        return blend(0.07, (thump(82, 0.18), 0.35 * weight), (knock, 0.38), (snap, 0.12),
                     (rip(1100, 500, 0.09), 0.15 * edge))
    if kind == "blunt":
        bone = dsp.bandpass(c.noise("white"), 360 * pitch, 4) * dsp.perc(ctx.n, 0.001, 0.07, 5)
        return blend(0.09, (thump(72, 0.24, 11), 0.45 * weight), (body(420, 0.11), 0.3), (bone, 0.25))
    if kind == "pierce":
        snap = dsp.lowpass(c.noise("white"), 3000) * dsp.perc(ctx.n, 0.0005, 0.016, 6)
        # a ponta saindo: sucção curta que abre, longe do "plim"
        back = dsp.curve(ctx, [(0, 0), (0.07, 0), (0.12, 1), (0.2, 0)])
        pull = dsp.bandpass(c.noise("pink"), (420 + 350 * back) * pitch, 3) * back
        return blend(0.07, (thump(125, 0.09, 20), 0.3 * weight), (snap, 0.25), (body(800, 0.05), 0.3), (pull, 0.15))
    if kind == "heavy":
        tail = dsp.lowpass(c.noise("brown"), 170) * dsp.perc(ctx.n, 0.004, 0.4, 4)
        return blend(0.14, (thump(66, 0.36, 9), 0.42 * weight), (body(600, 0.13), 0.28),
                     (rip(1700, 520, 0.24), 0.25 * edge), (tail, 0.08))
    # quake: a pancada, o chão cedendo e torrões que assentam
    crack = dsp.bandpass(c.noise("white"), 480 * pitch, 1.6) * dsp.perc(ctx.n, 0.001, 0.14, 5)
    stones = dsp.lowpass(_clatter(ctx.child("torroes"), 0, 1.0, falling=True), 1800)
    return blend(0.16, (thump(52, 0.6, 7), 0.5 * weight), (body(380, 0.2), 0.25), (crack, 0.17), (stones, 0.0008))


@recipe("iai", {"inhale": ("impact", 0.44, False), "cut": ("impact", 2.4, False),
                "weight": ("impact", 3.4, False), "boom": ("impact", 3.8, False)})
def iai(ctx, kind="cut"):
    """O corte único do Campeão (o clímax da luta: pode ser grande, toca a cada 25 s). `inhale`: o ar puxado para ele,
    ao contrário, cortado seco. `cut`: estalo, a lâmina dando a volta (o ar passa e volta, abafando) e aço escuro que
    fica soando. `weight`: toca junto com o corte (em arquivo próprio: somados passam do teto de um só), queda grave e um
    acorde em Ré, o tom da caixinha, sujo por uma segunda menor. `boom`: o peso que chega
    depois: dois baques, o chão rachando e caindo, a sala inteira respondendo."""
    c = ctx.child("iai")
    T = ctx.seconds
    t = np.clip(ctx.t, 0, None)
    drop = lambda f0, f1, k: dsp.sine(c, f1 + (f0 - f1) * np.exp(-t * k))
    if kind == "inhale":
        up = np.clip(t / (T - 0.03), 0, 1)
        env = up ** 2.6 * (t < T - 0.03)
        air = dsp.bandpass(c.noise("pink"), 260 + 1500 * up ** 2, 2.0) * 2.0
        low = dsp.sine(c, 40 + 45 * up ** 2) * 0.9
        metal = sum(dsp.sine(c, f) * g for f, g in ((587, 0.12), (622, 0.10), (1180, 0.05)))
        return dsp.lowpass((air + low + metal) * env, 5500)
    if kind == "cut":
        snap = dsp.lowpass(c.noise("white"), 5200) * dsp.perc(ctx.n, 0.0004, 0.03, 6)
        tear = dsp.bandpass(c.noise("pink"), 500 + 3200 * np.exp(-t * 16), 1.3) * dsp.perc(ctx.n, 0.001, 0.28, 4) * 3.4
        # a volta: o ar passa por quem ouve e some atrás, duas vezes, cada vez mais longe e mais abafado
        turn = np.zeros(ctx.n)
        for when, f, g in ((0.10, 900, 1.0), (0.30, 620, 0.6), (0.54, 430, 0.35)):
            bell = np.exp(-((t - when) / 0.055) ** 2)
            turn += dsp.bandpass(c.noise("pink"), f * (0.8 + 0.5 * bell), 3.0) * bell * g * 2.6
        # aço escuro: parciais inarmônicas graves, com batimento, apagando devagar; nada de sino agudo
        steel = np.zeros(ctx.n)
        for f, g, d in ((293.7, 1.0, 1.9), (296.1, 0.8, 1.7), (702, 0.5, 1.2), (1174, 0.32, 0.8), (1983, 0.14, 0.45)):
            steel += dsp.sine(c, f) * dsp.perc(ctx.n, 0.002, d, 3) * g
        out = dsp.soft((snap * 1.6 + tear + turn + steel * 0.36) * 1.1, 1.8)
        return dsp.highpass(dsp.lowpass(dsp.reverb(out, "cave", 0.16, ctx.seed), 8000), 120)
    if kind == "weight":
        sub_ = drop(160, 42, 9) * dsp.perc(ctx.n, 0.001, 0.75, 3) * 1.5
        hit = dsp.lowpass(c.noise("pink"), 420) * dsp.perc(ctx.n, 0.0008, 0.2, 4) * 2.4
        # o acorde: Ré, Mi bemol e Lá graves, serra abafada que abre e fecha
        chord = sum(dsp.saw(c, f * k) * g for f, g in ((73.4, 1.0), (77.8, 0.55), (110.0, 0.6)) for k in (0.997, 1.004))
        chord = dsp.lowpass(chord, 160 + 1100 * np.exp(-t * 3.2), 0.9) * dsp.perc(ctx.n, 0.006, 1.9, 2.5) * 0.5
        out = dsp.soft(sub_ + hit + chord * 1.3, 1.6)
        return dsp.highpass(dsp.lowpass(dsp.reverb(out, "cave", 0.2, ctx.seed), 3500), 28)
    out = np.zeros(ctx.n)
    for when, f0, g in ((0.0, 130, 1.0), (0.14, 92, 0.7)):
        h = sub(c, T - when)
        ht = np.arange(h.n) / SR
        thump = np.sin(2 * np.pi * np.cumsum(38 + (f0 - 38) * np.exp(-ht * 13)) / SR) * dsp.perc(h.n, 0.002, 0.6, 4)
        slam = dsp.bandpass(h.noise("pink"), 260, 0.8) * dsp.perc(h.n, 0.001, 0.22, 4) * 3.0
        split = dsp.lowpass(h.noise("white"), 2600) * dsp.perc(h.n, 0.0005, 0.045, 5)
        ctx.place(out, when, thump * 1.5 + slam + split * 1.2, g)
    crack = _clatter(ctx.child("racha"), 34, 1.0) * dsp.curve(ctx, [(0, 1), (0.35, 0.8), (1.6, 0.0), (T, 0)])
    fall = _clatter(ctx.child("cai"), 0, 0.8, falling=True)
    rumble = dsp.lowpass(c.noise("brown"), 140) * dsp.curve(ctx, [(0, 0.3), (0.2, 1), (1.4, 0.15), (T, 0)]) * 0.35
    out = dsp.soft(out + (crack + fall) * 1.1 + rumble, 1.4)
    return dsp.highpass(dsp.lowpass(dsp.reverb(out, "cave", 0.16, ctx.seed), 6500), 28)


@recipe("ore", {"mine": ("impact", 1.4, False)}, pitch=1.0, ring=0.25, crumble=1.0, partials=(1.0, 2.76, 5.4))
def ore(ctx, kind="mine", pitch=1.0, ring=0.25, crumble=1.0, partials=(1.0, 2.76, 5.4)):
    """Minério picado: dois golpes de picareta (estalo seco mais tinido inarmônico que apaga em `ring` s) e a pedra
    esfarelando e caindo. Ferro: tinido curto e metálico. Cristal: parciais de vidro e `ring` maior."""
    c = ctx.child("minerio")
    out = np.zeros(ctx.n)
    for when, gain in ((0.0, 1.0), (0.2, 0.7)):
        g = sub(c, ring * 3 + 0.2)
        f0 = 1300 * pitch * c.rng.uniform(0.94, 1.08)
        tone = np.zeros(g.n)
        for i, ratio in enumerate(partials):
            tone += dsp.sine(g, f0 * ratio) * dsp.perc(g.n, 0.0004, ring / (1 + 0.6 * i), 3) * (0.6 / (1 + i))
        tick = dsp.highpass(g.noise("white"), 2200) * dsp.perc(g.n, 0.0003, 0.01, 4)
        body = dsp.lowpass(g.noise("white"), 900) * dsp.perc(g.n, 0.0005, 0.05, 4)
        ctx.place(out, when, tone * 0.9 + tick * 0.7 + body * 0.6, gain)
    t = np.clip(ctx.t, 0, None)
    out += dsp.sine(c, 75 * (0.6 + 0.4 * np.exp(-t * 10))) * dsp.perc(ctx.n, 0.002, 0.2, 4) * 0.5
    out += _clatter(ctx.child("esfarela"), 0, 0.5 * crumble, falling=True)
    return dsp.reverb(out, "open", 0.15, ctx.seed)


# ================================================================================================ magia e água

@recipe("magic_shimmer", {"burst": ("impact", 1.6, False), "loop": ("ambient", 4.0, True)}, brightness=1.0)
def magic_shimmer(ctx, kind="burst", brightness=1.0):
    """Brilho mágico: sininhos de FM em notas próximas, com faísca fina e sala curta."""
    c = ctx.child("brilho")
    out = np.zeros(ctx.n)
    scale = [0, 2, 4, 7, 9, 12, 14, 16]
    rate = 14 if kind == "burst" else 5
    curve = (lambda t: max(0.0, 1 - t / (ctx.seconds * 0.7))) if kind == "burst" else None
    for when, ev in c.scatter(rate, rate_curve=curve):
        g = sub(ev, 0.6)
        f = 880 * brightness * 2 ** (scale[int(ev.rng.integers(len(scale)))] / 12)
        bell = dsp.fm(g, f, 3.5, 2.0 * np.exp(-g.t * 8)) * dsp.perc(g.n, 0.002, 0.4, 5)
        c.place(out, when, bell, ev.rng.uniform(0.2, 0.6))
    out += dsp.bandpass(c.noise("white"), 6000, 2) * 0.05 * (dsp.curve(ctx, [(0, 1), (ctx.seconds, 0)])
                                                              if kind == "burst" else 1)
    return dsp.reverb(out, "room", 0.3, ctx.seed)


@recipe("water_splash", {"splash": ("impact", 1.4, False)}, size=1.0)
def water_splash(ctx, kind="splash", size=1.0):
    """Respingo de água: o tapa do impacto e gotinhas com o tom subindo rápido (aqui o 'plim' é certo)."""
    c = ctx.child("água")
    out = dsp.lowpass(c.noise("white"), 2500) * dsp.perc(ctx.n, 0.002, 0.12 * size, 4)
    for when in c.events(25, rate_curve=lambda t: max(0.0, 1 - t / 0.9)):
        g = sub(c, 0.08)
        f0 = c.rng.uniform(600, 1800) / size ** 0.3
        drop = dsp.sine(g, f0 * (1 + 3 * g.t / 0.08)) * dsp.perc(g.n, 0.001, 0.03)
        c.place(out, when, drop, c.rng.uniform(0.1, 0.4))
    return dsp.reverb(out, "open", 0.12, ctx.seed)


def _drop(ev, f0, size=1.0):
    """Uma gota caindo na água: bolha que ressoa (Minnaert) com o tom subindo depressa, ataque de tapa curto."""
    g = sub(ev, 0.09 * size)
    t = np.clip(g.t, 0, None)
    chirp = f0 * (1 + ev.rng.uniform(1.5, 3.5) * t / (0.09 * size))
    tone = dsp.sine(g, chirp) * dsp.perc(g.n, 0.0006, ev.rng.uniform(0.018, 0.04) * size, 3)
    tap = dsp.bandpass(g.noise("white"), f0 * 2.2, 2) * dsp.perc(g.n, 0.0003, 0.004)
    return tone + tap * 0.4


@recipe("water", {"shot": ("impact", 0.7, False), "loop": ("sustain", 2.0, True),
                  "splash": ("impact", 1.4, False)},
        pressure=1.0, size=1.0)
def water(ctx, kind="splash", pressure=1.0, size=1.0):
    """Água sob pressão (o Jato d'Água): `shot` (o jato saindo: chiado de pressão que abre num jorro, com o baque
    da água deslocada embaixo), `loop` (água correndo no ar: jorro de ruído com turbulência lenta e gorgolejo fino) e
    `splash` (o tapa no alvo, a folha d'água se abrindo e as gotas voltando). Água tem tom subindo rápido e agudo
    nas gotas (o oposto da lama); o corpo é ruído, não seno."""
    c = ctx.child("água")
    if kind == "shot":
        #  chiado de pressão: duas faixas (a de cima some primeiro: o "tch" que abre no "sss")
        hiss = (dsp.bandpass(c.noise("white"), 5200 * pressure, 1.2) * dsp.perc(ctx.n, 0.002, 0.07, 4) * 0.7
                + dsp.bandpass(c.noise("white"), 2600 * pressure, 0.9) * dsp.perc(ctx.n, 0.006, 0.18, 3))
        gush = dsp.lowpass(c.noise("pink"), 900, order=2) * dsp.perc(ctx.n, 0.012, 0.22, 3)
        thud = dsp.lowpass(c.noise("brown"), 160, order=2) * dsp.perc(ctx.n, 0.003, 0.09, 4)
        out = hiss * 0.9 + gush * 1.2 + thud * 1.1
        for when, ev in c.scatter(30, end=0.35):
            ctx.place(out, when + 0.02, _drop(ev, ev.rng.uniform(1400, 3000) / size ** 0.3, 0.8),
                      ev.rng.uniform(0.04, 0.16))
        return dsp.reverb(dsp.highpass(out, 50), "open", 0.08, ctx.seed)
    if kind == "loop":
        surge = c.wander(1.3, 0.6, 1.0) * c.wander(5.0, 0.8, 1.0)
        rush = dsp.lowpass(c.noise("pink"), 1400 * pressure, order=2) * surge
        sheen = dsp.bandpass(c.noise("white"), 4200 * pressure, 1.4) * surge ** 2 * 0.35
        out = rush + sheen
        for when, ev in c.scatter(14 * pressure):
            out_drop = _drop(ev, ev.rng.uniform(900, 2200) / size ** 0.3, 0.7)
            ctx.place(out, when, out_drop, ev.rng.uniform(0.05, 0.14))
        return dsp.highpass(out, 70)
    # splash
    slap = dsp.lowpass(c.noise("white"), 3200) * dsp.perc(ctx.n, 0.0008, 0.035 * size, 5)
    body = dsp.bandpass(c.noise("pink"), 1100 / size ** 0.25, 0.8) * dsp.perc(ctx.n, 0.004, 0.28 * size, 2.5)
    low = dsp.lowpass(c.noise("brown"), 220, order=2) * dsp.perc(ctx.n, 0.002, 0.12 * size, 4)
    out = slap * 1.3 + body * 1.0 + low * 0.9
    for when, ev in c.scatter(26, start=0.03, end=0.5):
        ctx.place(out, when, _drop(ev, ev.rng.uniform(1000, 2600) / size ** 0.3), ev.rng.uniform(0.08, 0.3))
    for when, ev in c.scatter(14, start=0.25, end=1.1, rate_curve=lambda q: max(0.0, 1 - (q - 0.25) / 0.85)):
        ctx.place(out, when, _drop(ev, ev.rng.uniform(1300, 3200) / size ** 0.3, 0.8), ev.rng.uniform(0.03, 0.12))
    return dsp.reverb(dsp.highpass(out, 40), "open", 0.12, ctx.seed)


def _glass(ev, f0, length=0.5, index=3.0):
    """Um tinido de cristal: FM com índice que cai, ataque duro, sem cauda de sino. Índice menor = menos parciais
    agudos (mais vidro grosso que cristal fino)."""
    g = sub(ev, length)
    return dsp.fm(g, f0, 2.76, index * np.exp(-g.t * 20)) * dsp.perc(g.n, 0.0008, length * 0.5, 5)


@recipe("arcane", {"shot": ("impact", 0.6, False), "loop": ("sustain", 2.0, True),
                   "hit": ("impact", 1.0, False), "hum": ("sustain", 2.0, True)}, brightness=1.0, soft=0.0)
def arcane(ctx, kind="hit", brightness=1.0, soft=0.0):
    """Arcano (Projétil Arcano): cristal frio e geométrico, nada de chiado (o elétrico foi reprovado). `shot` (a
    centelha saindo: um tinido que sobe rápido e um estalo seco), `loop` (zumbido fino de dois tons em batimento
    lento, quase um cristal ressoando, com brilho raro) e `hit` (o estalo, a runa se abrindo em tinidos de notas
    próximas e uma nota grave curta no corpo); `hum` (zumbido de fundo para o que dura segundos no jogador: dois
    senos graves em quinta, respiração lenta, nada acima de ~900 Hz e nenhum tinido; é a versão discreta do `loop`).
    `soft` (0 a 1; o Projétil repintado da C4 usa 1, depois de o usuário achar o cristal estridente): tinidos mais
    graves e com menos parciais, estalo virando "toc" abafado, filtro final mais fechado. 0 = o som de antes."""
    c = ctx.child("arcano")
    k = 1.0 - 0.45 * soft                       # tom dos tinidos
    idx = 3.0 * (1.0 - 0.65 * soft)             # índice da FM (parciais agudos)
    top = 8000 - 4800 * soft                    # filtro final

    def snap(lo_hp, dur, decay=5):
        """O estalo seco: ruído agudo (soft 0) ou um toc abafado (soft 1)."""
        noise = c.noise("white")
        if soft > 0:
            noise = dsp.lowpass(dsp.highpass(noise, 250), 1600 + (lo_hp - 1600) * (1 - soft))
        else:
            noise = dsp.highpass(noise, lo_hp)
        return noise * dsp.perc(ctx.n, 0.0005, dur * (1 + soft), decay)

    if kind == "hum":
        sec = ctx.seconds
        snap = lambda f: round(f * sec) / sec           # ciclos inteiros por laço: sem estalo na emenda
        f1 = snap(165 * brightness)
        breathe = 0.7 + 0.3 * c.wander(0.8, 0.0, 1.0)
        out = (dsp.sine(ctx, f1) * 0.6 + dsp.sine(ctx, snap(f1 * 1.5)) * 0.22 * breathe
               + dsp.sine(ctx, snap(f1 * 2)) * 0.08)
        out = out * (0.8 + 0.2 * c.wander(1.5, 0.0, 1.0))
        return dsp.lowpass(out, 900) * 0.5
    if kind == "shot":
        g = sub(c, 0.2)
        rise = 1.8 * (1 - 0.6 * soft)
        chirp = dsp.sine(g, 1400 * k * brightness * (1 + rise * np.clip(g.t, 0, 0.09) / 0.09)) * dsp.perc(g.n, 0.001, 0.05, 4)
        out = np.zeros(ctx.n)
        c.place(out, 0.0, chirp, 0.5)
        c.place(out, 0.0, _glass(c, 2600 * k * brightness, 0.3, idx), 0.55)
        if soft > 0:                            # corpo: um sopro grave curto por baixo do tinido
            body = dsp.sine(g, 320 * (1 - 0.3 * np.clip(g.t / 0.08, 0, 1))) * dsp.perc(g.n, 0.002, 0.07, 4)
            c.place(out, 0.0, body, 0.45 * soft)
        tick = snap(3000, 0.012) * 0.25
        return dsp.lowpass(dsp.reverb(out + tick, "room", 0.12, ctx.seed), top, order=2)
    if kind == "loop":
        sec = ctx.seconds
        snap = lambda f: round(f * sec) / sec           # ciclos inteiros por laço: sem estalo na emenda
        f1, f2 = snap(1180 * brightness), snap(1180 * brightness * 1.5) + 1.0 / sec
        beat = 0.65 + 0.35 * c.wander(1.5, 0.0, 1.0)
        out = (dsp.sine(ctx, f1) * 0.5 + dsp.sine(ctx, f2) * 0.35 * beat
               + dsp.fm(ctx, snap(f1 * 2), 1.0, 0.6 * beat) * 0.12)
        out = out * (0.7 + 0.3 * c.wander(3.0, 0.0, 1.0))
        for when, ev in c.scatter(2.0):
            c.place(out, when, _glass(ev, 3000 * k * 2 ** (int(ev.rng.integers(0, 5)) / 12), 0.25, idx), 0.1)
        return dsp.lowpass(out, 6500 - 3500 * soft) * 0.5
    #  hit
    out = np.zeros(ctx.n)
    c.place(out, 0.0, _glass(c, 1900 * k * brightness, 0.45, idx), 0.9)
    snap_ = snap(2500, 0.02)
    thump = dsp.sine(ctx, 150 * (1 - 0.35 * np.clip(ctx.t / 0.1, 0, 1))) * dsp.perc(ctx.n, 0.002, 0.11, 4)
    out += snap_ * 0.3 + thump * (0.5 + 0.3 * soft)
    scale = [0, 3, 7, 10, 12, 15]
    for when, ev in c.scatter(16, start=0.02, end=0.6, rate_curve=lambda q: max(0.0, 1 - q / 0.6)):
        f = 1400 * k * brightness * 2 ** (scale[int(ev.rng.integers(len(scale)))] / 12)
        c.place(out, when, _glass(ev, f, 0.3, idx), ev.rng.uniform(0.1, 0.35))
    return dsp.lowpass(dsp.reverb(dsp.highpass(out, 60), "room", 0.18, ctx.seed), top, order=2)


# ================================================================================================ chefe: o Campeão Caído

# A canção de ninar (original): ré menor, 3/4, 24 tempos. (semitons acima de ré 4, tempos)
LULLABY = [(7, 1), (5, 1), (3, 1), (2, 2), (0, 1), (3, 1), (5, 1), (7, 1), (5, 3),
           (10, 1), (8, 1), (7, 1), (5, 2), (3, 1), (2, 1), (3, 1), (0, 1), (0, 3)]
LULLABY_BEATS = sum(b for _, b in LULLABY)
D4 = 293.66
# as 6 notas do Iai: a frase final, descendo (a sexta é o corte)
IAI_NOTES = [7, 5, 3, 2, 0, -5]


def _comb_note(ctx, f, length=2.2, bright=1.0, detune_cents=0.0):
    """Uma lâmina de caixinha de música: parciais quase harmônicas (pente de metal) que apagam rápido no agudo e
    devagar no grave, com o estalo do pino."""
    g = sub(ctx, length)
    f = f * 2 ** (detune_cents / 1200)
    out = np.zeros(g.n)
    for ratio, amp, decay in ((1.0, 1.0, 1.6), (2.0, 0.25 * bright, 0.7), (3.93, 0.35 * bright, 0.35),
                              (8.6, 0.12 * bright, 0.12)):
        out += dsp.sine(g, f * ratio) * dsp.perc(g.n, 0.0015, decay * length / 2.2, 3.0) * amp
    pin = dsp.highpass(g.noise("white"), 3000) * dsp.perc(g.n, 0.0003, 0.006, 4) * 0.25
    return out + pin


def _melody(ctx, beat, notes, detune=0.0, drop=(), sag=0.0, bright=1.0, gain=0.5):
    """Toca a canção no contexto (em laço, repetida a cada período). drop: índices de notas que faltam; sag: quanto o
    tom afunda (cents) no meio da volta e volta no fim (a mola gasta); detune: oscilação de afinação (cents)."""
    out = np.zeros(ctx.n)
    period = ctx.seconds
    t = 0.0
    starts = []
    for i, (deg, beats) in enumerate(notes):
        starts.append((t, i, deg, beats))
        t += beats * beat
    c = ctx.child("afinação")
    wob = c.rng.uniform(-1, 1, len(notes))
    for k in ((-1, 0, 1) if ctx.loop else (0,)):
        for t0, i, deg, beats in starts:
            if i in drop:
                continue
            u = t0 / period
            cents = detune * wob[i] - sag * math.sin(math.pi * u)
            note = _comb_note(ctx, D4 * 2 ** (deg / 12), length=max(1.2, beats * beat * 1.6), bright=bright,
                              detune_cents=cents)
            ctx.place(out, t0 + k * period, note, gain)
    return out


@recipe("music_box", {"phase1": ("ambient", LULLABY_BEATS * 0.40, True),
                      "phase2": ("ambient", LULLABY_BEATS * 0.48, True),
                      "phase3": ("ambient", LULLABY_BEATS * 0.54, True),
                      "note": ("impact", 2.4, False),
                      "finale": ("sustain", LULLABY_BEATS * 0.45 + 2.5, False)}, degree=0)
def music_box(ctx, kind="phase1", degree=0):
    """A canção das crianças numa caixinha de música, o tema da luta do Campeão. phase1: quase limpa, num salão vazio;
    phase2: a mola gasta (desafina, mais lenta, uma corda grave por baixo); phase3: faltam notas (a memória comida),
    o tom afunda no meio da volta, batimento grave; note: uma nota só (o Iai); finale: a frase inteira, limpa, e para."""
    if kind == "note":
        x = _comb_note(ctx, D4 * 2 ** (degree / 12), 2.4)
        out = np.zeros(ctx.n)
        ctx.place(out, 0.0, x, 0.8)
        return dsp.reverb(out, "cave", 0.45, ctx.seed)
    if kind == "finale":
        out = _melody(ctx, 0.45, LULLABY, gain=0.55)
        return dsp.reverb(out, "room", 0.35, ctx.seed)
    if kind == "phase1":
        out = _melody(ctx, 0.40, LULLABY, gain=0.45)
        return dsp.reverb(out, "cave", 0.40, ctx.seed)
    if kind == "phase2":
        out = _melody(ctx, 0.48, LULLABY, detune=22, sag=12, bright=0.8, gain=0.45)
        drone = dsp.lowpass(dsp.saw(ctx.child("corda"), D4 / 4), 300) * 0.06
        drone *= 0.7 + 0.3 * ctx.lfo(1 / ctx.seconds * 3, 0.0, 0, 1)
        return dsp.reverb(out + drone, "cave", 0.45, ctx.seed)
    # phase3: notas que faltam, afundando, coração grave
    drop = {2, 5, 9, 13, 16}
    out = _melody(ctx, 0.54, LULLABY, detune=30, drop=drop, sag=60, bright=0.6, gain=0.42)
    beats = np.arange(-2 * ctx.seconds, 2 * ctx.seconds, 1.08)
    for t0 in beats:
        ctx.place(out, float(t0), _thump(ctx, 1.0), 0.35)
        ctx.place(out, float(t0) + 0.26, _thump(ctx, 0.7), 0.25)
    return dsp.reverb(out, "cave", 0.5, ctx.seed)


def _thump(ctx, weight):
    g = sub(ctx, 0.35)
    f = 52 * (0.7 + 0.3 * np.exp(-g.t * 18))
    return dsp.sine(g, f) * dsp.perc(g.n, 0.004, 0.18, 3) * weight +         dsp.lowpass(g.noise("brown"), 150) * dsp.perc(g.n, 0.002, 0.05, 4) * 0.3 * weight


@recipe("heartbeat", {"beat": ("impact", 0.9, False)}, weight=1.0)
def heartbeat(ctx, kind="beat", weight=1.0):
    """Coração grave: lub-dub."""
    out = np.zeros(ctx.n)
    ctx.place(out, 0.0, _thump(ctx, weight), 0.9)
    ctx.place(out, 0.26, _thump(ctx, 0.7 * weight), 0.6)
    return out


@recipe("whisper_rev", {"swell": ("impact", 0.75, False), "layers": ("sustain", 2.6, False)}, voices=1)
def whisper_rev(ctx, kind="swell", voices=1):
    """Sussurro ao contrário que cresce e corta seco (a telegrafia da sombra): sílabas de ruído em formantes de vogal
    que trocam, mais uma respiração; desenhado para a frente e invertido. "layers": várias vozes desencontradas."""
    n_voices = voices if kind == "swell" else 4
    out = np.zeros(ctx.n)
    for v in range(n_voices):
        c = ctx.child(f"voz{v}")
        T = ctx.seconds * (1 if kind == "swell" else c.rng.uniform(0.5, 0.9))
        g = sub(c, T)
        breath = dsp.bandpass(g.noise("pink"), 1800, 0.8) * 0.4
        vowels = [(700, 1200), (400, 2000), (300, 900), (550, 1700)]
        syl = np.zeros(g.n)
        k = 0
        step = 0.09
        t = 0.0
        while t < T:
            f1, f2 = vowels[int(c.rng.integers(len(vowels)))]
            a = sub(c, step * 1.6)
            nz = a.noise("white")
            s_ = (dsp.bandpass(nz, f1, 6) + 0.7 * dsp.bandpass(nz, f2, 8)) * dsp.perc(a.n, 0.01, step, 2)
            g.place(syl, t, s_, c.rng.uniform(0.5, 1.0))
            t += step * c.rng.uniform(0.7, 1.3)
            k += 1
        x = (breath + syl * 1.6) * dsp.perc(g.n, 0.002, T * 0.9, 1.5)
        x = x[::-1]                                       # ao contrário: cresce e corta
        x = dsp.reverb(x, "room", 0.25, ctx.seed + v)
        ctx.place(out, c.rng.uniform(0, ctx.seconds - T) if kind == "layers" else 0.0, x, 1.0 / n_voices ** 0.5)
    return out


def render(name, kind=None, seconds=None, seed=0, **params):
    """Desenha uma variante. Devolve (vetor do trecho de trabalho, contexto, categoria, é laço)."""
    r = RECIPES[name]
    kind = kind or next(iter(r.kinds))
    if kind not in r.kinds:
        raise ValueError(f"{name}: gesto '{kind}' não existe ({', '.join(r.kinds)})")
    category, default_s, loop = r.kinds[kind]
    ctx = Ctx(seconds or default_s, seed=seed, loop=loop)
    p = {**r.params, **params}
    x = r.fn(ctx, kind=kind, **p)
    return np.nan_to_num(np.asarray(x, float)), ctx, category, loop
