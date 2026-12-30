"""Os estados que as armas deixam no corpo do alvo (docs/COMBATE_CORPO_A_CORPO.md 6). Não é uma skill: quem põe é o golpe
(`combat.melee.WeaponEffects`). O corpo conta o que o mob tem; nada de ícone emoldurado em cima dele (usuário, 2026-12-30).

- Atordoado: `stunned_swirl`, um tornadinho torto rodando em cima da cabeça. Creme, para não virar o âmbar do Desequilibrado (cintura),
  o vermelho do Provocado (coroa) nem o ar esverdeado do No ar (pés).
- Sangrando: `bleeding_body`, gotas que escorrem da pele e caem, e manchas de sangue no corpo (`tint.dirt`, como a lama).
- Armadura rachada: o único com ícone, solto e sem moldura (`"icon": true`): a couraça partida de `mob_effect/armor_crack.png`.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, smooth
from forge.fx.v2.api import body_skin

BLOOD = "oldstories:blood_drip"
CREME = "#fff4d6"


def fx():
    return [swirl(), bleeding()]


def swirl():
    f = Fx("stunned_swirl", name="Atordoado", radius=1.0, length=32, sustain=(4, 24))
    #  o pé do funil fica um palmo acima da cabeça de quem tem 1,8; o balanço é do funil inteiro, como pião perdendo a força
    comum = dict(form="funnel", segments=20, rings=9, texture="oldstories:stun_swirl", repeat=(1, 1), spin=-0.42, blend="translucent",
                 bright=True, depth=True,                       # sem profundidade, as nuvens do jogo são pintadas por cima dele
                 color=CREME, offset=(0, 1.92, 0), profile=[[0, 0.2], [0.25, 0.36], [0.6, 0.66], [1, 1.0]], lean=(0.1, 0.05),
                 sway={"amp": 0.07, "freq": 1.1, "speed": 0.22})
    f.mesh("entra", at=(0, 3), essential=True, radius=smooth([[0, 0.12], [1, 0.27]]), height=smooth([[0, 0.12], [1, 0.52]]),
           alpha=smooth([[0, 0], [0.5, 1], [1, 1]]), **comum)
    f.mesh("fica", at=(4, 23), essential=True, radius=0.27, height=0.52, alpha=1.0, **comum)
    f.mesh("some", at=(24, 31), radius=smooth([[0, 0.27], [1, 0.4]]), height=smooth([[0, 0.52], [1, 0.34]]),
           alpha=smooth([[0, 1], [1, 0]]), **comum)
    return f


def bleeding():
    f = Fx("bleeding_body", name="Sangrando (corpo)", radius=1.0, length=24, sustain=(0, 20))
    #  escorre pela pele antes de cair, como a gota do Molhado; um pouco mais e mais grossa, porque é ferida
    f.particle("gotas", at=(0, 19), rate=0.3, essential=True, sprite=BLOOD, frames="random", shape=body_skin(top=0.8), dir="away",
               speed=(0.004, 0.012), life=(20, 30), gravity=0.009, collide=True, size=[[0, 0.035], [0.25, 0.065], [1, 0.055]],
               size_var=0.25, color="#ffffff", alpha=[[0, 0], [0.12, 1], [0.85, 1], [1, 0]])
    return f


def status_fx():
    return {
        "stunned": {"fx": "oldstories:stunned_swirl", "head": True},
        "bleeding": {"tint": {"color": "#7a0d12", "alpha": 0.9, "below": 0.8, "fade": 0.1, "dirt": 0.29, "film": 0.0},
                     "fx": "oldstories:bleeding_body"},
        "armor_crack": {"icon": True},
    }


# --- texturas -----------------------------------------------------------------------------------------------------------

def _fita(w=32, h=15, voltas=3.0, grossa=3.1):
    """A fita que sobe em espiral (32 px = a volta do funil): três voltas do pé à boca, luz em cima e sombra embaixo, afinando na ponta de
    cima. Entre elas não há nada: com um véu ralo o funil lia como taça de vidro."""
    px = np.zeros((h, w, 4), np.uint8)
    passo = h / voltas                                      # altura de uma volta, em px
    for y in range(h):
        for x in range(w):
            alto = h - 1 - y                                # 0 no pé
            d = (alto - x / w * passo) % passo              # quanto acima da beirada de baixo da fita
            subiu = (alto - d) / passo                      # em que volta da fita este ponto está
            if d < grossa * min(1.0, (voltas - subiu) * 1.6):
                tom = 158 if d < 1.0 else 255 if d >= 2.0 else 216
                px[y, x] = (tom, tom, tom, 255)
    return Image.fromarray(px)


def _gotas(s=8):
    """Gota de sangue: a forma da gota d'água, opaca e escura, com um ponto de luz."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for estica in (1.0, 1.3):
        cy, r = s * 0.62, 2.1
        corpo = ((x - s / 2) / r) ** 2 + ((y - cy) / (r * estica)) ** 2 <= 1
        ponta = (np.abs(x - s / 2) < (y - (cy - r * estica * 2.1)) * 0.55) & (y < cy)
        px = np.zeros((s, s, 4), np.uint8)
        px[corpo | ponta] = (138, 14, 20, 255)
        px[(corpo | ponta) & (x > s / 2) & (y > cy)] = (92, 8, 16, 255)
        px[(corpo | ponta) & (x < s / 2) & (y < cy) & (y > cy - 2)] = (206, 52, 48, 255)
        out.append(Image.fromarray(px))
    return out


def textures():
    return {"blood_drip": _gotas()}


def world_textures():
    return {"fx/stun_swirl": _fita()}


_G = "#7d6a48"
PREVIEW = {
    "stunned_swirl": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 10, "ppb": 200, "center": (0, 2.1, 0)}},
    "bleeding_body": {"seed": 5, "view": {"height": 0.9}, "radius": 1.0},
}
