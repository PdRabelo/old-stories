"""Cortina de salgueiro: os ramos compridos que caem da copa dos salgueiros gigantes do Vau e que o jogador atravessa
no primeiro minuto para ver o rio.

Ponto focal: a folha estreita que pende rente ao fio, e a ponta que acende em verde-água (só os brotos do fim).

Cinco cards por bloco (CARDS), cada um num plano e num giro diferente: de nenhum lado todos somem de perfil, e não existe
um X no meio do bloco. Dois deles levam dois fios. Os fios têm largura e densidade próprias (uns cheios, outros ralos).

A emenda. Cada fio cruza y = 0 e y = 16 sempre no mesmo lugar do card (o balanço zera nas bordas). As folhas que
atravessam a borda (`borda`) são as mesmas em toda variante e parte, desenhadas em y e em y + 16: a metade de baixo delas
está no topo do bloco de baixo. O que muda de uma variante para outra fica entre as bordas: balanço, folhas e falhas.
`top` tem mais folha e dois tufos curtos junto da copa. `base` acaba cada fio numa altura; o broto aceso é um card "glow"
estreito, girado 45 graus em relação ao ramo, que sai de trás das últimas folhas verdes.
"""
import numpy as np

from forge.block.blocks._vau import AQUA, STEM
from forge.core import Paint

META = dict(name="Cortina de Salgueiro", name_en="Willow Curtain", kind="pillar", variants=3, collision=False,
            sound="grass", light_parts={"base": 9, "single": 9}, k=2)

# x, z, plano, giro em y, largura (px), fios: (posição no card, tom, abertura das folhas, passo entre folhas)
CARDS = [
    (-3.5, -3.0, "z", 22.5, 10, [(-2.7, 0.1, 1.0, 1.0), (2.8, 0.8, 0.8, 1.15)]),
    (-3.0, 5.0, "z", -45.0, 6, [(0.0, -0.6, 1.15, 0.9)]),
    (2.5, -6.0, "z", -22.5, 5, [(0.0, 0.7, 0.9, 1.1)]),
    (2.5, 1.0, "x", 22.5, 6, [(0.0, -0.3, 1.2, 0.95)]),
    (6.0, 3.0, "x", -22.5, 9, [(-2.6, 0.4, 0.75, 1.2), (2.3, -0.5, 0.9, 1.0)]),
]
FIOS = [(c, f) for c, card in enumerate(CARDS) for f in range(len(card[5]))]
# onde cada fio acaba na base, por variante, na ordem de FIOS
PONTAS = [(0.5, 7.0, 4.0, 9.5, 1.5, 5.5, 3.0), (6.0, 1.0, 9.0, 2.5, 5.0, 0.5, 8.0), (3.5, 10.0, 1.0, 5.5, 8.0, 2.0, 0.5)]
# o verde da folha de carvalho tingida pelo clima da várzea (#9cc650): a cortina tem que sair da copa, não de outra árvore
LEAF = [(46, 60, 25), (64, 82, 34), (84, 108, 44), (106, 136, 56), (130, 162, 72)]
LEAF_YOUNG = [(66, 86, 38), (90, 118, 50), (114, 148, 64), (142, 178, 84), (176, 206, 112)]
R_LEAF, R_YOUNG, R_STEM, R_AQUA = (np.array(r, float) for r in (LEAF, LEAF_YOUNG, STEM, AQUA))


class Folhagem:
    """O desenho de um card numa grade de texels: colunas = largura do card, linhas = y de 0 a 16 (0 embaixo)."""

    def __init__(self, k, w):
        self.k = k
        self.rgb = np.zeros((16 * k, w * k, 3))
        self.a = np.zeros((16 * k, w * k), bool)
        yy, xx = np.mgrid[0:16 * k, 0:w * k]
        self.x, self.y = (xx + 0.5) / k - w / 2, (yy + 0.5) / k

    def pinta(self, mask, rampa, i):
        i = np.clip(np.round(np.broadcast_to(i, mask.shape)), 0, len(rampa) - 1).astype(int)
        self.rgb[mask] = rampa[i[mask]]
        self.a |= mask

    def fio(self, centro, tom, y0=0.0):
        d = np.abs(self.x - 0.01 - centro(self.y))
        self.pinta((d <= 0.5 / self.k) & (self.y >= y0), R_STEM, 1.0 + tom * 0.6)

    def folha(self, x0, y0, lado, comp, abre, tom, rampa=R_LEAF, gorda=1.0, vivo=0.9):
        """Folha de salgueiro: sai do fio, abre `abre` px para o lado e cai quase a prumo, com a ponta fina."""
        t = np.linspace(0, 1, 30)
        cx = x0 + lado * abre * (1 - (1 - t) ** 2.6)
        cy = y0 - comp * (0.45 * t + 0.55 * t ** 1.3)
        d2 = (self.x[..., None] - cx) ** 2 + (self.y[..., None] - cy) ** 2
        j = d2.argmin(-1)
        d, tt = np.sqrt(d2.min(-1)), t[j]
        meia = (0.26 + 0.27 * np.sin(np.pi * tt ** 0.9)) * gorda * (2 / self.k) ** 0.5
        # tom chapado por folha, escuro no pé e claro na ponta: é o que separa uma folha da outra
        self.pinta(d <= meia, rampa, tom + vivo * np.where(tt < 0.28, -0.7, np.where(tt > 0.72, 1, 0)))


def _borda(n, abre, tom):
    """As folhas do fio n que cruzam a borda: iguais em toda variante e parte."""
    r = np.random.default_rng([91, n])
    s = r.choice((-1, 1))
    return [(r.uniform(2.6, 3.8), s, r.uniform(4.6, 5.8), abre * r.uniform(1.6, 2.2), tom + r.uniform(1.7, 2.4)),
            (r.uniform(0.4, 1.8), -s, r.uniform(4.6, 5.8), abre * r.uniform(1.6, 2.2), tom + r.uniform(1.7, 2.4))]


def _fio(f, n, part, variant):
    """Desenha o fio n no card dele. Devolve (posição no card, altura da ponta)."""
    c, i = FIOS[n]
    u, tom, abre, passo = CARDS[c][5][i]
    rng = np.random.default_rng([n, variant, {"middle": 0, "top": 1, "base": 2, "single": 3}[part], 11])
    topo, base = part in ("top", "single"), part in ("base", "single")
    fim = PONTAS[variant][n] if base else 0.0
    amp = rng.uniform(0.3, 0.8) * rng.choice((-1, 1))

    def centro(y):
        return u + amp * np.sin(np.pi * np.clip((np.asarray(y) - 3.0) / 10.0, 0, 1)) ** 2
    f.fio(centro, tom, fim + 2.0 if base else 0.0)
    lista = []
    y, lado = (fim + 5.2 if base else 5.2), rng.choice((-1, 1))
    while y < (16.4 if topo else 15.0):                         # alternas: uma de cada lado, nunca em V
        if topo or rng.random() > 0.08:
            comp = min(rng.uniform(4.4, 6.0), y - fim - (2.2 if base else 0.9))
            fino = min(1.0, 0.55 + (y - fim) * 0.05) if base else 1.0       # o ramo afina para a ponta
            nova = rng.random() < (0.45 if base and y < fim + 7 else 0.12)
            lista.append((float(centro(y)), y, lado, comp, abre * fino * rng.uniform(1.6, 2.3), tom + rng.uniform(1.6, 2.4),
                          R_YOUNG if nova else R_LEAF))
        y += passo * rng.uniform(1.8, 2.7) * (0.75 if topo else 1.0)
        lado = -lado if rng.random() < 0.85 else lado
    for y0, s, comp, ab, t in _borda(n, abre, tom):
        if not base:
            lista.append((u, y0, s, comp, ab, t))
        if not topo:
            lista.append((u, y0 + 16, s, comp, ab, t))
    for a in sorted(lista, key=lambda a: a[1]):                 # a folha de cima cobre a de baixo
        f.folha(*a)
    return u, fim


def _broto(k, n):
    """O fim do fio, 3 px de largura: duas folhas novas e finas, a do meio mais comprida, a claridade na pontinha."""
    f = Folhagem(k, 3)
    s = 1 if n % 2 else -1
    f.folha(0.0, 4.6, s, 3.0, 0.85, 1.0, R_AQUA, 0.7, 0.8)
    f.folha(0.0, 4.6, -s, 4.5, 0.3, 1.8, R_AQUA, 0.9, 1.0)
    return f


def _tufo(k, v, lado):
    """Folhas curtas da própria copa, que escondem de onde os fios saem."""
    f = Folhagem(k, 14)
    r = np.random.default_rng([v, lado, 5])
    lista = [(x + r.uniform(-0.6, 0.6), 16.8 - r.uniform(0, 2.4), r.choice((-1, 1)), r.uniform(3.4, 7.0),
              r.uniform(0.5, 1.6), r.uniform(0.8, 2.2)) for x in np.arange(-5.4, 5.8, 1.25)]
    for a in sorted(lista, key=lambda a: a[1]):
        f.folha(*a, R_LEAF, 1.15)
    return f


def _tinta(f, eixo, y0=0.0):
    def fn(c):
        lo = c["cube"].frm[0 if eixo == "z" else 2]
        iu = np.floor((c["X" if eixo == "z" else "Z"] - lo) * f.k + 1e-6).astype(int)
        iy = np.floor((c["Y"] - y0) * f.k + 1e-6).astype(int)
        iu, iy = np.clip(iu, 0, f.a.shape[1] - 1), np.clip(iy, 0, f.a.shape[0] - 1)
        return Paint(rgb=f.rgb[iy, iu], alpha=f.a[iy, iu].astype(float))
    fn._face = True
    return fn


def _card(m, nome, x, z, eixo, giro, w, y0, y1, tinta, tags=()):
    a, b = ((x - w / 2, y0, z), (x + w / 2, y1, z)) if eixo == "z" else ((x, y0, z - w / 2), (x, y1, z + w / 2))
    m.box("root", nome, a, b, tinta, pivot=(x, 8, z), rot=(0, giro, 0), tags=tags)


def model(m, part, variant):
    k, n = m.k, 0
    for c, (x, z, eixo, giro, w, fios) in enumerate(CARDS):
        f = Folhagem(k, w)
        pontas = []
        for _ in fios:
            pontas.append((n, *_fio(f, n, part, variant)))
            n += 1
        chao = 0
        if part in ("base", "single"):
            chao = min(p[2] for p in pontas)
            g = np.radians(giro)
            for q, u, fim in pontas:                            # o broto, no lugar do fio depois do giro do card
                bx, bz = (x + u * np.cos(g), z - u * np.sin(g)) if eixo == "z" else (x + u * np.sin(g), z + u * np.cos(g))
                fim = round(fim * k) / k
                _card(m, f"broto{q}", bx, bz, eixo, giro + (45 if giro <= 0 else -45), 3, fim, fim + 5,
                      _tinta(_broto(k, q), eixo, fim), ("glow",))
        _card(m, f"ramo{c}", x, z, eixo, giro, w, round(chao * k) / k, 16, _tinta(f, eixo))
    if part in ("top", "single"):
        _card(m, "tufo0", -0.5, 1.0, "z", 45, 14, 8, 16, _tinta(_tufo(k, variant, 0), "z"))
        _card(m, "tufo1", 0.5, -1.0, "z", -22.5, 14, 8, 16, _tinta(_tufo(k, variant, 1), "z"))
