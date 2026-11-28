"""Barril (prova da fábrica, segunda rodada; FORJA_ITENS_V3 5.7.3): aduelas de carvalho com barriga, aros de
ferro finos e tampa rebaixada com anéis. Duas posições:

    floor  em pé no chão, tampa para cima
    lying  deitado no meio do chão (o jogador agacha ao pôr), tampa para a frente, com torneira de latão e calços

Revisão 2026-11-26 (feedback do jogo sobre a primeira rodada): "aros muito grossos" (ocupavam boa parte do
barril de lado) e "uma coisa entrando na outra" ao mexer a câmera. O tremido era o ring do motor (tábuas retas
e diagonais com as pontas no mesmo plano; corrigido em parts.ring). Os aros agora são k=2: 1 px de largura e
0,5 px para fora da aduela, num ferro médio levemente enferrujado (não quase preto), e o contorno de seleção é
uma caixa só (`outline="bounds"`), não o desenho de cada aduela. O corpo, a madeira e a tampa (que o usuário
aprovou) seguem a primeira rodada.

Receita (RECEITAS.md, "recipiente"): silhueta = octógono com barriga (aduelas em 3 alturas); os aros desenham o
barril de longe sem dominar; ponto focal = a tampa clara com anéis, dentro do aro escuro das pontas das aduelas;
deitado, a torneira de latão.
"""
from forge.block import parts as P
from forge.block.pieces import caps
from forge.elements import surface

META = dict(name="Barril", name_en="Barrel", kind="shape", faces=["floor", "lying"], k=2, sound="wood",
            collision=True, outline="bounds",
            desc="Barril de carvalho com aros de ferro. Em pé; agachado, deitado no chão.")

STAVE = [(70, 46, 30), (104, 72, 46), (138, 100, 66), (170, 132, 90), (198, 164, 120)]
STAVE_B = [(62, 40, 28), (92, 62, 42), (122, 88, 60), (152, 116, 82), (180, 146, 108)]   # aduela vizinha
RIM = [(30, 20, 14), (48, 32, 22), (66, 46, 30), (86, 62, 42), (108, 80, 54)]
HOOP = [(34, 30, 30), (54, 48, 46), (78, 70, 64), (108, 98, 90), (144, 132, 122)]          # ferro com ferrugem
LID = [(110, 76, 46), (150, 110, 70), (184, 146, 98), (212, 180, 132), (232, 206, 162)]
R = 6.0            # raio na barriga (px)
BULGE = 1.0        # quanto as aduelas das pontas entram
LENGTH = 14.0      # altura em pé / comprimento deitado
HOOPS = (1.0, 4.0, 9.0, 12.0)   # início de cada aro ao longo do eixo, a partir do fundo (largura 1 px)


def barrel(m, axis, c, a0, toward):
    """O barril ao longo do `axis`, de a0 a a0 + LENGTH; toward = +1 se a tampa visível fica no fim (em pé, em
    cima), -1 se no começo (deitado: z menor = frente)."""
    a1 = a0 + LENGTH
    grain = "y" if axis == "y" else "z"
    rim = P.wood(RIM, "x", wear=0.0)
    side = (caps(P.wood(STAVE, grain, contrast=0.24, wear=0.25), rim, axis),
            caps(P.wood(STAVE_B, grain, contrast=0.24, wear=0.25), rim, axis))
    P.staves(m, "root", "stave", center=c, y0=a0, y1=a1, r=R, thick=1.0, bulge=BULGE, paint=side, axis=axis)
    hoop = P.iron(HOOP, axis="x" if axis != "x" else "y", marks=0.3)
    for i, h in enumerate(HOOPS):
        a = a0 + h if toward > 0 else a1 - h - 1.0
        r = P.radius_at(m, a, a0, a1, R, BULGE)
        P.hoop(m, "root", f"hoop{i}", center=c, y=a, r=r, h=1.0, paint=hoop, axis=axis)
    inner = R - BULGE - 1.0                    # face de dentro da aduela da ponta
    if toward > 0:
        P.lid(m, "root", "lid", axis=axis, a=a1 - 1.0, r=inner, center=c, ramp=LID, toward=+1)
    else:
        P.lid(m, "root", "lid", axis=axis, a=a0 + 1.0, r=inner, center=c, ramp=LID, toward=-1)


def standing(m):
    barrel(m, "y", (0.0, 0.0), 0.0, +1)


def lying(m):
    cy = R + 0.5                     # eixo: a barriga com o aro fica 0 px acima do chão; as pontas nos calços
    z0 = -LENGTH / 2
    barrel(m, "z", (0.0, cy), z0, -1)
    chock = P.wood(P.WOOD_DARK, "x", wear=0.3)
    low = cy - (R - BULGE)           # altura da aduela da ponta acima do chão
    for i, z in enumerate((z0 + 2.0, z0 + LENGTH - 3.5)):          # entre os dois aros de cada ponta
        m.box("root", f"chock{i}", (-3.0, 0.0, z), (3.0, low, z + 1.5), chock)
    # torneira de latão na tampa da frente, abaixo do centro
    brass = surface("metal", P.BRASS, band=0.4, axis=(0, 0, 1))
    zf = z0 + 1.0                    # face da tampa rebaixada
    m.box("root", "tap", (-0.5, cy - 2.0, zf - 2.5), (0.5, cy - 1.0, zf), brass)
    m.box("root", "spout", (-0.5, cy - 3.0, zf - 2.5), (0.5, cy - 2.0, zf - 1.5), brass)
    m.box("root", "handle", (-1.5, cy - 1.0, zf - 2.5), (1.5, cy - 0.5, zf - 1.5), brass)


def model(m, face, variant):
    if face == "floor":
        standing(m)
    else:
        lying(m)
