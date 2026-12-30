"""mesa.run: o server.properties aponta para o save da vitrine."""
from types import SimpleNamespace

from mesa import run
from mesa.construir import registrar_revisao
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


def test_cliente_usa_o_endereco_e_a_entrada_da_mesa(monkeypatch, tmp_path):
    save = tmp_path / "run-server/oficial"
    pacote = save / "oldstories/worldgen"
    mapa = tmp_path / "out/terreno/regiao"
    pacote.mkdir(parents=True)
    mapa.mkdir(parents=True)
    (pacote / "world.json").write_text("{}", encoding="utf-8")
    (mapa / "info.json").write_text('{"vitrine":"campina"}', encoding="utf-8")
    for pasta in (pacote, mapa):
        registrar_revisao(pasta, "atual")
    janelas = {}
    com_servidor = False

    def janela(titulo, comando, _):
        nonlocal com_servidor
        janelas[titulo] = comando
        if titulo == "mesa - servidor":
            com_servidor = True

    monkeypatch.setattr(run, "WORLDGEN", tmp_path)
    monkeypatch.setattr(run, "REPO", tmp_path)
    monkeypatch.setattr(run, "porta_ocupada", lambda _: False)
    monkeypatch.setattr(run, "porta_do_servidor", lambda: 25800)
    monkeypatch.setattr(run, "_janela", janela)
    monkeypatch.setattr(run, "_esperar_porta", lambda *_: True)
    monkeypatch.setattr(run, "apontar_save", lambda _: None)
    args = SimpleNamespace(cliente=True, manter=True, sem_servidor=False, seco=False, porta=8766,
                           olho=False, sem_navegador=True)

    assert run.rodar(args, "campina", save, lambda: com_servidor, (-578, 70, 460, -107), lambda: "atual") == 0
    assert janelas["mesa - servidor"][1:] == ["-PoldstoriesWorld=oficial",
                                             "-PoldstoriesEntry=-578,70,460,-107", "runServer"]
    assert janelas["mesa - cliente"][1:] == ["-PoldstoriesQuickPlay=127.0.0.1:25800", "runClient"]
    assert "onboardAccessibility:false" in (tmp_path / "run/options.txt").read_text(encoding="utf-8")


def test_mapa_da_mesma_vitrine_com_revisao_antiga_pede_construcao(monkeypatch, tmp_path, capsys):
    pacote = tmp_path / "oficial/oldstories/worldgen"
    mapa = tmp_path / "out/terreno/regiao"
    pacote.mkdir(parents=True)
    mapa.mkdir(parents=True)
    (pacote / "world.json").write_text("{}", encoding="utf-8")
    (mapa / "info.json").write_text('{"vitrine":"campina"}', encoding="utf-8")
    registrar_revisao(pacote, "atual")
    registrar_revisao(mapa, "antiga")
    monkeypatch.setattr(run, "WORLDGEN", tmp_path)
    monkeypatch.setattr(run, "porta_ocupada", lambda _: False)
    args = SimpleNamespace(cliente=False, manter=False, sem_servidor=False, seco=True, porta=8766,
                           olho=False, sem_navegador=True)

    assert run.rodar(args, "campina", tmp_path / "oficial", lambda: False, revisao=lambda: "atual") == 0
    assert "construindo o pacote e o mapa da Mesa para o save oficial" in capsys.readouterr().out
