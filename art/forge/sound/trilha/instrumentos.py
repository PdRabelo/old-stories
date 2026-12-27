"""Os instrumentos da trilha: cada um é um conjunto de gravações (`afinar.medidas`) com um jeito de tocar. Uma nota escolhe a gravação mais
próxima da altura e da força pedidas, afina por reamostragem curta, encaixa o ataque no tempo e, se for sustentada, dá a volta por dentro do
trecho firme. Naipes tocam em duas ou três vozes, cada uma com a sua gravação, a sua afinação e o seu atraso: é o que dá largura de naipe."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from .. import dsp, material
from ..dsp import SR
from . import afinar

FORCAS = {"ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}


@dataclass(frozen=True)
class Inst:
    jeito: str                       # arco (sustenta) | golpe (toca inteira) | tambor (sem nota) | caixinha
    fontes: tuple = ()               # categorias do acervo
    pan: float = 0.0                 # -1 esquerda .. 1 direita
    longe: float = 8.0               # metros até quem ouve
    largura: float = 0.2             # espalhamento das vozes do naipe
    vozes: int = 1
    ataque: float = 0.09             # quanto a nota leva para falar (arco)
    solta: float = 0.22              # quanto leva para sumir
    ganho: float = 0.0               # dB na mesa
    sala: float = 0.0                # dB a mais (ou a menos) de sala
    filtro: tuple = ()               # ((tipo, Hz, q, dB), ...): o corte do naipe na mesa
    so: str = ""                     # expressão regular nos títulos
    apaga: float = 0.0               # golpe: encurta a queda (s)


#  Lugares: a orquestra em meia-lua na frente de quem luta, num salão de pedra de 25 x 25 x 8 m.
_SEM_LAMA = (("lowshelf", 180, 0.7, -3.0),)
_MACIO = (("peak", 2600, 0.8, -3.5),)                       # abre a faixa dos avisos da luta (1 a 5 kHz)
INSTRUMENTOS = {
    "violinos": Inst("arco", ("orq_violino",), -0.50, 8, 0.35, 3, 0.11, 0.28, 0.0, filtro=_MACIO),
    "violinos_trem": Inst("arco", ("orq_violino_trem",), -0.55, 9, 0.35, 2, 0.05, 0.25, -2.0, filtro=(("peak", 3000, 0.7, -5.0),)),
    "violinos_curto": Inst("golpe", ("orq_violino_spic",), -0.50, 8, 0.30, 2, ganho=-1.0, filtro=_MACIO),
    "violas": Inst("arco", ("orq_viola",), 0.12, 8, 0.30, 3, 0.11, 0.28, 0.0, filtro=_MACIO),
    "violas_trem": Inst("arco", ("orq_viola_trem",), 0.15, 9, 0.30, 2, 0.05, 0.25, -1.5, filtro=_MACIO),
    "violas_curto": Inst("golpe", ("orq_viola_spic",), 0.10, 8, 0.25, 2, ganho=0.0, filtro=_MACIO),
    "celos": Inst("arco", ("orq_celo",), 0.45, 7, 0.25, 3, 0.10, 0.28, 0.5),
    "celos_trem": Inst("arco", ("orq_celo_trem",), 0.45, 8, 0.25, 2, 0.05, 0.25, -1.0),
    "celos_curto": Inst("golpe", ("orq_celo_spic",), 0.42, 7, 0.22, 2, ganho=0.5),
    "celos_pizz": Inst("golpe", ("orq_celo_pizz",), 0.42, 7, 0.20, 2, ganho=-1.0),
    "baixos": Inst("arco", ("orq_baixo",), 0.25, 9, 0.10, 2, 0.10, 0.25, 0.0, sala=-3),
    "baixos_curto": Inst("golpe", ("orq_baixo_spic",), 0.25, 9, 0.10, 2, ganho=0.5, sala=-3),
    "baixos_pizz": Inst("golpe", ("orq_baixo_pizz",), 0.25, 8, 0.10, 2, ganho=0.0, sala=-3),
    "solo": Inst("arco", ("orq_violino_solo",), -0.18, 5, 0.0, 1, 0.09, 0.30, 0.0, sala=2.5, filtro=(("peak", 2800, 0.8, -4.0),)),
    "harpa": Inst("golpe", ("orq_harpa",), -0.68, 8, 0.10, 1, ganho=-1.0, sala=1.0),
    "trompas": Inst("arco", ("orq_trompa",), -0.32, 12, 0.22, 2, 0.05, 0.20, 0.0, sala=1.0),
    "trompas_curto": Inst("golpe", ("orq_trompa_stac",), -0.32, 12, 0.22, 2, ganho=0.0, sala=1.0),
    "trombones": Inst("arco", ("orq_trombone",), 0.40, 13, 0.20, 2, 0.04, 0.18, 0.0, filtro=(("peak", 2400, 0.8, -2.5),)),
    "trombones_curto": Inst("golpe", ("orq_trombone_stac",), 0.40, 13, 0.20, 2, ganho=0.0, filtro=(("peak", 2400, 0.8, -3.0),)),
    "tuba": Inst("arco", ("orq_tuba",), 0.18, 13, 0.0, 1, 0.04, 0.18, 0.0, sala=-2),
    "tuba_curto": Inst("golpe", ("orq_tuba_stac",), 0.18, 13, 0.0, 1, ganho=0.0, sala=-2),
    "fagotes": Inst("arco", ("orq_fagote",), 0.05, 10, 0.18, 2, 0.05, 0.16, -1.0),
    "clarinete": Inst("arco", ("orq_clarinete",), -0.10, 10, 0.0, 1, 0.07, 0.18, -1.0),
    "flauta": Inst("arco", ("orq_flauta",), -0.05, 10, 0.0, 1, 0.07, 0.20, -1.0, sala=1.5),
    "orgao": Inst("arco", ("orq_orgao",), 0.0, 16, 0.8, 2, 0.12, 0.35, -3.0, sala=2.0, filtro=_SEM_LAMA),
    "coro": Inst("arco", ("voz",), 0.0, 14, 0.85, 6, 0.16, 0.40, 0.0, sala=3.0, filtro=(("lowshelf", 160, 0.7, -3.0), ("peak", 2700, 0.8, -3.0))),
    "garganta": Inst("arco", ("garganta",), 0.0, 12, 0.5, 2, 0.30, 0.60, 0.0, sala=1.0),
    "timpano": Inst("golpe", ("timpano",), -0.12, 13, 0.0, 1, ganho=0.0, sala=-1.0),
    "bumbo": Inst("tambor", ("orq_bumbo",), 0.0, 14, 0.0, 1, ganho=0.0, sala=-2.0, so=r"^bdrum\d?_(ppp|pp|p|mp|f|ff|fff)_"),
    "bumbo_seco": Inst("tambor", ("orq_bumbo",), 0.0, 12, 0.0, 1, ganho=0.0, sala=-2.0, so=r"^bdrum_muted_"),
    "gigante": Inst("tambor", ("orq_tambor_gigante",), -0.30, 11, 0.15, 1, ganho=0.0, so=r"(Mallet|Hand|Sticks)_hit_"),
    "tenor_grave": Inst("tambor", ("orq_tambor_grave",), 0.55, 11, 0.12, 1, ganho=0.0),
    "tenor_medio": Inst("tambor", ("orq_tambor_medio",), -0.58, 11, 0.12, 1, ganho=0.0),
    "aro": Inst("tambor", ("orq_tambor_gigante",), 0.20, 10, 0.1, 1, ganho=-3.0, so=r"rimshot"),
    "gongo": Inst("tambor", ("orq_gongo",), 0.60, 15, 0.0, 1, ganho=0.0, so=r"^gong_hit_(pppp|ppp|pp|p|mp|mf|f|ff)(_\d)?$", filtro=(("highshelf", 2500, 0.7, -5.0),)),
    "prato": Inst("tambor", ("orq_prato",), 0.45, 13, 0.0, 1, ganho=0.0, so=r"hit_", filtro=(("peak", 3000, 0.6, -5.0),)),
    "prato_cresce": Inst("tambor", ("orq_prato",), 0.45, 13, 0.0, 1, ganho=0.0, so=r"cresc", filtro=(("peak", 3000, 0.6, -5.0),)),
    "sino": Inst("golpe", ("orq_sino",), 0.30, 15, 0.0, 1, ganho=0.0, sala=2.0, filtro=(("highshelf", 2400, 0.7, -4.0),)),
    "vibrafone": Inst("golpe", ("orq_vibrafone",), -0.25, 9, 0.0, 1, ganho=0.0, sala=1.0),
    "caixinha": Inst("caixinha", ("caixinha",), -0.06, 3.5, 0.0, 1, ganho=0.0, sala=3.0),
}

#  Tímpano: o que mais soa em vários destes tambores é a quinta; a nota que o ouvido segue é o modo (1,1), conferido no espectro de cada um.
TIMPANOS = {"1C": 87.2, "2A": 99.3, "2B": 112.2, "3A": 116.8, "3B": 131.0, "3C": 146.9, "4A": 177.5, "5A": 197.5}
#  Coro: uma nota sustentada de dois cantores (o trecho firme), somada em seis vozes. (gravação, começo, fim, Hz)
VOZES = (("canto_0021", 0.25, 3.35, 262.2), ("canto_0022", 0.10, 3.80, 130.95), ("canto_0010", 0.18, 2.30, 131.0))
GARGANTA = ("canto_0029", 0.10, 2.35, 116.7)
CAIXINHA = ("sino_0049", 670.2)                                   # uma nota de caixinha de música de verdade


@dataclass
class Zona:
    nome: str
    midi: float
    camada: int
    x: np.ndarray = field(repr=False, default=None)
    vol: float = 1.0
    fala: int = 0                   # amostra em que a nota já falou (75% do volume firme)
    fim: int = 0                    # última amostra firme
    bate: int = 0                   # golpe: amostra que o ouvido põe no tempo


def _env(x, w=441):
    m = len(x) // w
    return np.sqrt(np.mean(x[:m * w].reshape(m, w) ** 2, axis=1)) + 1e-9


def _pronta(nome, midi, camada, jeito, a=0.0, b=None):
    x = np.array(material._read(nome), dtype=np.float32)
    x = x[int(a * SR):] if b is None else x[int(a * SR):int(b * SR)]
    x = x - x.mean()
    e = _env(x)
    if jeito == "arco":
        s = np.convolve(np.pad(e, 4, mode="edge"), np.ones(9) / 9, "valid")
        firme = np.percentile(s, 70)
        i = int(np.argmax(s > 0.75 * firme))
        j = len(s) - 1 - int(np.argmax(s[::-1] > 0.6 * firme))
        vol = float(np.sqrt(np.mean(x[i * 441:max(j, i + 20) * 441] ** 2)))
        return Zona(nome, midi, camada, x, vol, i * 441, j * 441)
    top = int(e[:int(0.5 * SR / 441)].argmax())
    bate = int(np.argmax(e > 0.5 * e[top])) * 441
    vol = float(np.sqrt(np.mean(x[max(0, top - 2) * 441:(top + 12) * 441] ** 2)))
    return Zona(nome, midi, camada, x, vol, 0, len(x), bate)


REAL = ("orq_harpa", "orq_violino_solo", "orq_sino")               # nestes o nome da gravação já diz a oitava certa; nos outros, uma abaixo


def _altura(m):
    """A nota medida, com a oitava conferida pelo nome (os golpes curtos às vezes medem uma oitava errada). O sino soa no nome: o que se mede
    nele é um parcial de cima."""
    k = re.search(r"[_ ]?([A-G]#?)(\d)(?=_|$)", m["t"])
    if m["c"] in ("orq_orgao", "orq_mbira") or not k or "midi" not in m:
        return m.get("midi", 60.0)
    nome = afinar.NOMES[k.group(1)] + 12 * (int(k.group(2)) + 1) + (0 if m["c"] in REAL else 12)
    desvio = (m["midi"] - nome + 6) % 12 - 6
    return nome + (desvio if m["c"] != "orq_sino" else float(np.clip(desvio, -0.1, 0.1)))


def _camada(titulo):
    m = re.search(r"_v(\d)", titulo)
    if m:
        return int(m.group(1))
    m = re.search(r"_(ppp|pp|p|mp|mf|fff|ff|f)(?:\d|_|$)", titulo)
    return FORCAS[m.group(1)] if m else 0


@lru_cache(maxsize=64)
def zonas(nome):
    """As gravações do instrumento, já lidas; e as camadas de força que existem."""
    inst = INSTRUMENTOS[nome]
    out = []
    for fonte in inst.fontes:
        if fonte == "voz":
            out += [_pronta(n, float(afinar.midi(f)), 0, "arco", a, b) for n, a, b, f in VOZES]
        elif fonte == "garganta":
            n, a, b, f = GARGANTA
            out.append(_pronta(n, float(afinar.midi(f)), 0, "arco", a, b))
        elif fonte == "timpano":
            for n, m in afinar.medidas().items():
                k = re.match(r"Timpani(\d[A-E])_hit_v(\d)", m["t"])
                if k and m["c"] == "orq_timpano" and k.group(1) in TIMPANOS and not (k.group(1) == "1C" and k.group(2) != "5"):
                    out.append(_pronta(n, float(afinar.midi(TIMPANOS[k.group(1)])), int(k.group(2)), "golpe"))
        elif fonte != "caixinha":
            for n, m in afinar.medidas().items():
                if m["c"] == fonte and (not inst.so or re.search(inst.so, m["t"])):
                    t = m["t"]
                    if fonte == "orq_orgao" and m["midi"] < 60 and "Pedal" not in t:
                        continue                                           # abaixo do dó central, o pedal
                    out.append(_pronta(n, _altura(m), _camada(t), inst.jeito))
    niveis = sorted({z.camada for z in out})
    return out, niveis


# ---------------------------------------------------------------------------------------------- leitura

def ler(x, passo, n, inicio=0.0):
    """`n` amostras de `x` a partir de `inicio`, andando `passo` por amostra (número ou curva): interpolação cúbica."""
    pos = inicio + (np.arange(n) * passo if np.ndim(passo) == 0 else np.concatenate([[0], np.cumsum(passo[:n - 1])]))
    i = np.clip(pos.astype(np.int64), 1, len(x) - 3)
    f = (pos - i).astype(np.float32)
    a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    y = b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
    y[pos >= len(x) - 3] = 0
    return y


def _volta(z, precisa, rng, inicio):
    """O trecho firme da nota até ter `precisa` amostras: cada volta procura o ponto em que a onda casa e emenda cruzando."""
    y = z.x[inicio:z.fim]
    if len(y) >= precisa:
        return z.x[inicio:inicio + precisa] if inicio + precisa <= len(z.x) else y
    k = min(int(0.30 * SR), max(1000, (z.fim - z.fala) // 4))
    base0 = z.fala + int(0.25 * SR)
    partes, tam = [y], len(y)
    while tam < precisa:
        cauda = partes[-1][-k:]
        sobra = z.fim - base0 - 2 * k
        p = base0 + (int(rng.integers(0, max(1, sobra // 2))) if sobra > 0 else 0)
        r = min(1200, z.fim - p - k - 1)
        busca = z.x[p:p + k + max(r, 1)]
        N = dsp._nextpow2(len(busca) + k)
        c = np.fft.irfft(np.fft.rfft(busca, N) * np.conj(np.fft.rfft(cauda, N)), N)[:max(r, 1)]
        d = int(c.argmax())
        entra = z.x[p + d:z.fim]
        kk = min(k, len(entra) - 1)
        q = float(np.clip((cauda[-kk:] * entra[:kk]).sum() / (np.linalg.norm(cauda[-kk:]) * np.linalg.norm(entra[:kk]) + 1e-9), 0, 1))
        w = np.linspace(0, np.pi / 2, kk)
        a, b = np.cos(w), np.sin(w)
        norma = np.sqrt(a * a + b * b + 2 * q * a * b)
        partes[-1] = np.concatenate([partes[-1][:-kk], (cauda[-kk:] * a + entra[:kk] * b) / norma])
        partes.append(entra[kk:])
        tam = sum(map(len, partes))
        partes = [np.concatenate(partes)]
    return partes[0][:precisa]


def _db(v):
    return 10 ** (30.0 * (v - 1.0) / 20)                    # força 1 = 0 dB; 0,5 = -15 dB


def _pesos(v, niveis):
    """Quanto de cada camada de força toca numa força `v` (número ou curva)."""
    if len(niveis) == 1:
        return [(niveis[0], np.ones_like(np.asarray(v, float)))]
    pos = np.clip((np.asarray(v, float) - 0.30) / 0.55, 0, 1) * (len(niveis) - 1)
    out = []
    for j, n in enumerate(niveis):
        w = np.clip(1 - np.abs(pos - j), 0, 1)
        if np.max(w) > 0.01:
            out.append((n, np.sqrt(w)))
    return out


def _escolhe(lista, midi, camada, ordem, rng, evita=()):
    c = [z for z in lista if z.camada == camada] or lista
    c = sorted(c, key=lambda z: (abs(z.midi - midi) + (3.0 if z.nome in evita else 0) + 1e-3 * rng.random()))
    perto = [z for z in c if abs(z.midi - midi) < abs(c[0].midi - midi) + (4.2 if ordem else 0.6)]
    return perto[ordem % len(perto)] if ordem else perto[int(rng.integers(0, len(perto)))]


def nota(nome, midi, dur, v, rng, ligada=False, evita=(), vozes=None, vindo=None, curta=None):
    """[(atraso em amostras, onda mono, pan, gravação)] de uma nota. `v`: força, ou (força no começo, no fim), ou (começo, meio, fim).
    `vindo`: a nota anterior, para o violino solo escorregar até esta."""
    inst = INSTRUMENTOS[nome]
    lista, niveis = zonas(nome)
    pontos = np.atleast_1d(np.asarray(v, float))
    vm = float(pontos.max())
    out = []
    if inst.jeito == "caixinha":
        return [(0, _caixinha(midi, float(pontos[0]), rng), inst.pan, "")]
    if nome == "prato_cresce":
        return [_cresce(lista, dur, vm, rng, inst)]
    if inst.jeito in ("golpe", "tambor"):
        for k in range(inst.vozes if vozes is None else vozes):
            w = max(_pesos(vm, niveis), key=lambda p: float(p[1]))[0]
            if inst.jeito == "tambor":
                c = [z for z in lista if z.camada == w and z.nome not in evita] or [z for z in lista if z.camada == w]
                z, passo = c[int(rng.integers(0, len(c)))], 2 ** ((midi or 0.0) / 12)
            else:
                z = _escolhe(lista, midi, w, k, rng, evita)
                passo = 2 ** ((midi - z.midi + rng.normal(0, 0.025)) / 12)
            y = ler(z.x, passo, int((len(z.x) - 4) / passo))
            cauda = curta or inst.apaga
            if cauda:
                t = np.maximum(0, np.arange(len(y)) / SR - cauda)
                y = y * np.exp(-t / 0.09)
            y = y / z.vol * _db(vm) * 0.1 / np.sqrt(inst.vozes)
            atraso = -int(z.bate / passo) + (int(abs(rng.normal(0, 0.006)) * SR) if k else 0)
            out.append((atraso, dsp.fades(y, 0.001, 0.02), _pan(inst, k, rng), z.nome))
            evita = (*evita, z.nome)
        return out
    n = int((dur + inst.solta) * SR)
    ata = inst.ataque * (0.8 if vm > 0.7 else 1.0) * (1.15 if ligada else 1.0)
    curva = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(pontos)), pontos) if len(pontos) > 1 else None
    for k in range(inst.vozes if vozes is None else vozes):
        y = np.zeros(n)
        desvio = rng.normal(0, 0.03 if inst.vozes > 1 else 0.015) + (0.045 * (k - 2.5) if nome == "coro" else 0)
        larga = rng.random()
        for camada, peso in _pesos(curva if curva is not None else vm, niveis):
            z = _escolhe(lista, midi, camada, k if nome != "coro" else 0, rng) if nome != "coro" else _voz(lista, midi, k)
            passo = 2 ** ((midi - z.midi + desvio) / 12)
            inicio = max(0, z.fala - int(ata * SR * passo * (0.5 if ligada else 1.0)))
            if nome in ("coro", "garganta") or (ligada and z.fim - z.fala > 3 * SR):
                inicio += int(larga * 0.45 * SR)                          # cada voz entra noutro ponto da gravação
            fonte = _volta(z, int(n * passo) + 8, rng, inicio)
            if vindo is not None and abs(vindo - midi) <= 12 and ligada:
                t = np.arange(n) / SR
                giro = (vindo - midi) * 0.55 * np.exp(-(t / 0.045) ** 2)          # o dedo escorrega para a nota
                som = ler(fonte, passo * 2 ** (giro / 12), n)
            else:
                som = ler(fonte, passo, n)
            y += som / z.vol * peso
        y *= 0.1 * (_db(curva) if curva is not None else _db(vm)) / np.sqrt(inst.vozes)
        a = int(ata * SR)
        y[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** (1.0 if ligada else 1.4)
        r = int(inst.solta * SR)
        y[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 1.5
        if vm < 0.5 and len(niveis) > 1:
            y = dsp.filt(y, "highshelf", 2200, 0.7, -14.0 * (0.5 - vm))              # tocar fraco também escurece
        atraso = -int(ata * 0.7 * SR) + (int(abs(rng.normal(0, 0.010)) * SR) if k else 0)
        out.append((atraso, y, _pan(inst, k, rng), z.nome))
    return out


def _cresce(lista, dur, v, rng, inst):
    """O prato que cresce até o fim da nota: a gravação cujo auge chega na hora mais parecida, encostada pelo auge, e abafada depois dele."""
    auge = lambda z: int(np.argmax(np.convolve(_env(z.x, 2205), np.ones(5) / 5, "same"))) * 2205
    z = min(lista, key=lambda z: abs(auge(z) / SR - dur))
    p, n = auge(z), int(dur * SR)
    y = z.x[max(0, p - n):p + int(1.2 * SR)].astype(float) / np.abs(z.x[max(0, p - 4410):p + 4410]).max() * 0.35
    sobe = min(n, p)
    y[:sobe] *= np.linspace(0, 1, sobe) ** 0.7
    y[sobe:] *= np.exp(-np.arange(len(y) - sobe) / SR / 0.28)
    return max(0, n - p), dsp.fades(y * _db(v), 0.05, 0.1), inst.pan, z.nome


def _voz(lista, midi, k):
    """Coro: alterna os cantores entre as vozes, desde que a mudança fique em até 5 semitons (senão a voz vira outra pessoa)."""
    perto = sorted(lista, key=lambda z: abs(z.midi - midi))
    bons = [z for z in perto if abs(z.midi - midi) <= abs(perto[0].midi - midi) + 1.0]
    return bons[k % len(bons)]


def _pan(inst, k, rng):
    if inst.vozes == 1:
        return float(np.clip(inst.pan + rng.uniform(-1, 1) * inst.largura, -1, 1))
    return float(np.clip(inst.pan + inst.largura * (2 * k / (inst.vozes - 1) - 1), -1, 1))


@lru_cache(maxsize=8)
def _pecas_da_caixinha():
    corpo = _pronta(CAIXINHA[0], float(afinar.midi(CAIXINHA[1])), 0, "golpe")
    med = afinar.medidas()
    lingua = [_pronta(n, _altura(m), 0, "golpe") for n, m in med.items() if m["c"] == "orq_mbira" and m["s"] > 0.9 and m["midi"] > 55]
    vidro = [_pronta(n, _altura(m), 0, "golpe") for n, m in med.items() if m["c"] == "orq_glock" and "soft" in m["t"]]
    return corpo, lingua, vidro


def _caixinha(midi, v, rng):
    """A caixinha: a nota gravada de uma, com o estalo da lingueta (mbira) e um fio de vidro (glockenspiel macio) em cima."""
    corpo, lingua, vidro = _pecas_da_caixinha()
    n = int(3.4 * SR)
    y = np.zeros(n)
    for z, ganho, queda in ((corpo, 1.0, None), (min(lingua, key=lambda z: abs(z.midi - midi)), 0.34, 0.5),
                            (min(vidro, key=lambda z: abs(z.midi - midi - (12 if midi < 78 else 0))), 0.16 if midi < 78 else 0.22, 1.2)):
        alvo = midi + 12 if ganho == 0.16 else midi
        passo = 2 ** ((alvo - z.midi) / 12)
        s = ler(z.x, passo, min(n, int((len(z.x) - 4) / passo)), max(0, z.bate - 0.004 * SR))
        if queda:
            s = s * np.exp(-np.arange(len(s)) / SR / queda)
        y[:len(s)] += s / z.vol * ganho
    y = dsp.highpass(y, 260, order=2)                               # a gravação traz ronco de fundo abaixo da nota
    t = np.arange(n) / SR
    y *= np.exp(-np.maximum(0, t - 1.2) / 0.9) * _db(v) * 0.1
    return dsp.fades(y, 0.0015, 0.1)
