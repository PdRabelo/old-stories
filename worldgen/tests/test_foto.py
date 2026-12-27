"""Os pontos de foto da vitrine (mesa/foto.py): leitura e erros. A foto em si abre o jogo e não roda aqui."""

from types import SimpleNamespace

import pytest

from mesa.foto import ErroFoto, ponto, pontos


def test_pontos_da_vitrine_e_dos_distritos(tmp_path):
    (tmp_path / "distritos" / "vau").mkdir(parents=True)
    (tmp_path / "fotos.yaml").write_text("itens:\n  - {id: longe, de: [10, 20], para: [30, 40], hora: noite, visao: 24}\n")
    (tmp_path / "distritos" / "vau" / "fotos.yaml").write_text("itens:\n  - {id: rua, de: [1, 2, 80], para: [3, 4]}\n")
    a, b = pontos(SimpleNamespace(pasta=tmp_path))
    assert (a.id, a.de, a.y, a.visao) == ("longe", (10, 20), None, 24)
    assert (b.id, b.y, b.hora) == ("rua", 80, 6000)
    (tmp_path / "distritos" / "vau" / "fotos.yaml").write_text("itens:\n  - {id: longe, de: [1, 2], para: [3, 4]}\n")
    with pytest.raises(ErroFoto, match="repetido"):
        pontos(SimpleNamespace(pasta=tmp_path))


@pytest.mark.parametrize("ruim", [{"id": "a", "de": [1, 2]}, {"id": "A b", "de": [1, 2], "para": [3, 4]},
                                  {"id": "a", "de": [1], "para": [3, 4]},
                                  {"id": "a", "de": [1, 2], "para": [3, 4], "hora": "almoço"}])
def test_ponto_errado_explica(ruim):
    with pytest.raises(ErroFoto):
        ponto(ruim)
