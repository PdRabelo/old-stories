"""Teste de fumaça dos pincéis de relevo (MESA_RELEVO.md, R0): cada pincel, num recorte pequeno, passa por todos
os que o consomem — o relevo na grade fina e na grossa, o `checar`, o rótulo do mapa e do olho de região, a caixa
da prévia, a pele e a vista oblíqua, e o vão (câmaras). Roda em segundos.

Pincel novo sem exemplo aqui não passa (`test_todo_pincel_tem_exemplo`): foi exatamente um consumidor que não
conhecia o pincel novo (o rótulo da câmara) que fez a prova de conceito perder dois `construir` de ~4 min.
"""

from types import SimpleNamespace

import numpy as np
import pytest

from mesa.terreno import previa
from mesa.terreno.campo import Grade
from mesa.terreno.relevo import FUNCOES, Contexto, checar, ponto_do_rotulo, relevo, relevo_recorte
from mesa.terreno.vaos import camaras

from mesa.terreno.galeria import BASE, EXEMPLOS  # noqa: E402  (os exemplos são os da galeria dos pincéis)
CTX = Contexto(vitrine="fumaca", nivel_do_mar=63, tamanho=(256, 256))


def _itens(nome):
    it = dict(EXEMPLOS[nome], id=f"ex_{nome}")
    return [BASE] if nome == "base" else [BASE, it]


def test_todo_pincel_tem_exemplo():
    assert set(FUNCOES) == set(EXEMPLOS), "pincel novo? ponha um exemplo em mesa/terreno/galeria.py"


@pytest.mark.parametrize("nome", sorted(EXEMPLOS))
def test_pincel_passa_por_todos(nome):
    itens = _itens(nome)
    assert checar(itens) == [], checar(itens)
    # relevo: grade fina (o recorte) e grossa (o raster de 16 blocos do mundo), sem NaN e no mundo do jogo
    fina = relevo(Grade.blocos(0, 0, 256, 256), [dict(i) for i in itens], CTX)
    grossa = relevo(Grade.pixels(-512, -512, 16, 80, 80), [dict(i) for i in itens], CTX)
    for h in (fina, grossa):
        assert np.isfinite(h).all() and h.min() > -60 and h.max() < 318
    # o recorte da prévia bate com a vitrine: o mesmo pincel num pedaço (com a folga) dá o mesmo chão
    pedaco = relevo_recorte(64, 64, 96, 96, itens, CTX)
    assert np.allclose(pedaco, fina[64:160, 64:160], atol=1e-6)
    # o rótulo (mapa e olho de região) não quebra com nenhum pincel
    for it in itens:
        c = ponto_do_rotulo(it)
        assert c is None or all(np.isfinite(c))
    # vão, caixa da prévia, pele e vista oblíqua
    v = SimpleNamespace(id="fumaca", terreno=itens, vegetacao={}, pasta=None,
                        config={"origem_mundo": {"x": -1024, "z": -1024}})
    cams = camaras(v)
    assert (len(cams) > 0) == (nome in ("camara", "salao"))
    if nome not in ("base", "erosao"):              # estes valem para a vitrine inteira: não têm caixa
        x0, z0, w, d = previa.caixa_de(v, f"ex_{nome}")
        assert w > 0 and d > 0
    X, Z = Grade.blocos(0, 0, 256, 256).malha()
    incl = np.zeros_like(fina)
    cor = previa.pele(v, fina, X, Z, incl)
    img = previa.obliqua(fina[96:160, 96:160], cor[96:160, 96:160], cams, 96, 96, de="leste", k=0.3, escala=1)
    assert img.width == 64 and img.height > 0


def test_camara_escava_na_previa():
    """A câmara aparece como vão na vista oblíqua: com ela, a imagem muda."""
    itens = [BASE, dict(EXEMPLOS["planalto"], id="p"), dict(EXEMPLOS["camara"], id="c", centro=[128, 190], piso=76)]
    v = SimpleNamespace(id="fumaca", terreno=itens, vegetacao={}, pasta=None,
                        config={"origem_mundo": {"x": 0, "z": 0}})
    h = relevo(Grade.blocos(0, 0, 256, 256), itens, CTX)
    cor = np.full(h.shape + (3,), 100.0)
    com = np.asarray(previa.obliqua(h, cor, camaras(v), 0, 0, k=0.2, escala=1))
    sem = np.asarray(previa.obliqua(h, cor, [], 0, 0, k=0.2, escala=1))
    assert (com != sem).any()


def _cena():
    """Vários pincéis espalhados numa grade de 640 (o que olha em volta perto do que muda)."""
    d = lambda nome, dx, dz, **k: dict(EXEMPLOS[nome], id=f"{nome}_{dx}_{dz}", **k)
    mover = lambda it, dx, dz: {**it, **({"pontos": [[x + dx, z + dz] for x, z in it["pontos"]]} if "pontos" in it else {}),
                                **({"dentro": [[x + dx, z + dz] for x, z in it["dentro"]]} if "dentro" in it else {})}
    return [BASE,
            mover(d("serra", 0, 0), 0, 0),
            mover(d("vulcao", 300, 300), 300, 300),
            mover(d("colina", 380, 40), 380, 40),
            mover(d("agulhas", 100, 400), 100, 400),
            mover({**d("nivelar", 300, 0), "altura": None}, 300, 0),
            mover(d("suavizar", 420, 420), 420, 420),
            mover(d("estrada", 0, 300), 0, 300)]


@pytest.mark.parametrize("mudanca", ["nada", "altura_da_colina", "vulcao_anda", "tira_agulhas", "nivelar_novo_na_estrada",
                                     "ordem"])
def test_incremental_igual_ao_inteiro(tmp_path, mudanca):
    from mesa.terreno.incremental import relevo_fino
    g = Grade.blocos(0, 0, 640, 640)
    itens = _cena()
    relevo_fino(g, [dict(i) for i in itens], CTX, "cena", pasta=tmp_path)
    novos = [dict(i) for i in itens]
    if mudanca == "altura_da_colina":
        novos[3]["altura"] = 35
    elif mudanca == "vulcao_anda":
        novos[2]["pontos"] = [[440, 450]]
    elif mudanca == "tira_agulhas":
        del novos[4]
    elif mudanca == "nivelar_novo_na_estrada":
        novos.insert(7, {"id": "n2", "pincel": "nivelar", "pontos": [[90, 410], [140, 410], [140, 450], [90, 450]]})
    elif mudanca == "ordem":
        novos[3], novos[4] = novos[4], novos[3]
    rel = []
    h_inc = relevo_fino(g, [dict(i) for i in novos], CTX, "cena", relatorio=rel, pasta=tmp_path)
    h_tudo = relevo(g, [dict(i) for i in novos], CTX)
    assert np.allclose(h_inc, h_tudo, atol=1e-6), (mudanca, rel, float(np.abs(h_inc - h_tudo).max()))
    esperado = {"nada": "nada mudou", "ordem": "inteiro"}.get(mudanca, "janela")
    assert rel[0].startswith(esperado), rel
