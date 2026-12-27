"""Perigos do Campeão (`champion_hazards`), R5 parte 2, efeitos 2 a 7 da reforma do Campeão Caído
(docs/CAMPEAO_REFORMA.md; ficha em `art/forge/fichas/skill_champion_hazards.md`, aprovada em 2026-12-10).

Golpe de mob, sem `skill()`: a forja dos mobs escreve os ids no JSON (`apply_champion`/`apply_shade` no fim deste
arquivo). Família visual do efeito 1 (`champion_strikes`): fase 1 aço claro e poeira, fase 2 borda violeta, fase 3
escuro com brasas ("{phase}" nos ids).

Dos efeitos deste módulo restam os da linha do mergulho da sombra, aprovada no jogo em 2026-12-25. Os outros foram
refeitos em 2026-12-26: `champion_rift` (linha, cruz, cicatriz), `champion_wind` (passo, meia-lua) e `champion_quake`
(fenda, pouso); eles escrevem por cima do que `apply_champion` põe aqui.

- `champion_line_risk_3`: um trecho (1 bloco) do risco no chão da linha; nasce quando a linha trava e acende até o fim
  do efeito, que o Java alinha com o tick do corte (`line_marker.fx_ticks`). Sem som (o raspar é um som marcado do
  golpe: tocado uma vez, não um por trecho).
- `champion_line_cut_3`: o rasgo num trecho (um trecho por tick ao longo da linha: `line_hits.fx_delay`).
"""
from __future__ import annotations

import numpy as np

from forge.fx.v2 import Fx, disc, line, smooth
from forge.fx.skills import champion_strikes as CS
from forge.sound import Sound

CONST = {
    "risk_len": 36,          # duração de projeto do risco (a espera mais longa: a cruz, trava 13 -> corte 46 = 33)
    "cut_delay": 1.0,        # ticks entre um trecho do rasgo e o próximo (1 bloco por tick)
    "segment": 1.0,          # blocos por trecho das linhas
}
PHASES = (1, 2, 3)

DUST = "oldstories:dust_puff"
CHIP = "oldstories:stone_chip"
SPARK = CS.SPARK
WISP = CS.WISP
RISK = "oldstories:line_risk"
SCORCH = "oldstories:line_scorch"
CRACK = "oldstories:tremor_crack"
STREAK = CS.STREAK
VIOLET, VIOLET_HOT, VIOLET_DEEP = CS.VIOLET, CS.VIOLET_HOT, CS.VIOLET_DEEP
STEEL_LIGHT, SPARK_HOT, SPARK_WARM = CS.STEEL_LIGHT, CS.SPARK_HOT, CS.SPARK_WARM


def _glow(n):
    """A cor acesa da fase: aço branco-quente, aço com violeta, violeta."""
    return {1: "#fff1d6", 2: "#e7c9ff", 3: VIOLET_HOT}[n]


# ================================================================================================== efeitos


def fx():
    """Só a linha do mergulho da sombra, aprovada no jogo em 2026-12-25. O resto foi refeito em 2026-12-26: `champion_rift` (linha, cruz,
    cicatriz), `champion_wind` (passo, meia-lua), `champion_quake` (fenda, pouso)."""
    return [line_risk(3), line_cut(3)]


def line_risk(n):
    """Um trecho do risco: uma linha fina riscada no chão (decalque girado para a linha) que escurece e, nos últimos
    ticks, acende por dentro e solta faíscas; poeirinha subindo devagar o tempo todo."""
    L = CONST["risk_len"]
    T = lambda tick: round(tick / L, 4)
    f = Fx(f"champion_line_risk_{n}", name=f"Campeão: risco da linha (fase {n})", radius=0.6, length=L + 2)
    f.decal("risco", at=(0, L), essential=True, search=3, lift=0.014, subdiv=4,
            radius=smooth([[0, 0.85], [T(4), 0.94], [1, 0.94]]), edge={"noise": 0.0, "scale": 1.4, "soft": 0.01},
            passes=[{"texture": RISK, "map": "forward", "tile": 1.0, "color": "#1c1a1e" if n < 3 else "#120c16",
                     "alpha": smooth([[0, 0], [T(4), 0.75], [1, 0.9]])},
                    {"texture": RISK, "map": "forward", "tile": 1.0, "blend": "additive",
                     "color": [[0, _glow(n)], [1, "#ffffff"]],
                     "alpha": [[0, 0], [T(12), 0.08], [T(L - 8), 0.3], [T(L - 2), 1.0], [1, 0.6]]}])
    f.particle("poeira", at=(2, L - 4), rate=0.12, sprite=DUST, frames="random", shape=disc(0.5),
               offset=(0, 0.05, 0), life=(14, 22), dir="up", speed=(0.005, 0.015), drag=0.9,
               size=[[0, 0.12], [1, 0.3]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.35], [1, 0]]))
    f.particle("faiscas", at=(L - 5, L), rate=1.2, sprite=SPARK, frames="random", blend="additive",
               shape=disc(0.5), offset=(0, 0.05, 0), life=(3, 6), dir="up", speed=(0.04, 0.1), drag=0.85,
               gravity=0.01, size=[[0, 0.05], [1, 0.02]], color=_glow(n), alpha=[[0, 1], [1, 0]])
    if n >= 2:
        f.particle("fiapos", at=(8, L), rate=0.2 if n == 2 else 0.35, sprite=WISP, frames="random",
                   blend="additive", shape=disc(0.5), offset=(0, 0.05, 0), life=(8, 14), dir="up",
                   speed=(0.01, 0.03), drag=0.9, size=[[0, 0.1], [1, 0.25]], size_var=0.3,
                   color=[[0, VIOLET], [1, VIOLET_DEEP]], alpha=smooth([[0, 0.5], [1, 0]]))
    return f


def line_cut(n):
    """Um trecho do rasgo: uma lâmina de luz rente ao chão (faíscas esticadas para cima e para os lados), poeira dos
    dois lados, lampejo curto e a cicatriz queimada no chão que some em ~2 s."""
    L = 44
    T = lambda tick: round(tick / L, 4)
    f = Fx(f"champion_line_cut_{n}", name=f"Campeão: rasgo da linha (fase {n})", radius=0.6, length=L)
    f.particle("lamina", at=0, burst=7, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=line(1.0), offset=(0, 0.1, 0), life=(3, 5), dir="up", speed=(0.25, 0.45), spread=0.15,
               drag=0.75, size=[[0, 0.09], [1, 0.03]], size_var=0.3, color=[[0, "#ffffff"], [1, _glow(n)]],
               alpha=[[0, 1], [1, 0]])
    f.particle("poeira", at=0, burst=6, essential=True, sprite=DUST, frames="random", shape=line(1.0),
               offset=(0, 0.08, 0), life=(12, 20), dir="up", speed=(0.05, 0.12), spread=0.8, drag=0.86,
               size=[[0, 0.25], [1, 0.55]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.55], [1, 0]]))
    f.particle("lascas", at=0, burst=3, sprite=CHIP, frames="random", shape=line(1.0), offset=(0, 0.1, 0),
               life=(8, 14), dir="up", speed=(0.12, 0.22), spread=0.4, gravity=0.05, collide=True,
               size=[[0, 0.07], [1, 0.06]], size_var=0.3, color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [1, 0]])
    f.light("luz", at=(0, 1), size=[[0, 1.2], [1, 0.6]], color=_glow(n), alpha=[[0, 0.35], [1, 0]])
    f.decal("cicatriz", at=(0, L - 1), search=3, lift=0.016, subdiv=4, radius=0.94,
            edge={"noise": 0.0, "scale": 1.4, "soft": 0.01},
            passes=[{"texture": SCORCH, "map": "forward", "tile": 1.0, "color": "#141216",
                     "alpha": smooth([[0, 0.85], [0.6, 0.6], [1, 0]])},
                    {"texture": SCORCH, "map": "forward", "tile": 1.0, "blend": "additive", "color": _glow(n),
                     "alpha": smooth([[0, 0.8], [T(8), 0.2], [1, 0]])}])
    if n >= 2:
        f.particle("fiapos", at=0, burst=3 if n == 2 else 5, sprite=WISP, frames="random", blend="additive",
                   shape=line(1.0), offset=(0, 0.1, 0), life=(8, 13), dir="up", speed=(0.04, 0.08), drag=0.88,
                   size=[[0, 0.12], [1, 0.3]], size_var=0.3, color=[[0, VIOLET_HOT], [1, VIOLET_DEEP]],
                   alpha=smooth([[0, 0.7], [1, 0]]))
    return f


def sounds():
    def s(name, kind, gain, pt, en):
        return Sound(name, "champion_hazards", kind=kind, variants=3, gain_db=gain, subtitle=(pt, en))
    return [
        s("champion_line_scrape", "scrape", -8.0, "Aço risca a pedra", "Steel scrapes stone"),
        s("champion_line_scrape_short", "scrape_short", -8.0, "Aço risca a pedra", "Steel scrapes stone"),
        s("champion_line_tear", "tear", -3.0, "O corte rasga", "A cut tears"),
        s("champion_dash", "dash", -5.5, "Passo-relâmpago", "Lightning step"),
        s("champion_scar_hum", "scar_hum", -5.0, "Vidro vibra no ar", "Glass hums"),
        s("champion_shatter", "shatter", -7.0, "Vidro estilhaça", "Glass shatters"),
        s("champion_land", "land", -3.5, "Pouso pesado", "Heavy landing"),
    ]


_GROUND = "#5f8f3a"
_LINE_VIEW = {"yaw": 30, "pitch": 45, "ppb": 120, "center": (0.0, 0.1, 0.0)}
PREVIEW = {"champion_line_risk_3": {"seed": 5, "view": _LINE_VIEW, "ground": _GROUND}, "champion_line_cut_3": {"seed": 5, "view": _LINE_VIEW, "ground": _GROUND}}


# ================================================================================================== texturas


# o raio do decalque é FRAÇÃO do raio do efeito (0,6): 0,94 × 0,6 = 0,56 bloco, o trecho inteiro e a emenda
def _seam(s=32):
    """Emenda dos trechos: a textura cobre 1,2 bloco (tile 1 × raio 0,6) e os trechos estão a 1 bloco; nas pontas
    (|x| de 0,48 a 0,52 bloco) o alfa cai em rampa, e a rampa do vizinho sobe no mesmo lugar: a soma fica constante."""
    x = ((np.arange(s) + 0.5) / s - 0.5) * 1.2
    return np.clip((0.52 - np.abs(x)) / 0.04, 0, 1)


def risk_texture(s=32):
    """O risco do chão (mapa "forward": u na frente da linha). Constante em u: os trechos (um por bloco) se emendam
    sem costura; a variação fica só de través (v): borda macia, fenda mais escura e fina no centro."""
    v = (np.arange(s) + 0.5) / s
    d = np.abs(v - 0.5)
    a = np.clip(1 - d / 0.075, 0, 1) ** 0.7
    core = np.clip(1 - d / 0.025, 0, 1)
    seam = _seam(s)[None, :]
    a = a[:, None] * seam
    lum = ((0.7 + 0.3 * core) * np.clip(1 - d / 0.075, 0, 1) ** 0.7)[:, None] * seam
    return CS._rgba(np.dstack([lum] * 3), a)          # preto fora do risco: o passe somado não acende o quadrado


def scorch_texture(s=32):
    """A cicatriz queimada do rasgo e da cruz: faixa mais larga que o risco, com veio claro no meio; constante em u
    (emenda sem costura de um trecho para o outro)."""
    v = (np.arange(s) + 0.5) / s
    d = np.abs(v - 0.5)
    a = np.clip(1 - d / 0.15, 0, 1) ** 0.6
    core = np.clip(1 - d / 0.04, 0, 1)
    seam = _seam(s)[None, :]
    A = a[:, None] * seam
    lum = ((0.55 + 0.45 * core) * a)[:, None] * seam
    return CS._rgba(np.dstack([lum] * 3), A)


def shard_frames(n=4, s=6):
    """Caco de vidro: triângulo pequeno com uma face clara."""
    rng = np.random.default_rng(97)
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for k in range(n):
        p = rng.uniform(0.5, s - 0.5, (3, 2))
        def side(a, b):
            return (x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])
        s1, s2, s3 = side(p[0], p[1]), side(p[1], p[2]), side(p[2], p[0])
        inside = ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))
        a = inside.astype(float)
        a[s // 2, s // 2] = 1
        light = 0.7 + 0.3 * (x / s)
        out.append(CS._rgba(np.dstack([light] * 3), a))
    return out


def textures():
    return {"glass_shard": shard_frames()}


def world_textures():
    return {"fx/line_risk": risk_texture(), "fx/line_scorch": scorch_texture()}


# ================================================================================================== nos mobs


def _snd(sid, volume=1.0, pitch=1.0):
    return {"sound": f"oldstories:fx.{sid}", "volume": volume, "pitch": pitch, "pitch_jitter": 0.05}


def _lines(move, risk, cut, burst=None, with_dash=True, dash_id=None):
    """Linha do passo: o risco (fim no corte), o rasgo trecho a trecho (ou a explosão da cruz), o raspar marcado na
    trava de cada passo, o sopro do passo (cue preso ao mob)."""
    marker = move.get("line_marker")
    if marker is not None:
        marker.pop("particle", None)
        marker["fx"] = risk
        marker["fx_spacing"] = CONST["segment"]
        marker["fx_ticks"] = CONST["risk_len"]
    heard = set()
    for lh in move.get("line_hits", []):
        lh.pop("particles", None)
        lh["fx"] = burst or cut
        lh["fx_spacing"] = CONST["segment"]
        lh["fx_delay"] = 0.0 if burst else CONST["cut_delay"]
        lh.pop("sound", None)
        if lh["tick"] not in heard:
            lh["sound"] = _snd("champion_line_tear", 1.0, 0.95 if burst is None else 0.8)
        heard.add(lh["tick"])
    dashes = ([move["dash"]] if "dash" in move else []) + move.get("dashes", [])
    sounds = [s for s in move.get("sounds", []) if str(s.get("sound", "")).startswith("oldstories:")]
    for d in dashes:
        sounds.append({"tick": d["lock_tick"], **_snd("champion_line_scrape", 0.8)})
    if sounds or "sounds" in move:
        move["sounds"] = sounds
    if with_dash:
        cues = move.setdefault("fx", [])
        for d in dashes:
            cues.append({"tick": d["start_tick"], "id": dash_id or "champion_dash_{phase}", "anchor": "mob",
                         "follow": True})


def apply_champion(data):
    moves = data["model"]["boss"]["moves"]
    for name, m in moves.items():
        #  no leque do Eco a segunda metade é a da sombra
        own = len(m.get("projectiles", [])) // 2 if name.endswith("_echo") else len(m.get("projectiles", []))
        for i, w in enumerate(m.get("projectiles", [])):
            w.pop("particles", None)
            w["fx"] = "champion_crescent_{phase}"
            w["end_fx"] = "champion_crescent_end"
            w["sound"] = _snd("champion_crescent" if i < own else "champion_shade_crescent", 1.0)
        for w in m.get("fissures", []):
            w.pop("particles", None)
            w["launch_fx"] = "champion_fissure"
            w["fx"] = "champion_fissure_crest"
            w["sound"] = _snd("champion_fissure", 1.6)
        if "leap" in m:
            m["leap"]["land_fx"] = "champion_land_{phase}"
    return data


def apply_shade(data):
    """O mergulho da sombra usa a linha da fase 3 (escura e violeta) e o sopro de fumaça dela."""
    moves = data["model"]["boss"]["moves"]
    if "dive_cut" in moves:
        _lines(moves["dive_cut"], "champion_line_risk_3", "champion_line_cut_3", with_dash=False)
        for c in moves["dive_cut"].get("sounds", []):     # trava no tick 11, corte no 18: o risco curto cala antes
            if c["sound"].endswith(".champion_line_scrape"):
                c["sound"] += "_short"
    return data
