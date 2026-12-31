"""Onde o cajado cai na tela de quem conjura, em 1ª pessoa (lente 70, 16:9), sem abrir o jogo.

    python -m forge.melee.olho          (da pasta art/)

Para cada gesto e tick: (x, y) da tela no punho, no meio e na cabeça da haste; 0 = a mira, ±1 = a borda, "fora" = atrás do olho. Um gesto
que fica parado (os `_cast`) precisa do meio e da cabeça entre -1 e 1; na soltura, basta a cabeça passar pela tela."""
import json
import math

import numpy as np

from . import golpe as G, previa as P, rig
from .golpes import staff

OLHO = np.array([0.0, 1.62, 0.0])


def tela(p, lente=70.0, aspecto=16 / 9):
    x, y, z = np.asarray(p) - OLHO
    if z > -0.05:
        return None
    k = math.tan(math.radians(lente / 2))
    return x / -z / k / aspecto, y / -z / k


def main():
    P.configurar(staff.ITENS)
    dados = json.loads((G.SAIDA / "staff.json").read_text(encoding="utf-8"))["animations"]
    for g in staff.golpes():
        ticks = (g.loop_desde, (g.loop_desde + g.duracao) / 2) if g.loop_desde is not None else (0, 1, 2, 4, 7)
        linha = []
        for t in ticks:
            m = P.matrizes(P.pose_em(dados[g.nome], t))["item_d"]
            a, b = ((m @ np.r_[q, 1])[:3] for q in (rig.STAFF_GRIP, rig.STAFF_TIP))
            pts = [tela(a + (b - a) * f) for f in (0, 0.5, 1)]
            linha.append(f"t{t:g} " + " ".join("fora" if q is None else f"({q[0]:.1f},{q[1]:.1f})" for q in pts))
        print(f"{g.nome:18}", " | ".join(linha))


if __name__ == "__main__":
    main()
