"""R2 do relevo (MESA_RELEVO.md): pedra no ar (arco, beiral, cogumelo) e o teto áspero das câmaras. Segundos."""

from types import SimpleNamespace

import numpy as np
import pytest

from mesa.terreno import previa, rochas, vista
from mesa.terreno.campo import Grade
from mesa.terreno.galeria import EXEMPLOS, itens_de
from mesa.terreno.relevo import Contexto, relevo

CTX = Contexto(vitrine="r2", nivel_do_mar=63)


def _cena(nome):
    itens = itens_de(nome)
    h = relevo(Grade.blocos(0, 0, 256, 256), [dict(i) for i in itens], CTX)
    return itens, h, rochas.Chao(h)


@pytest.mark.parametrize("nome", [n for n in rochas.PINCEIS_ROCHA if n != "cipo"])   # o cipó não é pedra
def test_forma_assenta_e_veste(nome):
    itens, h, chao = _cena(nome)
    lista = rochas.rochas(itens, chao)
    assert len(lista) == 1 and len(lista[0]) > 500
    r = lista[0]
    hi = chao(r.x, r.z)
    assert (r.y >= hi - rochas.ENTERRA).all(), "a forma não desce mais que `enterra` no chão"
    assert (r.y >= hi).sum() > 0.5 * len(r), "a maior parte da pedra fica no ar"
    nomes = [r.nomes[b] for b in r.bloco]
    assert "minecraft:grass_block" in nomes, "grama no alto"
    assert sum(n.startswith("minecraft:grass") for n in nomes) < 0.4 * len(nomes), "a face é rocha, não grama"
    # sem blocos repetidos
    k = (r.x * 4096 + r.z) * 1024 + r.y + 256
    assert len(np.unique(k)) == len(k)


def test_cipo_pende_da_face():
    """O cipó (ensaio do labirinto, 2026-11-30): trepadeira de verdade presa a uma coluna mais alta do lado ligado,
    no ar, e uma parte das colunas desce até perto do chão (dá para subir)."""
    itens, h, chao = _cena("cipo")
    r = rochas.rochas(itens, chao)[0]
    assert len(r) > 100 and all(n.startswith("minecraft:vine[") for n in r.nomes)
    lados = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}
    perto = set()
    for x, y, z, b in zip(r.x.tolist(), r.y.tolist(), r.z.tolist(), r.bloco.tolist()):
        liga = [k for k in lados if f"{k}=true" in r.nomes[b]]
        assert len(liga) == 1
        dx, dz = lados[liga[0]]
        assert int(chao(np.array([x + dx]), np.array([z + dz]))[0]) > y, "preso numa parede"
        assert y >= int(chao(np.array([x]), np.array([z]))[0]), "no ar"
        if y <= int(chao(np.array([x]), np.array([z]))[0]) + 2:
            perto.add((x, z))
    assert len(perto) >= 5
    k = (r.x * 4096 + r.z) * 1024 + r.y + 256
    assert len(np.unique(k)) == len(k)


def test_arco_tem_vao():
    itens, h, chao = _cena("arco")
    r = rochas.rochas(itens, chao)[0]
    (ax, az), (bx, bz) = EXEMPLOS["arco"]["pontos"]
    mx, mz = (ax + bx) // 2, (az + bz) // 2
    col = (np.abs(r.x - mx) <= 1) & (np.abs(r.z - mz) <= 1)
    chao_meio = int(chao(np.array([mx]), np.array([mz]))[0])
    assert col.any() and r.y[col].min() >= chao_meio + EXEMPLOS["arco"]["vao"] - 6, "o meio do arco é vão"


def test_beiral_sai_para_o_vazio():
    itens, h, chao = _cena("beiral")
    r = rochas.rochas(itens, chao)[0]
    hi = chao(r.x, r.z)
    no_ar = r.y >= hi + 10                         # pedra a 10+ do chão: o lábio sobre o vazio (z > 190)
    assert no_ar.sum() > 300 and r.z[no_ar].mean() > 190


def test_previa_e_vista_mostram_a_pedra():
    itens, h, chao = _cena("arco")
    lista = rochas.rochas(itens, chao)
    X, Z = Grade.blocos(0, 0, 256, 256).malha()
    cor = previa.pele(SimpleNamespace(vegetacao={}), h, X, Z, np.zeros_like(h))
    com = np.asarray(previa.obliqua(h, cor, [], 0, 0, k=0.3, escala=1, rochas=lista))
    sem = np.asarray(previa.obliqua(h, cor, [], 0, 0, k=0.3, escala=1))
    assert com.shape != sem.shape or (com != sem).any()
    hc, cc = previa._rochas_de_cima(h, cor, lista, 0, 0)
    assert hc.max() > h.max() + 20
    olho, alvo = vista.camera_da_rocha(h, lista[0], dict(EXEMPLOS["arco"], id="ex_arco"))
    a = np.asarray(vista.render(h, cor, 0, 0, olho, alvo, largura=96, altura=72, rochas=lista))
    b = np.asarray(vista.render(h, cor, 0, 0, olho, alvo, largura=96, altura=72))
    assert (a != b).any()


def test_pecas_e_pegada():
    itens, h, chao = _cena("cogumelo")
    lista = rochas.rochas(itens, chao)
    pieces, templates = rochas.pecas(lista, (-1024, -1024), "r2", 3955)
    assert len(pieces) == 1 and pieces[0].template in templates and not pieces[0].reserve
    r = lista[0]
    assert pieces[0].pos == (-1024 + int(r.x.min()), int(r.y.min()), -1024 + int(r.z.min()))
    sa, sp = rochas.pegada(lista, h.shape, np.ceil(h - 0.5).astype(np.int64))
    for px, pz in EXEMPLOS["cogumelo"]["pontos"]:
        assert sa[pz, px] and sp[pz, px]
    assert not sa[5, 5]


def test_checar_rocha():
    from mesa.terreno.relevo import checar
    from mesa.terreno.galeria import BASE
    ruins = [{"id": "a", "pincel": "arco", "pontos": [[0, 0]]}, {"id": "b", "pincel": "beiral", "pontos": [[0, 0]]},
             {"id": "c", "pincel": "beiral", "pontos": [[0, 0], [9, 9]], "lado": "cima"}]
    assert len(checar([BASE] + ruins)) == 3
    with pytest.raises(rochas.ErroRocha):
        rochas.forma({"id": "p", "pincel": "cogumelo", "pontos": [[10, 10]], "pele": "nao_existe"},
                     rochas.Chao(np.full((32, 32), 70.0)), {"chao": {"paredes": {}}})


def test_teto_aspero():
    from osw.core.cavemodel import chamber_air
    from mesa.terreno.vaos import camaras, parametros, teto
    cam = {"id": "c", "pincel": "camara", "centro": [64, 64], "piso": 70, "raio": [30, 14, 30]}
    v = SimpleNamespace(id="r2", terreno=[cam], config={"origem_mundo": {"x": 0, "z": 0}})
    assert teto(v) is None and parametros(v) is None
    v.terreno = [dict(cam, aspero=12)]
    cp = parametros(v)
    assert cp is not None and cp.rough.octaves > 0 and cp.to_json()["chamber_rough"]["octaves"] > 0
    c = camaras(v)[0]
    assert c.rough == 12
    xx, yy, zz = np.meshgrid(np.arange(40, 90), np.arange(70, 95), np.arange(40, 90), indexing="ij")
    liso = chamber_air(c, None, xx, yy, zz)
    aspero = chamber_air(c, teto(v), xx, yy, zz)
    assert (liso != aspero).sum() > 200


# ------------------------------------------------------------------ a gaveta refeita (salão, caverna viva, pendurados)

def test_salao_vira_muitas_bolhas_com_boca_alta():
    from mesa.terreno.vaos import _salao
    it = dict(EXEMPLOS["salao"], id="s")
    bs = _salao(it)
    assert len(bs) >= 6
    alturas = [c[1][1] + c[2][1] - it["piso"] for c in bs]
    assert max(alturas) > 1.5 * min(alturas), "bolhas de tamanhos diferentes"
    com_boca = _salao(dict(it, boca=[[80, 205], [170, 205]], boca_altura=34))
    perto = [c for c in com_boca if c[1][2] > 185]
    assert perto and min(c[1][1] + c[2][1] for c in perto) - it["piso"] >= 20, "perto da boca as bolhas ficam altas"


def test_pendurado_e_achado_e_emendado():
    from mesa.terreno.vaos import pendurados
    hi = np.full((20, 20), 100)
    baixo = np.full((20, 20), -1)
    alto = np.full((20, 20), -1)
    baixo[5:15, 5:15], alto[5:15, 5:15] = 71, 90          # vão de 71 a 90 coberto (chão até 99)
    hi[5:15, 5:15] = 100
    # uma ponta solta: rocha de 91 a 95 numa coluna cujos vizinhos de vão têm o chão só até 90
    hi[5:15, 5:15] = 91
    hi[9, 9] = 96
    rot, ped = pendurados(hi, baixo, alto)
    assert len(ped) == 1 and rot[9, 9] > 0
    hi[5:15, 5:15] = 100                                   # teto inteiro preso nas beiras: nada solto
    assert pendurados(hi, baixo, alto)[1] == []


def test_caverna_viva():
    from mesa.terreno.caverna import vida
    from mesa.terreno.vaos import camaras, teto
    itens, h, chao = _cena("salao")
    v = SimpleNamespace(id="r2", terreno=itens, vegetacao={}, config={"origem_mundo": {"x": 0, "z": 0}})
    lista, rel = vida(v, h, camaras(v), teto(v))
    assert rel["colunas_de_vao"] > 500 and rel["blocos"] > 1000
    nomes = {n.split("[")[0] for r in lista for n in r.nomes}
    assert {"minecraft:cave_vines", "minecraft:moss_block"} & nomes
    for r in lista:                                        # nada fora do vão e nada repetido
        k = (r.x * 4096 + r.z) * 1024 + r.y + 256
        assert len(np.unique(k)) == len(k)
    pieces, templates = rochas.pecas(lista, (0, 0), "r2", 3955)
    assert len(pieces) == len(lista) and all("caverna" in p.template for p in pieces)
    assert rochas.estado_de(lista[0].nomes[0]).name.startswith("minecraft:")
    st = rochas.estado_de("minecraft:cave_vines[age=25,berries=true]")
    assert st.get("berries") == "true"


def test_beira_acha_a_face_na_altura():
    from mesa.relevo.beira import beira
    hi = np.full((60, 40), 80)
    hi[:30, :] = 200                         # paredão até z 29; vazio ao sul
    hi[:40, 10:20] = 200                     # uma ponta que avança até z 39 entre x 10 e 19
    hi[30:40, 10:20] = np.arange(30, 40)[:, None] * -8 + 440   # a ponta desce: em y 150 a face está em z ~36
    topo = beira(hi, 0, 0, "sul", None, passo=4)
    assert topo and all(26 <= z <= 33 for x, z in topo[0] if not 10 <= x < 20)
    em_y = beira(hi, 0, 0, "sul", 150, passo=2)
    zs = {x: z for t in em_y for x, z in t}
    assert zs[2] == 29 and 35 <= zs[12] <= 37, zs
    assert beira(hi, 0, 0, "sul", 300) == []


def test_carta_pega_escada_e_contorno_reto():
    from mesa.terreno.carta import avisos, medidas
    z = np.arange(256)[:, None] * np.ones((1, 256))
    x = np.ones((256, 1)) * np.arange(256)[None, :]
    # paredão reto em três degraus iguais (o "ruim" da gaveta): patamares de 30 em 30, beira em linhas retas
    h = 80 + 30 * (z < 170) + 30 * (z < 110) + 30 * (z < 50)
    m = medidas(h.astype(float))
    assert m["escada_cv"] is not None and m["escada_cv"] < 0.25 and m["reto"] > 0.45
    txt = " ".join(avisos(m))
    assert "ESCADA" in txt and "RETO" in txt
    # o mesmo desnível, irregular: degraus de alturas diferentes e beira ondulada
    onda = 18 * np.sin(x / 23.0) + 9 * np.sin(x / 7.0 + 1)
    h2 = 80 + 17 * (z < 170 + onda) + 41 * (z < 112 - onda) + 23 * (z < 48 + onda * 0.7)
    m2 = medidas(h2.astype(float))
    assert m2["reto"] < m["reto"] and (m2["escada_cv"] is None or m2["escada_cv"] >= 0.25)


def test_pedras_soltas_do_arco_ficam_no_chao():
    it = dict(id="arco", pincel="arco", pontos=[[20, 30], [44, 30]], vao=12, grossura=5, largura=5)
    chao = rochas.Chao(np.full((90, 90), 60))
    r = rochas.forma({**it, "soltas": [[70, 60, 2.5]]}, chao)
    so = rochas.forma(it, chao)
    longe = (r.x > 60) & (r.z > 50)
    assert 20 < longe.sum() == len(r) - len(so) and r.y[longe].max() <= 65 and r.y[longe].min() < 60


def test_lanterna_do_arco_pende_do_teto_e_deixa_passar():
    it = dict(id="arco", pincel="arco", pontos=[[20, 30], [44, 30]], vao=12, grossura=5, largura=5, luzes=[[0.5, 2]])
    chao = rochas.Chao(np.full((64, 64), 60))
    r = rochas.forma(it, chao)
    est = rochas.estados(r)
    b = {(int(x), int(y), int(z)): est[k].name for x, y, z, k in zip(r.x, r.y, r.z, r.bloco)}
    (x, y, z), = [p for p, n in b.items() if n == "minecraft:lantern"]
    assert b[x, y + 1, z] == b[x, y + 2, z] == "minecraft:chain" and b[x, y + 3, z] not in ("minecraft:chain", "minecraft:lantern")
    assert y >= 63 and not any((x, h, z) in b for h in range(60, y))
    with pytest.raises(rochas.ErroRocha, match="não cabe"):
        rochas.forma({**it, "luzes": [[0.5, 12]]}, chao)
