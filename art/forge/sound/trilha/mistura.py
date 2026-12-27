"""A mesa: senta cada instrumento no salão, soma as famílias, junta tudo e fecha o volume.

O salão é o da luta (25 x 25 x 8 m de pedra). As primeiras reflexões saem da geometria (fonte espelhada nas paredes, no chão e no teto) para o
lugar de cada instrumento; a cauda é uma só para todos, escura e larga. Num laço tudo é circular: nota que passa do fim, reflexão, cauda e
filtro continuam no começo, então a emenda é a própria música. A camada de tensão recebe a mesma automação do limitador da base: as duas
somadas dão exatamente o conjunto medido."""
from __future__ import annotations

import hashlib
import inspect
import json
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from .. import dsp
from ..dsp import SR
from .instrumentos import INSTRUMENTOS, nota

FAMILIAS = {
    "cordas": ("violinos", "violas", "celos", "baixos", "violinos_trem", "violas_trem", "celos_trem"),
    "cordas curtas": ("violinos_curto", "violas_curto", "celos_curto", "baixos_curto", "celos_pizz", "baixos_pizz"),
    "metais": ("trompas", "trombones", "tuba", "trompas_curto", "trombones_curto", "tuba_curto", "fagotes"),
    "coro e órgão": ("coro", "garganta", "orgao"),
    "tambores": ("timpano", "bumbo", "bumbo_seco", "gigante", "tenor_grave", "tenor_medio", "aro", "gongo", "prato", "prato_cresce"),
    "caixinha": ("caixinha",),
    "solistas": ("solo", "flauta", "clarinete", "harpa", "sino", "vibrafone"),
}
#  Volume de cada instrumento na mesa (dB), fechado nas rodadas de crítica (ver docs/CAMPEAO_REFORMA.md, R6).
MESA = {}
MESA_TENSAO = {"tenor_medio": 4.0, "tenor_grave": 4.0, "bumbo_seco": 3.0, "aro": 2.0, "violinos_curto": 4.0, "violas_curto": 3.0,
               "trompas_curto": 0.0, "trombones_curto": 0.0}                                          # o mesmo, só na camada de tensão
FAIXAS = Path(__file__).resolve().parents[2] / "out" / "trilha" / "faixas"
SALA = (25.0, 25.0, 8.0)
OUVINTE = (12.5, 6.0, 1.7)
SECO, PRIMEIRAS, CAUDA = 0.0, -5.0, -11.0                 # dB do som direto, das primeiras reflexões e da cauda
TETO = -1.0


def familia(quem):
    return next(f for f, l in FAMILIAS.items() if quem in l)


def _db(x):
    return 10 ** (x / 20)


@lru_cache(maxsize=1)
def _cauda():
    """Resposta estéreo da cauda: ruído por faixas, o agudo morre antes; no grave os dois lados são quase o mesmo sinal."""
    rng = np.random.default_rng(1212)
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for f, rt, larg, g in ((90, 2.3, 0.15, 0.55), (180, 2.5, 0.35, 0.85), (360, 2.5, 0.7, 1.0), (720, 2.3, 0.9, 1.0), (1440, 1.9, 1.0, 0.85),
                           (2900, 1.4, 1.0, 0.55), (5800, 0.9, 1.0, 0.32), (10500, 0.55, 1.0, 0.15)):
        junto = rng.standard_normal(n)
        for lado in (0, 1):
            r = np.sqrt(1 - larg) * junto + np.sqrt(larg) * rng.standard_normal(n)
            out[lado] += g * dsp.bandpass(r, f, 1.0) * np.exp(-6.91 * t / rt)
    out *= np.clip((t - 0.028) / 0.05, 0, 1) ** 1.5
    return out / np.sqrt((out ** 2).sum() / 2)


@lru_cache(maxsize=64)
def _primeiras(pan, longe):
    """Primeiras reflexões para uma fonte em `pan` (-1..1) a `longe` metros: duas cápsulas a 50 cm, abertas 45 graus para cada lado."""
    rng = np.random.default_rng([int((pan + 2) * 100), int(longe * 10)])
    ang = pan * np.radians(52)
    fx, fy, fz = OUVINTE[0] + longe * np.sin(ang), min(OUVINTE[1] + longe * np.cos(ang), SALA[1] - 1.0), 1.6
    n = int(0.16 * SR)
    ir = np.zeros((2, n))
    direto = longe
    for ix in range(-2, 3):
        for iy in range(-2, 3):
            for iz in range(-2, 3):
                bat = abs(ix) + abs(iy) + abs(iz)
                if not 1 <= bat <= 3:
                    continue
                p = [i * L + (c if i % 2 == 0 else L - c) for i, L, c in zip((ix, iy, iz), SALA, (fx, fy, fz))]
                espalha = int(8 + 26 * bat)                                  # pedra irregular: a reflexão chega borrada, igual nos dois ouvidos
                r = rng.standard_normal(espalha) * np.exp(-np.arange(espalha) / (espalha / 3))
                r /= np.sqrt((r ** 2).sum())
                for lado, sx in ((0, -0.25), (1, 0.25)):
                    dx, dy, dz = p[0] - OUVINTE[0] - sx, p[1] - OUVINTE[1], p[2] - OUVINTE[2]
                    d = float(np.sqrt(dx * dx + dy * dy + dz * dz))
                    k = int((d - direto) / 343 * SR)
                    if not 0 < k < n - 200:
                        continue
                    ouve = 0.6 + 0.4 * np.cos(np.arctan2(dx, dy) - np.radians(-45 if lado == 0 else 45))
                    g = 0.82 ** bat * direto / d * ouve
                    ir[lado, k:k + espalha] += g * r
    ir = np.stack([dsp.lowpass(c, 5200) for c in ir])
    return ir / np.sqrt((ir ** 2).sum() / 2)


@lru_cache(maxsize=12)
def _resposta(filtros, m):
    """Resposta em frequência dos filtros, para aplicar de uma vez (e circular, no laço)."""
    z = np.exp(-2j * np.pi * np.arange(m // 2 + 1) / m)
    H = np.ones(m // 2 + 1, complex)
    for tipo, f, q, g in filtros:
        b0, b1, b2, a1, a2 = (float(np.ravel(v)[0]) for v in dsp._coeffs(tipo, f, q, g))
        H *= (b0 + z * (b1 + z * b2)) / (1 + z * (a1 + z * a2))
    return H


@lru_cache(maxsize=2)
def _cauda_em(m):
    sala = _resposta((("highpass", 70, 0.5, 0.0),), m)
    return [np.fft.rfft(c, m) * sala for c in _cauda()]


def _tamanho(peca):
    N = int(round(peca.segundos * SR))
    return N, (N if peca.laco else dsp._nextpow2(N + int(3.3 * SR)))


def faixa(peca, cam, quem, humano=1.0):
    """Uma faixa: tudo o que o instrumento toca numa camada, sentado no salão. Estéreo [2, n], sem o volume da mesa."""
    N, m = _tamanho(peca)
    circular = peca.laco
    inst = INSTRUMENTOS[quem]
    rng = np.random.default_rng(zlib.crc32(f"{peca.nome}/{cam}/{quem}".encode()))
    L, R = np.zeros(N), np.zeros(N)
    evs = sorted((e for e in peca.eventos if e.camada == cam and e.quem == quem), key=lambda e: (e.t, e.midi or 0))
    puxa, junto, ultimas = 0.0, None, ()
    solto = {"tambor": 0.006, "golpe": 0.007, "arco": 0.012, "caixinha": 0.010}[inst.jeito] * humano
    for e in evs:
        if junto != e.t:                                                    # a deriva do músico: o próximo tempo lembra do anterior
            puxa = 0.6 * puxa + 0.64 * rng.normal(0, solto)
            junto = e.t
        onde = e.t * peca.beat + puxa + rng.normal(0, solto * 0.4)
        v = tuple(float(np.clip(x + rng.normal(0, 0.022 * humano), 0.05, 1.0)) for x in e.v)
        for atraso, y, pan, nome in nota(quem, e.midi, e.dur * peca.beat, v[0] if len(v) == 1 else v, rng, ligada=e.ligada, evita=ultimas,
                                         vozes=e.vozes, vindo=e.vindo if quem == "solo" else None, curta=e.curta):
            i = int(round(onde * SR)) + atraso
            a = (pan + 1) * np.pi / 4
            dt = int(round(pan * 0.00028 * SR))                              # o ouvido de cá recebe antes
            for alvo, g, k in ((L, np.cos(a), max(0, dt)), (R, np.sin(a), max(0, -dt))):
                _soma(alvo, y * g, i + k, circular)
            ultimas = (*ultimas[-2:], nome)
    F = [np.fft.rfft(c, m) for c in (L, R)]
    if inst.filtro:
        H = _resposta(inst.filtro, m)
        F = [f * H for f in F]
    mono = (F[0] + F[1]) * 0.7071
    perto = min(1.0, 8.0 / inst.longe)
    kp, kc = _db(PRIMEIRAS + inst.sala * 0.5) / perto ** 0.5, _db(CAUDA + inst.sala) / perto
    ir, cauda = _primeiras(round(inst.pan, 2), inst.longe), _cauda_em(m)
    out = np.empty((2, N), np.float32)
    for k in (0, 1):
        G = F[k] * _db(SECO) + kp * mono * np.fft.rfft(ir[k], m) + kc * (0.75 * F[k] + 0.25 * F[1 - k]) * cauda[k]
        out[k] = np.fft.irfft(G, m)[:N]
    return out


def _chave(peca, cam, quem):
    """Muda quando muda a parte, o instrumento ou o jeito de tocar: só então a faixa é refeita."""
    aqui = Path(__file__).parent
    evs = [e for e in peca.eventos if e.camada == cam and e.quem == quem]
    codigo = (aqui / "instrumentos.py").read_text(encoding="utf-8")
    codigo = codigo[codigo.index("#  Tímpano:"):]                            # a tabela entra só com a linha deste instrumento
    sala = inspect.getsource(faixa) + inspect.getsource(_primeiras) + inspect.getsource(_cauda) + f"{SECO}{PRIMEIRAS}{CAUDA}{SALA}{OUVINTE}"
    return hashlib.sha1(repr((peca.nome, peca.segundos, peca.beat, peca.laco, evs, INSTRUMENTOS[quem], codigo, sala)).encode()).hexdigest()[:16]


def _uma(args):
    peca, cam, quem, destino = args
    from .. import material
    material.USED.clear()
    x = faixa(peca, cam, quem)
    np.save(destino.with_suffix(".tmp.npy"), x)
    destino.with_suffix(".tmp.npy").replace(destino)
    destino.with_suffix(".json").write_text(json.dumps(sorted(material.USED)), encoding="utf-8")
    return destino.name


def preparar(pecas, paralelo=8):
    """Faz, em paralelo, as faixas que faltam. Devolve {peça: {(camada, instrumento): arquivo}}."""
    FAIXAS.mkdir(parents=True, exist_ok=True)
    mapa, falta = {}, []
    for p in pecas:
        for cam, quem in sorted({(e.camada, e.quem) for e in p.eventos}):
            f = FAIXAS / f"{p.nome}.{cam}.{quem}.{_chave(p, cam, quem)}.npy"
            mapa.setdefault(p.nome, {})[(cam, quem)] = f
            if not f.exists():
                for velho in FAIXAS.glob(f"{p.nome}.{cam}.{quem}.*"):
                    velho.unlink()
                falta.append((p, cam, quem, f))
    if falta:
        falta.sort(key=lambda a: -a[0].segundos * (1 + len([e for e in a[0].eventos if e.quem == a[2]]) / 400))
        with ProcessPoolExecutor(min(paralelo, len(falta))) as ex:
            for _ in ex.map(_uma, falta, chunksize=1):
                pass
    return mapa


def familias(peca, mapa, mudo=(), so=None):
    """Soma as faixas em famílias, com o volume da mesa e a equalização do conjunto."""
    N, m = _tamanho(peca)
    H = _resposta(MASTER, m)
    lado = _resposta(CENTRO, m)
    soma = {}
    for (cam, quem), f in mapa[peca.nome].items():
        if quem in mudo or (so and quem not in so):
            continue
        g = _db(INSTRUMENTOS[quem].ganho + MESA.get(quem, 0.0) + (MESA_TENSAO.get(quem, 0.0) if cam == "tensao" else 0.0))
        k = (cam, familia(quem))
        x = np.load(f) * np.float32(g)
        soma[k] = soma[k] + x if k in soma else x
    with ThreadPoolExecutor(4) as ex:
        def um(k):
            a, b = (np.fft.rfft(c, m) * H for c in soma[k])
            meio, dif = (a + b) / 2, (a - b) / 2 * lado                      # o grave fica no centro; a largura mora do médio para cima
            return k, np.stack([np.fft.irfft(z, m)[:N] for z in (meio + dif, meio - dif)]).astype(np.float32)
        return dict(ex.map(um, soma))


def _soma(alvo, y, i, circular):
    N = len(alvo)
    if circular:
        i %= N
        while len(y):
            m = min(len(y), N - i)
            alvo[i:i + m] += y[:m]
            y, i = y[m:], 0
        return
    if i < 0:
        y, i = y[-i:], 0
    m = min(len(y), N - i)
    if m > 0:
        alvo[i:i + m] += y[:m]


# ---------------------------------------------------------------------------------------------- fechamento

def _liso(n):
    """O próximo tamanho que a FFT faz depressa (só fatores 2, 3 e 5)."""
    melhor = dsp._nextpow2(n)
    for a in (1, 3, 5, 9, 15, 25, 27, 45, 75, 81, 125, 135, 225, 243):
        k = a << max(0, int(np.ceil(np.log2(n / a))))
        if n <= k < melhor:
            melhor = k
    return melhor


_K = (("highshelf", 1681.97, 0.707, 4.0), ("highpass", 38.13, 0.5, 0.0))


def _energia(st):
    """Energia (peso K) acumulada, somando os dois lados: qualquer janela sai por diferença."""
    m = _liso(st.shape[1] + 4096)
    H = _resposta(_K, m).astype(np.complex64)                               # 32 bits bastam para medir volume, e levam metade do tempo
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.map(lambda c: np.fft.irfft(np.fft.rfft(c.astype(np.float32), m) * H, m)[:st.shape[1]] ** 2, st)
    return np.concatenate([[0.0], np.cumsum(a + b, dtype=np.float64)])


def lufs(st):
    """Integrado, estéreo (BS.1770: soma das energias dos dois canais)."""
    return _blocos(st)[0]


def trechos(st, cortes):
    """Volume (LUFS sem porta) de cada trecho [(início s, fim s)]."""
    e = _energia(st)
    out = []
    for a, b in cortes:
        i, j = int(a * SR), min(int(b * SR), len(e) - 1)
        out.append(float(-0.691 + 10 * np.log10((e[j] - e[i]) / max(1, j - i) + 1e-12)))
    return out


def _blocos(st, janela=0.4, passo=0.1):
    e = _energia(st)
    w, h = int(janela * SR), int(passo * SR)
    i = np.arange(0, max(1, len(e) - w), h)
    ms = (e[np.minimum(i + w, len(e) - 1)] - e[i]) / w
    lv = -0.691 + 10 * np.log10(ms + 1e-12)
    g = ms[lv > -70]
    if not len(g):
        return -99.0, lv
    rel = -0.691 + 10 * np.log10(g.mean()) - 10
    g = ms[(lv > -70) & (lv > rel)]
    return float(-0.691 + 10 * np.log10(g.mean())), lv


def curva_de_volume(st, janela=3.0, passo=0.5):
    return _blocos(st, janela, passo)[1]


#  Equalização do conjunto: menos ronco, menos lama, a faixa dos avisos (1 a 5 kHz) aberta, um pouco de ar em cima.
MASTER = (("highpass", 32, 0.7, 0.0), ("peak", 240, 0.8, -1.5), ("peak", 2600, 0.7, -1.0), ("highshelf", 6500, 0.7, 5.0))
CENTRO = (("highpass", 140, 0.6, 0.0),)


def _carona(peca, n, camada="base"):
    """O volume que anda com a seção, em dB, com 0,8 s de passagem: em `secoes`, o terceiro valor é o da base (a mão sobe nos trechos calmos)
    e o quarto é o da tensão (que ali recua, para o respiro continuar respiro mesmo com o chefe quase morto)."""
    qual = 2 if camada == "base" else 3
    if not any(len(s) > qual for s in peca.secoes):
        return 1.0
    v = np.zeros(n)
    ini = [int((s[1] - 1) * peca.tempos * peca.beat * SR) for s in peca.secoes] + [n]
    for s, a, b in zip(peca.secoes, ini, ini[1:]):
        v[a:b] = s[qual] if len(s) > qual else 0.0
    w = int(0.8 * SR)
    j = np.hanning(w + 2)[1:-1]
    y = np.concatenate([v[-w:], v, v[:w]])
    c = np.fft.irfft(np.fft.rfft(y, _liso(len(y) + w)) * np.fft.rfft(j / j.sum(), _liso(len(y) + w)), _liso(len(y) + w))
    return 10 ** (c[w + w // 2 + w // 4:][:n] / 20)                         # a mão chega um pouco antes da seção


def fechar(partes, peca):
    """Comprime de leve, limita e leva ao volume da peça. Devolve ({camada: estéreo}, {(camada, família): estéreo}): as partes
    somadas dão o conjunto."""
    circular = peca.laco
    N = next(iter(partes.values())).shape[1]
    pre = min(N, 2 * SR) if circular else 0
    abre = (lambda x: np.concatenate([x[-pre:], x, x[:pre]])) if circular else (lambda x: x)
    mao = {c: _carona(peca, N, c) for c in ("base", "tensao")}
    partes = {k: np.stack([abre(c * mao[k[0]]) for c in v]) for k, v in partes.items()}
    corta = slice(pre, pre + N)
    base = sum(v for (c, _), v in partes.items() if c == "base")
    tudo = sum(partes.values())
    ganho = np.ones(base.shape[1]) * _db(peca.lufs - lufs(base[:, corta]))
    for volta in range(4):
        x = tudo * ganho
        env = dsp.follow(np.maximum(np.abs(x[0]), np.abs(x[1])), 0.012, 0.22)      # a cola: 1,5:1, só acima de -7 dB
        cola = 10 ** (-np.maximum(20 * np.log10(env + 1e-9) + 7.0, 0) * 0.33 / 20)
        lim = _ganho_do_limitador(np.concatenate([x * cola, base * ganho * cola]), fino=volta == 3)      # a base sozinha também cabe no teto
        g = ganho * cola * lim
        falta = peca.lufs - lufs((base * g)[:, corta])
        if volta < 3:
            ganho = ganho * _db(np.clip(falta, -6, 2.5))
    aperto = -20 * np.log10(cola * lim)[corta]                             # quanto a mesa segurou, para o medidor
    fechar.aperto = [round(float(np.percentile(aperto, q)), 1) for q in (50, 95, 99.9)]
    saida = {k: (v * g)[:, corta] for k, v in partes.items()}
    camadas = {}
    for (c, _), v in saida.items():
        camadas[c] = camadas.get(c, 0) + v
    if not circular:
        for v in (*camadas.values(), *saida.values()):
            f = int(0.35 * SR)
            v[:, -f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    return camadas, saida


def _ganho_do_limitador(st, teto=TETO, solta=0.09, antes=0.004, fino=True):
    """O mesmo desenho de `dsp.limit`, mas um ganho só para os dois lados (a imagem não balança)."""
    thr = _db(teto - 0.2)
    n = st.shape[1]
    pico = np.abs(st).max(axis=0)
    if fino:                                                                # o pico entre amostras, só onde ele pode passar do teto
        tam, borda = 1 << 16, 256
        nucleo = tam - 2 * borda

        def bloco(i):
            ini = min(max(0, i - borda), max(0, n - tam))
            j = min(n, i + nucleo)
            if pico[i:j].max(initial=0) < 0.6 * thr:
                return
            for c in st:
                o = np.abs(dsp.oversample(c[ini:ini + tam])).reshape(-1, 4).max(axis=1)
                pico[i:j] = np.maximum(pico[i:j], o[i - ini:j - ini])
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(bloco, range(0, n, nucleo)))
    w = max(3, int(antes * SR)) | 1
    pede = dsp._slide(np.minimum(1.0, thr / np.maximum(pico, 1e-12)), 2 * w + 1, np.minimum)
    red = -np.log(np.maximum(pede, 1e-6))
    blk = 32
    nb = -(-n // blk)
    pk = np.pad(red, (0, nb * blk - n)).reshape(nb, blk).max(axis=1)
    k, s = np.exp(-blk / (solta * SR)), 0.0
    for i in range(nb):
        s = max(pk[i], s * k)
        pk[i] = s
    preso = np.maximum(red, np.interp(np.arange(n), np.arange(nb) * blk + blk, pk))
    win = np.hanning(w + 2)[1:-1]
    return np.exp(-np.convolve(np.pad(preso, w // 2, mode="edge"), win / win.sum(), "valid"))
