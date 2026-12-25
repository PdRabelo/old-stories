"""Q4 do modelo de história (docs/HISTORIA_MODELO.md seções 10 e 12): a interface do arco (H19), a ficha
derivada, os caminhos no motor que viram roteiros e o contexto que o /quest lê antes do brainstorm."""
import shutil
from pathlib import Path

import pytest
import yaml

from historia import condicoes as C
from conftest import HISTORIA_CONGELADA, catalogo_congelado
from historia.arco import caminhos, ficha, interface, ordem
from historia.carregar import Roteiro, carregar
from historia.contexto import contexto
from historia.gerar import compilar
from historia.motor import Dados
from historia.roteiros import rodar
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


def gravar(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")


def tem(ps, cod, sev="erro", trecho=""):
    return any(p.codigo == cod and p.severidade == sev and trecho in p.mensagem for p in ps)


def _arco_da_taverna(hist, **arco):
    """Um arco de teste na campina: o taverneiro pede peixe (pescador), e a entrega termina numa escolha; uma
    terceira quest só existe do lado 'guardar' da escolha."""
    base = hist / "campina" / "arcos" / "peixe"
    d = {"titulo": "Peixe para a taverna", "premissa": "O taverneiro está sem peixe.",
         "npcs": ["taverneiro", "pescador"], "consome": [], "produz": ["escolha barril"]}
    d.update(arco)
    gravar(base / "arco.yaml", d)
    gravar(base / "sem_peixe.yaml", {
        "tipo": "lateral", "titulo": "Sem peixe", "oferece": "taverneiro", "entrega": "taverneiro",
        "objetivos": [{"falar": "pescador", "conversa": {"fala": "O rio anda vazio.", "resposta": "Entendo."}}],
        "recompensas": ["xp 10"],
        "falas": {"oferta": {"fala": "Fale com o pescador por mim."}, "entrega": {"fala": "E então?"}},
    })
    gravar(base / "o_barril.yaml", {
        "tipo": "lateral", "titulo": "O barril", "oferece": "taverneiro", "entrega": "taverneiro",
        "requer": ["quest sem_peixe concluida", "nivel >= 2"],
        "objetivos": [{"coletar": "minecraft:leather x1"}],
        "escolha": {"id": "barril", "pergunta": "O barril?",
                    "opcoes": {"vender": {"texto": "Vendo."}, "guardar": {"texto": "Guardo."}}},
        "falas": {"oferta": {"fala": "Ache um couro para o barril."}, "entrega": {"fala": "Vende ou guarda?"}},
    })
    gravar(base / "a_adega.yaml", {
        "tipo": "lateral", "titulo": "A adega", "oferece": "taverneiro", "entrega": "taverneiro",
        "requer": ["escolha barril = guardar"],
        "objetivos": [{"matar": "oldstories:bandit x1"}],
        "recompensas": ["xp 20"], "terminais": [],
        "falas": {"oferta": {"fala": "Já que guardou, desça à adega."}, "entrega": {"fala": "Limpa."}},
    })
    return base


# --------------------------------------------------------------------------------------------- interface

def test_chave_de_fato():
    assert C.chave_de_fato("quest road_threat concluida") == "quest:road_threat"
    assert C.chave_de_fato("escolha mina = norte") == "escolha:mina=norte"
    assert C.chave_de_fato("escolha mina=norte") == "escolha:mina=norte"
    assert C.chave_de_fato("escolha mina") == "escolha:mina"
    assert C.chave_de_fato("faccao guilda >= 20") == "faccao:guilda"
    assert C.chave_de_fato("faccao guilda +10") == "faccao:guilda"
    assert C.chave_de_fato("classe mage+") == "classe:mage"
    assert C.cobre("escolha:mina", "escolha:mina=norte")
    assert not C.cobre("escolha:mina=sul", "escolha:mina=norte")
    with pytest.raises(C.ErroDeSintaxe):
        C.chave_de_fato("nivel >= 3")


def test_prototipo_sem_h19(cat):
    ps = verificar(carregar(HISTORIA_CONGELADA), cat)
    assert not [p for p in ps if p.codigo == "H19"], ps


def test_arco_de_teste_limpo(hist, cat):
    _arco_da_taverna(hist)
    ps = verificar(carregar(hist), cat)
    assert not [p for p in ps if p.severidade == "erro" or p.codigo == "H19"], ps
    it = interface(carregar(hist), "campina/peixe")
    assert it.npcs == {"taverneiro", "pescador"}
    assert "escolha:barril=guardar" in it.produz


def test_h19_consumo_nao_declarado(hist, cat):
    base = _arco_da_taverna(hist)
    q = yaml.safe_load((base / "sem_peixe.yaml").read_text(encoding="utf-8"))
    q["requer"] = ["quest road_threat concluida"]
    gravar(base / "sem_peixe.yaml", q)
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H19", "aviso", "lê quest:road_threat de fora")


def test_h19_declarado_que_nao_existe(hist, cat):
    _arco_da_taverna(hist, consome=["marco camp_cleared"], produz=["escolha barril", "marco peixe_entregue"])
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H19", "aviso", "consome declara marco:camp_cleared")
    assert tem(ps, "H19", "aviso", "produz declara marco:peixe_entregue")


def test_h19_usado_fora_sem_produz(hist, cat):
    _arco_da_taverna(hist, produz=[])
    p = hist / "prototipo" / "arcos" / "aldric" / "road_threat.yaml"
    q = yaml.safe_load(p.read_text(encoding="utf-8"))
    q["requer"] = ["escolha barril = vender"]
    gravar(p, q)
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H19", "aviso", "escolha:barril=vender é lido fora do arco (quest:road_threat)")


def test_h19_npc_nao_listado(hist, cat):
    _arco_da_taverna(hist, npcs=["taverneiro"])
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H19", "aviso", "usa o NPC pescador")


def test_arco_yaml_estrito(hist, cat):
    _arco_da_taverna(hist, quests=["x"], consome=["nivel >= 3"], gancho="u0001")
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H00", "erro", "chave desconhecida 'quests'")


def test_arco_yaml_interface_mal_escrita(hist, cat):
    _arco_da_taverna(hist, consome=["nivel >= 3"], gancho="u0001")
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H00", "erro", "item de interface inválido")
    assert tem(ps, "H00", "erro", "gancho: 'u0001'")


def test_gancho_inexistente_e_marca_que_nao_e_gancho(hist, cat):
    _arco_da_taverna(hist, gancho="marca:nao_existe")
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H01", "erro", "gancho: a marca marca:nao_existe")
    _arco_da_taverna(hist, gancho="marca:u0005")
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H19", "aviso", "não um gancho")


# --------------------------------------------------------------------------------------------- ordem e caminhos

def test_ordem_puxa_dependencias_de_fora(hist):
    h = carregar(HISTORIA_CONGELADA)
    assert ordem(h, ["bandit_captain"]) == ["road_threat", "stolen_goods", "bandit_captain"]


def _roda(h, cat, c):
    dados = Dados.de_arquivos(compilar(h, cat).arquivos)
    r = Roteiro(id=c.id, arquivo="", classe=c.classe, passos=c.passos, esperado=c.esperado)
    return rodar(r, dados, "mage")


def test_caminhos_do_prototipo_passam(cat):
    h = carregar(HISTORIA_CONGELADA)
    for arco in ("prototipo/aldric", "prototipo/elementalista"):
        for c in caminhos(h, cat, arco):
            assert not c.pulou, c.pulou
            assert _roda(h, cat, c) == []
    (c,) = caminhos(h, cat, "prototipo/elementalista")
    assert "classe elementalist" in c.esperado


def test_caminhos_por_ramo_da_escolha(hist, cat):
    _arco_da_taverna(hist)
    h = carregar(hist)
    cs = {c.id: c for c in caminhos(h, cat, "campina/peixe")}
    assert set(cs) == {"peixe_caminho", "peixe_barril_guardar"}
    vender, guardar = cs["peixe_caminho"], cs["peixe_barril_guardar"]
    assert "escolher barril = vender" in vender.passos and "a_adega" in vender.pulou
    assert "nao disponivel a_adega" in vender.esperado
    assert "concluida a_adega" in guardar.esperado and not guardar.pulou
    for c in cs.values():
        assert _roda(h, cat, c) == []


def test_ficha_derivada(hist, cat):
    _arco_da_taverna(hist)
    texto = ficha(carregar(hist), cat, "campina/peixe")
    assert "# Peixe para a taverna" in texto
    assert texto.index("`sem_peixe`") < texto.index("`o_barril`") < texto.index("`a_adega`")
    assert "escolha `barril`" in texto


def test_cli_arco_escreve_roteiros(hist, cat, capsys, monkeypatch):
    from historia import __main__ as cli
    from historia.__main__ import main
    monkeypatch.setattr(cli, "carregar_catalogo", lambda repo: cat)
    _arco_da_taverna(hist)
    with pytest.raises(SystemExit) as e:
        main(["--historia", str(hist), "arco", "campina/peixe", "--roteiros"])
    assert e.value.code == 0
    assert (hist / "roteiros" / "peixe_barril_guardar.yaml").exists()
    with pytest.raises(SystemExit):
        main(["--historia", str(hist), "verificar"])
    assert "0 erro(s)" in capsys.readouterr().out


# --------------------------------------------------------------------------------------------- contexto

def test_contexto(cat):
    h = carregar(HISTORIA_CONGELADA)
    texto = contexto(h, cat)
    for trecho in ("## Região campina", "`taverneiro`", "ensaio/ferreiro", "`marca:u0004`",
                   "`construcao:taverna`", "`oldstories:bandit`", "`marco:camp_cleared`"):
        assert trecho in texto, trecho


def test_contexto_do_gancho(cat):
    h = carregar(HISTORIA_CONGELADA)
    texto = contexto(h, cat, "campina", "marca:u0005")
    assert "## Gancho marca:u0005" in texto
    perto = texto.split("Perto", 1)[1]
    assert perto.index("construcao:taverna") < perto.index("npc:pescador")


def test_h19_aparece_no_mapa(hist, cat):
    from historia.mapa import mapa
    _arco_da_taverna(hist, npcs=["taverneiro"])
    h = carregar(hist)
    m = mapa(h, cat, verificar(h, cat, roteiros=False), "ensaio")
    selo = next(p for p in m["problemas"] if p["codigo"] == "H19")
    assert selo["onde"] == "arco:campina/peixe" and selo["ponto"] is not None
