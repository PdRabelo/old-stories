"""Bruma da Queda: o pé da queda, onde a água bate, salta e vira bruma e barulho.

Ideia: a coroa. Filetes curtos saltam do mesmo ponto para cima e para fora, cada um num arco, com as gotas andando por
ele. A peça é quase toda ar: o volume é da bruma (partículas) e da espuma (`river_foam`, nos blocos em volta).

Vai no bloco de ar sobre a água (`on_water`). Cada arco é uma chapa em pé, radial, e as gotas sobem e caem em 8 quadros.
Com o jogo: nuvem clara e lenta que sobe, respingo curto e o som da água, grave.

Looks: 0 respingo baixo, 1 respingo alto, 2 só gotas no ar.
"""
import numpy as np

from forge.block.blocks._espuma import L, M, S, VAZIO, chapa

META = dict(name="Bruma da Queda", name_en="Fall Mist", kind="shape", faces=["floor"], on_water=True, sound="wool",
            looks=["baixo", "alto", "gotas"], collision=False, outline="bounds", k=2, quantize="lab", max_colors=12,
            texture=256, animate=dict(frames=8, frametime=2, interpolate=False),
            particles=[
                dict(type="minecraft:cloud", chance=0.08, speed=[0, 0.025, 0], spread=[0.02, 0.01, 0.02], far=True,
                     looks=[0, 1], **{"from": [1, 0, 1], "to": [15, 5, 15]}),
                dict(type="minecraft:splash", chance=0.5, speed=[0, 0, 0], spread=[0.09, 0, 0.09], looks=[0, 1],
                     **{"from": [3, 0, 3], "to": [13, 1, 13]}),
                dict(type="minecraft:splash", chance=0.12, speed=[0, 0, 0], spread=[0.06, 0, 0.06], looks=[2],
                     **{"from": [2, 0, 2], "to": [14, 1, 14]}),
                dict(type="minecraft:cloud", chance=0.02, speed=[0, 0.02, 0], spread=[0.015, 0.005, 0.015], far=True,
                     looks=[2], **{"from": [2, 2, 2], "to": [14, 8, 14]}),
            ],
            sound_loop=dict(id="minecraft:block.water.ambient", volume=0.5, pitch=0.7, every=60),
            desc="Onde a água bate: bruma, respingo e o ronco do rio.")

AGUA = -2                      # o pé das chapas, logo abaixo da superfície (-1,78)

# direção (graus: 0 = leste, 90 = norte) -> (eixo em que a chapa é deitada, sinal, giro do elemento)
DIRECOES = {0: ("x", 1, 0), 45: ("x", 1, 45), 90: ("z", -1, 0), 135: ("x", -1, -45), 180: ("x", -1, 0),
            225: ("x", -1, 45), 270: ("z", 1, 0), 315: ("x", 1, -45), 22: ("x", 1, 22.5), 112: ("z", -1, 22.5),
            202: ("x", -1, 22.5), 292: ("z", 1, 22.5)}


def arco(m, nome, direcao, alcance, alto, atraso, filete=True):
    """Um filete: nasce a 1 px do meio, sobe `alto` px sobre a água e cai a `alcance` px. As gotas correm pelo arco."""
    eixo, sinal, giro = DIRECOES[direcao]
    r0, r1 = 1, 1 + alcance
    topo = AGUA + alto

    def fn(X, Y, Z, fase):
        u = (X if eixo == "x" else Z) * sinal - r0                 # 0 no meio, `alcance` na ponta
        f = int(round(fase * 8)) % 8 / 8.0
        v = np.full(np.shape(u), VAZIO)

        def ponto(t):                                              # t de 0 a 1: sobe depressa, vira e cai
            return t * alcance, AGUA + 0.4 + (alto - 0.4) * (1 - (1 - t * 1.55) ** 2) if t < 0.65 else                 AGUA + 0.4 + (alto - 0.4) * (1 - (2.9 * (t - 0.65)) ** 2)

        def marca(t, tom, raio):
            pu, py = ponto(t)
            return np.where((np.abs(u - pu) <= raio) & (np.abs(Y - py) <= raio), np.maximum(v, tom), v)
        if filete:                                                 # o filete: inteiro no pé, se desfaz antes do alto
            fim = 0.42 + 0.08 * np.sin(2 * np.pi * (f + atraso))
            for t in np.linspace(0.0, fim, 48):
                v = marca(t, L if t < 0.25 else M, 0.55 if t < 0.12 else 0.3)
        for k, raio in ((0.0, 0.55), (0.25, 0.3), (0.5, 0.55), (0.75, 0.3)):    # as gotas: meia volta por ciclo fecha,
            t = (f * 0.5 + atraso + k) % 1.0                                   # porque a de trás tem o mesmo tamanho
            if not filete or t > 0.3:
                v = marca(t, L if t < 0.75 else M, raio)
        return v
    if eixo == "x":
        a, b = sorted((r0 * sinal, r1 * sinal))
        chapa(m, nome, (a, AGUA, 0), (b, topo, 0), fn, pivot=(0, 0, 0), rot=(0, giro, 0))
    else:
        a, b = sorted((r0 * sinal, r1 * sinal))
        chapa(m, nome, (0, AGUA, a), (0, topo, b), fn, pivot=(0, 0, 0), rot=(0, giro, 0))


def fervura(m, lado=12):
    """A água batida no meio: pontos claros que trocam de lugar."""
    r = np.random.default_rng(9)
    quadros = []
    for f in range(8):
        g = np.full((32, 32), VAZIO)
        for _ in range(46):
            x, z = (int(v) for v in np.clip(r.normal(15.5, 4.6, 2), 4, 26))
            tom = L if r.random() < 0.6 else M
            g[z, x:x + int(r.integers(1, 4))] = tom
        quadros.append(g)

    def fn(X, Y, Z, fase):
        f = int(round(fase * 8)) % 8
        return quadros[f][np.floor((Z + 8) * 2).astype(int) % 32, np.floor((X + 8) * 2).astype(int) % 32]
    chapa(m, "fervura", (-lado / 2, -1.7, -lado / 2), (lado / 2, -1.7, lado / 2), fn)


def model(m, face, look):
    if look == 0:
        for i, (d, alcance, alto) in enumerate(((0, 6, 4), (45, 5, 3), (112, 6, 3), (180, 5, 4), (225, 6, 3),
                                                (292, 5, 5), (315, 4, 3))):
            arco(m, f"arco{i}", d, alcance, alto, i * 0.31)
        fervura(m)
    elif look == 1:
        for i, (d, alcance, alto) in enumerate(((22, 6, 9), (90, 4, 7), (135, 6, 5), (202, 5, 8), (270, 6, 6),
                                                (315, 4, 9))):
            arco(m, f"arco{i}", d, alcance, alto, i * 0.41)
        arco(m, "curto0", 0, 5, 4, 0.2)
        arco(m, "curto1", 180, 4, 3, 0.7)
        fervura(m)
    else:
        for i, (d, alcance, alto) in enumerate(((45, 6, 8), (112, 5, 5), (202, 6, 9), (292, 4, 6), (0, 6, 4))):
            arco(m, f"arco{i}", d, alcance, alto, i * 0.23, filete=False)
