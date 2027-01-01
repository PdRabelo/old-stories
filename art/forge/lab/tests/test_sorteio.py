"""O sorteio de equipamento (docs/REFINO.md 6.1): a regra, o que os mobs soltam e os baús."""

import json

import pytest

from forge.lab import golpes as G

RES = G.REPO / "src/main/resources"
DADOS = RES / "data/oldstories/oldstories"
le = lambda p: json.loads(p.read_text(encoding="utf-8"))
REGRA = le(DADOS / "roll/default.json")
LANG = {l: le(RES / f"assets/oldstories/lang/{l}.json") for l in ("pt_br", "en_us")}
PECAS = {p.stem: le(p) for p in sorted((DADOS / "equipment").glob("*.json"))}
ITENS = le(RES / "oldstories_items.json")
MODELOS = {p.stem for p in (RES / "assets/oldstories/models/item").glob("*.json")}
ATRIBUTOS = {p.stem for p in (DADOS / "attribute").glob("*.json")}
MOBS = {p.stem: le(p).get("drops", []) for p in sorted((DADOS / "mob").glob("*.json"))}
QUALIDADES = [q["id"] for q in REGRA["qualities"]]


def test_as_qualidades_sao_as_da_forja():
    oficina = next(j for p in DADOS.glob("*/*.json") if p.parent.name == "forge_workshop" for j in [le(p)])
    assert set(QUALIDADES) <= {t["id"] for t in oficina["quality"]["tiers"]}


def test_quanto_melhor_mais_raro_e_mais_bonus():
    q = REGRA["qualities"]
    assert all(a["weight"] > b["weight"] and a["bonuses"] < b["bonuses"] for a, b in zip(q, q[1:]))


@pytest.mark.parametrize("linha", REGRA["lines"], ids=lambda l: "+".join(l["types"]) + "/" + "+".join(l.get("families", ["*"])))
def test_cada_bonus_tem_nome_e_faixa(linha):
    nomes = [b["stat"] for b in linha["bonuses"]]
    assert len(nomes) == len(set(nomes)) >= max(q["bonuses"] for q in REGRA["qualities"]), "a obra-prima precisa de bônus que cheguem"
    for b in linha["bonuses"]:
        chave = ("attribute." if b["stat"] in ATRIBUTOS else "stat.") + "oldstories." + b["stat"]
        assert all(chave in t for t in LANG.values()), chave
        passos = (b["max"] - b["min"]) / b.get("step", 1)
        assert passos >= 1 and abs(passos - round(passos)) < 1e-6


def _ids(drop):
    return drop.get("one_of") or [drop["item"]]


@pytest.mark.parametrize("mob", [m for m, d in MOBS.items() if d])
def test_o_que_o_mob_solta_existe(mob):
    for d in MOBS[mob]:
        assert ("item" in d) != ("one_of" in d)
        assert 0 < d.get("chance", 1) <= 1 and d.get("min", 1) <= d.get("max", 1)
        assert d.get("least", "common") in QUALIDADES
        for i in _ids(d):
            espaco, nome = i.split(":")
            assert espaco != "oldstories" or nome in MODELOS, i
            if "least" in d or "one_of" in d:
                assert nome in PECAS, f"{i} não é equipamento"


def test_arma_de_ferro_nao_sai_de_mob_de_comeco():
    """A arma cabe no nível de quem luta ali (GDD: Ato 1 vai até o 20)."""
    nivel = lambda m: le(DADOS / f"mob/{m}.json")["level"]
    for m, drops in MOBS.items():
        for i in (i for d in drops for i in _ids(d)):
            pede = PECAS.get(i.split(":")[1], {}).get("level", PECAS.get(i.split(":")[1], {}).get("required_level", 0))
            assert pede <= nivel(m) + 6, (m, i, pede, nivel(m))


@pytest.mark.parametrize("bau", sorted((RES / "data/oldstories/loot_table/chest").glob("*.json")), ids=lambda p: p.stem)
def test_o_bau_so_tem_item_que_existe(bau):
    for p in le(bau)["pools"]:
        for e in p["entries"]:
            espaco, nome = e["name"].split(":")
            assert espaco != "oldstories" or nome in MODELOS, e["name"]


def test_a_luz_e_o_som_da_peca_existem():
    sons = le(RES / "assets/oldstories/sounds.json")
    for q in QUALIDADES[1:]:
        assert (RES / f"assets/oldstories/fx/loot_{q}.json").exists()
    for q in QUALIDADES[2:]:
        assert (RES / f"assets/oldstories/fx/loot_{q}_drop.json").exists() and f"fx.loot_{q}" in sons
