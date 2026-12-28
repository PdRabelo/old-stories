"""As plantas do tamanho de casas da Várzea (mesa/terreno/gigantes.py) e o ar do bioma (som e partícula)."""

import math
from types import SimpleNamespace

import numpy as np

from mesa.terreno import arvores, gigantes
from osw.core.seeds import Rng

SP = {"gerador": "salgueiro_gigante", "log": "minecraft:oak_wood", "leaves": "minecraft:oak_leaves", "height": 30, "crown": 20,
      "trunk": 3, "luz": 11, "esporos": 4}


def _rampa(x, z):
    return int(round(x * 0.2))


def test_cortina_acompanha_o_chao():
    t = gigantes.salgueiro(SP, Rng(1, "a"), _rampa)
    fios = {}
    for (x, y, z), s in t.blocks.items():
        if s.name == "minecraft:vine":
            fios[(x, z)] = min(y, fios.get((x, z), 999))
    assert len(fios) > 150
    folga = np.array([y - _rampa(x, z) for (x, z), y in fios.items()])
    assert folga.min() >= 1, "nenhum fio entra na terra"
    for lado in (1, -1):                                       # na subida e na descida: um fio solto denuncia
        fora = np.array([y - _rampa(x, z) for (x, z), y in fios.items() if math.hypot(x, z) > 11 and x * lado > 4])
        assert len(fora) > 30 and (fora <= 5).mean() > 0.2, "cachos chegando perto do chão dos dois lados"


def test_livre_segura_a_copa():
    t = gigantes.salgueiro(SP, Rng(1, "a"), lambda x, z: 0, [(6, -4, 16, 4, 9)])
    baixo = [k for k in t.blocks if 6 <= k[0] <= 16 and -4 <= k[2] <= 4 and 0 <= k[1] < 9]
    assert not baixo, "nada da árvore no lugar da casa"


def test_mesma_semente_mesma_arvore():
    a, b = (gigantes.salgueiro(SP, Rng(5, "x"), _rampa) for _ in range(2))
    assert a.content_hash() == b.content_hash()


def test_nenufar_pisa_sem_buraco():
    t = gigantes.nenufar({"raio": 9, "corte": 90, "luz": 10}, Rng(1, "n"))
    folha = {(x, z) for (x, y, z), s in t.blocks.items() if y == 0}
    assert all(t.blocks[(x, 0, z)].name.endswith("carpet") for x, z in folha)
    assert {(x, z) for x in range(-3, 4) for z in range(-6, 1)} <= folha, "o miolo não tem buraco"
    assert (0, 7) not in folha, "o corte da folha fica para o sul"
    assert all(s.get("waterlogged") == "true" for (x, y, z), s in t.blocks.items() if y < 0), "a luz de baixo não seca a água"


def _chao(y, agua):
    f = np.zeros(y.shape, int)
    return SimpleNamespace(y=y, agua=agua, ingreme=f.astype(bool), tipo=f, tipos=["campo"], dist_agua=f + 9, margem=f, margens=[""],
                           molhado=agua > y)


def test_plantio_sob_medida():
    y = np.full((200, 200), 70)
    y[:, 120:] = 58
    agua = np.where(y < 62, 62, -10_000)
    veg = {"arvores": {"especies": {"s": SP}, "avulsas": [{"id": "a", "especie": "s", "em": [100, 100]}],
                       "nenufares": [{"id": "n", "em": [150, 100], "raio": 6}, {"id": "seco", "em": [80, 100], "raio": 6}]}}
    assert not arvores.checar(veg)
    a = arvores.plantar(_chao(y, agua), veg, "teste")
    assert [(p.x, p.z, p.y) for p in a.plantadas] == [(100, 100, 70), (150, 100, 62)], "o nenúfar assenta na água"
    assert any("seco" in n for n in a.notas)
    veg["arvores"]["bosques"] = [{"id": "b", "especies": [["s", 1]], "pontos": [[0, 0], [9, 0], [9, 9]]}]
    assert any("sob medida" in e for e in arvores.checar(veg))


def test_nada_nasce_debaixo_do_gigante():
    """A distância que vale é a maior das duas: a árvore comum pede 6, o gigante pede 34."""
    y = np.full((300, 300), 70)
    comum = {"gerador": "galhada", "log": "minecraft:oak_log", "leaves": "minecraft:oak_leaves", "height": 7, "trunk": 1,
             "root_length": 4, "distancia": 6, "variantes": 1}
    veg = {"arvores": {"especies": {"s": {**SP, "distancia": 34}, "c": comum}, "avulsas": [{"id": "a", "especie": "s", "em": [150, 150]}],
                       "bosques": [{"id": "b", "especies": [["c", 1]], "espaco": 8, "densidade": 1,
                                    "pontos": [[60, 60], [240, 60], [240, 240], [60, 240]]}]}}
    a = arvores.plantar(_chao(y, np.full_like(y, -10_000)), veg, "teste")
    perto = [math.hypot(p.x - 150, p.z - 150) for p in a.plantadas if p.especie == "c"]
    assert len(perto) > 50 and min(perto) >= 34


def test_bioma_da_varzea_tem_som_e_particula():
    from pathlib import Path
    import yaml
    from osw.export import datapack
    design = yaml.safe_load((Path(__file__).resolve().parents[1] / "design/biomes/continente.yaml").read_text(encoding="utf-8"))
    biomas = {b["id"]: SimpleNamespace(id=b["id"], spec=b) for b in design["biomes"]}
    mundo = SimpleNamespace(biomes=SimpleNamespace(list=list(biomas.values())))
    ef = datapack._biome(mundo, biomas["oldstories:campina_varzea"])["effects"]
    assert ef["particle"]["options"] == {"type": "minecraft:spore_blossom_air"} and 0 < ef["particle"]["probability"] < 0.05
    assert ef["additions_sound"]["sound"] == {"sound_id": "oldstories:amb.varzea"}
    simples = datapack._biome(mundo, biomas["oldstories:campina"])["effects"]
    assert not {"particle", "additions_sound", "ambient_sound"} & set(simples), "os outros biomas não mudam"
