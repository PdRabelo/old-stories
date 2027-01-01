import json
from pathlib import Path

import numpy as np
import pytest

from osw.build.house import build_house
from osw.build.template import State, Template, rotate_state
from osw.core import nbt
from osw.core.geom import sample_bicubic
from osw.core.seeds import Rng
from osw.export import package
from osw.pipeline import build

DESIGN = Path(__file__).resolve().parent.parent / "examples" / "w0"


@pytest.fixture(scope="module")
def world():
    return build(DESIGN)


def test_export_is_deterministic():
    a = package.files(build(DESIGN))
    b = package.files(build(DESIGN))
    assert a.keys() == b.keys()
    for k in a:
        assert a[k] == b[k], k


def test_nbt_roundtrip():
    root = {"DataVersion": nbt.Int(3955), "name": "casa",
            "size": nbt.List(nbt.INT, [nbt.Int(1), nbt.Int(2), nbt.Int(3)]),
            "palette": nbt.List(nbt.COMPOUND, [{"Name": "minecraft:stone"}]),
            "empty": nbt.List(nbt.COMPOUND, [])}
    back = nbt.decode(nbt.write_gzip(root))
    assert back["DataVersion"].value == 3955
    assert [i.value for i in back["size"].items] == [1, 2, 3]
    assert back["palette"].items[0]["Name"] == "minecraft:stone"
    assert back["empty"].items == []


def test_template_nbt_guarda_cada_bloco_no_lugar():
    """A lista de blocos sai pronta do numpy: y, z, x na ordem, posição a partir de zero, e a paleta na ordem em que aparece."""
    t = Template()
    t.set(5, -2, 7, State.of("minecraft:oak_log", axis="x"))
    t.set(4, -2, 9, State.of("minecraft:oak_log", axis="x"))
    t.set(4, 300, 7, "minecraft:stone")
    d = nbt.decode(t.to_nbt(3955))
    assert [i.value for i in d["size"].items] == [2, 303, 3]
    assert [(tuple(i.value for i in b["pos"].items), b["state"].value) for b in d["blocks"].items] == [((1, 0, 0), 0), ((0, 0, 2), 0), ((0, 302, 0), 1)]
    assert [p["Name"] for p in d["palette"].items] == ["minecraft:oak_log", "minecraft:stone"]
    assert d["palette"].items[0]["Properties"] == {"axis": "x"}


def test_rotation_matches_minecraft_clockwise():
    s = State.of("minecraft:spruce_stairs", facing="north", half="bottom")
    assert rotate_state(s).get("facing") == "east"
    log = State.of("minecraft:stripped_spruce_log", axis="x")
    assert rotate_state(log).get("axis") == "z"
    pane = State.of("minecraft:glass_pane", north=True, east=False, south=False, west=False)
    r = rotate_state(pane)
    assert r.get("east") == "true" and r.get("north") == "false"
    t = Template()
    t.set(0, 0, 0, "minecraft:stone")
    t.set(2, 0, 0, "minecraft:dirt")      # 3 de largura em x, 1 em z
    assert t.rotated(1).size() == (1, 1, 3)


def test_house_has_door_windows_connected_and_fits():
    import yaml
    style = yaml.safe_load((DESIGN / "styles" / "costa.yaml").read_text(encoding="utf-8"))
    arch = yaml.safe_load((DESIGN / "archetypes" / "house.yaml").read_text(encoding="utf-8"))
    for i in range(20):
        res = build_house(style, arch, Rng("teste", i), 13, 13)
        t = res.template
        names = [s.name for s in t.blocks.values()]
        assert names.count("minecraft:spruce_door") == 2
        sx, _, sz = t.size()
        assert sx <= 13 and sz <= 13
        for s in t.blocks.values():
            if s.name == "minecraft:glass_pane":
                sides = [s.get(k) for k in ("north", "east", "south", "west")]
                assert sides.count("true") == 2, s


def test_bicubic_reproduces_grid_points():
    g = np.arange(36, dtype=np.float64).reshape(6, 6) * 3.0
    gx = np.array([2.0, 3.0])
    gz = np.array([2.0, 3.0])
    assert np.allclose(sample_bicubic(g, gx, gz, outside=0.0), [g[2, 2], g[3, 3]])


def test_world_pieces_sit_on_their_pads(world):
    pads = {p.id: p for p in world.items.pads}
    for piece in world.items.pieces:
        pad = pads[piece.id]
        assert piece.pos[1] + 3 == pad.y            # piso da casa no chão do lote
        h = world.height(np.array([pad.box[0] + 1]), np.array([pad.box[1] + 1]))[0]
        assert abs(h - (pad.y + 1)) < 1e-9


def test_lake_and_river_cut_terrain(world):
    lake = world.items.lakes[0]
    x0, z0, x1, z1 = lake.bbox()
    cx, cz = int((x0 + x1) / 2), int((z0 + z1) / 2)
    ground = world.height(np.array([cx]), np.array([cz]))[0] - 1
    assert ground < lake.level
    # trecho baixo do rio
    ground = world.height(np.array([400]), np.array([100]))[0] - 1
    assert ground < 68


def test_bridge_over_river(world):
    road = next(r for r in world.items.roads if r.id == "estrada_leste")
    assert any(road.bridge)
    for (x, y, z), b in zip(road.points, road.bridge):
        if b:
            assert y >= 68 + 3 - 1e-9


def test_region_vectors_cover_crossing_items(world):
    vec = package.region_vectors(world)
    # a estrada leste cruza x = 0 (borda entre r.-1.* e r.0.*)
    assert any(r["id"] == "estrada_leste" for r in vec[(-1, 0)]["roads"])
    assert any(r["id"] == "estrada_leste" for r in vec[(0, 0)]["roads"])


def test_golden_matches_model(world):
    g = package.golden_points(world)
    xs = np.array([p["x"] for p in g])
    zs = np.array([p["z"] for p in g])
    assert np.allclose(world.height(xs, zs), [p["h"] for p in g], atol=1e-3)
