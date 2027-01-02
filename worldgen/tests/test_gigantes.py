"""As plantas do tamanho de casas da Várzea (mesa/terreno/gigantes.py) e o ar do bioma (som e partícula)."""

import math
from types import SimpleNamespace

import numpy as np

from mesa.terreno import arvores, chao, gigantes, plantas
from osw.core.seeds import Rng

SP = {"gerador": "salgueiro_gigante", "log": "minecraft:oak_wood", "leaves": "minecraft:oak_leaves", "height": 30, "crown": 20,
      "trunk": 3, "luz": 11, "esporos": 4, "nepentes": 8, "pendurados": 20, "raizes": 0.3, "musgo": 0.2, "cogumelos": 10}


def _rampa(x, z):
    return int(round(x * 0.2))


def test_cortina_acompanha_o_chao():
    t = gigantes.salgueiro(SP, Rng(1, "a"), _rampa)
    fios = {}
    for (x, y, z), s in t.blocks.items():
        if s.name == plantas.CORTINA:
            fios[(x, z)] = min(y, fios.get((x, z), 999))
    assert len(fios) > 150
    folga = np.array([y - _rampa(x, z) for (x, z), y in fios.items()])
    assert folga.min() >= 1, "nenhum fio entra na terra"
    for lado in (1, -1):                                       # na subida e na descida: um fio solto denuncia
        fora = np.array([y - _rampa(x, z) for (x, z), y in fios.items() if math.hypot(x, z) > 11 and x * lado > 4])
        assert len(fora) > 30 and (fora <= 5).mean() > 0.2, "cachos chegando perto do chão dos dois lados"


def test_salgueiro_vestido():
    t = gigantes.salgueiro(SP, Rng(1, "a"), _rampa)
    nomes = [s.name for s in t.blocks.values()]
    assert nomes.count(plantas.NEPENTE) >= 6 and nomes.count(plantas.ACHADO) >= 15
    assert all(nomes.count(n) > 5 for n in (plantas.RAIZ, plantas.MUSGO, plantas.COGUMELO))
    assert not {"minecraft:vine", "minecraft:chain"} & set(nomes)
    assert {s.get("look") for s in t.blocks.values() if s.name == plantas.ACHADO} == set("01234567"), "os oito achados"
    for (x, y, z), s in t.blocks.items():
        cima = t.blocks.get((x, y + 1, z))
        if s.name in (plantas.NEPENTE, plantas.ACHADO):
            assert cima.name == plantas.CORDA and y > _rampa(x, z) + 2, "na ponta da corda, acima da cabeça"
        elif s.name in plantas.COLUNAS:
            baixo = t.blocks.get((x, y - 1, z))
            assert cima is not None, f"{s.name} solto no ar"
            liga = (cima.name == s.name, baixo is not None and baixo.name == s.name)
            assert s.get("part") == {(True, True): "middle", (True, False): "base", (False, True): "top", (False, False): "single"}[liga]
        elif s.name == plantas.COGUMELO:
            dx, dz = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}[s.get("facing")]
            assert t.blocks[(x - dx, y, z - dz)].name == SP["log"], "o cogumelo encosta na casca"


def test_livre_segura_a_copa():
    t = gigantes.salgueiro(SP, Rng(1, "a"), lambda x, z: 0, [(6, -4, 16, 4, 9)])
    baixo = [k for k in t.blocks if 6 <= k[0] <= 16 and -4 <= k[2] <= 4 and 0 <= k[1] < 9]
    assert not baixo, "nada da árvore no lugar da casa"


def test_mesma_semente_mesma_arvore():
    a, b = (gigantes.salgueiro(SP, Rng(5, "x"), _rampa) for _ in range(2))
    assert a.content_hash() == b.content_hash()


def test_nenufar_pisa_sem_buraco():
    t = gigantes.nenufar({"raio": 9, "corte": 90, "flor": True}, Rng(1, "n"))
    folha = {(x, z) for (x, y, z), s in t.blocks.items() if y == 0}
    assert all(t.blocks[(x, 0, z)].name == plantas.FOLHA for x, z in folha)
    for (x, z) in folha:
        for lado, dx, dz in plantas.VIZ:
            assert (t.blocks[(x, 0, z)].get(lado) == "true") == ((x + dx, z + dz) in folha), "a borda fica só na beira"
    assert {(x, z) for x in range(-3, 4) for z in range(-6, 1)} <= folha, "o miolo não tem buraco"
    assert (0, 7) not in folha, "o corte da folha fica para o sul"
    assert not [k for k in t.blocks if k[1] < 0], "nada dentro da água"
    flor = {(x, z): s for (x, y, z), s in t.blocks.items() if y == 1}
    assert flor.keys() <= folha
    assert all(s.name == plantas.LOTUS for s in flor.values())
    assert sorted(s.get("look") for s in flor.values()) == ["0", "1", "1", "1", "1", "2", "2", "2", "2"]


def _chao(y, agua):
    f = np.zeros(y.shape, int)
    return SimpleNamespace(y=y, agua=agua, ingreme=f.astype(bool), tipo=f, tipos=["campo"], dist_agua=f + 9, margem=f, margens=[""],
                           molhado=agua > y, tem_agua=lambda x, z: agua[z, x] > y[z, x])


def _coluna(nome, y, agua, alto=1):
    um = np.zeros((1, 1), int)
    c = chao.Chao(origem=(100, 200), y=um + y, agua=um + agua, ingreme=um > 0, bioma=um, topo=um, padrao=um, planta=um + 1, alto=um + alto,
                  tipo=um, dist_agua=um, paleta=["minecraft:mud"], plantas=["", nome])
    chao._plantas_validas(c)
    return chao.blocos_da_coluna(c, 0, 0)


def test_chao_planta_a_forja():
    seco = _coluna(plantas.JUNCO, 64, chao.SEM_AGUA, 3)
    assert [(y, s.get("part"), s.get("waterlogged")) for y, s in seco] == [(65, "base", "false"), (66, "middle", "false"), (67, "top", "false")]
    raso = _coluna(plantas.JUNCO, 60, 62, 4)
    assert [(y, s.get("waterlogged")) for y, s in raso] == [(61, "true"), (62, "true"), (63, "false"), (64, "false")], "o pé fica na água"
    assert not _coluna(plantas.JUNCO, 55, 62, 9), "no fundo não nasce"
    (y, s), = _coluna(plantas.FLOR_DAGUA, 60, 62)
    assert y == 63 and s.get("face") == "floor" and s.get("look") in "0123"
    assert not _coluna(plantas.FLOR_DAGUA, 64, chao.SEM_AGUA), "a flor só na água"
    assert not _coluna("oldstories:healer_herb", 60, 62), "a erva só no seco"
    (y, s), = _coluna("oldstories:healer_herb[stage=2]", 64, chao.SEM_AGUA)
    assert (y, s.name, s.get("stage")) == (65, "oldstories:healer_herb", "2")
    veg = {"chao": {"tipos": {"t": {"topo": {"minecraft:mud": 1}, "plantas": {"mistura": {"oldstories:willow_rope": 1}}}}}}
    assert any("não sabe pôr" in e for e in chao.checar(veg))


def test_estados_existem_no_mod():
    """Todo estado que o gerador escreve está no blockstate: nome ou valor errado some calado no jogo."""
    import json
    import re
    from mesa.obra.kit import BLOCKSTATES
    blocos = list(gigantes.salgueiro(SP, Rng(1, "a"), _rampa).blocks.values())
    blocos += gigantes.nenufar({"raio": 9, "corte": 90, "flor": True}, Rng(1, "n")).blocks.values()
    blocos += [plantas.no_chao(n, x, 7) for n in plantas.NO_CHAO for x in range(40)] + [s for _, s in plantas.coluna(plantas.JUNCO, 0, 4, 1)]
    for s in {s for s in blocos if s.name.startswith("oldstories:")}:
        txt = (BLOCKSTATES / f"{s.name.split(':')[1]}.json").read_text(encoding="utf-8")
        d = json.loads(txt)
        for k, v in s.props:
            if k == "waterlogged":
                continue
            if "variants" in d:
                valores = set(re.findall(rf"(?:^|,){k}=([^,\n]+)", "\n".join(d["variants"]), re.M))
            else:
                valores = {q for w in re.findall(rf'"{k}":\s*"([^"]+)"', txt) for q in w.split("|")}
            assert not valores or v in valores or (k, v) == ("vein", "none"), f"{s.name}: {k}={v} não existe (há {sorted(valores)})"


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


def test_a_folha_se_recorta_em_volta_da_obra():
    from mesa.terreno.arvores import Arvores, Plantada, aparar_folhas
    t = gigantes.nenufar({"raio": 6, "corte": 90}, Rng(1, "n"))
    antes = {(x, z) for x, y, z in t.blocks if y == 0}
    arv = Arvores([Plantada(100, 200, 62, "nenufar_f", 0, "f")], {"nenufar_f": [t]}, [])
    tabua, ar = plantas.State.of("minecraft:spruce_planks"), plantas.State.of("minecraft:air")
    estrado = {(100 + x, 63, 200 + z): tabua if x == -2 else ar for x in (-2, -1) for z in (-2, -1)} | {(100, 64, 200): tabua}          # o que está um acima não corta
    assert aparar_folhas(arv, estrado) == 4
    folha = {(x, z) for x, y, z in t.blocks if y == 0}
    assert antes - folha == {(-2, -2), (-2, -1), (-1, -2), (-1, -1)}
    for x, z in folha:
        for lado, dx, dz in plantas.VIZ:
            assert (t.blocks[x, 0, z].get(lado) == "true") == ((x + dx, z + dz) in folha | {(-2, -2), (-2, -1)}), "a beirada sobe contra o vão, e contra a tábua o tampo só encosta"
    assert aparar_folhas(arv, estrado) == 0
