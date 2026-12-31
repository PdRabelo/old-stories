"""Nepente pendurada (Vau): a lanterna da rua é uma planta. Um cipó desce do salgueiro pelas costas do jarro, faz o gancho
embaixo e o sustenta pelo fundo, como na nepente de verdade.

Ponto focal: o âmbar na boca oblíqua, entre o colar de vinho e a tampa. A boca abre a
45 graus para que o líquido apareça também de baixo; a barriga é pele, só aquecida por dentro.

Desenhos (`look`): 0 pequena (cacho de dois jarrinhos, de costas um para o outro), 1 média, 2 grande (desce até perto de y = -12).
"""
from forge.block.blocks import _pitcher as N
from forge.block.blocks import _vau as V

META = dict(name="Nepente Pendurada", name_en="Hanging Pitcher Plant", kind="shape", faces=["ceiling"], k=2,
            looks=["pequena", "média", "grande"], hang="cord", sound="grass", light=12, collision=False, outline="bounds",
            quantize="lab", max_colors=48, texture=128,
            animate=dict(frames=4, frametime=18, interpolate=True),
            sway=dict(amplitude=4.0, period=80, pivot=16.0),
            desc="Jarro de nepente que pende de um cipó. O líquido aceso ilumina a rua.")


def small(m):
    f = N.pitcher(N.Frame(m, "a", (-1.0, 1.0, -3.5), 0),
                  N.Body([(1.0, 1.0, 1.0), (1.0, 2.0, 0.5), (2.5, 2.5, 0.0), (1.5, 2.0, 0.0)], 2, 2.5, collar=1.0, seed=4, tilt=45, rise=1.0,
                         wing=1.0, wing_x=0.75, lid=[(67.5, 1.0), (22.5, 2.5), (337.5, 2.0)], lid_w=5.0))
    N.vine(f, 0.0, 1.0, [(225, 2.0), (180, 0.5), (135, 1.5), (90, 5.0), (112.5, 1.5)], 14.0, N.stem_paint())
    g = N.pitcher(N.Frame(m, "b", (1.5, 6.0, 3.0), 2),
                  N.Body([(1.0, 1.0, 1.0), (2.5, 2.0, 0.0), (1.0, 1.5, 0.0)], 1, 2.0, collar=1.0, seed=8, wing=0.0,
                         lid=[(67.5, 1.5), (22.5, 2.0), (337.5, 1.0)], lid_w=4.0))
    N.vine(g, 0.0, 1.0, [(225, 1.5), (180, 0.5), (135, 1.5)], 9.0, N.stem_paint(2.0))
    N.blade(N.Frame(m, "leaf", (0.0, 16.0, 0.0), 1), "s", (0.0, -0.3, 0.0), [(337.5, 3.0), (315, 4.0)], 3.0, 2)
    # o nó: os dois cipós nascem juntos, na ponta da corda
    N.Frame(m, "node").box("knot", (-2.0, 14.5, -1.5), (2.5, 16.0, 1.5), N.node_paint())


def medium(m):
    f = N.pitcher(N.Frame(m, "a", (0.0, -1.5, -1.0), 0),
                  N.Body([(1.5, 1.5, 1.5), (1.0, 2.5, 0.5), (1.0, 3.5, 0.0), (3.5, 4.0, -0.5), (1.5, 3.0, -0.5),
                          (1.0, 2.5, -0.5)], 3, 3.5, seed=5, tilt=45, rise=1.0,
                         lid=[(67.5, 1.0), (22.5, 3.5), (337.5, 3.0)], lid_w=8.0))
    N.vine(f, 0.0, 1.5, [(225, 2.0, 1.5, 1.5), (180, 1.5), (135, 2.0), (90, 5.0), (112.5, 2.0)], 17.5,
           N.stem_paint())
    N.blade(N.Frame(m, "leaf", (0.0, 16.0, 3.5), 3), "s", (0.0, -0.3, 0.0), [(337.5, 3.0), (315, 4.0)], 4.0, 2)


def large(m):
    f = N.pitcher(N.Frame(m, "a", (0.0, -10.5, -0.5), 0),
                  N.Body([(1.0, 1.5, 2.5), (1.0, 2.5, 1.5), (1.5, 4.0, 0.5), (2.0, 5.0, 0.0), (4.5, 5.5, -0.5),
                          (2.0, 4.5, -0.5), (2.5, 3.5, -0.5)], 4, 5.0, seed=11, collar=2.0, tilt=45, rise=1.5,
                         wing=1.5, wing_x=1.75,
                         lid=[(67.5, 1.5), (22.5, 4.5), (337.5, 4.0)], lid_w=11.0))
    N.vine(f, 0.0, 2.5, [(225, 1.5, 2.0, 2.0), (180, 2.0, 1.5, 1.5), (135, 2.0, 1.5, 1.5), (90, 9.0, 1.5, 1.5),
                         (112.5, 2.5, 1.5, 1.5)], 26.5, N.stem_paint(), width=1.5)
    N.blade(N.Frame(m, "leaf", (0.0, 16.0, 5.0), 3), "s", (0.0, -0.3, 0.0), [(337.5, 3.5), (315, 5.0)], 5.0, 2)
    N.blade(N.Frame(m, "leag", (0.0, 16.0, 4.0), 1), "s", (0.0, -0.3, 0.0), [(337.5, 3.0), (315, 3.0)], 4.0, 5)


def model(m, face, variant):
    (small, medium, large)[variant](m)
