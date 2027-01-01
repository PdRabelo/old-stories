"""Quanta variedade de material e de forma uma obra tem, contra o que o usuário já aprovou. É pergunta, não porteiro.

A conta é a entropia dos blocos à vista e fora d'água, em bits: 1 bit = dois blocos meio a meio; 4 bits = o equivalente a 16 em
partes iguais. **Não é meta de cor**: é só o piso que acusa a obra de um bloco só. Quem diz se os materiais combinam é `paleta.costuras`
(31/12/2026: as três primeiras casas de forma livre tinham variedade de sobra, e era remendo). As onze construções aprovadas do `ensaio` ficam entre 3,0 e 4,6. O cais que o usuário chamou de "extremamente básico,
feio" tinha 2,5. Um só exemplo ruim não prova a regra: ela serve para olhar de novo o que ficou abaixo do piso.

O que foi testado e **não** separa o bom do ruim (31/12/2026): a parte de peças que não são cubo inteiro. O santuário afundado, a
obra mais elogiada, tem 19%, e o cais reprovado tinha 17%. Também não separam o recorte da silhueta em duas escalas nem as faces
expostas por bloco. Pôr um material a mais só para subir o número é o contrário do que a conta pede.

**A forma** (`forma`) responde a outra queixa: "parece que só conseguimos fazer telhado certinho, sempre meio retangular". Duas contas nos
blocos: a parte do telhado que olha exatamente para norte, sul, leste ou oeste, e a parte do contorno que corre reta por cinco blocos ou mais.
Nas 111 casas de vila do Minecraft a mediana é 100% e 65%; as casas aprovadas do `ensaio` ficam entre 61% e 82% e entre 22% e 67%; o
santuário afundado tem 26% e 7%. Casa quadrada não é defeito: o número serve para olhar um **conjunto** (`mesa repeticao`), onde todas
iguais é que é o problema. Uma terceira conta, a direção das bordas na vista isométrica contra recortes do Wynncraft, parecia separar tudo
(27% contra 65%) e era só o chão quadrado da bancada: sem ele, dava 25%. Descartada.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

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


FINO = ("fence", "lantern", "torch", "chain", "banner", "sign", "bars", "pane", "rope", "carpet", "button", "lever", "rail", "vine", "leaves",
        "candle", "pot", "cobweb", "light", "trapdoor", "door")


def forma(blocos) -> dict:
    """Do alto da obra (os dois terços de cima): `cardeal`, a parte inclinada do telhado que olha para um dos quatro lados do mapa
    (folga de 12 graus); `reta`, a parte do contorno em trechos retos de cinco blocos ou mais; `area`, em colunas."""
    topo: dict = {}
    for (x, y, z), s in blocos.items():
        n = s.name.split(":")[1]
        if n in NATURAL or n in PLANTAS or "air" in n or any(f in n for f in FINO):
            continue
        t = y + (0.5 if n.endswith("_slab") and s.get("type") == "bottom" else 1.0)
        topo[x, z] = max(t, topo.get((x, z), -1e9))
    if len(topo) < 12:
        return dict(area=len(topo), cardeal=1.0, reta=1.0)
    c = np.array(list(topo))
    c0 = c.min(0) - 2
    H = np.full(tuple(np.ptp(c, axis=0) + 5), np.nan)
    H[tuple((c - c0).T)] = list(topo.values())
    lo, hi = np.nanmin(H), np.nanmax(H)
    alto = ~np.isnan(H) & (np.nan_to_num(H, nan=lo) > lo + 0.35 * (hi - lo))

    def passa(a):                                        # média 1-2-1 nos dois sentidos: o degrau do bloco some, a água fica
        a = a + a + np.roll(a, 1, 0) + np.roll(a, -1, 0)
        return a + a + np.roll(a, 1, 1) + np.roll(a, -1, 1)
    w = passa(alto.astype(float))
    L = np.where(w > 0, passa(np.where(alto, H, 0.0)) / np.maximum(w, 1e-9), 0.0)
    gx, gz = (np.roll(L, -1, 0) - np.roll(L, 1, 0)) / 2, (np.roll(L, -1, 1) - np.roll(L, 1, 1)) / 2
    miolo = alto & np.roll(alto, 1, 0) & np.roll(alto, -1, 0) & np.roll(alto, 1, 1) & np.roll(alto, -1, 1) & (np.hypot(gx, gz) > math.tan(math.radians(12)))
    az = np.degrees(np.arctan2(gz, gx))[miolo]
    cardeal = float((np.abs((az + 45) % 90 - 45) < 12).mean()) if len(az) else 1.0
    total = reto = 0
    for A in (alto, alto.T):
        for lado in (1, -1):
            for fila in A & ~np.roll(A, lado, 0):                      # a beira que olha para um lado, corrida por corrida
                for r in "".join("1" if v else "0" for v in fila).split("0"):
                    total += len(r)
                    reto += len(r) if len(r) >= 5 else 0
    return dict(area=int(alto.sum()), cardeal=round(cardeal, 2), reta=round(reto / max(total, 1), 2))


MANCHAS = 8.0              # por 100 faces. As casas aprovadas do ensaio têm de 6 a 8; a vila do Minecraft, 1; as estranhadas pela cor, 10 a 14.
#                            A conta não decide sozinha: o santuário afundado, elogiado, tem 10 (ruína é remendo por ofício). Por isso é pergunta.


def linha(o) -> str:
    m = medir(o)
    if m["blocos"] < 40:
        return ""                                    # um banco ou uma placa não têm como ter dez materiais
    from .paleta import costuras
    f, c = forma(o.b), costuras(o.b)
    nome = lambda n: n.split(":")[1].replace("_planks", "")
    return (f"cor: {c['quebra'] + c['linha']:.0%} do contraste nas quebras da forma e em linhas, {c['manchas']:.1f} remendos por 100 faces"
            + (" (" + "; ".join(f"{nome(a)} com {nome(b)}, {d}" for a, b, d in c["pares"]) + "): a troca de bloco no meio da face é de propósito?"
               if c["manchas"] > MANCHAS else "")).replace(".", ",") \
        + (f" · só {m['materiais']:.1f} bits de material (aprovadas: 3,0 ou mais): olhe de novo".replace(".", ",", 1) if m["materiais"] < PISO else "") \
        + (f" · forma: {f['cardeal']:.0%} do telhado nas quatro direções, {f['reta']:.0%} do contorno em reta" if f["area"] >= 40 else "")
