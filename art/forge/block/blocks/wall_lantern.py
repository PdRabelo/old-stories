"""Lanterna de ferro (lote C2, caso de teste de luz; id `wall_lantern`, mantido porque está no mundo): gaiola de
ferro 6 x 8 com vidro aceso, telhadinho em pirâmide de degraus com argola. O MESMO bloco muda de desenho conforme
o que o segura (o `ShapeBlock` escolhe pelo lado clicado e pela forma do bloco de trás):

    wall          parede lisa (bloco cheio, tora redonda): pendurada por um elo num braço com voluta
    wall2/4/6     parede de hospedeiro fino (tora de 12 px, muro de 8 px, cerca de 4 px): o mesmo desenho com o
                  braço 2, 4 ou 6 px mais longo, para a chapa tocar a face do poste
    ceiling       pendurada por uma corrente que sobe até uma chapa no teto (ou a viga)
    floor         em pé no chão, no tampo, no poste: pé de ferro e uma alça de arco no alto

Prova: shape + cage + roof_cap + bracket + chain + brilho (neoforge_data) + light 14. Não é a lanterna vanilla:
corpo mais alto que largo, telhado que sobra para fora, braço com mão-francesa.

Receita (RECEITAS.md, "luz"): o vidro aceso é o ponto focal e o único texel claro de verdade; todo o resto é
ferro escuro, para o brilho ler por contraste também de dia. A luz real (light) e o brilho do vidro andam
juntos: luz no bloco sem vidro aceso parece bug.
"""
from forge.block import parts as P

META = dict(name="Lanterna de ferro", name_en="Iron lantern", kind="shape",
            faces=["wall", "wall2", "wall4", "wall6", "ceiling", "floor"], k=2, sound="metal",
            light=14, collision=False, outline="bounds", desc="Gaiola de ferro com vela. Na parede, no poste, no teto ou no chão.")


def _body(m, zc, y0):
    """Gaiola 6 x 7 com telhado de 2 degraus que sobra 1 px; devolve o alto do remate."""
    P.cage(m, "root", "body", center=(0.0, zc), y0=y0, h=7.0, w=6.0)
    return P.roof_cap(m, "root", "roof", center=(0.0, zc), y=y0 + 7.0, w=6.0, steps=2, overhang=1.0)["top"][1]


def wall_arm(m, gap):
    """Lanterna no braço. gap = quanto a face do hospedeiro passa do limite do bloco (0 = parede lisa)."""
    wall = 8.0 + gap
    P.bracket(m, "root", "arm", x=0.0, y=13.5, reach=6.0, wall_z=wall, thick=1.0)
    zc = wall - 4.5
    # elo do braço (embaixo dele, y 13,5) até o remate do telhado (y 12)
    P.chain(m, "root", "link", top=(0.0, 13.5, zc), length=1.5, link=1.5)
    _body(m, zc, 2.0)
    # pingente embaixo da base (gota de ferro)
    m.box("root", "drip", (-0.5, 1.0, zc - 0.5), (0.5, 2.0, zc + 0.5), P.iron())


def ceiling(m):
    """Pendurada: chapa no teto, corrente (3 elos) até o remate. A corrente sobe até y = 18 para tocar a viga ou
    o bloco de cima (o trecho acima de 16 fica dentro de um bloco cheio)."""
    top = _body(m, 0.0, 3.5)
    P.chain(m, "root", "chain", top=(0.0, 18.0, 0.0), length=18.0 - top)
    m.box("root", "canopy", (-2.0, 15.5, -2.0), (2.0, 16.0, 2.0), P.iron(axis="y"))
    m.box("root", "drip", (-0.5, 2.5, -0.5), (0.5, 3.5, 0.5), P.iron())


def floor(m):
    """Em pé: chapa de pé um pouco maior que a base e alça de arco sobre o remate."""
    m.box("root", "foot", (-4.0, 0.0, -4.0), (4.0, 0.5, 4.0), P.iron(axis="y"))
    top = _body(m, 0.0, 0.5)
    h = P.q(m, 1.0)
    m.box("root", "bail_base", (-1.5, top, -0.25), (1.5, top + 0.5, 0.25), P.iron(axis="y"))
    for i, x in enumerate((-1.5, 1.0)):
        m.box("root", f"bail_post{i}", (x, top + 0.5, -0.25), (x + 0.5, top + 0.5 + h, 0.25), P.iron(axis="y"))
    m.box("root", "bail_top", (-1.5, top + 0.5 + h, -0.25), (1.5, top + 1.0 + h, 0.25), P.iron(axis="y"))


GAPS = {"wall": 0, "wall2": 2, "wall4": 4, "wall6": 6}


def model(m, face, variant):
    if face in GAPS:
        wall_arm(m, GAPS[face])
    elif face == "ceiling":
        ceiling(m)
    else:
        floor(m)
