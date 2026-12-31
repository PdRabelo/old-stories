"""Estudo de 31/12/2026. Em worldgen, rode python -m examples.estudo_vau.

Lê a Campina local já gerada. As caixas e os pontos de observação são os do
estudo, para repetir as mesmas perguntas depois de uma alteração no Vau.
"""

from collections import Counter
from math import dist
from pathlib import Path

import numpy as np
import yaml

from mesa.terreno import carta
from mesa.terreno.regiao import ALTURA_BASE
from mesa.avaliar import componentes, leitor, vao

RAIZ = Path(__file__).resolve().parents[1]
SAVE = RAIZ.parent / "run-server/oficial"
MAPA = RAIZ / "out/terreno/regiao"
CAMPINA = RAIZ / "vitrines/campina"
FOLHA = "oldstories:giant_lily_pad"


def ler_yaml(nome):
    return yaml.safe_load((CAMPINA / nome).read_text(encoding="utf-8"))


def embarcadouro(bloco):
    for y in (62, 63):
        piso = Counter(bloco(x, y, z) for x in range(974, 978) for z in range(1992, 1995))
        print(f"Embarcadouro original, y={y}", dict(piso))


def travessia(bloco):
    folhas = ler_yaml("distritos/varzea/vegetacao/arvores.yaml")["nenufares"]
    celulas = {(x, z) for x in range(950, 1070) for z in range(1940, 2090)
               if bloco(x, 63, z) == FOLHA}
    grupos = list(componentes(celulas))
    print("Manchas de nenúfar em y=63", len(grupos))
    ids = {f["id"]: g for f in folhas for g in grupos if tuple(f["em"]) in g}
    rota = ["folha_da_curandeira", "folha_do_norte", "praca_da_agua", "folha_da_rua"]
    for a, b in zip(rota, rota[1:]):
        if a not in ids or b not in ids:
            print(a, b, "sem folha no centro previsto")
        else:
            print(a, b, f"{vao(ids[a], ids[b]):.2f} blocos entre bordas")


def achados(bloco):
    # Estimativa geométrica. Só estes obstáculos são considerados, como cubos.
    duros = {"minecraft:" + nome for nome in (
        "oak_wood", "spruce_wood", "grass_block", "rooted_dirt", "stone", "dirt", "moss_block")}
    folhas = {"minecraft:oak_leaves", "oldstories:willow_curtain"}
    alvos = [(x+.5, y+.5, z+.5) for x in range(1000, 1041) for y in range(66, 98)
             for z in range(1966, 2007) if bloco(x, y, z) == "oldstories:river_keepsake"]
    print("Achados na caixa da ilha", len(alvos))
    if not alvos:
        return
    for nome, olho in [("entrada", (960.5, 70.62, 1999.5)), ("praça", (1021.5, 64.9, 2032.5)),
                       ("ilha", (1010.5, 65.62, 2001.5))]:
        raios = []
        for alvo in alvos:
            pts = np.linspace(olho, alvo, int(5 * dist(olho, alvo)) + 1)
            raios.append({bloco(*p) for p in np.floor(pts).astype(int)})
        n = sum(r.isdisjoint(duros | folhas) for r in raios)
        m = sum(r.isdisjoint(duros) for r in raios)
        print(nome, f"distância mediana {np.median([dist(olho, t) for t in alvos]):.1f}",
              f"raios livres com folhagem opaca / transparente {n} / {m}")


def main():
    v = ler_yaml("vitrine.yaml")
    if v["id"] != "campina":
        raise ValueError("Este estudo requer a Campina.")
    revisao = (MAPA / "mesa-revisao.txt").read_text().strip()
    if not revisao or revisao != (SAVE / "oldstories/worldgen/mesa-revisao.txt").read_text().strip():
        raise ValueError("O mapa da Mesa e o pacote do save são de revisões diferentes.")
    print("Revisão do pacote", revisao)
    t = v["tamanho"]
    superficie = np.fromfile(MAPA / "altura.bin", "<u2").reshape(t["z"], t["x"])
    h = superficie[1810:2110, 860:1160].astype(float) - ALTURA_BASE
    print("Superfície do mapa, com espelho de água", carta.medidas(h))
    bloco = leitor(SAVE, v["origem_mundo"])
    embarcadouro(bloco)
    travessia(bloco)
    achados(bloco)


if __name__ == "__main__":
    main()
