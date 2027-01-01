"""Pétalas na água (Vau): o que o salgueiro e o lírio soltaram, levado pela água e encostado em punhados.

Ideia: a correnteza desenha. Cada item aponta para onde a água vai (arcos e redemoinhos, com desvio), e o vazio entre
os punhados é parte da peça. Os itens passam da borda do quadrado, para dois blocos vizinhos não virarem ladrilho.

Como é feita:
  folha    chapa deitada em fuso, num arco só, com a nervura clara (um texel na ponta, três no meio);
  pétala   chapa deitada desenhada texel a texel (estreita no pé, chanfrada na ponta) com um lado levantado meio pixel;
  altura   cada item numa altura própria, entre 1,75 e 1,4 px abaixo do pé do bloco (a lâmina d'água), sem piscar.

Looks (propriedade `look`): 0 soltas, 1 punhado, 2 pétalas, 3 rastro, 4 roda, 5 remanso.
"""
import math

import numpy as np

from forge.core import Paint

META = dict(name="Pétalas na Água", name_en="Floating Petals", kind="shape", faces=["floor"], k=2, on_water=True,
            looks=["soltas", "punhado", "petalas", "rastro", "roda", "remanso"], sound="grass", collision=False,
            outline="bounds", quantize="lab", max_colors=32, texture=256,
            desc="Folhas de salgueiro e pétalas que a água juntou.")

# (corpo, beira sombreada, nervura): verdes de salgueiro e duas já amareladas
FOLHAS = [
    ((106, 136, 56), (84, 108, 44), (154, 176, 90)),
    ((130, 162, 72), (100, 130, 54), (172, 192, 104)),
    ((150, 140, 66), (122, 112, 52), (190, 178, 98)),
    ((176, 158, 80), (142, 124, 60), (206, 190, 112)),
]
# (pé, meio, ponta, borda levantada)
PETALAS = [
    ((238, 212, 214), (226, 180, 192), (204, 146, 166), (230, 190, 200)),
    ((234, 212, 212), (228, 196, 202), (212, 160, 178), (238, 216, 216)),
    ((226, 180, 192), (204, 146, 166), (176, 112, 134), (214, 160, 178)),
]

Y0, DY = -1.74, 0.014


def _vira(x, z, theta):
    """Direção em graus (0 = leste, anti-horário) -> (quadrante, giro que sobra entre -45 e 45, vetor do eixo)."""
    q = int(math.floor((theta + 45.0) / 90.0))
    giro = theta - 90.0 * q
    q %= 4
    frente = [(1, 0), (0, -1), (-1, 0), (0, 1)][q]
    return q, giro, frente


def _caixa(m, nome, x, z, y, theta, u0, u1, v0, v1, alto, pintura):
    """Caixa no referencial do item: u ao longo da direção, v para um lado, girada em torno de (x, z)."""
    q, giro, (fx, fz) = _vira(x, z, theta)
    lx, lz = -fz, fx                                          # o lado (+v)
    cantos = [(x + fx * u + lx * v, z + fz * u + lz * v) for u in (u0, u1) for v in (v0, v1)]
    xs, zs = [c[0] for c in cantos], [c[1] for c in cantos]

    def fn(c):
        dx = np.asarray(c["X"], float) - x
        dz = np.asarray(c["Z"], float) - z
        rgb, alfa = pintura(dx * fx + dz * fz, dx * lx + dz * lz)
        return Paint(rgb=rgb, alpha=alfa)
    fn._face = True
    kw = dict(pivot=(x, y, z), rot=(0.0, giro, 0.0)) if abs(giro) > 1e-6 else {}
    m.box("root", nome, (min(xs), y, min(zs)), (max(xs), y + alto, max(zs)), fn, tags=("noshade",), **kw)


# a pétala, texel a texel: do pé (em cima) à ponta chanfrada. 1 claro, 2 meio, 3 rosado
PETALA = ("..11..",
          ".1122.",
          "112223",
          "122233",
          "122333",
          ".3..3.")


def folha(m, nome, x, z, y, theta, comp, curva, tom):
    """Fuso fino de `comp` px: um texel nas pontas, três no meio, num arco só."""
    corpo, beira, nervura = (np.array(c, float) for c in FOLHAS[tom])
    n = comp * 2
    rgb = np.zeros((n, 4, 3))
    a = np.zeros((n, 4), bool)
    antes = None
    for i in range(n):
        t = (i + 0.5) / n
        r = 1 + (1 if 0.28 < t < 0.74 else 0)                    # a fileira da nervura: sobe no meio, o arco
        if curva < 0:
            r = 3 - r
        a[i, r], rgb[i, r] = True, nervura if 0.16 < t < 0.8 else corpo
        if antes is not None and antes != r:                     # o degrau se apoia de lado: girada, não vira tracejado
            a[i, antes], rgb[i, antes] = True, corpo
        antes = r
        if 0.3 < t < 0.76:                                      # só depois do degrau, senão sobra um espinho
            a[i, r - 1], rgb[i, r - 1] = True, corpo
        if 0.34 < t < 0.68:
            a[i, r + 1], rgb[i, r + 1] = True, beira

    def pintura(u, v):
        i = np.clip(np.floor((u + comp / 2) * 2 + 1e-6).astype(int), 0, n - 1)
        j = np.clip(np.floor((v + 1.0) * 2 + 1e-6).astype(int), 0, 3)
        return rgb[i, j], a[i, j].astype(float)
    _caixa(m, nome, x, z, y, theta, -comp / 2, comp / 2, -1.0, 1.0, 0.0, pintura)


def petala(m, nome, x, z, y, theta, tom, dobra=1):
    """Concha de 3 x 3 px, com a ponta chanfrada. `dobra` = para que lado a borda sobe."""
    pe, mio, ponta, borda = (np.array(c, float) for c in PETALAS[tom])
    desenho = np.array([[int(ch) if ch != "." else 0 for ch in (linha if dobra > 0 else linha[::-1])]
                        for linha in PETALA])
    cores = np.array([pe, pe, mio, ponta])

    def pintura(u, v):
        i = np.clip(np.floor((u + 1.5) * 2 + 1e-6).astype(int), 0, 5)
        j = np.clip(np.floor((v + 1.5) * 2 + 1e-6).astype(int), 0, 5)
        k = desenho[i, j]
        return cores[k], (k > 0).astype(float)
    _caixa(m, nome, x, z, y, theta, -1.5, 1.5, -1.5, 1.5, 0.0, pintura)

    def liso(u, v):
        return np.broadcast_to(borda, u.shape + (3,)), np.ones(u.shape)
    v = 1.25 * dobra
    _caixa(m, f"{nome}_lado", x, z, y, theta, -0.5, 1.0, v, v, 0.5, liso)               # a beira levantada


# ============================================================================ os punhados
# folha: ("f", x, z, direção, comprimento, curva, tom) | pétala: ("p", x, z, direção, tom, lado da borda)
LOOKS = (
    # soltas
    [("f", 4.5, 5.5, 22.5, 7, 0.6, 1), ("f", 11.5, 11.0, 157.5, 6, -0.5, 3), ("p", 13.0, 8.0, 112.5, 0, 1)],
    # punhado
    [("f", 5.0, 9.0, 45, 7, 0.7, 0), ("f", 7.5, 11.5, 0, 6, -0.5, 1), ("f", 3.0, 12.0, 112.5, 5, 0.4, 2),
     ("f", 9.0, 7.0, 67.5, 6, -0.6, 3), ("p", 6.5, 10.0, 157.5, 0, 1), ("p", 9.5, 10.0, 292.5, 1, -1),
     ("p", 5.0, 6.5, 225, 2, 1), ("p", 14.5, 2.5, 337.5, 1, 1)],
    # pétalas
    [("p", 10.0, 4.0, 45, 0, 1), ("p", 12.5, 5.5, 292.5, 1, -1), ("p", 9.0, 7.0, 180, 0, -1),
     ("p", 3.5, 11.5, 112.5, 2, 1), ("p", 5.5, 13.5, 22.5, 0, 1), ("p", 16.0, 13.0, 247.5, 1, 1),
     ("p", 0.0, 2.0, 337.5, 0, -1), ("f", 11.0, 12.0, 45, 6, 0.5, 0)],
    # rastro: a linha da correnteza, do sudoeste para o nordeste
    [("f", -2.5, 14.0, 22.5, 6, 0.5, 2), ("p", 1.0, 12.5, 67.5, 2, 1), ("f", 3.5, 10.5, 45, 7, -0.6, 0),
     ("p", 5.0, 12.5, 337.5, 0, -1), ("p", 7.0, 9.5, 22.5, 1, 1), ("f", 9.5, 8.0, 0, 6, 0.6, 1),
     ("f", 12.0, 7.5, 45, 5, -0.4, 3), ("p", 13.0, 5.0, 112.5, 0, 1), ("f", 17.0, 4.5, 22.5, 7, 0.7, 0),
     ("p", 19.0, 2.0, 270, 1, -1), ("p", 11.0, 12.5, 202.5, 0, 1)],
    # roda: uma espiral que enrola para dentro, aos bocados
    [("f", 16.5, 12.5, 225, 7, 0.9, 1), ("p", 15.0, 14.0, 202.5, 0, 1), ("f", 11.0, 16.0, 180, 6, -0.6, 0),
     ("p", 3.0, 13.5, 135, 1, -1), ("f", 2.0, 11.5, 112.5, 7, -0.9, 2), ("p", 0.5, 10.5, 90, 2, 1),
     ("p", 2.5, 9.0, 67.5, 0, 1), ("f", 2.0, 4.5, 67.5, 6, -0.8, 0), ("f", 4.5, 2.0, 22.5, 5, -0.7, 3),
     ("p", 6.5, 1.5, 337.5, 1, 1), ("f", 12.5, 3.5, 315, 6, -0.9, 1), ("p", 13.5, 6.5, 270, 0, -1),
     ("f", 12.5, 9.0, 247.5, 5, -0.6, 0), ("p", 10.5, 10.0, 202.5, 2, 1), ("p", 9.0, 10.5, 157.5, 1, -1)],
    # remanso: três montes apertados, um deles saindo do quadrado, e água aberta entre eles
    [("f", 1.0, 2.0, 22.5, 7, 0.7, 0), ("f", 2.5, 3.5, 67.5, 6, -0.6, 1), ("p", 0.0, 4.0, 202.5, 0, 1),
     ("p", 3.5, 1.5, 315, 1, -1), ("f", -1.0, 1.0, 157.5, 5, 0.5, 2), ("p", 1.5, 0.0, 90, 2, 1),
     ("p", 4.0, 4.5, 45, 0, -1), ("f", -2.0, 3.5, 112.5, 6, 0.6, 3),
     ("f", 12.0, 11.5, 337.5, 7, -0.8, 1), ("f", 13.5, 13.0, 45, 6, 0.6, 3), ("p", 11.0, 13.5, 112.5, 0, 1),
     ("p", 14.5, 11.0, 247.5, 1, 1), ("p", 12.5, 15.0, 0, 0, -1), ("f", 10.0, 14.0, 22.5, 6, 0.6, 0),
     ("p", 15.5, 13.5, 157.5, 2, -1), ("p", 13.0, 12.0, 292.5, 1, 1), ("f", 11.5, 15.5, 180, 5, -0.5, 2),
     ("f", 16.5, -1.0, 112.5, 6, 0.6, 0), ("p", 18.0, 0.5, 45, 0, 1), ("p", 16.0, 1.5, 225, 2, -1),
     # os perdidos
     ("f", 7.5, 7.5, 45, 5, 0.4, 3), ("p", 3.0, 17.5, 22.5, 0, -1), ("p", 20.0, 8.0, 135, 1, 1)],
)


def model(m, face, look):
    for i, it in enumerate(LOOKS[look]):
        y = Y0 + DY * i
        it = (it[0], it[1] - 8.0, it[2] - 8.0, *it[3:])         # a lista é em px do bloco; o modelo tem o meio em (0, 0)
        if it[0] == "f":
            _, x, z, theta, comp, curva, tom = it
            folha(m, f"f{i}", x, z, y, theta, comp, curva, tom)
        else:
            _, x, z, theta, tom, dobra = it
            petala(m, f"p{i}", x, z, y, theta, tom, dobra)
