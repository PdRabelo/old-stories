"""Mede cada gravação da orquestra: a fundamental de verdade (os nomes erram a oitava e às vezes a nota), quando o ataque chega, o volume do
trecho sustentado e onde a nota pode dar a volta. Guarda em `out/trilha/medidas.json`; refaz só o que faltar.

A fundamental sai em dois passos: uma pontuação por série harmônica escolhe a oitava, e a média dos desvios dos parciais (pesada pela força de
cada um) dá os centésimos de semitom. Sino, mbira, vibrafone e tímpano não têm série harmônica: neles vale só o parcial que o ouvido escuta."""
from __future__ import annotations

import json
import re
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np

from .. import acervo, dsp, material
from ..dsp import SR

CACHE = acervo.HERE.parent / "out" / "trilha" / "medidas.json"
BARRA = ("orq_mbira", "orq_glock", "orq_vibrafone", "orq_sino")                     # um parcial só decide a nota
SEM_NOTA = ("orq_tambor_gigante", "orq_tambor_grave", "orq_tambor_medio", "orq_bumbo", "orq_gongo", "orq_prato")
CURTO = ("_spic", "_stac", "_pizz")
NOMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
#  onde o instrumento de fato toca (Hz)
FAIXA = {"orq_celo": (60, 720), "orq_viola": (120, 1300), "orq_violino": (185, 2700), "orq_baixo": (30, 300), "orq_harpa": (30, 3200),
         "orq_trompa": (50, 720), "orq_trombone": (50, 620), "orq_tuba": (38, 320), "orq_fagote": (50, 660), "orq_clarinete": (130, 1600),
         "orq_flauta": (240, 2400), "orq_orgao": (28, 2200), "orq_timpano": (55, 300), "orq_mbira": (50, 2400), "orq_glock": (380, 4400),
         "orq_vibrafone": (160, 1400), "orq_sino": (240, 1500)}


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def midi(f):
    return 69 + 12 * np.log2(f / 440.0)


def _faixa(cat):
    base = max((k for k in FAIXA if cat.startswith(k)), key=len)
    return FAIXA[base]


def espectro(x):
    """Magnitude com zeros: passo de ~0,08 Hz."""
    n = 1 << 19
    w = x * np.hanning(len(x))
    return np.abs(np.fft.rfft(w, n)), SR / n


def pico(X, df, f, cents=70):
    a, b = int(f * 2 ** (-cents / 1200) / df), int(f * 2 ** (cents / 1200) / df) + 2
    if b >= len(X) - 1:
        return None, 0.0
    i = a + int(X[a:b].argmax())
    y0, y1, y2 = np.log(X[i - 1:i + 2] + 1e-12)
    d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-12)
    return (i + float(np.clip(d, -1, 1))) * df, float(X[i])


def fundamental(x, cat, titulo):
    lo, hi = _faixa(cat)
    m = re.search(r"[_ ]([A-G]#?)-?\d", titulo) if cat not in ("orq_timpano", "orq_timpano_rufo", "orq_orgao") else None
    classes = [NOMES[m.group(1)]] if m else range(12)
    X, df = espectro(x)
    if cat.startswith("orq_timpano"):                                              # o modo (1,1): o mais forte da faixa
        a, b = int(lo / df), int(hi / df)
        f, _ = pico(X, df, (a + int(X[a:b].argmax())) * df, 30)
        return f
    best = None
    for c in classes:
        for o in range(0, 9):
            f = hz(12 * o + c)
            if not lo * 0.94 <= f <= hi * 1.06:
                continue
            if cat in BARRA:
                _, a = pico(X, df, f)
                s = a
            else:
                amps = np.array([pico(X, df, f * k, 45)[1] for k in range(1, 13) if f * k < 9000])
                half = np.array([pico(X, df, f * (k + 0.5), 45)[1] for k in range(0, 8) if f * (k + 0.5) < 9000])
                w = 0.84 ** np.arange(len(amps))
                k = min(len(half), len(w))
                s = float((np.sqrt(amps) * w).sum() - 0.9 * (np.sqrt(half[:k]) * w[:k]).sum())            # sobra no meio = oitava abaixo
            if best is None or s > best[0]:
                best = (s, f)
    f = best[1]
    if cat in BARRA:
        return pico(X, df, f, 80)[0]
    devs, ws = [], []
    top = max(pico(X, df, f * k, 45)[1] for k in range(1, 7) if f * k < 9000)
    for k in range(1, 9):
        if f * k < 9000:
            p, a = pico(X, df, f * k, 60)
            if p and a > 0.03 * top:
                devs.append(1200 * np.log2(p / (f * k)))
                ws.append(np.sqrt(a) * (1.0 if k < 5 else 0.5))
    d = float(np.average(devs, weights=ws))
    med = float(np.median(devs))
    return f * 2 ** ((d if abs(d - med) < 8 else med) / 1200)


def _um(args):
    nome, cat, titulo = args
    x = np.array(material._load(nome))
    n = int(0.01 * SR)
    m = len(x) // n
    e = np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1)) + 1e-9
    s = np.convolve(np.pad(e, 4, mode="edge"), np.ones(9) / 9, "valid")
    curto = any(c in cat for c in CURTO) or cat in BARRA + SEM_NOTA + ("orq_harpa", "orq_timpano")
    top = int(e.argmax()) if curto else int(np.argmax(s > 0.8 * np.percentile(s, 85)))
    ref = e[top] if curto else s[top]
    ataque = int(np.argmax(e > (0.5 if curto else 0.45) * ref)) * 0.01
    out = {"c": cat, "t": titulo, "s": round(len(x) / SR, 3), "ataque": round(ataque, 3)}
    if curto:
        a = max(0, top - 2)
        out["vol"] = round(float(np.sqrt(np.mean(x[a * n:(a + 14) * n] ** 2))), 5)                       # os 140 ms do golpe
    else:
        a, b = min(m - 20, top), max(top + 20, int(m * 0.9))
        out["vol"] = round(float(np.sqrt(np.mean(x[a * n:b * n] ** 2))), 5)
    if cat not in SEM_NOTA:
        if curto:
            seg = x[int(ataque * SR) + int(0.02 * SR):][:int((1.6 if cat in BARRA or cat in ("orq_harpa", "orq_timpano") else 0.45) * SR)]
        else:
            seg = x[int((top * 0.01 + 0.1) * SR):][:int(3.0 * SR)]
        f = fundamental(seg, cat, titulo)
        out["hz"] = round(float(f), 3)
        out["midi"] = round(float(midi(f)), 3)
    P = np.abs(np.fft.rfft(x[:int(4 * SR)])) ** 2
    fr = np.fft.rfftfreq(min(len(x), int(4 * SR)), 1 / SR)
    out["centro"] = int((P * fr).sum() / P.sum())
    return nome, out


@lru_cache(maxsize=1)
def medidas():
    """{nome: medidas} das gravações `orq_*` que existem nesta máquina."""
    have = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    todo = [(i["n"], i["c"], i["t"]) for i in acervo.load() if i["c"].startswith("orq_") and i["n"] not in have
            and any((d / f"{i['n']}.flac").exists() for d in (acervo.USED, acervo.LIB))]
    if todo:
        with ProcessPoolExecutor() as ex:
            have.update(dict(ex.map(_um, todo, chunksize=8)))
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(dict(sorted(have.items())), ensure_ascii=False, indent=0), encoding="utf-8")
    return have


if __name__ == "__main__":
    for k, v in medidas().items():
        nota = ""
        if "midi" in v:
            r = round(v["midi"])
            nota = f"{list(NOMES)[r % 12]}{r // 12 - 1} {100 * (v['midi'] - r):+5.0f}c"
        print(f"{k:24s} {v['t'][:34]:34s} {nota:12s} {v.get('hz', 0):8.2f} s={v['s']:.2f} atq={v['ataque']:.2f} vol={v['vol']:.3f} c={v['centro']}")
