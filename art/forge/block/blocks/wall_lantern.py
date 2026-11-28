"""Lanterna de parede (lote C2, caso de teste de luz): gaiola de ferro 6 x 8 com vidro aceso, telhadinho em
pirâmide de degraus com argola, pendurada por um elo num braço com voluta que sai da parede.

Prova: shape (parede) + cage + roof_cap + bracket + brilho (neoforge_data) + light 14. Não é a lanterna
vanilla: corpo mais alto que largo, telhado que sobra para fora, braço com mão-francesa.

Receita (RECEITAS.md, "luz"): o vidro aceso é o ponto focal e o único texel claro de verdade; todo o resto é
ferro escuro, para o brilho ler por contraste também de dia. A luz real (light) e o brilho do vidro andam
juntos: luz no bloco sem vidro aceso parece bug.
"""
from forge.block import parts as P

META = dict(name="Lanterna de parede", name_en="Wall lantern", kind="shape", faces=["wall"], k=2, sound="metal",
            light=14, collision=False, desc="Gaiola de ferro com vela, pendurada num braço com voluta.")


def model(m, face, variant):
    wall = 8.0
    br = P.bracket(m, "root", "arm", x=0.0, y=13.5, reach=6.0, wall_z=wall, thick=1.0)
    zc = wall - 4.5
    # elo do braço (embaixo dele, y 13,5) até o remate do telhado (y 12)
    P.chain(m, "root", "link", top=(0.0, 13.5, zc), length=1.5, link=1.5)
    # gaiola 6 x 7 com telhado em 2 degraus que sobra 1 px; base a 2 px do chão do bloco
    P.cage(m, "root", "body", center=(0.0, zc), y0=2.0, h=7.0, w=6.0)
    P.roof_cap(m, "root", "roof", center=(0.0, zc), y=9.0, w=6.0, steps=2, overhang=1.0)
    # pingente embaixo da base (gota de ferro)
    m.box("root", "drip", (-0.5, 1.0, zc - 0.5), (0.5, 2.0, zc + 0.5), P.iron())
