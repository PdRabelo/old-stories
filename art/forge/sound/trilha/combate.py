"""A trilha contra a luta: os sons de cada golpe saem do JSON do mob e dos efeitos (volumes e tiques de verdade), sem lista à mão.

- `avisos()`: quanto cada efeito passa da música cheia, por terço de oitava.
- `luta()`: uma luta de três minutos já misturada em duas pistas (trilha e efeitos), com a mesma regra de `BossMusic.java`.
Os sons do próprio Minecraft não entram (não são nossos): na luta de verdade há mais ruído do que aqui."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from .. import dsp
from ..dsp import SR
from . import obra

RAIZ = Path(__file__).resolve().parents[4] / "src" / "main" / "resources"
FX, SONS = RAIZ / "assets" / "oldstories" / "fx", RAIZ / "assets" / "oldstories" / "sounds" / "fx"
MOBS = RAIZ / "data" / "oldstories" / "oldstories" / "mob"
TIQUE = SR // 20
MUSICA = re.compile(r"champion_(music|finale)")
#  o que toca com a música calada (o Iai e o fim) não disputa com ela
CALADA = re.compile(r"champion_(iai|kneel|heartbeat)")


@lru_cache(None)
def _json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


@lru_cache(None)
def arquivos(nome):
    """As variantes de um som, em mono."""
    import soundfile as sf
    return [sf.read(str(f), always_2d=True)[0].mean(1) for f in sorted(SONS.glob(f"{nome}_[0-9].ogg"))]


def _som(o, t):
    return (t, o["sound"].split("fx.")[-1], o.get("volume", 1.0), o.get("pitch", 1.0)) if o and "oldstories:fx." in o.get("sound", "") else None


def do_efeito(ident, t, fase):
    p = FX / f"{ident.split(':')[-1].replace('{phase}', str(fase))}.json"
    return [_som(c, t + c.get("from", 0)) for c in _json(p)["layers"] if c.get("type") == "sound"] if p.exists() else []


def do_golpe(mob, anim, fase, acerta=True):
    """[(tique, som, volume, afinação)] de um golpe."""
    m = _json(MOBS / f"{mob}.json")["model"]
    a = next(x for x in m["attacks"] if x["anim"] == anim)
    g = m["boss"]["moves"].get(anim, {})
    out = [_som(a.get("sound"), 0)] + [_som(s, s["tick"]) for s in g.get("sounds", [])]
    for f in g.get("fx", []):
        out += do_efeito(f["id"], f["tick"], fase)
    for p in g.get("projectiles", []) + g.get("fissures", []):
        out.append(_som(p.get("sound"), p["tick"]))
    for l in g.get("line_hits", [])[:1]:
        out.append(_som(l.get("sound"), l["tick"]))
    for s in g.get("scars", []):
        out += do_efeito(s["fx"], s["tick"], fase) + do_efeito(s["blast_fx"], s["tick"] + s["delay_ticks"], fase)
    if g.get("leap", {}).get("land_fx"):
        out += do_efeito(g["leap"]["land_fx"], g["leap"]["land_tick"], fase)
    for h in a["hits"] if acerta else a["hits"][:0]:
        out += do_efeito(h["hit_fx"], h["tick"], fase)
    return [s for s in out if s], a["length_ticks"]


# ---------------------------------------------------------------------------------------------- balanço

TERCOS = [80 * 2 ** (i / 3) for i in range(21)]


def _bandas(x, n=2205, nf=4096):
    """Nível (dB) por terço de oitava em quadros de 50 ms."""
    x = np.atleast_2d(x)
    x = np.pad(x, ((0, 0), (0, max(0, n - x.shape[1]))))
    q = x.shape[1] // n
    f = np.fft.rfftfreq(nf, 1 / SR)
    m = np.array([(f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6)) for c in TERCOS], float)
    P = (np.abs(np.fft.rfft(x[:, :q * n].reshape(len(x), q, n) * np.hanning(n), nf)) ** 2).mean(0) / (n * nf * 0.1875)
    return 10 * np.log10(P @ m.T + 1e-12)


def volumes():
    """{som: menor volume com que a luta o toca}."""
    v = {}
    def anda(o):
        if isinstance(o, dict):
            s = _som(o, 0) if isinstance(o.get("sound"), str) else None
            if s and not MUSICA.match(s[1]):
                v[s[1]] = min(v.get(s[1], 9), s[2])
            for x in o.values():
                anda(x)
        elif isinstance(o, list):
            for x in o:
                anda(x)
    for m in ("fallen_champion", "champion_shade"):
        anda(_json(MOBS / f"{m}.json"))
    for p in sorted(FX.glob("champion_*.json")) + sorted(FX.glob("shade_*.json")):
        anda(_json(p))
    return v


def avisos(musica=1.0, distancia=3.0):
    """{som: (margem em 1-5 kHz, margem na melhor faixa)}: a variante mais fraca contra a fase mais cheia, com a tensão inteira.
    A música entra pelo nível que ela só passa em 5% do tempo. `musica` é o volume de música do jogo dividido pelo dos efeitos."""
    cheia = [np.percentile(_bandas(sum(np.load(obra.OUT / f"fase{i}.{c}.npy") for c in ("base", "tensao")) * musica), 95, axis=0) for i in (1, 2, 3)]
    agudo = np.array([1000 <= f <= 5100 for f in TERCOS])
    out = {}
    for nome, vol in volumes().items():
        if CALADA.match(nome) or not arquivos(nome):
            continue
        g = 20 * np.log10(min(1, vol) * (1 - distancia / (16 * max(1, vol))))
        dif = [_bandas(x).max(0) + g - m for x in arquivos(nome) for m in cheia]
        out[nome] = (round(float(min(d[agudo].max() for d in dif)), 1), round(float(min(d.max() for d in dif)), 1))
    return dict(sorted(out.items(), key=lambda kv: kv[1][1]))


# ---------------------------------------------------------------------------------------------- a luta inteira

C, S = "fallen_champion", "champion_shade"
#  por fase: (folga antes, quem, golpe, acerta)
ROTEIRO = {
    1: [(8, C, "combo_thrust", 0), (22, C, "delayed_cut", 0), (16, C, "combo_sweep", 1), (26, C, "wind_fan", 0), (14, C, "rising_cut", 0), (18, C, "combo_thrust", 1),
        (30, C, "pillar_leap", 0), (14, C, "combo_sweep", 0), (20, C, "delayed_cut", 1), (18, C, "wind_fan", 0), (12, C, "combo_thrust", 0), (24, C, "pillar_ricochet", 0),
        (14, C, "combo_sweep", 1)],
    2: [(0, C, "cross_cut", 0), (10, C, "combo_thrust_echo", 1), (8, C, "fissure", 0), (14, C, "combo_sweep_echo", 0), (6, C, "wind_fan_echo", 1), (12, C, "pillar_leap", 0),
        (4, C, "combo_thrust_echo", 0), (16, C, "delayed_cut", 0), (6, C, "cross_cut", 1), (10, C, "fissure", 0), (8, C, "combo_sweep_echo", 1), (12, C, "rising_cut", 0)],
    3: [(0, C, "iai", 0), (14, C, "combo_thrust", 0), (-18, S, "shade_cleave", 0), (6, C, "delayed_cut", 1), (-20, S, "claw_pull", 1), (4, C, "combo_sweep", 0), (-10, S, "dive_cut", 0),
        (12, C, "pillar_ricochet", 0), (-14, S, "rag_sweep", 0), (4, S, "shade_scream", 0), (4, C, "combo_thrust", 1), (6, C, "iai", 0), (12, S, "memory_bite", 0), (-12, C, "combo_sweep", 1),
        (-16, S, "shade_cleave", 0), (6, C, "delayed_cut", 0), (-18, S, "dive_cut", 1), (2, C, "pillar_leap", 0)],
}
VIDA = {1: (1.0, 0.60), 2: (0.60, 0.25), 3: (0.25, 0.0)}


def roteiro():
    """Os eventos da luta: sons [(tique, som, volume, afinação, lado)], marcos [(tique, texto)], silêncios, fases e o tique da derrota."""
    chefe = _json(MOBS / f"{C}.json")["model"]["boss"]
    sons, golpes, silencios, fases = [], [], [], []
    t, rng = 72 + 6, np.random.default_rng(11)                  # ele acorda enquanto a caixinha toca
    ini = 0
    for f in (1, 2, 3):
        if f > 1:
            p = chefe["phases"][f - 2]
            ini = t
            for s in p["start_sounds"]:
                sons.append((*_som(s, t), 0.0))
            for x in p["fx"]:
                sons += [(*s, 0.0) for s in do_efeito(x["id"], t + x["tick"], f)]
            t += p["transition_ticks"]
        fases.append([f, ini, 0])
        fim = t
        for folga, quem, anim, acerta in ROTEIRO[f]:
            t = max(0, t + folga)
            ss, dur = do_golpe(quem, anim, f, bool(acerta))
            lado = float(rng.uniform(-0.45, 0.45))
            sons += [(t + a, n, v, p, lado) for a, n, v, p in ss]
            golpes.append((t, anim, quem == S))
            if anim == "iai":
                i = chefe["moves"]["iai"]["iai"]
                silencios.append((t + i["silence_from_tick"], t + i["silence_to_tick"]))
            t += dur
            fim = max(fim, t)
        t = fim + 10
        fases[-1][2] = t
    for s in chefe["defeat"]["sounds"]:
        sons.append((*_som(s, t), 0.0))
    for x in chefe["defeat"]["fx"]:
        sons += [(*s, 0.0) for s in do_efeito(x["id"], t + x["tick"], 3)]
    return sons, golpes, silencios, fases, t


def _retoma(secoes, ouvido):
    """`BossMusic.resumeAt`."""
    i = max(k for k, s in enumerate(secoes) if s <= ouvido)
    return secoes[i] if ouvido - secoes[i] < 100 else secoes[(i + 1) % len(secoes)]


def _rampa(n, pontos):
    x, y = zip(*pontos)
    return np.interp(np.arange(n), np.array(x) * TIQUE, y)


def luta():
    """(trilha, efeitos, dados): duas pistas estéreo do mesmo tamanho e o que a página desenha."""
    import soundfile as sf
    le = lambda n: sf.read(str(obra.OUT / "ogg" / f"{n}_0.ogg"), always_2d=True)[0].T
    sons, golpes, silencios, fases, derrota = roteiro()
    ficha = obra.ficha()
    final = le("champion_finale")
    n = derrota * TIQUE + final.shape[1] + SR
    trilha, tensao = np.zeros((2, n)), []

    def poe(x, t, g=1.0):
        a = int(t * TIQUE)
        x = x[:, :n - a]
        trilha[:, a:a + x.shape[1]] += x * g

    for f, ini, fim in fases:
        porta = [ficha["intro_ticks"], *ficha["transition_ticks"]][f - 1]
        poe(le(["champion_music_intro", "champion_music_to_2", "champion_music_to_3"][f - 1]), ini)
        base, tensa = le(f"champion_music_{f}"), le(f"champion_music_{f}_tension")
        volta, secoes = ficha["loop_ticks"][f - 1], ficha["section_ticks"][f - 1]
        cheia, vazia = VIDA[f]
        a0, a1 = ficha["tension_life"][f - 1]
        ts = np.arange(ini, fim + 1)
        vida = np.interp(ts, (ini + porta, fim), (cheia, vazia))
        alvo = np.clip((a0 - vida) / (a0 - a1), 0, 1)
        for k in range(1, len(alvo)):                            # a tensão leva 4 s para ir de nada a tudo
            alvo[k] = alvo[k - 1] + np.clip(alvo[k] - alvo[k - 1], -1 / 80, 1 / 80)
        tensao += [(int(t), round(float(v), 3)) for t, v in zip(ts[::20], alvo[::20])]
        t, de = ini + porta, 0
        for s0, s1 in [s for s in silencios if ini <= s[0] < fim] + [(fim, None)]:
            m = int((s0 + 6 - t) * TIQUE)
            i = (int(de * TIQUE) + np.arange(m)) % base.shape[1]
            g = np.interp(np.arange(m) / TIQUE, (0, 2 if de or t > ini + porta else 0.01, s0 - t, s0 - t + 4), (0.05, 1, 1, 0))
            poe((base[:, i] + tensa[:, i] * np.interp(np.arange(m) / TIQUE + t, ts, alvo)) * g, t)
            if s1:
                de, t = _retoma(secoes, (de + s0 - t) % volta), s1
    poe(final, derrota)
    ef = np.zeros((2, n))
    rng = np.random.default_rng(5)
    for t, nome, vol, tom, lado in sons:
        vs = arquivos(nome)
        if not vs:
            continue
        x = vs[int(rng.integers(len(vs)))]
        p = tom * float(rng.uniform(0.96, 1.04)) if not CALADA.match(nome) else tom
        x = np.interp(np.arange(0, len(x) - 1, p), np.arange(len(x)), x) * min(1, vol) * (1 - 3 / (16 * max(1, vol)))
        a = int(t * TIQUE)
        x = x[:max(0, n - a)]
        ang = (lado + 1) * np.pi / 4
        for c, g in enumerate((np.cos(ang), np.sin(ang))):
            ef[c, a:a + len(x)] += x * g * 2 ** 0.5
    trilha, ef = (np.where(np.abs(v) > 0.89, np.sign(v) * (0.89 + 0.11 * np.tanh((np.abs(v) - 0.89) / 0.11)), v) for v in (trilha, ef))
    dados = {"golpes": golpes, "silencios": silencios, "fases": fases, "derrota": derrota, "tensao": tensao, "tiques": n / TIQUE}
    return trilha, ef, dados


def relatorio():
    import time
    t = time.time()
    a = avisos()
    l = ["Quanto cada efeito passa da música cheia (dB, a 3 blocos, variante mais fraca, fase mais cheia, tensão inteira)",
         f"{'som':26s}{'1-5 kHz':>9s}{'melhor':>8s}   com música 16%: some 15,9"]
    l += [f"{k:26s}{v[0]:9.1f}{v[1]:8.1f}" for k, v in a.items()]
    (obra.OUT / "medidas_avisos.txt").write_text("\n".join(l), encoding="utf-8")
    print("\n".join(l), f"\n{time.time() - t:.0f} s")
