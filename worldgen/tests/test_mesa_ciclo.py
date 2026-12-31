"""O fotógrafo e o save são locais de teste. Exercita a mesma fila usada pela CLI."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from PIL import Image

from mesa import arte, avaliar, ciclo, foto


@pytest.fixture
def oficina(tmp_path, monkeypatch, capsys):
    v = SimpleNamespace(id="ensaio", pasta=tmp_path, erros=[])
    monkeypatch.setattr(arte, "FICHAS", tmp_path / "fichas")
    monkeypatch.setattr(arte, "SAIDA", tmp_path / "out")
    monkeypatch.setattr(foto, "SAIDA", tmp_path / "fotos")
    monkeypatch.setattr(avaliar, "_publicacao", lambda v: (None, "r1", {}))
    ficha = dict(marco="rochedo", vistas=dict(chegada=dict(intencao="ver o arco")), fotos=["longe", "perto"])
    papel = dict(escopo="pedra", tarefa="abrir", entrega="corte")
    direcao = dict(ideia="arco", recorte="margem", diretor="conferir", ler=["pedido"], fixo=["rio"],
                   autores=dict(escultor=papel, paisagista=papel), perguntas=["Onde passaria?"])
    for pasta, dados in (("arte", ficha), ("direcao", direcao)):
        arq = arte.FICHAS / v.id / pasta / "arco.yaml"
        arq.parent.mkdir(parents=True)
        arq.write_text(yaml.safe_dump(dados, sort_keys=False), encoding="utf-8")
    (tmp_path / "fotos.yaml").write_text("itens: [{id: longe, de: [2, 4], para: [9, 1]}, "
                                         "{id: perto, de: [8, 3], para: [9, 1]}]")
    raiz = arte.SAIDA / v.id / "arco"
    raiz.mkdir(parents=True)
    def gravar(nome, falhas, fonte="save"):
        r = dict(formato=avaliar.FORMATO, vitrine=v.id, lugar="arco", revisao="r1", fonte=fonte, falhas=falhas,
                 avisos=[], medidas={}, ficha=avaliar.assinatura(ficha),
                 arte=dict(ficha=arte.assinatura(ficha), fonte=fonte, medidas={}, avisos=["cor"], quando="hoje"))
        (raiz / f"{nome}.json").write_text(json.dumps(r))
    gravar("inicio", ["sem caminho"])
    gravar("montagem", [], "previa")
    gravar("aberto", [])
    gravar("ruim", ["sem caminho"])
    (foto.SAIDA / v.id).mkdir(parents=True)
    def fotos(dia, cor, revisao="r1", incompletas=()):
        for ponto in foto.pontos(v):
            png = foto.SAIDA / v.id / f"{ponto.id}.png"
            Image.new("RGB", (16, 9), cor).save(png)
            arte.automatico(v, fotos=[(ponto, png)], fonte="save", revisao=revisao, incompletas=incompletas)
            arq = raiz / "arte" / f"foto_{ponto.id}.json"
            arq.write_text(json.dumps(dict(ciclo.carregar(arq), quando=f"2026-12-0{dia}")), encoding="utf-8")
    parser = argparse.ArgumentParser()
    ciclo.argumentos(parser)
    def executar(*args, erro=None):
        capsys.readouterr()
        saida = [] if "--tarefa" in args else ["--json"]
        codigo = ciclo.rodar(v, parser.parse_args(["arco", *saida, *args]))
        r = json.loads(capsys.readouterr().out)
        if erro:
            assert codigo == 1 and erro in r["erro"], r
        else:
            assert codigo == 0, r
        return r
    return SimpleNamespace(cmd=executar, fotos=fotos, raiz=raiz, v=v)


def autoria(o):
    assert o.cmd("--base", "inicio")["fase"] == "referencia"
    o.fotos(1, "black")
    pedido = o.cmd("--fixar", "--nota", "clarear o caminho", "--tarefa")
    assert pedido["papel"] == "escultor" and pedido["hipotese"] == "clarear o caminho"
    assert len(pedido["referencias"]) == 2
    o.cmd("--entregar", "paisagista", "--nota", "algo", erro="ordem")
    o.cmd("--entregar", "escultor", erro="nota")
    assert o.cmd("--entregar", "escultor", "--nota", "corte")["papel"] == "paisagista"
    assert o.cmd("--entregar", "paisagista", "--nota", "folhas")["fase"] == "integracao"


def test_pacote_cego_e_conclusao(oficina):
    o = oficina
    assert o.cmd()["fase"] == "plano"
    assert not (o.raiz / "ciclos").exists()
    o.cmd("--base", "montagem", erro="save")
    o.cmd("--base", "../inicio", erro="inválido")
    autoria(o)
    o.cmd("--candidata", "aberto", "--nota", "ida", erro="nova captura")
    o.fotos(2, "white")
    r = o.cmd("--candidata", "aberto", "--nota", "ida e volta")
    assert r["papel"] == "critico"
    volta = r["estado"]["voltas"][0]
    assert volta["diferencas"]["falhas_resolvidas"] == ["sem caminho"]
    pasta = Path(volta["pacote"])
    pedido = o.cmd("--tarefa")
    assert set(pedido) == {"papel", "pasta", "instrucao"} and Path(pedido["pasta"]) == pasta
    assert sorted(p.name for p in pasta.iterdir()) == ["01_A.png", "01_B.png", "02_A.png", "02_B.png", "LEIA.txt"]
    assert "folhas" not in (pasta / "LEIA.txt").read_text(encoding="utf-8")
    for i in ("01", "02"):
        with Image.open(pasta / f"{i}_{volta['chave']}.png") as img:
            assert img.getpixel((0, 0)) == (255, 255, 255)
    o.cmd("--concluir", "--nota", "antes", erro="comparação")
    o.cmd("--parecer", volta["chave"], "--nota", "vejo o arco na segunda")
    pedido = o.cmd("--tarefa")
    assert pedido["venceu"] and pedido["parecer"] == "vejo o arco na segunda"
    assert pedido["diferencas"]["falhas_resolvidas"] == ["sem caminho"]
    assert o.cmd("--concluir", "--nota", "o aviso de cor ficou sem efeito")["fase"] == "concluido"
    assert arte.painel(o.v, arte.SAIDA)[0]["ciclos"]["principal"]["fase"] == "concluido"
    o.cmd("--base", "inicio", erro="iniciada")


def test_devolve_so_ao_responsavel_e_para_na_terceira(oficina):
    o = oficina
    autoria(o)
    assert o.cmd("--candidata", "ruim", "--nota", "bloqueada")["fase"] == "correcao"
    o.cmd("--parecer", "A", "--nota", "bonita", erro="pendente")
    o.cmd("--devolver", "arquiteto", "--nota", "cais", erro="fora da ficha")
    o.cmd("--devolver", "escultor", "--nota", "desobstruir")
    assert o.cmd("--entregar", "escultor", "--nota", "livre")["fase"] == "integracao"
    o.fotos(2, "white")
    o.cmd("--candidata", "aberto", "--nota", "livre")
    assert o.cmd("--parecer", "empate", "--nota", "arco discreto")["fase"] == "correcao"
    o.cmd("--concluir", "--nota", "sem vencedor", erro="comparação")
    o.cmd("--devolver", "paisagista", "--nota", "clareira")
    assert o.cmd("--tarefa")["correcao"] == "clareira"
    o.cmd("--entregar", "paisagista", "--nota", "claro")
    (o.raiz / "final.json").write_bytes((o.raiz / "aberto.json").read_bytes())
    o.cmd("--candidata", "final", "--nota", "livre", erro="nova captura")
    o.fotos(3, "red")
    volta = o.cmd("--candidata", "final", "--nota", "livre")["estado"]["voltas"][-1]
    perdeu = "B" if volta["chave"] == "A" else "A"
    assert o.cmd("--parecer", perdeu, "--nota", "perdeu o mistério")["papel"] == "usuario"
    o.cmd("--devolver", "escultor", "--nota", "mais", erro="aguarde")


def test_base_exige_fotos_corretas_e_nao_perde_estado(oficina):
    o = oficina
    o.cmd("--base", "inicio")
    o.cmd("--fixar", erro="fotografe")
    o.fotos(1, "black", revisao="antiga")
    o.cmd("--fixar", erro="refaça")
    o.fotos(1, "black", incompletas=["perto"])
    o.cmd("--fixar", erro="refaça")
    o.fotos(1, "black")
    Image.new("RGB", (16, 9), "blue").save(foto.SAIDA / o.v.id / "longe.png")
    o.cmd("--fixar", erro="refaça")
    assert o.cmd()["fase"] == "referencia"
    arq = arte.FICHAS / o.v.id / "direcao/arco.yaml"
    arq.write_text(arq.read_text(encoding="utf-8").replace("ideia: arco", "ideia: gruta"), encoding="utf-8")
    o.cmd(erro="mudou")
    arq.write_text("{}", encoding="utf-8")
    assert "falta ideia" in next(ciclo.validar(o.v))


def test_estudo_externo_sem_fotos_nem_save(oficina, monkeypatch):
    import hashlib
    from mesa import externa
    o = oficina
    o.v.config = dict(tamanho={"x": 120, "z": 120})
    arq = arte.FICHAS / o.v.id / "arte/arco.yaml"
    p = arte.ler(arq)
    p.pop("fotos")
    p["vistas"]["chegada"].update(olho=[10, 70, 10], alvo=[20, 65, 20])
    arq.write_text(yaml.safe_dump(p, sort_keys=False))
    monkeypatch.setattr(avaliar, "_publicacao", lambda v: pytest.fail("leu o save"))
    caixa, vistas = externa.enquadramentos(o.v, "arco", p)
    assinatura = arte.assinatura([caixa, vistas, externa.TAMANHO])
    for i, nome in enumerate(("antes", "depois")):
        pasta = o.raiz / "olho" / nome
        pasta.mkdir(parents=True)
        foto = pasta / "chegada.png"
        Image.new("RGB", (16, 9), "red" if i else "blue").save(foto)
        imagens = dict(chegada=hashlib.sha256(foto.read_bytes()).hexdigest())
        r = ciclo.carregar(o.raiz / "aberto.json")
        r.update(fonte="externa", revisao=str(i), ficha=avaliar.assinatura([p, {}, assinatura]),
                 externa=dict(ficha=assinatura, imagens=imagens))
        r["arte"].update(ficha=arte.assinatura(p), fonte="previa")
        (o.raiz / f"{nome}.json").write_text(json.dumps(r))
    o.cmd("--base", "antes")
    o.cmd("--fixar")
    o.cmd("--entregar", "escultor", "--nota", "vão")
    o.cmd("--entregar", "paisagista", "--nota", "luz")
    r = o.cmd("--candidata", "depois", "--nota", "vista")
    o.cmd("--parecer", r["estado"]["voltas"][0]["chave"], "--nota", "janela clara")
    assert o.cmd("--concluir", "--nota", "conferir no jogo")["fase"] == "estudo"
