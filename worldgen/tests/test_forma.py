"""A casa que não é caixa (mesa/obra/forma.py) e a conta que diz quanto uma obra é de caixa (detalhe.forma)."""

import math

import pytest

from mesa.__main__ import VITRINES
from mesa.obra import construir
from mesa.obra.detalhe import forma
from mesa.obra.forma import PERFIS, Cobertura, Espinha, Fatias, Planta, firmar, proa, quilha
from mesa.obra.inspetor import inspecionar
from mesa.obra.kit import DIRS, Obra, S
from mesa.obra.telhado import Telhado
from mesa.olho.recursos import Recursos
from mesa.repeticao import conferir, forma_de

ENSAIO = VITRINES / "ensaio" / "construcoes"


def coberta(linha, **k):
    o = Obra("teste")
    tel = Telhado()
    tel.juntar(Cobertura("t", linha, k.pop("base", 4), k.pop("crista", 10), forro=S("oak_planks"), **k))
    tel.assentar(o)
    firmar(o, tel)
    return o, tel


def presas(o, tel):
    """As colunas do telhado a que se chega das de cima da parede, de bloco em bloco pelo mesmo y."""
    visto = {c for c in tel.peca if not tel.dono[c].so_telha(*c, tel.T[c])}
    fila = list(visto)
    while fila:
        x, z = fila.pop()
        for dx, dz in DIRS.values():
            v = (x + dx, z + dz)
            if v in tel.peca and v not in visto and any(o.cheio(x, y, z) and o.cheio(v[0], y, v[1]) for y in range(tel.fundo[v], tel.peca[v] + 1)):
                visto.add(v)
                fila.append(v)
    return visto


def test_espinha_reta_e_uma_caixa():
    linha = Espinha([(0, 0), (0, 10)], 3)
    assert linha.colunas(0) == {(x, z) for x in range(-3, 4) for z in range(11)}
    p = linha.local(2, 4)
    assert (p.d, p.beira, p.fim) == (2, -1, 0) and p.t == pytest.approx(0.4, abs=0.02)
    assert linha.local(2, 4).lado == -linha.local(-2, 4).lado
    assert linha.local(0, 13).fim == 3 and linha.local(0, 13).d == 0                # além da empena: passou 3, no eixo


def test_ponta_redonda_e_meia_largura_por_lado():
    linha = Espinha([(0, 0), (0, 10)], lambda t: (2, 4), pontas=("reta", "redonda"))
    cols = linha.colunas(0)
    assert (0, 12) in cols and (0, -1) not in cols                                  # só a ponta redonda passa do fim da linha
    larg = {x for x, z in cols if z == 5}
    assert len(larg) == 7 and {abs(min(larg)), max(larg)} == {2, 4}


def test_curva_passa_pelos_pontos():
    pts = [(-8, 8), (-8, 4), (-5.5, 0), (0, -2), (8, 2)]
    linha = Espinha(pts, 3)
    for x, z in pts:
        assert min(math.dist((x, z), q) for q in linha.P) < 0.15


@pytest.mark.parametrize("nome", PERFIS)
def test_perfis_vao_do_beiral_a_cumeeira_sem_descer(nome):
    f = PERFIS[nome]
    ys = [f(i / 40) for i in range(41)]
    assert ys[0] == pytest.approx(0) and ys[-1] == pytest.approx(1) and all(b >= a - 1e-9 for a, b in zip(ys, ys[1:]))


@pytest.mark.parametrize("perfil", PERFIS)
def test_firmar_nao_deixa_telha_solta(perfil):
    linha = Espinha([(-7, 6), (-6, 0), (0, -4), (7, -2)], lambda t: (3, 3 + 2 * t), pontas=("reta", "redonda"))
    o, tel = coberta(linha, perfil=perfil, crista=13, aba=2, aba_fim=lambda u: 1 + 2 * u)
    assert presas(o, tel) == set(tel.peca)


def test_proa_e_quilha_trocam_so_a_sua_faixa():
    linha = Espinha([(0, 0), (0, 12)], 4)
    cob = Cobertura("t", linha, 4, 9, aba_fim=2, telha="oak")
    cob.faixas = [quilha("spruce", 0.5), proa(cob, "birch")]
    assert cob.telha_em(0, 6) == "spruce" and cob.telha_em(3, 6) == "oak" and cob.telha_em(3, 14) == "birch" and cob.telha_em(3, 1) == "oak"
    assert cob.altura(0, 6) == round(2 * cob.altura_lisa(0, 6)) + 1


def test_fatias_finas_que_andam_nao_se_soltam():
    agulha = Fatias(lambda y: (0.09 * y ** 2, 0.05 * y ** 2), lambda y: max(0.1, 2 - 0.3 * y), 0, 12)
    cels = set(agulha.celulas())
    fila, visto = [(0, 0, 0)], {(0, 0, 0)}
    while fila:
        x, y, z = fila.pop()
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            q = (x + d[0], y + d[1], z + d[2])
            if q in cels and q not in visto:
                visto.add(q)
                fila.append(q)
    assert visto == cels and max(y for _, y, _ in cels) == 11


def test_fatias_oco_deixa_casca_fechada():
    o = Obra("teste")
    Fatias((0, 0), lambda y: 5.0, 0, 8).erguer(o, "brick", oco=1.5)
    assert not o.cheio(0, 4, 0) and all(any(o.cheio(x, 4, 0) for x in xs) for xs in (range(-5, -2), range(3, 6)))


def test_planta_parede_fecha_pelas_quinas():
    p = Planta(Espinha([(0, 0)], 5).colunas(0))
    assert p.parede | p.dentro == p.colunas
    for x, z in p.dentro:                                                          # de dentro não se sai, nem na diagonal
        assert all((x + i, z + j) in p.colunas for i in (-1, 0, 1) for j in (-1, 0, 1))
    assert {t.lado for t in p.trechos(3)} == set(DIRS)


def telhado(linha, **k):
    return {p: s for p, s in coberta(linha, **k)[0].b.items()}


def test_forma_separa_caixa_de_curva():
    caixa = forma(telhado(Espinha([(0, 0), (0, 16)], 5), crista=10))
    cone = forma(telhado(Espinha([(0, 0)], 8, pontas=("redonda", "redonda")), crista=14))
    assert caixa["cardeal"] > 0.95 and caixa["reta"] > 0.6
    assert cone["cardeal"] < 0.45 and cone["reta"] < caixa["reta"]


def test_lugar_so_de_caixas_avisa():
    def casa(i, cardeal):
        b = {(x, y, z): "minecraft:stone" for x in range(6 + i) for z in range(8) for y in range(3)}
        return forma_de(f"c{i}", b, lugar="lugar:vila", pos=(40 * i, 0), rot=90 * (i % 4), traco=dict(area=100, cardeal=cardeal, reta=0.5))
    avisa = lambda cs: any("sai da caixa" in a for a in conferir([casa(i, c) for i, c in enumerate(cs)]).avisos)
    assert avisa([0.8, 0.7, 0.9, 0.62]) and not avisa([0.8, 0.7, 0.9, 0.4]) and not avisa([0.8, 0.9])


@pytest.mark.parametrize("nome", ["botica_da_curva", "casa_do_calafate", "olaria_do_gargalo"])
def test_os_tres_estudos(nome):
    o, _ = construir(ENSAIO / f"{nome}.py")
    assert [a.chave for a in inspecionar(o, Recursos()).avisos] == []
    f = forma(o.b)
    assert f["cardeal"] <= 0.55 and f["reta"] <= 0.35                              # nenhuma é caixa
