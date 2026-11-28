"""Lacunas L1-L4 da forja de blocos (docs/FORJA_LACUNAS_LOTE1.md), conferidas pelo olho da mesa.

O telhado é testado com uma textura sintética (fileiras cinza, as 2 linhas de baixo vermelhas = o beiral):
em toda água, o lado baixo da escada tem que mostrar o vermelho e o lado alto não.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from osw.build.template import State

ART = Path(__file__).resolve().parents[2] / "art"
sys.path.insert(0, str(ART))

recursos = pytest.importorskip("mesa.olho.recursos")
try:
    recursos.Recursos()
except recursos.SemRecurso:
    pytest.skip("jar de recursos do jogo ausente", allow_module_level=True)

from forge.block import family, model, preview  # noqa: E402
from mesa.olho import cenas, sorteio  # noqa: E402
from mesa.olho.geometria import Montador  # noqa: E402

DIR = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPOSTO = {"north": "south", "south": "north", "west": "east", "east": "west"}


def _escreve(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture(scope="module")
def ensaio(tmp_path_factory):
    """Um bloco de telhado `tt` instalado numa pasta de ensaio, como o install --ensaio faz."""
    raiz = tmp_path_factory.mktemp("ensaio")
    a = raiz / "assets" / "oldstories"
    tex = np.zeros((16, 16, 4), np.uint8)
    tex[...] = (128, 128, 128, 255)
    tex[14:] = (220, 20, 20, 255)
    for nome, arr in (("tt", tex), ("tt_r90", family.rotated(tex, "r90")), ("tt_r180", family.rotated(tex, "r180"))):
        p = a / "textures" / "block" / f"{nome}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(arr, "RGBA").save(p)
    meta = {"kind": "cube_all", "roof": True, "family": ["slab", "stairs"]}
    _escreve(a / "blockstates" / "tt.json", model.blockstate("tt", "cube_all"))
    _escreve(a / "models" / "block" / "tt.json", model.block_model("tt", "cube_all"))
    for shape in family.shapes_of(meta):
        g = family.generate("tt", shape, "oldstories:block/tt", roof=True)
        _escreve(a / "blockstates" / f"{family.block_id('tt', shape)}.json", g["blockstate"])
        for mn, mj in g["models"].items():
            _escreve(a / "models" / "block" / f"{mn}.json", mj)
    return recursos.Recursos(extra=[raiz])


def _cor_no_topo(malha, x, z):
    """Cor da textura no ponto (x, z) do topo mais alto que o cobre (quads de topo são retângulos)."""
    melhor = None
    for q in malha.quads:
        if np.ptp(q.P[:, 1]) > 1e-6:
            continue
        x0, x1 = q.P[:, 0].min(), q.P[:, 0].max()
        z0, z1 = q.P[:, 2].min(), q.P[:, 2].max()
        if not (x0 <= x <= x1 and z0 <= z <= z1) or x1 == x0 or z1 == z0:
            continue
        if melhor is not None and q.P[0, 1] <= melhor[0]:
            continue
        # interpola a UV pelos cantos (o quad é um retângulo alinhado)
        canto = {}
        for i in range(4):
            canto[(bool(np.isclose(q.P[i, 0], x1)), bool(np.isclose(q.P[i, 2], z1)))] = q.UV[i]
        c00, c10, c01 = canto[(False, False)], canto[(True, False)], canto[(False, True)]
        fx, fz = (x - x0) / (x1 - x0), (z - z0) / (z1 - z0)
        uv = c00 + fx * (c10 - c00) + fz * (c01 - c00)
        h, w = q.tex.shape[:2]
        u, v = int(np.clip(uv[0] * w / 16, 0, w - 1)), int(np.clip(uv[1] * h / 16, 0, h - 1))
        melhor = (q.P[0, 1], q.tex[v, u, :3])
    return melhor[1]


def _vermelho(c):
    return c[0] > 0.7 and c[1] < 0.3


@pytest.mark.parametrize("facing", ["north", "south", "east", "west"])
def test_escada_de_telhado_tem_o_beiral_no_lado_baixo(ensaio, facing):
    s = State.of("oldstories:tt_stairs", facing=facing, half="bottom", shape="straight", waterlogged="false")
    m = Montador(ensaio).montar({(0, 0, 0): s}, com_luz=False)
    dx, dz = DIR[OPOSTO[facing]]                            # o lado baixo (beiral)
    baixo = (0.5 + dx * 0.47, 0.5 + dz * 0.47)
    alto = (0.5 - dx * 0.30, 0.5 - dz * 0.30)
    assert _vermelho(_cor_no_topo(m, *baixo))
    assert not _vermelho(_cor_no_topo(m, *alto))


def test_cantos_de_telhado_acertam_as_duas_aguas(ensaio):
    """Um telhado de 4 águas e um em L: no meio de cada beiral (lado de fora do telhado), a fileira de baixo
    é a vermelha, inclusive nos blocos de canto."""
    b = {}
    pe = {(x, z) for x in range(3) for z in range(3)} | {(x, z) for x in range(3, 6) for z in range(2, 5)}
    beiral = {(x + dx, z + dz) for (x, z) in pe for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    t = cenas.telhado(beiral, 0, "oldstories:tt")
    formas = {s.get("shape") for s in t.values() if s.get("shape")}
    assert {"outer_left", "outer_right"} & formas and {"inner_left", "inner_right"} & formas
    m = Montador(ensaio).montar(t, com_luz=False)
    erros = []
    for (x, z) in beiral:
        for d, (dx, dz) in DIR.items():
            if (x + dx, z + dz) in beiral:
                continue                                     # não é borda de beiral desse lado
            px, pz = x + 0.5 + dx * 0.47, z + 0.5 + dz * 0.47
            if not _vermelho(_cor_no_topo(m, px, pz)):
                erros.append(((x, z), d))
    assert not erros, f"beiral sem a fileira de baixo em {erros}"


def test_sem_roof_a_escada_continua_com_uvlock():
    g = family.generate("tt", "stairs", "oldstories:block/tt")
    assert any(v.get("uvlock") for v in g["blockstate"]["variants"].values())
    r = family.generate("tt", "stairs", "oldstories:block/tt", roof=True)
    assert not any(v.get("uvlock") for v in r["blockstate"]["variants"].values())


def test_cumeeira_e_beam_com_eixo():
    meta = {"kind": "cube_all", "roof": True, "family": ["stairs"]}
    assert "ridge" in family.shapes_of(meta)
    d = [x for x in family.definitions("tt", meta) if x["id"] == "tt_ridge"][0]
    assert d["kind"] == "beam" and set(d["shapes"]) == {"single", "end_a", "middle", "end_b"}
    g = family.generate("tt", "ridge", "oldstories:block/tt", roof=True)
    assert g["blockstate"]["variants"]["axis=z,part=middle"]["y"] == 90
    with pytest.raises(SystemExit):
        family.shapes_of({"family": ["ridge"]})


def test_variantes_na_familia():
    vts = [("oldstories:block/tt", 3), ("oldstories:block/tt_v1", 1)]
    for shape in ("stairs", "slab", "wall", "vertical_slab"):
        g = family.generate("tt", shape, "oldstories:block/tt", variants=vts)
        bs = g["blockstate"]
        entradas = list(bs["variants"].values()) if "variants" in bs else [p["apply"] for p in bs["multipart"]]
        for e in entradas:
            assert isinstance(e, list) and len(e) == 2
            assert e[0].get("weight") == 3 and "weight" not in e[1]
            assert e[1]["model"].endswith("_v1")
        nomes = {x[1]["model"].split("/", 1)[1] for x in entradas}
        assert all(mn in g["models"] for mn in nomes if mn != "tt_v1")   # a laje dupla usa o bloco cheio


def test_variantes_na_planta():
    bs = model.blockstate("pp", "plant", 2, [2, 1])
    lst = bs["variants"][""]
    assert len(lst) == 8
    assert sorted({e.get("y", 0) for e in lst}) == [0, 90, 180, 270]
    assert model.blockstate("pp", "plant") == {"variants": {"": [
        {"model": "oldstories:block/pp"}, {"model": "oldstories:block/pp", "y": 90},
        {"model": "oldstories:block/pp", "y": 180}, {"model": "oldstories:block/pp", "y": 270}]}}


def test_sorteio_do_olho_igual_ao_da_forja():
    for i in range(40):
        p = (i * 7 - 90, i % 5, 300 - i * 13)
        for pesos in ([1, 1, 1], [3, 1], [1, 2, 5, 1]):
            assert sorteio.indice(*p, pesos) == preview.variant_at(*p, pesos)


def test_ensaio_nao_toca_o_mod(tmp_path):
    import forge.block.__main__ as forja
    salvo = (forja.ASSETS, forja.DATA, forja.DEFS, forja.MC_TAGS, forja.EM_ENSAIO)
    try:
        forja.alvo_ensaio(tmp_path)
        assert tmp_path in forja.ASSETS.parents and tmp_path in forja.DEFS.parents
        assert tmp_path in forja.MC_TAGS.parents and forja.EM_ENSAIO
    finally:
        forja.ASSETS, forja.DATA, forja.DEFS, forja.MC_TAGS, forja.EM_ENSAIO = salvo
