"""E2 do projeto Mesa: o kit de construção e a ferraria (sem o olho: só a obra e o template)."""

from pathlib import Path

from mesa import obra as ob
from mesa.obra import kit
from mesa.obra.kit import Obra, S, papel
from mesa.obra.modulos import acabar, chamine, meia_agua, telhado_duas_aguas, viga
from mesa.olho.estrutura import de_nbt

VITRINE = Path(__file__).resolve().parents[1] / "vitrines" / "ensaio"
FERRARIA = VITRINE / "construcoes" / "ferraria.py"


def test_papel_troca_sozinho_quando_a_forja_instala(monkeypatch):
    monkeypatch.setattr(kit, "instalado", lambda nome: False)
    assert papel("bigorna", facing="south").name == "minecraft:anvil"
    monkeypatch.setattr(kit, "instalado", lambda nome: True)
    s = papel("bigorna", facing="south")
    assert s.name == "oldstories:kingdom_anvil" and s.get("facing") == "south"
    # papel sem vanilla no lugar é sempre da forja
    assert papel("placa_ferreiro", face="wall", facing="south").name == "oldstories:smith_sign"


def test_acaso_e_ruido_fixos():
    a, b = Obra("x"), Obra("x")
    assert a.acaso("p", 1, 2) == b.acaso("p", 1, 2)
    assert a.acaso("p", 1, 2) != Obra("y").acaso("p", 1, 2)
    vals = [a.ruido("chao", x, 0, 4) for x in range(8)]
    assert all(0 <= v < 1 for v in vals)
    assert max(abs(vals[i + 1] - vals[i]) for i in range(7)) < 0.35       # contínuo, não confete


def test_viga_e_pilar_ganham_partes():
    o = Obra("t")
    for x in range(4):                       # a peça da forja (viga à vista); a estrutura do kit é tora vanilla
        o.por(x, 0, 0, papel("viga", axis="x", part="single"))
    for y in range(1, 4):
        o.por(5, y, 0, papel("pilar", part="single"))
    b = acabar(o)
    assert [b[(x, 0, 0)].get("part") for x in range(4)] == ["end_a", "middle", "middle", "end_b"]
    assert [b[(5, y, 0)].get("part") for y in range(1, 4)] == ["base", "middle", "top"]


def test_conectados_pela_regra_do_mod():
    o = Obra("t")
    for x in (0, 1, 2):                      # facing north: o +X da autoria é o leste
        o.por(x, 0, 0, papel("parapeito", facing="north", part="single"))
    for x in (0, 1):                         # facing south: o +X da autoria é o oeste
        o.por(x, 0, 5, papel("banco", facing="south", part="single"))
    b = acabar(o)
    assert [b[(x, 0, 0)].get("part") for x in range(3)] == ["left", "middle", "right"]
    assert [b[(x, 0, 5)].get("part") for x in range(2)] == ["right", "left"]


def test_telhado_duas_aguas_sobe_para_a_cumeeira():
    o = Obra("t")
    topo = telhado_duas_aguas(o, 0, 6, 0, 3, 5, "brick", S("spruce_planks"))
    assert topo == {0: 5, 1: 6, 2: 7, 3: 7, 4: 7, 5: 6, 6: 5}
    assert o.get(0, 5, 0).get("facing") == "east" and o.get(6, 5, 0).get("facing") == "west"
    assert o.get(3, 7, 0).name == "minecraft:bricks" and o.get(3, 8, 0).name == "minecraft:brick_slab"
    assert o.get(1, 5, 0).name == "minecraft:spruce_planks"          # forro sob a escada


def test_meia_agua_cai_meio_bloco_por_bloco():
    o = Obra("t")
    h = meia_agua(o, 0, 3, 0, 0, 10)
    assert h == {0: 10, 1: 9, 2: 8, 3: 7}
    assert (o.get(0, 4, 0).get("type"), o.get(1, 4, 0).get("type")) == ("top", "bottom")
    assert (o.get(2, 3, 0).get("type"), o.get(3, 3, 0).get("type")) == ("top", "bottom")


def test_chamine_fuma_sem_fogueira():
    """A fogueira no topo aparecia por qualquer lado aberto (vistoria de 2027-01-02): agora é o bloco próprio, e nenhuma fogueira sobra."""
    o = Obra("t")
    chamine(o, 0, 3, 0, 1, 0, 10, S("stone_bricks"), estreita=(1, 2, 0, 1, 5))
    assert not [p for p, s in o.b.items() if s.name == "minecraft:campfire"]
    boca = [p for p, s in o.b.items() if s.name in ("oldstories:chimney_pot", "oldstories:smoke_vent")]
    assert boca
    for x, y, z in boca:
        assert not o.cheio(x, y + 1, z)                                  # a fumaça sai livre


def test_ferraria_constroi_igual_e_vira_template():
    o1, b1 = ob.construir(FERRARIA)
    o2, b2 = ob.construir(FERRARIA)
    assert b1 == b2                                                      # semente fixa: mesma obra
    nomes = {s.name for s in b1.values()}
    assert "oldstories:smith_sign" in nomes and "oldstories:half_timber" in nomes
    assert any(s.name == papel("braseiro").name for s in b1.values())
    # portas inteiras
    for (x, y, z), s in b1.items():
        if s.name.endswith("_door") and s.get("half") == "lower":
            assert b1[(x, y + 1, z)].get("half") == "upper"
    # escadas com forma resolvida
    assert all(s.get("shape") for s in b1.values() if s.name.endswith("_stairs"))
    # o template guarda o ar explícito (limpa o terreno nos cômodos) e volta igual
    raw = ob.template(o1).to_nbt(ob.DATA_VERSION)
    lido = de_nbt(raw)
    assert any(s.name == "minecraft:air" for s in lido.values())
    sem_ar = {p: s for p, s in lido.items() if s.name != "minecraft:air"}
    assert len(sem_ar) == len(b1)


# ---------------------------------------------------------------- telhado por volumes e encaixe

from mesa.obra.encaixe import fundacao, patamar, terreno_de_teste  # noqa: E402
from mesa.obra.telhado import Telhado  # noqa: E402


def test_telhado_por_volumes_junta_pela_maior_altura():
    o = Obra("t")
    tel = Telhado()
    tel.volume("a", 0, 8, 0, 10, 5)
    tel.volume("b", 4, 14, 3, 7, 4, eixo="x")
    tel.assentar(o)
    assert tel.dono[(12, 5)].nome == "b" and tel.dono[(2, 5)].nome == "a"
    assert tel.T[(4, 0)] > tel.T[(0, 0)]                          # sobe para a cumeeira
    # o rincão: onde a ala encontra a água da casa sobra escada de canto de dentro
    formas = {o.get(x, tel.topo(x, z), z).get("shape") for (x, z) in tel.T
              if o.get(x, tel.topo(x, z), z).name.endswith("_stairs")}
    assert any(f.startswith("inner") for f in formas)


def test_contorno_e_pontas():
    o = Obra("t")
    tel = Telhado()
    tel.volume("a", 0, 6, 0, 8, 3, pontas=True)
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira"))
    bordas = tel.bordas()
    assert "empena" in bordas[(2, 0)] and "beiral" in bordas[(0, 4)]
    assert o.get(2, tel.topo(2, 0), 0).name == "minecraft:stone_brick_stairs"   # a empena ganha o contorno
    assert o.get(0, tel.topo(0, 4), 4).name == "minecraft:brick_stairs"         # o beiral não (não pedido)
    y = tel.topo(0, 0)
    assert o.get(0, y + 1, 0).name.endswith("_stairs")                          # ponta levantada no canto


def test_quatro_aguas_e_cone():
    o = Obra("t")
    tel = Telhado()
    tel.volume("a", 0, 6, 0, 6, 3, forma="quatro_aguas")
    tel.volume("c", 10, 14, 0, 4, 3, forma="cone", perfil="torre")
    tel.assentar(o)
    assert tel.T[(3, 3)] == max(tel.T[(x, z)] for x in range(7) for z in range(7))
    assert (10, 0) not in tel.T                                    # o canto do cone fica de fora


def test_fundacao_e_patamar_seguem_o_chao():
    o = Obra("t")
    terreno_de_teste(o, lambda x, z: 2 - x, 0, 9, 0, 3)            # cai para o leste
    fundacao(o, 0, 5, 0, 3, 0, S("cobblestone"))
    assert o.get(0, 1, 0).name == "minecraft:air"                  # o morro foi cortado acima do piso
    assert all(o.get(5, y, 0).name == "minecraft:cobblestone" for y in range(-2, 0))   # o pé desce
    patamar(o, [(x, z) for x in range(6, 10) for z in range(4)], -3, arrimo=S("stone_bricks"))
    assert o.get(9, -3, 0).name == "minecraft:stone_bricks"         # beirada mais alta que o chão: arrimo
    assert all(o.g(x, 1) == -3 for x in range(6, 10))


def test_maquete_leva_terreno_e_ar_por_cima():
    from mesa.obra import maquete
    from mesa.obra.encaixe import terreno_de_teste
    from mesa.obra.kit import Obra, S
    o = Obra("teste_maquete")
    terreno_de_teste(o, lambda x, z: -1, -3, 3, -3, 3)
    o.por(0, 0, 0, S("stone_bricks"))
    t = maquete(o, folga=2)
    assert t.blocks[(0, 0, 0)].name == "minecraft:stone_bricks"
    assert t.blocks[(2, -1, 2)].name == "minecraft:grass_block"
    assert t.blocks[(2, 2, 2)].name == "minecraft:air"           # limpa o lugar até a folga acima do topo
    assert (2, 3, 2) not in t.blocks


def test_estrutura_do_kit_e_tora_vanilla():
    o = Obra("t")
    viga(o, "x", 0, 2, 0, 0)
    assert all(o.get(x, 0, 0).name == "minecraft:stripped_dark_oak_log" and o.get(x, 0, 0).get("axis") == "x"
               for x in range(3))


def test_comodo_reservado_barra_quem_nao_e_dele():
    o = Obra("t")
    o.comodo("sala", 1, 1, 1, 3, 3, 3)
    o.por(2, 2, 2, S("stone"))                          # telhado, forro, desgaste: barrado
    assert o.get(2, 2, 2) is None and o.invasoes == [("sala", (2, 2, 2), "stone")]
    o.por(2, 2, 2, S("chest"), comodo="sala")            # mobília da sala entra
    with o.em("sala"):
        o.por(3, 1, 1, S("barrel"))
    assert o.get(2, 2, 2) is not None and o.get(3, 1, 1) is not None
    o.esvaziar(1, 1, 1, 3, 3, 3)                         # abrir vão (ar) é sempre permitido
    assert not o.cheio(2, 2, 2)
