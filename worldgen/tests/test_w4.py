"""W4: estradas entre lugares (A*, classes, pontes, junções), ligações servidas e `osw diff`."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from osw import roads as roads_mod
from osw.core.geom import polyline_nearest
from osw.core.items import Road
from osw.export import package
from osw.export.diff import diff
from osw.validate import _roads as validate_roads

DESIGN = Path(__file__).resolve().parent.parent / "design"


@pytest.fixture(scope="module")
def world(continent):
    return continent


@pytest.fixture(scope="module")
def links(world):
    return world.extra["road_links"]


@pytest.fixture(scope="module")
def link_roads(world, links):
    ids = {r for l in links for r in l["roads"]}
    return [r for r in world.items.roads if r.id in ids]


def _dense(road, step=1.0):
    """Amostras ao longo do eixo (x, z, y, tipo do segmento), uma a cada `step` blocos."""
    xs, zs, ys, kinds = [], [], [], []
    pts = road.points
    for i, ((ax, ay, az), (bx, by, bz)) in enumerate(zip(pts[:-1], pts[1:])):
        n = max(int(np.ceil(np.hypot(bx - ax, bz - az) / step)), 1)
        for k in range(n):
            t = k / n
            xs.append(ax + (bx - ax) * t)
            zs.append(az + (bz - az) * t)
            ys.append(ay + (by - ay) * t)
            kinds.append(road.kinds[i])
    xs.append(pts[-1][0])
    zs.append(pts[-1][2])
    ys.append(pts[-1][1])
    kinds.append(road.kinds[-1])
    return np.array(xs), np.array(zs), np.array(ys), np.array(kinds)


# ------------------------------------------------------------------ a rede que o design pediu

def test_every_link_is_served(links):
    """Toda ligação virou estrada ou foi atendida pela rede que já existia."""
    assert links, "o design não tem ligações"
    for l in links:
        assert l["roads"] or l["reused"], l


def test_network_connects_every_place_in_links(world):
    assert not validate_roads(world)


def test_pass_road_crosses_the_pass_instead_of_the_peaks(world, link_roads):
    """Pouso da Serra -> Forte do Corvo: o A* tem que achar o Passo do Corvo (os Dentes de Ferro passam
    de 180 e a estrada não aguenta subir isso)."""
    road = next(r for r in link_roads if r.id.startswith("pouso_da_serra__forte_do_corvo"))
    ys = np.array([p[1] for p in road.points])
    assert ys.max() < 140, ys.max()


# ------------------------------------------------------------------ o que o jogador sente andando

def test_slope_respects_the_class(world, link_roads):
    for road in link_roads:
        limit = world.road_spec["classes"][road.cls]["max_slope"]
        pts = np.array(road.points)
        run = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 2]))
        rise = np.abs(np.diff(pts[:, 1]))
        # folga de 0,0015 bloco: os pontos saem arredondados em 3 casas (o validador usa a mesma)
        over = rise - (limit * run + 0.0015)
        assert over.max() <= 0, (road.id, float((rise / np.maximum(run, 1e-9)).max()), limit)


def test_walking_the_road_never_finds_a_step_taller_than_one(world, link_roads):
    """Degrau de 2 blocos no eixo da estrada = trecho quebrado (o jogador não sobe)."""
    for road in link_roads:
        xs, zs, _, kinds = _dense(road)
        h = world.height(np.floor(xs).astype(np.int64), np.floor(zs).astype(np.int64))
        # topo sólido pela regra do jogo: o bloco y é sólido se y < h - 0,5
        floor = (np.ceil(h - 0.5 - 1e-9) - 1).astype(np.int64)
        ground = (kinds[:-1] == "ground") & (kinds[1:] == "ground")
        step = np.abs(np.diff(floor))
        bad = np.flatnonzero(ground & (step > 1))
        assert not len(bad), (road.id, [(int(xs[i]), int(zs[i]), int(step[i])) for i in bad[:5]])


def test_ground_stretches_stay_out_of_the_water(world, link_roads):
    sea = world.cfg.sea_level
    for road in link_roads:
        xs, zs, _, kinds = _dense(road, 2.0)
        ground = kinds == "ground"
        h = world.height(np.floor(xs[ground]).astype(np.int64), np.floor(zs[ground]).astype(np.int64))
        assert (h > sea).all(), road.id
        for river in world.items.rivers:
            x0, z0, x1, z1 = river.bbox(road.width)
            sel = ground & (xs >= x0) & (xs <= x1) & (zs >= z0) & (zs <= z1)
            if not sel.any():
                continue
            d, _, _ = polyline_nearest(xs[sel] + 0.5, zs[sel] + 0.5, river.xz())
            assert (d >= river.width / 2).all(), (road.id, river.id, float(d.min()))


def test_bridges_clear_the_water_level(world, link_roads):
    bridges = 0
    for road in link_roads:
        xs, zs, ys, kinds = _dense(road, 2.0)
        on = kinds == "bridge"
        if not on.any():
            continue
        bridges += 1
        for i in np.flatnonzero(on):
            levels = []
            for river in world.items.rivers:
                d, seg, _ = polyline_nearest(np.array([xs[i] + 0.5]), np.array([zs[i] + 0.5]), river.xz())
                if float(d[0]) < river.width / 2 + roads_mod.BRIDGE_MARGIN + road.width:
                    levels.append(river.points[int(seg[0])][1])
            assert levels, (road.id, xs[i], zs[i], "ponte sem rio embaixo")
            assert ys[i] >= max(levels) + roads_mod.BRIDGE_CLEARANCE - 1e-6, (road.id, ys[i], max(levels))
    assert bridges, "nenhuma ponte no continente: o teste não está provando nada"


# ------------------------------------------------------------------ junções (ramos aparados)

def _straight(rid, width, y, x0, x1, z):
    return Road(id=rid, width=width, points=[(x0, y, z), (x1, y, z)], kinds=["ground"], blocks={}, cls="real")


def test_a_path_on_top_of_an_existing_road_becomes_no_road():
    old = _straight("velha", 7.0, 70.0, 0, 1000, 0)
    path = [(10.0, 0.0), (990.0, 0.0)]
    assert roads_mod.branches(path, [old], 5.0, (70.0, 70.0)) == []


def test_a_detour_becomes_one_branch_joined_at_the_old_height():
    old = _straight("velha", 7.0, 70.0, 0, 1000, 0)
    path = [(10.0, 0.0), (300.0, 0.0), (500.0, 400.0), (700.0, 0.0), (990.0, 0.0)]
    parts = roads_mod.branches(path, [old], 5.0, (70.0, 70.0))
    assert len(parts) == 1
    pts, ends = parts[0]
    assert ends == (70.0, 70.0)                     # as duas pontas encostam na estrada velha
    assert max(abs(z) for _, z in pts) > 300        # o desvio todo está no ramo
    reach = (7.0 + 5.0) / 2 + roads_mod.JOIN_TOUCH_BAND        # as pistas se encostam na junção
    assert abs(pts[0][1]) <= reach and abs(pts[-1][1]) <= reach


def test_a_gate_off_the_pavement_still_gets_its_connector():
    """Portão a 30 blocos da pista: o ramo curto que liga os dois não pode ser aparado."""
    old = _straight("velha", 7.0, 70.0, 0, 1000, 0)
    path = [(500.0, -30.0), (500.0, 0.0)]
    parts = roads_mod.branches(path, [old], 5.0, (72.0, None))
    assert len(parts) == 1
    pts, ends = parts[0]
    assert ends[0] == 72.0 and ends[1] == 70.0
    assert pts[0] == (500.0, -30.0)


def test_astar_gives_the_same_path_twice(world):
    link = {"from": "porto_do_sul", "to": "vila_do_vale", "class": "real"}
    a, _ = roads_mod.link_path(world, world.road_spec, link, [])
    b, _ = roads_mod.link_path(world, world.road_spec, link, [])
    assert a[0] == b[0]


# ------------------------------------------------------------------ o validador pega o que der errado

def _fake(roads, places=None, links=None):
    return SimpleNamespace(items=SimpleNamespace(roads=roads), places=places or {},
                           extra={"road_links": links or [{"from": "a", "to": "b", "roads": [r.id for r in roads]}]})


def test_validator_catches_a_dead_end():
    a = _straight("a__b", 5.0, 70.0, 0, 200, 0)
    msgs = validate_roads(_fake([a]))
    assert any("ponta solta" in m for m in msgs), msgs


def test_validator_catches_a_road_paved_over_another():
    old = _straight("velha", 7.0, 70.0, 0, 1000, 0)
    new = _straight("a__b", 5.0, 70.0, 0, 1000, 1)
    msgs = validate_roads(_fake([old, new], links=[{"from": "a", "to": "b", "roads": ["a__b"]}]))
    assert any("anda em cima de" in m for m in msgs), msgs


def test_validator_catches_places_the_network_does_not_link():
    places = {"a": {"x": 0, "z": 0, "gates": [{"x": 0, "z": 0, "dir": None, "y": 70}]},
              "b": {"x": 900, "z": 900, "gates": [{"x": 900, "z": 900, "dir": None, "y": 70}]}}
    a = _straight("a__b", 5.0, 70.0, 0, 200, 0)
    msgs = validate_roads(_fake([a], places=places, links=[{"from": "a", "to": "b", "roads": ["a__b"]}]))
    assert any("não liga todos os lugares" in m for m in msgs), msgs


# ------------------------------------------------------------------ osw diff

def test_diff_sees_nothing_right_after_an_export(world, tmp_path):
    package.write(world, tmp_path)
    lines = diff(world, tmp_path)
    assert lines[0].startswith("0 região"), lines
    assert len(lines) == 1, lines


def test_diff_names_the_road_that_left_and_the_regions_it_touched(world, tmp_path):
    package.write(world, tmp_path)
    gone = next(r for r in world.items.roads if r.id.startswith("pouso_da_serra__forte_do_corvo"))
    keep = list(world.items.roads)
    try:
        world.items.roads = [r for r in keep if r.id != gone.id]
        lines = diff(world, tmp_path)
    finally:
        world.items.roads = keep
    assert not lines[0].startswith("0 região"), lines
    assert any(f"- {gone.id}" in l for l in lines), lines
