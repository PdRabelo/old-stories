"""Coluna de tora escura (lote C2, caso de teste do `pillar` + `log`): a mesma tora da viga, em pé; a base tem
o pé mais largo (casca que abre 1 px, como raiz cortada) e o topo mostra os anéis. Empilhada, o meio é só
casca.
"""
from forge.block import parts as P

META = dict(name="Coluna de Tora Escura", name_en="Dark Log Post", kind="pillar", waterlog=True, sound="wood",
            desc="Tora de carvalho escuro em pé. Pé alargado e topo com anéis.")

R = 6.0


def model(m, part):
    foot = part in ("single", "base")
    top = part in ("single", "top")
    y0 = 2.0 if foot else 0.0
    P.log(m, "root", "log", y0, 16.0, "y", center=(0.0, 0.0), r=R, end_a=False, end_b=top)
    if foot:
        P.log(m, "root", "foot", 0.0, y0, "y", center=(0.0, 0.0), r=R + 1, rings=None, end_a=False, end_b=False)
