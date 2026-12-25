"""Primitivas de síntese (seção 8.2 da FORJA_EFEITOS_V2), só com numpy.

Tudo trabalha em blocos vetorizados, sem laço por amostra em Python:

- **Filtros** (biquad do livro de receitas da RBJ) aplicados pela resposta em frequência: estáticos numa FFT só
  do sinal inteiro (convolução linear exata, com folga para a cauda); variando no tempo por STFT com janelas de
  512 amostras (o filtro muda a cada 5,8 ms, rápido o bastante para varreduras e "uivos").
- **Laços** (`Ctx(loop=True)`): todo gerador do contexto é periódico com o período do laço (ruído gerado no
  espectro de tamanho L, LFOs com número inteiro de ciclos, eventos repetidos a ±L, fase de oscilador
  ajustada para fechar o ciclo). O som é processado com folga dos dois lados e o trecho do meio é recortado:
  como a entrada é periódica e todo processamento tem memória menor que a folga, a saída emenda sozinha.

Convenção: um gerador devolve um vetor de `ctx.n` amostras (o trecho de trabalho, com folga); `ctx.out(x)`
recorta o som final.
"""
from __future__ import annotations

import math
import zlib

import numpy as np

SR = 44100


# ---------------------------------------------------------------------------------------------- contexto

class Ctx:
    """Tempo, sorteio e periodicidade de um som. `seconds` é a duração final (ou o período, em laço)."""

    def __init__(self, seconds, seed=0, loop=False, pad=3.0):
        self.seconds = float(seconds)
        self.L = int(round(seconds * SR))
        self.loop = loop
        self.pad = int(round(pad * SR)) if loop else 0
        self.n = self.L + 2 * self.pad
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.t = (np.arange(self.n) - self.pad) / SR        # segundos; 0 = começo do som final

    def child(self, salt):
        """Sorteio independente para uma camada (mesma semente + nome = mesmo resultado)."""
        c = object.__new__(Ctx)
        c.__dict__.update(self.__dict__)
        h = 0
        for ch in str(salt):
            h = (h * 131 + ord(ch)) & 0xFFFFFFFF
        c.rng = np.random.default_rng([self.seed, h])
        return c

    # -------------------------------------------------------------- periodicidade

    def tile(self, x):
        """Vetor de um período (L) espalhado pelo trecho de trabalho."""
        return x[(np.arange(self.n) - self.pad) % self.L]

    def _base(self):
        return self.L if self.loop else self.n

    def _wrap(self, x):
        return self.tile(x) if self.loop else x

    # -------------------------------------------------------------- ruídos e moduladores

    def noise(self, color="white"):
        """Ruído de média zero e desvio 1. `color`: white, pink (−3 dB/oitava), brown (−6 dB/oitava),
        blue (+3 dB/oitava). Feito no espectro: em laço, periódico por construção."""
        m = self._base()
        spec = np.fft.rfft(self.rng.standard_normal(m))
        f = np.fft.rfftfreq(m, 1 / SR)
        f[0] = f[1] if m > 1 else 1
        slope = {"white": 0, "pink": -0.5, "brown": -1.0, "blue": 0.5}[color]
        if slope:
            spec *= (np.maximum(f, 20.0) / 1000.0) ** slope
        spec[0] = 0
        x = np.fft.irfft(spec, m)
        x /= x.std() + 1e-12
        return self._wrap(x)

    def wander(self, hz, lo=-1.0, hi=1.0):
        """Variação lenta e suave (ruído limitado a `hz`), espalhada entre `lo` e `hi`."""
        m = self._base()
        spec = np.fft.rfft(self.rng.standard_normal(m))
        f = np.fft.rfftfreq(m, 1 / SR)
        spec *= np.exp(-0.5 * (f / max(hz, 1e-3)) ** 2)
        spec[0] = 0
        x = np.fft.irfft(spec, m)
        peak = np.abs(x).max() + 1e-12
        x = np.clip(x / (peak * 0.85), -1, 1)
        return self._wrap(lo + (hi - lo) * (x + 1) / 2)

    def snap(self, hz):
        """Frequência de LFO que fecha ciclos inteiros no período do laço."""
        if not self.loop:
            return hz
        k = max(1, round(hz * self.L / SR))
        return k * SR / self.L

    def lfo(self, hz, phase=0.0, lo=-1.0, hi=1.0):
        x = np.sin(2 * np.pi * self.snap(hz) * self.t + phase)
        return lo + (hi - lo) * (x + 1) / 2

    def events(self, rate, start=0.0, end=None, regular=0.0, rate_curve=None):
        """Instantes (s) de eventos com taxa média `rate` por segundo (Poisson; `regular` 0..1 aproxima de
        intervalos iguais). `rate_curve(t)` opcional multiplica a taxa (afinamento). Em laço, os eventos do
        período se repetem a ±L para cobrir as folgas."""
        end = self.seconds if end is None or self.loop else end
        out, t = [], start
        if rate <= 0:
            return np.zeros(0)
        while True:
            gap = self.rng.exponential(1 / rate)
            gap = (1 - regular) * gap + regular / rate
            t += gap
            if t >= end:
                break
            if rate_curve is not None and self.rng.random() > rate_curve(t):
                continue
            out.append(t)
        out = np.array(out)
        if self.loop and len(out):
            reps = int(math.ceil(self.pad / self.L)) + 1
            out = np.concatenate([out + k * self.seconds for k in range(-reps, reps + 1)])
        return out

    def scatter(self, rate, start=0.0, end=None, regular=0.0, rate_curve=None):
        """Como `events`, mas cada evento traz um contexto com sorteio próprio, igual em todas as repetições
        do laço (a bolha da folga é a mesma bolha do período, não outra sorteada de novo).
        Devolve [(instante, ctx_do_evento), ...]."""
        times = self.events(rate, start, end, regular, rate_curve)
        if not len(times):
            return []
        base = np.round(np.mod(times, self.seconds) * SR).astype(np.int64) if self.loop else \
            np.arange(len(times))
        key = zlib.crc32(repr(self.rng.bit_generator.seed_seq.entropy).encode())
        out = []
        for when, b in zip(times, base):
            c = object.__new__(Ctx)
            c.__dict__.update(self.__dict__)
            c.rng = np.random.default_rng([key, int(b)])
            out.append((float(when), c))
        return out

    def per_event(self, times, draw):
        """Valores sorteados por evento (`draw(rng, k)`), iguais nas repetições do laço."""
        if not len(times):
            return np.zeros(0)
        if not self.loop:
            return draw(self.rng, len(times))
        base = np.round(np.mod(times, self.seconds) * SR).astype(np.int64)
        uniq, inv = np.unique(base, return_inverse=True)
        return draw(self.rng, len(uniq))[inv]

    def index(self, seconds):
        return int(round(seconds * SR)) + self.pad

    def place(self, out, when, grain, gain=1.0):
        """Soma `grain` em `out` começando no instante `when` (s); corta o que sai do trecho."""
        i = self.index(when)
        j = i + len(grain)
        a, b = max(i, 0), min(j, len(out))
        if b > a:
            out[a:b] += gain * grain[a - i:b - i]

    def phase(self, freq):
        """Fase acumulada (em ciclos, 0..1) de uma frequência que pode variar. Em laço, fecha o ciclo."""
        f = np.broadcast_to(np.asarray(freq, float), (self.n,))
        if not self.loop:
            return np.cumsum(f / SR) % 1.0
        per = f[self.pad:self.pad + self.L]
        c = np.cumsum(per / SR)
        total = c[-1]
        c *= max(1, round(total)) / total if total > 0 else 1
        return self.tile(c % 1.0)

    def out(self, x):
        return x[self.pad:self.pad + self.L]


# ---------------------------------------------------------------------------------------------- osciladores

def sine(ctx, freq, phase0=0.0):
    return np.sin(2 * np.pi * (ctx.phase(freq) + phase0))


def _blep(t, dt):
    """Correção polyBLEP (tira o serrilhado da serra e da quadrada)."""
    y = np.zeros_like(t)
    a = t < dt
    x = t[a] / dt[a]
    y[a] = x + x - x * x - 1
    b = t > 1 - dt
    x = (t[b] - 1) / dt[b]
    y[b] = x * x + x + x + 1
    return y


def saw(ctx, freq):
    f = np.broadcast_to(np.asarray(freq, float), (ctx.n,))
    t = ctx.phase(f)
    dt = np.clip(f / SR, 1e-6, 0.5)
    return 2 * t - 1 - _blep(t, dt)


def square(ctx, freq, width=0.5):
    f = np.broadcast_to(np.asarray(freq, float), (ctx.n,))
    t = ctx.phase(f)
    dt = np.clip(f / SR, 1e-6, 0.5)
    t2 = (t + (1 - width)) % 1.0
    return (2 * t - 1 - _blep(t, dt)) - (2 * t2 - 1 - _blep(t2, dt))


def fm(ctx, carrier, ratio, index):
    """FM simples: portadora `carrier` Hz, moduladora `carrier * ratio`, índice (pode variar no tempo)."""
    mod = np.sin(2 * np.pi * ctx.phase(np.asarray(carrier) * ratio))
    return np.sin(2 * np.pi * ctx.phase(carrier) + np.asarray(index) * mod)


# ---------------------------------------------------------------------------------------------- envelopes

def perc(n, attack, decay, curve=5.0):
    """Ataque linear e queda exponencial (`decay` = segundos até ~−43 dB com curve 5)."""
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-5), 0, 1)
    return a * np.exp(-curve * np.clip(t - attack, 0, None) / max(decay, 1e-5))


def curve(ctx, points, smooth=True):
    """Curva por pontos [(segundos, valor), ...] no tempo do contexto (antes do primeiro e depois do último,
    fica no extremo). `smooth` usa interpolação suave (smoothstep) entre pontos."""
    pts = sorted(points)
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    t = ctx.t
    if not smooth or len(xs) < 2:
        return np.interp(t, xs, ys)
    i = np.clip(np.searchsorted(xs, t) - 1, 0, len(xs) - 2)
    x0, x1 = xs[i], xs[i + 1]
    u = np.clip((t - x0) / np.maximum(x1 - x0, 1e-9), 0, 1)
    u = u * u * (3 - 2 * u)
    return ys[i] + (ys[i + 1] - ys[i]) * u


def adsr(ctx, attack, decay, sustain, release, length=None):
    length = ctx.seconds if length is None else length
    return curve(ctx, [(0, 0), (attack, 1), (attack + decay, sustain), (max(length - release, attack + decay),
                       sustain), (length, 0)], smooth=False)


def fades(x, fin=0.004, fout=0.02):
    """Rampas curtas de entrada e saída (sem estalo no corte)."""
    x = x.copy()
    a, b = int(fin * SR), int(fout * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


# ---------------------------------------------------------------------------------------------- filtros

def _coeffs(kind, f, q, gain_db):
    """Coeficientes RBJ normalizados (b0, b1, b2, a1, a2), vetorizados em f, q e ganho."""
    f = np.clip(np.asarray(f, float), 5.0, SR * 0.49)
    q = np.maximum(np.asarray(q, float), 0.05)
    w = 2 * np.pi * f / SR
    cw, sw = np.cos(w), np.sin(w)
    al = sw / (2 * q)
    A = 10 ** (np.asarray(gain_db, float) / 40)
    if kind == "lowpass":
        b = ((1 - cw) / 2, 1 - cw, (1 - cw) / 2); a = (1 + al, -2 * cw, 1 - al)
    elif kind == "highpass":
        b = ((1 + cw) / 2, -(1 + cw), (1 + cw) / 2); a = (1 + al, -2 * cw, 1 - al)
    elif kind == "bandpass":           # ganho 0 dB no centro
        b = (al, 0 * w, -al); a = (1 + al, -2 * cw, 1 - al)
    elif kind == "notch":
        b = (1 + 0 * w, -2 * cw, 1 + 0 * w); a = (1 + al, -2 * cw, 1 - al)
    elif kind == "peak":
        b = (1 + al * A, -2 * cw, 1 - al * A); a = (1 + al / A, -2 * cw, 1 - al / A)
    elif kind in ("lowshelf", "highshelf"):
        s = 1 if kind == "lowshelf" else -1
        sq = 2 * np.sqrt(A) * al
        b = (A * ((A + 1) - s * (A - 1) * cw + sq), s * 2 * A * ((A - 1) - s * (A + 1) * cw),
             A * ((A + 1) - s * (A - 1) * cw - sq))
        a = ((A + 1) + s * (A - 1) * cw + sq, -s * 2 * ((A - 1) + s * (A + 1) * cw), (A + 1) + s * (A - 1) * cw - sq)
    else:
        raise ValueError(f"filtro desconhecido: {kind}")
    a0 = a[0]
    return b[0] / a0, b[1] / a0, b[2] / a0, a[1] / a0, a[2] / a0


def _response(c, nfft):
    """H(e^jw) para cada linha de coeficientes (forma [quadros, 1]) nas frequências da rfft."""
    w = 2 * np.pi * np.arange(nfft // 2 + 1) / nfft
    z1 = np.exp(-1j * w)[None, :]
    z2 = z1 * z1
    b0, b1, b2, a1, a2 = (np.atleast_1d(v).reshape(-1, 1) for v in c)
    return (b0 + b1 * z1 + b2 * z2) / (1 + a1 * z1 + a2 * z2)


def _tail(f, q):
    """Amostras de cauda que o filtro precisa (tempo até ~−60 dB do polo mais lento), com teto."""
    f = np.min(np.atleast_1d(f))
    q = np.max(np.atleast_1d(q))
    t60 = 6.91 * max(q, 0.7) / (math.pi * max(f, 5.0))
    return int(min(max(t60 * SR, 2048), SR * 1.5))


def _nextpow2(n):
    return 1 << int(math.ceil(math.log2(max(n, 2))))


WIN, HOP = 512, 256
_HANN = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(WIN) / WIN)      # periódica: soma 1 com 50% de sobreposição


def filt(x, kind, f, q=0.707, gain_db=0.0, order=1):
    """Biquad (`order` em cascata). `f`, `q` e `gain_db` podem ser vetores do tamanho do sinal (variando no
    tempo); escalares fazem uma FFT só."""
    x = np.asarray(x, float)
    n = len(x)
    varying = any(np.ndim(v) > 0 and np.size(v) > 1 for v in (f, q, gain_db))
    tail = _tail(f, q)
    if not varying:
        nfft = _nextpow2(n + tail)
        H = _response(_coeffs(kind, f, q, gain_db), nfft)[0] ** order
        return np.fft.irfft(np.fft.rfft(x, nfft) * H, nfft)[:n]
    nfft = _nextpow2(WIN + tail)
    starts = np.arange(-HOP, n, HOP)
    centers = np.clip(starts + WIN // 2, 0, n - 1)
    fv, qv, gv = (np.broadcast_to(np.asarray(v, float), (n,))[centers] for v in (f, q, gain_db))
    c = _coeffs(kind, fv, qv, gv)
    xp = np.concatenate([np.zeros(HOP), x, np.zeros(WIN)])
    out = np.zeros(n + HOP + nfft + WIN)
    chunk = max(1, int(2 ** 22 // nfft))
    for s in range(0, len(starts), chunk):
        idx = np.arange(s, min(s + chunk, len(starts)))
        frames = np.stack([xp[k * HOP:k * HOP + WIN] for k in idx]) * _HANN
        H = _response(tuple(v[idx] for v in c), nfft) ** order
        y = np.fft.irfft(np.fft.rfft(frames, nfft, axis=1) * H, nfft, axis=1)
        for row, k in zip(y, idx):
            out[k * HOP:k * HOP + nfft] += row
    return out[HOP:HOP + n]


def lowpass(x, f, q=0.707, order=1):
    return filt(x, "lowpass", f, q, order=order)


def highpass(x, f, q=0.707, order=1):
    return filt(x, "highpass", f, q, order=order)


def bandpass(x, f, q=1.0, order=1):
    return filt(x, "bandpass", f, q, order=order)


def peak(x, f, q, gain_db):
    return filt(x, "peak", f, q, gain_db)


def shelf(x, kind, f, gain_db):
    return filt(x, kind, f, 0.707, gain_db)


def spectral(x, fn):
    """Aplica um ganho por frequência (`fn(freqs) -> ganho`) com uma FFT só, fase zero, e borda suave."""
    n = len(x)
    nfft = _nextpow2(n * 2)
    spec = np.fft.rfft(x, nfft)
    spec *= fn(np.fft.rfftfreq(nfft, 1 / SR))
    return np.fft.irfft(spec, nfft)[:n]


# ---------------------------------------------------------------------------------------------- dinâmica e cor

def soft(x, drive=1.0):
    """Saturação suave (tanh) com o mesmo pico de saída para entrada ±1."""
    if drive <= 0:
        return x
    y = np.tanh(drive * oversample(np.asarray(x, float))) / np.tanh(drive)        # 4x: a saturação não devolve agudo falso
    Y = np.fft.rfft(y)
    n = len(x)
    return np.fft.irfft(Y[:n // 2 + 1], n) / 4


def follow(x, attack=0.005, release=0.08, block=64):
    """Envelope de amplitude (por blocos, sem laço por amostra): pico do bloco, subida rápida, queda lenta."""
    n = len(x)
    nb = int(math.ceil(n / block))
    pad = np.zeros(nb * block)
    pad[:n] = np.abs(x)
    pk = pad.reshape(nb, block).max(axis=1)
    rel = math.exp(-block / (release * SR))
    att = math.exp(-block / (attack * SR))
    env = np.empty(nb)
    s = 0.0
    for i, v in enumerate(pk):                 # laço por bloco (n/64), barato
        k = att if v > s else rel
        s = v + k * (s - v)
        env[i] = s
    centers = np.arange(nb) * block + block / 2
    return np.interp(np.arange(n), centers, env)


def compress(x, threshold_db=-18.0, ratio=3.0, attack=0.005, release=0.12, makeup_db=0.0):
    env = follow(x, attack, release)
    lv = 20 * np.log10(env + 1e-9)
    over = np.maximum(lv - threshold_db, 0)
    gain = -over * (1 - 1 / ratio) + makeup_db
    return x * 10 ** (gain / 20)


def _slide(x, w, op):
    """Mínimo ou máximo numa janela de `w` amostras centrada."""
    r = w // 2
    p = np.pad(x, (r, w - 1 - r), mode="edge")
    n, k = 1, p
    while n * 2 <= w:                                       # dobra a janela: log2(w) passos em vez de w
        k = op(k[:-n], k[n:])
        n *= 2
    if w > n:
        k = op(k[:-(w - n)], k[w - n:])
    return k


def oversample(x, k=4):
    """`k` vezes mais amostras, pela FFT (banda limitada): para medir o pico entre amostras e saturar sem serrilhado."""
    n = len(x)
    X = np.fft.rfft(np.concatenate([x, np.zeros(n % 2)]))
    m = (n + n % 2) * k
    Y = np.zeros(m // 2 + 1, complex)
    Y[:len(X)] = X * k
    return np.fft.irfft(Y, m)[:n * k]


def limit(x, ceiling_db=-1.0, look=0.004, release=0.05):
    """Limitador de pico verdadeiro com antecipação. O ganho desce **antes** do pico numa rampa suave e sobe devagar: nada é cortado.

    O anterior terminava num `clip` (onda decepada: o "estourado") e mexia no ganho a cada 0,7 ms, o que também distorce."""
    thr = 10 ** (ceiling_db / 20)
    n = len(x)
    peak = np.abs(oversample(x)).reshape(n, 4).max(axis=1)
    if peak.max(initial=0) <= thr:
        return x
    w = max(3, int(look * SR)) | 1
    need = _slide(np.minimum(1.0, thr / np.maximum(peak, 1e-12)), 2 * w + 1, np.minimum)      # o ganho pedido, seguro em volta do pico
    red = -np.log(np.maximum(need, 1e-6))
    blk = 32                                                 # soltura exponencial, por blocos
    nb = -(-n // blk)
    pk = np.pad(red, (0, nb * blk - n)).reshape(nb, blk).max(axis=1)
    k, s = np.exp(-blk / (release * SR)), 0.0
    for i in range(nb):
        s = max(pk[i], s * k)
        pk[i] = s
    held = np.maximum(red, np.interp(np.arange(n), np.arange(nb) * blk + blk, pk))
    win = np.hanning(w + 2)[1:-1]
    smooth_ = np.convolve(np.pad(held, w // 2, mode="edge"), win / win.sum(), "valid")
    y = x * np.exp(-smooth_)
    top = np.abs(oversample(y)).max()
    return y * min(1.0, thr / top)


def db(v):
    return 20 * math.log10(max(v, 1e-12))


# ---------------------------------------------------------------------------------------------- espaço

def impulse(kind="open", seed=0):
    """Resposta de sala sintetizada: reflexões iniciais esparsas + cauda de ruído que escurece com o tempo.
    `kind`: room (curta), cave (longa e escura), open (ar livre: só um eco curto de chão e árvores)."""
    rng = np.random.default_rng(seed)
    t60, early, damp, density = {"room": (0.45, 0.03, 4000, 1.0), "cave": (2.2, 0.06, 1800, 1.0),
                                 "open": (0.35, 0.015, 3000, 0.4)}[kind]
    n = int(t60 * SR * 1.1)
    t = np.arange(n) / SR
    tail = rng.standard_normal(n) * np.exp(-6.91 * t / t60) * (rng.random(n) < density)
    # escurece: mistura uma versão passa-baixa crescente com o tempo
    dark = filt(tail, "lowpass", damp, 0.707)
    mix = np.clip(t / t60 * 2, 0, 1)
    tail = tail * (1 - mix) + dark * mix
    tail *= np.clip(t / early, 0, 1)
    ir = tail * 0.5
    for k in range(8):                                   # reflexões iniciais
        i = int(rng.uniform(0.002, early) * SR)
        ir[i] += rng.uniform(0.2, 0.6) * (1 if rng.random() < 0.5 else -1)
    return ir / (np.sqrt(np.sum(ir ** 2)) + 1e-12)


def reverb(x, kind="open", mix=0.2, seed=0):
    ir = impulse(kind, seed)
    n = len(x)
    nfft = _nextpow2(n + len(ir))
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:n]
    wet *= (np.sqrt(np.mean(x ** 2)) + 1e-12) / (np.sqrt(np.mean(wet ** 2)) + 1e-12)
    return x * (1 - mix) + wet * mix


# ---------------------------------------------------------------------------------------------- granular

def resample(x, ratio):
    """Muda o tom por reamostragem (ratio > 1 = mais agudo e mais curto)."""
    n = int(len(x) / ratio)
    return np.interp(np.arange(n) * ratio, np.arange(len(x)), x)


def granular(ctx, source, density, grain=(0.03, 0.09), pitch=(0.8, 1.25), gain=(0.4, 1.0), rate_curve=None):
    """Grãos (pedaços com janela) de `source`, sorteados em posição, tom e volume, espalhados com `density`
    grãos por segundo."""
    out = np.zeros(ctx.n)
    for when, ev in ctx.scatter(density, rate_curve=rate_curve):
        L = int(ev.rng.uniform(*grain) * SR)
        r = ev.rng.uniform(*pitch)
        need = int(L * r) + 2
        if need >= len(source):
            continue
        start = ev.rng.integers(0, len(source) - need)
        g = resample(source[start:start + need], r)[:L]
        g = g * np.hanning(len(g))
        ctx.place(out, when, g, ev.rng.uniform(*gain))
    return out


# ---------------------------------------------------------------------------------------------- medidas

def loudness(x, momentary=False):
    """Volume em LUFS (BS.1770: peso K, blocos de 400 ms). Integrado (portas −70 e −10) ou, com
    `momentary`, o máximo momentâneo (o bloco de 400 ms mais alto: é o que conta num golpe curto)."""
    if len(x) < SR * 0.4:
        x = np.concatenate([x, np.zeros(int(SR * 0.4) - len(x))])
    k = filt(filt(x, "highshelf", 1681.97, 0.707, 4.0), "highpass", 38.13, 0.5)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    ms = np.array([np.mean(k[i:i + blk] ** 2) for i in range(0, len(k) - blk + 1, hop)])
    lv = -0.691 + 10 * np.log10(ms + 1e-12)
    if momentary:
        return float(lv.max())
    g = ms[lv > -70]
    if not len(g):
        return -99.0
    rel = -0.691 + 10 * np.log10(g.mean()) - 10
    g = ms[(lv > -70) & (lv > rel)]
    return float(-0.691 + 10 * np.log10(g.mean() + 1e-12)) if len(g) else -99.0


def normalize_lufs(x, target):
    cur = loudness(x)
    if cur <= -98:
        return x
    return x * 10 ** ((target - cur) / 20)


def spectrum_share(x, above_hz):
    """Fração da energia acima de `above_hz`."""
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return float(p[f >= above_hz].sum() / (p.sum() + 1e-20))
