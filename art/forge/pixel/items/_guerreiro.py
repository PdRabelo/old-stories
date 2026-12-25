"""Rampas dos ícones de skill do Guerreiro (moldura "ferro"): cada ícone é uma peça da armadura.
Elmo = Brado, greva = Investida, manopla = Golpe Esmagador, couraça = Fôlego; vermelho = ativa, âmbar (a cor da barra de
stamina) = passiva de stamina.

Lote de 2026-12-22: Sangue Quente = VINHO (metal tinto de sangue escuro, sem vermelho vivo); ramo do Sacrifício = BREU, ROXO e ACO_FRIO; skill-chave =
NEGRO com BRASA (aço enegrecido e só um ponto de brasa quase branca)."""
ACO = [(34, 38, 50), (66, 72, 88), (112, 120, 136), (166, 174, 186), (222, 228, 234)]
SANGUE = [(96, 14, 14), (150, 24, 20), (204, 42, 32), (240, 92, 70)]
AMBAR = [(120, 70, 18), (178, 122, 34), (224, 184, 58), (255, 232, 140)]
POEIRA = [(84, 58, 42), (128, 94, 66), (176, 138, 100), (214, 184, 144)]
COURO = [(44, 24, 18), (78, 44, 30), (116, 70, 46)]

NEGRO = [(20, 21, 28), (38, 41, 52), (62, 67, 82), (94, 101, 117), (140, 148, 162)]
VINHO = [(40, 10, 14), (72, 18, 22), (108, 30, 32), (146, 50, 46)]
BRASA = [(150, 40, 14), (222, 92, 28), (255, 168, 84), (255, 240, 212)]
PEDRA = [(46, 42, 42), (78, 72, 70), (116, 108, 102), (156, 148, 138)]
VAPOR = [(112, 108, 112), (156, 152, 154), (198, 195, 194), (232, 230, 226)]
CHAO = [(52, 40, 34), (92, 72, 56), (134, 108, 82), (176, 146, 112)]
FENDA = [(14, 8, 10), (30, 14, 14), (70, 18, 16)]
# ramo do Sacrifício (2026-12-22): preto e roxo-escuro, sem vermelho e sem lilás claro (isso é do Mago)
BREU = [(5, 4, 9), (11, 8, 17), (20, 13, 29)]
ROXO = [(34, 14, 54), (58, 24, 92), (88, 36, 134), (122, 52, 176)]
ROXO_VIVO = (166, 78, 226)
ACO_FRIO = [(14, 15, 24), (32, 35, 50), (60, 66, 88), (104, 113, 138), (168, 180, 202)]


def gira(pts, graus, centro):
    """Os pontos girados em volta do centro (graus positivos = horário na tela)."""
    from math import cos, radians, sin
    k, s = cos(radians(graus)), sin(radians(graus))
    return [(centro[0] + (x - centro[0]) * k - (y - centro[1]) * s,
             centro[1] + (x - centro[0]) * s + (y - centro[1]) * k) for x, y in pts]


def tudo(p):
    """União de todas as formas de um _shape (listas incluídas): a silhueta do ícone."""
    m = None
    for v in p.values():
        for o in (v if isinstance(v, list) else [v]):
            m = o if m is None else m | o
    return m


def fita(c, pts, raios):
    """Fita de ar: curva suave pelos pontos, com a grossura de cada um (0.3 nas pontas afina até sumir)."""
    import numpy as np
    from forge.pixel.core import Mask
    n, m = len(pts), np.zeros((c.n, c.n), bool)
    P = np.array([pts[0], *pts, pts[-1]], float)
    for i in range(n - 1):
        a, b, d, e = P[i], P[i + 1], P[i + 2], P[i + 3]
        for t in np.linspace(0, 1, 24):                       # Catmull-Rom
            q = 0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3)
            m |= np.hypot(c.X - q[0], c.Y - q[1]) <= raios[i] * (1 - t) + raios[i + 1] * t
    return Mask(m)
