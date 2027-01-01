"""Verificações da passagem sem gerar a Campina nem abrir um cliente."""
from types import SimpleNamespace

import numpy as np
import pytest

from cenas.lanterna_de_quem_subiu.lanterna_de_quem_subiu_c import construir
from mesa import arte, externa
from mesa.__main__ import VITRINES
from mesa.dados import carregar
from mesa.obra.inspetor import Formas, Inspetor
from mesa.olho.geometria import Malha, Montador, Quad
from mesa.olho.raster import Persp, desenhar
from mesa.olho.recursos import Recursos
from mesa.terreno import arvores, gigantes, plantas
from osw.build.template import State, Template
from osw.core.seeds import Rng, seed


def test_recorte_generaliza_para_uma_gruta_sem_pontos_de_foto(tmp_path, monkeypatch):
    monkeypatch.setattr(arte, "FICHAS", tmp_path)
    v = SimpleNamespace(id="gruta", config={"tamanho": {"x": 150, "z": 200}})
    p = dict(vistas={"eixo": dict(olho=[36, 65, 40], alvo=[60, 72, 100])})
    (tmp_path / "gruta/olho").mkdir(parents=True)
    (tmp_path / "gruta/trilha.yaml").write_text("piso: {caixa: [5, 7, 120, 166]}")
    caixa, vistas = externa.enquadramentos(v, "trilha", p)
    assert caixa == [5, 7, 120, 166] and list(vistas) == ["eixo"]
    (tmp_path / "gruta/olho/trilha.yaml").write_text("recorte: [0, 0, 20, 20]")
    with pytest.raises(ValueError, match="recorte"):
        externa.enquadramentos(v, "trilha", p)


def test_empate_de_profundidade_vale_a_camada_de_cima():
    """Duas pinturas no mesmo plano: aparece a que vem depois na malha, como no jogo, e quem está atrás não aparece."""
    def quad(z, rgb):
        tex = np.ones((1, 1, 4), np.float32)
        tex[..., :3] = rgb
        P = np.array([[-9, 9, z], [-9, -9, z], [9, -9, z], [9, 9, z]], float)
        um = np.ones((4, 3))
        return Quad(P, np.array([[0, 0], [0, 1], [1, 1], [1, 0]], float), tex, um, um, False)
    cam = Persp([0, 0, 0], [0, 0, 5], 60, (32, 18))
    malha = Malha([quad(4, (1, 0, 0)), quad(4, (0, 1, 0)), quad(6, (0, 0, 1))])
    im = np.asarray(desenhar(malha, cam))
    assert (im == (0, 255, 0)).all()


def test_olho_confere_a_passagem_depois_de_sobrepor_as_pecas(monkeypatch, tmp_path):
    monkeypatch.setattr(externa, "cena_terreno", lambda *args: {})
    monkeypatch.setattr(externa.vaos, "camaras", lambda v: [])
    v = SimpleNamespace(terreno=[], pasta=tmp_path, config={"origem_mundo": {"x": 0, "z": 0}})
    arv = SimpleNamespace(plantadas=[])
    caixa = [0, 0, 3, 1]
    piso = {(x, 63, 0): State("minecraft:spruce_planks") for x in range(3)}
    p = dict(piso=dict(nome="ponte", caixa=caixa, niveis=[63], eixo="x", materiais=["minecraft:spruce_planks"]))
    for ocupado in (False, True):
        pecas = [("ponte", piso)]
        if ocupado:
            pecas.append(("folha", {(1, 64, 0): State(plantas.FOLHA)}))
        r = dict(medidas={}, falhas=[])
        externa.verificar(v, p, externa.blocos(v, (None, arv, pecas), caixa), caixa, r)
        assert bool(r["falhas"]) == ocupado
        assert r["medidas"]["ponte.livre"] == (2 if ocupado else 3)


def test_lanterna_tem_caminho_da_trilha_ate_o_barril_e_volta():
    o = construir()
    i = Inspetor(o, Formas(Recursos()))
    inicio, destino = (0, 0, 0), (8, -10, 0)
    for a, b in ((inicio, destino), (destino, inicio)):
        fila = [a]
        vistos = {a}
        for p in fila:
            for q in i.passos(p):
                if q not in vistos and -1 <= q[0] <= 10 and -1 <= q[2] <= 6 and q[1] >= -10:
                    fila.append(q)
                    vistos.add(q)
        assert b in vistos
    assert o.b[12, -5, 1].name == "minecraft:lantern"


def _achados():
    v = carregar(VITRINES / "campina")
    cfg = v.vegetacao["arvores"]
    av = next(x for x in cfg["avulsas"] if x["id"] == "salgueiro_dos_achados")
    return v, av, {**cfg["especies"][av["especie"]], **av["ajuste"]}


def test_pente_preserva_os_46_achados_da_copa():
    v, av, sp = _achados()
    rng = Rng(seed("mesa", v.semente, "arvores") & 0x7fffffff, "avulsa", av["id"])
    livre = [(x-1022, z-1986, X-1022, Z-1986, y-65) for x,z,X,Z,y in av["livre"]]
    t = gigantes.salgueiro(sp, rng, lambda x,z: 0, livre)
    presos = {}
    for (x,y,z), s in t.blocks.items():
        if s.name != plantas.ACHADO or s.get("face") != "ceiling":
            continue
        h = y + 1
        while t.blocks[x,h,z].name == plantas.CORDA:
            h += 1
        assert h > y+1
        apoio = t.blocks[x,h,z].name
        presos[apoio] = presos.get(apoio,0) + 1
    assert presos == {"minecraft:moss_block": 46}                  # o varal virou lugar próprio (cena varal_dos_achados)


def test_braco_e_dado_da_ficha_e_serve_em_outra_arvore():
    """Nenhuma coordenada do Vau no gerador: outra árvore, outro rumo, e o dente chega ao leito onde a ficha manda."""
    _, _, sp = _achados()
    sp = {k: v for k, v in sp.items() if k not in ("pendurados", "nepentes")}
    braco = dict(linha=[[0, 12, 0], [12, 18, -4], [26, 16, -9]], dentes=[[0.6, 17, 6, 1.4]], tufos=[[1, 2, 5, 3]])
    fundo = lambda x, z: -3 if x > 10 else 0
    com = gigantes.salgueiro({**sp, "bracos": [braco]}, Rng(7), fundo).blocks
    sem = gigantes.salgueiro({**sp, "bracos": []}, Rng(7), fundo).blocks
    madeira = lambda b: {p for p, s in b.items() if s.name in (sp["log"], sp["log2"])}
    longe = lambda b: sum(s.name == sp["leaves"] and x > 24 for (x, _, _), s in b.items())
    assert longe(com) > longe(sem)
    assert {(17, y, 6) for y in range(-5, -1)} <= madeira(com) - madeira(sem)


def test_rascunho_refaz_so_os_gigantes_da_caixa():
    """Os sorteados ficam onde estavam; dos feitos sob medida perto da caixa, entra o da ficha e sai o que ela esqueceu."""
    n = 200
    chao = SimpleNamespace(y=np.full((n, n), 60), agua=np.full((n, n), 62), molhado=np.ones((n, n), bool), tem_agua=lambda x, z: True,
                           ingreme=np.zeros((n, n), bool), tipo=np.zeros((n, n), int), tipos=["rio"])
    folha = lambda i, x: dict(id=i, em=[x, 50], raio=4)
    antes = arvores.plantar(chao, {"arvores": {"especies": {"nada": {}}, "nenufares": [folha("a", 50), folha("b", 60), folha("longe", 190)]}}, "t")
    solta = arvores.Plantada(52, 52, 60, "betula", 0, "bosque")
    antes.plantadas.append(solta)
    depois = arvores.refazer_gigantes(chao, antes, {"arvores": {"nenufares": [folha("a", 55), folha("longe", 190)]}}, "t", (40, 40, 70, 70))
    assert sorted((a.especie, a.x) for a in depois.plantadas) == [("betula", 52), ("nenufar_a", 55), ("nenufar_longe", 190)]


def test_folha_de_cerejeira_sai_rosa_como_no_jogo():
    from mesa.olho.geometria import TINTA
    assert TINTA["minecraft:cherry_leaves"] == (0xFF, 0xFF, 0xFF)


def test_luz_invisivel_da_copa_acende_a_noite():
    """A noite da Várzea é feita de `minecraft:light` dentro das folhas: não se desenha, mas ilumina."""
    chao = {(x, 0, 0): State.of("minecraft:stone") for x in range(9)}
    acesa = {**chao, (4, 2, 0): State.of("minecraft:light", level=14, waterlogged=False)}
    rec = Recursos()
    escura, clara = Montador(rec).montar(chao), Montador(rec).montar(acesa)
    assert len(clara.quads) == len(escura.quads)
    assert max(q.cor_noite.max() for q in clara.quads) > 2 * max(q.cor_noite.max() for q in escura.quads)
    assert all((a.cor == b.cor).all() for a, b in zip(clara.quads, escura.quads))


def test_madeira_fina_do_braco_se_toca_pela_face():
    """Toras ligadas só pela quina parecem soltas no ar (crítica do Vau, 2026-12-31)."""
    _, _, sp = _achados()
    b = gigantes._Braco(dict(linha=[[0, 10, 0], [6, 16, 5], [14, 17, 13]], grosso=[0.6, 0.6], dentes=[[0.8, 16, 4, 0.7]]),
                        Template(), set(), sp["log"], sp["log2"], lambda x, z: 0, Rng(3))
    b.madeira()
    falta, fila = set(b.paus), [next(iter(b.paus))]
    falta.discard(fila[0])
    while fila:
        x, y, z = fila.pop()
        for q in ((x+1, y, z), (x-1, y, z), (x, y+1, z), (x, y-1, z), (x, y, z+1), (x, y, z-1)):
            if q in falta:
                falta.discard(q)
                fila.append(q)
    assert not falta


def test_flor_e_um_campo_so_da_copa_ao_braco():
    """Dois críticos leram o braço todo rosa como outra árvore: a mistura tem de crescer sem degrau, copa adentro."""
    _, _, sp = _achados()
    sp = {**sp, "flor": {"folhas": {"minecraft:cherry_leaves": 1}, "para": [1, 0], "quanto": 0.5}, "tocos": [],
          "bracos": [dict(linha=[[0, 12, 0], [22, 20, 0], [44, 18, 0]], tufos=[[0.7, 3, 6, 3], [1, 2, 6, 3]])]}
    b = gigantes.salgueiro(sp, Rng(5), lambda x, z: 0).blocks
    def rosa(a, c):
        n = [s.name for (x, _, _), s in b.items() if a <= x < c and s.name.endswith("_leaves")]
        return n.count("minecraft:cherry_leaves") / len(n)
    longe, meio, beira, braco = rosa(-30, -10), rosa(-4, 6), rosa(12, 22), rosa(34, 50)
    assert longe < 0.005 < meio < beira < braco < 0.65


def test_cada_vitrine_guarda_o_seu_lugar(tmp_path, monkeypatch):
    """Em 2026-12-31 a suíte montou o ensaio e apagou o chão da campina no meio de uma avaliação."""
    from mesa.terreno import guardado
    from mesa.terreno.chao import Chao
    monkeypatch.setattr(guardado, "PASTA", tmp_path)
    def chao(y):
        g = {k: np.zeros((4, 4), np.int64) for k in ("topo", "padrao", "planta", "alto", "tipo", "dist_agua", "bioma")}
        return Chao(origem=(0, 0), y=np.full((4, 4), y), agua=np.zeros((4, 4), np.int64), ingreme=np.zeros((4, 4), bool),
                    paleta=[], plantas=[], tipos=[], **g)
    guardado.salvar(chao(70), None, [], "campina")
    guardado.salvar(chao(90), None, [], "ensaio")
    assert guardado.carregar("campina")[0].y[0, 0] == 70 and guardado.carregar("ensaio")[0].y[0, 0] == 90
    assert not guardado.existe("outra")
