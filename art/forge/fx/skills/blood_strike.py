"""Golpe de Sangue (`blood_strike`), Guerreiro, ramo do Sacrifício (ficha: `art/forge/fichas/guerreiro_lote.md`, V3): paga com a
própria vida. No preparo um fio escuro corre pelo braço até a arma, que fica limpa com um risco roxo no fio; o golpe é o da arma,
com o rastro preto de borda roxa.

Paleta em `_shadow.py`. Frente = +X. A arma e o corpo ficam à vista o tempo todo.
- `blood_strike_arm` (osso do braço), no preparo: o fio, do ombro ao punho.
- `blood_strike_edge_<família>` (osso `player:edge`, o gume), do tick 3 ao fim do golpe: o risco.
- `blood_strike_sheet` (arco e círculo) e `blood_strike_jet` (linha), no osso `player:blade`: o rastro que a arma varreu.
- `blood_strike_<família>` (nos pés, no impacto): uma mancha rasa, desfiada até o alcance exato, e um pouco de poeira; some em 1 segundo.
- `blood_strike_mace_wide`: o rank 5 da maça (o círculo cresce, o centro não anda).
- `blood_strike_hit` (no alvo), por cima do acerto do pesado da arma: um respingo escuro pequeno.
Prévia com o jogador: `python -m forge.melee.skills.blood_strike`.
"""
from __future__ import annotations

import json
import math

import numpy as np

from forge.fx.skills import _shadow as Z
from forge.fx.skills.crushing_blow import PPB, PUFF, _vanilla
from forge.fx.v2 import Fx, cone, disc, line, smooth, sphere
from forge.melee.golpe import FAMILIAS
from forge.sound import Sound

CONST = {
    "windup": 6, "freeze": 3, "free": 16, "mark": 20,
    "power": [1.6, 1.8, 2.0, 2.2, 2.4], "cooldown": [160, 160, 150, 150, 140], "life_cost": 6,
    "wide": 1.5,            # rank 5
}
ARMAS = ("sword", "greatsword", "axe", "mace", "spear", "dagger", "dual_daggers", "katar")


def pesado(fam):
    """O golpe pesado da família: a área da skill é a dele."""
    return json.loads((FAMILIAS / f"{fam}.json").read_text(encoding="utf-8"))["heavy"]


def forma(fam, wide=1.0):
    """(tipo, alcance ou raio, meia abertura em graus ou meia largura, deslocamento do centro)"""
    s = pesado(fam)["shape"]
    if s["type"] == "arc":
        return "arc", s["range"] * wide, min(360, s["angle"] * wide) / 2, 0.0
    if s["type"] == "line":
        return "line", s["range"] * wide, s["width"] * wide / 2, 0.0
    return "circle", s["radius"] * wide, 180.0, s["offset"]


def batidas(fam):
    """Ticks, contados do impacto, em que a arma acerta."""
    h = pesado(fam)
    if h.get("offhand"):
        return [0, h["offhand"]["delay"]]
    return [round(h["active"] * k / h.get("strikes", 1)) for k in range(h.get("strikes", 1))]


#: largura da tira do risco, em blocos (o veio é 1/5 dela)
RISCO = {"dagger": 0.05, "dual_daggers": 0.05, "katar": 0.055, "greatsword": 0.13}

BRACO = {**Z.LINHA, "lift": 0.2}       # o braço é mais grosso que a arma


def fx():
    return [arm()] + [edge(a) for a in ARMAS] + [sheet(), sheet(True)] + [chao(a) for a in ARMAS] + [chao("mace", True), hit()]


def arm():
    n = CONST["windup"]
    f = Fx("blood_strike_arm", name="Golpe de Sangue: o fio escuro desce o braço", radius=1.0, length=n + 2)
    #  a cabeça do fio anda do ombro ao punho em 4 ticks; ele fica inteiro um instante e se recolhe para a arma
    f.blade("desce", at=(0, 3), line=0.17, inner=0.0, outer=1.08, grow=[[0, 0.25], [1, 1.0]], texture="oldstories:blood_thread", alpha=1.0, **BRACO)
    f.blade("fica", at=(4, n - 1), line=0.17, inner=0.0, outer=1.08, grow=1.0, texture="oldstories:blood_thread", alpha=1.0, **BRACO)
    f.blade("entra", at=(n, n + 1), line=0.17, inner=0.6, outer=1.08, grow=1.0, texture="oldstories:blood_thread", alpha=1.0, **BRACO)
    f.sound("som_preparo", at=0, sound="oldstories:fx.blood_strike_brace", volume=0.6, pitch_var=0.05, source="player")
    _vanilla(f, "som_couro", 0, "item.armor.equip_leather", 0.8, 0.7)
    return f


def edge(fam):
    """O risco nasce no punho quando o fio do braço chega, e apaga da ponta para trás depois do golpe."""
    n, dura = CONST["windup"], batidas(fam)[-1]
    fim = n + dura + 3
    f = Fx(f"blood_strike_edge_{fam}", name=f"Golpe de Sangue: o risco no fio ({fam})", radius=1.0, length=fim + 4)
    k = dict(inner=0.0, outer=1.0, line=RISCO.get(fam, 0.085), alpha=1.0, **Z.LINHA)
    f.blade("corre", at=(3, 4), grow=[[0, 0.35], [1, 1.0]], texture="oldstories:shadow_line_live", **k)
    f.blade("fica", at=(5, fim), grow=1.0, texture="oldstories:shadow_line_live", **k)
    f.blade("apaga", at=(fim + 1, fim + 3), grow=[[0, 0.8], [1, 0.2]], texture="oldstories:shadow_line_0", **k)
    return f


def sheet(linha=False):
    """O rastro comum da arma (as medidas de `melee_trail_*`), em preto, com o fio de fora roxo em vez de claro."""
    f = Fx("blood_strike_jet" if linha else "blood_strike_sheet", radius=1.0, length=9,
           name="Golpe de Sangue: o rastro da arma" + (" (linha)" if linha else ""))
    demo = {"height": 1.3, "radius": 1.6, "from_deg": -70, "to_deg": 70}
    k = dict(at=(0, 3), age=4.0, blend="translucent", bright=True, color="#ffffff", demo=demo)
    f.blade("sombra", inner=0.3, outer=1.0, essential=True, texture="oldstories:blood_sweep", alpha=smooth([[0, 0.95], [0.45, 0.7], [1, 0]]), **k)
    f.blade("fio", inner=0.86, outer=1.02, essential=True, texture="oldstories:blood_sweep_edge", alpha=smooth([[0, 1.0], [0.5, 0.8], [1, 0]]), **k)
    return f


def chao(fam, wide=False):
    tipo, r, meia, x0 = forma(fam, CONST["wide"] if wide else 1)
    raio, fim = r + x0, CONST["mark"]
    f = Fx(f"blood_strike_{fam}" + ("_wide" if wide else ""), radius=raio, length=fim + 1,
           name=f"Golpe de Sangue: {fam}" + (" (rank 5)" if wide else ""))
    f.decal("marca", at=(0, fim), essential=True, search=2, lift=0.014, subdiv=2,
            radius=[[0, 0.7], [round(2 / fim, 3), 1.0], [1, 1.0]], edge={"noise": 0.0, "soft": 0.02},
            passes=[{"texture": f"oldstories:blood_area_{fam}" + ("_wide" if wide else ""), "map": "forward", "tile": 1.0,
                     "color": "#ffffff", "alpha": smooth([[0, 0.9], [0.5, 0.75], [1, 0]])}])
    peso = {"greatsword": 1.4, "mace": 1.5}.get(fam, 1.0)
    bs = batidas(fam)
    if tipo == "line":
        onde = dict(shape=line(r - 1.2), offset=(r / 2 + 0.5, 0.08, 0))
    elif tipo == "arc":
        onde = dict(shape=disc(r * 0.9, inner=0.4, arc=round(meia * 1.8, 1)), offset=(0, 0.08, 0))
    else:
        onde = dict(shape=disc(r * 0.8), offset=(x0, 0.08, 0))
    for i, t in enumerate(bs):
        q = 1 / len(bs) ** 0.5
        f.particle(f"poeira_{i}", at=t, burst=int(9 * peso * q), life=(8, 13), dir="up", speed=(0.01, 0.05), spread=0.4, drag=0.86,
                   size=[[0, 0.14], [1, 0.38]], **PUFF, **onde)
        f.sound(f"som_rasgo_{i}", at=t, sound="oldstories:fx.blood_strike_gush", volume=round(0.7 - 0.08 * i, 2),
                pitch=round(1.0 + 0.05 * i, 2), pitch_var=0.05, source="player")
        _vanilla(f, f"som_golpe_{i}", t, "entity.player.attack.strong", 0.7, round(0.7 + 0.05 * i, 2))
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.1 * peso ** 0.5], [1, 0]], range=(2, 6), freq=9, roll=0.3)
    return f


def hit():
    """No peito do alvo, com a frente para longe do Guerreiro: uma lasca roxa de 2 ticks e meia dúzia de pingos escuros que caem atrás."""
    f = Fx("blood_strike_hit", name="Golpe de Sangue: respingo", radius=0.8, length=8)
    f.particle("lasca", at=0, burst=1, essential=True, shape=sphere(0.02), life=2, dir="none", speed=0, size=[[0, 0.24], [1, 0.34]],
               **{**Z.CUTS, "size_var": 0.1})
    f.particle("pingos", at=0, burst=7, essential=True, shape=cone(60, 0.22), life=(5, 9), dir="away", speed=(0.12, 0.26), drag=0.88,
               gravity=0.03, spin=(-0.2, 0.2), size=[[0, 0.11], [1, 0.05]], **Z.RAGS)
    return f


def skill():
    from . import _warrior_skills as w
    return w.blood_strike(CONST)


def sounds():
    k = {"variants": 4, "gain_db": -3.5}
    return [
        Sound("blood_strike_brace", "blood", kind="brace", subtitle=("Fio de sombra desce o braço", "Thread of shadow runs down the arm"), **k),
        Sound("blood_strike_gush", "blood", kind="gush", subtitle=("Golpe escuro rasga", "Dark blow tears"), **k),
    ]


# ================================================================================================== texturas


def thread_texture(seed=6, w=30, h=7):
    """O fio que desce o braço: dois pixels tortos, preto, com o roxo correndo por dentro e um ou outro nó."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    c = h / 2 + 1.7 * np.sin(np.arange(w) / 3.1) + 0.5 * np.sin(np.arange(w) / 1.3 + 1)
    d = np.abs(y - c[None, :])
    a = d < 1.0 + 0.5 * (Z.ruido(rng, 1, w, 1, 3)[0] > 0.62)[None, :]
    return Z.rgba(np.where((d < 0.55)[..., None], Z.BORDA, Z.PRETO), a * 1.0)


def sweep_texture(seed=3, w=28, h=48):
    """O corpo do rastro (`u` do punho à ponta, `v` na idade): véu preto em faixas ao longo do arco, mais cheio perto da ponta."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    u, v = x / w, y / h
    n = 0.6 * Z.ruido(rng, h, w, 22, 2.2) + 0.4 * Z.ruido(rng, h, w, 9, 1.4)
    a = np.clip(0.15 + 0.95 * u ** 1.3 - 0.35 * v + 0.7 * (n - 0.5), 0, 1)
    rgb = np.where((n > 0.68)[..., None], Z.ROXO, np.where((n > 0.56)[..., None], Z.NOITE, Z.PRETO))
    return Z.rgba(rgb, np.round(a * 6) / 6)


def sweep_edge_texture(seed=5, w=5, h=48):
    """A borda de fora: roxa, de 2 pixels, que afina e falha para trás."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    a = (x >= 2) & (Z.ruido(rng, h, w, 6, 9) > 0.25 + 0.4 * (y / h)) & (x < 5)
    rgb = np.where((x == 3)[..., None], Z.VIVO, np.where((x == 4)[..., None], Z.PRETO, Z.BORDA))
    return Z.rgba(rgb, a * 1.0)


def area_texture(fam, wide=False):
    """A mancha rasa: densa onde o golpe toca, desfiada até o alcance exato. Sem contorno: três tons de véu rasgados pelo mesmo
    ruído, línguas que correm para fora e gotas soltas entre elas. Fora da área, nada."""
    tipo, r, meia, x0 = forma(fam, CONST["wide"] if wide else 1)
    rng = np.random.default_rng(31 + ARMAS.index(fam))
    raio = r + x0
    s = int(round(2 * raio * PPB))
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / PPB - raio
    d, ang = np.hypot(x - x0, y), np.arctan2(y, x - x0)
    #  `e`: 0 no contato, 1 na borda da área; `foco`: de onde as línguas saem
    if tipo == "line":
        cx, foco = 0.62 * r, (-1.2, 0.0)
        ao = np.where(x > cx, (x - cx) / (r - cx), (cx - x) / (cx - 0.5))
        e = ((0.72 * np.abs(ao)) ** 2.4 + (1.12 * np.abs(y) / meia) ** 2.4) ** (1 / 2.4)
        dentro = (x > 0.5) & (x < r) & (np.abs(y) < meia)
    elif tipo == "arc":
        cx, foco, m = 0.62 * r, (0.0, 0.0), math.radians(meia)
        ao = np.where(d > cx, (d - cx) / (r - cx), (cx - d) / (cx - 0.5))
        e = (np.abs(ao) ** 2.2 + (np.abs(ang) / m) ** 2.2) ** (1 / 2.2)
        dentro = (d > 0.5) & (d < r) & (np.abs(ang) < m)
    else:
        foco, e, dentro = (x0 - 1.15 * r, 0.0), d / r, d < r
    af, df = np.arctan2(y - foco[1], x - foco[0]), np.hypot(x - foco[0], y - foco[1])
    #  línguas: ruído no ângulo, que se desmancha com a distância; mais ruído comum em duas escalas, para nunca virar listra
    g = Z.ruido(rng, 256, 256, 9, 26)
    raias = g[((af / (2 * math.pi) + 0.5) * 255).astype(int), (df * PPB * 1.3).astype(int).clip(0, 255)]
    cel = min(9.0, 0.9 * r + 1.8 * (meia if tipo == "line" else 1.2))
    n = 0.42 * raias + 0.4 * Z.ruido(rng, s, s, cel, cel) + 0.18 * Z.ruido(rng, s, s, 3.2, 3.2)
    n = (n - n.min()) / (n.max() - n.min())
    cheio = n - 0.05 - 0.62 * np.clip(e, 0, 2) ** 0.8                                                         # quanto de sombra há em cada ponto
    a, rgb = np.zeros((s, s)), np.empty((s, s, 3))
    rgb[:] = Z.PRETO
    for lim, alfa in ((-0.1, 0.3), (0.04, 0.55), (0.2, 0.82)):
        a[cheio > lim] = alfa
    beira = (cheio > 0.04) & (cheio < 0.085) & (Z.ruido(rng, s, s, 6, 6) > 0.5)
    rgb[beira], a[beira] = Z.BORDA, 0.85
    rgb[(cheio > 0.3) & (Z.ruido(rng, s, s, 5, 5) > 0.72)] = Z.ROXO
    #  gotas compridas atiradas para fora, até encostar no alcance
    for _ in range(int(60 + 40 * r)):
        i, j = rng.integers(0, s, 2)
        if not dentro[i, j] or e[i, j] < 0.6:
            continue
        t, q = af[i, j], rng.uniform(0.04, 0.1)
        u = (x - x[i, j]) * math.cos(t) + (y - y[i, j]) * math.sin(t)
        v = -(x - x[i, j]) * math.sin(t) + (y - y[i, j]) * math.cos(t)
        gota = np.hypot(u / rng.uniform(1.4, 2.8), v) < q
        a[gota], rgb[gota] = np.maximum(a[gota], 0.7), Z.PRETO if rng.random() < 0.75 else Z.ROXO
    return Z.rgba(rgb, a * dentro)


def textures():
    return Z.textures()


def world_textures():
    return {**Z.world_textures(), "fx/blood_thread": thread_texture(), "fx/blood_sweep": sweep_texture(), "fx/blood_sweep_edge": sweep_edge_texture(),
            **{f"fx/blood_area_{a}": area_texture(a) for a in ARMAS}, "fx/blood_area_mace_wide": area_texture("mace", True)}


_G = "#7d6a48"
_PERTO = {"yaw": 24, "pitch": 20, "ppb": 60, "center": (0.0, 0.8, 0.0)}
_CHAO = {"yaw": 24, "pitch": 32, "ppb": 48, "center": (2.4, 0.3, 0)}
PREVIEW = {
    "blood_strike_arm": {"seed": 5, "view": _PERTO}, **{f"blood_strike_edge_{a}": {"seed": 5, "ground": _G, "view": _PERTO} for a in ARMAS},
    "blood_strike_sheet": {"seed": 5, "view": {"yaw": 24, "pitch": 28, "ppb": 50, "center": (1.8, 0.5, 0)}},
    "blood_strike_jet": {"seed": 5, "view": {"yaw": 24, "pitch": 28, "ppb": 50, "center": (1.8, 0.5, 0)}},
    "blood_strike_hit": {"seed": 5, "view": {**_PERTO, "center": (0, 0.2, 0)}},
    **{f"blood_strike_{a}": {"seed": 5, "ground": _G, "view": _CHAO} for a in ARMAS},
    "blood_strike_mace_wide": {"seed": 5, "ground": _G, "view": {**_CHAO, "ppb": 34}},
}
