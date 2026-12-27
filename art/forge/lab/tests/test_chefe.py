"""A ficha de chefe (balanco/chefe.py), a bateria dela e o que a medida do Campeão ensinou (docs/BALANCO_COMBATE.md 9)."""
import json
import math
from collections import Counter

import pytest

from forge.lab import quadros as Q
from forge.lab.balanco import bateria as T
from forge.lab.balanco import chefe as C
from forge.lab.balanco import variantes_mob as VM

CAMPEAO = json.loads((Q.DATA / "mob/fallen_champion.json").read_text(encoding="utf-8"))
JOGADOR = 0.6                                       # a largura do jogador, em blocos


def _uso(golpe, d, t, dano=0.0, fase=1, mob="chefe"):
    return {"mob": mob, "golpe": golpe, "t": t, "fase": fase, "d": d, "dano": dano, "dist": 3.0, "n": 1, "perigos": [t],
            "acertos": int(d == "acertou")}


def _luta(usos):
    return {"s": 60.0, "fase_s": {1: 60.0}, "usos": usos}


@pytest.mark.parametrize("dano,impactos,esperado", [
    (0.1, [], "acertou"),
    (0, [("acertou", True)], "acertou"),
    (0, [("bloqueado", True)], "bloqueado"),
    (0, [], "cortado"),
])
def test_desfecho_e_o_pior_que_aconteceu(dano, impactos, esperado):
    assert C._desfecho({"dano": dano, "imp": [{"desfecho": d, "no_bot": n} for d, n in impactos]}) == esperado


def test_golpes_conta_o_cortado_fora_do_acerto():
    g = C.golpes([_luta([_uso("a", "acertou", 10, .1), _uso("a", "evitado", 200), _uso("a", "cortado", 400), _uso("b", "vazio", 600)])],
                 1, "chefe")
    assert g["a"]["acertou"] == g["a"]["evitado"] == 0.5
    assert g["a"]["cortado"] == pytest.approx(1 / 3)
    assert g["a"]["fatia"] == 0.75 and g["b"]["vazio"] == 1


def test_repeticao_ve_o_vaivem():
    r = C.repeticao([_luta([_uso(x, "vazio", 10 * i) for i, x in enumerate("ababcc")])], 1, "chefe")
    assert r["igual"] == pytest.approx(1 / 5)       # c c
    assert r["vaivem"] == pytest.approx(2 / 4)      # aba, bab


def test_bateria_do_chefe_nao_repete_id():
    ls = T.chefe("fallen_champion", "salao_campeao")
    ids = [l.id for l in ls]
    assert [k for k, n in Counter(ids).items() if n > 1] == []
    classes = {l.id.split(".")[2] for l in ls}
    assert {"guardiao", "sangue", "arcanista", "elementalista", "guerreiro_solto", "mago_parede"} <= classes


def test_variantes_do_laboratorio_mudam_o_mob():
    ds = VM.definicoes()                            # caminho que não existe levanta erro
    for mob, vs in VM.ler().items():
        for v in vs:
            assert ds[VM.nome(mob, v)] != VM._mob(mob), v


def test_ha_vao_entre_as_laminas_na_distancia_minima():
    """O leque e a fenda abrem com a distância: de perto não cabia ninguém entre uma lâmina e outra (acertavam 97% das vezes)."""
    ataques = {a["anim"]: a for a in CAMPEAO["model"]["attacks"]}
    for anim, m in CAMPEAO["model"]["boss"]["moves"].items():
        for onda in m.get("projectiles", []) + m.get("fissures", []):
            if onda.get("count", 1) < 2:
                continue
            centro = ataques[anim]["min_range"] + 0.45 + JOGADOR / 2
            vao = 2 * centro * math.sin(math.radians(onda["spread_deg"] / (onda["count"] - 1)) / 2) - onda["width"]
            assert vao >= JOGADOR, f"{anim}: {vao:.2f} bloco entre as lâminas a {centro:.1f} de distância"
