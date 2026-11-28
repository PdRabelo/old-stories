"""O balcão em L (`bar_counter`): a mesa decide a mesma parte que o CounterBlock do mod, e o blockstate instalado
gira o modelo do canto para o lado que a regra diz."""
import json
from pathlib import Path

import pytest

from mesa.obra.kit import S, Obra
from mesa.obra.modulos import acabar

ASSETS = Path(__file__).resolve().parents[2] / "src/main/resources/assets/oldstories"
VOLTA = ["north", "east", "south", "west"]                       # sentido horário
PASSO = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}


def gira(d: str, n: int) -> str:
    return VOLTA[(VOLTA.index(d) + n) % 4]


def montar(pecas):
    """pecas: {(x, z): facing} -> {(x, z): part}."""
    o = Obra("teste_balcao")
    for (x, z), f in pecas.items():
        o.por(x, 0, z, S("oldstories:bar_counter", facing=f, part="single"))
    b = acabar(o)
    return {(x, z): b[(x, 0, z)].get("part") for (x, z) in pecas}


def rodado(pecas, n):
    """O mesmo arranjo girado n quartos de volta no sentido horário ((x, z) -> (-z, x))."""
    for _ in range(n):
        pecas = {(-z, x): gira(f, 1) for (x, z), f in pecas.items()}
    return pecas


def partes_rodadas(pecas, n):
    achado = montar(rodado(pecas, n))
    chaves = list(rodado({p: "north" for p in pecas}, n))
    return {orig: achado[novo] for orig, novo in zip(pecas, chaves)}


FILEIRA = {(0, 0): "north", (1, 0): "north", (2, 0): "north"}
# canto por fora: o braço leste olha o norte, o braço sul olha o oeste (freguês em volta)
FORA = {(0, 0): "north", (1, 0): "north", (2, 0): "north", (0, 1): "west", (0, 2): "west"}
# canto por dentro: o braço leste olha o norte, o braço norte olha o leste (freguês no vão)
DENTRO = {(0, 0): "north", (1, 0): "north", (2, 0): "north", (0, -1): "east", (0, -2): "east"}


@pytest.mark.parametrize("n", range(4))
def test_fileira(n):
    assert list(partes_rodadas(FILEIRA, n).values()) == ["left", "middle", "right"]


@pytest.mark.parametrize("n", range(4))
def test_canto_por_fora(n):
    p = partes_rodadas(FORA, n)
    assert p[(0, 0)] == "corner_out_left"
    assert [p[(1, 0)], p[(2, 0)], p[(0, 1)], p[(0, 2)]] == ["middle", "right", "middle", "left"]


@pytest.mark.parametrize("n", range(4))
def test_canto_por_dentro(n):
    p = partes_rodadas(DENTRO, n)
    assert p[(0, 0)] == "corner_in_left"
    assert [p[(1, 0)], p[(2, 0)], p[(0, -1)], p[(0, -2)]] == ["middle", "right", "middle", "left"]


@pytest.mark.parametrize("tipo,pecas", [("out", FORA), ("in", DENTRO)])
def test_a_peca_da_quina_virada_para_o_outro_braco_dobra_a_direita(tipo, pecas):
    outro = pecas[(0, 1 if tipo == "out" else -1)]
    p = montar({**pecas, (0, 0): outro})
    assert p[(0, 0)] == f"corner_{tipo}_right"
    assert p[(1, 0)] == "middle"


def test_costas_com_costas_nao_emenda_em_canto():
    p = montar({(0, 0): "north", (0, 1): "south"})
    assert set(p.values()) == {"single"}


def _caixa_girada(el, y):
    x0, _, z0 = el["from"]
    x1, _, z1 = el["to"]
    pts = [(x - 8, z - 8) for x in (x0, x1) for z in (z0, z1)]
    for _ in range(y // 90):
        pts = [(-z, x) for x, z in pts]
    xs, zs = [p[0] + 8 for p in pts], [p[1] + 8 for p in pts]
    return min(xs), min(zs), max(xs), max(zs)


def _frentes(facing, part):
    """As faces do bloco que são lado do freguês (as mesmas do CounterBlock.reaches)."""
    cw, ccw = gira(facing, 1), gira(facing, -1)
    return {"corner_out_left": {facing, ccw}, "corner_out_right": {facing, cw},
            "corner_in_left": {facing, cw}, "corner_in_right": {facing, ccw}}.get(part, {facing})


@pytest.mark.skipif(not (ASSETS / "blockstates/bar_counter.json").exists(), reason="balcão não instalado")
def test_blockstate_gira_o_modelo_para_a_frente_certa():
    estados = json.loads((ASSETS / "blockstates/bar_counter.json").read_text(encoding="utf-8"))["variants"]
    assert len(estados) == 4 * 8
    for chave, v in estados.items():
        props = dict(kv.split("=") for kv in chave.split(","))
        v = v[0] if isinstance(v, list) else v
        modelo = json.loads((ASSETS / f"models/{v['model'].split(':')[1]}.json").read_text(encoding="utf-8"))
        # a barra de latão passa rente à borda do bloco só nas faces do freguês; no canto por dentro, as duas
        # barras chegam pela quina, e as faces do freguês são as duas que se encontram nela
        barras = [_caixa_girada(el, v.get("y", 0)) for el in modelo["elements"]
                  if el["name"].startswith("rail") and not el["name"].startswith("rail_br")]
        if props["part"].startswith("corner_in"):
            xs = [c for b in barras for c in (b[0], b[2])]
            zs = [c for b in barras for c in (b[1], b[3])]
            quina = {"east" if sum(xs) / len(xs) > 8 else "west", "south" if sum(zs) / len(zs) > 8 else "north"}
            assert quina == _frentes(props["facing"], props["part"]), chave
            continue
        achadas = set()
        for x0, z0, x1, z1 in barras:
            fino_x, fino_z = x1 - x0 <= 1.01, z1 - z0 <= 1.01
            if fino_z and not fino_x:
                achadas.add("north" if z0 < 8 else "south")
            if fino_x and not fino_z:
                achadas.add("west" if x0 < 8 else "east")
        assert achadas == _frentes(props["facing"], props["part"]), chave
