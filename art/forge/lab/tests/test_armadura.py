"""A armadura da forja (art/forge/pixel/armor.py): o arquivo instalado é o da forja, e toda peça vestida tem regra, modelo e nome."""

import json

import pytest

from forge.lab import golpes as G
from forge.pixel import armor
from forge.pixel.__main__ import all_names, load

RES = G.REPO / "src/main/resources"
ASSETS = RES / "assets/oldstories"
PECAS = [n for n in all_names() if load(n).META.get("kind") == "armor"]
LUGAR = ("head", "chest", "legs", "feet")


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


# conjunto: (tier, o que pede, defesa, resistência) do conjunto inteiro (docs/REFINO.md 6.2)
CONJUNTOS = {"barqueiro": (1, {"attributes": {"strength": 3}}, 14, 4), "vigia": (2, {"attributes": {"strength": 6}}, 20, 6),
             "pastor": (1, {"any": {"agility": 3, "dexterity": 3}}, 8, 6), "batedor": (2, {"any": {"agility": 6, "dexterity": 6}}, 12, 9),
             "aprendiz": (1, {"attributes": {"intelligence": 3}}, 4, 12), "estrada": (2, {"attributes": {"intelligence": 10}}, 6, 18)}


def _conjunto(nome: str) -> dict[str, dict]:
    return {load(p).META["slot"]: json.loads((RES / f"data/oldstories/oldstories/equipment/{p}.json").read_text(encoding="utf-8"))
            for p in PECAS if load(p).META.get("set") == nome}


@pytest.mark.parametrize("nome", CONJUNTOS)
def test_o_conjunto_soma_o_que_a_regra_diz(nome):
    """Quatro peças, o mesmo requisito, a soma da tabela, e o peito pesa mais que as pernas, que pesam mais que cabeça e pés."""
    tier, pede, defesa, resistencia = CONJUNTOS[nome]
    pecas = _conjunto(nome)
    assert set(pecas) == set(LUGAR)
    assert all((p["tier"], p["requires"]) == (tier, pede) for p in pecas.values())
    assert sum(p["stats"]["defense"] for p in pecas.values()) == defesa
    assert sum(p["stats"]["resistance"] for p in pecas.values()) == resistencia
    soma = {s: p["stats"]["defense"] + p["stats"]["resistance"] for s, p in pecas.items()}
    assert soma["chest"] > soma["head"] and soma["chest"] >= soma["legs"] > soma["head"] and soma["feet"] == soma["head"]


def test_toda_peca_e_de_um_conjunto_e_tem_texto_nas_duas_linguas():
    assert {load(p).META.get("set") for p in PECAS} == set(CONJUNTOS)
    for lingua in ("pt_br", "en_us"):
        textos = json.loads((ASSETS / f"lang/{lingua}.json").read_text(encoding="utf-8"))
        assert all(textos.get(f"item.oldstories.{p}{fim}") for p in PECAS for fim in ("", ".desc"))


@pytest.mark.parametrize("peca", PECAS)
def test_a_peca_anda_rente_ao_corpo(peca):
    """O parecer de 2026-12-31 ("um pouquinho gordo demais"): no tronco, nos braços e nas pernas, o que passa de 1 px do corpo é detalhe, não a roupa.
    Cabeça fica de fora (aba de chapéu) e pé também (bico)."""
    CORPO = {"armorBody": ((-4, 4), (-2, 2)), "armorRightArm": ((-8, -4), (-2, 2)), "armorLeftArm": ((4, 8), (-2, 2)),
             "armorRightLeg": ((-4, 0), (-2, 2)), "armorLeftLeg": ((0, 4), (-2, 2))}
    d = json.loads((ASSETS / f"geo/armor/{peca}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"][0]
    for osso in d["bones"]:
        if osso["name"] not in CORPO:
            continue
        for c in osso.get("cubes", []):
            g, faixas = c.get("inflate", 0), list(zip((0, 2), CORPO[osso["name"]]))
            if any(c["size"][eixo] < b - a for eixo, (a, b) in faixas):
                continue                                                         # uma placa, aba ou bolso; a roupa é a caixa que dá a volta
            for eixo, (a, b) in faixas:
                assert c["origin"][eixo] - g >= a - 1 and c["origin"][eixo] + c["size"][eixo] + g <= b + 1, (osso["name"], c)


def test_funcoes_de_teste_vestem_o_conjunto_inteiro():
    """`/function oldstories:teste/armaduras` e `veste_<conjunto>` acompanham as peças da forja."""
    from pathlib import Path
    from forge.pixel.__main__ import all_names, load
    pasta = Path(__file__).resolve().parents[4] / "src/main/resources/data/oldstories/function/teste"
    fila = (pasta / "armaduras.mcfunction").read_text(encoding="utf-8")
    for n in all_names():
        m = load(n).META
        if m.get("set"):
            assert f'"oldstories:{n}"' in fila
            assert f"armor.{m['slot']} with oldstories:{n}\n" in (pasta / f"veste_{m['set']}.mcfunction").read_text(encoding="utf-8")


def test_roupa_do_laboratorio_acompanha_o_nivel(monkeypatch):
    from forge.lab.balanco import builds as B
    p = B.personas()["guardiao"]
    vigia, barqueiro = B._pecas("vigia"), B._pecas("barqueiro")
    monkeypatch.setattr(B, "ARMADURA", "nivel")
    assert (B.armadura(p, 7), B.armadura(p, 8)) == (barqueiro, vigia)
    monkeypatch.setattr(B, "ARMADURA", "melhor")
    assert B.armadura(p, 6) == vigia                       # FOR 9: já paga os 6
    assert B.armadura(B.personas()["aprendiz_escudo"], 2) == barqueiro
