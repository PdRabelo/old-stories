"""Joelho invertido ("perna de cachorro"): mede, no export, para onde cada joelho dobra em relação à ponta do pé.

Uma perna de gente dobra o joelho para a FRENTE do pé (para onde a ponta aponta). Se a dobra aponta para trás da
ponta com a perna bem dobrada, o IK escolheu a solução espelhada: a perna fica de cachorro. Só vale para as pernas
declaradas com `m.human_knees` (vão para forja_info.json como "knees"); perna de jarrete dobra ao contrário de
propósito. Usado pelo build (linha "knees" do qa.txt), pela folha de revisão (aviso em vermelho) e à mão:

    python -m forge.joelho <mob> [anim ...]          (da pasta art/, depois do build)

Mede sobre o export (geo + animação) com as mesmas matrizes do render: o que o usuário vê na folha.
"""
import sys

import numpy as np

from . import render as R

BEND_MIN = 12.0          # graus de dobra abaixo dos quais a perna conta como reta (a direção não importa)
BACK_MAX = -0.25         # cosseno entre a dobra e a ponta do pé abaixo do qual o joelho está invertido


def knee_state(geo, mats, leg):
    """-> (dobra em graus, cosseno entre a direção da dobra e a ponta do pé), no plano do chão."""
    th, sh, ft = leg
    p = lambda b: (mats[b] @ np.r_[geo.bones[b]["pivot"], 1])[:3]
    hip, knee, ankle = p(th), p(sh), p(ft)
    a, b = hip - knee, ankle - knee
    cosk = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
    bend = 180.0 - np.degrees(np.arccos(np.clip(cosk, -1, 1)))
    axis = ankle - hip
    axis /= np.linalg.norm(axis) + 1e-9
    off = (knee - hip) - axis * ((knee - hip) @ axis)        # para onde o joelho sai da linha quadril-tornozelo
    toe = mats[ft][:3, :3] @ np.array([0.0, 0.0, -1.0])      # a ponta do pé (o mob olha para -Z)
    # no plano perpendicular à perna: a dobra contra a ponta
    toe = toe - axis * (toe @ axis)
    n1, n2 = np.linalg.norm(off), np.linalg.norm(toe)
    if n1 < 1e-6 or n2 < 1e-6:
        return bend, 1.0
    return bend, float(off @ toe / (n1 * n2))


def check(geo, anims, name, legs, n_per_s=40):
    """legs: [(coxa, canela, pé)]. -> {canela: (quadros invertidos, total, pior dobra invertida em graus)} só das
    pernas com problema."""
    legs = [tuple(l) for l in legs or []]
    if not legs:
        return {}
    L = anims.length(name)
    n = max(4, int(L * n_per_s))
    bad = {leg[1]: [0, 0.0] for leg in legs}
    for i in range(n + 1):
        mats = R.bone_matrices(geo, anims.pose(name, L * i / n))
        for leg in legs:
            bend, c = knee_state(geo, mats, leg)
            if bend >= BEND_MIN and c < BACK_MAX:
                bad[leg[1]][0] += 1
                bad[leg[1]][1] = max(bad[leg[1]][1], bend)
    return {k: (v[0], n + 1, round(v[1])) for k, v in bad.items() if v[0]}


def line(r):
    return ", ".join(f"{k} {a}/{b} quadros (dobra até {g} graus)" for k, (a, b, g) in r.items())


def main(argv):
    import json
    from pathlib import Path
    mob = argv[0]
    d = Path(__file__).resolve().parents[1] / "forge/out" / mob
    geo = R.Geo(str(d / f"{mob}.geo.json"))
    anims = R.Animations(str(d / f"{mob}.animation.json"))
    info = d / "forja_info.json"
    legs = json.loads(info.read_text(encoding="utf-8")).get("knees") if info.exists() else None
    if not legs:
        print(f"{mob}: nenhuma perna declarada com m.human_knees")
        return 0
    names = argv[1:] or [k.split(".")[-1] for k in anims.names()]
    worst = 0
    for nm in names:
        r = check(geo, anims, nm, legs)
        if r:
            worst += 1
            print(f"JOELHO INVERTIDO {nm}: {line(r)}")
    print(f"{len(names)} animações, {worst} com joelho invertido")
    return 1 if worst else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
