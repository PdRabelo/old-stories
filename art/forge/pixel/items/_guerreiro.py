"""Rampas dos ícones de skill do Guerreiro (moldura "ferro"): cada ícone é uma peça da armadura.
Elmo = Brado, greva = Investida, manopla = Golpe Esmagador, couraça = Fôlego; vermelho = ativa, âmbar (a cor da barra de
stamina) = passiva de stamina."""
ACO = [(34, 38, 50), (66, 72, 88), (112, 120, 136), (166, 174, 186), (222, 228, 234)]
SANGUE = [(96, 14, 14), (150, 24, 20), (204, 42, 32), (240, 92, 70)]
AMBAR = [(120, 70, 18), (178, 122, 34), (224, 184, 58), (255, 232, 140)]
POEIRA = [(84, 58, 42), (128, 94, 66), (176, 138, 100), (214, 184, 144)]
COURO = [(44, 24, 18), (78, 44, 30), (116, 70, 46)]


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
