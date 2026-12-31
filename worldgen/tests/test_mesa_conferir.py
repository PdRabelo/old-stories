from mesa import conferir


def test_segunda_conferencia_nao_esbarra_na_primeira(tmp_path):
    fotos = tmp_path / "olho" / "conferir"
    outra = tmp_path / "olho" / "base"
    for p in (fotos, outra):
        p.mkdir(parents=True)
        (p / "entrada.png").write_bytes(b"x")
    for nome in ("conferir.json", "base.json", "folha.png"):
        (tmp_path / nome).write_text("{}")
    conferir.limpar(tmp_path)
    assert sorted(p.name for p in tmp_path.rglob("*")) == ["base", "base.json", "entrada.png", "olho"]
    conferir.limpar(tmp_path)
