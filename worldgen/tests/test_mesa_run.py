"""mesa.run: o server.properties aponta para o save da vitrine."""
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
