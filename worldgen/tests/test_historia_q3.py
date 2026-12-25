"""Q3 do modelo de história (docs/HISTORIA_MODELO.md seção 9): o NPC no posto da construção do ocupante, H18, o
mapa da camada História da mesa e a marca gancho."""
import copy
import json
import shutil
from pathlib import Path

import pytest
import yaml

from conftest import HISTORIA_CONGELADA, catalogo_congelado
from historia.carregar import carregar
from historia.gerar import compilar
from historia.mapa import mapa
from historia.problemas import Problema
from historia.verificar import verificar
from mesa.dados import carregar as carregar_vitrine, erros_marcas
from mesa.obra.kit import Obra, S
from mesa.obra.modulos import porta
from mesa.postos import ARQUIVO, YAW, andavel, calcular, no_mundo, postos_locais

REPO = Path(__file__).resolve().parents[2]
CAMPINA = REPO / "worldgen" / "vitrines" / "ensaio"


@pytest.fixture(scope="session")
def cat():
    return catalogo_congelado()


@pytest.fixture
def hist(tmp_path):
    d = tmp_path / "historia"
    shutil.copytree(HISTORIA_CONGELADA, d)
    return d


def mudar(p, f):
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    f(d)
    p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")


def tem(ps, cod, sev="erro", trecho=""):
    return any(p.codigo == cod and p.severidade == sev and trecho in p.mensagem for p in ps)


# --------------------------------------------------------------------------------------------- postos

def _casinha(com_posto=False, com_porta=True) -> tuple[Obra, dict]:
    """Uma sala 5x5 de pedra com piso em y=0 (andável em y=1) e porta no sul (z=6)."""
    o = Obra("casinha")
    o.frente = "sul"
    for x in range(0, 7):
        for z in range(0, 7):
            o.por(x, 0, z, S("stone"))
            for y in (1, 2, 3):
                if x in (0, 6) or z in (0, 6):
                    o.por(x, y, z, S("stone"))
            o.por(x, 4, z, S("stone"))
    o.comodo("sala", 1, 1, 1, 5, 3, 5)
    if com_porta:
        porta(o, 3, 1, 6, "south")
    if com_posto:
        o.posto("bancada", 2, 1, 2, "leste")
    return o, {p: s for p, s in o.b.items() if s.name != "minecraft:air"}


def test_posto_declarado_vence():
    o, b = _casinha(com_posto=True)
    assert postos_locais(o, b) == [{"nome": "bancada", "x": 2, "y": 1, "z": 2, "olhar": "east", "de": "obra"}]


def test_posto_da_porta_dois_para_dentro_olhando_para_fora():
    o, b = _casinha()
    p = postos_locais(o, b)[0]
    assert (p["nome"], p["x"], p["y"], p["z"], p["olhar"]) == ("porta", 3, 1, 4, "south")
    assert andavel(b, 3, 1, 4)


def test_sem_porta_fica_no_meio():
    o, b = _casinha(com_porta=False)
    p = postos_locais(o, b)[0]
    assert p["de"] == "meio" and andavel(b, p["x"], p["y"], p["z"]) and (p["x"], p["z"]) == (3, 3)


def test_posto_olhar_invalido():
    with pytest.raises(ValueError):
        Obra("x").posto("a", 0, 0, 0, "cima")


def test_no_mundo_gira_como_a_obra():
    p = {"nome": "a", "de": "obra", "x": 2, "y": 1, "z": 5, "olhar": "south"}
    w = no_mundo(p, (100, 200), 90, 70, (-1024, -1024))
    # (x, z) -> (-z, x) a cada 90 graus; o sul vira oeste (yaw 90)
    assert w["local"] == [95, 202] and (w["x"], w["y"], w["z"]) == (-1024 + 95.5, 71, -1024 + 202.5)
    assert w["olhar"] == 90 and w["lado"] == "west" and YAW["west"] == 90


def test_postos_json_em_dia_com_as_obras():
    """O postos.json versionado bate com as obras de agora (mudou a obra? rode `python -m mesa postos`)."""
    rel = REPO / "worldgen" / "out" / "terreno" / "construir.json"
    if not rel.exists():
        pytest.skip("sem o relatório do último construir")
    from mesa.terreno import guardado
    if guardado.vitrine_de() != "ensaio":        # out/terreno é um só: as obras de lote do ensaio leem o chão dele
        pytest.skip(f"o lugar guardado é de {guardado.vitrine_de()}, não do ensaio (rode `mesa --vitrine ensaio terreno`)")
    atual = calcular(CAMPINA, json.loads(rel.read_text(encoding="utf-8")))
    gravado = json.loads((CAMPINA / ARQUIVO).read_text(encoding="utf-8"))["construcoes"]
    assert atual == gravado
    assert gravado["taverna"]["postos"][0]["nome"] == "balcao"


# --------------------------------------------------------------------------------------------- catálogo e H18

def test_campina_limpa_e_com_lugar(cat):
    h = carregar(HISTORIA_CONGELADA)
    assert verificar(h, cat) == []
    for nid in ("taverneiro", "pescador", "fazendeiro_das_ervas", "herbalista_da_granja"):
        pos, motivo = cat.lugar_do_ocupante(h.npcs[nid].ocupante)
        assert pos is not None, motivo


def test_gerar_escreve_a_posicao_do_posto(cat):
    comp = compilar(carregar(HISTORIA_CONGELADA), cat)
    j = next(v for k, v in comp.arquivos.items() if k.endswith("npc/taverneiro.json"))
    pos, _ = cat.lugar_do_ocupante("ensaio/taverneiro")
    assert j["position"] == {"x": pos["x"], "y": pos["y"], "z": pos["z"], "yaw": pos["olhar"],
                             "dimension": "minecraft:overworld"}
    assert j["occupant"] == "ensaio/taverneiro"


def test_h18_ocupante_e_posicao_juntos(hist, cat):
    mudar(hist / "campina/npcs/pescador.yaml", lambda d: d.update(posicao={"x": 1, "y": 2, "z": 3}))
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H18", trecho="'ocupante' e 'posicao'")


def test_h18_ocupante_repetido(hist, cat):
    mudar(hist / "campina/npcs/pescador.yaml", lambda d: d.update(ocupante="ensaio/taverneiro"))
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H18", trecho="já é do NPC")


def test_h18_construcao_fora_do_jogo_e_aviso(hist, cat):
    c2 = copy.deepcopy(cat)
    del c2.postos["ensaio"]["taverna"]
    ps = verificar(carregar(hist), c2, roteiros=False)
    assert tem(ps, "H18", "aviso", "ainda não aparece no jogo") and not tem(ps, "H18")
    j = next(v for k, v in compilar(carregar(hist), c2).arquivos.items() if k.endswith("npc/taverneiro.json"))
    assert "position" not in j


def test_h18_posto_escolhido_inexistente(hist, cat):
    c2 = copy.deepcopy(cat)
    c2.ocupantes["ensaio/taverneiro"]["posto"] = "adega"
    ps = verificar(carregar(hist), c2, roteiros=False)
    assert tem(ps, "H18", "aviso", "não tem o posto 'adega'")


def test_h18_npc_sem_ocupante_em_regiao_com_vitrine(hist, cat):
    mudar(hist / "campina/npcs/pescador.yaml", lambda d: d.pop("ocupante"))
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H18", "aviso", "sem ocupante")


# --------------------------------------------------------------------------------------------- o mapa da mesa

def test_mapa_da_campina(hist, cat):
    d = hist / "campina" / "arcos" / "recados"
    d.mkdir(parents=True)
    (d / "arco.yaml").write_text("titulo: Recados\npremissa: teste\nnpcs: [taverneiro, pescador]\n", encoding="utf-8")
    (d / "recado_ao_pescador.yaml").write_text(
        "tipo: lateral\ntitulo: Recado\noferece: taverneiro\nobjetivos:\n  - chegar: marca:u0004\n"
        "  - falar: pescador\nrecompensas: [xp 10]\nfalas:\n  oferta: {fala: \"Leve um recado.\"}\n",
        encoding="utf-8")
    h = carregar(hist)
    ps = verificar(h, cat, roteiros=False)
    assert ps == [], "\n".join(map(str, ps))
    m = mapa(h, cat, ps + [Problema("H00", "erro", "quest:recado_ao_pescador.falas.oferta", "x")], "ensaio")
    assert {n["id"] for n in m["npcs"] if not n.get("aposentado")} == {
        "taverneiro", "pescador", "fazendeiro_das_ervas", "herbalista_da_granja", "atendente_da_guilda",
        "ferreiro"}
    tav = next(n for n in m["npcs"] if n["id"] == "taverneiro")
    assert tav["construcao"] == "taverna" and {"id": "recado_ao_pescador", "papel": "oferece"} in tav["quests"]
    q = next(x for x in m["quests"] if x["id"] == "recado_ao_pescador")
    assert q["objetivos"][0]["lugar"]["ref"] == "marca:u0004" and q["objetivos"][1]["texto"] == "falar com Pescador"
    lig = next(a for a in m["arcos"] if a["id"] == "campina/recados")["ligacoes"]
    assert any(x.get("para_npc") == "pescador" for x in lig) and any("para_lugar" in x for x in lig)
    assert m["problemas"][0]["ponto"] == tav["ponto"]          # o problema da quest aparece em quem oferece
    assert mapa(h, cat, [], "outra")["npcs"] == []


# --------------------------------------------------------------------------------------------- gancho

def test_marca_gancho():
    v = carregar_vitrine(CAMPINA)
    ok = {"id": "u9001", "tipo": "gancho", "autor": "usuario", "estado": "aceita", "pontos": [[10, 10]], "texto": "x"}
    assert erros_marcas(v, [ok]) == []
    ruim = dict(ok, pontos=[[10, 10], [11, 11]])
    assert any("um ponto só" in e for e in erros_marcas(v, [ruim]))
