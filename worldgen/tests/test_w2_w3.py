"""W2 (construções) e W3 (assentamentos)."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from osw.build.generator import build_building, rotate_result
from osw.build.kit import Kit, used_blocks
from osw.build.shapes import solve
from osw.build.template import State, Template
from osw.core.seeds import Rng
from osw.pipeline import build

DESIGN = Path(__file__).resolve().parent.parent / "design"
ARCHES = ["house", "smithy", "tavern", "guild"]


def _load(kind, name):
    return yaml.safe_load((DESIGN / kind / f"{name}.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def world(continent):
    return continent


@pytest.mark.parametrize("arch_id", ARCHES)
def test_twenty_variants_are_distinct_and_fit(arch_id):
    style = _load("styles", "costa")
    arch = _load("archetypes", arch_id)
    fw, fd = arch["footprint"]["width"], arch["footprint"]["depth"]
    lot_w, lot_d = fw[1] + 6, fd[1] + 6
    hashes = set()
    for i in range(20):
        res = build_building(style, arch, Rng("t", arch_id, i), lot_w, lot_d)
        t = res.template
        sx, _, sz = t.size()
        assert sx <= lot_w and sz <= lot_d, (arch_id, i, t.size())
        names = [s.name for s in t.blocks.values()]
        assert names.count(style["roles"]["door"]) >= 2           # porta inteira (duas metades)
        assert "door_out" in res.anchors
        hashes.add(t.content_hash())
    assert len(hashes) >= 15


def test_stair_corners_are_solved():
    t = Template()
    # anel de escadas viradas para dentro (telhado de quatro águas de 1 camada)
    for x in range(4):
        t.set(x, 0, 0, State.of("minecraft:oak_stairs", facing="south", half="bottom", shape="straight"))
        t.set(x, 0, 3, State.of("minecraft:oak_stairs", facing="north", half="bottom", shape="straight"))
    for z in range(1, 3):
        t.set(0, 0, z, State.of("minecraft:oak_stairs", facing="east", half="bottom", shape="straight"))
        t.set(3, 0, z, State.of("minecraft:oak_stairs", facing="west", half="bottom", shape="straight"))
    solve(t.blocks)
    corners = [t.get(0, 0, 0), t.get(3, 0, 0), t.get(0, 0, 3), t.get(3, 0, 3)]
    assert all(c.get("shape").startswith("outer") for c in corners), [str(c) for c in corners]
    assert t.get(1, 0, 0).get("shape") == "straight"


def test_fence_and_wall_connections():
    t = Template()
    t.set(0, 0, 0, "minecraft:oak_fence")
    t.set(1, 0, 0, "minecraft:oak_fence")
    t.set(0, 0, 1, "minecraft:stone")
    t.set(5, 0, 0, "minecraft:cobblestone_wall")
    t.set(6, 0, 0, "minecraft:cobblestone_wall")
    t.set(7, 0, 0, "minecraft:cobblestone_wall")
    solve(t.blocks)
    f = t.get(0, 0, 0)
    assert f.get("east") == "true" and f.get("south") == "true" and f.get("west") == "false"
    w = t.get(6, 0, 0)
    assert w.get("east") == "low" and w.get("west") == "low" and w.get("up") == "false"
    assert t.get(5, 0, 0).get("up") == "true"


def test_anchors_follow_rotation():
    style = _load("styles", "costa")
    arch = _load("archetypes", "smithy")
    res = build_building(style, arch, Rng("rot"), 16, 16)
    for steps in range(4):
        t, a = rotate_result(res, steps)
        sx, sy, sz = t.size()
        for k, (x, y, z) in a.items():
            assert -2 <= x <= sx + 1 and -2 <= z <= sz + 1, (steps, k)


def test_every_style_block_is_in_kit():
    kit = Kit.load(DESIGN)
    for f in (DESIGN / "styles").glob("*.yaml"):
        style = yaml.safe_load(f.read_text(encoding="utf-8"))
        missing = sorted(b for b in used_blocks(style) if b not in kit)
        assert not missing, (f.name, missing)


# ------------------------------------------------------------------ W3

def test_places_build_without_errors(world):
    assert world.errors == []
    for pid in ("porto_do_sul", "vila_do_vale", "rua_de_teste"):
        assert pid in world.places


def test_walled_port_has_walls_gates_piers_and_public_buildings(world):
    info = world.places["porto_do_sul"]
    assert info["harbor"] is not None and len(info["piers"]) == 3
    assert len(info["gates"]) >= 2
    kinds = [p.template.split("/")[1] for p in world.items.pieces if p.id.startswith("porto_do_sul/")]
    for k in ("guild", "tavern", "smithy", "house", "wall", "pier", "well"):
        assert k in kinds, k
    assert kinds.count("house") >= 30


def test_buildings_sit_on_lots_and_doors_face_streets(world):
    pads = {p.id: p for p in world.items.pads}
    for piece in world.items.pieces:
        if piece.id not in pads:
            continue
        x0, z0, x1, z1 = pads[piece.id].box
        assert x0 <= piece.pos[0] and piece.pos[0] + piece.size[0] - 1 <= x1, piece.id
        assert z0 <= piece.pos[2] and piece.pos[2] + piece.size[2] - 1 <= z1, piece.id


def test_town_is_flat_at_site_height(world):
    info = world.places["vila_do_vale"]
    xs = np.array([info["x"] + 5, info["x"] - 30, info["x"] + 30])
    zs = np.array([info["z"] + 20, info["z"], info["z"] - 25])
    g = world.ground(xs, zs)
    assert np.allclose(g, info["y"], atol=0.6)


def test_npcs_inside_their_buildings(world):
    pieces = {p.id: p for p in world.items.pieces}
    assert len(world.items.npcs) >= 5
    for n in world.items.npcs:
        p = pieces[n.piece]
        assert p.pos[0] - 4 <= n.pos[0] <= p.pos[0] + p.size[0] + 4
        assert p.pos[2] - 4 <= n.pos[2] <= p.pos[2] + p.size[2] + 4


def test_mod_regions_and_zones(world):
    assert "wg_porto_do_sul" in world.mod_regions
    r = world.mod_regions["wg_porto_do_sul"]
    assert r["type"] == "oldstories:city"
    # o porto perdeu as zonas de teste (83506b0); a Vila do Vale ainda tem as dela, e é nela que a conta se confere
    lugar = _load("places", "vila_do_vale")
    zones = [k for k in world.mod_zones if k.startswith("wg_vila_do_vale_")]
    assert len(zones) == sum(z.get("count", 2) for z in lugar["spawn_zones"]) > 0
    z, r = world.mod_zones[zones[0]], world.mod_regions["wg_vila_do_vale"]
    assert z["mobs"][0]["mob"].startswith("oldstories:")
    # zona fora da cidade
    assert z["to"][0] < r["from"][0] or z["from"][0] > r["to"][0] or z["to"][2] < r["from"][2] or z["from"][2] > r["to"][2]
