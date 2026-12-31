"""Quanta variedade de material uma obra tem, contra o que o usuário já aprovou. É pergunta, não porteiro.

A conta é a entropia dos blocos à vista e fora d'água, em bits: 1 bit = dois blocos meio a meio; 4 bits = o equivalente a 16 em
partes iguais. As onze construções aprovadas do `ensaio` ficam entre 3,0 e 4,6. O cais que o usuário chamou de "extremamente básico,
feio" tinha 2,5. Um só exemplo ruim não prova a regra: ela serve para olhar de novo o que ficou abaixo do piso.

O que foi testado e **não** separa o bom do ruim (31/12/2026): a parte de peças que não são cubo inteiro. O santuário afundado, a
obra mais elogiada, tem 19%, e o cais reprovado tinha 17%. Também não separam o recorte da silhueta em duas escalas nem as faces
expostas por bloco. Pôr um material a mais só para subir o número é o contrário do que a conta pede.
"""

from __future__ import annotations

import math
from collections import Counter

from osw.build.shapes import is_full

from .inspetor import PLANTAS

PISO = 3.0
NATURAL = {"grass_block", "dirt", "stone", "gravel", "mud", "sand", "coarse_dirt", "podzol", "moss_block", "rooted_dirt", "dirt_path",
           "farmland", "packed_mud", "water", "air", "light"}
LADOS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def medir(o) -> dict:
    nivel, agua = getattr(o, "nivel_agua", None), getattr(o, "agua", None) or set()
    b = {p: s for p, s in o.b.items() if (c := s.name.removeprefix("minecraft:")) not in NATURAL and c not in PLANTAS}
    abre = lambda q: q not in b or not is_full(b[q])
    vis = [p for p in b if (nivel is None or p[1] > nivel or (p[0], p[2]) not in agua) and any(abre((p[0] + i, p[1] + j, p[2] + k)) for i, j, k in LADOS)]
    if not vis:
        return dict(blocos=0, materiais=0.0)
    conta = Counter(b[p].name for p in vis)
    bits = -sum(n / len(vis) * math.log2(n / len(vis)) for n in conta.values())
    return dict(blocos=len(vis), materiais=round(bits, 2))


def linha(o) -> str:
    m = medir(o)
    if m["blocos"] < 40:
        return ""                                    # um banco ou uma placa não têm como ter dez materiais
    return f"variedade de material: {m['materiais']:.1f} bits (aprovadas: 3,0 a 4,6)".replace(".", ",") + (". Abaixo do que já foi aprovado: olhe de novo" if m["materiais"] < PISO else "")
