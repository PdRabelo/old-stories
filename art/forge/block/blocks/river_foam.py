"""Espuma do Rio: a renda que boia no pé da queda e encosta nas pedras e na margem.

Ideia: bolha é ANEL. A espuma é uma rede de anéis encostados, com a água aparecendo dentro de cada um e entre eles; nunca
ruído. O miolo junta (discos cheios), a beira se solta.

Vai no bloco de ar sobre a água (`on_water`), uma lâmina logo acima da superfície. O monte (look 6) sobe de 3 a 5 px:
três placas em alturas diferentes e duas chapas atravessadas com bolhas empilhadas, para ter volume de lado.

Looks (e para onde olham; a frente é o `facing`):
    0 mancha redonda       o pé da queda
    1 meia mancha          encostada no lado de TRÁS (o oposto do facing): pedra, margem, palafita
    2 quina                no canto de trás, à direita de quem olha de frente
    3 riscos               compridos, no eixo da frente: a corrente, que leva para o facing
    4 bolhas soltas        quase nada
    5 rendada grande       encosta nas quatro beiras; várias com o mesmo facing viram um lençol
    6 monte                o tufo fofo
"""
import numpy as np

from forge.block.blocks._espuma import L, M, S, VAZIO, bolhas, chapa, sorte

META = dict(name="Espuma do Rio", name_en="River Foam", kind="shape", faces=["floor"], on_water=True, sound="wool",
            looks=["mancha", "meia", "quina", "riscos", "soltas", "rendada", "monte"], collision=False, outline="bounds",
            k=2, quantize="lab", max_colors=16, texture=256, animate=dict(frames=8, frametime=9, interpolate=False),
            desc="A espuma que o rio junta e larga devagar.")

Y = -1.7                       # a água parada fica em -1,78


def renda(semente, dentro, n, raios=(1.1, 2.7), folga=0.93):
    """Espalha anéis que se encostam sem se engolir dentro da forma `dentro(x, z) -> 0..1` (1 = o miolo)."""
    r = np.random.default_rng(semente)
    out = []
    for _ in range(3000):
        x, z = r.uniform(-8, 8), r.uniform(-8, 8)
        d = dentro(x, z)
        if d <= 0:
            continue
        raio = r.uniform(*raios) * (0.65 + 0.35 * min(d * 2, 1))
        if all(np.hypot(x - a, z - b) > (raio + c) * folga for a, b, c, _ in out):
            out.append((x, z, raio, False))
            if len(out) == n:
                break
    return out


def disco(cx, cz, raio):
    """Forma redonda de beira torta."""
    def d(x, z):
        ang = np.arctan2(z - cz, x - cx)
        r = raio * (1 + 0.16 * np.sin(3 * ang + 1.0) + 0.1 * np.sin(5 * ang + 2.5))
        return 1 - np.hypot(x - cx, z - cz) / r
    return d


def miolo(semente, dentro, n, limite=0.45):
    """Discos cheios pequenos onde a espuma juntou."""
    r = np.random.default_rng(semente)
    out = []
    for _ in range(3000):
        x, z = r.uniform(-8, 8), r.uniform(-8, 8)
        if dentro(x, z) > limite:
            if all(np.hypot(x - a, z - b) > 2.6 for a, b, _, _ in out):
                out.append((x, z, r.uniform(0.8, 1.4), True))
            if len(out) == n:
                break
    return out


# (forma, anéis, discos cheios, gotas soltas em volta)
MANCHAS = {0: (disco(0.0, 0.0, 8.2), 26, 5, 9), 1: (disco(0.5, 8.0, 10.0), 22, 5, 7), 2: (disco(8.0, 8.0, 12.0), 20, 5, 7)}


def lamina(m, nome, lista, y=Y, periodo=None, anda=0.6, furo=None, lado=16):
    def fn(X, Yy, Z, fase):
        v = bolhas(X, Z, fase, lista, periodo, anda)
        if furo is not None:
            v = np.where(furo(X, Z), v, VAZIO)
        return v
    chapa(m, nome, (-lado / 2, y, -lado / 2), (lado / 2, y, lado / 2), fn)


def gotas(semente, n, dentro=None):
    r = np.random.default_rng(semente)
    out = []
    while len(out) < n:
        x, z = r.uniform(-7.5, 7.5), r.uniform(-7.5, 7.5)
        if dentro is None or -0.5 < dentro(x, z) < 0.1:
            out.append((x, z, float(r.choice((0.4, 0.4, 0.75))), True))
    return out


def riscos(m):
    """Fios compridos na corrente, com bolhas miúdas do lado. Andam para a frente e o ciclo fecha em 16 px."""
    r = np.random.default_rng(41)
    # (x, começo em z, comprimento, meia grossura, amplitude do serpenteio)
    FIOS = ((-5.5, 1, 13, 1.1, 0.6), (-2.0, 9, 9, 0.5, 0.4), (1.5, 3, 14.5, 0.6, 0.8), (3.0, 14, 7, 1.2, 0.5),
            (5.8, 8, 10, 0.5, 0.5), (-3.8, 12, 6, 0.4, 0.3))
    pontos = [(r.uniform(-8, 8), r.uniform(-8, 8), float(r.choice((0.4, 0.9, 1.3))), False) for _ in range(11)]

    def fn(X, Yy, Z, fase):
        z = (Z + 8 + int(round(fase * 8)) % 8 * 2) % 16                 # o desenho vem andando pelo anel de 16 px
        v = bolhas(X, z - 8, 0.0, pontos, 16, 0.0, 0.3)
        for i, (x0, z0, n, meia, amp) in enumerate(FIOS):
            t = ((z - z0) % 16) / n                                     # 0 na cabeça, 1 no fim do rabo
            cx = x0 + amp * np.sin(2 * np.pi * (z / 16.0 * (1 + i % 2) + i * 0.3))
            grosso = meia * np.clip(np.minimum(t * 5, (1 - t) * 1.8), 0.35, 1)
            on = (t <= 1) & (np.abs(X - cx) <= np.maximum(grosso, 0.26))
            v = np.where(on, np.maximum(v, np.where(t < 0.55, L, M)), v)
        return v
    chapa(m, "riscos", (-8, Y, -8), (8, Y, 8), fn)


def tufo(m, nome, z, x0, x1, alto, giro, semente):
    """Chapa em pé atravessada: bolhas empilhadas, de beira arredondada."""
    r = np.random.default_rng(semente)
    meio, raio = (x0 + x1) / 2, (x1 - x0) / 2
    lista = []
    for _ in range(600):
        x, y = r.uniform(x0 + 1, x1 - 1), r.uniform(-1.6, alto - 2.0)
        teto = -2 + (alto + 2) * np.clip(1 - ((x - meio) / raio) ** 2, 0, 1) ** 0.6
        bola = r.uniform(0.9, 1.8)
        if y + bola * 0.6 < teto and all(np.hypot(x - a, y - b) > (bola + c) * 0.7 for a, b, c, _ in lista):
            lista.append((x, y, bola, bool(r.random() < 0.45)))
    lista += [(x, -1.6, 1.3, True) for x in np.arange(x0 + 1.5, x1 - 0.5, 2.0)]     # o pé, fechado

    def fn(X, Yy, Z, fase):
        v = bolhas(X, Yy, fase, lista, None, 0.3, 0.45)
        teto = -2 + (alto + 2) * np.clip(1 - ((X - meio) / raio) ** 2, 0, 1) ** 0.5
        return np.where(Yy < teto + 0.4, v, VAZIO)
    chapa(m, nome, (x0, -2, z), (x1, alto, z), fn, pivot=(meio, 0, z), rot=(0, giro, 0))


def monte(m):
    base = disco(0.0, 0.0, 7.8)
    lamina(m, "base", renda(61, base, 16, (1.3, 2.6)) + miolo(62, base, 7, 0.4) + gotas(63, 7, base))
    for nome, y, cx, cz, raio, sem in (("meio", -0.4, -0.8, 0.8, 5.0, 64), ("alto", 0.9, 1.0, -0.6, 3.2, 66)):
        f = disco(cx, cz, raio)
        lamina(m, nome, renda(sem, f, 9, (1.0, 2.0), 0.7) + miolo(sem + 1, f, 5, 0.35), y=y)
    tufo(m, "tufo0", 0.5, -5.0, 4.0, 3, 22.5, 71)
    tufo(m, "tufo1", -0.5, -3.0, 5.0, 3, -45, 72)
    tufo(m, "tufo2", 3.0, -5.0, 3.0, 2, -22.5, 73)
    tufo(m, "tufo3", -3.0, -2.0, 5.0, 2, 45, 74)


def model(m, face, look):
    if look in MANCHAS:
        forma, n, cheios, soltas = MANCHAS[look]
        lamina(m, "renda", renda(11 + look, forma, n) + miolo(21 + look, forma, cheios) + gotas(31 + look, soltas, forma))
    elif look == 3:
        riscos(m)
    elif look == 4:
        lamina(m, "soltas", [(-4.5, -3.0, 1.6, False), (-2.4, -4.4, 0.6, True), (3.5, 1.0, 2.1, False),
                             (2.0, 3.2, 0.9, False),
                             (5.6, -0.8, 1.0, False), (-1.0, 4.8, 1.0, False), (0.6, 5.6, 0.6, True),
                             (6.2, 6.0, 0.6, True), (-6.0, 2.0, 0.6, True), (1.4, -6.4, 0.6, True)], anda=0.9)
    elif look == 5:
        lamina(m, "renda", renda(51, lambda x, z: 1.0, 34, (1.0, 3.1), 0.9)
               + miolo(52, disco(-3.0, -2.0, 4.0), 3, 0.3) + miolo(53, disco(5.0, 5.0, 3.5), 2, 0.3), periodo=16)
    else:
        monte(m)
