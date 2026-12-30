"""Os estados que as armas deixam no corpo do alvo (docs/COMBATE_CORPO_A_CORPO.md 6). Não é uma skill: quem põe é o golpe
(`combat.melee.WeaponEffects`). O corpo conta o que o mob tem; nada de ícone emoldurado em cima dele (usuário, 2026-12-30).

- Atordoado: `stunned_swirl`, um tornadinho rodando em cima da cabeça, da família do Redemoinho do Mago.
- Sangrando: `bleeding_body`, gotas que escorrem da pele e caem, e manchas de sangue no corpo (`tint.dirt`, como a lama).
- Armadura rachada: o único com ícone, solto e sem moldura (`"icon": true`): a couraça partida de `mob_effect/armor_crack.png`.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.skills import whirlwind
from forge.fx.skills import wind_blade as wind
from forge.fx.skills.tornado import _quant, _rgba
from forge.fx.v2 import Fx, smooth
from forge.fx.v2.api import body_skin

BLOOD = "oldstories:blood_drip"


def fx():
    return [swirl(), bleeding()]


def swirl():
    """Um Redemoinho do tamanho de um chapéu: a mesma família de correntes finas que afinam nas pontas, em duas espirais encaixadas, a de
    dentro mais rápida. A primeira versão era uma fita grossa e bege, com degraus: lia como bandagem rasgada."""
    f = Fx("stunned_swirl", name="Atordoado", radius=1.0, length=32, sustain=(4, 24))
    #  o pé fica logo acima da cabeça de quem tem 1,8. `depth`: as nuvens do céu não passam por cima. `flat`: o ar claro continua claro
    comum = dict(form="funnel", rings=14, segments=32, offset=(0, 1.86, 0), blend="translucent", bright=True, depth=True, flat=True,
                 sway={"amp": 0.05, "freq": 0.4, "speed": 0.16})
    for nome, perfil, giro, textura, cor, forca in (
            ("miolo", smooth([[0, 0.06], [0.4, 0.16], [1, 0.55]]), 0.62, "oldstories:stun_core", wind.AIR, 0.85),
            ("fora", smooth([[0, 0.16], [0.3, 0.3], [1, 1]]), 0.42, "oldstories:stun_swirl", wind.WHITE, 1.0)):
        kw = dict(essential=True, profile=perfil, spin=giro, texture=textura, color=cor, fade=(0.04, 0.12), **comum)
        f.mesh(f"entra_{nome}", at=(0, 3), radius=smooth([[0, 0.12], [1, 0.34]]), height=smooth([[0, 0.15], [1, 0.6]]),
               alpha=smooth([[0, 0], [0.6, forca], [1, forca]]), **kw)
        f.mesh(f"fica_{nome}", at=(4, 23), radius=0.34, height=0.6, alpha=forca, **kw)
        f.mesh(f"some_{nome}", at=(24, 31), radius=smooth([[0, 0.34], [1, 0.46]]), height=smooth([[0, 0.6], [1, 0.75]]),
               alpha=smooth([[0, forca], [1, 0]]), **kw)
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

def _correntes(w, h, seed, quantas):
    """As correntes do Redemoinho (`whirlwind._bands`), mais cheias: no tamanho de um chapéu as finas somem."""
    corpo, fio = whirlwind._bands(w, h, quantas, seed)
    a = _quant(np.clip(np.maximum(corpo * 1.3, fio), 0, 1), 9)
    v = 226 + 29 * np.clip(corpo * 1.2, 0, 1)
    return _rgba(np.dstack([v, v, v * 0.985]), a)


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
    return {"fx/stun_swirl": _correntes(96, 48, 17, 3), "fx/stun_core": _correntes(64, 48, 23, 2)}


_G = "#7d6a48"
PREVIEW = {
    "stunned_swirl": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 10, "ppb": 200, "center": (0, 2.1, 0)}},
    "bleeding_body": {"seed": 5, "view": {"height": 0.9}, "radius": 1.0},
}
