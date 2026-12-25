"""Receita `campeao`: o sussurro do Eco (`champion_whisper`, `champion_whispers`) e o coração (`champion_heartbeat`).
A música do Campeão continua em `recipes.py` (`music_box`), não aqui.

Identidade: o Eco não tem garganta. Ele é sussurro gravado, sempre ao contrário (nenhuma palavra sobrevive), mais o vidro que
apaga ao contrário. `whisper` cresce e corta seco em 0,42 s (é o aviso: quem ouve sabe que a sombra vai bater), `whispers` é a
mesma coisa em muitas bocas, para as trocas de fase. O coração é pele de tambor macio e peito (médio de 150 a 500 Hz, para
existir em caixa pequena), em duas pancadas com 0,17 s entre elas; reservado: nenhum outro som da luta é grave e macio assim.

Este módulo também guarda os utilitários que as outras receitas do Campeão usam (`peaked`, `rev`, `rising`, `voice`)."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

WHISPER = ("sussurro_0004", "sussurro_0006", "sussurro_0008", "sussurro_0005", "sussurro_0007", "sussurro_0003")


# ---------------------------------------------------------------------------------------------- utilitários


def take(name, start=0.0, seconds=None):
    """A gravação (ou um trecho dela) começando no ataque."""
    return m.onset(m.clip(name, start, seconds), gate=0.12)


def peaked(x, at, seconds, attack=0.006):
    """Coloca o ponto mais forte de `x` em `at` s e corta em `seconds` (o sopro de lâmina chega junto com o golpe)."""
    n = max(1, int(0.02 * SR))
    e = np.convolve(x ** 2, np.ones(n) / n, "same")
    start = int(np.argmax(e)) - int(at * SR)
    y = np.zeros(int(seconds * SR))
    a, b = max(0, start), max(0, -start)
    part = x[a:a + len(y) - b]
    y[b:b + len(part)] = part
    k = int(attack * SR)
    y[:k] *= np.linspace(0, 1, k)
    return m.fade(y, min(0.06, seconds * 0.3))


def rev(x, seconds=None):
    """Ao contrário, do fim para o começo: o que apagava agora cresce. `seconds` guarda o final."""
    y = m.reverse(x)
    if seconds:
        y = y[-int(seconds * SR):]
    k = int(0.004 * SR)
    y[-k:] *= np.linspace(1, 0, k)
    return y


def rising(x, seconds, power=2.0, cut=0.008):
    """Cresce do quase nada até o fim de `seconds` e corta seco: o silêncio que sobra é do golpe."""
    n = int(seconds * SR)
    y = np.zeros(n)
    part = x[:n] if len(x) >= n else np.tile(x, n // len(x) + 1)[:n]
    y[:len(part)] = part
    t = np.linspace(0, 1, n)
    y *= 0.06 + 0.94 * t ** power
    k = int(cut * SR)
    y[-k:] *= np.linspace(1, 0, k)
    return y


def voice(x, semitones, rng, seconds=None):
    y = m.shift(x, semitones, rng) if semitones else x
    return y if seconds is None else m.fade(y[:int(seconds * SR)], 0.05)


def seg(name, at, seconds, fade=0.03):
    """Um trecho de uma gravação longa, com as pontas amaciadas."""
    y = m.clip(name, at, seconds)
    k = int(0.008 * SR)
    y[:k] *= np.linspace(0, 1, k)
    return m.fade(y, fade)


def steady(name, seconds, fade=0.03):
    """O trecho mais contínuo de uma gravação longa (o maior volume mínimo em janelas de 50 ms): vento sem buraco no meio."""
    x = m.clip(name)
    n, step = int(seconds * SR), int(0.05 * SR)
    rms = np.array([np.sqrt(np.mean(x[i:i + step] ** 2)) for i in range(0, len(x) - step, step)])
    k = max(1, n // step)
    best = max(range(max(1, len(rms) - k)), key=lambda i: rms[i:i + k].min() * rms[i:i + k].mean() / (rms[i:i + k].max() + 1e-9))
    return seg(name, best * 0.05, seconds, fade)


# ---------------------------------------------------------------------------------------------- os três sons


@recipe("campeao", {"whisper": ("impact", 0.5, False), "whispers": ("sustain", 2.8, False), "heartbeat": ("impact", 0.45, False)})
def campeao(ctx, kind="whisper"):
    """O sussurro do Eco (um e em camadas) e o coração."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "whisper":
        a = take(m.pick(ctx, WHISPER))
        b = take(m.pick(ctx, WHISPER, 3))
        d.put(0, rising(rev(a, 0.42), 0.42, 1.6), 0, (500, 7000), 0.12)
        d.put(0.03, rising(rev(b, 0.39), 0.39, 2.2), -6, (900, 8000))
        d.put(0, rising(rev(seg("sussurro_0001", 1.2 + 0.4 * (v % 3), 0.9), 0.42), 0.42, 2.0), -8, (150, 1200))      # o peito do sopro
        d.put(0, rising(rev(take(("vidro_0043", "vidro_0044", "vidro_0042")[v % 3], seconds=0.6), 0.42), 0.42, 2.6), -13, (2500, 9000))
        return d.mix(0.5, 0.7, 150, soften=2)
    if kind == "whispers":
        swell = [(0, 0.2), (0.25, 0.45), (1.3, 1.0), (2.0, 0.6), (2.75, 0)]
        for i, (name, at, t, db, band) in enumerate((
                ("sussurro_0012", 0.3, 0.0, -2, (600, 7000)), ("sussurro_0011", 2.1, 0.12, -3, (900, 8000)),
                ("sussurro_0015", 1.0, 0.30, -5, (1200, 8000)), ("sussurro_0016", 1.1, 0.0, -4, (200, 3000)))):
            x = m.reverse(seg(name, at + 0.9 * (v % 2), 2.6, 0.1))
            d.put(t, m.shape(x, swell), db, band, 0.3)
        for i, t in enumerate((0.2, 0.75, 1.15, 1.6)):                  # bocas que chegam perto uma a uma
            x = rev(take(WHISPER[(i + 2 * v) % len(WHISPER)]), 0.6)
            d.put(t, rising(x, len(x) / SR, 1.4), -7 + i, (700, 7500), 0.2)
        d.put(0, m.shape(seg("sussurro_0001", 1.1, 2.3), swell), -6, (100, 900), 0.2)
        return d.mix(1.6, 0.6, 110, soften=2)
    #  coração: duas pancadas de pele, o peito por baixo
    skins = (("pancada_0032", "pancada_0034"), ("pancada_0033", "pancada_0028"))[v % 2]
    for t, name, db in ((0.0, skins[0], 0), ((0.17, 0.185)[v % 2], skins[1], -4)):
        skin = m.decay(take(name), 0.14)
        d.put(t, skin, db, (130, 900))
        d.put(t, m.decay(take(("pancada_0014", "pancada_0009")[v % 2]), 0.12), db - 3, (60, 320))
        d.put(t, m.decay(take("pancada_0007"), 0.09), db - 9, (200, 1500))
    return d.mix(0.3, 0.5, 55, glue=1.0)


#  a sequência da luta que o `lote conjunto` toca: aviso do Eco, o coração entre as notas, a troca de fase
SEQUENCIA = [
    (0, "champion_whispers", 2.0, 1.0, "champion_whispers", 2.0, 1.0),
    (70, "champion_whisper", 1.6, 1.0, "champion_whisper", 1.6, 1.0),
    (90, "champion_whisper", 1.6, 1.0, "champion_whisper", 1.6, 1.0),
    (112, "champion_whisper", 1.6, 1.0, "champion_whisper", 1.6, 1.0),
    (139, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (149, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (159, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
    (169, "champion_heartbeat", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0),
]
