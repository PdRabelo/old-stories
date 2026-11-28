"""E1 do projeto Mesa: o olho de estrutura. Precisa do jar de recursos do jogo (o Gradle baixa)."""

import numpy as np
import pytest
from PIL import Image

from osw.build.template import State

recursos = pytest.importorskip("mesa.olho.recursos")
try:
    REC = recursos.Recursos()
except recursos.SemRecurso:
    pytest.skip("jar de recursos do jogo ausente", allow_module_level=True)

from mesa.olho import estrutura, folha, portao  # noqa: E402
from mesa.olho.geometria import Montador  # noqa: E402
from mesa.olho.raster import Orto, desenhar  # noqa: E402

PEDRA = State("minecraft:cobblestone")


def _montar(blocos, luz=True):
    return Montador(REC).montar(blocos, com_luz=luz)


def test_luz_de_face():
    m = _montar({(0, 0, 0): PEDRA})
    assert len(m.quads) == 6
    por_y = {round(q.P[:, 1].mean(), 2): q.cor[0, 0] for q in m.quads if np.ptp(q.P[:, 1]) == 0}
    assert por_y[1.0] == pytest.approx(1.0)     # topo
    assert por_y[0.0] == pytest.approx(0.5)     # baixo


def test_face_entre_blocos_cheios_some():
    assert len(_montar({(0, 0, 0): PEDRA, (1, 0, 0): PEDRA}).quads) == 10


def test_oclusao_no_canto():
    m = _montar({(0, 0, 0): PEDRA, (1, 1, 0): PEDRA})
    topo = [q for q in m.quads if np.ptp(q.P[:, 1]) == 0 and q.P[0, 1] == 1 and q.P[:, 0].max() == 1][0]
    assert topo.cor[:, 0].min() < 0.9 < topo.cor[:, 0].max()   # escurece só do lado da parede


def test_escada_para_leste_alta_no_leste():
    s = State.of("minecraft:oak_stairs", facing="east", half="bottom", shape="straight", waterlogged="false")
    m = _montar({(0, 0, 0): s})
    alto = [q for q in m.quads if q.P[:, 1].min() >= 0.99]
    assert alto and min(q.P[:, 0].min() for q in alto) >= 0.49


def test_escada_para_oeste_gira():
    s = State.of("minecraft:oak_stairs", facing="west", half="bottom", shape="straight", waterlogged="false")
    alto = [q for q in _montar({(0, 0, 0): s}).quads if q.P[:, 1].min() >= 0.99]
    assert max(q.P[:, 0].max() for q in alto) <= 0.51


def test_textura_conectada_muda_com_vizinho():
    t = State("oldstories:half_timber")
    so = _montar({(0, 0, 0): t})
    par = _montar({(0, 0, 0): t, (1, 0, 0): t})
    sul_so = sorted(tuple(q.UV.round(2).ravel()) for q in so.quads if q.P[:, 2].min() == 1)
    sul_par = sorted(tuple(q.UV.round(2).ravel()) for q in par.quads if q.P[:, 2].min() == 1 and q.P[:, 0].max() <= 1)
    assert len(sul_so) == 4 and sul_so != sul_par


def test_luz_de_bloco_a_noite():
    lanterna = State.of("minecraft:lantern", hanging="false", waterlogged="false")
    m = _montar({(0, 0, 0): PEDRA, (2, 1, 0): lanterna, (8, 0, 0): PEDRA})
    perto = [q for q in m.quads if np.ptp(q.P[:, 1]) == 0 and q.P[0, 1] == 1 and q.P[:, 0].max() == 1][0]
    longe = [q for q in m.quads if np.ptp(q.P[:, 1]) == 0 and q.P[0, 1] == 1 and q.P[:, 0].min() == 8][0]
    assert perto.cor_noite[:, 0].mean() > longe.cor_noite[:, 0].mean() + 0.2


def test_casa_vanilla_inteira():
    b = estrutura.carregar("vanilla:village/plains/houses/plains_armorer_house_1", REC)
    m = _montar(b, luz=False)
    assert m.faltando == {}
    assert folha.frente(b) == "oeste"


def test_frente_da_casinha():
    assert folha.frente(portao.casinha_da_forja()) == "sul"


def test_ladrilhos_emendam(tmp_path):
    b = {(x, 0, z): PEDRA for x in range(4) for z in range(4)}
    b[(1, 1, 1)] = State("oldstories:half_timber")
    ps = folha.ladrilhos(b, REC, tmp_path, escala=16, tam=32)
    txs = sorted({int(p.stem.split("_")[0]) for p in ps})
    tys = sorted({int(p.stem.split("_")[1]) for p in ps})
    W, H = 32 * len(txs), 32 * len(tys)
    big = np.asarray(desenhar(_montar(b), Orto(45, 30, 16, (W, H), ancora=(txs[0] * 32, tys[0] * 32))))
    for p in ps:
        tx, ty = map(int, p.stem.split("_"))
        pedaco = big[(ty - tys[0]) * 32:(ty - tys[0] + 1) * 32, (tx - txs[0]) * 32:(tx - txs[0] + 1) * 32]
        assert (np.asarray(Image.open(p)) == pedaco).all()
