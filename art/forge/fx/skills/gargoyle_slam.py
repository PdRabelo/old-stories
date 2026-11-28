"""Queda de torre da Gárgula de Torre (`tower_fall`, habilidade `ground_slam`): o chão levanta em anéis do ponto do
impacto. Não é skill (sem `skill()`): o JSON do mob aponta este efeito no campo `"fx"` do `ground_slam`
(`art/forge/mobs/tower_gargoyle.py`), e o Java o toca no impacto, virado para onde a gárgula olha.

Substitui o antigo `"shockwave"` (blocos falsos do servidor, apagados em 2026-11-27): aquele desenhava o chão com
entidades de bloco, sem a cor do bioma nem a variante da posição, e a grama saía diferente do chão em volta. Aqui a
camada `ground_wave` no modo anel desenha o modelo de verdade de cada bloco, como o Tremor.

Mesmos números do shockwave antigo: anéis até 3 blocos (a última coluna a ~3,75 do centro), um anel por tick, o
centro sobe 0,9 e a borda 45% disso; cada bloco sobe em 3 ticks, fica 5 e desce em 4. As lascas da cor do chão
substituem as partículas de bloco que cada coluna soltava. Poeira, fumaça, faíscas e sons do impacto seguem no JSON
do mob (`hit_particles`, `hit_sounds`).
"""
from __future__ import annotations

from forge.fx.v2 import Fx, disc

CONST = {
    "reach": 3.75,          # raio de fora (o anel 3 do antigo ia até 3,75)
    "speed": 1.0,           # blocos/tick: um anel por tick
    "height": 0.9,          # quanto o centro sobe
    "edge": 0.45,           # fração da altura na borda
    "rise": 3, "hold": 5, "fall": 4,   # ticks subindo, parado e descendo
}

CHIP = "oldstories:stone_chip"


def fx():
    return [slam()]


def slam():
    c = CONST
    life = c["rise"] + c["hold"] + c["fall"]
    up = round(c["rise"] / life, 4)
    top = round((c["rise"] + c["hold"]) / life, 4)
    f = Fx("gargoyle_slam", name="Gárgula: queda de torre", radius=c["reach"], length=4)
    f.ground_wave("anel", at=0, essential=True, mode="ring", speed=c["speed"], start=0.0, length=c["reach"],
                  search=2, life=life, rise=[[0, 0], [up, 1], [top, 1], [1, 0]], height=c["height"],
                  edge=c["edge"], jitter=0.15, tilt=0.12)
    f.particle("lascas", at=0, burst=40, sprite=CHIP, frames="random", shape=disc(c["reach"] - 0.25),
               offset=(0, 0.1, 0), life=(10, 16), dir="up", speed=(0.15, 0.28), spread=0.5, gravity=0.05,
               collide=True, size=[[0, 0.08], [1, 0.07]], size_var=0.35, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    return f


PREVIEW = {
    "gargoyle_slam": {"seed": 5, "view": {"yaw": 28, "pitch": 30, "ppb": 30, "center": (0.0, 0.4, 0.0)},
                      "ground": "#5f8f3a"},
}
