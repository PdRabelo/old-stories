"""O vão da vitrine: câmaras escavadas no relevo (pincel `camara` em terreno/*.yaml).

O relevo é um mapa de alturas (um chão por coluna); a câmara tira pedra de dentro dele, e é o que abre a gaveta
na base de um paredão, o salão debaixo da montanha, a boca de caverna. A conta é a do osw
(osw/core/cavemodel.py, repetida no Java em CaveModel.java): elipsoide com piso plano.

    - id: gaveta
      pincel: camara
      centro: [x, z]          # local da vitrine
      piso: 118               # y do bloco do chão (o ar começa em piso + 1)
      raio: [rx, ry, rz]      # meia largura em x, meia altura, meia profundidade em z
      elevar: 10              # o centro da elipse fica em piso + elevar (padrão: 1/3 de ry)
      aspero: 16              # teto áspero (R2): o teto sobe e desce até ~0.4 x aspero blocos (padrão 0 = liso)

O teto áspero é o `rough` do osw: o ruído vai no world.json ("caves", só o chamber_rough; o raster de caverna fica
zerado, então nenhuma caverna natural nasce) e o Java faz a mesma conta (CaveModel.java).
"""

from __future__ import annotations

from osw.core.items import Chamber
from osw.core.world import NoiseParams

TETO_ONDA = 12.0         # comprimento de onda do ruído do teto (blocos)
TETO_OITAVAS = 3


def camaras(v, mundo: bool = False) -> list[Chamber]:
    ox, oz = (v.config["origem_mundo"]["x"], v.config["origem_mundo"]["z"]) if mundo else (0, 0)
    out = []
    for it in v.terreno:
        if it.get("pincel") != "camara":
            continue
        cx, cz = it["centro"]
        rx, ry, rz = (float(r) for r in it["raio"])
        piso = int(it["piso"])
        cy = piso + float(it.get("elevar", ry / 3.0))
        out.append(Chamber(id=f"mesa_{v.id}_{it['id']}", center=(float(cx) + ox, cy, float(cz) + oz),
                           radius=(rx, ry, rz), floor=piso, rough=float(it.get("aspero", 0.0))))
    return out


def teto(v) -> NoiseParams | None:
    """O ruído do teto áspero da vitrine (None se nenhuma câmara tem `aspero`)."""
    if not any(it.get("pincel") == "camara" and float(it.get("aspero", 0)) for it in v.terreno):
        return None
    from osw.core import seeds
    return NoiseParams(seeds.seed("mesa", v.id, "teto") & 0x7FFFFFFF, TETO_ONDA, TETO_OITAVAS)


def parametros(v):
    """CaveParams só com o teto (sem cavernas naturais: o raster de caverna é zero), ou None."""
    r = teto(v)
    if r is None:
        return None
    from osw.core.cavemodel import CaveParams
    zero = NoiseParams(0, 64.0, 0)
    return CaveParams(cheese=zero, spag_a=zero, spag_b=zero, rough=r)
