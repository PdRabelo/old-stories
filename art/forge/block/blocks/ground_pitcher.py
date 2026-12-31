"""Nepente de chão (Vau): touceira de folhas largas em roseta, com jarros que nascem do chão apoiados nele.

Ponto focal: o âmbar nas bocas, vistas de cima por quem passa. As tampas abrem mais que na pendurada (de pé, nas costas da
boca) e olham para lados diferentes.

Desenhos (`look`): 0 touceira (três jarros), 1 par (um grande e um tombado), 2 alta (um jarro esguio de quase dois blocos).
"""
from forge.block.blocks import _pitcher as N
from forge.block.blocks import _vau as V

META = dict(name="Nepente de Chão", name_en="Ground Pitcher Plant", kind="shape", faces=["floor"], k=2,
            looks=["touceira", "par", "alta"], sound="grass", light=10, collision=False, outline="bounds",
            quantize="lab", max_colors=48, texture=128,
            animate=dict(frames=4, frametime=18, interpolate=True),
            desc="Touceira de folhas largas com jarros acesos que nascem do chão.")


def leaves(m, plan):
    """plan = [(quarto de volta, (x, y, z), largura, comprimentos)]: sobe, abre e deita a ponta."""
    for i, (turn, at, w, ls) in enumerate(plan):
        N.blade(N.Frame(m, f"leaf{i}", at, turn), "s", (0.0, 0.0, 0.0), list(zip((45, 0, 337.5) if len(ls) == 3 else (45, 337.5), ls)), w, i,
                0.05 * (i % 3))


def clump(m):
    N.pitcher(N.Frame(m, "a", (-2.0, 0.0, -2.0), 0),
              N.Body([(1.0, 2.0, 0.5), (1.0, 3.0, 0.0), (3.0, 3.5, 0.0), (1.5, 2.5, 0.0)], 2, 3.0, seed=5,
                     lid=[(90, 1.5), (67.5, 2.5), (22.5, 2.0)], lid_w=6.0))
    N.pitcher(N.Frame(m, "b", (3.0, 0.02, 2.0), 3),
              N.Body([(1.5, 2.0, 1.0), (4.0, 3.0, 0.5), (3.5, 2.0, 0.5)], 1, 2.5, collar=1.0, seed=9,
                     lid=[(90, 1.5), (45, 2.5), (22.5, 1.5)], lid_w=5.0, wing=0.0))
    N.pitcher(N.Frame(m, "c", (-3.5, 0.04, 4.5), 1),
              N.Body([(2.5, 2.5, 0.0), (0.5, 2.0, 0.0)], 0, 2.0, collar=1.0, seed=14, wing=0.0,
                     lid=[(67.5, 1.5), (45, 2.0)], lid_w=4.0))
    leaves(m, [(0, (4.0, 0.2, -1.0), 5.0, (3.5, 2.0, 2.5)), (1, (-2.0, 0.3, 1.0), 4.5, (3.5, 1.5, 2.0)),
               (2, (1.0, 0.2, 2.5), 5.0, (3.0, 2.5)), (3, (1.5, 0.3, -4.0), 4.5, (3.0, 3.0))])


def pair(m):
    N.pitcher(N.Frame(m, "a", (1.5, 0.0, 1.5), 0),
              N.Body([(1.0, 2.5, 1.0), (1.0, 3.5, 0.5), (3.5, 4.0, 0.0), (1.5, 3.5, 0.5), (1.5, 3.0, 1.0), (1.5, 2.5, 1.0)], 2,
                     4.0, seed=5, lid=[(90, 2.0), (67.5, 2.5), (45, 2.0), (22.5, 2.0)], lid_w=8.0))
    N.pitcher(N.Frame(m, "b", (-2.5, -0.5, -2.5), 1, lean=-22.5),
              N.Body([(1.5, 2.0, 0.0), (2.5, 3.0, 0.0), (1.5, 2.5, 0.0)], 1, 2.5, collar=1.0, seed=9, wing=0.0,
                     lid=[(90, 1.5), (45, 2.0), (22.5, 1.5)], lid_w=5.0))
    leaves(m, [(0, (4.0, 0.2, -1.5), 5.0, (3.5, 2.0, 2.0)), (1, (-1.5, 0.3, 4.0), 5.0, (3.5, 2.0, 2.0)),
               (2, (0.0, 0.2, 3.0), 4.5, (3.0, 1.0, 1.5)), (3, (3.0, 0.3, 0.0), 4.0, (2.5, 1.0, 1.5))])


def tall(m):
    N.pitcher(N.Frame(m, "a", (1.0, 0.0, 0.5), 0),
              N.Body([(2.5, 1.5, 0.5), (2.5, 2.0, 1.5), (3.0, 2.5, 2.0), (3.5, 3.0, 2.5), (4.0, 3.5, 2.0), (3.0, 3.0, 1.5),
                      (2.0, 2.5, 0.5)], 4, 4.0, seed=5, young=0.05,
                     lid=[(90, 2.0), (67.5, 2.5), (45, 2.0), (22.5, 2.5)], lid_w=9.0))
    N.pitcher(N.Frame(m, "b", (-3.5, 0.0, -3.0), 1),
              N.Body([(1.0, 2.0, 0.5), (2.5, 3.0, 0.0), (1.0, 2.5, 0.0), (1.0, 2.0, 0.0)], 1, 2.5, collar=1.0, seed=9,
                     wing=0.0, lid=[(90, 1.5), (45, 2.0), (22.5, 1.5)], lid_w=5.0))
    leaves(m, [(0, (3.0, 0.2, 0.5), 5.5, (4.5, 2.5, 2.5)), (1, (-0.5, 0.3, 4.0), 5.5, (4.5, 2.0, 2.0)),
               (2, (0.0, 0.2, 3.5), 5.0, (3.0, 1.0, 1.5)), (3, (2.0, 0.3, 2.0), 5.0, (4.0, 1.5, 1.5))])


def model(m, face, variant):
    (clump, pair, tall)[variant](m)
