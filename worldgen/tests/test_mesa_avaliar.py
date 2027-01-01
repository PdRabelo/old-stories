"""Casos pequenos, sem depender do save oficial."""
import json
from types import SimpleNamespace

import pytest
from mesa import avaliar as av
from mesa.terreno import plantas


def grade(d):
    return lambda x, y, z: d.get((x, y, z), "minecraft:air")


def relatorio():
    return dict(medidas={}, falhas=[], avisos=[])


def test_cais_coberto_e_cais_elevado():
    p = dict(nome="cais", caixa=[0, 0, 4, 3], eixo="x", niveis=[62, 63], materiais=["minecraft:spruce_planks"])
    d = {(x, 62, z): p["materiais"][0] for x, z in av.colunas(p["caixa"])}
    for x, z in av.colunas(p["caixa"]):
        d[x, 63, z] = plantas.FOLHA
    for x, z in [(0, 0), (3, 2)]:
        d[x, 62, z] = d[x, 63, z] = "minecraft:stripped_spruce_log"
    d[1, 63, 0] = "minecraft:barrel"
    antes = relatorio()
    av.piso(grade(d), p, antes)
    assert antes["falhas"] and antes["medidas"]["cais.livre"] == 0
    assert antes["obstaculos"] == {plantas.FOLHA: 9, "minecraft:barrel": 1}
    for x in range(4):
        d[x, 63, 1] = p["materiais"][0]
    depois = relatorio()
    av.piso(grade(d), p, depois)
    assert not depois["falhas"]
    assert depois["medidas"]["cais.y"] == 63
    assert depois["medidas"]["cais.livre"] == 4
    d[1, 65, 1] = "minecraft:stone"
    teto = relatorio()
    av.piso(grade(d), p, teto)
    assert teto["falhas"]


def test_travessia_separa_cantos_e_preserva_ausencia():
    p = dict(caixa=[0, 0, 9, 9], y=63, bloco=plantas.FOLHA, revisar_acima=2,
             paradas={"a": [0, 0], "b": [5, 4], "c": [8, 8]})
    d = {(x, 63, z): plantas.FOLHA for x, z in [(0, 0), (1, 0), (5, 4), (6, 5)]}
    r = relatorio()
    av.travessia(grade(d), p, r)
    assert r["medidas"] == {"travessia.manchas": 3, "vao.a.b": 4.24}
    assert len(r["falhas"]) == len(r["avisos"]) == 1


def test_corda_da_galeria_nao_substitui_os_achados_na_copa():
    p = dict(caixa=[0, 0, 0, 8, 6, 8], bloco=plantas.ACHADO, nome="achados", alvo=[5, 1, 0], fov=70,
             olhos={"sul": [1.5, 1.5, 1.5]},
             suspensao=dict(fio=plantas.CORDA, apoios=["minecraft:moss_block"], minimo=2))
    d = {(5, 1, 1): plantas.ACHADO, (5, 2, 1): plantas.CORDA, (5, 3, 1): "minecraft:moss_block",
         (0, 1, 1): plantas.ACHADO, (0, 2, 1): plantas.CORDA, (0, 3, 1): "oldstories:willow_rope_line",
         (3, 1, 1): plantas.CORTINA}
    r = relatorio()
    av.foco(grade(d), p, r)
    m = r["medidas"]
    assert m["achados.total"] == 2 and m["achados.na_copa"] == 1 and r["falhas"]
    assert m["achados.sul.no_quadro"] == 1
    assert m["achados.sul.folhas_opacas"] == 0 and m["achados.sul.folhas_transparentes"] == 1
    d[3, 1, 1] = "minecraft:stone"
    assert av.visada(grade(d), p["olhos"]["sul"], [5.5, 1.5, 1.5]) == (0, 0)


def test_comparar_rejeita_mudanca_da_ficha():
    a = dict(formato=1, revisao="1", vitrine="a", lugar="ilha", ficha="v1", medidas={"x": 1}, falhas=["cais"])
    b = dict(a, revisao="2", medidas={"x": 4}, falhas=[])
    assert av.comparar(b, a)["diferencas"] == {"x": 3}
    assert av.comparar(b, a)["falhas_resolvidas"] == ["cais"]
    with pytest.raises(ValueError, match="mesma ficha"):
        av.comparar(dict(b, ficha="v2"), a)


def test_incompleto_nao_e_ar(monkeypatch, tmp_path):
    monkeypatch.setattr(av.anvil, "ler_chunk", lambda *a: None)
    with pytest.raises(ValueError, match="incompleto"):
        av.leitor(tmp_path, {"x": -1536, "z": -1536})(960, 70, 1999)


def test_guardar_comparar_e_exigir(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(av, "RAIZ", tmp_path)
    monkeypatch.setattr(av, "SAIDA", tmp_path / "out")
    pasta = tmp_path / "avaliacoes/campina"
    pasta.mkdir(parents=True)
    (pasta / "vau.yaml").write_text("superficie: [0, 0, 32, 32]")
    v = SimpleNamespace(id="campina", erros=[], config={"tamanho": {"x": 32, "z": 32}})
    a = SimpleNamespace(id="vau", guardar="base", comparar=None, exigir=True, json=True)
    monkeypatch.setattr(av.mundo, "save", lambda v: tmp_path)
    monkeypatch.setattr(av.construir, "revisao", lambda v: "abc")
    monkeypatch.setattr(av, "MAPA", tmp_path)
    assert av.rodar(v, a) == 1
    assert "revisão" in json.loads(capsys.readouterr().out)["erro"]
    monkeypatch.setattr(av, "avaliar", lambda v, f, copia=None: dict(relatorio(), revisao="abc", falhas=["cais"]))
    assert av.rodar(v, a) == 2
    assert json.loads(capsys.readouterr().out)["falhas"] == ["cais"]
    assert av.rodar(v, a) == 1  # a base é imutável
    capsys.readouterr()
    a.guardar, a.comparar, a.exigir = None, "base", False
    assert av.rodar(v, a) == 0
    assert json.loads(capsys.readouterr().out)["comparacao"]["diferencas"] == {}


def test_caminho_anda_com_o_corpo_inteiro_nos_dois_sentidos():
    """Uma tábua de 9 blocos com um vão de 2 (dá para pular) e, depois, com um poste no meio e com um teto baixo."""
    p = {"ponte": dict(paradas=[[0, 0], [8, 0]], caixa=[0, 0, 9, 1], y=[60, 70], salto=2)}
    chao = {(x, 63, 0): "minecraft:spruce_planks" for x in range(9) if x not in (4, 5)}
    r = relatorio()
    av.caminhos(grade(chao), p, r)
    assert not r["falhas"] and r["medidas"]["caminho.ponte.pulos"] == 2       # um na ida, um na volta
    for tapa in ({(7, 64, 0): "minecraft:oak_wood", (7, 65, 0): "minecraft:oak_wood"}, {(2, 65, 0): "minecraft:stone"},
                 {(3, 64, 0): "minecraft:lava"}):
        r = relatorio()
        av.caminhos(grade({**chao, **tapa}), p, r)
        assert len(r["falhas"]) == 2, tapa
    largo = {**chao}
    del largo[3, 63, 0]
    r = relatorio()
    av.caminhos(grade(largo), p, r)
    assert r["falhas"]                                                        # vão de 3: longo demais para este lugar


def test_caminho_nao_conta_agua_nem_degrau_de_dois_na_volta():
    p = {"margem": dict(paradas=[[0, 0], [2, 0]], caixa=[0, 0, 3, 1], y=[58, 70])}
    d = {(0, 65, 0): "minecraft:stone", (1, 65, 0): "minecraft:stone", (2, 63, 0): "minecraft:stone"}
    r = relatorio()
    av.caminhos(grade(d), p, r)
    assert r["falhas"] == ["caminho margem: sem passagem a pé de (2, 0) para (0, 0)"]   # desce 2, mas não sobe
    d[2, 64, 0] = "minecraft:water"
    r = relatorio()
    av.caminhos(grade(d), p, r)
    assert r["falhas"] == ["caminho margem: não dá para ficar de pé em (2, 0) entre y=58 e 70"]


def test_chunks_da_ficha_vao_ate_a_camera():
    v = SimpleNamespace(config={"origem_mundo": {"x": -1536, "z": -1536}})
    piso = {"superficie": [0, 0, 3000, 3000], "piso": {"caixa": [34, 34, 40, 40]}}
    assert av.chunks_da_ficha(v, piso) == {(-94, -94)}
    piso["piso"]["caixa"] = [33, 34, 40, 40]      # um bloco a menos e a margem alcança o vizinho
    assert av.chunks_da_ficha(v, piso) == {(-95, -94), (-94, -94)}
    alvo = {"foco": {"caixa": [34, 60, 34, 40, 90, 40], "olhos": {"longe": [100.5, 70, 36.5]}}}
    assert av.chunks_da_ficha(v, alvo) == {(x, -94) for x in range(-94, -89)}
    assert av.chunks_da_ficha(v, {"superficie": [0, 0, 32, 32]}) == set()


def test_motor_le_a_copia_e_nao_o_save(tmp_path, monkeypatch):
    from mesa import recolher
    v = SimpleNamespace(id="campina", config={"origem_mundo": {"x": 0, "z": 0}})
    save, copia, lidos, pedidos = tmp_path / "save", tmp_path / "copia", [], []
    monkeypatch.setattr(av, "_publicacao", lambda v: (save, "abc", {"tamanho": [64, 64]}))
    monkeypatch.setattr(recolher, "gerar_gabarito", lambda s, cs: pedidos.append((s, cs)) or copia)
    monkeypatch.setattr(av, "leitor", lambda s, o: lidos.append(s))
    monkeypatch.setattr(av, "piso", lambda *a: None)
    monkeypatch.setattr(av.arte, "chunks", lambda v, arq: {(3, 3)})
    ficha = {"piso": {"caixa": [4, 4, 8, 8]}}
    assert av.avaliar(v, ficha, av.do_motor(v, ficha))["fonte"] == "motor"
    assert "fonte" not in av.avaliar(v, ficha)
    av.do_motor(v, ficha, "arte.yaml")      # a arte enxerga mais longe e entra na mesma geração
    assert lidos == [copia, save] and pedidos == [(save, {(0, 0)}), (save, {(0, 0), (3, 3)})]


def test_caminho_abre_a_porta_e_visita_cada_morador(tmp_path):
    piso = {(x, 63, 0): "minecraft:spruce_planks" for x in range(9)}
    porta = {(4, 64, 0): "minecraft:spruce_door", (4, 65, 0): "minecraft:spruce_door"}
    (tmp_path / "postos.json").write_text(json.dumps({"construcoes": {
        "casa": {"postos": [{"nome": "ana", "de": "obra", "local": [7, 0], "y": 64}, {"nome": "longe", "de": "obra", "local": [70, 0], "y": 64}]},
        "varal": {"postos": [{"nome": "meio", "de": "meio", "local": [5, 0], "y": 64}]}}}), encoding="utf-8")
    p = av.com_moradores(SimpleNamespace(pasta=tmp_path), {"rua": dict(paradas=[[0, 0]], caixa=[0, 0, 9, 1], y=[60, 70], moradores=True)})
    assert list(p) == ["rua", "rua.ana"]
    r = relatorio()
    av.caminhos(grade({**piso, **porta}), p, r)
    assert not r["falhas"] and r["medidas"]["caminho.rua.ana.passos"] == 14
    r = relatorio()
    av.caminhos(grade({**piso, (4, 64, 0): "minecraft:stone", (4, 65, 0): "minecraft:stone"}), p, r)
    assert len(r["falhas"]) == 2
