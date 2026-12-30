"""Corda de casca de salgueiro esticada: atravessa a rua da cordoaria, faz o varal e amarra a balsa.

Desenhada ao longo do X, reta, com o centro em y = 8 em todas as partes. `middle` emenda em x = -8 e x = 8; `end_a` e
`end_b` têm as voltas e o nó encostados no poste ou na parede (x = -8 e x = 8) e um rabicho pendendo; `single` tem as
duas amarrações e um rabicho só. A irmã em pé é `willow_rope`; o desenho comum mora em `_rope.py`.
"""
from forge.block.blocks import _rope as R

META = dict(name="Corda de salgueiro esticada", name_en="Taut willow rope", kind="beam", k=2, texture=128, sound="wool", collision=False,
            desc="Corda torcida de casca de salgueiro, esticada entre dois apoios.")


def model(m, part):
    a = part in ("single", "end_a")
    b = part in ("single", "end_b")
    x0 = -3.0 if a else -8.0
    x1 = 3.0 if b else 8.0
    R.rope(m, "x", x0, x1)
    R.fibers(m, "x", x0, x1)
    if a:
        R.tie(m, "x", -8.0, -1, "_a")
        R.tail(m, "tail_a", -3.75, 6.5, 0.75, 4.5, tilt=22.5)
    if b:
        R.tie(m, "x", 8.0, 1, "_b")
    if part == "end_b":                      # na sozinha, dois rabichos iguais viram as pernas de um bicho
        R.tail(m, "tail_b", 3.75, 6.5, 0.75, 3.5, tilt=-22.5)
