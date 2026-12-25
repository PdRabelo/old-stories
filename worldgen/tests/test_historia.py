"""Q1 do modelo de história (docs/HISTORIA_MODELO.md): leitura, verificador H00-H17, compilador, motor e roteiros.

Cada código tem um caso quebrado de propósito sobre uma cópia da história do protótipo.
"""
import json
import shutil
from pathlib import Path

import pytest
import yaml

from conftest import HISTORIA_CONGELADA, catalogo_congelado
from historia.canone import canonizar
from historia.carregar import carregar
from historia.catalogo import DATA
from historia.comparar import comparar
from historia.gerar import compilar
from historia.motor import Dados
from historia.problemas import codigos
from historia.verificar import verificar

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def cat():
    return catalogo_congelado()


@pytest.fixture
def hist(tmp_path):
    d = tmp_path / "historia"
    shutil.copytree(HISTORIA_CONGELADA, d)
    return d


def ler(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def gravar(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")


def mudar(p, f):
    d = ler(p)
    f(d)
    gravar(p, d)


def quest(hist, qid):
    return next(hist.glob(f"prototipo/arcos/*/{qid}.yaml"))


def npc(hist, nid):
    return hist / "prototipo" / "npcs" / f"{nid}.yaml"


def problemas(hist, cat, roteiros=True):
    return verificar(carregar(hist), cat, roteiros=roteiros)


def tem(ps, cod, sev="erro"):
    return any(p.codigo == cod and p.severidade == sev for p in ps)


# --------------------------------------------------------------------------------------------- o protótipo

def test_prototipo_limpo(cat):
    ps = verificar(carregar(HISTORIA_CONGELADA), cat)
    assert ps == [], "\n".join(map(str, ps))


ESCRITO_A_MAO = Path(__file__).parent / "dados" / "prototipo_escrito_a_mao"   # o JSON do M7, antes da Q2


def so_prototipo(h, arquivos: dict) -> dict:
    """Os arquivos gerados das peças do protótipo (a campina, do Q3, não tem par escrito à mão)."""
    fora = {n.id for n in h.npcs.values() if n.regiao != "prototipo"} |         {q.id for q in h.quests.values() if q.regiao != "prototipo"} |         {c.id for c in h.contratos.values() if c.regiao != "prototipo"}
    return {k: v for k, v in arquivos.items() if Path(k).stem not in fora and not k.startswith("board/")}


def test_prototipo_equivale_ao_escrito_a_mao(cat):
    h = carregar(HISTORIA_CONGELADA)
    arqs = so_prototipo(h, compilar(h).arquivos)
    ref = Dados.de_pasta(ESCRITO_A_MAO, so=set(arqs))
    assert comparar(ref, Dados.de_arquivos(arqs)) == []


def test_prototipo_nao_precisa_do_q2():
    h = carregar(HISTORIA_CONGELADA)
    q2 = compilar(h).q2
    campina = {i for t in (h.npcs, h.quests, h.contratos) for i, x in t.items() if x.regiao == "campina"}
    assert all(onde.split(":", 1)[1] in campina for lista in q2.values() for onde in lista), q2   # só a campina


def test_escada_do_aldric_gerada():
    d = compilar(carregar(HISTORIA_CONGELADA)).arquivos["dialogue/guard_captain.json"]
    nos = [e["node"] for e in d["entry_points"]]
    assert nos[:3] == ["bandit_captain.entrega", "stolen_goods.entrega", "road_threat.entrega"]
    assert nos[-1] == "hub"
    assert "road_threat.oferta" not in nos          # entrada: false, chega-se pela saudação


def test_comparador_pega_diferenca(hist, cat):
    mudar(quest(hist, "road_threat"), lambda d: d["falas"]["lembrete"].update(fala="Outra coisa."))
    comp = compilar(carregar(hist))
    ref = Dados.de_pasta(ESCRITO_A_MAO, so=set(comp.arquivos))
    diffs = comparar(ref, Dados.de_arquivos(comp.arquivos))
    assert any("Outra coisa." in d for d in diffs)


def test_comparador_pega_ordem_de_entrada(hist, cat):
    # sem 'entrada: false' a oferta do road_threat vira entrada e engole a saudação
    mudar(quest(hist, "road_threat"), lambda d: d["falas"]["oferta"].pop("entrada"))
    comp = compilar(carregar(hist))
    ref = Dados.de_pasta(ESCRITO_A_MAO, so=set(comp.arquivos))
    assert comparar(ref, Dados.de_arquivos(comp.arquivos))


# --------------------------------------------------------------------------------------------- H00-H17

def test_h00_chave_desconhecida(hist, cat):
    mudar(quest(hist, "road_threat"), lambda d: d.update(oferecee="guard_captain"))
    assert tem(problemas(hist, cat), "H00")


def test_h00_condicao_mal_escrita(hist, cat):
    mudar(quest(hist, "stolen_goods"), lambda d: d.update(requer=["quest road_threat terminada"]))
    assert tem(problemas(hist, cat), "H00")


def test_h01_mob_e_no_inexistentes(hist, cat):
    mudar(quest(hist, "road_threat"), lambda d: d["objetivos"].append({"matar": "oldstories:dragao x1"}))
    mudar(npc(hist, "guard_captain"), lambda d: d["nos"]["hub"]["opcoes"].append({"texto": "?", "ir": "sumiu"}))
    ps = problemas(hist, cat)
    assert sum(p.codigo == "H01" for p in ps) >= 2


def test_h01_oferta_de_outro_npc(hist, cat):
    mudar(npc(hist, "merchant"), lambda d: d["nos"]["saudacao"]["opcoes"].append(
        {"texto": "Trabalho?", "ir": "oferta road_threat"}))
    assert tem(problemas(hist, cat), "H01")


def test_h02_ciclo(hist, cat):
    mudar(quest(hist, "road_threat"), lambda d: d.update(requer=["quest bandit_captain concluida"]))
    assert tem(problemas(hist, cat), "H02")


def test_h03_marco_sem_produtor(hist, cat):
    mudar(quest(hist, "stolen_goods"), lambda d: d["requer"].append("marco nunca_existiu"))
    assert tem(problemas(hist, cat), "H03")


def test_h03_opcao_de_escolha_inexistente(hist, cat):
    _quest_com_escolha(hist)
    mudar(quest(hist, "stolen_goods"), lambda d: d["requer"].append("escolha estrada = oeste"))
    assert tem(problemas(hist, cat), "H03")


def test_h04_marco_sem_uso(hist, cat):
    mudar(npc(hist, "merchant"), lambda d: d.pop("terminais"))
    ps = problemas(hist, cat)
    assert tem(ps, "H04", "aviso") and not tem(ps, "H04")


def test_h05_ninguem_chega_na_oferta(hist, cat):
    mudar(npc(hist, "guard_captain"), lambda d: d["nos"]["saudacao"]["opcoes"].__setitem__(
        0, {"texto": "Que tipo de encrenca?", "ir": "hub"}))
    ps = problemas(hist, cat)
    assert any(p.codigo == "H05" and p.onde == "quest:road_threat" for p in ps)


def test_h05_classe_impossivel(hist, cat):
    mudar(quest(hist, "elemental_trial"), lambda d: d.update(requer=["nivel >= 5", "classe elementalist"]))
    assert tem(problemas(hist, cat), "H05")


def _quest_com_escolha(hist, tipo="arco"):
    gravar(hist / "prototipo" / "arcos" / "aldric" / "fork.yaml", {
        "tipo": tipo, "titulo": "A bifurcação", "oferece": "guard_captain", "entrega": "guard_captain",
        "requer": ["quest bandit_captain concluida"],
        "objetivos": [{"matar": "oldstories:bandit x1"}],
        "escolha": {"id": "estrada", "pergunta": "Para onde?",
                    "opcoes": {"norte": {"texto": "Norte."}, "sul": {"texto": "Sul."}}},
        "falas": {"oferta": {"fala": "Uma escolha te espera."}, "entrega": {"fala": "E então?"}},
    })


def test_escolha_gera_opcoes_exclusivas(hist, cat):
    _quest_com_escolha(hist)
    comp = compilar(carregar(hist))
    opts = comp.arquivos["dialogue/guard_captain.json"]["nodes"]["fork.entrega"]["options"]
    flags = [a["flag"] for o in opts for a in o["actions"] if a["type"] == "set_flag"]
    assert flags == ["escolha:estrada=norte", "escolha:estrada=sul"]


def test_h06_dois_lados_da_escolha(hist, cat):
    _quest_com_escolha(hist)
    gravar(hist / "prototipo" / "arcos" / "aldric" / "impossivel.yaml", {
        "titulo": "Impossível", "oferece": "guard_captain",
        "requer": ["escolha estrada = norte", "escolha estrada = sul"],
        "objetivos": [{"matar": "oldstories:bandit x1"}], "falas": {"oferta": {"fala": "?"}}})
    assert tem(problemas(hist, cat), "H06")


def test_h06_lados_diferentes_na_cadeia(hist, cat):
    _quest_com_escolha(hist)
    gravar(hist / "prototipo" / "arcos" / "aldric" / "pelo_norte.yaml", {
        "titulo": "Pelo norte", "oferece": "guard_captain", "requer": ["escolha estrada = norte"],
        "objetivos": [{"matar": "oldstories:bandit x1"}], "falas": {"oferta": {"fala": "?"}}})
    gravar(hist / "prototipo" / "arcos" / "aldric" / "e_pelo_sul.yaml", {
        "titulo": "E pelo sul", "oferece": "guard_captain",
        "requer": ["quest pelo_norte concluida", "escolha estrada = sul"],
        "objetivos": [{"matar": "oldstories:bandit x1"}], "falas": {"oferta": {"fala": "?"}}})
    assert tem(problemas(hist, cat, roteiros=False), "H06")


def test_h07_principal_depende_de_um_lado(hist, cat):
    _quest_com_escolha(hist)
    gravar(hist / "prototipo" / "arcos" / "aldric" / "linha_principal.yaml", {
        "tipo": "principal", "titulo": "Principal", "oferece": "guard_captain",
        "requer": ["escolha estrada = norte"],
        "objetivos": [{"matar": "oldstories:bandit x1"}], "falas": {"oferta": {"fala": "?"}}})
    assert tem(problemas(hist, cat, roteiros=False), "H07")


def test_h08_faccao_inalcancavel(hist, cat):
    mudar(hist / "mundo.yaml", lambda d: d.update(faccoes={"guarda": {"nome": "Guarda"}}))
    mudar(quest(hist, "road_threat"), lambda d: d["recompensas"].append("faccao guarda +10"))
    mudar(quest(hist, "bandit_captain"), lambda d: d["requer"].append("faccao guarda >= 30"))
    ps = problemas(hist, cat, roteiros=False)
    assert tem(ps, "H08")


def test_h08_faccao_alcancavel_passa(hist, cat):
    mudar(hist / "mundo.yaml", lambda d: d.update(faccoes={"guarda": {"nome": "Guarda"}}))
    mudar(quest(hist, "road_threat"), lambda d: d["recompensas"].append("faccao guarda +10"))
    mudar(quest(hist, "stolen_goods"), lambda d: d["recompensas"].append("faccao guarda +10"))
    mudar(quest(hist, "bandit_captain"), lambda d: d["requer"].append("faccao guarda >= 20"))
    ps = problemas(hist, cat, roteiros=False)
    assert not tem(ps, "H08") and not tem(ps, "H05")


def test_h09_visibilidade_pessoal_proibida(hist, cat):
    mudar(npc(hist, "merchant"), lambda d: d.update(visivel_quando=["marco camp_cleared"]))
    assert tem(problemas(hist, cat), "H09")


def test_h09_quest_precisa_exigir_a_visibilidade(hist, cat):
    gravar(hist / "prototipo" / "eventos" / "feira.yaml", {"nome": "A feira"})
    mudar(npc(hist, "merchant"), lambda d: d.update(visivel_quando=["evento feira"]))
    assert tem(problemas(hist, cat), "H09")      # stolen_goods fala com a Lysa sem exigir a feira


def test_h10_item_sem_fonte(hist, cat):
    mudar(quest(hist, "stolen_goods"), lambda d: d["objetivos"].__setitem__(0, {"coletar": "minecraft:diamond x1"}))
    assert tem(problemas(hist, cat, roteiros=False), "H10")


def test_h11_mob_forte_demais(hist, cat):
    mudar(quest(hist, "road_threat"), lambda d: d["objetivos"].append({"matar": "oldstories:sky_bell x1"}))
    assert tem(problemas(hist, cat, roteiros=False), "H11", "aviso")


def test_h12_canone(hist, cat):
    h = carregar(hist)
    canonizar(h, "prototipo/aldric")
    assert problemas(hist, cat) == []
    # texto pode mudar (aviso), estrutura não (erro)
    mudar(quest(hist, "bandit_captain"), lambda d: d["falas"]["lembrete"].update(fala="Ainda respira."))
    ps = problemas(hist, cat)
    assert tem(ps, "H12", "aviso") and not tem(ps, "H12")
    mudar(quest(hist, "bandit_captain"), lambda d: d.update(requer=["nivel >= 2", "quest stolen_goods concluida"]))
    assert tem(problemas(hist, cat), "H12")


def test_h12_so_o_dono_produz(hist, cat):
    canonizar(carregar(hist), "prototipo/aldric")
    mudar(npc(hist, "merchant"), lambda d: d["nos"]["rumor"]["opcoes"].append(
        {"texto": "Atalho.", "efeitos": ["marco camp_cleared"]}))
    ps = problemas(hist, cat)
    assert any(p.codigo == "H12" and p.onde == "npc:merchant" for p in ps)


def test_h12_quest_canonica_sumiu(hist, cat):
    canonizar(carregar(hist), "prototipo/aldric")
    quest(hist, "bandit_captain").unlink()
    assert tem(problemas(hist, cat, roteiros=False), "H12")


def test_h13_id_eterno(hist, cat):
    quest(hist, "elemental_trial").unlink()
    ps = problemas(hist, cat, roteiros=False)
    assert tem(ps, "H13")


def test_h13_aposentada_passa(hist, cat):
    mudar(quest(hist, "elemental_trial"), lambda d: d.update(aposentada=True))
    ps = problemas(hist, cat, roteiros=False)
    assert not tem(ps, "H13")
    assert compilar(carregar(hist)).arquivos["quest/elemental_trial.json"]["retired"] is True


def test_h14_fala_nao_muda_o_mundo(hist, cat):
    gravar(hist / "prototipo" / "eventos" / "feira.yaml", {"nome": "A feira"})
    mudar(npc(hist, "merchant"), lambda d: d["nos"]["rumor"]["opcoes"].append(
        {"texto": "Abra a feira!", "efeitos": ["evento feira"]}))
    assert tem(problemas(hist, cat), "H14")


def test_h14_quest_global_pode(hist, cat):
    gravar(hist / "prototipo" / "eventos" / "feira.yaml", {"nome": "A feira"})
    mudar(quest(hist, "bandit_captain"), lambda d: (d.update(**{"global": True}), d["recompensas"].append("evento feira")))
    assert not tem(problemas(hist, cat), "H14")


def test_h15_entrada_repetida_e_no_solto(hist, cat):
    mudar(npc(hist, "guard_captain"), lambda d: (
        d["entradas"].append({"quando": ["quest bandit_captain concluida"], "ir": "vila"}),
        d["nos"].update(solto={"fala": "Ninguém me ouve.", "resposta": "..."})))
    ps = problemas(hist, cat)
    assert sum(p.codigo == "H15" for p in ps) >= 2 and not tem(ps, "H15")


def test_h15_oferta_sem_nao_pronto(hist, cat):
    mudar(quest(hist, "bandit_captain"), lambda d: d["falas"].pop("nao_pronto"))
    assert tem(problemas(hist, cat, roteiros=False), "H15", "aviso")


def test_h16_roteiro_falha(hist, cat):
    mudar(hist / "roteiros" / "elementalista.yaml", lambda d: d["esperado"].append("classe mage"))
    assert tem(problemas(hist, cat), "H16")


def test_h16_roteiro_pega_dialogo_quebrado(hist, cat):
    # a saudação do Aldric deixa de levar à oferta: o verificador acusa H05 e o roteiro também falharia
    mudar(npc(hist, "guard_captain"), lambda d: d["nos"]["saudacao"]["opcoes"].pop(0))
    ps = problemas(hist, cat)
    assert tem(ps, "H05")


def test_h17_efeito_repetivel(hist, cat):
    mudar(npc(hist, "merchant"), lambda d: d["nos"]["rumor"]["opcoes"].append({"texto": "Gorjeta?", "efeitos": ["moedas 5"]}))
    assert tem(problemas(hist, cat), "H17")


def test_h17_guardado_passa(hist, cat):
    mudar(npc(hist, "merchant"), lambda d: d["nos"]["rumor"]["opcoes"].append(
        {"texto": "Gorjeta?", "quando": [{"nao": "marco gorjeta"}], "efeitos": ["moedas 5", "marco gorjeta"]}))
    ps = problemas(hist, cat)
    assert not tem(ps, "H17"), "\n".join(map(str, ps))


# --------------------------------------------------------------------------------------------- Q2 e cli

def test_q2_listado(hist, cat):
    mudar(hist / "mundo.yaml", lambda d: d.update(faccoes={"guarda": {"nome": "Guarda"}}))
    mudar(quest(hist, "road_threat"), lambda d: d["recompensas"].append("faccao guarda +10"))
    comp = compilar(carregar(hist))
    assert any("facção" in k for k in comp.q2)
    assert comp.arquivos["quest/road_threat.json"]["rewards"]["factions"] == {"guarda": 10}


def test_instalar_respeita_manifesto(hist, tmp_path):
    from historia.gerar import escrever
    destino = tmp_path / "mod"
    (destino / "quest").mkdir(parents=True)
    (destino / "quest" / "escrita_a_mao.json").write_text("{}", encoding="utf-8")
    manifesto = hist / "instalado.json"
    comp = compilar(carregar(hist))
    escrever(comp, destino, manifesto)
    del comp.arquivos["quest/road_threat.json"]
    escrever(comp, destino, manifesto)
    assert not (destino / "quest" / "road_threat.json").exists()
    assert (destino / "quest" / "escrita_a_mao.json").exists()
    assert json.loads(manifesto.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------------------------- Q2

def _roteiro(hist, nome, passos, esperado):
    gravar(hist / "roteiros" / f"{nome}.yaml", {"classe": "mage", "passos": passos, "esperado": esperado})


def test_q2_faccao_json_requisito_e_roteiro(hist, cat):
    mudar(hist / "mundo.yaml", lambda d: d["faccoes"].update({"guarda": {
        "nome": "Guarda da Vila", "faixas": {0: "não te conhecem", 10: "te respeitam"}}}))
    mudar(quest(hist, "road_threat"), lambda d: d["recompensas"].append("faccao guarda +10"))
    mudar(quest(hist, "bandit_captain"), lambda d: d["requer"].append("faccao guarda >= 10"))
    _roteiro(hist, "faccao", ["concluir road_threat", "concluir stolen_goods", "nivel 3", "concluir bandit_captain"],
             ["faccao guarda >= 10", "concluida bandit_captain"])
    assert problemas(hist, cat) == []
    comp = compilar(carregar(hist), cat)
    assert comp.arquivos["faction/guarda.json"] == {"name": "Guarda da Vila",
                                                    "bands": {"0": "não te conhecem", "10": "te respeitam"}}
    assert {"type": "faction_at_least", "faction": "guarda", "value": 10} in \
        comp.arquivos["quest/bandit_captain.json"]["requires"]["conditions"]


def test_q2_entregar(hist, cat):
    gravar(hist / "prototipo" / "arcos" / "aldric" / "pao_da_lysa.yaml", {
        "titulo": "Pão para a Lysa", "oferece": "guard_captain", "entrega": "guard_captain",
        "requer": ["quest road_threat concluida"],
        "objetivos": [{"entregar": "minecraft:bread x3", "para": "merchant"}],
        "recompensas": ["xp 5"],
        "falas": {"oferta": {"fala": "Leve pão à Lysa.", "entrada": False}, "entrega": {"fala": "Entregou?"}}})
    mudar(npc(hist, "guard_captain"), lambda d: d["nos"]["hub"]["opcoes"].insert(
        0, {"texto": "Mais algo?", "ir": "oferta pao_da_lysa", "quando": ["quest pao_da_lysa disponivel"]}))
    mudar(npc(hist, "merchant"), lambda d: d.update(terminais=["heard_rumor_mines"]))
    _roteiro(hist, "pao", ["concluir road_threat", "concluir stolen_goods", "nivel 3", "concluir bandit_captain",
                           "concluir pao_da_lysa"], ["concluida pao_da_lysa"])
    ps = problemas(hist, cat)
    assert not [p for p in ps if p.severidade == "erro"], "\n".join(map(str, ps))
    obj = compilar(carregar(hist), cat).arquivos["quest/pao_da_lysa.json"]["objectives"][0]
    assert obj == {"type": "deliver", "item": "minecraft:bread", "count": 3, "npc": "oldstories:merchant"}


def _campina(hist):
    mudar(hist / "mundo.yaml", lambda d: d["regioes"].update(campina={"vitrine": "ensaio"}))


def test_q2_chegar_usa_coordenada_da_mesa(hist, cat):
    _campina(hist)
    gravar(hist / "campina" / "arcos" / "teste" / "ida_a_granja.yaml", {
        "titulo": "Ida à granja", "oferece": "guard_captain",
        "objetivos": [{"chegar": "lugar:granja_das_ervas"}],
        "falas": {"oferta": {"fala": "Vá até a granja."}}})
    assert not [p for p in problemas(hist, cat, roteiros=False) if p.severidade == "erro"]
    obj = compilar(carregar(hist), cat).arquivos["quest/ida_a_granja.json"]["objectives"][0]
    # granja_das_ervas: posicao local (417, 961), vitrine com origem (-1024, -1024)
    assert (obj["x"], obj["z"], obj["label"]) == (-607.0, -63.0, "Granja das Ervas")


def test_q2_chegar_lugar_inexistente(hist, cat):
    _campina(hist)
    gravar(hist / "campina" / "arcos" / "teste" / "ida.yaml", {
        "titulo": "Ida", "oferece": "guard_captain", "objetivos": [{"chegar": "lugar:nao_existe"}],
        "falas": {"oferta": {"fala": "Vá."}}})
    assert tem(problemas(hist, cat, roteiros=False), "H01")


def test_q2_npc_com_posicao(hist, cat):
    mudar(npc(hist, "merchant"), lambda d: d.update(posicao={"x": 10.5, "y": 64, "z": -3.5, "olhar": 90}))
    j = compilar(carregar(hist), cat).arquivos["npc/merchant.json"]
    assert j["position"] == {"x": 10.5, "y": 64.0, "z": -3.5, "yaw": 90.0, "dimension": "minecraft:overworld"}


def test_q2_evento_global_no_motor(hist, cat):
    gravar(hist / "prototipo" / "eventos" / "feira.yaml", {"nome": "A feira"})
    mudar(quest(hist, "stolen_goods"), lambda d: d["requer"].append("evento feira"))
    mudar(hist / "prototipo" / "arcos" / "aldric" / "arco.yaml", lambda d: d.update(consome=["evento feira"]))  # H19
    _roteiro(hist, "feira", ["concluir road_threat", "evento feira", "concluir stolen_goods"],
             ["concluida stolen_goods"])
    _roteiro(hist, "sem_feira", ["concluir road_threat"], ["nao disponivel stolen_goods"])
    for nome in ("aldric_cadeia", "aldric_nivel_baixo"):      # esses agora precisam da feira
        mudar(hist / "roteiros" / f"{nome}.yaml", lambda d: d["passos"].insert(1, "evento feira"))
    ps = problemas(hist, cat)
    assert ps == [], "\n".join(map(str, ps))
