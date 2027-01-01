"""Obra de grande porte (mesa/obra/porte.py), a quadra que põe os estudos no mundo de teste (mesa/quadra.py) e os próprios estudos."""

import json
import math
from types import SimpleNamespace

import pytest

from mesa.__main__ import VITRINES
from mesa.obra import carregar_modulo, construir
from mesa.obra.forma import Espinha
from mesa.obra.inspetor import inspecionar
from mesa.obra.kit import Obra
from mesa.obra.porte import Lados, Quadra, Tambor, arco, caracol, chanfrar, na_beira, vestir
from mesa.olho.recursos import Recursos
from mesa.quadra import MARCA, ErroQuadra, arquivos, deixar_pendente, instalar, instalar_pendente, pendente, regioes

ENSAIO = VITRINES / "ensaio" / "construcoes"
PALETAS = {"botica_da_curva": ("verde", "tabuinha", "escura"), "casa_do_calafate": ("cobre", "breu"), "olaria_do_gargalo": ("palha", "velha"),
           "torre_do_sinal": ("barro", "pedra"), "ponte_do_pedagio": ("cobre", "barro")}


def test_tambor_todo_pilar_fica_no_proprio_eixo():
    T = Tambor(0, 0, 9.5, 9, giro=110)
    assert len(set(T.eixos)) == 9
    for i, (x, z) in enumerate(T.eixos):
        assert T.ler(x, z).i == i and T.ler(x, z).u == 0
    assert all(math.hypot(x, z) <= 9.5 for x, z in T.colunas(9.5)) and T.ler(20, 0).n == pytest.approx(10.5)


def test_lados_e_quadra_sabem_dentro_e_fora():
    ponte = Lados(Espinha([(-20, 0), (20, 0)], 4), [5, 35])
    assert ponte.ler(0, 0).n < 0 < ponte.ler(0, 7).n and ponte.ler(0, 7).lado == -ponte.ler(0, -7).lado
    assert ponte.ler(-15, 7).i == 0 and ponte.ler(15, 7).i == 1
    q = Quadra(0, 0, 6, 8, em_x=(0,))
    assert q.ler(6, 0).n == 0 and q.ler(6, 0).u == 0 and q.ler(9, 3).n == 3 and q.ler(0, 0).n < 0


def test_vestir_chanfrar_e_a_beira():
    """Uma cornija que avança dois blocos sobre o fuste: a casca fica oca, o degrau vira escada de ponta-cabeça, o lábio não tem falha."""
    o, T = Obra("teste"), Tambor(0, 0, 8, 6)
    relevo = lambda v, y: 0.0 if y < 10 else 1.5 if y < 12 else None
    postos = vestir(o, T, T.colunas(11), 0, 13, relevo, lambda v, y, r: "stone_brick", oco=3)
    assert not o.cheio(0, 5, 0) and o.cheio(8, 5, 0) and not o.cheio(8, 12, 0) and max(y for _, y, _ in postos) == 11
    beira = {(x, z) for x, y, z in postos if y == 11 and na_beira(T, relevo, x, z, 11)}
    assert beira and all(any((x + i, z + j) in beira for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j) for x, z in beira)
    assert chanfrar(o, postos, cima=False) > 8
    escadas = [(p, s) for p, s in o.b.items() if s.name.endswith("_stairs")]
    assert escadas and all(s.get("half") == "top" and p[1] == 9 for p, s in escadas)


def test_caracol_sobe_de_meio_em_meio():
    alturas = caracol(Obra("teste"), 0, 0, 2, 5, 0, 18, "spruce", passo=9)
    todas = {h for hs in alturas.values() for h in hs}
    assert todas == {k / 2 for k in range(1, 37)}


def test_arco_abre_ate_a_flecha():
    f = arco(0, 6, 5)
    assert f(0, 5) < 0 < f(0, 6.5) and f(4.5, 0) < 0 < f(5.5, 0) and f(4.8, 4) > 0 and f(3, 2) == f(-3, 2)


def save(pasta, campo, texto):
    for i, j in regioes(campo):
        (pasta / "region").mkdir(parents=True, exist_ok=True)
        (pasta / "region" / f"r.{i}.{j}.mca").write_text(texto)
    return pasta


def test_a_quadra_so_troca_o_que_ela_escreveu(tmp_path):
    campo = dict(x=1088, z=-128, tamanho=256)
    assert regioes(campo) == [(2, -1), (2, 0)]
    estudio, mundo = save(tmp_path / "estudio", campo, "novo"), tmp_path / "save"
    (estudio / "region" / "r.0.0.mca").write_text("fora do campo")
    mundo.mkdir()
    assert sorted(instalar(estudio, mundo, arquivos(campo))) == ["region/r.2.-1.mca", "region/r.2.0.mca"]
    assert not (mundo / "region" / "r.0.0.mca").exists() and len(json.loads((mundo / "oldstories" / MARCA).read_text())) == 2
    assert instalar(estudio, mundo, arquivos(campo))                                            # de novo: são dela
    alheio = save(tmp_path / "outro", campo, "do usuário")
    with pytest.raises(ErroQuadra, match="não escreveu"):
        instalar(estudio, alheio, arquivos(campo))
    assert (alheio / "region" / "r.2.0.mca").read_text() == "do usuário"


def test_com_o_servidor_ligado_a_quadra_fica_pendente(tmp_path):
    campo = dict(x=1088, z=-128, tamanho=256)
    estudio, mundo, pasta = save(tmp_path / "estudio", campo, "novo"), tmp_path / "save", tmp_path / "pendente"
    mundo.mkdir()
    assert not pendente(mundo, pasta)
    deixar_pendente(estudio, mundo, arquivos(campo), pasta)
    assert pendente(mundo, pasta) and not pendente(tmp_path / "outro", pasta) and not (mundo / "region").exists()
    instalar_pendente(mundo, pasta)
    assert (mundo / "region" / "r.2.0.mca").read_text() == "novo" and not pasta.exists()


def test_os_lugares_da_quadra_existem():
    from mesa.dados import carregar
    from mesa.quadra import ler
    campo, itens = ler(carregar(VITRINES / "ensaio"))
    postos = {(i["obra"], i["paleta"]) for i in itens}
    assert postos <= {(k, p) for k, ps in PALETAS.items() for p in ps} and {k for k, _ in postos} == set(PALETAS)
    assert campo["tamanho"] == 256


@pytest.mark.parametrize("nome, paleta", [(k, p) for k, ps in PALETAS.items() for p in ps])
def test_os_estudos_em_cada_paleta(nome, paleta):
    from mesa.obra.detalhe import MANCHAS
    from mesa.obra.paleta import costuras
    assert set(carregar_modulo(ENSAIO / f"{nome}.py").PALETAS) == set(PALETAS[nome])
    o, _ = construir(ENSAIO / f"{nome}.py", paleta)
    assert [a.chave for a in inspecionar(o, Recursos(), perto=True).avisos] == []
    assert costuras(o.b)["manchas"] < MANCHAS


def test_so_de_ver_e_passeio():
    """O piso alto a céu aberto só conta como lugar de andar quando a obra diz que é; a beirada só de ver não é cobrada."""
    o = Obra("teste")
    o.so_de_ver(3, 9, 2, 1, 7, 5, "cornija")
    assert o.de_ver == [((1, 7, 2, 3, 9, 5), "cornija", None)]
    assert SimpleNamespace(**vars(o)).passeio == set()
