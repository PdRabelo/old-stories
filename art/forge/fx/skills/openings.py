"""O combo físico (docs/BALANCO_COMBATE.md 8): o estado Desequilibrado e o arremate que o cobra. Não é uma skill: as aberturas
(Investida, Golpe de Escudo, Arrastão, Arremesso, Avanço de Muralha, golpe pesado, Explosão Arcana, Linha de Ley) põem o estado, e os
arremates (Golpe Esmagador, Golpe de Sangue, Salto Esmagador, Linha de Ley, Enxame) o gastam.

- `unbalanced_mark` (preso ao corpo, pelo efeito de status): dois riscos âmbar tortos que balançam em volta da cintura. Lê-se de longe e
  não cobre o mob: diz "agora". A coroa vermelha da cabeça é do Provocado; aqui tudo fica na altura do corpo.
- `finisher_hit` (na face do alvo virada para quem bateu, junto com o acerto da skill): uma estrela de aço quente, um anel de ar em pé e as
  lascas que saem para trás do mob. Só física: serve ao aço e ao corte arcano.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, smooth, sphere
from forge.sound import Sound

from .shield_bash import AR, FAISCA

CONST = {"heavy": 50, "opens": 60, "finisher": 1.5, "spent": 8}
AMBAR, AMBAR_CLARO = "#e8a23a", "#ffd68a"


def fx():
    return [mark(), finish()]


def mark():
    f = Fx("unbalanced_mark", name="Desequilibrado", radius=1.0, length=34, sustain=(4, 24))
    #  dois aros tortos, um contra o outro: nenhum fica de pé, e o giro faz os dois balançarem
    for nome, eixo, alto, giro in (("a", (0.34, 1, 0.12), 1.0, 0.13), ("b", (-0.3, 1, -0.26), 0.82, -0.1)):
        comum = dict(form="cylinder", segments=28, rings=1, texture="oldstories:off_balance", repeat=(1, 1), spin=giro,
                     blend="emissive", axis=eixo, offset=(0, alto, 0), height=0.15)
        f.mesh(f"entra_{nome}", at=(0, 3), essential=True, radius=smooth([[0, 1.0], [1, 0.62]]), color=AMBAR_CLARO,
               alpha=smooth([[0, 0], [0.4, 1], [1, 1]]), **comum)
        f.mesh(f"fica_{nome}", at=(4, 23), essential=True, radius=0.62, color=AMBAR, alpha=0.95, **comum)
        f.mesh(f"some_{nome}", at=(24, 33), radius=[[0, 0.62], [1, 0.74]], color=AMBAR, alpha=smooth([[0, 0.95], [1, 0]]), **comum)
    return f


def finish():
    f = Fx("finisher_hit", name="Arremate", radius=1.3, length=12)
    f.light("estrela", at=(0, 3), texture="oldstories:finish_star", essential=True, depth=False,
            size=[[0, 1.8], [0.4, 3.0], [1, 2.4]], color="#ffc98a", alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    #  o ar em pé, de frente para quem bateu: pedaços soltos de um anel, cada um de um tamanho, que abrem e somem
    f.mesh("anel", at=(0, 4), form="cylinder", segments=40, rings=2, essential=True, axis=(1, 0.16, -0.1), height=0.3,
           radius=[[0, 0.35], [0.5, 1.05], [1, 1.25]], texture="oldstories:finish_ring", repeat=(1, 1), blend="translucent",
           color="#fbe9cd", alpha=smooth([[0, 0.95], [0.5, 0.6], [1, 0]]))
    f.particle("faiscas", at=0, burst=40, essential=True, shape=cone(62, 0.12), life=(6, 12), dir="away", speed=(0.2, 0.62),
               spread=0.08, **{**FAISCA, "drag": 0.87, "size": [[0, 0.1], [1, 0.03]]})
    #  três lascas grandes e brancas, as que se veem de longe
    f.particle("lascas", at=0, burst=7, essential=True, shape=cone(40, 0.1), life=(5, 8), dir="away", speed=(0.35, 0.6),
               spread=0.1, **{**FAISCA, "drag": 0.84, "size": [[0, 0.2], [1, 0.05]], "color": "#fff3dc"})
    f.particle("ar", at=0, burst=12, shape=sphere(0.3), life=(6, 10), dir="away", speed=(0.12, 0.26), drag=0.8,
               size=[[0, 0.12], [1, 0.42]], alpha=smooth([[0, 0.55], [1, 0]]), **AR)
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 2.2], [1, 0]], range=(4, 9), freq=10, roll=0.5)
    f.sound("som", at=0, sound="oldstories:fx.finisher_hit", volume=1.0, pitch_var=0.04, source="player")
    return f


def status_fx():
    return {"unbalanced": {"fx": "oldstories:unbalanced_mark"}}


def sounds():
    return [Sound("finisher_hit", "openings", kind="finish", variants=4, subtitle=("Golpe arremata", "Finishing blow lands"))]


# --- texturas -----------------------------------------------------------------------------------------------------------

def _arcos():
    """Dois riscos na volta do aro (64 px = a volta toda): cheios na cabeça, afinando em degraus até a cauda. Tons chapados."""
    px = np.zeros((8, 64, 4), np.uint8)
    for x0, comp in ((2, 25), (35, 21)):
        for i in range(comp):
            t = i / comp                                  # 0 na cauda, 1 na cabeça
            meia = 0.6 + 2.6 * t
            for y in range(8):
                dy = abs(y - 3.5)
                if dy <= meia:
                    tom = 255 if dy <= meia - 1.6 else 214
                    a = 255 if t > 0.22 else 150
                    px[y, (x0 + i) % 64] = (tom, tom, tom, a)
    return Image.fromarray(px)


def _estrela():
    """Estrela de impacto 32x32 (somada: preto onde é transparente): quatro pontas compridas, tortas, e quatro curtas."""
    n = 32
    y, x = np.mgrid[0:n, 0:n] - (n - 1) / 2
    v = np.zeros((n, n))
    for ang, comp, larg in ((12, 15.5, 1.7), (102, 11.5, 1.5), (192, 14.0, 1.7), (282, 12.5, 1.5),
                            (57, 7.0, 1.2), (147, 8.0, 1.2), (237, 6.5, 1.2), (327, 7.5, 1.2)):
        a = np.radians(ang)
        ao, de = x * np.cos(a) + y * np.sin(a), np.abs(-x * np.sin(a) + y * np.cos(a))
        t = np.clip(1 - ao / comp, 0, 1)
        v = np.maximum(v, np.where((ao >= 0) & (de <= larg * t + 0.2), 0.45 + 0.55 * t, 0))
    v = np.maximum(v, np.where(np.hypot(x, y) < 3.2, 1.0, 0))
    v = np.round(v * 5) / 5
    g = (v * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]))


def _anel():
    """O ar comprimido, aos pedaços: quatro arcos de tamanhos desiguais na volta de 64 px, cheios no meio e gastos nas pontas."""
    px = np.zeros((8, 64, 4), np.uint8)
    for x0, comp, base in ((3, 17, 7), (24, 7, 4), (36, 12, 6), (55, 5, 3)):
        for i in range(comp):
            meio = 1 - abs(2 * (i + 0.5) / comp - 1)
            alto = max(1, round(base * min(1, 0.35 + meio * 1.2)))
            for y in range(min(8, alto)):
                px[y, (x0 + i) % 64] = (255, 255, 255, (255, 235, 200, 160, 120, 80, 50, 30)[y])
    return Image.fromarray(px)


def world_textures():
    return {"fx/off_balance": _arcos(), "fx/finish_star": _estrela(), "fx/finish_ring": _anel()}


_G = "#7d6a48"
PREVIEW = {
    "unbalanced_mark": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 14, "ppb": 90, "center": (0, 0.95, 0)}},
    "finisher_hit": {"seed": 5, "ground": _G, "view": {"yaw": 40, "pitch": 12, "ppb": 80, "center": (0, 0.0, 0)}},
}
