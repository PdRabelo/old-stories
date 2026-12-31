"""Coluna de tora cheia: a mesma tora da viga, em pé, com 16 px de diâmetro. Sem pé alargado (passaria do
bloco e abriria vão ao empilhar); só o topo mostra os anéis.
"""
from forge.block import parts as P

META = dict(name="Coluna de Tora Cheia", name_en="Full Log Post", kind="pillar", waterlog=True, sound="wood",
            desc="Tora de carvalho escuro em pé, ocupando o bloco inteiro. Topo com anéis.")

R = 8.0
PROFILE = [(3, 8), (5, 7), (7, 5), (8, 3)]   # círculo de 16 px em degraus


def model(m, part):
    top = part in ("single", "top")
    P.log(m, "root", "log", 0.0, 16.0, "y", center=(0.0, 0.0), r=R, profile=PROFILE, end_a=False, end_b=top)
