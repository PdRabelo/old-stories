"""Viga de tora escura (lote C2, caso de teste do `beam` + `log` + `end_grain`): tora de carvalho escuro de
12 px deitada; a ponta mostra os anéis com aro de casca e é arredondada (os lados param 1 px antes); o
meio é só casca, então uma viga longa lê como UMA tora.

Receita (RECEITAS.md, "coluna e viga"): a ponta é o detalhe (anéis claros contra casca escura); o meio não
tem nada que repita a cada bloco.
"""
from forge.block import parts as P

META = dict(name="Viga de tora escura", name_en="Dark log beam", kind="beam", sound="wood",
            desc="Tora de carvalho escuro deitada. Ponta com anéis.")

R = 6.0


def model(m, part):
    P.log(m, "root", "log", -8.0, 8.0, "x", center=(8.0, 0.0), r=R,
          end_a=part in ("single", "end_a"), end_b=part in ("single", "end_b"))
