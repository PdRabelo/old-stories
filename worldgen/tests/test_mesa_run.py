"""mesa.run: o server.properties aponta para o save da vitrine."""
from types import SimpleNamespace

from mesa import run
from mesa.run import apontar_save


def test_troca_o_level_name_e_preserva_o_resto(tmp_path):
    arq = tmp_path / "server.properties"
    arq.write_text("a=1\nlevel-name=world\nserver-port=25565\n", encoding="utf-8")
    assert apontar_save(tmp_path / "ensaio", arq) == "world"
    assert arq.read_text(encoding="utf-8") == "a=1\nlevel-name=ensaio\nserver-port=25565\n"
    assert apontar_save(tmp_path / "ensaio", arq) is None          # já estava certo


def test_ignora_save_fora_de_run_server(tmp_path):
    arq = tmp_path / "server.properties"
    arq.write_text("level-name=world\n", encoding="utf-8")
    assert apontar_save(tmp_path / "outra" / "ensaio", arq) is None
    assert "world" in arq.read_text(encoding="utf-8")


def test_aponta_save_na_primeira_execucao(tmp_path):
    arq = tmp_path / "run-server" / "server.properties"
    assert apontar_save(arq.parent / "oficial", arq) is None
    assert arq.read_text(encoding="utf-8") == "level-name=oficial\n"


def test_porta_ocupada_nao_confunde_outro_save(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(run, "porta_ocupada", lambda porta: porta == 25565)
    monkeypatch.setattr(run, "porta_do_servidor", lambda: 25565)
    args = SimpleNamespace(cliente=False, manter=False, sem_servidor=False, seco=True, porta=8766)
    assert run.rodar(args, "campina", tmp_path / "oficial", lambda: False) == 1
    assert "save oficial não está aberto" in capsys.readouterr().out
