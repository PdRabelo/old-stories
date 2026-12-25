"""Piscar (`arcane_blink`): o Mago some e aparece alguns blocos adiante, no mesmo tick. No lugar de saída fica o corpo dele
feito de runas, que se desfaz em 0,4 s. Ficha: `art/forge/fichas/mago_lote.md`; família do Projétil Arcano.

Visual (`fx()`): recorte, fio e selo são luz somada; as runas soltas, translúcidas que brilham:
- `arcane_blink_out` (pontual, no lugar de saída, virado como o corpo estava): a silhueta. A forma `body` não serve: pontual, ela
  nasce numa caixa lisa alinhada ao mundo (`FxInstance.bodyPoint`), e presa ao jogador iria embora com ele. Aqui o corpo é um
  recorte virado para a câmera (`light`, lê de qualquer lado) com runas soltas nas seis partes do corpo, que dão o volume e sobem.
- `arcane_blink_path` (pontual, da saída, virado para o destino): o fio de runas. Raio de projeto 4 = a distância: o Java passa
  `radius` = blocos andados de verdade (4 a 8, ou menos se parou numa parede).
- `arcane_blink_in` (na chegada, do jogador): selo pequeno que abre e fecha, runas que se juntam no corpo, a borda da tela dele.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge.fx.skills import arcane_bolt as bolt
from forge.fx.skills.arcane_barrier import FLASH, GLASS, GLOW_RIM, PALE, SOFT, _strokes_at
from forge.fx.v2 import Fx, body_skin, column, line, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    #  por rank
    "distance": [4, 5, 6, 7, 8],        # blocos
    "mana": [40, 36, 32, 28, 25],
    "cooldown": [400, 360, 320, 280, 240],
    "through_rank": 3,                  # daqui em diante atravessa mobs
    "charges_rank": 5,                  # 2 cargas
    #  ticks (0 = o teleporte: os três efeitos tocam nele)
    "ghost": 8,                         # a silhueta se desfaz em 0,4 s
    "path_length": 4.0,                 # raio de projeto do fio (rank 1); o Java passa a distância de verdade
    "path_height": 0.95,                # o Java nasce o fio a esta altura dos pés (o efeito não a soma: cresceria com o raio)
    "path_ticks": 7,
    "seal_radius": 0.85,
    "seal_ticks": 9,
    "edge_ticks": 3,                    # a borda da tela de quem usa
    "in_sound": 2,                      # o som da chegada, logo depois do da saída
}
HOT, LILAC, VIOLET, DEEP = bolt.HOT, bolt.LILAC, bolt.VIOLET, bolt.DEEP
SHARD, MOTE, GLOW = bolt.SHARD, bolt.MOTE, "oldstories:fx_glow"
GHOST = "oldstories:blink_ghost_"           # 0 inteiro, 1 roído, 2 restos
THREAD = "oldstories:blink_thread"
SEAL = "oldstories:blink_seal"


# ================================================================================================== efeitos


def fx():
    return [out(), path(), arrive()]


#  (parte, forma, deslocamento, quantas runas): o corpo de 1,88 bloco; +X é a frente dele, +Z a direita
PARTS = (
    ("cabeca", sphere(0.2), (0, 1.62, 0), 8),
    ("tronco_d", column(0.13, 0.62), (0, 0.76, 0.12), 7),
    ("tronco_e", column(0.13, 0.62), (0, 0.76, -0.12), 7),
    ("braco_d", column(0.08, 0.62), (0, 0.76, 0.4), 7),
    ("braco_e", column(0.08, 0.62), (0, 0.76, -0.4), 7),
    ("perna_d", column(0.1, 0.68), (0, 0.04, 0.15), 7),
    ("perna_e", column(0.1, 0.68), (0, 0.04, -0.15), 7),
)


def out():
    c = CONST
    n = c["ghost"]
    f = Fx("arcane_blink_out", name="Piscar: a silhueta", radius=1.0, length=n + 1)
    #  três recortes, um depois do outro, cada um mais roído (a camada ainda vale no tick seguinte ao `to`: as pontas somam 1)
    for i, (a, b, al) in enumerate(((0, 2, (1.0, 0.45)), (3, 4, (0.55, 0.4)), (5, n - 1, (0.5, 0.0)))):
        f.light(f"corpo_{i}", at=(a, b), essential=True, texture=f"{GHOST}{i}", size=2.1, offset=(0, 0.96 + 0.03 * i, 0),
                color=[[0, "#ffffff"], [1, "#e2d0ff"]] if i == 0 else "#e2d0ff", alpha=[[0, al[0]], [1, al[1]]])
    for nome, forma, off, q in PARTS:           # paradas no começo; a gravidade ao contrário as leva cada vez mais depressa
        f.particle(nome, at=0, burst=q, essential=nome in ("cabeca", "tronco_d", "tronco_e"), sprite=MOTE, frames="random", bright=True, shape=forma, offset=off, life=(n - 1, n + 3), gravity=-0.011,
                   turbulence={"strength": 0.012, "scale": 0.8, "speed": 0.1}, spin=(-0.05, 0.05), roll=False,
                   size=[[0, 0.085], [0.6, 0.08], [1, 0.04]], size_var=0.25, color=[[0, PALE], [1, SOFT]],
                   alpha=smooth([[0, 0.05], [0.4, 0.9], [0.7, 0.85], [1, 0]]))
    f.particle("vazio", at=0, burst=16, sprite=SHARD, frames="random", bright=True,
               shape=column(0.75, 1.7, inner=0.55), offset=(0, 0.1, 0), life=(3, 5), dir="in", speed=(0.12, 0.17),
               size=[[0, 0.06], [1, 0.03]], color=FLASH, alpha=[[0, 0.8], [1, 0.2]])
    f.sound("som_saida", at=0, sound="oldstories:fx.arcane_blink_out", volume=0.7, pitch_var=0.04)
    return f


def path():
    c = CONST
    n, D = c["path_ticks"], c["path_length"]
    f = Fx("arcane_blink_path", name="Piscar: o fio", radius=D, length=n + 1)
    #  um tubo achatado cujo topo cai para a frente a distância inteira: o fio corre deitado da saída à chegada
    f.mesh("fio", at=(0, n), essential=True, form="cylinder", segments=6, rings=20, radius=[[0, 0.01], [0.3, 0.007], [1, 0.003]],
           height=0.012, lean=(D, 0), texture=THREAD, repeat=(1, 1), blend="additive", bright=True,
           color=[[0, HOT], [0.15, PALE], [1, SOFT]], alpha=smooth([[0, 1], [0.4, 0.85], [1, 0]]), fade=(0.05, 0.1))
    f.particle("runas", at=0, burst=11, essential=True, sprite=MOTE, frames="random", bright=True,
               shape=line(D * 0.86), offset=(D * 0.5, 0, 0), life=(n - 1, n + 3), dir="forward", speed=(0.02, 0.05), roll=False,
               gravity=-0.002, size=[[0, 0.09], [1, 0.06]], size_var=0.35, turbulence={"strength": 0.01, "scale": 0.6, "speed": 0.1}, color=FLASH,
               alpha=smooth([[0, 1], [0.5, 0.85], [1, 0]]))
    f.particle("lascas", at=0, burst=16, sprite=SHARD, frames="random", bright=True, shape=line(D * 0.8),
               offset=(D * 0.5, 0, 0), life=(5, 8), dir="forward", speed=(0.08, 0.2), drag=0.9, spread=0.015,
               spin=(-0.3, 0.3), size=[[0, 0.055], [1, 0.02]], color=FLASH, alpha=[[0, 0.9], [1, 0]])
    return f


def arrive():
    c = CONST
    n, r = c["seal_ticks"], c["seal_radius"]
    f = Fx("arcane_blink_in", name="Piscar: a chegada", radius=r, length=n + 1)
    f.decal("selo", at=(0, n), essential=True, radius=smooth([[0, 0.3], [0.25, 1.0], [0.6, 1.0], [1, 0.05]]),
            edge={"noise": 0.0, "soft": 0.05}, rim={"width": 0.1, "color": GLOW_RIM}, subdiv=6,
            passes=[{"texture": SEAL, "map": "local", "tile": 1.0, "spin": 0.12, "blend": "additive", "color": [[0, HOT], [0.15, "#dcc6ff"], [1, "#dcc6ff"]],
                     "rim": "tint", "alpha": smooth([[0, 1], [0.7, 0.95], [1, 0.4]])}])
    f.particle("juntam", at=0, burst=22, sprite=MOTE, frames="random", bright=True,
               shape=column(0.75, 1.6, inner=0.6), offset=(0, 0.15, 0), life=(4, 5), dir="in", speed=(0.09, 0.12),
               roll=False, own_view=False, size=[[0, 0.1], [1, 0.05]], color=FLASH,
               alpha=smooth([[0, 0.5], [0.5, 1], [1, 0]]))
    f.particle("pele", at=(1, 3), rate=7, sprite=MOTE, frames="random", bright=True, shape=body_skin(),
               life=(3, 5), roll=False, own_view=False, size=[[0, 0.1], [1, 0.05]], color=FLASH,
               alpha=[[0, 0.95], [1, 0]])
    f.particle("lascas_pes", at=n - 3, burst=9, sprite=SHARD, frames="random", bright=True, shape=ring(0.3),
               offset=(0, 0.05, 0), life=(6, 9), dir="up", speed=(0.05, 0.12), drag=0.92, spin=(-0.3, 0.3),
               size=[[0, 0.06], [1, 0.02]], color=FLASH, alpha=[[0, 0.9], [1, 0]])
    f.screen("borda", at=(0, c["edge_ticks"] - 1), own_only=True, color=LILAC, vignette=1.0,
             texture="oldstories:screen_vignette", alpha=[[0, 0.5], [1, 0.2]])
    f.sound("som_chegada", at=c["in_sound"], sound="oldstories:fx.arcane_blink_in", volume=0.55, pitch_var=0.04)
    return f


def skill():
    from forge.fx.skills import _mage_skills
    return _mage_skills.arcane_blink(CONST)


SOM_B = {"dust": 0.8, "air": 0.3}        # o candidato B: menos ar, mais poeira de runas (só na prévia; o build usa o A)


def sounds(**som):
    """Um gesto em dois sons: o sopro que arranca e sobe, e o resto dele que pousa `in_sound` ticks depois."""
    return [
        Sound("arcane_blink_out", "blink", kind="out", variants=3, gain_db=-2.0,
              subtitle=("Piscar", "Blink"), **som),
        Sound("arcane_blink_in", "blink", kind="in", variants=3, gain_db=-3.0,
              subtitle=("Mago reaparece", "Mage reappears"), **som),
    ]


_VIEW = {"yaw": 60, "pitch": 14, "ppb": 110, "center": (0.0, 0.95, 0.0)}
PREVIEW = {
    "arcane_blink_out": {"seed": 5, "view": _VIEW, "ground": "#6f8a4a"},
    "arcane_blink_path": {"seed": 5, "view": {"yaw": 24, "pitch": 26, "ppb": 60, "center": (2.0, 0.0, 0.0)}, "ground": "#6f8a4a"},
    "arcane_blink_in": {"seed": 5, "view": {"yaw": 40, "pitch": 24, "ppb": 100, "center": (0.0, 0.8, 0.0)}, "ground": "#6f8a4a"},
}


# ================================================================================================== texturas


def _blur(v, r):
    return np.asarray(Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),
                      np.float32) / 255.0


#  as partes do corpo de frente, em pixels do modelo num quadro de 36: (centro da ponta de cima, largura, comprimento, giro em
#  graus). Braços e pernas um pouco abertos e o cajado na mão: em pose reta o recorte lia como uma cruz.
BODY = [((18, 1.6), 8, 8, 0), ((18, 9.8), 8, 12, 0), ((12.6, 10), 4, 12, 16), ((23.4, 10), 4, 12, -20),
        ((15.8, 21.4), 4, 12.4, 6), ((20.2, 21.4), 4, 12.4, -6)]
STAFF = ((30.6, 3.0), (27.2, 33.5))


def ghost_textures(n=192, seed=17):
    """O corpo em runas (aditivo): contorno aceso, véu lilás ralo e runas empilhadas dentro; três estados, roído de baixo
    para cima."""
    rng = np.random.default_rng(seed)
    S = n * 3
    k = S / 36
    fill, joint, runes = (Image.new("L", (S, S), 0) for _ in range(3))
    df, dj = ImageDraw.Draw(fill), ImageDraw.Draw(joint)
    for (x, y), w, h, ang in BODY:
        a = math.radians(ang)
        at = lambda u, v: ((x + u * math.cos(a) - v * math.sin(a)) * k, (y + u * math.sin(a) + v * math.cos(a)) * k)
        q = [at(-w / 2, 0), at(w / 2, 0), at(w / 2, h), at(-w / 2, h)]
        df.polygon(q, fill=255)
        dj.line([*q, q[0]], fill=80, width=max(1, int(k * 0.12)))
        cols, rows = max(1, round(w / 4)), max(1, round(h / 3.9))
        for i in range(cols):                               # runas em fileiras, tamanhos e giros desiguais
            for j in range(rows):
                cx, cy = at(-w / 2 + (i + 0.5) * w / cols, (j + 0.5) * h / rows)
                _strokes_at(runes, cx + rng.uniform(-4, 4), cy + rng.uniform(-4, 4), int(k * rng.uniform(2.5, 3.4)),
                            int(rng.integers(4)), -ang + rng.uniform(-18, 18), 0.12)
    (x0, y0), (x1, y1) = STAFF
    df.line([(x0 * k, y0 * k), (x1 * k, y1 * k)], fill=255, width=int(k * 1.1))
    df.polygon([(x0 * k, (y0 - 2.8) * k), ((x0 + 1.7) * k, (y0 + 0.3) * k), (x0 * k, (y0 + 3) * k), ((x0 - 1.7) * k, (y0 + 0.3) * k)],
               fill=255)
    big = np.asarray(fill)
    thin = np.asarray(fill.filter(ImageFilter.MinFilter(2 * int(k * 0.14) + 1)))
    edge = Image.fromarray(np.maximum(np.asarray(joint), np.where((big > 0) & (thin == 0), 255, 0)).astype(np.uint8))
    down = lambda im: np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255.0
    f_, e_, r_ = down(fill), down(edge), down(runes)
    y, x = np.mgrid[0:n, 0:n]
    cells = rng.uniform(0, 1, (18, 18))                     # o que some primeiro: pedaços, e os pés antes da cabeça
    order = 0.6 * cells[y * 18 // n, x * 18 // n] + 0.4 * (1 - y / n)
    out = {}
    for i, lim in enumerate((-1, 0.36, 0.56)):
        keep = (order > lim).astype(np.float32)
        core = np.maximum(e_ * (0.8, 0.6, 0.3)[i], r_ * 0.4) * keep
        halo = np.clip(f_ * keep * (0.42, 0.32, 0.14)[i] + r_ * keep * 0.6 + _blur(np.maximum(e_, r_) * keep, 3) * 0.6, 0, 1)
        out[f"fx/blink_ghost_{i}"] = bolt._additive(core, (1.0, 0.97, 1.0), GLASS, halo)
    return out


def thread_texture(w=24, h=128):
    """O fio (u em volta do tubo, v no comprimento): claro, com falhas e nós desiguais."""
    rng = np.random.default_rng(9)
    v = np.interp(np.arange(h), np.linspace(0, h, 24), rng.uniform(0.35, 1.0, 24))
    a = np.repeat(v[:, None], w, 1)
    return bolt._additive(a * 0.45, (1.0, 0.96, 1.0), GLASS, a * 0.9)


def seal_texture(n=192):
    """O selo da chegada: aro grosso, aro fino, seis runas entre eles e a runa do Projétil no meio."""
    S = n * 3
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    c = S / 2
    for fr, w in ((0.94, 0.034), (0.58, 0.02)):
        d.ellipse((c - c * fr, c - c * fr, c + c * fr, c + c * fr), outline=255, width=int(w * S))
    for k in range(6):
        a = k * math.tau / 6
        _strokes_at(im, c + math.cos(a) * c * 0.765, c + math.sin(a) * c * 0.765, int(S * 0.13), k % 4, -math.degrees(a) - 90, 0.17)
    m = (bolt._strokes(int(S * 0.42), bolt.RUNE_BOLT, 0.09, scale=2) * 255).astype(np.uint8)
    o = int(c - S * 0.21)
    im.paste(255, (o, o), Image.fromarray(m))
    v = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255.0
    return bolt._additive(v * 0.5, (1.0, 0.97, 1.0), GLASS, np.clip(v + _blur(v, 3) * 1.3, 0, 1))


def textures():
    return {"rune_shard": bolt.shard_frames(), "rune_mote": bolt.mote_frames()}


def world_textures():
    return {**ghost_textures(), "fx/blink_thread": thread_texture(), "fx/blink_seal": seal_texture()}
