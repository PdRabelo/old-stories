"""A armadura da forja (art/forge/pixel/armor.py): o arquivo instalado é o da forja, e toda peça vestida tem regra, modelo e nome."""

import json

import pytest

from forge.lab import golpes as G
from forge.pixel import armor
from forge.pixel.__main__ import all_names, load

RES = G.REPO / "src/main/resources"
ASSETS = RES / "assets/oldstories"
PECAS = [n for n in all_names() if load(n).META.get("kind") == "armor"]
LUGAR = {"head": 0.15, "chest": 0.4, "legs": 0.3, "feet": 0.15}


@pytest.mark.parametrize("peca", PECAS)
def test_registro_regra_e_modelo_dizem_o_mesmo_lugar(peca):
    lugar = load(peca).META["slot"]
    itens = {i["id"]: i for i in json.loads((RES / "oldstories_items.json").read_text(encoding="utf-8"))["items"]}
    assert (itens[peca]["class"], itens[peca]["slot"], itens[peca]["stack"]) == ("armor", lugar, 1)
    regra = json.loads((RES / f"data/oldstories/oldstories/equipment/{peca}.json").read_text(encoding="utf-8"))
    assert (regra["type"], regra["slot"]) == ("armor", lugar)
    assert regra["stats"]["defense"] > 0 and regra["stats"]["resistance"] > 0
    ossos = {b["name"] for b in json.loads((ASSETS / f"geo/armor/{peca}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"][0]["bones"]}
    assert ossos == {armor.BONES[p][0] for p in armor.SLOTS[lugar]}, "um osso com outro nome não segue o corpo"


@pytest.mark.parametrize("peca", PECAS)
def test_o_modelo_instalado_e_o_da_forja(peca):
    m = load(peca).worn()
    raw = m.geo_json()
    instalado = json.loads((ASSETS / f"geo/armor/{peca}.geo.json").read_text(encoding="utf-8"))
    assert instalado == json.loads(json.dumps(armor.game_geo(raw, m.k))), "rode `python -m forge.pixel install`"
    assert armor._overlaps(armor.R.Geo(raw), m.k) == [], "faces no mesmo plano tremem no jogo"


@pytest.mark.parametrize("peca", PECAS)
def test_o_uv_cabe_na_textura_e_cobre_o_tamanho_da_face(peca):
    """O UV face a face: dentro da folha e com k texels por pixel do corpo (a conta que a GeckoLib não confere)."""
    d = json.loads((ASSETS / f"geo/armor/{peca}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"][0]
    w, h, k = d["description"]["texture_width"], d["description"]["texture_height"], load(peca).worn().k
    eixos = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}
    for osso in d["bones"]:
        for c in osso.get("cubes", []):
            for lado, f in c["uv"].items():
                (u, v), (du, dv) = f["uv"], f["uv_size"]
                assert 0 <= u and u + du <= w and 0 <= min(v, v + dv) and max(v, v + dv) <= h
                assert (abs(du), abs(dv)) == tuple(c["size"][e] * k for e in eixos[lado])


@pytest.mark.parametrize("peca", PECAS)
def test_a_peca_pesa_no_conjunto_o_que_a_regra_diz(peca):
    """O peito leva 40% do conjunto, as pernas 30%, cabeça e pés 15% (docs/REFINO.md 6.2); o couro simples soma 8 e 6."""
    regra = json.loads((RES / f"data/oldstories/oldstories/equipment/{peca}.json").read_text(encoding="utf-8"))
    if set(regra["requires"].get("any", {})) == {"agility", "dexterity"} and regra["tier"] == 1:
        for numero, total in (("defense", 8), ("resistance", 6)):
            assert abs(regra["stats"][numero] - total * LUGAR[regra["slot"]]) <= 0.5
