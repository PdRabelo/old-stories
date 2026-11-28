"""Viga de tora cheia: a tora escura (`dark_log_beam`) com 16 px de diâmetro em vez de 12, então toras
empilhadas se tocam e não deixam fresta para enxergar o interior. A seção é um octógono com as quinas
chanfradas (sulco em V entre toras, profundidade sem aspecto quadrado); a ponta mostra os anéis.
"""
from forge.block import parts as P

META = dict(name="Viga de tora cheia", name_en="Full log beam", kind="beam", sound="wood",
            desc="Tora de carvalho escuro deitada, ocupando o bloco inteiro. Ponta com anéis.")

R = 8.0
PROFILE = [(3, 8), (5, 7), (7, 5), (8, 3)]   # círculo de 16 px em degraus


def model(m, part):
    P.log(m, "root", "log", -8.0, 8.0, "x", center=(8.0, 0.0), r=R, profile=PROFILE,
          end_a=part in ("single", "end_a"), end_b=part in ("single", "end_b"))
