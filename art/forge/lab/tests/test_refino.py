"""O refino (docs/REFINO.md): a regra do jogo, a arte da peça quebrada e a conta que o laboratório faz com `id+N`."""

import json

import pytest

from forge.lab import golpes as G

RES = G.REPO / "src/main/resources"
REGRAS = sorted((RES / "data/oldstories/oldstories/refine").glob("*.json"))
LANG = {l: json.loads((RES / f"assets/oldstories/lang/{l}.json").read_text(encoding="utf-8")) for l in ("pt_br", "en_us")}
PECAS = [p.stem for p in sorted((RES / "data/oldstories/oldstories/equipment").glob("*.json"))
         if G.regra_de_refino(json.loads(p.read_text(encoding="utf-8")))]


@pytest.mark.parametrize("arquivo", REGRAS, ids=lambda p: p.stem)
def test_a_regra_so_aperta(arquivo):
    r = json.loads(arquivo.read_text(encoding="utf-8"))
    passos = r["steps"]
    assert passos[0]["chance"] == 100, "o primeiro refino tem de dar certo"
    assert all(a["chance"] >= b["chance"] and a["coins"] <= b["coins"] and a["ore"] <= b["ore"] for a, b in zip(passos, passos[1:]))
    pena = ["keep", "drop", "break"]
    assert [pena.index(p["fail"]) for p in passos] == sorted(pena.index(p["fail"]) for p in passos)
    primeiro = next(i for i, p in enumerate(passos, 1) if p["fail"] == "break")
    assert r["protection"]["from"] <= primeiro, "a peça não pode quebrar antes de haver como poupá-la"


def test_cada_tier_tem_uma_regra_so():
    faixas = sorted((r["min_tier"], r["max_tier"]) for r in (json.loads(p.read_text(encoding="utf-8")) for p in REGRAS))
    assert all(a[1] < b[0] for a, b in zip(faixas, faixas[1:]))


@pytest.mark.parametrize("arquivo", REGRAS, ids=lambda p: p.stem)
def test_os_itens_da_regra_existem(arquivo):
    r = json.loads(arquivo.read_text(encoding="utf-8"))
    itens = (RES / "oldstories_items.json").read_text(encoding="utf-8")
    for item in (r["ore"], r["protection"]["item"]):
        nome = item.split(":")[1]
        assert f'"{nome}"' in itens
        assert all(f"item.oldstories.{nome}" in t for t in LANG.values())


@pytest.mark.parametrize("peca", PECAS)
def test_toda_peca_refinavel_tem_a_versao_quebrada(peca):
    modelos = RES / "assets/oldstories/models/item"
    assert (RES / f"assets/oldstories/textures/item/broken/{peca}.png").exists(), "rode `python -m forge.pixel broken`"
    assert (modelos / f"broken/{peca}.json").exists()
    m = json.loads((modelos / f"{peca}.json").read_text(encoding="utf-8"))
    assert {"predicate": {"oldstories:broken": 1}, "model": f"oldstories:item/broken/{peca}"} in \
        [{"predicate": {k: int(v) for k, v in o["predicate"].items()}, "model": o["model"]} for o in m.get("overrides", [])]


def test_id_mais_n_cresce_so_o_numero_principal():
    base, dez = G._equipamento("oldstories:iron_mace"), G._equipamento("oldstories:iron_mace+10")
    assert dez["stats"]["physical_attack"] == pytest.approx(base["stats"]["physical_attack"] * 1.40)
    assert {k: v for k, v in dez["stats"].items() if k != "physical_attack"} == \
        {k: v for k, v in base["stats"].items() if k != "physical_attack"}
    assert G._equipamento("oldstories:iron_mace+0") == base


def test_bloqueio_encolhe_o_que_passa_e_nunca_chega_a_100():
    base, dez = G._equipamento("oldstories:ford_shield"), G._equipamento("oldstories:ford_shield+10")
    passa = lambda d: 100 - d["stats"]["block"]
    assert passa(dez) == pytest.approx(passa(base) / 1.40)
    assert dez["stats"]["block"] < 100


def test_a_bancada_nao_explica_com_frases():
    """A tela se diz pelo desenho (docs/REFINO.md, 4): o único texto dela é o nome da janela, para o narrador."""
    for t in LANG.values():
        assert [k for k in t if k.startswith("screen.oldstories.refine.")] == ["screen.oldstories.refine.title"]


def test_a_tempera_do_ferreiro():
    """Os degraus crescem juntos, o último alcança o fim da tabela, e o caderno de ofícios anuncia os mesmos níveis."""
    for grupo in sorted((G.REPO / "src/main/resources/data/oldstories/oldstories/refine").glob("*.json")):
        regra = json.loads(grupo.read_text(encoding="utf-8"))
        ferreiro = regra["smith"]
        degraus = ferreiro["ranks"]
        for a, b in zip(degraus, degraus[1:]):
            assert a["level"] < b["level"] and a["to"] < b["to"] and a["bonus"] <= b["bonus"]
        assert degraus[-1]["to"] == len(regra["steps"])
        assert ferreiro["perfect_ms"] < ferreiro["good_ms"] < ferreiro["bad_ms"] < ferreiro["gap_ms"], "uma batida não pode valer para dois pontos"
        oficio = json.loads((G.REPO / "src/main/resources/data/oldstories/oldstories/profession/smithing.json").read_text(encoding="utf-8"))
        anuncia = {u["level"] for u in oficio["unlocks"] if "Corisco" in u["text"]}
        assert anuncia == {d["level"] for d in degraus}
