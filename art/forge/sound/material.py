"""Gravação como matéria-prima. O ruído filtrado sozinho soa a chiado (Linha de Ley e Enxame, 2026-12-24: "nenhum sai bom de primeira");
quem produz áudio de jogo parte de gravação e empilha 3 a 8 camadas, cada uma com um papel. Aqui ficam o acervo e as ferramentas:

- `clip(nome)`: a gravação (`acervo/*.flac`, só CC0; origem em `acervo/LICENCAS.md`).
- `vari`: muda tom e duração juntos (fita); `reverse`; `stretch`: estica sem mudar o tom.
- `shape`: envelope próprio por cima; `punch`: realça ou amansa o ataque.
- `imprint(a, b)`: o golpe `a` fazendo soar o corpo `b` (convolução): a lâmina que canta como taça.
- `hall`: cauda densa e difusa, que escurece ao sumir; `echoes`: repetições que se apagam.
- `onset`: corta o que vem antes do ataque; `splice`: emenda dois trechos de uma voz afinada.
- `hits`: separa os golpes de uma gravação (um passo, um estalo de cada vez); `pick`: roda o material com a variante.
- `shift`: muda o tom sem mudar a duração (bichos); `split`: o grave de um com o agudo de outro; `mimic`: um som com o movimento de outro;
  `crunch`: distorção boa; `tremble`: tremor; `by`: algo que passa por perto; `loop_of`: trecho que emenda em laço.
- `Desk`: a mesa. Cada camada entra com papel, instante, **volume em dB por energia** e a sua faixa, para uma não cobrir a outra.

Equilíbrio medido em gravações: o golpe de ar vive em 200 a 600 Hz, o brilho da lâmina em 6 a 12 kHz. O miolo, 2 a 6 kHz, fica **contido**
(até ~35% da energia): cheio, soa áspero e estourado mesmo sem estourar."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from . import dsp
from .dsp import SR

ACERVO = Path(__file__).parent / "acervo"               # o que as receitas usam (no git)
BIBLIOTECA = Path(__file__).parent / "biblioteca"        # tudo (fora do git): `python -m forge.sound.acervo`
USED: set[str] = set()                                   # gravações lidas desde a última limpeza: o `lote` confere de que o som é feito


def _read(name):
    USED.add(name)
    return _load(name)


@lru_cache(maxsize=512)
def _load(name):
    import soundfile as sf
    p = next((d / f"{name}.flac" for d in (ACERVO, BIBLIOTECA) if (d / f"{name}.flac").exists()), None)
    if p is None:
        raise FileNotFoundError(f"gravação '{name}': não existe, ou falta `python -m forge.sound.acervo baixar`")
    x, sr = sf.read(str(p))
    assert sr == SR and x.ndim == 1, name
    x.setflags(write=False)
    return x


def clip(name, start=0.0, seconds=None):
    x = _read(name)[int(start * SR):]
    x = (x if seconds is None else x[:int(seconds * SR)]).copy()
    if start:
        x[:88] *= np.linspace(0, 1, 88)
    return fade(x)


def fade(x, out=0.02):
    """Amacia o fim."""
    n = min(len(x), int(out * SR))
    x = x.copy()
    x[len(x) - n:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, n))
    return x


@lru_cache(maxsize=256)
def pitch_of(name):
    """O parcial mais forte (Hz): a nota da peça."""
    x = _read(name)
    n = 1 << 18
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    X[:int(150 * n / SR)] = 0
    return float(X.argmax() * SR / n)


def vari(x, ratio):
    """Tom e velocidade juntos, sem serrilhado (o `resample` linear do motor antigo apagava o agudo e criava falso)."""
    if ratio > 1:
        x = dsp.lowpass(x, SR * 0.46 / ratio, order=2)
    y = dsp.oversample(x, 4)
    at = np.arange(int(len(x) / ratio) - 1) * ratio * 4
    return np.interp(at, np.arange(len(y)), y)


def note(name, hz, start=0.0, seconds=None):
    """A peça afinada em `hz` (escolha uma perto: além de um tom e meio de diferença, já soa a brinquedo)."""
    return vari(clip(name, start, None if seconds is None else seconds * hz / pitch_of(name)), hz / pitch_of(name))


def reverse(x):
    return x[::-1].copy()


def stretch(x, k, rng, win=0.09):
    """Estica `k` vezes sem mudar o tom: grãos longos e sobrepostos, lidos com um pouco de sorteio."""
    n, L = int(len(x) * k), int(win * SR)
    hop, w = L // 4, np.hanning(L)
    out = np.zeros(n + L)
    for i in range(0, n, hop):
        a = int(np.clip(i / k + rng.uniform(-0.25, 0.25) * L, 0, max(0, len(x) - L - 1)))
        g = x[a:a + L]
        out[i:i + len(g)] += g * w[:len(g)]
    return out[:n] / 1.5


def onset(x, lead=0.0015, gate=0.25):
    """Corta o que vem antes do ataque: o golpe cai no tick em que o som toca. `gate`: fração do pico que conta como ataque."""
    e = np.abs(x)
    a = max(0, int(np.argmax(e > e.max() * gate)) - int(lead * SR))
    x = x[a:].copy()
    n = min(len(x), int(0.001 * SR))
    x[:n] *= np.linspace(0, 1, n)
    return x


def splice(a, b, blend=0.12):
    """Emenda dois trechos da mesma voz afinada: procura o encaixe de fase, senão a nota some no cruzamento."""
    k, reach = int(blend * SR), int(0.006 * SR)
    end = a[-k:]
    at = max(range(0, reach), key=lambda i: float(np.dot(end, b[i:i + k])))
    b, w = b[at:].copy(), np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    return np.concatenate([a[:-k], end * (1 - w) + b[:k] * w, b[k:]])


def shape(x, points):
    """Volume por cima: [(s, ganho)...], com passagens suaves; depois do último ponto, silêncio."""
    t = np.arange(len(x)) / SR
    when, gain = zip(*points)
    g = np.interp(t, when, gain, right=0.0)
    k = np.hanning(133)
    return x * np.convolve(np.pad(g, 66, mode="edge"), k / k.sum(), "valid")


def decay(x, seconds, attack=0.0):
    """Cai 60 dB em `seconds`."""
    t = np.arange(len(x)) / SR
    return x * np.exp(-6.91 * np.clip(t - attack, 0, None) / seconds) * (np.clip(t / attack, 0, 1) if attack else 1)


def punch(x, amount):
    """Ataque: `amount` dB a mais (ou a menos) só onde o som sobe depressa."""
    fast, slow = dsp.follow(x, 0.0008, 0.03), dsp.follow(x, 0.02, 0.06)
    d = np.clip((fast - slow) / (fast + 1e-6), 0, 1)
    return x * 10 ** (amount * d / 20)


def imprint(hit, body, seconds=1.2):
    """O golpe faz soar o corpo: convolução, com o corpo clareado para não abafar."""
    b = decay(body[:int(seconds * SR)], seconds)
    n = len(hit) + len(b)
    N = 1 << int(np.ceil(np.log2(n)))
    B = np.fft.rfft(b, N)
    B /= np.sqrt(np.abs(B) * np.abs(B).max()) + 1e-3 * np.abs(B).max()             # raiz do espectro: menos pico, mais corpo
    return np.fft.irfft(np.fft.rfft(hit, N) * B, N)[:n]


@lru_cache(maxsize=16)
def _hall(seconds, dark, seed):
    rng = np.random.default_rng([seed, 77])
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, k in ((400, 1.15), (900, 1.0), (2000, 0.85), (4500, 0.55 * dark), (9000, 0.35 * dark)):          # o agudo some antes
        band = dsp.bandpass(rng.standard_normal(n), f, 0.9)
        out += band * np.exp(-6.91 * t / (seconds * k))
    out *= np.clip(t / 0.012, 0, 1) ** 0.7
    return out / np.sqrt(np.sum(out ** 2))


def hall(x, seconds=1.1, dark=1.0, pre=0.012, seed=0):
    """Só a parte molhada: ruído denso por faixas, com 12 ms de respiro para não borrar o ataque."""
    ir = _hall(seconds, dark, seed)
    n = len(x) + len(ir)
    N = 1 << int(np.ceil(np.log2(n)))
    wet = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:n]
    return np.concatenate([np.zeros(int(pre * SR)), wet])


def echoes(x, step, count, fall_db=7.0, darker=0.75):
    gap, y = int(step * SR), x
    out = np.zeros(len(x) + gap * count)
    for i in range(1, count + 1):
        y = dsp.lowpass(y, 9000 * darker ** i)
        out[gap * i:gap * i + len(y)] += y * 10 ** (-fall_db * i / 20)
    return out


def pick(ctx, names, step=0):
    """A gravação da vez: roda com a variante, para as variantes serem outras gravações e não outra semente.
    A variante já entra na conta: `step` é só um deslocamento fixo (0, 1, 2). Passar `v` de novo pula de dois em dois e repete gravação."""
    return names[(ctx.seed % 1000 + step) % len(names)]


@lru_cache(maxsize=256)
def _onsets(name, gap):
    x = _load(name)
    n = int(0.005 * SR)
    m = len(x) // n
    e = np.convolve(np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1)), np.ones(4) / 4, "same")
    out, w = [], int(gap / 0.005)
    for i in np.argsort(-e):
        if e[i] < e.max() * 0.2:
            break
        if all(abs(i - j) > w for j in out):
            out.append(int(i))
    starts = []
    for i in sorted(out):
        a = i
        while a > 0 and e[a - 1] > e[i] * 0.12 and i - a < w:
            a -= 1
        starts.append(a * n)
    return tuple(starts), len(x)


def hits(name, gap=0.18, seconds=None):
    """Os golpes de uma gravação, cada um do seu ataque até o próximo (ou `seconds`)."""
    USED.add(name)
    at, end = _onsets(name, gap)
    x = _load(name)
    return [fade(x[a:min(b, a + int(seconds * SR)) if seconds else b].copy()) for a, b in zip(at, (*at[1:], end)) if b - a > 0.02 * SR]


def shift(x, semitones, rng):
    """Tom sem mexer na duração. Até uns 5 semitons para baixo um bicho cresce sem virar câmera lenta."""
    k = 2 ** (semitones / 12)
    return vari(stretch(x, k, rng, 0.06), k)


def split(low, high, hz):
    """O corpo de `low` abaixo de `hz` com o brilho de `high` acima."""
    n = max(len(low), len(high))
    a, b = (np.pad(v, (0, n - len(v))) for v in (low, high))
    return dsp.lowpass(a, hz, order=2) + dsp.highpass(b, hz, order=2)


def mimic(x, mover, amount=1.0, smooth=0.012):
    """`x` com o volume de `mover`: água que se mexe como um rosnado, vento que respira."""
    e = dsp.follow(mover, smooth / 3, smooth * 3)
    e = np.interp(np.arange(len(x)), np.arange(len(e)), e / (e.max() + 1e-9), right=0.0)
    return x * (1 - amount + amount * e)


def crunch(x, drive=3.0, tone=6000):
    """Satura e limpa em cima: peso e raiva sem estourar."""
    p = np.abs(x).max() + 1e-9
    return dsp.lowpass(dsp.soft(x / p, drive), tone, order=2) * p


def tremble(x, hz, depth=0.5, phase=0.0):
    t = np.arange(len(x)) / SR
    return x * (1 - depth * (0.5 + 0.5 * np.sin(2 * np.pi * hz * t + phase)))


def by(x, at=0.4, width=0.25, dull=1800):
    """Passa por perto: cresce, clareia no meio, some abafando. O tom fica parado (deslizar soa a desenho animado)."""
    t = np.arange(len(x)) / len(x)
    bell = np.exp(-((t - at) / np.where(t < at, width * 0.7, width)) ** 2)
    dark = dsp.lowpass(x, dull, order=2)
    return (dark * (1 - bell) + x * bell) * bell ** 0.6


def loop_of(x, seconds, blend=0.5):
    """`seconds` de som que emendam: o fim se mistura ao que vinha antes do começo."""
    n, k = int(seconds * SR), int(blend * SR)
    if len(x) < n + k:
        x = np.tile(x, (n + k) // len(x) + 1)
    y, w = x[k:n + k].copy(), np.linspace(0, 1, k)
    y[-k:] = y[-k:] * np.sqrt(1 - w) + x[:k] * np.sqrt(w)
    return y


class Desk:
    """A mesa: `put` soma a camada com volume em dB (energia dos 60 ms mais fortes) e a sua faixa [grave, agudo]."""

    def __init__(self, ctx):
        self.ctx, self.dry, self.wet = ctx, np.zeros(ctx.n), np.zeros(ctx.n)

    def put(self, when, x, db, band=(None, None), send=0.0):
        lo, hi = band
        if lo:
            x = dsp.highpass(x, lo, order=2)
        if hi:
            x = dsp.lowpass(x, hi, order=2)
        w = min(len(x), int(0.06 * SR))
        e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "valid").max()) + 1e-9
        x = x / e * 10 ** (db / 20)
        turns = range(-int(self.ctx.pad / self.ctx.L) - 2, int(self.ctx.pad / self.ctx.L) + 2) if self.ctx.loop else (0,)
        for k in turns:                                    # em laço, a camada volta a cada período: a emenda sai sozinha
            self.ctx.place(self.dry, when + k * self.ctx.seconds, x)
            if send:
                self.ctx.place(self.wet, when + k * self.ctx.seconds, x * send)

    def bed(self, x, db, band=(None, None), send=0.0):
        """Fundo contínuo de um laço: `x` vira um período que emenda."""
        lo, hi = band                                      # a faixa entra antes do corte: filtrar o período pronto cria um salto na emenda
        x = dsp.highpass(x, lo, order=2) if lo else x
        x = dsp.lowpass(x, hi, order=2) if hi else x
        self.put(0, loop_of(x, self.ctx.L / SR), db, send=send)

    def mix(self, seconds=1.1, dark=1.0, low=110, glue=0.0, soften=0.0):
        """`glue`: saturação leve que junta as camadas; `soften`: dB a menos em 3,2 kHz, o miolo áspero."""
        out = self.dry
        if np.any(self.wet):
            tail = dsp.highpass(hall(self.wet, seconds, dark, seed=self.ctx.seed), 350)
            out = out + tail[:len(out)]
        out = dsp.highpass(out, low, order=2)
        if soften:
            out = dsp.peak(out, 3200, 0.7, -soften)
        if glue:
            p = np.abs(out).max() + 1e-9
            out = dsp.soft(out / p, glue) * p
        if not self.ctx.loop:
            n = int(0.06 * SR)
            out[-n:] *= np.linspace(1, 0, n) ** 2
        return out
