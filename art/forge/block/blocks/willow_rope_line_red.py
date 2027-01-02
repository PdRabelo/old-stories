"""A corda da balsa (Vau): a `willow_rope_line` com um cordão vermelho torcido junto.

Quem torce é Sereveth, e o cordão vermelho é o jeito dela de achar o defeito: se ele parte, a corda sai do rio naquele dia. Só a corda da balsa
tem. O desenho, as voltas e o nó são os da irmã; muda o cordão, que aparece a cada 8 px, de bloco em bloco, sem pular na emenda.
"""
from forge.block.blocks import _rope as R

META = dict(name="Corda da Balsa", name_en="Ferry Rope", kind="beam", k=2, texture=128, sound="wool", collision=False, quantize="lab",
            desc="Corda de salgueiro com um cordão vermelho no meio. Enquanto ele está inteiro, a balsa atravessa.")

RED = [(62, 20, 20), (104, 32, 28), (146, 46, 36), (182, 66, 48), (210, 98, 70)]


def model(m, part):
    a = part in ("single", "end_a")
    b = part in ("single", "end_b")
    x0, x1 = -3.0 if a else -8.0, 3.0 if b else 8.0
    R.rope(m, "x", x0, x1, thread=RED)
    R.fibers(m, "x", x0, x1)
    if a:
        R.tie(m, "x", -8.0, -1, "_a")
        R.tail(m, "tail_a", -3.75, 6.5, 0.75, 4.5, tilt=22.5, thread=RED)
    if b:
        R.tie(m, "x", 8.0, 1, "_b")
    if part == "end_b":
        R.tail(m, "tail_b", 3.75, 6.5, 0.75, 3.5, tilt=-22.5, thread=RED)
