"""Obra na água: o que molha, o que fica seco, a vala no barranco, o casco e as contas da travessia."""
import re

import numpy as np
import pytest

from mesa import pontos
from mesa.obra import encaixe, telhado
from mesa.obra.casco import Casco, madeira
from mesa.obra.inspetor import Formas
from mesa.obra.kit import Obra
from mesa.olho.recursos import Recursos
from osw.build import shapes
from osw.build.template import State

S = State.of
AR, TABUA = S("minecraft:air"), S("minecraft:spruce_planks")


def degrau(**p):
    return S("minecraft:spruce_stairs", **{**dict(facing="west", half="bottom", shape="straight", waterlogged=False), **p})


@pytest.mark.parametrize("peca", [degrau(waterlogged=True), S("minecraft:oak_fence", waterlogged=True), S("minecraft:cobblestone_wall", waterlogged=True),
                                  S("minecraft:iron_bars", waterlogged=True)])
def test_resolver_a_forma_nao_seca_a_peca(peca):
    b = {(0, 0, 0): peca, (1, 0, 0): peca.with_(waterlogged=False)}
    shapes.solve(b)
    assert b[0, 0, 0].get("waterlogged") == "true" and b[1, 0, 0].get("waterlogged") == "false"


def test_molhar_enche_o_que_esta_na_agua_e_nao_afunda_o_barco():
    mar = lambda p: p[1] <= 0
    b = {(0, 0, 0): degrau(), (5, 1, 0): degrau(),                       # um degrau dentro d'água e um fora
         (10, 0, 0): degrau(), (11, 0, 0): AR, (12, 0, 0): TABUA,        # a borda do casco: do outro lado é o porão, seco
         (20, 0, 0): S("minecraft:candle", candles=1, lit=True, waterlogged=False)}
    assert encaixe.molhar(b, mar) == 1
    estaca = {(0, y, 0): S("oldstories:rounded_log_pillar", part="middle") for y in range(-3, 2)}
    assert encaixe.molhar(estaca, mar) == 4 and estaca[0, 1, 0].get("waterlogged") is None
    assert [b[k].get("waterlogged") for k in ((0, 0, 0), (5, 1, 0), (10, 0, 0), (20, 0, 0))] == ["true", "false", "false", "false"]


def test_molhar_nao_deixa_grama_no_fundo_do_rio():
    b = {(x, -2, 0): S("minecraft:grass_block", snowy=False) for x in range(30)} | {(50, 0, 0): S("minecraft:grass_block", snowy=False), (1, -1, 0): S("minecraft:kelp", age=25),
                                                                                       (2, -1, 0): AR, (3, -1, 0): TABUA}
    encaixe.molhar(b, lambda p: p[1] <= 0)
    seca = {k for k, s in b.items() if s.name == "minecraft:grass_block"}
    assert seca == {(50, 0, 0), (2, -2, 0), (3, -2, 0)}                     # a que tem ar por cima, a do porão e a do pé da tábua ficam
    assert len({s.name for (x, y, z), s in b.items() if y == -2 and (x, y, z) not in seca}) == 3


def test_rejunte_fecha_a_vala_ate_o_mais_baixo_dos_dois():
    o = Obra("vala")
    encaixe.terreno_de_teste(o, lambda x, z: 4 if x <= -2 else 0, -8, 8, -6, 6)      # barranco até x=-2, parede em x=1, vala em -1..0
    for z in range(-3, 4):
        for y in range(1, 4):
            o.por(1, y, z, S("minecraft:stone_bricks") if z or y == 1 else AR)                # no meio, uma porta com soleira de 1
    encaixe.rejunte(o)
    assert o.g(0, -2) == o.g(-1, -2) == 3 and o.get(0, 3, -2).name == "minecraft:grass_block" and o.get(0, 2, -2).name == "minecraft:dirt"
    assert o.g(-1, 0) <= 3 and o.g(0, 0) == 1                                       # a porta não é soterrada
    assert o.g(4, 0) == 0


def test_degrau_que_a_obra_abre_nao_mostra_terra_onde_ha_musgo():
    o = Obra("corte")
    encaixe.terreno_de_teste(o, lambda x, z: 2 if x <= 0 else 0, -6, 6, -6, 6)
    for z in range(-3, 4):
        o.por(2, 0, z, S("minecraft:stone_bricks"))
        o.por(1, 1, z, S("minecraft:spruce_planks"))
        o.chao[1, z] = 1
    assert encaixe.vestir_quinas(o) == 0                                            # campo sem musgo fica como está
    o.terreno[-1, 2, 0] = S("minecraft:moss_block")
    assert encaixe.vestir_quinas(o) and o.get(0, 2, 0).name == "minecraft:moss_block"
    assert (0, 1, 0) not in o.b and o.get(1, 1, 0).name == "minecraft:spruce_planks"  # o que a tábua tapa não se mexe


def test_rejunte_nao_aterra_o_lago():
    o = Obra("cais")
    encaixe.terreno_de_teste(o, lambda x, z: 1 if x <= -6 else -6, -14, 10, -12, 12)    # margem em x=-6, cais em x=0: 5 de água entre eles
    encaixe.agua_de_teste(o, 0)
    for z in range(-3, 4):
        for y in range(-5, 2):
            o.por(0, y, z, S("minecraft:stone_bricks"))
    assert encaixe.rejunte(o) == 0


def test_toda_familia_de_telhado_tem_bloco_inteiro_no_jogo():
    f = Formas(Recursos())
    if not f.existe("minecraft:stone") or f.existe("minecraft:nao_existe"):
        pytest.skip("sem o jar do jogo")
    familias = {m[1] for n in f.rec.jar.namelist() if (m := re.fullmatch(r"assets/minecraft/blockstates/(\w+)_stairs\.json", n))}
    assert len(familias) > 40 and not [k for k in sorted(familias) if not f.existe("minecraft:" + telhado.cheio(k))]


def test_casco_e_fechado_simetrico_e_mais_alto_na_proa():
    casco = Casco(comprimento=21, boca=8, pontal=4, tosa=2)
    vol = casco.volume()
    casca = casco.casca(vol)
    assert casca <= vol and {(x, y, -z) for x, y, z in vol} == vol
    topo = lambda x: max(y for a, y, _ in vol if a == x)
    assert topo(20) > topo(10)
    # estanque: de dentro não se sai pelo lado nem pelo fundo sem passar pela casca
    for x, y, z in vol - casca:
        if y > casco.pontal:                                        # acima da borda mais baixa é céu aberto
            continue
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)):
            assert (x + d[0], y + d[1], z + d[2]) in vol


def _volume(agua, piso_a_mais=(), dono=()):
    """Um lago raso de 60 x 20: `agua` = máscara [z, x]; terra a y=10, leito a 6, água até 10."""
    Z, X = agua.shape
    chao = np.where(agua, 6, 10)
    ys = np.arange(4, 20)[:, None, None]
    cheio, piso, dn = (ys <= chao).astype(np.uint8), ys == chao, np.zeros((16, Z, X), np.uint8)
    for x, z in piso_a_mais:
        cheio[6, z, x], piso[6, z, x] = 1, True
    for x, z in dono:
        dn[6, z, x] = 1
    return pontos.Volume(0, 4, 0, cheio, dn, piso, np.where(agua, 10, -1), chao, [])


def test_travessia_mede_a_agua_e_acusa_o_salto():
    agua = np.zeros((20, 60), bool)
    agua[:, 10:40] = True
    p = {"pontos": [{"id": "ilha", "papel": "marco", "ilhado": {"de": [5, 10], "para": [50, 10], "agua": [20, 60]}}]}
    def mede(vol):
        r = {"pontos": {"ilha": {}}, "avisos": []}
        pontos.travessias(vol, p, r)
        return r["pontos"]["ilha"]["travessia"], r["avisos"]
    t, avisos = mede(_volume(agua))
    assert t["agua"] == 30 and not t["a_pe"] and not avisos
    pedras = [(x, 10) for x in range(13, 40, 4)]                        # pedra a cada 4: vão de 3, atravessa-se aos saltos
    t, avisos = mede(_volume(agua, pedras))
    assert t["a_pe"] and any("saltos" in a for a in avisos)


def test_atalho_que_nao_poupa_nada_e_acusado():
    agua = np.zeros((20, 60), bool)
    agua[:, 20:30] = True
    ponte = [(x, 10) for x in range(20, 30)]
    p = {"pontos": [{"id": "ponte", "papel": "destino", "encurta": {"de": [10, 10], "para": [40, 10]}}]}
    def mede(ag):
        r = {"pontos": {"ponte": {}}, "avisos": []}
        pontos.travessias(_volume(ag, ponte, ponte), p, r)
        return r["pontos"]["ponte"]["atalho"], r["avisos"]
    t, avisos = mede(agua)
    assert t["com"] and t["sem"] is None and not avisos                  # sem ela não se passa a pé
    seco = np.zeros((20, 60), bool)
    seco[9:12, 20:30] = True                                             # uma poça que se contorna
    t, avisos = mede(seco)
    assert t["vezes"] < 1.3 and any("quase o mesmo" in a for a in avisos)


def test_variedade_de_material_separa_o_aprovado_do_cais_reprovado():
    from pathlib import Path

    from mesa.obra import construir
    from mesa.obra.detalhe import PISO, medir
    raiz = Path(__file__).resolve().parents[1]
    bits = lambda a: medir(construir(raiz / a)[0])["materiais"]
    for nome in ("ferraria", "secador_de_ervas", "portao_leste"):
        assert bits(f"vitrines/ensaio/construcoes/{nome}.py") >= PISO, nome
    assert bits("cenas/lanterna_de_quem_subiu/lanterna_de_quem_subiu_c.py") < PISO
