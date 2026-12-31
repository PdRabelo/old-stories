"""As cenas pequenas (mesa/cenas.py): a biblioteca vale, os lugares saem de um motivo e nada se repete perto."""

from __future__ import annotations

import math
import shutil
from types import SimpleNamespace

import numpy as np
import pytest

from mesa import cenas, distritos
from mesa.__main__ import VITRINES
from mesa.dados import carregar, erros_marcas
from mesa.obra import carregar_modulo, construir
from mesa.terreno.marcas import Plano, plano


def test_biblioteca():
    bib = cenas.biblioteca()
    assert bib
    for cid, c in bib.items():
        plantas = set()
        for vs, arq in c["versoes"].items():
            _, b = construir(arq)
            assert b and cenas.arquivo(vs) == arq and cenas.eh_cena(arq)
            # o tamanho, não a distância à marca: um cais nasce na trilha e vai até a água
            lado = max(max(p[e] for p in b) - min(p[e] for p in b) for e in (0, 2))
            assert lado <= 32, f"{vs}: maior que isto é construção, não cena"
            assert lado <= 16 or getattr(carregar_modulo(arq), "VISTAS", None), f"{vs}: cena grande diz de onde se olha para ela"
            plantas.add(frozenset((x, z) for x, _, z in b))
        assert len(plantas) == len(c["versoes"]), f"{cid}: versões com a mesma planta"


def test_biblioteca_reclama(tmp_path):
    (tmp_path / "poco").mkdir()
    (tmp_path / "poco" / "cena.yaml").write_text("id: poco\nhistoria: x\nmotivos: [lua]\n")
    with pytest.raises(cenas.ErroCena, match="motivo 'lua'.*de 2 a 4"):
        cenas.biblioteca(tmp_path)


@pytest.fixture
def vitrine(tmp_path):
    dst = tmp_path / "ensaio"
    shutil.copytree(VITRINES / "ensaio", dst, ignore=shutil.ignore_patterns("__pycache__"))
    return carregar(dst)


def _chao(n=2048):
    """Uma planície com uma estrada, um rio e um degrau."""
    h = np.full((n, n), 80.0)
    h[:, 1500:] = 100
    nivel = np.full((n, n), np.nan)
    nivel[:, 600:610] = 78
    rio = SimpleNamespace(centro=np.column_stack([np.full(n, 605.0), np.arange(n)]), tipo=["fundo"] * n, largura=np.full(n, 10.0),
                          meia_e=np.full(n, 5.0), meia_d=np.full(n, 5.0))
    pl = Plano(estradas=[{"id": "e1", "classe": "estrada", "pontos": [[700, 200], [1900, 260]], "largura": 5},
                         {"id": "e2", "classe": "trilha", "pontos": [[1100, 100], [1100, 1900]], "largura": 3}])
    return pl, h, SimpleNamespace(nivel=nivel, rios=[rio])


def test_sugerir(vitrine):
    pl, h, ag = _chao()
    novas = cenas.sugerir(vitrine, 12, montado=(pl, h, ag))
    assert len(novas) >= 8 and novas == cenas.sugerir(vitrine, 12, montado=(pl, h, ag))      # mesma vitrine, mesmos lugares
    # todas as que servem em qualquer lugar; as de um distrito só (a várzea não existe no ensaio), nenhuma
    assert {n["alvo"].rsplit("_", 1)[0] for n in novas} == {f"cena:{c}" for c, d in cenas.biblioteca().items() if not d.get("distritos")}
    for i, a in enumerate(novas):
        x, z = a["pontos"][0]
        assert not np.isfinite(ag.nivel[z, x]) and abs(x - 1500) > 2
        for b in novas[i + 1:]:
            d = math.dist(a["pontos"][0], b["pontos"][0])
            assert d >= cenas.QUALQUER
            if a["alvo"] == b["alvo"]:
                assert d >= cenas.MESMA_VERSAO
    # grava como proposta, sem sair da lista; sugerir de novo troca as não aceitas
    antes = len(vitrine.marcas)
    cenas.propor(vitrine, novas)
    cenas.propor(carregar(vitrine.pasta), novas[:3])
    ms = distritos.ler_marcas(vitrine.pasta)
    assert len(ms) == antes + 3 and carregar(vitrine.pasta).erros == []


def test_cena_olha_para_o_caminho():
    from mesa.obra.lugar import girar
    for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        assert girar(0, 1, cenas._rot(d)) == d


def test_cena_aceita_vira_obra_e_repetida_avisa(vitrine):
    m = {"id": "u9001", "tipo": "posicao", "alvo": "cena:cova_rasa_a", "autor": "usuario", "estado": "aceita", "pontos": [[900, 900]]}
    vitrine.marcas = [m, {**m, "id": "u9002", "pontos": [[900, 1100]]}]
    assert erros_marcas(vitrine, vitrine.marcas) == []
    pl = plano(vitrine)
    assert [o.id for o in pl.obras if o.marca.startswith("u900")] == ["cova_rasa_a"] * 2
    assert len(cenas.repetidas(vitrine.marcas)) == 1
    assert any("não existe em worldgen/cenas" in e for e in erros_marcas(vitrine, [{**m, "alvo": "cena:nada_a"}]))
