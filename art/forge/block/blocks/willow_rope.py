"""Corda de casca de salgueiro em pé: o que a vila do Vau trança e usa em tudo (achados na árvore, balsa, varal).

Partes: `middle` é só corda e emenda em y = 0 e y = 16; `top` tem as voltas e o nó encostados em y = 16 (galho, viga ou
folha em cima); `base` afina de 2,5 para 1 px e chega reta a y = 0, onde começa o cordão do que estiver pendurado no
bloco de baixo; `single` é presa em cima e acaba numa borla desfiada perto de y = 3. A irmã deitada é `willow_rope_line`; o
desenho comum mora em `_rope.py`.
"""
from forge.block.blocks import _rope as R

META = dict(name="Corda de salgueiro", name_en="Willow rope", kind="pillar", k=2, texture=128, sound="wool", collision=False,
            desc="Corda torcida de casca de salgueiro. Pende de galho, viga ou folha.")


def model(m, part):
    top = part in ("single", "top")
    y1 = 11.0 if top else 16.0
    if top:
        R.tie(m, "y", 16.0, 1)
        R.tail(m, "tail", 1.75, 12.5, 0.5, 4.0, tilt=22.5)
    if part in ("middle", "top"):
        R.rope(m, "y", 0.0, y1)
        R.fibers(m, "y", 0.0, y1)
    elif part == "base":
        R.rope(m, "y", 8.0, 16.0)
        R.rope(m, "y", 3.0, 8.0, name="thin", w=2.0)
        m.box("root", "cord", (-0.5, 0.0, -0.5), (0.5, 3.0, 0.5), R.twist("y"))
    else:
        R.rope(m, "y", 7.0, y1)
        m.box("root", "whip", (-1.5, 6.0, -1.5), (1.5, 7.0, 1.5), R.turns("y", 1.0, 6.0))
        m.box("root", "tuft", (-1.25, 3.0, -1.25), (1.25, 6.0, 1.25), R.twist("y", fray=(5.0, 2.5)))
        for i, (rx, rz) in enumerate(((22.5, 0), (-22.5, 0), (0, 22.5), (0, -22.5))):
            m.box("root", f"lock{i}", (-0.5, 3.0, -0.5), (0.5, 6.5, 0.5), R.twist("y", dim=i % 2, fray=(4.5, 2.5)),
                  pivot=(0, 6.5, 0), rot=(rx, 0, rz))
