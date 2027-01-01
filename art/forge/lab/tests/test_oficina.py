"""A oficina da ferraria se diz por desenho (docs/OFICIOS_FERRARIA.md 6.5), e a drusa de corisco está ligada de ponta a ponta (docs/REFINO.md 2)."""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
RES = RAIZ / "src/main/resources"
JAVA = RAIZ / "src/main/java/com/oldstories"
LANG = {k: json.loads((RES / f"assets/oldstories/lang/{k}.json").read_text(encoding="utf-8-sig")) for k in ("pt_br", "en_us")}
DADOS = RES / "data/oldstories/oldstories"


def _json(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def test_a_oficina_nao_fala_com_o_jogador():
    """Passo, recusa e resultado são desenho (`WorkshopStep`, `Cues`): nenhuma mensagem de texto sai da ferraria nem da coleta."""
    fala = re.compile(r"displayClientMessage|sendSystemMessage")
    pastas = [*(JAVA / "smithing").glob("*.java"), *(JAVA / "harvest").glob("*.java"), JAVA / "block/HarvestNodeBlock.java",
              JAVA / "block/AnimatedShapeBlock.java"]
    # o aluguel é conta e prazo de um contrato, não mecânica
    assert [p.name for p in pastas if p.name != "Rentals.java" and fala.search(p.read_text(encoding="utf-8"))] == []


def test_nao_sobrou_frase_da_oficina_no_idioma():
    for t in LANG.values():
        assert [k for k in t if k.startswith(("message.oldstories.workshop", "message.oldstories.smith", "message.oldstories.harvest",
                                              "oldstories.workshop.hint", "hud.oldstories.workshop"))] == []


def test_a_drusa_tem_bloco_regra_loot_efeito_e_som():
    bloco = next(b for b in _blocos() if b["id"] == "corisco_druse")
    regra = _json(DADOS / "harvest_node/corisco_druse.json")
    assert regra["loot_table"] == "oldstories:harvest/corisco_druse"
    loot = json.dumps(_json(RES / "data/oldstories/loot_table/harvest/corisco_druse.json"))
    assert "oldstories:corisco" in loot
    sons = _json(RES / "assets/oldstories/sounds.json")
    for fx in (regra["fx"], bloco["rain"]):
        efeito = json.dumps(_json(RES / f"assets/oldstories/fx/{fx.split(':')[1]}.json"))
        assert f"oldstories:fx.{fx.split(':')[1]}" in efeito
        for s in sons[f"fx.{fx.split(':')[1]}"]["sounds"]:
            nome = (s if isinstance(s, str) else s["name"]).split(":")[1]
            assert (RES / f"assets/oldstories/sounds/{nome}.ogg").exists()
    assert "block.oldstories.corisco_druse" in LANG["pt_br"] and "block.oldstories.corisco_druse" in LANG["en_us"]


def test_a_drusa_serve_ao_comeco_do_jogo_e_cai_do_ceu():
    regra = _json(DADOS / "harvest_node/corisco_druse.json")
    assert regra["gathering"]["min_level"] == 1 and regra["tier"] == 1
    assert 0 < regra["sky"]["chance"] <= 1 and regra["sky"]["spacing"] > 2 * regra["respawn"]["radius"]


def _blocos():
    d = _json(RES / "oldstories_blocks.json")
    return d if isinstance(d, list) else next(iter(d.values()))
