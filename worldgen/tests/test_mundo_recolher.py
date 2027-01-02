"""A trava, a cópia, o Recolher e a moldura (docs/MUNDO_METODO.md, seções 3 e 4), sem abrir o jogo."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from mesa import manual, mundo, recolher
from osw import regen
from osw.biomes import Biome, Biomes
from osw.build.template import State
from osw.core import nbt
from osw.core.anvil import Chunk
from osw.core.items import Patch, Piece, WorldItems
from osw.core.world import NoiseParams, Rasters, WorldConfig
from osw.export import package
from osw.pipeline import World

AR, PEDRA, GRAMA = State("minecraft:air"), State("minecraft:stone"), State("minecraft:grass_block")


def _save(tmp_path, regioes=("r.0.0", "r.1.0")):
    s = tmp_path / "saves" / "x"
    (s / "region").mkdir(parents=True)
    (s / "oldstories" / "worldgen").mkdir(parents=True)
    for r in regioes:
        (s / "region" / f"{r}.mca").write_bytes(r.encode())
    (s / "oldstories" / "worldgen" / "dirty.json").write_text(json.dumps(list(regioes)))
    return s


def _anotar(s, *linhas):
    d = regen.diario(s)
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text("\n".join(linhas) + "\n")


def test_trava_e_copia(tmp_path):
    s = _save(tmp_path)
    _anotar(s, "b 600 70 3", "b 600 70", "lixo")          # r.1.0; linha cortada não derruba
    with pytest.raises(regen.EdicaoNaoRecolhida) as e:
        regen.regen(s)
    assert set(e.value.regioes) == {"r.1.0"}
    assert len(list((s / "region").iterdir())) == 2, "a trava não pode apagar nada, nem a região sem edição"
    apagados = regen.regen(s, descartar=True)
    assert len(apagados) == 2 and not list((s / "region").iterdir())
    copias = list(regen.pasta_das_copias(s).rglob("*.mca"))
    assert sorted(c.read_bytes() for c in copias) == [b"r.0.0", b"r.1.0"]
    assert not regen.diario(s).exists()


def test_descartar_repoe_tambem_onde_o_pacote_nao_mudou(tmp_path):
    """Quem caminhou e mexeu numa região que o pacote não tocou: descartar a edição só vale se a região dela também sai."""
    s = _save(tmp_path)
    (s / "oldstories" / "worldgen" / "dirty.json").write_text('["r.0.0"]')
    _anotar(s, "b 600 70 3")                               # r.1.0, fora da lista do que mudou
    assert sorted(f.stem for f in regen.regen(s, descartar=True)) == ["r.0.0", "r.1.0"]


def test_trava_so_olha_as_regioes_que_vao_sair(tmp_path):
    s = _save(tmp_path)
    (s / "oldstories" / "worldgen" / "dirty.json").write_text('["r.0.0"]')
    _anotar(s, "a 40 2")                                   # chunk 40 = r.1.0
    assert [f.stem for f in regen.regen(s)] == ["r.0.0"]
    assert (s / "region" / "r.1.0.mca").exists() and regen.diario(s).exists()


def test_export_recusa_antes_de_escrever(tmp_path):
    w = _mundo(-8192, 16384)
    s = tmp_path / "x"

    def nao(_):
        raise regen.EdicaoNaoRecolhida({"r.0.0": 1})
    with pytest.raises(regen.EdicaoNaoRecolhida):
        package.write(w, s, check=nao)
    assert not s.exists()


# ---------------------------------------------------------------- a moldura

BIOMAS = ["oldstories:campina", "oldstories:mar"]


def _mundo(mn, tam, biomas=BIOMAS, morro=6000):
    """Um continente de 6144 no meio do mar, com um patch e uma peça, na moldura pedida."""
    cfg = WorldConfig(id=f"m{tam}", seed=5, data_version=3955, min_x=mn, min_z=mn, size_x=tam, size_z=tam,
                      sea_level=63, ocean_floor=38, min_y=-64, height=384, detail=NoiseParams(1, 64.0, 0),
                      warp=NoiseParams(9, 64.0, 3), warp_amp=10.0)
    n = tam // 16
    x = mn + np.arange(n) * 16
    X, Z = np.meshgrid(x, x)
    terra = (np.abs(X) < 3072) & (np.abs(Z) < 3072)
    h = np.where(terra, 80 + 20 * np.sin(X / 300) * np.cos(Z / 210), 39.0)
    b = np.where(terra, biomas.index("oldstories:campina"), biomas.index("oldstories:mar")).astype(np.uint8)
    it = WorldItems()
    it.patches.append(Patch(id="p", x0=0, z0=0, heights=np.full((512, 512), 91.0), alpha=np.full((512, 512), 255, np.uint8)))
    it.pieces.append(Piece(id="k", template="k", pos=(10, 90, 10), size=(1, 1, 1)))
    specs = [Biome(index=i, id=bid, spec={"surface": {}}) for i, bid in enumerate(biomas)]
    w = World(cfg=cfg, biomes=Biomes(specs, {"default": biomas[0], "rules": []}),
              rasters=Rasters(height_q=cfg.encode_h(h), biome=b), items=it)
    w.templates["k"] = b"k"
    return w


def _hashes(w):
    f = package.files(w)
    return json.loads(f["manifest.json"])["regions"], f


def test_crescer_a_moldura_nao_muda_o_que_existe():
    pequeno, grande = _mundo(-8192, 16384), _mundo(-16384, 32768)
    a, _ = _hashes(pequeno)
    b, fb = _hashes(grande)
    assert {k for k in a if a[k] != b[k]} == set(), "crescer não pode mandar regenerar nada"
    r = np.random.default_rng(3)
    x, z = r.integers(-8000, 8000, (2, 4000))
    assert np.array_equal(pequeno.height(x, z), grande.height(x, z))
    assert np.array_equal(pequeno.biome(x, z), grande.biome(x, z))
    # os quadros que são só mar ficam fora do disco
    assert sum(k.startswith("raster/height/") for k in fb) == 4


def test_bioma_novo_so_regenera_onde_aparece():
    a, _ = _hashes(_mundo(-8192, 16384))
    b, _ = _hashes(_mundo(-8192, 16384, ["oldstories:deserto", *BIOMAS]))          # até no começo da lista
    assert a == b


def test_save_com_manifesto_antigo_nao_regenera_tudo(tmp_path):
    w = _mundo(-8192, 16384)
    package.write(w, tmp_path)
    pkg = tmp_path / "oldstories" / "worldgen"
    m = json.loads((pkg / "manifest.json").read_text())
    m.pop("hash_version")
    m["regions"] = package.region_hashes_v1(w, package.files(w))
    m["regions"]["r.2.2"] = "velho"
    (pkg / "manifest.json").write_text(json.dumps(m))
    (pkg / "dirty.json").write_text("[]")
    assert package.write(w, tmp_path) == ["r.2.2"]


# ---------------------------------------------------------------- a diferença e as unidades

def _chunk(mudar=(), be=None):
    c = Chunk(0, 0, 0, np.zeros((16, 16, 16), np.int32), [AR, PEDRA, GRAMA], be or {}, "full")
    c.blocos[:4] = 1
    c.blocos[4] = 2
    for (x, y, z), s in dict(mudar).items():
        if s not in c.paleta:
            c.paleta.append(s)
        c.blocos[y, z, x] = c.paleta.index(s)
    return c


def test_diferenca_separa_edicao_de_ruido():
    agua, terra, tabua = State.of("minecraft:water", level=0), State("minecraft:dirt"), State("minecraft:oak_planks")
    bau = State.of("minecraft:chest", facing="south")
    d = _chunk({(1, 4, 1): terra, (2, 5, 2): agua, (3, 5, 3): tabua, (4, 4, 4): AR, (5, 5, 5): bau},
               {(5, 5, 5): {"id": "minecraft:chest", "x": nbt.Int(5), "Items": nbt.List(nbt.COMPOUND, [])}})
    blocos, dados = recolher.diferenca(_chunk(), d, set())
    assert set(blocos) == {(3, 5, 3), (4, 4, 4), (5, 5, 5)}      # grama que morreu e água que correu ficam de fora
    assert list(dados) == [(5, 5, 5)] and "x" not in dados[(5, 5, 5)]
    blocos, _ = recolher.diferenca(_chunk(), d, {(2, 5, 2)})      # a não ser que alguém tenha posto a água
    assert blocos[(2, 5, 2)] == agua


def _t(vitrine, h):
    return SimpleNamespace(vitrine=vitrine, origem=(0, 0), tamanho=(h.shape[1], h.shape[0]), h=h)


def test_unidade_ida_e_volta_e_chao(tmp_path):
    v = SimpleNamespace(id="v", pasta=tmp_path)
    moldura = {"id": "minecraft:item_frame", "Pos": nbt.List(nbt.DOUBLE, [nbt.Double(3.5), nbt.Double(6.5), nbt.Double(3.03)]),
               "TileX": nbt.Int(3), "TileY": nbt.Int(6), "TileZ": nbt.Int(3)}
    u = manual.Unidade("casa", blocos={(3, 5, 3): PEDRA, (-1, 4, 7): AR}, dados={(3, 5, 3): {"id": "x"}},
                       entidades=[moldura], chao={(3, 3): 4, (-1, 7): manual.SEM_CHAO})
    manual.gravar(u, tmp_path, 3955)
    l = manual.unidades(tmp_path)[0]
    assert (l.blocos, l.dados, l.entidades, l.chao) == (u.blocos, u.dados, u.entidades, u.chao)
    ps, _ = manual.pecas(_t(v, np.full((16, 16), 5.0)), 3955)
    assert ps[0].manual and ps[0].pos == (-1, 4, 3) and ps[0].to_json()["manual"] is True

    alto = np.full((16, 16), 9.0)
    with pytest.raises(manual.ChaoMudou):
        manual.pecas(_t(v, alto), 3955)
    y = tmp_path / "manual" / "casa.yaml"
    y.write_text(y.read_text().replace("chao: avisar", "chao: acompanhar"))
    ps, ts = manual.pecas(_t(v, alto), 3955)
    assert ps[0].pos == (-1, 8, 3)
    e = nbt.decode(ts["mesa/v/manual/casa"])["entities"].items[0]
    assert e["nbt"]["TileY"].value == 10 and e["blockPos"].items[1].value == 2


def test_parcelas_juntam_no_mapa_mae():
    mo = mundo.Moldura("m", 1, -8192, -8192, 16384, 16384, 63, 38, -64, 384, oficial=False)
    from mesa.terreno.pacote import juntar
    from mesa.terreno.montar import BIOMAS as BM
    ps = [mundo.Parcela(n, x, 0, np.full((32, 32), a), np.zeros((32, 32), np.uint8), list(BM), WorldItems())
          for n, x, a in (("a", 0, 90.0), ("b", 512, 70.0))]
    ps[0].itens.pieces += [Piece("m", "m", (0, 0, 0), (1, 1, 1), manual=True)]
    ps[1].itens.pieces += [Piece("k", "k", (0, 0, 0), (1, 1, 1))]
    w = juntar(mo, ps)
    assert [p.id for p in w.items.pieces] == ["k", "m"], "a camada manual vem depois da ferramenta de todas as regiões"
    assert w.height(np.array([256, 768]), np.array([256, 256])).tolist() == [90.0, 70.0]
    assert w.biomes.list[int(w.biome(np.array([5000]), np.array([5000]))[0])].id == "oldstories:mar"
    e = {(r, l): d for r, l, d in mundo.emendas(w.rasters.height_f(w.cfg), ps, mo)}
    assert e[("a", "leste")] == 20.0


@pytest.mark.parametrize("resposta, ok", [("gerados 40", True), ("Generated: 40\n", True), ("Generated: 12", False), ("Chunk inválido: 12,40", False),
                                          ("Este mundo não tem pacote de mundo.", False), ("", False)])
def test_resposta_do_gerador_vale_em_qualquer_idioma(resposta, ok):
    assert recolher.gerou(resposta, 40) is ok


def test_arredores_descem_da_borda_ate_o_mar():
    from mesa.terreno.montar import BIOMAS as BM
    mo = mundo.Moldura("m", 1, -8192, -8192, 16384, 16384, 63, 38, -64, 384)
    h, b = mundo.continente(mo, BM)
    i0, j0 = mo.pixel(0, 0)
    reg = np.tile(np.linspace(39.0, 180.0, 64), (64, 1))         # oeste no fundo do mar, leste a 180
    mundo.colar(h, reg, i0, j0)
    mundo.colar(b, np.zeros((64, 64), np.uint8), i0, j0)
    mundo.arredores(h, b, [(i0, j0, 64, 64)], mo, BM)
    assert np.array_equal(h[i0:i0 + 64, j0:j0 + 64], reg), "a região não muda"
    leste = h[i0 + 32, j0 + 63:]
    assert abs(leste[1] - 180) < 6 and np.abs(np.diff(leste)).max() < 16, "sem paredão na borda"
    assert (h[:, j0 + 64 + 81:] == 39).all(), "longe continua mar"
    assert b[i0 + 32, j0 + 66] == 0 and b[i0 + 32, j0 + 64 + 81] == BM.index("oldstories:mar")
    p = mundo.Parcela("m", 0, 0, reg, None, list(BM), None)
    assert max(d for *_, d in mundo.emendas(h, [p], mo)) < 24
