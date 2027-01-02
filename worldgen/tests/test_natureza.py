"""O que não foi construído e entra na cena (mesa/obra/natureza.py), e a inspeção repartida em processos (mesa/obra/lugar.py)."""
import pickle
from types import SimpleNamespace

from mesa.obra import agua, encaixe, lugar, natureza as nt
from mesa.obra.kit import Obra, S

FACES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _pedacos(cels):
    falta, n = set(cels), 0
    while falta:
        n += 1
        fila = [falta.pop()]
        while fila:
            x, y, z = fila.pop()
            for i, j, k in FACES:
                q = (x + i, y + j, z + k)
                if q in falta:
                    falta.discard(q)
                    fila.append(q)
    return n


def _chapada(nome="chapada", r=12, chao="grass_block"):
    o = Obra(nome)
    for x in range(-r, r + 1):
        for z in range(-r, r + 1):
            o.chao[x, z] = 0
            o.terreno[x, 0, z] = S(chao)
    return o


def test_galho_fino_na_diagonal_e_uma_peca_so():
    o = Obra("galho")
    cel = nt.tronco(o, [(0, 0, 0), (6, 5, 4), (9, 11, -2)], [0.3, 0.3, 0.2])
    assert _pedacos(cel) == 1


def test_tronco_serrado_mostra_os_aneis_so_na_ponta():
    o = Obra("tronco")
    nt.tronco(o, [(0, 3, 0), (10, 3, 0)], [1.4, 1.4], serrado=(True, False))
    cortado = {x for (x, _, _), s in o.b.items() if s.name == "minecraft:stripped_oak_log"}
    assert cortado and max(cortado) <= 1


def test_ligar_emenda_a_quina_e_deixa_quieto_o_que_ja_encosta():
    o = Obra("ligar")
    cels = [(0, 0, 0), (1, 1, 0), (2, 2, 1)]
    for c in cels:
        o.por(*c, S("oak_planks"))
    novas = nt.ligar(o, cels, lambda *_: S("oak_planks"))
    assert novas and _pedacos(set(cels) | novas) == 1
    assert not nt.ligar(o, set(cels) | novas, lambda *_: S("oak_planks"))


def test_ligar_prende_no_que_ja_estava_firme():
    o = Obra("ninho")
    o.por(0, 5, 0, S("oak_log"))
    o.por(2, 6, 0, S("hay_block"))
    novas = nt.ligar(o, [(2, 6, 0)], lambda *_: S("hay_block"), firmes=[(0, 5, 0)])
    assert _pedacos({(0, 5, 0), (2, 6, 0)} | novas) == 1


def test_flor_so_nasce_em_terra():
    terra, rocha = _chapada("terra"), _chapada("rocha", chao="stone")
    assert nt.planta(terra, 1, 1, S("poppy")) and terra.b[1, 1, 1].name == "minecraft:poppy"
    assert not nt.planta(rocha, 1, 1, S("poppy")) and not rocha.b
    terra.por(2, 1, 2, S("oak_planks"))
    assert not nt.planta(terra, 2, 2, S("poppy")), "o lugar já tem dono"


def test_poco_de_cima_cai_no_de_baixo_sem_vazar():
    o = _chapada("pocos", chao="dirt")
    for x in range(-12, 1):
        for z in range(-12, 13):
            o.chao[x, z] = 3
            for y in range(4):
                o.terreno[x, y, z] = S("dirt")
    nt.pocos(o, [(3, [(x, z) for x in (-2, -1, 0) for z in (-1, 0, 1)]), (0, [(x, z) for x in (1, 2, 3) for z in (-1, 0, 1)])], lambda *_: S("stone"))
    agua.assentar(o)
    molhadas = {p for p, s in o.b.items() if s.name == "minecraft:water"}
    assert {(1, 2, 0), (1, 1, 0)} <= molhadas, "a queda entre os dois"
    assert all(-3 <= x <= 4 and -2 <= z <= 2 for x, _, z in molhadas)


def test_agua_nao_cai_para_fora_do_que_se_conhece():
    """Embaixo do chão conhecido e fora do recorte há mundo: a queda na beira do recorte não desce milhares de blocos."""
    terreno = {(x, 0, z): S("stone") for x in range(5) for z in range(5)}
    molhado = agua.correr({(4, 1, 2): S("water", level=0)}, terreno)
    assert molhado and min(y for _, y, _ in molhado) >= 0 and len(molhado) < 60


def test_area_por_funcao_vira_resposta_pronta_para_viajar():
    o = _chapada("viagem", r=3)
    o.por(0, 1, 0, S("oak_planks"))
    o.lugar = SimpleNamespace(pesado=lambda: None)              # não viaja: fica para trás
    o.de_ver.append(((0, 0, 0, 1, 1, 1), "motivo", lambda x, z: x > 0))
    q = pickle.loads(pickle.dumps(lugar._para_viagem(o)))
    onde = q.de_ver[0][2]
    assert onde(2, 0) and not onde(-2, 0)
    assert q.lugar is None and o.lugar is not None and callable(o.de_ver[0][2])


def test_aterro_na_encosta_termina_em_talude_e_nao_em_muro():
    o = Obra("encosta")
    for x in range(-26, 27):
        for z in range(-26, 27):
            o.chao[x, z] = -(max(0, z) // 3) - 1                                               # a encosta cai para o sul
            o.terreno[x, o.chao[x, z], z] = S("grass_block")
    antes = dict(o.chao)
    plano = {(x, z) for x in range(-3, 4) for z in range(-3, 4)}
    feitas = nt.aterro(o, plano, 1, lambda x, y, z: S("packed_mud"), ate=8)
    assert all(o.g(*c) == 1 for c in plano)
    assert all(o.chao[c] >= antes[c] for c in antes)                                          # só sobe
    assert all(abs(o.g(x, z) - o.g(x + i, z + j)) <= 1 for x, z in feitas for i, j in nt.LADOS)
    assert all((x, y, z) in o.b or y <= antes[x, z] for x, z in feitas for y in range(antes[x, z], o.g(x, z) + 1))      # cheio até o chão velho


def test_meio_degrau_so_onde_a_trilha_sobe_e_nao_em_cima_de_objeto():
    o = _chapada()
    for z in range(-12, 13):
        for x in range(3, 13):
            o.chao[x, z] = 1
    o.por(2, 1, 0, S("barrel"))
    assert nt.meio_degrau(o, {(x, z) for x in range(0, 6) for z in range(-1, 2)}) == {(2, -1), (2, 1)}


def test_chao_gasta_do_miolo_para_a_beira_sem_retalho():
    o = Obra("patio")
    encaixe.terreno_de_teste(o, lambda x, z: 0, -12, 12, -12, 12)
    area = [(x, z) for x in range(-7, 8) for z in range(-7, 8)]
    nt.chao(o, area, [("packed_mud", 3), ("coarse_dirt", 3), ("moss_block", 2)], "pisado")
    nome = {c: o.get(c[0], 0, c[1]).name.split(":")[-1] for c in area}
    parte = lambda b: sum(n == b for n in nome.values()) / len(area)
    assert abs(parte("packed_mud") - 3 / 8) < 0.02 and abs(parte("moss_block") - 2 / 8) < 0.02         # a mistura pedida sai na medida
    assert nome[0, 0] == "packed_mud" and sum(nome[c] == "packed_mud" for c in area if max(map(abs, c)) == 7) < 10
    sozinho = sum(all(nome.get((x + i, z + j), n) != n for i, j in nt.LADOS) for (x, z), n in nome.items())
    assert sozinho <= 6                                                                                 # bloco sem vizinho igual é salpico
