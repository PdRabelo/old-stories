"""O balanço de combate (docs/BALANCO_COMBATE.md): os números instalados são os da camada, a camada escreve só o que
promete, e as builds dos jogadores simulados são compráveis na árvore."""
import json

import pytest

from forge.lab.balanco import armas as AM
from forge.lab.balanco import bateria as T
from forge.lab.balanco import builds as B
from forge.lab.balanco import diagnostico as D
from forge.lab.balanco import medidas as MD
from forge.lab.balanco import numeros as N


def test_mod_instalado_com_os_numeros_do_balanco():
    # se falhar: alguém regravou um JSON sem a camada. `python -m forge lab balanco aplicar` põe de volta
    assert N.aplicar(gravar=False) == []


def test_todo_numero_tem_porque():
    assert [k for k, e in N.ler().items() if not e.get("porque")] == []


def test_caminho_com_aspas_e_colchete():
    assert N.passos("a.b[x].c") == [("k", "a"), ("k", "b"), ("i", "x"), ("k", "c")]
    assert N.passos("ranks.values.'events.strike.heavy'") == [("k", "ranks"), ("k", "values"), ("k", "events.strike.heavy")]


def test_teste_de_armas_so_troca_a_arma():
    ps = AM.pessoas()
    for grupo in ("solta", "escudo"):
        ordens = {p.id: p.ordem for p in ps.values() if p.id.startswith(grupo)}
        sem_maestria = {tuple("arma" if s.startswith("oldstories:mastery_") and not s.endswith("_shield") else s for s in o)
                        for o in ordens.values()}
        assert len(sem_maestria) == 1, "a build tem de ser a mesma; só a maestria muda"
        for id_, o in ordens.items():
            assert f"oldstories:mastery_{AM.ARMAS[id_.split('_')[1]][1]}" in o
    for p in ps.values():
        nivel = p.niveis[1]
        gastos, ranks = B.comprar(p, nivel)
        assert p.build is None or ranks, p.id


TEXTO = '{\n  "a": {"x": 1,  "y": [ {"anim": "soco", "d": 2}, {"anim": "chute", "d": 3} ]},\n  "k.z": 5\n}\n'


@pytest.mark.parametrize("caminho,valor,troca", [
    ("a.x", 9, ('"x": 1', '"x": 9')),
    ("a.y[chute].d", 7, ('"d": 3', '"d": 7')),
    ("a.y[0].d", 7, ('"d": 2', '"d": 7')),
    ("'k.z'", 6, ('"k.z": 5', '"k.z": 6')),
])
def test_escrever_troca_so_o_valor(caminho, valor, troca):
    # o resto do arquivo fica byte a byte: outra sessão pode estar editando os sons do mesmo JSON
    assert N.escrever(TEXTO, caminho, valor) == TEXTO.replace(*troca)


def test_escrever_cria_apaga_e_repete():
    novo = N.escrever(TEXTO, "a.lead", 0.4)
    assert json.loads(novo)["a"]["lead"] == 0.4
    assert N.escrever(novo, "a.lead", 0.4) == novo
    assert json.loads(N.escrever(novo, "a.lead", N.TIRA)) == json.loads(TEXTO)
    with pytest.raises(KeyError):
        N.escrever(TEXTO, "nada.x", 1)


def test_texto_e_dicionario_dao_no_mesmo():
    d = json.loads(TEXTO)
    N._por(d, "a.y[soco].d", 8)
    assert d == json.loads(N.escrever(TEXTO, "a.y[soco].d", 8))


def test_todo_mob_tem_papel():
    papeis = D.metas()["papeis"]
    assert [m for m in T.mobs_do_jogo() if T.papel(m) not in papeis] == []


@pytest.mark.parametrize("pid", list(B.personas()))
def test_build_da_persona_e_compravel(pid):
    p = B.personas()[pid]
    for nivel in range(p.niveis[0], p.niveis[1] + 1):
        compras, ranks = B.comprar(p, nivel)
        assert len(compras) == (sum(ranks.values()) if p.build else 0)
        assert B.montar(p, nivel)


def test_elementalista_nao_pisca():
    # um mago do ramo dos elementos não chega no Piscar: o jogador simulado também não
    for nivel in (5, 8, 15):
        assert "arcane_blink" not in B.comprar(B.personas()["elementalista"], nivel)[1]


def test_porra_louca_nao_vale_no_contrato_de_quem_pede_leitura():
    assert {k for k in B.personas() if D.afoita(k)} == {"aprendiz_afoito", "mago_afoito", "berserker"}
    assert set(D.PEDE_LEITURA) == {"elite", "mini-boss", "boss"}


# --- abertura e arremate, variedade (BALANCO_COMBATE.md 8) ---

def _kit(pid, nivel):
    return {k["id"].split(":")[-1]: k for k in B.montar(B.personas()[pid], nivel)["kit"]}


def test_toda_build_do_guerreiro_abre_e_arremata():
    # se uma build perde o par, a melhor escolha volta a ser soltar a skill mais forte sozinha
    for pid in ("guardiao", "sangue", "impeto", "berserker"):
        kit = _kit(pid, B.personas()[pid].niveis[0])
        assert any(B.ABERTO in k.get("aplica", []) for k in kit.values()), pid
        assert any(B.ABERTO in k.get("reage", {}) for k in kit.values()), pid


def test_o_bot_sabe_o_combo_arcano():
    kit = _kit("arcanista", 15)
    assert B.ABERTO in kit["arcane_blast"]["aplica"] and B.ABERTO in kit["ley_line"]["aplica"]
    assert B.ABERTO in kit["ley_line"]["reage"] and B.ABERTO in kit["rune_swarm"]["reage"]


def test_golpe_basico_nunca_arremata():
    for pid in B.personas():
        for k in B.montar(B.personas()[pid], B.personas()[pid].niveis[0])["kit"]:
            assert k["tipo"] != "golpe" or not k.get("reage")


def test_so_clique_mede_do_primeiro_ao_ultimo_golpe_entre_skills():
    g = MD.GOLPE
    bot = [[0] * 7 + [g if 10 <= t <= 50 or 90 <= t <= 100 else 0] for t in range(120)]
    assert MD._so_clique(bot, 0, [60]) == 2.0
    assert MD._so_clique(bot, 0, []) == 4.5
    assert MD._so_clique([[0] * 8] * 40, 0, []) == 0


def test_aprendiz_so_tem_o_golpe_basico():
    for pid in ("aprendiz_escudo", "aprendiz_lanca", "aprendiz_afoito"):
        p = B.personas()[pid]
        assert B.fontes(p, p.niveis[0]) == ["golpe"]
        assert D.variedade(pid, {"basico": 1.0}) == []


def test_variedade_acusa_o_spam():
    linha = {"basico": 0.5, "skill_s": 4.0, "so_clique_s": 9.0, "premio": 0.01}
    assert {a.tipo for a in D.variedade("impeto", linha)} == {"basico", "skill_rara", "so_clique", "combo_nao_paga"}
    assert [a.tipo for a in D.variedade("impeto", {"basico": 0.1, "skill_s": 1.5, "so_clique_s": 2.0, "premio": 0.4})] \
        == ["combo_obriga"]
    assert D.variedade("berserker", linha) == []            # a porra-louca mede outra coisa
    rr = {"so-golpe": {"razao": 0.9}, "sem_combo": {"razao": 1.2}, "sem-plow": {"razao": 1.0}}
    assert {a.tipo for a in D.variedade("impeto", None, rr)} == {"spam", "planejar_custa"}


def test_multiplicador_do_arremate_vem_da_skill():
    assert MD._arremate("crushing_blow") == 1.5 and MD._arremate("rune_swarm") == 1.35
    assert MD._arremate("arcane_bolt") == 1.0 and MD._arremate("nao_existe") == 1.0
