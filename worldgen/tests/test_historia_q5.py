"""Q5 do modelo de história (docs/HISTORIA_MODELO.md seção 13): contratos da Guilda, quadros, H20, o sorteio
(igual ao do mod) e o contrato repetível no motor."""
import random
import shutil
from pathlib import Path

import pytest
import yaml

from conftest import HISTORIA_CONGELADA, catalogo_congelado
from historia.carregar import carregar
from historia.contratos import JavaRandom, java_hash, janela, misturar, semente, sortear
from historia.gerar import compilar
from historia.motor import Dados, Estado, Motor
from historia.verificar import verificar

REPO = Path(__file__).resolve().parents[2]
QUADRO = "oldstories:guilda_campina"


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


def contrato(hist, cid, **extra):
    d = {"titulo": "Teste", "objetivos": [{"matar": "oldstories:bandit x2"}], "recompensas": ["moedas 5"]}
    d.update(extra)
    gravar(hist / "campina" / "contratos" / f"{cid}.yaml", d)


# --------------------------------------------------------------------------------------------- java.util.Random

def test_java_random_bate_com_o_jdk():
    # conferido no jshell: new Random(42) nextInt(10) x5 = 0 3 8 4 0; nextInt(16) x3 (potência de 2) = 11 0 10;
    # mix(12345L) = 2454886589211414944; new Random(mix("oldstories:guilda_campina".hashCode() * 31L + 12345L)):
    # nextInt(7), (13), (1000) = 4 3 81
    r = JavaRandom(42)
    assert [r.next_int(10) for _ in range(5)] == [0, 3, 8, 4, 0]
    r = JavaRandom(42)
    assert [r.next_int(16) for _ in range(3)] == [11, 0, 10]
    r = JavaRandom(semente(QUADRO, 12345))
    assert [r.next_int(7), r.next_int(13), r.next_int(1000)] == [4, 3, 81]


def test_java_hash_e_semente():
    assert java_hash("abc") == 96354                     # "abc".hashCode()
    assert java_hash("polygenelubricants") == -2147483648  # o caso clássico de Integer.MIN_VALUE
    assert misturar(12345) == 2454886589211414944
    assert semente("abc", 7) == misturar(96354 * 31 + 7)


def test_janela_de_6_horas():
    assert janela(0, 6) == 0
    assert janela(6 * 3600 - 1, 6) == 0
    assert janela(6 * 3600, 6) == 1
    assert janela(6 * 3600 - 3 * 3600, 6, fuso_segundos=3 * 3600) == 1     # o relógio local manda


# --------------------------------------------------------------------------------------------- sorteio

CANDS = [("a1", "matar:a", 1), ("a2", "matar:a", 1), ("b", "matar:b", 2), ("c", "matar:c", 1),
         ("d", "matar:d", 1), ("e", "matar:e", 3), ("f", "matar:f", 1)]


def test_sorteio_sem_alvo_repetido_na_janela():
    for j in range(200):
        out = sortear(QUADRO, j, 4, CANDS)
        alvos = [dict((c, a) for c, a, _ in CANDS)[x] for x in out]
        assert len(set(alvos)) == 4


def test_sorteio_nao_repete_o_alvo_da_janela_anterior():
    alvo = {c: a for c, a, _ in CANDS}
    for j in range(1, 200):
        antes = {alvo[x] for x in sortear(QUADRO, j - 1, 3, CANDS) if x}
        agora = {alvo[x] for x in sortear(QUADRO, j, 3, CANDS, antes) if x}
        assert not antes & agora


def test_sorteio_cede_quando_falta_e_deixa_vaga_vazia():
    poucos = [("x", "matar:x", 1), ("y", "matar:y", 1)]
    out = sortear(QUADRO, 3, 3, poucos, {"matar:x", "matar:y"})
    assert sorted(o for o in out if o) == ["x", "y"] and out.count(None) == 1


def test_sorteio_deterministico_e_muda_por_janela():
    a = sortear(QUADRO, 10, 4, CANDS)
    assert a == sortear(QUADRO, 10, 4, CANDS)
    assert any(sortear(QUADRO, j, 4, CANDS) != a for j in range(11, 20))


def test_sorteio_respeita_o_peso():
    cont = {"e": 0, "c": 0}
    for j in range(3000):
        x = sortear(QUADRO, j, 1, [("e", "matar:e", 3), ("c", "matar:c", 1)])[0]
        cont[x] += 1
    assert 2.4 < cont["e"] / cont["c"] < 3.8


# --------------------------------------------------------------------------------------------- carregar e gerar

def test_campina_tem_quadro_e_contratos_limpos(cat):
    h = carregar(HISTORIA_CONGELADA)
    assert "guilda_campina" in h.quadros and len(h.contratos) >= 8
    ps = verificar(h, cat, roteiros=False)
    assert not any(p.severidade == "erro" for p in ps), ps
    assert not tem(ps, "H20", "aviso")


def test_gerar_contrato_e_quadro(cat):
    h = carregar(HISTORIA_CONGELADA)
    arq = compilar(h, cat).arquivos
    q = arq["quest/lobos_corrompidos.json"]
    assert q["contract"]["weight"] == 3
    assert q["turn_in"] == "oldstories:atendente_da_guilda"
    assert "giver" not in q and q["objectives"][0] == {"type": "kill", "mob": "oldstories:corrupted_wolf", "count": 6}
    assert q["rewards"]["factions"] == {"guilda_dos_aventureiros": 2}
    b = arq["board/guilda_campina.json"]
    assert b["slots"] == 4 and b["hours"] == 6 and b["attendant"] == "oldstories:atendente_da_guilda"
    assert "oldstories:wendigo" in b["contracts"]
    # o atendente não ganha diálogo de contrato: a entrega é ao abrir a conversa
    assert "lobos_corrompidos" not in str(arq["dialogue/atendente_da_guilda.json"])


def test_contrato_em_arco_e_erro(hist, cat):
    gravar(hist / "campina" / "arcos" / "x" / "q_contrato.yaml",
           {"tipo": "contrato", "titulo": "X", "objetivos": [{"matar": "oldstories:bandit"}]})
    h = carregar(hist)
    assert any("contratos/" in p.mensagem for p in h.problemas)


# --------------------------------------------------------------------------------------------- H20

def test_h20_recompensa_de_fato(hist, cat):
    contrato(hist, "c_marco", recompensas=["moedas 5", "marco algo"])
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H20", trecho="só paga")


def test_h20_quando_do_jogador(hist, cat):
    contrato(hist, "c_quando", quando=["nivel >= 3"])
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H20", trecho="evento e regiao")


def test_h20_historia_nao_le_contrato(hist, cat):
    contrato(hist, "c_lido")
    p = hist / "campina" / "npcs" / "taverneiro.yaml"
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    d["nos"]["saudacao"]["opcoes"].insert(0, {"texto": "E o contrato?", "quando": ["quest c_lido concluida"],
                                              "ir": "boato"})
    gravar(p, d)
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H20", trecho="lê o contrato c_lido")


def test_h20_mob_inexistente_e_atendente(hist, cat):
    contrato(hist, "c_mob", objetivos=[{"matar": "oldstories:nao_existe x2"}])
    gravar(hist / "campina" / "quadros.yaml",
           {"guilda_campina": {"nome": "Q", "vagas": 1, "atendente": "fantasma"}})
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H20", trecho="o mob oldstories:nao_existe")
    assert tem(ps, "H20", trecho="atendente: o NPC fantasma")


def test_h20_sem_quem_receba(hist, cat):
    gravar(hist / "campina" / "quadros.yaml", {"guilda_campina": {"nome": "Q", "vagas": 1, "contratos": ["wendigo"]}})
    ps = verificar(carregar(hist), cat, roteiros=False)
    assert tem(ps, "H20", trecho="nenhum quadro sorteia")


def test_h20_poucos_alvos(hist, cat):
    gravar(hist / "campina" / "quadros.yaml",
           {"guilda_campina": {"nome": "Q", "vagas": 4, "atendente": "atendente_da_guilda"}})
    for p in (hist / "campina" / "contratos").glob("*.yaml"):
        if p.stem not in ("wendigo", "lobos_corrompidos"):
            d = yaml.safe_load(p.read_text(encoding="utf-8"))
            d["entrega"] = "atendente_da_guilda"
            d["aposentada"] = True
            gravar(p, d)
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H20", "aviso", "alvo(s) diferentes")


def test_h13_contrato_apagado(hist, cat):
    import json
    ids = json.loads((hist / "ids.json").read_text(encoding="utf-8"))
    ids["quests"].append("wendigo")
    (hist / "ids.json").write_text(json.dumps(ids), encoding="utf-8")
    assert not tem(verificar(carregar(hist), cat, roteiros=False), "H13")     # contrato vivo conta como existente
    (hist / "campina" / "contratos" / "wendigo.yaml").unlink()
    assert tem(verificar(carregar(hist), cat, roteiros=False), "H13", trecho="marque aposentada")


# --------------------------------------------------------------------------------------------- motor

@pytest.fixture(scope="module")
def dados(cat):
    return Dados.de_arquivos(compilar(carregar(HISTORIA_CONGELADA), cat).arquivos)


def test_motor_contrato_repetivel_entregue_no_balcao(dados):
    m = Motor(dados, Estado(nivel=5))
    q = "oldstories:lobos_corrompidos"
    assert m.aceitar_contrato(q) is None
    assert m.aceitar_contrato(q) == "ja_ativo"
    for _ in range(6):
        m.ao_matar("oldstories:corrupted_wolf")
    assert m.estado(q) == "ready"
    m.abrir("oldstories:taverneiro")                       # outro NPC não recebe
    assert m.estado(q) == "ready"
    m.abrir("oldstories:atendente_da_guilda")
    assert m.estado(q) == "not_started" and m.s.contratos_feitos[q] == 1
    assert m.s.moedas == 18 and m.s.faccoes["guilda_dos_aventureiros"] == 2
    assert m.aceitar_contrato(q) is None                   # volta a valer quando o quadro o trouxer de novo


def test_motor_limite_de_3_e_requisito(dados):
    m = Motor(dados, Estado(nivel=5))
    for q in ("lobos_corrompidos", "saqueadores_da_estrada", "arqueiros_saqueadores"):
        assert m.aceitar_contrato(f"oldstories:{q}") is None
    assert m.aceitar_contrato("oldstories:capitao_saqueador") == "limite"
    assert m.desistir("oldstories:lobos_corrompidos")
    assert m.aceitar_contrato("oldstories:wendigo") == "requisito"      # nível 9
    assert m.aceitar_contrato("oldstories:capitao_saqueador") is None


def test_motor_sorteio_do_quadro(dados):
    m = Motor(dados)
    cands = m.candidatos(QUADRO)
    assert len(cands) == len(dados.quadros[QUADRO]["contracts"])
    vistos = set()
    antes = set()
    alvo = {c: a for c, a, _ in cands}
    for j in range(40):
        out = m.sorteio(QUADRO, j, antes)
        assert None not in out and len(out) == 4
        agora = {alvo[x] for x in out}
        assert not agora & antes
        antes = agora
        vistos |= set(out)
    assert len(vistos) == len(cands)                       # todo contrato aparece em 10 dias


def test_motor_quando_do_mundo(dados):
    d = Dados(quests=dict(dados.quests), npcs=dados.npcs, dialogos=dados.dialogos, quadros=dados.quadros)
    q = dict(d.quests["oldstories:wendigo"])
    q["contract"] = {"weight": 1, "when": [{"type": "global_event", "event": "feira"}]}
    d.quests["oldstories:wendigo"] = q
    m = Motor(d)
    assert "oldstories:wendigo" not in {c for c, _, _ in m.candidatos(QUADRO)}
    m.s.eventos.add("feira")
    assert "oldstories:wendigo" in {c for c, _, _ in m.candidatos(QUADRO)}


# --------------------------------------------------------------------------------------------- profissões (O1)

def test_profissao_condicoes_efeito_e_motor():
    """OFICIOS_FERRARIA.md seção 4: "aprende x", "profissao x", "profissao x >= N", "sem coleta", "sem oficio"."""
    from historia import condicoes as C
    from historia.motor import Estado, Motor, Dados
    a = C.atomo("profissao mining >= 10")
    assert (a.tipo, a.alvo, a.op, a.valor) == ("profissao", "mining", ">=", 10)
    assert C.atomo("profissao smithing").op == ""
    assert C.atomo("sem oficio").tipo == "vaga" and C.chave_de_atomo(C.atomo("sem coleta")) is None
    e = C.efeito("aprende smithing")
    assert (e.tipo, e.alvo) == ("profissao", "smithing") and C.chave_de_efeito(e) == "profissao:smithing"
    m = Motor(Dados(), Estado())
    livre = {"type": "profession_slot_free", "kind": "craft"}
    assert m.cond(livre)
    aprende = {"type": "learn_profession", "profession": "oldstories:smithing"}
    assert m.pode(aprende)
    m.aplicar(aprende)
    assert not m.cond(livre) and m.cond({"type": "profession_slot_free", "kind": "gathering"})
    assert m.cond({"type": "has_profession", "profession": "oldstories:smithing"})
    assert not m.pode(aprende)


def test_aluguel_da_forja_condicoes_efeitos_e_motor():
    """OFICIOS_FERRARIA.md seção 15 (O7): "alugando x", "penhor x"; "aluga forja", "prorroga forja", "resgata penhor"."""
    from historia import condicoes as C
    a = C.atomo("alugando ferreiro")
    assert (a.tipo, a.alvo) == ("aluguel", "ferreiro") and C.chave_de_atomo(a) is None
    assert C.atomo("penhor ferreiro").tipo == "penhor"
    assert [C.efeito(t).alvo for t in ("aluga forja", "prorroga forja", "resgata penhor")] == \
        ["aluga", "prorroga", "resgata"]
    assert C.chave_de_efeito(C.efeito("aluga forja")) is None
    assert C.efeito("abre refino").tipo == "refino" and C.chave_de_efeito(C.efeito("abre refino")) is None
    with pytest.raises(C.ErroDeSintaxe):
        C.efeito("aluga ferreiro")
    m = Motor(Dados(), Estado())
    assert not m.cond({"type": "forge_renting", "rental": "oldstories:ferreiro"})
    assert not m.cond({"type": "forge_pawned", "rental": "oldstories:ferreiro"})
    for t in ("forge_rent", "forge_extend", "forge_redeem", "open_refine"):
        m.aplicar({"type": t})
