"""As medidas da trilha. Quem escreve não ouve: cada afirmação sobre a música tem um número daqui.

`python -m forge.sound.trilha medir [peça]`: volume por seção e por família, espectro por faixa, largura estéreo, emenda do laço, afinação de
cada nota contra a partitura, choques de harmonia e quanto cada linha aparece no meio das outras."""
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .. import dsp
from ..dsp import SR
from . import afinar, mistura
from .instrumentos import INSTRUMENTOS

NOMES = "C C# D Eb E F F# G Ab A Bb B".split()
FAIXAS_HZ = ((0, 60), (60, 150), (150, 900), (900, 2000), (2000, 5000), (5000, 20000))
LINHAS = ("caixinha", "solo", "flauta", "violinos", "violas", "celos", "trompas", "trombones", "coro")


def nome(m):
    return f"{NOMES[int(round(m)) % 12]}{int(round(m)) // 12 - 1}"


def _pico(x):
    """Pico entre amostras, em blocos."""
    t = 1 << 16
    return max(np.abs(dsp.oversample(x[i:i + t] if i + t <= len(x) else np.pad(x[i:], (0, t - len(x[i:]))))[200:-200]).max() for i in range(0, len(x), t - 128))


def secoes(peca):
    if not peca.secoes:
        return [("tudo", 0.0, peca.segundos)]
    ini = [(s[0], (s[1] - 1) * peca.tempos * peca.beat) for s in peca.secoes]
    return [(n, a, ini[i + 1][1] if i + 1 < len(ini) else peca.segundos) for i, (n, a) in enumerate(ini)]


def espectro(st):
    """Fração da energia por faixa."""
    P = sum(np.abs(np.fft.rfft(c, mistura._liso(len(c)))) ** 2 for c in st)
    f = np.linspace(0, SR / 2, len(P))
    t = P.sum() + 1e-20
    return [round(float(P[(f >= a) & (f < b)].sum() / t), 3) for a, b in FAIXAS_HZ]


def oitavas(st):
    """Nível por oitava em relação à de 500 Hz (dB): orquestra gravada cai uns 3 a 6 dB por oitava acima dela."""
    P = sum(np.abs(np.fft.rfft(c, mistura._liso(len(c)))) ** 2 for c in st)
    f = np.linspace(0, SR / 2, len(P))
    v = {c: 10 * np.log10(P[(f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)].sum() + 1e-20) for c in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)}
    return " ".join(f"{c}:{v[c] - v[500]:+.0f}" for c in v)


def estereo(st):
    """Correlação esquerda/direita: tudo, só abaixo de 150 Hz, e acima."""
    def c(a, b):
        return round(float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-20)), 2)
    g = [dsp.lowpass(x, 150, order=2) for x in st]
    return c(*st), c(*g), c(st[0] - g[0], st[1] - g[1])


def emenda(st):
    """O laço: o salto da volta entre os passos da própria onda (percentil), a mudança de volume na volta e a maior mudança do resto."""
    out = {}
    x = st[0] + st[1]
    d2 = np.abs(x[2:] - 2 * x[1:-1] + x[:-2])
    volta = max(abs(x[0] - 2 * x[-1] + x[-2]), abs(x[1] - 2 * x[0] + x[-1]))
    out["percentil"] = round(float((d2 < volta).mean()), 4)
    w = SR // 10
    y = np.concatenate([x[-3 * w:], x[:3 * w]])
    r = lambda z: np.array([dsp.db(np.sqrt(np.mean(z[i:i + w] ** 2)) + 1e-9) for i in range(0, len(z) - w + 1, w)])
    out["degrau_dB"] = round(float(np.abs(np.diff(r(y))).max()), 1)
    out["maior_degrau_do_resto_dB"] = round(float(np.abs(np.diff(r(x))).max()), 1)
    return out


def choques(peca, camada=None, minimo=0.62):
    """Notas longas que soam juntas a um semitom (ou sétima maior, nona menor) sem que as duas sejam do acorde do momento."""
    evs = [e for e in peca.eventos if e.midi is not None and INSTRUMENTOS[e.quem].jeito in ("arco", "caixinha") and (camada in (None, e.camada))]
    evs.sort(key=lambda e: e.t)
    har = sorted(peca.harmonia, key=lambda h: h[0])
    achados = []
    for i, a in enumerate(evs):
        for b in evs[i + 1:]:
            if b.t >= a.t + a.dur - 1e-6:
                break
            if (a.midi - b.midi) % 12 not in (1, 11):
                continue
            ini, fim = max(a.t, b.t), min(a.t + a.dur, b.t + b.dur)
            if (fim - ini) * peca.beat < minimo:
                continue
            ac = next((h[2] for h in reversed(har) if h[0] <= ini + 1e-6), None)
            dentro = ac is not None and all(int(e.midi) % 12 in (*ac.classes, ac.baixo) for e in (a, b))
            if not dentro:
                achados.append((int(ini // peca.tempos) + 1, round(ini % peca.tempos, 2), ac.nome if ac else "?", f"{a.quem} {nome(a.midi)}",
                                f"{b.quem} {nome(b.midi)}", round((fim - ini) * peca.beat, 2)))
    return achados


def fora_do_acorde(peca, minimo=0.65):
    """Notas longas fora do acorde escrito (as de passagem são curtas): (compasso, acorde, quem, nota)."""
    har = sorted(peca.harmonia, key=lambda h: h[0])
    out = []
    for e in peca.eventos:
        if e.midi is None or INSTRUMENTOS[e.quem].jeito not in ("arco", "caixinha"):
            continue
        for t, d, ac in har:
            a, b = max(t, e.t), min(t + d, e.t + e.dur)
            if (b - a) * peca.beat >= minimo and int(e.midi) % 12 not in (*ac.classes, ac.baixo):
                out.append((int(a // peca.tempos) + 1, ac.nome, e.quem, nome(e.midi), round((b - a) * peca.beat, 2)))
    return out


def afinacao(peca, mapa, camada="base"):
    """Centésimos de cada nota sustentada, medidos na faixa pronta (com a sala): {instrumento: (n, mediana, p95 do desvio, piores)}."""
    out = {}
    for (cam, quem), f in mapa[peca.nome].items():
        if cam != camada or INSTRUMENTOS[quem].jeito not in ("arco", "caixinha"):
            continue
        x = np.load(f, mmap_mode="r")
        evs = sorted((e for e in peca.eventos if e.camada == cam and e.quem == quem), key=lambda e: e.t)
        res = []
        for e in evs:
            if e.dur * peca.beat < 0.38 or any(o is not e and o.t < e.t + e.dur and e.t < o.t + o.dur and o.midi % 12 == e.midi % 12 and o.midi != e.midi
                                               for o in evs):
                continue
            a = int((e.t * peca.beat + 0.10) * SR)
            b = min(a + int(min(e.dur * peca.beat - 0.12, 1.5) * SR), x.shape[1])
            y = np.asarray(x[0, a:b]) + np.asarray(x[1, a:b])
            if len(y) < 0.2 * SR:
                continue
            X = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 18))
            df, f0 = SR / (1 << 18), afinar.hz(e.midi)
            c = [(1200 * np.log2(p / (f0 * k)), q) for k in (1, 2, 3, 4) for p, q in [afinar.pico(X, df, f0 * k, 60)] if p and f0 * k < 6000]
            if quem == "caixinha":
                c = c[:1]
            w = np.array([q for _, q in c])
            c = np.array([d for d, _ in c])
            ok = w > 0.15 * w.max()
            res.append((float(np.average(c[ok], weights=w[ok])), int(e.t // peca.tempos) + 1, nome(e.midi)))
        if res:
            d = np.array([r[0] for r in res])
            out[quem] = (len(d), round(float(np.median(d)), 1), round(float(np.percentile(np.abs(d), 95)), 1),
                         [f"c.{c} {n} {v:+.0f}" for v, c, n in sorted(res, key=lambda r: -abs(r[0]))[:3]])
    return out


def clareza(peca, mapa, linhas=LINHAS, camada="base"):
    """Quanto cada linha aparece no meio do resto: por nota, a melhor diferença (dB) entre a linha e tudo o mais, nas terças de oitava dos seus
    seis primeiros parciais. Acima de 0 o parcial é o som mais forte ali; por volta de -6 ainda se segue; abaixo de -12 sumiu."""
    N, _ = mistura._tamanho(peca)
    ganho = {k: 10 ** ((INSTRUMENTOS[k[1]].ganho + mistura.MESA.get(k[1], 0)) / 20) for k in mapa[peca.nome]}
    faixas = {k: np.load(f, mmap_mode="r") for k, f in mapa[peca.nome].items() if k[0] == camada}
    tudo = sum(np.asarray(v, np.float32) * ganho[k] for k, v in faixas.items())
    out = defaultdict(dict)
    for quem in linhas:
        k = (camada, quem)
        if k not in faixas:
            continue
        for sec, a, b in secoes(peca):
            r = []
            for e in peca.eventos:
                t = e.t * peca.beat
                if e.quem != quem or e.camada != camada or not a <= t < b or e.dur * peca.beat < 0.18:
                    continue
                i = int((t + 0.03) * SR)
                j = min(N, i + int(min(e.dur * peca.beat, 0.7) * SR))
                y = np.asarray(faixas[k][:, i:j]).sum(0) * ganho[k]
                z = tudo[:, i:j].sum(0) - y
                if len(y) < 4000:
                    continue
                w = np.hanning(len(y))
                Y, Z = np.abs(np.fft.rfft(y * w, 1 << 15)) ** 2, np.abs(np.fft.rfft(z * w, 1 << 15)) ** 2
                df, f0, m = SR / (1 << 15), afinar.hz(e.midi), -60.0
                for h in range(1, 7):
                    c0, c1 = int(f0 * h * 2 ** (-1 / 6) / df), int(f0 * h * 2 ** (1 / 6) / df) + 1
                    if c1 < len(Y) and f0 * h < 5000:
                        m = max(m, 10 * np.log10((Y[c0:c1].sum() + 1e-15) / (Z[c0:c1].sum() + 1e-15)))
                r.append(m)
            if len(r) >= 2:
                out[quem][sec] = round(float(np.median(r)), 1)
    return dict(out)


def estalos(peca, mapa, camada="base"):
    """Cliques em faixas que não têm ataque seco: o pico acima de 7 kHz, em janelas de 1 ms, contra a mediana dos 200 ms em volta."""
    out = {}
    for (cam, quem), f in mapa[peca.nome].items():
        if cam != camada or INSTRUMENTOS[quem].jeito != "arco" or quem.endswith("_trem"):
            continue
        x = np.load(f, mmap_mode="r").sum(0)
        x = dsp.highpass(np.concatenate([x[-4410:], x]), 7000, order=2)[4410:]
        n = SR // 1000
        e = np.abs(x[:len(x) // n * n]).reshape(-1, n).max(1)
        b = len(e) // 200
        q = e[:b * 200].reshape(b, 200)
        raz = q.max(1) / (np.median(q, 1) + 0.12 * np.percentile(e, 99))              # silêncio não conta: o clique tem de aparecer na faixa
        out[quem] = (round(float(raz.max()), 1), round(float(raz.argmax() * 0.2), 1))
    return out


def relatorio(peca, mapa, camadas, partes, fundo=True):
    """Tudo de uma peça, em texto."""
    tudo = sum(camadas.values())
    l = [f"== {peca.nome}: {peca.segundos:.2f} s, base {mistura.lufs(camadas['base']):.1f} LUFS"
         + (f", com tensão {mistura.lufs(tudo):.1f}" if "tensao" in camadas else "")
         + f", pico {dsp.db(max(_pico(c) for c in tudo)):.2f} dBTP, base sozinha {dsp.db(np.abs(camadas['base']).max()):.1f}"]
    cortes = secoes(peca)
    tr = [(a, b) for _, a, b in cortes]
    sons = {"base": camadas["base"], **({"com tensão": tudo} if "tensao" in camadas else {}),
            **{f"  {f}{' (tensão)' if c == 'tensao' else ''}": v for (c, f), v in sorted(partes.items())}}
    with ThreadPoolExecutor(4) as ex:
        linhas = dict(zip(sons, ex.map(lambda v: mistura.trechos(v, tr), sons.values())))
    l.append(f"{'volume por seção':26s}" + "".join(f"{n[:10]:>11s}" for n, _, _ in cortes))
    l += [f"{k:26s}" + "".join(f"{v:11.1f}" for v in vs) for k, vs in linhas.items()]
    cv = mistura.curva_de_volume(camadas["base"])
    l.append(f"dinâmica (3 s): p10 {np.percentile(cv, 10):.1f}, p95 {np.percentile(cv, 95):.1f}")
    l.append(f"mesa segurou (dB): mediana, p95, p99,9 = {mistura.fechar.aperto}")
    l.append("espectro " + " ".join(f"{a}-{b}: {v:.0%}" for (a, b), v in zip(FAIXAS_HZ, espectro(camadas["base"]))))
    l.append("oitavas " + oitavas(camadas["base"]) + (" | tensão " + oitavas(camadas["tensao"]) if "tensao" in camadas else ""))
    l.append(f"estéreo (tudo, <150 Hz, >150 Hz): {estereo(camadas['base'])}")
    if peca.laco:
        l.append(f"emenda: base {emenda(camadas['base'])}" + (f" tensão {emenda(camadas['tensao'])}" if "tensao" in camadas else ""))
    if fundo:
        for q, (n, med, p95, pior) in afinacao(peca, mapa).items():
            l.append(f"afinação {q:14s} n={n:3d} mediana {med:+.1f}c, p95 |{p95}|c, piores {', '.join(pior)}")
        l.append("estalos (razão, instante): " + "  ".join(f"{q} {r} @{a}s" for q, (r, a) in estalos(peca, mapa).items()))
        for q, d in clareza(peca, mapa).items():
            l.append(f"clareza {q:12s} " + "  ".join(f"{s} {v:+.0f}" for s, v in d.items()))
        l.append("choques fora do acorde: " + ("; ".join(f"c.{c} t{t} {ac}: {a} x {b} ({s}s)" for c, t, ac, a, b, s in choques(peca)[:14]) or "nenhum"))
        l.append("notas longas fora do acorde: " + ("; ".join(f"c.{c} {ac}: {q} {n} ({s}s)" for c, ac, q, n, s in fora_do_acorde(peca)[:20]) or "nenhuma"))
    return "\n".join(l)
