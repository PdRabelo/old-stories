"""forge.recursos e o contrato das peças penduradas: os defeitos que só apareciam no jogo, com shader, a olho."""
import importlib
import json
import sys
from pathlib import Path

ART = Path(__file__).resolve().parents[2] / "art"
sys.path.insert(0, str(ART))

from forge import recursos  # noqa: E402
from forge.block import pad, pieces  # noqa: E402


def _mod(raiz, texturas, modelos):
    base = raiz / "assets" / "oldstories"
    for t in texturas:
        p = base / "textures" / f"{t}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"")
    for nome, d in modelos.items():
        p = base / "models" / f"{nome}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d), encoding="utf-8")
    return raiz


def test_acusa_sufixo_de_shader_referencia_quebrada_e_fora_do_atlas(tmp_path):
    _mod(tmp_path, ["block/folha", "block/folha_n", "block/rumo_s", "poster/papel"],
         {"block/a": {"textures": {"0": "oldstories:block/nada"}}, "block/b": {"parent": "oldstories:block/sumiu"},
          "block/c": {"textures": {"particle": "oldstories:poster/papel"}}})
    erros = "\n".join(recursos.conferir(tmp_path))
    assert "folha_n" in erros and "rumo_s" not in erros               # sem a textura base, o sufixo não é mapa de nada
    assert "oldstories:block/nada" in erros and "oldstories:block/sumiu" in erros and "oldstories:poster/papel" in erros


def test_o_mod_instalado_esta_em_ordem():
    assert [e for e in recursos.conferir() if "sem blockstate" not in e] == []


def test_nervura_nao_termina_em_sufixo_reservado():
    assert not [v for v in pad.VEINS if pad.model_name("x", f"vein_{v}").endswith(("_n", "_s"))]


def test_o_que_pende_da_corda_chega_ao_meio_do_bloco():
    pasta = recursos.RAIZ / "assets/oldstories/models/block/piece"
    for nome in ("hanging_pitcher", "river_keepsake"):
        meta = importlib.import_module(f"forge.block.blocks.{nome}").META
        for i in range(len(meta["looks"])):
            d = json.loads((pasta / f"{nome}_ceiling_v{i}.json").read_text(encoding="utf-8"))
            assert pieces.reaches_cord(d["elements"]), (nome, i)
