"""Raiz pendente: as raízes finas que descem das raízes em arco dos salgueiros e de baixo das casas do Vau, até a água.

Ponto focal: a forquilha, onde uma raiz grossa vira duas. É madeira: caixas com quina, curvas secas de 22,5 graus, nó na
forquilha, casca rachada ao comprido. A corda é uma trança só; a cortina é folha; isto é galho que se divide.

A emenda. CRUZA são as cinco raízes que passam por y = 0 e y = 16, sempre no mesmo lugar, com a mesma grossura e a prumo:
iguais em toda variante e parte. Entre as bordas cada variante
faz outro caminho, com a curva, o nó e os filhos em outra altura.
`top` nasce de três tocos grossos que se abrem nas cinco; `base` afina cada uma e acaba em alturas diferentes. `single`
não emenda com nada: cada variante tem as suas raízes, em outro lugar do teto (SOZINHA).
"""
import numpy as np

from forge.core import Paint, hash01 as _hash01

META = dict(name="Raiz Pendente", name_en="Hanging Root", kind="pillar", variants=3, collision=False, waterlog=True,
            sound="wood", k=2, texture=128)

# casca parda acinzentada, do escuro (molhada) ao claro
BARK = np.array([(39, 32, 28), (57, 47, 40), (78, 65, 54), (101, 86, 71), (125, 109, 90), (149, 133, 111)], float)
MOSS = np.array([(58, 68, 40), (80, 91, 52), (105, 115, 68)], float)
hash01 = np.vectorize(_hash01, otypes=[float], excluded={"seed"})
SEN, TAN = np.sin(np.radians(22.5)), np.tan(np.radians(22.5))

# x, z, grossura de cada raiz na borda do bloco
CRUZA = [(-4.0, -1.5, 1.5), (2.5, 3.5, 1.5), (0.5, -4.5, 1.0), (4.5, -3.5, 1.0), (-2.0, 4.5, 0.5)]


def casca(tom, desce, seed):
    """tom(y) -> posição na rampa; musgo no lado de cima das partes inclinadas."""
    def fn(c):
        X, Y, Z = (np.asarray(c[i], float) for i in "XYZ")
        n = np.asarray(c["n"], float)
        wy = np.asarray(c["wy"], float)
        lo = c["cube"].frm
        face = c["face"]
        if face in ("up", "down"):
            i = np.full(X.shape, 1.0)
        else:
            u = np.floor(((X - lo[0]) if face in ("north", "south") else (Z - lo[2])) * 2 + 1e-6)
            fid = "nsew".index(face[0])
            col = hash01(u, fid, seed)                      # a racha corre ao comprido: um tom por coluna
            trecho = np.floor((wy + 16 * col) / 3.2) % 5
            i = tom(wy) + np.where(col < 0.3, -1.0, np.where(col > 0.75, 0.8, 0.0))
            i = i + np.where(hash01(u + 7 * fid, trecho, seed + 3) > 0.72, -0.9, 0.0)
        rgb = BARK[np.clip(np.round(i), 0, 5).astype(int)]
        if desce and n[1] > 0.2 and face not in ("up", "down"):
            alto = np.floor(wy * 2) / 2
            mancha = hash01(np.floor((alto + u) / 2.5), seed, 5)        # tufo em diagonal, com um texel roído na beira
            tem = (mancha < desce) & (hash01(np.floor(alto * 2), u, seed) > 0.22)
            h = hash01(np.floor(alto), u, 9)
            rgb = np.where(tem[..., None], MOSS[np.where(h < 0.35, 0, np.where(h < 0.8, 1, 2))], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def radicula(seed, w, h, tom):
    """Card de radículas: um fio que desce em zigue-zague curto e solta dois ou três filhos mais curtos."""
    W, H = int(w * 2), int(h * 2)
    a = np.zeros((H, W), bool)
    r = np.random.default_rng([seed, 77])

    def fio(x, y, comp, rumo, salto):
        """Desce `comp` texels e dá um passo para o lado a cada `salto`."""
        for j in range(comp):
            if j % salto == salto - 1:
                if 0 <= x < W and 0 <= y < H:
                    a[y, x] = True                            # o canto do passo, para o fio não se partir
                x += rumo
            if not (0 <= y < H and 0 <= x < W):
                return
            a[y, x] = True
            y -= 1
    c, s = W // 2, int(r.choice((-1, 1)))
    fio(c, H - 1, H, s, 5)
    fio(c - s, H - 2 - int(H * 0.15), int(H * 0.6), -s, 4)
    fio(c + s, H - 1 - int(H * 0.45), int(H * 0.45), s, 3)

    def fn(k):
        lo, hi = k["cube"].frm, k["cube"].to
        p, q = ("X", 0) if hi[0] > lo[0] else ("Z", 2)
        iu = np.clip(np.floor((np.asarray(k[p]) - lo[q]) * 2 + 1e-6).astype(int), 0, W - 1)
        iy = np.clip(np.floor((np.asarray(k["Y"]) - lo[1]) * 2 + 1e-6).astype(int), 0, H - 1)
        t = tom + np.where(iy > H * 0.4, 0.0, 0.7)          # a pontinha nova é mais clara
        return Paint(rgb=BARK[np.clip(np.round(t), 0, 5).astype(int)], alpha=a[iy, iu].astype(float))
    fn._face = True
    return fn


class Raiz:
    """Desce de um ponto em trechos a prumo ou inclinados 22,5 graus; `p` é onde ela está."""

    def __init__(self, m, nome, p, w, tom, musgo=0.5):
        self.m, self.nome, self.p, self.w, self.tom, self.musgo = m, nome, np.array(p, float), w, tom, musgo
        self.n, self.seed, self.reta = 0, sum(map(ord, nome)) % 97, None

    def _caixa(self, w, y0, y1, rot=(0, 0, 0), dim=0.0):
        x, y, z = self.p
        self.m.box("root", f"{self.nome}{self.n}", (x - w / 2, y0, z - w / 2), (x + w / 2, y1, z + w / 2),
                   casca(lambda q: self.tom(q) - dim, self.musgo if w >= 1 else 0, self.seed), pivot=(x, y, z), rot=rot)
        self.n += 1
        self.reta = None

    def prumo(self, L):
        """L pode ser quebrado: a caixa sobe até 0,5 px para dentro da de cima, e a ponta de baixo fica exata."""
        if L < 1e-3:
            return
        y0, topo = self.p[1] - L, self.p[1]
        if self.reta and self.reta[0] == self.w:               # dois trechos a prumo seguidos são uma caixa só
            self.m.cubes.pop()
            topo = self.reta[1]
        self._caixa(self.w, y0, y0 + np.ceil((topo - y0) * 2 - 1e-6) / 2)
        self.reta = (self.w, topo)
        self.p[1] = y0

    def lado(self, eixo, d):
        L, sobra = abs(d) / SEN, self.w * 0.2
        T = np.ceil((L + 2 * sobra) * 2 - 1e-6) / 2
        topo = self.p[1] + (T - L) / 2
        g = 22.5 * np.sign(d)
        self._caixa(self.w, topo - T, topo, (0, 0, g) if eixo == "x" else (-g, 0, 0))
        self.p += (d, -abs(d) / TAN, 0) if eixo == "x" else (0, -abs(d) / TAN, d)

    def no(self, w, h=2.0):
        """O nó da forquilha: a madeira engrossa, do mesmo tom."""
        self._caixa(w, self.p[1] - h / 2, self.p[1] + h / 2)

    def sapopema(self, eixo, lado, comp=2.5):
        """Raiz curta que escora o toco no teto, inclinada."""
        x, y, z = self.p
        d = lado * comp * SEN
        q = Raiz(self.m, self.nome + "e" + str(self.n), (x + d * (eixo == "x"), 16.0, z + d * (eixo == "z")), 1.5, self.tom, 0.8)
        g = -22.5 * lado
        q._caixa(1.5, 16 - comp, 16.0, (0, 0, g) if eixo == "x" else (-g, 0, 0))
        self.n += 1

    def filho(self, eixo, d, comp, w=0.5, barba=None):
        """Raiz fina que sai daqui, abre para o lado (para dentro, se a borda do bloco está perto) e pende."""
        q = self.p[0 if eixo == "x" else 2]
        if abs(q) > 2.5:
            d = -np.sign(q) * abs(d)
        if self.p[1] - abs(d) / TAN < 1.0:                     # nada pende para fora do bloco: quebraria a emenda
            return None
        self.reta = None
        f = Raiz(self.m, self.nome + "f" + str(self.n), self.p, w, self.tom, self.musgo)
        f.lado(eixo, d)
        comp = min(comp, f.p[1] - 0.5)
        if w >= 1 and comp > 1:                                # a grossa afina antes de acabar
            f.prumo(comp * 0.4)
            f.w, comp = 0.5, comp * 0.6
        f.prumo(comp)
        if barba:
            f.barba(*barba)
        return f

    def barba(self, w, h, giro=45):
        """Radículas num card que desce a partir daqui."""
        x, y, z = self.p
        y = min(16.0, y + 0.5)
        h = min(h, np.floor(y * 2) / 2)
        if h < 2:
            return
        self.m.card("root", f"{self.nome}r{self.n}", (x - w / 2, y - h, z), (x + w / 2, y, z),
                    radicula(self.seed + self.n, w, h, float(self.tom(y - h / 2)) - 0.2), pivot=(x, y, z), rot=(0, giro, 0))
        self.n += 1


def passos(rng, dx, dz, folga, amp=1.5):
    """Passos laterais que somam (dx, dz) e cabem em `folga` px de queda."""
    if abs(dx) + abs(dz) > 0.1:
        p = [("x", dx * 0.5), ("z", dz), ("x", dx * 0.5)] if abs(dx) > abs(dz) else [("z", dz * 0.5), ("x", dx), ("z", dz * 0.5)]
        return [(e, d) for e, d in p if abs(d) > 0.2]
    a = amp * rng.uniform(0.8, 1.15) * rng.choice((-1, 1))
    b = amp * rng.uniform(0.6, 0.9) * rng.choice((-1, 1))
    p, q = ("x", "z") if rng.random() < 0.5 else ("z", "x")
    longo = [(p, a), (q, b), (p, -a), (q, -b)]
    return longo if 2 * (abs(a) + abs(b)) / TAN <= folga and rng.random() < 0.5 else [(p, a), (p, -a)]


def percorre(r, ps, ate, rng, prumo=1.5, no_joelho=None, fim=1.5):
    """Faz os passos e chega a prumo em `ate`. no_joelho(i, raiz): chamado depois do passo i (filhos, nó, afinar)."""
    livre = r.p[1] - ate - sum(abs(d) for _, d in ps) / TAN - prumo - fim
    assert livre > -1e-6, f"{r.nome}: o caminho não cabe ({livre:.2f})"
    cedo, meio = livre * rng.dirichlet((1, 1.4, 1))[:2] if livre > 1 else (0, 0)     # a folga cai em lugares sorteados
    onde = rng.integers(1, len(ps)) if len(ps) > 1 else 0
    r.prumo(prumo + (cedo if prumo else 0))
    for i, (e, d) in enumerate(ps):
        if i == onde and meio:
            r.prumo(meio)
        r.lado(e, d)
        if no_joelho:
            no_joelho(i, r)
    r.prumo(r.p[1] - ate)


# onde cada raiz acaba na base, por variante
PONTAS = [(1.5, 6.0, 8.5, 3.5, 10.0), (5.5, 2.0, 4.0, 9.0, 7.0), (3.0, 8.0, 1.5, 6.0, 9.5)]
# os tocos junto do teto: x, z, altura da forquilha, raízes que saem dele
TOCOS = [(-2.0, -3.0, 3.5, (0, 2)), (3.5, 0.0, 2.0, (1, 3)), (-2.0, 4.0, 0.0, (4,))]


def _afina(r, fim, rng, n):
    """Da borda de cima (ou da forquilha) até a ponta: afina, solta um filho e acaba em radículas."""
    w0, y0 = r.w, r.p[1]
    alt = y0 - fim
    fino = rng.choice((-1, 1), 2)
    d1 = min(1.3, alt * 0.1)
    r.prumo(max(1.5, alt * 0.18))
    r.lado("xz"[n % 2], d1 * fino[0])
    if w0 >= 1:
        r.w = max(0.5, w0 - 0.5)
        r.filho("zx"[n % 2], 1.2 * fino[1], max(0.0, alt * rng.uniform(0.12, 0.3)))
        r.prumo(alt * 0.22)
        if w0 > 1 and alt > 7:
            r.w = 0.5
            r.lado("zx"[n % 2], -d1 * fino[1])
    if r.p[1] - fim > 0.5:
        r.prumo(r.p[1] - fim)
    if n != 4:
        r.barba(4 if w0 > 1 else 3, 6.0 if w0 > 1 else 5.0, 45 if n % 2 else -45)


def model(m, part, variant):
    rng = np.random.default_rng([variant, {"middle": 0, "top": 1, "base": 2, "single": 3}[part], 41])
    if part == "middle":
        tom = lambda y: 2.8 + 0 * y                                     # noqa: E731
        for i, (x, z, w) in enumerate(CRUZA):
            r = Raiz(m, "abcde"[i], (x, 16, z), w, tom)

            def joelho(k, r, i=i):
                if k == 0 and i in (0, 1):
                    if i == variant % 2:
                        r.no(2.0)
                    r.filho("z" if ps[0][0] == "x" else "x",
                            rng.choice((-1.5, 1.5)), min(rng.uniform(1.5, 4.0), max(0.0, r.p[1] - 4.5)), w=1.0 if i == variant % 2 else 0.5, barba=(3, 5.0))
                elif k == 1 and i in (2 + variant % 2,):
                    r.filho(ps[0][0], -np.sign(ps[0][1]) * 1.2, 2.0)
            ps = passos(rng, 0, 0, 12.5, (0.6, 1.9)[(i + variant) % 2] if w > 1 else 1.0)
            percorre(r, ps, 0.0, rng, no_joelho=joelho)
        return
    if part == "base":
        tom = lambda y: 1.0 + 1.8 * np.clip(y / 13, 0, 1)               # noqa: E731
        for i, (x, z, w) in enumerate(CRUZA):
            _afina(Raiz(m, "abcde"[i], (x, 16, z), w, tom, 0.25), PONTAS[variant][i], rng, i)
        return
    if part == "single":
        return _sozinha(m, variant)
    tom = lambda y: 2.8 + 0.6 * np.clip((y - 2) / 13, 0, 1)             # noqa: E731
    for t, (x, z, garfo, filhas) in enumerate(TOCOS):
        toco = Raiz(m, "stu"[t], (x, 16, z), 2.0 if len(filhas) > 1 else 1.0, tom, 0.8)
        if len(filhas) > 1:
            toco.sapopema("zx"[t], 1, garfo)
            toco.sapopema("xz"[t], (-1, 1)[t], garfo + 0.5)
            toco.prumo(garfo)
        for i in filhas:
            x1, z1, w = CRUZA[i]
            r = Raiz(m, "abcde"[i], toco.p, w, tom, 0.8)
            percorre(r, passos(rng, x1 - x, z1 - z, 12, 1.0), 0.0, rng, prumo=0.0 if len(filhas) > 1 else 1.5)


# a peça sozinha não emenda com nada, então cada variante tem o seu lugar no teto. Cada raiz: x, z, grossura, ponta, passos.
# Passo: (eixo, desvio, grossura depois dele) ou (altura a prumo,); "f" solta um filho: ("f", eixo, desvio, comprimento)
SOZINHA = [
    [(-3.0, -2.0, 2.0, 0.5, [(2.5,), ("f", "x", 1.4, 3.5), ("x", -1.2, 1.5), (1.5,), ("f", "z", -1.3, 1.0), ("z", 1.0, 1.0), (1.5,), ("x", 0.7, 0.5)]),
     (3.5, 2.0, 1.5, 5.0, [(1.5,), ("z", -1.5, 1.0), ("f", "x", -1.2, 2.5), (1.5,), ("x", 0.8, 0.5)]),
     (2.0, -4.5, 1.0, 8.0, [(2.0,), ("x", 1.0, 0.5)]),
     (-2.0, 4.0, 1.0, 3.0, [(3.0,), ("z", -1.0, 0.5), ("f", "x", 1.0, 2.0)])],
    [(2.5, -1.0, 2.0, 2.0, [(1.5,), ("x", 1.4, 1.5), ("f", "z", -1.4, 4.5), (2.0,), ("x", -1.0, 1.0), ("f", "z", 1.2, 1.5), (1.0,), ("z", -0.7, 0.5)]),
     (-3.0, -4.0, 1.5, 7.0, [(2.0,), ("f", "x", 1.2, 1.0), ("z", 1.4, 1.0), ("x", -0.8, 0.5)]),
     (-3.5, 3.0, 1.0, 0.5, [(3.5,), ("x", 1.2, 0.5), ("f", "z", -1.0, 3.0)]),
     (1.5, 4.5, 1.0, 9.0, [(1.5,), ("z", -0.9, 0.5)])],
    [(0.5, 3.0, 2.0, 3.5, [(2.0,), ("z", -1.4, 1.5), ("f", "x", -1.6, 3.0), (1.0,), ("x", 1.2, 1.0), ("z", 0.8, 0.5)]),
     (-4.0, -1.5, 1.5, 1.0, [(3.0,), ("x", 1.2, 1.0), ("f", "z", -1.3, 1.5), (2.0,), ("x", -0.8, 0.5)]),
     (3.0, -4.0, 1.5, 6.0, [(1.0,), ("x", -1.0, 1.0), ("f", "z", 1.2, 4.0), ("z", -0.8, 0.5)]),
     (5.0, 1.0, 0.5, 8.5, [(3.0,), ("z", 0.8, 0.5)])],
]


def _sozinha(m, variant):
    tom = lambda y: 1.0 + 2.4 * np.clip(y / 14, 0, 1)                   # noqa: E731
    for i, (x, z, w, fim, trechos) in enumerate(SOZINHA[variant]):
        r = Raiz(m, "abcd"[i], (x, 16, z), w, tom, 0.8)
        if w >= 2:
            r.sapopema("z", 1, 2.0)
            r.sapopema("x", -np.sign(x), 2.5)
        for p in trechos:
            if p[0] == "f":
                r.filho(*p[1:])
            elif len(p) == 1:
                r.prumo(p[0])
            else:
                r.lado(p[0], p[1])
                r.w = p[2]
        if r.p[1] - fim > 0.4:
            r.prumo(r.p[1] - fim)
        if i < 3:
            r.barba(3, 4.0, 45 if i % 2 else -45)
