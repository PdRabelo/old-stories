"""`mesa tempo` e `mesa testar`: o relógio repartido sem contar duas vezes, e a suíte repartida sem perder arquivo."""

from datetime import datetime, timedelta

from mesa.tempo import classe, repartir
from mesa.testar import _medir, grupos


def _passo(s, tipo, *blocos, **mais):
    return datetime(2026, 12, 31) + timedelta(seconds=s), {"type": tipo, "message": {"content": list(blocos)}, **mais}


def test_cada_intervalo_e_de_quem_o_fecha():
    usa = {"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": "python -m mesa --vitrine campina terreno", "description": "monta"}}
    gasto, vezes, longas = repartir([
        _passo(0, "user", {"type": "text", "text": "faz"}),
        _passo(5, "assistant", {"type": "thinking"}),
        _passo(8, "assistant", usa),
        _passo(68, "user", {"type": "tool_result", "tool_use_id": "a"}),
        _passo(70, "assistant", {"type": "text", "text": "pronto"}),
        _passo(900, "user", {"type": "text", "text": "e agora?"}),
    ])
    assert dict(gasto) == {"usuário": 830, "agente · pensar": 5, "agente · comandos e código": 3, "ferramenta · mesa terreno": 60, "agente · texto": 2}
    assert longas[0] == (60, "ferramenta · mesa terreno", "monta")


def test_a_ferramenta_mais_cara_da_o_nome():
    c = lambda t: classe("Bash", {"command": t})
    assert c("python -m mesa testar") == c("python -m pytest -q tests; python -m mesa avaliar vau") == "testes"
    assert c("python -m mesa cenas ver casa_do_barco") == "mesa cenas ver"
    assert c("cat a | grep b") == "leitura e git"


def test_grupos_nao_perdem_arquivo_e_o_demorado_sai_primeiro():
    tempos = {"grande.py": 90, "medio.py": 30, **{f"m{i}.py": 4 for i in range(5)}}
    todos = [*tempos, "novo.py"]
    g = grupos(todos, tempos)
    assert g[:3] == [["grande.py"], ["medio.py"], ["novo.py"]]
    assert sorted(a for x in g for a in x) == sorted(todos)
    assert max(len(x) for x in g) == 3


def test_medir_soma_preparo_e_corpo():
    assert _medir("1.50s setup    tests/test_a.py::test_x\n0.25s call     tests\\test_a.py::test_x[1]\n") == {"test_a.py": 1.75}
