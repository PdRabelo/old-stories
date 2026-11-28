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
"""

from __future__ import annotations

from osw.core.items import Chamber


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
                           radius=(rx, ry, rz), floor=piso, rough=0.0))
    return out
