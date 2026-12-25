"""A sombra do salto do Campeão (`champion_leap`), R9 da reforma (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/skill_champion_hazards.md`, "7b").

O laboratório mostrou o que faltava: o salto do pilar era o golpe que mais machucava, e nada no chão dizia onde ele ia cair. Agora, quando
o ponto de queda trava, a sombra dele se desenha ali: um homem de capa aberta mergulhando, difusa e larga no começo, pequena e dura quando
ele chega. Em volta, a linha clara é a borda exata do dano (`shade_blows.area`), e os riscos fecham dela para o meio.

Som: a capa batendo no ar enquanto ele cai (`champion_fall`). O baque é o `champion_land`."""
from __future__ import annotations

import math

import numpy as np

from PIL import Image, ImageFilter

from forge.fx.skills import _shade_blows_tex as ST
from forge.fx.skills import champion_hazards as CH
from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, ring, smooth
from forge.sound import Sound

CONST = {"lock": 2, "land": 22, "reach": 2.4}      # ticks do golpe e a borda da área, em blocos do ponto de queda.
# Era 3,0: quem não tem esquiva (o Mago) via a marca, corria e ainda assim levava; em 1 s ele anda uns 2,7 blocos
PHASES = (1, 2, 3)
MARGIN = 1.25                                       # folga larga: a textura se repete, e com 6% a borda vizinha aparecia do lado de fora
SHADE = 1.4                                        # meio lado do desenho da sombra, em blocos
STAGES = (0.86, 0.66, 0.44)                         # até onde os riscos já fecharam (fração da borda)
_steps = CI._steps


def _tint(n):
    return {1: "#dfe4ea", 2: "#d9b8f5", 3: "#b58ae0"}[n]                 # aço; aço com a Mácula; Mácula


def fx():
    return [mark(n) for n in PHASES]


def mark(n):
    h = CONST["land"] - CONST["lock"]
    L, R = h + 3, CONST["reach"] * MARGIN
    f = Fx(f"champion_leap_mark_{n}", name=f"Campeão: a sombra do salto (fase {n})", radius=1.0, length=L)
    flat = {"noise": 0, "scale": 1, "soft": 0.02}
    m = {"map": "forward", "tile": R}
    f.decal("limite", at=(0, L), essential=True, search=2, lift=0.012, subdiv=2, radius=CONST["reach"] + 0.06, edge=flat,
            passes=[{**m, "texture": "oldstories:leap_limit", "blend": "additive", "color": _tint(n),
                     "alpha": _steps(L, [(0, 0), (2, 0.6), (h - 6, 0.75), (h - 2, 1), (h, 1), (L, 0)])}])
    # os riscos fecham da borda para o meio, em três passos
    turn = (1, 6, 12, h + 1)
    for i in range(3):
        a, b = turn[i], turn[i + 1]
        on = [(0, 0), (max(a - 1, 0), 0), (a + 1, 1), (b, 1), (b + 1.5, 0)] if i < 2 else [(0, 0), (a - 1, 0), (a + 1, 1), (h, 1), (L, 0)]
        curve = _steps(L, [(t, v) for t, v in on if t <= L] + ([(L, 0)] if on[-1][0] < L else []))
        f.decal(f"riscos_{i}", at=(0, L), essential=i == 2, search=2, lift=0.016 + 0.002 * i, subdiv=2, radius=CONST["reach"] + 0.06, edge=flat,
                passes=[{**m, "texture": f"oldstories:leap_teeth_{i}", "color": CI.VOID, "alpha": [[t, 0.7 * v] for t, v in curve]},
                        {**m, "texture": f"oldstories:leap_teeth_{i}_edge", "blend": "additive", "color": _tint(n),
                         "alpha": [[t, (0.25, 0.35, 0.75)[i] * v] for t, v in curve]}])
    # a sombra dele: larga e difusa lá do alto; menor, dura e escura quando chega
    for i, (size, on) in enumerate(((1.35, [(0, 0.12), (4, 0.4), (9, 0.4), (13, 0), (L, 0)]),
                                    (1.12, [(0, 0), (7, 0), (11, 0.62), (14, 0.62), (17, 0), (L, 0)]),
                                    (0.95, [(0, 0), (12, 0), (16, 0.95), (h, 0.95), (L, 0)]))):
        S = SHADE * size
        f.decal(f"sombra_{i}", at=(0, L), essential=True, search=2, lift=0.026 + 0.002 * i, subdiv=2, radius=S * 0.98, edge=flat,
                passes=[{"texture": f"oldstories:leap_shadow_{i}", "map": "forward", "tile": S, "color": "#0b0710", "alpha": _steps(L, on)}])
    f.particle("poeira", at=(h - 9, h), rate=2, sprite=CH.DUST, frames="random", shape=ring(CONST["reach"] * 0.55), offset=(0, 0.08, 0),
               life=(8, 14), dir="out", speed=(0.03, 0.08), drag=0.9, size=[[0, 0.15], [1, 0.45]], size_var=0.3, color="#ffffff",
               ground_tint=0.9, alpha=smooth([[0, 0.4], [1, 0]]))
    f.sound("som_queda", at=0, sound="oldstories:fx.champion_fall", volume=1.1, pitch_var=0.05, source="hostile")
    return f


def sounds():
    return [Sound("champion_fall", "champion_leap", kind="fall", variants=3, gain_db=-10, subtitle=("Capa bate no ar, caindo", "Cape snaps in the fall"))]


PREVIEW = {f"champion_leap_mark_{n}": {"seed": 3, "ground": CH._GROUND} for n in PHASES}


# --- texturas (mapas de chão, a frente dele para +x) ---------------------------------------------------------------


def _silhouette():
    """O homem visto de cima, mergulhando: a lâmina à frente, a cabeça, os ombros e a capa aberta em tiras rasgadas atrás."""
    P = [([0.18, 1.42, 1.3, 0.18], [-0.055, -0.012, 0.03, 0.06]),                       # lâmina
         ([0.3, 0.36, 0.36, 0.3], [-0.24, -0.24, 0.24, 0.24])]                          # guarda
    t = np.linspace(0, 2 * math.pi, 18)
    P += [(0.2 + 0.16 * np.cos(t), 0.14 * np.sin(t)), (0.0 + 0.2 * np.cos(t), 0.42 * np.sin(t))]
    for a, far, wide in ((-1.0, 0.85, 0.17), (-0.62, 1.2, 0.2), (-0.2, 1.42, 0.2), (0.24, 1.22, 0.22), (0.66, 1.34, 0.18), (1.0, 0.95, 0.15)):
        ang, k = math.pi + a * 0.95, np.linspace(0, 1, 9)             # a capa: seis tiras largas, abertas para trás, de ponta torta
        rad = 0.05 + k * far
        side = wide * (0.8 + 0.5 * k) * (1 - np.clip((k - 0.6) / 0.4, 0, 1) ** 1.3)
        bend = 0.3 * a * k ** 2 + 0.12 * np.sin(k * 5 + a * 7) * k
        cx, cz = np.cos(ang + bend) * rad, np.sin(ang + bend) * rad - 0.22 * a * (1 - k)
        nx, nz = -np.sin(ang + bend), np.cos(ang + bend)
        P.append((np.r_[cx + nx * side, (cx - nx * side)[::-1]], np.r_[cz + nz * side, (cz - nz * side)[::-1]]))
    return P


def _teeth(half, reach, depth, n=17):
    """Riscos de lâmina, da borda para o meio: espaço, comprimento e inclinação sorteados (com passo igual, vira relógio)."""
    rng = np.random.default_rng(31)
    P = []
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.42, 0.42)) / n
        go = (1 - depth) * (rng.uniform(0.8, 1.0) if rng.random() < 0.45 else rng.uniform(0.25, 0.6))
        r = np.linspace(reach * 0.985, reach * (1 - go), 6)
        lean = rng.normal(0, 0.16) * np.linspace(0, 1, 6)                               # nunca bem no rumo do centro
        w = 0.042 * np.linspace(1, 0, 6) ** 0.7 * rng.uniform(0.7, 1.4)                  # meia largura, em blocos
        P.append((np.r_[a + lean + w / r, (a + lean - w / r)[::-1]], np.r_[r, r[::-1]]))
    return P


def _neutral(line, glow):
    """Fio aditivo sem cor: quem pinta é a fase (`_tint`)."""
    return CI._add(np.clip(np.maximum(line, 0.55 * glow), 0, 1))


def world_textures():
    half, reach = CONST["reach"] * MARGIN, CONST["reach"]
    n, x, z = ST._grid(half)
    d, a = np.hypot(x, z), (np.arctan2(z, x) + math.pi) / (2 * math.pi) * 40
    knots = np.random.default_rng(21).uniform(0, 1, 40)
    gap = np.clip(0.4 + 1.1 * np.interp(a, np.arange(41), np.r_[knots, knots[:1]]), 0, 1)
    out = {"fx/leap_limit": _neutral(np.clip(1.4 - np.abs(d - reach) / (0.8 * 2 * half / n), 0, 1) * gap,
                                     np.clip(1 - np.abs(d - reach + 0.1) / 0.24, 0, 1) ** 2)}
    for i, depth in enumerate(STAGES):
        v, lit, _ = ST._lit(n, half, _teeth(half, reach, depth))
        out[f"fx/leap_teeth_{i}"] = CS._rgba(np.ones((n, n, 3)), np.clip(CI._spread(v, 1), 0, 1))
        out[f"fx/leap_teeth_{i}_edge"] = _neutral(np.clip(lit * 1.3, 0, 1), v)
    s = 96
    v = ST._draw(s, SHADE, _silhouette(), polar=False)
    for i, soft in enumerate((7.0, 3.2, 0.7)):
        k = np.asarray(Image.fromarray(np.uint8(v * 255)).filter(ImageFilter.GaussianBlur(soft)), np.float32) / 255
        k = np.clip(k / max(k.max(), 1e-3) * (1.05 if i < 2 else 1.0), 0, 1)
        out[f"fx/leap_shadow_{i}"] = CS._rgba(np.ones((s, s, 3)), k)
    return out


# --- no mob --------------------------------------------------------------------------------------------------------


def apply_champion(data):
    """A sombra no ponto de queda, no tick em que ele trava. Confere os tempos e a borda, já com o alcance do balanço por cima."""
    from forge.fx.skills import shade_blows as SB
    from forge.lab.balanco import numeros
    model = data["model"]
    mv = model["boss"]["moves"]["pillar_leap"]
    CR._check("salto", (mv["leap"]["lock_tick"], mv["leap"]["land_tick"]), (CONST["lock"], CONST["land"]))
    hit = next(a for a in model["attacks"] if a["anim"] == "pillar_leap")["hits"][0]
    posto = numeros.ler().get("mob/fallen_champion", {}).get("valores", {}).get("model.attacks[pillar_leap].hits[0].reach", hit["reach"])
    CR._check("borda do salto (numeros.json)", SB.area({"reach": posto}, model), CONST["reach"])
    mv["fx"] = sorted([CR._cue(CONST["lock"], "champion_leap_mark_{phase}", anchor="landing"), *mv.get("fx", ())], key=lambda c: c["tick"])
    return data
