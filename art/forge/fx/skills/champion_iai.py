"""Iai do Vão (`champion_iai`), R5 parte 2, efeito 8 da reforma do Campeão Caído (docs/CAMPEAO_REFORMA.md; ficha em
`art/forge/fichas/skill_champion_iai.md`, proposta B "seis notas" aprovada em 2026-12-17; atrás de um pilar continua
salvando).

Golpe de mob, sem `skill()`: `apply_champion` escreve os ids no JSON do mob e confere que os ticks daqui são os dele.

- `champion_iai_circle`: preso a ele do embainhar ao corte. O anel no raio seguro exato, seis encaixes; cada nota da
  caixinha acende uma marca (no chão e uma chama fina em pé) e empurra as rachaduras da Mácula mais longe pelo chão,
  para todos os lados: fora do anel tudo vai ser cortado, dentro o chão fica limpo. A tela fecha em violeta-negro.
- `champion_iai_cut`: o corte em volta inteira: a tela apaga, uma foice negra de gume claro dá a volta completa na
  altura do peito em 4 ticks, o horizonte acende, o chão fica riscado em arcos; 6 ticks depois ele levanta em anel.
- `champion_iai_blade`: o rastro do saque (ferro escuro, gume claro).
- `champion_iai_hit`: em quem levou; o talho que se abre 6 ticks depois, com o baque.

Paleta (parecer do usuário, 2026-12-17: o branco-azulado da primeira versão parecia cortante, mas destoava da
corrupção): corpo negro-violeta, e o claro só no fio, com um texel de largura. O corte vem do contraste, não do branco.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge.fx.v2 import Fx, column, cone, disc, ring, smooth, sphere
from forge.fx.skills import champion_strikes as CS
from forge.sound import Sound

CONST = {
    # ticks do golpe (os do JSON; apply_champion confere)
    "circle_at": 8,
    "sheath_at": 10,
    "notes": (14, 24, 34, 44, 53, 62),
    "cut_at": 62,
    "silence_to": 94,        # a música só volta quando o trovão já rolou: antes ela entrava junto do baque e o tapava
    "late": 6,               # o peso chega atrasado: baque, tremor e a linha do corpo abrindo
    "safe_radius": 2.0,
    "reach": 24.0,
    "cut_height": 1.3,
}
C = CONST["cut_at"] - CONST["circle_at"]                              # o corte no relógio do círculo
NOTES = [n - CONST["circle_at"] for n in CONST["notes"]]
WHITE = "#ffffff"                        # só onde a cor já está na textura
EDGE_HOT = "#f3e4ff"                     # o gume: quase branco, puxado para o violeta
GLOW, DEEP, VOID = "#b86cff", "#4a1d63", "#07020c"
FIELD = 12.0                             # raio das marcas de chão, em raios seguros (24 blocos: o alcance)
TURN = 4                                 # ticks da volta da foice
SPARK, WISP, ASH, DROP, CS_DUST = CS.SPARK, CS.WISP, CS.ASH, CS.DROP, "oldstories:dust_puff"
RING_TILE = 1.1              # a textura cobre ±1,1 raio: sobra para o brilho do lado de fora do anel


def fx():
    return [circle(), cut(), iai_blade(), hit()]


def _steps(L, pairs):
    """Curva em ticks -> curva 0..1 da camada."""
    return [[round(min(L, t) / L, 4), v] for t, v in pairs]


def circle():
    L = C + 6
    f = Fx("champion_iai_circle", name="Iai: o círculo das seis notas", radius=CONST["safe_radius"], length=L + 1)
    pulse = [(0, 0.0), (5, 0.55)]
    for t in NOTES[:-1]:
        pulse += [(t - 1, 0.55), (t, 1.0), (t + 5, 0.55)]
    pulse += [(C - 1, 0.6), (C, 1.0), (C + 2, 0.8), (L, 0.0)]
    local = {"map": "forward", "tile": RING_TILE}
    passes = [
        # o chão de dentro mais escuro: o anel claro se lê também em pedra clara
        {"texture": "oldstories:iai_floor", **local, "color": VOID,
         "alpha": _steps(L, [(0, 0), (6, 0.45), (C, 0.5), (C + 3, 0), (L, 0)])},
        {"texture": "oldstories:iai_ring", **local, "blend": "additive", "color": "#d3a8ff", "alpha": _steps(L, pulse)},
        {"texture": "oldstories:iai_sockets", **local, "blend": "additive", "color": GLOW,
         "alpha": _steps(L, [(0, 0), (6, 0.35), (C, 0.35), (L, 0)])},
    ]
    for k, t in enumerate(NOTES):
        passes.append({"texture": f"oldstories:iai_mark_{k}", **local, "blend": "additive",
                       "color": [[0, WHITE], [1, WHITE]],
                       "alpha": _steps(L, [(0, 0), (t - 0.5, 0), (t, 1.0), (max(t, C) + 1, 1.0), (L, 0)])})
    f.decal("circulo", at=(0, L), essential=True, search=2, lift=0.018, subdiv=4,
            radius=_steps(L, [(0, 0.1), (5, RING_TILE), (L, RING_TILE)]),
            edge={"noise": 0.0, "scale": 1.0, "soft": 0.02}, passes=passes)
    # as rachaduras: o chão que vai ser cortado. Correm um trecho a cada nota, para todos os lados; o anel é a ilha
    reach = [(0, 0.2), (4, 1.0)]
    for i, t in enumerate(NOTES[:-1]):
        a, b = (1.0, 2.6, 4.2, 6.2, 8.6, FIELD)[i:i + 2]
        reach += [(t, a), (t + 4, b)]
    reach += [(L, FIELD)]
    glow = [(0, 0.0)]
    for i, t in enumerate(NOTES[:-1]):
        glow += [(t - 1, 0.22 + 0.08 * i if i else 0.0), (t, 1.0), (t + 7, 0.3 + 0.08 * i)]
    glow += [(C - 1, 0.75), (C, 1.0), (C + 2, 0.0), (L, 0.0)]
    crack = {"texture": "oldstories:iai_cracks", "map": "local", "tile": FIELD}
    f.decal("rachaduras", at=(0, L), essential=True, search=3, lift=0.014, subdiv=1, radius=_steps(L, reach),
            edge={"noise": 0.12, "scale": 2.5, "soft": 1.2},
            passes=[{**crack, "texture": "oldstories:iai_cracks_dark", "color": VOID,
                     "alpha": _steps(L, [(0, 0), (NOTES[0], 0.8), (C, 0.9), (L, 0)])},
                    {**crack, "blend": "additive", "color": GLOW, "alpha": _steps(L, glow)}])
    # a chama fina em pé sobre cada marca: no chão, a 20 blocos, as marcas viram um risco e não se contam
    for k, t in enumerate(NOTES):
        x, z = mark_pos(k)
        n = L - t
        f.light(f"chama{k + 1}", at=(t, L), essential=True, texture="oldstories:iai_flame", offset=(x, 0.75, z),
                size=_steps(n, [(0, 0.7), (1.5, 2.1), (5, 1.5), (n, 1.5)]),
                color=WHITE, alpha=_steps(n, [(0, 1.0), (max(1, C + 2 - t), 0.95), (n, 0)]))
    # o escuro: só nas beiradas, um degrau por nota; o véu do meio é leve (o círculo tem de continuar legível)
    dark = [(0, 0.0), (6, 0.4)]
    for i, t in enumerate(NOTES[:-1]):
        dark += [(t, 0.4 + 0.1 * i), (t + 3, 0.5 + 0.1 * i)]
    dark += [(C - 1, 0.95), (C, 0.0)]
    f.screen("beiradas", at=(0, C), texture="oldstories:iai_dark", vignette=1.0, range=(27, 34),
             color=VOID, alpha=_steps(C, dark))
    f.screen("veu", at=(0, C), range=(27, 34), color=VOID,
             alpha=_steps(C, [(0, 0), (NOTES[0], 0.05), (C - 6, 0.14), (C - 1, 0.14), (C, 0)]))
    f.sound("som_puxa", at=C - 9, sound="oldstories:fx.champion_iai_inhale", volume=1.2, pitch_var=0.0,
            source="hostile")
    f.sound("som_bainha", at=CONST["sheath_at"] - CONST["circle_at"], sound="oldstories:fx.champion_iai_sheath",
            volume=1.4, pitch_var=0.0, source="hostile")
    return f


def mark_angle(k):
    """15 graus fora da frente: de frente para ele (a vista comum) as seis ficam em colunas diferentes na tela; sem o
    giro a primeira cobria o corpo dele e a quarta sumia atrás."""
    return k / 6 * math.tau + math.radians(15)


def mark_pos(k, r=None):
    """A marca k, em volta no sentido do relógio: (frente, direita) em blocos."""
    a = mark_angle(k)
    r = CONST["safe_radius"] if r is None else r
    return round(math.cos(a) * r, 4), round(math.sin(a) * r, 4)


def cut():
    R, late, y = CONST["reach"], CONST["late"], CONST["cut_height"]
    safe = CONST["safe_radius"] / R
    L = 74
    f = Fx("champion_iai_cut", name="Iai: o corte", radius=R, length=L)
    # o chão riscado em volta inteira, menos dentro do anel: a prova da forma, que fica depois do golpe
    scar = {"map": "local", "tile": 1.0}
    f.decal("talhos", at=(0, L - 1), essential=True, search=3, lift=0.016, subdiv=1, radius=1.0,
            edge={"noise": 0.0, "scale": 2.0, "soft": 0.3},
            passes=[{**scar, "texture": "oldstories:iai_scar_dark", "color": VOID,
                     "alpha": _steps(L, [(0, 0.95), (45, 0.8), (L, 0)])},
                    {**scar, "texture": "oldstories:iai_scar", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 1.0), (4, 0.9), (late, 1.0), (26, 0.35), (50, 0.0), (L, 0.0)])}])
    # a foice: dá a volta inteira, de onde a espada sai (a esquerda dele) para a direita. Negra, só o gume aceso
    sweep = {"at": (0, TURN), "form": "ring", "segments": 72, "rings": 6, "radius": round(11.8 / R, 4),
             "inner": round(safe / (11.8 / R), 4), "offset": (0, y, 0), "spin": round(math.tau / TURN, 5)}
    f.mesh("foice", essential=True, texture="oldstories:iai_sweep", blend="translucent", color="#12071c",
           alpha=[[0, 0.9], [0.75, 0.8], [1, 0]], **sweep)
    f.mesh("gume", essential=True, texture="oldstories:iai_sweep_edge", blend="additive", color=WHITE,
           alpha=[[0, 1], [0.8, 1], [1, 0]], **sweep)
    # o horizonte: um aro fino em pé, visto de dentro. Dois raios: 11,5 para o salão de ~24x24 (as paredes escondem o de
    # fora) e 23,5 para lugar aberto; a faixa negra por trás é o que faz o fio parecer lâmina
    for name, r, thick in (("linha", 11.5, 0.09), ("linha_longe", 23.5, 0.17)):
        ring_ = {"at": (0, 5), "form": "cylinder", "segments": 96, "radius": round(r / R, 4),
                 "texture": "oldstories:iai_white"}
        f.mesh(f"{name}_negra", rings=6, height=[[0, thick * 11], [1, thick * 5]], offset=(0, y - thick * 5, 0),
               fade=(0.45, 0.45), blend="translucent", color=VOID, alpha=[[0, 0.85], [0.6, 0.6], [1, 0]], **ring_)
        f.mesh(f"{name}_brilho", rings=6, height=[[0, thick * 5], [1, thick * 3]], offset=(0, y - thick * 2, 0),
               fade=(0.5, 0.5), blend="additive", color=GLOW, alpha=[[0, 0.8], [1, 0]], **ring_)
        f.mesh(name, essential=True, rings=1, height=[[0, thick], [0.5, thick * 0.7], [1, 0.01]], offset=(0, y, 0),
               blend="additive", color=EDGE_HOT, alpha=[[0, 1], [0.6, 0.9], [1, 0]], **ring_)
    # a tela apaga no golpe (não clareia): só sobra o gume. Abre de volta quando o peso chega
    f.screen("apaga", at=(0, late + 3), range=(R, R + 8), color=VOID,
             alpha=_steps(late + 3, [(0, 0.6), (2, 0.48), (late - 1, 0.25), (late + 3, 0.0)]))
    for i, (a, b, al) in enumerate(((0, 0, 1.0), (1, 2, 1.0), (3, 4, 0.8))):
        f.screen(f"traco{i + 1}", at=(a, b), texture=f"oldstories:iai_slash_{i}", vignette=1.0, range=(R, R + 8),
                 color=WHITE, alpha=[[0, al], [1, al * 0.8]])
    f.particle("sopro", at=0, burst=34, sprite=WISP, frames="random", shape=ring(2.0), offset=(0, y - 0.2, 0),
               life=(8, 14), dir="out", speed=(0.5, 0.9), drag=0.84, size=[[0, 0.3], [1, 0.75]], size_var=0.3,
               color=[[0, "#5a2c78"], [1, "#160e1c"]], alpha=smooth([[0, 0.7], [1, 0]]))
    # o peso, atrasado: o chão levanta em anel a partir da borda segura, poeira e Mácula saindo dos talhos
    f.ground_wave("chao", at=late, essential=True, mode="ring", speed=1.4, start=2.6, length=11.0, search=2, life=5,
                  rise=smooth([[0, 0], [0.3, 1], [1, 0]]), height=0.7, edge=0.5, jitter=0.6, tilt=0.3)
    f.camera_shake("tremor", at=(late, late + 16), intensity=smooth([[0, 3.0], [0.35, 1.3], [1, 0]]), range=(R, R + 8),
                   freq=9, roll=0.4)
    f.particle("poeira", at=late, burst=70, sprite=CS_DUST, frames="random", shape=disc(11, inner=2.4),
               offset=(0, 0.15, 0), life=(18, 30), dir="up", speed=(0.06, 0.18), spread=0.3, drag=0.88,
               size=[[0, 0.35], [1, 0.95]], size_var=0.35, color="#cfc4d6", ground_tint=0.8,
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.particle("chama", at=late, burst=60, sprite=WISP, frames="random", blend="additive", shape=disc(11, inner=2.4),
               offset=(0, 0.1, 0), life=(10, 20), dir="up", speed=(0.12, 0.3), drag=0.87, size=[[0, 0.25], [1, 0.6]],
               size_var=0.35, color=[[0, CS.VIOLET_HOT], [1, DEEP]], alpha=smooth([[0, 0.8], [1, 0]]))
    # a forma reparte o ângulo por igual entre as que nascem juntas: poucas por tick sairiam em raios; três levas
    for i, t in enumerate((late, late + 9, late + 18)):
        f.particle(f"cinza{i + 1}", at=t, burst=80, sprite=ASH, frames="random", shape=column(22, 5.0, yaw=1.5 * i),
                   offset=(0, 1.6, 0), life=(45, 75), drag=0.97, gravity=0.0016, spin=(-0.1, 0.1), roll=True,
                   collide=True, turbulence={"strength": 0.006, "scale": 1.5, "speed": 0.03},
                   size=[[0, 0.07], [1, 0.06]], size_var=0.4, color="#6f6678",
                   alpha=smooth([[0, 0], [0.15, 0.9], [0.8, 0.8], [1, 0]]))
    f.particle("brasas", at=late + 4, burst=60, sprite=SPARK, frames="random", blend="additive",
               shape=column(14, 3.5, yaw=4), offset=(0, 0.6, 0), life=(35, 60), drag=0.96, gravity=0.001,
               turbulence={"strength": 0.006, "scale": 1.2, "speed": 0.04}, size=[[0, 0.07], [1, 0.02]], size_var=0.3,
               color=[[0, CS.VIOLET_HOT], [1, CS.VIOLET]], alpha=smooth([[0, 0], [0.15, 1], [1, 0]]))
    f.sound("som_corte", at=0, sound="oldstories:fx.champion_iai_cut", volume=4.0, pitch_var=0.0, source="hostile")
    f.sound("som_peso", at=0, sound="oldstories:fx.champion_iai_weight", volume=4.0, pitch_var=0.0, source="hostile")
    f.sound("som_baque", at=late, sound="oldstories:fx.champion_iai_boom", volume=4.0, pitch_var=0.0,
            source="hostile")
    f.sound("som_grave", at=late, sound="oldstories:fx.champion_iai_sub", volume=4.0, pitch_var=0.0, source="hostile")
    return f


def iai_blade():
    """O rastro do saque (osso `sword`): o mesmo corte da fase 3 (`champion_steel`), mais comprido."""
    from forge.fx.skills import champion_steel as ST          # ele importa este módulo
    f = Fx("champion_iai_blade", name="Iai: o saque", radius=1.0, length=12)
    ST._trail(f, 6.0, *ST.TONE[3][:2], solid=0.94, vein=0.9, outer=1.1, at=(0, 3))
    return f


def hit():
    late = CONST["late"]
    f = Fx("champion_iai_hit", name="Iai: acerto", radius=0.6, length=late + 4)
    f.light("linha", at=(0, late), essential=True, texture="oldstories:iai_slit", size=[[0, 1.2], [0.2, 2.2], [1, 1.9]],
            color=WHITE, alpha=[[0, 1], [0.8, 0.9], [1, 0.6]])
    f.particle("abre", at=late, burst=20, essential=True, sprite=SPARK, frames="random", blend="additive",
               shape=ring(0.25), life=(5, 9), dir="out", speed=(0.16, 0.34), spread=0.05, drag=0.86, gravity=0.03,
               collide=True, size=[[0, 0.08], [1, 0.03]], size_var=0.3, color=[[0, EDGE_HOT], [1, GLOW]],
               alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("gotas", at=late, burst=10, sprite=DROP, frames="random", shape=cone(80, 0.1), life=(8, 14), dir="away",
               speed=(0.1, 0.2), gravity=0.05, collide=True, drag=0.94, size=[[0, 0.06], [1, 0.04]], size_var=0.3,
               color="#1a0f22", alpha=[[0, 0.95], [0.8, 0.9], [1, 0]])
    f.particle("macula", at=late, burst=8, sprite=WISP, frames="random", blend="additive", shape=sphere(0.2),
               life=(9, 15), dir="away", speed=(0.03, 0.07), drag=0.86, gravity=-0.006, size=[[0, 0.15], [1, 0.4]],
               size_var=0.3, color=[[0, CS.VIOLET_HOT], [1, CS.VIOLET_DEEP]], alpha=smooth([[0, 0.7], [1, 0]]))
    f.light("luz", at=(late, late + 2), size=[[0, 1.8], [1, 0.8]], color=GLOW, alpha=[[0, 0.5], [1, 0]])
    f.sound("som_acerto", at=0, sound="oldstories:fx.champion_hit", volume=0.6, pitch=0.85, pitch_var=0.04,
            source="hostile")
    return f


def sounds():
    def s(name, kind, gain, pt, en, recipe="champion_iai"):
        return Sound(name, recipe, kind=kind, variants=1, gain_db=gain, subtitle=(pt, en))
    return [
        # a carga é a aprovada em 17/12: a bainha e o coração das receitas de sempre, e as notas (`receitas/champion_iai.notas`, instaladas pela trilha)
        s("champion_iai_sheath", "sheath", 0.0, "A espada entra na bainha", "A sword is sheathed", "blade"),
        s("champion_iai_heart", "beat", -7.0, "Coração bate", "Heartbeat", "heartbeat"),
        s("champion_iai_inhale", "inhale", -7.0, "O ar é puxado", "The air draws in"),
        s("champion_iai_cut", "cut", 5.5, "Um único corte", "A single cut"),
        s("champion_iai_weight", "weight", 2.0, "Um único corte", "A single cut"),
        s("champion_iai_boom", "boom", 4.0, "O trovão do corte", "The cut thunders"),
        s("champion_iai_sub", "sub", 1.0, "O trovão do corte", "The cut thunders"),
    ]


_STONE = "#6f6b66"
PREVIEW = {
    "champion_iai_circle": {"seed": 5, "ground": _STONE, "view": {"yaw": 30, "pitch": 32, "ppb": 62,
                                                                   "center": (0.0, 0.3, 0.0)}},
    "champion_iai_cut": {"seed": 5, "ground": _STONE, "view": {"yaw": 30, "pitch": 14, "ppb": 15,
                                                                "center": (0.0, 1.5, 0.0)}},
    "champion_iai_blade": {"seed": 5, "ground": _STONE},
    "champion_iai_hit": {"seed": 5, "ground": _STONE, "view": {"yaw": 25, "pitch": 12, "ppb": 90,
                                                                "center": (0.0, 0.0, 0.0)}},
}


# ================================================================================================== texturas
# Aditivas: preto onde é transparente, alfa cheio.


def _add(v):
    return CS._rgba(np.dstack([v] * 3), np.ones_like(v))


def _rgb(hex_):
    return np.array([int(hex_[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def _razor(core, halo, alpha=None):
    """O fio: gume quase branco e halo violeta na mesma textura (o claro fica só no fio). Aditiva se `alpha` é None."""
    rgb = np.clip(core[..., None] * _rgb(EDGE_HOT) + (np.clip(halo, 0, 1) * (1 - core))[..., None] * _rgb(GLOW), 0, 1)
    if alpha is None:
        return CS._rgba(rgb, np.ones_like(core))
    return CS._rgba(rgb / np.maximum(rgb.max(-1, keepdims=True), 1e-3), alpha)


def _polar(n):
    """Posição (frente, direita) em blocos de cada texel do mapa do círculo, e a polar."""
    half = CONST["safe_radius"] * RING_TILE
    ax = ((np.arange(n) + 0.5) / n - 0.5) * 2 * half
    x, z = np.meshgrid(ax, ax)
    return x, z, np.hypot(x, z), np.arctan2(z, x)


N = 96                                                                # ~22 texels por bloco


def ring_texture():
    """O anel: um fio no raio seguro exato, com um brilho curto só para dentro (o lado de dentro é o seguro)."""
    _, _, r, a = _polar(N)
    R = CONST["safe_radius"]
    line = np.clip(1 - np.abs(r - (R - 0.05)) / 0.08, 0, 1) ** 0.6
    inner = 0.28 * np.clip(1 - (R - r) / 0.55, 0, 1) ** 2 * (r < R)
    gap = np.ones_like(r)                                             # o fio se interrompe em cada encaixe
    for k in range(6):
        d = np.abs((a - mark_angle(k) + math.pi) % math.tau - math.pi) * R
        gap = np.minimum(gap, np.clip((d - 0.2) / 0.05, 0, 1))
    return _add(np.maximum(line * gap, inner))


def floor_texture():
    _, _, r, _ = _polar(N)
    R = CONST["safe_radius"]
    return CS._rgba(np.ones((N, N, 3)), np.clip((R - r) / 0.25, 0, 1) * (0.55 + 0.45 * r / R))


def _diamond(k, grow=1.0):
    """Losango da marca k, comprido no sentido do raio: distância normalizada (1 na borda)."""
    x, z, _, _ = _polar(N)
    a = mark_angle(k)
    R = CONST["safe_radius"] - 0.06
    u = (x * math.cos(a) + z * math.sin(a)) - R                       # no raio
    v = -x * math.sin(a) + z * math.cos(a)                            # de través
    return (np.abs(u) / 0.27 + np.abs(v) / 0.15) / grow


def sockets_texture():
    v = np.zeros((N, N))
    for k in range(6):
        v = np.maximum(v, np.clip(1 - np.abs(_diamond(k) - 0.85) / 0.35, 0, 1))
    return _add(v)


def mark_texture(k):
    core = np.clip((1.0 - _diamond(k)) / 0.3, 0, 1)
    halo = 0.35 * np.clip(1 - _diamond(k, 2.4), 0, 1) ** 1.5
    return _razor(np.clip(core * 1.6 - 0.6, 0, 1), np.maximum(core, halo))


def flame_texture(s=32):
    """Chama fina em pé: um fio que afina para cima, com brilho curto em volta."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    h = 1 - y / s                                                     # 0 embaixo, 1 em cima
    w = 1.5 * np.clip(1 - h, 0, 1) ** 0.6 * np.clip(h / 0.12, 0, 1) ** 0.5 + 0.35
    d = np.abs(x - s / 2)
    ends = np.clip(h / 0.06, 0, 1) * np.clip((1 - h) / 0.1, 0, 1)
    core = np.clip(1.1 - d / (w * 0.8), 0, 1) * ends
    halo = (np.clip(1.4 - d / (w * 1.8), 0, 1) + 0.45 * np.clip(1 - d / 7, 0, 1) ** 2 * np.clip(1 - h, 0, 1)) * ends
    return _razor(core, halo)


def slit_texture(s=32):
    """A linha no corpo: traço horizontal que afina nas pontas."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    u = np.abs(x - s / 2) / (s / 2)
    w = 1.1 * np.clip(1 - u, 0, 1) ** 0.7 + 0.01
    d = np.abs(y - s / 2)
    return _razor(np.clip(1.3 - d / w, 0, 1) * (u < 0.97), 0.8 * np.clip(1 - d / 4.5, 0, 1) ** 1.5 * (1 - u))


def dark_texture(w=128, h=72):
    """O escuro das beiradas: fecha mais para o meio que a vinheta comum, com o centro limpo (é onde ele está)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    d = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
    return CS._rgba(np.ones((h, w, 3)), np.clip((d - 0.22) / 0.78, 0, 1) ** 0.9)


def _jagged(d, rng, a0, r0, r1, width, px, c, branch=0):
    """Uma rachadura de r0 a r1 (blocos) saindo no ângulo a0, em ziguezague irregular que afina; alguns ramos."""
    pts, a, r = [], a0, r0
    while r < r1:
        pts.append((c + math.cos(a) * r * px, c + math.sin(a) * r * px))
        r += rng.uniform(0.5, 1.5)
        a += rng.normal(0, 0.16) / max(1.0, r * 0.35)
        if branch < 2 and rng.random() < 0.2 and r < r1 * 0.85:
            _jagged(d, rng, a + rng.choice([-1, 1]) * rng.uniform(0.15, 0.5) / max(1, r * 0.12), r,
                    min(r1, r + rng.uniform(1.5, 6)), width * 0.6, px, c, branch + 1)
    for k in range(len(pts) - 1):
        w = width * (1 - 0.75 * k / max(1, len(pts) - 1)) * px
        d.line((pts[k], pts[k + 1]), fill=255, width=max(1, int(round(w))))


def _field_map(n, draw):
    """Máscara do chão inteiro (±24 blocos, mapa "local"), desenhada em dobro e reduzida; nada dentro do anel seguro."""
    s = n * 2
    img = Image.new("L", (s, s), 0)
    px = s / (2 * CONST["reach"])
    draw(ImageDraw.Draw(img), px, s / 2)
    v = np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255
    ax = ((np.arange(n) + 0.5) / n - 0.5) * 2 * CONST["reach"]
    r = np.hypot(*np.meshgrid(ax, ax))
    return np.where((r > CONST["safe_radius"] + 0.12) & (r < CONST["reach"]), v, 0), r


FIELD_PX = 384                                                        # 8 texels por bloco


def cracks_map():
    rng = np.random.default_rng(61)

    def draw(d, px, c):
        a = 0.0
        while a < math.tau:
            _jagged(d, rng, a, CONST["safe_radius"] + rng.uniform(0.1, 0.9), rng.uniform(9, 24), rng.uniform(0.12, 0.26), px, c)
            a += rng.uniform(0.12, 0.42)
    return _field_map(FIELD_PX, draw)[0]


def scar_map():
    """Os talhos: golpes de lâmina curvos em volta dele, finos, quebrados, cada um com o próprio centro e abertura
    (concêntricos e parelhos pareciam sulcos de disco); mais juntos perto do anel, com falhas e lascas."""
    rng = np.random.default_rng(73)

    def stroke(d, px, c, r, a0, span, w):
        ox, oy = rng.normal(0, 0.06 * r, 2)                           # o centro do arco foge do dele
        drift, n = rng.uniform(-0.16, 0.22) * r, int(26 * span) + 4
        gap = rng.uniform(0, 1, 3)
        pts = []
        for t in np.linspace(0, 1, n):
            q = r + drift * t + rng.normal(0, 0.025)
            pts.append((c + (ox + math.cos(a0 + span * t) * q) * px, c + (oy + math.sin(a0 + span * t) * q) * px))
        for k in range(n - 1):
            u = k / (n - 1)
            if np.min(np.abs(gap - u)) < 0.018:
                continue
            d.line((pts[k], pts[k + 1]), fill=255, width=max(1, int(round(w * px * (4 * u * (1 - u)) ** 0.6))))
        for _ in range(int(span * 2)):                                # lascas: riscos curtos saindo do talho
            k = int(rng.integers(2, n - 2))
            x, y = pts[k]
            a = a0 + span * k / n + math.pi / 2 + rng.normal(0, 0.5)
            q = rng.uniform(0.3, 1.1) * px
            d.line((x, y, x + math.cos(a) * q, y + math.sin(a) * q), fill=200, width=1)

    def draw(d, px, c):
        r = CONST["safe_radius"] + 0.7
        while r < CONST["reach"] * 0.92:
            a, end = rng.uniform(0, math.tau), 0.0                    # cobre a volta, com falhas: de qualquer lado se vê
            while end < math.tau * 0.85:
                span = rng.uniform(0.5, 2.6)
                stroke(d, px, c, r * rng.uniform(0.88, 1.14), a + end, span, rng.uniform(0.07, 0.24))
                end += span * rng.uniform(0.75, 1.5)
            r += rng.uniform(0.9, 1.8) * (0.8 + r / 14)
    return _field_map(FIELD_PX, draw)[0]


def _spread(v, k):
    """Alarga a máscara em k texels (o escuro em volta do fio)."""
    img = Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8), "L")
    return np.asarray(img.filter(ImageFilter.MaxFilter(2 * k + 1)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255


def sweep_textures(w=512, h=32):
    """A foice em volta (u) e do centro para fora (v; v = 0 na borda de fora): a cabeça em u = 0,75 (a esquerda dele no
    começo da volta) e a cauda para trás, por 40% da volta. Corpo negro; o gume na frente e na borda de fora."""
    u = (np.arange(w) + 0.5) / w
    v = ((np.arange(h) + 0.5) / h)[:, None]
    back = ((0.75 - 0.05 * v[:, 0][:, None] - u[None, :]) % 1.0)      # 0 na cabeça, cresce para trás; leve curva
    tail = np.clip(1 - back / 0.4, 0, 1)
    rng = np.random.default_rng(71)
    streak = np.interp(np.arange(h), np.arange(0, h, 2), rng.uniform(0.55, 1.0, (h + 1) // 2))[:, None]
    body = np.clip(tail ** 0.7 * streak * np.clip((1 - v) / 0.12, 0, 1), 0, 1)
    head = np.clip(1.6 - back / 0.004, 0, 1)
    rim = np.clip(1 - v / 0.05, 0, 1) * tail ** 0.8
    core = np.clip(np.maximum(head, rim), 0, 1)
    halo = np.maximum(0.9 * np.clip(1 - back / 0.035, 0, 1) ** 1.8, 0.8 * np.clip(1 - v / 0.22, 0, 1) ** 1.5 * tail)
    halo = np.maximum(halo, 0.35 * tail ** 2 * (streak > 0.9))
    return CS._rgba(np.ones((h, w, 3)), body), _razor(core, halo)


def slash_frames(w=256, h=144):
    """O traço na tela: um arco raso (as pontas caem para os lados de quem olha: a volta passando por ele), da direita para a esquerda. Fio branco de
    navalha que engorda só no meio, a carne do corte aberta em negro por baixo dele e fiapos que acompanham a curva (camada de GUI: alfa de verdade).
    O halo largo dos dois lados saiu em 2026-12-26: lia como tubo de neon, não como lâmina."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    u = (x - w / 2) / (w * 0.52)
    d = y - h * (0.47 + 0.13 * u ** 2 + 0.02 * u)                     # > 0: abaixo do fio
    rng = np.random.default_rng(43)
    noise = lambda n, s: np.interp(u.ravel(), np.linspace(-1, 1, n), np.random.default_rng(s).random(n)).reshape(u.shape)     # noqa: E731
    out = []
    for k in range(3):
        taper = np.clip(1.04 - np.abs(u) ** 2.2, 0, 1)
        thick = (1.3, 1.9, 0.6)[k] * taper ** 1.5 + 0.35
        core = np.clip(1.3 - np.abs(d) / thick, 0, 1)
        open_ = (9.0, 13.0, 4.0)[k] * taper ** 1.8 * (0.7 + 0.45 * noise(9, 45 + k) + 0.15 * noise(60, 60 + k))                                       # o rasgo negro, só para baixo
        dark = np.clip((open_ - d) / 1.2, 0, 1) * (d > 0) * (0.96, 0.96, 0.6)[k]
        lip = np.clip(1 - np.abs(d - open_) / 0.9, 0, 1) * taper * (0.55, 0.55, 0.25)[k]                                   # a outra beira do rasgo
        thin = np.zeros_like(u)
        for off, a, s in ((-6, 0.55, 51), (-13, 0.35, 52), (20, 0.4, 53), (-24, 0.22, 54), (31, 0.25, 55)):                # riscos do ar arrastado
            thin = np.maximum(thin, a * np.clip(1.15 - np.abs(d - off * (0.6 + 0.4 * taper)) / 0.75, 0, 1) * np.clip(noise(18, s) * 2.6 - 1.1, 0, 1))
        halo = 0.45 * np.clip(1 - np.abs(d) / (thick + 2.6), 0, 1) ** 1.4 * taper
        gate = np.ones_like(u)
        if k == 0:
            gate = np.clip((u + 0.2 + 0.12 * (noise(30, 57) - 0.5)) / 0.05, 0, 1)                                              # ainda não chegou do outro lado
        if k == 2:
            cuts = np.interp(u.ravel(), np.linspace(-1, 1, 40), rng.uniform(0, 1, 40)).reshape(u.shape)
            gate = np.clip((cuts - 0.42) / 0.15, 0, 1)
        core, dark, lip, thin, halo = (q * gate for q in (core, dark, lip, thin, halo))
        glow = np.clip(np.maximum(np.maximum(lip, thin), halo), 0, 1) * (1 - core)
        light = np.clip(core + glow, 0, 1)
        al = light + dark * (1 - light)
        rgb = core[..., None] * np.ones(3) + glow[..., None] * _rgb("#d9a6ff") + (dark * (1 - light))[..., None] * _rgb(VOID)
        out.append(CS._rgba(rgb / np.maximum(al, 1e-3)[..., None], al))
    return out


def world_textures():
    out = {"fx/iai_ring": ring_texture(), "fx/iai_floor": floor_texture(), "fx/iai_sockets": sockets_texture(),
           "fx/iai_flame": flame_texture(), "fx/iai_slit": slit_texture(), "fx/iai_dark": dark_texture(),
           "fx/iai_white": _add(np.ones((4, 4)))}
    cracks, scars = cracks_map(), scar_map()
    body, edge = sweep_textures()
    out.update({"fx/iai_cracks": _add(cracks), "fx/iai_scar": _razor(np.clip(scars * 1.5 - 0.5, 0, 1), _spread(scars, 1) * 0.5),
                "fx/iai_sweep": body, "fx/iai_sweep_edge": edge})
    for name, v in (("cracks", cracks), ("scar", scars)):
        out[f"fx/iai_{name}_dark"] = CS._rgba(np.ones((*v.shape, 3)), _spread(v, 1))
    out.update({f"fx/iai_mark_{k}": mark_texture(k) for k in range(6)})
    out.update({f"fx/iai_slash_{i}": im for i, im in enumerate(slash_frames())})
    return out


# ================================================================================================== no mob


def apply_champion(data):
    """O JSON do campeão: os efeitos do Iai no lugar do som e da partícula vanilla, e o silêncio da trilha até o trovão rolar."""
    model = data["model"]
    move = model["boss"]["moves"]["iai"]
    atk = next(a for a in model["attacks"] if a["anim"] == "iai")
    h = atk["hits"][0]
    notes = tuple(sorted(s["tick"] for s in move["sounds"] if "champion_iai_" in s["sound"]))
    if h["tick"] != CONST["cut_at"] or notes != CONST["notes"]:
        raise ValueError(f"iai: ticks do golpe {h['tick']}/{notes}, do efeito {CONST['cut_at']}/{CONST['notes']}")
    if move["iai"]["safe_radius"] != CONST["safe_radius"] or h["reach"] != CONST["reach"]:
        raise ValueError("iai: raio seguro ou alcance do JSON diferente do desenho")
    move["sounds"] = [s for s in move["sounds"] if s["sound"].startswith("oldstories:")]
    move["iai"]["silence_to_tick"] = CONST["silence_to"]
    for s in move["sounds"]:                                          # o coração daqui é mais baixo que o da luta: a carga não pode tapar o golpe
        if s["sound"].endswith("champion_heartbeat"):
            s["sound"] = "oldstories:fx.champion_iai_heart"
    h.pop("particles", None)
    h.pop("sound", None)
    h["hit_fx"] = "champion_iai_hit"
    move["fx"] = [
        {"tick": CONST["circle_at"], "id": "champion_iai_circle", "anchor": "mob", "follow": True},
        {"tick": CONST["cut_at"], "id": "champion_iai_blade", "anchor": "bone", "bone": "sword",
         "offset": CS.CHAMPION_TIP},
        {"tick": CONST["cut_at"], "id": "champion_iai_cut", "anchor": "mob"},
    ]
    return data
